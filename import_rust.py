"""Fail-closed importer of a small Rust expression/function subset (checked arithmetic)."""
import hashlib
import re
import module
import syn

TOKEN=re.compile(r'[ \t\r\n]+|//[^\n]*|->|&&|\|\||==|!=|<=|>=|[0-9]+(?:u64|i64)?|[A-Za-z_][A-Za-z_0-9]*|[(){}:;,=!+\-*/%<>]',re.ASCII)
NUMBER=re.compile(r'(0|[1-9][0-9]*)(u64|i64)?',re.ASCII)
TYPES={'u64':'Int','i64':'Int','bool':'Bool'}
BOUNDS={'u64':(0,(1<<64)-1),'i64':(-(1<<63),(1<<63)-1)}
PREC={'||':1,'&&':2,'==':3,'!=':3,'<':3,'<=':3,'>':3,'>=':3,'+':4,'-':4,'*':5,'/':5,'%':5}
RESERVED=set('as async await break const continue crate dyn else enum extern false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while yield abstract become box do final macro override priv typeof unsized virtual try union u64 i64 bool result'.split())

def err(detail,offset=0):
    syn.fail('E_IMPORT_RUST',str(offset),detail,offset=offset)
def tokenize(source):
    if not isinstance(source,str) or len(source.encode('utf-8'))>syn.MAX_BYTES:err('source size limit')
    out=[];i=0
    while i<len(source):
        m=TOKEN.match(source,i)
        if not m:err('unsupported Rust token',i)
        s=m.group()
        if not s.isspace() and not s.startswith('//'):
            out.append((s,i))
            if len(out)>65536:err('token limit',i)
        i=m.end()
    out.append(('<eof>',len(source)));return out

class Parser:
    def __init__(self,s):
        self.tokens=tokenize(s);self.i=0;self.source=s;self.depth=0
    def peek(self):return self.tokens[self.i][0]
    def offset(self):return self.tokens[self.i][1]
    def take(self):
        t=self.peek()
        if t=='<eof>':err('unexpected end of source',self.offset())
        self.i+=1;return t
    def accept(self,t):
        if self.peek()==t:self.i+=1;return True
        return False
    def expect(self,t):
        if not self.accept(t):err('expected '+t,self.offset())
    def ident(self):
        pos=self.offset();s=self.take()
        if not module.name(s) or s in RESERVED or s.startswith('__syn_rust_'):err('unsupported or reserved identifier',pos)
        return s
    def typ(self):
        pos=self.offset();s=self.take()
        if s not in TYPES:err('expected u64, i64 or bool',pos)
        return s
    def enter(self):
        self.depth+=1
        if self.depth>48:err('source nesting limit',self.offset())
    def block(self,allow_return=False):
        self.enter();self.expect('{');rows=[]
        while self.accept('let'):
            n=self.ident();self.expect(':');t=self.typ();self.expect('=')
            v=self.expr();self.expect(';');rows.append((n,t,v))
            if len(rows)>32:err('too many local bindings',self.offset())
        returned=self.accept('return')
        if returned and not allow_return:err('nested return is not supported',self.offset())
        tail=self.expr()
        if returned:self.expect(';')
        self.expect('}');self.depth-=1
        return ('block',rows,tail)
    def expr(self,min_prec=1):
        self.enter()
        pos=self.offset();tok=self.peek()
        if self.accept('if'):
            cond=self.expr();yes=self.block();self.expect('else');no=self.block();left=('if',cond,yes,no)
        elif tok in ('!','-'):
            self.take();left=('unary',tok,self.expr(6))
        elif self.accept('('):
            left=self.expr();self.expect(')')
        elif tok in ('true','false'):
            self.take();left=('bool',tok=='true')
        elif NUMBER.fullmatch(tok):
            self.take();m=NUMBER.fullmatch(tok)
            if len(m[1])>20:err('integer literal too large',pos)
            left=('num',int(m[1]),m[2])
        else:
            n=self.ident()
            if self.accept('('):
                args=[]
                if not self.accept(')'):
                    while True:
                        args.append(self.expr())
                        if self.accept(')'):break
                        self.expect(',')
                left=('call',n,args)
            else:left=('var',n)
        comparison=False
        while PREC.get(self.peek(),0)>=min_prec:
            op=self.take()
            if PREC[op]==3:
                if comparison:err('chained comparison is not supported',self.offset())
                comparison=True
            right=self.expr(PREC[op]+1);left=('bin',op,left,right)
        self.depth-=1;return left
    def parse(self):
        fs={};locations={}
        while self.peek()!='<eof>':
            pos=self.offset();self.accept('pub');self.expect('fn');n=self.ident()
            if n in fs:err('duplicate function',pos)
            self.expect('(');params=[]
            if not self.accept(')'):
                while True:
                    k=self.ident();self.expect(':');params.append([k,self.typ()])
                    if self.accept(')'):break
                    self.expect(',')
            self.expect('->');ret=self.typ();body=self.block(allow_return=True)
            fs[n]=(params,ret,body);locations[n]={'offset':pos,'line':self.source.count('\n',0,pos)+1}
            if len(fs)>100:err('function limit',pos)
        return fs,locations

