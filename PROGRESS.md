# Development ledger
2026-12-06 — graph 0.1 / tooling v0.2 initial publication.
Implemented finite kernel, structured errors, typed holes, single-node repair, hash, deterministic wrapper, targeted context, atomic guarded edits, incremental pure evaluation. Tests and benchmark supplied; inspect CI logs for execution evidence. Static checking is still full graph. No direct Claude evaluation or energy result yet.
Next: run controlled same-model evaluation versus AST+cache; add per-node static certificate invalidation; introduce typed functions and recursion with fuel. Do not expand high-level vocabulary before measuring utility.

## Evidence from public CI
Commit 35aa0a4735969959ba56e2e1a9b5298751a3ebfe
Run: https://github.com/gnew1/SYN/actions/runs/47672240131
Job: 146153807120; CPython 3.12.16 on Ubuntu; 18/18 unit tests passed (including 1,000 randomized affine cases). Constructed DAG benchmark: 100/100 results matched, 1,004 nodes per cold run vs 2 evaluated per warm run, full graph 27,910 bytes vs focused view 632 bytes, median 2,371,406.5 ns full vs 156,160.5 ns warm (15.19x). The comparison includes repeated validation in the full path; a conventional incremental engine could implement the same optimization. Focused view and full graph contain different information; not a lossless compression ratio or a measured token saving. No LLM invocation, GPU or physical energy measurement. This is a single CI run, not a population estimate.

## v0.3 integrated
Incremental type checks for existing-node, type-preserving edits; shared validator; strict earlier-reference checks; atomic receipts; compact deterministic line grammar; randomized differential and malformed input tests; full-versus-incremental benchmark. CI passed; merged PR #1. Next: constrained operation selection, typed function definitions with bounded evaluation, measured model comparison. No measured IA energy savings.

Evidence: https://github.com/gnew1/SYN/actions/runs/47674809729 (candidate 71b552ebe13212754b741e0daa91a91f0f52fe30, merge 8989dc0490ba92f471c70c592a38f05484543aec). 27/27 unit tests, including 500 randomized edits and 1,000 affine cases. Static benchmark 100/100 results matched: 2,002 full checks vs 1 incremental check; median total patch 5,247,417.5 ns full vs 3,265,104 ns incremental, 37.78% less time. JSON 53,846 bytes vs lossless compact 37,821 bytes, 29.76% reduction. Synthetic benchmark; not a model token, energy or cross-language measurement. Full hashing, copying and invalidation still traverse data. No claim of formal proof or universal execution.

## v0.4 integrated
Added module 0.2 without altering graph 0.1: typed functions, lexical bindings, lazy if, lists, map/filter/fold, while, bounded recursion, pre/postconditions, hole scopes, canonical module identity and resource fuel. Added deterministic one-hole synthesis with explicit candidate/test/work budgets and uncertainty statuses. Grammar, dictionary, examples and regression tests supplied. CI passed; merged PR #2. Module incremental editing and native compilation remain pending; finite test matches are not proofs.

Evidence: https://github.com/gnew1/SYN/actions/runs/47675327394 (candidate 7157ce3dd8133d50a7c66878e469b14fd1d34ae6, merge 793798e14130559f9867c07cba588cf109352da3). 44/44 tests passed, including 500 randomized collection pipelines, factorial 0..19, nontermination, type and resource limits, pre/postcondition and synthesis checks. CLI positive squares [-3,2,4,0] -> 20 (60 fuel, 9 calls); factorial(6) -> 720 (121 fuel, 7 calls); one-hole synthesis found const 2 as only match among 7 tested candidates (21 work units), finite evidence only. Prior graph benchmarks rerun successfully. Next: compact module syntax and typed candidate protocol; persistent incremental identity; algebraic record/variant types and explicit capabilities; controlled LLM/energy trials. No measured model resource reduction.

## v0.5 candidate
Added SYN-MT compact prefix syntax and unified CLI for graph/module JSON and text. Strict bounded parser, exact canonical round trips, 300 randomized representation cases, malformed syntax tests, and compressed/uncompressed byte comparisons. Await CI evidence. No model-specific token or energy measurement; native compiler, effect types, full graph/module interoperability and incremental module editing remain open.
