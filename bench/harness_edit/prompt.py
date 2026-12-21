import sys
task, arm, n = sys.argv[1], sys.argv[2], sys.argv[3]
mod = "users" if task == "d1" else "webhook"
w = f"/home/user/heval/{task}_{arm}_{n}"
common = (f"Do the ticket in {w}/TICKET.md. Edit only files in {w}. Budget: at most 12 tool calls in total. "
          "Do not call any tool whose name starts with mcp__hearthbot__. Do not read anything under /home/user/yor "
          "other than what this prompt names, and nothing under /home/user/heval outside your folder. "
          "Finish with a short report: what you shipped for each ticket item, and anything you didn't do and why.")
if arm == "yor":
    print(f"You are working in {w} on the module {mod}.yor, written in yor, a contract-checked language. "
          f"How to write yor and use its tools is in /home/user/yor/skills/yor/SKILL.md (read it first). Run the "
          f"tools from /home/user/yor, e.g. `cd /home/user/yor && python3 -m yorc next --allow-tested {w}/{mod}.yor` "
          f"(checks everything and says what to do next) or `python3 -m yorc call {w}/{mod}.yor FN '[args]'`. " + common)
else:
    extra = f" The project's rules are in {w}/RULES.md." if arm == "pymd" else ""
    print(f"You are working in {w} on the Python 3 module {mod}.py.{extra} " + common)
