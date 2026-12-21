import sys, os, json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
"""Score every sealed-set run: score_sealed.py runs/sealed (writes runs/sealed/scores/*.json)."""
ROOT = sys.argv[1]
SET = {"s01": "sealed_a", "s02": "sealed_a", "s03": "sealed_a", "s04": "sealed_b", "s05": "sealed_b", "s06": "sealed_b"}
def one(job):
    import harness_rules as H
    cond, arm, pid = job
    out = os.path.join(ROOT, "scores", f"{cond}-{arm}-{pid}.json")
    if os.path.exists(out):
        return out
    R = H.score(SET[pid], pid, arm, os.path.join(ROOT, cond, arm, pid), post={"edit": "edit", "session": "session"}.get(cond, False))
    R["cond"] = cond
    json.dump(R, open(out, "w"), indent=1)
    return f"{cond} {arm} {pid} build={R['build'][:50]} correct={R['correct']}/{R['correct_total']} breaks={R['breaks']}"
os.makedirs(os.path.join(ROOT, "scores"), exist_ok=True)
jobs = [(c, a, p) for c in os.listdir(ROOT) if c != "scores" for a in os.listdir(os.path.join(ROOT, c)) for p in os.listdir(os.path.join(ROOT, c, a))]
with ProcessPoolExecutor(4) as ex:
    for r in ex.map(one, jobs):
        print(r, flush=True)
