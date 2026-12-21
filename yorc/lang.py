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
    "int", "i64", "bool", "result", "struct", "str", "for",
}
# Words with a meaning only where they appear: `io`, `effects`, `bound`,
# `secret` and the effect names in a signature, `panic("...")` as a
# statement, and `steps` (the ghost step counter) in a contract of a
# function that has no variable of that name. Anywhere else they are
# ordinary names, so `let depth = 0;` works.
CONTEXTUAL = {"io", "bound", "steps", "depth", "secret", "effects", "panic", "diverge", "leak", "then",
              "effect", "private", "untrusted", "clean", "public"}
# Data labels (flows.py): on a parameter `p: private T`, `p: untrusted T`, `p: clean T`; on a result
# `-> private T`, `-> untrusted T`, `-> clean T` (a validator), `-> public T` (a redactor).
PARAM_LABELS = ("private", "untrusted", "clean")
RET_LABELS = ("private", "untrusted", "clean", "public")
BUILTIN_EFFECTS = ("io", "panic", "diverge", "leak")

TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r]+)
  | (?P<nl>\n)
  | (?P<comment>//[^\n]*)
  | (?P<int>\d+)
  | (?P<string>"(?:[^"\\\n]|\\.)*")
  | (?P<char>'(?:[^'\\\n]|\\.)*')
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>==>|==|!=|<=|>=|&&|\|\||->|\.\.|[(){}\[\],;:=<>+\-*/%!.])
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

@dataclass(frozen=True)
class Type:
    name: str                      # int, i64, bool, arr, struct, map, set, void
    elem: Optional["Type"] = None  # element type of an array, value type of a map
    sname: Optional[str] = None    # name of a struct
    key: Optional["Type"] = None   # key type of a map or set

    def __str__(self):
        if self.name == "arr":
            return f"[{self.elem}]"
        if self.name == "map":
            return f"{{{self.key}: {self.elem}}}"
        if self.name == "set":
            return f"{{{self.key}}}"
        if self.name == "struct":
            return self.sname
        return self.name


INT, I64, BOOL, VOID = Type("int"), Type("i64"), Type("bool"), Type("void")
ARR = Type("arr", INT)      # [int], also spelled str


def arr_of(elem: Type) -> Type:
    return Type("arr", elem)


def struct_t(name: str) -> Type:
    return Type("struct", sname=name)


def is_arr(t) -> bool:
    return t is not None and t.name == "arr"


def is_struct(t) -> bool:
    return t is not None and t.name == "struct"


def is_scalar(t) -> bool:
    return t is not None and t.name in ("int", "i64", "bool")


def map_of(key: Type, val: Type) -> Type:
    return Type("map", elem=val, key=key)


def set_of(key: Type) -> Type:
    return Type("set", key=key)


def is_map(t) -> bool:
    return t is not None and t.name == "map"


def is_set(t) -> bool:
    return t is not None and t.name == "set"


def is_coll(t) -> bool:
    """A map or a set: something with keys."""
    return t is not None and t.name in ("map", "set")


def is_core(t) -> bool:
    """The types every part of yor handled before records and element types:
    int, i64, bool and [int]. The compiler takes only these."""
    return t is not None and (is_scalar(t) or t == ARR or t == VOID)


