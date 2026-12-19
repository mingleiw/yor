"""Tests for the work that closed the 'What yor does not prove' list:
well-defined contracts, mutual recursion, resource bounds, constant time,
cvc5 and bounded cross-checks, equivalent mutants, and the x86-64 compiler
with translation validation."""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError               # noqa: E402
from yorc.interp import Interp, Violation            # noqa: E402
from yorc import gates                               # noqa: E402
from yorc.symexec import bounded_check, equivalent   # noqa: E402
from yorc.mutate import _sites, _apply               # noqa: E402
from yorc.compile import Gen                          # noqa: E402
from yorc.x86check import validate                    # noqa: E402

EX = os.path.join(ROOT, "examples")


def load(name):
    with open(os.path.join(EX, name)) as fh:
        return parse(fh.read())


def check(name, **kw):
    prog = load(name)
    rep = gates.check(prog, name, cases=40, **kw)
    return prog, rep, {n: e["verdict"] for n, e in rep["functions"].items()}


def failed_kinds(rep, fn):
    return [o["kind"] for o in rep["functions"][fn]["obligations"] if o["status"] == "failed"]


class Corners(unittest.TestCase):
    def test_contracts_must_be_well_defined(self):
        _, rep, v = check("corners.yor", mutants=False)
        self.assertEqual(v["ratio_buggy"], "FAILED")
        self.assertIn("ensures is well-defined: no division by zero", failed_kinds(rep, "ratio_buggy"))
        self.assertIn("requires is well-defined: index in bounds", failed_kinds(rep, "first_positive_buggy"))
        self.assertIn("ensures is well-defined: index in bounds", failed_kinds(rep, "uses_at_buggy"))
        self.assertEqual(v["ratio"], "PROVED")
        self.assertEqual(v["first_positive"], "PROVED")

    def test_mutual_recursion_is_proved(self):
        _, _, v = check("corners.yor", mutants=False)
        self.assertEqual(v["is_even"], "PROVED")
        self.assertEqual(v["is_odd"], "PROVED")

    def test_mutual_recursion_needs_measures(self):
        src = """
        proved fn f(n: int) -> int requires n >= 0 decreases n { if n == 0 { return 0; } return g(n - 1); }
        proved fn g(n: int) -> int requires n >= 0 { if n == 0 { return 0; } return f(n - 1); }
        """
        with self.assertRaises(YorError):
            parse(src)


class Resources(unittest.TestCase):
    def test_steps_and_depth_bounds(self):
        _, rep, v = check("resources.yor", mutants=False)
        for n in ("sum_to", "pow2", "pairs", "main"):
            self.assertEqual(v[n], "PROVED", n)
        self.assertEqual(v["pairs_buggy"], "FAILED")
        self.assertIn("steps bound", failed_kinds(rep, "pairs_buggy"))

    def test_bounds_run_too(self):
        with self.assertRaises(Violation) as cm:
            Interp(load("resources.yor")).call("pairs_buggy", [3])
        self.assertEqual(cm.exception.kind, "steps bound")


class ConstantTime(unittest.TestCase):
    def test_branch_on_secret_rejected(self):
        with self.assertRaises(YorError) as cm:
            load("secret_error.yor")
        self.assertIn("branches on a secret", str(cm.exception))

    def test_secret_index_rejected(self):
        with self.assertRaises(YorError) as cm:
            load("secret_error2.yor")
        self.assertIn("indexes an array with a secret", str(cm.exception))

    def test_secret_division_rejected(self):
        with self.assertRaises(YorError):
            parse("fn f(k: secret int, n: int) -> int requires n != 0 { return k / n; }")

    def test_secret_flows_through_lets(self):
        with self.assertRaises(YorError):
            parse("fn f(k: secret int) -> int { let t: int = k + 1; if t > 0 { return 1; } return 0; }")

    def test_constant_time_code_passes(self):
        _, _, v = check("secret.yor", mutants=False)
        self.assertEqual(v, {"ct_select": "PROVED", "ct_equal": "PROVED"})


