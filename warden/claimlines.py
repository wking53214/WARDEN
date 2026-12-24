"""Which executable lines a change added or replaced in code files, grouped by hunk, and how many of them a claim test
ran (A1 of the claim-test hardening: a claim test that never runs the changed lines is not about the change), plus the
variants of the final tree that A2 (one hunk undone) and A3 (one small mechanical change) run."""
from __future__ import annotations

import ast
import difflib
import io
import re
import tokenize
from pathlib import Path
from typing import Mapping, Optional

from .guard import _SKIP, is_test_code, iter_tree

MAX_FILES = 200
_NEWLINE = re.compile(r"[^\n]*\n|[^\n]+")


def _read(data: bytes) -> Optional[str]:
    """A file's text the way the compiler reads it (its coding line or a BOM), with every line ending as a plain
    newline, so line numbers here are the compiler's. None when it cannot be read or is not UTF-8 (a variant of it could
    not be written back in the same coding)."""
    try:
        encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
        if encoding not in ("utf-8", "utf-8-sig"):
            return None
        text = data.decode(encoding)
    except (SyntaxError, UnicodeDecodeError, LookupError):
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _lines(text: str) -> list[str]:
    """Lines with their newline kept, split on newline only (str.splitlines also splits on form feed, U+2028 and
    others, which the compiler does not)."""
    return _NEWLINE.findall(text)


def _executable(source: str, name: str) -> Optional[set[int]]:
    """Lines that hold executable code, without docstrings (a module, class or function docstring changes no
    behaviour)."""
    try:
        tree = ast.parse(source, name)
        top = compile(tree, name, "exec", dont_inherit=True)
    except (SyntaxError, ValueError, RecursionError):
        return None
    lines: set[int] = set()
    todo = [top]
    while todo:
        code = todo.pop()
        lines.update(n for _, _, n in code.co_lines() if n)
        todo.extend(c for c in code.co_consts if hasattr(c, "co_lines"))
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body:
            first = body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                lines.difference_update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return lines


def _candidates(start: Mapping[str, bytes], target: Path) -> list[str]:
    seen = {p.relative_to(target).as_posix() for p in iter_tree(target)
            if p.is_file() and not _SKIP.intersection(p.relative_to(target).parts)}
    return sorted(rel for rel in set(start) | seen
                  if rel.endswith(".py") and not _SKIP.intersection(Path(rel).parts) and not is_test_code(rel))


def changed_hunks(start: Mapping[str, bytes], target: Path,
                  skipped: Optional[list[str]] = None) -> Optional[dict[str, list[list[int]]]]:
    """For each non-test .py file whose bytes differ from `start`, the hunks of added or replaced executable lines
    (line numbers of the file as it is now). A changed file that cannot be read or parsed is left out and its name is
    added to `skipped`, so the record can say so. None when `start` holds no file contents (a tree too big to
    snapshot), so nothing can be said."""
    if start and not any(start.values()):
        return None
    out: dict[str, list[list[int]]] = {}
    for rel in _candidates(start, target):
        path = Path(target) / rel
        try:
            now = path.read_bytes() if path.is_file() else None
        except OSError:
            continue
        before = start.get(rel)
        if now is None or now == before:
            continue
        text = _read(now)
        old_text = _read(before) if before is not None else ""
        executable = _executable(text, rel) if text is not None else None
        if text is None or old_text is None or executable is None or len(out) >= MAX_FILES:
            if skipped is not None:
                skipped.append(rel)
            continue
        old, new = old_text.split("\n"), text.split("\n")
        hunks: list[list[int]] = []
        for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
            if tag in ("replace", "insert"):
                hit = [n for n in range(j1 + 1, j2 + 1) if n in executable]
                if hit:
                    hunks.append(hit)
        if hunks:
            out[rel] = hunks
    return out


def coverage_record(hunks: Mapping[str, list[list[int]]], executed: Optional[Mapping[str, tuple[int, ...]]],
                    skipped: Optional[list[str]] = None) -> dict:
    """Plain data for the Judge: per file and hunk, how many changed executable lines there are and how many the claim
    test ran. A line record that is missing although the claim test passed is `unreadable`: the test ended its own run
    or the plugin's file, which the Judge holds. `skipped` names changed files that could not be read."""
    if executed is None:
        return {"checked": False, "unreadable": True, "why": "the claim test's line record could not be read"}
    files = []
    for rel, groups in hunks.items():
        ran = set(executed.get(rel, ()))
        files.append({"file": rel, "hunks": [{"executable": len(g), "executed": sum(n in ran for n in g)}
                                             for g in groups]})
    return {"checked": True, "files": files, "skipped": len(skipped or [])}


#: Past this many changed hunks only the first ones are undone one at a time (A2); the rest are said to be unchecked.
MAX_REVERTS = 12


