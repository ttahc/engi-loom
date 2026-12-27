"""Minimal reusable research ingress; two pinned synthetic fixtures only."""
import argparse,hashlib,importlib.util,json,os,platform,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
DXF='dxf-radius-v01';STEP='step-authorized-split-v01'
USAGE='occurrence_usage_id'
USAGE_MAP={'ROOT/S1/B':{'from':'5','to':'split-local-B'}}
CAT={
 DXF:dict(schema='AC1015',operation={'kind':'set_circle_radius_mm','before':3,'after':4},target='HOLES/(10,10,0)',
 source_sha256='40733c239ef31560b75de7329d502cec6da83542f81850d882094b203ff26f1c',
 scope={'geometry_paths':['HOLES/(10,10,0)'],'definition_change':'none'},
 required=['geometry','author_circle','layers','title_attributes','units','format_version','wcs_normal','block_origin'],route='ezdxf-direct'),
 STEP:dict(schema='AP214',operation={'kind':'set_B_local_x_mm','before':10,'after':13},target='ROOT/S1/B',
 source_sha256='d7bb3b88a602a6fd655b3d2b5f0baec2da4c8442d6ba7e67572d163c8c5ce7f0',
 scope={'geometry_paths':['ROOT/S1/B'],'definition_change':'split_only_ROOT/S1_subassembly_definition',
 'definition_partition':[['ROOT'],['ROOT/A','ROOT/S1/B','ROOT/S2/B'],['ROOT/S1'],['ROOT/S2']]},
 required=['geometry','root_path','definition_sharing','bom_quantity','local_placement','leaf_product_id',
 'leaf_display_name','representation_context','native_load_diagnostics'],route='bounded-STEP-split')
}
PINS={
'dxf-matched-contract/run_pilot.py':'fa8bef4844b54b6800818a278266c37fe979e1e0',
'dxf-gate-extension/run_extension.py':'3fb08cbce0a5583ba63b6dc24b67978f1e9750d8',
'step-assembly-matched-contract/step_graph.py':'acb7c295430d62c3bc81e683fc31638b68d825c5',
'step-assembly-matched-contract/measure_freecad.py':'65bc3a529ff758f25c924ae2d7158d866bff57b0',
'capability-route-contract/run_capability.py':'18641d3f85b1594d85d01215ca37882fdc1f1371',
'step-authorized-separation/run_separation.py':'81d662e40d31b83a2cbcf255a680128bcb49bfa4',
'leaf-product-identity/probe_product_id.py':'e608ff2920cf967e370da45eaef48815b5b285f6',
'step-unit-context/probe_units.py':'f279f37fdff24b96d4a2d0c91f8e08c9d71607c8',
'step-occurrence-id/probe_occurrence.py':'0642eb2e5ec16cba975e388dccce3253a6bc7c54'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def require(v,s):
    if not v:raise ValueError(s)
def module(n,p):
    spec=importlib.util.spec_from_file_location(n,ROOT/p)
    m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def backend(cap):
    require(platform.python_version()=='3.12.16','unpinned Python')
    for p,b in PINS.items():
        if p.startswith('dxf-')==(cap==DXF):require(blob(ROOT/p)==b,'adapter pin mismatch '+p)
    if cap==DXF:
        import ezdxf
        require(ezdxf.__version__=='1.4.5','unpinned ezdxf')
        return module('pinned_run_pilot','dxf-matched-contract/run_pilot.py'),module('run_extension','dxf-gate-extension/run_extension.py')
    import OCP,cadquery as cq,importlib.metadata as md
    require((cq.__version__,OCP.__version__,md.version('cadquery-ocp'))==('2.7.0','7.8.1.1','7.8.1.1.post1'),'unpinned STEP environment')
    gm=module('step_graph','step-assembly-matched-contract/step_graph.py')
    capm=module('run_capability','capability-route-contract/run_capability.py')
    sep=module('run_separation','step-authorized-separation/run_separation.py')
    pid=module('probe_product_id','leaf-product-identity/probe_product_id.py')
    units=module('probe_units','step-unit-context/probe_units.py')
    occ=module('probe_occurrence','step-occurrence-id/probe_occurrence.py')
    capm.GRAPH_TOOLS=ROOT/'step-assembly-matched-contract';sep.cap=capm;sep.gm=gm
    pid.cap=capm;pid.sep=sep;pid.gm=gm;units.gm=gm;units.sep=sep;units.pid=pid;occ.units=units;occ.pid=pid
    return gm,sep,pid,units,occ
def select(q,source_hash):
    cap=q.get('capability');spec=CAT.get(cap)
    if spec is None:return 'unsupported','UNKNOWN_CAPABILITY',None
    if set(q)-set(spec)-{'capability','usage_permission'}:return 'unsupported','UNKNOWN_CONTRACT_FIELD',None
    if any(q.get(k)!=spec[k] for k in ('schema','operation','target')):return 'unsupported','UNPROVEN_OPERATION_OR_TARGET',None
    required=q.get('required')
    if not isinstance(required,list) or not all(isinstance(v,str) for v in required) or len(set(required))!=len(required):
        return 'incomplete','INVALID_REQUIRED_SEMANTICS',None
    base=set(spec['required']);extra={USAGE} if cap==STEP else set()
    if not set(required)<=base|extra:return 'unsupported','UNPROVEN_REQUIRED_SEMANTICS',None
    if not base<=set(required):return 'incomplete','BASELINE_CONTRACT_REQUIRED',None
    if q.get('scope')!=spec['scope']:return 'unsupported','EXACT_SCOPE_AUTHORIZATION_REQUIRED',None
    if USAGE in required:
        if q.get('usage_permission')!=USAGE_MAP:return 'unsupported','EXACT_USAGE_MAPPING_REQUIRED',None
    elif 'usage_permission' in q:return 'incomplete','USAGE_REQUIREMENT_MISSING',None
    if q.get('route',spec['route'])!=spec['route']:return 'unsupported','NO_VERIFIED_ROUTE',None
    if q.get('source_sha256')!=source_hash:return 'incomplete','STALE_SOURCE',None
    if source_hash!=spec['source_sha256']:return 'unsupported','UNPROVEN_SOURCE_FIXTURE',None
    return 'supported',None,spec['route']
def check(q,source,candidate,mods,mode):
    if q['capability']==DXF:
        old,gate=mods;r=gate.assess(candidate,4)
        status='PASS' if r['combined_pass'] else 'INCOMPLETE' if 'read_or_audit' in r['old_mismatch'] or 'error' in r['extra'] else 'FAIL'
        return status,r
    gm,sep,pid,units,occ=mods
    prev=units.run_case(source,candidate,mode,ROOT/'step-assembly-matched-contract')
    status=prev['new_status'];old=prev['old']['status']
    expected='PASS' if mode=='freecad' else 'PASS_STRUCTURE_ONLY'
    if old!=expected:status='FAIL' if old.startswith('FAIL') else 'INCOMPLETE'
    gate=occ.usage_gate(source,candidate,q.get('usage_permission'))
    return occ.overall(status,gate['status']),{'prior':prev,'usage_gate':gate}
def process(q,source,dest,mode,verify_only=False):
    start=time.perf_counter();cpu=time.process_time();src_hash=None;old_dest=None
    r=dict(contract=q,mode='verify' if verify_only else 'execute',capability_status='incomplete',outcome='INCOMPLETE',
           route=None,reason=None,artifact=None,timings_s={},geometry_backend=mode,paid_api_calls=0,charge_estimate=None)
    def phase(k,t):r['timings_s'][k]=round(time.perf_counter()-t,6)
    try:
        if not source.is_file():r['reason']='SOURCE_UNAVAILABLE';return r
        src_hash=sha(source);r['source_sha256_before']=src_hash
        if dest.exists():old_dest=sha(dest)
        if source.resolve()==dest.resolve() or dest.exists() and os.path.samefile(source,dest):
            r.update(reason='SOURCE_OUTPUT_ALIAS',outcome='REJECTED');return r
        t=time.perf_counter();status,reason,route=select(q,src_hash);phase('selection',t)
        r.update(capability_status=status,reason=reason,route=route)
        if status!='supported':
            if status=='unsupported':r['outcome']='REJECTED'
            return r
        if not verify_only and (dest.exists() or dest.is_symlink()):
            r.update(reason='OUTPUT_EXISTS',outcome='REJECTED');return r
        if verify_only and not dest.is_file():r['reason']='CANDIDATE_UNAVAILABLE';return r
        t=time.perf_counter();mods=backend(q['capability']);phase('backend_load',t)
        with tempfile.TemporaryDirectory(prefix='engine-stage-',dir=dest.parent) as scratch:
            stage=Path(scratch)/dest.name
            if verify_only:stage=dest
            else:
                t=time.perf_counter()
                if q['capability']==DXF:
                    old,gate=mods;require(gate.assess(source,3)['combined_pass'],'source DXF gate unavailable')
                    old.mutate(source,stage,lambda d:old.set_hole(d,4))
                else:
                    gm,sep,*_=mods;text,c=sep.split(gm.Graph(source.read_text()),'ROOT/S1');stage.write_text(text);r['construction']=c
                phase('execution',t)
            t=time.perf_counter();h=sha(stage);verdict,evidence=check(q,source,stage,mods,mode);phase('acceptance',t)
            r['acceptance']={'status':verdict,'evidence':evidence}
            require(sha(stage)==h,'candidate changed during verification');require(sha(source)==src_hash,'source changed during execution')
            if verdict!='PASS':
                r.update(outcome='REJECTED' if verdict=='FAIL' else 'INCOMPLETE',reason='ACCEPTANCE_'+verdict);return r
            # Atomic exclusive creation on this local fixture filesystem only;
            # no overwrite. Not a distributed transaction / source CAS.
            if not verify_only:os.link(stage,dest)
            r.update(outcome='ACCEPTED',reason=None,artifact={'sha256':h,'bytes':dest.stat().st_size,'name':dest.name})
    except Exception as e:r.update(outcome='INCOMPLETE',reason=f'{type(e).__name__}: {e}',artifact=None)
    finally:
        r['source_unchanged']=src_hash is not None and source.is_file() and sha(source)==src_hash
        r['existing_destination_unchanged']=None if old_dest is None else dest.is_file() and sha(dest)==old_dest
        r['timings_s']['total_wall']=round(time.perf_counter()-start,6);r['timings_s']['parent_cpu']=round(time.process_time()-cpu,6)
    return r
def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='command',required=True);sub.add_parser('catalog')
    for n in ('execute','verify'):
        p=sub.add_parser(n);p.add_argument('--request',required=True,type=Path);p.add_argument('--source',required=True,type=Path);p.add_argument('--artifact',required=True,type=Path);p.add_argument('--geometry',choices=('ocp','freecad'),default='ocp')
    a=ap.parse_args()
    if a.command=='catalog':
        print(json.dumps({'scope':'two pinned synthetic research fixtures only','capabilities':CAT,'optional_step_usage_permission':USAGE_MAP},indent=2));return 0
    try:
        q=json.loads(a.request.read_text());require(isinstance(q,dict),'request must be object')
        r=process(q,a.source,a.artifact,a.geometry,a.command=='verify')
    except Exception as e:r={'capability_status':'incomplete','outcome':'INCOMPLETE','reason':f'{type(e).__name__}: {e}'}
    print(json.dumps(r,indent=2));return {'ACCEPTED':0,'REJECTED':2,'INCOMPLETE':3}[r['outcome']]
if __name__=='__main__':sys.exit(main())
