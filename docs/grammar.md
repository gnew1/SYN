# SYN v0.7 — lexical, syntactic and semantic grammar
This consolidates the implemented formats. Graph 0.1 and module 0.2 are different semantic representations; both are compiled. No implicit translation between arbitrary graphs and modules is claimed.

## Lexical grammar (compact module)
~~~ebnf
letter = "A".."Z" | "a".."z" | "_" ;
digit = "0".."9" ;
identifier = letter, { letter | digit } ;
integer = ["-"], ("0" | ("1".."9"), {digit}) ;
boolean = "true" | "false" ;
type = "Int" | "Bool" | "ListInt" | "ListBool"
     | "PairInt" | "OptionInt" | "OptionBool" ;
scalar_type = "Int" | "Bool" ;
space = " " | "\t" | "\r" | "\n" ;
~~~
Identifiers max 64 ASCII characters; integer max 78 digits and magnitude <= 2^256-1; adjacent atoms require whitespace, parentheses delimit atoms. No strings or comments. Module text can begin with whitespace. A variable named true/false uses explicit (var NAME).

## Module grammar
~~~ebnf
module = "(", "module", identifier, function, {function}, ")" ;
function = "(", "fn", identifier, "(", {parameter}, ")", type,
           clause, {clause}, ")" ;
parameter = "(", identifier, type, ")" ;
clause = "(", "body", expr, ")" |
         "(", ("requires" | "ensures"), {expr}, ")" ;
expr = integer | boolean | identifier
     | "(", "var", identifier, ")"
     | "(", "hole", type, ")"
     | "(", "let", identifier, expr, expr, ")"
     | "(", "if", expr, expr, expr, ")"
     | "(", "assert", expr, expr, ")"
     | "(", primitive, {expr}, ")"
     | "(", "call", identifier, {expr}, ")"
     | "(", "list", scalar_type, {expr}, ")"
     | "(", ("map" | "filter"), identifier, expr, ")"
     | "(", "fold", identifier, expr, expr, ")"
     | "(", "while", identifier, expr, expr, expr, ")" ;
primitive = "add" | "sub" | "mul" | "lt" | "eq" | "and" | "or" | "not"
          | "select_int" | "select_bool" | "affine_sum" | "require_int"
          | "div" | "mod" | "len_int" | "len_bool" | "get_int" | "get_bool"
          | "push_int" | "push_bool"
          | "pair_int" | "first_int" | "second_int" | "none_int"
          | "some_int" | "has_int" | "unwrap_int" | "default_int"
          | "none_bool" | "some_bool" | "has_bool" | "unwrap_bool"
          | "default_bool" | "sum_int" | "sort_int" | "unique_int"
          | "reverse_int" | "count_int" | "index_int" | "min_int"
          | "max_int" | "all_bool" | "any_bool" ;
~~~
Exactly one body and at most one clause of each contract kind; order arbitrary. Entry exists; function names unique; parameter names unique; no local shadowing; result reserved for postconditions. Primitive/call arity and type constraints enforced after parse. Functions may refer to other functions including themselves. Lists homogeneous; no nested list types. All branches and functions checked even when not executed. See dictionary for type rules.

## Graph text grammar
~~~ebnf
graph = "SYN 0.1", newline, {definition, newline}, "return", space, identifier, [newline] ;
definition = identifier, space, "=", space, operation, {space, atom} ;
atom = identifier | integer | boolean ;
operation = graph_primitive | "const" | "input" | "hole" ;
~~~
One definition per line; blank lines after header allowed. Header exact. Graph primitive subset: first twelve entries of module primitive inventory (through require_int). Types Int/Bool only. Nodes unique, references earlier nodes only. Exactly one root. Eager evaluation of reachable nodes in insertion order, all nodes type checked. A hole anywhere prevents execution. See docs/spec.md and docs/compact.md.

## JSON abstract syntax
Graph: {"syn":"0.1","nodes": ordered name-to-operation-array object,"root":name}.
Module: {"syn":"0.2","functions": name-to-function object,"entry":name}.
Function: {"params":[[name,type],...],"returns":type,"body":expression,"requires":[expression,...],"ensures":[expression,...]} with optional contract fields.
Expressions: ["const", scalar], ["var",name], ["hole",type], ["op",primitive,...] or arrays headed by other expression forms with operands in the same order as text. JSON unique keys, no unknown top-level/function fields. Graph order significant; module function object order does not affect identity. See module-text.md for precise projection.

## Static and dynamic semantics
Judgment Γ ⊢ e:T: constants have literal types; names lookup Γ; call/primitive inputs exactly match signatures; let extends Γ; if requires Bool and equal branch types; assert requires Bool; while initial and next state share type; map/filter/fold apply typed named functions. Requires uses parameter scope; ensures adds result. No implicit numeric or Boolean conversions.
Eager argument evaluation left to right. Lazy if/assert. Runtime bounds: integer magnitude 256 bits, lists 256 elements, fuel 1..100000 for modules (default 10000), runtime depth 100. Fuel counts visits/calls/iterations/list work as in module.py. Graph evaluation bounded by node count. Domain, type, contract and budget errors are structured; unresolved holes rejected at compilation. No external effects. Static limits: 1 MB input, 4096 graph nodes, 128 functions, 16 parameters, 8192 expression nodes, depth 48, 32 clauses per contract list. Compact module lexer: 65536 tokens, nesting 64.

## Compilation contract
The compiler validates the entire program, rejects holes, emits named host functions and fixed control flow plus a small embedded checked primitive runtime. It does not embed an AST evaluator or call another model. The same semantics and module fuel/call counters are compared in differential tests. Generated Python source and CPython bytecode are targets; not native CPU machine code, not verified compilation. The standalone runtime has no language-level file/network operations; CLI reads inputs, prints results.

## Additive data types (v0.7)
PairInt, OptionInt and OptionBool are first-class function/let/while/fold accumulator values. Constructors and selectors are primitive calls; no generic product/sum declarations or matching yet. Lists remain scalar-only. See data.md for JSON encodings and extra fuel. Old module 0.2 sources preserve semantics; old tools cannot read the new types/primitives.

## Schema module 0.3
A module may additionally contain (record NAME ((FIELD TYPE)...)) and (variant NAME ((TAG TYPE)...)) declarations. At least one declaration selects JSON format 0.3. Generated primitive names and nominal type rules are specified in [schemas.md](schemas.md); the prior 0.2 grammar remains valid. Schema names are valid type atoms in signatures and holes; generated operators use the same prefix operation form.

## Standard library 0.14
The primitive production additionally accepts the 40 names listed in [stdlib.md](stdlib.md) and semantic_dictionary.json. Existing operation syntax and types are unchanged; each signature is enforced by the module checker. Graph 0.1 is unchanged.

## Text and bytes 0.15
Module type atoms additionally include Text, Bytes, ListText. A JSON quoted string is a Text literal (strict UTF-8, no lone surrogates). The list scalar type also admits Text. Bytes use hex_decode/utf8_encode, not an untyped string coercion. Signatures: [text-bytes.md](text-bytes.md). Graph unchanged.

## Nominal collections 0.18
Schema declarations additionally admit (sequence NAME ((item TYPE))) and (dictionary NAME ((key TYPE) (value TYPE))) where key is Text or Int. Generated operators empty__, size__, at__, append__, replace__, has__, lookup__, put__, remove__ follow the primitive syntax. See [collections](collections.md).
