"""The separate checker (yorcert/yorcert.py) on records, typed arrays and
string literals: it derives the conditions itself, every condition of a
correct program is unsat in both Z3 and cvc5, and a wrong program leaves at
least one condition sat."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "yorcert", "yorcert.py")
_spec = importlib.util.spec_from_file_location("yorcert_records", CHECKER)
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

    def refuted(self, source, fn):
        out = self.vcs(source)
        got = answers(out[fn])
        self.assertTrue(any("sat" in a for a in got), f"{fn}: no condition is sat: {got}")
        for z, c in got:      # the two solvers never disagree outright
            self.assertFalse({z, c} == {"sat", "unsat"}, got)
        return [v["kind"] for v, a in zip(out[fn], got) if "sat" in a]


MINMAX = """
struct MinMax { lo: int, hi: int }

proved fn minmax(a: [int]) -> MinMax
  requires len(a) > 0
  ensures result.lo <= result.hi
  ensures forall k in 0..len(a): result.lo <= a[k] && a[k] <= result.hi
  ensures exists k in 0..len(a): a[k] == result.lo
{
  let m: MinMax = MinMax { lo: a[0], hi: a[0] };
  let i: int = 1;
  while i < len(a)
    invariant 1 <= i && i <= len(a)
    invariant m.lo <= m.hi
    invariant forall k in 0..i: m.lo <= a[k] && a[k] <= m.hi
    invariant exists k in 0..i: a[k] == m.lo
    decreases len(a) - i
  {
    if a[i] < m.lo { m.lo = a[i]; }
    if a[i] > m.hi { m.hi = a[i]; }
    i = i + 1;
  }
  return m;
}

proved fn spread(a: [int]) -> int
  requires len(a) > 0
  ensures result >= 0
{
  let m = minmax(a);
  return m.hi - m.lo;
}
"""

STRINGS = """
proved fn count_a(s: str) -> int
  ensures 0 <= result && result <= len(s)
{
  let n: int = 0;
  let i: int = 0;
  while i < len(s)
    invariant 0 <= i && i <= len(s)
    invariant 0 <= n && n <= i
    decreases len(s) - i
  {
    if s[i] == 'a' { n = n + 1; }
    i = i + 1;
  }
  return n;
}

proved fn starts_ab(s: [int]) -> bool
  ensures result == (len(s) >= 2 && s[0] == 97 && s[1] == 98)
{
  let p = "ab";
  if len(s) < 2 { return false; }
  return s[0] == p[0] && s[1] == p[1];
}

proved fn escapes() -> int
  ensures result == 6
{
  let s = "a\\tb\\\\\\"'";
  assert s[0] == 'a' && s[1] == 9 && s[2] == 'b' && s[3] == 92 && s[4] == 34 && s[5] == 39;
  assert '\\n' == 10 && '\\'' == 39 && '\\0' == 0;
  return len(s);
}
"""

BOOLS = """
proved fn evens(n: int) -> [bool]
  requires n >= 0
  ensures len(result) == n
  ensures forall k in 0..n: result[k] == (k % 2 == 0)
{
  let b: [bool] = [false; n];
  let i: int = 0;
  while i < n
    invariant 0 <= i && i <= n
    invariant len(b) == n
    invariant forall k in 0..i: b[k] == (k % 2 == 0)
    decreases n - i
  {
    b[i] = i % 2 == 0;
    i = i + 1;
  }
  return b;
}
"""

GRID = """
proved fn grid(n: int, m: int) -> [[int]]
  requires n > 0 && m > 0
  ensures len(result) == n
  ensures forall i in 0..n: len(result[i]) == m
  ensures result[n - 1][m - 1] == 7
  ensures result[0][0] == 0 || (n == 1 && m == 1)
{
  let g: [[int]] = [[0; m]; n];
  g[n - 1][m - 1] = 7;
  return g;
}

proved fn corner(g: [[int]]) -> int
  requires len(g) > 0 && len(g[0]) > 0
  ensures forall i in 0..len(g): len(g[i]) >= 0
{
  let h = g;
  h[0][0] = h[0][0] + 1;
  return h[0][0] - g[0][0];
}
"""

SUM64 = """
proved fn sum64(a: [i64]) -> i64
  REQUIRES
  requires len(a) <= 1000000
{
  let s: i64 = 0;
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant -1000 * i <= s && s <= 1000 * i
    decreases len(a) - i
  {
    s = s + a[i];
    i = i + 1;
  }
  return s;
}
"""

POINTS = """
struct Point { x: int, y: int }

