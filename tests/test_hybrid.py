import copy,json,tempfile,subprocess,sys,unittest,shutil
from pathlib import Path
import hybrid,syn,build_pmv,migration
import test_migration
ROOT=Path(__file__).resolve().parents[1]
def app():return json.loads((ROOT/'examples/hybrid-application.synapp').read_text())
def compiled(a):
    ns={'__name__':'fixture'}
    exec(compile(hybrid.compile_app(a),'<compiled fixture>','exec'),ns)
    return ns
class Hybrid(unittest.TestCase):
    def test_explicit_binding(self):
        a=app();ns=compiled(a);calls=[]
        def fixture(p,s):
            calls.append((p,s));return p=='61' and s=='62'
        inputs={'progress':10000,'payload':'61','signature':'62'}
        for kw in ({},{'allowed':['verify_signature']},{'adapters':{'verify_signature':fixture}}):
            with self.assertRaises(ns['SynError']) as e:ns['run_app'](inputs,**kw)
            self.assertEqual(e.exception.diagnostic['code'],'E_CAP')
        self.assertEqual(calls,[])
        x=ns['run_app'](inputs,adapters={'verify_signature':fixture},allowed=['verify_signature'])
        self.assertTrue(x['value']);self.assertEqual(calls,[('61','62')])
        self.assertEqual(x['capabilities_called'],[{'step':'verified','capability':'verify_signature'}])
        # Synthetic binding is NOT cryptographic verification.
        self.assertFalse(ns['run_app']({**inputs,'progress':20},adapters={'verify_signature':fixture},allowed=['verify_signature'])['value'])
    def test_preflight_and_return_type(self):
        ns=compiled(app());calls=[]
        def invalid(*args):calls.append(args);return 1
        kw={'adapters':{'verify_signature':invalid},'allowed':['verify_signature']}
        with self.assertRaises(ns['SynError']):ns['run_app']({'progress':True,'payload':'61','signature':'62'},**kw)
        self.assertEqual(calls,[])
        with self.assertRaises(ns['SynError']):ns['run_app']({'progress':10000,'payload':'61','signature':'62'},**kw)
        self.assertEqual(len(calls),1)
    def test_host_exception(self):
        ns=compiled(app())
        def bad(*a):raise RuntimeError('private detail')
        with self.assertRaises(ns['SynError']) as e:ns['run_app']({'progress':1,'payload':'','signature':''},adapters={'verify_signature':bad},allowed=['verify_signature'])
        self.assertEqual(e.exception.diagnostic['code'],'E_HOST')
        self.assertNotIn('private detail',str(e.exception))
    def test_invalid_graphs(self):
        edits=[lambda a:a['steps'][0].update(args=['verified']),
               lambda a:a['steps'][1].update(args=['progress','signature']),
               lambda a:a['steps'][1].update(target='unknown'),
               lambda a:a['steps'][0].update(id='progress'),
               lambda a:a['capabilities']['verify_signature'].update(charge=0),
               lambda a:a['capabilities']['verify_signature'].update(effect='shell'),
               lambda a:a['modules']['rules']['functions']['eligible'].update(body=['hole','Bool'])]
        for edit in edits:
            a=app();edit(a)
            with self.assertRaises(syn.SynError):hybrid.compile_app(a)
    def test_guarded_host(self):
        a=app();a['inputs'].append(['denied','Bool'])
        a['steps'][1].update(when='complete',otherwise='denied')
        ns=compiled(a);calls=[]
        def fixture(*args):calls.append(args);return True
        kw={'adapters':{'verify_signature':fixture},'allowed':['verify_signature']}
        inp={'progress':1,'payload':'61','signature':'62','denied':False}
        x=ns['run_app'](inp,**kw)
        self.assertFalse(x['value']);self.assertEqual(calls,[]);self.assertEqual(x['capabilities_called'],[])
        y=ns['run_app']({**inp,'progress':10000},**kw)
        self.assertTrue(y['value']);self.assertEqual(len(calls),1)
        self.assertGreater(y['fuel_used'],x['fuel_used'])
        with self.assertRaises(ns['SynError']):ns['run_app'](inp)
    def test_guard_validation(self):
        for guard,fallback in [('progress','denied'),('accepted','denied'),('complete','payload'),('complete','verified'),([], 'denied')]:
            a=app();a['inputs'].append(['denied','Bool']);a['steps'][1].update(when=guard,otherwise=fallback)
            with self.assertRaises(syn.SynError):hybrid.compile_app(a)
        a=app();a['steps'][1]['when']='complete'
        with self.assertRaises(syn.SynError):hybrid.compile_app(a)
    def test_guarded_pure_step(self):
        a=app();a['capabilities']={};a['inputs']=[['progress','Int'],['enabled','Bool'],['fallback','Bool']]
        a['steps']=a['steps'][:1];a['output']='complete'
        a['steps'][0].update(when='enabled',otherwise='fallback')
        ns=compiled(a)
        self.assertFalse(ns['run']({'progress':10000,'enabled':False,'fallback':False})['value'])
        self.assertTrue(ns['run']({'progress':10000,'enabled':True,'fallback':False})['value'])
    def test_pure_app(self):
        a=app();a['capabilities']={};a['steps']=a['steps'][:1];a['output']='complete'
        ns=compiled(a)
        self.assertTrue(ns['run']({'progress':10000,'payload':'','signature':''})['value'])
        self.assertEqual(hybrid.check(a)['host_steps'],0)
        self.assertEqual(hybrid.compile_app(a),hybrid.compile_app(json.loads(json.dumps(a))))
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);z=d/'syn.pyz';z.write_bytes(build_pmv.build())
            (d/'app.synapp').write_text(json.dumps(app()),encoding='utf-8')
            def cmd(*a):return json.loads(subprocess.run([sys.executable,'-I',str(z),*a],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            self.assertEqual(cmd('check-app','app.synapp')['syn_steps'],2)
            cmd('compile-app','app.synapp','--out','app.py')
            # Isolated execution uses an explicitly supplied test adapter.
            runner=d/'runner.py';runner.write_text("import runpy\nns=runpy.run_path('app.py')\nprint(ns['run_app']({'progress':10000,'payload':'61','signature':'62'},allowed=['verify_signature'],adapters={'verify_signature':lambda p,s: True})['value'])\n")
            r=subprocess.run([sys.executable,'-I',str(runner)],cwd=d,capture_output=True,text=True,check=True,timeout=30)
            self.assertEqual(r.stdout.strip(),'True')
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_coverage_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo'
            good=b'fn main(x:u64)->u64 { x+1 }'
            bad=b'use std::io;'
            sha=test_migration.Migration().make_repo(root,{'a.rs':good,'b.rs':bad,'README.md':b'ignored documentation'*100})
            r=migration.audit(root,sha)
            self.assertEqual(r['coverage']['source_bytes'],len(good)+len(bad))
            self.assertEqual(r['coverage']['translated_bytes'],len(good))
            self.assertFalse(r['coverage']['syntactic_90_pass'])
if __name__=='__main__':unittest.main()
