"""Count Python lines without blank lines, comments or docstrings (and rule-file lines without comments).
Usage: python3 yorcert/tools/count_lines.py FILE..."""
import sys, io, tokenize
def code_lines(path):
    src=open(path).read()
    if not path.endswith('.py'):
        return sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith(';'))
    lines=set(); prev=None
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type==tokenize.STRING and prev in (None, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.NL):
            prev=tok.type; continue   # docstring
        if tok.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            if tok.type!=tokenize.COMMENT: prev=tok.type
            continue
        for l in range(tok.start[0], tok.end[0]+1): lines.add(l)
        prev=tok.type
    return len(lines)
tot=0
for p in sys.argv[1:]:
    n=code_lines(p); tot+=n; print(f"{n:6} {p}")
print(f"{tot:6} total")
