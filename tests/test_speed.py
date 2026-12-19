"""Tests for the speed work: the compiled interpreter agrees with the
reference tree-walker, and incremental checking reuses exactly the evidence
whose inputs did not change, never changes a verdict, and never reaches the
fresh verifier in `yor done`."""
import argparse
import io
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError                                  # noqa: E402
from yorc.interp import Interp, TreeInterp, Violation, OutOfFuel        # noqa: E402
from yorc.testing import gen_value                                     # noqa: E402
from yorc.cache import Cache                                           # noqa: E402
from yorc import gates                                                 # noqa: E402

EX = os.path.join(ROOT, "examples")


def read(path):
    with open(path) as fh:
        return fh.read()


def outcome(cls, prog, name, args, fuel):
    it = cls(prog, fuel=fuel)
    try:
        r = ("ok", it.call(name, args))
    except Violation as v:
        r = ("violation", v.kind, v.fn, v.line, v.msg)
    except OutOfFuel as o:
        r = ("fuel", str(o))
    except RecursionError:
        r = ("recursion",)
    return r, it.out, it.fuel, it.steps, it.deep


class CompiledInterpreter(unittest.TestCase):
    def test_agrees_with_tree_walker_on_every_example(self):
        n = 0
        for f in sorted(os.listdir(EX)):
            if not f.endswith(".yor"):
                continue
            try:
                prog = parse(read(os.path.join(EX, f)))
            except YorError:
                continue
            for name, fn in prog.fns.items():
                if fn.status == "pure":
                    continue
                rng = random.Random(f"{f}:{name}")
                for _ in range(40):
                    args = [gen_value(rng, t, prog.structs) for _, t in fn.params]
                    for fuel in (3_000, 50_000):
                        a = outcome(TreeInterp, prog, name, args, fuel)
                        b = outcome(Interp, prog, name, args, fuel)
                        self.assertEqual(a, b, f"{f} {name}{tuple(args)} fuel {fuel}")
                        n += 1
        self.assertGreater(n, 500)

    def test_copied_bodies_compile_anew(self):
        # mutants deep-copy a body and edit the copy: the copy must not run the original
        import copy
        prog = parse("fn f(x: int) -> int { return x + 1; }\n")
        fn = prog.fns["f"]
        self.assertEqual(Interp(prog).call("f", [1]), 2)
        body = copy.deepcopy(fn.body)
        body[0].value.op = "-"
        fn.body = body
        self.assertEqual(Interp(prog).call("f", [1]), 0)


SRC = """\
proved fn inc(x: int) -> int
  ensures result == x + 1
{
  return x + 1;
}

proved fn twice(x: int) -> int
  ensures result == x + 2
{
  return inc(inc(x));
}

proved fn other(a: int, b: int) -> int
  ensures result >= a && result >= b
{
  if a < b { return b; }
  return a;
}
"""


