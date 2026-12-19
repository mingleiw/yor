"""Where the four parts meet: panic in the checked compiler, the separate
checker and the effects clause, the cache and the effects clause, and
cvc5 on array literals."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
EX = os.path.join(ROOT, "examples")

from yorc.lang import parse                               # noqa: E402
from yorc.compile import compile_program                  # noqa: E402
from yorc.x86check import validate                        # noqa: E402
from yorc import gates                                    # noqa: E402
from yorc.cache import Cache                              # noqa: E402

_spec = importlib.util.spec_from_file_location("yorcert_t", os.path.join(ROOT, "yorcert", "yorcert.py"))
Y = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Y)


def yor(*args, cwd=None):
    return subprocess.run([sys.executable, "-m", "yorc", *args], cwd=cwd or ROOT, capture_output=True, text=True,
                          env=dict(os.environ, PYTHONPATH=ROOT), timeout=900)


STOPS = """
proved fn digit_value(c: int) -> int
  effects { panic }
  ensures 48 <= c && c <= 57 && result == c - 48
{
  if c < 48 || c > 57 { panic("not a digit"); }
  return c - 48;
}

proved fn checked_div(a: int, b: int) -> int
  effects { panic }
  ensures b > 0 && result == a / b
{
  assert b > 0;
  return a / b;
}

proved fn main()
  effects { io, panic }
{
  print(checked_div(9, 3));
  print(digit_value(55));
  print(digit_value(5));
  print(1);
}
"""


class PanicCompiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_panic_and_runtime_asserts_validate(self):
        prog = parse(STOPS)
        asm, names = compile_program(prog)
        self.assertIn("jmp yor_panic", asm)
        val = validate(prog, asm, names)
        for n in ("digit_value", "checked_div", "main"):
            self.assertEqual(val[n]["verdict"], "VALIDATED", (n, val[n]["problems"]))

    def test_dropping_a_panic_or_an_assert_check_is_caught(self):
        prog = parse(STOPS)
        asm, names = compile_program(prog)
        for old, new, fn in (("jmp yor_panic", "cmp rax, rax", "digit_value"),
                             ("test rax, rax\n    jz yor_trap", "test rax, rax", "checked_div")):
            self.assertIn(old, asm)
            bad = asm.replace(old, new, 1)
            val = validate(prog, bad, names)
            self.assertNotEqual(val[fn]["verdict"], "VALIDATED", (old, fn))

    def test_a_panic_where_the_source_goes_on_is_caught(self):
        prog = parse(STOPS)
        asm, names = compile_program(prog)
        # make checked_div stop on every input: the source returns on b > 0
        bad = asm.replace("test rax, rax\n    jz yor_trap", "test rax, rax\n    jmp yor_panic", 1)
        val = validate(prog, bad, names)
        self.assertNotEqual(val["checked_div"]["verdict"], "VALIDATED")

    def test_binary_stops_with_exit_72_where_main_panics(self):
        path = os.path.join(self.tmp, "stops.yor")
        with open(path, "w") as fh:
            fh.write(STOPS)
        self.assertEqual(yor("check", path).returncode, 0)
        done = yor("done", path)
        self.assertEqual(done.returncode, 0, done.stdout)
        r = yor("build", path)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("main's binary printed 2 lines, the same as the interpreter", r.stdout)
        exe = os.path.join(self.tmp, "stops.bin")
        p = subprocess.run([exe], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (72, "3\n7\n"))

    def test_stops_example_builds(self):
        tmp = os.path.join(self.tmp, "stops.yor")
        shutil.copy(os.path.join(EX, "stops.yor"), tmp)
        for cmd in ("check", "done", "build"):
            r = yor(cmd, tmp)
            self.assertEqual(r.returncode, 0, (cmd, r.stdout[-2000:]))
        self.assertIn("inputs where it stops early, stopped the same way", r.stdout)


class CheckerReadsEffects(unittest.TestCase):
    def test_panic_row_turns_checks_into_stops(self):
        vcs = Y.all_vcs(STOPS)
        kinds = [v["kind"] for v in vcs["checked_div"]]
        self.assertNotIn("assert", kinds)
        self.assertNotIn("no division by zero", kinds)

    def test_without_panic_the_check_is_a_condition(self):
        src = STOPS.replace("  effects { panic }\n  ensures b > 0", "  ensures b > 0").replace(
            "proved fn main()\n  effects { io, panic }", "proved fn main()\n  effects { io, panic }")
        kinds = [v["kind"] for v in Y.all_vcs(src)["checked_div"]]
        self.assertIn("assert", kinds)

    def test_unreachable_panic_is_a_condition(self):
        src = STOPS.replace("  effects { panic }\n  ensures 48 <= c", "  requires 48 <= c && c <= 57\n  ensures 48 <= c")
        kinds = [v["kind"] for v in Y.all_vcs(src)["digit_value"]]
        self.assertIn("panic is unreachable", kinds)

    def test_caller_must_list_callee_panic(self):
        src = STOPS.replace("proved fn main()\n  effects { io, panic }", "proved fn main()\n  effects { io }")
        with self.assertRaises(Y.Reject):
            Y.all_vcs(src)

    def test_diverge_needs_no_measure(self):
        with open(os.path.join(EX, "effects.yor")) as fh:
            vcs = Y.all_vcs(fh.read())
        self.assertIn("collatz_steps", vcs)
        self.assertFalse(any("measure" in v["kind"] for v in vcs["collatz_steps"]))


class CacheAndEffects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def cache(self):
        return Cache(os.path.join(self.tmp, "c"), {"timeout_ms": 5000, "cases": 20, "mutants": False},
                     gates.tool_versions())

    def test_key_changes_with_the_effect_row(self):
        from yorc.cache import effect_rows, _key
        a, b = parse(STOPS), parse(STOPS.replace("effects { io, panic }", "effects { panic, io }"))
        self.assertEqual(effect_rows(a, {"main": ""}), effect_rows(b, {"main": ""}))
        self.assertEqual(effect_rows(a, {"main": ""})["main"], ["io", "panic"])
        deps = {"f": "same text"}
        self.assertNotEqual(_key("proof", "f", deps, {}, {}, {"f": ["panic"]}),
                            _key("proof", "f", deps, {}, {}, {"f": []}))

    def test_dropping_panic_from_a_row_is_not_reused(self):
        src = """
