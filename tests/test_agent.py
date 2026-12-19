"""Tests for the agent loop: `yor next`, mathematical i64 in contracts,
literal constants, parse hints, the underdetermined-ensures note and
`done --z3-only`. Each one comes from a place pilot agents stalled."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError               # noqa: E402
from yorc import gates                               # noqa: E402
from yorc.explain import report                      # noqa: E402

MIDPOINT = """
proved fn midpoint(x: i64, y: i64) -> i64
  effects { }
  ensures result == (x + y) / 2
{
  return x / 2 + y / 2 + (x % 2 + y % 2) / 2;
}
"""

WEAK_COUNT = """
pure fn occurs(a: [int], x: int, n: int) -> bool =
  exists k in 0..n: a[k] == x;

proved fn count_eq(a: [int], x: int) -> int
  ensures 0 <= result && result <= len(a)
  ensures result == 0 ==> !occurs(a, x, len(a))
  ensures result > 0 ==> occurs(a, x, len(a))
{
  let i: int = 0;
  let c: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant 0 <= c && c <= i
    invariant c == 0 ==> !occurs(a, x, i)
    invariant c > 0 ==> occurs(a, x, i)
    decreases len(a) - i
  {
    if a[i] == x { c = c + 1; }
    i = i + 1;
  }
  return c;
}
"""

FOUND = """
pure fn occ(a: [int], x: int) -> bool = exists k in 0..len(a): a[k] == x;

proved fn found(a: [int], x: int) -> bool
  ensures (result == false) == !occ(a, x)
{
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant !(exists k in 0..i: a[k] == x)
    decreases len(a) - i
  {
    if a[i] == x { return true; }
    i = i + 1;
  }
  return false;
}
"""


def yor(*args, cwd=None):
    env = dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run([sys.executable, "-m", "yorc", *args], capture_output=True, text=True, cwd=cwd,
                          env=env, timeout=900)


def write(d, name, text):
    p = os.path.join(d, name)
    with open(p, "w") as fh:
        fh.write(text)
    return p


class ContractsAreMathematics(unittest.TestCase):
    def test_i64_sum_in_ensures_does_not_overflow_in_tests(self):
        # before: Z3 proved it and the tests "overflowed" in the ensures: a false CONFLICT
        prog = parse(MIDPOINT)
        rep = gates.check(prog, "m.yor", cases=200)
        e = rep["functions"]["midpoint"]
        self.assertEqual(e["verdict"], "PROVED")
        self.assertIsNone(e["tests"]["failure"])

    def test_code_still_overflows(self):
        prog = parse("""
proved fn add(x: i64, y: i64) -> i64
  effects { }
  ensures result == x + y
{ return x + y; }
""")
        rep = gates.check(prog, "a.yor", cases=40, mutants=False)
        self.assertEqual(rep["functions"]["add"]["verdict"], "FAILED")

    def test_i64_passes_to_int_pure_fn_in_contracts(self):
        prog = parse("""
pure fn floor_mid(a: int, b: int, r: int) -> bool = 2 * r <= a + b && a + b < 2 * r + 2;
proved fn midpoint(x: i64, y: i64) -> i64
  effects { }
  ensures floor_mid(x, y, result)
{ return x / 2 + y / 2 + (x % 2 + y % 2) / 2; }
""")
        rep = gates.check(prog, "m.yor", cases=100)
        self.assertEqual(rep["functions"]["midpoint"]["verdict"], "PROVED")

    def test_but_code_may_not_pass_i64_as_int(self):
        with self.assertRaises(YorError):
            parse("""
pure fn twice(a: int) -> int = 2 * a;
fn f(x: i64) -> int { return twice(x); }
""")

    def test_literal_only_expressions_adapt_to_i64(self):
        prog = parse("""
proved fn below_min(x: i64, y: i64) -> bool
  effects { }
  ensures result == (x + y < 0 - 9223372036854775807 - 1)
{
  if y < 0 && x < -9223372036854775807 - 1 - y { return true; }
  return false;
}
""")
        rep = gates.check(prog, "b.yor", cases=100)
        self.assertEqual(rep["functions"]["below_min"]["verdict"], "PROVED")

    def test_not_after_comparison_parses(self):
        prog = parse(FOUND)
        rep = gates.check(prog, "f.yor", cases=60)
        self.assertEqual(rep["functions"]["found"]["verdict"], "PROVED")


class Underdetermined(unittest.TestCase):
    def test_weak_count_is_flagged(self):
        # mutation testing never lands on "return 1 instead of 2"; this check does
        prog = parse(WEAK_COUNT)
        rep = gates.check(prog, "c.yor", cases=60)
        self.assertEqual(rep["functions"]["count_eq"]["verdict"], "PROVED")
        probs = [p for f in report(prog, rep)["functions"] for p in f["problems"]]
        u = [p for p in probs if p["kind"] == "underdetermined"]
        self.assertEqual(len(u), 1, probs)
        r1, r2 = u[0]["results"]
        self.assertNotEqual(r1, r2)

    def test_exact_contract_is_not_flagged(self):
        prog = parse(MIDPOINT)
        rep = gates.check(prog, "m.yor", cases=60)
        probs = [p for f in report(prog, rep)["functions"] for p in f["problems"]]
        self.assertFalse([p for p in probs if p["kind"] == "underdetermined"], probs)


class NextCommand(unittest.TestCase):
    def run_next(self, text, *extra):
        with tempfile.TemporaryDirectory() as d:
            write(d, "p.yor", text)
            r = yor("next", "p.yor", "--jobs", "1", *extra, cwd=d)
            return r.returncode, json.loads(r.stdout), os.listdir(d)

    def test_done_in_one_command(self):
        code, out, files = self.run_next(MIDPOINT)
        self.assertEqual((code, out["status"]), (0, "DONE"), out)
        self.assertIn("p.done.json", files)
        self.assertIn("next", out)

    def test_fix_names_the_failure(self):
        code, out, _ = self.run_next("""
