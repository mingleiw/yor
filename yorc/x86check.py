"""Translation validation for the x86-64 code that compile.py emits.

This module reads the assembly text back (the same text the assembler
gets), runs each function symbolically on a small model of the x86-64
instructions the compiler uses, and asks Z3 whether the machine code can
ever return normally with a different result or different output than the
source program (from symexec.py's independent bounded encoding of yor).

What a pass means, per function: for every input on which the source
finishes within K iterations of each loop, the machine code either aborts
through `yor_trap` (64-bit overflow or division trap) or returns the
source's result and prints the source's output; it restores rsp and rbp,
and it writes only inside its own stack frame. Calls are matched as
uninterpreted functions, so each function is validated against its
callees' source behavior, and the callees are validated in turn.

For functions with `secret` parameters it also checks that no conditional
jump and no division operand depends on a secret, on any path.

Trusted: this instruction model (which is checked against the real CPU by
running the binaries, not proved), the assembler and linker, the runtime
routines in compile.RUNTIME, the kernel and the processor."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import z3

from .lang import Program, Fn, INT, I64, BOOL, VOID, YorError
from .symexec import SX, OUTBV

BV = 64
MIN = z3.BitVecVal(-(2 ** 63), BV)
REGS = ["rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r11", "rsp", "rbp"]
MEM_RE = re.compile(r"qword ptr \[(rbp|rsp)([+-]\d+)?\]")


def bv(n):
    return z3.BitVecVal(n, BV)


def to_int(x):
    return z3.BV2Int(x, is_signed=True)


@dataclass
class Ins:
    op: str
    args: list
    line: int       # line number in the .s file
    text: str


def split_functions(asm: str, names):
    """Map each yor function to its instructions and local labels."""
    lines = asm.split("\n")
    out, cur = {}, None
    for no, raw in enumerate(lines, 1):
        t = raw.strip()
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
        op, _, rest = t.partition(" ")
        args = [a.strip() for a in rest.split(",")] if rest else []
        out[cur]["ins"].append(Ins(op, args, no, t))
    return out


@dataclass
class MState:
    regs: dict
    zf: object
    sf: object
    of: object
    mem: object
    out: object
    pc: list
    idx: int = 0
    visits: dict = field(default_factory=dict)
    steps: int = 0

    def copy(self):
        return MState(dict(self.regs), self.zf, self.sf, self.of, self.mem, self.out, list(self.pc),
                      self.idx, dict(self.visits), self.steps)


class FnCheck:
    def __init__(self, prog: Program, fn: Fn, code: dict, K: int = 4, timeout_ms: int = 20000,
                 max_paths: int = 400):
        self.prog, self.fn, self.code, self.K = prog, fn, code, K
        self.timeout = timeout_ms
        self.max_paths = max_paths
        self.problems, self.leaves = [], {"ret": 0, "trap": 0, "oob": 0, "budget": 0, "infeasible": 0}
        self.undecided = 0
        self.secret_branches = []
        self.min_rsp = 0          # lowest rsp seen, in bytes below the return address

    # ---- setup
    def run(self):
        fn = self.fn
        n = len(fn.params)
        self.rsp0 = z3.BitVec(f"m_rsp0_{fn.name}", BV)
        self.rbp0 = z3.BitVec(f"m_rbp0_{fn.name}", BV)
        self.mparams = {p: z3.BitVec(f"m_{fn.name}_{p}", BV) for p, _ in fn.params}
        mem = z3.Array(f"m_mem_{fn.name}", z3.BitVecSort(BV), z3.BitVecSort(BV))
        for i, (p, _) in enumerate(fn.params):
            mem = z3.Store(mem, self.rsp0 + 8 * (n - i), self.mparams[p])
        regs = {r: z3.BitVec(f"m_{r}0_{fn.name}", BV) for r in REGS}
        regs["rsp"], regs["rbp"] = self.rsp0, self.rbp0
        sane = [z3.Extract(2, 0, self.rsp0) == 0, z3.UGT(self.rsp0, bv(2 ** 24)), z3.ULT(self.rsp0, bv(2 ** 62))]
        link = []
        self.src_params, int_params = {}, {}
        for p, t in fn.params:
            m = self.mparams[p]
            if t == BOOL:
                link.append(z3.Or(m == 0, m == 1))
                self.src_params[p] = int_params[p] = m != 0
            else:
                self.src_params[p] = m
                int_params[p] = to_int(m)
        self.base = sane + link
        # the source, run on 64-bit words with an overflow flag (see SX)
        sx = SX(self.prog, fn, self.K, params=self.src_params, contracts=False, bv=True)
        self.src = sx.run()
        # contracts, read as mathematics, only limit inputs for the secret check
        self.req, self.req2 = [], []
        if fn.secret and not fn.leak:
            self.req = SX(self.prog, fn, self.K, params=int_params, contracts=False).requires()
            self.twin = {p: z3.BitVec(f"m_{fn.name}_{p}_twin", BV) for p in fn.secret}
            tw = dict(int_params)
            for p in fn.secret:
                tw[p] = self.twin[p] != 0 if dict(fn.params)[p] == BOOL else to_int(self.twin[p])
            self.req2 = SX(self.prog, fn, self.K, params=tw, contracts=False).requires()
        st = MState(regs, z3.Bool(f"zf0_{fn.name}"), z3.Bool(f"sf0_{fn.name}"), z3.Bool(f"of0_{fn.name}"),
                    mem, z3.Empty(OUTBV), [])
        self.paths = 0
        self.explore(st)
        return self

    # ---- solver helpers
    def solver(self):
        s = z3.Solver()
        s.set("timeout", self.timeout)
        s.add(*self.base)
        return s

    def feasible(self, pc):
        s = self.solver()
        s.add(*pc)
        r = s.check()
        return r != z3.unsat

    # ---- operands
    def addr(self, st, m):
        base, off = m.group(1), m.group(2)
        return st.regs[base] + (int(off) if off else 0)

    def read(self, st, a):
        if a in st.regs:
            return st.regs[a]
        m = MEM_RE.fullmatch(a)
        if m:
            return z3.Select(st.mem, self.addr(st, m))
        if re.fullmatch(r"-?\d+", a):
            return bv(int(a))
        raise YorError(f"x86check: unsupported operand {a!r}")

    def write(self, st, a, v, ins):
        if a in st.regs:
            st.regs[a] = v
            return
        m = MEM_RE.fullmatch(a)
        if not m:
            raise YorError(f"x86check: unsupported destination {a!r}")
        self.store(st, self.addr(st, m), v, ins)

    def store(self, st, address, v, ins):
        d = z3.simplify(address - self.rsp0)
        if not (z3.is_bv_value(d) and d.as_signed_long() < 0):
            s = self.solver()
            s.add(*st.pc, z3.Not(z3.ULT(address, self.rsp0)))
            if s.check() != z3.unsat:
                self.problems.append(f"line {ins.line}: `{ins.text}` may write outside its own stack frame")
        st.mem = z3.Store(st.mem, address, v)

    def setflags(self, st, res):
        st.zf = res == 0
        st.sf = res < 0

    # ---- exploration
    def explore(self, st: MState):
        ins_list, labels = self.code["ins"], self.code["labels"]
        while True:
            if self.paths > self.max_paths:
                self.leaves["budget"] += 1
                return
            st.steps += 1
            if st.steps > 20000 or st.idx >= len(ins_list):
                self.leaves["budget"] += 1
                return
            ins = ins_list[st.idx]
            op, a = ins.op, ins.args
            st.idx += 1
            d = z3.simplify(st.regs["rsp"] - self.rsp0)
            if z3.is_bv_value(d):
                self.min_rsp = min(self.min_rsp, d.as_signed_long())
            if op == "push":
                st.regs["rsp"] = st.regs["rsp"] - 8
                self.store(st, st.regs["rsp"], self.read(st, a[0]), ins)
            elif op == "pop":
                st.regs[a[0]] = z3.Select(st.mem, st.regs["rsp"])
                st.regs["rsp"] = st.regs["rsp"] + 8
            elif op == "mov":
                self.write(st, a[0], self.read(st, a[1]), ins)
            elif op in ("add", "sub") and a[0] == "rsp":
                k = int(a[1])
                st.regs["rsp"] = st.regs["rsp"] + (k if op == "add" else -k)
            elif op == "add":
                x, y = st.regs[a[0]], self.read(st, a[1])
                r = x + y
                st.of = z3.And((x < 0) == (y < 0), (r < 0) != (x < 0))
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "sub":
                x, y = st.regs[a[0]], self.read(st, a[1])
                r = x - y
                st.of = z3.And((x < 0) != (y < 0), (r < 0) != (x < 0))
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "imul":
                x, y = st.regs[a[0]], self.read(st, a[1])
                r = x * y
                st.of = z3.Not(z3.BVMulNoOverflow(x, y, signed=True))
                st.zf, st.sf = z3.Bool(f"zf_u{id(ins)}_{st.steps}"), z3.Bool(f"sf_u{id(ins)}_{st.steps}")
                st.regs[a[0]] = r
            elif op == "neg":
                x = st.regs[a[0]]
                st.of = x == MIN
                r = -x
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "xor":
                r = st.regs[a[0]] ^ self.read(st, a[1])
                st.of = z3.BoolVal(False)
                self.setflags(st, r)
                st.regs[a[0]] = r
            elif op == "cmp":
                x, y = self.read(st, a[0]), self.read(st, a[1])
                r = x - y
                st.of = z3.And((x < 0) != (y < 0), (r < 0) != (x < 0))
                self.setflags(st, r)
            elif op == "test":
                r = self.read(st, a[0]) & self.read(st, a[1])
                st.of = z3.BoolVal(False)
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
                self.secret_operand(st, [x, y], ins)
                trap = z3.Or(y == 0, z3.And(x == MIN, y == -1), st.regs["rdx"] != (x >> 63))
                if self.fork_trap(st, trap):
                    return
                st.regs["rax"], st.regs["rdx"] = x / y, z3.SRem(x, y)
            elif op == "jmp":
                if a[0] == "yor_trap":
                    self.leaves["trap"] += 1
                    return
                st.idx = self.jump(st, labels[a[0]])
                if st.idx is None:
                    return
            elif op in ("jz", "je", "jnz", "jne", "jo", "js", "jns"):
                cond = {"jz": st.zf, "je": st.zf, "jnz": z3.Not(st.zf), "jne": z3.Not(st.zf),
                        "jo": st.of, "js": st.sf, "jns": z3.Not(st.sf)}[op]
                self.secret_branch(st, cond, ins)
                taken, fall = st.copy(), st
                taken.pc.append(cond)
                fall.pc.append(z3.Not(cond))
                if self.feasible(taken.pc):
                    if a[0] == "yor_trap":
                        self.leaves["trap"] += 1
                    else:
                        self.paths += 1
                        tgt = self.jump(taken, labels[a[0]])
                        if tgt is not None:
                            taken.idx = tgt
                            self.explore(taken)
                if not self.feasible(fall.pc):
                    self.leaves["infeasible"] += 1
                    return
            elif op == "call":
                if self.call(st, a[0], ins):
                    return
            elif op == "ret":
                self.finish(st, ins)
                return
            else:
                raise YorError(f"x86check: unsupported instruction `{ins.text}` at line {ins.line}")

    def jump(self, st, target):
        if target < st.idx:                 # a back edge: count loop trips
            here = st.idx - 1
            for lab in list(st.visits):     # inner loops start counting afresh each outer trip
                if target < lab <= here:
                    del st.visits[lab]
            st.visits[target] = st.visits.get(target, 0) + 1
            if st.visits[target] > self.K + 1:
                self.leaves["oob"] += 1
                # more trips than the source's bound: the source must not have finished either
                s = self.solver()
                s.add(*st.pc, z3.Not(self.src.oob), z3.Not(self.src.err))
                if s.check() == z3.sat:
                    self.problems.append(f"loop at line {self.code['ins'][target].line}: the machine code keeps "
                                         f"looping on an input where the source has finished")
                return None
        return target

    def cc(self, st, c):
        lt = st.sf != st.of
        return {"e": st.zf, "ne": z3.Not(st.zf), "l": lt, "le": z3.Or(st.zf, lt),
                "g": z3.And(z3.Not(st.zf), z3.Not(lt)), "ge": z3.Not(lt)}[c]

    def fork_trap(self, st, trap):
        s = self.solver()
        s.add(*st.pc, trap)
        if s.check() != z3.unsat:
            self.leaves["trap"] += 1
        st.pc.append(z3.Not(trap))
        if not self.feasible(st.pc):
            self.leaves["infeasible"] += 1
            return True
        return False

    def clobber(self, st, tag):
        for r in ("rcx", "rdx", "rsi", "rdi", "r8", "r9", "r11"):
            st.regs[r] = z3.BitVec(f"m_{r}_after_{tag}_{st.steps}", BV)
        st.zf = z3.Bool(f"zf_after_{tag}_{st.steps}")
        st.sf = z3.Bool(f"sf_after_{tag}_{st.steps}")
        st.of = z3.Bool(f"of_after_{tag}_{st.steps}")

    def call(self, st, target, ins) -> bool:
        """Returns True if this path ended."""
        if target in ("yor_print_int", "yor_print_bool"):
            v = st.regs["rax"]
            item = v if target == "yor_print_int" else z3.If(v != 0, bv(1), bv(0))
            st.out = z3.Concat(st.out, z3.Unit(item))
            st.regs["rax"] = z3.BitVec(f"m_rax_after_print_{st.steps}", BV)
            self.clobber(st, "print")
            return False
        name = target[4:]
        callee = self.prog.fns[name]
        n = len(callee.params)
        args = []
        for i, (p, t) in enumerate(callee.params):
            w = z3.Select(st.mem, st.regs["rsp"] + 8 * (n - 1 - i))
            args.append(w != 0 if t == BOOL else w)
        dom = [z3.BoolSort() if t == BOOL else z3.BitVecSort(BV) for _, t in callee.params]

        def uf(suffix, srt):
            if args:
                return z3.Function(f"call_{name}_{suffix}", *dom, srt)(*args)
            return z3.Const(f"call_{name}_{suffix}", srt)

        if callee.io:
            st.out = z3.Concat(st.out, uf("out", OUTBV))
        self.clobber(st, f"call_{name}")
        if callee.ret == VOID:
            st.regs["rax"] = z3.BitVec(f"m_rax_after_{name}_{st.steps}", BV)
            return False
        if callee.ret == BOOL:
            st.regs["rax"] = z3.If(uf("ret", z3.BoolSort()), bv(1), bv(0))
            return False
        st.regs["rax"] = uf("ret", z3.BitVecSort(BV))
        return False

    def finish(self, st, ins):
        self.leaves["ret"] += 1
        s = self.solver()
        s.add(*st.pc)
        s.add(z3.Not(z3.And(st.regs["rsp"] == self.rsp0, st.regs["rbp"] == self.rbp0)))
        if s.check() != z3.unsat:
            self.problems.append(f"line {ins.line}: rsp or rbp may not be restored at return")
        src = self.src
        rax = st.regs["rax"]
        same = [st.out == src.out, src.returned]
        if self.fn.ret == BOOL:
            same.append(z3.Or(rax == 0, rax == 1))
            same.append((rax != 0) == src.ret)
        elif self.fn.ret != VOID:
            same.append(rax == src.ret)
        s = self.solver()
        s.add(*st.pc)
        s.add(z3.Not(src.oob))
        s.add(z3.Or(src.err, src.ovf, z3.Not(z3.And(*same))))
        r = s.check()
        if r == z3.sat:
            m = s.model()
            inputs = {p: m.eval(self.mparams[p], model_completion=True).as_signed_long() for p, _ in self.fn.params}
            self.problems.append(f"return at line {ins.line}: machine and source disagree on input {inputs}")
        elif r == z3.unknown:
            self.undecided += 1

    # ---- constant time
    def twin_of(self, f):
        return z3.substitute(f, *[(self.mparams[p], self.twin[p]) for p in self.fn.secret])

    def depends_on_secret(self, st, f):
        s = self.solver()
        s.add(*st.pc, *[self.twin_of(c) for c in st.pc])
        s.add(*self.req, *self.req2)
        s.add(*[self.twin_of(c) for c in self.base])
        s.add(f != self.twin_of(f))
        return s.check() != z3.unsat

    def secret_branch(self, st, cond, ins):
        if self.fn.secret and self.depends_on_secret(st, cond):
            self.secret_branches.append(f"line {ins.line}: `{ins.text}` branches on a secret")

    def secret_operand(self, st, vals, ins):
        if self.fn.secret and any(self.depends_on_secret(st, v) for v in vals):
            self.secret_branches.append(f"line {ins.line}: `{ins.text}` divides a secret value")


def validate(prog: Program, asm: str, names, K: int = 4, timeout_ms: int = 20000):
    code = split_functions(asm, set(names))
    report = {}
    for n in names:
        fc = FnCheck(prog, prog.fns[n], code[n], K, timeout_ms).run()
        ok = not fc.problems and not fc.undecided and not fc.secret_branches and not fc.leaves["budget"]
        report[n] = {
            "verdict": "VALIDATED" if ok else ("UNDECIDED" if not fc.problems and not fc.secret_branches else "MISMATCH"),
            "paths": dict(fc.leaves),
            "undecided": fc.undecided,
            "problems": fc.problems,
            "secret_branches": fc.secret_branches,
            "secret_checked": bool(prog.fns[n].secret),
            "frame_bytes": 8 - fc.min_rsp,     # its return address plus everything it pushes below it
        }
    return report
