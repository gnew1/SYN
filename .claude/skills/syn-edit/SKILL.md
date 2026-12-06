---
name: syn-edit
description: Inspect and repair an existing SYN typed graph using bounded context and deterministic validation.
---
Inspect a node with python agent.py inspect FILE --node NODE. Use the returned base fingerprint and types; consider only compatible dictionary operations. Use agent.Session.apply(base, edits) for atomic edits and run(inputs,budget) for evaluation. For invalid input graphs use syn.py check and patch to diagnose a single replacement. Do not accept type compatibility as proof of intent. Verify against independent acceptance cases, record evaluated/reused nodes and failures. Avoid a second LLM translation. Save snapshots only with explicit user intent. Read docs/agent-protocol.md for exact interfaces.
