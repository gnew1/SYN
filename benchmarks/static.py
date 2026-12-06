"""Compare full type checking and incremental checks, including patch/hash overhead."""
import sys,json,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import syn,compact
from agent import Session
nodes={'a':['const',1],'b':['const',2]}
prev='a'
for i in range(2000):
    n='n'+str(i);nodes[n]=['add',prev,'b'];prev=n
p={'syn':'0.1','nodes':nodes,'root':prev}
s=Session(p); full=[]; inc=[]
for i in range(100):
    t=time.perf_counter_ns()
    q=s.snapshot();q['nodes']['a']=['const',i]
    h=syn.identity(q)
    full.append(time.perf_counter_ns()-t)
    t=time.perf_counter_ns()
    receipt=s.apply(s.fingerprint,{'a':['const',i]})
    inc.append(time.perf_counter_ns()-t)
    assert receipt['checked']==1 and h==s.fingerprint
    assert s.run()['value']==syn.execute(q)
print(json.dumps({'cases':100,'full_checks':len(nodes),'incremental_checks':1,'full_patch_median_ns':statistics.median(full),'incremental_patch_median_ns':statistics.median(inc),'json_bytes':len(syn.canonical(p)),'compact_bytes':len(compact.render(p).encode()),'scope':'synthetic graph; full baseline snapshot and hash vs guarded session patch including invalidation; no token or energy measurement'},indent=2))
