"""Bounded additive AP214 active shape representation context gate, with native load diagnostics."""
import argparse,hashlib,io,json,platform,re,subprocess,sys
from pathlib import Path

def require(v,msg):
    if not v:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
REF=r"#(\d+)"
REP=re.compile(r"(?:ADVANCED_BREP_)?SHAPE_REPRESENTATION\('',\(([#0-9, ]+)\),"+REF+r"\)")
CONTEXT=re.compile(r"\(\s*GEOMETRIC_REPRESENTATION_CONTEXT\((\d+)\)\s+"
  r"GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT\(\s*\(#[0-9, #]+\)\s*\)\s+"
  r"GLOBAL_UNIT_ASSIGNED_CONTEXT\s*\(\s*\((#\d+(?:\s*,\s*#\d+)*)\)\s*\)\s+"
  r"REPRESENTATION_CONTEXT\('[^']*',\s*'[^']*'\)\s*\)")
UNIT_KINDS={
  "( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )":"length-mm",
  "( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )":"plane-radian",
  "( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )":"solid-steradian",
}

def context_gate(g):
    """Inspect actual referenced contexts, not all LENGTH_UNIT records in file.
    The verifier is restricted to active fixture assembly/BREP 3D representations;
    no conversion, generic complex entity parser or assumption about other schemas.
    """
    active=sep.nodes(g)
    grouped={}
    for path,(defn,_) in active.items():grouped.setdefault(g.rep[defn],[]).append(path)
    rows=[]
    for rep,paths in sorted(grouped.items()):
        row={'representation_entity':rep,'author_paths':sorted(paths),'status':'INCOMPLETE'}
        rows.append(row)
        m=REP.fullmatch(g.records[rep])
        if not m:
            row['reason']='representation syntax unsupported';continue
        ctx=int(m[2]);record=g.records[ctx];row.update(context_entity=ctx,context_record=record)
        if 'GEOMETRIC_REPRESENTATION_CONTEXT(' not in record:
            row.update(status='FAIL',reason='referenced entity lacks geometric representation context type');continue
        m=CONTEXT.fullmatch(record)
        if not m:
            row['reason']='context syntax unsupported';continue
        row['dimension']=int(m[1])
        if row['dimension']!=3:
            row.update(status='FAIL',reason='not 3D context');continue
        refs=[int(i) for i in re.findall(REF,m[2])];row['unit_entities']=refs
        if len(refs)!=len(set(refs)):
            row.update(status='FAIL',reason='duplicate assigned unit references');continue
        types=[UNIT_KINDS.get(g.records[i],'unsupported') for i in refs]
        row['unit_kinds']=types
        if 'unsupported' in types:
            row['reason']='assigned unit grammar or unit kind unsupported';continue
        if types.count('length-mm')!=1:
            row.update(status='FAIL',reason='expected one assigned millimetre length unit');continue
        if sorted(types)!=['length-mm','plane-radian','solid-steradian']:
            row['reason']='other assigned unit combinations unsupported';continue
        row.update(status='PASS',length_unit_entity=refs[types.index('length-mm')])
    vals={r['status'] for r in rows}
    status='FAIL' if 'FAIL' in vals else 'INCOMPLETE' if 'INCOMPLETE' in vals else 'PASS'
    return {'status':status,'representations':rows}

def native_diagnostic(path):
    """Use mature OCCT load diagnostics; only classify confirmed relevant error."""
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_ItemsByEntity,IFSelect_RetDone
    r=STEPControl_Reader();status=r.ReadFile(str(path));b=io.BytesIO()
    r.PrintCheckLoad(b,True,IFSelect_ItemsByEntity)
    fail_text=b.getvalue().decode('utf-8',errors='replace')
    all_diag=io.BytesIO();r.PrintCheckLoad(all_diag,False,IFSelect_ItemsByEntity)
    all_text=all_diag.getvalue().decode('utf-8',errors='replace')
    # Confirm the specific diagnostic in this pinned reader/version. Do not
    # guess severity of unrelated checks or interpret localized messages as proof.
    confirmed=bool(re.search(r"Type:(?:ADVANCED_BREP_)?SHAPE_REPRESENTATION\s*\n[^\n]*context_of_items[^\n]*Entity has illegal type",fail_text))
    return {'read_status':str(status),'read_done':status==IFSelect_RetDone,'fails_only':fail_text,'all_diagnostics':all_text,
            'confirmed_representation_context_type_error':confirmed,
            'unclassified_failure_diagnostics':bool(fail_text) and not confirmed}

