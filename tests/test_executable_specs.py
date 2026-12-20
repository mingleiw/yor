"""Executable specs: if-then-else expressions, recursive pure functions with
`decreases`, and the traps agents hit when writing full specifications
(effect words as names, huge allocations, fuel, rarely met requires, cvc5
answering unknown)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "yorcert"))

import yorcert as Y                                        # noqa: E402
from yorc import gates                                     # noqa: E402
from yorc.lang import parse, YorError, show                # noqa: E402
from yorc.interp import Interp, TreeInterp, Violation, OutOfFuel, OutOfHeap   # noqa: E402
from yorc.verify import FnVerifier, pure_obligations       # noqa: E402
from yorc.testing import run_tests                         # noqa: E402
from yorc.explain import report, explain                   # noqa: E402
from yorc.compile import compilable                        # noqa: E402

SUM = """
pure fn sum(a: [int], n: int) -> int
  requires 0 <= n && n <= len(a)
  decreases n
  = if n <= 0 then 0 else sum(a, n - 1) + a[n - 1];
"""


def obligations(src, name):
    prog = parse(src)
    fn = prog.fns[name]
    obs = pure_obligations(prog, fn) if fn.status == "pure" else FnVerifier(prog, fn, 5000).run()
    return {(o.kind, o.status) for o in obs}, obs


def statuses(src, name):
    return {o.status for o in obligations(src, name)[1]}


class IfThenElse(unittest.TestCase):
    def test_parses_types_and_prints(self):
        prog = parse("fn f(x: int) -> int { return if x > 0 then x else 0 - x; }")
        ret = prog.fns["f"].body[0].value
        self.assertEqual(show(ret), "if x > 0 then x else 0 - x")
        with self.assertRaises(YorError):
            parse("fn f(x: int) -> int { return if x then 1 else 2; }")
        with self.assertRaises(YorError) as cm:
            parse("fn f(x: int) -> int { return if x > 0 then 1 else true; }")
        self.assertIn("same type", str(cm.exception))
        with self.assertRaises(YorError) as cm:
            parse("fn f(x: int) -> int { return if x > 0 then 1; }")
        self.assertIn("else", str(cm.exception))

    def test_if_statement_still_parses(self):
        prog = parse("fn f(x: int) -> int { if x > 0 { return 1; } else if x < 0 { return 2; } else { return 3; } }")
        self.assertEqual([Interp(prog).call("f", [v]) for v in (5, -5, 0)], [1, 2, 3])

    def test_only_the_taken_branch_runs(self):
        src = "fn at(a: [int], i: int) -> int { return if 0 <= i && i < len(a) then a[i] else 0 - 1; }"
        prog = parse(src)
        for cls in (Interp, TreeInterp):
            self.assertEqual(cls(prog).call("at", [[7, 8], 1]), 8)
            self.assertEqual(cls(prog).call("at", [[7, 8], 5]), -1)

    def test_proved_with_guarded_branches(self):
        src = """
proved fn at(a: [int], i: int) -> int
  ensures result == (if 0 <= i && i < len(a) then a[i] else -1)
{
  return if 0 <= i && i < len(a) then a[i] else -1;
}
proved fn i64max(x: i64, y: i64) -> i64
  ensures result >= x && result >= y
{
  return if x >= y then x else y;
}
"""
        self.assertEqual(statuses(src, "at"), {"proved"})
        self.assertEqual(statuses(src, "i64max"), {"proved"})
        # the same read without its guard is an obligation that fails
        bad = src.replace("then a[i] else -1;\n}", "then a[i] else a[i];\n}")
        self.assertIn("failed", statuses(bad, "at"))

    def test_separate_checker_agrees(self):
        src = """
