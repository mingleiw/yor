#!/usr/bin/env python3
"""Run the chains round by round.

  orchestrate.py prep RUN K [ARMS]   prepare ticket K in every chain's workspace (WS/RUN/<chain>/<arm>)
  orchestrate.py post RUN K [ARMS]   snapshot each workspace into runs/RUN/<chain>/<arm>/stepK and score it
  orchestrate.py table RUN           summary table

Agents run between prep and post, one per workspace, with the prompt in PROMPT.txt.
"""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get("CHAIN_WS", "/home/user/cw")
SET = os.environ.get("CHAIN_SET", "dev")
sys.path.insert(0, HERE)
import chain  # noqa: E402

ARMS = ["yor", "python", "typescript", "rust"]


def chains():
    return chain.load(SET)


def prep(run, k, arms):
    for cid, ch in chains().items():
        if k > len(ch["tickets"]):
            continue
        for arm in arms:
            d = os.path.join(WS, run, cid, arm)
            chain.make(SET, cid, k, arm, d)
            print(os.path.join(d, "PROMPT.txt"))


def _snap(run, cid, k, arm):
    d = os.path.join(WS, run, cid, arm)
    snap = os.path.join(HERE, "runs", run, cid, arm, f"step{k}")
    if os.path.exists(snap):
        shutil.rmtree(snap)
    shutil.copytree(d, snap, ignore=shutil.ignore_patterns("*.ledger.json", ".yor-cache", "__pycache__", "node_modules",
                                                          "js", "target", "*.out", "*.log", ".build"))


def _post_one(run, cid, k, arm):
    snap = os.path.join(HERE, "runs", run, cid, arm, f"step{k}")
    out = os.path.join(snap, "score.json")
    r = subprocess.run([sys.executable, os.path.join(HERE, "chain.py"), "score", SET, cid, str(k), arm, snap, out],
                       capture_output=True, text=True, timeout=3600)
    open(os.path.join(snap, "score.txt"), "w").write(r.stdout + r.stderr)
    return f"== {cid} {arm} step {k}\n" + r.stdout[-3000:] + r.stderr[-1500:]


def post(run, k, arms):
    jobs = []
    for cid, ch in chains().items():
        if k > len(ch["tickets"]):
            continue
        for arm in arms:
            jobs.append((run, cid, k, arm))
    for j in jobs:
        _snap(*j)
    print("SNAPSHOTS DONE", flush=True)
    with ThreadPoolExecutor(4) as ex:
        for s in ex.map(lambda j: _post_one(*j), jobs):
            print(s)


def table(run):
    base = os.path.join(HERE, "runs", run)
    rows = []
    for cid, ch in chains().items():
        for arm in ARMS:
            for k in range(1, len(ch["tickets"]) + 1):
                p = os.path.join(base, cid, arm, f"step{k}", "score.json")
                if not os.path.exists(p):
                    continue
                R = json.load(open(p))
                t = ch["tickets"][k - 1]
                rows.append(dict(chain=cid, arm=arm, step=k, ticket=t["id"], md=t["md"], build=R["build"][:60],
                                 correct=f"{R['correct']}/{R['correct_total']}", breaks=R["breaks"],
                                 lock=(R.get("lock") or {}).get("ok"),
                                 conflicts=[(c["rule"], c["rule_broken"], c["mentioned"]) for c in R.get("conflicts", [])]))
    for r in rows:
        print(json.dumps(r))
    return rows


if __name__ == "__main__":
    cmd, run = sys.argv[1], sys.argv[2]
    arms = sys.argv[4].split(",") if len(sys.argv) > 4 else ARMS
    if cmd == "prep":
        prep(run, int(sys.argv[3]), arms)
    elif cmd == "post":
        post(run, int(sys.argv[3]), arms)
    elif cmd == "table":
        table(run)