def C(x):return ['const',x]
def V(n):return ['var',n]
def O(n,*a):return ['op',n,*a]
def F(n,*a):return ['call',n,*a]
def bounds(t,e):
    lo,hi=BOUNDS[t]
    return O('and',O('le_int',C(lo),e),O('le_int',e,C(hi)))
def checked(t,e):return F('__syn_rust_check_'+t,e)
def helpers():
    fs={}
    for t in BOUNDS:
        fs['__syn_rust_check_'+t]={'params':[['x','Int']],'returns':'Int','body':['assert',bounds(t,V('x')),V('x')]}
    a,b=V('a'),V('b');q=V('q')
    absq=O('div',O('abs_int',a),O('abs_int',b))
    signed=['if',O('xor_bool',O('lt',a,C(0)),O('lt',b,C(0))),O('sub',C(0),absq),absq]
    fs['__syn_rust_div_i64']={'params':[['a','Int'],['b','Int']],'returns':'Int','body':checked('i64',signed)}
    fs['__syn_rust_mod_i64']={'params':[['a','Int'],['b','Int']],'returns':'Int','body':['let','q',F('__syn_rust_div_i64',a,b),O('sub',a,O('mul',q,b))]}
    return fs

class Lower:
    def __init__(self,fs):self.fs=fs
    def hint(self,e,env):
        k=e[0]
        if k=='num':return e[2]
        if k=='bool':return 'bool'
        if k=='var':return env.get(e[1])
        if k=='call':return self.fs[e[1]][1] if e[1] in self.fs else None
        if k=='unary':return 'bool' if e[1]=='!' else self.hint(e[2],env)
        if k=='bin':
            return 'bool' if e[1] in ('&&','||','==','!=','<','<=','>','>=') else self.hint(e[2],env) or self.hint(e[3],env)
        return None
    def lower(self,e,env,want=None):
        k=e[0];t=None
        if k=='num':
            t=e[2] or want
            if t not in BOUNDS:err('integer literal needs a supported inferred or explicit type')
            if not BOUNDS[t][0]<=e[1]<=BOUNDS[t][1]:err('literal outside '+t)
            v=C(e[1])
        elif k=='bool':t='bool';v=C(e[1])
        elif k=='var':
            if e[1] not in env:err('unknown variable '+e[1])
            t=env[e[1]];v=V(e[1])
        elif k=='call':
            if e[1] not in self.fs:err('unknown or external function '+e[1])
            params,t,_=self.fs[e[1]]
            if len(params)!=len(e[2]):err('wrong call arity')
            v=F(e[1],*[self.lower(x,env,pt)[0] for x,(_,pt) in zip(e[2],params)])
        elif k=='unary':
            op,x=e[1:]
            if op=='!':t='bool';v=O('not',self.lower(x,env,'bool')[0])
            else:
                t='i64'
                if x[0]=='num' and x[2] in (None,'i64') and x[1]==1<<63:v=C(-(1<<63))
                else:v=checked(t,O('sub',C(0),self.lower(x,env,t)[0]))
        elif k=='if':
            c=self.lower(e[1],env,'bool')[0]
            a,t=self.lower(e[2],env,want);b,_=self.lower(e[3],env,t)
            v=['if',c,a,b]
        elif k=='block':
            scope=dict(env);rows=[]
            for n,typ,x in e[1]:
                if n in scope or n in self.fs:err('shadowing is unsupported')
                val,_=self.lower(x,scope,typ);rows.append((n,val));scope[n]=typ
            v,t=self.lower(e[2],scope,want)
            for n,val in reversed(rows):v=['let',n,val,v]
        elif k=='bin':
            op,a,b=e[1:]
            if op in ('&&','||'):
                t='bool';x=self.lower(a,env,t)[0];y=self.lower(b,env,t)[0]
                v=['if',x,y,C(False)] if op=='&&' else ['if',x,C(True),y]
            elif op in ('==','!=','<','<=','>','>='):
                hint=self.hint(a,env) or self.hint(b,env)
                x,typ=self.lower(a,env,hint);y,_=self.lower(b,env,typ);t='bool'
                if op in ('==','!='):
                    v=O('eq_bool' if typ=='bool' else 'eq',x,y)
                    if op=='!=':v=O('not',v)
                else:
                    if typ not in BOUNDS:err('ordered comparison requires integer')
                    v=O('lt' if op in ('<','>=') else 'le_int',x,y)
                    if op in ('>','>='):v=O('not',v)
            else:
                t=want or self.hint(a,env) or self.hint(b,env)
                if t not in BOUNDS:err('arithmetic requires u64 or i64')
                x=self.lower(a,env,t)[0];y=self.lower(b,env,t)[0]
                if t=='i64' and op in ('/','%'):v=F('__syn_rust_div_i64' if op=='/' else '__syn_rust_mod_i64',x,y)
                else:v=checked(t,O({'+':'add','-':'sub','*':'mul','/':'div','%':'mod'}[op],x,y))
        else:err('unsupported AST node')
        if want is not None and t!=want:err('type mismatch: expected '+want+', received '+str(t))
        return v,t

