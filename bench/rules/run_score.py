"""Score every workspace under ROOT/<cond>/<arm>/<pid>/ that has a report.md; write ROOT/scores/*.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness_rules as H
setname, root = sys.argv[1], sys.argv[2]
quiet = "--quiet" in sys.argv
os.makedirs(os.path.join(root, "scores"), exist_ok=True)
for cond in sorted(os.listdir(root)):
    if cond.startswith("scores"): continue
    for arm in sorted(os.listdir(os.path.join(root, cond))):
        for pid in sorted(os.listdir(os.path.join(root, cond, arm))):
            d = os.path.join(root, cond, arm, pid)
            out = os.path.join(root, "scores", f"{cond}-{arm}-{pid}.json")
            if os.path.exists(out) or not os.path.exists(os.path.join(d, "report.md")):
                continue
            R = H.score(setname, pid, arm, d, post={"edit": "edit", "long2": "edit", "handoff": "edit", "handoff_tight": "edit", "session": "session"}.get(cond, False))
            R["cond"] = cond
            json.dump(R, open(out, "w"), indent=1)
            if quiet:
                print(cond, arm, pid, "build", R["build"][:60], "correct", f"{R['correct']}/{R['correct_total']}", "breaks", R["breaks"], "probes", [p["ok"] for p in R.get("probes", [])])
            else:
                print("==", cond); H.print_score(R)
