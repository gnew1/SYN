import json, random, math, unittest
from pathlib import Path
import module
import syn
import select_syn
def C(x):return ['const',x]
def V(x):return ['var',x]
def O(n,*a):return ['op',n,*a]
def P(body,params=None,ret='Int',**kw):
    return {'syn':'0.2','entry':'main','functions':{'main':{'params':params or [],'returns':ret,'body':body,**kw}}}
class Modules(unittest.TestCase):
    def test_collection_pipeline(self):
        p=syn.load('examples/positive-squares.synm');r=random.Random(918)
        for _ in range(500):
            xs=[r.randrange(-50,51) for _ in range(r.randrange(30))]
            self.assertEqual(module.execute(p,{'xs':xs})['value'],sum(x*x for x in xs if x>0))
    def test_recursion(self):
        p=syn.load('examples/factorial.synm')
        for n in range(20):self.assertEqual(module.execute(p,{'n':n})['value'],math.factorial(n))
        with self.assertRaises(syn.SynError) as e: module.execute(p,{'n':-1})
        self.assertEqual(e.exception.diagnostic['code'],'E_PRE')
    def test_lazy(self):
        p=P(['if',C(False),O('div',C(1),C(0)),C(42)])
        self.assertEqual(module.execute(p)['value'],42)
    def test_while(self):
        p=P(['while','i',C(0),O('lt',V('i'),V('n')),O('add',V('i'),C(1))],[['n','Int']])
        for n in [0,1,10,100]:self.assertEqual(module.execute(p,{'n':n})['value'],n)
        with self.assertRaises(syn.SynError) as e:module.execute(p,{'n':100},fuel=20)
        self.assertEqual(e.exception.diagnostic['code'],'E_FUEL')
    def test_nontermination(self):
        for p in (P(['call','main']),P(['while','x',C(1),C(True),V('x')])):
            with self.assertRaises(syn.SynError) as e:module.execute(p,fuel=1000)
            self.assertIn(e.exception.diagnostic['code'],('E_DEPTH','E_FUEL'))
    def test_contract(self):
        p=P(C(1),ensures=[O('eq',V('result'),C(2))])
        with self.assertRaises(syn.SynError) as e:module.execute(p)
        self.assertEqual(e.exception.diagnostic['code'],'E_POST')
    def test_holes(self):
        p=P(['let','x',C(1),['hole','Int']]);h=module.validate(p)['holes']
        self.assertEqual(h,[{'path':'main/body/3','type':'Int','scope':{'x':'Int'}}])
        with self.assertRaises(syn.SynError):module.execute(p)
    def test_bad_types(self):
        for e in (O('add',C(True),C(1)),['if',C(1),C(2),C(3)],['call','missing'],V('x'),['hole',[]],['list','Int',C(False)],['let','result',C(1),C(2)]):
            with self.assertRaises(syn.SynError):module.validate(P(e))
    def test_list_bounds(self):
        p=P(O('len_int',V('xs')),[['xs','ListInt']])
        self.assertEqual(module.execute(p,{'xs':[1]*256})['value'],256)
        for xs in ([1]*257,[True],[1<<256],1):
            with self.assertRaises(syn.SynError):module.execute(p,{'xs':xs})
        for i in (-1,1):
            with self.assertRaises(syn.SynError):module.execute(P(O('get_int',['list','Int',C(1)],C(i))))
    def test_list_copy(self):
        p=P(O('push_bool',V('xs'),C(True)),[['xs','ListBool']],'ListBool')
        xs=[False];self.assertEqual(module.execute(p,{'xs':xs})['value'],[False,True]);self.assertEqual(xs,[False])
    def test_hash(self):
        p=syn.load('examples/positive-squares.synm')
        self.assertEqual(module.identity(p),module.identity(json.loads(module.canonical(p))))
    def test_dictionary(self):
        d=json.loads(Path('module_dictionary.json').read_text())
        for n,s in d['additional_primitives'].items():
            self.assertEqual((list(module.OPS[n][0]),module.OPS[n][1]),(s['inputs'],s['output']))
        self.assertEqual(set(d['types']),module.TYPES)
class Select(unittest.TestCase):
    def test_unique(self):
        p=syn.load('examples/hole.syn')
        r=select_syn.search(p,'b',[{'inputs':{},'expected':42}],[1,2,3])
        self.assertEqual(r['status'],'unique_in_search')
        self.assertEqual(r['matches'],[['const',2]])
        self.assertEqual(p['nodes']['b'],['hole','Int'])
    def test_ambiguous(self):
        p={'syn':'0.1','nodes':{'x':['const',1],'h':['hole','Int']},'root':'h'}
        r=select_syn.search(p,'h',[{'inputs':{},'expected':1}],[1])
        self.assertEqual(r['status'],'ambiguous') if len(r['matches'])>1 else self.assertEqual(r['status'],'unique_in_search')
        # More direct ambiguity: a=2, h can equal 4 by add or mul.
        p['nodes']['x']=['const',2]
        r=select_syn.search(p,'h',[{'inputs':{},'expected':4}],[4])
        self.assertEqual(r['status'],'ambiguous')
        self.assertIn(['add','x','x'],r['matches'])
        self.assertIn(['mul','x','x'],r['matches'])
    def test_budget(self):
        p=syn.load('examples/hole.syn')
        r=select_syn.search(p,'b',[{'inputs':{},'expected':42}],[2,3],limit=1)
        self.assertEqual(r['status'],'truncated')
        self.assertFalse(r['complete'])
        self.assertEqual(r['matches'],[['const',2]])
    def test_no_match(self):
        p=syn.load('examples/hole.syn')
        r=select_syn.search(p,'b',[{'inputs':{},'expected':43}],[1,2])
        self.assertEqual(r['status'],'no_match')
    def test_wrong_expected_type(self):
        with self.assertRaises(syn.SynError):select_syn.search(syn.load('examples/hole.syn'),'b',[{'inputs':{},'expected':True}])
if __name__=='__main__':unittest.main()
