"""Fixes made during the stress eval (bench/rules, STRESS.md): rules that travel inside the file,
several values printed on one line, test inputs that meet element bounds in requires."""
import os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from yorc.lang import parse, YorError          # noqa: E402
from yorc.interp import Interp                  # noqa: E402

ENV = dict(os.environ, PYTHONPATH=ROOT)

LEDGER = """
tested fn transfer(b: [int], s: int, d: int, a: int) -> [int]
  requires forall k in 0..len(b): b[k] >= 0
  requires 0 <= s && s < len(b)
  requires 0 <= d && d < len(b)
  requires s != d
  requires a >= 1
  requires a <= b[s]
  ensures len(result) == len(b)
{
  let out: [int] = b;
  out[s] = out[s] - a;
  out[d] = out[d] + a;
  return out;
}

tested fn batch(b: [int], ops: [int]) -> [int]
  effects { io, steps <= len(ops) + 10 }
  ensures len(result) == len(b)
{
  let out: [int] = b;
  for g in 0..len(ops) / 3 invariant len(out) == len(b) {
    let s: int = ops[3 * g];
    if s < 0 || s >= len(out) { print("REFUSED", s); }
  }
  return out;
}
"""


def yor(*args):
    return subprocess.run([sys.executable, "-m", "yorc", *args], env=ENV, capture_output=True, text=True)


class InlineLock(unittest.TestCase):
    def locked(self):
        from yorc.rules import inline_source
        return inline_source(LEDGER)

    def test_lock_is_in_the_file(self):
        src = self.locked()
        self.assertTrue(src.startswith("// PROJECT RULES"))
        self.assertIn("transfer, batch", src.split("\n")[1])
        self.assertIn("batch: io", src)                          # the effects each rule allows, up front
        self.assertTrue(src.rstrip("\n").split("\n")[-1].startswith("// yor-rules-lock v1 sha="))
        from yorc.rules import enforce
        enforce(parse(src))                                        # unchanged code passes

    def test_weakening_is_refused_without_any_side_file(self):
        from yorc.rules import enforce
        src = self.locked().replace("  requires a >= 1\n", "")
        with self.assertRaises(YorError) as cm:
            enforce(parse(src))
        self.assertIn("locked project rule", str(cm.exception))
        self.assertIn("this file", str(cm.exception))

    def test_edited_or_missing_lock_line_is_refused(self):
        from yorc.rules import enforce, MARK
        src = self.locked()
        lines = src.rstrip("\n").split("\n")
        edited = "\n".join(lines[:-1] + [lines[-1].replace('"a >= 1",', "")]) + "\n"
        with self.assertRaises(YorError) as cm:
            enforce(parse(edited.replace("  requires a >= 1\n", "")))
        self.assertIn("edited by hand", str(cm.exception))
        missing = "\n".join(l for l in lines if not l.startswith(MARK)) + "\n"
        with self.assertRaises(YorError) as cm:
            enforce(parse(missing))
        self.assertIn("missing", str(cm.exception))

    def test_relaxing_back_to_the_lock_is_allowed(self):
        # a later author tightened batch (no io); the lock still allows io, so a change may add it back
        from yorc.rules import inline_source, enforce
        src = inline_source(LEDGER)
        tight = src.replace("effects { io, steps", "effects { steps").replace('print("REFUSED", s);', "")
        enforce(parse(tight))
        enforce(parse(src))
        worse = src.replace("ensures len(result) == len(b)\n{\n  let out: [int] = b;\n  out[s]",
                            "{\n  let out: [int] = b;\n  out[s]")
        with self.assertRaises(YorError):
            enforce(parse(worse))

    def test_relock_replaces_the_old_lock(self):
        from yorc.rules import inline_source, MARK
        once = inline_source(LEDGER)
        twice = inline_source(once.replace("  requires a >= 1\n", ""))
        self.assertEqual(twice.count(MARK), 1)
        self.assertEqual(twice.count("// PROJECT RULES"), 1)
        self.assertNotIn('"a >= 1"', twice)

    def test_cli_lock_writes_inline_and_commands_enforce_it(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "m.yor")
        open(path, "w").write(LEDGER)
        r = yor("lock", path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, "m.rules.json")))
        self.assertIn("// yor-rules-lock v1", open(path).read())
        r = yor("call", path, "transfer", "[[5, 0], 0, 1, 3]")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        src = open(path).read()
        open(path, "w").write(src.replace("  requires s != d\n", ""))
        r = yor("call", path, "transfer", "[[5, 0], 0, 1, 3]")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("locked project rule", r.stdout + r.stderr)

    def test_cli_lock_json_still_writes_the_side_file(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "m.yor")
        open(path, "w").write(LEDGER)
        self.assertEqual(yor("lock", "--json", path).returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(d, "m.rules.json")))
        self.assertNotIn("yor-rules-lock", open(path).read())


