"""End-to-end tests for yorc. Run from the repo root:
    python3 -m unittest discover -s tests -v
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError          # noqa: E402
from yorc.interp import Interp, Violation       # noqa: E402
from yorc import gates                           # noqa: E402
from yorc.explain import explain                 # noqa: E402

EX = os.path.join(ROOT, "examples")


def load(name):
    with open(os.path.join(EX, name)) as fh:
        return parse(fh.read())


def verdicts(name, **kw):
    prog = load(name)
    rep = gates.check(prog, name, cases=60, **kw)
    return {n: e["verdict"] for n, e in rep["functions"].items()}, rep


class FrontEnd(unittest.TestCase):
    def test_claim_cannot_outrank_callee(self):
        with self.assertRaises(YorError) as cm:
            load("claim_error.yor")
        self.assertIn("can't be stronger than what it rests on", str(cm.exception))

    def test_io_is_an_effect(self):
        with self.assertRaises(YorError) as cm:
            load("effect_error.yor")
        self.assertIn("isn't marked io", str(cm.exception))

    def test_trusted_needs_a_reason(self):
        with self.assertRaises(YorError):
            parse('trusted fn f(x: int) -> int { return x; }')

    def test_proved_loop_needs_decreases(self):
        src = "proved fn f(n: int) -> int requires n >= 0 { let i: int = 0; while i < n { i = i + 1; } return i; }"
        with self.assertRaises(YorError):
            parse(src)

    def test_quantifiers_stay_out_of_code(self):
        with self.assertRaises(YorError):
            parse("fn f(a: [int]) -> bool { return forall i in 0..len(a): a[i] > 0; }")


class Interpreter(unittest.TestCase):
    def test_runs_main(self):
        it = Interp(load("loops.yor"))
        it.call("main", [])
        self.assertEqual(it.out, ["55", "9", "3", "-1"])

    def test_contracts_run(self):
        with self.assertRaises(Violation) as cm:
            Interp(load("refuted_assumption.yor")).call("halve", [7])
        self.assertEqual(cm.exception.kind, "postcondition")


class Verdicts(unittest.TestCase):
    def test_max(self):
        v, rep = verdicts("max.yor")
        self.assertEqual(v["max"], "PROVED")
        muts = rep["functions"]["max"]["strength"]["mutants"]
        self.assertTrue(any("ensures" in m["killed_by"] for m in muts))

    def test_loops_all_proved(self):
        v, _ = verdicts("loops.yor")
        for name in ("sum_to", "array_max", "binary_search", "main"):
            self.assertEqual(v[name], "PROVED", name)

    def test_overflow_found_and_confirmed(self):
        v, rep = verdicts("overflow.yor")
        self.assertEqual(v["abs64_buggy"], "FAILED")
        self.assertEqual(v["abs64"], "PROVED")
        bad = [o for o in rep["functions"]["abs64_buggy"]["obligations"] if o["status"] == "failed"]
        self.assertEqual(bad[0]["kind"], "no i64 overflow")
        self.assertEqual(bad[0]["counterexample"], {"x": -(2 ** 63)})
        self.assertTrue(bad[0]["replay"]["reproduced"])

    def test_weak_invariant_is_not_reproduced(self):
        v, rep = verdicts("weak_invariant.yor")
        self.assertEqual(v["count_up"], "FAILED")
        bad = [o for o in rep["functions"]["count_up"]["obligations"] if o["status"] == "failed"]
        self.assertFalse(bad[0]["replay"]["reproduced"])

    def test_misleading_contracts(self):
        v, rep = verdicts("misleading.yor")
        self.assertEqual(v["vacuous"], "VACUOUS")
        self.assertEqual(rep["functions"]["says_nothing"]["strength"]["ensures_trivial"], "yes")
        muts = rep["functions"]["double_weak"]["strength"]["mutants"]
        self.assertTrue(all(m["verdict"] == "survived" for m in muts))

    def test_refuted_assumption(self):
        v, _ = verdicts("refuted_assumption.yor")
        self.assertEqual(v["halve"], "ASSUMPTION REFUTED")

    def test_adoption_levels(self):
        v, rep = verdicts("adoption.yor")
        self.assertEqual(v, {"isqrt": "ASSUMED", "roomy_side": "PROVED", "clamp": "TESTED", "describe": "DRAFT"})
        self.assertEqual(rep["functions"]["roomy_side"]["assumptions"], ["isqrt"])


class DoneGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def prep(self, name):
        path = os.path.join(self.tmp, name)
        shutil.copy(os.path.join(EX, name), path)
        with open(path) as fh:
            prog = parse(fh.read())
        ledger = gates.check(prog, path, cases=60)
        return path, prog, ledger

    def done(self, path, prog, ledger, **kw):
        ok, lines, cert = gates.done(prog, path, ledger, pkg_root=ROOT, **kw)
        return ok, "\n".join(lines), cert

    def test_done_on_proved_program(self):
        path, prog, ledger = self.prep("max.yor")
        ok, text, cert = self.done(path, prog, ledger)
        self.assertTrue(ok, text)
        self.assertEqual(cert["verdicts"], {"max": "PROVED"})

    def test_refuses_without_ledger(self):
        path, prog, _ = self.prep("max.yor")
        ok, text, _ = self.done(path, prog, None)
        self.assertFalse(ok)

    def test_refuses_stale_ledger(self):
        path, prog, ledger = self.prep("max.yor")
        with open(path, "a") as fh:
            fh.write("\n// edited\n")
        with open(path) as fh:
            prog2 = parse(fh.read())
        ok, text, _ = self.done(path, prog2, ledger)
        self.assertFalse(ok)
        self.assertIn("stale", text)

    def test_refuses_tampered_verdict(self):
        path, prog, ledger = self.prep("max.yor")
        ledger["functions"]["max"]["verdict"] = "TESTED"
        ok, text, _ = self.done(path, prog, ledger)
        self.assertFalse(ok)
        self.assertIn("fresh verifier says PROVED", text)

    def test_refuses_broken_body_behind_patched_ledger(self):
        path, prog, ledger = self.prep("max.yor")
        with open(path) as fh:
            src = fh.read().replace("return y;", "return x;", 1)
        with open(path, "w") as fh:
            fh.write(src)
        ledger["source_sha256"] = hashlib.sha256(src.encode()).hexdigest()
        ok, text, _ = self.done(path, parse(src), ledger)
        self.assertFalse(ok)
        self.assertIn("has a claim that failed", text)

    def test_refuses_drafts_and_tested(self):
        path, prog, ledger = self.prep("adoption.yor")
        ok, text, _ = self.done(path, prog, ledger)
        self.assertFalse(ok)
        self.assertIn("describe is a draft", text)
        self.assertIn("clamp is only tested", text)
        ok2, text2, _ = self.done(path, prog, ledger, allow_tested=True)
        self.assertFalse(ok2)
        self.assertNotIn("clamp is only tested", text2)

    def test_refuses_contracts_that_promise_nothing(self):
        path, prog, ledger = self.prep("misleading.yor")
        ok, text, _ = self.done(path, prog, ledger)
        self.assertFalse(ok)
        self.assertIn("vacuous has a requires that no input can meet", text)
        self.assertIn("holds for any result", text)
        self.assertIn("double_weak: no broken version of the body ever failed its ensures", text)


class Explain(unittest.TestCase):
    def test_plain_english(self):
        text = explain(load("loops.yor"))
        self.assertIn("for every k from 0 up to but not including the length of a", text)
        self.assertIn("Callers must make sure that", text)


if __name__ == "__main__":
    unittest.main()