class CrossChecks(unittest.TestCase):
    def test_cvc5_agrees_on_every_obligation(self):
        _, rep, _ = check("loops.yor", mutants=False)
        for name in ("sum_to", "array_max", "binary_search"):
            obs = rep["functions"][name]["obligations"]
            self.assertTrue(all(o["cvc5"] == "unsat" for o in obs), name)

    def test_bounded_recheck_is_independent_and_can_fail(self):
        prog = load("overflow.yor")
        self.assertEqual(bounded_check(prog, prog.fns["abs64_buggy"]), ("fails", {"x": -(2 ** 63)}))
        self.assertEqual(bounded_check(prog, prog.fns["abs64"])[0], "holds")

    def test_equivalent_mutant_is_recognized(self):
        prog = load("max.yor")
        fn = prog.fns["max"]
        res = {site[3]: equivalent(prog, fn, fn.body, _apply(fn.body, site))[0] for site in _sites(fn.body)}
        self.assertEqual(res["line 6: `<` -> `<=` in `x < y`"], "equivalent")
        self.assertEqual(res["line 6: `return y` -> `return 0`"], "different")

    def test_gap_comes_with_an_input(self):
        _, rep, _ = check("misleading.yor")
        muts = rep["functions"]["double_weak"]["strength"]["mutants"]
        self.assertTrue(all(m["equivalence"] == "different" and "differs_on" in m for m in muts))


class Compiler(unittest.TestCase):
    def test_validates_all_functions(self):
        prog = load("compiled.yor")
        from yorc.compile import compile_program
        asm, names = compile_program(prog)
        rep = validate(prog, asm, names)
        self.assertTrue(all(r["verdict"] == "VALIDATED" for r in rep.values()), rep)

    def test_catches_a_wrong_comparison(self):
        prog = load("compiled.yor")
        asm = Gen(prog).program(["clamp"])
        bad = asm.replace("setl al", "setle al", 1)
        rep = validate(prog, bad, ["clamp"])
        self.assertEqual(rep["clamp"]["verdict"], "MISMATCH")

    def test_catches_a_missing_overflow_check(self):
        prog = parse("proved fn add(x: int, y: int) -> int ensures result == x + y { return x + y; }")
        asm = Gen(prog).program(["add"])
        bad = asm.replace("jo yor_trap", "cmp rax, rax", 1)
        self.assertEqual(validate(prog, bad, ["add"])["add"]["verdict"], "MISMATCH")
        self.assertEqual(validate(prog, asm, ["add"])["add"]["verdict"], "VALIDATED")

    def test_catches_a_loop_that_runs_too_long(self):
        prog = load("compiled.yor")
        asm = Gen(prog).program(["sum_to"])
        i = asm.index("yor_sum_to:")
        j = asm.index("add rax, rcx", i)
        bad = asm[:j] + "sub rax, rcx" + asm[j + len("add rax, rcx"):]
        rep = validate(prog, bad, ["sum_to"])
        self.assertEqual(rep["sum_to"]["verdict"], "MISMATCH")

    def test_machine_level_secret_branch(self):
        prog = load("secret.yor")
        asm = Gen(prog).program(["ct_equal"])
        self.assertEqual(validate(prog, asm, ["ct_equal"])["ct_equal"]["verdict"], "VALIDATED")
        i = asm.index("yor_ct_equal:")
        j = asm.index("mov rax, qword ptr [rbp+", i)
        k = asm.index("\n", j)
        bad = asm[:k] + "\n    test rax, rax\n    jz .Lprobe\n.Lprobe:" + asm[k:]
        rep = validate(prog, bad, ["ct_equal"])["ct_equal"]
        self.assertEqual(rep["verdict"], "MISMATCH")
        self.assertTrue(rep["secret_branches"])


class Build(unittest.TestCase):
    def test_build_needs_done(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "compiled.yor")
            shutil.copy(os.path.join(EX, "compiled.yor"), path)
            from yorc.build import build
            with open(path) as fh:
                prog = parse(fh.read())
            ok, lines, _ = build(prog, path)
            self.assertFalse(ok)
            self.assertIn("no current `yor done` certificate", lines[0])
        finally:
            shutil.rmtree(tmp)

    def test_full_build_runs_on_the_cpu(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "compiled.yor")
            shutil.copy(os.path.join(EX, "compiled.yor"), path)
            with open(path) as fh:
                prog = parse(fh.read())
            ledger = gates.check(prog, path, cases=40)
            ok, text, cert = gates.done(prog, path, ledger, pkg_root=ROOT)
            self.assertTrue(ok, "\n".join(text))
            with open(os.path.splitext(path)[0] + ".done.json", "w") as fh:
                json.dump(cert, fh)
            from yorc.build import build
            ok, lines, bcert = build(prog, path)
            self.assertTrue(ok, "\n".join(lines))
            self.assertTrue(bcert["main_run"]["agree"])
            self.assertEqual(bcert["main_run"]["machine"], ["9", "100", "2", "5050", "true", "true"])
            self.assertTrue(all(r["agree"] == r["cases"] for r in bcert["differential"].values()))
            self.assertGreater(sum(r["caught"] for r in bcert["validator_self_test"]), 0)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
