"""Warm exact-rule dispatch, includes input decoding, guard and execution."""
import sys,json,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import guarded,module,cli
p=cli.read('examples/gm-fold.synmt');plan=guarded.Plan(p)
inputs={'xs':list(range(-128,128))}
def warm_baseline():
    xs=module.value(inputs['xs'],'ListInt','xs')
    r=module.Runtime(p,10000);v=r.call(p['entry'],[xs],0)
    return {'value':module.external(v),'fuel_used':r.initial-r.left}
a=[];b=[];c=[]
for i in range(200):
    t=time.perf_counter_ns();x=warm_baseline();a.append(time.perf_counter_ns()-t)
    t=time.perf_counter_ns();y=plan.run(inputs);b.append(time.perf_counter_ns()-t)
    t=time.perf_counter_ns();z=sum(inputs['xs']);c.append(time.perf_counter_ns()-t)
    assert x['value']==y['value']==z and y['route']=='candidate'
print(json.dumps({'cases':200,'baseline_fuel':x['fuel_used'],'guard_fuel':y['guard_fuel'],'candidate_fuel':y['execution_fuel'],'total_dispatch_fuel':y['fuel_used'],'warm_baseline_median_ns':statistics.median(a),'warm_dispatch_median_ns':statistics.median(b),'direct_python_sum_median_ns':statistics.median(c),'scope':'warm validated programs; both paths decode inputs; excludes discovery and registry; direct Python is unbounded and does not validate inputs; no joules or model tokens'},indent=2))
