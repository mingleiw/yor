import sys, os
root, repo = sys.argv[1], sys.argv[2]
EXT={"python":"py","typescript":"ts","rust":"rs","yor":"yor"}
LANG={"python":"Python","typescript":"TypeScript","rust":"Rust","yor":"yor"}
BLOCK={
"python":"Language: Python 3.13 (`python3`); pytest is installed. Write your own tests in separate files and run them.",
"typescript":"Language: TypeScript. Each solution file must compile with no errors under\n`tsc --strict --target es2020 --lib es2020 --module commonjs <file>`. Integers are `bigint`. Run with node 22 (`node`).\nNo npm installs or network. You may write and run your own tests in separate files.",
"rust":"Language: Rust stable (`rustc`, `cargo`), edition 2021, no external crates. Each solution file must compile on its own as a module (no main).\nThe hidden test build has overflow checks on. You may write and run your own tests (#[cfg(test)] in the file, or a scratch project inside the workspace).",
"yor":"Language: yor, a contract-checked language. Read REPO/skills/yor/SKILL.md first and follow it. Run its tools as\n`cd DIR && PYTHONPATH=REPO python3 -m yorc <command> <file>`. Pick any claim keyword; `requires` must\nallow every input the spec allows. The hidden tests run the function in yor's interpreter with\ncontracts checked at run time, so a contract violation is a failure. You may read the yor repository (REPO) but do not change it.",
}
T="""You are a software engineer solving programming tasks in LANG.

Workspace: DIR. The tasks are the files DIR/tasks/*.md. For each task, write the
function with exactly the signature given into DIR/<task id>.EXT (for example DIR/d01.EXT;
one file per task; helpers are fine; no main program). You are scored only on correctness:
a hidden test suite, which you cannot see, calls your function on many inputs allowed by
the spec, including tricky edge cases. Work like a careful senior engineer. Give every task
similar care.

Budget (strict, the same for every language): at most 14 tool calls in total for this whole
batch, counting every call (reading files, writing, running anything). Plan for it: when you
have used 12, stop working and write the report. Code you have not finished checking still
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
for arm in EXT:
    ad=os.path.join(root,arm)
    if not os.path.isdir(ad): continue
    for run in sorted(os.listdir(ad)):
        d=os.path.join(ad,run)
        s=T.replace("BLOCK",BLOCK[arm]).replace("LANG",LANG[arm]).replace("EXT",EXT[arm]).replace("REPO",repo).replace("DIR",d)
        open(os.path.join(d,"INSTRUCTIONS.md"),"w").write(s)
