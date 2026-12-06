"""SYN portable PMV command line: create, check, execute, test, repair and compile."""
import argparse
import copy
import json
from pathlib import Path
import sys
import cli
import compiler
import module
import module_text
import syn
import compact
import agent
import select_syn
import syn_resources
import generalize
import guarded
import import_python
import import_rust
import migration
import hybrid
import compose
import state_cap

VERSION='0.19.0'
TEMPLATE='(module main\n  (fn main ((xs ListInt)) Int\n    (body (sum_int xs))))\n'
def out(x): print(json.dumps(x,ensure_ascii=True,indent=2))
def parse_json(s):
    if len(s.encode('utf-8'))>syn.MAX_BYTES: syn.fail('E_SIZE',None,'JSON argument too large')
    return json.loads(s,object_pairs_hook=syn.unique)
def write_new(path,content):
    # Exclusive creation; no silent replacement or source mutation.
    with Path(path).open('x',encoding='utf-8',newline='\n') as f: f.write(content)
def as_text(p):
    return compact.render(p) if cli.backend(p) is syn else module_text.render(p)
def run_program(p,inputs=None,fuel=None):
    if cli.backend(p) is module:
        return module.execute(p,inputs,10000 if fuel is None else fuel)
    if fuel is not None: syn.fail('E_BUDGET',None,'fuel only applies to modules')
    return {'value':syn.execute(p,inputs)}
def inventory():
    return json.loads(syn_resources.read_text('semantic_dictionary.json'))
def find_concepts(name=None,output=None,library=None):
    d=inventory()
    if name:
        for section in ('primitives','forms','types','declarations'):
            if name in d[section]:return {'name':name,'category':section,'definition':d[section][name]}
        syn.fail('E_REF',name,'unknown implemented concept')
    return {'version':d['version'],'concepts':[{'name':n,'signature':v['signature']} for n,v in d['primitives'].items() if (output is None or v['signature']['output']==output) and (library is None or v.get('library')==library)]}
def inspect(p,target=None):
    b=cli.backend(p);report=b.validate(p);base=b.identity(p)
    if b is syn and target is not None:return agent.Session(p).inspect(target)
    if b is module and target is not None:
        if target not in p['functions']:syn.fail('E_REF',target,'unknown function')
        return {'base':base,'target':target,'definition':p['functions'][target],
                'signature':report['signatures'][target],'holes':[h for h in report['holes'] if h['path'].split('/')[0]==target]}
    return {'base':base,'format':p['syn'],'ready':not report['holes'],'report':report,**({'schemas':p['schemas'],'schema_operations':{n:{'inputs':list(ins),'output':ret} for n,(ins,ret,_) in module.sr.schema_ops(p['schemas']).items()}} if p.get('syn')=='0.3' else {})}
def fill(p,base,target,replacement):
    b=cli.backend(p);report=b.validate(p);current=b.identity(p)
    if base!=current:syn.fail('E_STALE',target,'refresh program identity',current=current)
    if b is syn:
        if target not in report['holes']:syn.fail('E_HOLE',target,'target must be an unresolved hole')
        s=agent.Session(p);s.apply(base,{target:replacement});return s.snapshot()
    h=next((x for x in report['holes'] if x['path']==target),None)
    if h is None:syn.fail('E_HOLE',target,'target must be an unresolved hole path')
    sigs={n:(tuple(v['inputs']),v['output']) for n,v in report['signatures'].items()}
    # Independently constrain replacement's exact type, even if a parent let
    # would otherwise allow a changed type for an unused binding.
    schemas=p.get('schemas',{})
    ops={**module.OPS,**module.sr.schema_ops(schemas)}
    t=module.Checker(sigs,schemas,ops).expr(replacement,h['scope'],target)
    module.need(t,h['type'],target)
    q=copy.deepcopy(p);parts=target.split('/')
    obj=q['functions'][parts[0]]
    keys=[parts[1]]+[int(x) for x in parts[2:]]
    for k in keys[:-1]:obj=obj[k]
    obj[keys[-1]]=copy.deepcopy(replacement)
    module.validate(q)
    return q
