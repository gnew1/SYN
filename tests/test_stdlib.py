import json, random, math, statistics, tempfile, subprocess, sys, unittest
from fractions import Fraction
from pathlib import Path
import module, syn, module_text, cli, pmv, build_pmv
from test_compiler import compiled
from test_module import C,V,O,P
ROOT=Path(__file__).resolve().parents[1]
class Library(unittest.TestCase):
    def test_inventory(self):
        d=pmv.inventory();names=[n for group in d['libraries'].values() for n in group]
        self.assertEqual(len(names),66);self.assertEqual(len(set(names)),66)
        self.assertEqual(len(module.OPS),109)
        for fam,ns in d['libraries'].items():
            self.assertEqual({x['name'] for x in pmv.find_concepts(library=fam)['concepts']},set(ns))
    def test_math_reference(self):
        r=random.Random(44)
        ops={'gcd_int':math.gcd,'lcm_int':math.lcm,'min2_int':min,'max2_int':max}
        for name,oracle in ops.items():
            p=P(O(name,V('a'),V('b')),[['a','Int'],['b','Int']]);run=compiled(p)['run']
            for _ in range(100):
                a,b=r.randrange(-100000,100001),r.randrange(-100000,100001)
                inp={'a':a,'b':b};res=module.execute(p,inp)
                self.assertEqual(res['value'],oracle(a,b));self.assertEqual(res,run(inp))
    def test_stats_reference(self):
        r=random.Random(8)
        cases={'mean_floor_int':('OptionInt',lambda xs:{'tag':'some','value':math.floor(Fraction(sum(xs),len(xs)))}),
               'median_floor_int':('OptionInt',lambda xs:{'tag':'some','value':math.floor(statistics.median(xs))}),
               'variance_floor_int':('Int',lambda xs:math.floor(statistics.pvariance(xs))),
               'sum_squares_int':('Int',lambda xs:sum(x*x for x in xs)),
               'span_int':('Int',lambda xs:max(xs)-min(xs))}
        for name,(ret,oracle) in cases.items():
            p=P(O(name,V('xs')),[['xs','ListInt']],ret);run=compiled(p)['run']
            for _ in range(100):
                xs=[r.randrange(-100,101) for _ in range(r.randrange(1,40))]
                a=module.execute(p,{'xs':xs});self.assertEqual(a['value'],oracle(xs));self.assertEqual(a,run({'xs':xs}))
    def test_sets_reference(self):
        r=random.Random(12)
        for name,oracle in [('union_int',lambda a,b:list(dict.fromkeys(a+b))),('intersect_int',lambda a,b:list(dict.fromkeys(x for x in a if x in b))),('difference_int',lambda a,b:list(dict.fromkeys(x for x in a if x not in b)))]:
            p=P(O(name,V('a'),V('b')),[['a','ListInt'],['b','ListInt']],'ListInt');run=compiled(p)['run']
            for _ in range(100):
                a=[r.randrange(-10,11) for _ in range(50)];b=[r.randrange(-10,11) for _ in range(50)]
                res=module.execute(p,{'a':a,'b':b})
                self.assertEqual(res['value'],oracle(a,b));self.assertEqual(res,run({'a':a,'b':b}))
    def test_errors(self):
        for text,code in [('(pow_int 2 257)','E_DOMAIN'),('(pow_int 2 256)','E_VALUE'),('(factorial_int -1)','E_DOMAIN'),('(isqrt_int -1)','E_DOMAIN'),('(clamp_int 1 2 0)','E_DOMAIN'),('(variance_floor_int (list Int))','E_DOMAIN'),('(binary_index_int (list Int 2 1) 1)','E_DOMAIN'),('(dot_int (list Int 1) (list Int))','E_DOMAIN'),('(range_int 0 257)','E_DOMAIN'),('(repeat_int 1 -1)','E_DOMAIN')]:
            ret='ListInt' if text.startswith(('(range','(repeat')) else 'OptionInt' if text.startswith('(binary') else 'Int'
            p=module_text.parse('(module main (fn main () '+ret+' (body '+text+')))')
            ns=compiled(p)
            with self.assertRaises(syn.SynError) as a:module.execute(p)
            with self.assertRaises(ns['SynError']) as b:ns['run']()
            self.assertEqual(a.exception.diagnostic['code'],code);self.assertEqual(b.exception.diagnostic['code'],code)
    def test_bounds_and_meter(self):
        p=P(O('repeat_int',C(1),C(256)),ret='ListInt');ns=compiled(p)
        a=module.execute(p);self.assertEqual(a['value'],[1]*256)
        self.assertEqual(a,ns['run']())
        with self.assertRaises(syn.SynError) as e:module.execute(p,fuel=a['fuel_used']-1)
        self.assertEqual(e.exception.diagnostic['code'],'E_FUEL')
        p=P(O('prefix_sum_int',V('xs')),[['xs','ListInt']],'ListInt')
        with self.assertRaises(syn.SynError):module.execute(p,{'xs':[(1<<256)-1,1]})
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'stats.synmt').write_bytes((ROOT/'examples/stdlib-stats.synmt').read_bytes())
            def cmd(*args):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True)
                return json.loads(r.stdout)
            self.assertEqual(len(cmd('dict','--library','stats')['concepts']),4)
            a=cmd('run','stats.synmt','--inputs','{"xs":[1,3,5]}')
            self.assertEqual(a['value']['variance'],2)
            cmd('compile','stats.synmt','--out','program.py')
            b=subprocess.run([sys.executable,'-I','program.py','--inputs','{"xs":[1,3,5]}'],cwd=d,capture_output=True,encoding='utf-8',check=True)
            self.assertEqual(json.loads(b.stdout),a)
if __name__=='__main__':unittest.main()
