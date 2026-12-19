export function utf16_count(u: bigint[]): bigint {
  let count = 0n;
  let i = 0;
  while (i < u.length) {
    const c = u[i];
    if (c >= 0xD800n && c <= 0xDBFFn) {
      if (i + 1 < u.length && u[i + 1] >= 0xDC00n && u[i + 1] <= 0xDFFFn) {
        count += 1n;
        i += 2;
      } else {
        return -1n;
      }
    } else if (c >= 0xDC00n && c <= 0xDFFFn) {
      return -1n;
    } else {
      count += 1n;
      i += 1;
    }
  }
  return count;
}
