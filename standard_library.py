"""SYN standard library: bounded pure operations, shared by interpreter and compiler."""
import math
import bisect
from itertools import accumulate

LIB_MAX=(1<<256)-1
def lib_require(ok,detail):
    if not ok:raise ValueError(detail)
def clamp(x,lo,hi):
    lib_require(lo<=hi,'invalid clamp interval')
    return min(max(x,lo),hi)
def bounded_pow(x,n):
    lib_require(0<=n<=256,'exponent must be 0..256')
    return pow(x,n)
def bounded_factorial(n):
    lib_require(0<=n<=256,'factorial argument must be 0..256')
    return math.factorial(n)
def bounded_choose(n,k):
    lib_require(0<=k<=n<=256,'require 0 <= k <= n <= 256')
    return math.comb(n,k)
def bounded_powmod(a,n,m):
    lib_require(n>=0 and m>0,'nonnegative exponent and positive modulus required')
    return pow(a,n,m)
def is_sorted(xs):
    return all(a<=b for a,b in zip(xs,xs[1:]))
def dot(a,b):
    lib_require(len(a.items)==len(b.items),'equal vector lengths required')
    return sum(x*y for x,y in zip(a.items,b.items))
def variance_floor(xs):
    n=len(xs.items)
    lib_require(n>0,'nonempty list required')
    return (n*sum(x*x for x in xs.items)-sum(xs.items)**2)//(n*n)
def span(xs):
    lib_require(bool(xs.items),'nonempty list required')
    return max(xs.items)-min(xs.items)

