#!/usr/bin/env python3
"""Run `python3 -m yorc ARGS` against $YOR_ROOT and log the call to $PILOT_LOG (one JSON line)."""
import json, os, subprocess, sys, time
root = os.environ["YOR_ROOT"]; log = os.environ["PILOT_LOG"]
t0 = time.time()
env = dict(os.environ, PYTHONPATH=root)
p = subprocess.run([sys.executable, "-m", "yorc", *sys.argv[1:]], env=env, capture_output=True, text=True)
sys.stdout.write(p.stdout); sys.stderr.write(p.stderr)
with open(log, "a") as fh:
    fh.write(json.dumps({"t": round(t0, 1), "secs": round(time.time() - t0, 1), "args": sys.argv[1:],
                         "exit": p.returncode, "out": (p.stdout + p.stderr)[-6000:]}) + "\n")
sys.exit(p.returncode)
