"""A confined suite that cannot read an editable install from outside the target is told so (P4-18).

`pip install -e` leaves a `.pth` file in the interpreter's site folder that makes the package load from a source
folder outside the target. A confined suite may not read that folder, so `import` of the package fails with
`PermissionError`. The reason used to call that "a refused write"; it is a refused read, and the reason now says so
and names the folder.
The decision (a red suite) is unchanged.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import pluggy
from warden import sandbox
from warden.suite import run_suite

needs_limits = pytest.mark.skipif(sandbox.unavailable() is not None, reason="this machine cannot confine a seat")


def _editable_venv(tmp_path: Path) -> tuple[str, Path]:
    """A virtual environment with `extpkg` installed the way `pip install -e` leaves it: a `.pth` that installs a
    finder pointing at the source folder (outside the target) and a `direct_url.json` that says `editable`. Returns its
    python and the source folder."""
    source = tmp_path / "extpkg-src"
    (source / "extpkg").mkdir(parents=True)
    (source / "extpkg" / "__init__.py").write_text("VALUE = 1\n", encoding="utf-8")
    venv = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    python = str(venv / "bin" / "python")
    site = Path(subprocess.run([python, "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
                               check=True, capture_output=True, text=True).stdout.strip())
    # Like setuptools' editable finder: the `.pth` installs a finder that maps the name to the source file.
    (site / "__editable___extpkg_finder.py").write_text(
        "import importlib.util, sys\n"
        f"MAPPING = {{'extpkg': {str(source / 'extpkg' / '__init__.py')!r}}}\n"
        "class Finder:\n"
        "    @classmethod\n"
        "    def find_spec(cls, name, path=None, target=None):\n"
        "        if name in MAPPING:\n"
        "            return importlib.util.spec_from_file_location(name, MAPPING[name])\n"
        "def install():\n"
        "    sys.meta_path.append(Finder)\n", encoding="utf-8")
    (site / "__editable__.extpkg-0.1.pth").write_text(
        "import __editable___extpkg_finder; __editable___extpkg_finder.install()\n", encoding="utf-8")
    info = site / "extpkg-0.1.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: extpkg\nVersion: 0.1\n", encoding="utf-8")
    (info / "direct_url.json").write_text(json.dumps({"dir_info": {"editable": True}, "url": source.as_uri()}),
                                          encoding="utf-8")
    return python, source


@needs_limits
def test_an_editable_install_outside_the_target_is_a_refused_read_not_a_refused_write(tmp_path, monkeypatch):
    python, source = _editable_venv(tmp_path)
    # pytest itself comes from the running interpreter's packages, handed over on PYTHONPATH (which a confined
    # suite may read), so only the editable source lies outside what the suite may read.
    monkeypatch.setenv("PYTHONPATH", str(Path(pluggy.__file__).resolve().parents[1]))
    target = tmp_path / "proj"
    (target / "tests").mkdir(parents=True)
    (target / "tests" / "test_probe.py").write_text(
        "import extpkg\n\n\ndef test_value():\n    assert extpkg.VALUE == 1\n", encoding="utf-8")
    (target / "pyproject.toml").write_text('[project]\nname = "demo"\nversion = "0.0.1"\n', encoding="utf-8")

    unconfined = run_suite(target, python, 120, "pytest")
    assert unconfined.ran and unconfined.green, unconfined.describe()   # the install itself works
    run = run_suite(target, python, 120, "pytest", confine=True)
    assert run.ran and not run.green                                     # the decision is unchanged: red
    assert "shows a refused write" not in run.reason                     # the old, wrong reason
    assert "refused read" in run.reason and "editable" in run.reason
    assert os.fspath(source) in run.reason
