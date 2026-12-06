# SYN semantic dictionary v0.7

Normative executable inventory; see [machine-readable dictionary](../semantic_dictionary.json). All primitives are pure, eager and statically typed. Complexity describes the operation, not a measured energy cost. No unimplemented concept is advertised as executable.

## Types

- **Int**: signed integers with magnitude <= 2^256-1; JSON integer.
- **Bool**: true or false only; JSON boolean.
- **ListInt**: 0..256 Int values; JSON array; immutable internally.
- **ListBool**: 0..256 Bool values; JSON array; immutable internally.

## Primitives

| Name | Signature | Semantics | Domain | Errors | Example → result |
|---|---|---|---|---|---|
| `add` | (Int, Int) → Int | a + b | result magnitude &lt;= 256 bits | E_VALUE | `(add 2 3)` → `5` |
| `sub` | (Int, Int) → Int | a - b | result magnitude &lt;= 256 bits | E_VALUE | `(sub 2 3)` → `-1` |
| `mul` | (Int, Int) → Int | a * b | result magnitude &lt;= 256 bits | E_VALUE | `(mul 6 7)` → `42` |
| `lt` | (Int, Int) → Bool | a &lt; b | all typed inputs | — | `(lt 2 3)` → `true` |
| `eq` | (Int, Int) → Bool | a = b | all typed inputs | — | `(eq 2 3)` → `false` |
| `and` | (Bool, Bool) → Bool | a and b (both arguments evaluated) | all typed inputs | — | `(and true false)` → `false` |
| `or` | (Bool, Bool) → Bool | a or b (both arguments evaluated) | all typed inputs | — | `(or true false)` → `true` |
| `not` | (Bool) → Bool | not a | all typed inputs | — | `(not false)` → `true` |
| `select_int` | (Bool, Int, Int) → Int | if c then a else b; both alternatives evaluated | all typed inputs | — | `(select_int true 4 9)` → `4` |
| `select_bool` | (Bool, Bool, Bool) → Bool | if c then a else b; both alternatives evaluated | all typed inputs | — | `(select_bool false true false)` → `false` |
| `affine_sum` | (Int, Int, Int, Int) → Int | k=ceil(n/d); a*d*k*(k-1)/2+b*k; sum over x=0,d,...&lt;n | n >= 0, d > 0, result magnitude &lt;= 256 bits | E_DOMAIN, E_VALUE | `(affine_sum 10 3 7 -2)` → `118` |
| `require_int` | (Bool, Int) → Int | return v if c else error; both arguments evaluated | c is true | E_DOMAIN | `(require_int true 7)` → `7` |
| `div` | (Int, Int) → Int | floor(a/b) | b != 0; result magnitude &lt;= 256 bits | E_DOMAIN, E_VALUE | `(div -7 3)` → `-3` |
| `mod` | (Int, Int) → Int | a - b*floor(a/b) | b != 0 | E_DOMAIN | `(mod -7 3)` → `2` |
| `len_int` | (ListInt) → Int | number of list elements | all typed inputs | — | `(len_int (list Int 4 5))` → `2` |
| `len_bool` | (ListBool) → Int | number of list elements | all typed inputs | — | `(len_bool (list Bool true false))` → `2` |
| `get_int` | (ListInt, Int) → Int | xs[i], zero based | 0 &lt;= i &lt; len(xs) | E_DOMAIN | `(get_int (list Int 4 5) 1)` → `5` |
| `get_bool` | (ListBool, Int) → Bool | xs[i], zero based | 0 &lt;= i &lt; len(xs) | E_DOMAIN | `(get_bool (list Bool true false) 0)` → `true` |
| `push_int` | (ListInt, Int) → ListInt | new list xs followed by x; original unchanged | len(xs) &lt; 256 | E_DOMAIN | `(push_int (list Int 4) 5)` → `[4,5]` |
| `push_bool` | (ListBool, Bool) → ListBool | new list xs followed by x; original unchanged | len(xs) &lt; 256 | E_DOMAIN | `(push_bool (list Bool true) false)` → `[true,false]` |

## Structural forms

### const
- Typing: literal -> T
- Syntax: `literal scalar`
- Semantics: Literal is Bool or bounded Int; no conversion.
- Example: `4`

### var
- Typing: Γ(x)=T
- Syntax: `name`
- Semantics: Lexically bound reference; reserved literal names use (var NAME).
- Example: `x`

### hole
- Typing: T
- Syntax: `(hole T)`
- Semantics: Produces static scope/type diagnostic; prevents execution and compilation.
- Example: `(hole Int)`

### let
- Typing: a:T, body:U under Γ+x:T -> U
- Syntax: `(let NAME A BODY)`
- Semantics: Evaluate A once, extend immutable lexical scope; no shadowing.
- Example: `(let x 2 (mul x x))`

### if
- Typing: Bool,T,T -> T
- Syntax: `(if C A B)`
- Semantics: Only chosen branch runs; both branches statically checked.
- Example: `(if true 1 2)`

### assert
- Typing: Bool,T -> T
- Syntax: `(assert C V)`
- Semantics: Evaluate C; false raises E_ASSERT; otherwise evaluate V.
- Example: `(assert true 42)`

### op
- Typing: primitive signature
- Syntax: `(PRIMITIVE ARG...)`
- Semantics: Eager, exact typed argument matching; domain checked.
- Example: `(add 1 2)`

