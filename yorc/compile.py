"""yor to x86-64 Linux assembly (Intel syntax).

The code generator is deliberately plain: every expression leaves its value
in rax, temporaries go on the stack, locals live at fixed rbp offsets, and
every arithmetic operation that can overflow 64 bits is followed by
`jo yor_trap`. Division is made Euclidean to match yor's semantics.

Arrays are pointers to heap blocks `[len, e0, e1, ...]` of 64-bit words,
taken from a bump allocator over a fixed arena (running out traps; memory
is never reclaimed). Value semantics come from ownership: parameters are
read-only in yor, so a callee only borrows its array arguments; every
array local owns its block, so `let b = a`, `b = a` and returning a
parameter copy the block (with `rep movsq`). Indexing is bounds-checked
and traps when out of range. Fills use `rep stosq`.

The loop head of the k-th `while` (in source order) of function f is the
label `.Lloop_f_k`; the validator uses it to match machine loops with
source loops. None of this is trusted: x86check.py re-reads the emitted
text and checks each function against the source with Z3. Contracts,
asserts and invariants are not compiled; proved functions don't need them,
and unproved ones carry no machine-code claim. The exception is a function
whose effects include panic: its asserts are runtime checks, compiled to
stop (exit 70) when they fail, and `panic("...")` stops with exit 72."""
from __future__ import annotations

import itertools

