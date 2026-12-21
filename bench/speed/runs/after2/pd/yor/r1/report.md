TASK p05 STATUS: DONE
TASK p06 STATUS: UNSURE spec reading choices: duplicate names in one parameter list or let are treated as error 6; worst-case programs (2000 lambda calls) take about 2 s each in yor's interpreter, which could matter if the hidden harness has a tight time limit
BUGS_CAUGHT: 2
p06, yorc call (checker): a `let x` in builtin() redeclared the name of an earlier `for x` loop (yor has no shadowing); renamed the loop variable.
p06, yorc call timing run: environment and closure arrays grew on every call and were deep-copied on every state assignment, so programs that hit the 2000-call limit took about 6 s each. Fixed by reusing slots: a call or let whose result is an integer frees the env nodes and closures it created. Now about 2 s, and all 72 hand-checked cases still pass.
