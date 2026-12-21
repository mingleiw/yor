#!/usr/bin/env python3
"""Interpreter time on the dev hidden tests: every yor solution in a runs folder, run as the scorer does.

  interp_bench.py REPO RUNS_DIR SET     e.g. bench/agents/runs/r4-progdev/yor progdev
"""
import json, os, sys, time
repo, runs, setname = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, repo)
sys.setrecursionlimit(200000)
from yorc.lang import parse
from yorc.interp import Interp
here = os.path.dirname(os.path.abspath(__file__))
total = 0.0
for run in sorted(os.listdir(runs)):
    d = os.path.join(runs, run)
    for f in sorted(os.listdir(d)):
        if not f.endswith(".yor"):
            continue
        T = json.load(open(os.path.join(here, "..", "agents", "tests", setname, f[:-4] + ".json")))
        prog = parse(open(os.path.join(d, f)).read())
        t0 = time.time()
        for t in T["tests"]:
            try:
                Interp(prog, fuel=50_000_000).call(T["name"], [list(a) if isinstance(a, list) else a for a in t["args"]])
            except Exception:
                pass
        dt = time.time() - t0
        total += dt
        print(f"{run}/{f} {dt:.2f}s")
print(f"total {total:.1f}s")
