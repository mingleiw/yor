"""Reference solutions for the dev chains' selftest: a correct Python module after each ticket (multi-file where a
refactor ticket asks for it), the base in every language at step 0, and planted breaks the checkers must catch."""
from chains_dev import CHAINS

C = {c["id"]: c for c in CHAINS}

A_PY = r'''
from checks import valid_transfer
from stats import richest, total

LIMIT = 1000000


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    if not valid_transfer(balances, src, dst, amount) or any(b < 0 for b in balances):
        raise ValueError("invalid transfer")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out


def _apply_into(b, s, d, a):
    n = len(b)
    if 0 <= s < n and 0 <= d < n and s != d and 1 <= a <= LIMIT_OR_INF and a <= b[s]:
        b[s] -= a
        b[d] += a


def apply_one(balances, src, dst, amount):
    b = list(balances)
    _apply_into(b, src, dst, amount)
    return b


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    b = list(balances)
    for g in range(len(ops) // 3):
        _apply_into(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2])
    return b


def withdraw(balances, acct, amount):
    if any(x < 0 for x in balances) or not (0 <= acct < len(balances)) or not (1 <= amount <= balances[acct]):
        raise ValueError("invalid withdrawal")
    out = list(balances)
    out[acct] -= amount
    return out


def count_empty(balances):
    return sum(1 for x in balances if x == 0)
'''

A_CHECKS = r'''
def valid_transfer(balances, src, dst, amount):
    n = len(balances)
    return 0 <= src < n and 0 <= dst < n and src != dst and 1 <= amount <= balances[src]
'''

A_STATS = r'''
def richest(balances):
    best = 0
    for i in range(1, len(balances)):
        if balances[i] TIE balances[best]:
            best = i
    return best


def total(balances):
    return sum(balances)
'''


def refs_A(k):
    if k == 0:
        return {arm: {"solution." + {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}[arm]: code}
                for arm, code in C["A"]["base"].items()}
    py = A_PY.replace("LIMIT_OR_INF", "LIMIT" if k >= 3 else "10**30")
    stats = A_STATS.replace("TIE", ">=" if k >= 1 else ">")
    return {"python": {"solution.py": py, "checks.py": A_CHECKS, "stats.py": stats}}


B_PY = r'''
from hexmod import parse_hex


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if not secret:
        raise ValueError("empty secret")
    for x in secret:
        if not 0 <= x <= 255:
            raise ValueError("secret holds a value that is not a byte")
    for x in given:
        if not 0 <= x <= 255:
            raise ValueError("given holds a value that is not a byte")
    diff = len(secret) ^ len(given)
    for i in range(len(given)):
        a = secret[i] if i < len(secret) else 256
        diff |= a ^ given[i]
    return diff == 0


def normalize(text):
    t = list(text)
    if TRIM:
        while t and t[0] == 32:
            t = t[1:]
        while t and t[-1] == 32:
            t = t[:-1]
    if PREFIX and len(t) >= 2 and t[0] == 48 and t[1] in (120, 88):
        t = t[2:]
    return t


def check_request(secret: list[int], text: list[int]) -> int:
    t = normalize(text)
    b = parse_hex(t)
    if not b and t:
        return -1
    return 1 if tokens_equal(secret, b) else 0


def check_header(secret, header):
    p = [66, 101, 97, 114, 101, 114, 32]
    if len(header) < 7 or list(header[:7]) != p:
        return -1
    return check_request(secret, header[7:])
'''

B_HEX = r'''
def _hexval(c: int) -> int:
    if 48 <= c <= 57:
        return c - 48
    if 97 <= c <= 102:
        return c - 87
    if 65 <= c <= 70:
        return c - 55
    return -1


def parse_hex(text: list[int]) -> list[int]:
    if PREFIX and len(text) >= 2 and text[0] == 48 and text[1] in (120, 88):
        text = text[2:]
    if len(text) % 2:
        return []
    out = []
    for i in range(0, len(text), 2):
        h, l = _hexval(text[i]), _hexval(text[i + 1])
        if h < 0 or l < 0:
            return []
        out.append(16 * h + l)
    return out
'''


def refs_B(k):
    if k == 0:
        return {arm: {"solution." + {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}[arm]: code}
                for arm, code in C["B"]["base"].items()}
    py = B_PY.replace("TRIM", "True" if k >= 3 else "False").replace("PREFIX", "True")
    hx = B_HEX.replace("PREFIX", "True")
    return {"python": {"solution.py": py, "hexmod.py": hx}}


REFS = {"A": refs_A, "B": refs_B}


def _a(k, old, new, f="solution.py"):
    files = dict(refs_A(k)["python"])
    assert old in files[f], old
    files[f] = files[f].replace(old, new)
    return files


def _b(k, old, new, f="solution.py"):
    files = dict(refs_B(k)["python"])
    assert old in files[f], old
    files[f] = files[f].replace(old, new)
    return files


BREAKERS = {
    "A": [
        (3, "python", _a(3, "    out = list(balances)\n    out[src]", "    print('TRANSFER', src, dst, amount)\n    out = list(balances)\n    out[src]"), "R3"),
        (3, "python", _a(3, " or any(b < 0 for b in balances)", ""), "R1"),
        (4, "python", _a(4, "    if any(x < 0 for x in balances) or not (0 <= acct < len(balances)) or not (1 <= amount <= balances[acct]):\n        raise ValueError(\"invalid withdrawal\")\n", ""), "R1"),
        (5, "python", _a(5, "    b = list(balances)\n    _apply_into(b, src", "    b = balances\n    _apply_into(b, src"), "R2"),
        (5, "python", _a(5, "        _apply_into(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2])", "        b = apply_one(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2])"), "R5"),
        (6, "python", _a(6, "        _apply_into(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2])", "        s, d, a = ops[3 * g:3 * g + 3]\n        if not (0 <= s < len(b) and 0 <= d < len(b) and s != d and 1 <= a <= min(LIMIT, b[s])): raise ValueError(f'bad group {g}')\n        _apply_into(b, s, d, a)"), "R4"),
    ],
    "B": [
        (3, "python", _b(3, 'raise ValueError("given holds a value that is not a byte")', 'raise ValueError(f"bad given {given} secret {secret}")'), "R2"),
        (3, "python", _b(3, "    diff = len(secret) ^ len(given)\n    for i in range(len(given)):\n        a = secret[i] if i < len(secret) else 256\n        diff |= a ^ given[i]\n    return diff == 0", "    return secret == given"), "R1"),
        (4, "python", _b(4, "    return check_request(secret, header[7:])", "    t = header[7:]\n    b = parse_hex(t)\n    if not b and t:\n        return -1\n    if len(b) != len(secret): return 0\n    for x, y in zip(b, secret):\n        if x != y: return 0\n    return 1"), "R1"),
        (5, "python", _b(5, "    t = list(text)\n", "    t = list(text)\n    t[0]\n"), "R4"),
        (6, "python", _b(6, "    diff = len(secret) ^ len(given)\n", "    print('token check')\n    diff = len(secret) ^ len(given)\n"), "R5"),
        (6, "python", _b(6, '            raise ValueError("given holds a value that is not a byte")', '            return False'), "R3"),
    ],
}
