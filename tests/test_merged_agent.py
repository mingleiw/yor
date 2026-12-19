"""The agent loop (`yor next`, mathematical i64 in contracts, hints) on the
language features added beside it: records, if-expressions, for loops and
recursive pure specs."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse                          # noqa: E402
from yorc.interp import Interp, TreeInterp, Violation  # noqa: E402

SPEC = """
pure fn sum(a: [int], n: int) -> int
  requires 0 <= n && n <= len(a)
  decreases n
  = if n <= 0 then 0 else sum(a, n - 1) + a[n - 1];

proved fn total(a: [int]) -> int
  ensures result == sum(a, len(a))
{
  let s: int = 0;
  for i in 0..len(a)
    invariant s == sum(a, i)
  {
    s = s + a[i];
  }
  return s;
}
"""

# Every contract below sums i64 values that don't fit in i64. Contracts are
# mathematics, so none of them may stop a run with an i64 overflow.
MATH = """
struct Pair { a: i64, b: i64 }

pure fn big(xs: [i64], n: int) -> i64
  requires 0 <= n && n <= len(xs)
  decreases n
  = if n <= 0 then 0 else big(xs, n - 1) + xs[n - 1];

proved fn fits(p: Pair) -> bool
  ensures result == (p.a + p.b <= 9223372036854775807 && p.a + p.b >= -9223372036854775807 - 1)
{
  if p.a > 0 && p.b > 9223372036854775807 - p.a { return false; }
  if p.a < 0 && p.b < -9223372036854775807 - 1 - p.a { return false; }
  return true;
}

proved fn saturating(x: i64, y: i64) -> i64
  ensures result == (if x + y > 9223372036854775807 then 9223372036854775807
                     else if x + y < -9223372036854775807 - 1 then -9223372036854775807 - 1 else x + y)
{
  if x > 0 && y > 9223372036854775807 - x { return 9223372036854775807; }
  if x < 0 && y < -9223372036854775807 - 1 - x { return -9223372036854775807 - 1; }
  return x + y;
}

proved fn count_pos(xs: [i64]) -> int
  ensures 0 <= result && result <= len(xs)
{
  let c: int = 0;
  for i in 0..len(xs)
    invariant 0 <= c && c <= i
    invariant big(xs, i) == big(xs, i)
  {
    if xs[i] > 0 { c = c + 1; }
  }
  return c;
}

proved fn twice(x: i64) -> i64
{
  return big([x, x], 2);
}
"""

MAX = 9223372036854775807


def yor(*args, cwd=None):
    env = dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run([sys.executable, "-m", "yorc", *args], capture_output=True, text=True, cwd=cwd,
                          env=env, timeout=900)


def run_next(text, *extra):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "p.yor"), "w") as fh:
            fh.write(text)
        r = yor("next", "p.yor", "--jobs", "1", *extra, cwd=d)
        return r.returncode, json.loads(r.stdout)


class NextOnNewFeatures(unittest.TestCase):
    def test_recursive_spec_reaches_done(self):
        code, out = run_next(SPEC)
        self.assertEqual((code, out["status"]), (0, "DONE"), out)
        self.assertEqual(out["verdicts"], {"sum": "DEFINITION", "total": "PROVED"})
        self.assertIn("terminate", out["definitions"]["sum"])

    def test_weak_tests_surface_as_fix(self):
        code, out = run_next("""
tested fn pick(x: int, y: int) -> int
  requires x * y == 7919 * 7907 && x > 1 && y > 1
  ensures result == x
{ return x; }
""", "--allow-tested")
        self.assertEqual((code, out["status"]), (1, "FIX"), out)
        self.assertEqual(out["problems"][0]["kind"], "weak_tests")

    def test_hints_point_at_the_real_syntax(self):
        code, out = run_next("proved fn f(x: int) -> int\n  ensures result == (x > 0 ? x : 0)\n{ return 0; }\n")
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("if c then a else b", out["hint"])
        code, out = run_next("proved fn f(a: [int]) -> int\n  ensures result == sum(k in 0..len(a): a[k])\n"
                             "{ return 0; }\n")
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("recursive pure fn", out["hint"])


class ContractsAreMathematicsEverywhere(unittest.TestCase):
    def test_i64_sums_in_contracts_do_not_overflow_at_run_time(self):
        prog = parse(MATH)
        for cls in (Interp, TreeInterp):
            it = cls(prog, fuel=100_000)
            self.assertFalse(it.call("fits", [{"a": MAX, "b": MAX}]))
            self.assertEqual(it.call("saturating", [MAX, MAX]), MAX)
            self.assertEqual(it.call("saturating", [-MAX - 1, -1]), -MAX - 1)
            self.assertEqual(it.call("count_pos", [[MAX, MAX, MAX]]), 3)

    def test_code_using_a_pure_i64_result_still_overflows(self):
        prog = parse(MATH)
        for cls in (Interp, TreeInterp):
            with self.assertRaises(Violation) as cm:
                cls(prog, fuel=100_000).call("twice", [MAX])
            self.assertEqual(cm.exception.kind, "i64 overflow")


if __name__ == "__main__":
    unittest.main()
