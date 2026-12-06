# SYN-MT: compact module notation 0.2
The text notation is a deterministic frontend to module 0.2, not a second neural translation. It preserves the typed module JSON structure (ignoring source formatting and key order). Expressions use prefix notation; primitive operators use their exact dictionary names. Ordinary identifiers denote variables; true and false denote Booleans; integer literals have optional minus and no leading zeros. Explicit (var true) disambiguates a variable named true. Functions use (call NAME ...), not implicit application.

~~~ebnf
module = "(" "module" name function {function} ")" ;
function = "(" "fn" name "(" {parameter} ")" type {contract} body ")" ;
parameter = "(" name type ")" ;
contract = "(" ("requires" | "ensures") {expression} ")" ;
body = "(" "body" expression ")" ;
expression = integer | boolean | name
           | "(" primitive {expression} ")"
           | "(" ("var" | "hole") atom ")"
           | "(" "if" expression expression expression ")"
           | "(" "assert" expression expression ")"
           | "(" "let" name expression expression ")"
           | "(" "while" name expression expression expression ")"
           | "(" ("call" | "list" | "map" | "filter" | "fold") atom {expression} ")" ;
~~~
Parser accepts body and contract clauses in any order, each at most once, then applies the full typed module checker. Function/primitive arities and legal types are defined in docs/modules.md. ASCII whitespace only; atoms require separators; parentheses separate tokens. No strings, comments, macros, host code, or unrestricted eval. Limits: 1 MB source, 65536 tokens, nesting 64 plus module limits.

~~~sh
python cli.py run examples/positive-squares.synmt --inputs '{"xs":[-3,2,4,0]}'
python cli.py run examples/factorial.synmt --inputs '{"n":6}'
python cli.py json examples/factorial.synmt
python cli.py text examples/factorial.synm
python cli.py hash examples/factorial.synmt
~~~
The unified CLI also accepts graph JSON 0.1 and compact graph SYN-T. JSON and text output are projections of the same versioned representation. Module semantics and graph semantics are distinct; they are not yet fully interchangeable. Module fuel is optional; graph execution retains its existing bound. This syntax is smaller in the supplied examples, but model token counts and model accuracy remain unmeasured.

The v0.7 additive vocabulary uses the same prefix grammar. PairInt, OptionInt and OptionBool may appear as function parameter/return types. See [data.md](data.md).
