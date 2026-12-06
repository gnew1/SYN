import json, random, tempfile, subprocess, sys, unittest, math
from pathlib import Path
import cli, compiler, syn, module, compiler_runtime
from test_module import C,V,O,P

def compiled(p):
    ns={'__name__':'compiled_test'}
    exec(compile(compiler.compile_program(p),'<SYN compiled>','exec'),ns)
    return ns
class Compiler(unittest.TestCase):
    def test_graph(self):
        p=cli.read('examples/affine.synt');r=compiled(p)['run']
        for n in range(300):self.assertEqual(r({'n':n}),{'value':syn.execute(p,{'n':n})})
    def test_modules(self):
        p=cli.read('examples/positive-squares.synmt');r=compiled(p)['run'];rng=random.Random(44)
        for _ in range(500):
            xs=[rng.randrange(-30,31) for _ in range(rng.randrange(40))]
            self.assertEqual(r({'xs':xs}),module.execute(p,{'xs':xs}))
    def test_recursion_fuel(self):
        p=cli.read('examples/factorial.synmt');ns=compiled(p)
        for n in range(20):self.assertEqual(ns['run']({'n':n}),module.execute(p,{'n':n}))
        for fuel in range(1,125):
            try:expected=module.execute(p,{'n':6},fuel)
            except syn.SynError as e:
                with self.assertRaises(ns['SynError']) as err:ns['run']({'n':6},fuel)
                self.assertEqual(err.exception.diagnostic,e.diagnostic)
            else:self.assertEqual(ns['run']({'n':6},fuel),expected)
    def test_other_forms(self):
        ps=[P(['while','i',C(0),O('lt',V('i'),C(10)),['assert',C(True),O('add',V('i'),C(1))]]),
            P(['if',C(False),O('div',C(1),C(0)),C(42)]),
            P(['let','x',O('mod',C(-7),C(3)),O('div',V('x'),C(2))]),
            P(O('push_bool',['list','Bool',C(False)],C(True)),ret='ListBool'),
            P(O('get_int',['list','Int',C(-3),C(5)],C(1))),
            P(O('len_bool',['list','Bool',C(True),C(False)]))]
        for p in ps:self.assertEqual(compiled(p)['run'](),module.execute(p))
    def test_all_primitives(self):
        values={'Int':C(2),'Bool':C(True),'ListInt':['list','Int',C(3),C(4),C(5)],'ListBool':['list','Bool',C(True),C(False),C(True)],'PairInt':O('pair_int',C(3),C(4)),'OptionInt':O('some_int',C(2)),'OptionBool':O('some_bool',C(False))}
        import module_text
        dictionary=json.loads(Path('semantic_dictionary.json').read_text())
        for n,(ins,ret,_) in module.OPS.items():
            entry=dictionary['primitives'][n]
            p=module_text.parse('(module main (fn main () '+ret+' (body '+entry['example']['source']+')))') if 'library' in entry else P(O(n,*[values[t] for t in ins]),ret=ret)
            self.assertEqual(compiled(p)['run'](),module.execute(p),n)
    def test_errors(self):
        for p,inputs in [(P(O('div',C(1),C(0))),{}),(P(C(1),ensures=[C(False)]),{}),
             (P(C(1),requires=[C(False)]),{}),(P(O('mul',C(1<<255),C(2))),{}),
             (P(V('x'),[['x','Int']]),{'x':True}),(P(O('get_int',['list','Int'],C(0))),{}),
             (P(['call','main']),{}),(P(['assert',C(False),C(1)]),{})]:
            ns=compiled(p)
            with self.assertRaises(syn.SynError) as e:module.execute(p,inputs)
            with self.assertRaises(ns['SynError']) as err:ns['run'](inputs)
            self.assertEqual(err.exception.diagnostic['code'],e.exception.diagnostic['code'])
    def test_holes_invalid(self):
        for p in [cli.read('examples/hole.syn'),P(['hole','Int']),P(O('add',C(True),C(1)))]:
            with self.assertRaises(syn.SynError):compiler.compile_program(p)
    def test_determinism(self):
        p=cli.read('examples/factorial.synmt')
        self.assertEqual(compiler.compile_program(p),compiler.compile_program(json.loads(module.canonical(p))))
    def test_isolated_bytecode(self):
        p=cli.read('examples/factorial.synmt');source=compiler.compile_program(p)
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'program.py';f.write_text(source)
            subprocess.run([sys.executable,'-I','-m','py_compile',str(f)],check=True,cwd=td)
            pyc=next((Path(td)/'__pycache__').glob('*.pyc'))
            for target in (f,pyc):
                r=subprocess.run([sys.executable,'-I',str(target),'--inputs','{"n":6}'],capture_output=True,text=True,check=True,cwd=td)
                self.assertEqual(json.loads(r.stdout),module.execute(p,{'n':6}))
    def test_mangled_names(self):
        p=P(V('class'),[['class','Int']]);p['functions']['while']=p['functions'].pop('main');p['entry']='while'
        self.assertEqual(compiled(p)['run']({'class':7})['value'],7)
if __name__=='__main__':unittest.main()
