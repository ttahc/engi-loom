"""Authorized synthetic AP214 single-path subassembly split. Not a general STEP editor."""
import argparse,hashlib,importlib.util,json,platform,re,subprocess,sys
from pathlib import Path

EXPECTED_SOURCE='d7bb3b88a602a6fd655b3d2b5f0baec2da4c8442d6ba7e67572d163c8c5ce7f0'
BEFORE=[['ROOT'],['ROOT/A','ROOT/S1/B','ROOT/S2/B'],['ROOT/S1','ROOT/S2']]
LEAF_BOM=[{'paths':['ROOT/A','ROOT/S1/B','ROOT/S2/B'],'quantity':3}]
AFTER=[['ROOT'],['ROOT/A','ROOT/S1/B','ROOT/S2/B'],['ROOT/S1'],['ROOT/S2']]
TARGET='ROOT/S1/B'
POLICY={'definition_change':'split_only_ROOT/S1_subassembly_definition','target':TARGET,'allowed_definition_partition':AFTER,
        'allowed_geometry_paths':[TARGET],'operation':{'kind':'set_B_local_x_mm','before':10,'after':13}}

def require(x,msg):
    if not x: raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    raw=p.read_bytes();return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def refs(s):return [int(x) for x in re.findall(r'#(\d+)',s)]
def recmap(s,m):return re.sub(r'#(\d+)',lambda x:'#'+str(m.get(int(x[1]),int(x[1]))),s)
def one(g,pred,msg):
    a=[i for i,v in g.records.items() if pred(v)];require(len(a)==1,msg);return a[0]
def nodes(g):
    child={e[2] for es in g.edges.values() for e in es};root=next(iter(set(g.product)-child));data={}
    def visit(p,path,t):
        data[path]=(p,t)
        for key,_,c,_,frame in g.edges.get(p,()):visit(c,path+'/'+key,gm.compose(t,frame))
    visit(root,g.product[root],gm.I);return data
def partition(g):
    groups={}
    for p,(i,_) in nodes(g).items():groups.setdefault(i,[]).append(p)
    return sorted(sorted(v) for v in groups.values())
def leaf_bom(g):
    groups={}
    for path,i,_,auth in g.leaves():
        require(auth,'leaf author path unavailable')
        groups.setdefault(i,[]).append(path)
    return sorted([{'paths':sorted(v),'quantity':len(v)} for v in groups.values()],key=lambda v:v['paths'])
def root_edge(g,path):
    r=next(i for i,v in g.product.items() if v=='ROOT')
    key=path.split('/')[1]
    es=[e for e in g.edges[r] if e[0]==key and e[1]==key]
    require(len(es)==1,'authored root occurrence unavailable')
    e=es[0];c=e[2]
    m=[i for i,s in g.records.items() if s.startswith('NEXT_ASSEMBLY_USAGE_OCCURRENCE(') and refs(s)==[r,c] and f"','{key}',''," in s]
    require(len(m)==1,'root occurrence record ambiguous')
    return r,c,m[0],e
def replace_old(text,old,new):
    # This fixture has one canonical record per line. Preserve the exact remaining bytes.
    for i,v in new.items():
        a=f'#{i} = {old[i]};\n';b=f'#{i} = {v};\n'
        require(text.count(a)==1,'original record not uniquely replaceable')
        text=text.replace(a,b)
    return text

