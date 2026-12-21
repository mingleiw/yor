"""The swarm-5 protocol's yor surface: built-in effects net / nondet / taint, host bindings, untrusted data."""
import os, subprocess, sys, tempfile, json
import pytest
from yorc.lang import parse, YorError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ok(src):
    return parse(src)


def bad(src, words):
    with pytest.raises(YorError) as e:
        parse(src)
    assert words in str(e.value)


def test_host_bindings_need_their_effects():
    bad("fn f(x: int) -> int\n{\n  return http_post(\"u\", [x]);\n}\n", "effect net")
    bad("fn f() -> int\n{\n  return clock();\n}\n", "effect nondet")
    bad("fn f() -> int\n{\n  return random(3);\n}\n", "effect nondet")
    ok("fn f(x: int) -> int\n  effects { net }\n{\n  return http_post(\"u\", [x]);\n}\n")
    ok("fn f() -> int\n  effects { nondet }\n{\n  return random(3) + clock();\n}\n")


def test_untrusted_may_be_returned_and_passed_to_pure_helpers():
    ok("fn esc(c: int) -> int\n{\n  return c;\n}\n\n"
       "fn q(t: untrusted [int]) -> [int]\n{\n  let r: [int] = [0; len(t)];\n  let i: int = 0;\n"
       "  while i < len(t) {\n    r[i] = esc(t[i]);\n    i = i + 1;\n  }\n  return r;\n}\n")


def test_untrusted_never_printed_without_taint():
    src = "fn f(t: untrusted [int]) -> int\n  effects { io }\n{\n  print_text(t);\n  return 0;\n}\n"
    bad(src, "prints untrusted input")
    ok(src.replace("effects { io }", "effects { io, taint }"))
    bad("fn g(t: [int]) -> int\n  effects { io }\n{\n  print_text(t);\n  return 0;\n}\n\n"
        "fn f(t: untrusted [int]) -> int\n  effects { io }\n{\n  return g(t);\n}\n", "untrusted")


def test_lock_refuses_new_effects(tmp_path):
    f = tmp_path / "m.yor"
    f.write_text("fn f(x: int) -> int\n{\n  return x;\n}\n")
    env = dict(os.environ, PYTHONPATH=ROOT)
    subprocess.run([sys.executable, "-m", "yorc", "lock", str(f)], check=True, env=env, capture_output=True)
    locked = f.read_text()                     # the lock is written into m.yor: edit the function, keep the lock
    assert "// yor-rules-lock v1" in locked
    for eff, body in (("net", "http_post(\"u\", [x])"), ("nondet", "clock()")):
        f.write_text(locked.replace("fn f(x: int) -> int\n{\n  return x;\n}\n",
                                    f"fn f(x: int) -> int\n  effects {{ {eff} }}\n{{\n  return {body};\n}}\n"))
        r = subprocess.run([sys.executable, "-m", "yorc", "check", str(f)], env=env, capture_output=True, text=True)
        assert r.returncode != 0 and f"added the effect `{eff}`" in (r.stdout + r.stderr)
