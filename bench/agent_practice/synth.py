"""Remove one loop invariant at a time from each final solution and see whether the tool
offers a checked fix that closes the proof again (old explain --json vs new)."""
import json, os, re, shutil, subprocess, sys, glob
P = "/home/user/pilots"
sols = sorted(glob.glob(f"{P}/before2/h*/sol.yor")) + sorted(glob.glob(f"{P}/after/t*/sol.yor"))
BOUND = re.compile(r"^\s*invariant\s+\(?\s*-?\w+\s*<=?\s*\w+\s*\)?\s*(&&\s*\(?\s*\w+\s*<=?\s*[\w()+\- ]+\)?\s*)?$")
def run(root, d, *args):
    r = subprocess.run([sys.executable, "-m", "yorc", *args], cwd=d, env=dict(os.environ, PYTHONPATH=root),
                       capture_output=True, text=True, timeout=1800)
    return r
rows = []
for s in sols:
    task = s.split("/")[-2]
    lines = open(s).read().split("\n")
    for k, ln in enumerate(lines):
        if not ln.strip().startswith("invariant") or BOUND.match(ln):
            continue
        variant = "\n".join(lines[:k] + lines[k + 1:])
        res = {"task": task, "removed": ln.strip()}
        for tool, root in (("old", "/home/user/yor-base2"), ("new", "/home/user/yor-after2")):
            d = f"/home/user/replay/synth/{tool}/{task}_{k}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            open(d + "/v.yor", "w").write(variant)
            c = run(root, d, "check", "v.yor", "--no-mutants", "--no-proofs")
            if c.returncode == 0:
                res["still_proves"] = True
                break
            e = run(root, d, "explain", "v.yor", "--json")
            try:
                rep = json.loads(e.stdout)
                fixes = [p["suggested_fix"]["invariants"] for f in rep["functions"] for p in f["problems"] if p.get("suggested_fix")]
            except Exception:
                fixes = []
            res[tool] = fixes[0] if fixes else None
        rows.append(res); print(res, flush=True)
json.dump(rows, open("/home/user/replay/synth.json", "w"), indent=1)
