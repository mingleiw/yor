# CLAUDE.md — flagkit

flagkit is the feature-flag library embedded in ~40 services. It evaluates
flags locally against a cached ruleset that a background fetcher pulls from
the flag service. Because it runs inside everyone else's process, the bar for
safety and performance is higher than for a normal service.

## Evaluation core

- `evaluate()` and everything under `eval/` must be pure and deterministic: same ruleset + same context = same result. No network, no file reads, no env lookups, no randomness, no `time.Now()`. Time-based rules receive the timestamp from the caller via `EvalContext.Now`.
- Percentage rollouts use `bucket.Hash(flagKey, salt, unitID)` — murmur3, stable across languages. Don't swap the hash or change how the input string is assembled; that reshuffles every user's bucket.
- `evaluate()` never panics and never returns an error to the caller. On a malformed rule or a missing flag, return the flag's default and record the reason in `EvalResult.Reason`.
- Evaluation must not allocate on the hot path for simple boolean flags. There's a benchmark (`BenchmarkEvaluateBool`) — keep it at 0 allocs/op and under 200ns.
- Don't evaluate against fields that aren't in the declared `EvalContext`. No reflection over arbitrary structs.

## Fetcher and cache

- Only `fetch/` does I/O. It polls the flag service, verifies the ruleset signature with `verify.Signature`, and atomically swaps the cache. An unsigned or badly signed ruleset is rejected and the old one kept.
- The cache is read lock-free (`atomic.Pointer`). Don't introduce a mutex on the read path.
- If the flag service is unreachable at startup, fall back to the bundled snapshot passed in `Options.Bootstrap`; never block service startup for more than `Options.StartupTimeout` (default 2s).
- Backoff on fetch failures is exponential with jitter, capped at 60s. No tight retry loops.
- Never log full evaluation contexts — they carry user ids, emails, and sometimes IP. Log flag keys and reasons only.

## Public API and dependencies

- Anything exported from the root package is public API used by other teams. Don't rename or change signatures without a deprecation cycle; ask first.
- Zero non-stdlib dependencies in the root and `eval/` packages. `fetch/` may use the internal `httpx` wrapper and nothing else. New deps need a discussion in the PR, before you write the code.
- Errors returned from `fetch/` wrap with `%w` and use the sentinel errors in `errors.go` so callers can `errors.Is`.

## Testing and process

- `go test ./... -race` must pass. Changes to `eval/` must also pass the cross-language conformance suite: `make conformance` (compares against the golden file in `testdata/conformance.json`).
- New rule operators need table-driven tests covering type mismatches and missing attributes, not just the happy path.
- Run `gofmt` and `golangci-lint run`. Keep exported identifiers documented — the linter enforces it.
- Update `CHANGELOG.md` under "Unreleased" for any user-visible change. Conventional commit prefixes (`feat:`, `fix:`, `perf:`) — the release tooling reads them.
- Bumping the major version or changing the ruleset wire format needs sign-off from the platform team. Don't do it in a drive-by.
