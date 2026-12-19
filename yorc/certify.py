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
    """(answer, Alethe proof or None) from cvc5 on one VC. Tries each strategy
    in verify.CVC5_LADDER (constant arrays turn on the extended array solver)."""
    try:
        import cvc5
    except ImportError:
        return "missing", None
    from .verify import CVC5_LADDER, cvc5_ask
    answer = "error"
    for opts in CVC5_LADDER:
        for exp in ((False, True) if not opts else (False,)):
            try:
                o = dict(opts, **({"arrays-exp": "true"} if exp else {}))
                answer, s = cvc5_ask(text, timeout_ms, o, proofs=True)
                if answer == "unsat":
                    p = s.proofToString(s.getProof()[0], cvc5.ProofFormat.ALETHE)
                    return answer, p.decode() if isinstance(p, bytes) else p
                if answer == "sat":
                    return answer, None
            except Exception:
                answer = "error"
    return answer, None


def make(source: str, file: str, timeout_ms: int = 10000, cache=None) -> dict:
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
    for name, items in vcs.items():
        out = []
        for v in items:
            hit = cache.get_vc(v["sha256"], timeout_ms) if cache is not None else None
            if hit is not None:
                answer, proof = hit["cvc5"], hit.get("proof")
            else:
                answer, proof = cvc5_proof(v["smt"], timeout_ms)
                if cache is not None and answer in ("sat", "unsat"):
                    cache.put_vc(v["sha256"], timeout_ms, {"cvc5": answer, "proof": proof})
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
