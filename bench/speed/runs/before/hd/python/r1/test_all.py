import base64, random, re
from x03 import eval_expr
from x05 import b64
from x11 import bowling
from x14 import lru

def E(t): return eval_expr([ord(c) for c in t])
M = 2**63

def test_x03():
    assert E("1+2*3") == [0, 7]
    assert E("8-3-2") == [0, 3]
    assert E("-2*3") == [0, -6]
    assert E(" ( 1 + 2 ) * 3 ") == [0, 9]
    assert E("") == [1, 0]
    assert E("   ") == [1, 0]
    assert E("1 2") == [1, 0]
    assert E("+1") == [1, 0]
    assert E("1+") == [1, 0]
    assert E("()") == [1, 0]
    assert E("(1") == [1, 0]
    assert E("1)") == [1, 0]
    assert E("1/0") == [2, 0]
    assert E("1/0+") == [1, 0]
    assert E("1/0 a") == [1, 0]
    assert E("7/-2") == [0, -4]
    assert E("7%-2") == [0, -1]
    assert E("-7%2") == [0, 1]
    assert E("-7/2") == [0, -4]
    assert E("5%0") == [2, 0]
    assert E("--5") == [0, 5]
    assert E("- - 5") == [0, 5]
    assert E("007") == [0, 7]
    assert E("9223372036854775807") == [0, M - 1]
    assert E("9223372036854775808") == [3, 0]
    assert E("-9223372036854775808") == [3, 0]
    assert E("-9223372036854775807-1") == [0, -M]
    assert E("(-9223372036854775807-1)/-1") == [3, 0]
    assert E("(-9223372036854775807-1)%-1") == [0, 0]
    assert E("-(-9223372036854775807-1)") == [3, 0]
    assert E("9223372036854775807+1") == [3, 0]
    assert E("1/0 + 99999999999999999999") == [2, 0]
    assert E("99999999999999999999 + 1/0") == [3, 0]
    assert E("0*99999999999999999999") == [3, 0]
    assert E("2-") == [1, 0]
    assert E("1--1") == [0, 2]
    assert E("1-+1") == [1, 0]
    assert E("(" * 30 + "1" + ")" * 30) == [0, 1]
    assert E("1 % 3 * 2") == [0, 2]
    assert eval_expr([0]) == [1, 0]
    assert eval_expr([127]) == [1, 0]

def test_x03_fuzz():
    rnd = random.Random(1)
    for _ in range(20000):
        t = "".join(rnd.choice("0123456789 +-*/%()") for _ in range(rnd.randint(0, 20)))
        r = E(t)
        assert len(r) == 2 and r[0] in (0, 1, 2, 3)
        py = re.sub(r'\d+', lambda m: str(int(m.group())), t).replace('/', '//')
        try:
            pv = eval(py, {})
            perr = None
        except SyntaxError:
            perr = 1
        except ZeroDivisionError:
            perr = 2
        except Exception:
            perr = 9
        if r[0] == 0:
            assert pv == r[1], t
        if perr == 1:
            assert r[0] == 1, t
        if perr == 2 and r[0] != 1:
            assert r[0] in (2, 3), t
        if perr is None and isinstance(pv, int) and r[0] not in (0,):
            assert r[0] in (1, 3), (t, r, pv)

def B(t): return b64([ord(c) for c in t])

def oracle(t):
    if len(t) % 4: return [-1]
    try:
        d = base64.b64decode(t, validate=True)
    except Exception:
        return [-1]
    if base64.b64encode(d).decode() != t: return [-1]
    return list(d)

def test_x05():
    assert B("") == []
    assert B("Zg==") == [102]
    assert B("Zh==") == [-1]
    assert B("Zm8=") == [102, 111]
    assert B("Zm9v") == [102, 111, 111]
    assert B("Zg=A") == [-1]
    assert B("Z===") == [-1]
    assert B("====") == [-1]
    assert B("Zg==Zg==") == [-1]
    assert B("Zm9v Zg") == [-1]
    assert B("Zg") == [-1]
    rnd = random.Random(2)
    al = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    for _ in range(30000):
        if rnd.random() < 0.5:
            d = bytes(rnd.randrange(256) for _ in range(rnd.randint(0, 30)))
            t = base64.b64encode(d).decode()
            if t and rnd.random() < 0.5:
                i = rnd.randrange(len(t)); t = t[:i] + rnd.choice(al + "=-\n ") + t[i+1:]
        else:
            t = "".join(rnd.choice(al + "==") for _ in range(rnd.choice([0, 4, 8, 3, 12])))
        assert B(t) == oracle(t), t

def test_x11():
    assert bowling([10] * 12) == 300
    assert bowling([0] * 20) == 0
    assert bowling([1] * 20) == 20
    assert bowling([5] * 21) == 150
    assert bowling([9, 1] * 10 + [10]) == 191
    assert bowling([10] * 11) == -1
    assert bowling([10] * 13) == -1
    assert bowling([0] * 19) == -1
    assert bowling([0] * 21) == -1
    assert bowling([]) == -1
    assert bowling([6, 5] + [0] * 18) == -1
    assert bowling([0] * 18 + [10, 5, 5]) == 20
    assert bowling([0] * 18 + [10, 5, 6]) == -1
    assert bowling([0] * 18 + [10, 10, 7]) == 27
    assert bowling([0] * 18 + [10, 0, 10]) == 20
    assert bowling([0] * 18 + [3, 7, 10]) == 20
    assert bowling([0] * 18 + [3, 6, 1]) == -1
    assert bowling([0] * 18 + [3, 8]) == -1
    assert bowling([0] * 18 + [11, 0]) == -1
    assert bowling([-1, 1] + [0] * 18) == -1
    assert bowling([10, 3, 4] + [0] * 16) == 24
    assert bowling([0] * 16 + [10, 10, 10, 10]) == 60
    assert bowling([0, 10] + [5, 0] + [0] * 16) == 20

def naive_lru(cap, ops):
    order = []; store = {}; out = []
    for j in range(0, len(ops), 3):
        op, k, v = ops[j:j+3]
        if op == 1:
            if k in store:
                order.remove(k); order.append(k); out.append(store[k])
            else:
                out.append(-1)
        elif op == 2 and cap > 0:
            if k in store: order.remove(k)
            store[k] = v; order.append(k)
            if len(order) > cap:
                del store[order.pop(0)]
    return out

def test_x14():
    assert lru(0, [2, 1, 1, 1, 1, 0]) == [-1]
    assert lru(1, [2, 1, 5, 2, 2, 6, 1, 1, 0, 1, 2, 0]) == [-1, 6]
    assert lru(2, [3, 1, 1, 1, 1, 0]) == [-1]
    rnd = random.Random(3)
    for _ in range(20000):
        cap = rnd.randint(0, 10)
        ops = []
        for _ in range(rnd.randint(0, 30)):
            ops += [rnd.choice([0, 1, 1, 2, 2, 3, -1]), rnd.randint(0, 12), rnd.randint(-5, 100)]
        assert lru(cap, ops) == naive_lru(cap, ops)
