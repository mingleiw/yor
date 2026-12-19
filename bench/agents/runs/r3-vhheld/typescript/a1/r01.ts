declare const console: any;
import { business_day } from "./w01";
// Reference using JS Date (UTC) and explicit observed set
function mk(y: number, m: number, d: number): number { const dt = new Date(0); dt.setUTCFullYear(y, m - 1, d); dt.setUTCHours(0,0,0,0); return Math.round(dt.getTime() / 86400000); }
function parts(t: number): number[] { const dt = new Date(t * 86400000); return [dt.getUTCFullYear(), dt.getUTCMonth() + 1, dt.getUTCDate()]; }
const LO = mk(1,1,1), HI = mk(9999,12,31);
function valid(y:number,m:number,d:number){ if(m<1||m>12||d<1) return false; const p=parts(mk(y,m,d)); return p[0]===y&&p[1]===m&&p[2]===d; }
function ref(y:number,m:number,d:number,n:number,hol:number[]): number[] {
  for (const h of hol) { const Y=Math.floor(h/10000),M=Math.floor(h/100)%100,D=h%100;
    if (h>99999999) return [-1,-1,-1];
    if (Y>=1) { if(!valid(Y,M,D)) return [-1,-1,-1]; } else { if(!valid(2000,M,D)) return [-1,-1,-1]; } }
  const start = mk(y,m,d);
  const yl = Math.max(1, y-30), yh = Math.min(9999, y+30);
  const obs = new Set<number>();
  for (const h of hol) { const Y=Math.floor(h/10000),M=Math.floor(h/100)%100,D=h%100;
    const ys = Y>=1 ? [Y] : Array.from({length: yh-yl+1}, (_,i)=>yl+i);
    for (const yy of ys) { if(!valid(yy,M,D)) continue; let t=mk(yy,M,D); const w=new Date(t*86400000).getUTCDay(); if(w===6) t--; else if (w===0) t++; if(t<LO||t>HI) continue; obs.add(t); } }
  const bus=(t:number)=>{const w=new Date(t*86400000).getUTCDay(); return w>=1&&w<=5&&!obs.has(t);};
  let c=start;
  if(n===0){ while(!bus(c)){c++; if(c>HI) return [0,0,0];} }
  else if(n>0){ let k=n; while(k>0){c++; if(c>HI) return [0,0,0]; if(bus(c)) k--;} }
  else { let k=-n; while(k>0){c--; if(c<LO) return [0,0,0]; if(bus(c)) k--;} }
  return parts(c);
}
let seed = 12345; const rnd=(n:number)=>{ seed=(seed*1103515245+12345)%2147483648; return seed%n; };
let fails=0;
for (let it=0; it<20000; it++) {
  const yr = [1,2,3,9999,9998,9997,2000,1900, 1+rnd(9999)][rnd(9)];
  const mo = 1+rnd(12); const dd = 1 + rnd(28 + (rnd(4)===0?3:0)); if(!valid(yr,mo,dd)) continue;
  const n = [0,1,-1,3000,-3000, rnd(6001)-3000, rnd(21)-10][rnd(7)];
  const hol:number[]=[]; const nh=rnd(14);
  for(let j=0;j<nh;j++){ const kind=rnd(10); if(kind<5) hol.push((1+rnd(12))*100+1+rnd(31)); else if(kind<9){ const Y=[yr, yr+1, yr-1, 1, 9999][rnd(5)]; hol.push(Math.max(0,Y)*10000+(1+rnd(12))*100+1+rnd(31)); } else hol.push(rnd(100000000)); }
  const r = business_day(BigInt(yr),BigInt(mo),BigInt(dd),BigInt(n),hol.map(BigInt)).map(Number);
  const e = ref(yr,mo,dd,n,hol);
  if (JSON.stringify(r)!==JSON.stringify(e)) { fails++; if(fails<10) console.log("FAIL",yr,mo,dd,n,hol,r,e); }
}
console.log("fails", fails);
