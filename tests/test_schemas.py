import json, random, tempfile, subprocess, sys, unittest
from pathlib import Path
import module, module_text, cli, compiler, syn, pmv, build_pmv
from test_compiler import compiled
ROOT=Path(__file__).resolve().parents[1]
def parse(s):return module_text.parse(s)
class Schemas(unittest.TestCase):
    def test_roundtrip(self):
        p=cli.read('examples/records.synmt')
        self.assertEqual(p['syn'],'0.3')
        self.assertEqual(module.canonical(module_text.parse(module_text.render(p))),module.canonical(p))
        self.assertEqual(cli.decode(module.canonical(p)),p)
    def test_random(self):
        p=cli.read('examples/records.synmt');run=compiled(p)['run'];r=random.Random(137)
        for _ in range(500):
            x,y=r.randrange(-100,101),r.randrange(-100,101)
            inp={'x':x,'y':y};expected={'tag':'error','value':1} if x<0 else {'tag':'ok','value':{'x':x,'y':y}}
            a=module.execute(p,inp);self.assertEqual(a['value'],expected);self.assertEqual(a,run(inp))
    def test_input_and_access(self):
        p=parse('(module main (record P ((x Int) (y Bool))) (variant V ((ok P) (bad Int))) (fn main ((v V)) Int (body (if (is__V__ok v) (get__P__x (as__V__ok v)) (as__V__bad v)))))')
        run=compiled(p)['run']
        for v,expected in [({'tag':'ok','value':{'x':7,'y':False}},7),({'tag':'bad','value':9},9)]:
            self.assertEqual(module.execute(p,{'v':v}),run({'v':v}))
            self.assertEqual(run({'v':v})['value'],expected)
        for v in ({'tag':'ok','value':{'x':True,'y':False}},{'tag':'bad','value':False},{'tag':'unknown','value':1},{'tag':'bad','value':1,'extra':0}):
            with self.assertRaises(syn.SynError):module.execute(p,{'v':v})
    def test_wrong_tag(self):
        p=parse('(module main (variant V ((ok Int) (bad Bool))) (fn main () Int (body (as__V__ok (make__V__bad false)))))')
        ns=compiled(p)
        with self.assertRaises(syn.SynError) as a:module.execute(p)
        with self.assertRaises(ns['SynError']) as b:ns['run']()
        self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_nominal_types(self):
        for s in ('(module main (record A ((x Int))) (record B ((x Int))) (fn main ((x B)) Int (body (get__A__x x))))',
                  '(module main (record A ((x Int))) (fn main () A (body (make__A true))))',
                  '(module main (record A ((x Int))) (fn main () A (body (make__A))))',
                  '(module main (record A ((x A))) (fn main () Int (body 0)))',
                  '(module main (record A ((x B))) (record B ((x A))) (fn main () Int (body 0)))',
                  '(module main (record Int ((x Int))) (fn main () Int (body 0)))',
                  '(module main (record A ((x Int) (x Bool))) (fn main () Int (body 0)))'):
            with self.assertRaises(syn.SynError,msg=s):parse(s)
    def test_scoped_hole(self):
        p=parse('(module main (record P ((x Int))) (fn main ((x Int)) P (body (hole P))))')
        q=pmv.fill(p,module.identity(p),'main/body',['op','make__P',['var','x']])
        self.assertEqual(module.execute(q,{'x':5})['value'],{'x':5})
        with self.assertRaises(syn.SynError):pmv.fill(p,module.identity(p),'main/body',['const',1])
        self.assertIn('make__P',pmv.inspect(q)['schema_operations'])
    def test_fold_record(self):
        p=parse('(module main (record Stats ((total Int) (count Int))) (fn step ((a Stats) (x Int)) Stats (body (make__Stats (add (get__Stats__total a) x) (add (get__Stats__count a) 1)))) (fn main ((xs ListInt)) Stats (body (fold step (make__Stats 0 0) xs))))')
        self.assertEqual(module.execute(p,{'xs':[1,2,3]}),compiled(p)['run']({'xs':[1,2,3]}))
        self.assertEqual(module.execute(p,{'xs':[1,2,3]})['value'],{'total':6,'count':3})
    def test_no_global_leak(self):
        parse('(module main (record A ((x Int))) (fn main () A (body (make__A 1))))')
        with self.assertRaises(syn.SynError):parse('(module main (fn main () Int (body (get__A__x 1))))')
    def test_generalization_schema_identity(self):
        import generalize
        a=parse('(module main (record P ((x Int))) (fn main ((v P)) Int (body (get__P__x v))))')
        b=parse('(module main (record P ((x Bool))) (fn main ((v P)) Int (body 0)))')
        with self.assertRaises(syn.SynError):generalize.evaluate('different','different schema',a,b,[{'inputs':{'v':{'x':1}},'expected':1}])
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'records.synmt').write_bytes((ROOT/'examples/records.synmt').read_bytes())
            def cmd(*args):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True)
                return json.loads(r.stdout)
            a=cmd('run','records.synmt','--inputs','{"x":3,"y":4}')
            self.assertEqual(a['value'],{'tag':'ok','value':{'x':3,'y':4}})
            cmd('compile','records.synmt','--out','program.py')
            b=subprocess.run([sys.executable,'-I','program.py','--inputs','{"x":3,"y":4}'],cwd=d,capture_output=True,encoding='utf-8',check=True)
            self.assertEqual(json.loads(b.stdout),a)
if __name__=='__main__':unittest.main()
