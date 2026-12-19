"""Records, arrays of any element type and string literals: the front end,
the verifier, the interpreter, the gates, explain, the cache and the
compiler's refusal, end to end."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError, ARR, arr_of, BOOL, I64, struct_t   # noqa: E402
from yorc import gates                                                     # noqa: E402
from yorc.interp import Interp                                             # noqa: E402
from yorc.verify import FnVerifier                                         # noqa: E402
from yorc.explain import report, render                                    # noqa: E402
from yorc.cache import _key, struct_texts                                  # noqa: E402
from yorc.compile import compilable                                        # noqa: E402

EX = os.path.join(ROOT, "examples")

MINMAX = """
struct MinMax { lo: int, hi: int }

proved fn min_max(a: [int]) -> MinMax
  requires len(a) > 0
  ensures forall k in 0..len(a): result.lo <= a[k] && a[k] <= result.hi
{
  let m: MinMax = MinMax { lo: a[0], hi: a[0] };
  let i: int = 1;
  while i < len(a)
    invariant 1 <= i && i <= len(a)
    invariant forall k in 0..i: m.lo <= a[k] && a[k] <= m.hi
    decreases len(a) - i
  {
    if a[i] < m.lo { m.lo = a[i]; }
    if a[i] > m.hi { m.HI = a[i]; }
    i = i + 1;
  }
  return m;
}
"""


def run_main(src):
    it = Interp(parse(src))
    it.call("main", [])
    return it.out


def verdicts(src, name="t.yor", cases=40):
    rep = gates.check(parse(src), name, cases=cases, proofs=False)
    return {n: e["verdict"] for n, e in rep["functions"].items()}, rep


class FrontEnd(unittest.TestCase):
    def test_types(self):
        p = parse("struct P { x: int, ys: [bool] }\n"
                  "fn f(a: [[i64]], s: str, p: P) -> [P] { return [p]; }")
        f = p.fns["f"]
        self.assertEqual(f.params[0][1], arr_of(arr_of(I64)))
        self.assertEqual(f.params[1][1], ARR)
        self.assertEqual(f.params[2][1], struct_t("P"))
        self.assertEqual(f.ret, arr_of(struct_t("P")))
        self.assertEqual(str(p.structs["P"].fields[1][1]), "[bool]")

    def test_literals(self):
        out = run_main('fn main() io { let s: str = "a\\"b\\n"; print(s); print(\'z\'); print(len("")); }')
        self.assertEqual(out, ["[97, 34, 98, 10]", "122", "0"])

    def test_struct_used_before_its_declaration(self):
        out = run_main("fn main() io { let p: P = P { y: 2, x: 1 }; print(p.x - p.y); }\n"
                       "struct P { x: int, y: int }")
        self.assertEqual(out, ["-1"])

    def test_errors(self):
        bad = {
            "struct P { x: int }\nfn f(p: P) -> int { return p.y; }": "no field 'y'",
            "struct P { x: int, y: int }\nfn f() -> P { return P { x: 1 }; }": "needs a value for y",
            "struct P { x: int }\nfn f() -> P { return P { x: 1, x: 2 }; }": "given twice",
            "struct P { q: [P] }\nfn f() {}": "contains itself",
            "struct P { x: int }\nfn f(p: P) { p.x = 1; }": "read-only",
            "struct P { x: [int] }\nfn f(p: P, q: P) -> bool { return p == q; }": "field by field",
            "fn f() { let a: [bool] = [false]; a[0] = 1; }": "expected bool",
            "fn f() { let g: [[int]] = [[1]]; g[0][0] = true; }": "expected int",
            "struct P { x: int }\nfn f() { let P: int = 1; }": "name of a struct",
            "fn f() -> int { return 'ab'; }": "one character",
        }
        for src, msg in bad.items():
            with self.assertRaises(YorError, msg=src) as cm:
                parse(src)
            self.assertIn(msg, str(cm.exception), src)

    def test_empty_and_i64_literals_adapt(self):
        p = parse("fn f() -> [i64] { let a: [[bool]] = []; return [1, 2]; }")
        self.assertIsNotNone(p)


class Values(unittest.TestCase):
    def test_copies_never_share(self):
        out = run_main("""
