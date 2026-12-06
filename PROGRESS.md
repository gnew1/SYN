# Development ledger
2026-12-06 — graph 0.1 / tooling v0.2 initial publication.
Implemented finite kernel, structured errors, typed holes, single-node repair, hash, deterministic wrapper, targeted context, atomic guarded edits, incremental pure evaluation. Tests and benchmark supplied; inspect CI logs for execution evidence. Static checking is still full graph. No direct Claude evaluation or energy result yet.
Next: run controlled same-model evaluation versus AST+cache; add per-node static certificate invalidation; introduce typed functions and recursion with fuel. Do not expand high-level vocabulary before measuring utility.

## Evidence from public CI
Commit 35aa0a4735969959ba56e2e1a9b5298751a3ebfe
Run: https://github.com/gnew1/SYN/actions/runs/47672240131
Job: 146153807120; CPython 3.12.16 on Ubuntu; 18/18 unit tests passed (including 1,000 randomized affine cases). Constructed DAG benchmark: 100/100 results matched, 1,004 nodes per cold run vs 2 evaluated per warm run, full graph 27,910 bytes vs focused view 632 bytes, median 2,371,406.5 ns full vs 156,160.5 ns warm (15.19x). The comparison includes repeated validation in the full path; a conventional incremental engine could implement the same optimization. Focused view and full graph contain different information; not a lossless compression ratio or a measured token saving. No LLM invocation, GPU or physical energy measurement. This is a single CI run, not a population estimate.

## v0.3 candidate
Incremental type checks for existing-node, type-preserving edits; shared validator; strict earlier-reference checks; atomic receipts; compact deterministic line grammar; randomized differential and malformed input tests; full-versus-incremental benchmark. Pending CI evidence. Next: constrained operation selection, typed function definitions with bounded evaluation, measured model comparison. No measured IA energy savings.
