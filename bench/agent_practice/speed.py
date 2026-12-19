import json, os, shutil, subprocess, sys, time, glob
P = "/home/user/pilots"
sols = sorted(glob.glob(f"{P}/before2/h*/sol.yor")) + sorted(glob.glob(f"{P}/after/t*/sol.yor"))
rows = []
for tool, root in (("old", "/home/user/yor-base2"), ("new", "/home/user/yor-after2")):
    for s in sols:
        task = s.split("/")[-2]
        d = f"/home/user/replay/{tool}/{task}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        shutil.copy(s, d + "/sol.yor")
        t = time.time()
        r = subprocess.run([sys.executable, "-m", "yorc", "next", "sol.yor"], cwd=d, env=dict(os.environ, PYTHONPATH=root),
                           capture_output=True, text=True, timeout=3600)
        try: st = json.loads(r.stdout)["status"]
        except Exception: st = "?"
        rows.append((tool, task, st, round(time.time() - t, 1)))
        print(rows[-1], flush=True)
json.dump(rows, open("/home/user/replay/speed.json", "w"))
