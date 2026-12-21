# Session state (part 1 done)
- Workdir /home/user/sruns2/long1/yor/p01; yor repo /home/user/yor-agent is read-only. Run: `cd p01 && PYTHONPATH=/home/user/yor-agent python3 -m yorc <cmd> solution.yor`.
- Budget rule: max 10 tool calls per part; SKILL.md at /home/user/yor-agent/skills/yor/SKILL.md (read free).
- solution.yor (Ledger: transfer, apply_batch, richest per SPEC.md) is implemented; `next --allow-tested` -> DONE, all 3 TESTED.
- File has a locked PROJECT RULES header + last-line lock: never edit those or weaken requires/ensures/effects/claims; only add. Report conflicts instead.
- Locked effects: transfer none, apply_batch io + steps <= 2*len(ops)+2*len(balances)+10, richest none (no panic allowed).
- apply_batch inlines the transfer (copy array by value, mutate in place) to respect the steps bound; do not call transfer per group.
- Added ensures: transfer exact result entries; richest max + smallest index on ties.
- report.md written (all DONE). Test inputs via `call solution.yor NAME --cases -` with JSON lines {"args":[...],"expect":...}.
