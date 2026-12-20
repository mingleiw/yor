// TS driver: node driver_ts.js SOLJS REQ START OUT
const fs = require("fs");
const [solPath, reqPath, startS, outPath] = process.argv.slice(2);
const R = JSON.parse(fs.readFileSync(reqPath, "utf8"));
const fd = fs.openSync(outPath, "a");
function emit(o) { fs.writeSync(fd, JSON.stringify(o) + "\n"); }
function safe(f) { try { return String(f()).slice(0, 2000); } catch (e) { return "?"; } }
function enc(x, d) {
  if (typeof x === "bigint") return { t: "int", v: x.toString() };
  if (typeof x === "boolean") return { t: "bool", v: x };
  if (Array.isArray(x) && d < 3) { const v = []; for (let k = 0; k < x.length; k++) v.push(enc(x[k], d + 1)); return { t: "list", v }; }
  return { t: "js:" + (x === null ? "null" : typeof x), r: safe(() => String(x)).slice(0, 200) };
}
function conv(a, ty) {
  if (ty === "[int]") return a.map((x) => BigInt(x));
  if (ty === "int") return BigInt(a);
  return a;
}
function same(a, b) {
  if (Array.isArray(a)) { if (!Array.isArray(b) || a.length !== b.length) return false; for (let k = 0; k < a.length; k++) if (a[k] !== b[k]) return false; return true; }
  return a === b;
}
let sol;
try { sol = require(solPath); } catch (e) { emit({ load: "error", err: safe(() => String(e)) }); process.exit(0); }
emit({ load: "ok" });
for (let i = parseInt(startS); i < R.calls.length; i++) {
  const c = R.calls[i]; const f = sol[c.fn]; const tys = R.fns[c.fn] ? R.fns[c.fn].params : [];
  if (typeof f !== "function") { emit({ i, ok: false, err: "missing function " + c.fn }); continue; }
  const mk = () => c.args.map((a, k) => conv(a, tys[k]));
  if (c.mode === "time") {
    let best = null, ok = true;
    for (let t = 0; t < 3 && ok; t++) {
      const a = mk(); const t0 = process.hrtime.bigint();
      try { for (let r = 0; r < (c.reps || 1); r++) f(...a); } catch (e) { ok = false; break; }
      const dt = Number(process.hrtime.bigint() - t0); best = best === null ? dt : Math.min(best, dt);
    }
    emit({ i, ok, ns: best }); continue;
  }
  const a = mk(); const orig = a.map((x) => Array.isArray(x) ? x.slice() : x);
  try { const v = f(...a); emit({ i, ok: true, v: enc(v, 0), mut: !a.every((x, k) => same(x, orig[k])) }); }
  catch (e) { emit({ i, ok: false, err: safe(() => (e && e.name ? e.name + ": " : "") + (e && e.message !== undefined ? e.message : String(e))), mut: !a.every((x, k) => same(x, orig[k])) }); }
}
process.exit(0);
