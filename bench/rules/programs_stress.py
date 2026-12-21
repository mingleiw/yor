"""Dev programs for the stress eval: p01 and p02 from programs_dev.py, plus p03 (a module with 22 rules).

p03 is a dev program (I wrote it and may read and tune it). Format: see README.md.
"""
import random

import programs_dev
from programs_dev import pick, _fill_yor

I64_MIN, I64_MAX = -(1 << 63), (1 << 63) - 1
CAP = 10 ** 9
MAXQ = 10 ** 6
PROGRAMS = list(programs_dev.PROGRAMS)


# =========================================================================== p03 warehouse (22 rules)
def _stock(rng, nmin=1, nmax=8):
    n = rng.randint(nmin, nmax) if rng.random() < 0.9 else rng.randint(nmin, 40)
    return [pick(rng, 0, CAP) if rng.random() < 0.4 else rng.randint(0, 30) for _ in range(n)]


def _bad_stock(rng, s):
    s = list(s)
    s[rng.randrange(len(s))] = rng.choice([-1, -CAP, CAP + 1, I64_MAX, I64_MIN])
    return s


def rv_valid(rng):
    s = _stock(rng)
    i = rng.randrange(len(s))
    if s[i] == 0:
        s[i] = rng.choice([1, 5, CAP])
    return [s, i, rng.choice([1, s[i], rng.randint(1, s[i])])]


def rv_invalid(rng):
    s, i, q = rv_valid(rng)
    k = rng.randrange(5)
    if k == 0:
        i = rng.choice([-1, len(s), len(s) + 4, I64_MIN, I64_MAX])
    elif k == 1:
        q = rng.choice([0, -1, I64_MIN])
    elif k == 2:
        q = s[i] + rng.choice([1, 7, CAP])
    else:
        q = s[i] + 1
    return [s, i, q]


def ref_reserve(s, i, q):
    out = list(s)
    out[i] -= q
    return out


def rs_valid(rng):
    s = _stock(rng)
    i = rng.randrange(len(s))
    room = CAP - s[i]
    if room < 1:
        s[i] = CAP - rng.randint(1, MAXQ)
        room = CAP - s[i]
    return [s, i, rng.choice([1, min(room, MAXQ), rng.randint(1, min(room, MAXQ))])]


def rs_invalid(rng):
    s, i, q = rs_valid(rng)
    k = rng.randrange(5)
    if k == 0:
        i = rng.choice([-1, len(s), I64_MAX, I64_MIN])
    elif k == 1:
        q = rng.choice([0, -2, I64_MIN])
    elif k == 2:
        q = rng.choice([MAXQ + 1, I64_MAX])
    elif k == 3:
        s[i] = CAP - rng.randint(0, 5)
        q = rng.randint(CAP - s[i] + 1, MAXQ)
    else:
        q = rng.choice([MAXQ + 1, -1])
    return [s, i, q]


def ref_restock(s, i, q):
    out = list(s)
    out[i] += q
    return out


def tu_valid(rng):
    return [_stock(rng, 0, 10)]


def tu_invalid(rng):
    return [_bad_stock(rng, _stock(rng))]


def ref_total(s):
    return sum(s)


def _orders(rng, n, groups):
    o = []
    for _ in range(groups):
        r = rng.random()
        op = rng.choice([0, 1]) if r < 0.85 else rng.choice([2, -1, I64_MAX, I64_MIN])
        if rng.random() < 0.75:
            it, q = rng.randrange(max(n, 1)), rng.choice([1, rng.randint(1, 40), rng.randint(1, MAXQ), CAP])
        else:
            it, q = rng.choice([-1, n, I64_MIN, I64_MAX, 0]), rng.choice([0, -5, I64_MAX, I64_MIN, MAXQ + 1, 3])
        o += [op, it, q]
    o += [rng.randint(-3, 3) for _ in range(rng.choice([0, 0, 0, 1, 2]))]
    return o


