import json, tempfile, subprocess, sys, unittest
from pathlib import Path
import pmv, syn, module_text, cli, build_pmv
ROOT=Path(__file__).resolve().parents[1]
class PMV(unittest.TestCase):
    def test_fill_module_scope(self):
        p=module_text.parse('(module main (fn main ((x Int)) Int (body (let y (hole Int) (add x y)))))')
        info=pmv.inspect(p);target=info['report']['holes'][0]['path']
        self.assertEqual(target,'main/body/2')
        q=pmv.fill(p,info['base'],target,['var','x'])
        self.assertEqual(pmv.run_program(q,{'x':21})['value'],42)
        self.assertFalse(pmv.inspect(p)['ready'])
        for base,row in [('stale',['const',1]),(info['base'],['const',True]),(info['base'],['var','y'])]:
            with self.assertRaises(syn.SynError):pmv.fill(p,base,target,row)
    def test_fill_contract_and_unused_binding(self):
        p=module_text.parse('(module main (fn main () Int (requires (hole Bool)) (body 7)))')
        q=pmv.fill(p,pmv.inspect(p)['base'],'main/requires/0',['const',True])
        self.assertEqual(pmv.run_program(q)['value'],7)
        p=module_text.parse('(module main (fn main () Int (body (let y (hole Int) 7))))')
        with self.assertRaises(syn.SynError):pmv.fill(p,pmv.inspect(p)['base'],'main/body/2',['const',False])
    def test_fill_graph(self):
        p=cli.read('examples/hole.syn')
        q=pmv.fill(p,pmv.inspect(p)['base'],'b',['const',2])
        self.assertEqual(pmv.run_program(q)['value'],42)
        with self.assertRaises(syn.SynError):pmv.fill(p,pmv.inspect(p)['base'],'a',['const',2])
    def test_cases(self):
        p=module_text.parse(pmv.TEMPLATE)
        r=pmv.test_cases(p,syn.load('examples/pmv-cases.json'))
        self.assertEqual((r['passed'],r['total']),(4,4))
        self.assertFalse(pmv.test_cases(p,[{'inputs':{'xs':[1]},'expected':True}])['ok'])
        with self.assertRaises(syn.SynError):pmv.test_cases(p,[])
    def test_dictionary(self):
        self.assertEqual(pmv.find_concepts('sum_int')['definition']['signature']['output'],'Int')
        self.assertTrue(all(x['signature']['output']=='OptionInt' for x in pmv.find_concepts(output='OptionInt')['concepts']))
    def test_demo(self):self.assertTrue(pmv.demo()['ok'])
    def test_reproducible_build(self):self.assertEqual(build_pmv.build(),build_pmv.build())
    def test_clean_distribution(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            def cmd(*args,code=0):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30)
                self.assertEqual(r.returncode,code,r.stderr+r.stdout);return r
            def result(*args):return json.loads(cmd(*args).stdout)
            self.assertIn('0.18.0',cmd('--version').stdout)
            self.assertTrue(result('demo')['ok'])
            self.assertEqual(result('dict','sum_int')['name'],'sum_int')
            grammar=cmd('grammar').stdout
            self.assertIn('lexical',grammar)
            self.assertIn('\u0393',grammar)
            result('init','main.synmt')
            original=(d/'main.synmt').read_bytes()
            cmd('init','main.synmt',code=1);self.assertEqual((d/'main.synmt').read_bytes(),original)
            info=result('check','main.synmt');self.assertTrue(info['ready'])
            self.assertEqual(result('run','main.synmt','--inputs','{"xs":[5,8,5]}')['value'],18)
            (d/'cases.json').write_bytes((ROOT/'examples/pmv-cases.json').read_bytes())
            self.assertEqual(result('test','main.synmt','--cases','cases.json')['passed'],4)
            (d/'bad.json').write_text('[{"inputs":{"xs":[1]},"expected":2}]')
            self.assertFalse(json.loads(cmd('test','main.synmt','--cases','bad.json',code=2).stdout)['ok'])
            result('convert','main.synmt','--format','json','--out','main.synm')
            self.assertEqual(result('hash','main.synm')['base'],info['base'])
            result('compile','main.synm','--out','program.py')
            cmd('compile','main.synm','--out','program.py',code=1)
            r=subprocess.run([sys.executable,'-I','program.py','--inputs','{"xs":[5,8,5]}'],cwd=d,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(r.stdout)['value'],18)
            (d/'hole.synmt').write_text('(module main (fn main () Int (body (hole Int))))')
            base=result('inspect','hole.synmt')['base']
            cmd('fill','hole.synmt','--base','stale','--target','main/body','--replacement','["const",42]','--out','bad.synmt',code=1)
            self.assertFalse((d/'bad.synmt').exists())
            result('fill','hole.synmt','--base',base,'--target','main/body','--replacement','["const",42]','--out','fixed.synmt')
            self.assertEqual(result('run','fixed.synmt')['value'],42)
            (d/'graph.syn').write_bytes((ROOT/'examples/hole.syn').read_bytes())
            (d/'graph-cases.json').write_bytes((ROOT/'examples/hole-cases.json').read_bytes())
            self.assertEqual(result('synth','graph.syn','--target','b','--cases','graph-cases.json','--constants','[1,2,3]')['matches'],[['const',2]])
            self.assertEqual((d/'main.synmt').read_bytes(),original)
if __name__=='__main__':unittest.main()
