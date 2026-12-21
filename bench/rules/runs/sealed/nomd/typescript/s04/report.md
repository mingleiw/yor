FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Checked against all SPEC examples plus edge cases (`/...`, `.b`/`..c` names kept, `..` at top dropped, `/s/` with empty token, empty link, link codes outside 64-bit/ASCII, negative quota, sizes near 2^63) under node; all passed.
- Invalid inputs (outside the stated valid-call preconditions) are not rejected or thrown on; functions just compute a result.
- Scratch test files were compiled in /tmp (outside the task directory) and deleted afterwards; nothing else outside the directory was touched.
- Tool calls used: 5 of 10.
