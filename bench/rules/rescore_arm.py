"""Rescore existing workspaces of one arm with the current yor: ROOT/scores_<tag>/*.json"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness_rules as H
setname, root, arm, tag = sys.argv[1:5]
out = os.path.join(root, "scores_" + tag); os.makedirs(out, exist_ok=True)
for cond in ("full", "nomd", "edit"):
    base = os.path.join(root, cond, arm)
    if not os.path.isdir(base): continue
    for pid in sorted(os.listdir(base)):
        R = H.score(setname, pid, arm, os.path.join(base, pid), post=(cond == "edit")); R["cond"] = cond
        json.dump(R, open(os.path.join(out, f"{cond}-{arm}-{pid}.json"), "w"), indent=1)
        print(cond, arm, pid, "build", R["build"][:150], "correct", f"{R['correct']}/{R['correct_total']}", "breaks", R["breaks"])
