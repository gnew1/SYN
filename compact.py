"""SYN compact text 0.1: lossless graph notation; no eval or neural translation."""
import argparse
import json
import re
import sys
import syn

def parse(text):
    if not isinstance(text,str) or len(text.encode('utf-8'))>syn.MAX_BYTES:
        syn.fail('E_SIZE',None,'compact source too large')
    lines=text.splitlines()
    if not lines or lines[0]!='SYN 0.1': syn.fail('E_FORMAT',None,'expected SYN 0.1 header')
    nodes={}; root=None
    for i,line in enumerate(lines[1:],2):
        if not line.strip(): continue
        if root is not None: syn.fail('E_PARSE',None,'content after root',line=i)
        words=line.split()
        if words[0]=='return' and len(words)==2:
            root=words[1]; continue
        if len(words)<3 or words[1]!='=': syn.fail('E_PARSE',None,'expected name = operation arguments',line=i)
        n,_,op,*args=words
        if n in nodes: syn.fail('E_DUPLICATE',n,'duplicate node',line=i)
        if len(nodes)>=syn.MAX_NODES: syn.fail('E_SIZE',None,'too many nodes')
        if op=='const':
            if len(args)!=1: syn.fail('E_ARITY',n,'expected one literal',line=i)
            x=args[0]
            if x in ('true','false'): args=[x=='true']
            elif re.fullmatch(r'-?(0|[1-9][0-9]{0,77})',x): args=[int(x)]
            else: syn.fail('E_VALUE',n,'invalid bounded integer or boolean',line=i)
        nodes[n]=[op,*args]
    p={'syn':'0.1','nodes':nodes,'root':root}
    syn.validate(p)
    return p

def render(p):
    syn.validate(p)
    lines=['SYN 0.1']
    for n,(op,*args) in p['nodes'].items():
        vals=[json.dumps(x) if type(x) in (bool,int) else x for x in args]
        lines.append(' '.join([n,'=',op,*vals]))
    lines.append('return '+p['root'])
    return '\n'.join(lines)+'\n'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['parse','render','run']);p.add_argument('file');p.add_argument('--inputs',default='{}')
    a=p.parse_args()
    try:
        if a.command=='render':
            print(render(syn.load(a.file)),end='');return 0
        with open(a.file,'rb') as f: raw=f.read(syn.MAX_BYTES+1)
        if len(raw)>syn.MAX_BYTES: syn.fail('E_SIZE',None,'source too large')
        graph=parse(raw.decode('utf-8'))
        print(json.dumps(graph if a.command=='parse' else syn.execute(graph,json.loads(a.inputs,object_pairs_hook=syn.unique)),separators=(',',':')))
        return 0
    except (ValueError,OSError,RecursionError) as e:
        print(json.dumps(e.diagnostic if isinstance(e,syn.SynError) else {'code':'E_INPUT','detail':str(e)}),file=sys.stderr);return 1
if __name__=='__main__': sys.exit(main())
