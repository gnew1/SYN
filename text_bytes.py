"""Bounded text and byte semantics, no external effects."""
import hashlib
import re
TEXT_LIMIT=16384
BYTE_LIMIT=16384
TEXT_LIST_LIMIT=262144
def bounded_text(s):
    if type(s) is not str:raise ValueError('expected text')
    if len(s)>TEXT_LIMIT or len(s.encode('utf-8','strict'))>TEXT_LIMIT:raise ValueError('UTF-8 text limit')
    return s
def bounded_bytes(b):
    if type(b) is not bytes or len(b)>BYTE_LIMIT:raise ValueError('byte limit')
    return b
def is_hex(s):return re.fullmatch(r'[0-9a-f]*',s) is not None
def decode_hex(s):
    if type(s) is not str or len(s)>2*BYTE_LIMIT or len(s)%2 or not is_hex(s):raise ValueError('expected bounded even lowercase hex')
    return bytes.fromhex(s)
def text_value_type(x,path,fail):
    try:
        if type(x) is str:bounded_text(x);return 'Text'
        if type(x) is bytes:bounded_bytes(x);return 'Bytes'
        if getattr(x,'type',None)=='ListText':
            if len(x.items)>256 or sum(len(bounded_text(s).encode('utf-8')) for s in x.items)>TEXT_LIST_LIMIT:raise ValueError('text collection limit')
            return 'ListText'
    except ValueError as e:fail('E_VALUE',path,str(e))
    return None
def decode_text_value(x,t,path,fail):
    try:return bounded_text(x) if t=='Text' else decode_hex(x)
    except ValueError as e:fail('E_VALUE',path,str(e))
def slice_checked(s,a,b):
    if not 0<=a<=b<=len(s):raise ValueError('invalid slice bounds')
    return s[a:b]
def text_ops(Vector):
    def get_text(xs,i):
        if not 0<=i<len(xs.items):raise ValueError('index out of range')
        return xs.items[i]
    def push_text(xs,s):
        if len(xs.items)>=256:raise ValueError('list limit')
        return Vector('ListText',xs.items+(s,))
    return {
        "len_text":(("Text",),"Int",len),
        "utf8_len":(("Text",),"Int",lambda s:len(s.encode('utf-8'))),
        "eq_text":(("Text","Text"),"Bool",lambda a,b:a==b),
        "lt_text":(("Text","Text"),"Bool",lambda a,b:a<b),
        "concat_text":(("Text","Text"),"Text",lambda a,b:bounded_text(a+b)),
        "slice_text":(("Text","Int","Int"),"Text",slice_checked),
        "contains_text":(("Text","Text"),"Bool",lambda a,b:b in a),
        "starts_text":(("Text","Text"),"Bool",lambda a,b:a.startswith(b)),
        "ends_text":(("Text","Text"),"Bool",lambda a,b:a.endswith(b)),
        "ascii_id":(("Text",),"Bool",lambda s:re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',s) is not None),
        "hex64":(("Text",),"Bool",lambda s:len(s)==64 and is_hex(s)),
        "utf8_encode":(("Text",),"Bytes",lambda s:s.encode('utf-8')),
        "utf8_decode":(("Bytes",),"Text",lambda b:b.decode('utf-8','strict')),
        "hex_encode":(("Bytes",),"Text",lambda b:bounded_text(b.hex())),
        "hex_decode":(("Text",),"Bytes",decode_hex),
        "len_bytes":(("Bytes",),"Int",len),
        "eq_bytes":(("Bytes","Bytes"),"Bool",lambda a,b:a==b),
        "concat_bytes":(("Bytes","Bytes"),"Bytes",lambda a,b:bounded_bytes(a+b)),
        "slice_bytes":(("Bytes","Int","Int"),"Bytes",slice_checked),
        "sha256_bytes":(("Bytes",),"Bytes",lambda b:hashlib.sha256(b).digest()),
        "len_list_text":(("ListText",),"Int",lambda xs:len(xs.items)),
        "get_text":(("ListText","Int"),"Text",get_text),
        "push_text":(("ListText","Text"),"ListText",push_text),
        "unique_text":(("ListText",),"ListText",lambda xs:Vector('ListText',dict.fromkeys(xs.items))),
        "sort_text":(("ListText",),"ListText",lambda xs:Vector('ListText',sorted(xs.items))),
        "contains_list_text":(("ListText","Text"),"Bool",lambda xs,s:s in xs.items),
    }
TEXT_OPS=frozenset(["len_text","utf8_len","eq_text","lt_text","concat_text","slice_text","contains_text","starts_text","ends_text","ascii_id","hex64","utf8_encode","utf8_decode","hex_encode","hex_decode","len_bytes","eq_bytes","concat_bytes","slice_bytes","sha256_bytes","len_list_text","get_text","push_text","unique_text","sort_text","contains_list_text"])
def text_fuel(op,vals):
    if op not in TEXT_OPS:return 0
    n=0
    for v in vals:
        if type(v) is str:n+=4*len(v)
        elif type(v) is bytes:n+=len(v)
        elif getattr(v,'type',None)=='ListText':n+=sum(1+4*len(s) for s in v.items)
    if op=='sort_text':n*=max(1,len(vals[0].items).bit_length()+1)
    return 1+n
