"""Translation validation for the x86-64 code that compile.py emits, for
runs of any length.

This module reads the assembly text back (the same text the assembler
gets), runs each function symbolically on a small model of the x86-64
instructions the compiler uses, and asks Z3 whether the machine code can
ever disagree with the source program (segsx.py, built on symexec.py's
encoding of yor on 64-bit words).

Loops are handled by cut points, not by unrolling. Every source `while`
head is matched with the machine label `.Lloop_<fn>_<k>`. At each such
head, the *simulation relation* says how the machine state encodes the
source state:

  * every variable in scope lives in its frame slot (rbp-relative, the
    same layout the compiler uses); a bool is 0 or 1;
  * an array variable's slot holds a pointer p to a heap block with
    mem[p] = its length and mem[p + 8 + 8i] = its element i, for every i
    below the length;
  * blocks of the function's own array locals lie in heap memory it
    allocated itself and don't overlap; blocks of array parameters lie in
    older heap memory, which the function never writes;
  * rbp = rsp0 - 8, rsp is at the bottom of the frame, the saved rbp is
    intact, and the heap pointer lies between its value at entry and the
    arena's end;
  * the output printed so far is the same.

Each segment (entry or loop head, to the next loop head or a return) is
loop-free. For every segment, the checker starts from an arbitrary machine
state that satisfies the relation (fresh symbols, no other knowledge),
derives the source state from it, runs both, and proves with Z3 that every
machine path either traps (exit 70), or reaches a loop head where the
source reaches the same loop head with no error and the relation holds
again, or returns where the source returns the same result and output.
That is an inductive argument, so it covers every run, however many loop
iterations it takes. Machine loops that match no source loop are refused.

What a pass means, per function: on every input, the machine code either
traps, or runs forever exactly when the source does, or returns the
source's result (for arrays: a fresh block with the same length and
elements) and prints the source's output; it restores rsp and rbp; it
writes only to its own stack frame, to heap memory allocated after it was
called, and to the heap pointer; every memory access is 8-byte aligned, so
modeling memory as 8-byte cells is exact. Calls are matched as
uninterpreted functions of their arguments (arrays by length and elements),
so each function is validated against its callees' source behavior, and
the callees are validated in turn.

For functions with `secret` parameters it also checks, on every path and
for runs of any length, that no conditional jump, division operand,
`rep` count or computed memory address depends on a secret: two copies of
the run that agree on public data must agree on each of them, and at loop
heads and returns public variables, the heap pointer and the output must
still agree.

Trusted: this instruction model (which is checked against the real CPU by
running the binaries, not proved), the runtime routines in compile.RUNTIME,
the memory layout (globals and heap below 2^40, stack above 2^41; build.py
checks the addresses in the ELF file), the kernel and the processor. The
assembler is checked separately: build.py decodes the bytes in the binary
and compares them with this text."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import z3

from .lang import (Program, Fn, Var, Steps, Let, Assign, AssignIndex, walk_stmts, walk_expr, BOOL, ARR, VOID,
                   YorError)
from .symexec import OUTBV, SX
from .segsx import SegSX, scope_at
from .compile import loops_in_order, loop_label, call_sites

BV = 64
MIN = z3.BitVecVal(-(2 ** 63), BV)
REGS = ["rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r11", "rsp", "rbp"]
STACK_LO = 2 ** 41
HEAP_TOP = 2 ** 40
MAX_LEN = 2 ** 37
MEM_RE = re.compile(r"qword ptr \[([^\]]+)\]")
RIP_SYMS = ("yor_hp", "yor_heap_limit")
JCC = ("jz", "je", "jnz", "jne", "jo", "js", "jns", "jae", "jb", "ja", "jbe")
MEMSORT = z3.ArraySort(z3.BitVecSort(BV), z3.BitVecSort(BV))

_fresh = [0]


def fresh(name, srt=None):
    _fresh[0] += 1
    n = f"{name}!{_fresh[0]}"
    return z3.Const(n, srt) if srt is not None else z3.BitVec(n, BV)


def bv(n):
    return z3.BitVecVal(n, BV)


def aligned(a):
    return z3.Extract(2, 0, a) == 0


@dataclass
class Ins:
    op: str
    args: list
    line: int       # line number in the .s file
    text: str
    note: object = None     # for a call: the index of the source call it implements


def split_functions(asm: str, names):
    """Map each yor function to its instructions and local labels."""
    lines = asm.split("\n")
    out, cur, note = {}, None, None
    for no, raw in enumerate(lines, 1):
        t = raw.strip()
        if t.startswith("#"):
            m = re.fullmatch(r"# yor-call (\d+)", t)
            note = int(m.group(1)) if m else note
            continue
        if t.split(" ")[0] in (".section", ".data", ".bss", ".text"):
            cur = None
            continue
        if not t or t.startswith("."):
            if cur and t.startswith(".L") and t.endswith(":"):
                out[cur]["labels"][t[:-1]] = len(out[cur]["ins"])
            continue
        if t.endswith(":"):
            lab = t[:-1]
            if lab.startswith("yor_") and lab[4:] in names:
                cur = lab[4:]
                out[cur] = {"ins": [], "labels": {}}
            else:
                cur = None
            continue
        if cur is None:
            continue
        if t.startswith("rep "):
            op, rest = t, ""
        else:
            op, _, rest = t.partition(" ")
        args = [a.strip() for a in rest.split(",")] if rest else []
        out[cur]["ins"].append(Ins(op, args, no, t, note if op == "call" else None))
        note = None
    return out


class Layout:
    """Addresses the linker picks, as symbols, with the facts the checker
    relies on about them."""

    def __init__(self):
        self.hpa = z3.BitVec("L_heap_ptr_addr", BV)
        self.hla = z3.BitVec("L_heap_limit_addr", BV)
        self.heap_lo = z3.BitVec("L_heap_lo", BV)
        self.hend = z3.BitVec("L_heap_end", BV)
        self.facts = [aligned(self.hpa), aligned(self.hla), self.hpa != self.hla,
                      z3.ULT(self.hpa, self.heap_lo), z3.ULT(self.hla, self.heap_lo), aligned(self.heap_lo),
                      aligned(self.hend), z3.ULE(self.heap_lo, self.hend), z3.ULE(self.hend, bv(HEAP_TOP))]

    def rip(self, sym):
        return {"yor_hp": self.hpa, "yor_heap_limit": self.hla}[sym]


class Heap:
    """Heap and globals as a base array plus a list of writes, newest last.
    Reads are resolved write by write (hread), asking Z3 small questions
    such as 'is this address below the heap pointer at the call?', so the
    formulas the checker builds stay small. `term()` gives the same memory
    as one Z3 array term when a whole array is needed."""
    __slots__ = ("base", "layers")

    def __init__(self, base, layers=()):
        self.base, self.layers = base, tuple(layers)

    def push(self, layer):
        return Heap(self.base, self.layers + (layer,))

    def term(self):
        t = self.base
        x = z3.BitVec("heap_x", BV)
        for L in self.layers:
            kind = L[0]
            if kind == "store":
                t = z3.Store(t, L[1], L[2])
            elif kind == "fill":
                _, dst, end, val = L
                t = z3.Lambda([x], z3.If(z3.And(z3.UGE(x, dst), z3.ULT(x, end)), val, z3.Select(t, x)))
            elif kind == "copy":
                _, dst, end, src = L
                t = z3.Lambda([x], z3.If(z3.And(z3.UGE(x, dst), z3.ULT(x, end)), z3.Select(t, src + (x - dst)),
                                         z3.Select(t, x)))
            else:
                _, keep, block, h = L
                t = z3.Lambda([x], z3.If(z3.ULT(x, keep), z3.Select(t, x), call_new(block, h, x)))
        return t


def call_new(block, h, a):
    """What a call leaves at address a above the old heap pointer: its
    result block, or unknown values."""
    if block is None:
        return z3.Select(h, a)
    r, ln, arr = block
    inside = z3.And(z3.UGE(a, r), z3.ULT(a, r + 8 + 8 * ln))
    return z3.If(inside, z3.If(a == r, ln, z3.Select(arr, z3.LShR(a - r - 8, 3))), z3.Select(h, a))


@dataclass
class MState:
    regs: dict
    zf: object
    sf: object
    of: object
    cf: object
    mem: object             # heap and globals: addresses below 2^40, as a Z3 array of 8-byte cells
    stack: dict             # the stack: offset from rsp0 (a constant) -> value
    out: object
    pc: list
    idx: int = 0
    moved: bool = False
    seen: set = field(default_factory=set)
    steps: int = 0

    def copy(self):
        return MState(dict(self.regs), self.zf, self.sf, self.of, self.cf, self.mem, dict(self.stack), self.out,
                      list(self.pc), self.idx, self.moved, set(self.seen), self.steps)


def taint_set(prog: Program, fn: Fn):
    """Variables that may hold secret-derived data (the same flow-insensitive
    fixpoint as lang.check_secrets)."""
    from .lang import secret_seed, _tainted
    tainted = secret_seed(fn)
    if not tainted:
        return tainted

    def has(e):
        return _tainted(e, tainted, prog)

    stmts = list(walk_stmts(fn.body))
    changed = True
    while changed:
        changed = False
        for s in stmts:
            if isinstance(s, (Let, Assign)) and s.name not in tainted and has(s.value):
                tainted.add(s.name)
                changed = True
            if isinstance(s, AssignIndex) and s.name not in tainted and (has(s.value) or has(s.idx)):
                tainted.add(s.name)
                changed = True
    return tainted


class FnCheck:
    def __init__(self, prog: Program, fn: Fn, code: dict, K: int = 0, timeout_ms: int = 20000,
                 max_paths: int = 2000):
        self.prog, self.fn, self.code = prog, fn, code
        self.timeout = timeout_ms
        self.max_paths = max_paths
        self.problems, self.leaves = [], {"ret": 0, "trap": 0, "oom": 0, "cut": 0, "budget": 0, "infeasible": 0}
        self.undecided = 0
        self.secret_branches = []
        self.min_rsp = 0          # lowest rsp seen, in bytes below the return address
        self.segments = 0
        self.L = Layout()

    # ---- frame layout (the compiler's; the checker re-derives it from the source)
    def layout(self):
        fn = self.fn
        n = len(fn.params)
        self.locals = []
        for s in walk_stmts(fn.body):
            if isinstance(s, Let) and s.name not in self.locals:
                self.locals.append(s.name)
        self.types = dict(fn.params)
        for s in walk_stmts(fn.body):
            if isinstance(s, Let):
                self.types[s.name] = s.value.ty
        self.slot = {p: 8 * (n - i) for i, (p, _) in enumerate(fn.params)}       # offsets from rsp0
        for j, name in enumerate(self.locals):
            self.slot[name] = -8 - 8 * (j + 1)
        self.frame = 8 * len(self.locals)
        self.loops = loops_in_order(fn.body)
        self.loop_at = {}
        for k, w in enumerate(self.loops):
            lab = loop_label(fn.name, k)
            if lab not in self.code["labels"]:
                raise YorError(f"x86check: no machine label {lab} for the loop at line {w.line}")
            self.loop_at[self.code["labels"][lab]] = w
        self.tainted = taint_set(self.prog, fn)
        self.sites = call_sites(self.prog, fn)

    def addr_of(self, name):
        return self.rsp0 + self.slot[name]

    def word(self, stack, name):
        return stack[self.slot[name]]

    # ---- the relation
    def block_end(self, p, n):
        return p + 8 + 8 * n

    def wf(self, p, n):
        return z3.And(aligned(p), n >= 0, z3.ULE(n, bv(MAX_LEN)), z3.UGE(p, self.L.heap_lo),
                      z3.ULE(p, self.L.hend), z3.ULE(self.block_end(p, n), self.L.hend))

    def disjoint(self, p, n, q, m):
        return z3.Or(z3.ULE(self.block_end(p, n), q), z3.ULE(self.block_end(q, m), p))

    def view(self, mem, stack, name):
        """The source value of a variable, read from machine memory."""
        t = self.types[name]
        w = self.word(stack, name)
        if t == BOOL:
            return w != 0
        if t == ARR:
            k = z3.BitVec("view_k", BV)
            return (z3.Lambda([k], z3.Select(mem, w + 8 + 8 * k)), z3.Select(mem, w))
        return w

    def layout_facts(self, rd, stack, scope, named=False):
        """What the relation promises about a machine state at a loop head,
        beyond the values themselves (which are read off memory with rd)."""
        bump = rd(self.L.hpa)
        out = [("saved rbp intact", stack[-8] == self.rbp0),
               ("heap limit intact", rd(self.L.hla) == self.L.hend),
               ("heap pointer in range", z3.And(z3.ULE(self.bump0, bump), z3.ULE(bump, self.L.hend), aligned(bump)))]
        owned = []
        for name, t in scope:
            w = self.word(stack, name)
            if t == BOOL:
                out.append((f"'{name}' is 0 or 1", z3.Or(w == 0, w == 1)))
            if t == ARR:
                n = rd(w)
                out.append((f"'{name}' is a well-formed block", self.wf(w, n)))
                if name in self.params:
                    out.append((f"'{name}' lies in older heap memory", z3.ULE(self.block_end(w, n), self.bump0)))
                else:
                    out.append((f"'{name}' lies in this call's heap memory",
                                z3.And(z3.UGE(w, self.bump0), z3.ULE(self.block_end(w, n), bump))))
                    owned.append((name, w, n))
        for i in range(len(owned)):
            for j in range(i + 1, len(owned)):
                out.append((f"'{owned[i][0]}' and '{owned[j][0]}' don't overlap",
                            self.disjoint(*owned[i][1:], *owned[j][1:])))
        return out if named else [f for _, f in out]

    def relation(self, st, scope, env, k):
        """Conditions for `st` to encode source environment `env` at a loop
        head, as (description, formula) pairs. `k` is a fresh index: the
        check is negated, so 'element k agrees' for an arbitrary k says
        'every element agrees' without a quantifier."""
        rd = lambda x: self.hread(st, x)
        conds = [("rbp is the frame base", st.regs["rbp"] == self.rsp0 - 8),
                 ("rsp is the frame bottom", st.regs["rsp"] == self.rsp0 - 8 - self.frame)]
        for name, _ in scope:
            self.sread(st, self.slot[name])
        self.sread(st, -8)
        conds += self.layout_facts(rd, st.stack, scope, named=True)
        for name, t in scope:
            if name not in env:
                continue
            w = self.word(st.stack, name)
            v = env[name]
            if t == BOOL:
                conds.append((f"'{name}'", w == z3.If(v, bv(1), bv(0))))
            elif t == ARR:
                arr, n = v
                inb = [k >= 0, k < n]
                conds.append((f"length of '{name}'", rd(w) == n))
                conds.append((f"elements of '{name}'", z3.Implies(z3.And(*inb),
                                                                  self.hread(st, w + 8 + 8 * k, inb) == z3.Select(arr, k))))
            else:
                conds.append((f"'{name}'", w == v))
        return conds

    # ---- setup
    def run(self):
        fn = self.fn
        self.layout()
        self.params = {p for p, _ in fn.params}
        self.rsp0 = z3.BitVec(f"m_rsp0_{fn.name}", BV)
        self.rbp0 = z3.BitVec(f"m_rbp0_{fn.name}", BV)
        self.bump0 = z3.BitVec(f"m_bump0_{fn.name}", BV)
        self.fn_facts = self.L.facts + [aligned(self.rsp0), z3.UGE(self.rsp0, bv(2 * STACK_LO)),
                                        z3.ULT(self.rsp0, bv(2 ** 62)), z3.ULE(self.L.heap_lo, self.bump0),
                                        z3.ULE(self.bump0, self.L.hend), aligned(self.bump0)]
        self.segment(None)
        for w in self.loops:
            self.segment(w)
        return self

    def segment(self, loop):
        """Check one segment: from the entry (loop=None) or from a loop head."""
        fn = self.fn
        self.segments += 1
        tag = "entry" if loop is None else f"loop{self.loops.index(loop)}"
        self.at_entry = loop is None
        self.inputs = []          # fresh symbols this segment depends on, for the secret twin
        mem0 = z3.Array(f"m_mem_{fn.name}_{tag}", z3.BitVecSort(BV), z3.BitVecSort(BV))
        regs = {r: fresh(f"m_{r}_{tag}") for r in REGS}
        self.inputs += [regs[r] for r in REGS if r not in ("rsp", "rbp")]
        scope = list(fn.params) if loop is None else scope_at(fn, loop)
        stack0 = {self.slot[name]: z3.BitVec(f"m_slot_{fn.name}_{tag}_{name}", BV) for name, _ in scope}
        self.slot_syms = dict(stack0)
        if loop is None:
            regs["rsp"], regs["rbp"] = self.rsp0, self.rbp0
            hyps = [z3.Select(mem0, self.L.hpa) == self.bump0, z3.Select(mem0, self.L.hla) == self.L.hend]
            for name, t in scope:
                w = self.word(stack0, name)
                if t == BOOL:
                    hyps.append(z3.Or(w == 0, w == 1))
                if t == ARR:
                    n = z3.Select(mem0, w)
                    hyps += [self.wf(w, n), z3.ULE(self.block_end(w, n), self.bump0)]
            start = 0
        else:
            stack0[-8] = self.rbp0
            regs["rbp"] = self.rsp0 - 8
            regs["rsp"] = self.rsp0 - 8 - self.frame
            hyps = self.layout_facts(lambda x: z3.Select(mem0, x), stack0, scope)
            start = [i for i, w in self.loop_at.items() if w is loop][0]
        self.mem0, self.stack0 = mem0, stack0
        self.hyps = self.fn_facts + hyps
        self.hyps_s = [z3.simplify(h) for h in self.hyps]
        out0 = fresh(f"m_out_{tag}", OUTBV)
        env = {name: self.view(mem0, stack0, name) for name, _ in scope}
        sx = SegSX(self.prog, fn, env, out0)
        self.src = sx.segment(loop)
        self.exits = sx.exits
        self.calls = sx.calls
        self.twin_facts = []
        flags = [fresh(f"{f}_{tag}", z3.BoolSort()) for f in ("zf", "sf", "of", "cf")]
        self.inputs += flags
        self.setup_twin(mem0, scope, loop)
        st = MState(regs, *flags, Heap(mem0), dict(stack0), out0, [], idx=start)
        self.paths = 0
        self.explore(st)

    # ---- the secret twin: a second run, equal on public data
    def setup_twin(self, mem0, scope, loop=None):
        self.twin_pairs = None
        if not self.fn.secret or self.fn.leak:
            return
        L = self.L
        a = z3.BitVec("twin_a", BV)
        public = [a == L.hpa, a == L.hla]
        self.twin_pairs = []
        for name, t in scope:
            sym = self.slot_syms[self.slot[name]]
            if t == ARR:                                       # where a block is, and its length, are public
                n = z3.Select(mem0, sym)
                public.append(a == sym)
                if name not in self.tainted:
                    public.append(z3.And(z3.UGE(a, sym + 8), z3.ULT(a, self.block_end(sym, n))))
            elif name in self.tainted:
                self.twin_pairs.append((sym, fresh("twin_slot")))
        other = z3.Array(f"twin_mem_{self.fn.name}_{self.segments}", z3.BitVecSort(BV), z3.BitVecSort(BV))
        twin_mem = z3.Lambda([a], z3.If(z3.Or(*public), z3.Select(mem0, a), z3.Select(other, a)))
        self.twin_pairs.append((mem0, twin_mem))
        # Both runs meet `requires` (read as mathematics). Parameters are
        # read-only, so this holds at every loop head too. Clauses about
        # arrays are left out, which only makes the check stricter.
        # At a loop head of a proved function, both runs also meet the loop's
        # invariants, which `yor check` proved for the source (and the
        # relation says the machine state encodes a source state).
        env = {}
        for p, t in scope:
            sym = self.slot_syms[self.slot[p]]
            if t == BOOL:
                env[p] = sym != 0
            elif t != ARR:
                env[p] = z3.BV2Int(sym, is_signed=True)
        sx = SX(self.prog, self.fn, K=0, params=env, contracts=False)
        clauses = [c.expr for c in self.fn.requires]
        if loop is not None and self.fn.status == "proved":
            clauses += [inv for inv in loop.invariants
                        if not any(isinstance(x, Steps) for x in walk_expr(inv))]
        self.twin_req = []
        for c in clauses:
            try:
                self.twin_req.append(sx.spec(c, dict(env)))
            except (KeyError, YorError, z3.Z3Exception):
                pass
        self.twin_pairs += [(x, fresh("twin_in", x.sort())) for x in self.inputs]

    def note_input(self, x):
        """A fresh symbol whose value may differ between the two runs."""
        if self.twin_pairs is not None:
            self.twin_pairs.append((x, fresh("twin_in", x.sort())))

    def twin(self, f):
        return z3.substitute(f, *self.twin_pairs)

    def twin_solver(self, st):
        s = self.solver()
        s.add(*st.pc, *[self.twin(c) for c in st.pc], *[self.twin(h) for h in self.hyps])
        s.add(*[self.twin(f) for f in self.twin_facts])
        s.add(*self.twin_req, *[self.twin(f) for f in self.twin_req])
        return s

    def secret_check(self, st, f, ins, what):
        if self.twin_pairs is None:
            return
        s = self.twin_solver(st)
        s.add(f != self.twin(f))
        r = s.check()
        if r == z3.sat:
            self.secret_branches.append(f"line {ins.line}: `{ins.text}` {what}")
        elif r == z3.unknown:
            self.undecided += 1

    # ---- heap reads
    def hread(self, st, a, extra=()):
        """The value at heap address a, resolved through the writes since
        the segment started. extra: assumptions under which the value is
        used (the caller only uses it where they hold)."""
        cache = {}
        box = []

        def decide(f):
            f = z3.simplify(f)
            if z3.is_true(f):
                return True
            if z3.is_false(f):
                return False
            key = f.hash() if hasattr(f, "hash") else str(f)
            if key in cache:
                return cache[key]
            if not box:
                sv = self.solver()
                sv.set("timeout", 2000)
                sv.add(*st.pc, *extra)
                box.append(sv)
            sv = box[0]
            res = None
            sv.push()
            sv.add(z3.Not(f))
            if sv.check() == z3.unsat:
                res = True
            sv.pop()
            if res is None:
                sv.push()
                sv.add(f)
                if sv.check() == z3.unsat:
                    res = False
                sv.pop()
            cache[key] = res
            return res

        def go(i, a):
            layers = st.mem.layers
            while i >= 0:
                L = layers[i]
                kind = L[0]
                if kind == "store":
                    d = decide(a == L[1])
                    if d is True:
                        return L[2]
                    if d is None:
                        return z3.If(a == L[1], L[2], go(i - 1, a))
                elif kind in ("fill", "copy"):
                    _, dst, end, x = L
                    inside = z3.And(z3.UGE(a, dst), z3.ULT(a, end))
                    d = decide(inside)
                    here = (lambda: x) if kind == "fill" else (lambda: go(i - 1, x + (a - dst)))
                    if d is True:
                        return here()
                    if d is None:
                        return z3.If(inside, here(), go(i - 1, a))
                else:
                    _, keep, block, h = L
                    d = decide(z3.ULT(a, keep))
                    if d is not True:
                        new = call_new(block, h, a)
                        if block is not None:
                            r, ln, arr = block
                            inb = decide(z3.And(z3.UGE(a, r), z3.ULT(a, r + 8 + 8 * ln)))
                            if inb is True:
                                isr = decide(a == r)
                                new = ln if isr is True else z3.Select(arr, z3.LShR(a - r - 8, 3)) if isr is False else \
                                    z3.If(a == r, ln, z3.Select(arr, z3.LShR(a - r - 8, 3)))
                            elif inb is False:
                                new = z3.Select(h, a)
                        if d is False:
                            return new
                        return z3.If(z3.ULT(a, keep), go(i - 1, a), new)
                i -= 1
            return z3.Select(st.mem.base, a)

        return go(len(st.mem.layers) - 1, a)

    # ---- solver helpers
    def solver(self):
        s = z3.Solver()
        s.set("timeout", self.timeout)
        s.add(*self.hyps_s)
        return s

    def feasible(self, pc):
        s = self.solver()
        s.add(*pc)
        return s.check() != z3.unsat

    def must(self, st, cond, msg):
        """Report msg unless cond holds on every input that reaches here."""
        s = self.solver()
        s.add(*st.pc, z3.Not(cond))
        r = s.check()
        if r == z3.sat:
            self.problems.append(msg)
        elif r == z3.unknown:
            self.undecided += 1

    # ---- operands
    def offset(self, x, ins):
        """x - rsp0 as a Python int; stack addresses are always rsp0 plus a constant."""
        d = z3.simplify(x - self.rsp0)
        if not z3.is_bv_value(d):
            raise YorError(f"x86check: stack address not at a constant offset in `{ins.text}` at line {ins.line}")
        return d.as_signed_long()

    def sread(self, st, off):
        if off not in st.stack:
            v = fresh(f"m_stack_{off}")
            self.note_input(v)
            st.stack[off] = v
        return st.stack[off]

    def swrite(self, st, off, v, ins):
        if not (-(2 ** 20) < off < 0 and off % 8 == 0):
            self.problems.append(f"line {ins.line}: `{ins.text}` writes outside its own stack frame")
        st.stack[off] = v

    def addr(self, st, inner, ins):
        """('stack', offset) or ('heap', address, computed)."""
        inner = inner.replace(" ", "")
        m = re.fullmatch(r"rip\+(\w+)", inner)
        if m:
            if m.group(1) not in RIP_SYMS:
                raise YorError(f"x86check: unknown symbol in `{ins.text}`")
            return ("heap", self.L.rip(m.group(1)), False)
        m = re.fullmatch(r"(\w+)(?:\+(\w+)\*8)?([+-]\d+)?", inner)
        if not m or m.group(1) not in st.regs or (m.group(2) and m.group(2) not in st.regs):
            raise YorError(f"x86check: unsupported address in `{ins.text}` at line {ins.line}")
        disp = int(m.group(3)) if m.group(3) else 0
        if m.group(1) in ("rbp", "rsp") and not m.group(2):
            return ("stack", self.offset(st.regs[m.group(1)], ins) + disp)
        a = st.regs[m.group(1)]
        if m.group(2):
            a = a + 8 * st.regs[m.group(2)]
        return ("heap", a + disp, True)

    def heap_access(self, st, address, ins, what):
        self.must(st, z3.And(aligned(address), z3.ULT(address, bv(HEAP_TOP))),
                  f"line {ins.line}: `{ins.text}` may {what} an unaligned address or one outside the heap")
        self.secret_check(st, address, ins, f"{what}s an address that depends on a secret")

    def read(self, st, a, ins):
        if a in st.regs:
            return st.regs[a]
        m = MEM_RE.fullmatch(a)
        if m:
            loc = self.addr(st, m.group(1), ins)
            if loc[0] == "stack":
                return self.sread(st, loc[1])
            if loc[2]:
                self.heap_access(st, loc[1], ins, "read")
            return self.hread(st, loc[1])
        if re.fullmatch(r"-?\d+", a):
            return bv(int(a))
        raise YorError(f"x86check: unsupported operand {a!r} at line {ins.line}")

    def write(self, st, a, v, ins):
        if a in st.regs:
            st.regs[a] = v
            return
        m = MEM_RE.fullmatch(a)
        if not m:
            raise YorError(f"x86check: unsupported destination {a!r} at line {ins.line}")
        loc = self.addr(st, m.group(1), ins)
        if loc[0] == "stack":
            self.swrite(st, loc[1], v, ins)
            return
        if loc[2]:
            self.heap_access(st, loc[1], ins, "write")
        self.store(st, loc[1], v, ins)

    def may_write(self, st, a):
        bump = self.hread(st, self.L.hpa)
        return z3.And(aligned(a), z3.Or(a == self.L.hpa, z3.And(z3.UGE(a, self.bump0), z3.ULT(a, bump))))

    def store(self, st, address, v, ins):
        """A heap or global store: only the heap pointer, or heap memory this
        call allocated."""
        if not z3.eq(address, self.L.hpa):
            self.must(st, self.may_write(st, address),
                      f"line {ins.line}: `{ins.text}` may write outside its own heap blocks")
        st.mem = st.mem.push(("store", address, v))

    def setflags(self, st, res):
        st.zf = res == 0
        st.sf = res < 0

    # ---- exploration
    def explore(self, st: MState):
        ins_list, labels = self.code["ins"], self.code["labels"]
        while True:
            if st.moved and st.idx in self.loop_at:
                self.at_cut(st, self.loop_at[st.idx])
                return
            if self.paths > self.max_paths:
                self.leaves["budget"] += 1
                return
            if st.idx >= len(ins_list):
                self.leaves["budget"] += 1
                return
            if st.idx in st.seen:
                self.problems.append(f"line {ins_list[st.idx].line}: a machine loop that matches no source loop")
                return
            st.seen.add(st.idx)
            st.moved = True
            st.steps += 1
            ins = ins_list[st.idx]
            op, a = ins.op, ins.args
            st.idx += 1
            d = z3.simplify(st.regs["rsp"] - self.rsp0)
            if z3.is_bv_value(d):
                self.min_rsp = min(self.min_rsp, d.as_signed_long())
            if op == "push":
                v = self.read(st, a[0], ins)
                st.regs["rsp"] = st.regs["rsp"] - 8
                self.swrite(st, self.offset(st.regs["rsp"], ins), v, ins)
            elif op == "pop":
                st.regs[a[0]] = self.sread(st, self.offset(st.regs["rsp"], ins))
                st.regs["rsp"] = st.regs["rsp"] + 8
            elif op == "mov":
                self.write(st, a[0], self.read(st, a[1], ins), ins)
            elif op in ("add", "sub") and a[0] == "rsp":
                k = int(a[1])
                st.regs["rsp"] = st.regs["rsp"] + (k if op == "add" else -k)
            elif op == "add":
                x, y = st.regs[a[0]], self.read(st, a[1], ins)
                r = x + y
                st.of = z3.And((x < 0) == (y < 0), (r < 0) != (x < 0))
                st.cf = z3.ULT(r, x)
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "sub":
                x, y = st.regs[a[0]], self.read(st, a[1], ins)
                r = x - y
                st.of = z3.And((x < 0) != (y < 0), (r < 0) != (x < 0))
                st.cf = z3.ULT(x, y)
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "imul":
                x, y = st.regs[a[0]], self.read(st, a[1], ins)
                r = x * y
                st.of = z3.Not(z3.BVMulNoOverflow(x, y, signed=True))
                st.cf = st.of
                st.zf, st.sf = fresh("zf_imul", z3.BoolSort()), fresh("sf_imul", z3.BoolSort())
                self.note_input(st.zf)
                self.note_input(st.sf)
                st.regs[a[0]] = r
            elif op == "neg":
                x = st.regs[a[0]]
                st.of = x == MIN
                st.cf = x != 0
                r = -x
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "xor":
                r = st.regs[a[0]] ^ self.read(st, a[1], ins)
                st.of = st.cf = z3.BoolVal(False)
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "cmp":
                x, y = self.read(st, a[0], ins), self.read(st, a[1], ins)
                r = x - y
                st.of = z3.And((x < 0) != (y < 0), (r < 0) != (x < 0))
                st.cf = z3.ULT(x, y)
                self.setflags(st, r)
            elif op == "test":
                r = self.read(st, a[0], ins) & self.read(st, a[1], ins)
                st.of = st.cf = z3.BoolVal(False)
                self.setflags(st, r)
            elif op.startswith("set"):
                cond = self.cc(st, op[3:])
                st.regs["rax"] = z3.Concat(z3.Extract(63, 8, st.regs["rax"]),
                                           z3.If(cond, z3.BitVecVal(1, 8), z3.BitVecVal(0, 8)))
            elif op == "movzx":
                st.regs["rax"] = z3.ZeroExt(56, z3.Extract(7, 0, st.regs["rax"]))
            elif op == "cqo":
                st.regs["rdx"] = st.regs["rax"] >> 63
            elif op == "idiv":
                x, y = st.regs["rax"], st.regs[a[0]]
                self.secret_check(st, x, ins, "divides a value that depends on a secret")
                self.secret_check(st, y, ins, "divides by a value that depends on a secret")
                trap = z3.Or(y == 0, z3.And(x == MIN, y == -1), st.regs["rdx"] != (x >> 63))
                if self.fork_trap(st, trap, ins):
                    return
                st.regs["rax"], st.regs["rdx"] = x / y, z3.SRem(x, y)
            elif op in ("rep stosq", "rep movsq"):
                self.rep(st, op, ins)
            elif op == "jmp":
                if a[0] in ("yor_trap", "yor_oom", "yor_panic"):
                    self.trap(st, a[0], ins)
                    return
                st.idx = labels[a[0]]
            elif op in JCC:
                cond = {"jz": st.zf, "je": st.zf, "jnz": z3.Not(st.zf), "jne": z3.Not(st.zf),
                        "jo": st.of, "js": st.sf, "jns": z3.Not(st.sf), "jae": z3.Not(st.cf), "jb": st.cf,
                        "ja": z3.And(z3.Not(st.cf), z3.Not(st.zf)), "jbe": z3.Or(st.cf, st.zf)}[op]
                self.secret_check(st, cond, ins, "branches on a secret")
                taken, fall = st.copy(), st
                taken.pc.append(cond)
                fall.pc.append(z3.Not(cond))
                if self.feasible(taken.pc):
                    if a[0] in ("yor_trap", "yor_oom", "yor_panic"):
                        self.trap(taken, a[0], ins)
                    else:
                        self.paths += 1
                        taken.idx = labels[a[0]]
                        self.explore(taken)
                if not self.feasible(fall.pc):
                    self.leaves["infeasible"] += 1
                    return
            elif op == "call":
                self.call(st, a[0], ins)
            elif op == "ret":
                self.finish(st, ins)
                return
            else:
                raise YorError(f"x86check: unsupported instruction `{ins.text}` at line {ins.line}")

    def cc(self, st, c):
        lt = st.sf != st.of
        return {"e": st.zf, "ne": z3.Not(st.zf), "l": lt, "le": z3.Or(st.zf, lt),
                "g": z3.And(z3.Not(st.zf), z3.Not(lt)), "ge": z3.Not(lt)}[c]

    def trap(self, st, target, ins):
        """yor_trap (exit 70) is allowed only where the source fails: an
        error (division by zero, index out of bounds, negative length) or a
        result that doesn't fit in 64 bits. yor_oom (exit 71: the heap arena
        is full) is always allowed; the source has no memory limit.
        yor_panic (exit 72) is allowed only where the source stops with an
        error too, which is where it reaches `panic`."""
        if target == "yor_oom":
            self.leaves["oom"] += 1
            return
        if target == "yor_panic":
            self.leaves["trap"] += 1
            self.must(st, self.src.err, f"line {ins.line}: `{ins.text}` may panic where the source doesn't stop")
            return
        self.leaves["trap"] += 1
        self.must(st, z3.Or(self.src.err, self.src.ovf),
                  f"line {ins.line}: `{ins.text}` may abort on an input where the source doesn't fail")

    def fork_trap(self, st, trap, ins):
        s = self.solver()
        s.add(*st.pc, trap)
        if s.check() != z3.unsat:
            t = st.copy()
            t.pc.append(trap)
            self.trap(t, "yor_trap", ins)
        st.pc.append(z3.Not(trap))
        if not self.feasible(st.pc):
            self.leaves["infeasible"] += 1
            return True
        return False

    def rep(self, st, op, ins):
        """rep stosq / rep movsq with the direction flag clear (Linux starts
        processes with it clear and nothing here sets it). Only fills and
        copies into the function's own heap blocks are accepted."""
        n, dst, src = st.regs["rcx"], st.regs["rdi"], st.regs["rsi"]
        self.secret_check(st, n, ins, "repeats a number of times that depends on a secret")
        self.secret_check(st, dst, ins, "writes an address that depends on a secret")
        bump = self.hread(st, self.L.hpa)
        end = dst + 8 * n
        ok = [aligned(dst), z3.ULE(n, bv(MAX_LEN)), z3.UGE(dst, self.bump0), z3.ULE(end, bump)]
        if op == "rep movsq":
            self.secret_check(st, src, ins, "reads an address that depends on a secret")
            ok += [aligned(src), z3.ULE(src + 8 * n, bv(HEAP_TOP)),
                   z3.Or(z3.ULE(src + 8 * n, dst), z3.ULE(end, src))]
        self.must(st, z3.Implies(n != 0, z3.And(*ok)),
                  f"line {ins.line}: `{ins.text}` may write outside its own heap blocks, or overlap")
        if op == "rep stosq":
            st.mem = st.mem.push(("fill", dst, end, st.regs["rax"]))
        else:
            st.mem = st.mem.push(("copy", dst, end, src))
            st.regs["rsi"] = src + 8 * n
        st.regs["rdi"] = end
        st.regs["rcx"] = bv(0)

    def clobber(self, st, tag):
        for r in ("rcx", "rdx", "rsi", "rdi", "r8", "r9", "r11"):
            st.regs[r] = fresh(f"m_{r}_after_{tag}")
            self.note_input(st.regs[r])
        for f in ("zf", "sf", "of", "cf"):
            setattr(st, f, fresh(f"{f}_after_{tag}", z3.BoolSort()))
            self.note_input(getattr(st, f))

    def drop_below(self, st, off):
        """The callee's frame (and the return address) are gone after a call."""
        for k in [k for k in st.stack if k < off]:
            del st.stack[k]

    def call(self, st, target, ins):
        rsp_c = st.regs["rsp"]
        off_c = self.offset(rsp_c, ins)
        if target in ("yor_print_int", "yor_print_bool"):
            v = st.regs["rax"]
            item = v if target == "yor_print_int" else z3.If(v != 0, bv(1), bv(0))
            st.out = z3.Concat(st.out, z3.Unit(item))
            self.drop_below(st, off_c)
            st.regs["rax"] = fresh("m_rax_after_print")
            self.note_input(st.regs["rax"])
            self.clobber(st, "print")
            return
        name = target[4:]
        if not target.startswith("yor_") or name not in self.prog.fns:
            raise YorError(f"x86check: call to unknown `{target}` at line {ins.line}")
        callee = self.prog.fns[name]
        n = len(callee.params)
        bump = self.hread(st, self.L.hpa)
        args = []
        for i, (p, t) in enumerate(callee.params):
            w = self.sread(st, off_c + 8 * (n - 1 - i))
            if t == BOOL:
                self.must(st, z3.Or(w == 0, w == 1), f"line {ins.line}: argument '{p}' of {name} may not be 0 or 1")
                args.append(w != 0)
            elif t == ARR:
                ln = self.hread(st, w)
                self.must(st, z3.And(self.wf(w, ln), z3.ULE(self.block_end(w, ln), bump)),
                          f"line {ins.line}: argument '{p}' of {name} may not be a valid array block")
                args.append((w, ln))
            else:
                args.append(w)
        node = self.sites[ins.note] if ins.note is not None and ins.note < len(self.sites) else None
        site = self.calls.get(id(node)) if node is not None else None
        where = f"call at line {ins.line}"
        if site is None or site.callee is not callee:
            self.problems.append(f"{where}: matches no call to '{name}' in the source")
            out = fresh("m_out_unmatched", OUTBV) if callee.io else None
            ret = None if callee.ret == VOID else (
                (fresh("m_arr_unmatched", z3.ArraySort(z3.BitVecSort(BV), z3.BitVecSort(BV))), fresh("m_len_unmatched"))
                if callee.ret == ARR else fresh("m_ret_unmatched", z3.BoolSort() if callee.ret == BOOL else None))
        else:
            k = fresh("arg_elem_k")
            conds = [("the source makes the same call", site.guard), ("source has no error before it", z3.Not(site.err)),
                     ("no 64-bit overflow in the source before it", z3.Not(site.ovf))]
            same = []
            for (p, t), mv, sv in zip(callee.params, args, site.args):
                if t == ARR:
                    inb = [k >= 0, k < sv[1]]
                    conds.append((f"length of argument '{p}'", mv[1] == sv[1]))
                    conds.append((f"elements of argument '{p}'",
                                  z3.Implies(z3.And(*inb), self.hread(st, mv[0] + 8 + 8 * k, inb) == z3.Select(sv[0], k))))
                else:
                    conds.append((f"argument '{p}'", mv == sv))
            self.check_all(st, conds, where)
            out, ret = site.out, site.ret
        if self.twin_pairs is not None:
            flat_m, res = [], []
            whole = st.mem.term()
            for (_, t), mv in zip(callee.params, args):
                if t == ARR:
                    j = z3.BitVec("mask_j", BV)
                    flat_m += [z3.Lambda([j], z3.If(z3.And(j >= 0, j < mv[1]), z3.Select(whole, mv[0] + 8 + 8 * j),
                                                    bv(0))), mv[1]]
                else:
                    flat_m.append(mv)
            for x in ([out] if out is not None else []) + (list(ret) if isinstance(ret, tuple) else [ret] if ret is not None else []):
                self.note_input(x)
                res.append(x)
            if res:
                self.twin_facts.append(z3.Implies(z3.And(*[a == self.twin(a) for a in flat_m]) if flat_m else z3.BoolVal(True),
                                                  z3.And(*[x == self.twin(x) for x in res])))
        if out is not None:
            st.out = z3.Concat(st.out, out)
        new_bump = fresh(f"m_bump_after_{name}")
        st.pc += [z3.ULE(bump, new_bump), z3.ULE(new_bump, self.L.hend), aligned(new_bump)]
        h = fresh(f"m_havoc_{name}", MEMSORT)
        self.note_input(h)
        rax = fresh(f"m_rax_after_{name}")
        self.note_input(rax)
        block = None
        if callee.ret == ARR:
            arr, ln = ret
            r = fresh(f"m_block_from_{name}")
            st.pc += [self.wf(r, ln), z3.UGE(r, bump), z3.ULE(self.block_end(r, ln), new_bump)]
            block = (r, ln, arr)
            rax = r
        elif callee.ret == BOOL:
            rax = z3.If(ret, bv(1), bv(0))
        elif callee.ret != VOID:
            rax = ret
        st.mem = st.mem.push(("call", bump, block, h)).push(("store", self.L.hpa, new_bump))
        self.drop_below(st, off_c)
        self.clobber(st, f"call_{name}")
        st.regs["rax"] = rax

    # ---- leaves
    def at_cut(self, st, loop):
        self.leaves["cut"] += 1
        ex = self.exits.get(id(loop))
        where = f"loop at line {loop.line}"
        if ex is None:
            self.problems.append(f"{where}: the machine code reaches this loop's head where the source can't")
            return
        scope = scope_at(self.fn, loop)
        k = fresh("elem_k")
        conds = [("source reaches the same loop head", ex.active), ("source has no error", z3.Not(ex.err)),
                 ("no 64-bit overflow in the source", z3.Not(ex.ovf)), ("same output", st.out == ex.out)]
        conds += self.relation(st, scope, ex.env, k)
        self.check_all(st, conds, where)
        if self.twin_pairs is not None:
            self.twin_relation(st, scope, where)

    def check_all(self, st, conds, where):
        """Each condition is its own query (simplified first, which also
        beta-reduces the memory lambdas): many small queries are much
        faster than one large disjunction."""
        s = self.solver()
        s.add(*[z3.simplify(c) for c in st.pc])
        broken, inputs, unknown = [], None, False
        for d, c in conds:
            s.push()
            s.add(z3.simplify(z3.Not(c)))
            r = s.check()
            if r == z3.sat:
                broken.append(d)
                if inputs is None:
                    inputs = self.model_inputs(s.model())
            elif r == z3.unknown:
                unknown = True
            s.pop()
        if broken:
            self.problems.append(f"{where}: machine and source disagree ({', '.join(broken)})"
                                 + (f" on input {inputs}" if inputs is not None else ""))
        elif unknown:
            self.undecided += 1

    def model_inputs(self, m):
        if not self.at_entry:
            return None
        out = {}
        for name, t in self.fn.params:
            v = m.eval(self.word(self.stack0, name), model_completion=True)
            if t == ARR:
                ln = m.eval(z3.Select(self.mem0, v), model_completion=True).as_signed_long()
                xs = [m.eval(z3.Select(self.mem0, v + 8 + 8 * i), model_completion=True).as_signed_long()
                      for i in range(max(0, min(ln, 8)))]
                out[name] = xs if ln <= 8 else f"{ln} elements, starting {xs}"
            elif t == BOOL:
                out[name] = v.as_long() != 0
            else:
                out[name] = v.as_signed_long()
        return out

    def finish(self, st, ins):
        self.leaves["ret"] += 1
        src = self.src
        rax = st.regs["rax"]
        bump = self.hread(st, self.L.hpa)
        conds = [("rsp and rbp restored", z3.And(st.regs["rsp"] == self.rsp0, st.regs["rbp"] == self.rbp0)),
                 ("heap pointer in range", z3.And(z3.ULE(self.bump0, bump), z3.ULE(bump, self.L.hend), aligned(bump))),
                 ("source returns too", src.returned), ("source has no error", z3.Not(src.err)),
                 ("no 64-bit overflow in the source", z3.Not(src.ovf)), ("same output", st.out == src.out)]
        if self.fn.ret == BOOL:
            conds.append(("same result", z3.And(z3.Or(rax == 0, rax == 1), (rax != 0) == src.ret)))
        elif self.fn.ret == ARR:
            arr, n = src.ret
            k = fresh("ret_k")
            inb = [k >= 0, k < n]
            conds += [("result is a fresh block", z3.And(self.wf(rax, n), z3.UGE(rax, self.bump0),
                                                         z3.ULE(self.block_end(rax, n), bump))),
                      ("same result length", self.hread(st, rax) == n),
                      ("same result elements", z3.Implies(z3.And(*inb),
                                                          self.hread(st, rax + 8 + 8 * k, inb) == z3.Select(arr, k)))]
        elif self.fn.ret != VOID:
            conds.append(("same result", rax == src.ret))
        self.check_all(st, conds, f"return at line {ins.line}")
        if self.twin_pairs is not None:
            tw = [("same heap use", bump == self.twin(bump)), ("same output", st.out == self.twin(st.out))]
            if self.fn.ret == ARR:
                tw += [("same result block", rax == self.twin(rax)),
                       ("same result length", self.hread(st, rax) == self.twin(self.hread(st, rax)))]
            self.check_twin(st, tw, f"return at line {ins.line}")

    def twin_relation(self, st, scope, where):
        k = fresh("twin_k")
        hp = self.hread(st, self.L.hpa)
        conds = [("same heap use", hp == self.twin(hp)),
                 ("same output", st.out == self.twin(st.out))]
        for name, t in scope:
            w = self.sread(st, self.slot[name])
            if t == ARR:
                n = self.hread(st, w)
                conds += [(f"where '{name}' is", w == self.twin(w)), (f"length of '{name}'", n == self.twin(n))]
                if name not in self.tainted:
                    e = self.hread(st, w + 8 + 8 * k, [k >= 0, k < n])
                    conds.append((f"elements of '{name}'", z3.Implies(z3.And(k >= 0, k < n), e == self.twin(e))))
            elif name not in self.tainted:
                conds.append((f"'{name}'", w == self.twin(w)))
        self.check_twin(st, conds, where)

    def check_twin(self, st, conds, where):
        s = self.twin_solver(st)
        s.add(z3.Not(z3.And(*[c for _, c in conds])))
        r = s.check()
        if r == z3.sat:
            m = s.model()
            broken = [d for d, c in conds if z3.is_false(m.eval(c, model_completion=True))]
            self.secret_branches.append(f"{where}: public data may depend on a secret ({', '.join(broken)})")
        elif r == z3.unknown:
            self.undecided += 1


def validate(prog: Program, asm: str, names, K: int = 0, timeout_ms: int = 20000):
    """K is accepted for compatibility and ignored: validation covers loops
    of any length."""
    code = split_functions(asm, set(names))
    report = {}
    for n in names:
        fc = FnCheck(prog, prog.fns[n], code[n], timeout_ms=timeout_ms).run()
        ok = not fc.problems and not fc.undecided and not fc.secret_branches and not fc.leaves["budget"]
        report[n] = {
            "verdict": "VALIDATED" if ok else ("UNDECIDED" if not fc.problems and not fc.secret_branches else "MISMATCH"),
            "paths": dict(fc.leaves),
            "segments": fc.segments,
            "undecided": fc.undecided,
            "problems": fc.problems,
            "secret_branches": fc.secret_branches,
            "secret_checked": bool(prog.fns[n].secret),
            "frame_bytes": 8 - fc.min_rsp,     # its return address plus everything it pushes below it
        }
    return report
