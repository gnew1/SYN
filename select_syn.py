"""SYN-SELECT: bounded, deterministic one-hole synthesis over graph 0.1."""
import argparse
import itertools
import json
import sys
import syn

MAX_CANDIDATES=256
MAX_CASES=64
MAX_WORK=200_000

def search(p,target,cases,constants=None,limit=128,work=MAX_WORK):
    report=syn.validate(p)
    if report['holes']!=[target]: syn.fail('E_HOLE',target,'exactly one unresolved hole required')
    if type(limit) is not int or not 1<=limit<=MAX_CANDIDATES or type(work) is not int or not 1<=work<=MAX_WORK:
        syn.fail('E_BUDGET',target,'invalid synthesis budget')
    if not isinstance(cases,list) or not 1<=len(cases)<=MAX_CASES:
        syn.fail('E_TEST',target,'1..64 test cases required')
    for c in cases:
        if not isinstance(c,dict) or set(c)!={'inputs','expected'} or not isinstance(c['inputs'],dict):
            syn.fail('E_TEST',target,'expected inputs and expected value')
        if syn.value_type(c['expected'],target)!=report['root_type']:
            syn.fail('E_TEST',target,'expected value has wrong type')
        for v in c['inputs'].values(): syn.value_type(v,target)
    # Restrict synthesis to live hole: a disconnected hole has no observable test.
    if target not in report['live']: syn.fail('E_HOLE',target,'hole is not reachable from root')
    t=report['types'][target]; earlier=[]
    for n in p['nodes']:
        if n==target: break
        earlier.append(n)
    pools={typ:[n for n in earlier if report['types'][n]==typ] for typ in syn.TYPES}
    constants=[0,1,True,False] if constants is None else constants
    if not isinstance(constants,list) or len(constants)>32: syn.fail('E_SIZE',target,'at most 32 constants')
    unique={}
    for x in constants:
        typ=syn.value_type(x,target)
        if typ==t: unique[(typ,x)]=x
    def candidates():
        for x in unique.values(): yield ['const',x]
        for op,(ins,ret,_) in sorted(syn.OPS.items(),key=lambda z:(len(z[1][0]),z[0])):
            if ret==t:
                for args in itertools.product(*(pools[typ] for typ in ins)):
                    yield [op,*args]
    matches=[]; attempted=0; spent=0; exhausted=False; tested=0
    cost=len(p['nodes'])
    for row in candidates():
        if attempted>=limit or spent+cost*len(cases)>work:
            exhausted=True;break
        attempted+=1
        q=syn.patch(p,target,row)
        passed=True
        for c in cases:
            spent+=cost;tested+=1
            try: actual=syn.execute(q,c['inputs'])
            except syn.SynError:
                passed=False;break
            if type(actual) is not type(c['expected']) or actual!=c['expected']:
                passed=False;break
        if passed: matches.append(row)
    return {'target':target,'base':syn.identity(p),'matches':matches,'attempted':attempted,
            'case_runs':tested,'work_units':spent,'complete':not exhausted,
            'status':'truncated' if exhausted else 'unique_in_search' if len(matches)==1 else 'ambiguous' if matches else 'no_match',
            'evidence':'finite test cases only; no proof of intent or equivalence'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file');p.add_argument('--node',required=True);p.add_argument('--cases',required=True)
    p.add_argument('--constants',default='[0,1,true,false]');p.add_argument('--limit',type=int,default=128)
    a=p.parse_args()
    try:
        r=search(syn.load(a.file),a.node,syn.load(a.cases),json.loads(a.constants,object_pairs_hook=syn.unique),a.limit)
        print(json.dumps(r,indent=2));return 0
    except (ValueError,OSError,RecursionError,TypeError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__': sys.exit(main())
