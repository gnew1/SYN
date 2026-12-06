"""SYN module 0.2: pure typed functions, collections and bounded control flow."""
import argparse
import copy
import hashlib
import json
import re
import sys
import syn
import schema_runtime as sr
from data_primitives import COMPOSITE_TYPES, composite_type, decode_composite, external_composite, extension_ops, extra_fuel, text_value_type, decode_text_value

TYPES = frozenset(('Int','Bool','ListInt','ListBool','Text','Bytes','ListText')) | COMPOSITE_TYPES
MAX_LIST=256
MAX_DEPTH=48
MAX_RUNTIME_DEPTH=100
MAX_FUEL=100_000
MAX_FUNCTIONS=128
MAX_PARAMS=16
MAX_EXPR=8192

def name(x):
    return isinstance(x,str) and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',x) is not None
def valid_type(x): return isinstance(x,str) and x in TYPES
def list_type(t):
    return 'List'+t if t in ('Int','Bool','Text') else None
def element_type(t):
    return t[4:] if t in ('ListInt','ListBool','ListText') else None
def value_type(x,path):
    text_type=text_value_type(x,path,syn.fail)
    if text_type is not None:return text_type
    if isinstance(x,(sr.RecordValue,sr.VariantValue,sr.CollectionValue)): return x.type
    t=composite_type(x)
    if t is not None: return t
    if type(x) is tuple:
        syn.fail('E_INTERNAL',path,'list value must carry an element type')
    if isinstance(x,Vector):
        return x.type
    return syn.value_type(x,path)
class Vector:
    __slots__=('type','items')
    def __init__(self,t,items):
        self.type=t; self.items=tuple(items)
def value(x,t,path,schemas=None):
    if t in ('Text','Bytes'):return decode_text_value(x,t,path,syn.fail)
    if schemas and t in schemas: return sr.decode_schema(x,t,path,schemas,lambda v,typ,p:value(v,typ,p,schemas),syn.fail)
    if t in COMPOSITE_TYPES: return decode_composite(x,t,path,value,syn.fail)
    if t in ('Int','Bool'):
        if syn.value_type(x,path)!=t:
            syn.fail('E_TYPE',path,'value type mismatch',expected=t)
        return x
    if not isinstance(x,list) or len(x)>MAX_LIST:
        syn.fail('E_VALUE',path,'expected bounded JSON array',expected=t)
    v=Vector(t,[value(v,t[4:],path) for v in x])
    if t=='ListText':text_value_type(v,path,syn.fail)
    return v
def external(x,schemas=None):
    if type(x) is bytes:return x.hex()
    if isinstance(x,(sr.RecordValue,sr.VariantValue,sr.CollectionValue)): return sr.encode_schema(x,schemas,lambda v:external(v,schemas))
    return list(x.items) if isinstance(x,Vector) else external_composite(x)

def need(got,expected,path):
    if got!=expected: syn.fail('E_TYPE',path,'type mismatch',expected=expected,received=got)
def signature(params,ret): return tuple(t for _,t in params),ret
def getfn(sigs,n,path):
    if not name(n) or n not in sigs: syn.fail('E_REF',path,'unknown function',reference=n)
    return sigs[n]

def div(a,b):
    if b==0: raise ValueError('division by zero')
    return a//b
def mod(a,b):
    if b==0: raise ValueError('division by zero')
    return a%b
OPS={**syn.OPS,'div':(('Int','Int'),'Int',div),'mod':(('Int','Int'),'Int',mod)}
for t in ('Int','Bool'):
    lt=list_type(t); suffix=t.lower()
    def get(xs,i):
        if i<0 or i>=len(xs.items): raise ValueError('index out of range')
        return xs.items[i]
    def push(xs,x):
        if len(xs.items)>=MAX_LIST: raise ValueError('list limit')
        return Vector(xs.type,xs.items+(x,))
    OPS['len_'+suffix]=((lt,),'Int',lambda xs:len(xs.items))
    OPS['get_'+suffix]=((lt,'Int'),t,get)
    OPS['push_'+suffix]=((lt,t),lt,push)

