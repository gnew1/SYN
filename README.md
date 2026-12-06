# SYN — Synthetic Computational Knowledge Language
**Discover once. Verify independently. Generalize with evidence. Reuse economically.**

New code language for AI and by AI. SYN is an independent Apache-2.0 open-source research language for typed, executable cognitive representations. It seeks fewer tokens, retries, model calls, joules and bytes per correctly solved task. No LLM is required to interpret or execute its supported programs.

## PMV v0.19.0 (graph 0.1 + module 0.2 + schema module 0.3)
The bounded pure DAG kernel supports integers, booleans, typed holes, structured diagnostics, exact affine sums and deterministic execution. The agent layer adds focused context, dictionary lookup by signature, hash-guarded atomic patches, and incremental execution with dependency-based invalidation. Type-preserving edits now check only changed definitions; topology changes rebuild reachability, and hashing still scans the graph. Compact line notation round-trips deterministically. These are engineering mechanisms, not evidence of lower LLM energy. SYN-M adds typed pure functions, bounded recursion and loops, lists, map/filter/fold and runtime contracts. SYN-SELECT searches single-hole candidates deterministically against explicit tests. SYN-MT adds a compact prefix module syntax; the unified CLI accepts all four representations without neural translation. Standalone Python compiler supports every implemented graph/module operation; no SYN runtime installation needed for generated files. Adds fixed PairInt/OptionInt/OptionBool, collection algorithms and deterministic resource charging (shared interpreter/compiler semantics). SYN-GM adds local content-addressed measured abstraction receipts, replay, and explicit reuse. SYN-O recognizes a restricted checked fold, executes a sufficient numeric domain guard and selects the faster candidate or original with budget reservation. Schema modules add nominal user-defined records and tagged variants with checked constructors/accessors and standalone compilation. SYN-X imports a strict typed pure Python subset via AST and composes closed modules with checked entry signatures. SYN-CAP adds an explicit local state capability with typed transitions and guarded atomic replacement. No native machine-code backend, unrestricted effects, formal proof checker or autonomous generalization learner yet.

## Portable PMV (Python 3.10+, standard library only)

```sh
python build_pmv.py
python dist/syn.pyz --version
python dist/syn.pyz demo
python dist/syn.pyz init main.synmt
python dist/syn.pyz run main.synmt --inputs '{"xs":[5,8,5]}'
python dist/syn.pyz compile main.synmt --out program.py
```

[PMV user manual and acceptance contract](docs/pmv.md). Copy the single archive to a clean directory; no pip installation or network needed for supported operations. The source tools remain available:

```sh
python -m unittest discover -s tests -v
python syn.py check examples/hole.syn
python syn.py run examples/affine.syn --inputs '{"n":1000000}'
python agent.py inspect examples/hole.syn --node b
python agent.py concepts --output Int
python benchmarks/incremental.py
python compact.py run examples/affine.synt --inputs '{"n":1000000}'
python benchmarks/static.py
python compiler.py examples/factorial.synmt > factorial.py
python factorial.py --inputs '{"n":6}'
python cli.py run examples/positive-squares.synmt --inputs '{"xs":[-3,2,4,0]}'
python select_syn.py examples/hole.syn --node b --cases examples/hole-cases.json --constants '[1,2,3]'
```

See [standard library](docs/stdlib.md), [state capability](docs/state.md), [interoperability](docs/interoperability.md), [schema modules](docs/schemas.md), [guarded optimization](docs/guarded.md), [generalization memory](docs/generalizations.md), [data structures](docs/data.md), [compiler](docs/compiler.md), [formal grammar](docs/grammar.md), [semantic dictionary](docs/dictionary.md), [compact modules](docs/module-text.md), [modules](docs/modules.md), [bounded synthesis](docs/select.md), [compact notation](docs/compact.md), [grammar](docs/spec.md), [dictionary](dictionary.json), [agent protocol](docs/agent-protocol.md), [architecture](docs/architecture.md), [Claude Code integration](CLAUDE.md), and [research/evaluation](docs/evaluation.md).

SYN has no affiliation with Anthropic or OpenAI. Claude Code is an optional development interface, not a dependency. The public design sources are cited in the research notes. No proprietary model code is incorporated.

[Text and bytes](docs/text-bytes.md) · [Full application translation gates](docs/full-application-gates.md).

[Restricted Rust import](docs/import-rust.md).

[Commit-pinned migration inventory](docs/migration.md).

[Nominal collections](docs/collections.md).

[Hybrid application compiler](docs/hybrid.md).
