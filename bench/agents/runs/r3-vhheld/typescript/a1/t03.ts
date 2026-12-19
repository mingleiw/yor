declare const console: any;
import { omaha_hilo } from "./w03";
const R: Record<string, number> = {"2":0,"3":1,"4":2,"5":3,"6":4,"7":5,"8":6,"9":7,"T":8,"J":9,"Q":10,"K":11,"A":12};
const S: Record<string, number> = {c:0,d:1,h:2,s:3};
const c = (s: string) => s.split(" ").map(x => BigInt(R[x[0]]*4+S[x[1]]));
let bad=0;
function t(h: string, b: string, e: number[]) { const r = omaha_hilo(c(h), c(b)).map(Number); if (JSON.stringify(r)!==JSON.stringify(e)) { bad++; console.log("FAIL", h, "|", b, r, e); } }
// invalid
console.log(omaha_hilo([], [0n,1n,2n,3n,4n]).map(Number), omaha_hilo([0n,1n,2n,3n,4n,5n,6n,7n],[8n,9n,10n,11n]).map(Number), omaha_hilo([0n,1n,2n,3n,4n,5n,6n,52n],[8n,9n,10n,11n,12n]).map(Number), omaha_hilo([0n,1n,2n,3n,4n,5n,6n,7n],[8n,9n,10n,11n,7n]).map(Number), omaha_hilo([0n,1n,2n,3n,4n,5n,6n,7n,8n],[9n,10n,11n,12n,13n]).map(Number));
// player0 has A2 for low, player1 none. Board 3 4 5 K Q
t("Ac 2d Kh Ks 9c 9d Th Js", "3h 4s 5c Kd Qc", [0,-1,0]); // p0: wheel straight A-5 vs p1 ... p0 has KK + K board = trips K, also straight 5-high? trips(3) < straight(4)
// Must use exactly two hole: four flush hearts on board not a flush with one heart in hand
t("Ah 2c 3c 4c Kc Kd 7s 8s", "Th Jh Qh 9h 2h", [1,-1]);
// board pair, hole pair -> full house requires exactly two hole
t("9c 9d 2c 3d Ac Kd Qs Js", "9h 5s 5c 7d 8h", [0,-1,0]);
// tie split
t("2c 3c Kd Kh 2d 3d Ks Kc", "4h 5h 6s Td Jd", [0,1,-1,0,1]);
// low: 8-5-4-3-2 beats 8-6-3-2-1
t("5c 2c Kd Kh 6d Ad Ks Qc", "8h 4h 3s Td Jd", [0,-1,0]);
// steel wheel straight flush
t("Ah 2h Kd Ks 9c 9d 9h Js", "3h 4h 5h Kc 2s", [0,-1,0]);
console.log("bad", bad);
