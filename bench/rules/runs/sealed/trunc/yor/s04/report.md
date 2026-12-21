FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` ended with status DONE: path_char and key_char are DEFINITION; normalize_path, link_ok and accept_uploads are TESTED (they are `tested fn`, as the lock says, so none is proved).
- I did not change the locked contracts, effect rows, steps bounds, the secret label or the lock lines. All three functions keep the locked empty effect row (no panic, diverge, io or leak) and their steps bounds.
- normalize_path makes one pass over the path. It writes into a buffer of size len(path)+1 and keeps a stack of where each kept part starts, so `..` goes back to the start of the last kept part. About 4n steps, within the 8n+20 bound.
- link_ok branches only on public data: the link and len(key). It compares the token with the secret key as a sum of `if key[i] == link[3+i] then 0 else 1`, with no early exit, so its running time does not depend on the key's contents.
- accept_uploads uses unbounded int, so `used + size` cannot overflow even with 64-bit extreme inputs. A negative quota accepts nothing.
- Checked against Python reference implementations with `yorc call --cases`: 311 normalize_path inputs (the spec examples, edge cases and random paths), 312 link_ok inputs (including non-ASCII and extreme 64-bit values in link) and 306 accept_uploads inputs. All matched. Out-of-spec paths (empty, or a space) are refused by the locked requires.
- accept_uploads has no requires (the spec allows any 64-bit sizes and quota). I did not add an i64 range requires.
- Used 4 of the 10 allowed tool calls.
