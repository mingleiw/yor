"""`yor watch`: a warm process that re-checks a file on every save.

The process keeps the solvers loaded and a pool of worker processes
running, and reuses every piece of evidence whose inputs did not change
(see cache.py), so after an edit only the touched functions, and the
callers whose tests run them, are checked again. Each run prints one line
per function that changed verdict, and the time from the save to the
verdict."""
from __future__ import annotations

import json
import os
import sys
import time

from .lang import parse, YorError
from .cache import Cache
from . import gates
from .interp import jsonable as _jsonable

BAD = ("FAILED", "UNKNOWN", "VACUOUS", "CONFLICT", "ASSUMPTION REFUTED")


def watch(args, out=sys.stdout):
    fuel = getattr(args, "fuel", gates.DEFAULT_FUEL)
    opts = {"timeout_ms": args.timeout_ms, "cases": args.cases, "mutants": not args.no_mutants}
    if fuel != gates.DEFAULT_FUEL:
        opts["fuel"] = fuel
    cache = Cache(args.cache_dir or Cache.default_dir(args.file), opts, gates.tool_versions())
    pool = gates.worker_pool(args.jobs) if args.jobs > 1 else None
    ledger = os.path.splitext(args.file)[0] + ".ledger.json"
    last_mtime, last_verdicts, runs = None, {}, 0
    out.write(f"watching {args.file} (Ctrl-C to stop)\n")
    out.flush()
    try:
        while True:
            try:
                mtime = os.stat(args.file).st_mtime_ns
            except OSError:
                mtime = None
            if mtime is not None and mtime != last_mtime:
                last_mtime = mtime
                runs += 1
                last_verdicts = _run_once(args, cache, pool, ledger, mtime, last_verdicts, out)
                if args.max_runs and runs >= args.max_runs:
                    return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)


def _run_once(args, cache, pool, ledger, mtime, prev, out):
    t0 = time.perf_counter()
    try:
        if True:
            from .module import parse_file
            prog = parse_file(args.file)
            from .rules import enforce
            enforce(prog, args.file)
    except YorError as err:
        out.write(f"{args.file}: {err}\n")
        out.flush()
        return prev
    report = gates.check(prog, args.file, timeout_ms=args.timeout_ms, cases=args.cases,
                         mutants=not args.no_mutants, proofs=False, cache=cache, executor=pool,
                         fuel=getattr(args, "fuel", gates.DEFAULT_FUEL))
    with open(ledger, "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True, default=_jsonable)
    since_save = time.time() - mtime / 1e9
    verdicts = {n: e["verdict"] for n, e in report["functions"].items()}
    inc = report["incremental"]
    for n, v in verdicts.items():
        if prev.get(n) != v:
            out.write(f"  {n:<20} {v}\n")
    for n in prev:
        if n not in verdicts:
            out.write(f"  {n:<20} (removed)\n")
    bad = [n for n, v in verdicts.items() if v in BAD]
    status = "all claims backed" if not bad else f"{len(bad)} failing: {', '.join(bad)}"
    out.write(f"[{time.strftime('%H:%M:%S')}] {status}. {inc['functions_checked']} re-checked, "
              f"{inc['functions_reused']} reused; check {time.perf_counter() - t0:.3f} s, "
              f"save to verdict {since_save:.3f} s\n")
    out.flush()
    return verdicts