proved fn half(x: int) -> int
  effects { panic }
  ensures result == x / 2
{
  return x / 2;
}
"""
        path = os.path.join(self.tmp, "h.yor")
        c = self.cache()
        gates.check(parse(src), path, cases=20, mutants=False, proofs=False, cache=c)
        c2 = self.cache()
        r = gates.check(parse(src.replace("  effects { panic }\n", "")), path, cases=20, mutants=False,
                        proofs=False, cache=c2)
        self.assertEqual(c2.hits, {"proof": 0, "tests": 0})
        self.assertEqual(r["functions"]["half"]["verdict"], "PROVED")

    def test_certificate_entries_are_reused_and_done_still_checks_them(self):
        path = os.path.join(self.tmp, "stops.yor")
        with open(path, "w") as fh:
            fh.write(STOPS)
        prog = parse(STOPS)
        first = gates.check(prog, path, cases=20, mutants=False, cache=self.cache())
        c = self.cache()
        again = gates.check(prog, path, cases=20, mutants=False, cache=c)
        self.assertEqual(again["incremental"]["functions_reused"], 3)
        self.assertEqual(first["proof_certificate"], again["proof_certificate"])
        # a ledger without a certificate never passes done, whatever the cache says
        again.pop("proof_certificate")
        ok, lines, _ = gates.done(prog, path, again)
        self.assertFalse(ok)
        self.assertTrue(any("no proof certificate" in l for l in lines), lines)

    def test_watch_ledgers_do_not_pass_done(self):
        path = os.path.join(self.tmp, "stops.yor")
        with open(path, "w") as fh:
            fh.write(STOPS)
        self.assertEqual(yor("check", path, "--no-proofs").returncode, 0)
        r = yor("done", path)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no proof certificate", r.stdout)


class Cvc5ArrayLiterals(unittest.TestCase):
    def test_cvc5_agrees_on_array_literals(self):
        src = """
proved fn third() -> int
  ensures result == 3
{
  let a: [int] = [1, 2, 3];
  let b: [int] = [0; 4];
  b[2] = a[2];
  return b[2];
}
"""
        from yorc.verify import FnVerifier
        prog = parse(src)
        obs = FnVerifier(prog, prog.fns["third"], 5000, cross=True).run()
        self.assertTrue(obs)
        self.assertEqual({o.status for o in obs}, {"proved"})
        self.assertEqual({o.cross for o in obs}, {"unsat"})


if __name__ == "__main__":
    unittest.main()