def library_ops(Vector,Option):
    def vec(t,items):
        items=tuple(items)
        lib_require(len(items)<=256,'list limit')
        return Vector(t,items)
    def opt(x):return Option('OptionInt',x is not None,x)
    def range_int(a,b):
        lib_require(0<=b-a<=256,'range length must be 0..256')
        return vec('ListInt',range(a,b))
    def repeat_int(x,n):
        lib_require(0<=n<=256,'repeat length must be 0..256')
        return vec('ListInt',(x,)*n)
    def concat_int(a,b):return vec('ListInt',a.items+b.items)
    def concat_bool(a,b):return vec('ListBool',a.items+b.items)
    def slice_int(xs,a,b):
        lib_require(0<=a<=b<=len(xs.items),'invalid slice bounds')
        return vec('ListInt',xs.items[a:b])
    def union_int(a,b):return vec('ListInt',dict.fromkeys(a.items+b.items))
    def intersect_int(a,b):
        s=set(b.items);return vec('ListInt',(x for x in dict.fromkeys(a.items) if x in s))
    def difference_int(a,b):
        s=set(b.items);return vec('ListInt',(x for x in dict.fromkeys(a.items) if x not in s))
    def binary_index(xs,x):
        lib_require(is_sorted(xs.items),'sorted input required')
        i=bisect.bisect_left(xs.items,x)
        return opt(i if i<len(xs.items) and xs.items[i]==x else None)
    def prefix_sum(xs):
        a=tuple(accumulate(xs.items))
        lib_require(all(abs(x)<=LIB_MAX for x in a),'prefix overflow')
        return vec('ListInt',a)
    def mean_floor(xs):return opt(sum(xs.items)//len(xs.items) if xs.items else None)
    def median_floor(xs):
        a=sorted(xs.items);n=len(a)
        return opt((a[(n-1)//2]+a[n//2])//2 if n else None)
    def not_list(xs):return vec('ListBool',(not x for x in xs.items))
    return {
        "abs_int":(("Int",),"Int",abs),
        "sign_int":(("Int",),"Int",lambda x:(x>0)-(x<0)),
        "min2_int":(("Int","Int"),"Int",min),
        "max2_int":(("Int","Int"),"Int",max),
        "clamp_int":(("Int","Int","Int"),"Int",clamp),
        "gcd_int":(("Int","Int"),"Int",math.gcd),
        "lcm_int":(("Int","Int"),"Int",math.lcm),
        "isqrt_int":(("Int",),"Int",math.isqrt),
        "pow_int":(("Int","Int"),"Int",bounded_pow),
        "factorial_int":(("Int",),"Int",bounded_factorial),
        "choose_int":(("Int","Int"),"Int",bounded_choose),
        "powmod_int":(("Int","Int","Int"),"Int",bounded_powmod),
        "even_int":(("Int",),"Bool",lambda x:x%2==0),
        "le_int":(("Int","Int"),"Bool",lambda a,b:a<=b),
        "xor_bool":(("Bool","Bool"),"Bool",lambda a,b:a!=b),
        "implies_bool":(("Bool","Bool"),"Bool",lambda a,b:not a or b),
        "eq_bool":(("Bool","Bool"),"Bool",lambda a,b:a==b),
        "range_int":(("Int","Int"),"ListInt",range_int),
        "repeat_int":(("Int","Int"),"ListInt",repeat_int),
        "concat_int":(("ListInt","ListInt"),"ListInt",concat_int),
        "slice_int":(("ListInt","Int","Int"),"ListInt",slice_int),
        "contains_int":(("ListInt","Int"),"Bool",lambda xs,x:x in xs.items),
        "equal_list_int":(("ListInt","ListInt"),"Bool",lambda a,b:a.items==b.items),
        "union_int":(("ListInt","ListInt"),"ListInt",union_int),
        "intersect_int":(("ListInt","ListInt"),"ListInt",intersect_int),
        "difference_int":(("ListInt","ListInt"),"ListInt",difference_int),
        "subset_int":(("ListInt","ListInt"),"Bool",lambda a,b:set(a.items)<=set(b.items)),
        "sorted_int":(("ListInt",),"Bool",lambda xs:is_sorted(xs.items)),
        "binary_index_int":(("ListInt","Int"),"OptionInt",binary_index),
        "prefix_sum_int":(("ListInt",),"ListInt",prefix_sum),
        "dot_int":(("ListInt","ListInt"),"Int",dot),
        "sum_squares_int":(("ListInt",),"Int",lambda xs:sum(x*x for x in xs.items)),
        "mean_floor_int":(("ListInt",),"OptionInt",mean_floor),
        "median_floor_int":(("ListInt",),"OptionInt",median_floor),
        "variance_floor_int":(("ListInt",),"Int",variance_floor),
        "span_int":(("ListInt",),"Int",span),
        "count_true":(("ListBool",),"Int",lambda xs:sum(xs.items)),
        "concat_bool":(("ListBool","ListBool"),"ListBool",concat_bool),
        "not_list_bool":(("ListBool",),"ListBool",not_list),
        "equal_list_bool":(("ListBool","ListBool"),"Bool",lambda a,b:a.items==b.items),
    }

LIB_FUEL={"abs_int":"0","sign_int":"0","min2_int":"0","max2_int":"0","clamp_int":"0","gcd_int":"512","lcm_int":"512","isqrt_int":"256","pow_int":"512","factorial_int":"256","choose_int":"256","powmod_int":"1024","even_int":"0","le_int":"0","xor_bool":"0","implies_bool":"0","eq_bool":"0","range_int":"range","repeat_int":"repeat","concat_int":"both","slice_int":"n","contains_int":"n","equal_list_int":"both","union_int":"both","intersect_int":"both","difference_int":"both","subset_int":"both","sorted_int":"n","binary_index_int":"search","prefix_sum_int":"n","dot_int":"both","sum_squares_int":"n","mean_floor_int":"n","median_floor_int":"sort","variance_floor_int":"n","span_int":"n","count_true":"n","concat_bool":"both","not_list_bool":"n","equal_list_bool":"both"}

def library_fuel(op,vals):
    rule=LIB_FUEL.get(op,'0')
    if rule=='n':return len(vals[0].items)
    if rule=='both':return len(vals[0].items)+len(vals[1].items)
    if rule=='sort':
        n=len(vals[0].items);return n*(max(1,n.bit_length())+1)
    if rule=='search':
        n=len(vals[0].items);return n+max(1,n.bit_length())
    if rule=='range':return min(256,max(0,vals[1]-vals[0]))
    if rule=='repeat':return min(256,max(0,vals[1]))
    return int(rule)
