"""Build a reproducible portable SYN archive, using only Python stdlib."""
import argparse
import hashlib
import io
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
MODULES=('syn.py','module.py','compact.py','module_text.py','cli.py','agent.py','select_syn.py',
         'compiler.py','compiler_runtime.py','data_primitives.py','syn_resources.py','pmv.py','generalize.py','guarded.py','schema_runtime.py','import_python.py','compose.py','state_cap.py','standard_library.py','text_bytes.py','import_rust.py','migration.py','hybrid.py','hybrid_runtime.py')
DATA=('semantic_dictionary.json','dictionary.json','module_dictionary.json','LICENSE','README.md',
      'docs/grammar.md','docs/dictionary.md','docs/pmv.md','docs/generalizations.md','docs/guarded.md','docs/schemas.md','docs/interoperability.md','docs/state.md','docs/stdlib.md','docs/text-bytes.md','docs/full-application-gates.md','docs/import-rust.md','docs/migration.md','docs/collections.md','docs/hybrid.md')
def build():
    files={n:(ROOT/n).read_bytes() for n in MODULES+DATA}
    files['__main__.py']=b'import pmv\nraise SystemExit(pmv.main())\n'
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(files.items()):
            # Normalize checkout line endings so Windows and Linux source bytes agree.
            b=b.replace(b'\r\n',b'\n')
            info=zipfile.ZipInfo(n,date_time=(2026,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,b,compresslevel=9)
    return buf.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',default='dist/syn.pyz');a=p.parse_args()
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    data=build()
    with path.open('xb') as f:f.write(data)
    print(hashlib.sha256(data).hexdigest()+'  '+str(path))
if __name__=='__main__':main()
