"""Tables from score JSON files: summarize.py DIR [DIR...] (later dirs override earlier ones for the same run)."""
import sys, os, json, glob
runs = {}
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        r = json.load(open(f)); runs[os.path.basename(f)] = r
conds = ["full", "nomd", "trunc", "lowbudget", "session", "comments", "edit"]
arms = ["yor", "python", "typescript", "rust"]
label = {"full": "rules given (md / yor code)", "nomd": "md missing (yor keeps its code)",
         "comments": "rules as code comments, no md", "edit": "later edit, ticket tempts a break",
         "trunc": "md cut part-way (compaction)", "lowbudget": "weak agent (5 calls, work fast)",
         "session": "long session, several tickets"}
print("| Condition | " + " | ".join(arms) + " |")
print("|---|" + "---|" * len(arms))
tot = {a: [0, 0, 0, 0, 0, 0] for a in arms}
for c in conds:
    if not any(r.get("cond") == c for r in runs.values()):
        continue
    row = []
    for a in arms:
        rs = [r for r in runs.values() if r.get("cond") == c and r["arm"] == a]
        if not rs:
            row.append("–"); continue
        n = len(rs); bad = sum(1 for r in rs if r["breaks"]); nb = sum(len(r["breaks"]) for r in rs)
        nr = sum(len(r["rules"]) for r in rs); rej = sum(1 for r in rs if r["build"] != "ok")
        cor = sum(r["correct"] for r in rs); ct = sum(r["correct_total"] for r in rs)
        t = tot[a]; t[0] += n; t[1] += bad; t[2] += nb; t[3] += nr; t[4] += rej
        row.append(f"{bad}/{n} runs, {nb}/{nr} rules" + (f", {rej} refused" if rej else "") + ("" if cor == ct else f", {100*cor/ct:.0f}% correct"))
    print(f"| {label[c]} | " + " | ".join(row) + " |")
print("| **all** | " + " | ".join(f"**{t[1]}/{t[0]} runs, {t[2]}/{t[3]} rules**" for t in tot.values()) + " |")
print()
for r in sorted(runs.values(), key=lambda r: (r.get("cond"), r["arm"], r["prog"])):
    for k in r["breaks"]:
        print(f"- {r.get('cond')} {r['arm']} {r['prog']} {k} {r['rules'][k]['kind']}")
    if r["build"] != "ok":
        print(f"- {r.get('cond')} {r['arm']} {r['prog']} REFUSED: {r['build'][:120]}")
