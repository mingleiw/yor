"""Rules an md harness usually states, enforced by yor: named effects, data labels, project policies, and
`yor rules import` (md file -> locked policies)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from yorc.lang import parse, Parser, YorError       # noqa: E402
from yorc.interp import Interp                       # noqa: E402

BASE = """
effect db "database access";
effect net "network access";

trusted "host binding: runs one parameterized statement" fn db_exec(q: clean str, email: private str) -> int
  effects { db }
  ensures result >= 0
{
  return len(q);
}

pure fn no_quote(s: str, n: int) -> bool
  requires 0 <= n && n <= len(s)
  = forall i in 0..n: s[i] != 39;

tested fn checked_name(s: untrusted str) -> clean str
  effects { panic }
  ensures no_quote(result, len(result))
{
  for i in 0..len(s) invariant no_quote(s, i) {
    if s[i] == 39 { panic("quote in name"); }
  }
  return s;
}

tested fn domain_len(email: private str) -> public int
  ensures result >= 0 && result <= len(email)
{
  let at: int = 0;
  for i in 0..len(email) invariant 0 <= at && at <= i { if email[i] == 64 { at = i + 1; } }
  return len(email) - at;
}

tested fn save_user(name: untrusted str, email: private str) -> int
  effects { db, panic }
  ensures result >= 0
{
  let n: int = db_exec(checked_name(name), email);
  return n;
}
"""


def errs(src):
    try:
        parse(src)
    except YorError as e:
        return str(e)
    return ""


class NamedEffects(unittest.TestCase):
    def test_base_is_accepted_and_runs(self):
        self.assertEqual(errs(BASE), "")
        self.assertEqual(Interp(parse(BASE)).call("save_user", [[98, 111], [97, 64, 98]]), 2)

    def test_caller_must_list_callee_effect(self):
        src = BASE.replace("effects { db, panic }", "effects { panic }")
        self.assertIn("has the effect db (database access)", errs(src))

    def test_effect_must_be_declared(self):
        self.assertIn("unknown effect 'nett'", errs(BASE + "\nfn f() effects { nett } { }\n"))

    def test_builtin_names_cannot_be_redeclared(self):
        self.assertIn("built-in effect", errs("effect io;\nfn f() { }"))

    def test_draft_also_checked(self):
        src = BASE + "\nfn g() -> int { return db_exec(\"x\", \"y\"); }\n"
        self.assertIn("has the effect db", errs(src))

    def test_effect_shows_in_row(self):
        from yorc.effects import row
        self.assertIn("db", row(parse(BASE).fns["save_user"]))


class DataLabels(unittest.TestCase):
    def test_private_never_printed(self):
        src = BASE + "\nfn log_user(email: private str) io { print_text(email); }\n"
        self.assertIn("prints private data", errs(src))

    def test_private_through_variables_and_arrays(self):
        src = BASE + ("\nfn log_user(email: private str) io { let a: [int] = [0, 0]; a[0] = email[0]; "
                      "let b: int = a[0] + 1; print(b); }\n")
        self.assertIn("prints private data", errs(src))

    def test_redacted_value_may_be_printed(self):
        src = BASE + "\nfn log_user(email: private str) io { print(domain_len(email)); }\n"
        self.assertEqual(errs(src), "")

    def test_length_is_not_private(self):
        self.assertEqual(errs(BASE + "\nfn f(email: private str) io { print(len(email)); }\n"), "")

    def test_private_not_returned_unlabeled(self):
        src = BASE + "\nfn f(email: private str) -> int { return email[0]; }\n"
        self.assertIn("returns private data", errs(src))
        src = BASE + "\nfn f(email: private str) -> private int { return email[0]; }\n"
        self.assertEqual(errs(src), "")

    def test_private_not_passed_to_unlabeled_param(self):
        src = BASE + "\nfn h(x: str) -> int { return 0; }\nfn f(email: private str) -> int { return h(email); }\n"
        self.assertIn("isn't labeled private", errs(src))

    def test_secret_param_accepts_private(self):
        src = BASE + ("\nfn h(x: secret str) -> int { return 0; }\n"
                      "fn f(email: private str) -> int { return h(email); }\n")
        self.assertEqual(errs(src), "")

    def test_untrusted_never_reaches_clean_param(self):
        src = BASE.replace("db_exec(checked_name(name), email)", "db_exec(name, email)")
        self.assertIn("only takes clean data", errs(src))

    def test_untrusted_never_printed(self):
        src = BASE + "\nfn f(s: untrusted str) io { print_text(s); }\n"
        self.assertIn("prints untrusted input", errs(src))

    def test_untrusted_not_laundered_through_helper(self):
        # a helper that returns its argument keeps the label (summary of what reaches the result)
        src = BASE + ("\nfn ident(s: untrusted str) -> untrusted str { return s; }\n"
                      "fn f(s: untrusted str) -> int effects { db } { return db_exec(ident(s), \"\"); }\n")
        self.assertIn("only takes clean data", errs(src))

    def test_helper_whose_result_ignores_input_is_fine(self):
        src = BASE + ("\nfn count(s: untrusted str) -> int { return 3; }\n"
                      "fn f(s: untrusted str) io { print(count(s)); }\n")
        self.assertEqual(errs(src), "")

    def test_validator_needs_evidence_and_ensures(self):
        src = BASE.replace("tested fn checked_name", "fn checked_name").replace("tested fn save_user", "fn save_user")
        self.assertIn("needs evidence", errs(src))
        src = BASE.replace("  ensures no_quote(result, len(result))\n", "")
        self.assertIn("must promise what its result satisfies", errs(src))

    def test_labels_not_on_pure(self):
        self.assertIn("data labels go on the code", errs("pure fn p(x: private int) -> int = x;"))

    def test_two_labels_refused(self):
        self.assertIn("two labels", errs("fn f(x: private untrusted int) { }"))

    def test_struct_named_like_label_still_parses(self):
        self.assertEqual(errs("struct clean { v: int }\nfn f(x: clean) -> clean { return x; }"), "")


class Lock(unittest.TestCase):
    def lock(self, src=BASE, policies=None):
        from yorc.rules import lock_of_source
        return lock_of_source(src, policies)

    def problems(self, src, lock):
        from yorc.rules import problems
        return [m for _, _, m in problems(Parser(src).program(), lock)]

    def test_label_removal_refused(self):
        lk = self.lock()
        self.assertEqual(self.problems(BASE, lk), [])
        self.assertTrue(self.problems(BASE.replace("q: clean str", "q: str"), lk))
        self.assertTrue(self.problems(BASE.replace("name: untrusted str", "name: str"), lk))

    def test_new_validator_refused(self):
        lk = self.lock()
        src = BASE + "\ntested fn ok(s: untrusted str) -> clean str ensures len(result) >= 0 { return s; }\n"
        self.assertTrue(any("new validator" in m for m in self.problems(src, lk)))

    def test_host_binding_keeps_its_effect(self):
        lk = self.lock()
        src = BASE.replace("effects { db }\n  ensures result >= 0\n{\n  return len(q);",
                           "effects { }\n  ensures result >= 0\n{\n  return len(q);")
        self.assertTrue(any("dropped its effect `db`" in m for m in self.problems(src, lk)))

    def test_locked_function_gains_no_effect(self):
        lk = self.lock()
        src = BASE.replace("effects { db, panic }", "effects { db, net, panic }")
        self.assertTrue(any("added the effect `net`" in m for m in self.problems(src, lk)))


class Policies(unittest.TestCase):
    def check(self, src, pol):
        from yorc.rules import lock_of_source, problems
        lk = lock_of_source(BASE, [dict(pol, md="the rule", source="RULES.md line 1")])
        return [m for _, _, m in problems(Parser(src).program(), lk)]

    def test_no_effect_applies_to_new_functions(self):
        pol = {"kind": "no_effect", "effect": "io"}
        self.assertEqual(self.check(BASE, pol), [])
        out = self.check(BASE + "\nfn dbg() io { print(1); }\n", pol)
        self.assertTrue(out and "the project rule \"the rule\" (RULES.md line 1)" in out[0])

    def test_no_effect_named_with_exceptions(self):
        pol = {"kind": "no_effect", "effect": "db", "fns": ["*"], "except": ["save_*"]}
        self.assertEqual(self.check(BASE, pol), [])     # db_exec is the locked binding, save_user is allowed
        src = BASE + "\nfn audit() -> int effects { db } { return db_exec(\"q\", \"e\"); }\n"
        self.assertTrue(self.check(src, pol))

    def test_no_effect_panic_counts_drafts(self):
        pol = {"kind": "no_effect", "effect": "panic", "fns": ["f"]}
        self.assertTrue(self.check(BASE + "\nfn f() -> int { return 1; }\n", pol))
        self.assertEqual(self.check(BASE + "\ntested fn f() -> int ensures result == 1 { return 1; }\n", pol), [])

    def test_label_policy_by_name(self):
        pol = {"kind": "label", "label": "private", "params": "email|phone"}
        self.assertEqual(self.check(BASE, pol), [])
        self.assertTrue(self.check(BASE + "\nfn f(phone: str) { }\n", pol))
        self.assertEqual(self.check(BASE + "\nfn f(phone: private str) { }\n", pol), [])

    def test_sink_policy(self):
        pol = {"kind": "sink", "fns": ["*exec*"], "params": "^q$"}
        self.assertEqual(self.check(BASE, pol), [])
        self.assertTrue(self.check(BASE.replace("q: clean str", "q: str"), pol))

    def test_min_claim(self):
        pol = {"kind": "min_claim", "claim": "tested"}
        self.assertEqual(self.check(BASE, pol), [])
        self.assertTrue(self.check(BASE + "\nfn f() { }\n", pol))

    def test_steps_bound(self):
        pol = {"kind": "steps_bound", "fns": ["save_user"]}
        self.assertTrue(self.check(BASE, pol))

    def test_no_new_trusted(self):
        pol = {"kind": "no_new_trusted"}
        self.assertEqual(self.check(BASE, pol), [])
        self.assertTrue(self.check(BASE + "\ntrusted \"lib\" fn http(u: str) -> int { return 0; }\n", pol))

    def test_only_callers(self):
        pol = {"kind": "only_callers", "callee": "db_exec", "callers": ["save_*"]}
        self.assertEqual(self.check(BASE, pol), [])
        src = BASE + "\nfn audit() -> int effects { db } { return db_exec(\"q\", \"e\"); }\n"
        self.assertTrue(self.check(src, pol))

    def test_frozen(self):
        prog = Parser(BASE).program()
        pol = {"kind": "frozen", "fn": "checked_name", "text": " ".join(prog.fns["checked_name"].source.split())}
        self.assertEqual(self.check(BASE, pol), [])
        self.assertTrue(self.check(BASE.replace("panic(\"quote in name\")", "panic(\"quote\")"), pol))


MD = """# Rules

