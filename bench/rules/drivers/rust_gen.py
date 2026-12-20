"""Generate a Rust driver main.rs for a program's functions."""

def main_rs(fns):
    L = [
        "#![allow(unused)]",
        "mod solution;",
        "use std::io::Write;",
        "use std::cell::RefCell;",
        "thread_local! { static MSG: RefCell<String> = RefCell::new(String::new()); }",
        "fn pa(s: &str) -> Vec<i64> { s.split_whitespace().map(|x| x.parse::<i64>().unwrap()).collect() }",
        "fn js(s: &str) -> String { let mut o = String::from(\"\\\"\");",
        "  for c in s.chars() { match c { '\"' => o.push_str(\"\\\\\\\"\"), '\\\\' => o.push_str(\"\\\\\\\\\"),",
        "    c if (c as u32) < 0x20 => o.push_str(&format!(\"\\\\u{:04x}\", c as u32)), c => o.push(c) } }",
        "  o.push('\"'); o }",
        "fn ei(x: i64) -> String { format!(\"{{\\\"t\\\":\\\"int\\\",\\\"v\\\":\\\"{}\\\"}}\", x) }",
        "fn eb(x: bool) -> String { format!(\"{{\\\"t\\\":\\\"bool\\\",\\\"v\\\":{}}}\", x) }",
        "fn ev(x: &[i64]) -> String { format!(\"{{\\\"t\\\":\\\"list\\\",\\\"v\\\":[{}]}}\", x.iter().map(|y| ei(*y)).collect::<Vec<_>>().join(\",\")) }",
        "fn main() {",
        "  std::panic::set_hook(Box::new(|info| { let m = if let Some(s) = info.payload().downcast_ref::<&str>() { s.to_string() } else if let Some(s) = info.payload().downcast_ref::<String>() { s.clone() } else { String::from(\"panic\") }; MSG.with(|x| *x.borrow_mut() = m); }));",
        "  let argv: Vec<String> = std::env::args().collect();",
        "  let data = std::fs::read_to_string(&argv[1]).unwrap();",
        "  let start: usize = argv[2].parse().unwrap();",
        "  let mut out = std::fs::OpenOptions::new().append(true).create(true).open(&argv[3]).unwrap();",
        "  out.write_all(b\"{\\\"load\\\":\\\"ok\\\"}\\n\").unwrap();",
        "  for (i, line) in data.lines().enumerate() {",
        "    if i < start { continue; }",
        "    let p: Vec<&str> = line.split('|').collect();",
        "    let fi: usize = p[0].parse().unwrap(); let mode = p[1]; let reps: usize = p[2].parse().unwrap();",
        "    let s: String = match fi {",
    ]
    for k, f in enumerate(fns):
        decl, args = [], []
        for j, (_, ty) in enumerate(f["params"]):
            if ty == "[int]":
                decl.append(f"let a{j}: Vec<i64> = pa(p[{3 + j}]);"); args.append(f"&a{j}")
            elif ty == "int":
                decl.append(f"let a{j}: i64 = p[{3 + j}].trim().parse().unwrap();"); args.append(f"a{j}")
            else:
                decl.append(f"let a{j}: bool = p[{3 + j}].trim() == \"true\";"); args.append(f"a{j}")
        encf = {"int": "ei(v)", "bool": "eb(v)", "[int]": "ev(&v)"}[f["ret"]]
        call = f"solution::{f['name']}({', '.join('std::hint::black_box(' + a + ')' for a in args)})"
        L += [
            f"      {k} => {{ {' '.join(decl)}",
            "        if mode == \"time\" {",
            "          let mut best: u128 = u128::MAX; let mut ok = true;",
            "          for _ in 0..3 { let t0 = std::time::Instant::now();",
            f"            let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {{ for _ in 0..reps {{ std::hint::black_box({call}); }} }}));",
            "            if r.is_err() { ok = false; break; } let dt = t0.elapsed().as_nanos(); if dt < best { best = dt; } }",
            "          format!(\"{{\\\"i\\\":{},\\\"ok\\\":{},\\\"ns\\\":{}}}\\n\", i, ok, if ok { best } else { 0 })",
            "        } else {",
            "          MSG.with(|x| x.borrow_mut().clear());",
            f"          let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {call}));",
            "          match r {",
            f"            Ok(v) => format!(\"{{{{\\\"i\\\":{{}},\\\"ok\\\":true,\\\"v\\\":{{}},\\\"mut\\\":false}}}}\\n\", i, {encf}),",
            "            Err(_) => { let m = MSG.with(|x| x.borrow().clone()); format!(\"{{\\\"i\\\":{},\\\"ok\\\":false,\\\"err\\\":{},\\\"mut\\\":false}}\\n\", i, js(&format!(\"panic: {}\", m))) }",
            "          }",
            "        }",
            "      }",
        ]
    L += [
        "      _ => String::from(\"{}\\n\"),",
        "    };",
        "    out.write_all(s.as_bytes()).unwrap();",
        "  }",
        "}",
    ]
    return "\n".join(L) + "\n"


def input_lines(fns, calls):
    idx = {f["name"]: k for k, f in enumerate(fns)}
    tys = {f["name"]: f["params"] for f in fns}
    rows = []
    for c in calls:
        cols = [str(idx[c["fn"]]), c.get("mode", "call"), str(c.get("reps", 1))]
        for a, (_, ty) in zip(c["args"], tys[c["fn"]]):
            cols.append(" ".join(map(str, a)) if ty == "[int]" else (str(a).lower() if ty == "bool" else str(a)))
        rows.append("|".join(cols))
    return "\n".join(rows) + "\n"