proved fn shift(ps: [Point], d: int) -> [Point]
  ensures len(result) == len(ps)
  ensures forall k in 0..len(ps): result[k].x == ps[k].x + d && result[k].y == ps[k].y
{
  let qs: [Point] = ps;
  let i: int = 0;
  while i < len(qs)
    invariant 0 <= i && i <= len(qs)
    invariant len(qs) == len(ps)
    invariant forall k in 0..i: qs[k].x == ps[k].x + d && qs[k].y == ps[k].y
    invariant forall k in i..len(ps): qs[k] == ps[k]
    decreases len(qs) - i
  {
    qs[i].x = qs[i].x + d;
    i = i + 1;
  }
  return qs;
}

proved fn same(p: Point, q: Point) -> bool
  ensures result == (p.x == q.x && p.y == q.y)
{
  return p == q;
}

proved fn mirror(p: Point) -> Point
  ensures result != p || p.x == p.y
  ensures result.x == p.y && result.y == p.x
{
  return Point { y: p.x, x: p.y };
}
"""

NESTED = """
struct Bag { name: str, items: [i64], at: Point }
struct Point { x: int, y: i64 }

proved fn mk(n: int) -> Bag
  requires n >= 0
  ensures len(result.items) == n
  ensures len(result.name) == 0
  ensures result.at == Point { x: 1, y: 2 }
{
  let b = Bag { name: [], items: [0; n], at: Point { x: 0, y: 2 } };
  b.at.x = 1;
  return b;
}

proved fn first(b: Bag) -> i64
  requires len(b.items) > 0
  ensures result == b.items[0] || result == 5
{
  let bs: [Bag] = [b, b];
  bs[1].items[0] = 5;
  assert bs[0].items[0] == b.items[0];
  return bs[0].items[0];
}

proved fn bags(n: int, b: Bag) -> [Bag]
  requires n > 0
  ensures len(result) == n
  ensures result[0].at.y == b.at.y
  ensures forall k in 0..n: len(result[k].name) == len(b.name)
{
  return [b; n];
}

