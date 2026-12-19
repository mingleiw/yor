"""Check the assembler: decode the bytes it produced and compare them with
the assembly text the validator checked.

x86check.py proves things about assembly *text*. The assembler turns that
text into bytes, and the CPU runs the bytes, so without this step the
assembler would be trusted. Here yor reads the static ELF file itself,
decodes the machine code of every validated function with its own small
x86-64 decoder (written for exactly the instruction forms the compiler
emits, and refusing anything else), and checks, instruction by
instruction, that the bytes mean what the text says: same operation, same
registers, same immediates and displacements, and jumps, calls and
rip-relative operands that land on the addresses of the right labels and
symbols. It also reads the memory layout the validator assumes (globals and
heap below 2^40, the heap pointer and limit words initialized to the
arena's start and end) from the file.

Trusted instead: this decoder (about 250 lines, tested against gcc's
output on every build), the ELF loader in Linux, and the CPU decoding the
same bytes the same way."""
from __future__ import annotations

import re
import struct

REG64 = ["rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi",
         "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"]
REG8 = ["al", "cl", "dl", "bl"]
CC = ["o", "no", "b", "ae", "e", "ne", "be", "a", "s", "ns", "p", "np", "l", "ge", "le", "g"]
ALIASES = {"jz": "je", "jnz": "jne", "setz": "sete", "setnz": "setne", "jnae": "jb", "jnb": "jae", "jc": "jb",
           "jnc": "jae", "jna": "jbe", "jnbe": "ja", "jnge": "jl", "jnl": "jge", "jng": "jle", "jnle": "jg"}
GROUP1 = {0: "add", 1: "or", 4: "and", 5: "sub", 6: "xor", 7: "cmp"}
MASK = 2 ** 64 - 1


class DecodeError(Exception):
    pass


# ---------------------------------------------------------------- ELF

