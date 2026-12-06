# SYN PMV 0.17.0 — portable functional product
Scope: a working, locally executable language for bounded pure programs, for humans and AI agents. No network or AI account required at runtime. Python 3.10+ is the only external runtime requirement. No native machine-code target, effects or measured LLM savings yet.

## Build and run
From a checkout, run python build_pmv.py. This produces dist/syn.pyz (a Python ZIP application) and prints SHA-256. No pip or third-party packages. Copy just syn.pyz to a clean directory or compatible machine. Run python syn.pyz --version or python syn.pyz demo. On Windows use py -3 if python is unavailable. No installation into PATH is needed. The source checkout also supports python pmv.py with identical commands. Builds refuse to overwrite; choose a fresh --out path. ZIP timestamps and file order fixed; same input and compatible compression implementation yield identical archive.

## First program
~~~sh
python syn.pyz init main.synmt
python syn.pyz check main.synmt
python syn.pyz run main.synmt --inputs '{"xs":[5,8,5]}'
python syn.pyz compile main.synmt --out program.py
python program.py --inputs '{"xs":[5,8,5]}'
~~~
Use shell-specific JSON quoting (PowerShell 7 or Bash; programmatic invocations pass JSON as one argument). The starter program sums integer lists, expected 18. The compiled file is standalone Python, not an interpreter wrapper. It can be copied without SYN and compiled to CPython bytecode with python -m py_compile program.py.

## Commands
- init FILE: create a runnable starter without overwrite.
- check FILE: type report, source identity, ready flag (holes are valid incomplete syntax).
- run FILE --inputs JSON [--fuel N]: deterministic execution.
- compile FILE --out NEW: generate standalone Python; reject unresolved holes.
- hash FILE: canonical identity.
- convert FILE --format json|text --out NEW: lossless supported-format projection.
- dict [NAME] [--output TYPE]: detailed entry or filtered primitive signatures.
- grammar: offline consolidated grammar.
- inspect FILE [--target NAME]: whole typed report, or bounded graph node context / one module function and its holes.
- fill FILE --base HASH --target PATH --replacement JSON --out NEW: fill existing typed hole, preserving type and checking source identity; no in-place mutation. Graph target is node name, module target is exact diagnostic path e.g. main/body/2. Replacement is an AST array, not arbitrary host code. Explicit output required.
- synth FILE --target NODE --cases FILE [--constants JSON] [--limit N]: finite graph-only search; returns candidates, never writes automatically.
- test FILE --cases FILE [--fuel N]: 1..64 independently supplied cases, each {"inputs":...,"expected":...} or {"inputs":...,"error":"E_CODE"}. Exit 0 all passed, 2 test mismatch, 1 operational error.
- demo: deterministic self-test including compiler parity and typed-hole repair.

All output is JSON except grammar and --version; errors on stderr. No implicit external capabilities. Source/output files are explicit host CLI operations, not language effects. Hash guards compare the supplied snapshot, not a distributed lock; write to a new file to avoid overwriting concurrent changes. A passed finite test is not a proof of intent.

## PMV acceptance
1. Build from public source without pip; repeat build byte-identical in same environment.
2. Execute archive with isolated Python from clean directory, no repo imports.
3. Create and run starter, check and inspect source, retrieve dictionary and grammar offline.
4. Round-trip text/JSON with same hash; compile to standalone Python and execute without SYN.
5. Reject overwrite, invalid data, stale patch and invalid types; retain original source.
6. Repair typed graph and module holes; graph synthesis returns bounded candidates.
7. Positive and negative acceptance cases; deterministic nonzero exit on mismatch.
8. Prior regression suite and compiler parity remain green.
9. Test portable archive on Linux and Windows CI; publish evidence per platform. Android/macOS not physically verified in this iteration.
See tests/test_pmv.py and GitHub Actions for actual evidence.

## Measured knowledge memory
New commands learn, registry, evidence, replay, recall and reuse. See [generalization memory](generalizations.md) for precise admission, trust and domain limitations.

## Guarded optimization
Commands discover, dispatch and dispatch-receipt support the first exact structural rule, with conservative domain guard and budget-aware fallback. See [guarded optimization](guarded.md).

Schema module 0.3 supports bounded nonrecursive nominal records and tagged variants. See [schema modules](schemas.md).

Commands import-python and compose provide restricted deterministic source import and typed module linking. See [interoperability](interoperability.md).

Commands state-init, state-read and state-step expose explicit local state persistence; default preview is read-only, writes require commit plus expected identity. See [state capability](state.md).

Standard library discovery: dict --library math|logic|collection|sets|algorithm|linear|stats, optionally --output TYPE. See [standard library](stdlib.md).

Text, Bytes and ListText are available; see [text and bytes](text-bytes.md).

import-rust FILE --entry NAME --out NEW: strict checked u64/i64/bool profile; see [Rust import](import-rust.md).

audit-git REPOSITORY --commit SHA --out NEW [--include-programs] [--require-code-complete]: see [migration inventory](migration.md); optional local Git required.

check-app FILE; compile-app FILE --out NEW; audit-git --require-90 (preliminary byte-based gate). See [hybrid applications](hybrid.md).
