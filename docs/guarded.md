# SYN-O 0.10: guarded structural generalization
The first exact rule recognizes a complete module with precisely two functions: a contract-free entry accepting one ListInt and returning Int with body (fold STEP 0 XS), and a contract-free STEP(Int, Int)->Int whose body is exactly (add A B), in parameter order. Names may vary; all other shapes are left alone. No arbitrary empirical rewrite is allowed.

~~~sh
python pmv.py discover examples/gm-fold.synmt --out candidate.synmt
python pmv.py dispatch examples/gm-fold.synmt --inputs '{"xs":[5,8,5]}'
~~~
Discovery returns a candidate module, its identities, a machine-readable domain and a mathematical justification. It does not modify the source. Candidate is (sum_int XS). Domain: sum(abs(x) for x in XS) <= 2^256-1. The guard is executed by the optimizer on validated integer lists, not by an LLM.

Proof argument: triangle inequality bounds the absolute value of every prefix by the absolute sum. Thus all checked additions fit; induction gives the same mathematical sum as sum_int. Outside the sufficient domain, no substitution is performed; some safe inputs are conservatively excluded. This is a reviewed mathematical argument for one fixed rule, not a general machine-checked proof system.

Fuel for n elements: original 4+5n, candidate 3+n, guard 1+n. Dispatch includes the guard charge and never optimizes an empty list (no strict gain). Before evaluating the guard, reserve original-path fuel plus guard cost. If insufficient, execute original with the full supplied budget. On false guard execute original with remaining budget; the reservation ensures it cannot newly exhaust fuel. The original semantic error (including overflow) propagates. Dispatch may consume more fuel on fallback; it does not claim optimality for every input. For invalid inputs and unrecognized structures use ordinary interpreter. Fuel is an abstract resource counter; input validation, discovery and hashing are not fully represented by fuel.

A persisted generalization can be used via dispatch-receipt ID --store DIR --inputs JSON. This checks engine and receipt status, reconstructs the exact rule independently and compares both program identities. It does not trust a receipt's assertions of equivalence or run an arbitrary guard. Existing v0.9 learn/replay/reuse semantics are unchanged. Direct reuse remains explicit and not domain-guarded; use dispatch-receipt for this supported rule. Receipt replay is still needed for verifying historical test claims. No compilation of dispatch yet; generated candidate may be compiled separately but must not be used as unconditional replacement.

Benchmark reports warm baseline and dispatch with input decoding, and direct Python sum as a reference. Direct Python sum is not semantically identical under bounds; no claim that SYN is faster than a well-written native implementation. Discovery costs excluded from warm timing and must be amortized. No physical energy or LLM measurement. Future: rule catalog, executable domain predicates in SYN, proof certificates, automatic discovery beyond exact templates, measured Pareto routing.
