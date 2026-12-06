# SYN graph 0.1: implemented grammar
UTF-8 JSON, unique object keys. Top-level fields exactly syn, nodes, root. Node insertion order is topological; all references must precede use.
```ebnf
program = object(syn: "0.1", nodes: node_map, root: identifier);
node_map = "{", entry, { ",", entry }, "}";
entry = identifier, ":", node;
node = '["const",', literal, ']' | '["input",', type, ']'
     | '["hole",', type, ']' | '[', operation, { ',', identifier }, ']';
type = '"Int"' | '"Bool"';
literal = integer | 'true' | 'false';
```
Identifiers match [A-Za-z_][A-Za-z_0-9]{0,63}. Int magnitude <=256 bits; Bool is distinct. Limits: 4096 nodes, 1 MB input. Dictionary defines exact signatures. All nodes validate, holes anywhere block execution, reachable nodes evaluate once in topological order. Boolean and select operators are eager. Unknown operations, cycles, forward references, missing inputs, wrong types and domain failures reject. No language-level network/file/shell effects. These limits are not a certified sandbox. Hash = SHA-256 of compact JSON in fixed top-level order with node order retained; not semantic equivalence, authorship, or a proof. Python export is a deterministic runtime wrapper. Agent session preserves graph format and uses its hash as a stale-edit guard.
