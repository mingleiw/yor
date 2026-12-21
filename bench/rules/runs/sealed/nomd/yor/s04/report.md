FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (path_char, key_char: DEFINITION; normalize_path, link_ok, accept_uploads: TESTED; for_human empty, no assumptions). Certificate solution.done.json written.
- Locked contracts, effects (none: no panic/diverge/leak) and steps bounds were kept unchanged; only the bodies were written (plus loop invariants/decreases).
- link_ok is constant-time in the secret key: it branches only on link contents and len(key) (public), and folds the per-character comparison with a select (`bad = if key[i] == link[3+i] then bad else 1`), with no early exit on a key mismatch.
- normalize_path keeps a stack of (start, end) indices of kept parts, popped on `..`, then builds "/" + parts joined by "/"; linear, within steps <= 8*len(path)+20.
- accept_uploads: one pass with a running accepted total; a negative quota accepts nothing.
- Checked with `yorc call --cases` against a Python reference: spec examples, edge cases (".", "..", "...", "//", no leading slash, link shorter than "/s/", trailing "/", 64-bit values in link, quota at i64 max) plus ~400 random cases per function; 0 mismatches. Out-of-spec inputs (empty path, space in path, empty key, non-alphanumeric key) are refused by the locked requires.
- Deviation: the body-insertion helper and test generator scripts were written to /tmp (s04_bodies.py, s04_gen.py), outside the task folder; they only edited/tested files inside it.
