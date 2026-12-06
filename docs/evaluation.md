# Research design and public sources (2026-12-06)
Study public Claude Code v2.1.337 (2026-12-04): https://github.com/anthropics/claude-code/releases/tag/v2.1.337
Agent loop and subagents: https://code.claude.com/docs/en/how-claude-code-works
Context engineering: https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
Tool search and programmatic calls: https://www.anthropic.com/research/advanced-tool-use
Long-running state: https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
Independent evaluation: https://www.anthropic.com/research/harness-design-long-running-apps
Multi-agent trade-offs: https://www.anthropic.com/research/multi-agent-research-system
Public technical inspiration only; no Claude model or proprietary source incorporated. Use small context slices, deterministic batches and persistent graph snapshots. Parallel agents are optional and should be justified by measured marginal benefit; total tokens, not wall time alone, count.

## Required controlled trial
A: conventional language + strong tools; B: same language with AST editing, incremental caching and equivalent libraries; C: SYN then neural translation (negative control); D: SYN deterministic execution; E: SYN plus agent protocol and constrained generation. Hold model, tasks, budgets, acceptance tests and hardware constant. Randomize order; record cold/warm runs, retries, input/output/reasoning tokens where observable, elapsed time, memory, wall-meter joules and amortized dictionary costs. Use independently authored acceptance tests. Report success rate and joules per correct task, failures included. Stratify by new vs recurring problems. Compare E with B, not an intentionally weak baseline. Current benchmark only demonstrates fewer node evaluations and smaller context bytes in a constructed DAG; it does not measure tokens, GPU, joules or model performance.

## External review request
Ask any authorized model, including Claude, to find counterexamples to cache invalidation, stale-patch protection, typed holes, budgets and effect isolation; propose minimal tested changes; do not allow network/credentials access by default. Record actual model/version and command, tests and outcomes. A review has not been run with Claude in this release.
