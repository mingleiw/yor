"""yor front end: lexer, parser, AST, type and claim checking."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


class YorError(Exception):
    def __init__(self, msg: str, line: int = 0):
        super().__init__(f"line {line}: {msg}" if line else msg)
        self.line = line
        self.msg = msg


# ---------------------------------------------------------------- lexer

KEYWORDS = {
    "fn", "pure", "proved", "tested", "trusted", "requires", "ensures",
    "decreases", "invariant", "let", "if", "else", "while", "return",
    "assert", "print", "true", "false", "forall", "exists", "in", "len",
    "io", "int", "i64", "bool", "result", "bound", "steps", "depth", "secret",
    "effects", "panic",
}

TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r]+)
  | (?P<nl>\n)
  | (?P<comment>//[^\n]*)
  | (?P<int>\d+)
  | (?P<string>"[^"\n]*")
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>==>|==|!=|<=|>=|&&|\|\||->|\.\.|[(){}\[\],;:=<>+\-*/%!])
""", re.VERBOSE)


@dataclass
class Tok:
    kind: str   # int, string, name, kw, op, eof
    text: str
    line: int
    pos: int


def lex(src: str) -> list[Tok]:
    toks, line, i = [], 1, 0
    while i < len(src):
        m = TOKEN_RE.match(src, i)
        if not m:
            raise YorError(f"unexpected character {src[i]!r}", line)
        kind = m.lastgroup
        text = m.group()
        if kind == "nl":
            line += 1
        elif kind in ("ws", "comment"):
            pass
        elif kind == "name" and text in KEYWORDS:
            toks.append(Tok("kw", text, line, i))
        else:
            toks.append(Tok(kind, text, line, i))
        i = m.end()
    toks.append(Tok("eof", "", line, len(src)))
    return toks


# ---------------------------------------------------------------- AST

@dataclass
class Type:
    name: str  # int, i64, bool, arr, void

    def __str__(self):
        return {"arr": "[int]"}.get(self.name, self.name)


INT, I64, BOOL, ARR, VOID = Type("int"), Type("i64"), Type("bool"), Type("arr"), Type("void")


@dataclass(eq=False)
class Expr:
    line: int = field(default=0, kw_only=True)
    ty: Optional[Type] = field(default=None, kw_only=True, repr=False)


@dataclass(eq=False)
class IntLit(Expr):
    value: int


@dataclass(eq=False)
class BoolLit(Expr):
    value: bool


@dataclass(eq=False)
class Var(Expr):
    name: str


@dataclass(eq=False)
class Result(Expr):
    pass


@dataclass(eq=False)
class Steps(Expr):
    """Ghost counter: loop iterations plus calls so far in this function."""
    pass


@dataclass(eq=False)
class Unary(Expr):
    op: str  # '-' or '!'
    arg: Expr


@dataclass(eq=False)
class Binary(Expr):
    op: str
    left: Expr
    right: Expr


@dataclass(eq=False)
class Index(Expr):
    arr: Expr
    idx: Expr


@dataclass(eq=False)
class Len(Expr):
    arr: Expr


@dataclass(eq=False)
class Call(Expr):
    name: str
    args: list


@dataclass(eq=False)
class Quant(Expr):
    kind: str  # forall / exists
    var: str
    lo: Expr
    hi: Expr
    body: Expr


@dataclass(eq=False)
class ArrLit(Expr):
    elems: list


@dataclass(eq=False)
class ArrRepeat(Expr):
    value: Expr
    count: Expr


@dataclass(eq=False)
class Stmt:
    line: int = field(default=0, kw_only=True)


@dataclass(eq=False)
class Let(Stmt):
    name: str
    ty: Optional[Type]
    value: Expr


@dataclass(eq=False)
class Assign(Stmt):
    name: str
    value: Expr


@dataclass(eq=False)
class AssignIndex(Stmt):
    name: str
    idx: Expr
    value: Expr


@dataclass(eq=False)
class If(Stmt):
    cond: Expr
    then: list
    els: list


@dataclass(eq=False)
class While(Stmt):
    cond: Expr
    invariants: list
    decreases: Optional[Expr]
    body: list


@dataclass(eq=False)
class Return(Stmt):
    value: Optional[Expr]


@dataclass(eq=False)
class Assert(Stmt):
    cond: Expr


@dataclass(eq=False)
class Print(Stmt):
    value: Expr


@dataclass(eq=False)
class ExprStmt(Stmt):
    expr: Expr


@dataclass(eq=False)
class Panic(Stmt):
    """Stop the program on purpose. Allowed only where the effect row says
    `panic`; elsewhere the verifier must prove the statement unreachable."""
    message: str


@dataclass
class Clause:
    kind: str   # requires / ensures
    expr: Expr
    text: str   # source text, for reports
    line: int


