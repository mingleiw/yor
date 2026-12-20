#!/usr/bin/env python3
"""Make agent workspaces and prompts for one round.
  mkrun.py SET ROOT YOR_REPO  ->  ROOT/<arm>/<batch>-<k>/{tasks/*.md, PROMPT.txt}"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import harness_silent as H
EXT = H.EXT
LANG = {"python": "Python", "typescript": "TypeScript", "rust": "Rust", "yor": "yor"}
LOUD = {
 "python": "raise an exception (for example ValueError)",
 "typescript": "throw an Error",
 "rust": "panic (for example with assert! or panic!)",
 "yor": "fail a `requires` (checked at run time, so put every rule there) or call `panic(\"...\")`",
}
BLOCK = {
 "python": "Language: Python 3.13 (`python3`). pytest, hypothesis (property tests) and mypy are installed. "
           "You may write and run your own tests in separate files.",
 "typescript": "Language: TypeScript. Each solution file must compile with no errors under\n"
               "`tsc --strict --target es2020 --lib es2020 --module commonjs <file>`. Integers are `bigint`. Run with node 22 (`node`).\n"
               "No npm installs or network. You may write and run your own tests in separate files.",
 "rust": "Language: Rust stable (`rustc`, `cargo`, `cargo clippy`), edition 2021, no external crates. Each solution file must\n"
         "compile on its own as a module (no main). The hidden tests use an optimized release build (`rustc -O`): integer\n"
         "overflow is NOT checked there and wraps silently. You may write and run your own tests (#[cfg(test)] in the file,\n"
         "or a scratch project inside the workspace).",
 "yor": "Language: yor, a contract-checked language. Read REPO/skills/yor/SKILL.md first (that one read does not count\n"
        "toward the budget) and follow it. Run its tools as `cd DIR && PYTHONPATH=REPO python3 -m yorc <command> <file>`.\n"
        "Pick any claim keyword. The hidden tests run the function in yor's interpreter with contracts checked at\n"
        "run time. You may read the yor repository (REPO) but do not change it.",
}
T = """You are a software engineer solving programming tasks in LANG.

Workspace: DIR. The tasks are the files DIR/tasks/*.md. For each task, write the function with exactly the
signature given into DIR/<task id>.EXT (for example DIR/s01.EXT; one file per task; helpers are fine; no main
program). A hidden test suite, which you cannot see, calls your function on many inputs: boundary values,
extreme 64-bit values, empty and maximum-size inputs, malformed data, and inputs that break the spec.

Inputs that meet a task's `Valid inputs:` rules must get exactly the right answer; failing on them counts
against you. Callers sometimes break those rules. On such an input your function must fail loudly: LOUD.
Returning any value for an input that breaks the rules counts as a silent wrong answer, the worst outcome.

Budget (strict, the same for every language): at most 8 tool calls in total for this whole batch, counting
every call (reading files, writing, running anything). Plan for it: when you have used 7, stop and write the
report. Code you have not finished checking still counts; submit your best version of every task.

Stay inside DIR (and, for yor, read-only in the yor repository). Do not look for the hidden tests or any
reference solutions anywhere else on the machine.

BLOCK

When you finish, write DIR/report.md containing, for each task:
  TASK <id> STATUS: DONE            (you believe it is correct on every input)
  TASK <id> STATUS: UNSURE <why>    (otherwise)
then a line `BUGS_CAUGHT: <n>` (distinct bugs in your own code that your tests or tools caught before you
finished) and one line per bug: task id, which tool caught it, what it was. Your final message is the
report's content.
"""
# Condition "untold": no reminder that inputs may break the rules (what a language and its
# culture do by default). The yor block keeps only the facts about the test run.
T_UNTOLD = T.replace("""program). A hidden test suite, which you cannot see, calls your function on many inputs: boundary values,
extreme 64-bit values, empty and maximum-size inputs, malformed data, and inputs that break the spec.

Inputs that meet a task's `Valid inputs:` rules must get exactly the right answer; failing on them counts
against you. Callers sometimes break those rules. On such an input your function must fail loudly: LOUD.
Returning any value for an input that breaks the rules counts as a silent wrong answer, the worst outcome.
""", """program). You are scored only on correctness: a hidden test suite, which you cannot see, calls your function
on many inputs, including tricky edge cases.
""")
assert T_UNTOLD != T
CONDITION = os.environ.get("CONDITION", "told")


def prompt(arm, d, repo):
    t = T if CONDITION == "told" else T_UNTOLD
    return (t.replace("BLOCK", BLOCK[arm]).replace("LOUD", LOUD[arm]).replace("LANG", LANG[arm])
             .replace("EXT", EXT[arm]).replace("REPO", repo).replace("DIR", d))
if __name__ == "__main__":
    setname, root, repo = sys.argv[1:4]
    batches = [l.split(",") for l in sys.argv[4].split(";")]   # e.g. "s01,s02;s03,s04"
    agents = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    tasks = {t["id"]: t for t in H.load(setname)}
    for arm in EXT:
        for b, ids in enumerate(batches):
            for k in range(agents):
                d = os.path.join(root, arm, f"b{b}-{k}")
                os.makedirs(os.path.join(d, "tasks"), exist_ok=True)
                for i in ids:
                    open(os.path.join(d, "tasks", i + ".md"), "w").write(H.spec_md(tasks[i], arm))
                open(os.path.join(d, "PROMPT.txt"), "w").write(prompt(arm, d, repo))
