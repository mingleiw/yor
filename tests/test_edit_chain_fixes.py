"""Fixes made during the edit-chain eval (bench/edits): rules that drift as code is edited over many tickets."""
import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from yorc.lang import parse, YorError                   # noqa: E402
from yorc.interp import Interp, Violation                # noqa: E402
from yorc.testing import run_tests                       # noqa: E402
from yorc.module import parse_file, read_source, locate  # noqa: E402
from yorc import rules                                   # noqa: E402
from yorc.verify import FnVerifier as Verifier           # noqa: E402


def yor(*args, cwd):
    env = dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run([sys.executable, "-m", "yorc", *args], cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=900)


# --------------------------------------------------------------- a steps bound counts the work hidden in a line
BATCH = """
pure fn ok(b: [int]) -> bool = forall k in 0..len(b): b[k] >= 0;

tested fn apply(balances: [int], ops: [int]) -> [int]
  requires forall k in 0..len(balances): balances[k] >= 0
  effects { steps <= 2 * len(ops) + 2 * len(balances) + 10 }
  ensures len(result) == len(balances)
{
  let b: [int] = balances;
  for g in 0..len(ops) / 3
    invariant len(b) == len(balances)
  {
    let s: int = ops[3 * g];
    let d: int = ops[3 * g + 1];
    let a: int = ops[3 * g + 2];
    PRE
    if 0 <= s && s < len(b) && 0 <= d && d < len(b) && s != d && a >= 1 && CHECK {
      b[s] = b[s] - a;
      b[d] = b[d] + a;
    }
  }
  return b;
}
"""

ONE = """
tested fn one(balances: [int], s: int, d: int, a: int) -> [int]
  ensures len(result) == len(balances)
{
  let out: [int] = balances;
  if 0 <= s && s < len(out) && 0 <= d && d < len(out) && s != d && a >= 1 && a <= out[s] {
    out[s] = out[s] - a;
    out[d] = out[d] + a;
  }
  return out;
}

tested fn apply(balances: [int], ops: [int]) -> [int]
  effects { steps <= 2 * len(ops) + 2 * len(balances) + 10 }
  ensures len(result) == len(balances)
{
  let b: [int] = balances;
  for g in 0..len(ops) / 3
    invariant len(b) == len(balances)
  {
    b = one(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2]);
  }
  return b;
}
"""


class StepsCountHiddenWork(unittest.TestCase):
    def test_linear_batch_passes(self):
        prog = parse(BATCH.replace("CHECK", "a <= b[s]").replace("PRE", ""))
        self.assertIsNone(run_tests(prog, prog.fns["apply"])["failure"])

    def test_pure_call_per_pass_is_caught(self):
        # the refactor that made apply_batch quadratic in the chain eval: a pure check over every balance per group
        prog = parse(BATCH.replace("CHECK", "a <= b[s] && fine").replace("PRE", "let fine: bool = ok(b);"))
        f = run_tests(prog, prog.fns["apply"])["failure"]
        self.assertIsNotNone(f)
        self.assertEqual(f["kind"], "steps bound")
        self.assertIn("larger", f["message"])

    def test_copy_per_pass_is_caught(self):
        # the other refactor: a helper that copies the balances for every group
        prog = parse(ONE)
        self.assertEqual(run_tests(prog, prog.fns["apply"])["failure"]["kind"], "steps bound")

    def test_copy_costs_its_length(self):
        prog = parse("""
tested fn f(a: [int]) -> int
  effects { steps <= 3 }
{
  let b: [int] = a;
  return len(b);
}""")
        Interp(prog).call("f", [[1, 2]])
        with self.assertRaises(Violation) as cm:
            Interp(prog).call("f", [[1, 2, 3, 4, 5]])
        self.assertEqual(cm.exception.kind, "steps bound")

    def test_contracts_stay_free(self):
        prog = parse("""
tested fn f(a: [int]) -> int
  requires forall k in 0..len(a): a[k] >= 0
  effects { steps <= 2 }
  ensures forall k in 0..len(a): a[k] <= a[k] + result
{
  return 0;
}""")
        self.assertEqual(Interp(prog).call("f", [list(range(500))]), 0)

    def test_prover_charges_copies(self):
        src = """
proved fn f(a: [int]) -> int
  effects { steps <= BOUND }
{
  let b: [int] = a;
  return 0;
}"""
        ok = Verifier(parse(src.replace("BOUND", "len(a)")), parse(src.replace("BOUND", "len(a)")).fns["f"]).run()
        prog = parse(src.replace("BOUND", "1"))
        bad = Verifier(prog, prog.fns["f"]).run()
        steps = lambda obs: [o.status for o in obs if o.kind == "steps bound"]
        self.assertEqual(steps(ok), ["proved"])
        self.assertNotEqual(steps(bad), ["proved"])

    def test_prover_refuses_costly_pure_call_under_a_bound(self):
        prog = parse("""
pure fn ok(b: [int]) -> bool = forall k in 0..len(b): b[k] >= 0;

proved fn f(a: [int]) -> bool
  effects { steps <= 1000000 }
{
  return ok(a);
}""")
        obs = [o for o in Verifier(prog, prog.fns["f"]).run() if o.kind == "steps bound"]
        self.assertTrue(any(o.status == "failed" and "pure" in o.text for o in obs))


