export function tennis_set(points: bigint[]): bigint[] {
  let ga = 0n;
  let gb = 0n;
  let pa = 0;
  let pb = 0;
  for (const p of points) {
    const tiebreak = ga === 6n && gb === 6n;
    if (p === 1n) pa++;
    else pb++;
    const need = tiebreak ? 7 : 4;
    let gameWinner = 0;
    if (pa >= need && pa - pb >= 2) gameWinner = 1;
    else if (pb >= need && pb - pa >= 2) gameWinner = 2;
    if (gameWinner === 0) continue;
    pa = 0;
    pb = 0;
    if (gameWinner === 1) ga++;
    else gb++;
    if (tiebreak) return [ga, gb, BigInt(gameWinner)];
    if (ga >= 6n && ga - gb >= 2n) return [ga, gb, 1n];
    if (gb >= 6n && gb - ga >= 2n) return [ga, gb, 2n];
  }
  return [ga, gb, 0n];
}
