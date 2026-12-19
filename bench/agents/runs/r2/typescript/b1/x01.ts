export function utf8_count(b: bigint[]): bigint {
  const n = b.length;
  let i = 0;
  let count = 0n;
  const at = (k: number): number => Number(b[k]);
  while (i < n) {
    const c = at(i);
    if (c < 0 || c > 255) return -1n;
    let need: number;
    let cp: number;
    let min: number;
    if (c < 0x80) { i++; count++; continue; }
    else if ((c & 0xe0) === 0xc0) { need = 1; cp = c & 0x1f; min = 0x80; }
    else if ((c & 0xf0) === 0xe0) { need = 2; cp = c & 0x0f; min = 0x800; }
    else if ((c & 0xf8) === 0xf0) { need = 3; cp = c & 0x07; min = 0x10000; }
    else return -1n;
    if (i + need >= n) return -1n;
    for (let k = 1; k <= need; k++) {
      const d = at(i + k);
      if (d < 0 || d > 255 || (d & 0xc0) !== 0x80) return -1n;
      cp = cp * 64 + (d & 0x3f);
    }
    if (cp < min || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return -1n;
    i += need + 1;
    count++;
  }
  return count;
}