### call
- Typing: f:(T1,...,Tn)->R
- Syntax: `(call F ARG...)`
- Semantics: Evaluate arguments left to right; execute contracts and body, bounded recursion.
- Example: `(call square 7)`

### list
- Typing: T... -> ListT, T scalar
- Syntax: `(list T ITEM...)`
- Semantics: Immutable homogeneous list, 0..256 elements.
- Example: `(list Int 1 2)`

### map
- Typing: f:T->U, ListT -> ListU
- Syntax: `(map F XS)`
- Semantics: Calls f once per element in order; U scalar.
- Example: `(map square xs)`

### filter
- Typing: f:T->Bool, ListT -> ListT
- Syntax: `(filter F XS)`
- Semantics: Retain elements whose predicate is true in original order.
- Example: `(filter positive xs)`

### fold
- Typing: f:(A,T)->A, A,ListT -> A
- Syntax: `(fold F INIT XS)`
- Semantics: Sequential left fold; initial value for empty list.
- Example: `(fold sum2 0 xs)`

### while
- Typing: init:T, condition:Bool and next:T in Γ+x:T -> T
- Syntax: `(while NAME INIT C NEXT)`
- Semantics: Evaluate init once; test condition before each iteration; replace state; fuel bounded.
- Example: `(while i 0 (lt i 5) (add i 1))`

## Declarations, bounds, and planned families
See the JSON inventory and [formal grammar](grammar.md). Runtime pre/postconditions are not mathematical proof. Pareto levels are labels for investigation, not measured 80% coverage.

## Data extensions v0.7

- **PairInt**: immutable product of two Int fields, first and second; JSON object with exactly first and second.
- **OptionInt**: tagged absence or one Int value; {"tag":"none"} or {"tag":"some","value":integer}.
- **OptionBool**: tagged absence or one Bool value; {"tag":"none"} or {"tag":"some","value":boolean}.

| Operation | Signature | Semantics | Example → result |
|---|---|---|---|
| `pair_int` | (Int, Int) → PairInt | Construct immutable pair with named first and second fields | `(pair_int 3 7)` → `{"first":3,"second":7}` |
| `first_int` | (PairInt) → Int | Read first field | `(first_int (pair_int 3 7))` → `3` |
| `second_int` | (PairInt) → Int | Read second field | `(second_int (pair_int 3 7))` → `7` |
| `none_int` | () → OptionInt | Construct absent integer | `(none_int)` → `{"tag":"none"}` |
| `some_int` | (Int) → OptionInt | Construct present integer | `(some_int 0)` → `{"tag":"some","value":0}` |
| `has_int` | (OptionInt) → Bool | Check whether integer is present | `(has_int (some_int 0))` → `true` |
| `unwrap_int` | (OptionInt) → Int | Return contained integer; fail on absence | `(unwrap_int (some_int 8))` → `8` |
| `default_int` | (OptionInt, Int) → Int | Present integer or supplied fallback; both arguments eager | `(default_int (none_int) 9)` → `9` |
| `none_bool` | () → OptionBool | Construct absent Boolean | `(none_bool)` → `{"tag":"none"}` |
| `some_bool` | (Bool) → OptionBool | Construct present Boolean, including false | `(some_bool false)` → `{"tag":"some","value":false}` |
| `has_bool` | (OptionBool) → Bool | Check whether Boolean is present | `(has_bool (some_bool false))` → `true` |
| `unwrap_bool` | (OptionBool) → Bool | Return contained Boolean; fail on absence | `(unwrap_bool (some_bool false))` → `false` |
| `default_bool` | (OptionBool, Bool) → Bool | Present Boolean or supplied fallback; both arguments eager | `(default_bool (none_bool) true)` → `true` |
| `sum_int` | (ListInt) → Int | Exact mathematical sum; check final result magnitude, not intermediate prefixes | `(sum_int (list Int 4 -2 7))` → `9` |
| `sort_int` | (ListInt) → ListInt | Ascending sort preserving multiplicities | `(sort_int (list Int 3 1 3 -2))` → `[-2,1,3,3]` |
| `unique_int` | (ListInt) → ListInt | Remove duplicates preserving first occurrence order | `(unique_int (list Int 3 1 3 -2))` → `[3,1,-2]` |
| `reverse_int` | (ListInt) → ListInt | Reverse order without changing input | `(reverse_int (list Int 3 1 -2))` → `[-2,1,3]` |
| `count_int` | (ListInt, Int) → Int | Count exact integer occurrences | `(count_int (list Int 3 1 3) 3)` → `2` |
| `index_int` | (ListInt, Int) → OptionInt | First zero-based index or absence | `(index_int (list Int 3 1 3) 1)` → `{"tag":"some","value":1}` |
| `min_int` | (ListInt) → OptionInt | Minimum or absence for empty list | `(min_int (list Int))` → `{"tag":"none"}` |
| `max_int` | (ListInt) → OptionInt | Maximum or absence for empty list | `(max_int (list Int -5 -2))` → `{"tag":"some","value":-2}` |
| `all_bool` | (ListBool) → Bool | All elements true; true for empty list | `(all_bool (list Bool))` → `true` |
| `any_bool` | (ListBool) → Bool | At least one element true; false for empty list | `(any_bool (list Bool false true))` → `true` |

See [data semantics](data.md) for precise resource charging and restrictions.

## Standard library 0.14
See [standard library](stdlib.md) for all 40 additional executable primitives, signatures, domains, examples and resource charges. The semantic JSON dictionary includes each entry and family classification.
