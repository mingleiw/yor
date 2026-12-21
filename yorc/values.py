"""How yor values are represented in Z3, for every type.

A value is held "unpacked" while code runs symbolically:

  int, i64     an integer term
  bool         a boolean term
  [T]          a pair (array term from Int to the packed sort of T, length term)
  struct S     a dict from field name to the unpacked value of that field
  {K}          a pair (dom: array from K to Bool, size: Int)
  {K: V}       a triple (dom, size, vals: array from K to the packed sort of V)

The size of a map or set is changed only by the exact rules for insert
and remove, so it equals the number of keys of every value the program
builds; for a parameter it is only known to be >= 0.

A value is "packed" into one term only to be stored inside an array or a
struct field: [T] packs into a datatype with `data` and `len`, a struct
into a datatype with one accessor per field. [int] is the pair
(Array Int Int, len) it always was, so code that only uses int, i64,
bool and [int] makes exactly the formulas it made before records and
element types existed.

Datatype names carry a hash of the full definition, so two programs
checked in one process may reuse a struct name with different fields."""
from __future__ import annotations

import hashlib
import itertools

import z3

from .lang import INT, I64, BOOL, VOID, is_arr, is_struct, is_map, is_set, is_coll, YorError

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1
_ids = itertools.count()
_SORTS: dict = {}      # canonical text -> (sort, constructor, [accessors])


def canon(ty, structs) -> str:
    """The full shape of a type, with struct definitions expanded."""
    if is_arr(ty):
        return f"[{canon(ty.elem, structs)}]"
    if is_map(ty):
        return f"{{{ty.key.name}:{canon(ty.elem, structs)}}}"
    if is_set(ty):
        return f"{{{ty.key.name}}}"
    if is_struct(ty):
        sd = structs[ty.sname]
        return ty.sname + "{" + ",".join(f"{f}:{canon(t, structs)}" for f, t in sd.fields) + "}"
    return ty.name


def _dt_name(prefix, text):
    tag = hashlib.sha256(text.encode()).hexdigest()[:10]
    clean = "".join(ch if ch.isalnum() else "_" for ch in text)[:40]
    return f"{prefix}_{clean}_{tag}"


