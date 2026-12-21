TASK x03 STATUS: DONE
TASK x05 STATUS: DONE
TASK x11 STATUS: DONE
TASK x14 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- All four are draft `fn`s; each `requires` copies the spec's input limits (lengths, code/value ranges; x14 also cap range, length multiple of 3, key and value ranges).
- Checked with `yorc call --cases - --failures-only` against independent Python references (x05 uses Python's base64 with a re-encode round trip; x14 uses OrderedDict), 2 random seeds each, plus hand edge cases. Results: x03 958+958+27 cases, x05 1521+1516, x11 1522+1522, x14 1504+1504; 0 mismatches.
- The one refused case was a test input of mine that was 121 characters long, outside the spec's 120 limit; the `requires` refused it as it should. That was a test-input mistake, not a code bug.
- x03 checks syntax over the whole token list first, then evaluates left to right and stops at the first error. Floor division is a helper because yor's `/` is Euclidean.
