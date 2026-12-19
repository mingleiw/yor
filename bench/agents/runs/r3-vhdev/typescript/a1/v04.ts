export function csv_fields(s: bigint[]): bigint[] {
  const t = s.map((x) => Number(x));
  const n = t.length;
  const err = (p: number): bigint[] => [-1n, BigInt(p)];
  const records: number[][] = [];
  let firstCount = -1;
  let i = 0;
  while (i < n) {
    // at start of a line
    if (t[i] === 10) {
      i++;
      continue;
    }
    if (t[i] === 13) {
      if (i + 1 < n && t[i + 1] === 10) {
        i += 2;
        continue;
      }
      return err(i);
    }
    const fields: number[] = [];
    let endPos = -1; // position of line break ending the record, or n
    for (;;) {
      let len: number;
      if (i < n && t[i] === 34) {
        let j = i + 1;
        len = 0;
        for (;;) {
          if (j >= n) return err(n);
          if (t[j] === 34) {
            if (j + 1 < n && t[j + 1] === 34) {
              len++;
              j += 2;
            } else break;
          } else {
            len++;
            j++;
          }
        }
        i = j + 1;
      } else {
        let j = i;
        while (j < n && t[j] !== 44 && t[j] !== 10 && t[j] !== 13) {
          if (t[j] === 34) return err(j);
          j++;
        }
        len = j - i;
        i = j;
      }
      fields.push(len);
      if (i >= n) {
        endPos = n;
        break;
      }
      const c = t[i];
      if (c === 44) {
        i++;
        continue;
      }
      if (c === 10) {
        endPos = i;
        i++;
        break;
      }
      if (c === 13) {
        if (i + 1 < n && t[i + 1] === 10) {
          endPos = i;
          i += 2;
          break;
        }
        return err(i);
      }
      return err(i);
    }
    if (firstCount < 0) firstCount = fields.length;
    else if (fields.length !== firstCount) return err(endPos);
    records.push(fields);
  }
  const out: bigint[] = [BigInt(records.length)];
  for (const r of records) {
    out.push(BigInt(r.length));
    for (const l of r) out.push(BigInt(l));
  }
  return out;
}
