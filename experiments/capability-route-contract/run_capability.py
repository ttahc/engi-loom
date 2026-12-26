"""Bounded, evidence-based route selection. Synthetic DXF/AP214 contracts only."""
import argparse, hashlib, importlib.util, json, platform, re, subprocess, sys
from pathlib import Path

DXF_SEMANTICS = frozenset(('geometry','author_circle','layers','title_attributes','units','format_version','wcs_normal','block_origin'))
STEP_SEMANTICS = frozenset(('geometry','root_path','definition_sharing','bom_quantity','local_placement','source_immutable'))
OPERATIONS = {'AC1015':{'kind':'set_circle_radius_mm','before':3,'after':4},'AP214':{'kind':'set_B_local_x_mm','before':10,'after':13}}
ROUTES = {
    'dxf-direct': {'schema':'AC1015','operation':OPERATIONS['AC1015'],'requires':('exact fixture gate','unique author circle','source revision'), 'semantics':DXF_SEMANTICS},
    'dxf-hybrid': {'schema':'AC1015','operation':OPERATIONS['AC1015'],'requires':('exact fixture gate','unique author circle','native curve receipt','source revision'), 'semantics':DXF_SEMANTICS|{'native_circle_computation'}},
    'step-direct': {'schema':'AP214','operation':OPERATIONS['AP214'],'requires':('bounded graph','authored leaf','exact affected root paths','source revision','exclusive point and placement'), 'semantics':STEP_SEMANTICS},
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    raw=p.read_bytes();return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def require(x,msg):
    if not x: raise ValueError(msg)

def naus(g,parent,child):
    hits=[]
    for i,s in g.records.items():
        if s.startswith('NEXT_ASSEMBLY_USAGE_OCCURRENCE(') and [int(x) for x in re.findall(r'#(\d+)',s)]==[parent,child]: hits.append(i)
    require(len(hits)==1,'synthetic fixture construction requires unique occurrence')
    return hits[0]
def relation(g,nauo):
    shape=[i for i,s in g.records.items() if s.startswith("PRODUCT_DEFINITION_SHAPE('Placement','Placement of an item',") and [int(x) for x in re.findall(r'#(\d+)',s)]==[nauo]]
    require(len(shape)==1,'fixture placement shape')
    cdsr=[i for i,s in g.records.items() if s.startswith('CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(') and int(re.findall(r'#(\d+)',s)[1])==shape[0]]
    require(len(cdsr)==1,'fixture placement record')
    rel=int(re.findall(r'#(\d+)',g.records[cdsr[0]])[0])
    tr=int(re.findall(r'#(\d+)',g.records[rel])[-1])
    return cdsr[0],rel,tr,shape[0]

def shared_fixture(src, out, Graph):
    """Fixture engineering only: merge exporter-created duplicate subassembly into one definition.
    No generic merger is implied. Fail closed if pinned export shape changes."""
    g=Graph(src.read_text())
    p={name:i for i,name in g.product.items()}
    require(set(p)=={'ROOT','A','S1','S2'},'unexpected fixture product labels')
    r,a,s1,s2=(p[x] for x in ('ROOT','A','S1','S2'))
    a1=naus(g,r,s1);a2=naus(g,r,s2);b2=naus(g,s2,a)
    require(g.rep[s1]!=g.rep[s2],'exporter already shares subassembly; revise fixture construction')
    c2,l2,t2,ds2=relation(g,a2)
    b2_chain=relation(g,b2)
    shape_s2=[i for i,s in g.records.items() if s==f"PRODUCT_DEFINITION_SHAPE('','',#{s2})"]
    require(len(shape_s2)==1,'fixture shape definition')
    sdr=[i for i,s in g.records.items() if s==f'SHAPE_DEFINITION_REPRESENTATION(#{shape_s2[0]},#{g.rep[s2]})']
    require(len(sdr)==1 and sdr[0]<c2,'fixture exporter ordering')
    s2_product=[int(x) for x in re.findall(r'#(\d+)',g.records[s2])][0]
    s2_label=int(re.findall(r'#(\d+)',g.records[s2_product])[0])
    categories=[i for i,s in g.records.items() if s==f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#{s2_label}))"]
    require(len(categories)==1,'fixture product category')
    remove=set(range(sdr[0],c2))|set(b2_chain)|{b2,*categories}
    s1_form=int(re.findall(r'#(\d+)',g.records[s1])[0])
    s1_label=int(re.findall(r'#(\d+)',g.records[s1_form])[0])
    rec=dict(g.records)
    rec[s1_label]=rec[s1_label].replace("'S1','S1'","'S','S'")
    rec[a1]=rec[a1].replace("','',", "','S1',",1)
    rec[a2]=rec[a2].replace("','',","','S2',",1).replace(f'#{s2},$',f'#{s1},$')
    rec[l2]=re.sub(r'#'+str(g.rep[s2])+r'\b','#'+str(g.rep[s1]),rec[l2])
    head=src.read_text().split('\nDATA;',1)[0]+'\nDATA;\n'
    out.write_text(head+''.join(f'#{i} = {rec[i]};\n' for i in sorted(rec) if i not in remove)+'ENDSEC;\nEND-ISO-10303-21;\n')
    v=Graph(out.read_text())
    assert set(x[0] for x in v.leaves())=={'ROOT/A','ROOT/S1/B','ROOT/S2/B'}
    return {'raw_export_sha256':sha(src),'raw_export_subassembly_definitions':2,'shared_subassembly_definitions':1,'shared_definition':next(i for i,n in v.product.items() if n=='S'),'fixture_construction':'merge only the synthetic duplicate subassembly definition; Graph rechecks all references and representation anchors'}

def occurrence_scope(g,target):
    child={e[2] for es in g.edges.values() for e in es};roots=set(g.product)-child
    require(len(roots)==1,'root ambiguous')
    root=next(iter(roots)); paths={}
    def visit(p,path,placements,active):
        require(p not in active,'cycle')
        if not g.edges.get(p): paths[path]=placements; return
        for key,auth,c,dst,_ in g.edges[p]:
            if c not in g.edges: require(bool(auth),'leaf path not authored')
            visit(c,path+'/'+key,placements+(dst,),active|{p})
    visit(root,g.product[root],(),set())
    require(target in paths and paths[target],'target path absent or ambiguous')
    selected=paths[target][-1]
    return sorted(k for k,v in paths.items() if selected in v), selected

def request(schema, target, before, allowed, semantics):
    return dict(schema=schema,operation=dict(OPERATIONS[schema]),target=target,sha256=sha(before),allowed_paths=sorted(allowed),required=sorted(semantics))

def choose(req, before, out, graphmod, dxf, dxf_old, dxf_tools):
    """Run only the accepted route. Output is a new staged artifact, never overwrite source."""
    receipt={'request':req,'status':'REJECTED','route':None,'reason':None,'output':None}
    if req['sha256']!=sha(before): receipt['reason']='STALE_SOURCE';return receipt
    if out.exists(): receipt['reason']='OUTPUT_EXISTS';return receipt
    eligible=[(k,v) for k,v in ROUTES.items() if v['schema']==req['schema'] and req.get('operation')==v['operation'] and set(req['required'])<=v['semantics']]
    if not eligible: receipt['reason']='UNPROVEN_CAPABILITY';return receipt
    try:
        if req['schema']=='AC1015':
            require(req['target']=='HOLES/(10,10,0)' and req['allowed_paths']==[req['target']],'DXF scope unsupported')
            require(dxf.assess(before,3)['combined_pass'],'DXF input contract not verified')
            route=eligible[0][0];receipt['route']=route
            if route=='dxf-direct':
                dxf_old.mutate(before,out,lambda d:dxf_old.set_hole(d,4))
            elif route=='dxf-hybrid':
                native=out.parent/'circle-native.dxf'; native_record=out.parent/'circle-receipt.json'
                proc=subprocess.run(['/usr/bin/python3',str(dxf_tools/'native_backend.py'),'circle','--output',str(native),'--receipt',str(native_record)],capture_output=True,text=True,timeout=60)
                r=json.loads(native_record.read_text());receipt['native_receipt']=r;receipt['native_returncode']=proc.returncode
                require(proc.returncode==0 and r['status']=='ok','native curve not obtained')
                dxf_old.mutate(before,out,lambda d:dxf_old.apply_native(d,native))
            receipt['acceptance']=dxf.assess(out,4)
            require(receipt['acceptance']['combined_pass'],'DXF output gate failed')
        elif req['schema']=='AP214':
            g=graphmod.Graph(before.read_text())
            actual,dst=occurrence_scope(g,req['target']);receipt['affected_paths']=actual
            if actual!=req['allowed_paths']:
                receipt['reason']='EDIT_SCOPE_MISMATCH';return receipt
            # In this bounded experiment the old patch only targets S/B. Guard the actual target.
            require(req['target'].split('/')[-1]=='B','only B supported')
            patch,point=g.patch_b()
            original_lines=g.text.splitlines();new_lines=patch.splitlines()
            diff=[(x,y) for x,y in zip(original_lines,new_lines) if x!=y]
            require(len(original_lines)==len(new_lines) and len(diff)==1 and diff[0][0].startswith(f'#{point} = CARTESIAN_POINT'),'unexpected direct diff')
            require(g.match(dst,r"AXIS2_PLACEMENT_3D\('',"+graphmod.REF+","+graphmod.REF+","+graphmod.REF+r"\)")[0]==point,'patch does not correspond to selected occurrence')
            receipt['route']='step-direct';out.write_text(patch)
            receipt['acceptance']=step_accept(before,out,actual,graphmod)
            require(receipt['acceptance']['pass'],'STEP output gate failed')
        else:
            receipt['reason']='UNPROVEN_CAPABILITY';return receipt
    except (ValueError,KeyError,IndexError,OSError,subprocess.SubprocessError) as e:
        receipt['reason']=str(e)
        if out.exists(): receipt['status']='INVALID_STAGED_ARTIFACT'
        return receipt
    receipt.update(status='ACCEPTED_STAGED_ARTIFACT',output=out.name,sha256=sha(out),source_unchanged=sha(before)==req['sha256'])
    if not receipt['source_unchanged']: receipt.update(status='INVALID_STAGED_ARTIFACT',reason='source changed')
    return receipt

def step_accept(before,after,allowed,gm):
    g0=gm.Graph(before.read_text());g1=gm.Graph(after.read_text())
    a={k:(i,t) for k,i,t,auth in g0.leaves() if auth};b={k:(i,t) for k,i,t,auth in g1.leaves() if auth}
    require(len(a)==len(g0.leaves()) and len(b)==len(g1.leaves()),'path identity unavailable')
    paths=set(a)==set(b)
    def nodes(g):
        child={e[2] for es in g.edges.values() for e in es};root=next(iter(set(g.product)-child));result={}
        def walk(p,path):
            result[path]=p
            for key,_,c,_,_ in g.edges.get(p,()): walk(c,path+'/'+key)
        walk(root,g.product[root]); return result
    n0,n1=nodes(g0),nodes(g1)
    sharing=paths and set(n0)==set(n1) and all((n0[x]==n0[y])==(n1[x]==n1[y]) for x in n0 for y in n0)
    expected={}
    if paths:
        for path,(i,(rot,origin)) in a.items():
            # B local +3 along parent's local X; B local orientation is identity for fixture.
            origin=tuple(x+y for x,y in zip(origin,gm.mul(rot,(3.,0.,0.)))) if path in allowed else origin
            expected[path]=(rot,origin)
    placement=paths and all(gm.near(t[1],b[k][1][1]) and all(gm.near(x,y) for x,y in zip(t[0],b[k][1][0])) for k,t in expected.items())
    geom=json.loads(subprocess.check_output(['/usr/bin/python3',str(GRAPH_TOOLS/'measure_freecad.py'),str(after)],text=True))
    remain=list(geom['solids']);centers={}
    for path,(rot,origin) in expected.items():
        center=tuple(x+y for x,y in zip(origin,gm.mul(rot,(5,2,1))));centers[path]=center
        corners=[tuple(x+y for x,y in zip(origin,gm.mul(rot,(i,j,k)))) for i in (0,10) for j in (0,4) for k in (0,2)]
        bounds=tuple(min(p[d] for p in corners) for d in range(3))+tuple(max(p[d] for p in corners) for d in range(3))
        hits=[s for s in remain if gm.near(s['center'],center) and gm.near(s['bounds'],bounds) and abs(s['volume']-80)<1e-6 and s['valid']]
        if len(hits)==1: remain.remove(hits[0])
    geometry=not remain and len(geom['solids'])==len(a) and abs(geom['total']-80*len(a))<1e-6
    c=dict(paths=paths,sharing=sharing,quantity=len(a)==len(b),placement=placement,geometry=geometry)
    return {'pass':all(c.values()),'checks':c,'expected_centers':centers,'actual_geometry':geom,'actual_origins':{k:t[1] for k,(_,t) in b.items()}}

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--step-tools',type=Path,required=True);p.add_argument('--dxf-tools',type=Path,required=True);p.add_argument('--dxf-gate',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir()
    global GRAPH_TOOLS;GRAPH_TOOLS=a.step_tools.resolve();dxf_tools=a.dxf_tools.resolve();dxf_gate=a.dxf_gate.resolve()
    require(blob(GRAPH_TOOLS/'step_graph.py')=='acb7c295430d62c3bc81e683fc31638b68d825c5','pinned graph mismatch')
    require(blob(dxf_tools/'run_pilot.py')=='fa8bef4844b54b6800818a278266c37fe979e1e0','pinned DXF mismatch')
    require(blob(dxf_gate/'run_extension.py')=='3fb08cbce0a5583ba63b6dc24b67978f1e9750d8','pinned DXF extra gate mismatch')
    require(blob(dxf_tools/'native_backend.py')=='4612f4bdcbddcc81006f058e0a698cedea579ae8','pinned native DXF backend mismatch')
    require(blob(GRAPH_TOOLS/'measure_freecad.py')=='65bc3a529ff758f25c924ae2d7158d866bff57b0','pinned FreeCAD readback mismatch')
    spec=importlib.util.spec_from_file_location('pinned_run_pilot',dxf_tools/'run_pilot.py')
    old=importlib.util.module_from_spec(spec);sys.modules['pinned_run_pilot']=old;spec.loader.exec_module(old)
    sys.path[:0]=[str(GRAPH_TOOLS),str(dxf_gate)]
    import step_graph as gm,run_extension as dxf,cadquery as cq,OCP,ezdxf
    require((cq.__version__,OCP.__version__,ezdxf.__version__)==('2.7.0','7.8.1.1','1.4.5'),'CAD and DXF versions not the pinned experimental route')
    def route(req,src,path):return choose(req,src,out/path,gm,dxf,old,dxf_tools)
    # Actual same source DXF, both qualifying routes; whole route also independently tried as negative baseline.
    db=out/'base.dxf';old.mkfile(db); dh=sha(db)
    dreq=request('AC1015','HOLES/(10,10,0)',db,['HOLES/(10,10,0)'],DXF_SEMANTICS)
    c={}
    c['dxf-direct']=route(dreq,db,'direct.dxf')
    c['dxf-hybrid']=route({**dreq,'required':sorted(DXF_SEMANTICS|{'native_circle_computation'})},db,'hybrid.dxf')
    c['dxf-unproven-history']=route({**dreq,'required':sorted(DXF_SEMANTICS|{'parametric_history'})},db,'history.dxf')
    c['dxf-unproven-operation']=route({**dreq,'operation':{'kind':'set_circle_radius_mm','before':3,'after':7}},db,'wrong-op.dxf')
    c['dxf-stale']=route({**dreq,'sha256':'0'*64},db,'stale.dxf')
    native=out/'whole-native.dxf';nr=out/'whole-receipt.json'
    proc=subprocess.run(['/usr/bin/python3',str(dxf_tools/'native_backend.py'),'whole','--input',str(db),'--output',str(native),'--receipt',str(nr)],capture_output=True,text=True,timeout=60)
    c['dxf-fixed-whole']={'returncode':proc.returncode,'receipt':json.loads(nr.read_text()),'acceptance':dxf.assess(native,4) if native.exists() else None}
    shape=cq.Workplane('XY').box(10,4,2,centered=(False,False,False))
    rt=cq.Assembly(name='ROOT');sub=cq.Assembly(name='S')
    sub.add(shape,name='B',loc=cq.Location(cq.Vector(10,0,0)));rt.add(shape,name='A')
    rt.add(sub,name='S',loc=cq.Location(cq.Vector(40,10,0),cq.Vector(0,0,1),90))
    single=out/'single.step';rt.export(str(single)); sh=sha(single)
    sr=request('AP214','ROOT/S/B',single,['ROOT/S/B'],STEP_SEMANTICS)
    c['step-single']=route(sr,single,'single-direct.step')
    # Make the shared-subassembly fixture from actual pinned-export records.
    rt2=cq.Assembly(name='ROOT');rt2.add(shape,name='A')
    rt2.add(sub,name='S1',loc=cq.Location(cq.Vector(40,10,0),cq.Vector(0,0,1),90))
    rt2.add(sub,name='S2',loc=cq.Location(cq.Vector(80,50,0),cq.Vector(0,0,1),-90))
    exp=out/'duplicate-subassembly.step';rt2.export(str(exp)); shared=out/'shared.step'
    f=shared_fixture(exp,shared,gm.Graph); h=sha(shared)
    # Pre-state native readback from an unchanged copy of shared fixture.
    f['pre_state']=step_accept(shared,shared,[],gm)
    ss=request('AP214','ROOT/S1/B',shared,['ROOT/S1/B'],STEP_SEMANTICS)
    c['step-shared-single']=route(ss,shared,'must-not-exist.step')
    c['step-shared-both']=route({**ss,'allowed_paths':['ROOT/S1/B','ROOT/S2/B']},shared,'shared-both.step')
    # Intentional unsafe baseline in isolated scratch ONLY: old point-reference guard passes.
    g=gm.Graph(shared.read_text());patch,point=g.patch_b();unsafe=out/'unsafe-single.step';unsafe.write_text(patch)
    c['step-unsafe-fixed']={'point':point,'point_refs':g.refs[point],'placement_refs':g.refs[occurrence_scope(g,ss['target'])[1]],'acceptance':step_accept(shared,unsafe,['ROOT/S1/B'],gm)}
    c['step-unproven-history']=route({**ss,'required':sorted(STEP_SEMANTICS|{'parametric_history'})},shared,'history.step')
    c['step-unproven-operation']=route({**ss,'operation':{'kind':'set_B_local_x_mm','before':10,'after':14}},shared,'wrong-op.step')
    c['step-stale']=route({**ss,'sha256':'0'*64},shared,'stale.step')
    def accepted(n):return c[n]['status']=='ACCEPTED_STAGED_ARTIFACT' and c[n]['source_unchanged']
    checks={'dxf_both_verified':accepted('dxf-direct') and accepted('dxf-hybrid'),
        'dxf_whole_not_accepted':not (c['dxf-fixed-whole']['returncode']==0 and (c['dxf-fixed-whole']['acceptance'] or {}).get('combined_pass')),
        'dxf_unknown_refused':c['dxf-unproven-history']['reason']=='UNPROVEN_CAPABILITY' and not (out/'history.dxf').exists(),
        'dxf_unknown_operation_refused':c['dxf-unproven-operation']['reason']=='UNPROVEN_CAPABILITY' and not (out/'wrong-op.dxf').exists(),
        'dxf_stale_refused':c['dxf-stale']['reason']=='STALE_SOURCE' and not (out/'stale.dxf').exists(),
        'step_single_pass':accepted('step-single'),
        'step_shared_baseline_pass':f['pre_state']['pass'],
        'independent_analytic_centers':all(any(gm.near(row['center'],target) for row in f['pre_state']['actual_geometry']['solids']) for target in [(5,2,1),(38,25,1),(82,35,1)]) and all(any(gm.near(row['center'],target) for row in c['step-shared-both']['acceptance']['actual_geometry']['solids']) for target in [(5,2,1),(38,28,1),(82,32,1)]),
        'step_guard_rejects_shared_single':c['step-shared-single']['reason']=='EDIT_SCOPE_MISMATCH' and c['step-shared-single']['affected_paths']==['ROOT/S1/B','ROOT/S2/B'] and not (out/'must-not-exist.step').exists(),
        'step_shared_both_pass':accepted('step-shared-both'),
        'old_guard_false_allows':c['step-unsafe-fixed']['point_refs']==1 and c['step-unsafe-fixed']['placement_refs']==2 and not c['step-unsafe-fixed']['acceptance']['pass'] and not c['step-unsafe-fixed']['acceptance']['checks']['placement'] and not c['step-unsafe-fixed']['acceptance']['checks']['geometry'],
        'step_unknown_refused':c['step-unproven-history']['reason']=='UNPROVEN_CAPABILITY' and not (out/'history.step').exists(),
        'step_unknown_operation_refused':c['step-unproven-operation']['reason']=='UNPROVEN_CAPABILITY' and not (out/'wrong-op.step').exists(),
        'step_stale_refused':c['step-stale']['reason']=='STALE_SOURCE' and not (out/'stale.step').exists(),
        'all_source_bytes_unchanged':(sha(db),sha(single),sha(shared))==(dh,sh,h)}
    report={'python':platform.python_version(),'cadquery':cq.__version__,'ocp':OCP.__version__,'ezdxf':ezdxf.__version__,'routes':{k:{**v,'semantics':sorted(v['semantics'])} for k,v in ROUTES.items()},'fixture':f,'cases':c,'assertions':checks,'source_hashes':{'base.dxf':dh,'single.step':sh,'shared.step':h},'artifact_hashes':{x.name:sha(x) for x in sorted(out.iterdir()) if x.suffix in ('.dxf','.step')},'limits':'synthetic fixtures only; not arbitrary file compatibility, no native CAD history, no production route runner, no concurrent publishing, no independent geometric kernels, no general STEP schema validator'}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,v in checks.items(): print(k,v,flush=True)
    print('checks',sum(checks.values()),'/',len(checks)); require(all(checks.values()),'control failed')
if __name__=='__main__':main()
