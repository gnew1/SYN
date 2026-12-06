"""Compare full graph execution vs cache reuse on a constructed DAG. Not an LLM/energy benchmark."""
import sys, json, time, statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import syn
from agent import Session

def main():
    nodes={'one':['const',1],'start':['const',0]}
    prev='start'
    for i in range(1000):
        n='n'+str(i); nodes[n]=['add',prev,'one']; prev=n
    nodes['offset']=['input','Int']; nodes['out']=['add',prev,'offset']
    p={'syn':'0.1','nodes':nodes,'root':'out'}
    s=Session(p); cold=s.run({'offset':0})
    full=[]; cached=[]; evaluations=[]
    for i in range(1,101):
        t=time.perf_counter_ns(); expected=syn.execute(p,{'offset':i}); full.append(time.perf_counter_ns()-t)
        t=time.perf_counter_ns(); result=s.run({'offset':i}); cached.append(time.perf_counter_ns()-t)
        assert expected==result['value']==1000+i
        evaluations.append(result['evaluated'])
    view=s.inspect('offset')
    print(json.dumps({'cases':100,'full_nodes_per_run':len(nodes),'cold_evaluations':cold['evaluated'],
      'warm_evaluations_per_run':statistics.mean(evaluations),
      'full_graph_bytes':len(syn.canonical(p)),
      'focused_context_bytes':len(json.dumps(view,separators=(',',':')).encode()),
      'full_median_ns':statistics.median(full),'warm_median_ns':statistics.median(cached),
      'limits':'same algorithm, synthetic graph; no LLM, token or energy measurement'},indent=2))
if __name__=='__main__': main()
