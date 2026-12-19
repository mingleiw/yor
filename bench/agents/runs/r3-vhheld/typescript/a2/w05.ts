export function hyphen_wrap(s: bigint[], width: bigint): bigint[] {
  const W = Number(width);
  const out: bigint[] = [];
  const emit = (len: number, kind: number): void => {
    out.push(BigInt(len) * 10n + BigInt(kind));
  };
  // split into paragraphs
  const paras: number[][] = [[]];
  for (const c of s) {
    const v = Number(c);
    if (v === 10) paras.push([]);
    else paras[paras.length - 1].push(v);
  }
  for (const para of paras) {
    // split into words
    const words: number[][] = [];
    let cur: number[] = [];
    for (const v of para) {
      if (v === 32) {
        if (cur.length > 0) words.push(cur);
        cur = [];
      } else cur.push(v);
    }
    if (cur.length > 0) words.push(cur);
    let lineLen = 0;
    let produced = false;
    for (const w of words) {
      // printed length and break points
      let L = 0;
      let pendingTilde = false;
      const breaks: number[] = [];
      for (const v of w) {
        if (v === 126) {
          pendingTilde = true;
        } else {
          if (pendingTilde && L > 0) breaks.push(L);
          pendingTilde = false;
          L++;
        }
      }
      if (L === 0) continue;
      let o = 0; // r = printed[o..L)
      for (;;) {
        const rl = L - o;
        if (lineLen > 0 && lineLen + 1 + rl <= W) {
          lineLen += 1 + rl;
          break;
        }
        if (lineLen === 0 && rl <= W) {
          lineLen = rl;
          break;
        }
        // step 3
        let best = -1;
        for (const b of breaks) {
          if (b > o && b < L) {
            const pl = b - o;
            const fits = lineLen > 0 ? lineLen + 1 + pl + 1 <= W : pl + 1 <= W;
            if (fits && b > best) best = b;
          }
        }
        if (best >= 0) {
          const pl = best - o;
          const len = lineLen > 0 ? lineLen + 1 + pl + 1 : pl + 1;
          emit(len, 1);
          produced = true;
          lineLen = 0;
          o = best;
          continue;
        }
        if (lineLen > 0) {
          emit(lineLen, 0);
          produced = true;
          lineLen = 0;
          continue;
        }
        emit(W, 2);
        produced = true;
        o += W;
      }
    }
    if (lineLen > 0) {
      emit(lineLen, 0);
      produced = true;
    }
    if (!produced) emit(0, 0);
  }
  return out;
}