OPS.update(extension_ops(Vector))

class Checker:
    def __init__(self,sigs,schemas=None,ops=None):
        self.types=TYPES|set(schemas or {});self.ops=OPS if ops is None else ops
        self.sequences={n:s['members'][0][1] for n,s in (schemas or {}).items() if s['kind']=='sequence'}
        self.sigs=sigs; self.count=0; self.holes=[]
    def expr(self,e,env,path,depth=0):
        self.count+=1
        if self.count>MAX_EXPR or depth>MAX_DEPTH:
            syn.fail('E_BUDGET',path,'static expression limit')
        if not isinstance(e,list) or not e or not isinstance(e[0],str):
            syn.fail('E_EXPR',path,'expression must be an operation array')
        op,*a=e
        def arity(n):
            if len(a)!=n: syn.fail('E_ARITY',path,'wrong expression arity',expected=n)
        def sub(i,scope=env):
            return self.expr(a[i],scope,path+'/'+str(i+1),depth+1)
        def args(start,types):
            if len(a)-start!=len(types): syn.fail('E_ARITY',path,'wrong argument count',expected=len(types))
            for i,t in enumerate(types,start): need(sub(i),t,path+'/'+str(i+1))
        if op=='const':
            arity(1);return value_type(a[0],path) if type(a[0]) is str else syn.value_type(a[0],path)
        if op=='var':
            arity(1)
            if not name(a[0]) or a[0] not in env: syn.fail('E_REF',path,'unknown variable',reference=a[0])
            return env[a[0]]
        if op=='hole':
            arity(1)
            if not isinstance(a[0],str) or a[0] not in self.types: syn.fail('E_TYPE',path,'invalid hole type')
            self.holes.append({'path':path,'type':a[0],'scope':dict(env)})
            return a[0]
        if op=='let':
            arity(3);n=a[0]
            if not name(n) or n in env or n=='result': syn.fail('E_NAME',path,'invalid or shadowed binding')
            return sub(2,{**env,n:sub(1)})
        if op=='if':
            arity(3);need(sub(0),'Bool',path);t=sub(1);need(sub(2),t,path);return t
        if op=='assert':
            arity(2);need(sub(0),'Bool',path);return sub(1)
        if op=='op':
            if not a or not isinstance(a[0],str) or a[0] not in self.ops: syn.fail('E_OP',path,'unknown primitive')
            ins,ret,_=self.ops[a[0]];args(1,ins);return ret
        if op=='call':
            if not a: syn.fail('E_ARITY',path,'missing function name')
            ins,ret=getfn(self.sigs,a[0],path);args(1,ins);return ret
        if op=='list':
            if not a or not isinstance(a[0],str) or a[0] not in ('Int','Bool','Text') or len(a)-1>MAX_LIST:
                syn.fail('E_TYPE',path,'invalid bounded list constructor')
            for i in range(1,len(a)): need(sub(i),a[0],path)
            return list_type(a[0])
        if op in ('map','filter'):
            arity(2);ins,ret=getfn(self.sigs,a[0],path)
            seq=sub(1);t=element_type(seq) or self.sequences.get(seq)
            if t is None or ins!=(t,): syn.fail('E_TYPE',path,'function must accept one list element')
            if op=='filter': need(ret,'Bool',path);return seq
            if list_type(ret) is None: syn.fail('E_TYPE',path,'map result must be scalar')
            return list_type(ret)
        if op=='fold':
            arity(3);ins,ret=getfn(self.sigs,a[0],path)
            acc=sub(1);seq=sub(2);t=element_type(seq) or self.sequences.get(seq)
            if t is None or ins!=(acc,t) or ret!=acc: syn.fail('E_TYPE',path,'fold function must have signature (accumulator, element) -> accumulator')
            return acc
        if op=='while':
            arity(4);n=a[0]
            if not name(n) or n in env or n=='result': syn.fail('E_NAME',path,'invalid loop binding')
            t=sub(1);scope={**env,n:t}
            need(sub(2,scope),'Bool',path);need(sub(3,scope),t,path);return t
        syn.fail('E_OP',path,'unknown expression',operation=op)