## Data
- Never log or print a user's `email` or phone number.
- User input must be validated before it reaches a SQL query.
- Compare tokens in constant time.

## Architecture
- Only `save_user` may talk to the database.
- No network calls anywhere in this module.
- Never modify a list the caller passed in.
- Don't call `db_exec` directly; use `save_user`.

## Quality
- Every function must have tests.
- `save_user` never crashes, whatever the input.
- Nothing in this module prints.
- No new dependencies.
- Commit messages use the imperative mood.
- Keep functions small and readable.
"""


class Import(unittest.TestCase):
    def report(self):
        from yorc.mdrules import import_md
        rep, lock = import_md(BASE, MD)
        return {r["line"]: r for r in rep}, lock

    def test_statuses(self):
        rep, lock = self.report()
        st = {ln: r["status"] for ln, r in rep.items()}
        self.assertEqual(st[4], "enforced")
        self.assertEqual(st[5], "enforced")
        self.assertEqual(st[11], "language")
        self.assertEqual(st[18], "enforced")     # no new dependencies: no new trusted functions
        self.assertEqual(st[19], "cannot")
        self.assertEqual(st[20], "cannot")
        kinds = [p["kind"] for p in lock["policies"]]
        for k in ("label", "sink", "no_effect", "only_callers", "min_claim", "no_new_trusted"):
            self.assertIn(k, kinds)

    def test_policy_contents(self):
        rep, _ = self.report()
        p9 = rep[9]["policies"][0]
        self.assertEqual((p9["kind"], p9["effect"], p9["except"]), ("no_effect", "db", ["save_user"]))
        p10 = rep[10]["policies"][0]
        self.assertEqual((p10["kind"], p10["effect"]), ("no_effect", "net"))
        p12 = rep[12]["policies"][0]
        self.assertEqual((p12["callee"], p12["callers"]), ("db_exec", ["save_user"]))
        self.assertEqual(rep[16]["policies"][0]["fns"], ["save_user"])
        self.assertEqual(rep[5]["policies"][1]["kind"], "sink")
        self.assertNotIn("email", rep[5]["policies"][1]["params"])
        self.assertIn("md", p9)
        self.assertEqual(p9["source"], "RULES.md line 9")

    def test_breaks_today_are_listed(self):
        rep, _ = self.report()
        # save_user has panic in its effects, so the never-crashes rule is broken by the code as it is
        self.assertTrue(rep[16]["breaks_now"])
        self.assertEqual(rep[4]["breaks_now"], [])

    def test_cli_import_write_then_enforce(self):
        d = tempfile.mkdtemp()
        f, md = os.path.join(d, "m.yor"), os.path.join(d, "RULES.md")
        open(f, "w").write(BASE.replace("effects { db, panic }", "effects { db }")
                           .replace("db_exec(checked_name(name), email)", "db_exec(\"\", email)")
                           + "\ntested fn tick() -> int ensures result == 1 { return 1; }\n")
        open(md, "w").write(MD)
        env = dict(os.environ, PYTHONPATH=ROOT)
        r = subprocess.run([sys.executable, "-m", "yorc", "rules", "import", md, f, "--write"], env=env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("policies", r.stdout)
        from yorc.rules import read_lock
        lk = read_lock(f)[0]                      # written into m.yor (the default storage)
        self.assertTrue(lk["policies"])
        r = subprocess.run([sys.executable, "-m", "yorc", "rules", "show", f], env=env, capture_output=True, text=True)
        self.assertIn("Only `save_user` may talk to the database", r.stdout)
        # `yor lock` keeps the policies
        subprocess.run([sys.executable, "-m", "yorc", "lock", f], env=env, check=True, capture_output=True)
        self.assertEqual(len(read_lock(f)[0]["policies"]), len(lk["policies"]))
        # an agent adds a printing debug helper: every command refuses it, quoting the md rule
        open(f, "a").write("\ntested fn dbg() -> int io ensures result == 0 { print(0); return 0; }\n")
        r = subprocess.run([sys.executable, "-m", "yorc", "call", f, "tick", "[]"], env=env,
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Nothing in this module prints", r.stdout + r.stderr)
        r = subprocess.run([sys.executable, "-m", "yorc", "next", f], env=env, capture_output=True, text=True)
        out = json.loads(r.stdout)
        self.assertEqual(out["status"], "ERROR")
        self.assertIn("keeps the project rule", out["next"])
        r = subprocess.run([sys.executable, "-m", "yorc", "rules", "check", f], env=env, capture_output=True,
                           text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("'dbg' has `io`", r.stdout)


class CallTakesText(unittest.TestCase):
    def test_json_string_is_text(self):
        d = tempfile.mkdtemp()
        f = os.path.join(d, "t.yor")
        open(f, "w").write("fn n(s: str) -> int { return len(s); }\n")
        env = dict(os.environ, PYTHONPATH=ROOT)
        r = subprocess.run([sys.executable, "-m", "yorc", "call", f, "n", '["abc"]'], env=env, capture_output=True,
                           text=True)
        self.assertEqual(json.loads(r.stdout.splitlines()[0])["result"], 3, r.stdout + r.stderr)


class ResultLabels(unittest.TestCase):
    def test_verdict_about_private_and_untrusted_data(self):
        src = """
