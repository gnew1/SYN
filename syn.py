"""SYN graph 0.1: bounded pure typed DAG; stdlib only."""
import argparse
import hashlib
import json
import re
import sys

VERSION = '0.1'
MAX_NODES = 4096
MAX_BYTES = 1_000_000
MAX_BITS = 256
TYPES = {'Int', 'Bool'}
OPS = {
    'add': (('Int','Int'),'Int',lambda a,b:a+b),
    'sub': (('Int','Int'),'Int',lambda a,b:a-b),
    'mul': (('Int','Int'),'Int',lambda a,b:a*b),
    'lt': (('Int','Int'),'Bool',lambda a,b:a<b),
    'eq': (('Int','Int'),'Bool',lambda a,b:a==b),
    'and': (('Bool','Bool'),'Bool',lambda a,b:a and b),
    'or': (('Bool','Bool'),'Bool',lambda a,b:a or b),
    'not': (('Bool',),'Bool',lambda a:not a),
    'select_int': (('Bool','Int','Int'),'Int',lambda c,a,b:a if c else b),
    'select_bool': (('Bool','Bool','Bool'),'Bool',lambda c,a,b:a if c else b),
}
def affine(n,d,a,b):
    if n<0 or d<=0: raise ValueError('requires n >= 0 and d > 0')
    k=(n+d-1)//d
    return a*d*k*(k-1)//2+b*k
def require(c,v):
    if not c: raise ValueError('assertion failed')
    return v
OPS['affine_sum']=(('Int',)*4,'Int',affine)
OPS['require_int']=(('Bool','Int'),'Int',require)

class SynError(ValueError):
    def __init__(self,code,node,detail,**extra):
        self.diagnostic=dict(code=code,node=node,detail=detail,**extra)
        super().__init__(str(self.diagnostic))
def fail(code,node,detail,**extra):
    raise SynError(code,node,detail,**extra)
def value_type(v,node):
    if type(v) is bool: return 'Bool'
    if type(v) is int and v.bit_length()<=MAX_BITS: return 'Int'
    fail('E_VALUE',node,'expected Bool or integer of at most 256 bits')
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: fail('E_DUPLICATE',k,'duplicate JSON key')
        out[k]=v
    return out
def load(path):
    with open(path,'rb') as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: fail('E_SIZE',None,'document too large')
    try: return json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError) as e:
        if isinstance(e,SynError): raise
        fail('E_PARSE',None,str(e))
def validate(p):
    if not isinstance(p,dict) or set(p)!={'syn','nodes','root'} or p['syn']!=VERSION:
        fail('E_FORMAT',None,'expected syn=0.1, nodes, root')
    nodes=p['nodes']; root=p['root']
    if not isinstance(nodes,dict) or not 1<=len(nodes)<=MAX_NODES:
        fail('E_SIZE',None,'invalid node count')
    if not isinstance(root,str) or root not in nodes: fail('E_ROOT',None,'unknown root')
    types={}; holes=[]; deps={}
    for name,row in nodes.items():
        t,ds=check_node(name,row,types)
        types[name]=t; deps[name]=ds
        if row[0]=='hole': holes.append(name)
    return make_report(nodes,root,types,holes,deps)
def check_node(name,row,types,positions=None):
    """Check one definition; positions restrict lookup to predecessors."""
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',name):
        fail('E_NAME',name,'invalid node name')
    if not isinstance(row,list) or not row or not isinstance(row[0],str):
        fail('E_NODE',name,'expected operation array')
    op,*args=row
    if op=='const':
        if len(args)!=1: fail('E_ARITY',name,'const expects one value')
        return value_type(args[0],name),[]
    if op in ('input','hole'):
        if len(args)!=1 or not isinstance(args[0],str) or args[0] not in TYPES:
            fail('E_TYPE',name,'expected Int or Bool')
        return args[0],[]
    if op not in OPS: fail('E_OP',name,'unknown operation',operation=op)
    sig,ret,_=OPS[op]
    if len(args)!=len(sig): fail('E_ARITY',name,'wrong argument count',expected=len(sig))
    for i,(ref,t) in enumerate(zip(args,sig)):
        if not isinstance(ref,str) or ref not in types or (positions is not None and positions[ref]>=positions[name]):
            fail('E_REF',name,'reference must name an earlier node',argument=i,reference=ref)
        if types[ref]!=t:
            fail('E_TYPE',name,'argument type mismatch',argument=i,expected=t,received=types[ref],candidates=[k for k,v in types.items() if v==t and (positions is None or positions[k]<positions[name])][:16])
    return ret,args
