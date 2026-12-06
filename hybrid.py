"""Compile typed SYN applications with explicit, trusted host capabilities."""
import copy
import hashlib
import json
import compiler
import compose
import module
import syn
import syn_resources

PROFILE='syn-app/1'
def err(detail,node=None):syn.fail('E_APP',node,detail)
def ident(n):return module.name(n) and not n.startswith('__')
def exact(x,keys):return isinstance(x,dict) and set(x)==set(keys)
def canonical(p):return json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')

def link(app):
    if not exact(app,('format','modules','inputs','capabilities','steps','output')) or app['format']!=PROFILE:
        err('expected syn-app/1 manifest')
    if len(canonical(app))>syn.MAX_BYTES:err('manifest size limit')
    mods=app['modules']
    if not isinstance(mods,dict) or not 1<=len(mods)<=32:err('1..32 SYN modules required')
    schemas={};fs={};exports={};ids={}
    for i,(name,p) in enumerate(sorted(mods.items())):
        if not ident(name):err('invalid module alias')
        report=module.validate(p)
        if report['holes']:err('unresolved module holes',name)
        ids[name]=module.identity(p)
        for n,s in p.get('schemas',{}).items():
            if n in schemas and schemas[n]!=s:err('conflicting nominal schema',n)
            schemas[n]=copy.deepcopy(s)
        names={n:'m'+str(i)+'_'+str(j) for j,n in enumerate(sorted(p['functions']))}
        for n,fn in p['functions'].items():
            q=copy.deepcopy(fn)
            q['body']=compose.rewrite(fn['body'],names)
            for k in ('requires','ensures'):
                if k in q:q[k]=[compose.rewrite(x,names) for x in q[k]]
            fs[names[n]]=q
        # All named functions can be explicitly linked, not only the old entry.
        for n,fn in p['functions'].items():
            exports[name+'.'+n]=(names[n],tuple(t for _,t in fn['params']),fn['returns'])
    combined={'syn':'0.3' if schemas else '0.2','functions':fs,'entry':next(iter(fs))}
    if schemas:combined['schemas']=schemas
    module.validate(combined)
    types=module.TYPES|set(schemas)
    def typ(t):return isinstance(t,str) and t in types
    inputs=app['inputs']
    if not isinstance(inputs,list) or len(inputs)>32:err('invalid application inputs')
    env={}
    for pair in inputs:
        if not isinstance(pair,list) or len(pair)!=2 or not ident(pair[0]) or pair[0] in env or not typ(pair[1]):err('invalid or duplicate input')
        env[pair[0]]=pair[1]
    caps=app['capabilities']
    if not isinstance(caps,dict) or len(caps)>16:err('invalid capability table')
    for n,c in caps.items():
        if not ident(n) or not exact(c,('inputs','returns','charge','effect')):err('invalid capability declaration',n)
        if not isinstance(c['inputs'],list) or len(c['inputs'])>16 or not all(typ(t) for t in c['inputs']) or not typ(c['returns']):err('invalid capability signature',n)
        if type(c['charge']) is not int or not 1<=c['charge']<=100000 or c['effect'] not in ('read','write','compute'):err('invalid charge or effect',n)
    steps=app['steps']
    if not isinstance(steps,list) or not 1<=len(steps)<=128:err('1..128 ordered steps required')
    used=set();pure=0
    for s in steps:
        if not (exact(s,('id','kind','target','args')) or exact(s,('id','kind','target','args','when','otherwise'))):err('invalid step')
        n,k,t,args=s['id'],s['kind'],s['target'],s['args']
        if not ident(n) or n in env or not isinstance(t,str) or not isinstance(args,list) or any(not isinstance(a,str) or a not in env for a in args):err('invalid step identity or forward reference',n)
        if k=='syn' and t in exports:
            _,params,ret=exports[t];pure+=1
        elif k=='host' and t in caps:
            c=caps[t];params,ret=tuple(c['inputs']),c['returns'];used.add(t)
        else:err('unknown step kind or target',n)
        if tuple(env[a] for a in args)!=params:err('step signature mismatch',n)
        if 'when' in s:
            condition,fallback=s['when'],s['otherwise']
            if not isinstance(condition,str) or env.get(condition)!='Bool':err('guard must reference an earlier Bool',n)
            if not isinstance(fallback,str) or env.get(fallback)!=ret:err('fallback must reference an earlier value of return type',n)
        env[n]=ret
    if used!=set(caps):err('unused capability declaration')
    if not isinstance(app['output'],str) or app['output'] not in {s['id'] for s in steps}:err('output must be a step')
    if pure==0:err('at least one SYN step required')
    return combined,exports,{'format':PROFILE,'id':hashlib.sha256(canonical(app)).hexdigest(),
              'modules':ids,'syn_steps':pure,'host_steps':len(steps)-pure,'capabilities':sorted(caps),
              'output_type':env[app['output']],
              'evidence':'typed linked application; step ratio is not migration coverage or an equivalence certificate'}

def check(app):return link(app)[2]
def compile_app(app):
    p,exports,report=link(app)
    emitter=compiler.Emitter(p)
    body=emitter.emit()
    body=body.replace('def run(inputs=None, fuel=None):','def _single_module_run(inputs=None, fuel=None):',1)
    mapping='{'+','.join(repr(n)+':'+emitter.names[fn] for n,(fn,_,_) in sorted(exports.items()))+'}'
    plan={k:app[k] for k in ('inputs','capabilities','steps','output')}
    source=('# Generated SYN application '+report['id']+'\n'+compiler.embedded_runtime()+'\n\n'+body+
            '\n\n_APP='+repr(plan)+'\n_APP_FUNCTIONS='+mapping+'\n\n'+
            syn_resources.read_text('hybrid_runtime.py')+
            '\n\ndef run(inputs=None, fuel=None):\n    return run_app(inputs,fuel=10000 if fuel is None else fuel)\n'+
            '\nif __name__=="__main__": sys.exit(_main())\n')
    compile(source,'<compiled SYN app>','exec')
    return source