def validate(p):
    if not isinstance(p,dict) or not ((p.get('syn')=='0.2' and set(p)=={'syn','functions','entry'}) or (p.get('syn')=='0.3' and set(p)=={'syn','functions','entry','schemas'})):
        syn.fail('E_FORMAT',None,'expected module format 0.2 or schema module 0.3')
    schemas=p.get('schemas',{})
    ops=OPS if p['syn']=='0.2' else {**OPS,**sr.check_schemas(schemas,TYPES,OPS,syn.fail)}
    types=TYPES|set(schemas)
    def valid(t):return isinstance(t,str) and t in types
    fs=p['functions']; entry=p['entry']
    if not isinstance(fs,dict) or not 1<=len(fs)<=MAX_FUNCTIONS:
        syn.fail('E_SIZE',None,'invalid function count')
    if not name(entry) or entry not in fs: syn.fail('E_REF',None,'unknown entry')
    sigs={}; scopes={}
    for n,f in fs.items():
        if not name(n) or not isinstance(f,dict) or not {'params','returns','body'}<=set(f) or set(f)-{'params','returns','body','requires','ensures'}:
            syn.fail('E_FORMAT',n,'invalid function definition')
        ps=f['params'];ret=f['returns']
        if not isinstance(ps,list) or len(ps)>MAX_PARAMS or not valid(ret):
            syn.fail('E_TYPE',n,'invalid signature')
        env={}
        for pair in ps:
            if not isinstance(pair,list) or len(pair)!=2 or not name(pair[0]) or pair[0]=='result' or pair[0] in env or not valid(pair[1]):
                syn.fail('E_TYPE',n,'invalid or duplicate parameter')
            env[pair[0]]=pair[1]
        sigs[n]=signature(ps,ret); scopes[n]=env
    c=Checker(sigs,schemas,ops)
    for n,f in fs.items():
        env=scopes[n]
        need(c.expr(f['body'],env,n+'/body'),f['returns'],n+'/body')
        for field in ('requires','ensures'):
            clauses=f.get(field,[])
            if not isinstance(clauses,list) or len(clauses)>32:
                syn.fail('E_FORMAT',n,'invalid contract list',field=field)
            scope=env if field=='requires' else {**env,'result':f['returns']}
            for i,e in enumerate(clauses):
                path=n+'/'+field+'/'+str(i)
                need(c.expr(e,scope,path),'Bool',path)
    return {'signatures':{n:{'inputs':list(ins),'output':ret} for n,(ins,ret) in sigs.items()},'holes':c.holes,'expressions':c.count,'entry':entry}

def canonical(p):
    validate(p)
    return json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def identity(p): return hashlib.sha256(canonical(p)).hexdigest()

