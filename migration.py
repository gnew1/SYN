"""Read-only, commit-pinned migration inventory and partial semantic bundle."""
import ast
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import compiler
import import_python
import import_rust
import module
import syn

PROFILE='syn-migration/1'
MAX_FILES=4096
MAX_TOTAL=128*1024*1024
MAX_BUNDLE=32*1024*1024
CODE_EXT={'.rs','.py','.js','.mjs','.cjs','.ts','.tsx','.jsx','.dart','.java','.kt','.kts',
          '.c','.h','.cc','.cpp','.hpp','.cs','.go','.swift','.rb','.sh','.ps1','.bat','.cmd',
          '.html','.htm','.vue','.svelte','.lua','.php','.sql','.wasm','.gradle','.cmake'}
REVIEW_EXT={'.json','.toml','.yaml','.yml','.md','.txt','.csv','.lock','.xml','.css','.svg',
            '.png','.jpg','.jpeg','.ico','.woff','.woff2','.ttf','.pdf','.webmanifest','.zip'}
REVIEW_NAMES={'LICENSE','COPYING','README','.gitignore','.gitattributes','Dockerfile','Makefile'}
SHA=re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')

def fail(detail):syn.fail('E_MIGRATION',None,detail)
def git(root,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env['GIT_OPTIONAL_LOCKS']='0';env['GIT_TERMINAL_PROMPT']='0';env['GIT_NO_REPLACE_OBJECTS']='1';env['GIT_NO_LAZY_FETCH']='1'
    try:
        p=subprocess.run(['git','--no-pager','-C',str(root),*args],env=env,
                         capture_output=True,timeout=30,check=False)
    except (OSError,subprocess.TimeoutExpired):fail('Git unavailable or timed out')
    if p.returncode!=0:fail('Git read failed: '+args[0])
    return p.stdout

def tree(root,commit):
    if not isinstance(commit,str) or not SHA.fullmatch(commit):fail('full lowercase commit SHA required')
    actual=git(root,'rev-parse','--verify',commit+'^{commit}').decode('ascii').strip()
    if actual!=commit:fail('identity must name a commit, not a tag or replacement')
    raw=git(root,'ls-tree','-r','-z','-l','--full-tree',commit)
    if len(raw)>8*1024*1024:fail('tree metadata limit')
    rows=[];total=0
    for line in raw.split(b'\0'):
        if not line:continue
        header,path=line.split(b'\t',1)
        mode,kind,oid,size=header.decode('ascii').split()
        name=path.decode('utf-8','strict')
        n=None if size=='-' else int(size)
        if n is not None:total+=n
        rows.append({'path':name,'mode':mode,'kind':kind,'git_object':oid,'bytes':n})
        if len(rows)>MAX_FILES or total>MAX_TOTAL:fail('tree exceeds inventory limits')
    return sorted(rows,key=lambda x:x['path'])

def code_status(row):
    p=PurePosixPath(row['path']);ext=p.suffix.lower()
    if row['kind']!='blob' or row['mode'] not in ('100644','100755'):
        return 'unsupported_link_or_submodule'
    if ext in ('.rs','.py'):return 'attempt'
    if ext in CODE_EXT or row['mode']=='100755':return 'unsupported_language'
    if ext in REVIEW_EXT or p.name in REVIEW_NAMES:return 'asset_or_build_review_required'
    return 'unclassified'

def convert(raw,ext):
    source=raw.decode('utf-8','strict')
    if ext=='.rs':
        fs,_=import_rust.Parser(source).parse()
        if not fs:fail('empty Rust source')
        p,_=import_rust.translate(source,'main' if 'main' in fs else next(iter(fs)))
    else:
        ast_tree=ast.parse(source,mode='exec')
        names=[n.name for n in ast_tree.body if isinstance(n,ast.FunctionDef)]
        if not names:fail('no supported Python function')
        p=import_python.translate(source,'main' if 'main' in names else names[0])
    # compile_program validates and host syntax-checks; it does not execute.
    compiled=compiler.compile_program(p)
    return p,hashlib.sha256(compiled.encode('utf-8')).hexdigest()

def audit(root,commit,include_programs=False):
    root=Path(root).resolve()
    if not root.is_dir():fail('local repository directory required')
    rows=tree(root,commit);programs={};counts={};payload=0
    for row in rows:
        status=code_status(row);row['status']=status
        if status=='attempt':
            if row['bytes']>syn.MAX_BYTES:
                row['status']='source_limit'
            else:
                raw=git(root,'cat-file','blob',row['git_object'])
                if len(raw)!=row['bytes']:fail('blob size mismatch')
                row['sha256']=hashlib.sha256(raw).hexdigest()
                try:
                    p,digest=convert(raw,PurePosixPath(row['path']).suffix.lower())
                    row.update(status='translated_python_syntax_checked',module_id=module.identity(p),
                               entry=p['entry'],functions=len(p['functions']),compiled_sha256=digest)
                    if include_programs:
                        payload+=len(module.canonical(p))
                        if payload>MAX_BUNDLE:fail('semantic bundle size limit')
                        programs[row['path']]=p
                except (ValueError,TypeError,KeyError,RecursionError,SyntaxError) as e:
                    # Do not expose source excerpts or proprietary error details.
                    if isinstance(e,syn.SynError) and e.diagnostic['code']=='E_MIGRATION' and e.diagnostic['detail']=='semantic bundle size limit':raise
                    row['status']='unsupported_or_invalid_source'
                    row['diagnostic_code']=e.diagnostic['code'] if isinstance(e,syn.SynError) else type(e).__name__
        counts[row['status']]=counts.get(row['status'],0)+1
    translated=counts.get('translated_python_syntax_checked',0)
    code_rows=[r for r in rows if r['status']!='asset_or_build_review_required']
    code_bytes=sum(r['bytes'] or 0 for r in code_rows)
    translated_bytes=sum(r['bytes'] or 0 for r in code_rows if r['status']=='translated_python_syntax_checked')
    # Conservative preliminary proxy; links/submodules with unknown size block the gate.
    unknown_size=sum(r['bytes'] is None for r in code_rows)
    coverage={'basis':'original tracked source bytes including comments; excludes provisional asset/build review entries; not verified logical coverage',
              'source_bytes':code_bytes,'translated_bytes':translated_bytes,'unknown_size_entries':unknown_size,
              'translated_percent':round(100*translated_bytes/code_bytes,6) if code_bytes else 0,
              'syntactic_90_pass':code_bytes>0 and unknown_size==0 and translated_bytes*10>=code_bytes*9}
    blockers=sum(v for k,v in counts.items() if k not in ('translated_python_syntax_checked','asset_or_build_review_required'))
    return {'schema':PROFILE,'commit':commit,'files':rows,'counts':counts,
            'translated_files':translated,'blocking_files':blockers,'coverage':coverage,
            'recognized_code_complete':translated>0 and blockers==0,
            'product_complete':False,
            'evidence':'per-file import and generated Python syntax check only; no cross-file linking, assets/build review, equivalence or product acceptance',
            **({'programs':programs} if include_programs else {})}