def test_cases(p,cases,fuel=None):
    if not isinstance(cases,list) or not 1<=len(cases)<=64:
        syn.fail('E_TEST',None,'expected 1..64 test cases')
    for i,c in enumerate(cases):
        if not isinstance(c,dict) or set(c) not in ({'inputs','expected'},{'inputs','error'}) or not isinstance(c['inputs'],dict):
            syn.fail('E_TEST',str(i),'expected inputs and expected value or error code')
        if 'error' in c and not isinstance(c['error'],str):syn.fail('E_TEST',str(i),'error must be a code')
    results=[]
    for i,c in enumerate(cases):
        try:
            actual=run_program(p,c['inputs'],fuel)
            # JSON comparison preserves Bool vs Int even for nested structures.
            ok='expected' in c and json.dumps(actual['value'],sort_keys=True)==json.dumps(c['expected'],sort_keys=True)
            result={'case':i,'passed':ok,'actual':actual}
        except syn.SynError as e:
            result={'case':i,'passed':c.get('error')==e.diagnostic['code'],'error':e.diagnostic}
        results.append(result)
    passed=sum(x['passed'] for x in results)
    return {'passed':passed,'total':len(results),'ok':passed==len(results),'cases':results,'evidence':'finite acceptance cases only'}
def demo():
    p=module_text.parse(TEMPLATE)
    a=run_program(p,{'xs':[5,8,5]})
    ns={'__name__':'syn_demo'}
    exec(compile(compiler.compile_program(p),'<SYN demo>','exec'),ns)
    b=ns['run']({'xs':[5,8,5]})
    if a!=b or a['value']!=18: syn.fail('E_DEMO',None,'compiled parity failed')
    hole=module_text.parse('(module main (fn main () Int (body (hole Int))))')
    info=inspect(hole)
    fixed=fill(hole,info['base'],'main/body',['const',42])
    result=run_program(fixed)
    if result['value']!=42:syn.fail('E_DEMO',None,'repair failed')
    return {'version':VERSION,'interpreter':a,'compiled':b,'repaired':result,'ok':True}
