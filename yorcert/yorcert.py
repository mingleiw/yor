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

TOKENS = re.compile(r"""(?P<sp>[ \t\r]+)|(?P<nl>\n)|(?P<cm>//[^\n]*)|(?P<num>[0-9]+)|(?P<str>"(?:[^"\\\n]|\\.)*")
  |(?P<chr>'(?:[^'\\\n]|\\.)')|(?P<id>[A-Za-z_][A-Za-z0-9_]*)
  |(?P<op>==>|==|!=|<=|>=|&&|\|\||->|\.\.|[-(){}\[\],;:=<>+*/%!.])""", re.X)
WORDS = set("fn pure proved tested trusted requires ensures decreases invariant let if else while return "
            "assert print true false forall exists in len int i64 bool result struct str for".split())
# io, effects, bound, secret, steps, depth, panic, diverge, leak and then mean
# something only where they appear (see word()); anywhere else they are names
ESCAPES = {"n": 10, "t": 9, "0": 0}


def char_codes(body):
    """The character codes of a string or char literal's text, without its quotes."""
    out, i = [], 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            out.append(ESCAPES.get(body[i + 1], ord(body[i + 1])))
            i += 2
        else:
            out.append(ord(body[i]))
            i += 1
    return out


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


# ------------------------------------------------------------------ types
# A type is "int", "i64", "bool", "void", "lit" (an integer literal), "arr"
# ([int], also spelled str), ("arr", T) for an array of any other T,
# ("st", NAME) for a struct, ("map", K, V) for {K: V} or ("set", K) for {K}
# (K is int, i64 or bool).

def arr_of(t):
    return "arr" if t in ("int", "lit") else ("arr", t)


def elem_of(t):
    return "int" if t == "arr" else t[1]


def is_arr(t):
    return t == "arr" or (isinstance(t, tuple) and t[0] == "arr")


def is_st(t):
    return isinstance(t, tuple) and t[0] == "st"


def is_coll(t):
    return isinstance(t, tuple) and t[0] in ("map", "set")


def packs(t):
    """Whether a value of type t stored inside another value is a datatype."""
    return is_arr(t) or is_st(t) or is_coll(t)


def show_ty(t):
    if is_coll(t):
        return "{" + t[1] + (f": {show_ty(t[2])}" if t[0] == "map" else "") + "}"
    return f"[{show_ty(elem_of(t))}]" if is_arr(t) else t[1] if is_st(t) else t


class Prog(dict):
    """The functions of a program by name; .structs maps each struct to its fields."""
    structs = {}


# ------------------------------------------------------------------ parser
# Expressions are tuples (tag, line, ...). Statements likewise.