class Incremental(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "p.yor")
        self.cdir = os.path.join(self.dir, "cache")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def cache(self, **opts):
        o = {"timeout_ms": 5000, "cases": 40, "mutants": True}
        o.update(opts)
        return Cache(self.cdir, o, gates.tool_versions())

    def run_check(self, src, cache=None, jobs=1, cases=40):
        with open(self.path, "w") as fh:
            fh.write(src)
        return gates.check(parse(src), self.path, cases=cases, cache=cache, jobs=jobs)

    @staticmethod
    def strip(rep):
        rep = json.loads(json.dumps(rep))
        rep.pop("checked_at"), rep.pop("incremental")
        return rep

    def test_warm_run_reuses_everything_and_matches_cold(self):
        cold = self.run_check(SRC)
        self.run_check(SRC, self.cache())
        c = self.cache()
        warm = self.run_check(SRC, c)
        self.assertEqual(warm["incremental"]["functions_checked"], 0)
        self.assertEqual(c.hits, {"proof": 3, "tests": 3})
        self.assertEqual(self.strip(cold), self.strip(warm))

    def test_callee_body_edit_reruns_caller_tests_but_reuses_its_proof(self):
        self.run_check(SRC, self.cache())
        edited = SRC.replace("  return x + 1;", "  let y: int = x;\n  return y + 1;")
        c = self.cache()
        rep = self.run_check(edited, c)
        # inc: both halves new; twice: proof reused (it sees inc's contract only), tests re-run
        # (they run inc's body); other: untouched
        self.assertEqual(c.misses, {"proof": 1, "tests": 2})
        self.assertEqual(c.hits, {"proof": 2, "tests": 1})
        self.assertEqual(self.strip(rep), self.strip(self.run_check(edited)))

    def test_callee_contract_edit_reruns_caller_proof(self):
        self.run_check(SRC, self.cache())
        edited = SRC.replace("ensures result == x + 1", "ensures result > x")
        c = self.cache()
        rep = self.run_check(edited, c)
        self.assertEqual(c.misses, {"proof": 2, "tests": 2})
        self.assertEqual(rep["functions"]["twice"]["verdict"], "FAILED")   # inc's weaker contract no longer suffices
        self.assertEqual(rep["functions"]["other"]["verdict"], "PROVED")

    def test_moved_text_reuses_evidence_with_shifted_lines(self):
        bad = read(os.path.join(EX, "overflow.yor"))
        self.run_check(bad, self.cache())
        shifted = "// a comment\n\n// and another\n" + bad
        c = self.cache()
        warm = self.run_check(shifted, c)
        self.assertEqual(warm["incremental"]["functions_checked"], 0)
        cold = self.run_check(shifted)
        self.assertEqual(self.strip(warm), self.strip(cold))
        lines = [o["line"] for e in cold["functions"].values() for o in e.get("obligations", [])]
        self.assertTrue(lines and min(lines) > 3)

    def test_changed_options_are_not_reused(self):
        self.run_check(SRC, self.cache())
        c = self.cache(cases=41)
        self.run_check(SRC, c, cases=41)
        self.assertEqual(c.hits, {"proof": 0, "tests": 0})

    def test_parallel_check_matches_serial(self):
        src = read(os.path.join(EX, "compiled.yor"))
        a = self.run_check(src, jobs=1, cases=20)
        b = self.run_check(src, jobs=3, cases=20)
        self.assertEqual(self.strip(a), self.strip(b))

    def test_a_poisoned_cache_cannot_get_past_done(self):
        src = read(os.path.join(EX, "max.yor"))
        self.run_check(src, self.cache())
        # tamper with every stored proof: claim an obligation failed
        for root, _, files in os.walk(self.cdir):
            for f in files:
                p = os.path.join(root, f)
                rec = json.loads(read(p))
                if rec["kind"] == "proof":
                    rec["value"]["obligations"][0]["status"] = "failed"
                    rec["value"]["obligations"][0]["counterexample"] = {"x": 0, "y": 0}
                    rec["value"]["obligations"][0]["state"] = {}
                    with open(p, "w") as fh:
                        json.dump(rec, fh)
        ledger = self.run_check(src, self.cache())
        self.assertEqual(ledger["functions"]["max"]["verdict"], "FAILED")     # the cache was believed...
        ok, lines, _ = gates.done(parse(src), self.path, ledger, jobs=1)
        self.assertFalse(ok)                                                  # ...but done re-derived it cold
        self.assertIn("the fresh verifier says PROVED", "\n".join(lines))

    def test_watch_prints_a_verdict(self):
        from yorc.watch import watch
        with open(self.path, "w") as fh:
            fh.write(SRC)
        args = argparse.Namespace(file=self.path, timeout_ms=5000, cases=20, no_mutants=False,
                                  cache_dir=self.cdir, jobs=1, interval=0.01, max_runs=1)
        out = io.StringIO()
        self.assertEqual(watch(args, out), 0)
        self.assertIn("all claims backed", out.getvalue())
        self.assertIn("save to verdict", out.getvalue())


if __name__ == "__main__":
    unittest.main()