def run_case(src,dest,mode,step):
    # Old full FreeCAD gate is called unchanged on the actual file when available.
    old=pid.old_accept(src,dest,mode)
    geo=pid.geometry(dest,mode,step)
    prev=pid.new_accept(src,dest,geo)
    g,_=pid.product_snapshot(dest)
    gate=context_gate(g)
    native=native_diagnostic(dest)
    status='PASS' if prev['status']=='PASS' else prev['status']
    if gate['status']=='FAIL' or native['confirmed_representation_context_type_error']:status='FAIL'
    elif status=='PASS' and (gate['status']!='PASS' or not native['read_done']):status='INCOMPLETE'
    # Diagnostics outside this targeted predicate are preserved for a separate
    # review, not blindly made context failures or told to be harmless.
    if status=='PASS' and native['unclassified_failure_diagnostics']:status='INCOMPLETE'
    old_global_mm=all("SI_UNIT(.MILLI.,.METRE.)" in v for v in g.records.values() if "LENGTH_UNIT()" in v)
    return {'sha256':sha(dest),'old_global_mm':old_global_mm,'old':old,'geometry':geo,'prior_product_gate':prev,
            'context_gate':gate,'native_load_diagnostics':native,'new_status':status}
def main():
    ap=argparse.ArgumentParser()
    for n in ('shared','split','leaf-copy','prior-id-negative','step-tools','capability-tools','separation-tools','product-tools','out'):ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--geometry',choices=['freecad','ocp'],required=True)
    ns=ap.parse_args();out=ns.out.resolve();out.mkdir()
    require(platform.python_version()=='3.12.16','unexpected Python')
    import OCP,importlib.metadata as md
    require(OCP.__version__=='7.8.1.1' and md.version('cadquery-ocp')=='7.8.1.1.post1','unexpected OCP version')
    step=ns.step_tools.resolve();capa=ns.capability_tools.resolve();sdir=ns.separation_tools.resolve();pdir=ns.product_tools.resolve()
    for p,b in [(step/'step_graph.py','acb7c295430d62c3bc81e683fc31638b68d825c5'),(step/'measure_freecad.py','65bc3a529ff758f25c924ae2d7158d866bff57b0'),(capa/'run_capability.py','18641d3f85b1594d85d01215ca37882fdc1f1371'),(sdir/'run_separation.py','81d662e40d31b83a2cbcf255a680128bcb49bfa4'),(pdir/'probe_product_id.py','e608ff2920cf967e370da45eaef48815b5b285f6')]:
        require(blob(p)==b,'prior verifier mismatch '+p.name)
    sys.path[:0]=[str(step),str(capa),str(sdir),str(pdir)]
    global gm,sep,pid
    import step_graph as gm,run_separation as sep,run_capability as cap,probe_product_id as pid
    sep.gm=gm;sep.cap=cap;cap.GRAPH_TOOLS=step;pid.gm=gm;pid.sep=sep;pid.cap=cap
    src=ns.shared.resolve();split=ns.split.resolve();leaf=ns.leaf_copy.resolve();prior_id=ns.prior_id_negative.resolve()
    require(sha(prior_id)=='7d6ae31b1363729789c65cd66b3512d1ea53e93f83b54e254ece91c2b53952e7','prior ID control mismatch')
    for k,p in [('shared',src),('split',split),('leaf-copy',leaf)]:require(sha(p)==pid.BEFORE[k],'source mismatch '+k)
    raw=split.read_text();token="#437 = SHAPE_REPRESENTATION('',(#11,#438),#394);"
    require(raw.count(token)==1,'unexpected fixture representation')
    files={'original':split,'leaf-copy-negative':leaf,'product-id-negative':prior_id}
    for key,newctx in [('valid-alternate-context',27),('invalid-length-unit-as-context',395)]:
        p=out/(key+'.step');p.write_text(raw.replace(token,token.replace('#394','#'+str(newctx))))
        files[key]=p
    cases={k:run_case(src,p,ns.geometry,step) for k,p in files.items()}
    # Additional uniqueness checks are explicitly text-only. The native
    # reader is not invoked on these extra malformed contexts.
    controls={}
    for k,units in [('two-mm-length-units','(#395,#28,#396,#397)'),('missing-length-unit','(#396,#397)')]:
        p=raw.replace('(#395,#396,#397)',units)
        require(p!=raw,'unexpected fixture unit list')
        g=gm.Graph(p);controls[k]=context_gate(g)
    oldpass='PASS' if ns.geometry=='freecad' else 'PASS_STRUCTURE_ONLY'
    pos=cases['original'];good=cases['valid-alternate-context'];bad=cases['invalid-length-unit-as-context'];prevbad=cases['leaf-copy-negative']
    c={
        'original-old-and-new-pass':pos['old']['status']==oldpass and pos['new_status']=='PASS',
        'valid-context-reuse-pass':good['old']['status']==oldpass and good['new_status']=='PASS',
        'all_three_old_global_mm_predicate_pass':all(cases[k]['old_global_mm'] for k in ('original','valid-alternate-context','invalid-length-unit-as-context')),
        'old_context_type_negative_false_accept':bad['old']['status']==oldpass and bad['prior_product_gate']['status']=='PASS',
        'all_three_real_geometry_readbacks_pass':all(cases[k]['geometry']['pass'] for k in ('original','valid-alternate-context','invalid-length-unit-as-context')),
        'native_retdone_does_not_imply_clean_load':bad['native_load_diagnostics']['read_done'] and bad['native_load_diagnostics']['confirmed_representation_context_type_error'],
        'legal_controls_no_targeted_native_error':all(not x['native_load_diagnostics']['confirmed_representation_context_type_error'] for x in (pos,good)),
        'context_gate_rejects_wrong_entity_type':bad['context_gate']['status']=='FAIL' and bad['new_status']=='FAIL' and any(r.get('context_entity')==395 and r['status']=='FAIL' for r in bad['context_gate']['representations']),
        'valid_context_gate_traces_assigned_mm':any(r.get('representation_entity')==437 and r.get('context_entity')==27 and r.get('length_unit_entity')==28 and r['status']=='PASS' for r in good['context_gate']['representations']),
        'text_controls_require_unique_length_assignment':all(v['status']=='FAIL' and any(r.get('reason')=='expected one assigned millimetre length unit' for r in v['representations']) for v in controls.values()),
        'old_leaf_copy_negative_retained':prevbad['prior_product_gate']['status']=='FAIL' and prevbad['new_status']=='FAIL',
        'old_product_identity_negative_retained':cases['product-id-negative']['prior_product_gate']['status']=='FAIL' and cases['product-id-negative']['new_status']=='FAIL' and cases['product-id-negative']['context_gate']['status']=='PASS',
        'source_and_existing_positive_negative_unchanged':all(sha(p)==pid.BEFORE[k] for k,p in [('shared',src),('split',split),('leaf-copy',leaf)]) and sha(prior_id)=='7d6ae31b1363729789c65cd66b3512d1ea53e93f83b54e254ece91c2b53952e7'}
    report={'python':platform.python_version(),'ocp':OCP.__version__,'geometry_backend':ns.geometry,
        'old_gate_scope':'unchanged historical full FreeCAD acceptance' if ns.geometry=='freecad' else 'old structure comparator plus real OCP geometry; not full FreeCAD gate',
        'cases':cases,'text_only_additional_controls':controls,'assertions':c,
        'limits':'only active shape representations of fixed ASCII AP214 fixture, 3D SI mm/radian/steradian; no general schema, conversion, unknown diagnostic severity or native safe edit claims'}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,v in c.items():print(k,v,flush=True)
    print('UNIT CONTEXT checks',sum(c.values()),'/',len(c),flush=True)
    print('RESULT',json.dumps({k:{'old':v['old']['status'],'prior_product':v['prior_product_gate']['status'],'geometry':v['geometry']['pass'],'native_confirmed_context_type_error':v['native_load_diagnostics']['confirmed_representation_context_type_error'],'new_context':v['context_gate']['status'],'new':v['new_status']} for k,v in cases.items()}),flush=True)
    require(all(c.values()),'unexpected control')
if __name__=='__main__':main()