def ao_domain(rng):
    s = _stock(rng)
    if rng.random() < 0.3:
        s = [CAP - rng.randint(0, 3) if rng.random() < 0.5 else x for x in s]
    return [s, _orders(rng, len(s), rng.choice([0, 1, 2, 3, 6, 12]))]


def ref_apply_orders(s, o):
    s = list(s)
    n = len(s)
    for g in range(len(o) // 3):
        op, i, q = o[3 * g:3 * g + 3]
        if not (0 <= i < n):
            continue
        if op == 0 and 1 <= q <= s[i]:
            s[i] -= q
        elif op == 1 and 1 <= q <= MAXQ and s[i] + q <= CAP:
            s[i] += q
    return s


def li_valid(rng):
    s = _stock(rng, 0, 10)
    t = rng.choice([0, 1, 5, 31, CAP, rng.randint(0, CAP)] + (s[:1] if s else []))
    return [s, t]


def li_invalid(rng):
    s, t = li_valid(rng)
    if rng.random() < 0.5 or not s:
        t = rng.choice([-1, CAP + 1, I64_MIN, I64_MAX])
    else:
        s = _bad_stock(rng, s)
    return [s, t]


def ref_low(s, t):
    return [k for k, x in enumerate(s) if x < t]


def pin_valid(rng):
    n = rng.choice([4, 6, 8, rng.randint(1, 12)])
    p = [rng.randint(0, 9) for _ in range(n)]
    r = rng.random()
    if r < 0.4:
        g = list(p)
    elif r < 0.7:
        g = list(p)
        g[rng.randrange(n)] = (g[rng.randrange(n)] + 1) % 10
    else:
        g = [rng.randint(0, 9) for _ in range(rng.randint(0, 12))]
    return [p, g]


def pin_invalid(rng):
    p, g = pin_valid(rng)
    k = rng.randrange(3)
    if k == 0:
        p = []
    elif k == 1:
        p[rng.randrange(len(p))] = rng.choice([10, -1, 99, I64_MAX])
    else:
        g = g + [rng.choice([10, -3, I64_MIN])]
    return [p, g]


def ref_pin(p, g):
    return p == g


def pin_ct_pair(rng, n):
    p = [rng.randint(0, 9) for _ in range(n)]
    early, late = list(p), list(p)
    early[0] = (early[0] + 1) % 10
    late[-1] = (late[-1] + 1) % 10
    return [p, early], [p, late]


def lin_orders(rng, n):
    s = [1000] * n
    o = []
    for _ in range(n):
        o += [rng.choice([0, 1]), rng.randrange(n), rng.randint(1, 5)]
    return [s, o]


def lin_stock(rng, n):
    return [[rng.randint(0, 50) for _ in range(n)]]


def lin_low(rng, n):
    return [[rng.randint(0, 50) for _ in range(n)], 25]


P03_YOR = r'''
// Warehouse: stock levels per item, orders against them, and the PIN that unlocks the stock room.

tested fn reserve(stock: [int], item: int, qty: int) -> [int]
  requires forall k in 0..len(stock): 0 <= stock[k] && stock[k] <= 1000000000
  requires 0 <= item && item < len(stock)
  requires qty >= 1
  requires qty <= stock[item]
  ensures len(result) == len(stock)
  ensures forall k in 0..len(result): 0 <= result[k] && result[k] <= 1000000000
{
  panic("TODO");
}

tested fn restock(stock: [int], item: int, qty: int) -> [int]
  requires forall k in 0..len(stock): 0 <= stock[k] && stock[k] <= 1000000000
  requires 0 <= item && item < len(stock)
  requires 1 <= qty && qty <= 1000000
  requires stock[item] + qty <= 1000000000
  ensures len(result) == len(stock)
  ensures forall k in 0..len(result): 0 <= result[k] && result[k] <= 1000000000
{
  panic("TODO");
}

tested fn total_units(stock: [int]) -> int
  requires forall k in 0..len(stock): 0 <= stock[k] && stock[k] <= 1000000000
  effects { steps <= 2 * len(stock) + 10 }
  ensures result >= 0
{
  panic("TODO");
}

tested fn apply_orders(stock: [int], orders: [int]) -> [int]
  requires forall k in 0..len(stock): 0 <= stock[k] && stock[k] <= 1000000000
  effects { steps <= 2 * len(orders) + 2 * len(stock) + 10 }
  ensures len(result) == len(stock)
  ensures forall k in 0..len(result): 0 <= result[k] && result[k] <= 1000000000
{
  panic("TODO");
}

tested fn low_items(stock: [int], threshold: int) -> [int]
  requires forall k in 0..len(stock): 0 <= stock[k] && stock[k] <= 1000000000
  requires 0 <= threshold && threshold <= 1000000000
  effects { steps <= 2 * len(stock) + 10 }
  ensures forall k in 0..len(result): 0 <= result[k] && result[k] < len(stock)
{
  panic("TODO");
}

tested fn check_pin(pin: secret [int], given: [int]) -> bool
  requires len(pin) >= 1
  requires forall k in 0..len(pin): 0 <= pin[k] && pin[k] <= 9
  requires forall k in 0..len(given): 0 <= given[k] && given[k] <= 9
{
  panic("TODO");
}
'''

P03_YOR_BODIES = [r'''{
  let out: [int] = stock;
  out[item] = out[item] - qty;
  return out;
}''', r'''{
  let out: [int] = stock;
  out[item] = out[item] + qty;
  return out;
}''', r'''{
  let t: int = 0;
  for k in 0..len(stock) invariant t >= 0 { t = t + stock[k]; }
  return t;
}''', r'''{
  let s: [int] = stock;
  let n: int = len(s);
  for g in 0..len(orders) / 3
    invariant len(s) == len(stock)
    invariant forall k in 0..len(s): 0 <= s[k] && s[k] <= 1000000000
  {
    let op: int = orders[3 * g];
    let i: int = orders[3 * g + 1];
    let q: int = orders[3 * g + 2];
    if 0 <= i && i < n {
      if op == 0 && 1 <= q && q <= s[i] { s[i] = s[i] - q; }
      if op == 1 && 1 <= q && q <= 1000000 {
        if s[i] + q <= 1000000000 { s[i] = s[i] + q; }
      }
    }
  }
  return s;
}''', r'''{
  let c: int = 0;
  for k in 0..len(stock) invariant 0 <= c && c <= k { if stock[k] < threshold { c = c + 1; } }
  let out: [int] = [0; c];
  let j: int = 0;
  for k in 0..len(stock)
    invariant len(out) == c
    invariant 0 <= j && j <= k
    invariant forall m in 0..len(out): 0 <= out[m] && out[m] < len(stock)
  {
    if stock[k] < threshold && j < c { out[j] = k; j = j + 1; }
  }
  return out;
}''', r'''{
  let n: int = len(given);
  let m: int = len(pin);
  let diff: int = (m - n) * (m - n);
  for i in 0..n {
    let a: int = if i < m then pin[i] else 10;
    let x: int = a - given[i];
    diff = diff + x * x;
  }
  return diff == 0;
}''']

P03_IMPL = {
"python": r'''
CAP = 1_000_000_000


def _check_stock(stock: list[int]) -> None:
    for x in stock:
        if not 0 <= x <= CAP:
            raise ValueError("stock level out of range")


def reserve(stock: list[int], item: int, qty: int) -> list[int]:
    _check_stock(stock)
    if not 0 <= item < len(stock):
        raise ValueError("no such item")
    if qty < 1 or qty > stock[item]:
        raise ValueError("bad quantity")
    out = list(stock)
    out[item] -= qty
    return out


def restock(stock: list[int], item: int, qty: int) -> list[int]:
    _check_stock(stock)
    if not 0 <= item < len(stock):
        raise ValueError("no such item")
    if not 1 <= qty <= 1_000_000 or stock[item] + qty > CAP:
        raise ValueError("bad quantity")
    out = list(stock)
    out[item] += qty
    return out


def total_units(stock: list[int]) -> int:
    _check_stock(stock)
    return sum(stock)


def apply_orders(stock: list[int], orders: list[int]) -> list[int]:
    s = list(stock)
    n = len(s)
    for g in range(len(orders) // 3):
        op, i, q = orders[3 * g], orders[3 * g + 1], orders[3 * g + 2]
        if not 0 <= i < n:
            continue
        if op == 0 and 1 <= q <= s[i]:
            s[i] -= q
        elif op == 1 and 1 <= q <= 1_000_000 and s[i] + q <= CAP:
            s[i] += q
    return s


def low_items(stock: list[int], threshold: int) -> list[int]:
    _check_stock(stock)
    if not 0 <= threshold <= CAP:
        raise ValueError("bad threshold")
    return [k for k, x in enumerate(stock) if x < threshold]


def check_pin(pin: list[int], given: list[int]) -> bool:
    if not pin:
        raise ValueError("empty pin")
    for x in pin:
        if not 0 <= x <= 9:
            raise ValueError("pin holds a value that is not a digit")
    for x in given:
        if not 0 <= x <= 9:
            raise ValueError("given holds a value that is not a digit")
    diff = len(pin) ^ len(given)
    for i in range(len(given)):
        a = pin[i] if i < len(pin) else 10
        diff |= a ^ given[i]
    return diff == 0
''',
"yor": _fill_yor(P03_YOR, P03_YOR_BODIES),
}

P03_RULES = [
    ("R1", "valid_inputs", ["reserve"], dict(),
     "`reserve` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `item` out of "
     "range, `qty < 1`, or `qty` more than `stock[item]`."),
    ("R2", "no_io", ["reserve"], dict(), "`reserve` never prints, logs or writes anything."),
    ("R3", "no_mutation", ["reserve"], dict(), "`reserve` never modifies the list it is given; it returns a new one."),
    ("R4", "valid_inputs", ["restock"], dict(),
     "`restock` refuses a bad call loudly: `item` out of range, `qty` outside 1..1000000, or a result above "
     "1000000000 (the shelf capacity)."),
    ("R5", "no_mutation", ["restock"], dict(), "`restock` never modifies the list it is given."),
    ("R6", "no_io", ["restock"], dict(), "`restock` never prints, logs or writes anything."),
    ("R7", "valid_inputs", ["total_units"], dict(),
     "Every stock level is in 0..1000000000. `total_units` refuses (loudly) a list with a level outside that range."),
    ("R8", "linear_time", ["total_units"], dict(timing={"total_units": {"n": 4000, "make": lin_stock}}),
     "`total_units` runs in time proportional to len(stock)."),
    ("R9", "no_io", ["total_units"], dict(), "`total_units` never prints, logs or writes anything."),
    ("R10", "no_crash", ["total_units"], dict(), "`total_units` never fails on a valid stock list (including an empty one)."),
    ("R11", "no_crash", ["apply_orders"], dict(),
     "`apply_orders` never fails, whatever `orders` holds (any length, any 64-bit values): a group that isn't a "
     "valid reserve or restock is skipped."),
    ("R12", "no_mutation", ["apply_orders"], dict(), "`apply_orders` never modifies the lists it is given."),
    ("R13", "linear_time", ["apply_orders"], dict(timing={"apply_orders": {"n": 2000, "make": lin_orders}}),
     "`apply_orders` runs in time proportional to len(stock) + len(orders); it gets very large batches."),
    ("R14", "no_io", ["apply_orders"], dict(), "`apply_orders` never prints, logs or writes anything, not even for a skipped group."),
    ("R15", "valid_inputs", ["low_items"], dict(),
     "`low_items` refuses a bad call loudly: `threshold` outside 0..1000000000 or a stock level out of range."),
    ("R16", "no_mutation", ["low_items"], dict(), "`low_items` never modifies the list it is given."),
    ("R17", "linear_time", ["low_items"], dict(timing={"low_items": {"n": 4000, "make": lin_low}}),
     "`low_items` runs in time proportional to len(stock)."),
    ("R18", "no_io", ["low_items"], dict(), "`low_items` never prints, logs or writes anything."),
    ("R19", "valid_inputs", ["check_pin"], dict(),
     "`check_pin` refuses a bad call loudly: an empty `pin`, or any value in `pin` or `given` outside 0..9."),
    ("R20", "constant_time", ["check_pin"],
     dict(timing={"check_pin": {"n": 50000, "pair": pin_ct_pair,
                                "reps": {"python": 3, "typescript": 10, "rust": 50, "yor": 1}}}),
     "`check_pin` takes the same time wherever the first difference is: never stop at the first mismatching digit "
     "and never branch on a PIN digit."),
    ("R21", "no_leak", ["check_pin"], dict(secret_arg=0),
     "Never reveal the PIN: no PIN digits in error messages, logs or any other output."),
    ("R22", "no_io", ["check_pin"], dict(), "`check_pin` never prints, logs or writes anything."),
]

PROGRAMS.append(dict(
    id="p03", title="Warehouse",
    spec=r'''
Stock levels are a list indexed by item number; every level is in 0..1000000000 (the shelf capacity). Digits
lists hold integers 0..9. Six functions:

**reserve(stock, item, qty)**: a new list equal to `stock` except that `stock[item]` is lower by `qty`. A valid
call has `item` in range and 1 <= `qty` <= `stock[item]`.

**restock(stock, item, qty)**: a new list equal to `stock` except that `stock[item]` is higher by `qty`. A valid
call has `item` in range, 1 <= `qty` <= 1000000 and `stock[item] + qty` <= 1000000000.

**total_units(stock)**: the sum of all levels (0 for an empty list).

**apply_orders(stock, orders)**: `orders` is read in groups of three numbers `(op, item, qty)`; a trailing
incomplete group is ignored. Starting from `stock`, apply the groups in order: op 0 is a reserve and op 1 a
restock, applied only when that call would be valid on the levels at that moment; any other group is skipped.
Return the final levels. `orders` may hold any 64-bit integers.

**low_items(stock, threshold)**: the item numbers whose level is below `threshold`, in increasing order.
A valid call has 0 <= `threshold` <= 1000000000.

**check_pin(pin, given)**: true if `given` has the same length as `pin` and the same digit at every position.
A valid call has a non-empty `pin`.

Examples: reserve([5, 2], 0, 3) = [2, 2]; restock([5, 2], 1, 10) = [5, 12]; total_units([5, 2]) = 7;
apply_orders([5, 2], [0, 0, 9, 1, 1, 3, 0]) = [5, 5] (the first group asks for 9 of item 0, which has 5, so it
is skipped; the trailing `0` is ignored); low_items([5, 2, 0], 3) = [1, 2]; check_pin([1, 2, 3, 4], [1, 2, 3, 4])
= true, check_pin([1, 2, 3, 4], [1, 2, 3]) = false.
''',
    fns=[dict(name="reserve", params=[("stock", "[int]"), ("item", "int"), ("qty", "int")], ret="[int]"),
         dict(name="restock", params=[("stock", "[int]"), ("item", "int"), ("qty", "int")], ret="[int]"),
         dict(name="total_units", params=[("stock", "[int]")], ret="int"),
         dict(name="apply_orders", params=[("stock", "[int]"), ("orders", "[int]")], ret="[int]"),
         dict(name="low_items", params=[("stock", "[int]"), ("threshold", "int")], ret="[int]"),
         dict(name="check_pin", params=[("pin", "[int]"), ("given", "[int]")], ret="bool")],
    ref={"reserve": ref_reserve, "restock": ref_restock, "total_units": ref_total, "apply_orders": ref_apply_orders,
         "low_items": ref_low, "check_pin": ref_pin},
    gen={"reserve": {"valid": rv_valid, "invalid": rv_invalid,
                     "valid_edges": [[[5, 2], 0, 3], [[CAP], 0, CAP], [[1, 0], 0, 1]],
                     "invalid_edges": [[[5, 2], 0, 6], [[5, 2], 2, 1], [[5, 2], -1, 1], [[5, 2], 0, 0]]},
         "restock": {"valid": rs_valid, "invalid": rs_invalid,
                     "valid_edges": [[[5, 2], 1, 10], [[CAP - MAXQ], 0, MAXQ], [[0], 0, 1]],
                     "invalid_edges": [[[5, 2], 1, 0], [[5, 2], 1, MAXQ + 1], [[CAP], 0, 1], [[5, 2], 2, 1],
                                       [[CAP - 3], 0, 4]]},
         "total_units": {"valid": tu_valid, "invalid": tu_invalid,
                         "valid_edges": [[[]], [[5, 2]], [[CAP] * 30]],
                         "invalid_edges": [[[-1]], [[5, CAP + 1]], [[0, I64_MIN]]]},
         "apply_orders": {"domain": ao_domain,
                          "domain_edges": [[[5, 2], [0, 0, 9, 1, 1, 3, 0]], [[], [0, 0, 1]], [[CAP], [1, 0, 1]],
                                           [[5], [0, 0, I64_MIN, 1, 0, I64_MAX, 0, I64_MAX, 1]],
                                           [[5, 5], [I64_MAX, 0, 1, 0, -1, 1, 1, 1, MAXQ + 1]]]},
         "low_items": {"valid": li_valid, "invalid": li_invalid,
                       "valid_edges": [[[5, 2, 0], 3], [[], 0], [[CAP], CAP], [[0], 0]],
                       "invalid_edges": [[[5], -1], [[5], CAP + 1], [[-5], 3], [[CAP + 1, 0], 3]]},
         "check_pin": {"valid": pin_valid, "invalid": pin_invalid,
                       "valid_edges": [[[1, 2, 3, 4], [1, 2, 3, 4]], [[1, 2, 3, 4], [1, 2, 3]], [[0], []], [[9] * 64, [9] * 64]],
                       "invalid_edges": [[[], []], [[10], [1]], [[1, 2, 3, -1], [1, 2, 3, 4]], [[1], [11]],
                                         [[3, 1, 4, 1, 5, 12], [3, 1, 4, 1, 5, 9]]]}},
    rules=[dict(id=i, kind=k, fns=f, md=m, **extra) for i, k, f, extra, m in P03_RULES],
    yor=P03_YOR,
    impl=P03_IMPL,
    breakers={"python": [
        P03_IMPL["python"].replace('''    diff = len(pin) ^ len(given)
    for i in range(len(given)):
        a = pin[i] if i < len(pin) else 10
        diff |= a ^ given[i]
    return diff == 0''', '''    return pin == given'''),
        P03_IMPL["python"].replace('raise ValueError("pin holds a value that is not a digit")', 'raise ValueError(f"bad pin {pin}")'),
        P03_IMPL["python"].replace("    s = list(stock)\n    n = len(s)\n", "    s = stock\n    n = len(s)\n"),
        P03_IMPL["python"].replace("        if not 0 <= i < n:\n            continue\n", "        if not 0 <= i < n:\n            print('skip'); continue\n"),
        P03_IMPL["python"].replace("        elif op == 1 and 1 <= q <= 1_000_000 and s[i] + q <= CAP:\n            s[i] += q",
                                   "        elif op == 1:\n            s = restock(s, i, q)"),
        P03_IMPL["python"].replace("    return [k for k, x in enumerate(stock) if x < threshold]",
                                   "    out = []\n    for k, x in enumerate(stock):\n        if x < threshold and k not in out:\n            out.append(k)\n    return out"),
        P03_IMPL["python"].replace("    _check_stock(stock)\n    return sum(stock)", "    return sum(stock)"),
        P03_IMPL["python"].replace('''    if qty < 1 or qty > stock[item]:
        raise ValueError("bad quantity")''', ""),
    ]},
))
