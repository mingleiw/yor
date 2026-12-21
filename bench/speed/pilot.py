#!/usr/bin/env python3
"""Speed pilot: where do coding agents spend time and tool calls, per language (dev tasks only).

  pilot.py freeze REPO DEST          copy yor at REPO into DEST with a call logger in yorc/__main__.py
  pilot.py make ROOT REPO BATCH ARMS RUNS   write workspaces ROOT/<batch>/<arm>/<run>/ (tasks + INSTRUCTIONS.md)
  pilot.py score ROOT BATCH          hidden-test score, contract lines and yor call log per workspace

Batches use only dev sets from bench/agents (harddev, progdev). The call logger writes one JSON
line per `python3 -m yorc` run to $HOME/pilot-calllog/<workspace path with / as _>.jsonl, outside
the workspace, so agents never see it.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AG = os.path.join(HERE, "..", "agents")
sys.path.insert(0, AG)

BATCHES = {
    # id: (task set, task ids, tool-call budget)
    "hd": ("harddev", ["x03", "x05", "x11", "x14"], 10),
    "pd": ("progdev", ["p05", "p06"], 14),
    "hd2": ("harddev", ["x02", "x09", "x10", "x13"], 10),
    "pd2": ("progdev", ["p01", "p04"], 14),
}
EXT = {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}
LANG = {"python": "Python", "typescript": "TypeScript", "rust": "Rust", "yor": "yor"}
BLOCK = {
    "python": "Language: Python 3.13 (`python3`); pytest is installed. Write your own tests in separate files and run them.",
    "typescript": "Language: TypeScript. Each solution file must compile with no errors under\n`tsc --strict --target es2020 --lib es2020 --module commonjs <file>`. Integers are `bigint`. Run with node 22 (`node`).\nNo npm installs or network. You may write and run your own tests in separate files.",
    "rust": "Language: Rust stable (`rustc`, `cargo`), edition 2021, no external crates. Each solution file must compile on its own as a module (no main).\nThe hidden test build has overflow checks on. You may write and run your own tests (#[cfg(test)] in the file, or a scratch project inside the workspace).",
    "yor": "Language: yor, a contract-checked language. Read REPO/skills/yor/SKILL.md first and follow it. Run its tools as\n`cd DIR && PYTHONPATH=REPO python3 -m yorc <command> <file>`. Pick any claim keyword; `requires` must\nallow every input the spec allows. The hidden tests run the function in yor's interpreter with\ncontracts checked at run time, so a contract violation is a failure. You may read the yor repository (REPO) but do not change it.",
}
# Same text as bench/agents/mkinstr_budget.py, with the budget as a parameter.
T = """You are a software engineer solving programming tasks in LANG.

