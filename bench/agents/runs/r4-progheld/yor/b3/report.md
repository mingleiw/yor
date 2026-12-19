TASK q05 STATUS: DONE
TASK q06 STATUS: DONE
BUGS_CAUGHT: 0

Notes:
- Both functions are draft `fn` with no `requires`, so every input the spec allows is accepted; no contract can fail at run time. `yorc check` passes on both files (DRAFT, 200 random runs each, no failures).
- q05 heap_sim: the heap is tracked in 4-unit cells (all block starts and lengths are multiples of 4). Checked with 6 hand-worked cases (t05.yor) and 500 random command lists (seeds 1 and 2) compared against a separate Python simulator written at unit level (scratch/ref05.py). Every result matched.
- q06 json_query: an iterative parser with an explicit stack builds a preorder node table (subtree ends let it jump to children and walk descendants in document order), then a path parser and an evaluator. Checked with 43 hand-worked cases (t06.yor) and 900 random documents and paths, some mutated to hit document and path error positions (seeds 1 to 3, about 430 document errors and 94 path errors). These were compared against a separate recursive-descent Python reference (scratch/ref06.py). Every result matched.
- Every check passed on the first run, so no bugs were caught.
- One reading of the spec: the index step `[-0]` is taken as 0, the first element.