@dataclass(eq=False)
class Fn:
    name: str
    params: list            # [(name, Type)]
    ret: Type
    status: str             # draft / tested / proved / trusted / pure
    trust_reason: str
    io: bool
    requires: list          # [Clause]
    ensures: list           # [Clause]
    decreases: Optional[Expr]
    body: Optional[list]    # statements; for pure fns: None
    pure_body: Optional[Expr]
    line: int
    source: str             # exact source text of the whole item
    iface: str = ""         # source text of the signature and contract (no body)
    secret: set = field(default_factory=set)      # names of secret parameters
    bound_steps: Optional[Expr] = None            # bound steps <= e
    bound_depth: Optional[Expr] = None            # bound depth <= e
    # effect row (see effects.py). io and the bounds live in the fields above;
    # these three are the rest. None until the defaults for the claim apply.
    panic: Optional[bool] = None    # may stop the program early
    diverge: Optional[bool] = None  # may run forever
    leak: Optional[bool] = None     # may reveal secret parameters through timing or memory access
    effects_declared: bool = False  # an explicit `effects { ... }` clause was written
    effects_line: int = 0


@dataclass
class Program:
    fns: dict               # name -> Fn, in source order
    source: str


LEVEL = {"draft": 0, "tested": 1, "proved": 2, "trusted": 2, "pure": 2}


# ---------------------------------------------------------------- parser

