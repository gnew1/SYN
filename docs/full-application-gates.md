# Full application translation gates
A real migration must not count an opaque foreign-code payload, stub, or unverified assertion as translated. Public test fixtures are synthetic and contain no proprietary source. Pin each source tree privately by commit; classify every source file as translated, retained external dependency, build/asset data or unsupported. Unknowns block completion.

| Gate | Acceptance |
|---|---|
| A Data | Text, bytes, generic lists/maps, recursive records, bounded payload streaming; canonical wire encodings and numeric semantics |
| B Language | Rust and JavaScript/TypeScript frontends with explicit rejection and source maps; imports/linking, error propagation, generics, lifetimes/ownership, async |
| C Effects | Scoped capabilities, authenticated identity, native cryptographic providers, transactional encrypted storage, network and platform adapters |
| D Build | Native/Wasm/platform backends and reproducible dependency closure; single portable semantic package, without embedding opaque source and calling it translation |
| E Equivalence | Original and translated differential fixtures, negative security and adversarial tests, persistent state/restart and independent wire compatibility |
| F Product | Clean installation, upgrade/recovery, actual Windows/Android/Web clients, offline and cross-device scenarios, evidence tied to exact source/build |

0.15 implements part of A. All other gates remain open. A host library dependency is acceptable only if explicitly declared and verified as such; it must never be reported as a native SYN translation of its implementation.

0.16 adds a first narrow Rust frontend with checked u64/i64/bool functions, source identity and function-level maps. This is partial B, not coverage of a full Rust crate. All full application gates remain open.

0.17 adds a commit-pinned tree inventory and optional partial AST bundle. Per-file import and generated Python syntax check are not application linking, equivalence or acceptance. Product completion remains false.

0.18 adds bounded nominal sequence and dictionary types of structured values. A remains partial (no recursion, streaming or unrestricted polymorphism). Target for hybrid applications: at least 90% of a frozen original first-party code denominator genuinely translated, remaining native adapters explicitly declared; equivalence/product gates independent of coverage.

0.19 adds typed linked SYN applications with explicit host grants and a preliminary original-source byte coverage gate. This is a partial C/D facility; not a sandbox, verified native adapter, semantic coverage or complete deployment. For 90/10 acceptance freeze original first-party source units before migration; verify equivalent translated units and explicitly inventory retained native code. No opaque wrappers counted as translated.
