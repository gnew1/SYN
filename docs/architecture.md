# SYN research architecture
Objective: minimize total measured resource cost per correct task, including discovery, retrieval, model inference, execution, validation and maintenance. Safety and correctness are constraints. Source of truth is the typed graph. SYN-H (human), SYN-A (agent commands), SYN-G (graph), SYN-B (binary), SYN-X (execution) are alternate views; JSON graph, compact line notation, typed expression modules and compact module notation, bounded one-hole synthesis, agent interface, interpreters and standalone Python compiler currently exist. Exact source reconstruction requires retaining source metadata.

## Nested adaptive Pareto grammar
P0 covers the largest avoidable cost; P1 covers the residual, recursively. With conditional coverage of 80%, residual after n levels = 0.2^n, a target rather than observed distribution. Select abstractions by net benefit N*(old_cost-new_cost)-discovery-verification-maintenance. Include dictionary cost, failures and cold starts; validate on held-out tasks. Do not equate frequency with savings. Generalization records require typed signature, domain, semantics, provenance, counterexamples, evidence class, cost profile and fallback. Separate exact equivalence, contract verification, empirical pattern, approximation and hypothesis.
Proposed high-level families: DATA QUERY FLOW RULE STATE EVENT CALC STORE API VIEW AUTH RIGHT TX SYNC TASK AI SEC TEST DEPLOY PATCH. These are roadmap concepts, not executable syntax.

## Cognitive routing
Exact cache -> existing rule -> composition -> bounded symbolic search -> small model -> larger model if justified. Estimate expected total cost and chance of success; avoid attempts known to fail. CPU-first only when measured beneficial. No forced GPU. No second neural translation stage for known semantics. Use independent deterministic checks rather than a second LLM whenever feasible.

## Roadmap
S01 finite pure kernel: implemented. S02 agent interface and local repair: initial implementation. S03 incremental evaluation: initial implementation, incremental static signature verification for type-preserving edits implemented; full graph hashing remains. S04 bounded typed module functions, lists, loops and recursion implemented; unrestricted general computation and effect system not claimed; S05 effects/capabilities; S06 structural import/export; S07 deterministic standalone Python lowering implemented; native/Wasm lowering pending; S08 content store/binary codec; S09 measured generalization discovery; S10 adaptive Pareto routing; S11 constrained generation; S12 physical energy; S13 language coverage; S14 self-hosting/federation. All future items require tests and evidence. No universal translation or energy savings claim.

## v0.7 data extension
Fixed immutable product PairInt and tagged scalar options, collection generalizations and explicit abstract work charging. Shared data primitive implementation embedded in standalone output. User-defined record/variant declarations and pattern matching remain future work; measured generalizations need broader held-out benchmarks.

## PMV v0.8
A portable standard-library ZIP application with a unified user/agent CLI. Typed module hole filling extends prior graph edits; test manifests establish explicit acceptance evidence. The PMV is a bounded pure language product, not completion of the universal architecture.