def read_elf(path):
    """(sections by name: (addr, offset, size, bytes), symbols: name -> addr, e_type)."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise DecodeError("not a little-endian 64-bit ELF file")
    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    if e_machine != 62:
        raise DecodeError("not an x86-64 ELF file")
    e_shoff, = struct.unpack_from("<Q", data, 40)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)
    raw = []
    for i in range(e_shnum):
        sh = struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize)
        raw.append(sh)
    shstr = raw[e_shstrndx]

    def name_at(table, off):
        start = table[4] + off
        end = data.index(b"\0", start)
        return data[start:end].decode()

    sections = {}
    for sh in raw:
        name = name_at(shstr, sh[0])
        sh_type, addr, offset, size = sh[1], sh[3], sh[4], sh[5]
        body = data[offset:offset + size] if sh_type != 8 else b""          # 8 = NOBITS (.bss)
        sections[name] = (addr, offset, size, body, sh)
    symbols = {}
    if ".symtab" in sections:
        symtab = sections[".symtab"][4]
        strtab = raw[symtab[6]]
        for i in range(symtab[5] // 24):
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from(
                "<IBBHQQ", data, symtab[4] + i * 24)
            if st_name:
                symbols[name_at(strtab, st_name)] = st_value
    return sections, symbols, e_type


def read_word(sections, addr):
    for name, (base, _, size, body, sh) in sections.items():
        if body and base <= addr and addr + 8 <= base + size and sh[3]:
            return struct.unpack_from("<Q", body, addr - base)[0]
    raise DecodeError(f"no initialized data at {addr:#x}")


# ---------------------------------------------------------------- decoder

def s32(b, i):
    return struct.unpack_from("<i", b, i)[0]


def s8(b, i):
    return struct.unpack_from("<b", b, i)[0]


class Decoder:
    def __init__(self, code: bytes, base: int):
        self.b, self.base = code, base

    def modrm(self, i, rex):
        """Decode a ModRM operand at byte i: (reg field, operand, next i)."""
        b = self.b
        m = b[i]
        mod, reg, rm = m >> 6, (m >> 3) & 7, m & 7
        reg |= 8 if rex & 4 else 0
        i += 1
        if mod == 3:
            return reg, ("reg", REG64[rm | (8 if rex & 1 else 0)]), i
        if rm == 4:
            sib = b[i]
            i += 1
            scale, index, sbase = 1 << (sib >> 6), ((sib >> 3) & 7) | (8 if rex & 2 else 0), sib & 7
            idx = None if index == 4 else REG64[index]
            if sbase == 5 and mod == 0:
                base, disp = None, s32(b, i)
                i += 4
            else:
                base = REG64[sbase | (8 if rex & 1 else 0)]
                disp = 0
            if mod == 1:
                disp = s8(b, i)
                i += 1
            elif mod == 2:
                disp = s32(b, i)
                i += 4
            if idx is None:
                scale = 1
            return reg, ("mem", base, idx, scale, disp), i
        if rm == 5 and mod == 0:
            disp = s32(b, i)
            i += 4
            return reg, ("rip", disp), i                      # resolved once the length is known
        base = REG64[rm | (8 if rex & 1 else 0)]
        disp = 0
        if mod == 1:
            disp = s8(b, i)
            i += 1
        elif mod == 2:
            disp = s32(b, i)
            i += 4
        return reg, ("mem", base, None, 1, disp), i

    def one(self, i):
        """Decode the instruction at offset i: (op, operands, length)."""
        b, start = self.b, i
        rep = False
        rex = 0
        if b[i] == 0xF3:
            rep = True
            i += 1
        if 0x40 <= b[i] <= 0x4F:
            rex = b[i] & 0xF
            i += 1
        w = bool(rex & 8)
        op = b[i]
        i += 1

        def fin(name, ops):
            n = i - start
            fixed = []
            for o in ops:
                if o[0] == "rip":
                    fixed.append(("abs", self.base + start + n + o[1]))
                else:
                    fixed.append(o)
            return name, fixed, n

        def need_w():
            if not w:
                raise DecodeError(f"32-bit operand size at {self.base + start:#x}")

        if rep:
            if op == 0xAB and w:
                return fin("rep stosq", [])
            if op == 0xA5 and w:
                return fin("rep movsq", [])
            raise DecodeError(f"unexpected rep prefix at {self.base + start:#x}")
        if 0x50 <= op <= 0x57:
            return fin("push", [("reg", REG64[(op - 0x50) | (8 if rex & 1 else 0)])])
        if 0x58 <= op <= 0x5F:
            return fin("pop", [("reg", REG64[(op - 0x58) | (8 if rex & 1 else 0)])])
        if op in (0x89, 0x8B, 0x01, 0x03, 0x29, 0x2B, 0x39, 0x3B, 0x85, 0x31, 0x33, 0x09, 0x0B, 0x21, 0x23):
            need_w()
            reg, rm, i = self.modrm(i, rex)
            name = {0x89: "mov", 0x8B: "mov", 0x01: "add", 0x03: "add", 0x29: "sub", 0x2B: "sub",
                    0x39: "cmp", 0x3B: "cmp", 0x85: "test", 0x31: "xor", 0x33: "xor", 0x09: "or", 0x0B: "or",
                    0x21: "and", 0x23: "and"}[op]
            r = ("reg", REG64[reg])
            to_rm = op in (0x89, 0x01, 0x29, 0x39, 0x85, 0x31, 0x09, 0x21)
            return fin(name, [rm, r] if to_rm else [r, rm])
        if op == 0xC7:
            need_w()
            reg, rm, i = self.modrm(i, rex)
            if reg & 7:
                raise DecodeError(f"bad C7 at {self.base + start:#x}")
            imm = s32(b, i)
            i += 4
            return fin("mov", [rm, ("imm", imm & MASK)])
        if 0xB8 <= op <= 0xBF:
            r = REG64[(op - 0xB8) | (8 if rex & 1 else 0)]
            if w:
                imm = struct.unpack_from("<Q", b, i)[0]
                i += 8
            else:
                imm = struct.unpack_from("<I", b, i)[0]              # zero-extended into the 64-bit register
                i += 4
            return fin("mov", [("reg", r), ("imm", imm)])
        if op in (0x81, 0x83):
            need_w()
            reg, rm, i = self.modrm(i, rex)
            if (reg & 7) not in GROUP1:
                raise DecodeError(f"unexpected group-1 operation at {self.base + start:#x}")
            if op == 0x81:
                imm = s32(b, i)
                i += 4
            else:
                imm = s8(b, i)
                i += 1
            return fin(GROUP1[reg & 7], [rm, ("imm", imm & MASK)])
        if op in (0x05, 0x2D, 0x3D, 0x35, 0xA9, 0x0D, 0x25):
            need_w()
            imm = s32(b, i)
            i += 4
            name = {0x05: "add", 0x2D: "sub", 0x3D: "cmp", 0x35: "xor", 0xA9: "test", 0x0D: "or", 0x25: "and"}[op]
            return fin(name, [("reg", "rax"), ("imm", imm & MASK)])
        if op == 0xF7:
            need_w()
            reg, rm, i = self.modrm(i, rex)
            sub = reg & 7
            if sub == 0:
                imm = s32(b, i)
                i += 4
                return fin("test", [rm, ("imm", imm & MASK)])
            if sub == 3:
                return fin("neg", [rm])
            if sub == 7:
                return fin("idiv", [rm])
            raise DecodeError(f"unexpected F7 /{sub} at {self.base + start:#x}")
        if op == 0x99:
            need_w()
            return fin("cqo", [])
        if op == 0x70 or 0x70 <= op <= 0x7F:
            d = s8(b, i)
            i += 1
            return fin("j" + CC[op - 0x70], [("target", self.base + i + d)])
        if op == 0xEB:
            d = s8(b, i)
            i += 1
            return fin("jmp", [("target", self.base + i + d)])
        if op == 0xE9:
            d = s32(b, i)
            i += 4
            return fin("jmp", [("target", self.base + i + d)])
        if op == 0xE8:
            d = s32(b, i)
            i += 4
            return fin("call", [("target", self.base + i + d)])
        if op == 0xC3:
            return fin("ret", [])
        if op == 0x0F:
            op2 = b[i]
            i += 1
            if 0x80 <= op2 <= 0x8F:
                d = s32(b, i)
                i += 4
                return fin("j" + CC[op2 - 0x80], [("target", self.base + i + d)])
            if 0x90 <= op2 <= 0x9F:
                reg, rm, i = self.modrm(i, rex)
                if rm[0] != "reg" or rm[1] != "rax" or rex & 1:
                    raise DecodeError(f"setcc to something other than al at {self.base + start:#x}")
                return fin("set" + CC[op2 - 0x90], [("reg8", "al")])
            if op2 == 0xAF:
                need_w()
                reg, rm, i = self.modrm(i, rex)
                return fin("imul", [("reg", REG64[reg]), rm])
            if op2 == 0xB6:
                reg, rm, i = self.modrm(i, rex)
                if rm[0] != "reg" or rm[1] != "rax" or rex & 1:
                    raise DecodeError(f"movzx from something other than al at {self.base + start:#x}")
                return fin("movzx", [("reg", REG64[reg]), ("reg8", "al")])    # 32- or 64-bit: both zero-extend
        raise DecodeError(f"unknown opcode {op:#x} at {self.base + start:#x}")


# ---------------------------------------------------------------- the text side

def parse_operand(t, labels, symbols):
    t = t.strip()
    if t in REG64:
        return ("reg", t)
    if t in REG8:
        return ("reg8", t)
    if re.fullmatch(r"-?\d+", t):
        return ("imm", int(t) & MASK)
    m = re.fullmatch(r"qword ptr \[([^\]]+)\]", t)
    if m:
        inner = m.group(1).replace(" ", "")
        mm = re.fullmatch(r"rip\+(\w+)", inner)
        if mm:
            return ("abs", symbols[mm.group(1)])
        mm = re.fullmatch(r"(\w+)(?:\+(\w+)\*(\d))?([+-]\d+)?", inner)
        if not mm:
            raise DecodeError(f"can't read operand {t!r}")
        base, idx, scale, disp = mm.group(1), mm.group(2), int(mm.group(3) or 1), int(mm.group(4) or 0)
        return ("mem", base, idx, scale if idx else 1, disp)
    if t in labels:
        return ("target", labels[t])
    if t in symbols:
        return ("target", symbols[t])
    raise DecodeError(f"can't read operand {t!r}")


def norm_op(op):
    if op.startswith("j") or op.startswith("set"):
        return ALIASES.get(op, op)
    return op


def check_binary(path, asm: str, names):
    """Decode every validated function in the ELF file at `path` and compare
    it with the assembly text. Returns a report dict; report['ok'] is the
    verdict."""
    from .x86check import split_functions
    sections, symbols, e_type = read_elf(path)
    problems, counts = [], {}
    if e_type != 2:
        problems.append("the binary is not a static, position-dependent executable (ET_EXEC)")
    text = sections.get(".text")
    if text is None:
        return {"ok": False, "problems": ["no .text section"], "instructions": {}}
    taddr, _, tsize, tbody, _ = text
    dec = Decoder(tbody, taddr)
    code = split_functions(asm, set(names))
    for n in names:
        sym = f"yor_{n}"
        if sym not in symbols:
            problems.append(f"{n}: symbol {sym} missing from the binary")
            continue
        ins = code[n]["ins"]
        off = symbols[sym] - taddr
        decoded, addrs = [], []
        try:
            for _ in ins:
                addrs.append(taddr + off)
                d = dec.one(off)
                decoded.append(d)
                off += d[2]
        except (DecodeError, IndexError, struct.error) as ex:
            problems.append(f"{n}: {ex}")
            continue
        index_of = {i: a for i, a in enumerate(addrs)}
        labels = {lab: index_of.get(i, taddr + off) for lab, i in code[n]["labels"].items()}
        for k, (t, d) in enumerate(zip(ins, decoded)):
            try:
                want = (norm_op(t.op), [parse_operand(a, labels, symbols) for a in t.args])
            except (DecodeError, KeyError) as ex:
                problems.append(f"{n}: line {t.line}: {ex}")
                break
            got = (norm_op(d[0]), d[1])
            if want != got:
                problems.append(f"{n}: line {t.line} `{t.text}` assembled to {got[0]} {got[1]} at {addrs[k]:#x}")
                break
        counts[n] = len(ins)
    # the memory layout the validator relies on
    layout = {}
    try:
        heap, hp, lim = symbols["yor_heap"], symbols["yor_hp"], symbols["yor_heap_limit"]
        from .compile import HEAP_BYTES
        layout = {"heap": hex(heap), "heap_end": hex(heap + HEAP_BYTES), "heap_ptr_word": hex(hp),
                  "heap_limit_word": hex(lim)}
        if not (heap % 16 == 0 and hp % 8 == 0 and lim % 8 == 0 and hp < heap and lim < heap
                and heap + HEAP_BYTES <= 2 ** 40):
            problems.append(f"memory layout differs from what the validator assumes: {layout}")
        if read_word(sections, hp) != heap or read_word(sections, lim) != heap + HEAP_BYTES:
            problems.append("the heap pointer or heap limit word is not initialized as the validator assumes")
    except (KeyError, DecodeError) as ex:
        problems.append(f"memory layout: {ex}")
    return {"ok": not problems, "problems": problems, "instructions": counts, "layout": layout}
