# Compact SYN text (SYN-T 0.1)
A deterministic lossless representation of the current ordered JSON graph. One definition per line; whitespace separates terms. No comments, infix operators or arbitrary code. All names, types and operation signatures follow graph 0.1.
```text
SYN 0.1
n = input Int
d = const 3
a = const 7
b = const -2
out = affine_sum n d a b
return out
```
```ebnf
document = "SYN 0.1", newline, { definition, newline }, "return", space, identifier, [newline];
definition = identifier, space, "=", space, operation, {space, argument};
argument = identifier | integer | "true" | "false";
```
Blank lines permitted after header and after return; no nonblank content after return. Type and literal constraints depend on operation. The renderer preserves all graph names, order, values and root; whitespace of original text is not retained. Python compact.py parse/render/run. Bytes are not tokens; model-specific tokenization and accuracy must be tested separately.
