import json, random, tempfile, subprocess, sys, unittest
from pathlib import Path
import guarded, generalize, module, module_text, cli, syn, build_pmv
ROOT=Path(__file__).resolve().parents[1]
def baseline():return cli.read('examples/gm-fold.synmt')
class Guarded(unittest.TestCase):
    def test_discovery(self):
        p=baseline();d=guarded.discover(p)
        self.assertEqual(d['rule'],guarded.RULE)
        self.assertEqual(module.identity(d['candidate']),module.identity(cli.read('examples/gm-sum.synmt')))
        self.assertEqual(d['baseline_id'],module.identity(p))
    def test_reject_lookalikes(self):
        p=baseline();p['functions']['step']['body'][1]='sub'
        self.assertIsNone(guarded.discover(p))
        p=baseline();p['functions']['step']['requires']=[['const',True]]
        self.assertIsNone(guarded.discover(p))
        p=baseline();p['functions']['main']['body'][2]=['const',1]
        self.assertIsNone(guarded.discover(p))
    def test_random(self):
        rng=random.Random(921);p=baseline();plan=guarded.Plan(p)
        for _ in range(500):
            xs=[rng.randrange(-1000,1001) for _ in range(rng.randrange(1,257))]
            a=module.execute(p,{'xs':xs});b=plan.run({'xs':xs})
            self.assertEqual(a['value'],b['value']);self.assertEqual(b['value'],sum(xs))
            self.assertEqual(b['route'],'candidate')
            self.assertEqual(b['fuel_used'],4+2*len(xs))
            self.assertLess(b['fuel_used'],a['fuel_used'])
    def test_boundary_and_fallback(self):
        m=guarded.MAX_INT;p=baseline();plan=guarded.Plan(p)
        for xs in ([m],[-m],[m,-m],[m,-m,1],[-m,m,-1],[]):
            a=module.execute(p,{'xs':xs});b=plan.run({'xs':xs})
            self.assertEqual(a['value'],b['value'])
            self.assertEqual(b['route'],'candidate' if xs and sum(map(abs,xs))<=m else 'baseline')
        for xs in ([m,1,-1],[-m,-1,1]):
            with self.assertRaises(syn.SynError) as a:module.execute(p,{'xs':xs})
            with self.assertRaises(syn.SynError) as b:plan.run({'xs':xs})
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_budget_preserved(self):
        p=baseline();plan=guarded.Plan(p);m=guarded.MAX_INT
        for xs in ([1,2,3],[m,-m],[m,1,-1],[]):
            for fuel in range(1,40):
                try:a=module.execute(p,{'xs':xs},fuel)
                except syn.SynError as e:
                    with self.assertRaises(syn.SynError) as b:plan.run({'xs':xs},fuel)
                    self.assertEqual(e.diagnostic,b.exception.diagnostic)
                else:
                    b=plan.run({'xs':xs},fuel)
                    self.assertEqual(a['value'],b['value']);self.assertLessEqual(b['fuel_used'],fuel)
    def test_bad_inputs(self):
        p=baseline();plan=guarded.Plan(p)
        for inp in ({},{'xs':[True]},{'xs':[1]*257},{'xs':[1<<256]},None):
            with self.assertRaises(syn.SynError) as a:module.execute(p,inp)
            with self.assertRaises(syn.SynError) as b:plan.run(inp)
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
    def test_nonmatch_and_snapshot(self):
        p=baseline();plan=guarded.Plan(p);p['functions']['step']['body'][1]='sub'
        self.assertEqual(plan.run({'xs':[1,2]})['value'],3)
        self.assertEqual(guarded.Plan(p).run({'xs':[1,2]})['value'],-3)
        d=plan.description();d['candidate']['functions']['main']['body']=['const',0]
        self.assertEqual(plan.run({'xs':[1,2]})['value'],3)
    def test_receipt(self):
        p=baseline();q=guarded.discover(p)['candidate']
        r=generalize.evaluate('sum_bounded','bounded',p,q,syn.load('examples/gm-cases.json'))
        with tempfile.TemporaryDirectory() as td:
            identity=generalize.save(td,r)
            self.assertEqual(guarded.from_receipt(td,identity).run({'xs':[1,2]})['value'],3)
            r['candidate']=module_text.parse('(module main (fn main ((xs ListInt)) Int (body 0)))')
            r['candidate_id']=module.identity(r['candidate'])
            identity=generalize.save(td,r)
            with self.assertRaises(syn.SynError):guarded.from_receipt(td,identity)
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            for n in ('gm-fold.synmt','gm-cases.json'):(d/n).write_bytes((ROOT/'examples'/n).read_bytes())
            def cmd(*args,code=0):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30)
                self.assertEqual(r.returncode,code,r.stderr+r.stdout);return json.loads(r.stdout)
            self.assertTrue(cmd('discover','gm-fold.synmt','--out','candidate.synmt')['matched'])
            a=cmd('dispatch','gm-fold.synmt','--inputs','{"xs":[5,8,5]}')
            self.assertEqual((a['value'],a['route']),(18,'candidate'))
            b=cmd('dispatch','gm-fold.synmt','--inputs',json.dumps({'xs':[guarded.MAX_INT,-guarded.MAX_INT]}))
            self.assertEqual((b['value'],b['route']),(0,'baseline'))
            r=cmd('learn','--store','memory','--name','sum_bounded','--domain','bounded','--baseline','gm-fold.synmt','--candidate','candidate.synmt','--cases','gm-cases.json')
            self.assertEqual(cmd('dispatch-receipt',r['id'],'--store','memory','--inputs','{"xs":[5,8,5]}')['value'],18)
if __name__=='__main__':unittest.main()