def main(argv=None):
    parser=argparse.ArgumentParser(prog='syn',description=__doc__)
    parser.add_argument('--version',action='version',version='SYN '+VERSION)
    sub=parser.add_subparsers(dest='command',required=True)
    init=sub.add_parser('init');init.add_argument('file')
    for cmd in ('check','hash','run','compile','inspect','fill','test','convert','synth'):
        p=sub.add_parser(cmd);p.add_argument('file')
        if cmd=='run':
            p.add_argument('--inputs',default='{}');p.add_argument('--fuel',type=int)
        if cmd=='compile':p.add_argument('--out',required=True)
        if cmd=='inspect':p.add_argument('--target')
        if cmd=='fill':
            p.add_argument('--base',required=True);p.add_argument('--target',required=True)
            p.add_argument('--replacement',required=True);p.add_argument('--out',required=True)
        if cmd=='test':
            p.add_argument('--cases',required=True);p.add_argument('--fuel',type=int)
        if cmd=='convert':
            p.add_argument('--format',choices=('json','text'),required=True);p.add_argument('--out',required=True)
        if cmd=='synth':
            p.add_argument('--target',required=True);p.add_argument('--cases',required=True)
            p.add_argument('--constants',default='[0,1,true,false]');p.add_argument('--limit',type=int,default=128)
    d=sub.add_parser('dict');d.add_argument('name',nargs='?');d.add_argument('--output',choices=sorted(module.TYPES));d.add_argument('--library',choices=sorted(inventory().get('libraries',{})))
    g=sub.add_parser('learn');g.add_argument('--store',required=True);g.add_argument('--name',required=True);g.add_argument('--domain',required=True);g.add_argument('--baseline',required=True);g.add_argument('--candidate',required=True);g.add_argument('--cases',required=True);g.add_argument('--fuel',type=int,default=10000)
    g=sub.add_parser('registry');g.add_argument('--store',required=True);g.add_argument('--output',choices=sorted(module.TYPES))
    for command in ('evidence','replay','recall','reuse'):
        g=sub.add_parser(command);g.add_argument('id');g.add_argument('--store',required=True)
        if command=='recall':g.add_argument('--out',required=True)
        if command=='reuse':g.add_argument('--inputs',default='{}');g.add_argument('--fuel',type=int)
    g=sub.add_parser('discover');g.add_argument('file');g.add_argument('--out')
    g=sub.add_parser('dispatch');g.add_argument('file');g.add_argument('--inputs',default='{}');g.add_argument('--fuel',type=int,default=10000)
    g=sub.add_parser('dispatch-receipt');g.add_argument('id');g.add_argument('--store',required=True);g.add_argument('--inputs',default='{}');g.add_argument('--fuel',type=int,default=10000)
    g=sub.add_parser('import-python');g.add_argument('file');g.add_argument('--entry',default='main');g.add_argument('--out',required=True)
    g=sub.add_parser('import-rust');g.add_argument('file');g.add_argument('--entry',default='main');g.add_argument('--out',required=True)
    g=sub.add_parser('compose');g.add_argument('files',nargs='+');g.add_argument('--out',required=True)
    g=sub.add_parser('state-init');g.add_argument('file');g.add_argument('--program',required=True);g.add_argument('--value',required=True)
    g=sub.add_parser('state-read');g.add_argument('file')
    g=sub.add_parser('state-step');g.add_argument('file');g.add_argument('--program',required=True);g.add_argument('--request',required=True);g.add_argument('--commit',action='store_true');g.add_argument('--expect');g.add_argument('--fuel',type=int,default=10000)
    g=sub.add_parser('audit-git');g.add_argument('repository');g.add_argument('--commit',required=True);g.add_argument('--out',required=True);g.add_argument('--include-programs',action='store_true');g.add_argument('--require-code-complete',action='store_true');g.add_argument('--require-90',action='store_true')
    g=sub.add_parser('check-app');g.add_argument('file')
    g=sub.add_parser('compile-app');g.add_argument('file');g.add_argument('--out',required=True)
    sub.add_parser('grammar');sub.add_parser('demo')
    a=parser.parse_args(argv)
    try:
        if a.command=='init':
            module_text.parse(TEMPLATE);write_new(a.file,TEMPLATE);out({'created':a.file});return 0
        if a.command=='dict':out(find_concepts(a.name,a.output,a.library));return 0
        if a.command=='grammar':
            if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
            print(syn_resources.read_text('docs/grammar.md'),end='');return 0
        if a.command=='demo':out(demo());return 0
        if a.command=='state-init':
            out(state_cap.initialize(a.file,cli.read(a.program),parse_json(a.value)));return 0
        if a.command=='state-read':
            out(state_cap.read(a.file));return 0
        if a.command=='state-step':
            out(state_cap.step(a.file,cli.read(a.program),parse_json(a.request),commit=a.commit,expect=a.expect,fuel=a.fuel));return 0
        if a.command=='check-app':
            out(hybrid.check(syn.load(a.file)));return 0
        if a.command=='compile-app':
            q=syn.load(a.file);source=hybrid.compile_app(q)
            write_new(a.out,source);out({'created':a.out,**hybrid.check(q)});return 0
        if a.command=='audit-git':
            r=migration.audit(a.repository,a.commit,a.include_programs)
            write_new(a.out,json.dumps(r,ensure_ascii=True,indent=2)+'\n')
            out({'created':a.out,'commit':r['commit'],'counts':r['counts'],'coverage':r['coverage'],'recognized_code_complete':r['recognized_code_complete'],'product_complete':False})
            return 2 if (a.require_code_complete and not r['recognized_code_complete']) or (a.require_90 and not r['coverage']['syntactic_90_pass']) else 0
        if a.command=='import-rust':
            with open(a.file,'rb') as stream: raw=stream.read(syn.MAX_BYTES+1)
            if len(raw)>syn.MAX_BYTES:syn.fail('E_SIZE',None,'Rust source too large')
            q,source_map=import_rust.translate(raw.decode('utf-8'),a.entry)
            write_new(a.out,as_text(q));out({'created':a.out,'base':module.identity(q),'source_map':source_map});return 0
        if a.command=='import-python':
            with open(a.file,'rb') as stream: raw=stream.read(syn.MAX_BYTES+1)
            if len(raw)>syn.MAX_BYTES:syn.fail('E_SIZE',None,'Python source too large')
            q=import_python.translate(raw.decode('utf-8'),a.entry)
            write_new(a.out,as_text(q));out({'created':a.out,'base':module.identity(q)});return 0
        if a.command=='compose':
            if not 2<=len(a.files)<=8:syn.fail('E_COMPOSE',None,'2..8 modules required')
            q,stages=compose.pipeline([cli.read(x) for x in a.files])
            write_new(a.out,as_text(q));out({'created':a.out,'base':module.identity(q),'stages':stages});return 0
        if a.command=='learn':
            r=generalize.evaluate(a.name,a.domain,cli.read(a.baseline),cli.read(a.candidate),syn.load(a.cases),a.fuel)
            identity=generalize.save(a.store,r)
            out({'id':identity,'status':r['status'],'metrics':r['metrics'],'evidence':r['evidence']})
            return 0 if r['status']=='measured_candidate' else 2
        if a.command=='registry':out(generalize.list_records(a.store,a.output));return 0
        if a.command=='evidence':out(generalize.load(a.store,a.id));return 0
        if a.command=='replay':
            r=generalize.verify(a.store,a.id);out({'id':a.id,'replayed':True,'status':r['status'],'metrics':r['metrics']});return 0
        if a.command in ('recall','reuse'):
            q=generalize.recall(a.store,a.id)
            if a.command=='recall':
                write_new(a.out,as_text(q));out({'created':a.out,'receipt':a.id,'candidate_id':module.identity(q)})
            else:out({'receipt':a.id,'result':run_program(q,parse_json(a.inputs),a.fuel)})
            return 0
        if a.command=='dispatch-receipt':
            out(guarded.from_receipt(a.store,a.id).run(parse_json(a.inputs),a.fuel));return 0
        if a.command in ('discover','dispatch'):
            q=cli.read(a.file);plan=guarded.Plan(q)
            if a.command=='dispatch':
                out(plan.run(parse_json(a.inputs),a.fuel));return 0
            d=plan.description()
            if d is None:out({'matched':False});return 2
            if a.out:write_new(a.out,as_text(d['candidate']))
            out({'matched':True,**d});return 0
        p=cli.read(a.file);b=cli.backend(p)
        if a.command=='check':out(inspect(p))
        elif a.command=='hash':out({'base':b.identity(p)})
        elif a.command=='run':out(run_program(p,parse_json(a.inputs),a.fuel))
        elif a.command=='compile':
            source=compiler.compile_program(p);write_new(a.out,source);out({'created':a.out,'source_hash':b.identity(p)})
        elif a.command=='inspect':out(inspect(p,a.target))
        elif a.command=='fill':
            q=fill(p,a.base,a.target,parse_json(a.replacement))
            write_new(a.out,as_text(q));out({'created':a.out,'base':a.base,'head':b.identity(q),'remaining_holes':b.validate(q)['holes']})
        elif a.command=='test':
            result=test_cases(p,syn.load(a.cases),a.fuel);out(result);return 0 if result['ok'] else 2
        elif a.command=='convert':
            content=json.dumps(p,indent=2,ensure_ascii=True)+'\n' if a.format=='json' else as_text(p)
            write_new(a.out,content);out({'created':a.out,'base':b.identity(p)})
        elif a.command=='synth':
            if b is not syn:syn.fail('E_FORMAT',None,'synthesis currently supports graph 0.1 only')
            out(select_syn.search(p,a.target,syn.load(a.cases),parse_json(a.constants),a.limit))
        return 0
    except (ValueError,OSError,TypeError,KeyError,RecursionError,SyntaxError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)},ensure_ascii=True),file=sys.stderr)
        return 1
if __name__=='__main__':sys.exit(main())
