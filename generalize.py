"""SYN-GM: content-addressed, replayable finite evidence for pure module abstractions."""
import hashlib
import json
from pathlib import Path
import re
import module
import module_text
import syn
import syn_resources

SCHEMA='syn-gm/1'
MAX_RECORD=3_000_000
MAX_RECORDS=256
MAX_CASES=64
ID=re.compile(r'[0-9a-f]{64}')

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def engine():
    return digest({n:hashlib.sha256(syn_resources.read_bytes(n).replace(b'\r\n',b'\n')).hexdigest()
                   for n in ('syn.py','module.py','data_primitives.py','module_text.py','generalize.py','schema_runtime.py','standard_library.py','text_bytes.py')})
def signature(p):
    r=module.validate(p)
    if r['holes']:syn.fail('E_HOLE',None,'generalization requires complete module')
    e=p['functions'][p['entry']]
    return {'params':e['params'],'returns':e['returns'],**({'schemas':p['schemas']} if p.get('syn')=='0.3' else {})}
def outcome(p,inputs,fuel):
    try:
        r=module.execute(p,inputs,fuel)
        return {'value':r['value'],'fuel':r['fuel_used'],'calls':r['calls']}
    except syn.SynError as e:
        return {'error':e.diagnostic['code']}
def matches(expected,actual):
    return ('expected' in expected and 'value' in actual and canonical(expected['expected'])==canonical(actual['value'])) or (
        'error' in expected and actual.get('error')==expected['error'])
def evaluate(name,domain,baseline,candidate,cases,fuel=10000):
    if not module.name(name) or not isinstance(domain,str) or not 1<=len(domain)<=512:
        syn.fail('E_GM',None,'valid concept name and 1..512 character domain required')
    sig=signature(baseline)
    if signature(candidate)!=sig:syn.fail('E_TYPE',None,'entry signatures must match exactly')
    if type(fuel) is not int or not 1<=fuel<=module.MAX_FUEL:syn.fail('E_FUEL',None,'invalid comparison budget')
    if not isinstance(cases,list) or not 1<=len(cases)<=MAX_CASES:
        syn.fail('E_TEST',None,'1..64 independent input/output cases required')
    seen=set()
    for c in cases:
        if not isinstance(c,dict) or set(c) not in ({'inputs','expected'},{'inputs','error'}) or not isinstance(c['inputs'],dict):
            syn.fail('E_TEST',None,'malformed case')
        if 'error' in c and (not isinstance(c['error'],str) or c['error'] in ('E_FUEL','E_DEPTH','E_HOLE')):
            syn.fail('E_TEST',None,'budget or unresolved-hole failure is not semantic evidence')
        key=canonical(c['inputs'])
        if key in seen:syn.fail('E_TEST',None,'duplicate case inputs')
        seen.add(key)
    rows=[];bf=cf=bc=cc=0;success=0;regressions=0
    for i,c in enumerate(cases):
        a=outcome(baseline,c['inputs'],fuel);b=outcome(candidate,c['inputs'],fuel)
        ok=matches(c,a) and matches(c,b)
        rows.append({'case':i,'baseline':a,'candidate':b,'passed':ok})
        if ok and 'value' in a:
            success+=1;bf+=a['fuel'];cf+=b['fuel'];bc+=a['calls'];cc+=b['calls']
            regressions+=b['fuel']>a['fuel']
    nb=len(module_text.render(baseline).encode());nc=len(module_text.render(candidate).encode())
    passed=sum(r['passed'] for r in rows)
    # Strict finite Pareto admission: all cases pass, at least one successful
    # value, no per-case fuel regression, both aggregate metrics non-increasing,
    # and at least one strict improvement.
    admitted=passed==len(rows) and success>0 and regressions==0 and cf<=bf and nc<=nb and (cf<bf or nc<nb)
    status='measured_candidate' if admitted else 'counterexample' if passed<len(rows) else 'not_beneficial'
    record={'schema':SCHEMA,'engine':engine(),'name':name,'domain':domain,'signature':sig,
            'baseline':baseline,'candidate':candidate,'baseline_id':module.identity(baseline),
            'candidate_id':module.identity(candidate),'cases':cases,'fuel_limit':fuel,'results':rows,
            'metrics':{'passed':passed,'total':len(rows),'successful_values':success,
                'baseline_fuel':bf,'candidate_fuel':cf,'baseline_calls':bc,'candidate_calls':cc,
                'baseline_bytes':nb,'candidate_bytes':nc,'fuel_regressions':regressions},
            'status':status,'evidence':'finite supplied cases; not a proof, independent held-out set, or physical energy measurement'}
    if len(canonical(record))>MAX_RECORD:syn.fail('E_SIZE',None,'evidence record too large')
    return record

def path_for(store,identity):
    if not isinstance(identity,str) or not ID.fullmatch(identity):syn.fail('E_REF',None,'expected 64-character lowercase receipt identity')
    return Path(store)/(identity+'.json')
def save(store,record):
    raw=canonical(record)
    if len(raw)>MAX_RECORD:syn.fail('E_SIZE',None,'evidence record too large')
    identity=hashlib.sha256(raw).hexdigest();p=path_for(store,identity)
    p.parent.mkdir(parents=True,exist_ok=True)
    try:
        with p.open('xb') as f:f.write(raw)
    except FileExistsError:
        if load(store,identity)!=record:syn.fail('E_INTEGRITY',identity,'record mismatch')
    return identity
def load(store,identity):
    p=path_for(store,identity)
    with p.open('rb') as f:raw=f.read(MAX_RECORD+1)
    if len(raw)>MAX_RECORD or hashlib.sha256(raw).hexdigest()!=identity:
        syn.fail('E_INTEGRITY',identity,'receipt content hash mismatch')
    r=json.loads(raw,object_pairs_hook=syn.unique)
    if not isinstance(r,dict) or r.get('schema')!=SCHEMA or canonical(r)!=raw:
        syn.fail('E_FORMAT',identity,'unsupported or noncanonical receipt')
    return r
def verify(store,identity):
    r=load(store,identity)
    if r.get('engine')!=engine():syn.fail('E_VERSION',identity,'engine changed; re-register using current engine')
    fresh=evaluate(r['name'],r['domain'],r['baseline'],r['candidate'],r['cases'],r['fuel_limit'])
    if digest(fresh)!=identity:syn.fail('E_INTEGRITY',identity,'evidence replay mismatch')
    return fresh
def recall(store,identity):
    r=load(store,identity)
    if r.get('engine')!=engine():syn.fail('E_VERSION',identity,'engine changed; replay with current engine required')
    if r.get('status')!='measured_candidate':syn.fail('E_GM',identity,'receipt not admitted for reuse')
    p=r['candidate']
    if module.identity(p)!=r['candidate_id'] or signature(p)!=r['signature']:
        syn.fail('E_INTEGRITY',identity,'candidate identity or signature mismatch')
    return p
def list_records(store,output=None):
    root=Path(store)
    if not root.exists():return []
    ids=[]
    for p in root.iterdir():
        if p.suffix=='.json' and ID.fullmatch(p.stem):
            ids.append(p.stem)
            if len(ids)>MAX_RECORDS:syn.fail('E_SIZE',None,'registry scan exceeds 256 receipts')
    results=[]
    for identity in sorted(ids):
        r=load(store,identity)
        if output is None or r['signature']['returns']==output:
            results.append({'id':identity,'name':r['name'],'domain':r['domain'],'signature':r['signature'],
                            'status':r['status'],'current_engine':r['engine']==engine(),'metrics':r['metrics']})
    return results
