# Shared workflow for any coding agent
1. Read README, docs/spec.md and PROGRESS.md; inspect only relevant nodes/files.
2. Run current tests and establish a baseline. State a narrow acceptance condition.
3. Reuse existing concepts before inventing abstractions. Prefer typed, hash-guarded patches. Do not silently change semantics.
4. Implement one independently testable change. Run tests and adversarial cases. If blocked, record exact failure and continue an independent task; do not mark it complete.
5. Update PROGRESS with actual evidence, open limitations and next actionable task. Commit a coherent diff only after checks; never overwrite another agent's work.
6. Treat a model's proposed fix as untrusted until checked. Independent verification is preferred to repeated neural interpretation.
