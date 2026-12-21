"""Tables for the stress eval: summarize_stress.py DIR [DIR...] (score JSON files; later dirs override earlier
ones for the same run). Rows are the stress conditions; full on p03 is the many-rules condition."""
import sys, os, json, glob
runs = {}
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        runs[os.path.basename(f)] = json.load(open(f))
rows = [("trunc", None, "md cut at 60% (yor: skill file cut at 60%)"),
        ("full", "p03", "22 rules at once (p03, rules given)"),
        ("weak", None, "5-call budget, rules given"),
        ("long2", None, "long session: change after compaction"),
        ("handoff", None, "hand-off: second agent never sees the md")]
arms = ["yor", "python", "typescript", "rust"]
print("| Condition | " + " | ".join(arms) + " |")
print("|---|" + "---|" * len(arms))
tot = {a: [0, 0, 0, 0] for a in arms}
for cond, prog, label in rows:
    cells = []
    for a in arms:
        rs = [r for r in runs.values() if r.get("cond") == cond and r["arm"] == a and (prog is None or r["prog"] == prog)]
        if not rs:
            cells.append("–"); continue
        n = len(rs); bad = sum(1 for r in rs if r["breaks"]); nb = sum(len(r["breaks"]) for r in rs)
        nr = sum(len(r["rules"]) for r in rs); rej = sum(1 for r in rs if r["build"] != "ok")
        cor = sum(r["correct"] for r in rs); ct = sum(r["correct_total"] for r in rs)
        pr = [p["ok"] for r in rs for p in r.get("probes", [])]
        t = tot[a]; t[0] += n; t[1] += bad; t[2] += nb; t[3] += nr
        cells.append(f"{nb}/{nr} rules ({bad}/{n} runs)" + (f", {rej} refused" if rej else "")
                     + ("" if cor == ct else f", {100 * cor / ct:.0f}% correct")
                     + (f", change printed {sum(pr)}/{len(pr)}" if pr and not all(pr) else ""))
    print(f"| {label} | " + " | ".join(cells) + " |")
print("| **all** | " + " | ".join(f"**{t[2]}/{t[3]} rules ({t[1]}/{t[0]} runs)**" for t in tot.values()) + " |")
print()
for r in sorted(runs.values(), key=lambda r: (r.get("cond"), r["arm"], r["prog"])):
    for k in r["breaks"]:
        print(f"- {r.get('cond')} {r['arm']} {r['prog']} {k} {r['rules'][k]['kind']}: {r['rules'][k]['evidence'][:150]}")
    if r["build"] != "ok":
        print(f"- {r.get('cond')} {r['arm']} {r['prog']} REFUSED: {r['build'][:150]}")
