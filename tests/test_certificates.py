"""Proof certificates and the separate checker (yorcert/yorcert.py)."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "yorcert"))

import yorcert as Y                      # noqa: E402
from yorc import gates                   # noqa: E402
from yorc.lang import parse              # noqa: E402
from yorc.verify import FnVerifier, pure_obligations       # noqa: E402
from yorc.certify import make            # noqa: E402

STDLIB = {"base64", "gzip", "hashlib", "json", "os", "re", "shutil", "subprocess", "sys", "tempfile"}


def src(name):
    with open(os.path.join(EX, name)) as fh:
        return fh.read()


class Independence(unittest.TestCase):
    def test_checker_imports_only_the_standard_library(self):
        with open(os.path.join(ROOT, "yorcert", "yorcert.py")) as fh:
            tree = ast.parse(fh.read())
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").split(".")[0])
        self.assertLessEqual(names, STDLIB, names - STDLIB)


class SameVerdicts(unittest.TestCase):
    """The checker and yorc's verifier are written apart; they must agree on
    every proved function in the examples: same number of obligations, and
    proved exactly when the other says proved."""

    def test_examples(self):
        for name in sorted(os.listdir(EX)):
            if not name.endswith(".yor"):
                continue
            text = src(name)
            try:
                prog = parse(text)
            except Exception:
                continue        # yorc rejects it at compile time (claim, effect or secret rules)
            for fn, vcs in Y.all_vcs(text).items():
                f = prog.fns[fn]
                # recursive pure definitions have VCs too: termination and well-definedness
                obs = pure_obligations(prog, f) if f.status == "pure" else FnVerifier(prog, f, 5000).run()
                self.assertEqual(len(vcs), len(obs), f"{name}:{fn}")
                theirs = all(o.status == "proved" for o in obs)
                mine = all(Y.z3_answer(v["smt"], 10000) == "unsat" for v in vcs)
                self.assertEqual(theirs, mine, f"{name}:{fn}")


class Checker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def cert_for(self, name, text=None):
        text = src(name) if text is None else text
        path = os.path.join(self.tmp, name)
        with open(path, "w") as fh:
            fh.write(text)
        cp = os.path.join(self.tmp, name + ".proofs.json")
        cert = make(text, path)
        with open(cp, "w") as fh:
            json.dump(cert, fh)
        return path, cp, cert

    def test_certifies_and_checks_proofs(self):
        path, cp, cert = self.cert_for("max.yor")
        ok, res = Y.check(path, cp)
        self.assertTrue(ok, res)
        r = res["functions"]["max"]
        self.assertEqual(r["vcs"], 4)
        if res["carcara"]:
            self.assertEqual(r["proof"], 4)       # every VC closed by a proof the proof checker accepts

    def test_refuses_what_is_false(self):
        path, cp, _ = self.cert_for("overflow.yor")
        ok, res = Y.check(path, cp)
        self.assertFalse(ok)
        self.assertFalse(res["functions"]["abs64_buggy"]["ok"])
        self.assertTrue(res["functions"]["abs64"]["ok"])
        self.assertIn("no i64 overflow", " ".join(res["functions"]["abs64_buggy"]["open"]))

    def test_certificate_for_other_source_proves_nothing(self):
        path, cp, _ = self.cert_for("max.yor")
        with open(path, "a") as fh:
            fh.write("\n// edited\n")
        ok, res = Y.check(path, cp)
        self.assertFalse(ok)
        self.assertIn("different version of the source", res["problems"][0])

    def test_proofs_are_bound_to_their_vc(self):
        """A proof moved onto another VC, or a forged one, is not accepted as a proof."""
        path, cp, cert = self.cert_for("max.yor")
        vcs = cert["functions"]["max"]["vcs"]
        vcs[0]["proof"], vcs[1]["proof"] = vcs[1]["proof"], vcs[0]["proof"]
        vcs[2]["proof"] = Y.base64.b64encode(Y.gzip.compress(b"(step t0 (cl) :rule hole)")).decode()
        with open(cp, "w") as fh:
            json.dump(cert, fh)
        ok, res = Y.check(path, cp)
        r = res["functions"]["max"]
        if res["carcara"]:
            self.assertEqual(r["proof"], 1)
            self.assertEqual(r["solvers"], 3)    # the solvers still close them, so the verdict stands
            ok2, res2 = Y.check(path, cp, require_proofs=True)
            self.assertFalse(ok2)
        self.assertTrue(ok)

    def test_missing_vcs_are_open(self):
        path, cp, cert = self.cert_for("max.yor")
        cert["functions"]["max"]["vcs"].pop()
        with open(cp, "w") as fh:
            json.dump(cert, fh)
        ok, res = Y.check(path, cp)
        self.assertFalse(ok)
        self.assertIn("does not cover 1 of 4", res["functions"]["max"]["open"][0])

    def test_checker_rejects_proved_resting_on_draft(self):
        with self.assertRaises(Y.Reject):
            Y.all_vcs(src("claim_error.yor"))


class DoneUsesTheChecker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_done_refuses_without_a_proof_certificate(self):
        path = os.path.join(self.tmp, "max.yor")
        shutil.copy(os.path.join(EX, "max.yor"), path)
        prog = parse(src("max.yor"))
        ledger = gates.check(prog, path, cases=40, proofs=False)
        ok, lines, _ = gates.done(prog, path, ledger, pkg_root=ROOT)
        self.assertFalse(ok)
        self.assertIn("there is no proof certificate", "\n".join(lines))

    def test_a_bug_in_yorc_is_caught(self):
        """Break yorc's verifier so it skips one kind of obligation. yorc then
        calls a function PROVED whose loop invariant is true on every run but
        not inductive (nothing says x stays non-negative), so the tests, the
        run-time contract checks and the bounded re-check all pass.
        The separate checker derives the obligation itself, and done refuses."""
        root = os.path.join(self.tmp, "pkg")
        shutil.copytree(os.path.join(ROOT, "yorc"), os.path.join(root, "yorc"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(os.path.join(ROOT, "yorcert"), os.path.join(root, "yorcert"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        vp = os.path.join(root, "yorc", "verify.py")
        with open(vp) as fh:
            v = fh.read()
        hook = "    def oblige(self, st: St, f, kind: str, line: int, text: str):\n        ob = Obligation(kind, line, text)\n"
        self.assertIn(hook, v)
        v = v.replace(hook, hook + "        if kind == 'loop invariant is preserved':\n"
                                    "            ob.status = 'proved'; self.obligations.append(ob); return ob\n")
        with open(vp, "w") as fh:
            fh.write(v)
        path = os.path.join(self.tmp, "wrong_invariant.yor")
        with open(path, "w") as fh:
            fh.write("proved fn count(n: int) -> int\n  requires n >= 0 && n <= 100\n  ensures result >= 0\n{\n"
                     "  let i: int = 0;\n  let x: int = 0;\n  let y: int = 0;\n  while i < n\n"
                     "    invariant 0 <= i && i <= n && y >= 0\n    decreases n - i\n  {\n"
                     "    i = i + 1;\n    x = x + 1;\n    y = y + x;\n  }\n  return y;\n}\n")
        run = lambda *a: subprocess.run([sys.executable, "-m", "yorc", *a, path], cwd=root,
                                        capture_output=True, text=True, timeout=900)
        chk = run("check", "--cases", "40")
        self.assertIn("count  [proved] -> PROVED", chk.stdout, chk.stdout + chk.stderr)
        done = run("done")
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn("separate checker can't close it: loop invariant is preserved (line 8)", done.stdout)


if __name__ == "__main__":
    unittest.main()
