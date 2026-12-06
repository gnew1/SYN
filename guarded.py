"""SYN-O: exact structural discovery and guarded, budget-aware execution."""
import copy
import module
import syn
import generalize

RULE='checked-fold-add-to-sum/v1'
MAX_INT=(1<<256)-1

def discover(p):
    """Recognize only the complete, contract-free zero-seeded addition fold."""
    report=module.validate(p)
    if report['holes'] or p.get('syn')!='0.2':return None
    fs=p['functions'];entry=p['entry'];f=fs[entry]
    if len(fs)!=2 or set(f)!={'params','returns','body'} or f['returns']!='Int':
        return None
    if len(f['params'])!=1 or f['params'][0][1]!='ListInt':return None
    x=f['params'][0][0];body=f['body']
    if len(body)!=4 or body[0]!='fold' or body[2]!=['const',0] or body[3]!=['var',x]:return None
    step=fs.get(body[1])
    if not step or set(step)!={'params','returns','body'} or step['returns']!='Int':return None
    if len(step['params'])!=2 or any(t!='Int' for _,t in step['params']):return None
    a,b=(n for n,_ in step['params'])
    if step['body']!=['op','add',['var',a],['var',b]]:return None
    candidate={'syn':'0.2','entry':entry,'functions':{entry:{'params':[[x,'ListInt']],
               'returns':'Int','body':['op','sum_int',['var',x]]}}}
    module.validate(candidate)
    return {'rule':RULE,'baseline_id':module.identity(p),'candidate_id':module.identity(candidate),
            'candidate':candidate,'domain':{'kind':'absolute_sum_bound','parameter':x,'maximum':MAX_INT},
            'justification':'Triangle inequality bounds every prefix; induction on checked addition gives the same exact sum.',
            'resource_model':{'baseline':'4+5*n','candidate':'3+n','guard':'1+n'},
            'evidence':'restricted structural rule and mathematical argument; not a machine-checked proof'}

def safe_domain(items):
    # Host integers do not overflow; stop early but charge the entire scan.
    total=0
    for x in items:
        total+=abs(x)
        if total>MAX_INT:return False
    return True

class Plan:
    def __init__(self,p):
        self._p=copy.deepcopy(p)
        self._rule=discover(self._p)
    def description(self):
        return copy.deepcopy(self._rule)
    def run(self,inputs=None,fuel=10000):
        # Unmatched modules, unresolved holes and malformed inputs retain
        # ordinary interpreter behavior and diagnostics.
        if self._rule is None:
            return self._fallback(inputs,fuel,'no_rule')
        if type(fuel) is not int or not 1<=fuel<=module.MAX_FUEL:
            return self._fallback(inputs,fuel,'invalid_budget')
        x=self._rule['domain']['parameter']
        if not isinstance(inputs,dict) or set(inputs)!={x}:
            return self._fallback(inputs,fuel,'input_shape')
        try: xs=module.value(inputs[x],'ListInt',x)
        except syn.SynError:return self._fallback(inputs,fuel,'input_type')
        n=len(xs.items);base=4+5*n;charge=1+n;fast=3+n
        # Reserve enough fuel for the original path before spending guard fuel.
        # This preserves ordinary success/error behavior even at low budgets.
        if charge+fast>=base:return self._fallback(inputs,fuel,'no_saving')
        if fuel<charge+base:return self._fallback(inputs,fuel,'reserve_budget')
        ok=safe_domain(xs.items)
        p=self._rule['candidate'] if ok else self._p
        runtime=module.Runtime(p,fuel-charge)
        v=runtime.call(p['entry'],[xs],0)
        used=runtime.initial-runtime.left
        return {'value':module.external(v),'fuel_used':used+charge,'calls':runtime.calls,
                'route':'candidate' if ok else 'baseline','reason':'domain_true' if ok else 'domain_false',
                'guard_fuel':charge,'execution_fuel':used,'rule':RULE}
    def _fallback(self,inputs,fuel,reason):
        r=module.execute(self._p,inputs,fuel)
        return {**r,'route':'baseline','reason':reason,'guard_fuel':0,'execution_fuel':r['fuel_used'],
                'rule':self._rule['rule'] if self._rule else None}

def from_receipt(store,identity):
    """Untrusted evidence cannot authorize arbitrary optimization.
    Reconstruct the rule independently and match both program identities.
    """
    r=generalize.load(store,identity)
    if r.get('engine')!=generalize.engine():syn.fail('E_VERSION',identity,'receipt engine mismatch')
    if r.get('status')!='measured_candidate':syn.fail('E_GM',identity,'receipt not admitted')
    plan=Plan(r['baseline']);d=plan.description()
    if d is None or d['baseline_id']!=r.get('baseline_id') or d['candidate_id']!=r.get('candidate_id') or module.identity(r['candidate'])!=d['candidate_id']:
        syn.fail('E_RULE',identity,'receipt does not match an independently recognized guarded rule')
    return plan
