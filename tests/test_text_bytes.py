import hashlib,json,random,tempfile,subprocess,sys,unittest
from pathlib import Path
import module,module_text,cli,syn,pmv,build_pmv
from test_compiler import compiled
ROOT=Path(__file__).resolve().parents[1]
def parse(s):return module_text.parse(s)
class TextBytes(unittest.TestCase):
    def test_literal_roundtrip(self):
        for s in ('','GNEW','é🙂','a"b\\c\n','\x00','true'):
            p=parse('(module main (fn main () Text (body '+json.dumps(s)+')))')
            self.assertEqual(module_text.parse(module_text.render(p)),p)
            self.assertEqual(module.execute(p)['value'],s)
            self.assertEqual(module.execute(p),compiled(p)['run']())
    def test_reject(self):
        for s in ('(module main (fn main () Text (body "\\ud800")))',
                  '(module main (fn main () Text (body "\\x00")))',
                  '(module main (fn main () Text (body "x""y")))',
                  '(module main (fn "main" () Text (body "x")))',
                  '(module main (fn main () Text (body '+json.dumps('a'*16385)+')))'):
            with self.assertRaises((syn.SynError,ValueError),msg=s[:60]):parse(s)
    def test_sha256_reference(self):
        p=parse('(module main (fn main ((b Bytes)) Bytes (body (sha256_bytes b))))')
        run=compiled(p)['run'];r=random.Random(23)
        for _ in range(200):
            b=bytes(r.randrange(256) for _ in range(r.randrange(513)))
            inputs={'b':b.hex()};a=module.execute(p,inputs)
            self.assertEqual(a['value'],hashlib.sha256(b).hexdigest())
            self.assertEqual(a,run(inputs))
    def test_utf8_reference(self):
        p=parse('(module main (fn main ((s Text)) Text (body (utf8_decode (utf8_encode s)))))')
        run=compiled(p)['run']
        for s in ('','a','é','e\u0301','🙂','\x00','日本語','abc'*100):
            a=module.execute(p,{'s':s});self.assertEqual(a['value'],s);self.assertEqual(a,run({'s':s}))
    def test_bad_bytes(self):
        p=parse('(module main (fn main ((b Bytes)) Text (body (utf8_decode b))))')
        ns=compiled(p)
        for b in ('A0','00 ff','0','xx','ff','c080',True):
            with self.assertRaises(syn.SynError) as a:module.execute(p,{'b':b})
            with self.assertRaises(ns['SynError']) as c:ns['run']({'b':b})
            self.assertEqual(a.exception.diagnostic,c.exception.diagnostic)
    def test_text_lists(self):
        p=parse('(module main (fn trim ((s Text)) Text (body (concat_text s "!"))) (fn main ((xs ListText)) ListText (body (map trim (unique_text xs)))))')
        self.assertEqual(module.execute(p,{'xs':['a','b','a']})['value'],['a!','b!'])
        self.assertEqual(module.execute(p,{'xs':['a','b','a']}),compiled(p)['run']({'xs':['a','b','a']}))
        for xs in (['x']*257,['a'*16384]*17,[True]):
            with self.assertRaises(syn.SynError):module.execute(p,{'xs':xs})
    def test_schema(self):
        p=cli.read('examples/text-commitment.synmt')
        a=module.execute(p,{'identifier':'task-1','payload':'abc'})
        self.assertEqual(a['value'],{'identifier':'task-1','digest':hashlib.sha256(b'abc').hexdigest()})
        self.assertEqual(a,compiled(p)['run']({'identifier':'task-1','payload':'abc'}))
        with self.assertRaises(syn.SynError):module.execute(p,{'identifier':'../x','payload':'abc'})
    def test_fuel(self):
        p=parse('(module main (fn main ((s Text)) Bytes (body (sha256_bytes (utf8_encode s)))))')
        ns=compiled(p);inputs={'s':'abc'*100};a=module.execute(p,inputs)
        for f in (1,a['fuel_used']-1):
            with self.assertRaises(syn.SynError) as e:module.execute(p,inputs,f)
            with self.assertRaises(ns['SynError']) as b:ns['run'](inputs,f)
            self.assertEqual(e.exception.diagnostic,b.exception.diagnostic)
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'commitment.synmt').write_bytes((ROOT/'examples/text-commitment.synmt').read_bytes())
            inputs=json.dumps({'identifier':'task-1','payload':'é🙂'})
            def cmd(*a):
                return json.loads(subprocess.run([sys.executable,'-I',str(app),*a],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            x=cmd('run','commitment.synmt','--inputs',inputs)
            cmd('compile','commitment.synmt','--out','program.py')
            y=json.loads(subprocess.run([sys.executable,'-I','program.py','--inputs',inputs],cwd=d,capture_output=True,encoding='utf-8',timeout=30,check=True).stdout)
            self.assertEqual(x,y)
if __name__=='__main__':unittest.main()
