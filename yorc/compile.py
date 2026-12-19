"""yor to x86-64 Linux assembly (Intel syntax), for scalar programs.

The code generator is deliberately plain: every expression leaves its value
in rax, temporaries go on the stack, locals live at fixed rbp offsets, and
every arithmetic operation that can overflow 64 bits is followed by
`jo yor_trap`. Division is made Euclidean to match yor's semantics. It is
not trusted: x86check.py re-reads the emitted text and checks each function
against the source with Z3. Contracts, asserts and invariants are not
compiled; proved functions don't need them, and unproved ones carry no
machine-code claim."""
from __future__ import annotations

import itertools

from .lang import (Program, Fn, IntLit, BoolLit, Var, Unary, Binary, Call, Let, Assign, If, While,
                   Return, Assert, Print, ExprStmt, Index, Len, Quant, ArrLit, ArrRepeat, INT, I64, BOOL,
                   ARR, VOID, YorError, walk_stmts, stmt_exprs, walk_expr)

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1
SETCC = {"==": "sete", "!=": "setne", "<": "setl", "<=": "setle", ">": "setg", ">=": "setge"}

RUNTIME = """
_start:
    call yor_main
    mov rdi, 0
    mov rax, 60
    syscall
yor_trap:
    mov rdi, 70
    mov rax, 60
    syscall
yor_print_int:
    push rbp
    mov rbp, rsp
    sub rsp, 32
    mov rcx, rax
    lea rsi, [rbp-1]
    mov byte ptr [rsi], 10
    mov r8, 0
    test rcx, rcx
    jns yor_pi_pos
    mov r8, 1
    neg rcx
yor_pi_pos:
    mov rax, rcx
    mov r9, 10
yor_pi_loop:
    xor edx, edx
    div r9
    add dl, 48
    dec rsi
    mov byte ptr [rsi], dl
    test rax, rax
    jnz yor_pi_loop
    test r8, r8
    jz yor_pi_write
    dec rsi
    mov byte ptr [rsi], 45
yor_pi_write:
    mov rdx, rbp
    sub rdx, rsi
    mov rax, 1
    mov rdi, 1
    syscall
    mov rsp, rbp
    pop rbp
    ret
yor_print_bool:
    test rax, rax
    jz yor_pb_false
    lea rsi, [rip+yor_true]
    mov rdx, 5
    jmp yor_pb_write
yor_pb_false:
    lea rsi, [rip+yor_false]
    mov rdx, 6
yor_pb_write:
    mov rax, 1
    mov rdi, 1
    syscall
    ret
"""

DATA = """
.section .rodata
yor_true: .ascii "true\\n"
yor_false: .ascii "false\\n"
"""


class Unsupported(YorError):
    pass


def compilable(prog: Program, fn: Fn):
    """Reason the function can't be compiled, or None."""
    for _, t in fn.params:
        if t == ARR:
            return "takes an array; the compiler handles int, i64 and bool only"
    if fn.ret == ARR:
        return "returns an array; the compiler handles int, i64 and bool only"
    for s in walk_stmts(fn.body):
        for root in stmt_exprs(s):
            if isinstance(s, Assert):
                continue
            for e in walk_expr(root):
                if isinstance(e, (Index, Len, ArrLit, ArrRepeat, Quant)):
                    return "uses arrays or quantifiers in code"
                if isinstance(e, Call):
                    callee = prog.fns[e.name]
                    if callee.status == "pure":
                        for x in walk_expr(callee.pure_body):
                            if isinstance(x, (Index, Len, ArrLit, ArrRepeat, Quant)):
                                return f"uses pure '{e.name}', which needs arrays or quantifiers"
    return None


