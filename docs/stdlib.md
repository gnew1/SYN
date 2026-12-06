# SYN standard library 0.14

40 new pure primitives in seven families. Available directly in module 0.2/0.3; graph 0.1 unchanged. No imports needed. All operations use checked Int (magnitude <= 2^256-1), strict Bool, scalar lists <=256. Scalar results are checked by the runtime; list constructors enforce length and prefix_sum checks each element. Optional results explicitly distinguish absence. No floats or silent rounding: names ending floor specify rounding toward negative infinity. No network, filesystem or cryptographic security claims. The work charges below are deterministic abstract fuel, not CPU instructions or joules. Fixed charges for bounded big-integer operations conservatively represent an abstract budget, not physical upper bounds.

## math

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `abs_int` | (Int) → Int | Absolute magnitude. | `(abs_int -7)` → `7` | 0 |
| `sign_int` | (Int) → Int | -1, 0 or 1 according to sign. | `(sign_int -7)` → `-1` | 0 |
| `min2_int` | (Int, Int) → Int | Smaller of two integers. | `(min2_int 7 3)` → `3` | 0 |
| `max2_int` | (Int, Int) → Int | Larger of two integers. | `(max2_int 7 3)` → `7` | 0 |
| `clamp_int` | (Int, Int, Int) → Int | Clamp x to inclusive [lo,hi]; lo &lt;= hi. | `(clamp_int 12 0 10)` → `10` | 0 |
| `gcd_int` | (Int, Int) → Int | Nonnegative greatest common divisor; gcd(0,0)=0. | `(gcd_int -18 24)` → `6` | 512 |
| `lcm_int` | (Int, Int) → Int | Nonnegative least common multiple; zero if either input zero. | `(lcm_int 6 8)` → `24` | 512 |
| `isqrt_int` | (Int) → Int | Floor square root; x >= 0. | `(isqrt_int 20)` → `4` | 256 |
| `pow_int` | (Int, Int) → Int | Exact integer power; exponent in 0..256; 0^0=1. | `(pow_int 2 10)` → `1024` | 512 |
| `factorial_int` | (Int) → Int | Exact factorial; n in 0..256, final Int bound applies. | `(factorial_int 6)` → `720` | 256 |
| `choose_int` | (Int, Int) → Int | Binomial coefficient; 0 &lt;= k &lt;= n &lt;= 256. | `(choose_int 10 3)` → `120` | 256 |
| `powmod_int` | (Int, Int, Int) → Int | Modular exponentiation; exponent >= 0, modulus > 0. | `(powmod_int 7 13 11)` → `2` | 1024 |

## logic

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `even_int` | (Int) → Bool | True for even integer. | `(even_int -4)` → `true` | 0 |
| `le_int` | (Int, Int) → Bool | Integer less than or equal. | `(le_int 3 3)` → `true` | 0 |
| `xor_bool` | (Bool, Bool) → Bool | Exclusive OR. | `(xor_bool true true)` → `false` | 0 |
| `implies_bool` | (Bool, Bool) → Bool | Material implication; eager arguments. | `(implies_bool true false)` → `false` | 0 |
| `eq_bool` | (Bool, Bool) → Bool | Boolean equality. | `(eq_bool false false)` → `true` | 0 |
| `count_true` | (ListBool) → Int | Number of true values. | `(count_true (list Bool true false true))` → `2` | n |
| `not_list_bool` | (ListBool) → ListBool | Elementwise Boolean negation. | `(not_list_bool (list Bool true false))` → `[false,true]` | n |
| `equal_list_bool` | (ListBool, ListBool) → Bool | Ordered Boolean sequence equality. | `(equal_list_bool (list Bool true) (list Bool true))` → `true` | both |

## collection

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `range_int` | (Int, Int) → ListInt | Half-open increasing range [start,stop); 0 &lt;= stop-start &lt;= 256. | `(range_int -2 2)` → `[-2,-1,0,1]` | range |
| `repeat_int` | (Int, Int) → ListInt | Repeat value n times; n in 0..256. | `(repeat_int 7 3)` → `[7,7,7]` | repeat |
| `concat_int` | (ListInt, ListInt) → ListInt | Concatenate; combined length &lt;= 256. | `(concat_int (list Int 1 2) (list Int 3))` → `[1,2,3]` | both |
| `slice_int` | (ListInt, Int, Int) → ListInt | Half-open slice; 0 &lt;= start &lt;= stop &lt;= length. | `(slice_int (list Int 1 2 3) 1 3)` → `[2,3]` | n |
| `contains_int` | (ListInt, Int) → Bool | Exact membership. | `(contains_int (list Int 2 4) 4)` → `true` | n |
| `equal_list_int` | (ListInt, ListInt) → Bool | Ordered sequence equality. | `(equal_list_int (list Int 1 2) (list Int 2 1))` → `false` | both |
| `concat_bool` | (ListBool, ListBool) → ListBool | Concatenate Boolean sequences; combined length &lt;= 256. | `(concat_bool (list Bool false) (list Bool true))` → `[false,true]` | both |

