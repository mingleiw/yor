declare const console: any;
import { business_day } from "./w01";
const b = (...a: number[]) => a.map(BigInt);
function t(args: [number,number,number,number,number[]], exp: number[]) {
  const r = business_day(BigInt(args[0]),BigInt(args[1]),BigInt(args[2]),BigInt(args[3]),args[4].map(BigInt)).map(Number);
  console.log(JSON.stringify(r) === JSON.stringify(exp) ? "ok" : "FAIL", JSON.stringify(args), r, exp);
}
t([2000,1,1,0,[]],[2000,1,3]); // Sat -> Mon
t([2000,1,3,1,[]],[2000,1,4]);
t([2000,1,3,-1,[]],[1999,12,31]);
t([2000,1,3,0,[20000103]],[2000,1,4]);
t([2000,1,3,0,[101]],[2000,1,3]);
t([1999,12,31,0,[101]],[2000,1,3]);
t([2023,1,2,0,[101]],[2023,1,3]); // 2023-01-01 Sunday -> Mon Jan 2 observed
t([2024,2,29,0,[229]],[2024,3,1]);
t([2023,2,28,1,[229]],[2023,3,1]);
t([2023,2,28,1,[230]],[-1,-1,-1]);
t([2023,2,28,1,[20230229]],[-1,-1,-1]);
t([2024,2,28,1,[20240229]],[2024,3,1]);
t([9999,12,31,1,[]],[0,0,0]);
t([9999,12,31,0,[]],[9999,12,31]);
t([1,1,1,0,[]],[1,1,1]);
t([1,1,1,-1,[]],[0,0,0]);
t([2023,1,1,0,[100000000]],[-1,-1,-1]);
t([2023,1,1,0,[1300]],[-1,-1,-1]);
t([2023,1,1,0,[1]],[-1,-1,-1]);
t([2023,1,1,0,[10101]],[2023,1,2]);
t([2023,1,1,0,[10101,1]],[-1,-1,-1]);
console.log(business_day(9990n,1n,1n,3000n,[101n,1225n,704n,229n].map(BigInt)).map(Number));
console.log(business_day(5n,1n,1n,-3000n,[101n,1225n,704n,229n]).map(Number));