proved fn clamp(x: int, lo: int, hi: int) -> int
  requires lo <= hi
  ensures lo <= result && result <= hi
  ensures (if x < lo then result == lo else (if x > hi then result == hi else result == x))
{
  return if x < lo then lo else (if x > hi then hi else x);
}
"""
        prog = parse(src)
        obs = FnVerifier(prog, prog.fns["clamp"], 5000).run()
        vcs = Y.all_vcs(src)["clamp"]
        self.assertEqual(len(vcs), len(obs))
        self.assertTrue(all(o.status == "proved" for o in obs))
        self.assertTrue(all(Y.z3_answer(v["smt"], 10000) == "unsat" for v in vcs))

    def test_secret_condition_is_a_branch(self):
        # arms that compute or index are a branch on the secret
        with self.assertRaises(YorError) as cm:
            parse("proved fn f(k: secret i64) -> i64 { return if k > 0 then k + 1 else 0; }")
        self.assertIn("secret", str(cm.exception))

    def test_secret_select_of_constants_is_allowed(self):
        # a select between literals (or variable reads) does the same work either way
        parse("proved fn f(k: secret i64) -> i64 { return if k > 0 then 1 else 0; }")

    def test_build_refuses_it_clearly(self):
        prog = parse("proved fn f(x: int) -> int ensures result >= 0 { return if x > 0 then x else 0; }")
        self.assertIn("if-expression", compilable(prog, prog.fns["f"]))

    def test_explain_reads_it(self):
        prog = parse("proved fn f(x: int) -> int ensures result == (if x > 0 then x else 0) "
                     "{ return if x > 0 then x else 0; }")
        self.assertIn("otherwise", explain(prog))


class RecursivePure(unittest.TestCase):
    def test_needs_decreases(self):
        with self.assertRaises(YorError) as cm:
            parse("pure fn f(n: int) -> int = if n <= 0 then 0 else f(n - 1);")
        self.assertIn("decreases", str(cm.exception))

    def test_definition_is_checked(self):
        kinds, _ = obligations(SUM + "proved fn z() -> int ensures result == 0 { return 0; }", "sum")
        self.assertEqual({s for _, s in kinds}, {"proved"})
        self.assertIn(("recursion measure goes down", "proved"), kinds)
        # a measure that does not go down
        bad = "pure fn f(n: int) -> int decreases n = if n <= 0 then 0 else f(n + 1);"
        self.assertIn(("recursion measure goes down", "failed"), obligations(bad, "f")[0])
        # no requires: a[n - 1] can be out of bounds
        nore = "pure fn s(a: [int], n: int) -> int decreases n = if n <= 0 then 0 else s(a, n - 1) + a[n - 1];"
        kinds, obs = obligations(nore, "s")
        self.assertIn(("definition is well-defined: index in bounds", "failed"), kinds)
        rep = gates.check(parse(nore), "nore", cases=10, mutants=False, proofs=False)
        self.assertEqual(rep["functions"]["s"]["verdict"], "FAILED")
        p = report(parse(nore), rep)["functions"][0]["problems"][0]
        self.assertIn("requires", p["next_step"])

    def test_invariant_with_recursive_spec_is_proved(self):
        src = SUM + """
proved fn total(a: [int]) -> int
  ensures result == sum(a, len(a))
{
  let s: int = 0;
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant s == sum(a, i)
    decreases len(a) - i
  {
    s = s + a[i];
    i = i + 1;
  }
  return s;
}
"""
        rep = gates.check(parse(src), "t", cases=50, proofs=False)
        self.assertEqual(rep["functions"]["total"]["verdict"], "PROVED")
        self.assertEqual(rep["functions"]["sum"]["verdict"], "DEFINITION")
        self.assertEqual(rep["functions"]["total"]["strength"]["bounded_recheck"], "holds")
        muts = rep["functions"]["total"]["strength"]["mutants"]
        self.assertTrue(all(m["verdict"] == "killed" or m.get("equivalence") == "equivalent" for m in muts), muts)
        for o in rep["functions"]["total"]["obligations"]:
            self.assertEqual(o["cvc5"], "unsat", o)

    def test_a_bug_gets_a_real_counterexample(self):
        src = SUM + """
proved fn total(a: [int]) -> int
  ensures result == sum(a, len(a))
{
  let s: int = 0;
  let i: int = 1;
  while i < len(a)
    invariant 1 <= i && i <= len(a) + 1
    decreases len(a) - i
  {
    s = s + a[i];
    i = i + 1;
  }
  return s;
}
"""
        rep = gates.check(parse(src), "t", cases=50, mutants=False, proofs=False)
        e = rep["functions"]["total"]
        self.assertEqual(e["verdict"], "FAILED")
        self.assertIsNotNone(e["tests"]["failure"])          # the test compared with sum() and broke
        self.assertEqual(e["tests"]["failure"]["kind"], "postcondition")

    def test_factorial_with_i64_in_the_contract(self):
        src = """
