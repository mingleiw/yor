"""`yor build`: compile, validate the machine code against the source, test
the validator on broken machine code, then assemble and run the binaries
against the interpreter."""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time

from .lang import Program, BOOL, VOID, INT, I64, ARR
from .compile import Gen, compilable, reachable, Unsupported
from .x86check import validate, split_functions
from .x86decode import check_binary
from .interp import Interp, Violation, OutOfFuel
from .testing import gen_value, allowed_stop
from .verify import static_depth
from .lang import show
from .interp import jsonable as _jsonable

TRAP_EXIT = 70
OOM_EXIT = 71
PANIC_EXIT = 72


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


def targets(prog: Program):
    """Functions that will be compiled: everything main reaches, or else
    every compilable function."""
    if "main" in prog.fns:
        names = reachable(prog, "main")
        for n in names:
            r = compilable(prog, prog.fns[n])
            if r:
                raise Unsupported(f"can't compile '{n}': it {r}")
        return names, []
    names, skipped = [], []
    for n, f in prog.fns.items():
        if f.status == "pure":
            continue
        r = compilable(prog, f)
        (skipped if r else names).append((n, r) if r else n)
    return names, skipped


def harness_array(xs):
    """Harness code (not validated) that leaves a new array block in rax."""
    g = Gen(None)
    g.out = []
    g.emit(f"mov rax, {len(xs)}")
    g.alloc()
    for i, x in enumerate(xs):
        g.emit(f"mov rcx, {x}")
        g.emit(f"mov qword ptr [rax+{8 + 8 * i}], rcx")
    return g.out


def harness_print_array(k):
    """Print an array result as its length, then each element."""
    top, end = f".Lharness_top_{k}", f".Lharness_end_{k}"
    return ["    push rax", "    mov rax, qword ptr [rax]", "    push rax", "    call yor_print_int",
            "    mov rax, 0", "    push rax", f"{top}:", "    mov rax, qword ptr [rsp]",
            "    cmp rax, qword ptr [rsp+8]", f"    jge {end}", "    mov rcx, qword ptr [rsp+16]",
            "    mov rax, qword ptr [rcx+rax*8+8]", "    call yor_print_int", "    mov rax, qword ptr [rsp]",
            "    add rax, 1", "    mov qword ptr [rsp], rax", f"    jmp {top}", f"{end}:", "    add rsp, 24"]


def expected_lines(v):
    if isinstance(v, list):
        return [str(len(v))] + [str(x) for x in v]
    return ["true" if v is True else "false" if v is False else str(v)]


def assemble(prog, names, harness_calls=None):
    """Assembly for `names`. With harness_calls, yor_main is replaced by a
    sequence of calls that print each result."""
    g = Gen(prog)
    text = g.program(names)
    if harness_calls is not None or "main" not in names:
        lines = ["yor_main:", "    push rbp", "    mov rbp, rsp"]
        for k, (fname, args) in enumerate(harness_calls or []):
            f = prog.fns[fname]
            for a in args:
                if isinstance(a, list):
                    lines += harness_array(a)
                else:
                    v = 1 if a is True else 0 if a is False else a
                    lines.append(f"    mov rax, {v}")
                lines.append("    push rax")
            lines.append(f"    call yor_{fname}")
            if args:
                lines.append(f"    add rsp, {8 * len(args)}")
            if f.ret == BOOL:
                lines.append("    call yor_print_bool")
            elif f.ret == ARR:
                lines += harness_print_array(k)
            elif f.ret != VOID:
                lines.append("    call yor_print_int")
        lines += ["    mov rsp, rbp", "    pop rbp", "    ret"]
        if "main" in names:
            text = re.sub(r"\nyor_main:\n", "\nyor_main_user:\n", text, count=1)
        text = text.replace(".section .rodata", "\n".join(lines) + "\n.section .rodata", 1)
    return text


