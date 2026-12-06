import json, random, unittest
from pathlib import Path
import syn
from agent import Session

class Kernel(unittest.TestCase):
    def test_affine(self):
        r=random.Random(44)
        for _ in range(1000):
            n,d,a,b=r.randrange(300),r.randrange(1,30),r.randrange(-30,30),r.randrange(-30,30)
            q={'syn':'0.1','nodes':{k:['const',v] for k,v in zip('ndab',(n,d,a,b))},'root':'out'}
            q['nodes']['out']=['affine_sum','n','d','a','b']
            self.assertEqual(syn.execute(q),sum(a*x+b for x in range(n) if x%d==0))
    def test_hole(self):
        p=syn.load('examples/hole.syn')
        self.assertEqual(syn.validate(p)['holes'],['b'])
        with self.assertRaises(syn.SynError): syn.execute(p)
        self.assertEqual(syn.execute(syn.patch(p,'b',['const',2])),42)
    def test_invalid(self):
        p=syn.load('examples/invalid.syn')
        with self.assertRaises(syn.SynError) as c: syn.validate(p)
        self.assertEqual(c.exception.diagnostic['code'],'E_TYPE')
        self.assertEqual(syn.execute(syn.patch(p,'b',['const',2])),42)
    def test_duplicate(self):
        with self.assertRaises(syn.SynError): json.loads('{"x":1,"x":2}',object_pairs_hook=syn.unique)
    def test_overflow(self):
        with self.assertRaises(syn.SynError): syn.execute({'syn':'0.1','nodes':{'x':['const',1<<255],'out':['mul','x','x']},'root':'out'})
    def test_input_domain(self):
        p=syn.load('examples/affine.syn')
        for bad in ({},{'n':True},{'n':1<<256},{'n':-1},{'n':1,'other':1}):
            with self.assertRaises(syn.SynError): syn.execute(p,bad)
    def test_dictionary(self):
        d=json.loads(Path('dictionary.json').read_text())
        self.assertEqual(set(d['operations']),set(syn.OPS)|{'const','input','hole'})
        for n,(sig,t,_) in syn.OPS.items():
            self.assertEqual(d['operations'][n]['inputs'],list(sig))
            self.assertEqual(d['operations'][n]['output'],t)
    def test_export(self):
        p=syn.load('examples/affine.syn'); ns={}
        exec(syn.export_python(p),ns)
        self.assertEqual(ns['run']({'n':100}),syn.execute(p,{'n':100}))
    def test_cycle(self):
        p=syn.load('examples/hole.syn'); p['nodes']['a']=['add','answer','b']
        with self.assertRaises(syn.SynError): syn.validate(p)
    def test_identity(self):
        p=syn.load('examples/affine.syn')
        self.assertEqual(syn.identity(p),syn.identity(json.loads(syn.canonical(p))))
class Agent(unittest.TestCase):
    def test_patch_and_cache(self):
        s=Session(syn.load('examples/hole.syn')); base=s.fingerprint
        s.apply(base,{'b':['const',2]})
        self.assertEqual(s.run()['value'],42)
        self.assertEqual(s.run()['evaluated'],0)
        s.apply(s.fingerprint,{'b':['const',3]})
        r=s.run()
        self.assertEqual((r['value'],r['evaluated'],r['reused']),(63,2,1))
    def test_stale(self):
        s=Session(syn.load('examples/hole.syn'))
        with self.assertRaises(syn.SynError) as e: s.apply('stale',{'b':['const',2]})
        self.assertEqual(e.exception.diagnostic['code'],'E_STALE')
    def test_atomic(self):
        s=Session(syn.load('examples/hole.syn')); old=s.snapshot(); h=s.fingerprint
        with self.assertRaises(syn.SynError): s.apply(h,{'a':['const',5],'b':['const',True]})
        self.assertEqual(s.snapshot(),old); self.assertEqual(s.fingerprint,h)
    def test_input_changes(self):
        s=Session(syn.load('examples/affine.syn'))
        for n in [10,10,20,20,0,100,10]:
            r=s.run({'n':n})
            self.assertEqual(r['value'],syn.execute(s.snapshot(),{'n':n}))
        self.assertEqual(s.run({'n':10})['evaluated'],0)
    def test_budget(self):
        s=Session(syn.load('examples/affine.syn'))
        with self.assertRaises(syn.SynError): s.run({'n':10},budget=1)
        self.assertEqual(s.run({'n':10})['evaluated'],5)
        self.assertEqual(s.run({'n':10},budget=0)['evaluated'],0)
    def test_context_is_copy(self):
        s=Session(syn.load('examples/hole.syn'))
        v=s.inspect('b',1); self.assertGreater(v['omitted'],0)
        v['nodes']['b']['definition'][0]='const'
        self.assertEqual(s.snapshot()['nodes']['b'],['hole','Int'])
    def test_rewire(self):
        p={'syn':'0.1','nodes':{'a':['const',3],'b':['const',4],'x':['mul','a','a'],'y':['add','x','b']},'root':'y'}
        s=Session(p); self.assertEqual(s.run()['value'],13)
        s.apply(s.fingerprint,{'x':['mul','b','b']})
        self.assertEqual(s.run()['value'],20)
        s.apply(s.fingerprint,{'b':['const',5]})
        self.assertEqual(s.run()['value'],30)
    def test_failed_runtime_not_cached(self):
        s=Session(syn.load('examples/affine.syn'))
        self.assertEqual(s.run({'n':10})['value'],118)
        with self.assertRaises(syn.SynError): s.run({'n':-1})
        self.assertEqual(s.run({'n':10})['evaluated'],0)
if __name__=='__main__': unittest.main()