struct R { xs: [int] }
fn main() io {
  let g: [[int]] = [[0; 2]; 2];
  g[0][1] = 5;
  let h: [[int]] = g;
  h[1][0] = 7;
  let row: [int] = g[0];
  row[0] = 9;
  let r: R = R { xs: row };
  row[1] = 8;
  let rs: [R] = [r; 2];
  rs[0].xs[0] = -1;
  print(g); print(h); print(row); print(r); print(rs);
}""")
        self.assertEqual(out, ["[[0, 5], [0, 0]]", "[[0, 5], [7, 0]]", "[9, 8]", "{ xs: [9, 5] }",
                               "[{ xs: [-1, 5] }, { xs: [9, 5] }]"])

    def test_struct_equality(self):
        out = run_main("struct P { x: int, y: bool }\n"
                       "fn main() io { let a: P = P { x: 1, y: true }; let b: P = a; print(a == b); "
                       "b.y = false; print(a == b); print(a != b); }")
        self.assertEqual(out, ["true", "false", "true"])

    def test_path_write_out_of_bounds_is_caught(self):
        p = parse("fn f() -> int { let g: [[int]] = [[0]; 2]; g[1][3] = 1; return 0; }")
        from yorc.interp import Violation
        with self.assertRaises(Violation):
            Interp(p).call("f", [])


class Proofs(unittest.TestCase):
    def test_wrong_field_is_caught_with_a_readable_counterexample(self):
        src = MINMAX.replace("m.HI = a[i]", "m.lo = a[i]")
        vs, rep = verdicts(src)
        self.assertEqual(vs["min_max"], "FAILED")
        text = render(report(parse(src), rep))
        self.assertIn("the result's lo is at most a[k]", text)
        self.assertIn("m = { lo:", text)

    def test_unknown_field_in_body_is_a_type_error(self):
        with self.assertRaises(YorError):
            parse(MINMAX)

    def test_i64_elements_carry_overflow_obligations(self):
        src = ("proved fn first_double(a: [i64]) -> i64\n  requires len(a) > 0\n  ensures result == a[0] * 2\n"
               "{ return a[0] * 2; }")
        obs = FnVerifier(parse(src), parse(src).fns["first_double"]).run()
        self.assertTrue(any(o.kind == "no i64 overflow" and o.status == "failed" for o in obs))
        fixed = src.replace("requires len(a) > 0", "requires len(a) > 0 && -1000 <= a[0] && a[0] <= 1000")
        p = parse(fixed)
        self.assertTrue(all(o.status == "proved" for o in FnVerifier(p, p.fns["first_double"]).run()))

    def test_unwritten_fields_survive_a_loop(self):
        src = """
struct Acc { n: int, total: int }
proved fn f(k: int) -> int
  requires k >= 0
  ensures result == k
{
  let acc: Acc = Acc { n: k, total: 0 };
  let i: int = 0;
  while i < k
    invariant 0 <= i && i <= k
    decreases k - i
  { acc.total = acc.total + 1; i = i + 1; }
  return acc.n;
}"""
        p = parse(src)
        self.assertTrue(all(o.status == "proved" for o in FnVerifier(p, p.fns["f"], cross=True).run()))

    def test_compiler_refuses(self):
        p = parse(MINMAX.replace("m.HI", "m.hi"))
        self.assertIn("records", compilable(p, p.fns["min_max"]))
        p = parse("proved fn f(a: [bool]) -> int { return len(a); }")
        self.assertIn("[bool]", compilable(p, p.fns["f"]))
        p = parse('proved fn f() -> int { let s: str = "hi"; return s[0]; }')
        self.assertIsNone(compilable(p, p.fns["f"]))      # strings are [int], which compiles

    def test_cache_key_follows_struct_definitions(self):
        a = parse("struct P { x: int }\nproved fn f(p: P) -> int { return 0; }")
        b = parse("struct P { x: i64 }\nproved fn f(p: P) -> int { return 0; }")
        args = ("proof", "f", {"f": "same"}, {}, {}, None)
        self.assertNotEqual(_key(*args, struct_texts(a)), _key(*args, struct_texts(b)))
        self.assertEqual(_key(*args, {}), _key(*args))   # programs without structs keep their keys


class Examples(unittest.TestCase):
    """The three examples reach `yor done` in a fresh process, separate checker included."""

    def test_examples_are_done(self):
        tmp = tempfile.mkdtemp()
        try:
            for name in ("strings.yor", "records.yor", "grids.yor"):
                path = os.path.join(tmp, name)
                shutil.copy(os.path.join(EX, name), path)
                for cmd in ("check", "done"):
                    r = subprocess.run([sys.executable, "-m", "yorc", cmd, path, *(["--jobs", "2"] if cmd == "check" else [])],
                                       cwd=ROOT, capture_output=True, text=True, timeout=1200)
                    self.assertEqual(r.returncode, 0, f"{cmd} {name}:\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}")
                self.assertIn("DONE", r.stdout)
                r = subprocess.run([sys.executable, "-m", "yorc", "build", path], cwd=ROOT,
                                   capture_output=True, text=True, timeout=900)
                if name == "strings.yor":       # strings are [int]: they compile, and the machine code is checked
                    self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])
                else:
                    self.assertNotEqual(r.returncode, 0)
                    self.assertIn("compiles int, i64, bool and [int] only", r.stdout + r.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
