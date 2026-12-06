# SYN-M: module format 0.2
The original graph 0.1 is unchanged. Module format adds typed, pure reusable functions and structured expression trees. Both use the same bounded scalar semantics; module execution is deterministic and does not use a model. Module data is not yet a shared DAG and does not use agent.Session incremental edits.

JSON object fields: syn="0.2", functions (name -> definition), entry (function name).
Each definition has params (ordered pairs [name,type]), returns, body and optional requires/ensures (arrays of Boolean expressions).
Types: Int (magnitude at most 256 bits), Bool, ListInt, ListBool (at most 256 scalar elements). Lists are immutable internally, external JSON arrays. No implicit conversions. All expressions checked before any execution, including dead branches and unused functions. Functions can refer to each other; no shadowing within lexical scopes, result reserved for postconditions.

Expression grammar (JSON arrays; metavariables not literal):
~~~text
["const", scalar]
["var", name]
["hole", type]
["let", name, value_expr, body_expr]
["if", condition, true_expr, false_expr]
["assert", condition, value_expr]
["op", primitive_name, expr...]
["call", function_name, expr...]
["list", "Int"|"Bool", expr...]
["map", function_name, list_expr]
["filter", predicate_name, list_expr]
["fold", function_name, initial_expr, list_expr]
["while", state_name, initial_expr, condition, next_expr]
~~~
if is lazy; inherited select_int/select_bool and boolean primitives remain eager. Function parameters and primitive arguments evaluate left to right. map and filter accept one scalar argument; fold takes accumulator and scalar element and returns same accumulator type. while checks condition and repeatedly replaces immutable state. Pre/postconditions execute on every invocation; postconditions can reference result. They are runtime checks, not formal proofs. Recursion is permitted within global fuel and runtime depth, including recursive contracts. Failure returns a structured diagnostic, not partial successful results. No I/O, network, mutation, foreign calls or unrestricted eval.

Limits: 128 functions, 16 parameters each, 8192 expression nodes, static nesting 48, runtime nesting 100, max fuel 100000 (default 10000). Fuel counts expression visits, function calls, iteration steps and some list operations; it is not wall time, memory or energy. A bounded interpreter is not a hardened sandbox. Program hash is compact sorted-key JSON SHA-256, preserves parameter list order, not a proof of semantics. Hole diagnostics include lexical scope and type. Module checker rejects any unresolved hole before run; automatic module repair is not yet supported.

~~~sh
python module.py check examples/positive-squares.synm
python module.py run examples/positive-squares.synm --inputs '{"xs":[-3,2,4,0]}'
python module.py run examples/factorial.synm --inputs '{"n":6}'
~~~
See module_dictionary.json for grammar forms and added primitives. Inherited graph primitives use dictionary.json.

## v0.7 additive extensions
Types additionally include PairInt, OptionInt and OptionBool, with constructors, selectors and collection algorithms defined in [data.md](data.md). Scalar list constraints unchanged. New primitives use the existing typed op expression and compact primitive-call syntax. Additional work charges are listed in the semantic dictionary. Existing module 0.2 programs retain prior behavior.
