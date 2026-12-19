export function hyphen_wrap(s: bigint[], width: bigint): bigint[] {
  const W = Number(width);
  const out: bigint[] = [];
  // split into paragraphs
  const paras: number[][] = [[]];
  for (const c of s) {
    const n = Number(c);
    if (n === 10) paras.push([]);
    else paras[paras.length - 1].push(n);
  }
  for (const para of paras) {
    // split into words (maximal runs of non-space)
    const words: { printed: number; breaks: Set<number> }[] = [];
    let i = 0;
    while (i < para.length) {
      if (para[i] === 32) { i++; continue; }
      let j = i;
      let printed = 0;
      let tildeSincePrev = false;
      const breaks = new Set<number>();
      while (j < para.length && para[j] !== 32) {
        if (para[j] === 126) {
          tildeSincePrev = true;
        } else {
          if (tildeSincePrev && printed > 0) breaks.add(printed);
          tildeSincePrev = false;
          printed++;
        }
        j++;
      }
      if (printed > 0) words.push({ printed, breaks });
      i = j;
    }
    if (words.length === 0) { out.push(0n); continue; }
    let line = 0; // current line length (0 = empty)
    const emit = (len: number, kind: number) => { out.push(BigInt(len) * 10n + BigInt(kind)); };
    for (const w of words) {
      let o = 0; // offset of r in printed word
      const L = w.printed;
      for (;;) {
        const rlen = L - o;
        if (line > 0 && line + 1 + rlen <= W) { line = line + 1 + rlen; break; }
        if (line === 0 && rlen <= W) { line = rlen; break; }
        // step 3: hyphen break
        let best = -1;
        for (const k of w.breaks) {
          if (k > o && k < L) {
            const plen = k - o;
            const fits = line > 0 ? line + 1 + plen + 1 <= W : plen + 1 <= W;
            if (fits && k > best) best = k;
          }
        }
        if (best >= 0) {
          const plen = best - o;
          const len = line > 0 ? line + 1 + plen + 1 : plen + 1;
          emit(len, 1);
          line = 0;
          o = best;
          continue;
        }
        if (line > 0) { emit(line, 0); line = 0; continue; }
        // step 5: forced split
        emit(W, 2);
        o += W;
      }
    }
    if (line > 0) emit(line, 0);
  }
  return out;
}
