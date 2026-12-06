"""Shared pure data semantics; also embedded verbatim by the standalone compiler."""
from collections import namedtuple

PairInt = namedtuple('PairInt','first second')
Option = namedtuple('Option','type present item')
COMPOSITE_TYPES=frozenset(('PairInt','OptionInt','OptionBool'))

def composite_type(x):
    if isinstance(x,PairInt): return 'PairInt'
    if isinstance(x,Option): return x.type
    return None

def decode_composite(x,t,path,decode,fail):
    if t=='PairInt':
        if not isinstance(x,dict) or set(x)!={'first','second'}:
            fail('E_VALUE',path,'expected pair with first and second',expected=t)
        return PairInt(decode(x['first'],'Int',path),decode(x['second'],'Int',path))
    if not isinstance(x,dict):
        fail('E_VALUE',path,'expected tagged option',expected=t)
    if x.get('tag')=='none' and set(x)=={'tag'}: return Option(t,False,None)
    if x.get('tag')=='some' and set(x)=={'tag','value'}:
        return Option(t,True,decode(x['value'],t[6:],path))
    fail('E_VALUE',path,'expected exactly none or some with value',expected=t)

def external_composite(x):
    if isinstance(x,PairInt): return {'first':x.first,'second':x.second}
    if isinstance(x,Option): return {'tag':'some','value':x.item} if x.present else {'tag':'none'}
    return x

def unwrap(x):
    if not x.present: raise ValueError('absent option')
    return x.item

def index_int(xs,x):
    try: i=xs.items.index(x)
    except ValueError: return Option('OptionInt',False,None)
    return Option('OptionInt',True,i)

def extra_fuel(op,vals):
    # Conservative deterministic abstract work charge, independent of host timing.
    if op in ('push_int','push_bool'): return len(vals[0].items)+1
    if op=='sort_int':
        n=len(vals[0].items)
        return n*(max(1,n.bit_length())+1)
    if op in ('sum_int','unique_int','reverse_int','count_int','index_int','min_int','max_int','all_bool','any_bool'):
        return len(vals[0].items)
    return 0

def extension_ops(Vector):
    return {
        "pair_int":(("Int","Int"),"PairInt",constant),
        "first_int":(("PairInt",),"Int",constant),
        "second_int":(("PairInt",),"Int",constant),
        "none_int":((),"OptionInt",constant),
        "some_int":(("Int",),"OptionInt",constant),
        "has_int":(("OptionInt",),"Bool",constant),
        "unwrap_int":(("OptionInt",),"Int",constant),
        "default_int":(("OptionInt","Int"),"Int",constant),
        "none_bool":((),"OptionBool",constant),
        "some_bool":(("Bool",),"OptionBool",constant),
        "has_bool":(("OptionBool",),"Bool",constant),
        "unwrap_bool":(("OptionBool",),"Bool",constant),
        "default_bool":(("OptionBool","Bool"),"Bool",constant),
        "sum_int":(("ListInt",),"Int",O(n)),
        "sort_int":(("ListInt",),"ListInt",O(n log n) worst-case comparisons),
        "unique_int":(("ListInt",),"ListInt",expected O(n); bounded n),
        "reverse_int":(("ListInt",),"ListInt",O(n)),
        "count_int":(("ListInt","Int"),"Int",O(n)),
        "index_int":(("ListInt","Int"),"OptionInt",O(n)),
        "min_int":(("ListInt",),"OptionInt",O(n)),
        "max_int":(("ListInt",),"OptionInt",O(n)),
        "all_bool":(("ListBool",),"Bool",O(n) upper bound),
        "any_bool":(("ListBool",),"Bool",O(n) upper bound),
    }
