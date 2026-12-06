"""Measured abstraction: checked fold vs sum_int on safe bounded small integers."""
import sys,json,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import module,module_text,compiler
old=module_text.parse('(module main (fn step ((a Int) (b Int)) Int (body (add a b))) (fn main ((xs ListInt)) Int (body (fold step 0 xs))))')
new=module_text.parse('(module main (fn main ((xs ListInt)) Int (body (sum_int xs))))')
def fn(p):
    ns={'__name__':'bench'};exec(compile(compiler.compile_program(p),'<bench>','exec'),ns);return ns['run']
a,b=fn(old),fn(new);ta=[];tb=[]
for i in range(100):
    inputs={'xs':list(range(-128,128))}
    t=time.perf_counter_ns();x=a(inputs);ta.append(time.perf_counter_ns()-t)
    t=time.perf_counter_ns();y=b(inputs);tb.append(time.perf_counter_ns()-t)
    assert x['value']==y['value']==sum(inputs['xs'])
print(json.dumps({'cases':100,'fold_fuel':x['fuel_used'],'sum_fuel':y['fuel_used'],'fold_calls':x['calls'],'sum_calls':y['calls'],'fold_text_bytes':len(module_text.render(old).encode()),'sum_text_bytes':len(module_text.render(new).encode()),'fold_median_ns':statistics.median(ta),'sum_median_ns':statistics.median(tb),'scope':'warm compiled safe-domain example; sum checks final bound while fold checks prefixes; not universal equivalence, token or energy measurement'},indent=2))