pure fn fact(n: int) -> int requires n >= 0 decreases n = if n == 0 then 1 else n * fact(n - 1);
proved fn fact64(n: i64) -> i64
  requires 0 <= n && n <= 15
  ensures result == fact(n)
{
  let r: i64 = 1;
  let i: i64 = 0;
  while i < n
    invariant 0 <= i && i <= n
    invariant r == fact(i)
    invariant r <= 1307674368000
    decreases n - i
  {
    i = i + 1;
    r = r * i;
  }
  return r;
}
"""
        self.assertEqual(statuses(src, "fact64"), {"proved"})

    def test_deep_recursion_runs(self):
        prog = parse(SUM + "fn main() -> int { return 0; }")
        a = list(range(2000))
        for cls in (Interp, TreeInterp):
            self.assertEqual(cls(prog, fuel=5_000_000).call("sum", [a, 2000]), sum(a))
        with self.assertRaises(OutOfFuel):
            Interp(prog, fuel=50_000_000).call("sum", [list(range(30000)), 30000])

    def test_precondition_checked_at_run_time(self):
        prog = parse(SUM + "fn main() -> int { return 0; }")
        with self.assertRaises(Violation) as cm:
            Interp(prog).call("sum", [[1, 2], 5])
        self.assertEqual(cm.exception.kind, "precondition")

    def test_mutual_recursion(self):
        src = """
pure fn even(n: int) -> bool requires n >= 0 decreases n = if n == 0 then true else odd(n - 1);
pure fn odd(n: int) -> bool requires n >= 0 decreases n = if n == 0 then false else even(n - 1);
proved fn parity(n: int) -> bool
  requires 0 <= n && n <= 3
  ensures result == even(n)
{
  return n % 2 == 0;
}
"""
        prog = parse(src)
        self.assertEqual(prog.fns["even"].rec_group, frozenset({"even", "odd"}))
        self.assertEqual({o.status for o in pure_obligations(prog, prog.fns["even"])}, {"proved"})
        self.assertEqual({o.status for o in FnVerifier(prog, prog.fns["parity"], 5000).run()}, {"proved"})
        self.assertEqual([Interp(prog).call("even", [k]) for k in range(5)], [True, False, True, False, True])

    def test_property_tests_compare_with_the_reference(self):
        src = SUM + """
tested fn fast_sum(a: [int]) -> int
  ensures result == sum(a, len(a))
{
  let s: int = 0;
  let i: int = 0;
  while i < len(a) decreases len(a) - i {
    if i != 3 { s = s + a[i]; }
    i = i + 1;
  }
  return s;
}
"""
        prog = parse(src)
        res = run_tests(prog, prog.fns["fast_sum"], cases=200)
        self.assertIsNotNone(res["failure"])
        self.assertEqual(res["failure"]["kind"], "postcondition")

    def test_example_file_is_done(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "specs.yor")
            shutil.copy(os.path.join(EX, "specs.yor"), path)
            env = dict(os.environ, PYTHONPATH=ROOT)
            r = subprocess.run([sys.executable, "-m", "yorc", "check", path], cwd=ROOT, env=env,
                               capture_output=True, text=True, timeout=1200)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run([sys.executable, "-m", "yorc", "done", path, "--allow-tested"], cwd=ROOT, env=env,
                               capture_output=True, text=True, timeout=1200)
            self.assertEqual(r.stdout.splitlines()[0], "DONE", r.stdout + r.stderr)
            self.assertIn("separate checker", r.stdout)
            with open(os.path.join(tmp, "specs.done.json")) as fh:
                cert = json.load(fh)
            self.assertEqual(cert["verdicts"]["total"], "PROVED")
            self.assertEqual(cert["verdicts"]["count_inversions"], "PROVED")
            self.assertIn("sum", cert["separate_checker"])        # the definition was certified too
        finally:
            shutil.rmtree(tmp)


class AgentTraps(unittest.TestCase):
    def test_effect_words_are_names(self):
        src = """
proved fn f(io: int, panic: int, bound: int, effects: int) -> int
  ensures result == io + panic + bound + effects + 1
{
  let depth: int = 1;
  let steps: int = depth;
  let leak: int = 0;
  let diverge: int = 0;
  return io + panic + bound + effects + steps + leak + diverge;
}
proved fn g(n: int) -> int
  requires n >= 0
  effects { steps <= n, panic }
  ensures result == n
{
  let i: int = 0;
  while i < n invariant 0 <= i && i <= n && steps == i decreases n - i { i = i + 1; }
  if i < 0 { panic("never"); }
  return i;
}
"""
        self.assertEqual(statuses(src, "f"), {"proved"})
        self.assertEqual(statuses(src, "g"), {"proved"})          # steps is still the ghost counter in g
        with self.assertRaises(YorError) as cm:
            parse("fn f() -> int { let result: int = 1; return result; }")
        self.assertIn("reserved word", str(cm.exception))

    def test_huge_allocation_is_not_a_crash(self):
        prog = parse("fn mk(n: int) -> int { let a: [int] = [0; n]; return len(a); }")
        with self.assertRaises(OutOfHeap):
            Interp(prog).call("mk", [10 ** 9])
        src = """