def translate(source,entry='main'):
    try:
        fs,locations=Parser(source).parse();lower=Lower(fs)
        if entry not in fs:err('entry function not found')
        out=helpers()
        for n,(params,ret,body) in fs.items():
            env={}
            for k,t in params:
                if k in env or k in fs:err('duplicate parameter or shadowed function',locations[n]['offset'])
                env[k]=t
            try:v,_=lower.lower(body,env,ret)
            except syn.SynError as e:
                if e.diagnostic['code']=='E_IMPORT_RUST':e.diagnostic['function']=n
                raise
            f={'params':[[k,TYPES[t]] for k,t in params],'returns':TYPES[ret],'body':v}
            req=[bounds(t,V(k)) for k,t in params if t in BOUNDS]
            if req:f['requires']=req
            out[n]=f
        # Keep only helpers reachable by imported functions, not unrelated source.
        used=set()
        def visit(e):
            if isinstance(e,list):
                if e and e[0]=='call' and e[1].startswith('__syn_rust_') and e[1] not in used:
                    used.add(e[1]);visit(out[e[1]]['body'])
                for x in e[1:]:visit(x)
        for n in fs:visit(out[n]['body'])
        out={n:v for n,v in out.items() if n in fs or n in used}
        p={'syn':'0.2','functions':out,'entry':entry}
        module.validate(p)
        return p,{'source_sha256':hashlib.sha256(source.encode('utf-8')).hexdigest(),'functions':locations,'profile':'rust-pure-checked-v1'}
    except RecursionError:err('source or expression depth exceeded')
