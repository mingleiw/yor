"""Maps, sets, for loops, if-expressions and print_text, end to end."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from yorc.lang import parse, YorError, map_of, set_of, INT, BOOL, arr_of   # noqa: E402
from yorc import gates                                                     # noqa: E402
from yorc.interp import Interp, YMap, YSet, jsonable, from_json            # noqa: E402
from yorc.verify import FnVerifier                                         # noqa: E402
from yorc.compile import compilable                                        # noqa: E402
from yorc.mutate import mutation_report                                    # noqa: E402

EX = os.path.join(ROOT, "examples")


def run_main(src):
    it = Interp(parse(src))
    it.call("main", [])
    return it.out


def proved(src, name):
    p = parse(src)
    return [(o.kind, o.status) for o in FnVerifier(p, p.fns[name], cross=True).run()
            if o.status != "proved" or o.cross not in ("unsat", None)]


class FrontEnd(unittest.TestCase):
    def test_types(self):
        p = parse("fn f(m: {int: [bool]}, s: {i64}, ms: [{int}]) -> {bool: int} { return {}; }")
        f = p.fns["f"]
        self.assertEqual(f.params[0][1], map_of(INT, arr_of(BOOL)))
        self.assertEqual(str(f.params[1][1]), "{i64}")
        self.assertEqual(str(f.params[2][1]), "[{int}]")
        self.assertEqual(f.ret, map_of(BOOL, INT))

    def test_errors(self):
        bad = {
            "fn f(s: {int}) -> int { return s[0]; }": "set has no values",
            "fn f(m: {int: int}, n: {int: int}) -> bool { return m == n; }": "key by key",
            "fn f(m: {[int]: int}) {}": "keys are int, i64 or bool",
            "fn f(m: {int: int}) -> {int: int} { return add(m, 1); }": "takes a set",
            "fn f(s: {int}) -> bool { return true in s; }": "expected int",
            "fn f() -> int { let x: int = if true then 1; return x; }": "else",
            "fn f(a: [int]) { for i in 0..len(a) { i = 0; } }": "may not assign i",
            "fn main() io { print_text(5); }": "print_text takes a str",
        }
        for src, msg in bad.items():
            with self.assertRaises(YorError, msg=src) as cm:
                parse(src)
            self.assertIn(msg, str(cm.exception), src)

    def test_user_function_named_add_wins(self):
        out = run_main("fn add(a: int, b: int) -> int { return a + b; }\nfn main() io { print(add(2, 3)); }")
        self.assertEqual(out, ["5"])


class Running(unittest.TestCase):
    def test_values(self):
        out = run_main("""
fn main() io {
  let m: {int: int} = {2: 20, 1: 10};
  m[3] = 30;
  m[1] = 11;
  let n: {int: int} = m;
  n[9] = 0;
  let s: {int} = add(add({}, 5), 4);
  print(m); print(len(n)); print(2 in m); print(remove(s, 5)); print(m[3]);
  let total: int = 0;
  for i in 0..4 { total = total + i; }
  for i in 10..12 { total = total + i; }
  print(if total > 20 then total else 0 - total);
  print_text("ok\\tdone");
}""")
        self.assertEqual(out, ["{1: 11, 2: 20, 3: 30}", "4", "true", "{4}", "30", "27", "ok\tdone"])

    def test_missing_key_stops(self):
        from yorc.interp import Violation
        p = parse("fn f(m: {int: int}) -> int { return m[7]; }")
        with self.assertRaises(Violation) as cm:
            Interp(p).call("f", [YMap({1: 2})])
        self.assertEqual(cm.exception.kind, "missing key")

    def test_json_round_trip(self):
        import json
        v = {"m": YMap({2: YSet([1, 3]), -1: YSet()})}
        back = json.loads(json.dumps(v, default=jsonable), object_hook=from_json)
        self.assertEqual(back["m"], v["m"])


class Proofs(unittest.TestCase):
    FREQ = """
