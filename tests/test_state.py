import json, tempfile, subprocess, sys, unittest
from unittest.mock import patch
from pathlib import Path
import cli, state_cap, syn, module_text, build_pmv
ROOT=Path(__file__).resolve().parents[1]
def program():return cli.read('examples/counter.synmt')
class State(unittest.TestCase):
    def test_preview_commit_restart(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';m=program()
            a=state_cap.initialize(p,m,{'count':0})
            b=state_cap.step(p,m,3)
            self.assertFalse(b['committed']);self.assertEqual(state_cap.read(p),a)
            c=state_cap.step(p,m,3,commit=True,expect=a['id'])
            self.assertTrue(c['committed']);self.assertEqual(c['next'],b['next'])
            self.assertEqual(state_cap.read(p)['state'],{'count':3})
            d=state_cap.step(p,program(),2,commit=True,expect=c['next']['id'])
            self.assertEqual(d['next']['revision'],2);self.assertEqual(d['next']['parent'],c['next']['id'])
            self.assertEqual(d['result'],5)
    def test_stale_and_no_authorization(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';m=program();a=state_cap.initialize(p,m,{'count':0})
            for kwargs,code in [({'commit':True},'E_CAP'),({'commit':True,'expect':'0'*64},'E_STALE')]:
                with self.assertRaises(syn.SynError) as e:state_cap.step(p,m,2,**kwargs)
                self.assertEqual(e.exception.diagnostic['code'],code)
            self.assertEqual(state_cap.read(p),a)
    def test_rollback_on_error(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';m=program();a=state_cap.initialize(p,m,{'count':1})
            before=p.read_bytes()
            for request,fuel in [(-2,10000),(True,10000),(1,1)]:
                with self.assertRaises(syn.SynError):state_cap.step(p,m,request,commit=True,expect=a['id'],fuel=fuel)
                self.assertEqual(p.read_bytes(),before)
            with patch('state_cap.os.replace',side_effect=OSError('injected')):
                with self.assertRaises(OSError):state_cap.step(p,m,1,commit=True,expect=a['id'])
            self.assertEqual(p.read_bytes(),before)
            self.assertEqual(list(Path(td).iterdir()),[p])
    def test_locked_and_existing(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';m=program();a=state_cap.initialize(p,m,{'count':0})
            with self.assertRaises(syn.SynError) as e:state_cap.initialize(p,m,{'count':9})
            self.assertEqual(e.exception.diagnostic['code'],'E_EXISTS')
            with state_cap.lock(p):
                with self.assertRaises(syn.SynError) as e:state_cap.step(p,m,1,commit=True,expect=a['id'])
                self.assertEqual(e.exception.diagnostic['code'],'E_BUSY')
            self.assertEqual(state_cap.read(p),a)
    def test_tamper_and_program_binding(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';m=program();a=state_cap.initialize(p,m,{'count':1})
            changed=program();changed['functions']['update']['body'][2]=['op','sub',['op','get__Counter__count',['var','state']],['var','request']]
            with self.assertRaises(syn.SynError) as e:state_cap.step(p,changed,1)
            self.assertEqual(e.exception.diagnostic['code'],'E_VERSION')
            a['state']['count']=99;p.write_text(json.dumps(a))
            with self.assertRaises(syn.SynError) as e:state_cap.read(p)
            self.assertEqual(e.exception.diagnostic['code'],'E_INTEGRITY')
    def test_contract_and_initial_value(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json'
            for m,v in [(module_text.parse('(module main (fn main () Int (body 1)))'),0),(program(),{'count':True}),(program(),{'extra':0})]:
                with self.assertRaises(syn.SynError):state_cap.initialize(p,m,v)
                self.assertFalse(p.exists())
    def test_portable(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);app=d/'syn.pyz';app.write_bytes(build_pmv.build())
            (d/'counter.synmt').write_bytes((ROOT/'examples/counter.synmt').read_bytes())
            def cmd(*args,code=0):
                r=subprocess.run([sys.executable,'-I',str(app),*args],cwd=d,capture_output=True,encoding='utf-8',timeout=30)
                self.assertEqual(r.returncode,code,r.stderr+r.stdout);return json.loads(r.stdout if code==0 else r.stderr)
            a=cmd('state-init','state.json','--program','counter.synmt','--value','{"count":0}')
            b=cmd('state-step','state.json','--program','counter.synmt','--request','3')
            self.assertFalse(b['committed']);self.assertEqual(cmd('state-read','state.json'),a)
            c=cmd('state-step','state.json','--program','counter.synmt','--request','3','--commit','--expect',a['id'])
            self.assertEqual(c['result'],3)
            self.assertEqual(cmd('state-step','state.json','--program','counter.synmt','--request','2','--commit','--expect',a['id'],code=1)['code'],'E_STALE')
            self.assertEqual(cmd('state-read','state.json')['state'],{'count':3})
if __name__=='__main__':unittest.main()
