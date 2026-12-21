"""The two kinds of project rules working together: rule blocks written in the module (`rule "..." for fn`)
and named effects, data labels and md-imported policies kept in the lock (F.rules.json)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from yorc.lang import parse, YorError      # noqa: E402
from yorc import rules                      # noqa: E402

SRC = """
effect db "database access";

rule "only the repository layer touches the database"
  for fn(row: int)
  effects { db }

rule "nothing reaches the network"
  for fn
  effects { io, panic, db }

trusted "host binding: store one row" fn db_put(row: int) -> int
  effects { db }
  ensures result >= 0
{
  return 0;
}

tested fn save(row: int, email: private str) -> int
  effects { db }
  ensures result >= 0
{
  return db_put(row);
}
"""

MD = """# Rules

- Nothing in this module prints.
"""


def yor(*args, cwd):
    env = dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run([sys.executable, "-m", "yorc", *args], cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=600)


class RuleBlocksAndNamedEffects(unittest.TestCase):
    def test_rule_effects_take_named_effects(self):
        prog = parse(SRC)
        self.assertEqual(prog.rules[0].effects, {"db"})
        self.assertIn("db", prog.effects)

    def test_rule_ceiling_covers_named_and_builtin_effects(self):
        bad = SRC + "\ntested fn ping(row: int) -> int\n  effects { net }\n  ensures result == 200\n{\n" \
                    "  return http_post([1], [row]);\n}\n"
        with self.assertRaises(YorError) as cm:
            parse(bad)
        m = str(cm.exception)
        self.assertIn("nothing reaches the network", m)
        self.assertIn("no `net` in its effects", m)

    def test_unknown_effect_in_rule(self):
        with self.assertRaises(YorError) as cm:
            parse('rule "r" for fn effects { cache }\nfn f() -> int { return 1; }\n')
        self.assertIn("unknown effect 'cache'", str(cm.exception))

    def test_lock_records_rules_effects_and_labels(self):
        lk = rules.lock_of_source(SRC)
        self.assertEqual(set(lk["module_rules"]), {"only the repository layer touches the database",
                                                   "nothing reaches the network"})
        self.assertEqual(lk["named_effects"], ["db"])
        self.assertEqual(lk["functions"]["save"]["labels"], {"email": "private"})
        weaker = SRC.replace('effect db "database access";\n', "").replace("io, panic, db", "io, panic") \
            .replace("effects { db }", "effects { io }")
        msgs = [m for _, _, m in rules.problems(parse(weaker, check_rules=False), lk)]
        self.assertTrue(any("named effect `db` is no longer declared" in m for m in msgs), msgs)
        self.assertTrue(any("only the repository layer" in m and "changed" in m for m in msgs), msgs)


class OneRulesCommand(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        open(os.path.join(self.d, "m.yor"), "w").write(SRC)
        open(os.path.join(self.d, "RULES.md"), "w").write(MD)

    def test_listing_shows_every_kind_of_rule(self):
        r = yor("rules", "m.yor", cwd=self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('rule "only the repository layer touches the database"', r.stdout)
        self.assertIn("effect `db` (database access)", r.stdout)
        self.assertIn("save: email private", r.stdout)
        self.assertEqual(yor("rules", "import", "RULES.md", "m.yor", "--write", cwd=self.d).returncode, 0)
        r = yor("rules", "m.yor", cwd=self.d)
        self.assertIn("Nothing in this module prints", r.stdout)       # the policy, with its md text
        self.assertIn('rule "nothing reaches the network"', r.stdout)  # and the rule blocks
        self.assertIn("save: locked contract", r.stdout)
        self.assertEqual(yor("rules", "show", "m.yor", cwd=self.d).stdout, r.stdout)
        d = json.loads(yor("rules", "m.yor", "--json", cwd=self.d).stdout)
        self.assertTrue(d["policies"] and d["rule_blocks"] and d["named_effects"] and d["locked"])
        self.assertEqual(yor("rules", "check", "m.yor", cwd=self.d).returncode, 0)

    def test_lock_keeps_policies_and_refuses_weaker(self):
        self.assertEqual(yor("rules", "import", "RULES.md", "m.yor", "--write", cwd=self.d).returncode, 0)
        n = len(json.load(open(os.path.join(self.d, "m.rules.json")))["policies"])
        self.assertGreater(n, 0)
        self.assertEqual(yor("lock", "m.yor", cwd=self.d).returncode, 0)
        lk = json.load(open(os.path.join(self.d, "m.rules.json")))
        self.assertEqual(len(lk["policies"]), n)
        self.assertTrue(lk["module_rules"])
        # dropping a label is a weakening: a plain lock refuses, the owner's lock writes (and keeps the policies)
        open(os.path.join(self.d, "m.yor"), "w").write(SRC.replace("email: private str", "email: str"))
        r = yor("lock", "m.yor", cwd=self.d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--owner", r.stderr)
        self.assertEqual(yor("lock", "m.yor", "--owner", cwd=self.d).returncode, 0)
        self.assertEqual(len(json.load(open(os.path.join(self.d, "m.rules.json")))["policies"]), n)

    def test_next_points_to_the_rules_listing(self):
        open(os.path.join(self.d, "m.yor"), "a").write(
            "\ntested fn ping(row: int) -> int\n  effects { net }\n  ensures result == 200\n{\n"
            "  return http_post([1], [row]);\n}\n")
        out = json.loads(yor("next", "m.yor", cwd=self.d).stdout)
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("keeps the project rule", out["next"])
        self.assertIn("`yor rules F.yor`", out["next"])
        self.assertIn("NOT DONE: conflicts with project rule", out["next"])


if __name__ == "__main__":
    unittest.main()
