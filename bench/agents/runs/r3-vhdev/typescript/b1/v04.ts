export function csv_fields(s: bigint[]): bigint[] {
  const t = s.map((x) => Number(x));
  const n = t.length;
  const out: number[] = [];
  let R = 0;
  let firstCount = -1;
  let i = 0;
  const err = (p: number): bigint[] => [-1n, BigInt(p)];
  while (i < n) {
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
    // parse a record
    const lens: number[] = [];
    let endPos = -1; // index of line break or n
    while (true) {
      let j: number;
      let len = 0;
      if (i < n && t[i] === 34) {
        j = i + 1;
        while (true) {
          if (j >= n) return err(n);
          if (t[j] === 34) {
            if (j + 1 < n && t[j + 1] === 34) {
              len++;
              j += 2;
            } else {
              j++;
              break;
            }
          } else {
            len++;
            j++;
          }
        }
      } else {
        j = i;
        while (j < n && t[j] !== 44 && t[j] !== 10 && t[j] !== 13) {
          if (t[j] === 34) return err(j);
          j++;
        }
        len = j - i;
      }
      lens.push(len);
      if (j === n) {
        endPos = n;
        i = n;
        break;
      }
      const c = t[j];
      if (c === 44) {
        i = j + 1;
        continue;
      }
      if (c === 10) {
        endPos = j;
        i = j + 1;
        break;
      }
      if (c === 13) {
        if (j + 1 < n && t[j + 1] === 10) {
          endPos = j;
          i = j + 2;
          break;
        }
        return err(j);
      }
      return err(j);
    }
    if (firstCount === -1) firstCount = lens.length;
    else if (lens.length !== firstCount) return err(endPos);
    R++;
    out.push(lens.length, ...lens);
  }
  return [BigInt(R), ...out.map((x) => BigInt(x))];
}
