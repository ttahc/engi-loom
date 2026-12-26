"""CI replay of pinned public STEP evidence. Native mode uses CadQuery/OCP, NOT FreeCAD."""
import argparse,hashlib,json,platform,sys,tempfile
from pathlib import Path

def blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def near(a,b):
    return len(a)==len(b) and all(abs(x-y)<1e-6 for x,y in zip(a,b))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--mode',choices=['structural','native'],required=True)
    ns=ap.parse_args();root=ns.root.resolve()
    step=root/'experiments/step-assembly-matched-contract'
    capa=root/'experiments/capability-route-contract'
    sep=root/'experiments/step-authorized-separation'
    files={name:(folder/'evidence'/path) for name,folder,path in [
        ('duplicate',capa,'duplicate-subassembly.step'),('shared',capa,'shared.step'),('both',capa,'shared-both.step'),
        ('split',sep,'split.step'),('freecad-output',sep,'freecad-api.step'),('leaf-copy',sep,'leaf-copy.step'),
        ('wrong-target',sep,'wrong-target.step')]}
    checks={}
    def check(k,v):
        checks[k]=bool(v);print(f'{k}: {checks[k]}',flush=True)
    check('exact-python',platform.python_version()=='3.12.16')
    check('pinned-validator-programs',all(blob(p)==expected for p,expected in [
        (step/'step_graph.py','acb7c295430d62c3bc81e683fc31638b68d825c5'),
        (capa/'run_capability.py','18641d3f85b1594d85d01215ca37882fdc1f1371'),
        (sep/'run_separation.py','81d662e40d31b83a2cbcf255a680128bcb49bfa4')]))
    if not all(checks.values()):raise RuntimeError('unverified verifier environment')
    sys.path[:0]=[str(step),str(capa),str(sep)]
    import step_graph as gm,run_capability as cap,run_separation as split
    split.gm=gm;split.cap=cap
    # Independent anchors for the archived first-run artifacts and all four receipt blobs.
    check('receipt-blobs',all(blob(p)==expect for p,expect in [
        (capa/'evidence/final1-results.json','82ea354126a2cc45b62648c06823f57b606e5625'),
        (capa/'evidence/final2-results.json','1b8946c3e577ffe6dc7e5da4bceb62cb52bb359b'),
        (sep/'evidence/final1-results.json','46a07458afd7d207355335b20e5c43bdcd989e99'),
        (sep/'evidence/final2-results.json','d229aac9197185643ff75a598faaeb52ad30a13f')]))
    c=json.loads((capa/'evidence/final1-results.json').read_text())
    s=json.loads((sep/'evidence/final1-results.json').read_text())
    def recorded(p):return (c if p.parent.parent==capa else s)['artifact_hashes' if p.parent.parent==capa else 'artifact_sha256'][p.name]
    check('published-artifact-sha256',all(sha(p)==recorded(p) for p in files.values()))
    check('source-anchor',sha(files['shared'])==split.EXPECTED_SOURCE==s['source_sha256'])
    check('old-unsafe-is-both-output',sha(files['both'])==c['artifact_hashes']['unsafe-single.step']==s['artifact_sha256']['unsafe-shared.step'])
    if not all(checks.values()):raise RuntimeError('artifact/receipt integrity mismatch')
    g={k:gm.Graph(v.read_text()) for k,v in files.items()}
    before=['ROOT/A','ROOT/S1/B','ROOT/S2/B']
    check('shared-partition',split.partition(g['shared'])==split.BEFORE)
    check('split-partition',split.partition(g['split'])==split.AFTER)
    check('split-leaf-bom',split.leaf_bom(g['split'])==split.leaf_bom(g['shared'])==split.LEAF_BOM)
    check('leaf-copy-different-partition',split.partition(g['leaf-copy'])!=split.AFTER and split.leaf_bom(g['leaf-copy'])!=split.LEAF_BOM)
    check('native-output-authored-identity-lost',sorted(k for k,_,_,auth in g['freecad-output'].leaves() if auth)==['ROOT/A','ROOT/S/A001','ROOT/S001/A002'])
    affected,point=cap.occurrence_scope(g['shared'],'ROOT/S1/B')
    check('affected-paths',affected==['ROOT/S1/B','ROOT/S2/B'])
    text,_=g['shared'].patch_b()
    check('old-unsafe-byte-replay',text.encode()==files['both'].read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        req=cap.request('AP214','ROOT/S1/B',files['shared'],['ROOT/S1/B'],cap.STEP_SEMANTICS)
        old=cap.choose(req,files['shared'],tmp/'refused.step',gm,None,None,None)
        check('existing-scope-rejection-no-output',old['reason']=='EDIT_SCOPE_MISMATCH' and not (tmp/'refused.step').exists())
        missing=split.route({'source_sha256':sha(files['shared'])},files['shared'],tmp/'no-auth.step')
        check('explicit-authorization-rejection-no-output',missing['reason']=='EXPLICIT_DEFINITION_CHANGE_AUTHORIZATION_REQUIRED' and not (tmp/'no-auth.step').exists())
    out,_=split.split(g['shared'],'ROOT/S1')
    check('explicit-split-byte-replay',out.encode()==files['split'].read_bytes())
    check('leaf-copy-byte-replay',split.leaf_break(out).encode()==files['leaf-copy'].read_bytes())
    wrong,_=split.split(g['shared'],'ROOT/S2')
    check('wrong-target-byte-replay',wrong.encode()==files['wrong-target'].read_bytes())
    def origins(graph):return {k:t[1] for k,i,t,auth in graph.leaves() if auth}
    expected_origins={'shared':[(0,0,0),(40,20,0),(80,40,0)],'both':[(0,0,0),(40,23,0),(80,37,0)],
                      'split':[(0,0,0),(40,23,0),(80,40,0)],'leaf-copy':[(0,0,0),(40,23,0),(80,40,0)],
                      'wrong-target':[(0,0,0),(40,20,0),(80,37,0)]}
    for k,expected in expected_origins.items():
        actual=origins(g[k]);check(f'{k}-root-path-placement',sorted(actual)==before and all(near(actual[path],target) for path,target in zip(before,expected)))
    if ns.mode=='native':
        import cadquery as cq,OCP,ezdxf
        print('NATIVE VERSIONS',cq.__version__,OCP.__version__,ezdxf.__version__,flush=True)
        check('pinned-cad-releases',(cq.__version__,OCP.__version__,ezdxf.__version__)==('2.7.0','7.8.1.1','1.4.5'))
        # Analytic fixed geometry controls independently of saved FreeCAD receipts.
        A=((5,2,1),(0,0,0,10,4,2));B0=((38,25,1),(36,20,0,40,30,2));B1=((38,28,1),(36,23,0,40,33,2))
        C0=((82,35,1),(80,30,0,84,40,2));C1=((82,32,1),(80,27,0,84,37,2))
        wanted={'duplicate':[A,B0,C0],'shared':[A,B0,C0],'both':[A,B1,C1],'split':[A,B1,C0],
                'leaf-copy':[A,B1,C0],'wrong-target':[A,B0,C1],'freecad-output':[A,B1,C0]}
        for k,expect in wanted.items():
            w=cq.importers.importStep(str(files[k]))
            solids=[s for v in w.vals() for s in v.Solids()]
            got=[]
            for solid in solids:
                b=solid.BoundingBox()
                got.append(dict(center=solid.Center().toTuple(),bounds=(b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),volume=solid.Volume(),valid=solid.isValid()))
            print(k,'ACTUAL OCP',json.dumps(got),flush=True)
            rem=list(got)
            for center,bounds in expect:
                hits=[x for x in rem if near(x['center'],center) and near(x['bounds'],bounds) and abs(x['volume']-80)<1e-6 and x['valid']]
                if len(hits)==1:rem.remove(hits[0])
            check(f'{k}-actual-ocp-readback',len(got)==3 and not rem and abs(sum(v['volume'] for v in got)-240)<1e-6)
        try:
            cq.Assembly.load(str(files['shared']))
            replay='load succeeded'
            failed=False
        except ValueError as exc:
            replay=str(exc);failed=replay=='Unique name is required. S is already in the assembly'
        print('CADQUERY LOAD OBSERVATION',replay)
        check('cadquery-known-load-failure-reproduced',failed)
    print(f'{ns.mode}: {sum(checks.values())}/{len(checks)} actual checks; historical FreeCAD receipts NOT re-executed',flush=True)
    if not all(checks.values()):raise SystemExit(1)
if __name__=='__main__':main()
