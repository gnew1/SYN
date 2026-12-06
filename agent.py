"""Model-independent SYN agent protocol: focused context, guarded edits, incremental evaluation."""
import argparse
import copy
import json
import sys
import syn

def dependencies(p):
    return {n:r[1:] if r[0] in syn.OPS else [] for n,r in p['nodes'].items()}
def reverse_edges(p):
    rev={n:[] for n in p['nodes']}
    for n,ds in dependencies(p).items():
        for d in ds: rev[d].append(n)
    return rev
def downstream(rev,targets):
    seen=set(); work=list(targets)
    while work:
        n=work.pop()
        if n not in seen:
            seen.add(n); work.extend(rev[n])
    return seen
def concepts(output=None):
    return [{'op':op,'inputs':list(sig),'output':ret}
            for op,(sig,ret,_) in syn.OPS.items() if output is None or ret==output]
class Session:
    def __init__(self,p):
        self._p=copy.deepcopy(p)
        self._report=syn.validate(self._p)
        self._hash=syn.identity(self._p)
        self._reverse=reverse_edges(self._p)
        self._values={}
        self._inputs={}
    def snapshot(self):
        return copy.deepcopy(self._p)
    @property
    def fingerprint(self):
        return self._hash
    def inspect(self,node,limit=12):
        if node not in self._p['nodes']: syn.fail('E_REF',node,'unknown node')
        if type(limit) is not int or not 1<=limit<=64: syn.fail('E_BUDGET',node,'limit must be 1..64')
        ns=self._p['nodes']; ts=self._report['types']
        parents=dependencies(self._p)[node]
        users=self._reverse[node]
        names=list(dict.fromkeys([node]+parents+users))[:limit]
        return {'base':self._hash,'target':node,'root_type':self._report['root_type'],
                'nodes':{n:{'definition':copy.deepcopy(ns[n]),'type':ts[n]} for n in names},
                'omitted':len(set([node]+parents+users))-len(names),
                'compatible_ops':concepts(ts[node]),
                'unresolved_count':len(self._report['holes'])}
    def apply(self,base,edits):
        if base!=self._hash: syn.fail('E_STALE',None,'refresh current fingerprint',current=self._hash)
        if not isinstance(edits,dict) or not edits or len(edits)>64: syn.fail('E_BUDGET',None,'1..64 replacements required')
        q=self.snapshot()
        for n,r in edits.items():
            if n not in q['nodes']: syn.fail('E_REF',n,'unknown edit target')
            q['nodes'][n]=copy.deepcopy(r)
        report=syn.validate(q)
        for n in edits:
            if self._report['types'][n]!=report['types'][n]:
                syn.fail('E_TYPE',n,'edit must preserve target type',expected=self._report['types'][n])
        rev=reverse_edges(q)
        dirty=downstream(self._reverse,edits)|downstream(rev,edits)
        # All checks before commit; invalid or stale edits leave the session unchanged.
        new_hash=syn.identity(q)
        self._p=q; self._report=report; self._reverse=rev; self._hash=new_hash
        self._values={k:v for k,v in self._values.items() if k not in dirty}
        return {'base':base,'head':new_hash,'invalidated':len(dirty),'changed':sorted(edits),'holes':report['holes']}
    def run(self,inputs=None,budget=4096):
        if type(budget) is not int or not 0<=budget<=syn.MAX_NODES: syn.fail('E_BUDGET',None,'budget must be 0..4096 evaluations')
        inputs={} if inputs is None else inputs
        syn.check_inputs(self._p,self._report,inputs)
        changes={k for k in set(inputs)|set(self._inputs) if k not in inputs or k not in self._inputs or type(inputs[k]) is not type(self._inputs[k]) or inputs[k]!=self._inputs[k]}
        dirty=downstream(self._reverse,changes)
        values={k:v for k,v in self._values.items() if k not in dirty}
        live=self._report['live']
        needed=sum(n not in values for n in live)
        if needed>budget: syn.fail('E_BUDGET',None,'evaluation budget exhausted',required=needed,budget=budget)
        for n in live:
            if n not in values:
                values[n]=syn.evaluate_node(n,self._p['nodes'][n],values,inputs,self._report['types'])
        self._values=values; self._inputs=dict(inputs)
        return {'value':values[self._p['root']],'evaluated':needed,'reused':len(live)-needed,'head':self._hash}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['concepts','inspect','batch']); p.add_argument('file',nargs='?')
    p.add_argument('--node'); p.add_argument('--limit',type=int,default=12); p.add_argument('--output',choices=sorted(syn.TYPES))
    args=p.parse_args()
    try:
        if args.command=='concepts':
            print(json.dumps(concepts(args.output),separators=(',',':'))); return 0
        s=Session(syn.load(args.file))
        if args.command=='inspect':
            print(json.dumps(s.inspect(args.node,args.limit),separators=(',',':'))); return 0
        # Bounded batch of commands, no shell execution, no filesystem writes.
        raw=sys.stdin.buffer.read(syn.MAX_BYTES+1)
        if len(raw)>syn.MAX_BYTES: syn.fail('E_SIZE',None,'batch too large')
        steps=json.loads(raw,object_pairs_hook=syn.unique)
        if not isinstance(steps,list) or len(steps)>128: syn.fail('E_BUDGET',None,'maximum 128 steps')
        for step in steps:
            try:
                op=step['op']
                if op=='inspect': result=s.inspect(step['node'],step.get('limit',12))
                elif op=='patch': result=s.apply(step['base'],step['edits'])
                elif op=='run': result=s.run(step.get('inputs'),step.get('budget',4096))
                elif op=='snapshot': result=s.snapshot()
                else: syn.fail('E_OP',None,'unknown agent operation')
                print(json.dumps({'ok':True,'result':result},separators=(',',':')))
            except syn.SynError as e:
                print(json.dumps({'ok':False,'error':e.diagnostic},separators=(',',':')))
        return 0
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
