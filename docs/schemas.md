# SYN schema modules 0.3 (tooling 0.11)
Nominal immutable records and tagged variants with one typed payload per tag. Module 0.2 and graph 0.1 remain supported unchanged. Text uses existing prefix grammar plus schema declarations. JSON adds a schemas object and syn="0.3". A declaration is (record NAME ((FIELD TYPE)...)) or (variant NAME ((TAG TYPE)...)); types may be existing built-in types or other declared schemas. Forward references allowed; cycles rejected. Names are ASCII identifiers starting with a letter, <=24 characters and no double underscore. Max 16 schemas, 8 members each, expanded structural weight 64, schema depth 8. Lists remain scalar-only. No parametric generics, recursive types or arbitrary foreign objects.

Constructors and accessors are generated from each declaration:
- make__NAME: ordered fields -> NAME
- get__NAME__FIELD: NAME -> field type
- make__NAME__TAG: payload -> NAME
- is__NAME__TAG: NAME -> Bool
- as__NAME__TAG: NAME -> payload; E_DOMAIN on wrong tag
Use lazy if for explicit tag branching. The checker enforces nominal types even for identical record shapes. JSON record has exactly the declared keys; JSON variant has exactly tag/value. Nested schema inputs and outputs are recursively checked. Contracts, function calls, local bindings, loops and fold accumulators accept these types. Constructors/accessors are pure; ordinary expression and argument fuel charges apply, input/output conversion is not separately metered. No arbitrary host execution.

~~~lisp
(module main
  (record Point ((x Int) (y Int)))
  (variant Outcome ((ok Point) (error Int)))
  (fn main ((x Int) (y Int)) Outcome
    (body (if (lt x 0)
      (make__Outcome__error 1)
      (make__Outcome__ok (make__Point x y))))))
~~~
~~~sh
python pmv.py run examples/records.synmt --inputs '{"x":3,"y":4}'
python pmv.py compile examples/records.synmt --out program.py
python program.py --inputs '{"x":3,"y":4}'
~~~
check/inspect expose schema operation signatures. Generated standalone Python embeds schema helpers and the validated schema definitions; no import of SYN required. The semantic dictionary describes the operation families, not each user-generated name. Existing graph synthesis and exact optimizer do not optimize schema modules. Old generalization receipts bind the prior engine fingerprint and need re-registration after the engine changes. No formal compiler proof or measured LLM savings.
