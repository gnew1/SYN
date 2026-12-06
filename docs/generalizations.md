# SYN-GM 0.9: measured generalization memory
A local, content-addressed registry of complete pure modules. A proposed abstraction is compared to a baseline with identical named entry parameters and return type. Supply a domain statement and 1..64 distinct acceptance inputs with independent expected values or semantic error codes. Domain statements are descriptive, not enforced predicates. Finite tests are not a proof of equivalence or evidence of independent held-out sampling.

~~~sh
python pmv.py learn --store memory --name sum_bounded --domain 'All prefix sums fit in Int' --baseline examples/gm-fold.synmt --candidate examples/gm-sum.synmt --cases examples/gm-cases.json
python pmv.py registry --store memory --output Int
python pmv.py replay RECEIPT_ID --store memory
python pmv.py reuse RECEIPT_ID --store memory --inputs '{"xs":[5,8,5]}'
python pmv.py recall RECEIPT_ID --store memory --out recovered.synmt
~~~
The same commands run with python syn.pyz. learn writes an immutable JSON receipt named by its SHA-256, including both programs, hashes, engine fingerprint, cases, outcomes, counterexamples and resource metrics. Exit 0 for measured_candidate, 2 for counterexample or not_beneficial, 1 for invalid input. No silent overwrite; identical receipt is idempotent. Local registry is a trusted directory, not an authenticated or concurrent database. Interrupted writes are detectable by content hash. No sensitive inputs should be placed in a public registry.

Admission: every case passes both programs against expected output/error; at least one value case; candidate abstract fuel never increases on any successful case; total fuel and compact source bytes do not increase; one strictly decreases. Calls are recorded, not optimized. Budget/depth exhaustion cannot be used as semantic evidence. The two metrics are proxies, not tokens or joules; acquisition, storage, verification and maintenance overhead are not measured here. No autonomous discovery, nested Pareto coverage measurement, or global optimality claim.

evidence reads receipt; replay recomputes all results and requires the same engine fingerprint. Hashes prove content integrity, not authorship or truth: anyone can manufacture a receipt. Use replay before trusting imported receipts. recall and reuse perform cheap integrity/version/type checks, not full replay; they assume a locally trusted registry and explicit user selection. reuse does not enforce the domain statement or promise baseline equivalence for unseen inputs. No automatic compiler rewrite or promotion to the built-in dictionary. A changed engine requires registering again. Store scanning capped at 256 receipts. Max receipt 3 MB. Source and interpreter limits still apply.

Counterexample: for maximum bounded Int M, list [M,1,-1], checked fold overflows at the second step, while sum_int returns M. A generalization can be valuable without universal substitutability. The supplied tests include an explicit overflow counterexample. Future work: executable domain predicates, proof certificates, held-out tests and automatic discovery.
