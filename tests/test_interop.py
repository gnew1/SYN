import json, random, tempfile, subprocess, sys, unittest
from pathlib import Path
import module, module_text, cli, syn, import_python, compose, build_pmv
from test_compiler import compiled
ROOT=Path(__file__).resolve().parents[1]
def parse(s):return module_text.parse(s)
class Interop(unittest.TestCase):
    def test_import_reference(self):
        src=(ROOT/'examples/import_example.py').read_text()
        p=import_python.translate(src);run=compiled(p)['run'];r=random.Random(44)
        # Trusted fixture only: importer never executes original source.
        ns={};exec(src,ns)
        for _ in range(500):
            x=r.randrange(-10000,10001);a=module.execute(p,{'x':x})
            self.assertEqual(a['value'],ns['main'](x));self.assertEqual(a,run({'x':x}))
    def test_lazy_boolean(self):
        p=import_python.translate('def main(x: int) -> bool:\n    return x != 0 and 1 // x == 1\n')
        for x,e in [(0,False),(1,True),(2,False),(-1,False)]:
            self.assertEqual(module.execute(p,{'x':x})['value'],e)
    def test_collections(self):
        p=import_python.translate('def main(xs: list[int]) -> int:\n    return sum(xs) + len(xs)\n')
        self.assertEqual(module.execute(p,{'xs':[1,2,3]})['value'],9)
        p=import_python.translate('def main(xs: list[bool]) -> int:\n    return len(xs)\n')
        self.assertEqual(compiled(p)['run']({'xs':[True,False]})['value'],2)
    def test_recursion(self):
        p=import_python.translate('def main(n: int) -> int:\n    if n == 0:\n        return 1\n    else:\n        return n * main(n-1)\n')
        self.assertEqual(module.execute(p,{'n':6})['value'],720)
    def test_rejection(self):
        for s in ('import os\n','@decorator\ndef main()->int:\n return 1','def main(x=2)->int:\n return x',
                  'def main()->int:\n return open("file")','def main()->int:\n return 1.2','def main()->int:\n x=1\n x=2\n return x',
                  'def main(x:int)->int:\n return x+True','def main(sum:int)->int:\n return sum',
                  'def main(x:int)->int:\n if x:\n  return 1\n else:\n  return 0',
                  'def main()->int:\n return [][0]','def main()->int:\n return (lambda: 1)()'):
            with self.assertRaises(syn.SynError,msg=s):import_python.translate(s)
    def test_composition(self):
        p=import_python.translate((ROOT/'examples/import_example.py').read_text())
        q=cli.read('examples/compose_increment.synmt');r,stages=compose.pipeline([p,q,q]);run=compiled(r)['run']
        self.assertEqual(len(stages),3)
        for x in range(-20,21):
            a=module.execute(r,{'x':x});expected=module.execute(p,{'x':x})['value']+2
            self.assertEqual(a['value'],expected);self.assertEqual(a,run({'x':x}))
    def test_schema_pipeline(self):
        a=parse('(module main (record P ((x Int))) (fn main ((x Int)) P (body (make__P x))))')
        b=parse('(module main (record P ((x Int))) (fn main ((p P)) Int (body (get__P__x p))))')
        q,_=compose.pipeline([a,b])
        self.assertEqual(compiled(q)['run']({'x':8})['value'],8)
        bad=parse('(module main (record P ((x Bool))) (fn main ((p P)) Bool (body (get__P__x p))))')
        with self.assertRaises(syn.SynError):compose.pipeline([a,bad])
    def test_contract_retained(self):
        a=parse('(module main (fn main ((x Int)) Int (requires (lt 0 x)) (body x)))')
        b=parse('(module main (fn main ((x Int)) Int (ensures (lt 0 result)) (body (sub x 1))))')
        q,_=compose.pipeline([a,b])
        for x,code in [(0,'E_PRE'),(1,'E_POST')]:
            with self.assertRaises(syn.SynError) as e:module.execute(q,{'x':x})
            self.assertEqual(e.exception.diagnostic['code'],code)
        self.assertEqual(module.execute(q,{'x':3})['value'],2)
    def test_type_mismatch(self):
        a=parse('(module main (fn main () Bool (body true)))')
        b=cli.read('examples/compose_increment.synmt')
        with self.assertRaises(syn.SynError):compose.pipeline([a,b])
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            for n in ('import_example.py','compose_increment.synmt'):(d/n).write_bytes((ROOT/'examples'/n).read_bytes())
            def cmd(*args):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True)
                return json.loads(r.stdout)
            cmd('import-python','import_example.py','--out','imported.synmt')
            cmd('compose','imported.synmt','compose_increment.synmt','--out','pipeline.synmt')
            self.assertEqual(cmd('run','pipeline.synmt','--inputs','{"x":3}')['value'],10)
            cmd('compile','pipeline.synmt','--out','compiled.py')
            r=subprocess.run([sys.executable,'-I','compiled.py','--inputs','{"x":3}'],cwd=d,capture_output=True,encoding='utf-8',check=True)
            self.assertEqual(json.loads(r.stdout)['value'],10)
if __name__=='__main__':unittest.main()
