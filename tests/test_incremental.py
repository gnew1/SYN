import random
import unittest
from unittest.mock import patch
import syn
import compact
from agent import Session

class Incremental(unittest.TestCase):
    def test_only_changed_nodes_checked(self):
        p=syn.load('examples/affine.syn'); s=Session(p)
        with patch('syn.check_node', wraps=syn.check_node) as check, patch('syn.validate', side_effect=AssertionError('unexpected full validation')):
            receipt=s.apply(s.fingerprint,{'a':['const',9]})
            self.assertEqual(check.call_count,1)
        self.assertEqual(receipt['checked'],1)
        self.assertFalse(receipt['topology_changed'])
        self.assertEqual(s.fingerprint,syn.identity(s.snapshot()))
    def test_forward_reference_rejected(self):
        s=Session(syn.load('examples/affine.syn')); h=s.fingerprint
        with self.assertRaises(syn.SynError) as e: s.apply(h,{'a':['add','out','d']})
        self.assertEqual(e.exception.diagnostic['code'],'E_REF')
        self.assertEqual(s.fingerprint,h)
    def test_type_change_even_if_unreferenced(self):
        s=Session({'syn':'0.1','nodes':{'x':['const',1],'y':['const',2]},'root':'y'})
        with self.assertRaises(syn.SynError): s.apply(s.fingerprint,{'x':['const',True]})
    def test_holes_and_new_inputs(self):
        s=Session(syn.load('examples/hole.syn'))
        s.apply(s.fingerprint,{'b':['input','Int']})
        self.assertEqual(s.run({'b':2})['value'],42)
        s.apply(s.fingerprint,{'b':['hole','Int']})
        with self.assertRaises(syn.SynError): s.run()
        s.apply(s.fingerprint,{'b':['const',3]})
        self.assertEqual(s.run()['value'],63)
    def test_random_edits_against_full_oracle(self):
        r=random.Random(67); nodes={'a':['const',1],'b':['const',2]}
        for i in range(50):
            keys=list(nodes);nodes['n'+str(i)]=['add',r.choice(keys),r.choice(keys)]
        s=Session({'syn':'0.1','nodes':nodes,'root':'n49'})
        keys=list(nodes)
        for _ in range(500):
            i=r.randrange(len(keys)); n=keys[i]
            row=['const',r.randrange(-10,11)] if i<2 or r.randrange(3)==0 else ['add',r.choice(keys[:i]),r.choice(keys[:i])]
            s.apply(s.fingerprint,{n:row})
            q=s.snapshot()
            self.assertEqual(s.fingerprint,syn.identity(q))
            self.assertEqual(s.run()['value'],syn.execute(q))
    def test_bad_edits_atomic(self):
        s=Session(syn.load('examples/affine.syn')); h=s.fingerprint; old=s.snapshot(); s.run({'n':10})
        for row in [[],['add','d'],['const',[]],['not','n'],['const',1<<256],['unknown'],['add','d','out']]:
            with self.assertRaises(syn.SynError): s.apply(h,{'a':row})
            self.assertEqual(s.snapshot(),old)
            self.assertEqual(s.run({'n':10})['evaluated'],0)
class Compact(unittest.TestCase):
    def test_roundtrip(self):
        for name in ['affine','hole']:
            p=syn.load('examples/'+name+'.syn')
            self.assertEqual(syn.canonical(compact.parse(compact.render(p))),syn.canonical(p))
    def test_bool_and_boundaries(self):
        p={'syn':'0.1','nodes':{'a':['const',True],'b':['const',-(1<<255)],'c':['const',(1<<256)-1],'r':['select_int','a','b','c']},'root':'r'}
        self.assertEqual(compact.parse(compact.render(p)),p)
    def test_invalid(self):
        for txt in ['SYN 0.1\na = const 1\na = const 2\nreturn a','SYN 0.1\na = const 01\nreturn a','SYN 0.1\na = const 1\nreturn a\nx = const 2','SYN 0.1\na = add a a\nreturn a','SYN 0.1\na = const 1','SYN 0.1\na = const __import__("os")\nreturn a']:
            with self.assertRaises(syn.SynError): compact.parse(txt)
if __name__=='__main__': unittest.main()
