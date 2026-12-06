"""Ahead-of-time SYN to standalone Python source (then CPython bytecode)."""
import argparse
from pathlib import Path
import json
import sys
import cli
import syn
import module
import syn_resources

RUNTIME=Path(__file__).with_name('compiler_runtime.py')
DATA_RUNTIME=Path(__file__).with_name('data_primitives.py')
DATA_IMPORT="from data_primitives import COMPOSITE_TYPES, composite_type, decode_composite, external_composite, extension_ops, extra_fuel, text_value_type, decode_text_value"
def embedded_runtime():
    runtime=syn_resources.read_text('compiler_runtime.py')
    if runtime.count(DATA_IMPORT)!=1: raise ValueError('runtime embedding invariant failed')
    data=syn_resources.read_text('data_primitives.py').replace('from standard_library import library_ops, library_fuel',syn_resources.read_text('standard_library.py'),1)
    data=data.replace("from text_bytes import text_ops, text_fuel, text_value_type, decode_text_value",syn_resources.read_text('text_bytes.py'),1)
    runtime=runtime.replace(DATA_IMPORT,data,1)
    # Embed schema helpers into their own namespace, without importing SYN.
    source=syn_resources.read_text('schema_runtime.py')
    return runtime.replace('import schema_runtime as sr',source+'\nimport types\nsr=types.SimpleNamespace(RecordValue=RecordValue,VariantValue=VariantValue,CollectionValue=CollectionValue,collection_fuel=collection_fuel,decode_schema=decode_schema,encode_schema=encode_schema,schema_ops=schema_ops)',1)
class Emitter:
    def __init__(self,p):
        self.p=p;self.blocks=[];self.next=0
        self.names={n:'_f'+str(i) for i,n in enumerate(sorted(p['functions']))}
    def expression(self,e,path):
        n='_e'+str(self.next);self.next+=1
        op,*a=e
        lines=[f'def {n}(m, env, d):',f'    m.tick(1,{path!r},d)']
        def line(s): lines.append('    '+s)
        def sub(i,scope='env'):
            child=self.expression(a[i],path+'/'+str(i+1))
            return f'{child}(m,{scope},d+1)'
        if op=='const':line(f'return {a[0]!r}')
        elif op=='var':line(f'return env[{a[0]!r}]')
        elif op=='let':
            line(f'v={sub(1)}')
            line(f'return {sub(2,"{**env,"+repr(a[0])+":v}")}')
        elif op=='if':
            line(f'if {sub(0)}: return {sub(1)}')
            line(f'return {sub(2)}')
        elif op=='assert':
            line(f'if not {sub(0)}: fail("E_ASSERT",{path!r},"assertion failed")')
            line(f'return {sub(1)}')
        elif op=='call':
            vals=','.join(sub(i) for i in range(1,len(a)))
            line(f'return {self.names[a[0]]}(m,[{vals}],d+1)')
        elif op=='op':
            vals=','.join(sub(i) for i in range(1,len(a)))
            line(f'vals=[{vals}]')
            line(f'charge=extra_fuel({a[0]!r},vals)+sr.collection_fuel({a[0]!r},vals)')
            line(f'if charge: m.tick(charge,{path!r},d)')
            line(f'return primitive({a[0]!r},vals,{path!r})')
        elif op=='list':
            line(f'm.tick({len(a)-1},{path!r},d)')
            vals=','.join(sub(i) for i in range(1,len(a)))
            line(f'v=Vector({"List"+a[0]!r},[{vals}])');line(f'value_type(v,{path!r}); return v')
        elif op in ('map','filter'):
            line(f'xs={sub(1)}');line('ys=[]');line('for x in xs.items:')
            line(f'    m.tick(1,{path!r},d)')
            line(f'    y={self.names[a[0]]}(m,[x],d+1)')
            line('    ys.append(y)' if op=='map' else '    if y: ys.append(x)')
            ret=repr('List'+self.p['functions'][a[0]]['returns']) if op=='map' else 'xs.type'
            line(f'v=sr.CollectionValue({ret},tuple(ys)) if {op=="filter"!r} and isinstance(xs,sr.CollectionValue) else Vector({ret},ys)');line(f'value_type(v,{path!r}); return v')
        elif op=='fold':
            line(f'acc={sub(1)}');line(f'xs={sub(2)}');line('for x in xs.items:')
            line(f'    m.tick(1,{path!r},d)')
            line(f'    acc={self.names[a[0]]}(m,[acc,x],d+1)')
            line('return acc')
        elif op=='while':
            line(f'state={sub(1)}')
            scope='{**env,'+repr(a[0])+':state}'
            line(f'while {sub(2,scope)}:')
            line(f'    m.tick(1,{path!r},d)')
            line(f'    state={sub(3,scope)}')
            line('return state')
        else:syn.fail('E_COMPILE',path,'unsupported expression',operation=op)
        self.blocks.append('\n'.join(lines));return n
    def function(self,n,f):
        lines=[f'def {self.names[n]}(m, vals, d):',f'    m.tick(1,{n!r},d)', '    m.calls+=1',
               f'    env=dict(zip({[k for k,_ in f["params"]]!r},vals))']
        for e in f.get('requires',[]):
            x=self.expression(e,n+'/requires')
            lines.append(f'    if not {x}(m,env,d+1): fail("E_PRE",{n!r},"precondition failed")')
        x=self.expression(f['body'],n+'/body')
        lines.append(f'    v={x}(m,env,d+1)')
        for e in f.get('ensures',[]):
            x=self.expression(e,n+'/ensures')
            lines.append(f'    if not {x}(m,{{**env,"result":v}},d+1): fail("E_POST",{n!r},"postcondition failed")')
        lines.append('    return v');self.blocks.append('\n'.join(lines))
    def emit(self):
        if self.p.get('syn')=='0.3':
            schemas=self.p['schemas']
            self.blocks.append('_SCHEMAS='+repr({n:schemas[n] for n in sorted(schemas)})+'\nPRIMITIVES.update({n:(ret,fn) for n,(_,ret,fn) in sr.schema_ops(_SCHEMAS).items()})')
        else:self.blocks.append('_SCHEMAS={}')
        for n in sorted(self.p['functions']):self.function(n,self.p['functions'][n])
        entry=self.p['entry']; params=self.p['functions'][entry]['params']
        self.blocks.append('\n'.join([
            'def run(inputs=None, fuel=None):',
            '    fuel=10000 if fuel is None else fuel',
            '    if type(fuel) is not int or not 1<=fuel<=100000: fail("E_FUEL",None,"fuel must be 1..100000")',
            '    inputs={} if inputs is None else inputs',
            f'    params={params!r}', '    check_keys(inputs,params)',
            '    m=Meter(fuel)',
            f'    v={self.names[entry]}(m,[value(inputs[n],t,n,_SCHEMAS) for n,t in params],0)',
            '    return {"value":external(v,_SCHEMAS),"fuel_used":m.initial-m.left,"calls":m.calls}']))
        return '\n\n'.join(self.blocks)

