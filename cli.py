"""Unified SYN CLI: graph JSON, compact graph, module JSON, compact module."""
import argparse
import json
import sys
import syn
import compact
import module
import module_text

def decode(raw):
    if not isinstance(raw,bytes) or len(raw)>syn.MAX_BYTES:syn.fail('E_SIZE',None,'document too large')
    try:
        text=raw.decode('utf-8')
        if text.startswith('SYN 0.1'):return compact.parse(text)
        if text.lstrip().startswith('('):return module_text.parse(text)
        p=json.loads(text,object_pairs_hook=syn.unique)
    except (ValueError,RecursionError) as e:
        if isinstance(e,syn.SynError):raise
        syn.fail('E_PARSE',None,str(e))
    backend(p).validate(p);return p

def backend(p):
    if not isinstance(p,dict):syn.fail('E_FORMAT',None,'expected SYN document')
    if p.get('syn')=='0.1':return syn
    if p.get('syn') in ('0.2','0.3'):return module
    syn.fail('E_FORMAT',None,'unknown SYN version')

def read(path):
    with open(path,'rb') as f:return decode(f.read(syn.MAX_BYTES+1))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['check','run','hash','json','text'])
    parser.add_argument('file');parser.add_argument('--inputs',default='{}')
    parser.add_argument('--fuel',type=int,default=None)
    a=parser.parse_args()
    try:
        p=read(a.file);b=backend(p)
        if a.command=='run':
            inputs=json.loads(a.inputs,object_pairs_hook=syn.unique)
            if b is module:r=module.execute(p,inputs,10000 if a.fuel is None else a.fuel)
            else:
                if a.fuel is not None:syn.fail('E_BUDGET',None,'--fuel is for module 0.2')
                r={'value':syn.execute(p,inputs)}
        elif a.command=='check':r=b.validate(p)
        elif a.command=='hash':r=b.identity(p)
        elif a.command=='json':r=p
        else:
            print((compact.render(p) if b is syn else module_text.render(p)),end='');return 0
        print(json.dumps(r,indent=2));return 0
    except (ValueError,OSError,RecursionError,TypeError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
