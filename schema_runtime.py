"""Nominal, acyclic, bounded schema definitions and pure constructors."""
from collections import namedtuple
import re

RecordValue=namedtuple('RecordValue','type fields')
VariantValue=namedtuple('VariantValue','type tag item')
MAX_SCHEMAS=16
MAX_FIELDS=8
def schema_name(n):
    return isinstance(n,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,23}',n) is not None and '__' not in n

def check_schemas(schemas,base_types,base_ops,fail):
    if not isinstance(schemas,dict) or not 1<=len(schemas)<=MAX_SCHEMAS:
        fail('E_SCHEMA',None,'expected 1..16 named schemas')
    for n,s in schemas.items():
        if not schema_name(n) or n in base_types:
            fail('E_SCHEMA',n,'invalid or reserved schema name')
        if not isinstance(s,dict) or set(s)!={'kind','members'} or s['kind'] not in ('record','variant'):
            fail('E_SCHEMA',n,'expected record or variant schema')
        ms=s['members']
        if not isinstance(ms,list) or not 1<=len(ms)<=MAX_FIELDS:
            fail('E_SCHEMA',n,'expected 1..8 members')
        seen=set()
        for pair in ms:
            if not isinstance(pair,list) or len(pair)!=2 or not schema_name(pair[0]) or pair[0] in seen:
                fail('E_SCHEMA',n,'invalid or duplicate member')
            k,t=pair;seen.add(k)
            if not isinstance(t,str) or (t not in base_types and t not in schemas):
                fail('E_SCHEMA',n,'unknown member type',member=k)
    weights={};visiting=set()
    def weight(n):
        if n in base_types:return 1,1
        if n in visiting:fail('E_SCHEMA',n,'recursive schema is not supported')
        if n in weights:return weights[n]
        visiting.add(n)
        children=[weight(t) for _,t in schemas[n]['members']]
        result=(1+sum(w for w,_ in children),1+max(d for _,d in children))
        if result[0]>64 or result[1]>8:fail('E_SCHEMA',n,'expanded schema exceeds size or depth limit')
        visiting.remove(n);weights[n]=result;return result
    for n in schemas:weight(n)
    ops=schema_ops(schemas)
    if set(ops)&set(base_ops):fail('E_SCHEMA',None,'schema operation collides with primitive')
    return ops

def schema_ops(schemas):
    out={}
    for n,s in schemas.items():
        members=s['members']
        if s['kind']=='record':
            def make(*vals,_n=n):return RecordValue(_n,tuple(vals))
            out['make__'+n]=(tuple(t for _,t in members),n,make)
            for i,(k,t) in enumerate(members):
                def get(v,_i=i):return v.fields[_i]
                out['get__'+n+'__'+k]=((n,),t,get)
        else:
            for k,t in members:
                def make(v,_n=n,_k=k):return VariantValue(_n,_k,v)
                def is_tag(v,_k=k):return v.tag==_k
                def get(v,_k=k):
                    if v.tag!=_k:raise ValueError('variant tag mismatch')
                    return v.item
                out['make__'+n+'__'+k]=((t,),n,make)
                out['is__'+n+'__'+k]=((n,),'Bool',is_tag)
                out['as__'+n+'__'+k]=((n,),t,get)
    return out

def decode_schema(x,t,path,schemas,decode,fail):
    s=schemas[t];members=s['members']
    if s['kind']=='record':
        if not isinstance(x,dict) or set(x)!={k for k,_ in members}:
            fail('E_VALUE',path,'record fields must match schema',expected=t)
        return RecordValue(t,tuple(decode(x[k],typ,path+'/'+k) for k,typ in members))
    if not isinstance(x,dict) or set(x)!={'tag','value'} or not isinstance(x['tag'],str):
        fail('E_VALUE',path,'expected tagged variant',expected=t)
    types=dict(members)
    if x['tag'] not in types:fail('E_VALUE',path,'unknown variant tag',expected=t)
    return VariantValue(t,x['tag'],decode(x['value'],types[x['tag']],path+'/value'))

def encode_schema(x,schemas,encode):
    if isinstance(x,RecordValue):
        return {k:encode(v) for (k,_),v in zip(schemas[x.type]['members'],x.fields)}
    if isinstance(x,VariantValue):return {'tag':x.tag,'value':encode(x.item)}
    return None