## sets

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `union_int` | (ListInt, ListInt) → ListInt | Distinct union in first occurrence order; result &lt;= 256. | `(union_int (list Int 3 1) (list Int 1 2))` → `[3,1,2]` | both |
| `intersect_int` | (ListInt, ListInt) → ListInt | Distinct intersection in first input order. | `(intersect_int (list Int 3 1 3) (list Int 3 2))` → `[3]` | both |
| `difference_int` | (ListInt, ListInt) → ListInt | Distinct first-input members absent from second, in first occurrence order. | `(difference_int (list Int 3 1 3) (list Int 1))` → `[3]` | both |
| `subset_int` | (ListInt, ListInt) → Bool | Set inclusion, ignoring multiplicity. | `(subset_int (list Int 1 1) (list Int 2 1))` → `true` | both |

## algorithm

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `sorted_int` | (ListInt) → Bool | Nondecreasing order; true for empty list. | `(sorted_int (list Int 1 1 2))` → `true` | n |
| `binary_index_int` | (ListInt, Int) → OptionInt | First index in sorted input or absence; rejects unsorted input; validates order in O(n). | `(binary_index_int (list Int 1 3 3 5) 3)` → `{"tag":"some","value":1}` | search |
| `prefix_sum_int` | (ListInt) → ListInt | Inclusive checked prefix sums; rejects overflow at any prefix. | `(prefix_sum_int (list Int 3 -1 4))` → `[3,2,6]` | n |

## linear

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `dot_int` | (ListInt, ListInt) → Int | Exact dot product; equal lengths; final Int bound, not intermediate checks. | `(dot_int (list Int 1 2) (list Int 3 4))` → `11` | both |
| `sum_squares_int` | (ListInt) → Int | Exact sum of squares; final Int bound. | `(sum_squares_int (list Int -2 3))` → `13` | n |

## stats

| Operation | Signature | Semantics | Example → result | Extra fuel |
|---|---|---|---|---|
| `mean_floor_int` | (ListInt) → OptionInt | Floor of exact arithmetic mean; absent for empty list. | `(mean_floor_int (list Int -2 1))` → `{"tag":"some","value":-1}` | n |
| `median_floor_int` | (ListInt) → OptionInt | Median, floor of midpoint for even length; absent for empty list. | `(median_floor_int (list Int 1 4))` → `{"tag":"some","value":2}` | sort |
| `variance_floor_int` | (ListInt) → Int | Floor of exact population variance; nonempty list; final Int bound. | `(variance_floor_int (list Int 1 3 5))` → `2` | n |
| `span_int` | (ListInt) → Int | Maximum minus minimum; nonempty list; final Int bound. | `(span_int (list Int -3 8 1))` → `11` | n |

## Fuel
n = first list length; both = sum of both lengths; sort = n*(max(1,bit_length(n))+1); search = n+max(1,bit_length(n)), including sortedness validation; range/repeat = requested length clamped to 0..256. All ordinary expression and argument charges also apply. Set operations use bounded host hash sets (expected linear time, no worst-case linear guarantee). Exact integer intermediate arithmetic may exceed 256 bits internally; final output or explicit checked prefixes determine validity. Domain failures use E_DOMAIN; scalar overflow uses E_VALUE. No automatic equivalence to a checked intermediate algorithm is implied.

## Usage

~~~sh
python pmv.py dict --library stats
python pmv.py dict --library collection --output ListInt
python pmv.py run examples/stdlib-stats.synmt --inputs '{"xs":[1,3,5]}'
~~~
The semantic dictionary is the machine-readable contract. Family names are discovery metadata, not language namespaces. Existing primitives remain available. Further text, bytes, arbitrary precision rationals, generic containers, matrices, dates, I/O and network libraries require new type/capability work.
