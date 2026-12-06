import json, tempfile, subprocess, sys, unittest
from pathlib import Path
import generalize as gm
import module_text, module, syn, cli, build_pmv
ROOT=Path(__file__).resolve().parents[1]
def programs():return cli.read('examples/gm-fold.synmt'),cli.read('examples/gm-sum.synmt')
def record(cases=None):
    a,b=programs()
    return gm.evaluate('sum_bounded','All prefix sums fit in Int',a,b,syn.load('examples/gm-cases.json') if cases is None else cases)
class Generalize(unittest.TestCase):
    def test_admission(self):
        r=record();self.assertEqual(r['status'],'measured_candidate')
        self.assertEqual(r['metrics']['passed'],6)
        self.assertLess(r['metrics']['candidate_fuel'],r['metrics']['baseline_fuel'])
        self.assertLess(r['metrics']['candidate_bytes'],r['metrics']['baseline_bytes'])
    def test_counterexample(self):
        n=(1<<256)-1
        r=record([{'inputs':{'xs':[n,1,-1]},'expected':n}])
        self.assertEqual(r['status'],'counterexample')
        self.assertEqual(r['results'][0]['baseline']['error'],'E_VALUE')
        with tempfile.TemporaryDirectory() as td:
            identity=gm.save(td,r)
            self.assertEqual(gm.verify(td,identity),r)
            with self.assertRaises(syn.SynError):gm.recall(td,identity)
    def test_no_gain(self):
        a,_=programs()
        r=gm.evaluate('same','same',a,a,[{'inputs':{'xs':[1]},'expected':1}])
        self.assertEqual(r['status'],'not_beneficial')
    def test_signature_and_cases(self):
        a,b=programs();other=module_text.parse('(module main (fn main () Int (body 1)))')
        with self.assertRaises(syn.SynError):gm.evaluate('x','d',a,other,[{'inputs':{},'expected':1}])
        for cases in ([],[{'inputs':{},'error':'E_FUEL'}],[{'inputs':{},'expected':0}]*2):
            with self.assertRaises(syn.SynError):gm.evaluate('x','d',a,b,cases)
    def test_persistence(self):
        r=record()
        with tempfile.TemporaryDirectory() as td:
            i=gm.save(td,r);self.assertEqual(gm.save(td,r),i)
            self.assertEqual(gm.verify(td,i),r)
            self.assertEqual(module.execute(gm.recall(td,i),{'xs':[8,4]})['value'],12)
            self.assertEqual(gm.list_records(td,'Int')[0]['id'],i)
            self.assertEqual(gm.list_records(td,'Bool'),[])
            with self.assertRaises(syn.SynError):gm.load(td,'../x')
            path=Path(td)/(i+'.json');path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaises(syn.SynError):gm.load(td,i)
    def test_forged_evidence(self):
        r=record();r['metrics']['passed']=999
        with tempfile.TemporaryDirectory() as td:
            i=gm.save(td,r)
            with self.assertRaises(syn.SynError):gm.verify(td,i)
    def test_engine_version(self):
        r=record();r['engine']='obsolete'
        with tempfile.TemporaryDirectory() as td:
            i=gm.save(td,r)
            for fn in (gm.verify,gm.recall):
                with self.assertRaises(syn.SynError) as e:fn(td,i)
                self.assertEqual(e.exception.diagnostic['code'],'E_VERSION')
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            for n in ('gm-fold.synmt','gm-sum.synmt','gm-cases.json'):
                (d/n).write_bytes((ROOT/'examples'/n).read_bytes())
            def cmd(*args,code=0):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30)
                self.assertEqual(r.returncode,code,r.stderr+r.stdout);return json.loads(r.stdout)
            a=cmd('learn','--store','memory','--name','sum_bounded','--domain','All prefixes fit','--baseline','gm-fold.synmt','--candidate','gm-sum.synmt','--cases','gm-cases.json')
            i=a['id'];self.assertEqual(a['status'],'measured_candidate')
            self.assertTrue(cmd('replay',i,'--store','memory')['replayed'])
            self.assertEqual(cmd('reuse',i,'--store','memory','--inputs','{"xs":[5,8,5]}')['result']['value'],18)
            cmd('recall',i,'--store','memory','--out','recovered.synmt')
            self.assertEqual(cmd('hash','recovered.synmt')['base'],module.identity(programs()[1]))
            self.assertEqual(cmd('registry','--store','memory','--output','Int')[0]['id'],i)
if __name__=='__main__':unittest.main()
