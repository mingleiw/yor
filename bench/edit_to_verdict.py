"""Measure edit-to-verdict times for `yor check` (one process per run) and
`yor watch` (a warm process), cold and after small edits.

    python3 bench/edit_to_verdict.py examples/loops.yor [--fn NAME] [--repeat 3] [--jobs N]

Each scenario copies the file to a fresh folder, so runs don't share a cache
unless the scenario says so. Times are wall clock, in seconds, and the
median of --repeat runs. "watch" times run from the moment the edited file
is written to the moment the verdict line is printed."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from yorc.lang import parse        # noqa: E402

NEW_FN = "\nproved fn bench_added_{n}(x: int) -> int\n  ensures result == x\n{{\n  return x;\n}}\n"


def edits(src: str, fn: str):
    """name -> function(src, n) giving the edited source for the n-th edit."""
    prog = parse(src)
    f = prog.fns[fn]
    start = src.index(f.source)
    brace = src.index("{", start + len(f.iface))

    def body_edit(s, n):
        return s[:brace + 1] + "\n  assert true;" * n + s[brace + 1:]

    return {
        "save, no change": lambda s, n: s + "\n" * 0,
        "comment added at the top (every line moves)": lambda s, n: "// edit\n" * n + s,
        f"body of `{fn}` edited": body_edit,
        "new function added at the end": lambda s, n: s + "".join(NEW_FN.format(n=i) for i in range(n)),
    }


def cli(path, jobs, *extra):
    t = time.perf_counter()
    subprocess.run([sys.executable, "-m", "yorc", "check", path, "--quiet", "--jobs", str(jobs), *extra],
                   cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return time.perf_counter() - t


def bench_cli(src, fn, repeat, jobs):
    rows = []
    for label, edit in [("cold, no cache", None)] + list(edits(src, fn).items()):
        ts = []
        for _ in range(repeat):
            d = tempfile.mkdtemp()
            p = os.path.join(d, "f.yor")
            with open(p, "w") as fh:
                fh.write(src)
            if edit is None:
                ts.append(cli(p, jobs, "--no-cache"))
            else:
                cli(p, jobs)                     # warm the cache
                with open(p, "w") as fh:
                    fh.write(edit(src, 1))
                ts.append(cli(p, jobs))
            shutil.rmtree(d)
        rows.append((label, statistics.median(ts)))
    return rows


def bench_watch(src, fn, repeat, jobs):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "f.yor")
    with open(p, "w") as fh:
        fh.write(src)
    proc = subprocess.Popen([sys.executable, "-m", "yorc", "watch", p, "--jobs", str(jobs)], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)

    def wait_verdict():
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("watch exited")
            if "save to verdict" in line:
                return line

    t0 = time.perf_counter()
    wait_verdict()
    rows = [("first verdict after start (cold cache)", time.perf_counter() - t0)]
    cur = src
    for label, edit in edits(src, fn).items():
        ts = []
        for n in range(1, repeat + 1):
            time.sleep(0.05)
            new = edit(src, n) if label != "save, no change" else cur + " " * n
            t = time.perf_counter()
            with open(p, "w") as fh:
                fh.write(new)
            wait_verdict()
            ts.append(time.perf_counter() - t)
            cur = new
        rows.append((label, statistics.median(ts)))
        with open(p, "w") as fh:          # back to the original before the next scenario
            fh.write(src)
        wait_verdict()
        cur = src
    proc.terminate()
    proc.wait()
    shutil.rmtree(d)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--fn", help="function whose body to edit (default: the last proved one)")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    src = open(a.file).read()
    prog = parse(src)
    fn = a.fn or [n for n, f in prog.fns.items() if f.status == "proved" and f.body][-1]
    print(f"{a.file}: {len(prog.fns)} functions, {src.count(chr(10))} lines, jobs {a.jobs}")
    print("\n`yor check` (new process each run):")
    for label, t in bench_cli(src, fn, a.repeat, a.jobs):
        print(f"  {t:7.3f} s  {label}")
    print("\n`yor watch` (warm process):")
    for label, t in bench_watch(src, fn, a.repeat, a.jobs):
        print(f"  {t:7.3f} s  {label}")


if __name__ == "__main__":
    main()
