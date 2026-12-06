# SYN data and measured abstractions (v0.7)
The module 0.2 vocabulary grows additively. Older sources remain valid; older implementations cannot run the extensions. Graph 0.1 is unchanged. The new structures are fixed, first-class immutable products and tagged options, not arbitrary user-defined records or sum types.

## Encoding and absence
PairInt has two integer fields first and second. External JSON is {"first":3,"second":7}. OptionInt and OptionBool use exactly {"tag":"none"} or {"tag":"some","value":...}. Absence is distinct from 0 and false. Extra keys, wrong payload types, missing payload and unknown tags reject. Both are accepted as input and output types, in functions, local bindings, conditionals, loop state and fold accumulators. Lists remain ListInt/ListBool only.

~~~lisp
(module lookup
  (fn lookup ((xs ListInt) (key Int)) OptionInt
    (body (index_int xs key))))
~~~
~~~sh
python cli.py run examples/lookup.synmt --inputs '{"xs":[5,8,5],"key":8}'
python cli.py run examples/lookup.synmt --inputs '{"xs":[5,8,5],"key":9}'
~~~
Use has_int/has_bool and lazy if to guard unwrap. default_int/default_bool are eager in both arguments. No implicit conversions. unwrap on none produces E_DOMAIN.

## Collection generalizations
sum_int sums mathematically, then checks the final 256-bit bound; unlike a fold using checked add it can succeed after intermediate prefix overflow cancels. Do not silently rewrite an arbitrary checked fold into sum_int. sort_int preserves multiplicity; unique_int keeps first occurrence order; index_int returns first index or none. min_int/max_int return none on empty input. all_bool/any_bool return true/false respectively on empty input. Pure, no side effects.

## Resource accounting
Existing expression/call charges remain. New scans charge n extra abstract units even if a host implementation short circuits. sort_int charges n*(max(1,bit_length(n))+1) extra units. Pair/option operations have no extra charge beyond the expression/argument evaluation. These deterministic charges are not CPU instruction counts, memory limits or measured joules. The interpreter and compiler use the same embedded data primitive definitions, checked by independent Python reference tests. No proof of minimum energy or automatic Pareto discovery is claimed.

## Generalization admission
These are candidate high-reuse abstractions, not an empirically measured P0. Record signatures, behavior, domain, counterexamples (overflow and absence), tests, and costs. The benchmark compares a checked fold with sum_int only on a safe domain where all prefixes fit. No automatic rewrite is performed. Keep the explicit contracts and compare against strong baselines before admitting broader rules.