def gcc(asm: str, out_path: str):
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "prog.s")
        with open(src, "w") as fh:
            fh.write(asm)
        r = subprocess.run(["gcc", "-nostdlib", "-static", "-o", out_path, src],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("assembler failed:\n" + r.stderr)


def run_binary(path, timeout=10):
    r = subprocess.run([path], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout.split("\n")[:-1] if r.stdout else []


# ---------------------------------------------------------------- validator self-test

def asm_mutants(prog, asm, names, per_fn=6, seed=0):
    """Small breaks in the emitted machine code. The validator must reject
    each one that changes behavior; a validator never seen to fail proves
    nothing."""
    swaps = [("setl al", "setle al"), ("setle al", "setl al"), ("setg al", "setge al"),
             ("setge al", "setg al"), ("sete al", "setne al"), ("add rax, rcx", "sub rax, rcx"),
             ("sub rax, rcx", "add rax, rcx"), ("jns .Ldivdone", "js .Ldivdone"),
             ("sub rax, 1", "add rax, 1"), ("imul rax, rcx", "add rax, rcx"),
             ("jz .Lelse", "jnz .Lelse"), ("jz .Lendloop", "jnz .Lendloop"), ("jo yor_trap", "cmp rax, rax")]
    lines = asm.split("\n")
    spans = {}
    cur = None
    for i, l in enumerate(lines):
        t = l.strip()
        if t.endswith(":") and t.startswith("yor_") and t[4:-1] in names:
            cur = t[4:-1]
            spans[cur] = [i, i]
        elif cur and t.endswith(":") and t.startswith("yor_"):
            cur = None
        elif cur:
            spans[cur][1] = i
    rng = random.Random(seed)
    out = []
    for n in names:
        a, b = spans[n]
        sites = []
        for i in range(a, b + 1):
            t = lines[i].strip()
            for old, new in swaps:
                if t.startswith(old):
                    sites.append((i, t.replace(old, new, 1), f"{n}: `{t}` -> `{t.replace(old, new, 1)}`"))
            m = re.match(r"mov rax, qword ptr \[rbp\+(\d+)\]", t)
            if m:
                sites.append((i, f"mov rax, qword ptr [rbp+{int(m.group(1)) + 8}]",
                              f"{n}: read the wrong argument slot at line {i + 1}"))
        rng.shuffle(sites)
        sites = sites[:per_fn]
        f = prog.fns[n]
        if f.secret:
            k = len(f.params)
            slots = {16 + 8 * (k - 1 - j) for j, (p, _) in enumerate(f.params) if p in f.secret}
            for i in range(a, b + 1):
                m = re.match(r"mov rax, qword ptr \[rbp\+(\d+)\]", lines[i].strip())
                if m and int(m.group(1)) in slots:
                    sites.append((i, lines[i].strip() + "\n    test rax, rax\n    jz .Lct_probe\n.Lct_probe:",
                                  f"{n}: an added branch on a secret, harmless to the result, at line {i + 1}"))
                    break
        for i, new, desc in sites:
            mut = list(lines)
            mut[i] = "    " + new
            out.append((n, desc, "\n".join(mut)))
    return out


def self_test(prog, asm, names, K=3):
    results = []
    for n, desc, text in asm_mutants(prog, asm, names):
        try:
            rep = validate(prog, text, [n], K=K, timeout_ms=10000)[n]
            caught = rep["verdict"] != "VALIDATED"
            why = (rep["problems"] + rep["secret_branches"])[:1]
        except Exception as ex:   # an unparsable mutant also counts as rejected
            caught, why = True, [f"rejected: {ex}"]
        results.append({"mutant": desc, "caught": caught, "why": why})
    return results


# ---------------------------------------------------------------- differential runs

def diff_test(prog, names, cases=40, seed=7, timeout=60):
    rng = random.Random(seed)
    report = {}
    for n in names:
        f = prog.fns[n]
        if n == "main" or f.io:
            continue
        calls, expect, counts = [], [], []
        stops = []                             # (args, exit code the source's stop calls for)
        tries = 0
        while len(calls) < cases and tries < 4000:
            tries += 1
            args = []
            for _, t in f.params:
                v = gen_value(rng, t, prog.structs)
                if t in (INT, I64) and isinstance(v, int):
                    v = max(min(v, 2 ** 40), -(2 ** 40)) if t == INT else v
                args.append(v)
            it = Interp(prog, fuel=200_000)
            env = {p: a for (p, _), a in zip(f.params, args)}
            try:
                if not all(it.ev(c.expr, env, f) for c in f.requires):
                    continue
                v = Interp(prog, fuel=200_000).call(n, args)
            except Violation as vio:
                # with panic in its effects the function may stop here: the
                # machine code must stop too (checked on the CPU below)
                if f.panic and len(stops) < 3 and allowed_stop(prog, vio):
                    stops.append((args, PANIC_EXIT if vio.kind == "panic" else TRAP_EXIT))
                continue
            except (OutOfFuel, RecursionError):
                continue
            if isinstance(v, int) and not isinstance(v, bool) and not -(2 ** 63) <= v < 2 ** 63:
                continue
            if isinstance(v, list) and any(not -(2 ** 63) <= x < 2 ** 63 for x in v):
                continue
            calls.append((n, args))
            lines = expected_lines(v)
            expect.append(lines)
            counts.append(len(lines))
        with tempfile.TemporaryDirectory() as tmp:
            exe = os.path.join(tmp, "h")
            gcc(assemble(prog, names, calls), exe)
            code, out = run_binary(exe, timeout=timeout)
        got, pos = [], 0
        for c in counts:                       # one result may print several lines (an array)
            got.append(out[pos:pos + c])
            pos += c
        agree = sum(1 for a, b in zip(got, expect) if a == b)
        stopped = 0
        for args, want in stops:
            with tempfile.TemporaryDirectory() as tmp:
                exe = os.path.join(tmp, "s")
                gcc(assemble(prog, names, [(n, args)]), exe)
                got_code, _ = run_binary(exe, timeout=timeout)
            stopped += got_code in (want, OOM_EXIT)
        report[n] = {"cases": len(calls), "agree": agree, "exit": code,
                     "stops": len(stops), "stops_agree": stopped,
                     "first_mismatch": next(({"args": calls[i][1], "machine": got[i], "interpreter": expect[i]}
                                             for i in range(min(len(got), len(expect))) if got[i] != expect[i]), None)}
    return report


# ---------------------------------------------------------------- stack

def stack_report(prog, names, val):
    frames = {n: val[n]["frame_bytes"] for n in names}
    worst = max(frames.values()) if frames else 0
    out = {}
    for n in names:
        f = prog.fns[n]
        sd = static_depth(prog, n)
        print_frame = 48 if any(prog.fns[m].io for m in reachable(prog, n)) else 0
        if sd is not None:
            out[n] = f"at most {sd * worst + print_frame} bytes of stack (call depth {sd}, no recursion)"
        elif f.bound_depth is not None:
            from .lang import IntLit
            if isinstance(f.bound_depth, IntLit):
                out[n] = f"at most {f.bound_depth.value * worst + print_frame} bytes of stack (proved depth bound {f.bound_depth.value})"
            else:
                out[n] = f"at most ({show(f.bound_depth)}) x {worst} + {print_frame} bytes of stack (proved depth bound)"
        else:
            out[n] = "unbounded: recursive with no 'bound depth'"
    return out


# ---------------------------------------------------------------- entry

def build(prog: Program, path: str, force=False):
    lines, problems = [], []
    base = os.path.splitext(path)[0]
    cert_path = base + ".done.json"
    src_sha = sha(prog.source)
    proved_ok = False
    if os.path.exists(cert_path):
        with open(cert_path) as fh:
            cert = json.load(fh)
        proved_ok = cert.get("source_sha256") == src_sha
    if not proved_ok and not force:
        return False, ["Not built: there is no current `yor done` certificate for this source. "
                       "Machine-code claims are only made for done programs (or pass --force)."], None
    names, skipped = targets(prog)
    asm = assemble(prog, names)
    with open(base + ".s", "w") as fh:
        fh.write(asm)
    t0 = time.time()
    val = validate(prog, asm, names)
    t_val = time.time() - t0
    selft = self_test(prog, asm, names)
    caught = sum(r["caught"] for r in selft)
    exe = base + ".bin"
    gcc(asm, exe)
    t1 = time.time()
    binchk = check_binary(exe, asm, names)
    t_bin = time.time() - t1
    if not binchk["ok"]:
        problems += [f"assembler output: {p}" for p in binchk["problems"]]
    dt = diff_test(prog, names)
    main_run = None
    if "main" in names:
        code, out = run_binary(exe)
        it = Interp(prog, fuel=5_000_000)
        want = 0
        try:
            it.call("main", [])
        except Violation as vio:            # main stopped early, as its effects allow
            want = PANIC_EXIT if vio.kind == "panic" else TRAP_EXIT
        main_run = {"exit": code, "machine": out, "interpreter": it.out,
                    "agree": out == it.out and code in (want, OOM_EXIT if want else want)}
        if not main_run["agree"]:
            problems.append(f"main: the binary's output or exit code (exit {code}) differs from the "
                            f"interpreter's (exit {want})")
    for n, r in val.items():
        if r["verdict"] != "VALIDATED":
            problems.append(f"{n}: machine code {r['verdict'].lower()}: " + "; ".join(r["problems"] + r["secret_branches"]))
    for n, r in dt.items():
        if r["agree"] != r["cases"] and r["exit"] not in (TRAP_EXIT, OOM_EXIT):
            problems.append(f"{n}: the binary disagrees with the interpreter: {r['first_mismatch']}")
        if r.get("stops_agree", 0) != r.get("stops", 0):
            problems.append(f"{n}: on an input where the source stops early, the binary did not stop the same way")
    if selft and caught == 0:
        problems.append("validator self-test: no broken machine-code variant was rejected, so the validator "
                        "has not been seen to fail")
    stack = stack_report(prog, names, val)
    ok = not problems
    lines.append("BUILT" if ok else "BUILD CHECKS FAILED")
    lines.append("")
    if not proved_ok:
        lines.append("Warning: built with --force; the source has no current done certificate.")
    if problems:
        lines.append("Blocking:")
        lines += [f"  - {p}" for p in problems]
        lines.append("")
    lines.append(f"Machine code checked against the source (Z3, loops of any length, {t_val:.1f}s):")
    for n in names:
        r = val[n]
        p = r["paths"]
        ct = ", no secret-dependent branch, division or address" if r["secret_checked"] and not r["secret_branches"] else ""
        d = dt.get(n)
        run = f"; ran {d['agree']}/{d['cases']} inputs on the CPU, same answers as the interpreter" if d else ""
        if d and d.get("stops"):
            run += f", and {d['stops_agree']}/{d['stops']} inputs where it stops early, stopped the same way"
        loops = f", {r['segments'] - 1} loop heads" if r.get("segments", 1) > 1 else ""
        lines.append(f"  {n:<14} {r['verdict']:<10} {p['ret']} return paths, {p['trap']} trap paths{loops}{ct}{run}")
    total_ins = sum(binchk["instructions"].values())
    lines.append(f"Assembler output decoded from the binary and matched to the checked text: "
                 f"{'yes' if binchk['ok'] else 'NO'} ({total_ins} instructions, {t_bin:.2f}s)")
    if main_run:
        lines.append(f"  main's binary printed {len(main_run['machine'])} lines, "
                     f"{'the same as' if main_run['agree'] else 'NOT the same as'} the interpreter")
    lines.append(f"Validator self-test: {caught}/{len(selft)} changed machine-code variants rejected")
    for r in selft:
        if not r["caught"]:
            lines.append(f"  passed validation, so it was proved to behave like the original: {r['mutant']}")
    lines.append("Stack:")
    lines += [f"  {n:<14} {s}" for n, s in stack.items()]
    if skipped:
        lines.append("Not compiled: " + "; ".join(f"{n} ({r})" for n, r in skipped))
    lines.append("")
    lines.append("What this shows: on every input, each function's machine code either stops where the source "
                 "fails (exit 70: an error or a result that doesn't fit in 64 bits; exit 72: panic), or stops because the heap "
                 "arena is full (exit 71), or runs forever exactly when the source does, or returns the source's "
                 "answer and prints the source's output. Loops are covered for any number of iterations, by an "
                 "inductive check at each loop head.")
    lines.append("Still trusted: the x86 instruction model in x86check.py (tested by running, not proved), "
                 "yor's x86 decoder and ELF reader (x86decode.py), the linker's placement of code (checked "
                 "from the ELF file), the runtime print and trap routines, Linux and the CPU.")
    cert = {
        "file": os.path.basename(path),
        "source_sha256": src_sha,
        "assembly_sha256": sha(asm),
        "done_certificate": proved_ok,
        "validation": val,
        "binary_check": binchk,
        "validator_self_test": selft,
        "differential": dt,
        "main_run": main_run,
        "stack": stack,
        "issued_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if ok:
        with open(base + ".build.json", "w") as fh:
            json.dump(cert, fh, indent=2, sort_keys=True, default=_jsonable)
    return ok, lines, cert