from .lang import (Program, Fn, IntLit, BoolLit, Var, Unary, Binary, Call, Let, Assign, AssignIndex, If, While,
                   Return, Assert, Print, ExprStmt, Panic, Index, Len, Quant, ArrLit, ArrRepeat, Steps, Result,
                   INT, I64, BOOL,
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
yor_oom:
    mov rdi, 71
    mov rax, 60
    syscall
yor_panic:
    mov rdi, 72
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

HEAP_BYTES = 256 * 1024 * 1024

DATA = f"""
.section .rodata
yor_true: .ascii "true\\n"
yor_false: .ascii "false\\n"
.p2align 3
yor_heap_limit: .quad yor_heap + {HEAP_BYTES}
.data
.p2align 3
yor_hp: .quad yor_heap
.bss
.p2align 4
yor_heap: .zero {HEAP_BYTES}
"""


class Unsupported(YorError):
    pass


def code_exprs(s, fn=None):
    """The expressions of a statement that run (not invariants or measures).
    An assert runs only in a function whose effects include panic: there it
    is a runtime check that may stop the program; elsewhere it is proved."""
    if isinstance(s, Assert):
        return [s.cond] if (fn is not None and fn.panic) else []
    if isinstance(s, While):
        return [s.cond]
    return list(stmt_exprs(s))


def compilable(prog: Program, fn: Fn):
    """Reason the function can't be compiled, or None."""
    from .lang import is_core, Field, StructLit, AssignPath, Let, Cond
    types = [t for _, t in fn.params] + [fn.ret]
    types += [s.ty or s.value.ty for s in walk_stmts(fn.body) if isinstance(s, Let)]
    for s in walk_stmts(fn.body):
        if isinstance(s, AssignPath):
            return "writes through a field or a nested index; `yor build` compiles int, i64, bool and [int] only"
        for root in stmt_exprs(s):
            for e in walk_expr(root):
                if isinstance(e, Cond):
                    return "uses an if-expression (if c then a else b); `yor build` compiles if statements, not if-expressions, for now"
                if isinstance(e, (Field, StructLit)) or (e.ty is not None and not is_core(e.ty)):
                    types.append(e.ty if e.ty is not None else fn.ret)
                    if isinstance(e, (Field, StructLit)):
                        return "uses records; `yor build` compiles int, i64, bool and [int] only"
    for t in types:
        if t is not None and not is_core(t):
            return f"uses the type {t}; `yor build` compiles int, i64, bool and [int] only"
    for s in walk_stmts(fn.body):
        if isinstance(s, Print) and s.text:
            return "prints text; `yor build` prints numbers and booleans only, for now"
        if isinstance(s, Print) and s.join:
            return "prints several values on one line; `yor build` prints one number per line, for now"
        if isinstance(s, Print) and s.value.ty == ARR:
            return "prints an array; print its elements instead"
        for root in code_exprs(s, fn):
            for e in walk_expr(root):
                if isinstance(e, Quant):
                    return "uses quantifiers in code" if not isinstance(s, Assert) else \
                        "checks an assert with a quantifier at run time (its effects include panic)"
                if isinstance(e, (Steps, Result)):
                    return "checks an assert that mentions steps or result at run time (its effects include panic)"
                if isinstance(e, Call):
                    callee = prog.fns[e.name]
                    if callee.status == "pure":
                        if callee.rec_group:
                            return f"calls recursive pure '{e.name}' at run time; `yor build` compiles pure " \
                                   f"functions only when they don't recurse"
                        if callee.requires:
                            return f"calls pure '{e.name}', which has a requires, at run time"
                        for x in walk_expr(callee.pure_body):
                            if isinstance(x, (Quant, ArrLit, ArrRepeat, Cond, Field, StructLit)):
                                return f"uses pure '{e.name}', which builds arrays or uses quantifiers"
                            if isinstance(x, Call) and prog.fns[x.name].status == "pure":
                                return f"uses pure '{e.name}', which calls another pure function"
    return None


def loop_label(fn_name: str, k: int) -> str:
    return f".Lloop_{fn_name}_{k}"


def loops_in_order(stmts):
    """The function's while loops in source (preorder) order."""
    return [s for s in walk_stmts(stmts) if isinstance(s, While)]


def call_sites(prog: Program, fn: Fn):
    """The function's calls to non-pure functions, in source order. The
    compiler marks each machine `call` with its index here (`# yor-call k`)
    so the validator can pair it with the source call."""
    out = []
    for s in walk_stmts(fn.body):
        for root in code_exprs(s):
            for e in walk_expr(root):
                if isinstance(e, Call) and prog.fns[e.name].status != "pure":
                    out.append(e)
    return out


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
        self.loop_names = {id(w): loop_label(fn.name, k) for k, w in enumerate(loops_in_order(fn.body))}
        self.params = {p for p, _ in fn.params}
        self.call_index = {id(c): k for k, c in enumerate(call_sites(self.prog, fn))}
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
            if s.value.ty == ARR and isinstance(s.value, Var):
                self.copy_array()           # the new name owns its own block
            self.emit(f"mov {self.mem(s.name)}, rax")
        elif isinstance(s, AssignIndex):
            self.expr(s.idx)
            self.emit("push rax")
            self.expr(s.value)
            self.emit("mov rdx, rax")
            self.emit("pop rcx")
            self.emit(f"mov rax, {self.mem(s.name)}")
            self.emit("mov r8, qword ptr [rax]")
            self.emit("cmp rcx, r8")
            self.emit("jae yor_trap")       # unsigned: a negative index is huge
            self.emit("mov qword ptr [rax+rcx*8+8], rdx")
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
            top, end = self.loop_names[id(s)], self.fresh("endloop")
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
                if s.value.ty == ARR and isinstance(s.value, Var) and s.value.name in self.params:
                    self.copy_array()       # never hand the caller back its own block
            self.emit(f"jmp {self.ret_label}")
        elif isinstance(s, Print):
            self.expr(s.value)
            self.emit("call yor_print_bool" if s.value.ty == BOOL else "call yor_print_int")
        elif isinstance(s, ExprStmt):
            self.expr(s.expr)
        elif isinstance(s, Assert):
            if self.fn.panic:               # a runtime check here: stop when it fails
                self.expr(s.cond)
                self.emit("test rax, rax")
                self.emit("jz yor_trap")
            # elsewhere `yor check` proved it, and it compiles to nothing
        elif isinstance(s, Panic):
            self.emit("jmp yor_panic")      # stop the program with exit code 72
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
            self.out.append(f"    # yor-call {self.call_index[id(e)]}")
            self.emit(f"call yor_{e.name}")
            if e.args:
                self.emit(f"add rsp, {8 * len(e.args)}")
        elif isinstance(e, _Closed):
            self.expr(e.expr, e.env)
        elif isinstance(e, Index):
            self.expr(e.arr, env)
            self.emit("push rax")
            self.expr(e.idx, env)
            self.emit("mov rcx, rax")
            self.emit("pop rax")
            self.emit("mov rdx, qword ptr [rax]")
            self.emit("cmp rcx, rdx")
            self.emit("jae yor_trap")
            self.emit("mov rax, qword ptr [rax+rcx*8+8]")
        elif isinstance(e, Len):
            self.expr(e.arr, env)
            self.emit("mov rax, qword ptr [rax]")
        elif isinstance(e, ArrLit):
            for x in e.elems:
                self.expr(x, env)
                self.emit("push rax")
            self.emit(f"mov rax, {len(e.elems)}")
            self.alloc()
            for i in reversed(range(len(e.elems))):
                self.emit("pop rcx")
                self.emit(f"mov qword ptr [rax+{8 + 8 * i}], rcx")
        elif isinstance(e, ArrRepeat):
            self.expr(e.count, env)         # the interpreter reads the length first
            self.emit("push rax")
            self.expr(e.value, env)
            self.emit("push rax")
            self.emit("mov rax, qword ptr [rsp+8]")
            self.alloc()
            self.emit("mov rdi, rax")
            self.emit("add rdi, 8")
            self.emit("mov rcx, qword ptr [rdi-8]")
            self.emit("mov rsi, rax")
            self.emit("pop rax")
            self.emit("add rsp, 8")
            self.emit("rep stosq")
            self.emit("mov rax, rsi")
        else:
            what = {"CollOp": "push/add/remove", "SetLit": "a set", "MapLit": "a map"}.get(type(e).__name__,
                                                                                         type(e).__name__)
            raise Unsupported(f"can't compile {what}", e.line)

    # ---- arrays
    def alloc(self):
        """rax = n (any word): trap if n < 0 (the source fails too), stop
        with exit 71 if the arena has no room for 8 + 8n bytes, else rax = a
        new block whose length word is n. Clobbers rcx and rdx."""
        self.emit("test rax, rax")
        self.emit("js yor_trap")
        self.emit("mov rcx, rax")
        self.emit("add rax, 1")
        self.emit("jo yor_oom")
        for _ in range(3):                  # 8 (n + 1) bytes
            self.emit("add rax, rax")
            self.emit("jo yor_oom")
        self.emit("mov rdx, qword ptr [rip+yor_hp]")
        self.emit("add rax, rdx")
        self.emit("jo yor_oom")
        self.emit("cmp rax, qword ptr [rip+yor_heap_limit]")
        self.emit("ja yor_oom")
        self.emit("mov qword ptr [rip+yor_hp], rax")
        self.emit("mov qword ptr [rdx], rcx")
        self.emit("mov rax, rdx")

    def copy_array(self):
        """rax = a block: rax = a fresh copy of it."""
        self.emit("mov rsi, rax")
        self.emit("mov rax, qword ptr [rsi]")
        self.alloc()
        self.emit("push rax")
        self.emit("mov rdi, rax")
        self.emit("add rdi, 8")
        self.emit("mov rcx, qword ptr [rax]")
        self.emit("add rsi, 8")
        self.emit("rep movsq")
        self.emit("pop rax")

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