class Parser:
    def __init__(self, src: str):
        self.src = src
        self.toks = lex(src)
        self.i = 0

    # helpers
    def peek(self, k=0) -> Tok:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def at(self, text, k=0) -> bool:
        t = self.peek(k)
        return t.kind in ("kw", "op") and t.text == text

    def eat(self, text) -> Tok:
        t = self.peek()
        if not self.at(text):
            raise YorError(f"expected '{text}' but found '{t.text or 'end of file'}'", t.line)
        self.i += 1
        return t

    def name(self) -> Tok:
        t = self.peek()
        if t.kind != "name":
            raise YorError(f"expected a name but found '{t.text or 'end of file'}'", t.line)
        self.i += 1
        return t

    # items
    def program(self) -> Program:
        fns = {}
        while self.peek().kind != "eof":
            fn = self.item()
            if fn.name in fns:
                raise YorError(f"function '{fn.name}' is defined twice", fn.line)
            fns[fn.name] = fn
        return Program(fns, self.src)

    def item(self) -> Fn:
        start = self.peek()
        status, reason = "draft", ""
        if self.at("proved") or self.at("tested"):
            status = self.peek().text
            self.i += 1
        elif self.at("trusted"):
            self.i += 1
            t = self.peek()
            if t.kind != "string":
                raise YorError("'trusted' needs a reason in quotes, e.g. trusted \"checked by hand\" fn ...", t.line)
            reason = t.text[1:-1].strip()
            if not reason:
                raise YorError("a trusted function's reason can't be empty", t.line)
            self.i += 1
            status = "trusted"
        elif self.at("pure"):
            self.i += 1
            status = "pure"
        self.eat("fn")
        nm = self.name()
        self.eat("(")
        params, secret = [], set()
        while not self.at(")"):
            p = self.name()
            self.eat(":")
            if self.at("secret"):
                self.i += 1
                secret.add(p.text)
            params.append((p.text, self.type()))
            if not self.at(")"):
                self.eat(",")
        self.eat(")")
        ret = VOID
        if self.at("->"):
            self.i += 1
            ret = self.type()
        if status == "pure":
            self.eat("=")
            body = self.expr()
            end = self.eat(";")
            text = self.src[start.pos:end.pos + 1]
            return Fn(nm.text, params, ret, "pure", "", False, [], [], None, None, body,
                      nm.line, text, text)
        io = False
        if self.at("io"):
            self.i += 1
            io = True
        requires, ensures, dec = [], [], None
        bsteps = bdepth = None
        row = None
        while self.at("requires") or self.at("ensures") or self.at("decreases") or self.at("bound") \
                or self.at("effects"):
            kw = self.peek()
            self.i += 1
            if kw.text == "effects":
                if row is not None:
                    raise YorError("a function has one effects clause; put every effect in it", kw.line)
                row = self.effect_row(kw.line)
                for which, e in row["bounds"].items():
                    if (bsteps if which == "steps" else bdepth) is not None:
                        raise YorError(f"the {which} bound is given twice", kw.line)
                    if which == "steps":
                        bsteps = e
                    else:
                        bdepth = e
                continue
            if kw.text == "bound":
                which = self.peek()
                if not (self.at("steps") or self.at("depth")):
                    raise YorError("expected 'steps' or 'depth' after 'bound'", which.line)
                self.i += 1
                self.eat("<=")
                e = self.expr()
                if which.text == "steps":
                    bsteps = e
                else:
                    bdepth = e
                continue
            e0 = self.peek().pos
            e = self.expr()
            text = self.src[e0:self.peek().pos].strip()
            if kw.text == "decreases":
                dec = e
            else:
                (requires if kw.text == "requires" else ensures).append(Clause(kw.text, e, text, kw.line))
        body_start = self.peek().pos
        body, end_pos = self.block_with_end()
        fn = Fn(nm.text, params, ret, status, reason, io, requires, ensures, dec, body, None,
                nm.line, self.src[start.pos:end_pos], self.src[start.pos:body_start].strip(),
                secret, bsteps, bdepth)
        if row is not None:
            fn.effects_declared, fn.effects_line = True, row["line"]
            fn.io = fn.io or "io" in row["names"]
            fn.panic = "panic" in row["names"]
            fn.diverge = "diverge" in row["names"]
            fn.leak = "leak" in row["names"]
        return fn

    def effect_row(self, line):
        """effects { io, panic, diverge, leak, steps <= e, depth <= e }"""
        self.eat("{")
        names, bounds = set(), {}
        while not self.at("}"):
            t = self.peek()
            if self.at("steps") or self.at("depth"):
                self.i += 1
                self.eat("<=")
                bounds[t.text] = self.expr()
            elif self.at("io") or self.at("panic") or (t.kind == "name" and t.text in ("diverge", "leak")):
                self.i += 1
                if t.text in names:
                    raise YorError(f"effect '{t.text}' is listed twice", t.line)
                names.add(t.text)
            else:
                raise YorError(f"unknown effect '{t.text or 'end of file'}'; effects are io, panic, diverge, "
                               f"leak, steps <= e and depth <= e", t.line)
            if not self.at("}"):
                self.eat(",")
        self.eat("}")
        return {"names": names, "bounds": bounds, "line": line}

    def type(self) -> Type:
        t = self.peek()
        if self.at("int") or self.at("i64") or self.at("bool"):
            self.i += 1
            return {"int": INT, "i64": I64, "bool": BOOL}[t.text]
        if self.at("["):
            self.i += 1
            self.eat("int")
            self.eat("]")
            return ARR
        raise YorError(f"expected a type (int, i64, bool, [int]) but found '{t.text}'", t.line)

    # statements
    def block_with_end(self):
        self.eat("{")
        stmts = []
        while not self.at("}"):
            if self.peek().kind == "eof":
                raise YorError("unclosed '{'", self.peek().line)
            stmts.append(self.stmt())
        end = self.eat("}")
        return stmts, end.pos + 1

    def block(self):
        return self.block_with_end()[0]

    def stmt(self) -> Stmt:
        t = self.peek()
        ln = t.line
        if self.at("let"):
            self.i += 1
            nm = self.name().text
            ty = None
            if self.at(":"):
                self.i += 1
                ty = self.type()
            self.eat("=")
            v = self.expr()
            self.eat(";")
            return Let(nm, ty, v, line=ln)
        if self.at("if"):
            return self.if_stmt()
        if self.at("while"):
            self.i += 1
            cond = self.expr()
            invs, dec = [], None
            while self.at("invariant") or self.at("decreases"):
                kw = self.peek().text
                self.i += 1
                e = self.expr()
                if kw == "invariant":
                    invs.append(e)
                else:
                    dec = e
            body = self.block()
            return While(cond, invs, dec, body, line=ln)
        if self.at("return"):
            self.i += 1
            v = None if self.at(";") else self.expr()
            self.eat(";")
            return Return(v, line=ln)
        if self.at("assert"):
            self.i += 1
            c = self.expr()
            self.eat(";")
            return Assert(c, line=ln)
        if self.at("panic"):
            self.i += 1
            self.eat("(")
            m = self.peek()
            if m.kind != "string":
                raise YorError('panic takes a message in quotes, e.g. panic("negative input");', m.line)
            self.i += 1
            self.eat(")")
            self.eat(";")
            return Panic(m.text[1:-1], line=ln)
        if self.at("print"):
            self.i += 1
            self.eat("(")
            v = self.expr()
            self.eat(")")
            self.eat(";")
            return Print(v, line=ln)
        if t.kind == "name" and self.at("=", 1):
            self.i += 2
            v = self.expr()
            self.eat(";")
            return Assign(t.text, v, line=ln)
        if t.kind == "name" and self.at("[", 1):
            save = self.i
            self.i += 2
            idx = self.expr()
            self.eat("]")
            if self.at("="):
                self.i += 1
                v = self.expr()
                self.eat(";")
                return AssignIndex(t.text, idx, v, line=ln)
            self.i = save
        e = self.expr()
        self.eat(";")
        return ExprStmt(e, line=ln)

    def if_stmt(self) -> If:
        ln = self.eat("if").line
        cond = self.expr()
        then = self.block()
        els = []
        if self.at("else"):
            self.i += 1
            els = [self.if_stmt()] if self.at("if") else self.block()
        return If(cond, then, els, line=ln)

    # expressions, lowest precedence first
    def expr(self) -> Expr:
        if self.at("forall") or self.at("exists"):
            t = self.peek()
            self.i += 1
            v = self.name().text
            self.eat("in")
            lo = self.additive()
            self.eat("..")
            hi = self.additive()
            self.eat(":")
            body = self.expr()
            return Quant(t.text, v, lo, hi, body, line=t.line)
        left = self.or_expr()
        if self.at("==>"):
            t = self.peek()
            self.i += 1
            right = self.expr()
            return Binary("==>", left, right, line=t.line)
        return left

    def or_expr(self):
        e = self.and_expr()
        while self.at("||"):
            t = self.peek()
            self.i += 1
            e = Binary("||", e, self.and_expr(), line=t.line)
        return e

    def and_expr(self):
        e = self.not_expr()
        while self.at("&&"):
            t = self.peek()
            self.i += 1
            e = Binary("&&", e, self.not_expr(), line=t.line)
        return e

    def not_expr(self):
        if self.at("!"):
            t = self.peek()
            self.i += 1
            return Unary("!", self.not_expr(), line=t.line)
        return self.comparison()

    def comparison(self):
        e = self.additive()
        if any(self.at(op) for op in ("==", "!=", "<", "<=", ">", ">=")):
            t = self.peek()
            self.i += 1
            # `a == !b` reads as `a == (!b)`
            e = Binary(t.text, e, self.not_expr() if self.at("!") else self.additive(), line=t.line)
            if any(self.at(op) for op in ("==", "!=", "<", "<=", ">", ">=")):
                raise YorError("chained comparisons like a < b < c are ambiguous; write a < b && b < c", t.line)
        return e

    def additive(self):
        e = self.mult()
        while self.at("+") or self.at("-"):
            t = self.peek()
            self.i += 1
            e = Binary(t.text, e, self.mult(), line=t.line)
        return e

    def mult(self):
        e = self.unary()
        while self.at("*") or self.at("/") or self.at("%"):
            t = self.peek()
            self.i += 1
            e = Binary(t.text, e, self.unary(), line=t.line)
        return e

    def unary(self):
        if self.at("-"):
            t = self.peek()
            self.i += 1
            return Unary("-", self.unary(), line=t.line)
        return self.postfix()

    def postfix(self):
        e = self.primary()
        while self.at("["):
            t = self.peek()
            self.i += 1
            idx = self.expr()
            self.eat("]")
            e = Index(e, idx, line=t.line)
        return e

    def primary(self):
        t = self.peek()
        if t.kind == "int":
            self.i += 1
            return IntLit(int(t.text), line=t.line)
        if self.at("true") or self.at("false"):
            self.i += 1
            return BoolLit(t.text == "true", line=t.line)
        if self.at("result"):
            self.i += 1
            return Result(line=t.line)
        if self.at("steps"):
            self.i += 1
            return Steps(line=t.line)
        if self.at("len"):
            self.i += 1
            self.eat("(")
            a = self.expr()
            self.eat(")")
            return Len(a, line=t.line)
        if self.at("("):
            self.i += 1
            e = self.expr()
            self.eat(")")
            return e
        if self.at("["):
            self.i += 1
            if self.at("]"):
                self.i += 1
                return ArrLit([], line=t.line)
            first = self.expr()
            if self.at(";"):
                self.i += 1
                n = self.expr()
                self.eat("]")
                return ArrRepeat(first, n, line=t.line)
            elems = [first]
            while self.at(","):
                self.i += 1
                elems.append(self.expr())
            self.eat("]")
            return ArrLit(elems, line=t.line)
        if t.kind == "name":
            self.i += 1
            if self.at("("):
                self.i += 1
                args = []
                while not self.at(")"):
                    args.append(self.expr())
                    if not self.at(")"):
                        self.eat(",")
                self.eat(")")
                return Call(t.text, args, line=t.line)
            return Var(t.text, line=t.line)
        raise YorError(f"unexpected '{t.text or 'end of file'}'", t.line)


