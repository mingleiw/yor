"""Proof certificates. `yor check` writes NAME.proofs.json: for every
verification condition (VC) of every proved function, a cvc5 proof in the
Alethe format, keyed by the SHA-256 of the VC's text.

The VCs come from yorcert/yorcert.py, the separate checker, so the toolchain
and the checker agree on what has to be proved. Nothing here is trusted:
`yor done` hands the certificate to that checker in a fresh process, and the
checker derives the VCs again from the source and decides on its own."""
from __future__ import annotations

import base64
import gzip
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "yorcert", "yorcert.py")


def checker_module():
    spec = importlib.util.spec_from_file_location("yorcert_vcs", CHECKER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cvc5_proof(text: str, timeout_ms: int):
    """(answer, Alethe proof or None) from cvc5 on one VC (constant arrays turn
    on the extended array solver, see verify.cvc5_ask)."""
    try:
        import cvc5
    except ImportError:
        return "missing", None
    from .verify import cvc5_ask
    tries = [{}]
    if "Array" in text and not ("as const" in text or "lambda" in text):
        tries.append({"arrays-exp": "true"})      # some array VCs need the extended solver too
    answer = "error"
    for n, opts in enumerate(tries):
        try:
            answer, s = cvc5_ask(text, timeout_ms if n == 0 else min(timeout_ms, 3000), opts, proofs=True)
            if answer == "unsat":
                p = s.proofToString(s.getProof()[0], cvc5.ProofFormat.ALETHE)
                return answer, p.decode() if isinstance(p, bytes) else p
            if answer == "sat":
                return answer, None
        except Exception:
            answer = "error"
    return answer, None


def _proof_job(args):
    text, timeout_ms = args
    return cvc5_proof(text, timeout_ms)


def make(source: str, file: str, timeout_ms: int = 10000, cache=None, jobs: int = 1) -> dict:
    """The certificate for every proved function. With `cache` (cache.Cache),
    a VC whose exact text was answered before reuses that answer and proof;
    only sat and unsat answers are kept."""
    yc = checker_module()
    cert = {"format": "yor proof certificate 1", "file": os.path.basename(file),
            "source_sha256": yc.sha256(source), "functions": {}}
    try:
        vcs = yc.all_vcs(source)
    except yc.Reject as ex:
        cert["error"] = str(ex)
        return cert
    # answer every VC not in the cache, several at once (cvc5 runs are independent)
    todo, answers = [], {}
    for items in vcs.values():
        for v in items:
            hit = cache.get_vc(v["sha256"], timeout_ms) if cache is not None else None
            if hit is not None:
                answers[v["sha256"]] = (hit["cvc5"], hit.get("proof"))
            elif v["sha256"] not in answers and v["sha256"] not in {t["sha256"] for t in todo}:
                todo.append(v)
    if len(todo) > 2 and jobs > 1:
        import concurrent.futures as cf
        import multiprocessing as mp
        try:
            with cf.ProcessPoolExecutor(max_workers=min(jobs, len(todo)), mp_context=mp.get_context("spawn")) as ex:
                res = list(ex.map(_proof_job, [(v["smt"], timeout_ms) for v in todo]))
        except Exception:
            res = [cvc5_proof(v["smt"], timeout_ms) for v in todo]
    else:
        res = [cvc5_proof(v["smt"], timeout_ms) for v in todo]
    for v, (answer, proof) in zip(todo, res):
        answers[v["sha256"]] = (answer, proof)
        # "unknown" is kept too: it proves nothing, and asking again with the same
        # time limit only repeats a timeout on every run of check
        if cache is not None and answer in ("sat", "unsat", "unknown"):
            cache.put_vc(v["sha256"], timeout_ms, {"cvc5": answer, "proof": proof})
    for name, items in vcs.items():
        out = []
        for v in items:
            answer, proof = answers[v["sha256"]]
            rec = {"kind": v["kind"], "line": v["line"], "sha256": v["sha256"], "cvc5": answer}
            if proof is not None:
                rec["proof"] = base64.b64encode(gzip.compress(proof.encode(), 9, mtime=0)).decode()
            out.append(rec)
        cert["functions"][name] = {"vcs": out}
    return cert


def summary(cert: dict) -> str:
    vcs = [v for f in cert.get("functions", {}).values() for v in f["vcs"]]
    n = sum(1 for v in vcs if v.get("proof"))
    return f"{len(vcs)} VCs, {n} with a cvc5 proof"


def independent_check(path: str, cert: dict | None, require_proofs: bool = False):
    """Run the separate checker on the source and the proof certificate, in a
    new, isolated Python process. Returns its JSON result, or None if it did
    not run to completion."""
    with tempfile.TemporaryDirectory() as tmp:
        cp = os.path.join(tmp, "proofs.json")
        with open(cp, "w") as fh:
            json.dump(cert or {}, fh)
        cmd = [sys.executable, "-I", CHECKER, "check", os.path.abspath(path), cp, "--json"]
        if require_proofs:
            cmd.append("--require-proofs")
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/")}
        if os.environ.get("YOR_CARCARA"):
            env["YOR_CARCARA"] = os.environ["YOR_CARCARA"]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=tmp, timeout=3600)
    try:
        return json.loads(r.stdout)
    except ValueError:
        sys.stderr.write(r.stdout + r.stderr)
        return None
