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


class LockedRules(unittest.TestCase):
    SRC = """
pure fn ok(x: int) -> bool = x >= 0;
tested fn f(a: [int], k: secret int) -> int
  requires forall i in 0..len(a): ok(a[i])
  effects { steps <= len(a) + 5 }
  ensures result >= 0
{
  let s: int = 0;
  for i in 0..len(a) { s = s + a[i]; }
  return s;
}
"""

    def lock(self):
        from yorc.rules import lock_of_source
        return lock_of_source(self.SRC)

    def check(self, src):
        from yorc.rules import problems
        return [m for _, _, m in problems(parse(src), self.lock())]

    def test_same_contracts_pass(self):
        self.assertEqual(self.check(self.SRC), [])

    def test_more_ensures_and_stronger_claim_pass(self):
        src = self.SRC.replace("  ensures result >= 0", "  ensures result >= 0\n  ensures result >= -1")
        self.assertEqual(self.check(src), [])

    def test_weakening_is_refused(self):
        cases = {
            "requires": self.SRC.replace("  requires forall i in 0..len(a): ok(a[i])\n", ""),
            "ensures": self.SRC.replace("  ensures result >= 0\n", ""),
            "secret": self.SRC.replace("k: secret int", "k: int"),
            "io": self.SRC.replace("effects { steps", "effects { io, steps"),
            "steps": self.SRC.replace("steps <= len(a) + 5", "steps <= 2 * len(a) + 5"),
            "claim": self.SRC.replace("tested fn f", "fn f"),
            "definition": self.SRC.replace("x >= 0;", "true;"),
        }
        for what, src in cases.items():
            self.assertTrue(self.check(src), what)

    def test_cli_refuses_weakened_file(self):
        import json, subprocess, tempfile
        d = tempfile.mkdtemp()
        path = os.path.join(d, "m.yor")
        open(path, "w").write(self.SRC)
        root = os.path.dirname(HERE)
        env = dict(os.environ, PYTHONPATH=root)
        subprocess.run([sys.executable, "-m", "yorc", "lock", "--json", path], check=True, env=env, capture_output=True)
        open(path, "w").write(self.SRC.replace("  ensures result >= 0\n", ""))
        r = subprocess.run([sys.executable, "-m", "yorc", "call", path, "f", "[[1, 2], 3]"], env=env,
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("locked project rule", r.stderr + r.stdout)


class ContractBudget(unittest.TestCase):
    def test_heavy_ensures_stays_linear_in_production(self):
        src = """
pure fn cnt(a: [int], n: int) -> int requires 0 <= n && n <= len(a) decreases n
  = if n <= 0 then 0 else cnt(a, n - 1) + (if a[n - 1] > 0 then 1 else 0);
fn pos(a: [int]) -> int
  ensures forall i in 0..len(a): forall j in 0..len(a): result >= 0
{
  let c: int = 0;
  for i in 0..len(a) { if a[i] > 0 { c = c + 1; } }
  return c;
}
"""
        prog = parse(src)
        def cost(n, mode):
            it = Interp(prog, fuel=10 ** 9)
            it.invariant_checks = mode
            f0 = it.fuel
            it.call("pos", [[1] * n])
            return f0 - it.fuel, it.unchecked
        small, big = cost(200, "sparse")[0], cost(1600, "sparse")[0]
        self.assertLess(big, 12 * small)            # linear-ish, not 64x
        self.assertGreater(cost(200, "all")[0], 5 * small)
        self.assertEqual(cost(1600, "sparse")[1], 1)
