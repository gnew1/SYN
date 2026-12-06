"""SYN-MT 0.2: bounded prefix syntax for executable SYN modules."""
import json
import re
import syn
import module

TOKEN=re.compile(r'"(?:[^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*"|[ \t\r\n]+|[()]|[A-Za-z_][A-Za-z_0-9]{0,63}|-?(?:0|[1-9][0-9]{0,77})',re.ASCII)
INT=re.compile(r'-?(?:0|[1-9][0-9]{0,77})',re.ASCII)
MAX_TOKENS=65536
MAX_NEST=64

def parse_tree(src):
    if not isinstance(src,str) or len(src.encode('utf-8'))>syn.MAX_BYTES:
        syn.fail('E_SIZE',None,'module source too large')
    stack=[];roots=[];i=0;count=0;last=None
    while i<len(src):
        m=TOKEN.match(src,i)
        if not m: syn.fail('E_PARSE',None,'invalid token',offset=i)
        tok=m.group();i=m.end()
        if tok[0] in ' \t\r\n':
            last=None;continue
        count+=1
        if count>MAX_TOKENS:syn.fail('E_SIZE',None,'too many tokens')
        if tok=='(':
            if len(stack)>=MAX_NEST:syn.fail('E_DEPTH',None,'source nesting limit')
            group=[]
            (stack[-1] if stack else roots).append(group);stack.append(group)
        elif tok==')':
            if not stack:syn.fail('E_PARSE',None,'unmatched close parenthesis')
            stack.pop()
        else:
            if last=='atom':syn.fail('E_PARSE',None,'missing separator between atoms',offset=m.start())
            (stack[-1] if stack else roots).append(tok)
        last='atom' if tok not in ('(',')') else tok
    if stack or len(roots)!=1 or not isinstance(roots[0],list):
        syn.fail('E_PARSE',None,'expected one balanced module expression')
    return roots[0]

def atom(x,path):
    if not isinstance(x,str):syn.fail('E_PARSE',path,'expected atom')
    return x
def expression(x,path='expr'):
    if isinstance(x,str):
        if x.startswith('"'):return ['const',json.loads(x)]
        if x in ('true','false'):return ['const',x=='true']
        if INT.fullmatch(x):return ['const',int(x)]
        if module.name(x):return ['var',x]
        syn.fail('E_PARSE',path,'invalid atom')
    if not isinstance(x,list) or not x or not isinstance(x[0],str):
        syn.fail('E_PARSE',path,'expected nonempty expression')
    op,*args=x
    def arity(n):
        if len(args)!=n:syn.fail('E_ARITY',path,'wrong source arity',expected=n)
    def ex(i):return expression(args[i],path+'/'+str(i+1))
    if op in ('var','hole'):
        arity(1);return [op,atom(args[0],path)]
    if op in ('if','assert'):
        arity(3 if op=='if' else 2);return [op,*[ex(i) for i in range(len(args))]]
    if op in ('let','while'):
        arity(3 if op=='let' else 4)
        return [op,atom(args[0],path),*[ex(i) for i in range(1,len(args))]]
    if op in ('call','list','map','filter','fold'):
        if not args:syn.fail('E_ARITY',path,'missing name or element type')
        return [op,atom(args[0],path),*[ex(i) for i in range(1,len(args))]]
    if op in module.OPS or op.startswith(('make__','get__','is__','as__','empty__','size__','at__','append__','replace__','has__','lookup__','put__','remove__')):
        return ['op',op,*[ex(i) for i in range(len(args))]]
    syn.fail('E_OP',path,'unknown source expression',operation=op)

def parse(src):
    tree=parse_tree(src)
    if len(tree)<3 or tree[0]!='module':syn.fail('E_FORMAT',None,'expected (module ENTRY FUNCTION...)')
    entry=atom(tree[1],'entry');fs={};schemas={}
    for row in tree[2:]:
        if isinstance(row,list) and row and row[0] in ('record','variant','sequence','dictionary'):
            if len(row)!=3 or not isinstance(row[2],list):syn.fail('E_SCHEMA',None,'expected named schema and member pairs')
            n=atom(row[1],'schema')
            if n in schemas:syn.fail('E_DUPLICATE',n,'duplicate schema')
            members=[]
            for pair in row[2]:
                if not isinstance(pair,list) or len(pair)!=2:syn.fail('E_SCHEMA',n,'expected member/type pair')
                members.append([atom(pair[0],n),atom(pair[1],n)])
            schemas[n]={'kind':row[0],'members':members}
            continue
        if not isinstance(row,list) or len(row)<5 or row[0]!='fn':
            syn.fail('E_FORMAT',None,'expected (fn NAME PARAMS RETURN CLAUSES...)')
        n=atom(row[1],'function')
        if n in fs:syn.fail('E_DUPLICATE',n,'duplicate function')
        if not isinstance(row[2],list):syn.fail('E_FORMAT',n,'parameter list required')
        ps=[]
        for pair in row[2]:
            if not isinstance(pair,list) or len(pair)!=2:syn.fail('E_FORMAT',n,'expected (name type)')
            ps.append([atom(pair[0],n),atom(pair[1],n)])
        f={'params':ps,'returns':atom(row[3],n)}
        for clause in row[4:]:
            if not isinstance(clause,list) or not clause or not isinstance(clause[0],str) or clause[0] not in ('body','requires','ensures'):
                syn.fail('E_FORMAT',n,'unknown function clause')
            k,*es=clause
            if k in f:syn.fail('E_DUPLICATE',n,'duplicate clause',field=k)
            if k=='body':
                if len(es)!=1:syn.fail('E_ARITY',n,'body requires one expression')
                f[k]=expression(es[0],n+'/body')
            else:f[k]=[expression(e,n+'/'+k+'/'+str(i)) for i,e in enumerate(es)]
        fs[n]=f
    p={'syn':'0.3' if schemas else '0.2','functions':fs,'entry':entry}
    if schemas:p['schemas']=schemas
    module.validate(p);return p

def emit(e):
    op,*a=e
    if op=='const':return json.dumps(a[0])
    if op=='var':return '(var '+a[0]+')' if a[0] in ('true','false') else a[0]
    if op=='hole':return '(hole '+a[0]+')'
    if op=='op':return '('+' '.join([a[0],*[emit(x) for x in a[1:]]])+')'
    if op in ('if','assert'):return '('+' '.join([op,*[emit(x) for x in a]])+')'
    return '('+' '.join([op,a[0],*[emit(x) for x in a[1:]]])+')'

def render(p):
    module.validate(p)
    lines=['(module '+p['entry']]
    for n,s in p.get('schemas',{}).items():
        lines.append('  ('+s['kind']+' '+n+' ('+' '.join('('+' '.join(pair)+')' for pair in s['members'])+'))')
    for n,f in p['functions'].items():
        params='('+' '.join('('+' '.join(pair)+')' for pair in f['params'])+')'
        lines.append('  (fn '+' '.join([n,params,f['returns']]))
        for field in ('requires','ensures'):
            if field in f:lines.append('    ('+' '.join([field,*[emit(x) for x in f[field]]])+')')
        lines.append('    (body '+emit(f['body'])+'))')
    lines.append(')')
    return '\n'.join(lines)+'\n'