def revert_variants(start: Mapping[str, bytes], target: Path) -> Optional[list[tuple[str, int, Optional[str]]]]:
    """For each hunk `changed_hunks` finds, in the same order, the file's text with only that hunk put back as it was
    (None for a file the change added whole: undoing it removes the file). The hunk number counts from 1 within its
    file. None when `start` holds no file contents. A2: a claim test that still passes with a hunk undone does not
    test that hunk."""
    if start and not any(start.values()):
        return None
    out: list[tuple[str, int, Optional[str]]] = []
    for rel in sorted(changed_hunks(start, target) or {}):
        text = _read((Path(target) / rel).read_bytes())
        before = start.get(rel)
        if text is None:
            continue
        if before is None:
            out.append((rel, 1, None))
            continue
        executable = _executable(text, rel) or set()
        old_text = _read(before) or ""
        old, new = old_text.split("\n"), text.split("\n")
        old_ke, new_ke = _lines(old_text), _lines(text)
        number = 0
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
            if tag in ("replace", "insert") and any(n in executable for n in range(j1 + 1, j2 + 1)):
                number += 1
                out.append((rel, number, "".join(new_ke[:j1] + old_ke[i1:i2] + new_ke[j2:])))
    return out


#: A3: at most this many mutants are run; past it a fixed, evenly spaced sample is run and the record says so.
MAX_MUTANTS = 20

_SWAP_CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
             ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In}
_SWAP_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.Div: ast.Mult, ast.FloorDiv: ast.Mult,
             ast.Mod: ast.Mult}
#: Calls that only report (print, logging): dropping one is not a wrong version of the change.
_REPORTING = {"print", "debug", "info", "warning", "warn", "error", "exception", "critical", "log"}


def _callee(call: ast.Call) -> str:
    func = call.func
    return func.id if isinstance(func, ast.Name) else (func.attr if isinstance(func, ast.Attribute) else "")


def _sites(tree: ast.AST, lines: set[int]) -> list[tuple[ast.AST, str]]:
    """Every place on `lines` where one small, mechanical change can be made, in a fixed order (ast.walk's)."""
    found: list[tuple[ast.AST, str]] = []
    for node in ast.walk(tree):
        if getattr(node, "lineno", None) not in lines:
            continue
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _SWAP_CMP:
            found.append((node, "comparison flipped"))
        elif isinstance(node, ast.BinOp) and type(node.op) in _SWAP_BIN:
            found.append((node, "arithmetic operator swapped"))
        elif isinstance(node, ast.BoolOp):
            found.append((node, "and/or swapped"))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append((node, "not removed"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            found.append((node, "number shifted by one"))
        elif isinstance(node, ast.Return) and node.value is not None and not (
                isinstance(node.value, ast.Constant) and node.value.value is None):
            found.append((node, "return value dropped"))
        elif isinstance(node, (ast.Assign, ast.AugAssign)) or (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and _callee(node.value) not in _REPORTING):
            found.append((node, "statement dropped"))
    return found


def _apply(tree: ast.AST, node: ast.AST) -> ast.AST:
    """Change `node` in place, or replace it in its parent (a removed `not`, a dropped statement)."""
    if isinstance(node, ast.Compare):
        node.ops[0] = _SWAP_CMP[type(node.ops[0])]()
    elif isinstance(node, ast.BinOp):
        node.op = _SWAP_BIN[type(node.op)]()
    elif isinstance(node, ast.BoolOp):
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif isinstance(node, ast.Constant):
        value = node.value
        assert isinstance(value, int)
        node.value = value + 1
    elif isinstance(node, ast.Return):
        node.value = ast.Constant(value=None)
    else:
        replacement = node.operand if isinstance(node, ast.UnaryOp) else ast.copy_location(ast.Pass(), node)
        for parent in ast.walk(tree):
            for field, value in ast.iter_fields(parent):
                if value is node:
                    setattr(parent, field, replacement)
                elif isinstance(value, list) and node in value:
                    value[value.index(node)] = replacement
    return tree


def mutants(target: Path, hunks: Mapping[str, list[list[int]]], executed: Optional[Mapping[str, tuple[int, ...]]],
            cap: int = MAX_MUTANTS) -> Optional[tuple[list[tuple[str, int, str, str]], int]]:
    """(the mutants to run, how many there are in all). Each is (file, line, what changed, the file's new text). Only
    changed lines the claim test ran are mutated, so a branch the test never reaches does not count against it (A1
    says so separately). More than `cap` gives an evenly spaced sample, the same every time. None when the claim test's
    line record is missing."""
    if executed is None:
        return None
    every: list[tuple[str, int, str, str]] = []
    for rel in sorted(hunks):
        lines = {n for group in hunks[rel] for n in group} & set(executed.get(rel, ()))
        text = _read((Path(target) / rel).read_bytes())
        if text is None:
            continue
        try:
            count = len(_sites(ast.parse(text), lines))
        except (SyntaxError, ValueError, RecursionError):
            continue
        for k in range(count):
            tree = ast.parse(text)
            node, kind = _sites(tree, lines)[k]
            line = getattr(node, "lineno", 0)
            try:
                every.append((rel, line, kind, ast.unparse(_apply(tree, node))))
            except (ValueError, RecursionError, TypeError):
                continue
    total = len(every)
    if total > cap:
        every = [every[(i * total) // cap] for i in range(cap)]
    return every, total