class Runtime:
    def __init__(self,p,fuel):
        self.p=p;self.left=fuel;self.initial=fuel;self.calls=0
        self.ops={**OPS,**sr.schema_ops(p['schemas'])} if p.get('syn')=='0.3' else OPS
    def tick(self,n,path,depth):
        if depth>MAX_RUNTIME_DEPTH: syn.fail('E_DEPTH',path,'runtime nesting limit')
        if n>self.left: syn.fail('E_FUEL',path,'evaluation budget exhausted',remaining=self.left)
        self.left-=n
    def call(self,n,vals,depth):
        self.tick(1,n,depth);self.calls+=1
        f=self.p['functions'][n];env={k:v for (k,_),v in zip(f['params'],vals)}
        for e in f.get('requires',[]):
            if not self.expr(e,env,depth+1,n+'/requires'): syn.fail('E_PRE',n,'precondition failed')
        v=self.expr(f['body'],env,depth+1,n+'/body')
        for e in f.get('ensures',[]):
            if not self.expr(e,{**env,'result':v},depth+1,n+'/ensures'): syn.fail('E_POST',n,'postcondition failed')
        return v
    def expr(self,e,env,depth,path):
        self.tick(1,path,depth);op,*a=e
        def sub(i,scope=env): return self.expr(a[i],scope,depth+1,path+'/'+str(i+1))
        if op=='const': return a[0]
        if op=='var': return env[a[0]]
        if op=='let': return sub(2,{**env,a[0]:sub(1)})
        if op=='if': return sub(1) if sub(0) else sub(2)
        if op=='assert':
            if not sub(0): syn.fail('E_ASSERT',path,'assertion failed')
            return sub(1)
        if op=='call': return self.call(a[0],[sub(i) for i in range(1,len(a))],depth+1)
        if op=='op':
            vals=[sub(i) for i in range(1,len(a))]
            charge=extra_fuel(a[0],vals)+sr.collection_fuel(a[0],vals)
            if charge: self.tick(charge,path,depth)
            try: v=self.ops[a[0]][2](*vals)
            except ValueError as exc: syn.fail('E_DOMAIN',path,str(exc))
            need(value_type(v,path),self.ops[a[0]][1],path);return v
        if op=='list':
            self.tick(len(a)-1,path,depth)
            v=Vector(list_type(a[0]),[sub(i) for i in range(1,len(a))]);value_type(v,path);return v
        if op in ('map','filter'):
            xs=sub(1);ys=[]
            for x in xs.items:
                self.tick(1,path,depth)
                y=self.call(a[0],[x],depth+1)
                if op=='map': ys.append(y)
                elif y: ys.append(x)
            ret=list_type(self.p['functions'][a[0]]['returns']) if op=='map' else xs.type
            v=sr.CollectionValue(ret,tuple(ys)) if op=='filter' and isinstance(xs,sr.CollectionValue) else Vector(ret,ys);value_type(v,path);return v
        if op=='fold':
            acc=sub(1);xs=sub(2)
            for x in xs.items:
                self.tick(1,path,depth)
                acc=self.call(a[0],[acc,x],depth+1)
            return acc
        if op=='while':
            state=sub(1)
            while sub(2,{**env,a[0]:state}):
                self.tick(1,path,depth)
                state=sub(3,{**env,a[0]:state})
            return state
        syn.fail('E_HOLE',path,'unresolved expression')

def execute(p,inputs=None,fuel=10000):
    report=validate(p)
    if report['holes']: syn.fail('E_HOLE',report['holes'][0]['path'],'unresolved typed hole')
    if type(fuel) is not int or not 1<=fuel<=MAX_FUEL: syn.fail('E_FUEL',None,'fuel must be 1..100000')
    inputs={} if inputs is None else inputs
    f=p['functions'][p['entry']]
    if not isinstance(inputs,dict) or set(inputs)!={n for n,_ in f['params']}:
        syn.fail('E_INPUT',None,'input keys must match entry parameters')
    r=Runtime(p,fuel)
    v=r.call(p['entry'],[value(inputs[n],t,n,p.get('schemas')) for n,t in f['params']],0)
    return {'value':external(v,p.get('schemas')),'fuel_used':r.initial-r.left,'calls':r.calls}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['check','run','hash'])
    parser.add_argument('file');parser.add_argument('--inputs',default='{}');parser.add_argument('--fuel',type=int,default=10000)
    a=parser.parse_args()
    try:
        p=syn.load(a.file)
        result=validate(p) if a.command=='check' else identity(p) if a.command=='hash' else execute(p,json.loads(a.inputs,object_pairs_hook=syn.unique),a.fuel)
        print(json.dumps(result,indent=2));return 0
    except (ValueError,OSError,RecursionError,TypeError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__': sys.exit(main())
