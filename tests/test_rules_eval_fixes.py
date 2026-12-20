"""Fixes made during the rules-in-code eval (bench/rules)."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from yorc.lang import parse, YorError          # noqa: E402
from yorc.interp import Interp, Violation       # noqa: E402

EQ = """
fn eq(s: secret [int], g: [int]) -> bool
  requires forall k in 0..len(s): 0 <= s[k] && s[k] <= 255
{
  let n: int = len(g);
  let m: int = len(s);
  let diff: int = (m - n) * (m - n);
  for i in 0..n {
    let a: int = if i < m then s[i] else 256;
    diff = diff + (a - g[i]) * (a - g[i]);
  }
  return diff == 0;
}
"""


class SecretLength(unittest.TestCase):
    def test_length_of_secret_array_is_public(self):
        prog = parse(EQ)
        self.assertTrue(Interp(prog).call("eq", [[1, 2], [1, 2]]))
        self.assertFalse(Interp(prog).call("eq", [[1, 2], [1]]))

    def test_elements_stay_secret(self):
        with self.assertRaises(YorError):
            parse("fn f(s: secret [int], g: [int]) -> bool { for i in 0..len(g) { if s[i] != g[i] { return false; } } return true; }")


class SecretInMessages(unittest.TestCase):
    def test_failed_requires_hides_secret(self):
        prog = parse(EQ)
        with self.assertRaises(Violation) as cm:
            Interp(prog).call("eq", [[11, 22, 300], [1, 2]])
        self.assertIn("s = <secret>", str(cm.exception))
        self.assertNotIn("300", str(cm.exception).split("is false for")[1])
        self.assertIn("g = [1, 2]", str(cm.exception))

    def test_leak_effect_shows_values(self):
        prog = parse("fn f(s: secret int) -> int effects { leak } requires s > 0 { return 1; }")
        with self.assertRaises(Violation) as cm:
            Interp(prog).call("f", [-7])
        self.assertIn("s = -7", str(cm.exception))


class SparseInvariants(unittest.TestCase):
    SRC = """
fn f(a: [int]) -> int
  requires forall k in 0..len(a): a[k] >= 0
{
  let s: int = 0;
  for i in 0..len(a) invariant s >= 0 && (forall k in 0..len(a): a[k] >= 0) { s = s + a[i]; }
  return s;
}
fn g(n: int) -> int requires n >= 0 {
  let i: int = 0;
  while i < n invariant i <= 5 decreases n - i { i = i + 1; }
  return i;
}
"""

    def count_checks(self, mode, n):
        prog = parse(self.SRC)
        it = Interp(prog, fuel=10 ** 8)
        it.invariant_checks = mode
        before = it.fuel
        it.call("f", [[1] * n])
        return before - it.fuel

    def test_sparse_is_cheaper_on_long_loops(self):
        self.assertLess(self.count_checks("sparse", 400) * 5, self.count_checks("all", 400))

    def test_sparse_still_catches_a_broken_invariant_at_exit(self):
        prog = parse(self.SRC)
        for mode in ("all", "sparse"):
            it = Interp(prog, fuel=10 ** 6)
            it.invariant_checks = mode
            with self.assertRaises(Violation):
                it.call("g", [7])


if __name__ == "__main__":
    unittest.main()


class ConstantTimeContracts(unittest.TestCase):
    def test_quantifier_visits_every_index_in_secret_fn(self):
        src = """
fn eq(s: secret [int], g: [int]) -> bool
  requires len(s) == len(g)
  ensures result == (forall k in 0..len(s): s[k] == g[k])
{
  let d: int = 0;
  for i in 0..len(s) { d = d + (if s[i] == g[i] then 0 else 1); }
  return d == 0;
}
fn pub_eq(s: [int], g: [int]) -> bool
  requires len(s) == len(g)
  ensures result == (forall k in 0..len(s): s[k] == g[k])
{
  let d: int = 0;
  for i in 0..len(s) { d = d + (if s[i] == g[i] then 0 else 1); }
  return d == 0;
}
"""
        prog = parse(src)
        def cost(name, pos):
            g = [0] * 50
            g[pos] = 1
            it = Interp(prog, fuel=10 ** 7)
            f0 = it.fuel
            it.call(name, [[0] * 50, g])
            return f0 - it.fuel
        self.assertEqual(cost("eq", 0), cost("eq", 49))          # secret: same work wherever the mismatch is
        self.assertLess(cost("pub_eq", 0), cost("pub_eq", 49))   # public: may stop early
