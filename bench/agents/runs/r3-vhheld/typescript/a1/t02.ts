declare const console: any;
import { regex_match } from "./w02";
const enc = (s: string) => Array.from(s).map(c => BigInt(c.charCodeAt(0)));
let bad = 0;
function t(p: string, s: string, e: number) { const r = Number(regex_match(enc(p), enc(s))); if (r !== e) { bad++; console.log("FAIL", JSON.stringify(p), JSON.stringify(s), r, e); } }
// validity
for (const p of ["*","a**","a+?","a{2}*","(*a)","a|*","a{","a{,3}","a{2,1}","a{x}","a{1,2,3}","a{123}","a{21}","a{1,21}","(","(a","a)",")","\\","a\\","[","[]","[^]","[a","[a-","[z-a]","[a\\","[a-\\","{2}","a|{2}","a{2,", "a{2,3", "()*+"]) t(p, "", -1);
for (const [p,s,e] of [
 ["","",1],["","a",0],["()","",1],["()*","",1],["a|","",1],["|","",1],["a{05}","aaaaa",1],["a{05}","aaaa",0],["a{0}","",1],["a{2,}","aaaaaa",1],["a{2,}","a",0],["a{1,3}","aaa",1],["a{1,3}","aaaa",0],["a{20}","a".repeat(20),1],["a{0,20}","a".repeat(21),0],
 ["[]a]","]",1],["[]a]","a",1],["[^]a]","]",0],["[^]a]","b",1],["[a-c-e]","-",1],["[a-c-e]","d",0],["[a-c-e]","e",1],["[-a]","-",1],["[a-]","-",1],["[^-]","-",0],["[\\]]","]",1],["[\\]-a]","^",1],["[!--]",",",1],["[a\\-z]","b",0],["[a\\-z]","-",1],
 ["\\{","{",1],["}","}",1],["]","]",1],["^$","^$",1],["a.c","abc",1],["(ab|cd)*","abcdab",1],["(ab|cd)*","abc",0],["(a*)*","aaa",1],["(a|b)+c?","ababc",1],["\\.",".",1],["\\.","a",0],["a?b?c?","",1],
 ["(a{0,2}){3}","aaaaaa",1],["(a{0,2}){3}","aaaaaaa",0],["[^a-z]","A",1],["[^a-z]","q",0],["((a))","a",1],["[a-a]","a",1],["[ -~]","~",1],["x{1}{2}","xx",-1],["[{]","{",1],["a{01,02}","aa",1],["a{1,}b","b",0],
] as [string,string,number][]) t(p,s,e);
// random compare with JS RegExp
let seed=7; const rnd=(n:number)=>{ seed=(seed*1103515245+12345)%2147483648; return Math.floor(seed/65536)%n; };
const lits="abc";
function gen(d:number): [string,string] { // [ours, js]
  const k = rnd(d>2?4:9);
  if (k===0) { const a=genAlt(d+1); return ["("+a[0]+")","(?:"+a[1]+")"]; }
  if (k===1) return [".","."];
  if (k===2) { const neg=rnd(3)===0; const items:string[]=[]; const ni=1+rnd(3); for(let i=0;i<ni;i++){ if(rnd(3)===0) items.push("a-"+"abc"[rnd(3)]); else items.push(lits[rnd(3)]);} const b=items.join(""); return ["["+(neg?"^":"")+b+"]","["+(neg?"^":"")+b+"]"]; }
  if (k===3) return ["\\.","\\."];
  const c=lits[rnd(3)]; return [c,c];
}
function genPiece(d:number): [string,string] { const a=gen(d); const q=rnd(8); const qs=["","*","+","?","{2}","{1,3}","{0,}","{0,2}"][q]; return [a[0]+qs,a[1]+qs]; }
function genSeq(d:number): [string,string] { let o="",j=""; const n=rnd(4); for(let i=0;i<n;i++){const p=genPiece(d);o+=p[0];j+=p[1];} return [o,j]; }
function genAlt(d:number): [string,string] { const a=[genSeq(d)]; while(rnd(3)===0) a.push(genSeq(d)); return [a.map(x=>x[0]).join("|"), a.map(x=>x[1]).join("|")]; }
let cnt=0;
for (let it=0; it<30000; it++) {
  const [o,j]=genAlt(0); if (o.length>40) continue;
  const re = new RegExp("^(?:"+j+")$","s");
  let s=""; const L=rnd(9); for(let i=0;i<L;i++) s+="abcd."[rnd(5)];
  const e = re.test(s)?1:0; cnt++;
  t(o,s,e);
  if (bad>10) break;
}
console.log("random", cnt, "bad", bad);
// perf
const big="((((((a{20}){20}){20}){20}){20}){20})";
let t0=Date.now(); console.log(regex_match(enc(big), enc("a".repeat(24))), Date.now()-t0,"ms");
t0=Date.now(); console.log(regex_match(enc("((((((a*)*)*)*)*)*)*b"), enc("a".repeat(24))), Date.now()-t0,"ms");
t0=Date.now(); console.log(regex_match(enc("(((((((.?){20}){20}){20}){20}){20}))"), enc("a".repeat(24))), Date.now()-t0,"ms");