def graph(p,report):
    params=[(n,report['types'][n]) for n in report['live'] if p['nodes'][n][0]=='input']
    lines=['def run(inputs=None, fuel=None):',
           '    if fuel is not None: fail("E_BUDGET",None,"fuel is for module 0.2")',
           '    inputs={} if inputs is None else inputs',
           f'    params={params!r}','    check_keys(inputs,params)',
           '    iv={n:value(inputs[n],t,n) for n,t in params}']
    names={n:'_v'+str(i) for i,n in enumerate(report['live'])}
    for n in report['live']:
        op,*args=p['nodes'][n]
        if op=='const': expr=repr(args[0])
        elif op=='input':expr=f'iv[{n!r}]'
        else:expr=f'primitive({op!r},[{",".join(names[x] for x in args)}],{n!r})'
        lines.append(f'    {names[n]}={expr}')
    lines.append(f'    return {{"value":{names[p["root"]]}}}')
    return '\n'.join(lines)

def compile_program(p):
    b=cli.backend(p);report=b.validate(p)
    if report['holes']:
        h=report['holes'][0];syn.fail('E_HOLE',h['path'] if isinstance(h,dict) else h,'cannot compile unresolved hole')
    body=graph(p,report) if b is syn else Emitter(p).emit()
    source='# Generated by SYN compiler 0.18; source hash '+b.identity(p)+'\n' +embedded_runtime()+'\n\n'+body+'\n\nif __name__=="__main__": sys.exit(_main())\n'
    # Syntax-check emitted host code; no evaluation during compilation.
    compile(source,'<compiled SYN>','exec')
    return source

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file');a=parser.parse_args()
    try:
        print(compile_program(cli.read(a.file)),end='');return 0
    except (ValueError,OSError,RecursionError,TypeError,SyntaxError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_COMPILE','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
