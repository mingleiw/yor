"""Features from both lines of work used together: recursive pure functions
(executable specs) over typed arrays and records, written with if-expressions,
and for loops whose invariants call a recursive pure function."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "yorcert"))

import yorcert as Y                                        # noqa: E402
from yorc.lang import parse                                # noqa: E402
from yorc.interp import Interp                             # noqa: E402
from yorc.verify import FnVerifier, pure_obligations       # noqa: E402

RECORDS = """
struct Cell { alive: bool, weight: int }

pure fn count_true(a: [bool], n: int) -> int
  requires 0 <= n && n <= len(a)
  decreases n
  = if n <= 0 then 0 else count_true(a, n - 1) + (if a[n - 1] then 1 else 0);

pure fn live_weight(cs: [Cell], n: int) -> int
  requires 0 <= n && n <= len(cs)
  decreases n
  = if n <= 0 then 0 else live_weight(cs, n - 1) + (if cs[n - 1].alive then cs[n - 1].weight else 0);

proved fn count_set(a: [bool]) -> int
  ensures result == count_true(a, len(a))
  ensures 0 <= result && result <= len(a)
{
  let c: int = 0;
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant c == count_true(a, i)
    invariant 0 <= c && c <= i
    decreases len(a) - i
  {
    if a[i] { c = c + 1; }
    i = i + 1;
  }
  return c;
}

proved fn total_live(cs: [Cell]) -> int
  ensures result == live_weight(cs, len(cs))
{
  let s: int = 0;
  let i: int = 0;
  while i < len(cs)
    invariant 0 <= i && i <= len(cs)
    invariant s == live_weight(cs, i)
    decreases len(cs) - i
  {
    s = s + (if cs[i].alive then cs[i].weight else 0);
    i = i + 1;
  }
  return s;
}
"""

FOR_SUM = """
pure fn sum(a: [int], n: int) -> int
  requires 0 <= n && n <= len(a)
  decreases n
  = if n <= 0 then 0 else sum(a, n - 1) + a[n - 1];

proved fn total(a: [int]) -> int
  ensures result == sum(a, len(a))
{
  let s: int = 0;
  for i in 0..len(a)
    invariant s == sum(a, i)
  {
    s = s + a[i];
  }
  return s;
}

proved fn total_twice(a: [int]) -> int
  ensures result == 2 * sum(a, len(a))
{
  let s: int = 0;
  for i in 0..len(a)
    invariant s == sum(a, i)
  {
    s = s + a[i];
  }
  let t: int = 0;
  for i in 0..len(a)
    invariant t == sum(a, i)
  {
    t = t + a[i];
  }
  return s + t;
}
"""


class RecursiveSpecsOverTypedData(unittest.TestCase):
    def test_if_expression_over_bool_array_and_record_field_is_proved(self):
        prog = parse(RECORDS)
        for name in ("count_true", "live_weight"):
            obs = pure_obligations(prog, prog.fns[name])
            self.assertTrue(obs)
            self.assertTrue(all(o.status == "proved" for o in obs), [(o.kind, o.status) for o in obs])
        for name in ("count_set", "total_live"):
            obs = FnVerifier(prog, prog.fns[name], 10000).run()
            self.assertTrue(all(o.status == "proved" for o in obs),
                            [(o.kind, o.status, o.text) for o in obs if o.status != "proved"])
        # the separate checker derives the same conditions itself and both solvers close them
        vcs = Y.all_vcs(RECORDS)
        for name in ("count_set", "total_live"):
            self.assertTrue(vcs[name])
            self.assertTrue(all(Y.z3_answer(v["smt"], 20000) == "unsat" for v in vcs[name]), name)
        it = Interp(prog)
        self.assertEqual(it.call("count_set", [[True, False, True, True]]), 3)
        cells = [{"alive": True, "weight": 5}, {"alive": False, "weight": 7}, {"alive": True, "weight": -2}]
        self.assertEqual(it.call("total_live", [cells]), 3)


class ForLoopWithRecursiveInvariant(unittest.TestCase):
    def test_for_loop_invariant_calling_recursive_sum_passes_done(self):
        prog = parse(FOR_SUM)
        for name in ("total", "total_twice"):
            obs = FnVerifier(prog, prog.fns[name], 10000).run()
            self.assertTrue(all(o.status == "proved" for o in obs),
                            [(o.kind, o.status, o.text) for o in obs if o.status != "proved"])
        self.assertEqual(Interp(prog).call("total_twice", [[4, -1, 6]]), 18)
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "for_sum.yor")
            with open(path, "w") as fh:
                fh.write(FOR_SUM)
            env = dict(os.environ, PYTHONPATH=ROOT)
            for cmd in ("check", "done"):
                r = subprocess.run([sys.executable, "-m", "yorc", cmd, path], cwd=ROOT, env=env,
                                   capture_output=True, text=True, timeout=1200)
                self.assertEqual(r.returncode, 0, f"{cmd}:\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}")
            self.assertTrue(r.stdout.startswith("DONE"), r.stdout[:2000])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