def unescape(body: str) -> str:
    """The text of a string or char literal, without its quotes."""
    out, i = [], 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            out.append({"n": "\n", "t": "\t", "0": "\0", "\\": "\\", '"': '"', "'": "'"}.get(body[i + 1], body[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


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
    text: Optional[str] = field(default=None, kw_only=True)   # set for a "string" literal


@dataclass(eq=False)
class Cond(Expr):
    """if c then a else b: an expression that picks one of two values."""
    cond: Expr
    then: Expr
    els: Expr


@dataclass(eq=False)
class MapLit(Expr):
    keys: list
    values: list


@dataclass(eq=False)
class SetLit(Expr):
    elems: list         # {} is an empty SetLit, which adapts to any map or set type


@dataclass(eq=False)
class CollOp(Expr):
    """add(s, x) and remove(c, k): a set with x added, a map or set without k.
    push(a, x): the array a with x appended (length len(a) + 1)."""
    op: str
    coll: Expr
    key: Expr


@dataclass(eq=False)
class Field(Expr):
    obj: Expr
    name: str


@dataclass(eq=False)
class StructLit(Expr):
    sname: str
    names: list     # field names, in the order written
    values: list    # one Expr per name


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
class AssignPath(Stmt):
    """x.f = e, x[i].f = e, g[i][j] = e: an update through a path of
    indexes (Expr) and field names (str). `x[i] = e` alone is AssignIndex."""
    name: str
    path: list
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
    text: bool = field(default=False, kw_only=True)   # print_text(s): a str printed as characters
    join: bool = field(default=False, kw_only=True)   # print(a, b, ...): continues the line, after a space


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
    # for a pure fn: the pure functions it shares a recursion cycle with
    # (itself included); empty when it does not recurse
    rec_group: frozenset = frozenset()
    # named effects (capabilities) declared with `effect NAME;` and listed in the row
    caps: set = field(default_factory=set)
    caps_line: int = 0
    # data labels: parameter -> private / untrusted / clean, and the result's label
    labels: dict = field(default_factory=dict)
    ret_label: Optional[str] = None     # as written ("clean", "public clean", ...); ret_labels is the set
    ret_labels: frozenset = frozenset()


@dataclass
class StructDef:
    name: str
    fields: list            # [(name, Type)], in declaration order
    line: int
    source: str


@dataclass
class RuleDef:
    """A project rule written in the module: `rule "name" for fn(p: T, ...) -> R` followed by requires,
    ensures, an effects ceiling and `secret p` lines. It covers every function (also ones added later) whose
    parameters include the listed ones (same names and types) and whose result type matches (when given)."""
    name: str
    line: int
    params: list            # [(name, Type)]
    ret: object             # Type or None (any)
    requires: list          # [text]
    ensures: list           # [text]
    effects: object         # set of allowed entries (io, panic, diverge, leak) or None (no ceiling)
    secrets: list           # parameter names that must be secret
    source: str


@dataclass
class Program:
    fns: dict               # name -> Fn, in source order
    source: str
    structs: dict = field(default_factory=dict)   # name -> StructDef, in source order
    effects: dict = field(default_factory=dict)   # declared named effects: name -> (description, line)
    rules: list = field(default_factory=list)     # RuleDef, in source order


LEVEL = {"draft": 0, "tested": 1, "proved": 2, "trusted": 2, "pure": 2}


# ---------------------------------------------------------------- parser

class Parser:
    def __init__(self, src: str):
        self.src = src
        self.toks = lex(src)
        self.i = 0
        # struct names are known before parsing, so `Name { ... }` reads as a
        # record literal and `Name` as a type wherever they appear
        self.struct_names = {self.toks[k + 1].text for k in range(len(self.toks) - 1)
                             if self.toks[k].kind == "kw" and self.toks[k].text == "struct"
                             and self.toks[k + 1].kind == "name"}
        self.fn_names = {self.toks[k + 1].text for k in range(len(self.toks) - 1)
                         if self.toks[k].kind == "kw" and self.toks[k].text == "fn"}

    # helpers
    def peek(self, k=0) -> Tok:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def at(self, text, k=0) -> bool:
        t = self.peek(k)
        return t.kind in ("kw", "op") and t.text == text

    def at_word(self, text, k=0) -> bool:
        """A contextual word (see CONTEXTUAL): a name token with this text."""
        t = self.peek(k)
        return t.kind == "name" and t.text == text

    def eat(self, text) -> Tok:
        t = self.peek()
        if not self.at(text):
            raise YorError(f"expected '{text}' but found '{t.text or 'end of file'}'", t.line)
        self.i += 1
        return t

    def name(self) -> Tok:
        t = self.peek()
        if t.kind == "kw" and t.text.isidentifier():
            raise YorError(f"'{t.text}' is a reserved word of yor and can't be used as a name; pick another "
                           f"name (e.g. '{t.text}_' or 'my_{t.text}')", t.line)
        if t.kind != "name":
            raise YorError(f"expected a name but found '{t.text or 'end of file'}'", t.line)
        self.i += 1
        return t

    # items
    def program(self) -> Program:
        fns, structs, effects, rules = {}, {}, {}, []
        while self.peek().kind != "eof":
            if self.at_word("effect") and self.peek(1).kind == "name":
                ln = self.peek().line
                self.i += 1
                nm = self.name()
                if nm.text in BUILTIN_EFFECTS or nm.text in ("steps", "depth"):
                    raise YorError(f"'{nm.text}' is a built-in effect; declare only new names", ln)
                if nm.text in effects:
                    raise YorError(f"effect '{nm.text}' is declared twice", ln)
                desc = ""
                if self.peek().kind == "string":
                    desc = unescape(self.peek().text[1:-1])
                    self.i += 1
                self.eat(";")
                effects[nm.text] = (desc, ln)
                continue
            if self.at_word("rule") and self.peek(1).kind == "string":
                r = self.rule_def()
                if any(x.name == r.name for x in rules):
                    raise YorError(f"rule \"{r.name}\" is defined twice", r.line)
                rules.append(r)
                continue
            if self.at("struct"):
                sd = self.struct_def()
                if sd.name in structs:
                    raise YorError(f"struct '{sd.name}' is defined twice", sd.line)
                structs[sd.name] = sd
                continue
            fn = self.item()
            if fn.name in fns:
                raise YorError(f"function '{fn.name}' is defined twice", fn.line)
            if fn.name in self.struct_names:
                raise YorError(f"'{fn.name}' names both a struct and a function", fn.line)
            fns[fn.name] = fn
        for nm_, (desc_, _) in IMPLICIT_EFFECTS.items():
            effects.setdefault(nm_, (desc_, 0))
        _add_host_bindings(fns, self.src, self.toks)
        for fn in fns.values():
            for c in sorted(fn.caps):
                if c not in effects:
                    raise YorError(f"unknown effect '{c}' in the effects of '{fn.name}'; effects are io, panic, "
                                   f"diverge, leak, steps <= e, depth <= e, and names declared with "
                                   f"`effect NAME;` at the top of the file", fn.caps_line or fn.line)
        for r in rules:
            for c in sorted((r.effects or set()) - set(BUILTIN_EFFECTS)):
                if c not in effects:
                    raise YorError(f"unknown effect '{c}' in the effects of rule \"{r.name}\"; effects are io, "
                                   f"panic, diverge, leak, net, nondet, taint and names declared with "
                                   f"`effect NAME;` at the top of the file", r.line)
        return Program(fns, self.src, structs, effects, rules)

    def rule_def(self) -> RuleDef:
        start = self.peek()
        self.i += 1
        nt = self.peek()
        self.i += 1
        name = nt.text[1:-1].strip()
        if not name:
            raise YorError("a rule needs a name in quotes, e.g. rule \"nothing prints\" for fn effects { }", nt.line)
        self.eat("for")
        self.eat("fn")
        params, ret = [], None
        if self.at("("):
            self.eat("(")
            while not self.at(")"):
                p = self.name()
                self.eat(":")
                params.append((p.text, self.type()))
                if not self.at(")"):
                    self.eat(",")
            self.eat(")")
        if self.at("->"):
            self.i += 1
            ret = self.type()
        req, ens, eff, secrets = [], [], None, []
        while self.at("requires") or self.at("ensures") or (self.at_word("effects") and self.at("{", 1)) or \
                (self.at_word("secret") and self.peek(1).kind == "name"):
            kw = self.peek()
            self.i += 1
            if kw.text == "effects":
                row = self.effect_row(kw.line)
                if row["bounds"]:
                    raise YorError("a rule's effects list which effects are allowed (io, panic, diverge, leak, "
                                   "net, nondet, taint or a declared effect); put steps and depth bounds on the "
                                   "functions", kw.line)
                eff = set(row["names"]) | set(row["caps"])
            elif kw.text == "secret":
                nm = self.name()
                if nm.text not in [p for p, _ in params]:
                    raise YorError(f"rule \"{name}\" marks '{nm.text}' secret, but it is not one of the rule's "
                                   f"parameters", nm.line)
                secrets.append(nm.text)
            else:
                e0 = self.peek().pos
                self.expr()
                (req if kw.text == "requires" else ens).append(self.src[e0:self.peek().pos].strip())
        if not (req or ens or eff is not None or secrets):
            raise YorError(f"rule \"{name}\" says nothing: give it requires, ensures, effects {{ ... }} or "
                           f"secret lines", start.line)
        return RuleDef(name, start.line, params, ret, req, ens, eff, secrets,
                       self.src[start.pos:self.toks[self.i - 1].pos + len(self.toks[self.i - 1].text)])

    def struct_def(self) -> StructDef:
        start = self.eat("struct")
        nm = self.name()
        self.eat("{")
        fields = []
        while not self.at("}"):
            f = self.name()
            self.eat(":")
            if any(f.text == g for g, _ in fields):
                raise YorError(f"field '{f.text}' is listed twice in struct '{nm.text}'", f.line)
            fields.append((f.text, self.type()))
            if not self.at("}"):
                self.eat(",")
        end = self.eat("}")
        if not fields:
            raise YorError(f"struct '{nm.text}' needs at least one field", nm.line)
        return StructDef(nm.text, fields, nm.line, self.src[start.pos:end.pos + 1])

    def item(self) -> Fn:
        start = self.peek()
        self.for_vars = set()       # names a for loop in this function has declared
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
        params, secret, labels = [], set(), {}
        while not self.at(")"):
            p = self.name()
            self.eat(":")
            while (self.at_word("secret") or self.peek().kind == "name" and self.peek().text in PARAM_LABELS) \
                    and not self.at(",", 1) and not self.at(")", 1):
                w = self.peek()
                self.i += 1
                if w.text == "secret":
                    secret.add(p.text)
                elif p.text in labels:
                    raise YorError(f"parameter '{p.text}' has two labels ({labels[p.text]} and {w.text}); "
                                   f"give it one", w.line)
                else:
                    labels[p.text] = w.text
            if p.text in secret and labels.get(p.text) in ("untrusted", "clean"):
                raise YorError(f"parameter '{p.text}' can't be both secret and {labels[p.text]}", p.line)
            params.append((p.text, self.type()))
            if not self.at(")"):
                self.eat(",")
        self.eat(")")
        ret, ret_label = VOID, None
        if self.at("->"):
            self.i += 1
            words = []
            while True:
                nx = self.peek(1)
                if self.peek().kind == "name" and self.peek().text in RET_LABELS and (
                        nx.kind == "kw" and nx.text in ("int", "i64", "bool", "str") or self.at("[", 1)
                        or nx.kind == "name" and (nx.text in self.struct_names or nx.text in RET_LABELS)
                        or self.at("{", 1) and self.peek(2).kind == "kw" and self.peek(2).text in ("int", "i64", "bool")):
                    words.append(self.peek())
                    self.i += 1
                else:
                    break
            if words:
                ws = {w.text for w in words}
                if len(ws) != len(words) or len(words) > 2 or ws in ({"private", "public"}, {"untrusted", "clean"}) \
                        or len(words) == 2 and not ws in ({"public", "clean"}, {"private", "untrusted"}):
                    raise YorError("a result takes one label, or two that fit together: `public clean` (a verdict "
                                   "about private and untrusted data) or `private untrusted`", words[0].line)
                ret_label = " ".join(w.text for w in words)
            ret = self.type()
        if status == "pure" and (labels or ret_label):
            raise YorError(f"pure fn '{nm.text}' is a definition for contracts; data labels go on the code "
                           f"functions that use it", nm.line)
        if status == "pure":
            # optional `requires` (what callers must meet) and `decreases`
            # (needed when the definition recurses), then `= body;`
            requires, dec = [], None
            while self.at("requires") or self.at("decreases"):
                kw = self.peek()
                self.i += 1
                e0 = self.peek().pos
                e = self.expr()
                if kw.text == "decreases":
                    if dec is not None:
                        raise YorError("a pure function has one decreases clause", kw.line)
                    dec = e
                else:
                    requires.append(Clause("requires", e, self.src[e0:self.peek().pos].strip(), kw.line))
            if self.at("ensures"):
                raise YorError("a pure function is its own definition: it has no ensures. State facts about it "
                               "in the contracts of the functions that use it", self.peek().line)
            t = self.peek()
            if not self.at("="):
                raise YorError(f"expected '=' and the definition of pure fn '{nm.text}' but found "
                               f"'{t.text or 'end of file'}'", t.line)
            self.eat("=")
            body = self.expr()
            end = self.eat(";")
            text = self.src[start.pos:end.pos + 1]
            return Fn(nm.text, params, ret, "pure", "", False, requires, [], dec, None, body,
                      nm.line, text, text)
        io = False
        if self.at_word("io"):
            self.i += 1
            io = True
        requires, ensures, dec = [], [], None
        bsteps = bdepth = None
        row = None
        while self.at("requires") or self.at("ensures") or self.at("decreases") or \
                (self.at_word("bound") and (self.at_word("steps", 1) or self.at_word("depth", 1))) \
                or (self.at_word("effects") and self.at("{", 1)):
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
                if not (self.at_word("steps") or self.at_word("depth")):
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
        fn.labels, fn.ret_label = labels, ret_label
        fn.ret_labels = frozenset((ret_label or "").split())
        if row is not None:
            fn.caps, fn.caps_line = set(row["caps"]), row["line"]
            fn.effects_declared, fn.effects_line = True, row["line"]
            fn.io = fn.io or "io" in row["names"]
            fn.panic = "panic" in row["names"]
            fn.diverge = "diverge" in row["names"]
            fn.leak = "leak" in row["names"]
        return fn

    def effect_row(self, line):
        """effects { io, panic, diverge, leak, steps <= e, depth <= e }"""
        self.eat("{")
        names, bounds, caps = set(), {}, set()
        while not self.at("}"):
            t = self.peek()
            if self.at_word("steps") or self.at_word("depth"):
                self.i += 1
                self.eat("<=")
                bounds[t.text] = self.expr()
            elif t.kind == "name" and t.text in ("io", "panic", "diverge", "leak"):
                self.i += 1
                if t.text in names:
                    raise YorError(f"effect '{t.text}' is listed twice", t.line)
                names.add(t.text)
            elif t.kind == "name":
                self.i += 1
                if t.text in caps:
                    raise YorError(f"effect '{t.text}' is listed twice", t.line)
                caps.add(t.text)     # a named effect; program() checks it is declared
            else:
                raise YorError(f"unknown effect '{t.text or 'end of file'}'; effects are io, panic, diverge, "
                               f"leak, steps <= e and depth <= e", t.line)
            if not self.at("}"):
                self.eat(",")
        self.eat("}")
        return {"names": names, "bounds": bounds, "caps": caps, "line": line}

    def type(self) -> Type:
        t = self.peek()
        if self.at("int") or self.at("i64") or self.at("bool"):
            self.i += 1
            return {"int": INT, "i64": I64, "bool": BOOL}[t.text]
        if self.at("str"):
            self.i += 1
            return ARR
        if self.at("["):
            self.i += 1
            elem = self.type()
            self.eat("]")
            return arr_of(elem)
        if self.at("{"):
            self.i += 1
            k = self.type()
            if k not in (INT, I64, BOOL):
                raise YorError(f"map and set keys are int, i64 or bool, not {k}", t.line)
            if self.at(":"):
                self.i += 1
                v = self.type()
                self.eat("}")
                return map_of(k, v)
            self.eat("}")
            return set_of(k)
        if t.kind == "name" and t.text in self.struct_names:
            self.i += 1
            return struct_t(t.text)
        raise YorError(f"expected a type (int, i64, bool, str, [T], {{K: V}}, {{K}} or a struct name) "
                       f"but found '{t.text}'", t.line)

    # statements
    def block_with_end(self):
        self.eat("{")
        stmts = []
        while not self.at("}"):
            if self.peek().kind == "eof":
                raise YorError("unclosed '{'", self.peek().line)
            st = self.stmt()
            if isinstance(st, list):
                stmts.extend(st)
            else:
                stmts.append(st)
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
        if self.at("for"):
            return self.for_stmt()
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
        if self.at_word("panic") and self.at("(", 1) and self.peek(2).kind == "string":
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
            # print(e); prints one value on a line. print(e1, e2, ...); prints them on one line, separated
            # by spaces, with a string literal printed as its text: print("REFUSED", src, dst, amount);
            self.i += 1
            self.eat("(")
            vs = [self.expr()]
            while self.at(","):
                self.i += 1
                vs.append(self.expr())
            self.eat(")")
            self.eat(";")
            if len(vs) == 1:
                return Print(vs[0], line=ln)
            return [Print(v, line=ln, join=k > 0, text=isinstance(v, ArrLit) and getattr(v, "text", None) is not None)
                    for k, v in enumerate(vs)]
        if t.kind == "name" and t.text == "print_text" and self.at("(", 1):
            self.i += 2
            v = self.expr()
            self.eat(")")
            self.eat(";")
            return Print(v, line=ln, text=True)
        if t.kind == "name" and self.at("=", 1):
            self.i += 2
            v = self.expr()
            self.eat(";")
            return Assign(t.text, v, line=ln)
        if t.kind == "name" and (self.at("[", 1) or self.at(".", 1)):
            save = self.i
            self.i += 1
            path = []
            while self.at("[") or self.at("."):
                if self.at("["):
                    self.i += 1
                    path.append(self.expr())
                    self.eat("]")
                else:
                    self.i += 1
                    path.append(self.name().text)
            if self.at("="):
                self.i += 1
                v = self.expr()
                self.eat(";")
                if len(path) == 1 and not isinstance(path[0], str):
                    return AssignIndex(t.text, path[0], v, line=ln)
                return AssignPath(t.text, path, v, line=ln)
            self.i = save
        e = self.expr()
        self.eat(";")
        return ExprStmt(e, line=ln)

    def for_stmt(self):
        """for i in lo..hi invariant P { body } is the loop

            let i__lo: int = lo; let i__hi: int = hi; let i: int = i__lo;
            while i < i__hi
              invariant i__lo <= i && (i__lo <= i__hi ==> i <= i__hi)
              invariant P
              decreases i__hi - i
            { body  i = i + 1; }

        The bounds are read once; the body may not assign i. A second loop
        over the same name assigns the three names instead of declaring them."""
        ln = self.eat("for").line
        v = self.name().text
        self.eat("in")
        lo = self.additive()
        self.eat("..")
        hi = self.additive()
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
        nlo, nhi = f"{v}__lo", f"{v}__hi"
        var = lambda n: Var(n, line=ln)
        if v in self.for_vars:
            head = [Assign(nlo, lo, line=ln), Assign(nhi, hi, line=ln), Assign(v, var(nlo), line=ln)]
        else:
            head = [Let(nlo, INT, lo, line=ln), Let(nhi, INT, hi, line=ln), Let(v, INT, var(nlo), line=ln)]
            self.for_vars.add(v)
        for h in head:
            h.generated = True
        auto = Binary("&&", Binary("<=", var(nlo), var(v), line=ln),
                      Binary("==>", Binary("<=", var(nlo), var(nhi), line=ln),
                             Binary("<=", var(v), var(nhi), line=ln), line=ln), line=ln)
        if dec is None:
            dec = Binary("-", var(nhi), var(v), line=ln)
        step = Assign(v, Binary("+", var(v), IntLit(1, line=ln), line=ln), line=ln)
        step.generated = True
        step.for_step = True
        loop = While(Binary("<", var(v), var(nhi), line=ln), [auto] + invs, dec, body + [step], line=ln)
        loop.for_var = v
        return head + [loop]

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
        if any(self.at(op) for op in ("==", "!=", "<", "<=", ">", ">=", "in")):
            t = self.peek()
            self.i += 1
            # `a == !b` reads as `a == (!b)`
            e = Binary(t.text, e, self.not_expr() if self.at("!") else self.additive(), line=t.line)
            if any(self.at(op) for op in ("==", "!=", "<", "<=", ">", ">=", "in")):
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
        while self.at("[") or self.at("."):
            t = self.peek()
            self.i += 1
            if t.text == ".":
                e = Field(e, self.name().text, line=t.line)
                continue
            idx = self.expr()
            self.eat("]")
            e = Index(e, idx, line=t.line)
        return e

    def cond_expr(self):
        """if c then a else b: the else branch runs to the end of the
        expression, like a quantifier's body. `then` is a contextual word."""
        t = self.eat("if")
        c = self.expr()
        th = self.peek()
        if not self.at_word("then"):
            raise YorError(f"expected 'then' after the condition of an if-expression but found "
                           f"'{th.text or 'end of file'}' (as a statement, write if c {{ ... }})", th.line)
        self.i += 1
        a = self.expr()
        el = self.peek()
        if not self.at("else"):
            raise YorError(f"an if-expression needs an else branch: if c then a else b (found "
                           f"'{el.text or 'end of file'}')", el.line)
        self.i += 1
        return Cond(c, a, self.expr(), line=t.line)

    def primary(self):
        t = self.peek()
        if self.at("if"):
            return self.cond_expr()
        if t.kind == "int":
            self.i += 1
            return IntLit(int(t.text), line=t.line)
        if t.kind == "char":
            self.i += 1
            ch = unescape(t.text[1:-1])
            if len(ch) != 1:
                raise YorError(f"a char literal holds one character, found {t.text}", t.line)
            lit = IntLit(ord(ch), line=t.line)
            lit.char = t.text
            return lit
        if t.kind == "string":
            self.i += 1
            text = unescape(t.text[1:-1])
            return ArrLit([IntLit(ord(c), line=t.line) for c in text], line=t.line, text=t.text)
        if self.at("true") or self.at("false"):
            self.i += 1
            return BoolLit(t.text == "true", line=t.line)
        if self.at("result"):
            self.i += 1
            return Result(line=t.line)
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
        if self.at("{"):
            self.i += 1
            if self.at("}"):
                self.i += 1
                return SetLit([], line=t.line)
            first = self.expr()
            if self.at(":"):
                keys, vals = [first], []
                self.i += 1
                vals.append(self.expr())
                while self.at(","):
                    self.i += 1
                    keys.append(self.expr())
                    self.eat(":")
                    vals.append(self.expr())
                self.eat("}")
                return MapLit(keys, vals, line=t.line)
            elems = [first]
            while self.at(","):
                self.i += 1
                elems.append(self.expr())
            self.eat("}")
            return SetLit(elems, line=t.line)
        if t.kind == "name" and t.text in ("add", "remove", "push") and t.text not in self.fn_names \
                and self.at("(", 1):
            self.i += 2
            c = self.expr()
            self.eat(",")
            k = self.expr()
            self.eat(")")
            return CollOp(t.text, c, k, line=t.line)
        if t.kind == "name" and t.text in self.struct_names and self.at("{", 1):
            self.i += 2
            names, values = [], []
            while not self.at("}"):
                f = self.name()
                self.eat(":")
                names.append(f.text)
                values.append(self.expr())
                if not self.at("}"):
                    self.eat(",")
            self.eat("}")
            return StructLit(t.text, names, values, line=t.line)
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


# Effects every program knows without declaring them, and the host bindings that need them. A function whose
# row lacks `net` can't reach the network by any path, one without `nondet` is deterministic (no clock, no
# random numbers), and `taint` lets a function print untrusted data (see flows.py).
IMPLICIT_EFFECTS = {"net": ("network access", 0), "nondet": ("clock or random numbers", 0),
                    "taint": ("may print untrusted input", 0)}
HOST_SRC = {
    "http_post": 'trusted "host binding: HTTP POST" fn http_post(url: [int], body: [int]) -> int\n'
                 '  effects { net }\n{\n  return 200;\n}\n',
    "clock": 'trusted "host binding: the clock, in nanoseconds" fn clock() -> int\n'
             '  effects { nondet }\n  ensures result >= 0\n{\n  return 0;\n}\n',
    "random": 'trusted "host binding: a random number below n" fn random(n: int) -> int\n'
              '  requires n >= 1\n  effects { nondet }\n  ensures 0 <= result && result < n\n{\n  return 0;\n}\n',
}


def _add_host_bindings(fns, src, toks=None):
    """Add the built-in host bindings a program calls but doesn't define (http_post, clock, random). With the
    token stream, a name in a comment (an inline rules lock, a policy's md text) doesn't count as a call."""
    if toks is not None:
        called = {toks[k].text for k in range(len(toks) - 1)
                  if toks[k].kind == "name" and toks[k + 1].text == "("}
        want = [n for n in HOST_SRC if n not in fns and n in called]
    else:
        want = [n for n in HOST_SRC if n not in fns and re.search(r"\b" + n + r"\s*\(", src)]
    for n in want:
        p = Parser(HOST_SRC[n])
        while p.peek().kind != "eof":
            f = p.item()
        f.host = n
        f.line = 0
        fns[n] = f


def parse(src: str, check_rules: bool = True) -> Program:
    prog = Parser(src).program()
    for fn in prog.fns.values():
        scope_names(fn)
    check_program(prog)
    if prog.rules and check_rules:
        from .rules import check_module_rules
        check_module_rules(prog)
    return prog


_RENAMED = re.compile(r"__r\d+$")


def user_name(name: str) -> str:
    """The name as the programmer wrote it (see scope_names)."""
    return _RENAMED.sub("", name)


def scope_names(fn) -> None:
    """Let names are scoped to their block. A block may declare a name that
    an earlier, already closed block of the same function declared (two
    branches of an if, two loop bodies, two for loops in different branches):
    that second declaration and its uses get a fresh internal name `x__r2`, so
    every later stage still sees one name per variable. Declaring a name that
    is still visible stays an error (no shadowing), reported by the checker."""
    if fn.body is None:
        return
    params = [p for p, _ in fn.params]
    every = set(params)
    for s in walk_stmts(fn.body):
        if isinstance(s, (Let, Assign)):
            every.add(s.name)
    seen = set(params)
    counter = {}

    def rn(e, m):
        if e is None or not m:
            return
        for x in walk_expr(e):
            if isinstance(x, Var) and x.name in m:
                x.name = m[x.name]

    def fresh(name):
        k = counter.get(name, 1)
        while True:
            k += 1
            cand = f"{name}__r{k}"
            if cand not in every:
                counter[name] = k
                every.add(cand)
                return cand

    def block(stmts, outer, visible):
        m, vis = dict(outer), set(visible)
        for idx, s in enumerate(stmts):
            if isinstance(s, If):
                rn(s.cond, m)
                block(s.then, m, vis)
                block(s.els, m, vis)
                continue
            if isinstance(s, While):
                rn(s.cond, m)
                for inv in s.invariants:
                    rn(inv, m)
                rn(s.decreases, m)
                block(s.body, m, vis)
                fv = getattr(s, "for_var", None)
                if fv is not None:
                    # a for loop's variable (and its bounds) end with the loop: a later `let i` or
                    # `for i` declares a new variable (uses of i after the loop still read this one)
                    vis.difference_update({fv, f"{fv}__lo", f"{fv}__hi"})
                    if fv in m:
                        s.for_var = m[fv]
                continue
            for e in stmt_exprs(s):
                rn(e, m)
            if isinstance(s, Assign) and getattr(s, "generated", False) and not getattr(s, "for_step", False) \
                    and s.name not in vis and s.name in seen:
                # the head of a second `for v` loop whose first loop is in a closed block
                s = Let(s.name, INT, s.value, line=s.line)
                s.generated = True
                stmts[idx] = s
            if isinstance(s, Let):
                if s.name in vis:
                    continue            # real shadowing: the checker says so
                orig = s.name
                if orig in seen:
                    s.name = fresh(orig)
                    m[orig] = s.name
                else:
                    m.pop(orig, None)
                seen.add(orig)
                vis.add(orig)
            elif isinstance(s, (Assign, AssignIndex, AssignPath)) and s.name in m:
                s.name = m[s.name]

    block(fn.body, {}, set(params))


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
        self.check_structs()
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
        from .flows import check_caps, check_flows
        check_caps(self.prog)
        for fn in self.prog.fns.values():
            check_flows(self.prog, fn)

    def check_structs(self):
        structs = self.prog.structs
        for sd in structs.values():
            for f, t in sd.fields:
                if t == VOID:
                    raise YorError(f"field '{f}' can't be void", sd.line)
        # a struct may not contain itself, directly or through arrays or other structs
        def inside(t):
            if is_arr(t) or is_map(t):
                return inside(t.elem)
            if is_struct(t):
                return {t.sname}
            return set()
        graph = {n: set().union(*[inside(t) for _, t in sd.fields]) for n, sd in structs.items()}
        for n, sd in structs.items():
            if self.reaches(graph, n, n):
                raise YorError(f"struct '{n}' contains itself; yor values are finite trees", sd.line)

    def field_type(self, t, name, line):
        if not is_struct(t):
            raise YorError(f"'.{name}' reads a field, but this is a {t}, not a struct", line)
        for f, ft in self.prog.structs[t.sname].fields:
            if f == name:
                return ft
        raise YorError(f"struct '{t.sname}' has no field '{name}'", line)

    def comparable(self, t) -> bool:
        """== and != work on scalars and on structs made only of comparable fields."""
        if is_scalar(t):
            return True
        if is_struct(t):
            return all(self.comparable(ft) for _, ft in self.prog.structs[t.sname].fields)
        return False

    def check_fn(self, fn: Fn):
        env = {}
        for p, t in fn.params:
            if p in env:
                raise YorError(f"parameter '{p}' repeated", fn.line)
            if p in self.prog.structs:
                raise YorError(f"parameter '{p}' has the name of a struct; pick another name", fn.line)
            env[p] = t
        if fn.status == "pure":
            for c in fn.requires:
                self.expect(self.expr(c.expr, env, fn, spec=True), BOOL, c.line, "a requires clause")
            if fn.decreases is not None:
                self.expect_num(self.expr(fn.decreases, env, fn, spec=True), fn.line, "decreases")
            t = self.expr(fn.pure_body, env, fn, spec=True)
            self.unify_lit(fn.pure_body, t, fn.ret, fn.line, "the body of a pure function")
            for x in [fn.pure_body, fn.decreases] + [c.expr for c in fn.requires]:
                for y in walk_expr(x) if x is not None else ():
                    if isinstance(y, Steps):
                        raise YorError("'steps' counts a running function's steps; it means nothing in a pure "
                                       "function", fn.line)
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
        return a == b

    def block(self, stmts, env, fn):
        for s in stmts:
            self.stmt(s, env, fn)

    def stmt(self, s, env, fn):
        if isinstance(s, Let):
            if s.name in env:
                raise YorError(f"'{user_name(s.name)}' is already declared and still in scope here; yor has no "
                              f"shadowing (a name may be reused only after the block that declared it ends)",
                              s.line)
            if s.name in self.prog.structs:
                raise YorError(f"'{s.name}' is the name of a struct; pick another name", s.line)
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
            if s.name not in env or not (is_arr(env[s.name]) or is_map(env[s.name])):
                raise YorError(f"'{s.name}' is not an array or a map", s.line)
            if s.name in dict(fn.params):
                raise YorError(f"parameters are read-only; copy '{s.name}' into a let first", s.line)
            if is_map(env[s.name]):
                self.key_of(s.idx, env[s.name], env, fn, s.line)
            else:
                self.expect_num(self.expr(s.idx, env, fn), s.line, "an index")
            self.store(s.value, env[s.name].elem, env, fn, s.line)
        elif isinstance(s, AssignPath):
            if s.name not in env:
                raise YorError(f"assignment to undeclared '{s.name}'", s.line)
            if s.name in dict(fn.params):
                raise YorError(f"parameters are read-only; copy '{s.name}' into a let first", s.line)
            t = env[s.name]
            for step in s.path:
                if isinstance(step, str):
                    t = self.field_type(t, step, s.line)
                elif is_map(t):
                    self.key_of(step, t, env, fn, s.line)
                    t = t.elem
                else:
                    if not is_arr(t):
                        raise YorError(f"only arrays and maps can be indexed, and this part of '{s.name}' is a {t}",
                                       s.line)
                    self.expect_num(self.expr(step, env, fn), s.line, "an index")
                    t = t.elem
            self.store(s.value, t, env, fn, s.line)
        elif isinstance(s, If):
            self.expect(self.expr(s.cond, env, fn), BOOL, s.line, "an if condition")
            self.block(s.then, env, fn)
            self.block(s.els, env, fn)
        elif isinstance(s, While):
            self.expect(self.expr(s.cond, env, fn), BOOL, s.line, "a while condition")
            for inv in s.invariants:
                self.expect(self.expr(inv, env, fn, spec=True), BOOL, s.line, "an invariant")
            fv = getattr(s, "for_var", None)
            if fv is not None:
                for x in walk_stmts(s.body):
                    if isinstance(x, (Assign, Let)) and x.name == fv and not getattr(x, "generated", False):
                        raise YorError(f"the body of 'for {fv} in ...' may not assign {fv}; use a while loop "
                                       f"to step it yourself", x.line)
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
            t = self.expr(s.value, env, fn)
            if s.text and t != ARR:
                raise YorError(f"print_text takes a str (an [int] of character codes), found {t}", s.line)
        elif isinstance(s, ExprStmt):
            if not isinstance(s.expr, Call):
                raise YorError("an expression statement must be a call", s.line)
            self.expr(s.expr, env, fn)
        elif isinstance(s, Panic):
            if not fn.panic and fn.status != "proved":
                raise YorError(f"'{fn.name}' calls panic but its effects don't include panic; "
                               f"add 'effects {{ panic }}'", s.line)

    def key_of(self, k, coll, env, fn, line, spec=False, allow_result=False):
        """A key used with a map or set must have its key type."""
        t = self.expr(k, env, fn, spec, allow_result)
        if coll.key in (INT, I64) and t in (INT, I64):
            if t != coll.key:
                if coll.key == I64:
                    self.unify_lit(k, t, I64, line, "a key")
                elif not spec:
                    raise YorError(f"a key of type {t} for a map or set with {coll.key} keys", line)
            return
        self.expect(t, coll.key, line, "a key")

    def store(self, value, elem, env, fn, line):
        """A value written into an array element or a field."""
        t = self.expr(value, env, fn)
        if elem == INT and t == I64:
            return          # an i64 is an integer, and fits in an int slot
        self.unify_lit(value, t, elem, line, "the stored value")

    def unify_lit(self, e, got, want, line, what):
        if isinstance(e, Cond) and got != want:
            # each branch adapts to the type the value is used at, like a literal
            self.unify_lit(e.then, e.then.ty, want, line, what)
            self.unify_lit(e.els, e.els.ty, want, line, what)
            e.ty = want
            return want
        # integer literals adapt to i64
        if want == I64 and got == INT and _const_int(e):
            _retype_i64(e)
            return I64
        # an empty array literal takes the array type it is used at; a literal
        # array or [v; n] of integer literals adapts to [i64]
        if is_coll(want) and got != want and isinstance(e, SetLit) and not e.elems:
            e.ty = want
            return want
        if is_coll(want) and got != want and isinstance(e, (SetLit, MapLit)) and got.name == want.name:
            for x in (e.elems if isinstance(e, SetLit) else e.keys):
                if want.key == I64 and x.ty == INT:
                    self.unify_lit(x, INT, I64, line, "a key")
            if isinstance(e, MapLit):
                for x in e.values:
                    self.unify_lit(x, x.ty, want.elem, line, "a map value")
            e.ty = want
            return want
        if is_arr(want) and is_arr(got) and got != want:
            if want == ARR and got == arr_of(I64) and isinstance(e, (ArrLit, ArrRepeat)):
                e.ty = ARR          # i64 values fit in an [int] literal, as before element types existed
                return ARR
            if isinstance(e, ArrLit) and (not e.elems or all(
                    self.unify_lit(x, x.ty, want.elem, line, what) == want.elem for x in e.elems)):
                e.ty = want
                return want
            if isinstance(e, ArrRepeat) and self.unify_lit(e.value, e.value.ty, want.elem, line, what) == want.elem:
                e.ty = want
                return want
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
                if e.name == "steps":
                    # no variable of that name here: the ghost step counter
                    e.__class__ = Steps
                    del e.name
                    return self._expr(e, env, fn, spec, allow_result)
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
            if e.op == "in":
                if not is_coll(b):
                    raise YorError(f"'in' tests membership in a map or set, not a {b}", e.line)
                self.key_of(e.left, b, env, fn, e.line, spec, allow_result)
                return BOOL
            if e.op in ("==", "!=") and (is_coll(a) or is_coll(b)):
                raise YorError("compare maps and sets key by key with 'in' and indexing", e.line)
            if e.op in ("==", "!="):
                if a == BOOL or b == BOOL:
                    self.expect(a, b, e.line, f"the left side of {e.op}")
                    return BOOL
                if is_arr(a) or is_arr(b):
                    raise YorError("compare arrays element by element with forall", e.line)
                if is_struct(a) or is_struct(b):
                    self.expect(b, a, e.line, f"the right side of {e.op}")
                    if not self.comparable(a):
                        raise YorError(f"struct '{a}' holds an array, so compare it field by field", e.line)
                    return BOOL
                self.num_pair(e, a, b, spec)
                return BOOL
            if e.op in ("<", "<=", ">", ">="):
                self.num_pair(e, a, b, spec)
                return BOOL
            return self.num_pair(e, a, b, spec)
        if isinstance(e, Index):
            ta = sub(e.arr)
            if is_map(ta):
                self.key_of(e.idx, ta, env, fn, e.line, spec, allow_result)
                return ta.elem
            if is_set(ta):
                raise YorError("a set has no values to read; test membership with 'x in s'", e.line)
            if not is_arr(ta):
                raise YorError("only arrays and maps can be indexed", e.line)
            self.expect_num(sub(e.idx), e.line, "an index")
            return ta.elem
        if isinstance(e, Len):
            if not (is_arr(sub(e.arr)) or is_coll(e.arr.ty)):
                raise YorError("len() takes an array, a map or a set", e.line)
            return INT
        if isinstance(e, SetLit):
            if not e.elems:
                return set_of(INT)      # adapts to the map or set type it is used at (unify_lit)
            ts = [sub(x) for x in e.elems]
            kt = I64 if I64 in ts else ts[0]
            if kt not in (INT, I64, BOOL):
                raise YorError(f"set elements are int, i64 or bool, not {kt}", e.line)
            for x, t in zip(e.elems, ts):
                if kt == I64 and t == INT:
                    self.unify_lit(x, t, I64, e.line, "a set element")
                else:
                    self.expect(t, kt, e.line, "a set element")
            return set_of(kt)
        if isinstance(e, MapLit):
            kts = [sub(x) for x in e.keys]
            vts = [sub(x) for x in e.values]
            kt = I64 if I64 in kts else kts[0]
            if kt not in (INT, I64, BOOL):
                raise YorError(f"map keys are int, i64 or bool, not {kt}", e.line)
            for x, t in zip(e.keys, kts):
                if kt == I64 and t == INT:
                    self.unify_lit(x, t, I64, e.line, "a map key")
                else:
                    self.expect(t, kt, e.line, "a map key")
            vt = vts[0]
            if all(t.name in ("int", "i64") for t in vts) and I64 in vts:
                vt = I64
            for x, t in zip(e.values, vts):
                if t != vt:
                    self.unify_lit(x, t, vt, e.line, "a map value")
            return map_of(kt, vt)
        if isinstance(e, CollOp):
            ct = sub(e.coll)
            if e.op == "push":
                if not is_arr(ct):
                    raise YorError(f"push(a, x) takes an array, not a {ct}; use add(s, x) for a set or "
                                   f"m[k] = v for a map", e.line)
                xt = sub(e.key)
                self.unify_lit(e.key, xt, ct.elem, e.line, "the pushed value")
                return ct
            if e.op == "add" and not is_set(ct):
                raise YorError(f"add(s, x) takes a set, not a {ct}; write m[k] = v for a map", e.line)
            if e.op == "remove" and not is_coll(ct):
                raise YorError(f"remove(c, k) takes a map or a set, not a {ct}", e.line)
            self.key_of(e.key, ct, env, fn, e.line, spec, allow_result)
            return ct
        if isinstance(e, Field):
            return self.field_type(sub(e.obj), e.name, e.line)
        if isinstance(e, Cond):
            self.expect(sub(e.cond), BOOL, e.line, "the condition of an if-expression")
            a, b = sub(e.then), sub(e.els)
            if a == VOID or b == VOID:
                raise YorError("both branches of an if-expression need a value", e.line)
            if a != b:
                if a.name in ("int", "i64") and b.name in ("int", "i64"):
                    # an integer literal branch adapts to an i64 branch; in a
                    # contract (mathematics) a mix is simply an int
                    try:
                        if a == I64:
                            self.unify_lit(e.els, b, I64, e.line, "the else branch")
                        else:
                            self.unify_lit(e.then, a, I64, e.line, "the then branch")
                        return I64
                    except YorError:
                        if spec:
                            return INT
                        raise
                if is_arr(a) and is_arr(b):
                    if isinstance(e.then, ArrLit) and not e.then.elems:
                        self.unify_lit(e.then, a, b, e.line, "the then branch")
                        return b
                    self.unify_lit(e.els, b, a, e.line, "the else branch")
                    return a
                raise YorError(f"the branches of an if-expression must have the same type, found {a} and {b}", e.line)
            return a
        if isinstance(e, StructLit):
            sd = self.prog.structs[e.sname]
            want = dict(sd.fields)
            seen = set()
            for nm, v in zip(e.names, e.values):
                if nm not in want:
                    raise YorError(f"struct '{e.sname}' has no field '{nm}'", e.line)
                if nm in seen:
                    raise YorError(f"field '{nm}' is given twice", e.line)
                seen.add(nm)
                t = sub(v)
                if not (want[nm] == INT and t == I64):
                    self.unify_lit(v, t, want[nm], e.line, f"field '{nm}'")
            missing = [f for f, _ in sd.fields if f not in seen]
            if missing:
                raise YorError(f"struct '{e.sname}' needs a value for {', '.join(missing)}", e.line)
            return struct_t(e.sname)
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
            if not e.elems:
                return ARR          # adapts to the array type it is used at (unify_lit)
            ts = [sub(x) for x in e.elems]
            if all(t.name in ("int", "i64") for t in ts):
                if I64 in ts and INT in ts:
                    for x, t in zip(e.elems, ts):
                        if t == INT:
                            self.unify_lit(x, t, I64, e.line, "an array element")
                    return arr_of(I64)
                return arr_of(ts[0])
            for x, t in zip(e.elems, ts):
                self.expect(t, ts[0], e.line, "an array element")
            return arr_of(ts[0])
        if isinstance(e, ArrRepeat):
            t = sub(e.value)
            if t == VOID:
                raise YorError("an array element can't be void", e.line)
            self.expect_num(sub(e.count), e.line, "an array length")
            return arr_of(t)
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
        # a recursive pure function is a definition by recursion: it needs a
        # measure, and the checker proves the measure goes down at every call
        for n, f in fns.items():
            if f.status == "pure" and self.reaches(graph, n, n):
                f.rec_group = frozenset(m for m in fns if fns[m].status == "pure" and
                                        (m == n or (self.reaches(graph, n, m) and self.reaches(graph, m, n))))
                if f.decreases is None:
                    raise YorError(f"recursive pure fn '{n}' needs 'decreases' between its signature and '=', "
                                   f"e.g. pure fn {n}(...) -> ... decreases n = ...; yor proves the measure "
                                   f"goes down at every recursive call", f.line)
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
        if isinstance(s, (Assign, AssignIndex, AssignPath)):
            out.add(s.name)
        elif isinstance(s, Let):
            out.add(s.name)
    return out


def show(e) -> str:
    """Print an expression back as yor source."""
    if isinstance(e, IntLit):
        return getattr(e, "char", None) or str(e.value)
    if isinstance(e, BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, Var):
        return user_name(e.name)
    if isinstance(e, Result):
        return "result"
    if isinstance(e, Unary):
        return f"{e.op}{show_atom(e.arg)}"
    if isinstance(e, Binary):
        return f"{show_atom(e.left)} {e.op} {show_atom(e.right)}"
    if isinstance(e, Index):
        return f"{show_atom(e.arr)}[{show(e.idx)}]"
    if isinstance(e, SetLit):
        return "{" + ", ".join(show(x) for x in e.elems) + "}"
    if isinstance(e, MapLit):
        return "{" + ", ".join(f"{show(k)}: {show(v)}" for k, v in zip(e.keys, e.values)) + "}"
    if isinstance(e, CollOp):
        return f"{e.op}({show(e.coll)}, {show(e.key)})"
    if isinstance(e, Len):
        return f"len({show(e.arr)})"
    if isinstance(e, Call):
        return f"{e.name}({', '.join(show(a) for a in e.args)})"
    if isinstance(e, Quant):
        return f"{e.kind} {e.var} in {show(e.lo)}..{show(e.hi)}: {show(e.body)}"
    if isinstance(e, ArrLit):
        if e.text is not None:
            return e.text
        return "[" + ", ".join(show(x) for x in e.elems) + "]"
    if isinstance(e, ArrRepeat):
        return f"[{show(e.value)}; {show(e.count)}]"
    if isinstance(e, Field):
        return f"{show_atom(e.obj)}.{e.name}"
    if isinstance(e, Cond):
        return f"if {show(e.cond)} then {show(e.then)} else {show(e.els)}"
    if isinstance(e, StructLit):
        return f"{e.sname} {{ " + ", ".join(f"{n}: {show(v)}" for n, v in zip(e.names, e.values)) + " }"
    if isinstance(e, Steps):
        return "steps"
    return "?"


def show_path(name, path) -> str:
    return name + "".join(f".{p}" if isinstance(p, str) else f"[{show(p)}]" for p in path)


def show_atom(e) -> str:
    s = show(e)
    return f"({s})" if isinstance(e, (Binary, Quant, Cond)) else s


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
    tainted = secret_seed(fn)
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
            if isinstance(s, AssignPath) and s.name not in tainted and (
                    _tainted(s.value, tainted, prog) or any(
                        not isinstance(p, str) and _tainted(p, tainted, prog) for p in s.path)):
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
                if (isinstance(e, Binary) and e.op == "in" and _tainted(e.left, tainted, prog)) or \
                        (isinstance(e, CollOp) and _tainted(e.key, tainted, prog)):
                    raise YorError(f"'{fn.name}' looks up a secret key; that leaks it through memory access", e.line)
                if isinstance(e, Cond) and _tainted(e.cond, tainted, prog) and not (_select_arm(e.then) and _select_arm(e.els)):
                    raise YorError(f"'{fn.name}' picks a value by a secret condition, which is a branch", e.line)
                if isinstance(e, Call) and prog.fns[e.name].status == "pure":
                    callee = prog.fns[e.name]
                    inner = {p for arg, (p, _) in zip(e.args, callee.params) if _tainted(arg, tainted, prog)}
                    for x in walk_expr(callee.pure_body) if inner else ():
                        if isinstance(x, Index) and _tainted(x.idx, inner, prog) or \
                                isinstance(x, Binary) and x.op in ("/", "%") and (
                                    _tainted(x.left, inner, prog) or _tainted(x.right, inner, prog)) or \
                                isinstance(x, Binary) and x.op in ("&&", "||") and _tainted(x.left, inner, prog) or \
                                isinstance(x, Cond) and _tainted(x.cond, inner, prog):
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
        if isinstance(s, AssignIndex) and _tainted(s.idx, tainted, prog) or isinstance(s, AssignPath) and any(
                not isinstance(p, str) and _tainted(p, tainted, prog) for p in s.path):
            raise YorError(f"'{fn.name}' writes an array at a secret index", s.line)


def _select_arm(e) -> bool:
    """An arm of a constant-time select: a literal or a variable read. `if c then 1 else 0` on a secret c does
    the same work either way (the result stays secret); arms that compute or index are a branch."""
    if isinstance(e, Unary) and e.op == "-":
        e = e.arg
    return isinstance(e, (IntLit, BoolLit, Var))


class _Taint(set):
    publen: frozenset = frozenset()


def secret_seed(fn):
    """The secret parameters, as the start of the taint fixpoint. The lengths
    of secret array parameters are public (parameters are read-only)."""
    t = _Taint(fn.secret)
    t.publen = frozenset(p for p, ty in fn.params if p in fn.secret and str(ty).startswith("["))
    return t


def _tainted(e, tainted, prog) -> bool:
    """Does e depend on a secret? The length of an array is public (where a
    block is and how long it is are public at the machine level too, see
    x86check.setup_twin), so `len(s)` of a secret array `s` is not secret;
    its elements are."""
    if isinstance(e, Len) and isinstance(e.arr, Var) and e.arr.name in getattr(tainted, "publen", ()):
        return False
    if isinstance(e, Var):
        return e.name in tainted
    for v in vars(e).values():
        if isinstance(v, Expr):
            if _tainted(v, tainted, prog):
                return True
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, Expr) and _tainted(x, tainted, prog):
                    return True
    return False