tested fn mk(cap: int) -> int
  requires cap >= 0 && cap <= 2000000000
  ensures result == cap
{
  let a: [int] = [0; cap];
  return len(a);
}
"""
        prog = parse(src)
        res = run_tests(prog, prog.fns["mk"], cases=100)
        self.assertIsNone(res["failure"])
        self.assertEqual(res["passed"], 100)
        self.assertGreater(res.get("too_big", 0), 0)

    def test_fuel_is_large_and_configurable(self):
        src = """
tested fn spin(n: int) -> int
  requires n == 120000
  ensures result == n
{
  let i: int = 0;
  while i < n decreases n - i { i = i + 1; }
  return i;
}
"""
        prog = parse(src)
        res = run_tests(prog, prog.fns["spin"], cases=3)
        self.assertEqual(res["passed"], 3, res)
        res = run_tests(prog, prog.fns["spin"], cases=3, fuel=10_000, max_attempts=20)
        self.assertEqual(res["passed"], 0)
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "spin.yor")
            with open(path, "w") as fh:
                fh.write(src)
            env = dict(os.environ, PYTHONPATH=ROOT)
            r = subprocess.run([sys.executable, "-m", "yorc", "test", path, "spin", "--cases", "2", "--fuel", "1000"],
                               cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
            self.assertIn("did not finish", r.stdout)
        finally:
            shutil.rmtree(tmp)

    def test_inputs_follow_requires_bounds(self):
        src = """
tested fn mid(x: int, y: int) -> int
  requires 1000 <= x && x <= 1010 && x < y && y <= 1020
  ensures result >= 1000
{
  return x;
}
tested fn same(a: [int], b: [int], n: int) -> int
  requires len(a) == len(b) && len(a) >= 3 && n == len(a)
  ensures result == n
{
  return len(b);
}
"""
        rep = gates.check(parse(src), "b", cases=100, mutants=False, proofs=False)
        self.assertEqual(rep["functions"]["mid"]["verdict"], "TESTED")
        self.assertEqual(rep["functions"]["same"]["verdict"], "TESTED")

    def test_weak_verdict_says_how_to_fix(self):
        src = """
tested fn rare(x: int, y: int) -> int
  requires x * y == 391 && x > 1 && y > 1
  ensures result == x + y
{
  return x + y;
}
"""
        prog = parse(src)
        rep = gates.check(prog, "w", cases=50, mutants=False, proofs=False)
        self.assertEqual(rep["functions"]["rare"]["verdict"], "WEAK")
        [p] = report(prog, rep)["functions"][0]["problems"]
        self.assertEqual(p["kind"], "weak_tests")
        self.assertIn("requires", p["next_step"])

    def test_cvc5_unknown_does_not_block(self):
        vcs = [{"kind": "ensures", "line": 3, "smt": "(assert false)\n(check-sat)\n", "sha256": "x"}]
        with mock.patch.object(Y, "cvc5_answers", lambda texts, t: ["unknown"] * len(texts)), \
                mock.patch.object(Y, "z3_answer", lambda text, t: "unsat"):
            self.assertEqual(Y.close_all(vcs, {}, None, 1000)[0][0], "z3only")
        with mock.patch.object(Y, "cvc5_answers", lambda texts, t: ["sat"] * len(texts)), \
                mock.patch.object(Y, "z3_answer", lambda text, t: "unsat"):
            self.assertEqual(Y.close_all(vcs, {}, None, 1000)[0][0], "open")
        # done: listed for a human to look at, not blocking
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "max.yor")
            shutil.copy(os.path.join(EX, "max.yor"), path)
            with open(path) as fh:
                prog = parse(fh.read())
            ledger = gates.check(prog, path, cases=40)
            fake = {"problems": [], "functions": {"max": {"ok": True, "open": [], "vcs": 4, "proof": 0,
                                                         "solvers": 3, "z3_only": ["ensures (line 3)"]}}}
            with mock.patch("yorc.certify.independent_check", lambda *a, **k: fake):
                ok, lines, cert = gates.done(prog, path, ledger, pkg_root=ROOT)
            text = "\n".join(lines)
            self.assertTrue(ok, text)
            self.assertIn("cvc5 could not confirm ensures (line 3)", text)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
