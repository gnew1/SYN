# SYN compiler 0.6
A deterministic ahead-of-time source compiler for both implemented graph and module formats. Accepts JSON and text frontends. Generates standalone Python 3.10+ using only standard library, no SYN imports, no AST interpreter, no model. Static checks use existing SYN validators. Each module expression becomes fixed Python code with explicit calls, conditional branches and loops; graph nodes become topologically ordered assignments. Runtime checks preserve numeric bounds, list bounds, domain failures, contracts and module fuel/depth. User names are mangled or quoted, never interpolated as executable host identifiers. The embedded runtime implements fixed primitives, not arbitrary foreign code.

~~~sh
python compiler.py examples/factorial.synmt > factorial.py
python factorial.py --inputs '{"n":6}'
python -m py_compile factorial.py
python __pycache__/factorial.cpython-312.pyc --inputs '{"n":6}'
~~~
The bytecode filename depends on Python version. In PowerShell use UTF-8 output (PowerShell 7 or Set-Content -Encoding utf8). A compiled file can be copied to a machine with compatible Python and run in isolation. Generated output is deterministic for canonical input and compiler/runtime version. Compilation emits source to stdout, errors to stderr; it does not execute source. Redirect to a new file to avoid overwriting source.

API: compiler.compile_program(program) -> Python source; generated run(inputs=None,fuel=None) returns a JSON-compatible result dictionary. Module result includes value, fuel_used, calls; graph result contains value. Errors have code/node/detail; exact wording need not match interpreter for input failures. No claims of native machine code, certified sandbox, formally proven compiler, guaranteed speedup, or universal language coverage. Benchmark compares warm compiled execution with interpreter including validation; report compilation separately for deployment decisions.
