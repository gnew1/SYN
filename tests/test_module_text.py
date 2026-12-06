import json, random, unittest
from pathlib import Path
import syn, module, module_text, cli
from test_module import C,V,O,P

class ModuleText(unittest.TestCase):
    def test_examples(self):
        for n,args,expected in [('positive-squares',{'xs':[-3,2,4,0]},20),('factorial',{'n':6},720)]:
            p=cli.read('examples/'+n+'.synmt')
            self.assertEqual(module.identity(p),module.identity(syn.load('examples/'+n+'.synm')))
            self.assertEqual(module.execute(p,args)['value'],expected)
            self.assertEqual(module_text.parse(module_text.render(p)),p)
    def test_all_forms(self):
        p=P(['while','i',C(0),O('lt',V('i'),V('n')),['assert',C(True),['let','j',V('i'),O('add',V('j'),C(1))]]],[['n','Int']],requires=[],ensures=[])
        self.assertEqual(module_text.parse(module_text.render(p)),p)
        self.assertEqual(module.execute(p,{'n':3})['value'],3)
        p=P(['if',C(True),O('get_int',['list','Int',C(-2)],C(0)),['hole','Int']])
        self.assertEqual(module_text.parse(module_text.render(p)),p)
    def test_reserved_literal_names(self):
        p=P(V('true'),[['true','Int']])
        self.assertEqual(module_text.parse(module_text.render(p)),p)
        self.assertEqual(module.execute(p,{'true':9})['value'],9)
    def test_random(self):
        r=random.Random(789)
        for _ in range(300):
            p=P(O('add',C(r.randrange(-1000,1001)),O('mul',C(r.randrange(-100,101)),C(r.randrange(-100,101)))))
            q=module_text.parse(module_text.render(p))
            self.assertEqual(module.canonical(q),module.canonical(p))
            self.assertEqual(module.execute(q),module.execute(p))
    def test_invalid(self):
        for text in ['','(module main','(module main))','(module main (fn main () Int (body 01)))','(module main (fn main () Int (body 1x)))','(module main (fn main () Int (body (unknown 1))))','(module main (fn main () Int (body true)))','(module main (fn main () Int (body 1) (body 2)))','(module main (fn main () Int (body 1)) (fn main () Int (body 2)))','(module main (fn main () Int (body "x")))','('*65+')'*65]:
            with self.assertRaises(syn.SynError,msg=text):module_text.parse(text)
    def test_unified_cli(self):
        for file in ['examples/affine.syn','examples/affine.synt','examples/factorial.synm','examples/factorial.synmt']:
            p=cli.read(file)
            self.assertEqual(cli.decode(json.dumps(p).encode()),p)
        with self.assertRaises(syn.SynError):cli.decode(b'{"syn":"9"}')
        with self.assertRaises(syn.SynError):cli.decode(b'{"syn":"0.1","syn":"0.2"}')
if __name__=='__main__':unittest.main()
