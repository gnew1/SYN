"""Shared pure data semantics; also embedded verbatim by the standalone compiler."""
from collections import namedtuple
from standard_library import library_ops, library_fuel
from text_bytes import text_ops, text_fuel, text_value_type, decode_text_value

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
    return library_fuel(op,vals)+text_fuel(op,vals)

def extension_ops(Vector):
    return {
        "pair_int":(("Int","Int"),"PairInt",lambda a,b: PairInt(a,b)),
        "first_int":(("PairInt",),"Int",lambda p:p.first),
        "second_int":(("PairInt",),"Int",lambda p:p.second),
        "none_int":((),"OptionInt",lambda:Option('OptionInt',False,None)),
        "some_int":(("Int",),"OptionInt",lambda x:Option('OptionInt',True,x)),
        "has_int":(("OptionInt",),"Bool",lambda x:x.present),
        "unwrap_int":(("OptionInt",),"Int",unwrap),
        "default_int":(("OptionInt","Int"),"Int",lambda x,d:x.item if x.present else d),
        "none_bool":((),"OptionBool",lambda:Option('OptionBool',False,None)),
        "some_bool":(("Bool",),"OptionBool",lambda x:Option('OptionBool',True,x)),
        "has_bool":(("OptionBool",),"Bool",lambda x:x.present),
        "unwrap_bool":(("OptionBool",),"Bool",unwrap),
        "default_bool":(("OptionBool","Bool"),"Bool",lambda x,d:x.item if x.present else d),
        "sum_int":(("ListInt",),"Int",lambda xs:sum(xs.items)),
        "sort_int":(("ListInt",),"ListInt",lambda xs:Vector('ListInt',sorted(xs.items))),
        "unique_int":(("ListInt",),"ListInt",lambda xs:Vector('ListInt',dict.fromkeys(xs.items))),
        "reverse_int":(("ListInt",),"ListInt",lambda xs:Vector('ListInt',reversed(xs.items))),
        "count_int":(("ListInt","Int"),"Int",lambda xs,x:xs.items.count(x)),
        "index_int":(("ListInt","Int"),"OptionInt",index_int),
        "min_int":(("ListInt",),"OptionInt",lambda xs:Option('OptionInt',bool(xs.items),min(xs.items) if xs.items else None)),
        "max_int":(("ListInt",),"OptionInt",lambda xs:Option('OptionInt',bool(xs.items),max(xs.items) if xs.items else None)),
        "all_bool":(("ListBool",),"Bool",lambda xs:all(xs.items)),
        "any_bool":(("ListBool",),"Bool",lambda xs:any(xs.items)),
        **library_ops(Vector,Option),
        **text_ops(Vector),
    }
