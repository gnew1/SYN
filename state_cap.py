"""Explicit host capability for local, checked state transitions.
SYN modules stay pure. Only the host CLI can name or write a state file.
"""
import contextlib
import json
import os
from pathlib import Path
import tempfile
import module
import syn
import generalize

VERSION='syn-state/1'
MAX_BYTES=1_000_000
MAX_REVISION=(1<<53)-1

def contract(p):
    r=module.validate(p)
    if r['holes'] or p.get('syn')!='0.3':syn.fail('E_CAP',None,'complete schema module required')
    f=p['functions'][p['entry']]
    ps=f['params']
    if len(ps)!=2 or [n for n,_ in ps]!=['state','request']:
        syn.fail('E_CAP',None,'entry requires exactly state and request parameters')
    ret=p['schemas'].get(f['returns'])
    if not ret or ret['kind']!='record' or len(ret['members'])!=2:
        syn.fail('E_CAP',None,'entry must return a record with state and result')
    fields=dict(ret['members'])
    if set(fields)!={'state','result'} or fields['state']!=ps[0][1]:
        syn.fail('E_CAP',None,'returned state must have the original state type')
    return {'program':module.identity(p),'state_type':ps[0][1],'request_type':ps[1][1],'result_type':fields['result']}

def make_record(program,revision,parent,state):
    body={'schema':VERSION,'program':program,'revision':revision,'parent':parent,'state':state}
    return {**body,'id':generalize.digest(body)}

def state_path(path):
    p=Path(path).absolute()
    if p.is_symlink():syn.fail('E_CAP',None,'state file may not be a symbolic link')
    if not p.parent.is_dir():syn.fail('E_CAP',None,'state directory must already exist')
    return p

def read(path):
    p=state_path(path)
    with p.open('rb') as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:syn.fail('E_SIZE',None,'state file too large')
    r=json.loads(raw,object_pairs_hook=syn.unique)
    if not isinstance(r,dict) or set(r)!={'schema','program','revision','parent','state','id'} or r['schema']!=VERSION:
        syn.fail('E_FORMAT',None,'invalid state envelope')
    if not isinstance(r['program'],str) or not generalize.ID.fullmatch(r['program']) or type(r['revision']) is not int or not 0<=r['revision']<=MAX_REVISION:
        syn.fail('E_FORMAT',None,'invalid state identity or revision')
    parent=r['parent']
    if (r['revision']==0 and parent is not None) or (r['revision']>0 and (not isinstance(parent,str) or not generalize.ID.fullmatch(parent))):
        syn.fail('E_FORMAT',None,'invalid parent link')
    body={k:v for k,v in r.items() if k!='id'}
    if r['id']!=generalize.digest(body):
        syn.fail('E_INTEGRITY',None,'state content hash mismatch')
    return r

@contextlib.contextmanager
def lock(path):
    p=state_path(path);lp=p.with_name(p.name+'.lock')
    try:fd=os.open(lp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:syn.fail('E_BUSY',None,'state lock exists; no write performed')
    os.close(fd)
    try:yield p
    finally:lp.unlink()

def atomic_write(p,record):
    raw=generalize.canonical(record)
    if len(raw)>MAX_BYTES:syn.fail('E_SIZE',None,'state file too large')
    fd,name=tempfile.mkstemp(prefix='.'+p.name+'.',suffix='.tmp',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(name,p)
    finally:
        if os.path.exists(name):os.unlink(name)

def initialize(path,p,value):
    c=contract(p);schemas=p['schemas']
    state=module.external(module.value(value,c['state_type'],'state',schemas),schemas)
    r=make_record(c['program'],0,None,state)
    with lock(path) as target:
        if target.exists() or target.is_symlink():syn.fail('E_EXISTS',None,'state already exists')
        atomic_write(target,r)
    return r

def step(path,p,request,*,commit=False,expect=None,fuel=10000):
    c=contract(p)
    if commit and (not isinstance(expect,str) or not generalize.ID.fullmatch(expect)):
        syn.fail('E_CAP',None,'commit requires explicit expected state identity')
    def transition(target):
        old=read(target)
        if old['program']!=c['program']:syn.fail('E_VERSION',None,'state belongs to a different transition program')
        if expect is not None and expect!=old['id']:syn.fail('E_STALE',None,'state has changed',current=old['id'])
        if old['revision']>=MAX_REVISION:syn.fail('E_BUDGET',None,'revision limit')
        result=module.execute(p,{'state':old['state'],'request':request},fuel)
        value=result['value']
        new=make_record(c['program'],old['revision']+1,old['id'],value['state'])
        if commit:atomic_write(target,new)
        return {'committed':commit,'before':old['id'],'next':new,'result':value['result'],
                'fuel_used':result['fuel_used'],'calls':result['calls']}
    if commit:
        with lock(path) as target:return transition(target)
    return transition(state_path(path))
