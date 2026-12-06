"""Compare equal module representations (bytes, not tokens)."""
import sys,json,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import syn,module,module_text
totals={'json':0,'text':0,'gzip_json':0,'gzip_text':0}
for path in sorted(Path('examples').glob('*.synm')):
    p=syn.load(path);a=module.canonical(p);b=module_text.render(p).encode()
    assert module.canonical(module_text.parse(b.decode()))==a
    totals['json']+=len(a);totals['text']+=len(b)
    totals['gzip_json']+=len(gzip.compress(a,mtime=0));totals['gzip_text']+=len(gzip.compress(b,mtime=0))
print(json.dumps({'programs':len(list(Path('examples').glob('*.synm'))),**totals,'scope':'small sample, semantically identical representations, no token or energy measurement'},indent=2))
