"""Compose closed, typed modules through explicit entry points."""
import copy
import module
import syn

def rewrite(e,names):
    op,*args=e
    if op in ('call','map','filter','fold'):
        return [op,names[args[0]],*[rewrite(x,names) for x in args[1:]]]
    return [op,*[rewrite(x,names) if isinstance(x,list) else x for x in args]]

def pipeline(programs):
    if not isinstance(programs,list) or not 2<=len(programs)<=8:
        syn.fail('E_COMPOSE',None,'2..8 modules required')
    fs={};schemas={};entries=[];first=None;previous=None;body=None
    for i,p in enumerate(programs):
        report=module.validate(p)
        if report['holes']:syn.fail('E_HOLE',None,'complete module required')
        for n,s in p.get('schemas',{}).items():
            if n in schemas and schemas[n]!=s:
                syn.fail('E_SCHEMA',n,'incompatible schema definitions across modules')
            schemas[n]=copy.deepcopy(s)
        entry=p['functions'][p['entry']]
        if i==0:
            first=copy.deepcopy(entry['params'])
        elif len(entry['params'])!=1 or entry['params'][0][1]!=previous:
            syn.fail('E_TYPE',str(i),'next entry must accept exactly the previous output type',expected=previous)
        names={n:'stage'+str(i)+'_'+str(j) for j,n in enumerate(sorted(p['functions']))}
        for n,fn in p['functions'].items():
            q=copy.deepcopy(fn)
            q['body']=rewrite(fn['body'],names)
            for k in ('requires','ensures'):
                if k in q:q[k]=[rewrite(x,names) for x in q[k]]
            fs[names[n]]=q
        e=names[p['entry']]
        body=['call',e,*([['var',n] for n,_ in first] if i==0 else [body])]
        previous=entry['returns']
        entries.append({'stage':i,'source':module.identity(p),'entry':e})
    fs['pipeline']={'params':first,'returns':previous,'body':body}
    q={'syn':'0.3' if schemas else '0.2','entry':'pipeline','functions':fs}
    if schemas:q['schemas']=schemas
    module.validate(q)
    return q,entries
