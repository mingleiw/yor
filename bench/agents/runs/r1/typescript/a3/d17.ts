export function vending(events: bigint[]): bigint {
  let credit = 0n;
  let sold = 0n;
  for (const e of events) {
    if (e === 1n) {
      if (credit + 25n <= 200n) credit += 25n;
    } else if (e === 2n) {
      if (credit + 100n <= 200n) credit += 100n;
    } else if (e === 3n) {
      if (credit >= 75n) { sold += 1n; credit -= 75n; }
    } else if (e === 4n) {
      credit = 0n;
    }
  }
  return sold;
}
