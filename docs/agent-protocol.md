# SYN-A / v0.3 agent interface
A model issues operations on a typed graph, not instructions to another model. The Python Session is provider-neutral; CLI batch reads one JSON array from stdin and returns JSON Lines. No network or write side effects.
- inspect(node,limit=12): exact fingerprint, one-hop definitions and types, compatible result signatures, truncation count, hole count. Limits 1..64. This is a local view, not a proof of completeness.
- concepts(output): list matching output signatures without loading entire source.
- apply(base,edits): compare-and-swap fingerprint; 1..64 existing node replacements; preserve target types; incremental signature checks before commit; return head and invalidated count. Edits are proposals, not automatic correctness guarantees.
- run(inputs,budget): validate input keys/types, invalidate descendants of changed inputs, reuse cached values, evaluate missing reachable nodes; budget is number of node evaluations (not CPU time or joules). Failed runs do not commit cache.
- snapshot(): complete graph for external persistence. Restore Session(snapshot). Cache and history are not serialized.
```python
import syn
from agent import Session
s=Session(syn.load("examples/hole.syn"))
view=s.inspect("b")
s.apply(view["base"],{"b":["const",2]})
assert s.run()["value"]==42
assert s.run()["evaluated"]==0
```
The cache is per session and only valid for the pure bounded kernel. Initial validation is full; edits preserve names, order, root and node types, so unchanged signatures remain valid. Changed definitions are checked against predecessor positions. Rewiring rebuilds reachability and reverse edges; snapshot copying, cache invalidation and hash serialization still traverse data. Receipts report checked and topology_changed. Zero evaluations is not zero computation. Invalid source graph repair remains available via syn.patch. No speculative neural repair, proof of user intent, persistent cache, or transactional I/O is claimed.
