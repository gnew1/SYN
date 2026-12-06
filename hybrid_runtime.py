"""Host-facing application runner embedded by the SYN application compiler.
The generated program supplies _APP and _APP_FUNCTIONS. No dynamic module
loading, command execution or ambient capability lookup occurs here.
"""
def run_app(inputs=None, *, adapters=None, allowed=(), fuel=10000):
    if type(fuel) is not int or not 1<=fuel<=100000:fail('E_FUEL',None,'fuel must be 1..100000')
    inputs={} if inputs is None else inputs
    adapters={} if adapters is None else adapters
    # Explicit, exact grants. Validate the entire graph and all bindings
    # before the first call, including calls that could have side effects.
    required=set(_APP['capabilities'])
    if not isinstance(allowed,(tuple,list,set,frozenset)) or any(not isinstance(n,str) for n in allowed) or set(allowed)!=required:
        fail('E_CAP',None,'explicit grants must match declared capabilities')
    if not isinstance(adapters,dict) or set(adapters)!=required or any(not callable(v) for v in adapters.values()):
        fail('E_CAP',None,'explicit host adapter bindings required')
    check_keys(inputs,_APP['inputs'])
    vals={n:value(inputs[n],t,n,_SCHEMAS) for n,t in _APP['inputs']}
    m=Meter(fuel);events=[]
    for step in _APP['steps']:
        n,target,refs=step['id'],step['target'],step['args']
        m.tick(1,n,0)
        if 'when' in step and not vals[step['when']]:
            vals[n]=vals[step['otherwise']]
            continue
        args=[vals[r] for r in refs]
        if step['kind']=='syn':
            vals[n]=_APP_FUNCTIONS[target](m,args,0)
        else:
            c=_APP['capabilities'][target]
            m.tick(c['charge'],n,0)
            try:
                # The adapter receives only explicit argument data, not the
                # interpreter, permissions, filesystem, or other values.
                raw=adapters[target](*[external(v,_SCHEMAS) for v in args])
            except Exception:
                fail('E_HOST',n,'host adapter failed',capability=target)
            vals[n]=value(raw,c['returns'],n,_SCHEMAS)
            events.append({'step':n,'capability':target})
    return {'value':external(vals[_APP['output']],_SCHEMAS),
            'fuel_used':m.initial-m.left,'calls':m.calls,'capabilities_called':events}
