#!/usr/bin/env python3
"""yorcert: the independent checker for yor proof certificates.

This file is the part of yor you have to trust for a PROVED verdict. It is
written apart from the yorc toolchain and imports nothing from it, and nothing
outside the Python standard library. It reads the yor source itself, derives
every verification condition (VC) itself, as SMT-LIB text, and accepts a
function only if every VC is closed by one of:

  proof    the certificate holds a solver proof of the VC that an external
           proof checker (Carcara, for the Alethe format) accepts with no
           unchecked steps; no solver is trusted for that VC
  solvers  otherwise, Z3 and cvc5 must both answer unsat on the VC text
           (a proof that Carcara accepts with unchecked steps is recorded,
           but the VC still needs both solvers)

The certificate is matched to the VCs by the SHA-256 of each VC's text, so a
certificate made for other VCs, another version of a function, or another
source file proves nothing here.

Usage:  python3 -I yorcert.py check SOURCE.yor CERT.json [--json] [--require-proofs]
        (CERT.json may be the ledger that `yor check` writes; its proof certificate is inside)
        python3 -I yorcert.py vcs SOURCE.yor            (print the VCs)
"""
import base64, gzip, hashlib, json, os, re, shutil, subprocess, sys, tempfile

VERSION = "yorcert 1"
I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1


class Reject(Exception):
    """The checker can't accept this program or certificate."""


# ------------------------------------------------------------------ lexer

TOKENS = re.compile(r"""(?P<sp>[ \t\r]+)|(?P<nl>\n)|(?P<cm>//[^\n]*)|(?P<num>[0-9]+)|(?P<str>"[^"\n]*")
  |(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<op>==>|==|!=|<=|>=|&&|\|\||->|\.\.|[-(){}\[\],;:=<>+*/%!])""", re.X)
WORDS = set("fn pure proved tested trusted requires ensures decreases invariant let if else while return "
            "assert print true false forall exists in len io int i64 bool result bound steps depth secret effects "
            "panic".split())


def tokens(src):
    out, line, pos = [], 1, 0
    while pos < len(src):
        m = TOKENS.match(src, pos)
        if not m:
            raise Reject(f"line {line}: cannot read {src[pos]!r}")
        k, t = m.lastgroup, m.group()
        if k == "nl":
            line += 1
        elif k not in ("sp", "cm"):
            if k == "id" and t in WORDS:
                k = "kw"
            out.append((k, t, line))
        pos = m.end()
    out.append(("end", "", line))
    return out


# ------------------------------------------------------------------ parser
# Expressions are tuples (tag, line, ...). Statements likewise.