class PrintLine(unittest.TestCase):
    def test_several_values_on_one_line(self):
        prog = parse(LEDGER)
        it = Interp(prog)
        it.call("batch", [[1, 2], [5, 0, 1, -9223372036854775808, 1, 1, 0]])
        self.assertEqual(it.out, ["REFUSED 5", "REFUSED -9223372036854775808"])

    def test_mixed_and_single_prints(self):
        prog = parse('fn main() -> int effects { io } { print(1); print("a b", 2, true); print_text("x"); return 0; }')
        it = Interp(prog)
        it.call("main", [])
        self.assertEqual(it.out, ["1", "a b 2 true", "x"])

    def test_needs_io(self):
        with self.assertRaises(YorError):
            parse('fn f() -> int { print("a", 1); return 0; }')

    def test_build_says_it_prints_one_number_per_line(self):
        from yorc.compile import compilable
        prog = parse('fn main() -> int effects { io } { print(1, 2); return 0; }')
        self.assertIn("one line", compilable(prog, prog.fns["main"]) or "")


class PrintedOutput(unittest.TestCase):
    def test_separate_checker_reads_a_print_of_several_values(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "m.yor")
        open(path, "w").write(LEDGER)
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "yorcert", "yorcert.py"), "vcs", path],
                           capture_output=True, text=True)
        self.assertNotIn("REJECT", r.stdout + r.stderr)

    def test_call_shows_and_checks_printed_lines(self):
        import json
        d = tempfile.mkdtemp()
        path = os.path.join(d, "m.yor")
        open(path, "w").write(LEDGER)
        r = yor("call", path, "batch", "[[1, 2], [5, 0, 1]]")
        self.assertEqual(json.loads(r.stdout.splitlines()[0])["printed"], ["REFUSED 5"])
        cases = os.path.join(d, "c.jsonl")
        open(cases, "w").write(json.dumps({"args": [[1, 2], [5, 0, 1]], "expect_printed": ["REFUSED 6"]}) + "\n")
        r = yor("call", path, "batch", "--cases", cases)
        self.assertEqual(r.returncode, 1)
        self.assertFalse(json.loads(r.stdout.splitlines()[0])["match"])


class ElementBounds(unittest.TestCase):
    def test_inputs_meet_element_bounds(self):
        from yorc.testing import run_tests
        prog = parse("""
tested fn pin(p: [int], g: [int]) -> bool
  requires len(p) >= 1
  requires forall k in 0..len(p): 0 <= p[k] && p[k] <= 9
  requires forall k in 0..len(g): 0 <= g[k] && g[k] <= 9
{
  return len(p) == len(g);
}
""")
        r = run_tests(prog, prog.fns["pin"], cases=200, max_attempts=5000)
        self.assertEqual(r["passed"], 200)
        self.assertLess(r["attempts"], 600)

    def test_transfer_is_tested_not_weak(self):
        from yorc.testing import run_tests
        prog = parse(LEDGER)
        r = run_tests(prog, prog.fns["transfer"], cases=200, max_attempts=5000)
        self.assertEqual(r["passed"], 200)


if __name__ == "__main__":
    unittest.main()
