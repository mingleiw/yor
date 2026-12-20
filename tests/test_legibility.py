"""Tests for the effect system and for `yor explain`: plain-English
contracts, smallest counterexamples, traces and checked invariant fixes."""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError               # noqa: E402
from yorc import gates, effects                      # noqa: E402
from yorc.explain import report, render, explain     # noqa: E402
from yorc.testing import run_tests                   # noqa: E402
from yorc.symexec import bounded_check               # noqa: E402

EX = os.path.join(ROOT, "examples")
I64_MIN = -(2 ** 63)


def load(name):
    with open(os.path.join(EX, name)) as fh:
        return parse(fh.read())


def problems(rep, fn=None):
    return [p for f in rep["functions"] for p in f["problems"] if fn is None or p["function"] == fn]


class EffectRows(unittest.TestCase):
    def test_effects_example_is_proved(self):
        prog = load("effects.yor")
        rep = gates.check(prog, "effects.yor", cases=60)
        verdicts = {n: e["verdict"] for n, e in rep["functions"].items()}
        self.assertEqual(set(verdicts.values()), {"PROVED"}, verdicts)
        self.assertEqual(rep["functions"]["show_digit"]["effects"]["row"], ["io", "panic"])
        self.assertEqual(rep["functions"]["countdown"]["effects"]["row"], ["steps <= n"])
        # panic in the row: runtime checks are where it may stop, not obligations
        stops = [o for o in rep["functions"]["quotient"]["abort_points"] if o["status"] == "failed"]
        self.assertTrue(stops and stops[0]["kind"] == "no division by zero")

    def test_old_spellings_mean_the_same_row(self):
        a = parse("fn f(x: int) io bound steps <= 3 { print(x); }").fns["f"]
        b = parse("fn f(x: int) effects { io, steps <= 3 } { print(x); }").fns["f"]
        self.assertEqual(effects.row(a), ["io", "panic", "diverge", "steps <= 3"])   # a draft may panic and diverge
        # nothing in a draft is checked, so even a stated row includes panic and diverge
        self.assertEqual(effects.row(b), ["io", "panic", "diverge", "steps <= 3"])
        c = parse("tested fn f(x: int) effects { io, steps <= 3 } { print(x); }").fns["f"]
        self.assertEqual(effects.row(c), ["io", "steps <= 3"])                      # checked claims: exactly the row

    def test_claim_sets_the_default_row(self):
        prog = parse("fn d(x: int) -> int { return x; }\n"
                     "tested fn t(x: int) -> int { return x; }\n"
                     "proved fn p(x: int) -> int { return x; }")
        self.assertEqual(effects.row(prog.fns["d"]), ["panic", "diverge"])
        self.assertEqual(effects.row(prog.fns["t"]), [])
        self.assertEqual(effects.row(prog.fns["p"]), [])

    def test_unknown_or_repeated_effect(self):
        with self.assertRaises(YorError) as cm:
            parse("proved fn f(x: int) -> int effects { io, nope } { return x; }")
        self.assertIn("unknown effect 'nope'", str(cm.exception))
        with self.assertRaises(YorError):
            parse("proved fn f(x: int) -> int effects { panic, panic } { return x; }")

    def test_caller_must_allow_callee_panic(self):
        src = ('trusted "platform parser" fn p(c: int) -> int effects { panic } { return c; }\n'
               'proved fn q(c: int) -> int { return p(c); }')
        with self.assertRaises(YorError) as cm:
            parse(src)
        self.assertIn("may stop the program early", str(cm.exception))
        parse(src.replace("proved fn q(c: int) -> int", "proved fn q(c: int) -> int effects { panic }"))

    def test_caller_must_allow_callee_diverge(self):
        src = ('trusted "server loop" fn serve(n: int) -> int effects { diverge } { return n; }\n'
               'proved fn main2(n: int) -> int { return serve(n); }')
        with self.assertRaises(YorError) as cm:
            parse(src)
        self.assertIn("may run forever", str(cm.exception))

    def test_panic_statement_needs_the_effect_outside_proofs(self):
        with self.assertRaises(YorError) as cm:
            parse('tested fn t(x: int) -> int { if x < 0 { panic("neg"); } return x; }')
        self.assertIn("effects don't include panic", str(cm.exception))

    def test_proved_panic_must_be_unreachable_without_the_effect(self):
        prog = parse('proved fn t(x: int) -> int requires x >= 0 { if x < 0 { panic("neg"); } return x; }')
        rep = gates.check(prog, "t", cases=20, mutants=False)
        self.assertEqual(rep["functions"]["t"]["verdict"], "PROVED")
        prog = parse('proved fn t(x: int) -> int { if x < 0 { panic("neg"); } return x; }')
        rep = gates.check(prog, "t", cases=20, mutants=False)
        self.assertEqual(rep["functions"]["t"]["verdict"], "FAILED")
        self.assertIn("panic is unreachable", [o["kind"] for o in rep["functions"]["t"]["obligations"]
                                               if o["status"] == "failed"])

    def test_diverge_drops_the_termination_proof(self):
        loop = "{ let i: int = n; while i != 0 { i = i - 1; } return i; }"
        with self.assertRaises(YorError):
            parse("proved fn f(n: int) -> int ensures result == 0 " + loop)
        prog = parse("proved fn f(n: int) -> int effects { diverge } ensures result == 0 " + loop)
        rep = gates.check(prog, "f", cases=20, mutants=False)
        self.assertEqual(rep["functions"]["f"]["verdict"], "PROVED")

    def test_leak_is_allowed_and_propagates(self):
        k = 'proved fn k(s: secret i64) -> int effects { leak } { if s > 0 { return 1; } return 0; }\n'
        with self.assertRaises(YorError):
            parse(k.replace(" effects { leak }", ""))           # branching on a secret without leak
        parse(k)
        with self.assertRaises(YorError) as cm:
            parse(k + "proved fn m(s: secret i64) -> int { return k(s); }")
        self.assertIn("whose effects include leak", str(cm.exception))
        parse(k + "proved fn m(s: secret i64) -> int effects { leak } { return k(s); }")

    def test_allowed_stops_are_not_test_failures(self):
        prog = load("effects.yor")
        t = run_tests(prog, prog.fns["digit_value"], cases=50)
        self.assertIsNone(t["failure"])
        self.assertGreater(t["stopped"], 0)

    def test_bounded_recheck_respects_panic(self):
        prog = load("effects.yor")
        self.assertEqual(bounded_check(prog, prog.fns["quotient"])[0], "holds")
        self.assertEqual(bounded_check(prog, prog.fns["digit_value"])[0], "holds")