class Gen:
    def __init__(self, prog: Program):
        self.prog = prog
        self.out = []
        self.labels = itertools.count()

    def emit(self, s):
        self.out.append("    " + s)

    def label(self, name):
        self.out.append(f"{name}:")

    def fresh(self, base):
        return f".L{base}_{next(self.labels)}"

    def program(self, names):
        self.out = [".intel_syntax noprefix", ".text", ".globl _start"]
        self.out += RUNTIME.strip("\n").split("\n")
        for n in names:
            self.function(self.prog.fns[n])
        self.out += DATA.strip("\n").split("\n")
        return "\n".join(self.out) + "\n"

    # ---- functions
    def function(self, fn: Fn):
        self.fn = fn
        n = len(fn.params)
        self.slots = {p: 16 + 8 * (n - 1 - i) for i, (p, _) in enumerate(fn.params)}
        locals_ = []
        for s in walk_stmts(fn.body):
            if isinstance(s, Let) and s.name not in locals_:
                locals_.append(s.name)
        for j, name in enumerate(locals_):
            self.slots[name] = -8 * (j + 1)
        self.ret_label = f".Lret_{fn.name}"
        self.label(f"yor_{fn.name}")
        self.emit("push rbp")
        self.emit("mov rbp, rsp")
        if locals_:
            self.emit(f"sub rsp, {8 * len(locals_)}")
        for s in fn.body:
            self.stmt(s)
        if fn.ret != VOID:
            self.emit("jmp yor_trap")       # unreachable in verified code: no return on this path
        self.label(self.ret_label)
        self.emit("mov rsp, rbp")
        self.emit("pop rbp")
        self.emit("ret")

    def mem(self, name):
        off = self.slots[name]
        return f"qword ptr [rbp{off:+d}]"

    # ---- statements
    def stmt(self, s):
        if isinstance(s, (Let, Assign)):
            self.expr(s.value)
            self.emit(f"mov {self.mem(s.name)}, rax")
        elif isinstance(s, If):
            els, end = self.fresh("else"), self.fresh("endif")
            self.expr(s.cond)
            self.emit("test rax, rax")
            self.emit(f"jz {els}")
            for x in s.then:
                self.stmt(x)
            self.emit(f"jmp {end}")
            self.label(els)
            for x in s.els:
                self.stmt(x)
            self.label(end)
        elif isinstance(s, While):
            top, end = self.fresh("loop"), self.fresh("endloop")
            self.label(top)
            self.expr(s.cond)
            self.emit("test rax, rax")
            self.emit(f"jz {end}")
            for x in s.body:
                self.stmt(x)
            self.emit(f"jmp {top}")
            self.label(end)
        elif isinstance(s, Return):
            if s.value is not None:
                self.expr(s.value)
            self.emit(f"jmp {self.ret_label}")
        elif isinstance(s, Print):
            self.expr(s.value)
            self.emit("call yor_print_bool" if s.value.ty == BOOL else "call yor_print_int")
        elif isinstance(s, ExprStmt):
            self.expr(s.expr)
        elif isinstance(s, Assert):
            pass
        else:
            raise Unsupported(f"can't compile {type(s).__name__}", s.line)

    # ---- expressions: value in rax
    def expr(self, e, env=None):
        if isinstance(e, IntLit):
            if not I64_MIN <= e.value <= I64_MAX:
                raise Unsupported(f"literal {e.value} doesn't fit in 64 bits", e.line)
            self.emit(f"mov rax, {e.value}")
        elif isinstance(e, BoolLit):
            self.emit(f"mov rax, {1 if e.value else 0}")
        elif isinstance(e, Var):
            if env is not None and e.name in env:
                self.expr(env[e.name])
            else:
                self.emit(f"mov rax, {self.mem(e.name)}")
        elif isinstance(e, Unary):
            if e.op == "-" and isinstance(e.arg, IntLit):
                self.expr(IntLit(-e.arg.value, line=e.line), env)
                return
            self.expr(e.arg, env)
            if e.op == "!":
                self.emit("xor rax, 1")
            else:
                self.emit("neg rax")
                self.emit("jo yor_trap")
        elif isinstance(e, Binary):
            self.binary(e, env)
        elif isinstance(e, Call):
            callee = self.prog.fns[e.name]
            if callee.status == "pure":
                sub = {p: a for (p, _), a in zip(callee.params, e.args)}
                if env:
                    sub = {p: _Closed(a, env) for p, a in sub.items()}
                self.expr(callee.pure_body, {k: v for k, v in sub.items()})
                return
            for a in e.args:
                self.expr(a, env)
                self.emit("push rax")
            self.emit(f"call yor_{e.name}")
            if e.args:
                self.emit(f"add rsp, {8 * len(e.args)}")
        elif isinstance(e, _Closed):
            self.expr(e.expr, e.env)
        else:
            raise Unsupported(f"can't compile {type(e).__name__}", e.line)

    def binary(self, e, env):
        op = e.op
        if op in ("&&", "||"):
            short, end = self.fresh("sc"), self.fresh("scend")
            self.expr(e.left, env)
            self.emit("test rax, rax")
            self.emit(f"{'jz' if op == '&&' else 'jnz'} {short}")
            self.expr(e.right, env)
            self.emit(f"jmp {end}")
            self.label(short)
            self.emit(f"mov rax, {0 if op == '&&' else 1}")
            self.label(end)
            return
        self.expr(e.left, env)
        self.emit("push rax")
        self.expr(e.right, env)
        self.emit("mov rcx, rax")
        self.emit("pop rax")
        if op in SETCC:
            self.emit("cmp rax, rcx")
            self.emit(f"{SETCC[op]} al")
            self.emit("movzx rax, al")
        elif op == "+":
            self.emit("add rax, rcx")
            self.emit("jo yor_trap")
        elif op == "-":
            self.emit("sub rax, rcx")
            self.emit("jo yor_trap")
        elif op == "*":
            self.emit("imul rax, rcx")
            self.emit("jo yor_trap")
        elif op in ("/", "%"):
            ok, done, neg = self.fresh("divok"), self.fresh("divdone"), self.fresh("divneg")
            self.emit("test rcx, rcx")
            self.emit("jz yor_trap")
            self.emit("cmp rcx, -1")
            self.emit(f"jne {ok}")
            self.emit(f"mov rdx, {I64_MIN}")
            self.emit("cmp rax, rdx")
            self.emit("je yor_trap")
            self.label(ok)
            self.emit("cqo")
            self.emit("idiv rcx")
            self.emit("test rdx, rdx")
            self.emit(f"jns {done}")
            self.emit("test rcx, rcx")
            self.emit(f"js {neg}")
            self.emit("sub rax, 1")
            self.emit("add rdx, rcx")
            self.emit(f"jmp {done}")
            self.label(neg)
            self.emit("add rax, 1")
            self.emit("sub rdx, rcx")
            self.label(done)
            if op == "%":
                self.emit("mov rax, rdx")
        else:
            raise Unsupported(f"can't compile operator {op}", e.line)


class _Closed:
    """An argument expression of an inlined pure call, with its own scope."""

    def __init__(self, expr, env):
        self.expr, self.env = expr, env
        self.line = getattr(expr, "line", 0)
        self.ty = getattr(expr, "ty", None)


def reachable(prog: Program, root: str):
    from .lang import code_calls_of
    seen, stack = [], [root]
    while stack:
        n = stack.pop()
        if n in seen or prog.fns[n].status == "pure":
            continue
        seen.append(n)
        stack.extend(sorted(code_calls_of(prog.fns[n])))
    return seen


def compile_program(prog: Program, root: str = "main"):
    """Assembly text for `root` and everything it calls. The entry calls
    yor_main, so a program without main gets a harness from the caller."""
    names = reachable(prog, root)
    for n in names:
        r = compilable(prog, prog.fns[n])
        if r:
            raise Unsupported(f"can't compile '{n}': it {r}")
    return Gen(prog).program(names), names