proved fn freq(a: [int]) -> {int: int}
  ensures forall k in 0..len(a): a[k] in result
{
  let m: {int: int} = {};
  for i in 0..len(a) invariant forall k in 0..i: a[k] in m {
    if a[i] in m { m[a[i]] = m[a[i]] + 1; } else { m[a[i]] = 1; }
  }
  return m;
}"""

    def test_frequency_map_proves_in_both_solvers(self):
        self.assertEqual(proved(self.FREQ, "freq"), [])

    def test_missing_key_is_found_with_a_counterexample(self):
        src = self.FREQ.replace("if a[i] in m { m[a[i]] = m[a[i]] + 1; } else { m[a[i]] = 1; }",
                                "m[a[i]] = m[a[i]] + 1;")
        rep = gates.check(parse(src), "t.yor", cases=30, proofs=False)
        fn = rep["functions"]["freq"]
        self.assertEqual(fn["verdict"], "FAILED")
        bad = [o for o in fn["obligations"] if o["status"] == "failed"]
        self.assertTrue(any(o["kind"] == "key in map" for o in bad), bad)

    def test_sizes_are_exact_for_built_values(self):
        src = """
proved fn f(x: int) -> int
  ensures result == 2
{
  let s: {int} = remove(add(add({x}, x + 1), x), x + 5);
  s = add(s, x);
  return len(s);
}"""
        self.assertEqual(proved(src, "f"), [])

    def test_parameter_maps_and_cond(self):
        src = """
proved fn get_or(m: {int: int}, k: int, d: int) -> int
  ensures result == (if k in m then m[k] else d)
{
  return if k in m then m[k] else d;
}"""
        self.assertEqual(proved(src, "get_or"), [])
        wrong = src.replace("return if k in m then m[k] else d;", "return m[k];")
        p = parse(wrong)
        self.assertTrue(any(o.kind == "key in map" and o.status == "failed"
                            for o in FnVerifier(p, p.fns["get_or"]).run()))

    def test_maps_in_records_and_arrays(self):
        src = """
struct Index { words: {int: int}, seen: [{int}] }
proved fn f() -> int
  ensures result == 7
{
  let ix: Index = Index { words: {}, seen: [{}; 2] };
  ix.words[3] = 7;
  ix.seen[1] = add(ix.seen[1], 4);
  if 4 in ix.seen[1] { return ix.words[3]; }
  return 0;
}"""
        self.assertEqual(proved(src, "f"), [])

    def test_undecided_mutants_are_run(self):
        p = parse(self.FREQ)
        rep = mutation_report(p, p.fns["freq"])
        self.assertTrue(rep)
        self.assertTrue(all("for_step" not in m["mutant"] for m in rep))
        self.assertFalse(any("i__hi" in m["mutant"] or "i + 1" in m["mutant"] for m in rep), rep)

    def test_compiler(self):
        p = parse(self.FREQ)
        self.assertIn("{int: int}", compilable(p, p.fns["freq"]))
        p = parse("proved fn s(a: [int]) -> int { let t: int = 0; for i in 0..len(a) { t = t + 1; } return t; }")
        self.assertIsNone(compilable(p, p.fns["s"]))


class Example(unittest.TestCase):
    def test_maps_example_is_done(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "maps.yor")
            shutil.copy(os.path.join(EX, "maps.yor"), path)
            for cmd, extra in (("check", ["--jobs", "2"]), ("done", [])):
                r = subprocess.run([sys.executable, "-m", "yorc", cmd, path, *extra], cwd=ROOT,
                                   capture_output=True, text=True, timeout=1500)
                self.assertEqual(r.returncode, 0, f"{cmd}:\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}")
            r = subprocess.run([sys.executable, "-m", "yorc", "run", path], cwd=ROOT,
                               capture_output=True, text=True, timeout=300)
            self.assertEqual(r.stdout.split("\n")[:5],
                             ["{1: 1, 3: 3}", "false", "true", "{ i: 1, j: 0 }", "{2, 5}"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