class ExplainContracts(unittest.TestCase):
    def test_plain_english_contracts(self):
        text = explain(load("loops.yor"))
        self.assertIn("for every index k of a, a[k] is at most m", text)
        self.assertIn("where sorted(a) means: for every index i of a", text)
        self.assertIn("the result is at least -1", text)
        self.assertIn("triangle(n: int) -> int is a definition used by contracts: it equals", text)
        self.assertIn("Effects: It may print.", text)

    def test_effects_in_english(self):
        text = explain(load("effects.yor"))
        self.assertIn("It may stop the program early", text)
        self.assertIn("It may run forever.", text)
        self.assertIn("It may reveal s through its timing or memory accesses", text)
        self.assertIn("It takes at most n steps", text)


class ExplainFailures(unittest.TestCase):
    def test_overflow_gets_smallest_input_and_trace(self):
        rep = report(load("overflow.yor"), suggest=False)
        [p] = problems(rep, "abs64_buggy")
        self.assertEqual(p["kind"], "overflow")
        self.assertEqual(p["input"], {"x": I64_MIN})
        self.assertTrue(p["reproduced"])
        self.assertTrue(p["trace"][-1]["note"].startswith("stops here: i64 overflow"))

    def test_proof_gap_gets_a_checked_invariant(self):
        rep = report(load("weak_invariant.yor"))
        [p] = problems(rep)
        self.assertFalse(p["reproduced"])
        self.assertEqual(p["input"], {"n": 0})
        self.assertIn("keeps the promise", p["what_happens"])
        self.assertEqual(p["suggested_fix"]["invariants"], ["i <= n"])
        self.assertTrue(p["suggested_fix"]["checked"])

    def test_invariant_search_uses_definitions(self):
        rep = report(load("needs_invariant.yor"))
        [p] = problems(rep, "sum_to")
        self.assertEqual(p["suggested_fix"]["invariants"], ["s == triangle(i)"])
        # and it really closes the proof
        with open(os.path.join(EX, "needs_invariant.yor")) as fh:
            src = fh.read().replace("invariant i <= n", "invariant i <= n\n    invariant s == triangle(i)")
        r2 = gates.check(parse(src), "x", cases=20, mutants=False)
        self.assertEqual(r2["functions"]["sum_to"]["verdict"], "PROVED")

    def test_invariant_search_scans_the_ensures_quantifiers(self):
        rep = report(load("needs_invariant.yor"), only="last_index_of")
        ps = problems(rep)
        self.assertTrue(ps)
        for p in ps:
            self.assertEqual(p["suggested_fix"]["invariants"], ["forall k in i..len(a): a[k] != x"])

    def test_one_root_cause_is_reported_once(self):
        rep = report(load("bugs.yor"), suggest=False)
        ps = problems(rep, "find_max")
        self.assertEqual(len(ps), 1)
        self.assertEqual(ps[0]["input"], {"a": [0]})
        self.assertTrue(ps[0]["also_breaks"])

    def test_test_failures_are_shrunk(self):
        rep = report(load("bugs.yor"), suggest=False)
        [p] = problems(rep, "midpoint")
        self.assertEqual(p["input"], {"lo": 0, "hi": 0})
        self.assertIn("result = 1", p["what_happens"])

    def test_contract_gaps_are_grouped_with_the_real_behavior(self):
        prog = load("misleading.yor")
        led = gates.check(prog, "misleading.yor", cases=40)
        rep = report(prog, led)
        kinds = [(p["function"], p["kind"]) for p in problems(rep)]
        self.assertIn(("vacuous", "vacuous"), kinds)
        self.assertIn(("says_nothing", "promises_nothing"), kinds)
        [gap] = [p for p in problems(rep) if p["kind"] == "contract_gap"]
        self.assertEqual(gap["function"], "double_weak")
        self.assertIn("your code returns 2 there", gap["changes"][0]["text"])

    def test_cli_json_is_stable(self):
        out = subprocess.run([sys.executable, "-m", "yorc", "explain", "examples/weak_invariant.yor", "--json"],
                             cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)          # problems found
        data = json.loads(out.stdout)
        p = data["functions"][0]["problems"][0]
        for key in ("function", "kind", "line", "summary", "input", "what_happens", "next_step",
                    "suggested_fix", "reproduced"):
            self.assertIn(key, p)
        self.assertEqual(data["functions"][0]["requires"][0]["english"], "n is at least 0")

    def test_clean_program_reports_no_problems(self):
        rep = report(load("max.yor"), suggest=False)
        self.assertEqual(rep["problems"], 0)
        self.assertIn("No problems found", render(rep))


if __name__ == "__main__":
    unittest.main()
