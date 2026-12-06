"""Strict AST-only import of a typed, pure subset of Python. Never executes source."""
import ast
import module
import syn

BIN={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul',ast.FloorDiv:'div',ast.Mod:'mod'}
RESERVED={'sum','len','result','int','bool','list'}
def reject(n,msg):
    syn.fail('E_IMPORT',str(getattr(n,'lineno',0)),msg,syntax=type(n).__name__,column=getattr(n,'col_offset',0))
def annotation(n):
    if isinstance(n,ast.Name) and n.id in ('int','bool'):return {'int':'Int','bool':'Bool'}[n.id]
    if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id=='list' and isinstance(n.slice,ast.Name) and n.slice.id in ('int','bool'):
        return 'ListInt' if n.slice.id=='int' else 'ListBool'
    reject(n,'annotation must be int, bool, list[int] or list[bool]')
def ident(n,where,forbidden):
    if not module.name(n) or n in forbidden:reject(where,'invalid or shadowed name')
    return n

class Translator:
    def __init__(self,functions,sigs):
        self.functions=functions;self.sigs=sigs
        self.checker=module.Checker(sigs)
    def type_of(self,e,env,n):
        return self.checker.expr(e,env,'python/'+str(getattr(n,'lineno',0)))
    def expr(self,n,env):
        if isinstance(n,ast.Constant) and type(n.value) in (int,bool):
            return ['const',n.value]
        if isinstance(n,ast.Name) and n.id in env:return ['var',n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in BIN:
            return ['op',BIN[type(n.op)],self.expr(n.left,env),self.expr(n.right,env)]
        if isinstance(n,ast.UnaryOp):
            if isinstance(n.op,ast.Not):return ['op','not',self.expr(n.operand,env)]
            if isinstance(n.op,ast.USub):
                if isinstance(n.operand,ast.Constant) and type(n.operand.value) is int:return ['const',-n.operand.value]
                return ['op','sub',['const',0],self.expr(n.operand,env)]
        if isinstance(n,ast.Compare) and len(n.ops)==1:
            a,b=self.expr(n.left,env),self.expr(n.comparators[0],env);op=n.ops[0]
            if isinstance(op,ast.Lt):return ['op','lt',a,b]
            if isinstance(op,ast.GtE):return ['op','not',['op','lt',a,b]]
            if isinstance(op,ast.Eq):return ['op','eq',a,b]
            if isinstance(op,ast.NotEq):return ['op','not',['op','eq',a,b]]
            # No operand reordering: preserve order of failures on supported forms.
            reject(n,'supported comparisons are <, >=, ==, != on integers')
        if isinstance(n,ast.BoolOp) and isinstance(n.op,(ast.And,ast.Or)):
            vals=[self.expr(v,env) for v in n.values]
            for e in vals:module.need(self.type_of(e,env,n),'Bool','python/'+str(n.lineno))
            result=vals[-1]
            for e in reversed(vals[:-1]):
                result=['if',e,result,['const',False]] if isinstance(n.op,ast.And) else ['if',e,['const',True],result]
            return result
        if isinstance(n,ast.IfExp):
            return ['if',self.expr(n.test,env),self.expr(n.body,env),self.expr(n.orelse,env)]
        if isinstance(n,ast.List):
            if not n.elts:reject(n,'empty literal has no inferred element type')
            vals=[self.expr(x,env) for x in n.elts]
            t=self.type_of(vals[0],env,n)
            if t not in ('Int','Bool'):reject(n,'only scalar list literals')
            return ['list',t,*vals]
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and not n.keywords:
            name=n.func.id
            args=[self.expr(x,env) for x in n.args]
            if name in self.functions:return ['call',name,*args]
            if name=='sum' and len(args)==1:return ['op','sum_int',*args]
            if name=='len' and len(args)==1:
                t=self.type_of(args[0],env,n)
                if t in ('ListInt','ListBool'):return ['op','len_int' if t=='ListInt' else 'len_bool',*args]
        reject(n,'unsupported expression in pure Python subset')
    def block(self,body,env):
        if not body:reject(None,'every path must return a value')
        n=body[0];rest=body[1:]
        if isinstance(n,ast.Return) and n.value is not None and not rest:
            return self.expr(n.value,env)
        if isinstance(n,ast.If) and not rest and n.orelse:
            return ['if',self.expr(n.test,env),self.block(n.body,dict(env)),self.block(n.orelse,dict(env))]
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            name=ident(n.targets[0].id,n,set(env)|set(self.functions)|RESERVED)
            e=self.expr(n.value,env);t=self.type_of(e,env,n)
            return ['let',name,e,self.block(rest,{**env,name:t})]
        reject(n,'expected immutable assignment, terminal if/else or terminal return')

def translate(source,entry='main'):
    if not isinstance(source,str) or len(source.encode('utf-8'))>syn.MAX_BYTES:
        syn.fail('E_SIZE',None,'Python source exceeds size limit')
    try: tree=ast.parse(source,mode='exec')
    except (SyntaxError,ValueError,RecursionError) as e:
        syn.fail('E_IMPORT',str(getattr(e,'lineno',0)),str(e))
    if sum(1 for _ in ast.walk(tree))>module.MAX_EXPR:
        syn.fail('E_SIZE',None,'Python AST exceeds node limit')
    fs={};defs={}
    for n in tree.body:
        if not isinstance(n,ast.FunctionDef) or n.decorator_list or getattr(n,'type_params',[]):
            reject(n,'only undecorated synchronous function definitions')
        name=ident(n.name,n,set(fs)|RESERVED)
        a=n.args
        if a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or a.kw_defaults:
            reject(n,'only annotated positional-or-keyword parameters without defaults')
        params=[[x.arg,annotation(x.annotation)] for x in a.args]
        fs[name]={'params':params,'returns':annotation(n.returns)}
        defs[name]=n
    sigs={n:module.signature(f['params'],f['returns']) for n,f in fs.items()}
    for n,f in fs.items():
        env={}
        for k,t in f['params']:
            ident(k,defs[n],set(env)|set(fs)|RESERVED);env[k]=t
        f['body']=Translator(fs,sigs).block(defs[n].body,env)
    p={'syn':'0.2','functions':fs,'entry':entry}
    module.validate(p);return p
