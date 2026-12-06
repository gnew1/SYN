import json,random,tempfile,subprocess,sys,unittest
from pathlib import Path
import module,module_text,cli,syn,build_pmv
from test_compiler import compiled
ROOT=Path(__file__).resolve().parents[1]
def parse(s):return module_text.parse(s)
class Collections(unittest.TestCase):
    def test_record_index(self):
        p=cli.read('examples/record-collection.synmt');run=compiled(p)['run']
        self.assertEqual(module_text.parse(module_text.render(p)),p)
        state={'tasks':[],'index':[]}
        rng=random.Random(44)
        for i in range(32):
            task={'id':'t'+str(31-i),'progress':rng.randrange(10001)}
            inp={'state':state,**task};a=module.execute(p,inp);self.assertEqual(a,run(inp))
            expected={'tasks':state['tasks']+[task],'index':sorted(state['index']+[[task['id'],task]])}
            self.assertEqual(a['value'],expected);state=expected
        with self.assertRaises(syn.SynError):module.execute(p,{'state':state,'id':'new','progress':1})
    def test_sequence_fold_filter_map(self):
        p=parse('(module main (record T ((x Int))) (sequence S ((item T))) (fn positive ((t T)) Bool (body (lt 0 (get__T__x t)))) (fn number ((t T)) Int (body (get__T__x t))) (fn main ((xs S)) ListInt (body (map number (filter positive xs)))))')
        inp={'xs':[{'x':-1},{'x':4},{'x':0},{'x':5}]}
        self.assertEqual(module.execute(p,inp)['value'],[4,5]);self.assertEqual(module.execute(p,inp),compiled(p)['run'](inp))
        q=parse('(module main (record T ((x Int))) (sequence S ((item T))) (fn step ((a Int) (t T)) Int (body (add a (get__T__x t)))) (fn main ((xs S)) Int (body (fold step 0 xs))))')
        self.assertEqual(module.execute(q,inp)['value'],8);self.assertEqual(module.execute(q,inp),compiled(q)['run'](inp))
    def test_dictionary_order_and_replace(self):
        p=parse('(module main (dictionary D ((key Int) (value Text))) (fn main ((d D)) D (body (remove__D (put__D d 2 "new") 3))))')
        inp={'d':[[3,'three'],[2,'old'],[1,'one']]}
        self.assertEqual(module.execute(p,inp)['value'],[[1,'one'],[2,'new']]);self.assertEqual(module.execute(p,inp),compiled(p)['run'](inp))
        q=parse('(module main (dictionary D ((key Int) (value Text))) (fn main ((d D)) Text (body (lookup__D d 2))))')
        self.assertEqual(module.execute(q,inp)['value'],'old')
        with self.assertRaises(syn.SynError):module.execute(q,{'d':[]})
    def test_constructors(self):
        p=parse('(module main (sequence S ((item Bytes))) (fn main () S (body (replace__S (append__S (empty__S) (hex_decode "01")) 0 (hex_decode "02")))))')
        self.assertEqual(module.execute(p)['value'],['02']);self.assertEqual(module.execute(p),compiled(p)['run']())
        p=parse('(module main (sequence S ((item Int))) (fn main ((xs S)) Int (body (at__S xs 0))))')
        self.assertEqual(module.execute(p,{'xs':[3]})['value'],3)
        for xs in ([],[True],[0]*33):
            with self.assertRaises(syn.SynError):module.execute(p,{'xs':xs})
    def test_rejections(self):
        for s in ('(module main (sequence S ((item S))) (fn main () Int (body 0)))',
                  '(module main (dictionary D ((key Bool) (value Int))) (fn main () Int (body 0)))',
                  '(module main (sequence S ((other Int))) (fn main () Int (body 0)))',
                  '(module main (sequence A ((item Int))) (sequence B ((item Int))) (fn main ((xs A)) B (body xs)))',
                  '(module main (dictionary D ((key Text) (value Int))) (fn main ((d D)) Int (body (fold main 0 d))))'):
            with self.assertRaises(syn.SynError,msg=s):parse(s)
        p=parse('(module main (dictionary D ((key Text) (value Int))) (fn main ((d D)) D (body d)))')
        ns=compiled(p)
        for d in ([['a',1],['a',2]], [['a',True]], [['a']], {'a':1}):
            with self.assertRaises(syn.SynError) as a:module.execute(p,{'d':d})
            with self.assertRaises(ns['SynError']) as b:ns['run']({'d':d})
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'update.synmt').write_bytes((ROOT/'examples/record-collection.synmt').read_bytes())
            inp=json.dumps({'state':{'tasks':[],'index':[]},'id':'t1','progress':50})
            def cmd(*a):return json.loads(subprocess.run([sys.executable,'-I',str(app),*a],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            x=cmd('run','update.synmt','--inputs',inp);cmd('compile','update.synmt','--out','compiled.py')
            y=json.loads(subprocess.run([sys.executable,'-I','compiled.py','--inputs',inp],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            self.assertEqual(x,y);self.assertEqual(x['value']['index'][0][0],'t1')
if __name__=='__main__':unittest.main()
