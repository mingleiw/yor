"""Modules that span several files: `use "other.yor";`.

A file may start with (or contain, at top level) lines of the form

    use "checks.yor";

Each named file (relative to the file that uses it) is read once and its functions and structs join the
program, as if they were written in the same file. Names are shared: a function defined in two files is an
error, as it would be in one. Contracts, locks and project rules apply to a function wherever it lives.

The program's source is the using file's text (each `use` line kept as a comment, so line numbers stay the
same), followed by each used file's text. `locate` maps a line of that combined source back to (file, line).
"""
import os
import re

from .lang import YorError

USE_RE = re.compile(r'^[ \t]*use[ \t]+"([^"\n]+)"[ \t]*;[ \t]*(//[^\n]*)?$', re.M)
MARK = "// ---- yor: from "


def uses_of(text):
    return [m.group(1) for m in USE_RE.finditer(text)]


def read_source(path):
    """(combined source, origins). origins: list of (first line in the combined source, file path, line count)."""
    seen, order = set(), []

    def visit(p, via=None):
        ap = os.path.abspath(p)
        if ap in seen:
            return
        if not os.path.exists(ap):
            raise YorError(f"`use \"{os.path.relpath(ap, os.path.dirname(via) if via else '.')}\"`: no such file"
                           + (f" (used by {os.path.basename(via)})" if via else ""))
        seen.add(ap)
        with open(ap) as fh:
            text = fh.read()
        order.append((ap, text))
        for u in uses_of(text):
            visit(os.path.join(os.path.dirname(ap), u), ap)

    visit(path)
    parts, origins, line = [], [], 1
    for k, (ap, text) in enumerate(order):
        body = USE_RE.sub(lambda m: "// " + m.group(0).strip(), text)
        if not body.endswith("\n"):
            body += "\n"
        if k > 0:
            parts.append(f"{MARK}{os.path.basename(ap)} ----\n")
            line += 1
        n = body.count("\n")
        origins.append((line, ap if k else path, n))
        parts.append(body)
        line += n
    return "".join(parts), origins


def locate(origins, line):
    """(file, line in that file) for a line of the combined source."""
    for start, f, n in origins:
        if start <= line < start + n:
            return f, line - start + 1
    return (origins[0][1] if origins else ""), line


def files_of(origins):
    return [f for _, f, _ in origins]


def relocate(err, origins):
    """A YorError whose line is in a used file, reworded to name that file (its line no longer indexes the main file)."""
    line = getattr(err, "line", 0) or 0
    if not line or len(origins) < 2:
        return err
    f, l = locate(origins, line)
    if f == origins[0][1]:
        return err
    e = YorError(f"{os.path.basename(f)} line {l}: {getattr(err, 'msg', str(err))}")
    e.file, e.file_line = f, l
    return e


def parse_file(path, check_rules=True):
    """Parse a file and every file it uses into one Program (prog.origins records where each line came from)."""
    from .lang import parse
    src, origins = read_source(path)
    try:
        prog = parse(src, check_rules=check_rules)
    except YorError as err:
        raise relocate(err, origins) from None
    prog.origins = origins
    return prog


def users_of(path):
    """Other .yor files in the same folder that `use` this one (directly): the modules it is part of."""
    d, base = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    out = []
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if f.endswith(".yor") and p != os.path.abspath(path) and os.path.isfile(p):
            try:
                with open(p) as fh:
                    text = fh.read()
            except OSError:
                continue
            if any(os.path.normpath(os.path.join(d, u)) == os.path.abspath(path) for u in uses_of(text)):
                out.append(p)
    return out


def check_users(path):
    """A file that another module uses is part of that module: its project rules (rule blocks and lock) hold
    here too. Raise the module's complaint, if it has one, when this file is checked on its own."""
    from .rules import enforce
    for u in users_of(path):
        try:
            enforce(parse_file(u), u)
        except YorError as err:
            raise YorError(f"{os.path.basename(path)} is part of the module {os.path.basename(u)} (which uses it), "
                           f"and that module refuses it: {getattr(err, 'msg', str(err))}") from None