# --------------------------------------------------------------- modules over several files
class Modules(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        open(os.path.join(self.d, "main.yor"), "w").write(
            'use "checks.yor";\n\ntested fn add1(x: int) -> int\n  requires ok(x)\n  ensures result == x + 1\n'
            '{\n  return inc(x);\n}\n')
        open(os.path.join(self.d, "checks.yor"), "w").write(
            'pure fn ok(x: int) -> bool = x >= 0 && x < 1000;\n\ntested fn inc(y: int) -> int\n'
            '  ensures result == y + 1\n{\n  return y + 1;\n}\n')

    def test_functions_join(self):
        prog = parse_file(os.path.join(self.d, "main.yor"))
        self.assertEqual(sorted(prog.fns), ["add1", "inc", "ok"])
        self.assertEqual(Interp(prog).call("add1", [4]), 5)

    def test_lines_map_back(self):
        src, origins = read_source(os.path.join(self.d, "main.yor"))
        line = src.splitlines().index("tested fn inc(y: int) -> int") + 1
        f, k = locate(origins, line)
        self.assertEqual((os.path.basename(f), k), ("checks.yor", 3))

    def test_error_names_the_used_file(self):
        open(os.path.join(self.d, "checks.yor"), "a").write("\nfn broken( {\n")
        with self.assertRaises(YorError) as cm:
            parse_file(os.path.join(self.d, "main.yor"))
        self.assertIn("checks.yor line", str(cm.exception))

    def test_lock_follows_a_moved_function(self):
        prog = parse_file(os.path.join(self.d, "main.yor"))
        lock = rules.lock_of_source(read_source(os.path.join(self.d, "main.yor"))[0])
        self.assertEqual(rules.problems(prog, lock), [])
        open(os.path.join(self.d, "checks.yor"), "w").write(
            'pure fn ok(x: int) -> bool = x >= 0 && x < 1000;\n\ntested fn inc(y: int) -> int\n{\n  return y + 1;\n}\n')
        msgs = [m for _, _, m in rules.problems(parse_file(os.path.join(self.d, "main.yor")), lock)]
        self.assertTrue(any("inc" in m and "ensures" in m for m in msgs))

    def test_used_file_alone_answers_to_the_module_rules(self):
        main = os.path.join(self.d, "main.yor")
        text = open(main).read()
        open(main, "w").write('rule "nothing prints"\n  for fn\n  effects { }\n\n' + text)
        r = yor("check", "checks.yor", cwd=self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        open(os.path.join(self.d, "checks.yor"), "a").write(
            "\ntested fn shout(x: int)\n  effects { io }\n{\n  print(x);\n}\n")
        r = yor("check", "checks.yor", cwd=self.d)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("part of the module main.yor", r.stderr)
        self.assertIn("nothing prints", r.stderr)

    def test_done_with_a_used_file(self):
        # the separate checker reads the used files too: before, its source hash never matched
        r = yor("next", "main.yor", "--allow-tested", cwd=self.d)
        self.assertEqual(json.loads(r.stdout)["status"], "DONE", r.stdout + r.stderr)


# --------------------------------------------------------------- module rules cover functions added later
RULED = """
rule "nothing in this module prints"
  for fn
  effects { }

rule "no balance may ever become negative"
  for fn(balances: [int]) -> [int]
  requires forall k in 0..len(balances): balances[k] >= 0
  ensures forall k in 0..len(result): result[k] >= 0

rule "the stored token is secret"
  for fn(secret: [int])
  secret secret

tested fn withdraw(balances: [int], acct: int, amount: int) -> [int]
  requires forall k in 0..len(balances): balances[k] >= 0
  requires 0 <= acct && acct < len(balances)
  requires 1 <= amount && amount <= balances[acct]
  ensures forall k in 0..len(result): result[k] >= 0
{
  let out: [int] = balances;
  out[acct] = out[acct] - amount;
  return out;
}
"""


class ModuleRules(unittest.TestCase):
    def test_kept(self):
        prog = parse(RULED)
        self.assertEqual([r.name for r in prog.rules][:2], ["nothing in this module prints",
                                                            "no balance may ever become negative"])

    def test_new_function_missing_a_clause(self):
        src = RULED + """
tested fn deposit(balances: [int], acct: int, amount: int) -> [int]
  requires 0 <= acct && acct < len(balances)
{
  let out: [int] = balances;
  out[acct] = out[acct] + amount;
  return out;
}"""
        with self.assertRaises(YorError) as cm:
            parse(src)
        m = str(cm.exception)
        self.assertIn("'deposit' breaks project rule \"no balance may ever become negative\"", m)
        self.assertIn("requires forall k in 0..len(balances): balances[k] >= 0", m)
        self.assertIn("NOT DONE: conflicts with project rule", m)

    def test_effect_ceiling(self):
        src = RULED.replace("{\n  let out", "  effects { io }\n{\n  print(amount);\n  let out")
        with self.assertRaises(YorError) as cm:
            parse(src)
        self.assertIn("nothing in this module prints", str(cm.exception))

    def test_secret_rule(self):
        src = RULED + """
tested fn check(secret: [int], given: [int]) -> bool
{
  return len(secret) == len(given);
}"""
        with self.assertRaises(YorError) as cm:
            parse(src)
        self.assertIn("mark it secret", str(cm.exception))
        parse(src.replace("check(secret: [int]", "check(secret: secret [int]"))

    def test_rule_does_not_cover_other_shapes(self):
        parse(RULED + "\ntested fn total(xs: [int]) -> int\n{\n  return len(xs);\n}\n")

    def test_lock_records_rules(self):
        lock = rules.lock_of_source(RULED)
        weaker = RULED.replace('rule "nothing in this module prints"\n  for fn\n  effects { }\n', "")
        msgs = [m for _, _, m in rules.problems(parse(weaker), lock)]
        self.assertTrue(any("nothing in this module prints" in m and "gone" in m for m in msgs))

    def test_lock_refuses_to_weaken_without_owner(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "m.yor")
        open(p, "w").write(RULED)
        self.assertEqual(yor("lock", "m.yor", cwd=d).returncode, 0)
        locked = open(p).read()          # the lock is in m.yor: edit the code, keep the lock
        open(p, "w").write(locked.replace("  requires 1 <= amount && amount <= balances[acct]\n", ""))
        r = yor("lock", "m.yor", cwd=d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--owner", r.stderr)
        self.assertEqual(yor("lock", "m.yor", "--owner", cwd=d).returncode, 0)

    def test_rules_command_lists_rules(self):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "m.yor"), "w").write(RULED)
        r = yor("rules", "m.yor", cwd=d)
        self.assertIn('rule "no balance may ever become negative"', r.stdout)
        self.assertIn("`secret` is secret", r.stdout)

    def test_separate_checker_skips_rule_blocks(self):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "m.yor"), "w").write(RULED)
        r = yor("next", "m.yor", "--allow-tested", cwd=d)
        self.assertEqual(json.loads(r.stdout)["status"], "DONE", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
