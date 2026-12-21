"""Changes that cut what an agent has to write: block-scoped let names, push(a, x),
deep recursion, arrays passed without copying."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError, show                                # noqa: E402
from yorc.interp import Interp, OutOfFuel                                   # noqa: E402
from yorc.verify import FnVerifier                                         # noqa: E402

CERT = os.path.join(ROOT, "yorcert", "yorcert.py")


def call(src, name, *args):
    return Interp(parse(src)).call(name, list(args))


def failures(src, name):
    p = parse(src)
    return [(o.kind, o.status) for o in FnVerifier(p, p.fns[name], cross=True).run()
            if o.status != "proved" or o.cross not in ("unsat", None)]


def yorcert_vcs(src):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "a.yor")
        open(f, "w").write(src)
        return subprocess.run([sys.executable, "-I", CERT, "vcs", f], capture_output=True, text=True, timeout=120)


SCOPES = """
fn f(a: [int]) -> int {
  let s = 0;
  if len(a) > 2 { let t = 1; s = s + t; } else { let t = 2; s = s - t; }
  if s > 0 {
    for k in 0..len(a) { let x = a[k]; s = s + x; }
  } else {
    for k in 0..len(a) { let x = 2 * a[k]; s = s + x; }
  }
  let t = 10;
  return s + t;
}
"""

SCOPES_PROVED = """
proved fn g(a: [int]) -> int
  ensures result >= 0
{
  let c = 0;
  if len(a) > 3 {
    for i in 0..len(a) invariant c >= 0 { let d = 1; c = c + d; }
  } else {
    for i in 0..len(a) invariant c >= 0 { let d = 2; c = c + d; }
  }
  return c;
}
"""


class Scopes(unittest.TestCase):
    def test_sibling_blocks_reuse_names(self):
        self.assertEqual(call(SCOPES, "f", [1, 2, 3]), 1 + 6 + 10)
        self.assertEqual(call(SCOPES, "f", [5]), -2 + 10 + 10)
        self.assertEqual(call(SCOPES, "f", []), -2 + 10)

    def test_for_variable_ends_with_its_loop(self):
        src = """
fn f(a: [int]) -> int {
  let t = 0;
  for s in 0..len(a) { t = t + a[s]; }
  let s = 5;
  return t + s;
}
proved fn g(a: [int]) -> int
  ensures result == len(a)
{
  let c = 0;
  for i in 0..len(a) invariant c == i { c = c + 1; }
  let i = 7;
  return c + i - 7;
}
"""
        self.assertEqual(call(src, "f", [1, 2, 3]), 11)
        self.assertEqual(failures(src, "g"), [])
        self.assertEqual(yorcert_vcs(src).returncode, 0)

    def test_shadowing_a_visible_name_is_still_an_error(self):
        for src in ("fn h() -> int { let t = 1; if t > 0 { let t = 2; } return t; }",
                    "fn h() -> int { let t = 1; let t = 2; return t; }",
                    "fn h(t: int) -> int { let t = 2; return t; }"):
            with self.assertRaises(YorError) as cm:
                parse(src)
            self.assertIn("still in scope", str(cm.exception))

    def test_renamed_names_prove_and_print_as_written(self):
        self.assertEqual(failures(SCOPES_PROVED, "g"), [])
        p = parse(SCOPES_PROVED)
        names = [show(inv) for s in p.fns["g"].body for inv in getattr(s, "invariants", [])]
        self.assertTrue(all("__r" not in n for n in names), names)

    def test_independent_checker_reads_reused_names(self):
        r = yorcert_vcs(SCOPES_PROVED)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)


PUSH = """
proved fn evens(a: [int]) -> [int]
  ensures len(result) <= len(a)
  ensures forall k in 0..len(result): result[k] % 2 == 0
{
  let out: [int] = [];
  for i in 0..len(a)
    invariant len(out) <= i
    invariant forall k in 0..len(out): out[k] % 2 == 0
  {
    if a[i] % 2 == 0 { out = push(out, a[i]); }
  }
  return out;
}

proved fn copy(a: [int]) -> [int]
  ensures len(result) == len(a)
  ensures forall k in 0..len(a): result[k] == a[k]
{
  let out: [int] = [];
  for i in 0..len(a)
    invariant len(out) == i
    invariant forall k in 0..i: out[k] == a[k]
  {
    out = push(out, a[i]);
  }
  return out;
}

fn lit() -> [int] {
  let x: [int] = push([], 5);
  let y = push(push(x, 6), 7);
  return push(y, len(x));
}

fn keep(a: [int]) -> [int] {
  let b = a;
  let c = push(b, 1);
  b = push(b, 2);
  return push(c, b[len(b) - 1]);
}
"""


class Push(unittest.TestCase):
    def test_runs(self):
        self.assertEqual(call(PUSH, "evens", [1, 2, 3, 4, 6]), [2, 4, 6])
        self.assertEqual(call(PUSH, "lit"), [5, 6, 7, 1])
        # push makes a new array; only `b = push(b, x)` appends in place
        self.assertEqual(call(PUSH, "keep", [9]), [9, 1, 2])

    def test_caller_array_unchanged(self):
        src = "fn f(a: [int]) -> [int] { let b = a; b = push(b, 1); b[0] = 7; return b; }"
        it = Interp(parse(src))
        a = [3]
        self.assertEqual(it.call("f", [a]), [7, 1])
        self.assertEqual(a, [3])

    def test_proves(self):
        self.assertEqual(failures(PUSH, "evens"), [])
        self.assertEqual(failures(PUSH, "copy"), [])

    def test_unsound_claims_fail(self):
        bad = """
proved fn s1(a: [int]) -> [int]
  ensures len(result) == 0
{
  let out: [int] = [];
  for i in 0..len(a) { out = push(out, 1); }
  return out;
}
proved fn s2(a: [int]) -> int
  requires len(a) >= 1
  ensures result == a[0]
{
  let b = push(a, 9);
  return b[len(b) - 1];
}
"""
        self.assertNotEqual(failures(bad, "s1"), [])
        self.assertNotEqual(failures(bad, "s2"), [])

    def test_type_errors(self):
        with self.assertRaises(YorError):
            parse("fn f(s: {int}) -> {int} { return push(s, 1); }")
        with self.assertRaises(YorError):
            parse("fn f(a: [int]) -> [int] { return push(a, true); }")

    def test_independent_checker(self):
        r = yorcert_vcs(PUSH)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("evens", r.stdout)

    def test_done_end_to_end(self):
        src = PUSH[:PUSH.index("fn lit")]
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "p.yor")
            open(f, "w").write(src)
            r = subprocess.run([sys.executable, "-m", "yorc", "next", f], cwd=ROOT, capture_output=True,
                               text=True, timeout=600)
            out = json.loads(r.stdout)
            self.assertEqual(out["verdicts"], {"evens": "PROVED", "copy": "PROVED"}, r.stdout[-2000:])
            self.assertFalse(any("checker" in b for b in out.get("blocking", [])), out.get("blocking"))


class Recursion(unittest.TestCase):
    SRC = """
fn d(a: [int], n: int) -> int
  requires n >= 0
{
  if n == 0 { return len(a); }
  let x = d(a, n - 1);
  return x + 1;
}
"""

    def test_deep_recursion_runs(self):
        self.assertEqual(call(self.SRC, "d", [0] * 1000, 5000), 6000)

    def test_too_deep_stops_cleanly(self):
        with self.assertRaises(OutOfFuel):
            call(self.SRC, "d", [], 20_000)


if __name__ == "__main__":
    unittest.main()