def parse(src: str) -> Program:
    prog = Parser(src).program()
    check_program(prog)
    return prog


# ---------------------------------------------------------------- checking

def walk_expr(e):
    yield e
    for v in vars(e).values():
        if isinstance(v, Expr):
            yield from walk_expr(v)
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, Expr):
                    yield from walk_expr(x)


def walk_stmts(stmts):
    for s in stmts:
        yield s
        if isinstance(s, If):
            yield from walk_stmts(s.then)
            yield from walk_stmts(s.els)
        elif isinstance(s, While):
            yield from walk_stmts(s.body)


def stmt_exprs(s):
    for v in vars(s).values():
        if isinstance(v, Expr):
            yield v
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, Expr):
                    yield x


def _const_int(e) -> bool:
    """An integer expression made only of literals (`5`, `-1`, `0 - 9223372036854775807 - 1`):
    it adapts to i64 like a single literal does."""
    if isinstance(e, IntLit):
        return True
    if isinstance(e, Unary):
        return e.op == "-" and _const_int(e.arg)
    if isinstance(e, Binary):
        return e.op in ("+", "-", "*") and _const_int(e.left) and _const_int(e.right)
    return False


def _retype_i64(e):
    e.ty = I64
    for sub in (getattr(e, "arg", None), getattr(e, "left", None), getattr(e, "right", None)):
        if sub is not None:
            _retype_i64(sub)