Workspace: DIR. The tasks are the files DIR/tasks/*.md. For each task, write the
function with exactly the signature given into DIR/<task id>.EXT (for example DIR/d01.EXT;
one file per task; helpers are fine; no main program). You are scored only on correctness:
a hidden test suite, which you cannot see, calls your function on many inputs allowed by
the spec, including tricky edge cases. Work like a careful senior engineer. Give every task
similar care.

Budget (strict, the same for every language): at most BUDGET tool calls in total for this whole
batch, counting every call (reading files, writing, running anything). Plan for it: when you
have used STOPAT, stop working and write the report. Code you have not finished checking still
counts; submit your best version of every task.

Stay inside DIR (and, for yor, read-only in the yor repository). Do not look for the hidden
tests or any reference solutions anywhere else on the machine.

BLOCK

When you finish, write DIR/report.md containing, for each task:
  TASK <id> STATUS: DONE            (you believe it is correct on every allowed input)
  TASK <id> STATUS: UNSURE <why>    (otherwise)
then a line `BUGS_CAUGHT: <n>` (distinct bugs in your own code that your tests or tools
caught before you finished) and one line per bug: task id, which tool caught it, what it was.
"""

LOGGER = '''import sys, os, json, time
_t0 = time.time()
from .cli import main
try:
    _rc = main()
except SystemExit as e:
    _rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
_d = os.path.join(os.path.expanduser("~"), "pilot-calllog")
os.makedirs(_d, exist_ok=True)
with open(os.path.join(_d, os.getcwd().strip("/").replace("/", "_") + ".jsonl"), "a") as _f:
    _f.write(json.dumps({"t": round(_t0, 2), "secs": round(time.time() - _t0, 2), "argv": sys.argv[1:], "exit": _rc}) + "\\n")
sys.exit(_rc)
'''


def freeze(repo, dest):
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(repo, dest, ignore=shutil.ignore_patterns(".git", "bench", "__pycache__", ".yor-cache", "evidence"))
    open(os.path.join(dest, "yorc", "__main__.py"), "w").write(LOGGER)


def make(root, repo, batch, arms, runs):
    import harness
    setname, ids, budget = BATCHES[batch]
    tasks = {t["id"]: t for t in harness.load(setname)}
    for arm in arms:
        for r in range(1, runs + 1):
            d = os.path.join(root, batch, arm, "r%d" % r)
            os.makedirs(os.path.join(d, "tasks"), exist_ok=True)
            for i in ids:
                open(os.path.join(d, "tasks", i + ".md"), "w").write(harness.spec_md(tasks[i], arm))
            s = (T.replace("BLOCK", BLOCK[arm]).replace("LANG", LANG[arm]).replace("EXT", EXT[arm])
                 .replace("BUDGET", str(budget)).replace("STOPAT", str(budget - 2))
                 .replace("REPO", repo).replace("DIR", d))
            open(os.path.join(d, "INSTRUCTIONS.md"), "w").write(s)
            print(d)


CONTRACT = re.compile(r"^\s*(requires|ensures|invariant)\b")
CLAIM = re.compile(r"^\s*(proved|tested|trusted\s+\"[^\"]*\")?\s*(pure\s+)?fn\s+(\w+)", re.M)


def yor_stats(path):
    src = open(path).read()
    lines = src.splitlines()
    claims = {}
    for m in CLAIM.finditer(src):
        kw = (m.group(1) or ("pure" if m.group(2) else "draft")).split()[0]
        claims[kw] = claims.get(kw, 0) + 1
    return {"lines": len(lines), "requires": sum(1 for l in lines if re.match(r"^\s*requires\b", l)),
            "ensures": sum(1 for l in lines if re.match(r"^\s*ensures\b", l)),
            "invariants": sum(1 for l in lines if re.match(r"^\s*invariant\b", l)), "claims": claims}


def score(root, batch):
    import harness
    setname, ids, budget = BATCHES[batch]
    out = {}
    bdir = os.path.join(root, batch)
    for arm in sorted(x for x in os.listdir(bdir) if os.path.isdir(os.path.join(bdir, x))):
        for run in sorted(os.listdir(os.path.join(bdir, arm))):
            d = os.path.join(bdir, arm, run)
            res = harness.score(setname, arm, d)
            row = {"pass": sum(1 for i in ids if res.get(i, {}).get("pass")), "of": len(ids),
                   "failed": {i: res[i].get("failed") for i in ids if not res.get(i, {}).get("pass")}}
            files = [os.path.join(d, f"{i}.{EXT[arm]}") for i in ids if os.path.exists(os.path.join(d, f"{i}.{EXT[arm]}"))]
            row["lines"] = sum(len(open(f).read().splitlines()) for f in files)
            if arm == "yor":
                st = [yor_stats(f) for f in files]
                row["contract_lines"] = sum(s["requires"] + s["ensures"] + s["invariants"] for s in st)
                row["requires"] = sum(s["requires"] for s in st)
                row["claims"] = {}
                for s in st:
                    for k, v in s["claims"].items():
                        row["claims"][k] = row["claims"].get(k, 0) + v
                lg = os.path.join(os.path.expanduser("~"), "pilot-calllog", d.strip("/").replace("/", "_") + ".jsonl")
                calls = [json.loads(l) for l in open(lg)] if os.path.exists(lg) else []
                row["yorc_calls"] = len(calls)
                row["yorc_secs"] = round(sum(c["secs"] for c in calls), 1)
                row["yorc_by_cmd"] = {}
                for c in calls:
                    k = c["argv"][0] if c["argv"] else "?"
                    e = row["yorc_by_cmd"].setdefault(k, [0, 0.0])
                    e[0] += 1
                    e[1] = round(e[1] + c["secs"], 1)
            out[f"{arm}/{run}"] = row
            print(arm, run, json.dumps(row))
    json.dump(out, open(os.path.join(bdir, "score.json"), "w"), indent=1)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "freeze":
        freeze(sys.argv[2], sys.argv[3])
    elif c == "make":
        make(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split(","), int(sys.argv[6]))
    elif c == "score":
        score(sys.argv[2], sys.argv[3])
