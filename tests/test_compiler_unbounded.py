"""The compiler on arrays and loops of any length: translation validation at
loop heads, the no-spurious-abort rule, the machine-level secret check, the
assembler check, and the binaries against the interpreter."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
EX = os.path.join(ROOT, "examples")

from yorc.lang import parse                               # noqa: E402
from yorc.compile import Gen, compile_program             # noqa: E402
from yorc.x86check import validate                        # noqa: E402

SRC = """
fn total(n: int) -> int
{
  let s: int = 0;
  let i: int = 0;
  while i < n {
    s = s + i;
    i = i + 1;
  }
  return s;
}

// The same, except from the seventh iteration on.
fn total_late_bug(n: int) -> int
{
  let s: int = 0;
  let i: int = 0;
  while i < n {
    if i == 6 { s = s + 1; }
    s = s + i;
    i = i + 1;
  }
  return s;
}

fn alias(n: int) -> int
{
  let a: [int] = [1, 2, 3];
  let b: [int] = a;
  b[0] = n;
  return a[0];
}

fn get(a: [int], i: int) -> int { return a[i]; }

fn ident(a: [int]) -> [int] { return a; }

fn grid(n: int) -> int
{
  let t: int = 0;
  let i: int = 0;
  while i < n {
    let j: int = 0;
    while j < i {
      t = t + j;
      j = j + 1;
    }
    i = i + 1;
  }
  return t;
}

fn uses(a: [int]) -> int
{
  let b: [int] = ident(a);
  b[0] = 99;
  return a[0] + b[0] + len(b);
}

