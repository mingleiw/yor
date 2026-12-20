# Agent runs: tool calls and wall time

Tool calls include reading PROMPT.txt (and, for yor, SKILL.md); the budget excluded those reads.
Each agent did one batch of 4 tasks.

| run | condition | language | batch | tool calls | seconds |
|---|---|---|---|---|---|
| r1 | told | python | b0-0 / b0-1 / b1-0 | 6 / 4 / 5 | 64 / 52 / 64 |
| r1 | told | typescript | b0-0 / b0-1 / b1-0 | 5 / 5 / 5 | 64 / 63 / 68 |
| r1 | told | rust | b0-0 / b1-1 | 7 / 4 | 67 / 62 |
| r1 | told | yor | b0-0 / b1-0 | 7 / 8 | 135 / 164 |
| r2 | untold | python | b0 / b1 | 4 / 4 | 32 / 37 |
| r2 | untold | typescript | b0 / b1 | 5 / 5 | 45 / 48 |
| r2 | untold | rust | b0 / b1 | 6 / 4 | 57 / 50 |
| r2 | untold | yor | b0 / b1 | 6 / 7 | 57 / 87 |
| r3 | untold | yor | b0 / b1 | 6 / 6 | 59 / 107 |
| held-out | untold | python | b0 / b1 | 4 / 4 | 47 / 34 |
| held-out | untold | typescript | b0 / b1 | 5 / 5 | 55 / 52 |
| held-out | untold | rust | b0 / b1 | 6 / 6 | 70 / 59 |
| held-out | untold | yor | b0 / b1 | 6 / 6 | 137 / 112 |
| held-out | told | python | b0 / b1 | 4 / 5 | 58 / 64 |
| held-out | told | typescript | b0 / b1 | 6 / 6 | 78 / 77 |
| held-out | told | rust | b0 / b1 | 5 / 5 | 92 / 77 |
| held-out | told | yor | b0 / b1 | 6 / 6 | 85 / 126 |
