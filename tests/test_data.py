import json, random, unittest
import module, syn, compiler, cli, module_text
from test_module import C,V,O,P
from test_compiler import compiled

class Data(unittest.TestCase):
    def assertBoth(self,p,inputs,expected):
        a=module.execute(p,inputs);b=compiled(p)['run'](inputs)
        self.assertEqual(a,b);self.assertEqual(a['value'],expected)
    def test_examples(self):
        p=cli.read('examples/lookup.synmt')
        self.assertBoth(p,{'xs':[5,8,5],'key':8},{'tag':'some','value':1})
        self.assertBoth(p,{'xs':[5,8,5],'key':9},{'tag':'none'})
        self.assertBoth(cli.read('examples/data-summary.synmt'),{'xs':[5,8,5]},{'first':18,'second':2})
    def test_compound_inputs(self):
        for t,x in [('PairInt',{'first':1,'second':2}),('OptionInt',{'tag':'some','value':0}),
                    ('OptionInt',{'tag':'none'}),('OptionBool',{'tag':'some','value':False})]:
            p=P(V('x'),[['x',t]],t)
            self.assertBoth(p,{'x':x},x)
            self.assertEqual(module_text.parse(module_text.render(p)),p)
    def test_malformed_inputs(self):
        cases=[('PairInt',{'first':True,'second':2}),('PairInt',{'first':1}),
               ('OptionInt',{'tag':'none','value':1}),('OptionInt',{'tag':'some'}),
               ('OptionInt',{'tag':'some','value':False}),('OptionBool',{'tag':'some','value':0}),
               ('OptionBool',{'tag':'unknown'}),('OptionInt',None)]
        for t,x in cases:
            p=P(V('x'),[['x',t]],t);ns=compiled(p)
            with self.assertRaises(syn.SynError) as a:module.execute(p,{'x':x})
            with self.assertRaises(ns['SynError']) as b:ns['run']({'x':x})
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_absence_vs_zero_false(self):
        for t,x in [('int',0),('bool',False)]:
            p=P(O('has_'+t,O('some_'+t,C(x))),ret='Bool')
            self.assertBoth(p,{},True)
            p=P(O('has_'+t,O('none_'+t)),ret='Bool');self.assertBoth(p,{},False)
            p=P(O('unwrap_'+t,O('none_'+t)),ret='Int' if t=='int' else 'Bool')
            ns=compiled(p)
            with self.assertRaises(syn.SynError) as a:module.execute(p)
            with self.assertRaises(ns['SynError']) as b:ns['run']()
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_random_collection_reference(self):
        r=random.Random(78)
        programs={
          'sum_int':(P(O('sum_int',V('xs')),[['xs','ListInt']]),lambda xs:sum(xs)),
          'sort_int':(P(O('sort_int',V('xs')),[['xs','ListInt']],'ListInt'),sorted),
          'unique_int':(P(O('unique_int',V('xs')),[['xs','ListInt']],'ListInt'),lambda xs:list(dict.fromkeys(xs))),
          'reverse_int':(P(O('reverse_int',V('xs')),[['xs','ListInt']],'ListInt'),lambda xs:xs[::-1]),
          'count_int':(P(O('count_int',V('xs'),C(3)),[['xs','ListInt']]),lambda xs:xs.count(3)),
          'index_int':(P(O('index_int',V('xs'),C(3)),[['xs','ListInt']],'OptionInt'),lambda xs:{'tag':'some','value':xs.index(3)} if 3 in xs else {'tag':'none'}),
          'min_int':(P(O('min_int',V('xs')),[['xs','ListInt']],'OptionInt'),lambda xs:{'tag':'some','value':min(xs)} if xs else {'tag':'none'}),
          'max_int':(P(O('max_int',V('xs')),[['xs','ListInt']],'OptionInt'),lambda xs:{'tag':'some','value':max(xs)} if xs else {'tag':'none'})}
        runs={n:compiled(p)['run'] for n,(p,_) in programs.items()}
        for _ in range(250):
            xs=[r.randrange(-10,11) for _ in range(r.randrange(257))]
            for n,(p,oracle) in programs.items():
                a=module.execute(p,{'xs':xs});self.assertEqual(a['value'],oracle(xs),n)
                self.assertEqual(a,runs[n]({'xs':xs}),n)
    def test_boolean_scans(self):
        for name,oracle in [('all_bool',all),('any_bool',any)]:
            p=P(O(name,V('xs')),[['xs','ListBool']],'Bool')
            for xs in ([],[True],[False],[False,True],[True]*256):
                self.assertBoth(p,{'xs':xs},oracle(xs))
    def test_overflow_contract(self):
        n=(1<<256)-1;p=P(O('sum_int',V('xs')),[['xs','ListInt']])
        self.assertBoth(p,{'xs':[n,1,-1]},n)
        ns=compiled(p)
        with self.assertRaises(syn.SynError) as a:module.execute(p,{'xs':[n,1]})
        with self.assertRaises(ns['SynError']) as b:ns['run']({'xs':[n,1]})
        self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_meter(self):
        p=P(O('sort_int',V('xs')),[['xs','ListInt']],'ListInt');ns=compiled(p);inputs={'xs':[3,2,1]}
        a=module.execute(p,inputs)
        self.assertEqual(a['fuel_used'],12)
        for fuel in range(1,a['fuel_used']):
            with self.assertRaises(syn.SynError) as x:module.execute(p,inputs,fuel)
            with self.assertRaises(ns['SynError']) as y:ns['run'](inputs,fuel)
            self.assertEqual(x.exception.diagnostic,y.exception.diagnostic)
        self.assertEqual(ns['run'](inputs,a['fuel_used']),a)
    def test_types_rejected(self):
        for p in (P(O('first_int',O('some_int',C(1)))),P(O('some_bool',C(0)),ret='OptionBool'),
                  P(['list','PairInt',O('pair_int',C(1),C(2))],ret='ListInt')):
            with self.assertRaises(syn.SynError):module.validate(p)
    def test_fold_pair(self):
        p=module_text.parse('(module main (fn step ((a PairInt) (x Int)) PairInt (body (pair_int (add (first_int a) x) (add (second_int a) 1)))) (fn main ((xs ListInt)) PairInt (body (fold step (pair_int 0 0) xs))))')
        self.assertBoth(p,{'xs':[3,4,5]},{'first':12,'second':3})
if __name__=='__main__':unittest.main()
