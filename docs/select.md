# SYN-SELECT / 0.4
Bounded, deterministic synthesis for exactly one reachable typed hole in graph 0.1. Enumerates supplied scalar constants of the requested type, then single existing primitive applications to earlier nodes whose types match. It tests against explicit input/output cases. No neural calls. No writes. A match is a proposal, not a semantic proof.

~~~sh
python select_syn.py examples/hole.syn --node b --cases examples/hole-cases.json --constants '[1,2,3]'
~~~
The response includes the base graph identity, matching replacement rows, attempted candidate count, test executions and work units. Search is limited to 256 candidates, 64 test cases, 32 constants and 200000 estimated node-case work units. Work units count graph size per test, not CPU instructions or joules. If truncated, status cannot claim uniqueness. unique_in_search means only one match among this finite grammar and supplied tests. Even if unique, independently validate against user intent and additional cases. Cases with different reachable inputs can reject candidates. Multi-hole and multi-step synthesis, algebraic proof, statistical ranking and module synthesis remain pending.
