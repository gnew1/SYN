# SYN hybrid application format (0.19)

syn-app/1 is a single JSON semantic application manifest containing actual SYN modules, typed inputs, declared host capability signatures, ordered steps, and one output step. Pure functions from multiple modules are linked with deterministic name mangling and shared schemas. Host capabilities are external declarations, not embedded Python/Rust/JS. The compiler emits standalone Python with one shared runtime and statically linked SYN functions. It does not import or execute arbitrary foreign source.

~~~sh
python pmv.py check-app examples/hybrid-application.synapp
python pmv.py compile-app examples/hybrid-application.synapp --out app.py
~~~

A trusted host imports the compiled application and invokes run_app(inputs, adapters={name: callable}, allowed=[name], fuel=...). All declared capabilities must have explicit callable bindings and exact grants, validated before any step; otherwise no adapter is called. Arguments and results are checked and converted at boundaries. Effects are labelled read/write/compute; labels document intended semantics but cannot constrain a malicious host callable. The host must enforce isolation, actual authority, cryptographic verification, data scope, timeouts and transaction semantics. No dynamic imports, shell dispatch, secrets or network are supplied by the compiler. If a capability succeeds and a later step fails, the external effect is NOT rolled back. Fuel charges are abstract; host resource consumption is not metered. The example uses a mock signature interface only, not a real cryptographic implementation.

The application workflow is a bounded, ordered, eager DAG with references to earlier outputs or inputs; pure modules have their existing bounded control flow. Every step runs even if unused by the output, including declared effects. No asynchronous scheduling or general branching across effectful steps yet. JSON manifest max 1 MB, 32 modules and combined existing schema/function/expression limits; max 128 steps and 16 distinct capabilities.

90/10 migration target: measure on frozen original first-party code, not generated SYN length or number of steps. audit-git --require-90 currently provides a conservative preliminary source-byte ratio for whole files imported and syntax-checked, with provisional asset/build classes excluded and unknown-sized entries blocking the gate. It cannot certify equivalent behavior, final denominator classification, retained native adapters or a product. The ratio of SYN/host steps is not a coverage metric. No claim of 90% on any real application without source-linked acceptance evidence.