proved fn last(a: [int]) -> int
  ensures result == a[len(a) - 1]
{ return 0; }
""")
        self.assertEqual((code, out["status"]), (1, "FIX"))
        self.assertTrue(out["problems"])
        self.assertIn("Line", out["next"])

    def test_error_carries_a_hint(self):
        code, out, _ = self.run_next("proved fn f(x: i64) -> int\n  ensures result == int(x)\n{ return 0; }\n")
        self.assertEqual((code, out["status"], out["line"]), (2, "ERROR", 2))
        self.assertIn("no casts", out["hint"])

    def test_iff_hint(self):
        code, out, _ = self.run_next("proved fn f(x: int) -> bool\n  ensures result <==> x > 0\n{ return x > 0; }\n")
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("<==>", out["hint"])

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = yor("next", "nope.yor", cwd=d)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads(r.stdout)["status"], "ERROR")
            r = yor("check", "nope.yor", cwd=d)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)

    def test_weak_count_is_done_with_a_gap(self):
        code, out, _ = self.run_next(WEAK_COUNT)
        self.assertEqual(out["status"], "DONE")
        self.assertTrue(any(g["kind"] == "underdetermined" for g in out["contract_gaps"]))
        self.assertTrue(any("more than one result" in h for h in out["for_human"]))


class Z3Only(unittest.TestCase):
    """cvc5 "unknown" after a Z3 proof (the separate checker's `z3_only` list) is
    accepted by default when the bounded re-check agrees, and listed for a human;
    `--z3-only` also accepts it when that re-check is inconclusive. A refutation
    (cvc5 says sat) and --require-proofs still block."""

    def test_z3_only_accepts_undecided_but_not_refuted(self):
        prog = parse(MIDPOINT)
        with tempfile.TemporaryDirectory() as d:
            path = write(d, "m.yor", MIDPOINT)
            ledger = gates.check(prog, path, cases=60)
            real_fresh = gates.fresh_check

            def no_recheck(*a, **k):
                fr = real_fresh(*a, **k)
                fr["functions"]["midpoint"]["strength"]["bounded_recheck"] = "unknown"
                return fr

            fake = {"problems": [], "functions": {"midpoint": {
                "ok": True, "vcs": 3, "proof": 1, "solvers": 1, "open": [],
                "z3_only": ["ensures (line 4)"]}}}
            with mock.patch("yorc.certify.independent_check", return_value=fake):
                ok, lines, cert = gates.done(prog, path, ledger)       # second encoding agrees: not blocking
                self.assertTrue(ok, lines)
                self.assertTrue(any("cvc5 could not confirm" in w for w in cert["warnings"]))
                with mock.patch("yorc.gates.fresh_check", side_effect=no_recheck):
                    ok, lines, _ = gates.done(prog, path, ledger)
                    self.assertFalse(ok)
                    self.assertTrue(any("--z3-only" in ln for ln in lines))
                    ok, lines, cert = gates.done(prog, path, ledger, z3_only=True)
                    self.assertTrue(ok, lines)
                    self.assertEqual(len(cert["z3_only"]), 1)
                    self.assertTrue(any("Z3's proof alone" in w for w in cert["warnings"]))
            # with --require-proofs the separate checker reports such VCs as open: nothing on one solver
            fake["functions"]["midpoint"].update(ok=False, open=["1 VCs have no fully checked proof"])
            with mock.patch("yorc.certify.independent_check", return_value=fake):
                ok, _, _ = gates.done(prog, path, ledger, z3_only=True, require_proofs=True)
                self.assertFalse(ok)
            fake["functions"]["midpoint"].update(ok=False, z3_only=[],
                                                 open=["ensures (line 4): z3 says unsat, cvc5 says sat"])
            with mock.patch("yorc.certify.independent_check", return_value=fake):
                ok, _, _ = gates.done(prog, path, ledger, z3_only=True)
                self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
