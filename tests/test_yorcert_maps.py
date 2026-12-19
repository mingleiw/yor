"""The separate checker (yorcert/yorcert.py) on maps {K: V} and sets {K}: it
derives the conditions itself, every condition of a correct program is unsat
in both Z3 and cvc5, a wrong program leaves at least one condition sat, and
ill-typed uses of maps and sets are rejected cleanly."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "yorcert", "yorcert.py")
_spec = importlib.util.spec_from_file_location("yorcert_maps", CHECKER)
Y = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Y)

TIMEOUT_MS = 20000


def cli(source):
    """Run `python3 -I yorcert.py vcs` on the source, from a file."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "prog.yor")
        with open(path, "w") as fh:
            fh.write(source)
        return subprocess.run([sys.executable, "-I", CHECKER, "vcs", path],
                              capture_output=True, text=True, timeout=120)


def answers(vcs):
    """(z3, cvc5) answers for each VC."""
    texts = [v["smt"] for v in vcs]
    return list(zip([Y.z3_answer(t, TIMEOUT_MS) for t in texts], Y.cvc5_answers(texts, TIMEOUT_MS)))


class Base(unittest.TestCase):
    def vcs(self, source):
        r = cli(source)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = Y.all_vcs(source)
        for fn, vs in out.items():
            for v in vs:
                self.assertIn(f"; {fn}: {v['kind']} (line {v['line']}) sha256 {v['sha256']}", r.stdout)
        return out

    def proved(self, source, *fns):
        out = self.vcs(source)
        for fn in fns:
            self.assertTrue(out[fn], fn)
            for v, (z, c) in zip(out[fn], answers(out[fn])):
                self.assertEqual((z, c), ("unsat", "unsat"), f"{fn}: {v['kind']} (line {v['line']})\n{v['smt']}")
        return out

    def refuted(self, source, fn):
        """The kinds of the VCs that are sat; the solvers never disagree outright."""
        out = self.vcs(source)
        got = answers(out[fn])
        self.assertTrue(any("sat" in a for a in got), f"{fn}: no condition is sat: {got}")
        for z, c in got:
            self.assertFalse({z, c} == {"sat", "unsat"}, got)
        return [v["kind"] for v, a in zip(out[fn], got) if "sat" in a]

    def rejected(self, source):
        r = cli(source)
        self.assertNotEqual(r.returncode, 0, r.stdout[:500])
        self.assertIn("REJECT", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stderr


FREQ = """
proved fn freq(a: [int]) -> {int: int}
  ensures forall k in 0..len(a): a[k] in result
{
  let m: {int: int} = {};
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant forall k in 0..i: a[k] in m
    decreases len(a) - i
  {
    if a[i] in m {
      m[a[i]] = m[a[i]] + 1;
    } else {
      m[a[i]] = 1;
    }
    i = i + 1;
  }
  return m;
}
"""

FREQ_BAD = FREQ.replace("""    if a[i] in m {
      m[a[i]] = m[a[i]] + 1;
    } else {
      m[a[i]] = 1;
    }""", """    let c: int = m[a[i]];
    m[a[i]] = c + 1;""")

DISTINCT = """
proved fn distinct(a: [int]) -> int
  ensures 0 <= result && result <= len(a)
{
  let s: {int} = {};
  for i in 0..len(a)
    invariant len(s) <= i
  {
    s = add(s, a[i]);
  }
  return len(s);
}
"""

TWO_SUM = """
struct Pair { i: int, j: int }

proved fn two_sum(a: [int], t: int) -> Pair
  ensures result.i >= 0 ==> 0 <= result.i && result.i < result.j && result.j < len(a) && a[result.i] + a[result.j] == t
{
  let m: {int: int} = {};
  for j in 0..len(a)
    invariant forall v in 0..1000: v in m ==> 0 <= m[v] && m[v] < j && a[m[v]] == v
  {
    let x: int = t - a[j];
    if 0 <= x && x < 1000 && x in m {
      return Pair { i: m[x], j: j };
    }
    m[a[j]] = j;
  }
  return Pair { i: -1, j: -1 };
}
"""

REMOVE = """
proved fn rm(s: {int}, x: int) -> bool
  ensures result
{
  let t: {int} = remove(add(s, 3), 3);
  assert !(3 in t);
  assert len(add(s, x)) >= len(s);
  assert len(remove(s, x)) <= len(s);
  assert x in add(s, x);
  let m: {int: bool} = {5: true};
  m = remove(m, 5);
  assert !(5 in m);
  assert len(m) == 0;
  return true;
}
"""

LITERALS = """
proved fn lits() -> int
  ensures result == 20
{
  let s: {int} = {};
  let m: {int: int} = {};
  assert len(s) == 0 && len(m) == 0;
  assert !(1 in s) && !(1 in m);
  assert 3 in {1, 2, 3};
  assert !(4 in {1, 2, 3});
  assert len({1, 2, 2, 3}) == 3;
  assert {1: 10, 1: 11}[1] == 11;
  assert {true: 1, false: 0}[true] == 1;
  return {1: 10, 2: 20}[2];
}

proved fn none() -> {int: bool}
  ensures len(result) == 0
{
  return {};
}
"""

PATHS = """
struct Bag { counts: {int: int}, n: int }

proved fn paths(k: int) -> int
  ensures result == 7
{
  let b: Bag = Bag { counts: {}, n: 0 };
  b.counts[k] = 7;
  b.n = 1;
  let g: [{int}] = [{}; 3];
  g[1] = add(g[1], 5);
  assert 5 in g[1];
  assert !(5 in g[0]);
  let h: [{int: bool}] = [{}; 2];
  h[0][k] = true;
  assert h[0][k];
  assert !(k in h[1]);
  let r: Bag = b;
  r.counts[k + 1] = 8;
  assert r.counts[k] == 7;
  assert len(b.counts) == 1;
  let mm: {int: [int]} = {0: [1, 2]};
  mm[0][1] = 5;
  assert mm[0][1] == 5 && len(mm[0]) == 2;
  return b.counts[k];
}
"""

MORE = """
pure fn count_in(s: {int}, n: int) -> int
  requires n >= 0
  decreases n
  = if n == 0 then 0 else (if n - 1 in s then 1 else 0) + count_in(s, n - 1);

proved fn use_count(s: {int}) -> int
  ensures result == 0
{
  return count_in(s, 0);
}

proved fn get64(m: {int: i64}, k: int) -> int
  requires k in m
  ensures result >= -9223372036854775808 && result <= 9223372036854775807
{
  return m[k];
}

proved fn sets_in_loop(n: int) -> int
  requires n >= 0
  ensures result <= n
{
  let g: [{int}] = [{}; 2];
  for i in 0..n
    invariant len(g) == 2
    invariant len(g[0]) <= i
  {
    g[0] = add(g[0], i);
  }
  return len(g[0]);
}
"""


class Maps(Base):
    def test_frequency_map(self):
        self.proved(FREQ, "freq")

    def test_frequency_map_without_membership_test(self):
        self.assertIn("key in map", self.refuted(FREQ_BAD, "freq"))

    def test_distinct_set_size(self):
        self.proved(DISTINCT, "distinct")

    def test_distinct_without_invariant(self):
        self.assertIn("ensures", self.refuted(DISTINCT.replace("    invariant len(s) <= i\n", ""), "distinct"))

    def test_two_sum(self):
        self.proved(TWO_SUM, "two_sum")

    def test_two_sum_wrong_index(self):
        self.assertIn("ensures", self.refuted(TWO_SUM.replace("Pair { i: m[x], j: j }", "Pair { i: m[x], j: j - 1 }"),
                                              "two_sum"))

    def test_remove_and_sizes(self):
        self.proved(REMOVE, "rm")

    def test_remove_wrong(self):
        self.assertIn("assert", self.refuted(REMOVE.replace("assert !(3 in t);", "assert 3 in t;"), "rm"))

    def test_literals(self):
        self.proved(LITERALS, "lits", "none")

    def test_literals_wrong(self):
        self.assertIn("assert", self.refuted(LITERALS.replace("assert !(4 in {1, 2, 3});", "assert 4 in {1, 2, 3};"),
                                             "lits"))
        self.assertIn("ensures", self.refuted(LITERALS.replace("{1: 10, 2: 20}[2]", "{1: 10, 2: 20}[1]"), "lits"))

    def test_paths(self):
        self.proved(PATHS, "paths")

    def test_paths_missing_key(self):
        self.assertIn("key in map", self.refuted(PATHS.replace("mm[0][1] = 5;", "mm[9][1] = 5;"), "paths"))

    def test_recursive_pure_i64_values_and_loops(self):
        self.proved(MORE, "use_count", "get64", "sets_in_loop", "count_in")

    def test_panic_effect_makes_key_check_an_assumption(self):
        src = FREQ_BAD.replace("-> {int: int}\n", "-> {int: int}\n  effects { panic }\n")
        kinds = [v["kind"] for v in self.proved(src, "freq")["freq"]]
        self.assertNotIn("key in map", kinds)

    def test_rejections(self):
        self.assertIn("set", self.rejected("proved fn f(s: {int}) -> bool { return s[1]; }"))
        self.rejected("proved fn f(a: {int: int}, b: {int: int}) -> bool { return a == b; }")
        self.rejected("proved fn f(a: {int}, b: {int}) -> bool { return a != b; }")
        self.assertIn("key", self.rejected("proved fn f(m: {[int]: int}) -> int { return 0; }"))
        self.rejected("proved fn f() -> int { let m = {1: 10, 2: true}; return 0; }")
        self.rejected("proved fn f() -> int { let m: {int: int} = {1: 10, 2: true}; return 0; }")
        self.rejected("proved fn f() -> int { let m: {int: int} = {1, 2}; return 0; }")
        self.rejected("proved fn f(m: {int: int}) -> int { let n: {int: int} = add(m, 1); return 0; }")
        self.rejected("proved fn f(s: {int}) -> int { s[1] = 2; return 0; }")
        self.rejected("proved fn f(s: {bool}) -> bool { return 1 in s; }")

    def test_user_defined_add_takes_precedence(self):
        src = """
proved fn add(a: int, b: int) -> int
  requires a >= 0 && b >= 0 && a <= 100 && b <= 100
  ensures result == a + b
{
  return a + b;
}

proved fn use_add() -> int
  ensures result == 5
{
  return add(2, 3);
}
"""
        self.proved(src, "add", "use_add")

    def test_programs_without_maps_are_unchanged(self):
        # `in` stays the quantifier and loop word, and `{` after a type still opens the body
        src = """
proved fn sum(a: [int]) -> int
  ensures forall k in 0..len(a): true
{
  let t: int = 0;
  for i in 0..len(a) {
    t = t + 1;
  }
  return t;
}
"""
        for v in self.vcs(src)["sum"]:
            self.assertNotIn("yM_", v["smt"])
            self.assertNotIn("yT_", v["smt"])


if __name__ == "__main__":
    unittest.main()