def make_report(nodes,root,types,holes,deps):
    live=set(); work=[root]
    while work:
        name=work.pop()
        if name not in live: live.add(name); work.extend(deps[name])
    return {'types':types,'holes':holes,'live':[n for n in nodes if n in live],'root_type':types[root]}
def _validated_bytes(p):
    return json.dumps({'syn':p['syn'],'nodes':p['nodes'],'root':p['root']},separators=(',',':'),ensure_ascii=True).encode()
def canonical(p):
    validate(p)
    return _validated_bytes(p)
def identity(p): return hashlib.sha256(canonical(p)).hexdigest()
def evaluate_node(name,row,values,inputs,types):
    op,*a=row
    if op=='const': v=a[0]
    elif op=='input': v=inputs[name]
    else:
        try: v=OPS[op][2](*(values[x] for x in a))
        except ValueError as e: fail('E_DOMAIN',name,str(e))
    if value_type(v,name)!=types[name]:
        fail('E_TYPE',name,'runtime value type mismatch',expected=types[name])
    return v
def check_inputs(p,report,inputs):
    if not isinstance(inputs,dict): fail('E_INPUT',None,'inputs must be an object')
    if report['holes']: fail('E_HOLE',report['holes'][0],'unresolved typed hole')
    needed={n for n in report['live'] if p['nodes'][n][0]=='input'}
    if set(inputs)!=needed: fail('E_INPUT',None,'input keys must match reachable inputs',expected=sorted(needed))
    for n in needed:
        if value_type(inputs[n],n)!=report['types'][n]: fail('E_TYPE',n,'runtime value type mismatch',expected=report['types'][n])
def execute(p,inputs=None):
    report=validate(p); inputs={} if inputs is None else inputs
    check_inputs(p,report,inputs)
    values={}
    for n in report['live']:
        values[n]=evaluate_node(n,p['nodes'][n],values,inputs,report['types'])
    return values[p['root']]
def patch(p,node,replacement):
    if not isinstance(p,dict) or set(p)!={'syn','nodes','root'} or p['syn']!=VERSION or not isinstance(p['nodes'],dict):
        fail('E_FORMAT',None,'invalid program structure')
    if node not in p['nodes']: fail('E_REF',node,'unknown patch target')
    q={'syn':VERSION,'nodes':dict(p['nodes']),'root':p['root']}
    old=q['nodes'][node]; q['nodes'][node]=replacement
    report=validate(q)
    if isinstance(old,list) and len(old)==2 and old[0]=='hole' and old[1]!=report['types'][node]:
        fail('E_TYPE',node,'replacement must preserve hole type',expected=old[1])
    return q
def export_python(p):
    return '# Generated SYN wrapper; requires syn.py\nfrom syn import execute\nPROGRAM = '+repr(json.loads(canonical(p)))+'\ndef run(inputs=None):\n    return execute(PROGRAM, inputs)\n'
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command',choices=['check','run','hash','patch','export-python'])
    cli.add_argument('file'); cli.add_argument('--inputs',default='{}')
    cli.add_argument('--node'); cli.add_argument('--replacement')
    args=cli.parse_args()
    try:
        p=load(args.file)
        if args.command=='check': result=validate(p)
        elif args.command=='run': result=execute(p,json.loads(args.inputs,object_pairs_hook=unique))
        elif args.command=='hash': result=identity(p)
        elif args.command=='patch': result=patch(p,args.node,json.loads(args.replacement,object_pairs_hook=unique))
        else: print(export_python(p),end=''); return 0
        print(json.dumps(result,indent=2)); return 0
    except (ValueError,OSError,TypeError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
