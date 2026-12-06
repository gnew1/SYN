"""Warm compiled execution vs validated interpreter, same program and fuel."""
import sys,time,json,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cli,module,compiler
p=cli.read('examples/positive-squares.synmt')
source=compiler.compile_program(p);ns={'__name__':'bench'};exec(compile(source,'<bench>','exec'),ns)
inputs={'xs':list(range(-64,64))}
a=[];b=[]
for i in range(100):
    t=time.perf_counter_ns();expected=module.execute(p,inputs);a.append(time.perf_counter_ns()-t)
    t=time.perf_counter_ns();actual=ns['run'](inputs);b.append(time.perf_counter_ns()-t)
    assert expected==actual
print(json.dumps({'cases':100,'interpreter_median_ns':statistics.median(a),'compiled_median_ns':statistics.median(b),'standalone_source_bytes':len(source.encode()),'scope':'warm compiled execution excludes compilation; interpreter includes validation; no model, native machine code or energy measurement'},indent=2))