def calls_of(fn: Fn) -> set:
    out = set()
    exprs = []
    if fn.pure_body is not None:
        exprs.append(fn.pure_body)
    for c in fn.requires + fn.ensures:
        exprs.append(c.expr)
    if fn.body:
        for s in walk_stmts(fn.body):
            exprs.extend(stmt_exprs(s))
    for e in exprs:
        for x in walk_expr(e):
            if isinstance(x, Call):
                out.add(x.name)
    return out


def code_calls_of(fn: Fn) -> set:
    """Calls made by the body (not by its contract)."""
    out = set()
    if fn.body:
        for s in walk_stmts(fn.body):
            for e in stmt_exprs(s):
                for x in walk_expr(e):
                    if isinstance(x, Call):
                        out.add(x.name)
    return out


class Checker:
    """Types, effects, and claim rules. A claim (proved/tested) can never be
    stronger than the claims of the functions it calls."""

    def __init__(self, prog: Program):
        self.prog = prog

    def run(self):
        from .effects import apply_defaults, check_effects
        for fn in self.prog.fns.values():
            apply_defaults(fn)
        for fn in self.prog.fns.values():
            self.check_fn(fn)
        self.check_claims()
        self.check_recursion()
        check_effects(self.prog)
        for fn in self.prog.fns.values():
            if fn.status != "pure" and fn.body is not None:
                check_secrets(self.prog, fn)

    def check_fn(self, fn: Fn):
        env = {}
        for p, t in fn.params:
            if p in env:
                raise YorError(f"parameter '{p}' repeated", fn.line)
            env[p] = t
        if fn.status == "pure":
            t = self.expr(fn.pure_body, env, fn, spec=True)
            self.expect(t, fn.ret, fn.line, "the body of a pure function")
            return
        for c in fn.requires:
            self.expect(self.expr(c.expr, env, fn, spec=True), BOOL, c.line, "a requires clause")
        renv = dict(env)
        for c in fn.ensures:
            self.expect(self.expr(c.expr, renv, fn, spec=True, allow_result=True), BOOL, c.line, "an ensures clause")
        if fn.decreases is not None:
            self.expect_num(self.expr(fn.decreases, env, fn, spec=True), fn.line, "decreases")
        for b, what in ((fn.bound_steps, "bound steps"), (fn.bound_depth, "bound depth")):
            if b is not None:
                self.expect_num(self.expr(b, env, fn, spec=True), fn.line, what)
        self.block(fn.body, dict(env), fn)

    def expect(self, got, want, line, what):
        if not self.compat(got, want):
            raise YorError(f"{what} has type {got}, expected {want}", line)

    def expect_num(self, got, line, what):
        if got.name not in ("int", "i64"):
            raise YorError(f"{what} must be a number, found {got}", line)

    @staticmethod
    def compat(a: Type, b: Type) -> bool:
        return a.name == b.name

    def block(self, stmts, env, fn):
        for s in stmts:
            self.stmt(s, env, fn)

    def stmt(self, s, env, fn):
        if isinstance(s, Let):
            if s.name in env:
                raise YorError(f"'{s.name}' is already declared; yor has no shadowing", s.line)
            t = self.expr(s.value, env, fn)
            if s.ty is not None:
                t = self.unify_lit(s.value, t, s.ty, s.line, f"'{s.name}'")
            env[s.name] = t
        elif isinstance(s, Assign):
            if s.name not in env:
                raise YorError(f"assignment to undeclared '{s.name}'", s.line)
            if s.name in dict(fn.params):
                raise YorError(f"parameters are read-only; copy '{s.name}' into a let first", s.line)
            t = self.expr(s.value, env, fn)
            self.unify_lit(s.value, t, env[s.name], s.line, f"'{s.name}'")
        elif isinstance(s, AssignIndex):
            if env.get(s.name) != ARR and (s.name not in env or env[s.name].name != "arr"):
                raise YorError(f"'{s.name}' is not an array", s.line)
            if s.name in dict(fn.params):
                raise YorError(f"parameters are read-only; copy '{s.name}' into a let first", s.line)
            self.expect_num(self.expr(s.idx, env, fn), s.line, "an index")
            self.expect_num(self.expr(s.value, env, fn), s.line, "an array element")
        elif isinstance(s, If):
            self.expect(self.expr(s.cond, env, fn), BOOL, s.line, "an if condition")
            self.block(s.then, env, fn)
            self.block(s.els, env, fn)
        elif isinstance(s, While):
            self.expect(self.expr(s.cond, env, fn), BOOL, s.line, "a while condition")
            for inv in s.invariants:
                self.expect(self.expr(inv, env, fn, spec=True), BOOL, s.line, "an invariant")
            if s.decreases is not None:
                self.expect_num(self.expr(s.decreases, env, fn, spec=True), s.line, "decreases")
            elif fn.status == "proved" and not fn.diverge:
                raise YorError("a loop in a proved function needs 'decreases' so termination is proved "
                               "(or list 'diverge' in its effects if it may run forever)", s.line)
            self.block(s.body, env, fn)
        elif isinstance(s, Return):
            if s.value is None:
                if fn.ret != VOID:
                    raise YorError(f"'{fn.name}' must return a {fn.ret}", s.line)
            else:
                t = self.expr(s.value, env, fn)
                self.unify_lit(s.value, t, fn.ret, s.line, "the returned value")
        elif isinstance(s, Assert):
            self.expect(self.expr(s.cond, env, fn, spec=True), BOOL, s.line, "an assert")
        elif isinstance(s, Print):
            if not fn.io:
                raise YorError(f"'{fn.name}' prints but isn't marked io; add 'io' after its signature", s.line)
            self.expr(s.value, env, fn)
        elif isinstance(s, ExprStmt):
            if not isinstance(s.expr, Call):
                raise YorError("an expression statement must be a call", s.line)
            self.expr(s.expr, env, fn)
        elif isinstance(s, Panic):
            if not fn.panic and fn.status != "proved":
                raise YorError(f"'{fn.name}' calls panic but its effects don't include panic; "
                               f"add 'effects {{ panic }}'", s.line)

    def unify_lit(self, e, got, want, line, what):
        # integer literals adapt to i64
        if want == I64 and got == INT and _const_int(e):
            _retype_i64(e)
            return I64
        self.expect(got, want, line, what)
        return want

    def expr(self, e, env, fn, spec=False, allow_result=False) -> Type:
        t = self._expr(e, env, fn, spec, allow_result)
        e.ty = t
        return t

    def _expr(self, e, env, fn, spec, allow_result) -> Type:
        sub = lambda x, en=env: self.expr(x, en, fn, spec, allow_result)
        if isinstance(e, IntLit):
            return INT
        if isinstance(e, BoolLit):
            return BOOL
        if isinstance(e, Var):
            if e.name not in env:
                raise YorError(f"unknown name '{e.name}'", e.line)
            return env[e.name]
        if isinstance(e, Steps):
            if not spec:
                raise YorError("'steps' is a ghost counter for invariants, asserts and ensures, not code", e.line)
            return INT
        if isinstance(e, Result):
            if not allow_result:
                raise YorError("'result' can only appear in an ensures clause", e.line)
            if fn.ret == VOID:
                raise YorError(f"'{fn.name}' returns nothing, so 'result' means nothing", e.line)
            return fn.ret
        if isinstance(e, Unary):
            t = sub(e.arg)
            if e.op == "!":
                self.expect(t, BOOL, e.line, "the operand of !")
                return BOOL
            self.expect_num(t, e.line, "the operand of unary -")
            return t
        if isinstance(e, Binary):
            a, b = sub(e.left), sub(e.right)
            if e.op in ("&&", "||", "==>"):
                if e.op == "==>" and not spec:
                    raise YorError("'==>' is for contracts and invariants, not code", e.line)
                self.expect(a, BOOL, e.line, f"the left side of {e.op}")
                self.expect(b, BOOL, e.line, f"the right side of {e.op}")
                return BOOL
            if e.op in ("==", "!="):
                if a == BOOL or b == BOOL:
                    self.expect(a, b, e.line, f"the left side of {e.op}")
                    return BOOL
                if a == ARR or b == ARR:
                    raise YorError("compare arrays element by element with forall", e.line)
                self.num_pair(e, a, b, spec)
                return BOOL
            if e.op in ("<", "<=", ">", ">="):
                self.num_pair(e, a, b, spec)
                return BOOL
            return self.num_pair(e, a, b, spec)
        if isinstance(e, Index):
            ta = sub(e.arr)
            if ta != ARR:
                raise YorError("only arrays can be indexed", e.line)
            self.expect_num(sub(e.idx), e.line, "an index")
            return INT
        if isinstance(e, Len):
            if sub(e.arr) != ARR:
                raise YorError("len() takes an array", e.line)
            return INT
        if isinstance(e, Quant):
            if not spec:
                raise YorError(f"'{e.kind}' is for contracts, invariants and asserts, not code", e.line)
            self.expect_num(sub(e.lo), e.line, "a range bound")
            self.expect_num(sub(e.hi), e.line, "a range bound")
            if e.var in env:
                raise YorError(f"quantified name '{e.var}' shadows an existing name", e.line)
            inner = dict(env)
            inner[e.var] = INT
            self.expect(sub(e.body, inner), BOOL, e.line, f"the body of {e.kind}")
            return BOOL
        if isinstance(e, ArrLit):
            for x in e.elems:
                self.expect_num(sub(x), e.line, "an array element")
            return ARR
        if isinstance(e, ArrRepeat):
            self.expect_num(sub(e.value), e.line, "an array element")
            self.expect_num(sub(e.count), e.line, "an array length")
            return ARR
        if isinstance(e, Call):
            callee = self.prog.fns.get(e.name)
            if callee is None:
                raise YorError(f"unknown function '{e.name}'", e.line)
            if len(callee.params) != len(e.args):
                raise YorError(f"'{e.name}' takes {len(callee.params)} arguments, got {len(e.args)}", e.line)
            if spec and callee.status != "pure":
                raise YorError(f"contracts can only call pure functions, and '{e.name}' isn't pure", e.line)
            if callee.io and not fn.io:
                raise YorError(f"'{fn.name}' calls io function '{e.name}' but isn't marked io", e.line)
            for arg, (_, pt) in zip(e.args, callee.params):
                at = sub(arg)
                if spec and (at, pt) in ((INT, I64), (I64, INT)):
                    continue    # contracts are mathematics: an i64 value is an integer there, and vice versa
                self.unify_lit(arg, at, pt, e.line, f"an argument to '{e.name}'")
            if callee.ret == VOID and not isinstance(e, Call):
                raise YorError(f"'{e.name}' returns nothing", e.line)
            return callee.ret
        raise YorError(f"unsupported expression {type(e).__name__}", e.line)

    def num_pair(self, e, a, b, spec=False) -> Type:
        self.expect_num(a, e.line, f"the left side of {e.op}")
        self.expect_num(b, e.line, f"the right side of {e.op}")
        if a == b:
            return a
        # an int literal adapts to i64
        for lit, other in ((e.left, b), (e.right, a)):
            if other == I64 and _const_int(lit):
                _retype_i64(lit)
                return I64
        if spec:
            return INT          # contracts are mathematics: i64 values are just integers there
        raise YorError(f"mixing int and i64 in {e.op}; machine and mathematical integers don't mix implicitly", e.line)

    def check_claims(self):
        fns = self.prog.fns
        for fn in fns.values():
            if fn.status == "pure":
                for c in calls_of(fn):
                    if fns[c].status != "pure":
                        raise YorError(f"pure function '{fn.name}' calls non-pure '{c}'", fn.line)
                continue
            mine = LEVEL[fn.status]
            for c in code_calls_of(fn):
                callee = fns[c]
                if LEVEL[callee.status] < mine:
                    raise YorError(
                        f"{fn.status} fn '{fn.name}' calls {callee.status} fn '{c}'. A claim can't be "
                        f"stronger than what it rests on: upgrade '{c}' or downgrade '{fn.name}'.", fn.line)

    def check_recursion(self):
        fns = self.prog.fns
        graph = {n: code_calls_of(f) if f.status != "pure" else calls_of(f) for n, f in fns.items()}
        # pure functions must not recurse at all (they are inlined)
        for n, f in fns.items():
            if f.status == "pure" and self.reaches(graph, n, n):
                raise YorError(f"pure function '{n}' is recursive; pure functions are expanded inline", f.line)
        for n, f in fns.items():
            if f.status != "proved":
                continue
            if self.reaches(graph, n, n) and f.decreases is None and not f.diverge:
                raise YorError(f"recursive proved fn '{n}' needs 'decreases' so termination is proved "
                               f"(or list 'diverge' in its effects)", f.line)

    @staticmethod
    def reaches(graph, src, dst) -> bool:
        seen, stack = set(), [src]
        while stack:
            x = stack.pop()
            for y in graph.get(x, ()):
                if y == dst:
                    return True
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return False


