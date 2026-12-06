"""Small standalone runtime embedded in generated Python; no SYN interpreter."""
import argparse
import json
import sys
import schema_runtime as sr
from data_primitives import COMPOSITE_TYPES, composite_type, decode_composite, external_composite, extension_ops, extra_fuel, text_value_type, decode_text_value

class SynError(ValueError):
    def __init__(self,code,node,detail,**extra):
        self.diagnostic=dict(code=code,node=node,detail=detail,**extra)
        super().__init__(str(self.diagnostic))
def fail(code,node,detail,**extra):
    raise SynError(code,node,detail,**extra)
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: fail('E_DUPLICATE',k,'duplicate JSON key')
        out[k]=v
    return out
class Vector:
    __slots__=('type','items')
    def __init__(self,t,items):
        self.type=t; self.items=tuple(items)
def value_type(x,path):
    text_type=text_value_type(x,path,fail)
    if text_type is not None:return text_type
    if isinstance(x,(sr.RecordValue,sr.VariantValue,sr.CollectionValue)): return x.type
    t=composite_type(x)
    if t is not None: return t
    if isinstance(x,Vector): return x.type
    if type(x) is bool: return 'Bool'
    if type(x) is int and x.bit_length()<=256: return 'Int'
    fail('E_VALUE',path,'expected Bool or integer of at most 256 bits')
def value(x,t,path,schemas=None):
    if t in ('Text','Bytes'):return decode_text_value(x,t,path,fail)
    if schemas and t in schemas: return sr.decode_schema(x,t,path,schemas,lambda v,typ,p:value(v,typ,p,schemas),fail)
    if t in COMPOSITE_TYPES: return decode_composite(x,t,path,value,fail)
    if t in ('Int','Bool'):
        if value_type(x,path)!=t: fail('E_TYPE',path,'value type mismatch',expected=t)
        return x
    if not isinstance(x,list) or len(x)>256:
        fail('E_VALUE',path,'expected bounded JSON array',expected=t)
    v=Vector(t,[value(v,t[4:],path) for v in x])
    if t=='ListText':text_value_type(v,path,fail)
    return v
def external(x,schemas=None):
    if type(x) is bytes:return x.hex()
    if isinstance(x,(sr.RecordValue,sr.VariantValue,sr.CollectionValue)): return sr.encode_schema(x,schemas,lambda v:external(v,schemas))
    return list(x.items) if isinstance(x,Vector) else external_composite(x)
def affine(n,d,a,b):
    if n<0 or d<=0: raise ValueError('requires n >= 0 and d > 0')
    k=(n+d-1)//d
    return a*d*k*(k-1)//2+b*k
def require(c,v):
    if not c: raise ValueError('assertion failed')
    return v
def div(a,b):
    if b==0: raise ValueError('division by zero')
    return a//b
def mod(a,b):
    if b==0: raise ValueError('division by zero')
    return a%b
def get(xs,i):
    if i<0 or i>=len(xs.items): raise ValueError('index out of range')
    return xs.items[i]
def push(xs,x):
    if len(xs.items)>=256: raise ValueError('list limit')
    return Vector(xs.type,xs.items+(x,))
PRIMITIVES={
    'add':('Int',lambda a,b:a+b),'sub':('Int',lambda a,b:a-b),
    'mul':('Int',lambda a,b:a*b),'lt':('Bool',lambda a,b:a<b),
    'eq':('Bool',lambda a,b:a==b),'and':('Bool',lambda a,b:a and b),
    'or':('Bool',lambda a,b:a or b),'not':('Bool',lambda a:not a),
    'select_int':('Int',lambda c,a,b:a if c else b),
    'select_bool':('Bool',lambda c,a,b:a if c else b),
    'affine_sum':('Int',affine),'require_int':('Int',require),
    'div':('Int',div),'mod':('Int',mod),
    'len_int':('Int',lambda xs:len(xs.items)),'len_bool':('Int',lambda xs:len(xs.items)),
    'get_int':('Int',get),'get_bool':('Bool',get),
    'push_int':('ListInt',push),'push_bool':('ListBool',push)
}
PRIMITIVES.update({n:(ret,fn) for n,(_,ret,fn) in extension_ops(Vector).items()})
def primitive(op,vals,path):
    expected,fn=PRIMITIVES[op]
    try: v=fn(*vals)
    except ValueError as exc: fail('E_DOMAIN',path,str(exc))
    if value_type(v,path)!=expected: fail('E_TYPE',path,'runtime value type mismatch',expected=expected)
    return v
class Meter:
    def __init__(self,fuel):
        self.initial=fuel;self.left=fuel;self.calls=0
    def tick(self,n,path,depth):
        if depth>100: fail('E_DEPTH',path,'runtime nesting limit')
        if n>self.left: fail('E_FUEL',path,'evaluation budget exhausted',remaining=self.left)
        self.left-=n
def check_keys(inputs,params):
    if not isinstance(inputs,dict) or set(inputs)!={n for n,_ in params}:
        fail('E_INPUT',None,'input keys must match declared inputs')
def _main():
    parser=argparse.ArgumentParser(description='Compiled SYN program')
    parser.add_argument('--inputs',default='{}')
    parser.add_argument('--fuel',type=int,default=None)
    a=parser.parse_args()
    try:
        inputs=json.loads(a.inputs,object_pairs_hook=unique)
        print(json.dumps(run(inputs,a.fuel),indent=2));return 0
    except (ValueError,TypeError,RecursionError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr);return 1