proved fn ct_scale(n: int, k: secret i64) -> i64
  requires 0 <= n && n <= 100
  requires k >= 0 && k <= 1000
  ensures result >= 0 && result <= 1000 * n
{
  let acc: i64 = 0;
  let i: int = 0;
  while i < n
    invariant 0 <= i && i <= n
    invariant 0 <= acc
    invariant acc <= 1000 * i
    decreases n - i
  {
    acc = acc + k;
    i = i + 1;
  }
  return acc;
}
"""


def verdict(prog, asm, name):
    r = validate(prog, asm, [name])[name]
    return r["verdict"], r


class Unbounded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prog = parse(SRC)

    def test_arrays_and_nested_loops_validate(self):
        names = ["total", "alias", "get", "ident", "grid", "uses"]
        asm = Gen(self.prog).program(names)
        rep = validate(self.prog, asm, names)
        self.assertTrue(all(r["verdict"] == "VALIDATED" for r in rep.values()), rep)
        self.assertEqual(rep["grid"]["segments"], 3)          # entry plus two loop heads

    def test_bug_after_many_iterations_is_caught(self):
        # A bounded check (loops unrolled 4 times) can't see this one.
        bad = Gen(self.prog).program(["total_late_bug"]).replace("total_late_bug", "total")
        v, r = verdict(self.prog, bad, "total")
        self.assertEqual(v, "MISMATCH")
        self.assertTrue(any("loop at line" in p for p in r["problems"]), r["problems"])

    def test_missing_copy_is_caught(self):
        asm = Gen(self.prog).program(["alias"])
        i = asm.index("mov rsi, rax")
        j = asm.index("pop rax", i) + len("pop rax")
        v, _ = verdict(self.prog, asm[:i] + asm[j:], "alias")
        self.assertEqual(v, "MISMATCH")

    def test_missing_bounds_check_is_caught(self):
        asm = Gen(self.prog).program(["get"])
        self.assertEqual(verdict(self.prog, asm, "get")[0], "VALIDATED")
        self.assertEqual(verdict(self.prog, asm.replace("jae yor_trap", "cmp rax, rax", 1), "get")[0], "MISMATCH")
        self.assertEqual(verdict(self.prog, asm.replace("[rax+rcx*8+8]", "[rax+rcx*8+16]"), "get")[0], "MISMATCH")

    def test_returning_a_parameter_copies_it(self):
        asm = Gen(self.prog).program(["ident"])
        self.assertIn("rep movsq", asm)
        i = asm.index("yor_ident:")
        k = asm.index("mov rsi, rax", i)
        j = asm.index("pop rax", k) + len("pop rax")
        v, r = verdict(self.prog, asm[:k] + asm[j:], "ident")
        self.assertEqual(v, "MISMATCH")
        self.assertTrue(any("fresh block" in p for p in r["problems"]), r["problems"])

    def test_abort_where_the_source_does_not_fail_is_caught(self):
        asm = Gen(self.prog).program(["total"])
        i = asm.index("yor_total:")
        k = asm.index("mov rbp, rsp", i) + len("mov rbp, rsp")
        bad = asm[:k] + "\n    jmp yor_trap" + asm[k:]
        v, r = verdict(self.prog, bad, "total")
        self.assertEqual(v, "MISMATCH")
        self.assertTrue(any("doesn't fail" in p for p in r["problems"]), r["problems"])

    def test_secret_check_in_a_loop(self):
        asm = Gen(self.prog).program(["ct_scale"])
        self.assertEqual(verdict(self.prog, asm, "ct_scale")[0], "VALIDATED")
        i = asm.index(".Lloop_ct_scale_0:")
        k = asm.index("mov rax, qword ptr [rbp+16]", i)        # a read of the secret k inside the loop
        e = asm.index("\n", k)
        bad = asm[:e] + "\n    test rax, rax\n    jz .Lprobe\n.Lprobe:" + asm[e:]
        v, r = verdict(self.prog, bad, "ct_scale")
        self.assertEqual(v, "MISMATCH")
        self.assertTrue(r["secret_branches"])

    def test_loops_example_validates(self):
        with open(os.path.join(EX, "loops.yor")) as fh:
            prog = parse(fh.read())
        asm, names = compile_program(prog)
        rep = validate(prog, asm, names)
        self.assertTrue(all(r["verdict"] == "VALIDATED" for r in rep.values()), rep)


class Binary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_assembler_output_matches_and_tampering_is_caught(self):
        from yorc.build import assemble, gcc
        from yorc.x86decode import check_binary
        with open(os.path.join(EX, "arrays.yor")) as fh:
            prog = parse(fh.read())
        asm, names = compile_program(prog)
        asm = assemble(prog, names)
        exe = os.path.join(self.tmp, "a.bin")
        gcc(asm, exe)
        rep = check_binary(exe, asm, names)
        self.assertTrue(rep["ok"], rep["problems"])
        self.assertGreater(sum(rep["instructions"].values()), 200)
        # change one instruction's bytes behind the text's back: add -> sub
        with open(exe, "rb") as fh:
            data = bytearray(fh.read())
        from yorc.x86decode import read_elf
        sections, symbols, _ = read_elf(exe)
        taddr, toff = sections[".text"][0], sections[".text"][1]
        start = symbols["yor_reversed"] - taddr + toff
        at = data.index(bytes([0x48, 0x01]), start)          # add r/m64, r64
        data[at + 1] = 0x29                                  # sub r/m64, r64
        bad = os.path.join(self.tmp, "b.bin")
        with open(bad, "wb") as fh:
            fh.write(data)
        rep = check_binary(bad, asm, names)
        self.assertFalse(rep["ok"])

    def test_binaries_agree_with_the_interpreter_on_arrays(self):
        from yorc.build import diff_test
        with open(os.path.join(EX, "arrays.yor")) as fh:
            prog = parse(fh.read())
        _, names = compile_program(prog)
        rep = diff_test(prog, names, cases=60)
        self.assertTrue(rep)
        for n, r in rep.items():
            self.assertEqual(r["agree"], r["cases"], (n, r))
            self.assertGreater(r["cases"], 30)


if __name__ == "__main__":
    unittest.main()
