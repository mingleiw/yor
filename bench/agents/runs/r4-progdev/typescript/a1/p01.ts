const MIN64 = -(1n << 63n);
const MAX64 = (1n << 63n) - 1n;
const IMM_LIM = 10n ** 12n;

type Operand = { k: 'R'; r: number } | { k: 'I'; v: bigint } | { k: 'L'; name: string };
type Instr = { m: string; ops: Operand[] };

const SIGS: { [m: string]: string[] } = {
  mov: ['R', 'V'], add: ['R', 'V'], sub: ['R', 'V'], mul: ['R', 'V'],
  div: ['R', 'V'], mod: ['R', 'V'], cmp: ['V', 'V'],
  jmp: ['L'], jeq: ['L'], jne: ['L'], jlt: ['L'], jgt: ['L'], call: ['L'],
  ret: [], push: ['V'], pop: ['R'], out: ['V'], halt: [],
};

function trimSp(s: string): string {
  let a = 0;
  let b = s.length;
  while (a < b && s[a] === ' ') a++;
  while (b > a && s[b - 1] === ' ') b--;
  return s.slice(a, b);
}
function isName(s: string): boolean { return /^[a-z_][a-z0-9_]*$/.test(s); }
function isReg(s: string): boolean { return /^r[0-7]$/.test(s); }
function parseImm(s: string): bigint | null {
  if (!/^-?[0-9]+$/.test(s)) return null;
  const neg = s[0] === '-';
  const v0 = BigInt(neg ? s.slice(1) : s);
  const v = neg ? -v0 : v0;
  if (v < -IMM_LIM || v > IMM_LIM) return null;
  return v;
}

interface Line { hasLabel: boolean; label: string; hasInstr: boolean; mnem: string; pieces: string[] }

function parseLine(raw: string): Line {
  let s = raw;
  const sc = s.indexOf(';');
  if (sc >= 0) s = s.slice(0, sc);
  let hasLabel = false;
  let label = '';
  let ins = s;
  const co = s.indexOf(':');
  if (co >= 0) {
    hasLabel = true;
    label = trimSp(s.slice(0, co));
    ins = s.slice(co + 1);
  }
  ins = trimSp(ins);
  if (ins.length === 0) return { hasLabel, label, hasInstr: false, mnem: '', pieces: [] };
  const sp = ins.indexOf(' ');
  const mnem = sp >= 0 ? ins.slice(0, sp) : ins;
  const opText = sp >= 0 ? trimSp(ins.slice(sp + 1)) : '';
  const pieces = opText.length === 0 ? [] : opText.split(',').map(trimSp);
  return { hasLabel, label, hasInstr: true, mnem, pieces };
}

export function asm_vm(src: bigint[]): bigint[] {
  let text = '';
  for (const c of src) text += String.fromCharCode(Number(c));
  const lines = text.split('\n').map(parseLine);

  // Defined labels and addresses.
  const defined = new Set<string>();
  const addr = new Map<string, number>();
  let count = 0;
  for (const ln of lines) {
    if (ln.hasLabel && isName(ln.label) && !isReg(ln.label)) {
      defined.add(ln.label);
      if (!addr.has(ln.label)) addr.set(ln.label, count);
    }
    if (ln.hasInstr) count++;
  }

  // Error checks.
  const seen = new Set<string>();
  const prog: Instr[] = [];
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i];
    const L = BigInt(i + 1);
    if (ln.hasLabel) {
      if (!isName(ln.label) || isReg(ln.label)) return [-1n, L, 1n];
      if (seen.has(ln.label)) return [-1n, L, 4n];
      seen.add(ln.label);
    }
    if (!ln.hasInstr) continue;
    if (!Object.prototype.hasOwnProperty.call(SIGS, ln.mnem)) return [-1n, L, 2n];
    const ops: Operand[] = [];
    for (const p of ln.pieces) {
      if (isReg(p)) ops.push({ k: 'R', r: Number(p.slice(1)) });
      else if (isName(p)) ops.push({ k: 'L', name: p });
      else {
        const v = parseImm(p);
        if (v === null) return [-1n, L, 1n];
        ops.push({ k: 'I', v });
      }
    }
    const sig = SIGS[ln.mnem];
    if (sig.length !== ops.length) return [-1n, L, 3n];
    for (let j = 0; j < sig.length; j++) {
      const want = sig[j];
      const k = ops[j].k;
      const ok = want === 'R' ? k === 'R' : want === 'V' ? (k === 'R' || k === 'I') : k === 'L';
      if (!ok) return [-1n, L, 3n];
    }
    for (const o of ops) {
      if (o.k === 'L' && !defined.has(o.name)) return [-1n, L, 5n];
    }
    prog.push({ m: ln.mnem, ops });
  }

  // Run.
  const reg: bigint[] = [0n, 0n, 0n, 0n, 0n, 0n, 0n, 0n];
  const data: bigint[] = [];
  const calls: number[] = [];
  const out: bigint[] = [];
  let F = 0n;
  let pc = 0;
  let N = 0;
  let S = 0;
  const val = (o: Operand): bigint => (o.k === 'R' ? reg[o.r] : o.k === 'I' ? o.v : 0n);
  const target = (o: Operand): number => (o.k === 'L' ? (addr.get(o.name) as number) : 0);
  for (;;) {
    if (pc === prog.length) { S = 0; break; }
    if (N === 10000) { S = 1; break; }
    const ins = prog[pc];
    const o = ins.ops;
    let next = pc + 1;
    let fail = 0;
    let halted = false;
    switch (ins.m) {
      case 'mov': reg[(o[0] as { r: number }).r] = val(o[1]); break;
      case 'add': case 'sub': case 'mul': case 'div': case 'mod': {
        const r = (o[0] as { r: number }).r;
        const a = reg[r];
        const b = val(o[1]);
        let res: bigint;
        if (ins.m === 'add') res = a + b;
        else if (ins.m === 'sub') res = a - b;
        else if (ins.m === 'mul') res = a * b;
        else {
          if (b === 0n) { fail = 2; break; }
          res = ins.m === 'div' ? a / b : a % b;
        }
        if (ins.m !== 'mod' && (res < MIN64 || res > MAX64)) { fail = 3; break; }
        reg[r] = res;
        break;
      }
      case 'cmp': {
        const a = val(o[0]);
        const b = val(o[1]);
        F = a < b ? -1n : a > b ? 1n : 0n;
        break;
      }
      case 'jmp': next = target(o[0]); break;
      case 'jeq': if (F === 0n) next = target(o[0]); break;
      case 'jne': if (F !== 0n) next = target(o[0]); break;
      case 'jlt': if (F < 0n) next = target(o[0]); break;
      case 'jgt': if (F > 0n) next = target(o[0]); break;
      case 'call':
        if (calls.length >= 16) { fail = 5; break; }
        calls.push(pc + 1);
        next = target(o[0]);
        break;
      case 'ret':
        if (calls.length === 0) { fail = 5; break; }
        next = calls.pop() as number;
        break;
      case 'push':
        if (data.length >= 16) { fail = 4; break; }
        data.push(val(o[0]));
        break;
      case 'pop':
        if (data.length === 0) { fail = 4; break; }
        reg[(o[0] as { r: number }).r] = data.pop() as bigint;
        break;
      case 'out':
        if (out.length >= 30) { fail = 6; break; }
        out.push(val(o[0]));
        break;
      case 'halt': halted = true; break;
    }
    if (fail !== 0) { S = fail; break; }
    N++;
    if (halted) { S = 0; break; }
    pc = next;
  }
  return [BigInt(S), BigInt(N), ...reg, ...out];
}
