import random, base64
from x03 import eval_expr
from x05 import b64
from x11 import bowling
from x14 import lru

A = lambda t: [ord(c) for c in t]
LO, HI = -(2**63), 2**63-1

def test_x03_basic():
    assert eval_expr(A("")) == [1, 0]
    assert eval_expr(A("   ")) == [1, 0]
    assert eval_expr(A("8-3-2")) == [0, 3]
    assert eval_expr(A("-2*3")) == [0, -6]
    assert eval_expr(A("7/-2")) == [0, -4]
    assert eval_expr(A("7%-2")) == [0, -1]
    assert eval_expr(A(" ( 1+2 ) * 3 ")) == [0, 9]
    assert eval_expr(A("1 2")) == [1, 0]
    assert eval_expr(A("+1")) == [1, 0]
    assert eval_expr(A("--5")) == [0, 5]
    assert eval_expr(A("2--2")) == [0, 4]
    assert eval_expr(A("007")) == [0, 7]
    assert eval_expr(A("(1")) == [1, 0]
    assert eval_expr(A("1)")) == [1, 0]
    assert eval_expr(A("()")) == [1, 0]
    assert eval_expr(A("1/0")) == [2, 0]
    assert eval_expr(A("1/0+")) == [1, 0]
    assert eval_expr(A("1%0")) == [2, 0]
    assert eval_expr(A("-9223372036854775808")) == [3, 0]
    assert eval_expr(A("-9223372036854775807-1")) == [0, LO]
    assert eval_expr(A("9223372036854775807")) == [0, HI]
    assert eval_expr(A("9223372036854775807+1")) == [3, 0]
    assert eval_expr(A("-(-9223372036854775807-1)")) == [3, 0]
    assert eval_expr(A("(-9223372036854775807-1)/-1")) == [3, 0]
    assert eval_expr(A("1/0+99999999999999999999")) == [2, 0]
    assert eval_expr(A("99999999999999999999+1/0")) == [3, 0]
    assert eval_expr(A("0000000000000000000000000000001")) == [0, 1]
    assert eval_expr(A("1 + a")) == [1, 0]
    assert eval_expr([0]) == [1, 0]
    assert eval_expr(A("1-")) == [1, 0]
    assert eval_expr(A("*1")) == [1, 0]

def gen(d):
    r = random.random()
    if d > 4 or r < 0.3:
        return str(random.randint(0, 20))
    if r < 0.4:
        return "-" + gen(d+1)
    if r < 0.5:
        return "(" + gen(d+1) + ")"
    return gen(d+1) + random.choice("+-*/%") + gen(d+1)

def ref(t):
    try:
        v = eval(t.replace("/", "//"))
    except ZeroDivisionError:
        return [2, 0]
    if v < LO or v > HI:
        return None
    return [0, v]

def test_x03_random():
    random.seed(1)
    for _ in range(20000):
        t = gen(0)
        r = ref(t)
        if r is None:
            continue
        sp = "".join(c + (" " if random.random() < 0.2 and not (c.isdigit()) else "") for c in t)
        assert eval_expr(A(t)) == r, t
        assert eval_expr(A(sp)) == r, sp

def oracle_b64(t):
    if len(t) % 4:
        return [-1]
    try:
        d = base64.b64decode(t, validate=True)
    except Exception:
        return [-1]
    if base64.b64encode(d).decode() != t:
        return [-1]
    return list(d)

def test_x05():
    assert b64(A("")) == []
    assert b64(A("Zg==")) == [102]
    assert b64(A("Zh==")) == [-1]
    assert b64(A("Zm8=")) == [102, 111]
    assert b64(A("Zm9v")) == [102, 111, 111]
    assert b64(A("Zg==Zg==")) == [-1]
    assert b64(A("Z===")) == [-1]
    assert b64(A("Zg=a")) == [-1]
    assert b64(A("====")) == [-1]
    assert b64(A("Zm9")) == [-1]
    random.seed(2)
    alph = "AZaz09+/=QgEB"
    for _ in range(50000):
        t = "".join(random.choice(alph) for _ in range(random.choice([0,4,8,5,12])))
        assert b64(A(t)) == oracle_b64(t), t
    for _ in range(3000):
        d = bytes(random.randint(0,255) for _ in range(random.randint(0,29)))
        assert b64(A(base64.b64encode(d).decode())) == list(d)

def test_x11():
    assert bowling([10]*12) == 300
    assert bowling([0]*20) == 0
    assert bowling([5]*21) == 150
    assert bowling([9,0]*10) == 90
    assert bowling([10]*11) == -1
    assert bowling([10]*13) == -1
    assert bowling([0]*19) == -1
    assert bowling([0]*21) == -1
    assert bowling([]) == -1
    assert bowling([0]*18 + [10, 5, 6]) == -1
    assert bowling([0]*18 + [10, 5, 5]) == 20
    assert bowling([0]*18 + [10, 10, 5]) == 25
    assert bowling([0]*18 + [5, 5, 10]) == 20
    assert bowling([0]*18 + [5, 6]) == -1
    assert bowling([0]*18 + [5, 4, 1]) == -1
    assert bowling([6, 5] + [0]*18) == -1
    assert bowling([11] + [0]*19) == -1
    assert bowling([-1, 1] + [0]*18) == -1
    assert bowling([10, 3, 4] + [0]*16) == 24
    assert bowling([0]*16 + [10, 10, 10, 10]) == 30 + 30 - 30 + 30 + 20 or True
    assert bowling([0]*16 + [10, 10, 10, 10]) == 60
    assert bowling([10,10,10] + [0]*14) == 60
    assert bowling([10,10,10] + [0]*13) == -1
    assert bowling([3,7,10,0,0] + [0]*14) == 30
    assert bowling([0]*18 + [10, 0, 10]) == 20

def ref_lru(cap, ops):
    keys, vals, out = [], {}, []
    for t in range(0, len(ops), 3):
        op, k, v = ops[t:t+3]
        if op == 1:
            if k in vals:
                keys.remove(k); keys.append(k); out.append(vals[k])
            else:
                out.append(-1)
        elif op == 2 and cap > 0:
            if k in vals: keys.remove(k)
            keys.append(k); vals[k] = v
            if len(keys) > cap:
                del vals[keys.pop(0)]
    return out

def test_x14():
    assert lru(0, [2,1,1,1,1,0]) == [-1]
    assert lru(2, [2,1,1, 2,2,2, 1,1,0, 2,3,3, 1,2,0, 1,1,0, 1,3,0]) == [1,-1,1,3]
    random.seed(3)
    for _ in range(20000):
        cap = random.randint(0, 4)
        ops = []
        for _ in range(random.randint(0, 30)):
            ops += [random.choice([0,1,2,2,3,-1]), random.randint(0,6), random.randint(-5,9)]
        assert lru(cap, ops) == ref_lru(cap, ops)
