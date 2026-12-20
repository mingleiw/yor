"""`yor call` (run one function on many inputs, contracts checked) and draft effect rows."""
import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from yorc.lang import parse  # noqa: E402

SRC = """
fn helper(a: [int]) -> int {
  let i: int = 0;
  while i < len(a) { i = i + 1; }
  return i;
}
fn top(a: [int], k: int) -> int
  requires 0 <= k && k <= len(a)
  effects { panic }
{ return helper(a) - k; }
fn main() effects { io } { print(top([1, 2, 3], 1)); }
"""


def yor(*args, stdin=None):
    p = subprocess.run([sys.executable, "-m", "yorc", *args], cwd=ROOT, input=stdin,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout, p.stderr


class DraftRows(unittest.TestCase):
    def test_declared_row_on_draft_still_allows_draft_callees(self):
        prog = parse(SRC)            # used to fail: top declares only panic, helper may diverge
        self.assertTrue(prog.fns["top"].diverge and prog.fns["top"].panic)
        self.assertTrue(prog.fns["main"].diverge)

    def test_tested_fn_still_promises_no_divergence(self):
        prog = parse("tested fn f(x: int) -> int effects { panic } { return x; }")
        self.assertFalse(prog.fns["f"].diverge)


class Call(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.f = os.path.join(self.d, "t.yor")
        open(self.f, "w").write(SRC)

    def test_args_and_loud_precondition(self):
        rc, out, err = yor("call", self.f, "top", "[[1, 2, 3], 1]", "[[1], 5]")
        lines = [json.loads(x) for x in out.splitlines()]
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0]["result"], 2)
        self.assertEqual(lines[1]["stopped"], "precondition")
        self.assertIn("1 returned, 1 stopped", err)

    def test_cases_with_expect(self):
        cases = '{"args": [[1, 2], 0], "expect": 2}\n{"args": [[1, 2], 3], "expect": "stop"}\n' \
                '[[5], 0]\n{"args": [[1], 0], "expect": 7}\n'
        rc, out, err = yor("call", self.f, "top", "--cases", "-", "--failures-only", stdin=cases)
        self.assertEqual(rc, 1)
        bad = [json.loads(x) for x in out.splitlines() if json.loads(x).get("match") is False]
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0]["expect"], 7)
        self.assertIn("1 did not match", err)

    def test_note_when_no_requires(self):
        _, _, err = yor("call", self.f, "helper", "[[1, 2]]")
        self.assertIn("has no requires", err)
        _, _, err = yor("call", self.f, "top", "[[1, 2], 1]")
        self.assertNotIn("has no requires", err)

    def test_wrong_arity_is_reported(self):
        rc, out, _ = yor("call", self.f, "top", "[[1]]")
        self.assertEqual(json.loads(out.splitlines()[0])["stopped"], "bad input")


if __name__ == "__main__":
    unittest.main()
