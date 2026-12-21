# search-api — notes for coding agents

This service sits behind the storefront and the partner API. It parses free-text
queries, applies user-supplied filters, hits the search index (OpenSearch) for
ranking, and hydrates results from the Postgres catalog. Read this before you
touch anything under `search/`.

## Layout and boundaries

- `query/` is pure: `parse_query` and everything it calls take a string and return a `ParsedQuery`. No network, no DB, no logging side effects, no reading env vars. If you need config in the parser, pass it in.
- Only `index_client.py` talks to OpenSearch and only `catalog/repo.py` talks to Postgres. Handlers in `api/` go through `SearchService`; they should never import the index client or open a DB session themselves.
- `ranking/` must not know about HTTP. Don't pass `Request` objects or headers into ranking functions — extract what you need (locale, user segment) in the handler.
- Please don't add a second path to the catalog "just for this endpoint." If `CatalogRepo` is missing a method, add it there with a test.

## Query and filter handling

- Every filter key coming from the client is checked against `ALLOWED_FILTER_FIELDS` before it gets anywhere near the index or SQL. Unknown keys are a 400, not silently dropped.
- Never build SQL by string formatting or f-strings, including for `ORDER BY` and column names. Values go in as bound params; sort columns are mapped through `SORT_COLUMNS` (an explicit dict).
- Same idea for the index: build queries with the DSL builders in `index_query.py`. Do not pass raw user text into `query_string` queries — use `multi_match`/`simple_query_string`, which don't accept the Lucene syntax users can abuse.
- Cap the query string at 512 chars and at most 20 filter clauses per request; reject (400) rather than truncate silently.
- `page_size` max is 100. Deep pagination past 10k results uses `search_after`, never `from`.

## Data and privacy

- Raw query text is personal data in some regions. Don't log it at INFO or above. `log_query_event` hashes it — use that instead of writing your own log line.
- Results for logged-in users may include personalised boosts; never cache a personalised response under a shared cache key. Cache keys must include `user_segment` or skip the cache.
- Don't return catalog fields that aren't in `PublicProductSchema` (cost price, supplier id, internal notes are in the row and must stay internal).

## Errors and performance

- Index timeouts fall back to the catalog-only path (`fallback_search`) and set `degraded: true` in the response. Don't turn an index timeout into a 500.
- The p99 budget for `/search` is 250 ms. Anything that adds a round trip to the request path needs a note in the PR on what it costs.
- Catalog hydration is one batched query per page (`get_products_by_ids`). An N+1 here will get flagged in review.

## Tests, build, process

- `make test` runs unit tests; `make test-integration` spins up OpenSearch + Postgres via docker compose. Both need to pass before you open a PR.
- New filter fields need a test showing an invalid value is rejected, plus a test against the injection fixtures in `tests/fixtures/hostile_queries.txt`.
- Formatting is `ruff format` + `ruff check`; type-check with `mypy --strict search/`. Don't add `# type: ignore` without a comment saying why.
- Commit messages: `search: <imperative summary>`, one logical change per commit. Link the ticket in the PR description.
- Ask before changing the index mapping (`mappings/products.json`) — it needs a reindex and a coordinated deploy. Same for adding a new dependency to `pyproject.toml`.