proved fn widen(p: Point) -> i64
  ensures result >= -9223372036854775808
{
  return p.y;
}
"""


class Records(Base):
    def test_struct_result_with_loop(self):
        self.proved(MINMAX, "minmax", "spread")

    def test_struct_result_wrong(self):
        self.refuted(MINMAX.replace("ensures result.lo <= result.hi", "ensures result.lo < result.hi"), "minmax")
        self.refuted(MINMAX.replace("if a[i] > m.hi { m.hi = a[i]; }", ""), "minmax")

    def test_struct_equality(self):
        self.proved(POINTS, "same", "mirror")
        self.refuted(POINTS.replace("ensures result == (p.x == q.x && p.y == q.y)",
                                    "ensures result == (p.x == q.x)"), "same")

    def test_array_of_structs(self):
        self.proved(POINTS, "shift")
        self.refuted(POINTS.replace("result[k].y == ps[k].y", "result[k].y == ps[k].y + d"), "shift")
        self.refuted(POINTS.replace("qs[i].x = qs[i].x + d;", "qs[i].y = qs[i].x + d;"), "shift")

    def test_nested_values(self):
        self.proved(NESTED, "mk", "first", "bags", "widen")
        self.refuted(NESTED.replace("b.at.x = 1;", "b.at.x = 2;"), "mk")
        self.refuted(NESTED.replace("ensures result == b.items[0] || result == 5",
                                    "ensures result == 5"), "first")


class TypedArrays(Base):
    def test_bool_array_filled_in_a_loop(self):
        self.proved(BOOLS, "evens")
        self.refuted(BOOLS.replace("b[i] = i % 2 == 0;", "b[i] = i % 2 == 1;"), "evens")

    def test_grid(self):
        self.proved(GRID, "grid", "corner")
        self.refuted(GRID.replace("ensures result[0][0] == 0 || (n == 1 && m == 1)",
                                  "ensures result[0][0] == 0"), "grid")
        kinds = self.refuted(GRID.replace("g[n - 1][m - 1] = 7;", "g[n - 1][m] = 7;"), "grid")
        self.assertIn("index in bounds", kinds)

    def test_i64_elements(self):
        bounded = SUM64.replace("REQUIRES", "requires forall k in 0..len(a): -1000 <= a[k] && a[k] <= 1000")
        self.proved(bounded, "sum64")
        unbounded = SUM64.replace("REQUIRES", "").replace(
            "    invariant -1000 * i <= s && s <= 1000 * i\n", "")
        self.assertEqual(self.refuted(unbounded, "sum64"), ["no i64 overflow"])


class Strings(Base):
    def test_char_by_char(self):
        self.proved(STRINGS, "count_a", "starts_ab", "escapes")

    def test_wrong(self):
        self.refuted(STRINGS.replace("result <= len(s)\n", "result < len(s)\n"), "count_a")
        self.refuted(STRINGS.replace('let p = "ab";', 'let p = "ac";'), "starts_ab")
        self.refuted(STRINGS.replace("s[1] == 9 &&", "s[1] == 't' &&"), "escapes")


class Rejected(unittest.TestCase):
    BAD = {
        "undeclared struct type": "proved fn f(p: Pt) -> int { return 0; }",
        "unknown field read": "struct Pt { x: int }\nproved fn f(p: Pt) -> int { return p.y; }",
        "unknown field in literal": "struct Pt { x: int }\nproved fn f() -> Pt { return Pt { x: 1, z: 2 }; }",
        "missing field": "struct Pt { x: int, y: int }\nproved fn f() -> Pt { return Pt { x: 1 }; }",
        "field given twice": "struct Pt { x: int }\nproved fn f() -> Pt { return Pt { x: 1, x: 2 }; }",
        "undeclared struct literal": "proved fn f() -> int { let p = Pt { x: 1 }; return 0; }",
        "unknown field write": "struct Pt { x: int }\nproved fn f(q: Pt) -> Pt { let p = q; p.y = 1; return p; }",
        "struct contains itself": "struct A { b: [B] }\nstruct B { a: A }\nproved fn f() -> int { return 0; }",
        "array field compared": "struct A { xs: [int] }\nproved fn f(a: A, b: A) -> bool { return a == b; }",
        "different structs compared": "struct A { x: int }\nstruct B { x: int }\n"
                                      "proved fn f(a: A, b: B) -> bool { return a == b; }",
        "arrays compared": "proved fn f(a: [bool], b: [bool]) -> bool { return a == b; }",
        "struct used as a number": "struct A { x: int }\nproved fn f(a: A) -> int { return a + 1; }",
        "field of a number": "proved fn f(a: int) -> int { return a.x; }",
        "struct defined twice": "struct A { x: int }\nstruct A { y: int }\nproved fn f() -> int { return 0; }",
        "two chars in a char literal": "proved fn f() -> int { return 'ab'; }",
    }

    def test_rejects(self):
        for what, source in self.BAD.items():
            with self.subTest(what):
                with self.assertRaises(Y.Reject):
                    Y.all_vcs(source)
                r = cli(source)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("REJECT", r.stderr)
                self.assertNotIn("Traceback", r.stderr)


class Encoding(unittest.TestCase):
    def test_same_struct_name_different_fields(self):
        """Datatype names carry a hash of the whole shape, so two programs
        that reuse a struct name with other fields don't clash."""
        a = Y.all_vcs("struct P { x: int }\nproved fn f(ps: [P]) -> int requires len(ps) > 0 "
                      "ensures result == ps[0].x { return ps[0].x; }")
        b = Y.all_vcs("struct P { x: bool }\nproved fn f(ps: [P]) -> bool requires len(ps) > 0 "
                      "ensures result == ps[0].x { return ps[0].x; }")
        da, db = ({ln.split()[1].strip("(") for v in out["f"] for ln in v["smt"].splitlines()
                   if ln.startswith("(declare-datatypes")} for out in (a, b))
        self.assertTrue(da and db)
        self.assertFalse(da & db)
        for v, (z, c) in zip(a["f"] + b["f"], answers(a["f"] + b["f"])):
            self.assertEqual((z, c), ("unsat", "unsat"), v["smt"])

    def test_core_programs_declare_no_datatypes(self):
        with open(os.path.join(ROOT, "examples", "arrays.yor")) as fh:
            for vs in Y.all_vcs(fh.read()).values():
                for v in vs:
                    self.assertNotIn("declare-datatypes", v["smt"])

    def test_struct_before_its_declaration(self):
        out = Y.all_vcs("proved fn f(p: P) -> int ensures result == p.x { return p.x; }\nstruct P { x: int }")
        self.assertEqual([a for a in answers(out["f"])], [("unsat", "unsat")])


if __name__ == "__main__":
    unittest.main()