tested fn ok(p: untrusted str, k: private str) -> public clean bool
  ensures result == (len(p) == len(k))
{ return len(p) == len(k) && (len(p) == 0 || p[0] == k[0] || true); }
fn use(p: untrusted str, k: private str) io { if ok(p, k) { print(1); } print(if ok(p, k) then 1 else 0); }
"""
        self.assertEqual(errs(src), "")

    def test_bad_combinations_refused(self):
        self.assertIn("two that fit together", errs("fn f() -> private public int { return 0; }"))
        self.assertIn("two that fit together", errs("fn f() -> untrusted clean int { return 0; }"))


class SeparateChecker(unittest.TestCase):
    def test_done_accepts_labels_and_named_effects(self):
        src = """
effect db "database access";
trusted "host binding" fn put(id: int, email: private str) -> int effects { db } ensures result == id { return id; }
proved fn redact(email: private str) -> public int ensures result == len(email) { return len(email); }
proved fn save(id: int, email: private str) -> int effects { db } ensures result == id { return put(id, email); }
"""
        d = tempfile.mkdtemp()
        f = os.path.join(d, "s.yor")
        open(f, "w").write(src)
        env = dict(os.environ, PYTHONPATH=ROOT)
        subprocess.run([sys.executable, "-m", "yorc", "check", f, "--no-cache"], env=env, capture_output=True)
        r = subprocess.run([sys.executable, "-m", "yorc", "done", f], env=env, capture_output=True, text=True)
        self.assertIn("DONE", r.stdout.splitlines()[0], r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
