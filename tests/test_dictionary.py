import json,unittest
from pathlib import Path
import module, syn, module_text
class Dictionary(unittest.TestCase):
    def test_inventory_and_examples(self):
        d=json.loads(Path('semantic_dictionary.json').read_text())
        self.assertEqual(set(d['primitives']),set(module.OPS))
        self.assertEqual(set(d['types']),module.TYPES)
        for n,v in d['primitives'].items():
            sig,ret,_=module.OPS[n]
            self.assertEqual((v['signature']['inputs'],v['signature']['output']),(list(sig),ret))
            p=module_text.parse('(module main (fn main () '+ret+' (body '+v['example']['source']+')))')
            self.assertEqual(module.execute(p)['value'],v['example']['result'],n)
            self.assertEqual(v['status'],'implemented')
        self.assertTrue(all('roadmap' in x['status'] for x in d['planned'].values()))
if __name__=='__main__':unittest.main()
