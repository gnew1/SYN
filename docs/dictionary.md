# SYN semantic dictionary v0.6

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
