"""Incremental checking: a content-addressed cache of per-function evidence.

Each function's evidence is split in two, because the two halves depend on
different things:

* proof evidence (Z3 and cvc5 obligations, vacuity and triviality checks, the
  bounded re-check, mutants) is modular. It depends on the function's own
  text, the interfaces (signature and contract) of the functions it calls,
  the full text of the pure definitions it uses, which functions share its
  recursion cycle, the checking options, and the toolchain.
* test evidence runs the interpreter, so it depends on the full text of
  everything the function reaches, bodies included.

Each half is stored under a key that hashes exactly those inputs, plus the
effect row (`effects { ... }`, with the defaults a claim implies) of every
function in it: what a function may do decides which runtime checks are
obligations and which test failures are allowed stops. A function with a
depth bound also depends on the bodies of everything it reaches, because a
callee without its own depth bound is charged its static call depth.

Proof certificates are cached apart, one entry per verification condition,
under the SHA-256 of the condition's text and the solver version: the text
says exactly what was proved. `yor done` checks every certificate again
with the separate checker, so a reused proof is never taken on trust. Editing a
callee's body therefore re-runs the caller's tests but reuses its proofs;
editing a callee's contract re-runs both; editing an unrelated function
re-runs nothing.

Line numbers in stored evidence are kept relative to the functions they
came from, so moving a function (or adding lines above it) still reuses
its evidence, with every reported line shifted to where the text is now.

What is never reused: a proof half with any obligation the solver could not
decide (a timeout can go either way), anything when the yorc source, the
solver versions or the options differ, and anything at all in `yor done`,
whose fresh verifier always starts cold.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile

from .lang import Program, calls_of, code_calls_of
from .interp import jsonable as _jsonable, from_json as _from_json

FORMAT = 2
_TOOLCHAIN = None


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def toolchain_sha() -> str:
    """Hash of every yorc source file: changing the checker invalidates
    every stored verdict, even without a version bump."""
    global _TOOLCHAIN
    if _TOOLCHAIN is None:
        here = os.path.dirname(os.path.abspath(__file__))
        h = hashlib.sha256()
        for name in sorted(os.listdir(here)):
            if name.endswith(".py"):
                with open(os.path.join(here, name), "rb") as fh:
                    h.update(name.encode() + b"\0" + fh.read() + b"\0")
        _TOOLCHAIN = h.hexdigest()
    return _TOOLCHAIN


# ---------------------------------------------------------------- keys

def start_line(fn) -> int:
    """Line where the function's source text begins (a claim keyword may
    sit before `fn NAME`, normally on the same line)."""
    m = re.search(r"\bfn\s+" + re.escape(fn.name) + r"\b", fn.source)
    before = fn.source[:m.start()] if m else ""
    return fn.line - before.count("\n")


def _nlines(text: str) -> int:
    return text.count("\n") + 1


def scc_of(prog: Program, name: str) -> list:
    """Functions on a recursion cycle with `name` (by body calls)."""
    fns = prog.fns

    def reach(src):
        seen, stack = set(), [src]
        while stack:
            n = stack.pop()
            for c in code_calls_of(fns[n]):
                if c not in seen:
                    seen.add(c)
                    stack.append(c)
        return seen

    fwd = reach(name)
    return sorted(n for n in fwd if n == name or name in reach(n))


def proof_deps(prog: Program, name: str) -> dict:
    """name -> text the proof half depends on (full text or interface)."""
    fns = prog.fns
    deps = {name: fns[name].source}
    stack = [name]
    while stack:
        n = stack.pop()
        for c in sorted(calls_of(fns[n])):
            if c in deps:
                continue
            f = fns[c]
            deps[c] = f.source if f.status == "pure" else f.iface
            if f.status == "pure":
                stack.append(c)
    for m in scc_of(prog, name):          # same_scc() looks at their bodies
        deps[m] = fns[m].source
    if fns[name].bound_depth is not None:  # static_depth() looks at callee bodies
        deps.update(test_deps(prog, name))
    return deps


def test_deps(prog: Program, name: str) -> dict:
    """name -> full text of everything a run of this function can reach."""
    fns = prog.fns
    deps, stack = {name: fns[name].source}, [name]
    while stack:
        n = stack.pop()
        for c in sorted(calls_of(fns[n])):
            if c not in deps:
                deps[c] = fns[c].source
                stack.append(c)
    return deps


def effect_rows(prog: Program, deps: dict) -> dict:
    """name -> the effect row each function in deps actually has."""
    from .effects import row
    return {n: (["pure"] if prog.fns[n].status == "pure" else row(prog.fns[n])) for n in deps}


def _key(kind: str, name: str, deps: dict, options: dict, tools: dict, effects=None, structs=None) -> str:
    d = {"format": FORMAT, "kind": kind, "fn": name, "deps": deps, "options": options,
         "tools": tools, "toolchain": toolchain_sha(), "effects": effects}
    if structs:
        d["structs"] = structs      # every struct definition: a field change re-checks what uses it
    return _sha(json.dumps(d, sort_keys=True))


def struct_texts(prog: Program) -> dict:
    return {n: sd.source for n, sd in getattr(prog, "structs", {}).items()}


# ---------------------------------------------------------------- line shifting

_OPAQUE = {"counterexample", "state", "input", "differs_on", "bounded_counterexample"}
_LINE_RE = re.compile(r"\bline (\d+)\b")


class _Unmappable(Exception):
    pass


def _spans(prog: Program, deps: dict) -> dict:
    return {n: start_line(prog.fns[n]) for n in deps}


def _shifter(old_starts: dict, new_starts: dict, deps: dict):
    ranges = [(old_starts[n], old_starts[n] + _nlines(deps[n]), new_starts[n] - old_starts[n]) for n in deps]
    if all(d == 0 for _, _, d in ranges):
        return None

    def shift(line: int) -> int:
        for lo, hi, d in ranges:
            if lo <= line < hi:
                return line + d
        raise _Unmappable(line)
    return shift


def _remap(obj, shift):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in _OPAQUE:
                out[k] = v
            elif k == "line" and isinstance(v, int) and not isinstance(v, bool):
                out[k] = shift(v)
            else:
                out[k] = _remap(v, shift)
        return out
    if isinstance(obj, list):
        return [_remap(x, shift) for x in obj]
    if isinstance(obj, str):
        return _LINE_RE.sub(lambda m: f"line {shift(int(m.group(1)))}", obj)
    return obj


# ---------------------------------------------------------------- store

class Cache:
    """A directory of JSON files, one per (kind, key). Safe to delete."""

    def __init__(self, root: str, options: dict, tools: dict):
        self.root = root
        self.options = options
        self.tools = tools
        self.hits = {"proof": 0, "tests": 0}
        self.misses = {"proof": 0, "tests": 0}

    @staticmethod
    def default_dir(path: str) -> str:
        return os.path.join(os.path.dirname(os.path.abspath(path)), ".yor-cache")

    def _file(self, key: str) -> str:
        return os.path.join(self.root, key[:2], key + ".json")

    def _deps(self, kind, prog, name):
        return proof_deps(prog, name) if kind == "proof" else test_deps(prog, name)

    def get(self, kind: str, prog: Program, name: str):
        deps = self._deps(kind, prog, name)
        key = _key(kind, name, deps, self.options, self.tools, effect_rows(prog, deps), struct_texts(prog))
        try:
            with open(self._file(key)) as fh:
                rec = json.load(fh, object_hook=_from_json)
        except (OSError, ValueError):
            self.misses[kind] += 1
            return None
        try:
            shift = _shifter(rec["starts"], _spans(prog, deps), deps)
            value = rec["value"] if shift is None else _remap(rec["value"], shift)
        except (_Unmappable, KeyError):
            self.misses[kind] += 1
            return None
        self.hits[kind] += 1
        return value

    def put(self, kind: str, prog: Program, name: str, value) -> None:
        deps = self._deps(kind, prog, name)
        key = _key(kind, name, deps, self.options, self.tools, effect_rows(prog, deps), struct_texts(prog))
        rec = {"format": FORMAT, "kind": kind, "fn": name, "starts": _spans(prog, deps), "value": value}
        self._write(key, rec)

    # one verification condition's certificate entry, by the VC's own hash
    def _vc_key(self, vc_sha: str, timeout_ms: int) -> str:
        return _sha(json.dumps({"format": FORMAT, "kind": "vc", "vc": vc_sha, "timeout_ms": timeout_ms,
                                "tools": self.tools}, sort_keys=True))

    def get_vc(self, vc_sha: str, timeout_ms: int):
        try:
            with open(self._file(self._vc_key(vc_sha, timeout_ms))) as fh:
                rec = json.load(fh, object_hook=_from_json)
            return rec["value"] if rec.get("vc") == vc_sha else None
        except (OSError, ValueError, KeyError):
            return None

    def put_vc(self, vc_sha: str, timeout_ms: int, value) -> None:
        self._write(self._vc_key(vc_sha, timeout_ms), {"format": FORMAT, "kind": "vc", "vc": vc_sha, "value": value})

    def _write(self, key: str, rec) -> None:
        target = self._file(key)
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(target), suffix=".tmp")
            with os.fdopen(fd, "w") as fh:
                json.dump(rec, fh, sort_keys=True, default=_jsonable)
            os.replace(tmp, target)
        except OSError:
            pass    # a cache that can't be written only costs time