def check_program(prog: Program):
    Checker(prog).run()


def modified_vars(stmts) -> set:
    out = set()
    for s in walk_stmts(stmts):
        if isinstance(s, (Assign, AssignIndex)):
            out.add(s.name)
        elif isinstance(s, Let):
            out.add(s.name)
    return out


def show(e) -> str:
    """Print an expression back as yor source."""
    if isinstance(e, IntLit):
        return str(e.value)
    if isinstance(e, BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Result):
        return "result"
    if isinstance(e, Unary):
        return f"{e.op}{show_atom(e.arg)}"
    if isinstance(e, Binary):
        return f"{show_atom(e.left)} {e.op} {show_atom(e.right)}"
    if isinstance(e, Index):
        return f"{show_atom(e.arr)}[{show(e.idx)}]"
    if isinstance(e, Len):
        return f"len({show(e.arr)})"
    if isinstance(e, Call):
        return f"{e.name}({', '.join(show(a) for a in e.args)})"
    if isinstance(e, Quant):
        return f"{e.kind} {e.var} in {show(e.lo)}..{show(e.hi)}: {show(e.body)}"
    if isinstance(e, ArrLit):
        return "[" + ", ".join(show(x) for x in e.elems) + "]"
    if isinstance(e, ArrRepeat):
        return f"[{show(e.value)}; {show(e.count)}]"
    return "?"