class Parse:
    def __init__(self, src):
        self.t, self.i = tokens(src), 0
        # struct names are known before parsing, so they work as types and in literals anywhere
        self.snames = {self.t[k + 1][1] for k in range(len(self.t) - 1)
                       if self.t[k][:2] == ("kw", "struct") and self.t[k + 1][0] == "id"}
        # add, remove and push are builtins unless the program defines a function of that name
        self.builtins = {"add", "remove", "push"} - {self.t[k + 1][1] for k in range(len(self.t) - 1)
                                             if self.t[k][:2] == ("kw", "fn")}

    def peek(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def is_(self, s, k=0):
        tk = self.peek(k)
        return tk[0] in ("kw", "op") and tk[1] == s

    def word(self, s, k=0):
        """A word with a meaning only in this place: a name token with this text."""
        tk = self.peek(k)
        return tk[0] == "id" and tk[1] == s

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

    def skip_rule(self):
        """A module rule (`rule "name" for fn(...) -> T` and its clauses) adds no verification condition: the
        functions it covers must carry its clauses themselves, so they are checked there."""
        self.i += 2
        self.take("for")
        self.take("fn")
        depth = 0
        while self.peek()[0] != "end":
            tk = self.peek()
            if tk[1] in ("(", "{", "["):
                depth += 1
            elif tk[1] in (")", "}", "]"):
                depth -= 1
            elif depth == 0 and (tk[0] == "kw" and tk[1] in ("fn", "pure", "proved", "tested", "trusted", "struct")
                                 or (tk[0] == "id" and tk[1] == "rule" and self.peek(1)[0] == "str")
                                 or (tk[0] == "id" and tk[1] == "effect" and self.peek(1)[0] == "id")):
                return
            self.i += 1

    def program(self):
        fns, lines = Prog(), {}
        fns.structs = {}
        while self.peek()[0] != "end":
            if self.word("effect") and self.peek(1)[0] == "id":
                # `effect NAME "description";` declares a named effect: a label for rules,
                # with no meaning for proofs
                self.i += 2
                if self.peek()[0] == "str":
                    self.i += 1
                self.take(";")
                continue
            if self.word("rule") and self.peek(1)[0] == "str":
                self.skip_rule()
                continue
            if self.is_("struct"):
                line = self.take("struct")[2]
                name = self.ident()
                if name in fns.structs:
                    raise Reject(f"line {line}: struct {name} defined twice")
                fns.structs[name], lines[name] = self.fields(name), line
                continue
            f = self.fn()
            if f["name"] in fns:
                raise Reject(f"function {f['name']} defined twice")
            if f["name"] in self.snames:
                raise Reject(f"line {f['line']}: {f['name']} names both a struct and a function")
            fns[f["name"]] = f
        for name in sorted(self.snames - set(fns.structs)):
            raise Reject(f"struct {name} is not declared")

        def inside(t):
            if is_coll(t):
                return inside(t[2]) if t[0] == "map" else set()
            return inside(elem_of(t)) if is_arr(t) else {t[1]} if is_st(t) else set()
        for name in fns.structs:
            seen, todo = set(), [name]
            while todo:
                for _, ft in fns.structs[todo.pop()]:
                    for c in inside(ft) - seen:
                        if c == name:
                            raise Reject(f"line {lines[name]}: struct {name} contains itself")
                        seen.add(c)
                        todo.append(c)
        return fns

    def fields(self, name):
        self.take("{")
        out = []
        while not self.is_("}"):
            line, f = self.peek()[2], self.ident()
            self.take(":")
            if any(f == g for g, _ in out):
                raise Reject(f"line {line}: field {f} listed twice in struct {name}")
            out.append((f, self.ty()))
            if not self.is_("}"):
                self.take(",")
        line = self.take("}")[2]
        if not out:
            raise Reject(f"line {line}: struct {name} needs a field")
        return out

    def name(self):
        tk = self.peek()
        if tk[1] in self.snames:
            raise Reject(f"line {tk[2]}: {tk[1]} is the name of a struct")
        return self.ident()

    def fn(self):
        self.loopvars = set()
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
            p = self.name()
            self.take(":")
            # secret and the data labels (private, untrusted, clean) say nothing to proofs
            while any(self.word(w) for w in ("secret", "private", "untrusted", "clean")) and \
                    not self.is_(",", 1) and not self.is_(")", 1):
                self.i += 1
            f["params"].append((p, self.ty()))
            if not self.is_(")"):
                self.take(",")
        self.take(")")
        if self.is_("->"):
            self.i += 1
            labels = ("private", "untrusted", "clean", "public")
            while True:
                nx = self.peek(1)
                if any(self.word(w) for w in labels) and (
                        nx[0] == "kw" and nx[1] in ("int", "i64", "bool", "str") or self.is_("[", 1)
                        or nx[0] == "id" and (nx[1] in self.snames or nx[1] in labels)
                        or self.is_("{", 1) and self.peek(2)[0] == "kw" and self.peek(2)[1] in ("int", "i64", "bool")):
                    self.i += 1      # a data label on the result: nothing for proofs
                else:
                    break
            f["ret"] = self.ty()
        if claim == "pure":
            # a definition: optional requires and decreases, then = body;
            f["panic"] = f["diverge"] = False
            while self.is_("requires") or self.is_("decreases"):
                kw = self.peek()
                self.i += 1
                if kw[1] == "requires":
                    f["requires"].append((kw[2], self.expr()))
                elif f["dec"] is not None:
                    raise Reject(f"line {kw[2]}: a pure function has one decreases clause")
                else:
                    f["dec"] = self.expr()
            self.take("=")
            f["pure"] = self.expr()
            self.take(";")
            return f
        if self.word("io"):
            self.i += 1
        while True:
            if self.is_("requires") or self.is_("ensures"):
                kw = self.peek()
                self.i += 1
                f[kw[1]].append((kw[2], self.expr()))
            elif self.is_("decreases"):
                self.i += 1
                f["dec"] = self.expr()
            elif self.word("bound") and (self.word("steps", 1) or self.word("depth", 1)):
                self.i += 1
                which = "bsteps" if self.word("steps") else "bdepth" if self.word("depth") else None
                if which is None:
                    raise Reject("bound needs steps or depth")
                self.i += 1
                self.take("<=")
                f[which] = self.expr()
            elif self.word("effects") and self.is_("{", 1):
                self.effects(f)
            else:
                break
        f["body"] = self.block()
        return f

    def effects(self, f):
        """effects { io, panic, diverge, leak, steps <= e, depth <= e }: a row
        lists what the function may do; what it leaves out is checked."""
        line = self.peek()[2]
        self.i += 1
        if f["effects"]:
            raise Reject(f"line {line}: a function has one effects clause")
        f["effects"], f["panic"], f["diverge"] = True, False, False
        self.take("{")
        seen = set()
        while not self.is_("}"):
            tk = self.peek()
            if self.word("steps") or self.word("depth"):
                self.i += 1
                self.take("<=")
                f["bsteps" if tk[1] == "steps" else "bdepth"] = self.expr()
            elif tk[1] in ("io", "panic", "diverge", "leak") and tk[0] == "id":
                if tk[1] in seen:
                    raise Reject(f"line {tk[2]}: effect {tk[1]} listed twice")
                seen.add(tk[1])
                self.i += 1
                if tk[1] in ("panic", "diverge"):
                    f[tk[1]] = True
            elif tk[0] == "id":
                self.i += 1      # a named effect (declared with `effect`): nothing for proofs
            else:
                raise Reject(f"line {tk[2]}: unknown effect {tk[1]!r}")
            if not self.is_("}"):
                self.take(",")
        self.take("}")

    def ty(self):
        tk = self.peek()
        self.i += 1
        if tk[1] in ("int", "i64", "bool") and tk[0] == "kw":
            return tk[1]
        if self.is_("str", -1):
            return "arr"
        if tk[0] == "id" and tk[1] in self.snames:
            return ("st", tk[1])
        if self.is_("{", -1):
            k = self.ty()
            if k not in ("int", "i64", "bool"):
                raise Reject(f"line {tk[2]}: a map or set key is int, i64 or bool, not {show_ty(k)}")
            if self.is_(":"):
                self.i += 1
                v = self.ty()
                self.take("}")
                return ("map", k, v)
            self.take("}")
            return ("set", k)
        if not self.is_("[", -1):
            raise Reject(f"line {tk[2]}: expected a type, found {tk[1]!r}")
        t = arr_of(self.ty())
        self.take("]")
        return t

    def block(self):
        self.take("{")
        out = []
        while not self.is_("}"):
            if self.peek()[0] == "end":
                raise Reject("unclosed {")
            s = self.stmt()
            if isinstance(s, list):
                out += s
            else:
                out.append(s)
        self.take("}")
        return out

    def stmt(self):
        k, t, line = self.peek()
        if self.is_("let"):
            self.i += 1
            name, ty = self.name(), None
            if self.is_(":"):
                self.i += 1
                ty = self.ty()
            self.take("=")
            e = self.expr()
            self.take(";")
            return ("let", line, name, ty, e)
        if self.is_("if"):
            return self.if_()
        if self.is_("for"):
            # for v in lo..hi { body }: the bounds are read once into v#lo and
            # v#hi, v runs from v#lo up to v#hi, one step per pass
            self.i += 1
            v = self.ident()
            self.take("in")
            lo = self.sum_()
            self.take("..")
            hi = self.sum_()
            invs, dec = [], None
            while self.is_("invariant") or self.is_("decreases"):
                kw = self.peek()[1]
                self.i += 1
                e = self.expr()
                if kw == "invariant":
                    invs.append(e)
                else:
                    dec = e
            body = self.block()
            a, b, x = ("var", line, v + "#lo"), ("var", line, v + "#hi"), ("var", line, v)
            if v in self.loopvars:
                head = [("set", line, v + "#lo", lo), ("set", line, v + "#hi", hi), ("set", line, v, a)]
            else:
                self.loopvars.add(v)
                head = [("let", line, v + "#lo", "int", lo), ("let", line, v + "#hi", "int", hi),
                        ("let", line, v, "int", a)]
            bound = ("bin", line, "&&", ("bin", line, "<=", a, x),
                     ("bin", line, "==>", ("bin", line, "<=", a, b), ("bin", line, "<=", x, b)))
            step = ("set", line, v, ("bin", line, "+", x, ("num", line, 1)))
            if dec is None:
                dec = ("bin", line, "-", b, x)
            return head + [("while", line, ("bin", line, "<", x, b), [bound] + invs, dec, body + [step])]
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
        if self.word("panic") and self.is_("(", 1) and self.peek(2)[0] == "str":
            self.i += 1
            self.take("(")
            if self.peek()[0] != "str":
                raise Reject(f"line {line}: panic takes a message in quotes")
            self.i += 1
            self.take(")")
            self.take(";")
            return ("panic", line)
        if k == "id" and t == "print_text" and self.is_("(", 1):
            self.i += 1
            e = self.expr()            # the parenthesized argument
            self.take(";")
            return ("print", line, e)
        if self.is_("print") and self.is_("(", 1):
            # print(e); or print(e1, e2, ...); (one line, separated by spaces): each value is evaluated in order
            self.i += 2
            es = [self.expr()]
            while self.is_(","):
                self.i += 1
                es.append(self.expr())
            self.take(")")
            self.take(";")
            return [("print", line, e) for e in es]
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
        if k == "id" and (self.is_("[", 1) or self.is_(".", 1)):
            save, path = self.i, []
            self.i += 1
            while self.is_("[") or self.is_("."):
                if self.take(self.peek()[1])[1] == ".":
                    path.append(self.ident())
                else:
                    path.append(self.expr())
                    self.take("]")
            if self.is_("="):
                self.i += 1
                e = self.expr()
                self.take(";")
                if len(path) == 1 and isinstance(path[0], tuple):
                    return ("seti", line, t, path[0], e)
                return ("setp", line, t, path, e)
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
        for o in ("==", "!=", "<=", ">=", "<", ">", "in"):
            if self.is_(o):
                line = self.take(o)[2]
                e = ("bin", line, o, e, self.neg() if self.is_("!") else self.sum_())   # a == !b
                if any(self.is_(x) for x in ("==", "!=", "<=", ">=", "<", ">", "in")):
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
        while self.is_("[") or self.is_("."):
            line = self.peek()[2]
            if self.take(self.peek()[1])[1] == ".":
                e = ("fld", line, e, self.ident())
                continue
            ix = self.expr()
            self.take("]")
            e = ("idx", line, e, ix)
        return e

    def atom(self):
        k, t, line = self.peek()
        if self.is_("if"):
            self.i += 1
            c = self.expr()
            if not self.word("then"):
                raise Reject(f"line {line}: expected then in an if-expression")
            self.i += 1
            a = self.expr()
            self.take("else")
            return ("cond", line, c, a, self.expr())
        if k == "num":
            self.i += 1
            return ("num", line, int(t))
        if k == "chr":
            self.i += 1
            cs = char_codes(t[1:-1])
            if len(cs) != 1:
                raise Reject(f"line {line}: a char literal holds one character")
            return ("num", line, cs[0])
        if k == "str":
            self.i += 1
            return ("arr", line, [("num", line, c) for c in char_codes(t[1:-1])])
        if k == "id" and t in self.snames and self.is_("{", 1):
            self.i += 2
            names, vals = [], []
            while not self.is_("}"):
                names.append(self.ident())
                self.take(":")
                vals.append(self.expr())
                if not self.is_("}"):
                    self.take(",")
            self.take("}")
            return ("slit", line, t, names, vals)
        if self.is_("true") or self.is_("false"):
            self.i += 1
            return ("tf", line, t == "true")
        if self.is_("result"):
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
        if self.is_("{"):
            # a map or set literal: {}, {k: v, ...} or {x, ...}
            self.i += 1
            if self.is_("}"):
                self.i += 1
                return ("coll", line, "empty", [], [])
            keys, vals = [], []
            kind = None
            while True:
                keys.append(self.expr())
                if kind is None:
                    kind = "map" if self.is_(":") else "set"
                if kind == "map":
                    self.take(":")
                    vals.append(self.expr())
                if not self.is_(","):
                    break
                self.i += 1
            self.take("}")
            return ("coll", line, kind, keys, vals)
        if k == "id" and t in self.builtins and self.is_("(", 1):
            self.i += 2
            args = []
            while not self.is_(")"):
                args.append(self.expr())
                if not self.is_(")"):
                    self.take(",")
            self.take(")")
            if len(args) != 2:
                raise Reject(f"line {line}: {t} takes two arguments")
            return (t, line, args[0], args[1])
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
        if isinstance(x, tuple) and len(x) > 1 and isinstance(x[1], int):
            yield x
        elif isinstance(x, list):
            for y in x:
                if isinstance(y, tuple) and y[0] not in STMT_TAGS:
                    yield y


STMT_TAGS = {"let", "set", "seti", "setp", "if", "while", "ret", "assert", "print", "do", "panic"}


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
        elif s[0] in ("seti", "setp"):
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
CONST = {"as", "const", "Array", "Int", "Bool", "true", "false", "-"}


class Arr(tuple):
    """An array value: (data term, length term), with its element type."""
    def __new__(cls, data, n, elem):
        a = tuple.__new__(cls, (data, n))
        a.elem = elem
        return a


class Rec(dict):
    """A struct value: field -> value, in declaration order."""
    def __init__(self, name, items):
        super().__init__(items)
        self.name = name


class Coll(tuple):
    """A map value (dom, size, vals) or a set value (dom, size), with its type:
    dom is an SMT-LIB array from the key sort to Bool, size an Int, vals an
    array from the key sort to the value's sort."""
    def __new__(cls, parts, ty):
        c = tuple.__new__(cls, parts)
        c.ty = ty
        return c


def ksort(ty):
    return "Bool" if ty[1] == "bool" else "Int"


class State:
    def __init__(self, env, facts, guards=(), bound=(), types=None):
        self.env, self.facts, self.guards, self.bound = env, facts, list(guards), list(bound)
        self.types = types              # the names' types; None means the function being checked

    def fork(self):
        return State(dict(self.env), list(self.facts), self.guards, self.bound, self.types)

    def know(self, t):
        if self.bound:
            raise Reject("internal: a fact inside a quantifier")
        self.facts.append(IMP(self.guards, t))


class VCGen:
    """Forward symbolic execution of one function into SMT-LIB obligations."""

    def __init__(self, fns, f):
        self.fns, self.f = fns, f
        self.structs = getattr(fns, "structs", {})
        self.n = 0
        self.sorts = {}
        self.dts = {}          # datatype name -> (declaration, datatypes it uses)
        self.vcs = []          # (kind, line, facts, goal)
        self.types = self.var_types()
        self.dec0 = self.depth0 = None
        self._what = "contract is well-defined"
        self.pdefs = {}        # recursive pure functions: name -> [declaration, axiom or None]
        self.own = set()       # checking a recursive definition: its group (calls must go down, no axioms)

    # names
    def fresh(self, base, ty):
        self.n += 1
        return self.leaf(base, ty, self.n)

    def leaf(self, base, ty, n):
        if is_arr(ty):
            a, ln = f"{base}!{n}", f"{base}#len!{n}"
            self.sorts[a], self.sorts[ln] = f"(Array Int {self.sort(elem_of(ty))})", "Int"
            return Arr(a, ln, elem_of(ty))
        if is_st(ty):
            return Rec(ty[1], [(f, self.leaf(f"{base}#{f}", ft, n)) for f, ft in self.sdef(ty[1])])
        if is_coll(ty):
            parts = [f"{base}#dom!{n}", f"{base}#size!{n}"] + ([f"{base}#vals!{n}"] if ty[0] == "map" else [])
            for x, srt in zip(parts, self.leaf_sorts(ty)):
                self.sorts[x] = srt
            return Coll(parts, ty)
        name = f"{base}!{n}"
        self.sorts[name] = "Bool" if ty == "bool" else "Int"
        return name

    def given(self, st, ty, v):
        """What every value of type ty satisfies: arrays have a length >= 0
        and i64 values are in range, all the way down."""
        for x in self.facts_of(v, ty, 0):
            st.know(x)

    def facts_of(self, v, ty, depth):
        if ty == "i64":
            return [in_i64(v)]
        if is_arr(ty):
            q = self.elem_facts(v, depth)
            return [f"(<= 0 {v[1]})"] + ([q] if q else [])
        if is_st(ty):
            return [x for f, ft in self.sdef(ty[1]) for x in self.facts_of(v[f], ft, depth)]
        if is_coll(ty):
            out = [f"(<= 0 {v[1]})"]
            if ty[0] == "map":
                k = f"k?m{depth}"
                body = AND(self.facts_of(self.unpack(f"(select {v[2]} {k})", ty[2]), ty[2], depth + 1))
                if body != "true":
                    out.append(f"(forall (({k} {ksort(ty)})) (=> (select {v[0]} {k}) {body}))")
            return out
        return []

    def elem_facts(self, a, depth):
        """The facts of array a's elements, or None if they have none."""
        k = f"k?d{depth}"
        body = AND(self.facts_of(self.unpack(f"(select {a[0]} {k})", a.elem), a.elem, depth + 1))
        if body == "true":
            return None
        return f"(forall (({k} Int)) (=> (and (<= 0 {k}) (< {k} {a[1]})) {body}))"

    # structs, and the SMT-LIB datatypes that pack an array or a struct stored inside another value
    def sdef(self, name, line=0):
        if name not in self.structs:
            raise Reject(f"line {line}: unknown struct {name}")
        return self.structs[name]

    def field_ty(self, ty, name, line):
        if is_st(ty):
            for f, ft in self.sdef(ty[1], line):
                if f == name:
                    return ft
        raise Reject(f"line {line}: a {show_ty(ty)} has no field {name}")

    def shape(self, ty):
        if is_arr(ty):
            return f"[{self.shape(elem_of(ty))}]"
        if is_st(ty):
            return ty[1] + "{" + ",".join(f"{f}:{self.shape(ft)}" for f, ft in self.sdef(ty[1])) + "}"
        if is_coll(ty):
            return "{" + ksort(ty) + (f":{self.shape(ty[2])}" if ty[0] == "map" else "") + "}"
        return "Bool" if ty == "bool" else "Int"

    def sort(self, ty):
        """The SMT-LIB sort of a value of type ty stored inside another value."""
        if ty == "bool":
            return "Bool"
        return self.dt(ty) if packs(ty) else "Int"

    def dt(self, ty):
        pre = "yA_" if is_arr(ty) else {"map": "yM_", "set": "yT_"}[ty[0]] if is_coll(ty) else f"yS_{ty[1]}_"
        name = pre + sha256(self.shape(ty))[:8]
        if name not in self.dts:
            parts = ([elem_of(ty)] if is_arr(ty) else ty[2:] if is_coll(ty) else [ft for _, ft in self.sdef(ty[1])])
            deps = sorted({self.dt(x) for x in parts if packs(x)})
            if is_arr(ty):
                fields = [("data", f"(Array Int {self.sort(elem_of(ty))})"), ("len", "Int")]
            elif is_coll(ty):
                fields = list(zip(("dom", "size", "vals"), self.leaf_sorts(ty)))
            else:
                fields = [(f, self.sort(ft)) for f, ft in self.sdef(ty[1])]
            acc = " ".join(f"({name}_{f} {s})" for f, s in fields)
            self.dts[name] = (f"(declare-datatypes (({name} 0)) (((mk_{name} {acc}))))", deps)
        return name

    def default(self, ty):
        """Some value of type ty, for the unused contents of an empty array."""
        if is_arr(ty):
            return f"(mk_{self.dt(ty)} ((as const (Array Int {self.sort(elem_of(ty))})) {self.default(elem_of(ty))}) 0)"
        if is_st(ty):
            return f"(mk_{self.dt(ty)} {' '.join(self.default(ft) for _, ft in self.sdef(ty[1]))})"
        if is_coll(ty):
            return f"(mk_{self.dt(ty)} {' '.join(self.empty(ty))})"
        return "false" if ty == "bool" else "0"

    def empty(self, ty):
        """The empty map or set of type ty: no keys, size 0, every value a default."""
        parts = [f"((as const (Array {ksort(ty)} Bool)) false)", "0"]
        if ty[0] == "map":
            parts.append(f"((as const (Array {ksort(ty)} {self.sort(ty[2])})) {self.default(ty[2])})")
        return Coll(parts, ty)

    def insert(self, c, k, v=None):
        """c with key k present (and mapped to the packed value v, for a map)."""
        d, z = c[0], c[1]
        parts = [f"(store {d} {k} true)", f"(+ {z} (ite (select {d} {k}) 0 1))"]
        if c.ty[0] == "map":
            parts.append(f"(store {c[2]} {k} {v})")
        return Coll(parts, c.ty)

    def delete(self, c, k):
        """c without key k; the values are kept, as nothing reads them."""
        d, z = c[0], c[1]
        return Coll([f"(store {d} {k} false)", f"(- {z} (ite (select {d} {k}) 1 0))"] + list(c[2:]), c.ty)

    def key(self, e, cty, st, mode, line, extra=None):
        """The key e, for a map or set of type cty."""
        k = self.sc(self.ev(e, st, mode, None, extra), line)
        self.scalar_ok(e, cty[1], st, extra, line, "key")
        return k

    def scalar_ok(self, e, ty, st, extra, line, what):
        """A bool where ty is bool, a number where ty is a number."""
        if ty in ("int", "i64", "bool") and (self.ty(e, st.types, extra) == "bool") != (ty == "bool"):
            raise Reject(f"line {line}: the {what} here must be a {ty}")

    def pack(self, v, ty, line):
        v = self.fit(v, ty, line)
        if is_arr(ty):
            return f"(mk_{self.dt(ty)} {v[0]} {v[1]})"
        if is_st(ty):
            return f"(mk_{self.dt(ty)} {' '.join(self.pack(v[f], ft, line) for f, ft in self.sdef(ty[1]))})"
        if is_coll(ty):
            return f"(mk_{self.dt(ty)} {' '.join(v)})"
        return v

    def unpack(self, t, ty):
        if is_arr(ty):
            n = self.dt(ty)
            return Arr(f"({n}_data {t})", f"({n}_len {t})", elem_of(ty))
        if is_st(ty):
            n = self.dt(ty)
            return Rec(ty[1], [(f, self.unpack(f"({n}_{f} {t})", ft)) for f, ft in self.sdef(ty[1])])
        if is_coll(ty):
            n = self.dt(ty)
            return Coll([f"({n}_{f} {t})" for f in ("dom", "size", "vals")[:len(ty)]], ty)
        return t

    def fit(self, v, ty, line):
        """v, checked to be a value of type ty."""
        if is_arr(ty):
            if not isinstance(v, Arr) or v.elem != elem_of(ty):
                raise Reject(f"line {line}: expected a {show_ty(ty)} here")
            return v
        if is_st(ty):
            if not isinstance(v, Rec) or v.name != ty[1]:
                raise Reject(f"line {line}: expected a {ty[1]} here")
            return v
        if is_coll(ty):
            if not isinstance(v, Coll) or v.ty != ty:
                raise Reject(f"line {line}: expected a {show_ty(ty)} here")
            return v
        if ty != "void" and not isinstance(v, str):
            raise Reject(f"line {line}: expected a {show_ty(ty)} here")
        return v

    def sc(self, v, line):
        """v, checked to be a number or a bool."""
        if not isinstance(v, str):
            raise Reject(f"line {line}: expected a number or a bool here")
        return v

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
                if e[2] == "steps":
                    return "int"
                raise Reject(f"line {e[1]}: unknown name {e[2]}")
            return t[e[2]]
        if tag == "result":
            return t.get("$result", self.f["ret"])
        if tag in ("steps", "len"):
            return "int"
        if tag == "idx":
            a = self.ty(e[2], t, extra)
            if is_coll(a):
                if a[0] == "set":
                    raise Reject(f"line {e[1]}: a set can't be indexed; ask k in s")
                return a[2]
            return elem_of(a) if is_arr(a) else "int"
        if tag == "coll":
            if e[2] == "empty":
                return ("set", "int")
            k = self.join(e[3], t, extra, e[1], "keys")
            if k not in ("int", "i64", "bool"):
                raise Reject(f"line {e[1]}: a map or set key is int, i64 or bool, not {show_ty(k)}")
            return ("set", k) if e[2] == "set" else ("map", k, self.join(e[4], t, extra, e[1], "values"))
        if tag == "push":
            a = self.ty(e[2], t, extra)
            if not is_arr(a):
                raise Reject(f"line {e[1]}: push takes an array first")
            return a
        if tag in ("add", "remove"):
            c = self.ty(e[2], t, extra)
            if not is_coll(c) or (tag == "add" and c[0] != "set"):
                raise Reject(f"line {e[1]}: {tag} takes a {'set' if tag == 'add' else 'map or set'} first")
            return c
        if tag == "fld":
            return self.field_ty(self.ty(e[2], t, extra), e[3], e[1])
        if tag == "slit":
            return ("st", e[2])
        if tag == "cond":
            a, b = self.ty(e[3], t, extra), self.ty(e[4], t, extra)
            if a == "lit":
                return b
            if b == "lit" or a == b:
                return a
            if "i64" in (a, b) and {a, b} <= {"i64", "int"}:
                return "i64"
            if is_arr(a) and is_arr(b):
                return b if e[3][0] == "arr" and not e[3][2] else a
            if is_coll(a) and is_coll(b):
                return b if e[3][:3] == ("coll", e[3][1], "empty") else a
            raise Reject(f"line {e[1]}: the branches of an if-expression differ in type")
        if tag == "un":
            return self.ty(e[3], t, extra)
        if tag == "bin":
            if e[2] in ("&&", "||", "==>", "==", "!=", "<", "<=", ">", ">=", "in"):
                return "bool"
            a, b = self.ty(e[3], t, extra), self.ty(e[4], t, extra)
            return "i64" if "i64" in (a, b) else "int"
        if tag == "call":
            if e[2] not in self.fns:
                raise Reject(f"line {e[1]}: unknown function {e[2]}")
            return self.fns[e[2]]["ret"]
        if tag == "rep":
            return arr_of(self.ty(e[2], t, extra))
        if tag == "arr":
            ts = [self.ty(x, t, extra) for x in e[2]]
            if all(x in ("lit", "int", "i64") for x in ts):
                return arr_of("i64" if "i64" in ts else "int")
            return arr_of(ts[0])
        raise Reject(f"line {e[1]}: no type for {tag}")

    def join(self, es, t, extra, line, what):
        """The one type of the keys or the values of a map or set literal."""
        def empty(x):
            return (x[0] == "arr" and not x[2]) or x[:3] == ("coll", x[1], "empty")
        ts = [self.ty(x, t, extra) for x in es if not empty(x)] or [self.ty(es[0], t, extra)]
        ts = ["int" if x == "lit" else x for x in ts]
        if all(x in ("int", "i64") for x in ts):
            return "i64" if "i64" in ts else "int"
        if all(x == ts[0] for x in ts):
            return ts[0]
        raise Reject(f"line {line}: the {what} of a map or set literal differ in type")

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

    def run_pure(self):
        """A recursive pure definition: for every input that meets its requires,
        its measure and body are well-defined, and every call within its
        group meets the callee's requires and makes the measure go down
        while it stays >= 0. Its own group's axioms are not assumed."""
        f = self.f
        self.own = set(f["group"])
        st = State({}, [])
        for p, ty in f["params"]:
            v = self.fresh(p, ty)
            st.env[p] = v
            self.given(st, ty, v)
        for line, r in f["requires"]:
            st.know(self.sc(self.ev(r, st, CHECK, "requires is well-defined"), line))
        self.dec0 = self.sc(self.ev(f["dec"], st, CHECK, "decreases is well-defined"), f["line"])
        self._what = "definition is well-defined"
        self.fit(self.val(f["pure"], st, CHECK, f["ret"]), f["ret"], f["line"])
        return self.vcs

    def run(self):
        f = self.f
        if f["claim"] == "pure":
            return self.run_pure()
        st = State({}, [])
        self.entry = {}
        for p, ty in f["params"]:
            v = self.fresh(p, ty)
            st.env[p] = self.entry[p] = v
            self.given(st, ty, v)
        st.env["$steps"] = "0"
        for line, r in f["requires"]:
            st.know(self.sc(self.ev(r, st, CHECK, "requires is well-defined"), line))
        if f["dec"] is not None:
            self.dec0 = self.sc(self.ev(f["dec"], st, CHECK, "decreases is well-defined"), f["line"])
        if f["bdepth"] is not None:
            self.depth0 = self.sc(self.ev(f["bdepth"], st, CHECK, "bound is well-defined"), f["line"])
            self.must(st, f"(>= {self.depth0} 1)", "depth bound covers this frame", f["line"])
        self.go(list(f["body"]), st)
        return self.vcs

    def go(self, stmts, st):
        for i, s in enumerate(stmts):
            rest, tag, line = stmts[i + 1:], s[0], s[1]
            if tag == "if":
                c = self.sc(self.ev(s[2], st, CODE), line)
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
                    self.must(st, self.sc(self.ev(inv, st, CHECK, "invariant is well-defined"), loop[1]),
                              "loop invariant is preserved", loop[1])
                if loop[4] is not None:
                    m1 = self.sc(self.ev(loop[4], st, CHECK, "measure is well-defined"), loop[1])
                    self.must(st, f"(< {m1} {m0})", "loop measure goes down", loop[1])
                return
            if tag == "ret":
                v = None if s[2] is None else self.val(s[2], st, CODE, self.f["ret"])
                self.ensures(st, v)
                return
            if tag in ("let", "set"):
                st.env[s[2]] = self.val(s[3 if tag == "set" else 4], st, CODE, self.types.get(s[2], "int"))
            elif tag == "seti" and isinstance(st.env.get(s[2]), Coll):
                # m[k] = v: insert or overwrite, no runtime check
                c = st.env[s[2]]
                if c.ty[0] != "map":
                    raise Reject(f"line {line}: a set can't be written by key; use add(s, x)")
                k = self.key(s[3], c.ty, st, CODE, line)
                self.scalar_ok(s[4], c.ty[2], st, None, line, "value")
                st.env[s[2]] = self.insert(c, k, self.pack(self.val(s[4], st, CODE, c.ty[2]), c.ty[2], line))
            elif tag == "seti":
                a = st.env.get(s[2])
                if not isinstance(a, Arr):
                    raise Reject(f"line {line}: {s[2]} is not an array")
                ix = self.sc(self.ev(s[3], st, CODE), line)
                self.runtime(st, f"(and (<= 0 {ix}) (< {ix} {a[1]}))", "index in bounds", line)
                v = self.pack(self.val(s[4], st, CODE, a.elem), a.elem, line)
                a = Arr(f"(store {a[0]} {ix} {v})", a[1], a.elem)
                st.env[s[2]] = a if a.elem == "int" else self.small(a, st)
            elif tag == "setp":
                self.set_path(s, st)
            elif tag == "assert":
                g = self.sc(self.ev(s[2], st, CHECK, "assert is well-defined"), line)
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

    def set_path(self, s, st):
        """x.f = e, x[i].f = e, g[i][j] = e, ...: every index is a runtime bounds
        check on the array at that step; x gets a new value with that part replaced."""
        _, line, x, path, rhs = s
        if x not in st.env:
            raise Reject(f"line {line}: {x} has no value here")
        cur, steps = st.env[x], []
        for j, p in enumerate(path):
            if isinstance(p, str):
                if not isinstance(cur, Rec) or p not in cur:
                    raise Reject(f"line {line}: no field {p} here")
                steps.append(p)
                cur = cur[p]
            elif isinstance(cur, Coll):
                # a map step: the last one inserts; one in the middle reads, so the key must be there
                if cur.ty[0] != "map":
                    raise Reject(f"line {line}: a set can't be indexed; use add(s, x)")
                k = self.key(p, cur.ty, st, CODE, line)
                if j < len(path) - 1:
                    self.runtime(st, f"(select {cur[0]} {k})", "key in map", line)
                else:
                    self.scalar_ok(rhs, cur.ty[2], st, None, line, "value")
                steps.append(("key", k))
                cur = self.unpack(f"(select {cur[2]} {k})", cur.ty[2])
            else:
                if not isinstance(cur, Arr):
                    raise Reject(f"line {line}: only arrays can be indexed")
                ix = self.sc(self.ev(p, st, CODE), line)
                self.runtime(st, f"(and (<= 0 {ix}) (< {ix} {cur[1]}))", "index in bounds", line)
                steps.append(("ix", ix))
                cur = self.unpack(f"(select {cur[0]} {ix})", cur.elem)
        st.env[x] = self.small(self.put(st.env[x], steps, lambda t: self.val(rhs, st, CODE, t), st, line), st)

    def small(self, v, st):
        """v, with the data of each array in it that has grown long after
        writes named by a fresh symbol equal to it, so terms stay small."""
        if isinstance(v, Rec):
            return Rec(v.name, [(f, self.small(x, st)) for f, x in v.items()])
        if not isinstance(v, Arr) or len(v[0]) <= 2000:
            return v
        self.n += 1
        d, self.sorts[f"data!{self.n}"] = f"data!{self.n}", f"(Array Int {self.sort(v.elem)})"
        st.facts.append(f"(= {d} {v[0]})")
        return Arr(d, v[1], v.elem)

    def put(self, v, steps, new, st, line):
        if isinstance(steps[0], str):
            f, ft = steps[0], dict(self.sdef(v.name, line))[steps[0]]
            r = Rec(v.name, v.items())
            r[f] = new(ft) if len(steps) == 1 else self.put(v[f], steps[1:], new, st, line)
            return r
        if steps[0][0] == "key":
            k, vt = steps[0][1], v.ty[2]
            inner = new(vt) if len(steps) == 1 else self.put(self.unpack(f"(select {v[2]} {k})", vt),
                                                             steps[1:], new, st, line)
            return self.insert(v, k, self.pack(inner, vt, line))
        ix = steps[0][1]
        if len(steps) == 1:
            inner = new(v.elem)
        else:
            old = f"(select {v[0]} {ix})"
            if not re.fullmatch(r"[^\s()]+", v[0]):
                # name the old element, so the array's term is not copied once per field
                self.n += 1
                old, self.sorts[f"elem!{self.n}"] = f"elem!{self.n}", self.sort(v.elem)
                st.facts.append(f"(= {old} (select {v[0]} {ix}))")
            inner = self.put(self.unpack(old, v.elem), steps[1:], new, st, line)
        return Arr(f"(store {v[0]} {ix} {self.pack(inner, v.elem, line)})", v[1], v.elem)

    def ensures(self, st, v):
        es = st.fork()
        es.env.update(self.entry)
        es.env["$result"] = v
        for line, e in self.f["ensures"]:
            self.must(es, self.sc(self.ev(e, es, CHECK, "ensures is well-defined"), line), "ensures", line)
        if self.f["bsteps"] is not None:
            b = self.sc(self.ev(self.f["bsteps"], es, CHECK, "bound is well-defined"), self.f["line"])
            self.must(es, f"(<= {es.env['$steps']} {b})", "steps bound", self.f["line"])

    def loop(self, s, rest, st):
        _, line, cond, invs, dec, body = s
        for inv in invs:
            self.must(st, self.sc(self.ev(inv, st, CHECK, "invariant is well-defined"), line),
                      "loop invariant holds on entry", line)
        head = st.fork()
        names, whole = assigned(body)
        for x in sorted(names):
            if x not in head.env:
                continue
            ty = self.types.get(x, "int")
            if is_arr(ty) and x not in whole:
                # written only through indexes: same length, any contents
                a = Arr(self.fresh(x, ty)[0], head.env[x][1], elem_of(ty))
                head.env[x] = a
                q = self.elem_facts(a, 0)
                if q:
                    head.know(q)
            elif is_st(ty) and x not in whole:
                # written only through fields: the fields never written keep their values
                written = {st_[3][0] for st_ in stmts_in(body) if st_[0] == "setp" and st_[2] == x}
                rec = Rec(ty[1], list(head.env[x].items()))
                for f in sorted(written):
                    ft = self.field_ty(ty, f, line)
                    v = self.fresh(f"{x}#{f}", ft)
                    rec[f] = v
                    self.given(head, ft, v)
                head.env[x] = rec
            else:
                v = self.fresh(x, ty)
                head.env[x] = v
                self.given(head, ty, v)
        s_in = head.env["$steps"]
        head.env["$steps"] = self.fresh("steps", "int")
        head.know(f"(>= {head.env['$steps']} {s_in})")
        for inv in invs:
            head.know(self.sc(self.ev(inv, head, ASSUME), line))
        c = self.sc(self.ev(cond, head, CODE), line)
        it = head.fork()
        it.know(c)
        m0 = None
        if dec is not None:
            m0 = self.sc(self.ev(dec, it, CHECK, "measure is well-defined"), line)
            self.must(it, f"(>= {m0} 0)", "loop measure is non-negative", line)
        it.env["$steps"] = f"(+ {it.env['$steps']} 1)"
        self.go(list(body) + [("loopend", line, s, m0)], it)
        out = head.fork()
        out.know(f"(not {c})")
        self.go(rest, out)

    # expressions
    def ite(self, c, a, b, line):
        if isinstance(a, Arr) and isinstance(b, Arr) and a.elem == b.elem:
            return Arr(f"(ite {c} {a[0]} {b[0]})", f"(ite {c} {a[1]} {b[1]})", a.elem)
        if isinstance(a, Rec) and isinstance(b, Rec) and a.name == b.name:
            return Rec(a.name, [(f, self.ite(c, a[f], b[f], line)) for f in a])
        if isinstance(a, Coll) and isinstance(b, Coll) and a.ty == b.ty:
            return Coll([f"(ite {c} {x} {y})" for x, y in zip(a, b)], a.ty)
        if isinstance(a, str) and isinstance(b, str):
            return f"(ite {c} {a} {b})"
        raise Reject(f"line {line}: the branches of an if-expression differ in shape")

    def val(self, e, st, mode, ty, extra=None):
        """Evaluate e where a value of type ty is expected: an array literal
        takes its element type from ty, so [] and [1, 2] fit any array type."""
        if is_arr(ty) and e[0] in ("arr", "rep"):
            return self.arrlit(e, ty, st, mode, extra)
        if is_coll(ty) and e[0] == "coll":
            return self.colllit(e, ty, st, mode, extra)
        if is_coll(ty) and e[0] in ("add", "remove"):
            return self.fit(self.addrem(e, st, mode, extra, ty), ty, e[1])
        if is_arr(ty) and e[0] == "push":
            return self.fit(self.push(e, st, mode, extra, ty), ty, e[1])
        return self.fit(self.ev(e, st, mode, None, extra), ty, e[1])

    def arrlit(self, e, ty, st, mode, extra):
        el, line = elem_of(ty), e[1]
        if e[0] == "rep":
            v, n = self.val(e[2], st, mode, el, extra), self.sc(self.ev(e[3], st, mode, None, extra), line)
            self.safe(st, mode, f"(<= 0 {n})", "array length is non-negative", line)
            pv = self.pack(v, el, line)
            if (el == "int" and re.fullmatch(r"\(- [0-9]+\)|[0-9]+", pv)) or all(x in CONST or x.isdigit() or x.removeprefix("mk_") in self.dts
                                  for x in re.findall(r"[^\s()]+", pv)):
                return Arr(f"((as const (Array Int {self.sort(el)})) {pv})", n, el)
            # a constant array needs a constant element, so name the data and say what it holds
            if any(re.search(re.escape(b) + "(?![0-9])", pv) for b in st.bound):
                raise Reject(f"line {line}: [v; n] inside a quantifier needs a v that does not use its variable")
            a = self.fresh("rep", ty)
            st.facts.append(f"(forall ((k?r Int)) (= (select {a[0]} k?r) {pv}))")
            return Arr(a[0], n, el)
        t = f"((as const (Array Int {self.sort(el)})) {self.default(el)})"
        for j, x in enumerate(e[2]):
            t = f"(store {t} {j} {self.pack(self.val(x, st, mode, el, extra), el, line)})"
        return Arr(t, str(len(e[2])), el)

    def colllit(self, e, ty, st, mode, extra):
        """{}, {k: v, ...} or {x, ...} as a value of type ty: the keys inserted in order."""
        _, line, kind, keys, vals = e
        if kind != "empty" and kind != ty[0]:
            raise Reject(f"line {line}: a {kind} literal where a {show_ty(ty)} is expected")
        c = self.empty(ty)
        for j, k in enumerate(keys):
            k = self.key(k, ty, st, mode, line, extra)
            v = None
            if ty[0] == "map":
                self.scalar_ok(vals[j], ty[2], st, extra, line, "value")
                v = self.pack(self.val(vals[j], st, mode, ty[2], extra), ty[2], line)
            c = self.insert(c, k, v)
        return c

    def push(self, e, st, mode, extra, ty=None):
        """push(a, x): a with x stored at index len(a), length len(a) + 1."""
        line = e[1]
        a = self.ev(e[2], st, mode, None, extra) if ty is None else self.val(e[2], st, mode, ty, extra)
        if not isinstance(a, Arr):
            raise Reject(f"line {line}: push takes an array first")
        x = self.pack(self.val(e[3], st, mode, a.elem, extra), a.elem, line)
        return Arr(f"(store {a[0]} {a[1]} {x})", f"(+ {a[1]} 1)", a.elem)

    def addrem(self, e, st, mode, extra, ty=None):
        """add(s, x) and remove(c, k)."""
        tag, line = e[0], e[1]
        c = self.ev(e[2], st, mode, None, extra) if ty is None else self.val(e[2], st, mode, ty, extra)
        if not isinstance(c, Coll) or (tag == "add" and c.ty[0] != "set"):
            raise Reject(f"line {line}: {tag} takes a {'set' if tag == 'add' else 'map or set'} first")
        k = self.key(e[3], c.ty, st, mode, line, extra)
        return self.insert(c, k) if tag == "add" else self.delete(c, k)

    def ev(self, e, st, mode, what=None, extra=None):
        """Evaluate e to an SMT-LIB term (an Arr for an array, a Rec for a struct).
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
                if e[2] == "steps" and "$steps" in st.env:
                    return st.env["$steps"]         # the ghost step counter
                raise Reject(f"line {line}: {e[2]} has no value here")
            return st.env[e[2]]
        if tag == "result":
            if st.env.get("$result") is None:
                raise Reject(f"line {line}: result has no value here")
            return st.env["$result"]
        if tag == "steps":
            return st.env["$steps"]
        if tag == "un":
            a = self.sc(sub(e[3]), line)
            if e[2] == "!":
                return f"(not {a})"
            return self.machine(f"(- {a})", e, st, mode, extra)
        if tag == "bin":
            op = e[2]
            if op in ("&&", "||", "==>"):
                a = self.sc(sub(e[3]), line)
                st.guards.append(a if op != "||" else f"(not {a})")
                try:
                    b = self.sc(sub(e[4]), line)
                finally:
                    st.guards.pop()
                return f"({ {'&&': 'and', '||': 'or', '==>': '=>'}[op] } {a} {b})"
            if op == "in":
                k_e, c = e[3], sub(e[4])
                if not isinstance(c, Coll):
                    raise Reject(f"line {line}: in asks a map or a set")
                return f"(select {c[0]} {self.key(k_e, c.ty, st, mode, line, extra)})"
            a, b = sub(e[3]), sub(e[4])
            if isinstance(a, Coll) or isinstance(b, Coll):
                raise Reject(f"line {line}: maps and sets are not compared with {op}; ask about keys with in")
            if isinstance(a, tuple) or isinstance(b, tuple):
                raise Reject(f"line {line}: arrays are compared element by element")
            if op in ("==", "!=") and (isinstance(a, Rec) or isinstance(b, Rec)):
                eq = self.rec_eq(a, b, line)
                return eq if op == "==" else f"(not {eq})"
            a, b = self.sc(a, line), self.sc(b, line)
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
            a = sub(e[2])
            if isinstance(a, Coll):
                if a.ty[0] != "map":
                    raise Reject(f"line {line}: a set can't be indexed; ask k in s")
                k = self.key(e[3], a.ty, st, mode, line, extra)
                self.safe(st, mode, f"(select {a[0]} {k})", "key in map", line)
                return self.unpack(f"(select {a[2]} {k})", a.ty[2])
            i = sub(e[3])
            if not isinstance(a, Arr):
                raise Reject(f"line {line}: only arrays can be indexed")
            i = self.sc(i, line)
            self.safe(st, mode, f"(and (<= 0 {i}) (< {i} {a[1]}))", "index in bounds", line)
            return self.unpack(f"(select {a[0]} {i})", a.elem)
        if tag == "cond":
            ty = self.ty(e, st.types, extra)
            c = self.sc(sub(e[2]), line)
            st.guards.append(c)
            try:
                a = self.val(e[3], st, mode, ty, extra)
            finally:
                st.guards.pop()
            st.guards.append(f"(not {c})")
            try:
                b = self.val(e[4], st, mode, ty, extra)
            finally:
                st.guards.pop()
            return self.ite(c, a, b, line)
        if tag == "fld":
            r = sub(e[2])
            if not isinstance(r, Rec) or e[3] not in r:
                raise Reject(f"line {line}: no field {e[3]} here")
            return r[e[3]]
        if tag == "slit":
            _, _, name, names, vals = e
            want, got = dict(self.sdef(name, line)), {}
            for f, x in zip(names, vals):
                if f not in want or f in got:
                    raise Reject(f"line {line}: field {f} of {name} is unknown or given twice")
                got[f] = self.val(x, st, mode, want[f], extra)
            if len(got) != len(want):
                raise Reject(f"line {line}: {name} needs a value for every field")
            return Rec(name, [(f, got[f]) for f in want])
        if tag == "len":
            a = sub(e[2])
            if not isinstance(a, tuple):
                raise Reject(f"line {line}: len takes an array")
            return a[1]
        if tag == "q":
            # nested quantifiers of one kind become one quantifier over all
            # their variables: the same formula, which cvc5 handles better
            kind = e[2]
            ks, rngs, cur, inner, ex = [], [], e, st, set(extra or set())
            while True:
                _, qline, _, v, lo_e, hi_e, body = cur
                m = mode if not ks else (CHECK if mode == CODE else mode)
                lo = self.sc(self.ev(lo_e, inner, m, None, ex or None), qline)
                hi = self.sc(self.ev(hi_e, inner, m, None, ex or None), qline)
                self.n += 1
                k = f"{v}?{self.n}"
                rng = f"(and (<= {lo} {k}) (< {k} {hi}))"
                inner = State(dict(inner.env), st.facts, inner.guards + [rng], inner.bound + [k], st.types)
                inner.env[v] = k
                ex = ex | {v}
                ks.append(k)
                rngs.append(rng)
                if not (body[0] == "q" and body[2] == kind):
                    break
                cur = body
            b = self.sc(self.ev(body, inner, CHECK if mode == CODE else mode, None, ex), line)
            binders = " ".join(f"({k} Int)" for k in ks)
            r = rngs[0] if len(rngs) == 1 else f"(and {' '.join(rngs)})"
            if kind == "forall":
                return f"(forall ({binders}) (=> {r} {b}))"
            return f"(exists ({binders}) (and {r} {b}))"
        if tag in ("arr", "rep"):
            return self.arrlit(e, self.ty(e, st.types, extra), st, mode, extra)
        if tag == "coll":
            return self.colllit(e, self.ty(e, st.types, extra), st, mode, extra)
        if tag in ("add", "remove"):
            return self.addrem(e, st, mode, extra)
        if tag == "push":
            return self.push(e, st, mode, extra)
        if tag == "call":
            return self.call(e, st, mode, extra)
        raise Reject(f"line {line}: cannot verify {tag}")

    # recursive pure functions: a function symbol each, with a definitional axiom
    def leaves(self, v):
        if isinstance(v, Arr):
            return [v[0], v[1]]
        if isinstance(v, Rec):
            return [x for f in v for x in self.leaves(v[f])]
        if isinstance(v, Coll):
            return list(v)
        return [v]

    def leaf_sorts(self, ty):
        if is_arr(ty):
            return [f"(Array Int {self.sort(elem_of(ty))})", "Int"]
        if is_st(ty):
            return [x for _, ft in self.sdef(ty[1]) for x in self.leaf_sorts(ft)]
        if is_coll(ty):
            return [f"(Array {ksort(ty)} Bool)", "Int"] + ([f"(Array {ksort(ty)} {self.sort(ty[2])})"]
                                                          if ty[0] == "map" else [])
        return ["Bool" if ty == "bool" else "Int"]

    def from_leaves(self, ty, it):
        if is_arr(ty):
            return Arr(next(it), next(it), elem_of(ty))
        if is_st(ty):
            return Rec(ty[1], [(f, self.from_leaves(ft, it)) for f, ft in self.sdef(ty[1])])
        if is_coll(ty):
            return Coll([next(it) for _ in range(len(ty))], ty)
        return next(it)

    def papp(self, g, args, line):
        name = g["name"]
        if name not in self.pdefs:
            dom = [x for _, ty in g["params"] for x in self.leaf_sorts(ty)]
            self.pdefs[name] = [f"(declare-fun pf_{name} ({' '.join(dom)}) {self.sort(g['ret'])})", None]
            if name not in self.own:
                self.define(g, line)
        flat = [x for a in args for x in self.leaves(a)]
        return self.unpack(f"(pf_{name} {' '.join(flat)})" if flat else f"pf_{name}", g["ret"])

    def define(self, g, line):
        name, xs, env, guard = g["name"], [], {}, []
        for p, ty in g["params"]:
            names = [f"x?{name}?{p}?{k}" for k in range(len(self.leaf_sorts(ty)))]
            xs += list(zip(names, self.leaf_sorts(ty)))
            env[p] = self.from_leaves(ty, iter(names))
            guard += self.facts_of(env[p], ty, 0)
        ctypes = dict(g["params"], **{"$result": g["ret"]})
        facts = []
        for _, r in g["requires"]:
            guard.append(self.sc(self.ev(r, State(dict(env), facts, types=ctypes), ASSUME), line))
        body = self.val(g["pure"], State(dict(env), facts, types=ctypes), ASSUME, g["ret"])
        if facts:
            raise Reject(f"line {line}: recursive pure function {name} builds [v; n] with a v that is not constant")
        app = f"(pf_{name} {' '.join(n for n, _ in xs)})" if xs else f"pf_{name}"
        eq = IMP(guard, f"(= {app} {self.pack(body, g['ret'], line)})")
        self.pdefs[name][1] = (f"(forall ({' '.join(f'({n} {srt})' for n, srt in xs)}) (! {eq} :pattern ({app})))"
                               if xs else eq)

    def rec_eq(self, a, b, line):
        """== on structs: field by field, down to scalars."""
        if not (isinstance(a, Rec) and isinstance(b, Rec) and a.name == b.name):
            raise Reject(f"line {line}: == compares two values of the same struct")
        parts = []
        for f in a:
            if isinstance(a[f], Rec):
                parts.append(self.rec_eq(a[f], b[f], line))
            elif isinstance(a[f], tuple):
                raise Reject(f"line {line}: a struct with an array field is compared field by field")
            else:
                parts.append(f"(= {a[f]} {b[f]})")
        return AND(parts)

    def safe(self, st, mode, goal, kind, line):
        if mode == CODE:
            self.runtime(st, goal, kind, line)
        elif mode == CHECK:
            self.must(st, goal, f"{self._what}: {kind}", line)

    def machine(self, t, e, st, mode, extra):
        if mode == CODE and self.ty(e, st.types, extra) == "i64":
            self.runtime(st, in_i64(t), "no i64 overflow", e[1])
        return t

    def call(self, e, st, mode, extra):
        _, line, name, arg_es = e
        g = self.fns.get(name)
        if g is None or len(g["params"]) != len(arg_es):
            raise Reject(f"line {line}: bad call to {name}")
        args = [self.val(a, st, mode, ty, extra) for a, (_, ty) in zip(arg_es, g["params"])]
        cenv = dict(zip([p for p, _ in g["params"]], args))
        ctypes = dict(g["params"], **{"$result": g["ret"]})
        if g["claim"] == "pure":
            pre = None
            if g["requires"]:
                pre = AND([self.sc(self.ev(r, State(dict(cenv), [], types=ctypes), ASSUME), line)
                           for _, r in g["requires"]])
                if mode != ASSUME:
                    self.safe(st, mode, pre, f"precondition of '{name}'", line)
            if name in self.own:
                m = self.sc(self.ev(g["dec"], State(dict(cenv), [], types=ctypes), ASSUME), line)
                self.must(st, f"(and (>= {m} 0) (< {m} {self.dec0}))", "recursion measure goes down", line)
            if g.get("group"):
                t = self.papp(g, args, line)
            else:
                depth = getattr(self, "_inline", 0)
                if depth > 64:
                    raise Reject(f"pure function {name} expands forever")
                self._inline = depth + 1
                if mode == CODE:
                    self._what = f"'{name}' is well-defined"
                try:
                    guards = st.guards if pre is None else st.guards + [pre]
                    t = self.val(g["pure"], State(cenv, st.facts, guards, st.bound, ctypes),
                                 CHECK if mode == CODE else mode, g["ret"])
                finally:
                    self._inline = depth
            if mode == CODE and g["ret"] == "i64":
                # a pure body is mathematics; where code uses its i64 result, it must fit
                self.runtime(st, in_i64(t), "no i64 overflow", line)
            return t
        if mode != CODE:
            raise Reject(f"line {line}: a contract calls non-pure {name}")
        assume = lambda x: self.sc(self.ev(x, State(dict(cenv), [], types=ctypes), ASSUME), line)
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
            st.know(self.sc(self.ev(q, State(renv, [], types=ctypes), ASSUME), line))
        return r


SYM = re.compile(r"[A-Za-z_][A-Za-z0-9_#]*![0-9]+")


def smt_script(sorts, hyps, goal, dts=None, pdefs=None):
    body = "".join(f"(assert {h})\n" for h in hyps) + f"(assert (not {goal}))\n(check-sat)\n"
    # the recursive pure functions the VC mentions, and those their axioms mention
    used, todo = [], [body]
    while todo:
        t = todo.pop()
        for n in sorted(pdefs or ()):
            if n not in used and re.search(r"\bpf_" + re.escape(n) + r"\b", t):
                used.append(n)
                if pdefs[n][1]:
                    todo.append(pdefs[n][1])
    used.sort()
    pre = "".join(pdefs[n][0] + "\n" for n in used) + "".join(f"(assert {pdefs[n][1]})\n" for n in used if pdefs[n][1])
    text = pre + body
    used = sorted(set(SYM.findall(text)), key=lambda s: (int(s.rsplit("!", 1)[1]), s))
    decls = "".join(f"(declare-fun {quote(s)} () {sorts[s]})\n" for s in used)
    order = []

    def need(n):                    # a datatype after the datatypes it uses
        if n not in order:
            for d in dts[n][1]:
                need(d)
            order.append(n)
    for n in sorted(dts or ()):
        if n in decls or n in text:
            need(n)
    return "(set-logic ALL)\n" + "".join(dts[n][0] + "\n" for n in order) + decls + quote_all(text, used)


def quote(s):
    return "|" + s + "|"


def quote_all(text, used):
    if not used:
        return text
    pat = re.compile("|".join(re.escape(s) for s in sorted(used, key=len, reverse=True)) + r"(?![0-9])")
    return pat.sub(lambda m: quote(m.group()), text)


def pure_calls(fns, f):
    out = set()
    for e in [f["pure"], f["dec"]] + [r for _, r in f["requires"]]:
        for x in sub_exprs(e) if e is not None else ():
            if x[0] == "call":
                if x[2] not in fns:
                    raise Reject(f"line {x[1]}: unknown function {x[2]}")
                if fns[x[2]]["claim"] != "pure":
                    raise Reject(f"line {x[1]}: pure function {f['name']} calls non-pure {x[2]}")
                out.add(x[2])
    return out


def checked(fns, f):
    """Functions whose VCs the checker derives: proved ones, and recursive pure definitions."""
    return f["claim"] == "proved" or bool(f.get("group"))


def parse_program(src):
    fns = Parse(src).program()
    graph = {n: pure_calls(fns, f) for n, f in fns.items() if f["claim"] == "pure"}

    def reaches(a, b):
        seen, todo = set(), [a]
        while todo:
            for c in graph.get(todo.pop(), ()):
                if c == b:
                    return True
                if c not in seen:
                    seen.add(c)
                    todo.append(c)
        return False
    for n, f in fns.items():
        if f["claim"] == "pure":
            f["group"] = sorted(m for m in graph if (m == n and reaches(n, n)) or (m != n and reaches(n, m) and reaches(m, n)))
            if f["group"] and f["dec"] is None:
                raise Reject(f"line {f['line']}: recursive pure fn {n} needs decreases")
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
        text = smt_script(g.sorts, hyps, goal, g.dts, g.pdefs)
        out.append({"kind": kind, "line": line, "smt": text, "sha256": sha256(text)})
    return out


def all_vcs(src):
    fns = parse_program(src)
    return {n: function_vcs(fns, n) for n, f in fns.items() if checked(fns, f)}


def assumptions(fns, name):
    return sorted(c for c in reach(fns, name) if fns[c]["claim"] == "trusted")


def read(path):
    with open(path) as fh:
        return fh.read()


USE_LINE = re.compile(r'^[ \t]*use[ \t]+"([^"\n]+)"[ \t]*;[ \t]*(//[^\n]*)?$', re.M)


def read_module(path):
    """A module and every file it `use`s, as one text: the main file with each `use` line turned into a comment,
    then each used file (once, depth first, after a marker line). This checker reads the files itself rather
    than taking the combined text from yorc."""
    seen, order = set(), []

    def visit(p):
        ap = os.path.abspath(p)
        if ap in seen:
            return
        seen.add(ap)
        text = read(ap)
        order.append((ap, text))
        for m in USE_LINE.finditer(text):
            visit(os.path.join(os.path.dirname(ap), m.group(1)))

    visit(path)
    out = []
    for k, (ap, text) in enumerate(order):
        body = USE_LINE.sub(lambda m: "// " + m.group(0).strip(), text)
        if not body.endswith("\n"):
            body += "\n"
        if k:
            out.append("// ---- yor: from " + os.path.basename(ap) + " ----\n")
        out.append(body)
    return "".join(out)


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


# ------------------------------------------------------------------ closing VCs

CVC5_SCRIPT = r"""
import sys, json, cvc5
def ask(text, exp, limit):
    tm = cvc5.TermManager(); s = cvc5.Solver(tm); s.setOption("tlimit-per", str(limit))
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
    # constant arrays need the extended array solver; other array VCs sometimes too.
    # Without arrays at all it only slows things down, so it isn't tried there.
    first = "as const" in text or "lambda" in text
    full = int(sys.argv[1])
    # the retry with the other array solver gets a short limit: when it helps, it helps fast
    for exp, limit in (((first, full),) if "Array" not in text else ((first, full), (not first, min(full, 3000)))):
        try:
            ans = ask(text, exp, limit)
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


_Z3_ANSWER = z3_answer


def z3_answers(texts, timeout_ms):
    """z3's answer on each text, a few z3 processes at a time."""
    z3 = shutil.which("z3")
    if not z3:
        return ["missing"] * len(texts)
    k = max(1, min(4, os.cpu_count() or 1))
    out = [None] * len(texts)
    for j in range(0, len(texts), k):
        batch = []
        for i in range(j, min(j + k, len(texts))):
            p = subprocess.Popen([z3, "-in", "-smt2", f"-t:{timeout_ms}"], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            p.stdin.write(texts[i])
            p.stdin.close()
            batch.append((i, p))
        for i, p in batch:
            try:
                p.wait(timeout=60)
                words = p.stdout.read().split()
            except subprocess.TimeoutExpired:
                p.kill()
                words = []
            out[i] = words[-1] if words and words[-1] in ("sat", "unsat", "unknown") else "error"
    return out


def cvc5_answers(texts, timeout_ms):
    """cvc5's answer on each text, from a few separate Python processes run at
    once (the answers are independent)."""
    if not texts:
        return []
    k = max(1, min(4, os.cpu_count() or 1, len(texts)))
    chunks = [list(range(j, len(texts), k)) for j in range(k)]
    procs = []
    for c in chunks:
        p = subprocess.Popen([sys.executable, "-I", "-c", CVC5_SCRIPT, str(timeout_ms)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        p.stdin.write(json.dumps([texts[i] for i in c]))     # every process gets its work before any is awaited
        p.stdin.close()
        procs.append((c, p))
    out = [None] * len(texts)
    for c, p in procs:
        err = ""
        try:
            p.wait(timeout=60 + len(c) * 2 * timeout_ms // 1000)
            o = p.stdout.read()
        except subprocess.TimeoutExpired:
            p.kill()
            o = ""
        words = o.split()
        if p.returncode != 0 or len(words) != len(c):
            words = ["missing" if "No module named" in err else "error"] * len(c)
        for i, a in zip(c, words):
            out[i] = a
    return out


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
    # schedule only: VCs the certificate says cvc5 found hard go first, so cvc5_answers
    # spreads them evenly over its processes (the answers themselves are re-derived here)
    hard = [i for i in need if (given.get(vcs[i]["sha256"]) or {}).get("cvc5") not in ("sat", "unsat")]
    need = hard + [i for i in need if i not in hard]
    answers = cvc5_answers([vcs[i]["smt"] for i in need], timeout_ms)
    zs = z3_answers([vcs[i]["smt"] for i in need], timeout_ms) if z3_answer is _Z3_ANSWER else \
        [z3_answer(vcs[i]["smt"], timeout_ms) for i in need]
    for i, a, z in zip(need, answers, zs):
        out[i]["z3"], out[i]["cvc5"] = z, a
    # z3 proved it and cvc5 could not decide (it did not find a counterexample):
    # closed, but reported, so yor done lists it for a human to look at
    return [("proof" if d.get("proof") == "valid" else
             "solvers" if d.get("z3") == "unsat" and d.get("cvc5") == "unsat" else
             "z3only" if d.get("z3") == "unsat" and d.get("cvc5") in ("unknown", "error") else "open", d)
            for d in out]


def check(src_path, cert_path, require_proofs=False, timeout_ms=10000):
    try:
        src = read_module(src_path)
    except OSError as ex:
        return False, {"checker": VERSION, "file": os.path.basename(src_path), "problems": [f"can't read the module: {ex}"],
                       "functions": {}}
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
        if not checked(fns, f):
            continue
        rec = {"vcs": 0, "proof": 0, "solvers": 0, "proof_holey": 0, "open": [], "z3_only": [],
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
            elif how == "z3only":
                rec["z3_only"].append(f"{v['kind']} (line {v['line']})")
            else:
                rec[how] += 1
        if require_proofs and (rec["solvers"] or rec["z3_only"]):
            rec["open"].append(f"{rec['solvers'] + len(rec['z3_only'])} VCs have no fully checked proof "
                               f"(proofs were required)")
        rec["ok"] = not rec["open"]
        result["functions"][name] = rec
    ok = not result["problems"] and all(r["ok"] for r in result["functions"].values())
    result["ok"] = ok
    return ok, result


def main(argv):
    if len(argv) >= 2 and argv[0] == "vcs":
        try:
            fvcs = all_vcs(read_module(argv[1]))
        except Reject as ex:
            print("REJECT:", ex, file=sys.stderr)
            return 1
        for name, vcs in fvcs.items():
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
                      f"{r['proof']} by checked proof, {r['solvers']} by Z3 and cvc5 together"
                      + (f", {len(r['z3_only'])} by Z3 alone (cvc5 could not confirm)" if r["z3_only"] else ""))
                for o in r["open"]:
                    print("   open:", o)
            print("OK" if ok else "NOT OK")
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