class Parse:
    def __init__(self, src):
        self.t, self.i = tokens(src), 0

    def peek(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def is_(self, s, k=0):
        tk = self.peek(k)
        return tk[0] in ("kw", "op") and tk[1] == s

    def take(self, s):
        if not self.is_(s):
            tk = self.peek()
            raise Reject(f"line {tk[2]}: expected {s!r}, found {tk[1]!r}")
        self.i += 1
        return self.t[self.i - 1]

    def ident(self):
        tk = self.peek()
        if tk[0] != "id":
            raise Reject(f"line {tk[2]}: expected a name, found {tk[1]!r}")
        self.i += 1
        return tk[1]

    def program(self):
        fns = {}
        while self.peek()[0] != "end":
            f = self.fn()
            if f["name"] in fns:
                raise Reject(f"function {f['name']} defined twice")
            fns[f["name"]] = f
        return fns

    def fn(self):
        claim = "draft"
        if self.is_("proved") or self.is_("tested") or self.is_("pure"):
            claim = self.peek()[1]
            self.i += 1
        elif self.is_("trusted"):
            self.i += 1
            if self.peek()[0] != "str":
                raise Reject("trusted needs a reason")
            self.i += 1
            claim = "trusted"
        line = self.take("fn")[2]
        f = {"name": self.ident(), "claim": claim, "line": line, "params": [], "ret": "void",
             "requires": [], "ensures": [], "dec": None, "bsteps": None, "bdepth": None, "body": None, "pure": None,
             "panic": claim == "draft", "diverge": claim == "draft", "effects": False}
        self.take("(")
        while not self.is_(")"):
            p = self.ident()
            self.take(":")
            if self.is_("secret"):
                self.i += 1
            f["params"].append((p, self.ty()))
            if not self.is_(")"):
                self.take(",")
        self.take(")")
        if self.is_("->"):
            self.i += 1
            f["ret"] = self.ty()
        if claim == "pure":
            self.take("=")
            f["pure"] = self.expr()
            self.take(";")
            return f
        if self.is_("io"):
            self.i += 1
        while True:
            if self.is_("requires") or self.is_("ensures"):
                kw = self.peek()
                self.i += 1
                f[kw[1]].append((kw[2], self.expr()))
            elif self.is_("decreases"):
                self.i += 1
                f["dec"] = self.expr()
            elif self.is_("bound"):
                self.i += 1
                which = "bsteps" if self.is_("steps") else "bdepth" if self.is_("depth") else None
                if which is None:
                    raise Reject("bound needs steps or depth")
                self.i += 1
                self.take("<=")
                f[which] = self.expr()
            elif self.is_("effects"):
                self.effects(f)
            else:
                break
        f["body"] = self.block()
        return f

    def effects(self, f):
        """effects { io, panic, diverge, leak, steps <= e, depth <= e }: a row
        lists what the function may do; what it leaves out is checked."""
        line = self.take("effects")[2]
        if f["effects"]:
            raise Reject(f"line {line}: a function has one effects clause")
        f["effects"], f["panic"], f["diverge"] = True, False, False
        self.take("{")
        seen = set()
        while not self.is_("}"):
            tk = self.peek()
            if self.is_("steps") or self.is_("depth"):
                self.i += 1
                self.take("<=")
                f["bsteps" if tk[1] == "steps" else "bdepth"] = self.expr()
            elif tk[1] in ("io", "panic", "diverge", "leak") and tk[0] in ("kw", "id"):
                if tk[1] in seen:
                    raise Reject(f"line {tk[2]}: effect {tk[1]} listed twice")
                seen.add(tk[1])
                self.i += 1
                if tk[1] in ("panic", "diverge"):
                    f[tk[1]] = True
            else:
                raise Reject(f"line {tk[2]}: unknown effect {tk[1]!r}")
            if not self.is_("}"):
                self.take(",")
        self.take("}")

    def ty(self):
        tk = self.peek()
        if tk[1] in ("int", "i64", "bool") and tk[0] == "kw":
            self.i += 1
            return tk[1]
        self.take("[")
        self.take("int")
        self.take("]")
        return "arr"

    def block(self):
        self.take("{")
        out = []
        while not self.is_("}"):
            if self.peek()[0] == "end":
                raise Reject("unclosed {")
            out.append(self.stmt())
        self.take("}")
        return out

    def stmt(self):
        k, t, line = self.peek()
        if self.is_("let"):
            self.i += 1
            name, ty = self.ident(), None
            if self.is_(":"):
                self.i += 1
                ty = self.ty()
            self.take("=")
            e = self.expr()
            self.take(";")
            return ("let", line, name, ty, e)
        if self.is_("if"):
            return self.if_()
        if self.is_("while"):
            self.i += 1
            c, invs, dec = self.expr(), [], None
            while self.is_("invariant") or self.is_("decreases"):
                kw = self.peek()[1]
                self.i += 1
                e = self.expr()
                if kw == "invariant":
                    invs.append(e)
                else:
                    dec = e
            return ("while", line, c, invs, dec, self.block())
        if self.is_("return"):
            self.i += 1
            e = None if self.is_(";") else self.expr()
            self.take(";")
            return ("ret", line, e)
        if self.is_("panic"):
            self.i += 1
            self.take("(")
            if self.peek()[0] != "str":
                raise Reject(f"line {line}: panic takes a message in quotes")
            self.i += 1
            self.take(")")
            self.take(";")
            return ("panic", line)
        if self.is_("assert") or self.is_("print"):
            self.i += 1
            e = self.expr()
            self.take(";")
            return ("assert" if t == "assert" else "print", line, e)
        if k == "id" and self.is_("=", 1):
            self.i += 2
            e = self.expr()
            self.take(";")
            return ("set", line, t, e)
        if k == "id" and self.is_("[", 1):
            save = self.i
            self.i += 2
            ix = self.expr()
            self.take("]")
            if self.is_("="):
                self.i += 1
                e = self.expr()
                self.take(";")
                return ("seti", line, t, ix, e)
            self.i = save
        e = self.expr()
        self.take(";")
        if e[0] != "call":
            raise Reject(f"line {line}: a statement expression must be a call")
        return ("do", line, e)

    def if_(self):
        line = self.take("if")[2]
        c, then, els = self.expr(), self.block(), []
        if self.is_("else"):
            self.i += 1
            els = [self.if_()] if self.is_("if") else self.block()
        return ("if", line, c, then, els)

    def expr(self):
        if self.is_("forall") or self.is_("exists"):
            _, kind, line = self.peek()
            self.i += 1
            v = self.ident()
            self.take("in")
            lo = self.sum_()
            self.take("..")
            hi = self.sum_()
            self.take(":")
            return ("q", line, kind, v, lo, hi, self.expr())
        e = self.binl(("||",), self.conj)
        if self.is_("==>"):
            line = self.take("==>")[2]
            return ("bin", line, "==>", e, self.expr())
        return e

    def binl(self, ops, sub):
        e = sub()
        while any(self.is_(o) for o in ops):
            o, line = self.peek()[1], self.peek()[2]
            self.i += 1
            e = ("bin", line, o, e, sub())
        return e

    def conj(self):
        return self.binl(("&&",), self.neg)

    def neg(self):
        if self.is_("!"):
            line = self.take("!")[2]
            return ("un", line, "!", self.neg())
        e = self.sum_()
        for o in ("==", "!=", "<=", ">=", "<", ">"):
            if self.is_(o):
                line = self.take(o)[2]
                e = ("bin", line, o, e, self.neg() if self.is_("!") else self.sum_())   # a == !b
                if any(self.is_(x) for x in ("==", "!=", "<=", ">=", "<", ">")):
                    raise Reject(f"line {line}: chained comparison")
                break
        return e

    def sum_(self):
        return self.binl(("+", "-"), self.prod)

    def prod(self):
        return self.binl(("*", "/", "%"), self.minus)

    def minus(self):
        if self.is_("-"):
            line = self.take("-")[2]
            return ("un", line, "-", self.minus())
        e = self.atom()
        while self.is_("["):
            line = self.take("[")[2]
            ix = self.expr()
            self.take("]")
            e = ("idx", line, e, ix)
        return e

    def atom(self):
        k, t, line = self.peek()
        if k == "num":
            self.i += 1
            return ("num", line, int(t))
        if self.is_("true") or self.is_("false"):
            self.i += 1
            return ("tf", line, t == "true")
        if self.is_("result") or self.is_("steps"):
            self.i += 1
            return (t, line)
        if self.is_("len"):
            self.i += 1
            self.take("(")
            a = self.expr()
            self.take(")")
            return ("len", line, a)
        if self.is_("("):
            self.i += 1
            e = self.expr()
            self.take(")")
            return e
        if self.is_("["):
            self.i += 1
            if self.is_("]"):
                self.i += 1
                return ("arr", line, [])
            first = self.expr()
            if self.is_(";"):
                self.i += 1
                n = self.expr()
                self.take("]")
                return ("rep", line, first, n)
            xs = [first]
            while self.is_(","):
                self.i += 1
                xs.append(self.expr())
            self.take("]")
            return ("arr", line, xs)
        if k == "id":
            self.i += 1
            if self.is_("("):
                self.i += 1
                args = []
                while not self.is_(")"):
                    args.append(self.expr())
                    if not self.is_(")"):
                        self.take(",")
                self.take(")")
                return ("call", line, t, args)
            return ("var", line, t)
        raise Reject(f"line {line}: unexpected {t!r}")


# ------------------------------------------------------------------ program facts

def sub_exprs(e):
    """Every expression inside e, e included."""
    yield e
    for x in e[2:]:
        if isinstance(x, tuple) and x and isinstance(x[0], str) and len(x) > 1 and isinstance(x[1], int):
            yield from sub_exprs(x)
        elif isinstance(x, list):
            for y in x:
                if isinstance(y, tuple):
                    yield from sub_exprs(y)


def stmts_in(body):
    for s in body:
        yield s
        if s[0] == "if":
            yield from stmts_in(s[3])
            yield from stmts_in(s[4])
        elif s[0] == "while":
            yield from stmts_in(s[5])


def exprs_of_stmt(s):
    for x in s[2:]:
        if isinstance(x, tuple):
            yield x
        elif isinstance(x, list):
            for y in x:
                if isinstance(y, tuple) and y[0] not in STMT_TAGS:
                    yield y


STMT_TAGS = {"let", "set", "seti", "if", "while", "ret", "assert", "print", "do", "panic"}


def body_calls(fns, f):
    """Non-pure functions called by f's body."""
    out = set()
    for s in stmts_in(f["body"] or []):
        for e in exprs_of_stmt(s):
            for x in sub_exprs(e):
                if x[0] == "call":
                    if x[2] not in fns:
                        raise Reject(f"line {x[1]}: unknown function {x[2]}")
                    if fns[x[2]]["claim"] != "pure":
                        out.add(x[2])
    return out


def reach(fns, a):
    seen, todo = set(), [a]
    while todo:
        for c in body_calls(fns, fns[todo.pop()]):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


def frames(fns, name, path=()):
    """Stack frames on the deepest call chain from name; None if it can recurse."""
    if name in path:
        return None
    best = 0
    for c in body_calls(fns, fns[name]):
        d = frames(fns, c, path + (name,))
        if d is None:
            return None
        best = max(best, d)
    return 1 + best


def assigned(body):
    """(names assigned or declared, names assigned whole) in a loop body."""
    any_, whole = set(), set()
    for s in stmts_in(body):
        if s[0] in ("let", "set"):
            any_.add(s[2])
            whole.add(s[2])
        elif s[0] == "seti":
            any_.add(s[2])
    return any_, whole


# ------------------------------------------------------------------ VC generation

def num(v):
    return str(v) if v >= 0 else f"(- {-v})"


def AND(xs):
    xs = [x for x in xs if x != "true"]
    return "true" if not xs else xs[0] if len(xs) == 1 else f"(and {' '.join(xs)})"


def IMP(hs, g):
    h = AND(hs)
    return g if h == "true" else f"(=> {h} {g})"


def in_i64(t):
    return f"(and (<= {num(I64_MIN)} {t}) (<= {t} {I64_MAX}))"


CODE, CHECK, ASSUME = "code", "check", "assume"   # how an expression is being evaluated


class State:
    def __init__(self, env, facts, guards=(), bound=()):
        self.env, self.facts, self.guards, self.bound = env, facts, list(guards), list(bound)

    def fork(self):
        return State(dict(self.env), list(self.facts), self.guards, self.bound)

    def know(self, t):
        if self.bound:
            raise Reject("internal: a fact inside a quantifier")
        self.facts.append(IMP(self.guards, t))


class VCGen:
    """Forward symbolic execution of one function into SMT-LIB obligations."""

    def __init__(self, fns, f):
        self.fns, self.f = fns, f
        self.n = 0
        self.sorts = {}
        self.vcs = []          # (kind, line, facts, goal)
        self.types = self.var_types()
        self.dec0 = self.depth0 = None
        self._what = "contract is well-defined"

    # names
    def fresh(self, base, ty):
        self.n += 1
        if ty == "arr":
            a, n = f"{base}!{self.n}", f"{base}#len!{self.n}"
            self.sorts[a], self.sorts[n] = "(Array Int Int)", "Int"
            return (a, n)
        name = f"{base}!{self.n}"
        self.sorts[name] = "Bool" if ty == "bool" else "Int"
        return name

    def given(self, st, ty, v):
        if ty == "i64":
            st.know(in_i64(v))
        elif ty == "arr":
            st.know(f"(<= 0 {v[1]})")

    # types: needed for i64 overflow checks and fresh values
    def var_types(self):
        t = dict(self.f["params"])
        for s in stmts_in(self.f["body"] or []):
            if s[0] == "let":
                t[s[2]] = s[3] or self.ty(s[4], t)
        return t

    def ty(self, e, t=None, extra=None):
        t = self.types if t is None else t
        tag = e[0]
        if tag == "num":
            return "lit"
        if tag in ("tf", "q") or (tag == "un" and e[2] == "!"):
            return "bool"
        if tag == "var":
            if extra and e[2] in extra:
                return "int"
            if e[2] not in t:
                raise Reject(f"line {e[1]}: unknown name {e[2]}")
            return t[e[2]]
        if tag == "result":
            return self.f["ret"]
        if tag in ("steps", "len", "idx"):
            return "int"
        if tag == "un":
            return self.ty(e[3], t, extra)
        if tag == "bin":
            if e[2] in ("&&", "||", "==>", "==", "!=", "<", "<=", ">", ">="):
                return "bool"
            a, b = self.ty(e[3], t, extra), self.ty(e[4], t, extra)
            return "i64" if "i64" in (a, b) else "int"
        if tag == "call":
            return self.fns[e[2]]["ret"]
        if tag in ("arr", "rep"):
            return "arr"
        raise Reject(f"line {e[1]}: no type for {tag}")

    # obligations
    def must(self, st, goal, kind, line):
        if st.bound:
            goal = f"(forall ({' '.join(f'({b} Int)' for b in st.bound)}) {IMP(st.guards, goal)})"
            hyps = list(st.facts)
        else:
            hyps = list(st.facts) + list(st.guards)
        self.vcs.append((kind, line, hyps, goal))

    def runtime(self, st, goal, kind, line):
        """A runtime check in running code. It is an obligation, unless the
        function's effects include panic: then a failed check stops the
        program, and the runs that go on satisfy it."""
        if not self.f["panic"]:
            self.must(st, goal, kind, line)
        elif not st.bound:
            st.know(goal)                   # know() adds the short-circuit guards

    def run(self):
        f = self.f
        st = State({}, [])
        self.entry = {}
        for p, ty in f["params"]:
            v = self.fresh(p, ty)
            st.env[p] = self.entry[p] = v
            self.given(st, ty, v)
        st.env["$steps"] = "0"
        for line, r in f["requires"]:
            st.know(self.ev(r, st, CHECK, "requires is well-defined"))
        if f["dec"] is not None:
            self.dec0 = self.ev(f["dec"], st, CHECK, "decreases is well-defined")
        if f["bdepth"] is not None:
            self.depth0 = self.ev(f["bdepth"], st, CHECK, "bound is well-defined")
            self.must(st, f"(>= {self.depth0} 1)", "depth bound covers this frame", f["line"])
        self.go(list(f["body"]), st)
        return self.vcs

    def go(self, stmts, st):
        for i, s in enumerate(stmts):
            rest, tag, line = stmts[i + 1:], s[0], s[1]
            if tag == "if":
                c = self.ev(s[2], st, CODE)
                a, b = st.fork(), st.fork()
                a.know(c)
                b.know(f"(not {c})")
                self.go(list(s[3]) + rest, a)
                self.go(list(s[4]) + rest, b)
                return
            if tag == "while":
                self.loop(s, rest, st)
                return
            if tag == "loopend":
                loop, m0 = s[2], s[3]
                for inv in loop[3]:
                    self.must(st, self.ev(inv, st, CHECK, "invariant is well-defined"),
                              "loop invariant is preserved", loop[1])
                if loop[4] is not None:
                    m1 = self.ev(loop[4], st, CHECK, "measure is well-defined")
                    self.must(st, f"(< {m1} {m0})", "loop measure goes down", loop[1])
                return
            if tag == "ret":
                v = None if s[2] is None else self.ev(s[2], st, CODE)
                self.ensures(st, v)
                return
            if tag in ("let", "set"):
                st.env[s[2]] = self.ev(s[3 if tag == "set" else 4], st, CODE)
            elif tag == "seti":
                if s[2] not in st.env or not isinstance(st.env[s[2]], tuple):
                    raise Reject(f"line {line}: {s[2]} is not an array")
                a, n = st.env[s[2]]
                ix = self.ev(s[3], st, CODE)
                self.runtime(st, f"(and (<= 0 {ix}) (< {ix} {n}))", "index in bounds", line)
                v = self.ev(s[4], st, CODE)
                st.env[s[2]] = (f"(store {a} {ix} {v})", n)
            elif tag == "assert":
                g = self.ev(s[2], st, CHECK, "assert is well-defined")
                self.runtime(st, g, "assert", line)
                st.know(g)
            elif tag in ("print", "do"):
                self.ev(s[2], st, CODE)
            elif tag == "panic":
                if not self.f["panic"]:
                    self.must(st, "false", "panic is unreachable", line)
                return                      # nothing after a panic runs
            else:
                raise Reject(f"line {line}: unknown statement {tag}")
        if self.f["ret"] == "void":
            self.ensures(st, None)
        else:
            self.must(st, "false", "every path returns", self.f["line"])

    def ensures(self, st, v):
        es = st.fork()
        es.env.update(self.entry)
        es.env["$result"] = v
        for line, e in self.f["ensures"]:
            self.must(es, self.ev(e, es, CHECK, "ensures is well-defined"), "ensures", line)
        if self.f["bsteps"] is not None:
            b = self.ev(self.f["bsteps"], es, CHECK, "bound is well-defined")
            self.must(es, f"(<= {es.env['$steps']} {b})", "steps bound", self.f["line"])

    def loop(self, s, rest, st):
        _, line, cond, invs, dec, body = s
        for inv in invs:
            self.must(st, self.ev(inv, st, CHECK, "invariant is well-defined"), "loop invariant holds on entry", line)
        head = st.fork()
        names, whole = assigned(body)
        for x in sorted(names):
            if x not in head.env:
                continue
            ty = self.types.get(x, "int")
            if ty == "arr" and x not in whole:
                head.env[x] = (self.fresh(x, "arr")[0], head.env[x][1])
            else:
                v = self.fresh(x, ty)
                head.env[x] = v
                self.given(head, ty, v)
        s_in = head.env["$steps"]
        head.env["$steps"] = self.fresh("steps", "int")
        head.know(f"(>= {head.env['$steps']} {s_in})")
        for inv in invs:
            head.know(self.ev(inv, head, ASSUME))
        c = self.ev(cond, head, CODE)
        it = head.fork()
        it.know(c)
        m0 = None
        if dec is not None:
            m0 = self.ev(dec, it, CHECK, "measure is well-defined")
            self.must(it, f"(>= {m0} 0)", "loop measure is non-negative", line)
        it.env["$steps"] = f"(+ {it.env['$steps']} 1)"
        self.go(list(body) + [("loopend", line, s, m0)], it)
        out = head.fork()
        out.know(f"(not {c})")
        self.go(rest, out)

    # expressions
    def ev(self, e, st, mode, what=None, extra=None):
        """Evaluate e to an SMT-LIB term (a pair of terms for an array).
        CODE: running code, so safety and i64 overflow are obligations.
        CHECK: a contract being checked, so safety is an obligation.
        ASSUME: a contract being assumed, so nothing is an obligation."""
        if what is not None:
            self._what = what
        tag, line = e[0], e[1]
        sub = lambda x: self.ev(x, st, mode, None, extra)
        if tag == "num":
            return num(e[2])
        if tag == "tf":
            return "true" if e[2] else "false"
        if tag == "var":
            if e[2] not in st.env:
                raise Reject(f"line {line}: {e[2]} has no value here")
            return st.env[e[2]]
        if tag == "result":
            if st.env.get("$result") is None:
                raise Reject(f"line {line}: result has no value here")
            return st.env["$result"]
        if tag == "steps":
            return st.env["$steps"]
        if tag == "un":
            a = sub(e[3])
            if e[2] == "!":
                return f"(not {a})"
            return self.machine(f"(- {a})", e, st, mode, extra)
        if tag == "bin":
            op = e[2]
            if op in ("&&", "||", "==>"):
                a = sub(e[3])
                st.guards.append(a if op != "||" else f"(not {a})")
                try:
                    b = sub(e[4])
                finally:
                    st.guards.pop()
                return f"({ {'&&': 'and', '||': 'or', '==>': '=>'}[op] } {a} {b})"
            a, b = sub(e[3]), sub(e[4])
            if isinstance(a, tuple) or isinstance(b, tuple):
                raise Reject(f"line {line}: arrays are compared element by element")
            if op == "==":
                return f"(= {a} {b})"
            if op == "!=":
                return f"(not (= {a} {b}))"
            if op in ("<", "<=", ">", ">="):
                return f"({op} {a} {b})"
            if op in ("/", "%"):
                self.safe(st, mode, f"(not (= {b} 0))", "no division by zero", line)
                return self.machine(f"({'div' if op == '/' else 'mod'} {a} {b})", e, st, mode, extra)
            if op in ("+", "-", "*"):
                return self.machine(f"({op} {a} {b})", e, st, mode, extra)
        if tag == "idx":
            a, i = sub(e[2]), sub(e[3])
            if not isinstance(a, tuple):
                raise Reject(f"line {line}: only arrays can be indexed")
            self.safe(st, mode, f"(and (<= 0 {i}) (< {i} {a[1]}))", "index in bounds", line)
            return f"(select {a[0]} {i})"
        if tag == "len":
            a = sub(e[2])
            if not isinstance(a, tuple):
                raise Reject(f"line {line}: len takes an array")
            return a[1]
        if tag == "q":
            _, _, kind, v, lo_e, hi_e, body = e
            lo, hi = sub(lo_e), sub(hi_e)
            self.n += 1
            k = f"{v}?{self.n}"
            rng = f"(and (<= {lo} {k}) (< {k} {hi}))"
            inner = State(dict(st.env), st.facts, st.guards + [rng], st.bound + [k])
            inner.env[v] = k
            b = self.ev(body, inner, CHECK if mode == CODE else mode, None, (extra or set()) | {v})
            if kind == "forall":
                return f"(forall (({k} Int)) (=> {rng} {b}))"
            return f"(exists (({k} Int)) (and {rng} {b}))"
        if tag == "arr":
            t = "((as const (Array Int Int)) 0)"
            for j, x in enumerate(e[2]):
                t = f"(store {t} {j} {sub(x)})"
            return (t, str(len(e[2])))
        if tag == "rep":
            v, n = sub(e[2]), sub(e[3])
            self.safe(st, mode, f"(<= 0 {n})", "array length is non-negative", line)
            return (f"((as const (Array Int Int)) {v})", n)
        if tag == "call":
            return self.call(e, st, mode, extra)
        raise Reject(f"line {line}: cannot verify {tag}")

    def safe(self, st, mode, goal, kind, line):
        if mode == CODE:
            self.runtime(st, goal, kind, line)
        elif mode == CHECK:
            self.must(st, goal, f"{self._what}: {kind}", line)

    def machine(self, t, e, st, mode, extra):
        if mode == CODE and self.ty(e, None, extra) == "i64":
            self.runtime(st, in_i64(t), "no i64 overflow", e[1])
        return t

    def call(self, e, st, mode, extra):
        _, line, name, arg_es = e
        g = self.fns.get(name)
        if g is None or len(g["params"]) != len(arg_es):
            raise Reject(f"line {line}: bad call to {name}")
        args = [self.ev(a, st, mode, None, extra) for a in arg_es]
        cenv = dict(zip([p for p, _ in g["params"]], args))
        if g["claim"] == "pure":
            depth = getattr(self, "_inline", 0)
            if depth > 64:
                raise Reject(f"pure function {name} expands forever")
            self._inline = depth + 1
            if mode == CODE:
                self._what = f"'{name}' is well-defined"
            try:
                return self.ev(g["pure"], State(cenv, st.facts, st.guards, st.bound),
                               CHECK if mode == CODE else mode)
            finally:
                self._inline = depth
        if mode != CODE:
            raise Reject(f"line {line}: a contract calls non-pure {name}")
        assume = lambda x: self.ev(x, State(dict(cenv), []), ASSUME)
        for _, r in g["requires"]:
            self.must(st, assume(r), f"precondition of '{name}'", line)
        me = self.f["name"]
        if not self.f["diverge"] and (name == me or (name in reach(self.fns, me) and me in reach(self.fns, name))):
            if self.dec0 is None or g["dec"] is None:
                self.must(st, "false", "recursion terminates", line)
            else:
                m = assume(g["dec"])
                self.must(st, f"(and (>= {m} 0) (< {m} {self.dec0}))", "recursion measure goes down", line)
        cost = self.fresh(f"{name}#steps", "int")
        st.know(f"(>= {cost} 0)")
        if g["bsteps"] is not None:
            st.know(f"(<= {cost} {assume(g['bsteps'])})")
        elif self.f["bsteps"] is not None:
            self.must(st, "false", "steps bound", line)
        st.env["$steps"] = f"(+ {st.env['$steps']} 1 {cost})"
        if self.depth0 is not None:
            if g["bdepth"] is not None:
                d = assume(g["bdepth"])
            else:
                d = frames(self.fns, name)
                d = None if d is None else str(d)
            if d is None:
                self.must(st, "false", "depth bound", line)
            else:
                self.must(st, f"(<= (+ 1 {d}) {self.depth0})", "depth bound", line)
        if g["ret"] == "void":
            return None
        r = self.fresh(f"{name}#result", g["ret"])
        self.given(st, g["ret"], r)
        renv = dict(cenv)
        renv["$result"] = r
        for _, q in g["ensures"]:
            st.know(self.ev(q, State(renv, []), ASSUME))
        return r


SYM = re.compile(r"[A-Za-z_][A-Za-z0-9_#]*![0-9]+")


def smt_script(sorts, hyps, goal):
    text = "".join(f"(assert {h})\n" for h in hyps) + f"(assert (not {goal}))\n(check-sat)\n"
    used = sorted(set(SYM.findall(text)), key=lambda s: (int(s.rsplit("!", 1)[1]), s))
    decls = "".join(f"(declare-fun {quote(s)} () {sorts[s]})\n" for s in used)
    return "(set-logic ALL)\n" + decls + quote_all(text, used)


def quote(s):
    return "|" + s + "|"


def quote_all(text, used):
    if not used:
        return text
    pat = re.compile("|".join(re.escape(s) for s in sorted(used, key=len, reverse=True)) + r"(?![0-9])")
    return pat.sub(lambda m: quote(m.group()), text)


def parse_program(src):
    fns = Parse(src).program()
    for f in fns.values():
        if f["claim"] == "pure":
            continue
        if f["claim"] == "proved":
            for c in body_calls(fns, f):
                if fns[c]["claim"] not in ("proved", "trusted"):
                    raise Reject(f"proved fn {f['name']} calls {fns[c]['claim']} fn {c}")
                for eff in ("panic", "diverge"):
                    if fns[c][eff] and not f[eff]:
                        raise Reject(f"proved fn {f['name']} calls {c}, whose effects include {eff}, "
                                     f"but its own effects don't")
            for s in stmts_in(f["body"]):
                if s[0] == "while" and s[4] is None and not f["diverge"]:
                    raise Reject(f"line {s[1]}: a loop in a proved function needs decreases")
    return fns


def function_vcs(fns, name):
    g = VCGen(fns, fns[name])
    out = []
    for kind, line, hyps, goal in g.run():
        text = smt_script(g.sorts, hyps, goal)
        out.append({"kind": kind, "line": line, "smt": text, "sha256": sha256(text)})
    return out


def all_vcs(src):
    fns = parse_program(src)
    return {n: function_vcs(fns, n) for n, f in fns.items() if f["claim"] == "proved"}


def assumptions(fns, name):
    return sorted(c for c in reach(fns, name) if fns[c]["claim"] == "trusted")


def read(path):
    with open(path) as fh:
        return fh.read()


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


# ------------------------------------------------------------------ closing VCs

CVC5_SCRIPT = r"""
import sys, json, cvc5
def ask(text, exp):
    tm = cvc5.TermManager(); s = cvc5.Solver(tm); s.setOption("tlimit-per", sys.argv[1])
    if exp:
        s.setOption("arrays-exp", "true")       # needed for constant arrays, slower elsewhere
    sm = cvc5.SymbolManager(tm); ip = cvc5.InputParser(s, sm)
    ip.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, text, "vc")
    ans = "error"
    while True:
        c = ip.nextCommand()
        if c.isNull(): return ans
        o = c.invoke(s, sm).strip().split()
        if o and o[0] in ("sat", "unsat", "unknown"): ans = o[0]
        elif o and o[0] == "(error": return "error"
for text in json.load(sys.stdin):
    ans = "error"
    for exp in (False, True):
        try:
            ans = ask(text, exp)
        except Exception:
            ans = "error"
        if ans in ("sat", "unsat"):
            break
    print(ans, flush=True)
"""


def run(cmd, text=None, timeout=60):
    try:
        r = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired) as ex:
        return -1, "", str(ex)


