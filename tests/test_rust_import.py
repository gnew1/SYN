import json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
import module,module_text,import_rust,syn,build_pmv
from test_compiler import compiled
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/'examples/checked_rust.rs').read_text(encoding='utf-8')
def program(src,entry='main'):return import_rust.translate(src,entry)[0]
class RustImport(unittest.TestCase):
    def test_share_and_decision(self):
        rng=random.Random(44)
        p=program(SOURCE,'checked_share');a=compiled(p)['run']
        q=program(SOURCE,'decision');b=compiled(q)['run']
        for _ in range(500):
            x,y=rng.randrange(10**12),rng.randrange(10001)
            inp={'amount':x,'basis':y};r=module.execute(p,inp)
            self.assertEqual(r['value'],x*y//10000);self.assertEqual(r,a(inp))
            x,y,z=rng.randrange(10002),rng.randrange(66),bool(rng.randrange(2))
            inp={'progress':x,'evidence':y,'partial':z};r=module.execute(q,inp)
            self.assertEqual(r['value'],0<y<=64 and 0<x<=10000 and (z or x==10000));self.assertEqual(r,b(inp))
    def test_signed(self):
        for op in ('/','%'):
            p=program('fn main(a:i64,b:i64)->i64 { a '+op+' b }');run=compiled(p)['run']
            for a in range(-10,11):
                for b in range(-10,11):
                    if not b:continue
                    q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
                    x=module.execute(p,{'a':a,'b':b})
                    self.assertEqual(x['value'],q if op=='/' else a-q*b)
                    self.assertEqual(x,run({'a':a,'b':b}))
            with self.assertRaises(syn.SynError):module.execute(p,{'a':-(1<<63),'b':-1})
    def test_overflow(self):
        p=program('fn main(a:u64,b:u64)->u64 { a+b }')
        ns=compiled(p)
        for inp in ({'a':-1,'b':0},{'a':1<<64,'b':0},{'a':(1<<64)-1,'b':1}):
            with self.assertRaises(syn.SynError) as a:module.execute(p,inp)
            with self.assertRaises(ns['SynError']) as b:ns['run'](inp)
            self.assertEqual(a.exception.diagnostic,b.exception.diagnostic)
        self.assertEqual(module.execute(p,{'a':(1<<64)-1,'b':0})['value'],(1<<64)-1)
        p=program('fn main()->i64 { -9223372036854775808i64 }')
        self.assertEqual(module.execute(p)['value'],-(1<<63))
    def test_lazy(self):
        p=program('fn main(x:u64)->bool { x != 0 && 1 / x == 1 }')
        for x,e in [(0,False),(1,True),(2,False)]:self.assertEqual(module.execute(p,{'x':x})['value'],e)
    def test_functions_if(self):
        p=program('pub fn inc(x:i64)->i64 { x+1 } fn main(x:i64)->i64 { let y:i64=inc(x); if y<0 { -y } else { y } }')
        for x in range(-20,21):self.assertEqual(module.execute(p,{'x':x})['value'],abs(x+1))
        self.assertEqual(module_text.parse(module_text.render(p)),p)
    def test_rejection(self):
        for s in ('use std::io;','fn main()->u64 { 1u64+1i64 }','fn main(x:u64)->u64 { let mut y:u64=x; y }',
                  'fn main()->u64 { external(1) }','fn main()->u64 { 18446744073709551616u64 }',
                  'fn main()->u64 { -1 }','fn main()->u64 { 1; 2 }','fn main()->u64 { 1u64 as u64 }',
                  'fn main(x:i64)->u64 { x }','fn main()->bool { 1 < 2 }','fn main()->u64 { loop {} }',
                  'fn main()->u64 { 0x10 }','#[test] fn main()->bool { true }', 'fn main(x:bool)->u64 { let y:u64=if x { return 1; } else { 2 }; y+1 }', 'fn main(a:bool,b:bool)->bool { a==b==true }'):
            with self.assertRaises(syn.SynError,msg=s):program(s)
    def test_native_reference(self):
        rustc=shutil.which('rustc')
        if rustc is None:self.skipTest('rustc unavailable')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'ref.rs';exe=d/('ref.exe' if sys.platform=='win32' else 'ref')
            src.write_text(SOURCE+'\nfn main(){ for a in -10i64..=10 { for b in -10i64..=10 { if b!=0 { println!("{} {} {}",a,b,signed_remainder(a,b)); } } } }\n',encoding='utf-8')
            subprocess.run([rustc,'-C','overflow-checks=yes',str(src),'-o',str(exe)],check=True,capture_output=True,timeout=60)
            lines=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=20).stdout.splitlines()
            p=program(SOURCE,'signed_remainder');run=compiled(p)['run']
            self.assertEqual(len(lines),420)
            for line in lines:
                a,b,e=map(int,line.split());self.assertEqual(run({'a':a,'b':b})['value'],e)
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'source.rs').write_text(SOURCE,encoding='utf-8')
            def cmd(*a):
                return json.loads(subprocess.run([sys.executable,'-I',str(app),*a],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            x=cmd('import-rust','source.rs','--entry','checked_share','--out','translated.synmt')
            self.assertEqual(x['source_map']['functions']['checked_share']['line'],1)
            inp='{"amount":12345,"basis":2000}'
            self.assertEqual(cmd('run','translated.synmt','--inputs',inp)['value'],2469)
            cmd('compile','translated.synmt','--out','program.py')
            b=json.loads(subprocess.run([sys.executable,'-I','program.py','--inputs',inp],cwd=d,capture_output=True,encoding='utf-8',check=True).stdout)
            self.assertEqual(b['value'],2469)
if __name__=='__main__':unittest.main()