def split(g, root_path):
    """Internal synthetic implementation only. Public wrapper enforces the exact authorization."""
    require(partition(g)==BEFORE,'input sharing partition differs from fixed fixture')
    r,s,n,e=root_edge(g,root_path)
    require(g.product[s]=='S' and len(g.edges[s])==1,'unsupported subassembly')
    key,auth,leaf,dst,local=g.edges[s][0]
    require(key==auth=='B' and local[0]==gm.I[0] and gm.near(local[1],(10,0,0)),'wrong B pre-state')
    oldpoint,*_=gm.Graph.match(g,dst,r"AXIS2_PLACEMENT_3D\('',"+gm.REF+","+gm.REF+","+gm.REF+r"\)")
    require(g.refs[oldpoint]==1 and g.refs[dst]==2,'unexpected point or placement references')
    form,ctx=refs(g.records[s]);label=refs(g.records[form])[0]
    shape=one(g,lambda v:v==f"PRODUCT_DEFINITION_SHAPE('','',#{s})",'subassembly shape')
    rep=g.rep[s]
    sdr=one(g,lambda v:v==f'SHAPE_DEFINITION_REPRESENTATION(#{shape},#{rep})','subassembly representation')
    category=one(g,lambda v:v==f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#{label}))",'category')
    b=cap.naus(g,s,leaf);b_cdsr,b_rel,b_tr,b_ds=cap.relation(g,b)
    _,r_rel,_,_=cap.relation(g,n)
    ids=[sdr,shape,s,form,label,rep,dst,oldpoint,category,b_cdsr,b_rel,b_tr,b_ds,b]
    require(len(set(ids))==len(ids),'clone mapping alias')
    m={old:max(g.records)+1+k for k,old in enumerate(ids)}
    added={m[i]:recmap(g.records[i],m) for i in ids}
    # Distinct subassembly product label and distinct NAUO id; preserve author key B.
    added[m[label]]=added[m[label]].replace("'S','S'","'S-local','S-local'",1)
    added[m[oldpoint]]="CARTESIAN_POINT('',(13.,0.,0.))"
    added[m[b]]=re.sub(r"^NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*'","NEXT_ASSEMBLY_USAGE_OCCURRENCE('split-local-B'",added[m[b]])
    changed={r_rel:recmap(g.records[r_rel],{rep:m[rep]}),n:recmap(g.records[n],{s:m[s]})}
    require(all(changed[i]!=g.records[i] for i in changed),'root bound not changed')
    text=replace_old(g.text,g.records,changed)
    end='ENDSEC;\nEND-ISO-10303-21;\n';require(text.endswith(end),'unexpected footer')
    text=text[:-len(end)]+''.join(f'#{i} = {v};\n' for i,v in sorted(added.items()))+end
    ng=gm.Graph(text)
    require({i for i in g.records if g.records[i]!=ng.records[i]}==set(changed),'unexpected existing record mutation')
    require(set(ng.records)-set(g.records)==set(added),'unexpected added record')
    # The cloned leaf occurrence must still bind existing leaf product + representation.
    require(g.rep[leaf]==ng.rep[leaf] and ng.edges[m[s]][0][2]==leaf,'leaf sharing not retained by split construction')
    return text,{'changed_original_record_ids':sorted(changed),'added_record_ids':sorted(added),'cloned_leaf_definition':False,'target_subassembly_old':s,'target_subassembly_new':m[s]}

def leaf_break(text):
    """Negative-only: duplicate leaf product/formation/shape definition while reusing shape representation."""
    g=gm.Graph(text)
    n=nodes(g);leaf=n[TARGET][0];s=n['ROOT/S1'][0]
    b=cap.naus(g,s,leaf)
    form,ctx=refs(g.records[leaf]);label=refs(g.records[form])[0]
    pds=one(g,lambda v:v==f"PRODUCT_DEFINITION_SHAPE('','',#{leaf})",'leaf shape')
    sdr=one(g,lambda v:v==f'SHAPE_DEFINITION_REPRESENTATION(#{pds},#{g.rep[leaf]})','leaf representation')
    cat=one(g,lambda v:v==f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#{label}))",'leaf category')
    ids=[leaf,form,label,pds,sdr,cat];m={old:max(g.records)+1+k for k,old in enumerate(ids)}
    added={m[i]:recmap(g.records[i],m) for i in ids}
    added[m[label]]=added[m[label]].replace("'A','A'","'A-copy','A-copy'",1)
    changed={b:recmap(g.records[b],{leaf:m[leaf]})}
    text=replace_old(g.text,g.records,changed)
    end='ENDSEC;\nEND-ISO-10303-21;\n';require(text.endswith(end),'unexpected footer')
    text=text[:-len(end)]+''.join(f'#{i} = {v};\n' for i,v in sorted(added.items()))+end
    gm.Graph(text);return text

def accept(source,output,policy):
    # Independent geometry + path placement gate from prior pinned experiment.
    # Its strict sharing test should FAIL on authorized split, while all other
    # sub-gates must pass. We explicitly replace only the partition expectation.
    result={'status':'INCOMPLETE','checks':{},'sha256':sha(output)}
    try:
        g0=gm.Graph(source.read_text());g1=gm.Graph(output.read_text())
        n0,n1=nodes(g0),nodes(g1)
        a=cap.step_accept(source,output,policy['allowed_geometry_paths'],gm)
        result['strict_preserve_all_sharing']=a
        paths=set(n0)==set(n1)
        placements=paths and all(gm.near(n0[k][1][1],n1[k][1][1]) and all(gm.near(x,y) for x,y in zip(n0[k][1][0],n1[k][1][0])) for k in n0 if k!=TARGET)
        result['before_partition']=partition(g0);result['after_partition']=partition(g1)
        result['before_leaf_bom']=leaf_bom(g0);result['after_leaf_bom']=leaf_bom(g1)
        c={k:v for k,v in a['checks'].items() if k!='sharing'}
        c.update(exact_authorized_definition_partition=partition(g1)==policy['allowed_definition_partition'],
            all_unchanged_node_placements=placements,source_pre_partition=partition(g0)==BEFORE,leaf_bom_unchanged=result['before_leaf_bom']==result['after_leaf_bom']==LEAF_BOM)
        result['checks']=c;result['status']='PASS' if all(c.values()) else 'FAIL'
    except (ValueError,KeyError,IndexError,subprocess.SubprocessError) as e:
        result['reason']=str(e)
    return result

def route(req,source,dest):
    r={'status':'REJECTED','reason':None,'output':None}
    if req.get('source_sha256')!=sha(source):r['reason']='STALE_SOURCE';return r
    if sha(source)!=EXPECTED_SOURCE:r['reason']='UNPROVEN_SOURCE_FIXTURE';return r
    if req.get('authorization')!=POLICY:r['reason']='EXPLICIT_DEFINITION_CHANGE_AUTHORIZATION_REQUIRED';return r
    if dest.exists():r['reason']='OUTPUT_EXISTS';return r
    try:
        text,construction=split(gm.Graph(source.read_text()),'ROOT/S1')
        dest.write_text(text)
        r.update(construction=construction,acceptance=accept(source,dest,POLICY))
        r['status']='ACCEPTED_STAGED_ARTIFACT' if r['acceptance']['status']=='PASS' else 'INVALID_STAGED_ARTIFACT'
        r['output']=dest.name
    except (ValueError,KeyError,IndexError,OSError) as e:r['reason']=str(e)
    return r

def physical_only(native):
    # Fixed independent analytical targets, intentionally no author identity or
    # semantic-equivalence inference from the unordered physical shape set.
    expected=[((5,2,1),(0,0,0,10,4,2)),
              ((38,28,1),(36,23,0,40,33,2)),
              ((82,35,1),(80,30,0,84,40,2))]
    rem=list(native['solids'])
    for center,bounds in expected:
        hits=[x for x in rem if gm.near(x['center'],center) and gm.near(x['bounds'],bounds) and abs(x['volume']-80)<1e-6 and x['valid']]
        if len(hits)!=1:return False
        rem.remove(hits[0])
    return not rem and abs(native['total']-240)<1e-6
def api_probe(source,out):
    import cadquery as cq
    r={'version':cq.__version__,'stage':'load'}
    try:
        assy=cq.Assembly.load(str(source));r['objects']=list(assy.objects)
        r['stage']='identity_check'
        require('S1/B' in assy.objects,'authored path not available')
        assy.objects['S1/B'].loc=cq.Location(cq.Vector(13,0,0))
        r['stage']='export';assy.export(str(out))
        r['stage']='exported'
        r['acceptance']=accept(source,out,{'allowed_geometry_paths':[TARGET],'allowed_definition_partition':BEFORE})
    except Exception as e:r['error_type']=type(e).__name__;r['reason']=str(e)
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--step-tools',type=Path,required=True);p.add_argument('--capability-tools',type=Path,required=True)
    a=p.parse_args();source=a.source.resolve();out=a.out.resolve();out.mkdir()
    require(sha(source)==EXPECTED_SOURCE,'source fixture SHA mismatch')
    step=a.step_tools.resolve();ct=a.capability_tools.resolve()
    require(blob(step/'step_graph.py')=='acb7c295430d62c3bc81e683fc31638b68d825c5','pinned graph mismatch')
    require(blob(step/'measure_freecad.py')=='65bc3a529ff758f25c924ae2d7158d866bff57b0','pinned geometry readback mismatch')
    require(blob(ct/'run_capability.py')=='18641d3f85b1594d85d01215ca37882fdc1f1371','pinned capability mismatch')
    sys.path[:0]=[str(step),str(ct)]
    global gm,cap
    import step_graph as gm,run_capability as cap,cadquery as cq,OCP
    cap.GRAPH_TOOLS=step
    require((cq.__version__,OCP.__version__)==('2.7.0','7.8.1.1'),'unsupported tool versions')
    c={}
    c['cadquery-native']=api_probe(source,out/'cadquery-api.step')
    proc=subprocess.run(['/usr/bin/python3',str(Path(__file__).with_name('probe_freecad.py')),str(source),str(out/'freecad-api.step')],capture_output=True,text=True,timeout=60)
    # Import/export may print progress; receipt is the final JSON line.
    native=json.loads(proc.stdout.strip().splitlines()[-1]);native['returncode']=proc.returncode
    if (out/'freecad-api.step').exists():
        native['acceptance_without_split_authorization']=accept(source,out/'freecad-api.step',{'allowed_geometry_paths':[TARGET],'allowed_definition_partition':BEFORE})
        native['acceptance_with_split_authorization']=accept(source,out/'freecad-api.step',POLICY)
        native['geometry_only']=json.loads(subprocess.check_output(['/usr/bin/python3',str(step/'measure_freecad.py'),str(out/'freecad-api.step')],text=True))
    if 'geometry_only' in native:native['unordered_geometry_matches_analytic']=physical_only(native['geometry_only'])
    c['freecad-native-diagnostic']=native
    strict=cap.request('AP214',TARGET,source,[TARGET],cap.STEP_SEMANTICS)
    c['prior-unapproved-route']=cap.choose(strict,source,out/'old-must-not-exist.step',gm,None,None,None)
    req={'source_sha256':sha(source),'authorization':POLICY}
    c['no-explicit-permission']=route({'source_sha256':sha(source)},source,out/'no-auth.step')
    c['wrong-permission']=route({**req,'authorization':{**POLICY,'allowed_definition_partition':BEFORE}},source,out/'wrong-auth.step')
    c['stale-request']=route({**req,'source_sha256':'0'*64},source,out/'stale.step')
    c['authorized-split']=route(req,source,out/'split.step')
    c['silent-split']=accept(source,out/'split.step',{'allowed_geometry_paths':[TARGET],'allowed_definition_partition':BEFORE})
    # Negative: unchanged old shared update moves both branches, despite valid geometry.
    text,_=gm.Graph(source.read_text()).patch_b();(out/'unsafe-shared.step').write_text(text)
    c['unsafe-shared']=accept(source,out/'unsafe-shared.step',POLICY)
    # Negative: split/edit the other occurrence.
    text,_=split(gm.Graph(source.read_text()),'ROOT/S2');(out/'wrong-target.step').write_text(text)
    c['wrong-target']=accept(source,out/'wrong-target.step',POLICY)
    # Negative: preserve geometry and path but copy leaf definition too.
    text=leaf_break((out/'split.step').read_text());(out/'leaf-copy.step').write_text(text)
    c['leaf-copied']=accept(source,out/'leaf-copy.step',POLICY)
    checks={
        'cadquery_does_not_claim_success':c['cadquery-native']['stage']=='load' and c['cadquery-native'].get('error_type')=='ValueError' and not (out/'cadquery-api.step').exists(),
        'freecad_native_no_unapproved_acceptance':native.get('acceptance_without_split_authorization',{}).get('status')!='PASS',
        'freecad_native_shape_matches_but_authored_identity_lost':native['stage']=='exported' and native.get('unordered_geometry_matches_analytic') is True and native['acceptance_with_split_authorization']['status']=='FAIL' and not native['acceptance_with_split_authorization']['checks']['paths'],
        'old_gate_rejects_no_output':c['prior-unapproved-route']['reason']=='EDIT_SCOPE_MISMATCH' and not (out/'old-must-not-exist.step').exists(),
        'explicit_permission_required':c['no-explicit-permission']['reason']=='EXPLICIT_DEFINITION_CHANGE_AUTHORIZATION_REQUIRED' and not (out/'no-auth.step').exists(),
        'wrong_permission_rejected':c['wrong-permission']['reason']=='EXPLICIT_DEFINITION_CHANGE_AUTHORIZATION_REQUIRED' and not (out/'wrong-auth.step').exists(),
        'stale_rejected':c['stale-request']['reason']=='STALE_SOURCE' and not (out/'stale.step').exists(),
        'authorized_split_pass':c['authorized-split']['status']=='ACCEPTED_STAGED_ARTIFACT',
        'only_partition_changed':c['authorized-split']['acceptance']['strict_preserve_all_sharing']['checks']['sharing']==False and all(c['authorized-split']['acceptance']['checks'].values()),
        'silent_split_rejected':c['silent-split']['status']=='FAIL' and c['silent-split']['checks']['geometry'] and not c['silent-split']['checks']['exact_authorized_definition_partition'],
        'unsafe_shared_rejected':c['unsafe-shared']['status']=='FAIL' and not c['unsafe-shared']['checks']['geometry'],
        'wrong_path_rejected':c['wrong-target']['status']=='FAIL' and not c['wrong-target']['checks']['placement'],
        'leaf_copy_rejected_despite_geometry':c['leaf-copied']['status']=='FAIL' and c['leaf-copied']['checks']['geometry'] and not c['leaf-copied']['checks']['exact_authorized_definition_partition'] and not c['leaf-copied']['checks']['leaf_bom_unchanged'],
        'explicit_leaf_bom_retained':c['authorized-split']['acceptance']['before_leaf_bom']==c['authorized-split']['acceptance']['after_leaf_bom']==LEAF_BOM,
        'source_immutable':sha(source)==EXPECTED_SOURCE}
    report={'source_sha256':sha(source),'python':platform.python_version(),'cadquery':cq.__version__,'ocp':OCP.__version__,'policy':POLICY,'cases':c,'checks':checks,'artifact_sha256':{x.name:sha(x) for x in out.iterdir() if x.suffix=='.step'},'limits':'fixed fixture only; no general AP214 schema validation, no CAD parametric history, no production, definition split requires explicit synthetic authorization'}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,v in checks.items():print(k,v,flush=True)
    print('assertions',sum(checks.values()),'/',len(checks));require(all(checks.values()),'failed controls')
if __name__=='__main__':main()