def z3_answer(text, timeout_ms):
    z3 = shutil.which("z3")
    if not z3:
        return "missing"
    _, out, _ = run([z3, "-in", "-smt2", f"-t:{timeout_ms}"], text)
    words = out.split()
    return words[-1] if words and words[-1] in ("sat", "unsat", "unknown") else "error"


def cvc5_answers(texts, timeout_ms):
    """cvc5's answer on each text, from one separate Python process."""
    if not texts:
        return []
    code, out, err = run([sys.executable, "-I", "-c", CVC5_SCRIPT, str(timeout_ms)], json.dumps(texts),
                         timeout=60 + len(texts) * timeout_ms // 1000)
    words = out.split()
    if code != 0 or len(words) != len(texts):
        return ["missing" if "No module named" in err else "error"] * len(texts)
    return words


def carcara_path():
    for c in (os.environ.get("YOR_CARCARA"), shutil.which("carcara"), os.path.expanduser("~/.cargo/bin/carcara")):
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.rare")


def proof_verdict(text, proof, carcara):
    """Carcara's word on a proof of this exact VC: valid, holey or invalid."""
    with tempfile.TemporaryDirectory() as d:
        pb, pf = os.path.join(d, "vc.smt2"), os.path.join(d, "vc.alethe")
        with open(pb, "w") as fh:
            fh.write(text)
        with open(pf, "w") as fh:
            fh.write(proof)
        _, out, err = run([carcara, "check", "--rare-file", RULES, pf, pb], timeout=120)
    last = (out.strip().split() or [""])[-1]
    return last if last in ("valid", "holey") else "invalid"


def unpack(blob):
    return gzip.decompress(base64.b64decode(blob)).decode()


def close_all(vcs, given, carcara, timeout_ms):
    """For each VC, how it is closed: ('proof' | 'solvers' | 'open', details)."""
    out, need = [], []
    for v in vcs:
        d = {"kind": v["kind"], "line": v["line"]}
        c = given.get(v["sha256"])
        if c is not None and c.get("proof") and carcara:
            try:
                proof = unpack(c["proof"])
            except Exception:
                proof = None
            d["proof"] = proof_verdict(v["smt"], proof, carcara) if proof else "unreadable"
        out.append(d)
        if d.get("proof") != "valid":
            need.append(len(out) - 1)
    answers = cvc5_answers([vcs[i]["smt"] for i in need], timeout_ms)
    for i, a in zip(need, answers):
        out[i]["z3"], out[i]["cvc5"] = z3_answer(vcs[i]["smt"], timeout_ms), a
    return [("proof" if d.get("proof") == "valid" else
             "solvers" if d.get("z3") == "unsat" and d.get("cvc5") == "unsat" else "open", d) for d in out]


def check(src_path, cert_path, require_proofs=False, timeout_ms=10000):
    src = read(src_path)
    result = {"checker": VERSION, "file": os.path.basename(src_path), "source_sha256": sha256(src),
              "rules_sha256": sha256(read(RULES)), "carcara": None, "functions": {}, "problems": []}
    try:
        with open(cert_path) as fh:
            cert = json.load(fh)
        cert = cert.get("proof_certificate", cert)     # a yor ledger carries its certificate inside
    except (OSError, ValueError, AttributeError) as ex:
        result["problems"].append(f"no readable proof certificate: {ex}")
        return False, result
    if cert.get("source_sha256") != result["source_sha256"]:
        result["problems"].append("the proof certificate is for a different version of the source")
        return False, result
    try:
        fns = parse_program(src)
    except Reject as ex:
        result["problems"].append(f"the checker rejects the program: {ex}")
        return False, result
    carcara = carcara_path()
    result["carcara"] = carcara is not None
    for name, f in fns.items():
        if f["claim"] != "proved":
            continue
        rec = {"vcs": 0, "proof": 0, "solvers": 0, "proof_holey": 0, "open": [],
               "assumptions": assumptions(fns, name)}
        try:
            vcs = function_vcs(fns, name)
        except Reject as ex:
            rec["open"].append(f"the checker can't derive the VCs: {ex}")
            vcs = []
        given = {v["sha256"]: v for v in cert.get("functions", {}).get(name, {}).get("vcs", [])}
        rec["vcs"] = len(vcs)
        missing = [v for v in vcs if v["sha256"] not in given]
        if missing:
            rec["open"].append(f"the proof certificate does not cover {len(missing)} of {len(vcs)} VCs "
                               f"(first: {missing[0]['kind']}, line {missing[0]['line']})")
        for v, (how, d) in zip(vcs, close_all(vcs, given, carcara, timeout_ms)):
            rec["proof_holey"] += d.get("proof") == "holey"
            if how == "open":
                rec["open"].append(f"{v['kind']} (line {v['line']}): z3 says {d['z3']}, cvc5 says {d['cvc5']}")
            else:
                rec[how] += 1
        if require_proofs and rec["solvers"]:
            rec["open"].append(f"{rec['solvers']} VCs have no fully checked proof (proofs were required)")
        rec["ok"] = not rec["open"]
        result["functions"][name] = rec
    ok = not result["problems"] and all(r["ok"] for r in result["functions"].values())
    result["ok"] = ok
    return ok, result


def main(argv):
    if len(argv) >= 2 and argv[0] == "vcs":
        for name, vcs in all_vcs(read(argv[1])).items():
            for v in vcs:
                print(f"; {name}: {v['kind']} (line {v['line']}) sha256 {v['sha256']}\n{v['smt']}")
        return 0
    if len(argv) >= 3 and argv[0] == "check":
        ok, res = check(argv[1], argv[2], "--require-proofs" in argv)
        if "--json" in argv:
            print(json.dumps(res, indent=1, sort_keys=True))
        else:
            for p in res["problems"]:
                print("REJECT:", p)
            for n, r in res["functions"].items():
                print(f"{n:<18} {'CERTIFIED' if r['ok'] else 'NOT CERTIFIED'}  {r['vcs']} VCs: "
                      f"{r['proof']} by checked proof, {r['solvers']} by Z3 and cvc5 together")
                for o in r["open"]:
                    print("   open:", o)
            print("OK" if ok else "NOT OK")
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
