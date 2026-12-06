"""Nominal, acyclic, bounded schema definitions and pure constructors."""
from collections import namedtuple
import re

RecordValue=namedtuple('RecordValue','type fields')
VariantValue=namedtuple('VariantValue','type tag item')
CollectionValue=namedtuple('CollectionValue','type items')
COLLECTION_LIMIT=32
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
        if not isinstance(s,dict) or set(s)!={'kind','members'} or s['kind'] not in ('record','variant','sequence','dictionary'):
            fail('E_SCHEMA',n,'expected record, variant, sequence or dictionary schema')
        ms=s['members']
        if not isinstance(ms,list) or not 1<=len(ms)<=MAX_FIELDS:
            fail('E_SCHEMA',n,'expected 1..8 members')
        if s['kind']=='sequence' and (len(ms)!=1 or not isinstance(ms[0],list) or len(ms[0])!=2 or ms[0][0]!='item'):
            fail('E_SCHEMA',n,'sequence requires ((item TYPE))')
        if s['kind']=='dictionary' and (len(ms)!=2 or not all(isinstance(p,list) and len(p)==2 for p in ms) or [p[0] for p in ms]!=['key','value'] or ms[0][1] not in ('Text','Int')):
            fail('E_SCHEMA',n,'dictionary requires ((key Text|Int) (value TYPE))')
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
        mult=COLLECTION_LIMIT if schemas[n]['kind'] in ('sequence','dictionary') else 1
        result=(1+mult*sum(w for w,_ in children),1+max(d for _,d in children))
        if result[0]>4096 or result[1]>8:fail('E_SCHEMA',n,'expanded schema exceeds size or depth limit')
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
        elif s['kind'] in ('sequence','dictionary'):
            out.update(collection_ops(n,s))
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
    if s['kind']=='sequence':
        if not isinstance(x,list) or len(x)>COLLECTION_LIMIT:fail('E_VALUE',path,'bounded sequence required',expected=t)
        return CollectionValue(t,tuple(decode(v,members[0][1],path+'/'+str(i)) for i,v in enumerate(x)))
    if s['kind']=='dictionary':
        if not isinstance(x,list) or len(x)>COLLECTION_LIMIT:fail('E_VALUE',path,'bounded key/value array required',expected=t)
        rows={}
        for i,pair in enumerate(x):
            if not isinstance(pair,list) or len(pair)!=2:fail('E_VALUE',path,'expected key/value pair',expected=t)
            k=decode(pair[0],members[0][1],path+'/'+str(i)+'/key')
            if k in rows:fail('E_DUPLICATE',path,'duplicate dictionary key')
            rows[k]=decode(pair[1],members[1][1],path+'/'+str(i)+'/value')
        return CollectionValue(t,tuple(sorted(rows.items())))
    if not isinstance(x,dict) or set(x)!={'tag','value'} or not isinstance(x['tag'],str):
        fail('E_VALUE',path,'expected tagged variant',expected=t)
    types=dict(members)
    if x['tag'] not in types:fail('E_VALUE',path,'unknown variant tag',expected=t)
    return VariantValue(t,x['tag'],decode(x['value'],types[x['tag']],path+'/value'))

def encode_schema(x,schemas,encode):
    if isinstance(x,RecordValue):
        return {k:encode(v) for (k,_),v in zip(schemas[x.type]['members'],x.fields)}
    if isinstance(x,CollectionValue):
        if schemas[x.type]['kind']=='sequence':return [encode(v) for v in x.items]
        return [[encode(k),encode(v)] for k,v in x.items]
    if isinstance(x,VariantValue):return {'tag':x.tag,'value':encode(x.item)}
    return None

def collection_ops(n,s):
    def empty():return CollectionValue(n,())
    def size(xs):return len(xs.items)
    def checked(items):
        items=tuple(items)
        if len(items)>COLLECTION_LIMIT:raise ValueError('collection limit')
        return CollectionValue(n,items)
    out={'empty__'+n:((),n,empty),'size__'+n:((n,),'Int',size)}
    if s['kind']=='sequence':
        t=s['members'][0][1]
        def at(xs,i):
            if not 0<=i<len(xs.items):raise ValueError('index out of range')
            return xs.items[i]
        def append(xs,v):return checked(xs.items+(v,))
        def replace(xs,i,v):
            at(xs,i)
            return checked(xs.items[:i]+(v,)+xs.items[i+1:])
        out.update({'at__'+n:((n,'Int'),t,at),'append__'+n:((n,t),n,append),
                    'replace__'+n:((n,'Int',t),n,replace)})
    else:
        kt,vt=(t for _,t in s['members'])
        def has(xs,k):return any(key==k for key,_ in xs.items)
        def lookup(xs,k):
            for key,v in xs.items:
                if key==k:return v
            raise ValueError('missing dictionary key')
        def put(xs,k,v):
            d=dict(xs.items);d[k]=v
            return checked(sorted(d.items()))
        def remove(xs,k):return checked((key,v) for key,v in xs.items if key!=k)
        out.update({'has__'+n:((n,kt),'Bool',has),'lookup__'+n:((n,kt),vt,lookup),
                    'put__'+n:((n,kt,vt),n,put),'remove__'+n:((n,kt),n,remove)})
    return out

def collection_fuel(op,vals):
    # Deterministic work charge for immutable collection traversal/copy;
    # scalar key comparison and deep value encoding are not fully metered.
    if vals and isinstance(vals[0],CollectionValue):
        return 1+len(vals[0].items)*max(1,len(vals[0].items).bit_length()) if op.startswith('put__') else 1+len(vals[0].items)
    return 0
