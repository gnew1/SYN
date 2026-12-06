import json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
import migration,module,syn,build_pmv
from test_compiler import compiled

@unittest.skipUnless(shutil.which('git'),'Git unavailable')
class Migration(unittest.TestCase):
    def make_repo(self,root,files):
        root.mkdir()
        def git(*args):
            return subprocess.run(['git','-C',str(root),*args],capture_output=True,check=True,timeout=30).stdout.decode().strip()
        git('init','-q');git('config','user.name','SYN synthetic fixture');git('config','user.email','fixture@example.invalid')
        git('config','core.autocrlf','false');git('config','commit.gpgsign','false')
        for name,value in files.items():
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
        git('add','.');git('commit','-qm','synthetic source')
        return git('rev-parse','HEAD')
    def test_partial_bundle_and_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo'
            commit=self.make_repo(root,{'a.rs':b'fn main(x:u64)->u64 { x+1 }',
                'b.py':b'def main(x: int) -> int:\n    return x * 2\n',
                'bad.rs':b'use std::io;\n','web.js':b'export const a=1;',
                'assets/data.json':b'{}','unknown.bin':b'xx'})
            before=migration.audit(root,commit,True)
            self.assertEqual(before['translated_files'],2);self.assertEqual(before['blocking_files'],3)
            self.assertFalse(before['recognized_code_complete']);self.assertFalse(before['product_complete'])
            self.assertEqual(set(before['programs']),{'a.rs','b.py'})
            self.assertEqual(compiled(before['programs']['a.rs'])['run']({'x':5})['value'],6)
            self.assertEqual(module.execute(before['programs']['b.py'],{'x':5})['value'],10)
            (root/'a.rs').write_text('not committed')
            self.assertEqual(migration.audit(root,commit,True),before)
            self.assertEqual((root/'a.rs').read_text(),'not committed')
            self.assertNotIn('programs',migration.audit(root,commit))
    def test_complete_is_not_product(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';commit=self.make_repo(root,{'lib.rs':b'fn score(x:i64)->i64 { x+1 }','README.md':b'fixture'})
            r=migration.audit(root,commit)
            self.assertTrue(r['recognized_code_complete']);self.assertFalse(r['product_complete'])
            self.assertEqual(r['files'][1]['entry'],'score')
            for ref in ('HEAD','../x','0'*40):
                with self.assertRaises(syn.SynError):migration.audit(root,ref)
    def test_portable_and_gate(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);root=d/'repo';commit=self.make_repo(root,{'main.rs':b'fn main(x:u64)->u64 { x+1 }','web.html':b'<script>unknown()</script>'})
            app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            args=[sys.executable,'-I',str(app),'audit-git',str(root),'--commit',commit,'--out','bundle.json','--include-programs','--require-code-complete']
            r=subprocess.run(args,cwd=d,capture_output=True,encoding='utf-8',timeout=30)
            self.assertEqual(r.returncode,2,r.stderr+r.stdout)
            self.assertFalse(json.loads(r.stdout)['recognized_code_complete'])
            data=json.loads((d/'bundle.json').read_text())
            self.assertEqual(module.execute(data['programs']['main.rs'],{'x':2})['value'],3)
            again=subprocess.run(args,cwd=d,capture_output=True,encoding='utf-8',timeout=30)
            self.assertEqual(again.returncode,1)
if __name__=='__main__':unittest.main()