class Values:
    def __init__(self, structs=None):
        self.structs = structs or {}

    # ---- sorts
    def sort(self, ty):
        if ty in (INT, I64):
            return z3.IntSort()
        if ty == BOOL:
            return z3.BoolSort()
        return self._dt(ty)[0]

    def _dt(self, ty):
        key = canon(ty, self.structs)
        hit = _SORTS.get(key)
        if hit is not None:
            return hit
        if is_arr(ty):
            name = _dt_name("Arr", key)
            d = z3.Datatype(name)
            d.declare(f"mk_{name}", (f"{name}_data", z3.ArraySort(z3.IntSort(), self.sort(ty.elem))),
                      (f"{name}_len", z3.IntSort()))
        elif is_set(ty):
            name = _dt_name("Set", key)
            d = z3.Datatype(name)
            d.declare(f"mk_{name}", (f"{name}_dom", z3.ArraySort(self.sort(ty.key), z3.BoolSort())),
                      (f"{name}_size", z3.IntSort()))
        elif is_map(ty):
            name = _dt_name("Map", key)
            d = z3.Datatype(name)
            d.declare(f"mk_{name}", (f"{name}_dom", z3.ArraySort(self.sort(ty.key), z3.BoolSort())),
                      (f"{name}_size", z3.IntSort()),
                      (f"{name}_vals", z3.ArraySort(self.sort(ty.key), self.sort(ty.elem))))
        elif is_struct(ty):
            name = _dt_name("S", key)
            d = z3.Datatype(name)
            d.declare(f"mk_{name}", *[(f"{name}_{f}", self.sort(t)) for f, t in self.structs[ty.sname].fields])
        else:
            raise YorError(f"no sort for type {ty}")
        srt = d.create()
        ctor = srt.constructor(0)
        accs = [srt.accessor(0, k) for k in range(ctor.arity())]
        _SORTS[key] = (srt, ctor, accs)
        return _SORTS[key]

    def fields(self, ty):
        return self.structs[ty.sname].fields

    # ---- packing
    def pack(self, ty, v):
        if not (is_arr(ty) or is_struct(ty) or is_coll(ty)):
            return v
        _, ctor, _ = self._dt(ty)
        if is_arr(ty) or is_coll(ty):
            return ctor(*v)
        return ctor(*[self.pack(t, v[f]) for f, t in self.fields(ty)])

    def unpack(self, ty, x):
        if not (is_arr(ty) or is_struct(ty) or is_coll(ty)):
            return x
        _, _, accs = self._dt(ty)
        if is_arr(ty) or is_coll(ty):
            return tuple(a(x) for a in accs)
        return {f: self.unpack(t, a(x)) for (f, t), a in zip(self.fields(ty), accs)}

    # ---- making values
    def fresh(self, ty, base):
        nm = f"{base}!{next(_ids)}"
        if ty in (INT, I64):
            return z3.Int(nm)
        if ty == BOOL:
            return z3.Bool(nm)
        if is_arr(ty):
            return (z3.Array(nm, z3.IntSort(), self.sort(ty.elem)), z3.Int(nm + "#len"))
        if is_coll(ty):
            return self._coll_syms(ty, nm, "#")
        if is_struct(ty):
            return {f: self.fresh(t, f"{base}.{f}") for f, t in self.fields(ty)}
        raise YorError(f"no symbolic value for type {ty}")

    def const(self, ty, name):
        """A symbol with exactly this name (for the second encoding, whose names are stable)."""
        if ty in (INT, I64):
            return z3.Int(name)
        if ty == BOOL:
            return z3.Bool(name)
        if is_arr(ty):
            return (z3.Array(name, z3.IntSort(), self.sort(ty.elem)), z3.Int(name + "_len"))
        if is_coll(ty):
            return self._coll_syms(ty, name, "_")
        if is_struct(ty):
            return {f: self.const(t, f"{name}.{f}") for f, t in self.fields(ty)}
        raise YorError(f"no symbolic value for type {ty}")

    def _coll_syms(self, ty, nm, sep):
        dom = z3.Array(nm + sep + "dom", self.sort(ty.key), z3.BoolSort())
        size = z3.Int(nm + sep + "size")
        if is_set(ty):
            return (dom, size)
        return (dom, size, z3.Array(nm + sep + "vals", self.sort(ty.key), self.sort(ty.elem)))

    # ---- maps and sets
    def insert(self, ty, c, k, v=None):
        if is_arr(ty):              # push(a, x)
            arr, n = c
            return (z3.Store(arr, n, self.pack(ty.elem, k)), n + 1)
        dom, size = c[0], c[1]
        new = (z3.Store(dom, k, True), size + z3.If(z3.Select(dom, k), 0, 1))
        if is_map(ty):
            return new + (z3.Store(c[2], k, self.pack(ty.elem, v)),)
        return new

    def remove(self, ty, c, k):
        dom, size = c[0], c[1]
        return (z3.Store(dom, k, False), size - z3.If(z3.Select(dom, k), 1, 0)) + tuple(c[2:])

    def lookup(self, ty, c, k):
        return self.unpack(ty.elem, z3.Select(c[2], k))

    def default(self, ty):
        if ty == BOOL:
            return z3.BoolVal(False)
        if ty in (INT, I64, VOID):
            return z3.IntVal(0)
        if is_arr(ty):
            return (z3.K(z3.IntSort(), self.pack(ty.elem, self.default(ty.elem))), z3.IntVal(0))
        if is_coll(ty):
            out = (z3.K(self.sort(ty.key), z3.BoolVal(False)), z3.IntVal(0))
            if is_map(ty):
                out += (z3.K(self.sort(ty.key), self.pack(ty.elem, self.default(ty.elem))),)
            return out
        return {f: self.default(t) for f, t in self.fields(ty)}

    def domain(self, ty, v):
        """What every value of the type satisfies: i64 range, lengths >= 0,
        recursively through elements and fields."""
        if ty == I64:
            return [v >= I64_MIN, v <= I64_MAX]
        if is_arr(ty):
            out = [v[1] >= 0]
            if self.needs_domain(ty.elem):
                k = z3.Int(f"dom!{next(_ids)}")
                inner = self.domain(ty.elem, self.unpack(ty.elem, z3.Select(v[0], k)))
                out.append(z3.ForAll([k], z3.And(*inner)))
            return out
        if is_coll(ty):
            out = [v[1] >= 0]
            if is_map(ty) and self.needs_domain(ty.elem):
                k = z3.Const(f"dom!{next(_ids)}", self.sort(ty.key))
                inner = self.domain(ty.elem, self.lookup(ty, v, k))
                out.append(z3.ForAll([k], z3.Implies(z3.Select(v[0], k), z3.And(*inner))))
            return out
        if is_struct(ty):
            return [d for f, t in self.fields(ty) for d in self.domain(t, v[f])]
        return []

    def needs_domain(self, ty) -> bool:
        return ty == I64 or is_arr(ty) or is_coll(ty) or \
            (is_struct(ty) and any(self.needs_domain(t) for _, t in self.fields(ty)))

    # ---- combining
    def ite(self, c, a, b):
        if isinstance(a, tuple):
            return tuple(z3.If(c, x, y) for x, y in zip(a, b))
        if isinstance(a, dict):
            return {f: self.ite(c, a[f], b[f]) for f in a}
        return z3.If(c, a, b)

    def eq(self, ty, a, b):
        """== on scalars and on structs of comparable fields."""
        if is_struct(ty):
            return z3.And(*[self.eq(t, a[f], b[f]) for f, t in self.fields(ty)])
        return a == b

    def same(self, ty, a, b):
        """Equal as values: also arrays, element by element up to the length."""
        if is_arr(ty):
            k = z3.Int(f"same!{next(_ids)}")
            ea = self.unpack(ty.elem, z3.Select(a[0], k))
            eb = self.unpack(ty.elem, z3.Select(b[0], k))
            return z3.And(a[1] == b[1], z3.ForAll([k], z3.Implies(z3.And(0 <= k, k < a[1]),
                                                                   self.same(ty.elem, ea, eb))))
        if is_coll(ty):
            k = z3.Const(f"same!{next(_ids)}", self.sort(ty.key))
            parts = [a[1] == b[1], z3.ForAll([k], z3.Select(a[0], k) == z3.Select(b[0], k))]
            if is_map(ty):
                parts.append(z3.ForAll([k], z3.Implies(z3.Select(a[0], k), self.same(
                    ty.elem, self.lookup(ty, a, k), self.lookup(ty, b, k)))))
            return z3.And(*parts)
        if is_struct(ty):
            return z3.And(*[self.same(t, a[f], b[f]) for f, t in self.fields(ty)])
        return a == b

    def flat(self, v):
        """The terms that make up a value, in a fixed order."""
        if isinstance(v, tuple):
            return list(v)
        if isinstance(v, dict):
            return [x for f in v for x in self.flat(v[f])]
        return [v]

    def flat_sorts(self, ty):
        if is_arr(ty):
            return [z3.ArraySort(z3.IntSort(), self.sort(ty.elem)), z3.IntSort()]
        if is_coll(ty):
            out = [z3.ArraySort(self.sort(ty.key), z3.BoolSort()), z3.IntSort()]
            if is_map(ty):
                out.append(z3.ArraySort(self.sort(ty.key), self.sort(ty.elem)))
            return out
        if is_struct(ty):
            return [s for _, t in self.fields(ty) for s in self.flat_sorts(t)]
        return [self.sort(ty)]

    def build(self, ty, terms):
        """The inverse of flat: a value from its terms, in order."""
        it = iter(terms)

        def go(t):
            if is_arr(t):
                return (next(it), next(it))
            if is_coll(t):
                return tuple(next(it) for _ in range(3 if is_map(t) else 2))
            if is_struct(t):
                return {f: go(ft) for f, ft in self.fields(t)}
            return next(it)
        return go(ty)

    # ---- reading a model
    def value(self, m, ty, v, cap=24, strict=False):
        """The Python value of v in model m. Arrays are cut at `cap`
        elements, or, with strict, refused with ValueError when longer."""
        if is_arr(ty):
            n = m.eval(v[1], model_completion=True).as_long()
            if strict and not 0 <= n <= cap:
                raise ValueError("array too long to read back")
            n = max(0, min(n, cap))
            return [self.value(m, ty.elem, self.unpack(ty.elem, z3.Select(v[0], i)), cap, strict) for i in range(n)]
        if is_coll(ty):
            from .interp import YMap, YSet
            keys = [k for k in _points(m, v[0]) if z3.is_true(m.eval(z3.Select(v[0], k), model_completion=True))]
            if strict and len(keys) > cap:
                raise ValueError("map or set too large to read back")
            keys = keys[:cap]
            py = [self.value(m, ty.key, k) for k in keys]
            if is_set(ty):
                return YSet(py)
            return YMap({pk: self.value(m, ty.elem, self.lookup(ty, v, k), cap, strict) for pk, k in zip(py, keys)})
        if is_struct(ty):
            return {f: self.value(m, t, v[f], cap, strict) for f, t in self.fields(ty)}
        r = m.eval(v, model_completion=True)
        if z3.is_bool(r):
            return z3.is_true(r)
        return r.as_long()


def _points(m, arr):
    """Candidate indexes of a model's value of an array: the points written
    explicitly (a store chain, or a function table), and, where the rest of
    the array is not all false, the integer values the model gives its
    constants plus a few small numbers."""
    t = m.eval(arr, model_completion=True)
    out, seen = [], set()

    def note(k):
        if k.sexpr() not in seen:
            seen.add(k.sexpr())
            out.append(k)
    while z3.is_store(t):
        note(t.arg(1))
        t = t.arg(0)
    rest_false = z3.is_K(t) and z3.is_false(t.arg(0))
    if z3.is_as_array(t):
        interp = m[z3.get_as_array_func(t)]
        if interp is not None:
            for entry in interp.as_list()[:-1]:
                note(entry[0])
            rest_false = z3.is_false(interp.else_value())
    if not rest_false:
        dom = arr.sort().domain()
        if dom == z3.IntSort():
            before = len(out)
            for d in m.decls():
                if d.arity() == 0 and d.range() == z3.IntSort():
                    note(m.eval(d(), model_completion=True))
            if len(out) == before:
                note(z3.IntVal(0))
        elif dom == z3.BoolSort():
            note(z3.BoolVal(False))
            note(z3.BoolVal(True))
    return out