def show_atom(e) -> str:
    s = show(e)
    return f"({s})" if isinstance(e, (Binary, Quant)) else s


def same_scc(prog: Program, a: str, b: str) -> bool:
    graph = {n: code_calls_of(f) for n, f in prog.fns.items()}
    return Checker.reaches(graph, a, b) and Checker.reaches(graph, b, a)


# ---------------------------------------------------------------- constant time

def check_secrets(prog: Program, fn: Fn):
    """Information flow: a value derived from a `secret` parameter may not
    decide a branch or loop, pick an array index, feed a division, reach
    print, or flow into a non-secret parameter of a callee. This is the
    usual constant-time discipline; the compiler's output is checked again
    at the machine level."""
    if fn.leak:
        return          # the effect row allows leaking; callers must allow it too (effects.py)
    tainted = set(fn.secret)
    stmts = list(walk_stmts(fn.body))
    changed = True
    while changed:                       # flow-insensitive fixpoint
        changed = False
        for s in stmts:
            if isinstance(s, (Let, Assign)) and s.name not in tainted and _tainted(s.value, tainted, prog):
                tainted.add(s.name)
                changed = True
            if isinstance(s, AssignIndex) and s.name not in tainted and (
                    _tainted(s.value, tainted, prog) or _tainted(s.idx, tainted, prog)):
                tainted.add(s.name)
                changed = True
    if not tainted:
        return
    for s in stmts:
        if isinstance(s, (If, While)) and _tainted(s.cond, tainted, prog):
            raise YorError(f"'{fn.name}' branches on a secret value; that leaks it through timing", s.line)
        if isinstance(s, Print) and _tainted(s.value, tainted, prog):
            raise YorError(f"'{fn.name}' prints a secret value", s.line)
        for root in stmt_exprs(s):
            if isinstance(s, (Assert,)):
                continue
            for e in walk_expr(root):
                if isinstance(e, Index) and _tainted(e.idx, tainted, prog):
                    raise YorError(f"'{fn.name}' indexes an array with a secret value; that leaks it through memory access", e.line)
                if isinstance(e, Binary) and e.op in ("/", "%") and (
                        _tainted(e.left, tainted, prog) or _tainted(e.right, tainted, prog)):
                    raise YorError(f"'{fn.name}' divides a secret value; division time depends on its operands", e.line)
                if isinstance(e, Binary) and e.op in ("&&", "||") and _tainted(e.left, tainted, prog):
                    raise YorError(f"'{fn.name}' uses a secret on the left of {e.op}, which is a branch", e.line)
                if isinstance(e, Call) and prog.fns[e.name].status == "pure":
                    callee = prog.fns[e.name]
                    inner = {p for arg, (p, _) in zip(e.args, callee.params) if _tainted(arg, tainted, prog)}
                    for x in walk_expr(callee.pure_body) if inner else ():
                        if isinstance(x, Index) and _tainted(x.idx, inner, prog) or \
                                isinstance(x, Binary) and x.op in ("/", "%") and (
                                    _tainted(x.left, inner, prog) or _tainted(x.right, inner, prog)) or \
                                isinstance(x, Binary) and x.op in ("&&", "||") and _tainted(x.left, inner, prog):
                            raise YorError(f"'{fn.name}' passes a secret to pure '{e.name}', which branches, "
                                           f"divides or indexes on it", e.line)
                if isinstance(e, Call):
                    callee = prog.fns[e.name]
                    if callee.leak and any(_tainted(a, tainted, prog) for a in e.args):
                        raise YorError(f"'{fn.name}' passes a secret to '{e.name}', whose effects include leak; "
                                       f"add leak to the effects of '{fn.name}' to accept that", e.line)
                    for arg, (pname, _) in zip(e.args, callee.params):
                        if _tainted(arg, tainted, prog) and pname not in callee.secret and callee.status != "pure":
                            raise YorError(f"'{fn.name}' passes a secret to '{e.name}', whose parameter "
                                           f"'{pname}' isn't marked secret", e.line)
        if isinstance(s, AssignIndex) and _tainted(s.idx, tainted, prog):
            raise YorError(f"'{fn.name}' writes an array at a secret index", s.line)


def _tainted(e, tainted, prog) -> bool:
    for x in walk_expr(e):
        if isinstance(x, Var) and x.name in tainted:
            return True
    return False
