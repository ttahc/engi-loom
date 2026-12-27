"""Read exact licensed source references; do NOT translate or reexport the failed case."""
import argparse,hashlib,importlib.util,json,os,sys,tempfile,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
# Repository layout and isolated local copy both use explicit old-engine path.
CASE_HASH='5efdf8292146aa8eaea10ac5a91289a21d3ba5f1f5cd8ddd4adb2a8e042a534f'
ZIP_HASH='d781062ba513b54a08fff283b924d307d71da723c090a284df586cdf7f0eb2d8'
ENGINE_BLOB='8336606bd622d4bf7d4a6bd525cc8a5f2ed249f4'
REQ=json.loads((ROOT/'contract.json').read_text())
PARTS={'case':'Body001','spacer':'Body','speaker_adapter':'Body002'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def require(x,msg):
    if not x:raise ValueError(msg)
def base(path):
    require(blob(path)==ENGINE_BLOB,'previous verifier pin mismatch')
    s=importlib.util.spec_from_file_location('tanmatsu_base',path);e=importlib.util.module_from_spec(s);s.loader.exec_module(e);return e
def archive_unpack(package,dest):
    require(sha(package)==ZIP_HASH,'previous accepted package revision mismatch')
    names={'speaker_adapter.step','assembly.step','inventory.csv','section.dxf','NOTICE.txt','LICENSE-CERN-OHL-P-2.0'}
    with zipfile.ZipFile(package) as z:
        require({i.filename for i in z.infolist()}==names and len(z.infolist())==len(names),'package file inventory mismatch')
        for i in z.infolist():require(i.file_size<2_000_000,'unexpected package member size');(dest/i.filename).write_bytes(z.read(i))
def official_probe(e,inputs,world,placements):
    p=inputs/'case.step';cached=e.metric(world['case'])
    try:
        d=e.native_diag(p);s=e.cq.importers.importStep(str(p)).solids().vals()
        require(len(s)==1,'official case has unsupported solid count')
        measured=e.metric(s[0].translate(placements['case']))
    except Exception as ex:
        # The independently readable original cached shape is not blocked by a failed exchange probe.
        return {'sha256':sha(p),'from_author_cache':cached,'reference_eligible_in_this_backend':None,
                'official_step_status':'INCOMPLETE','error_type':type(ex).__name__},None
    return {'sha256':sha(p),'load_diagnostics':d,'from_author_cache':cached,'unmodified_official_step_world':measured,
        'reference_eligible_in_this_backend':d['done'] and not d['failures'] and e.same(cached,measured),
        'volume_delta_mm3':measured['volume']-cached['volume'],'product_labels':__import__('re').findall(r"PRODUCT\('([^']*)','[^']*'",p.read_text())},s[0]
def manifest(e,inputs,package,out,props,placements):
    p=props['case']
    names={
      'case':{'source':'author_fcstd_cached_brep','source_url':'https://raw.githubusercontent.com/Nicolai-Electronics/tanmatsu-mechanical/'+e.COMMIT+'/tanmatsu.FCStd','container_sha256':e.PINS['upstream.FCStd'],'member':'Body001.Shape.brp','member_sha256':p['cached_brep_sha256'],'author_body':'Body001','author_origin_mm':list(placements['case']),'frame':'already_author_world','apply_translation_mm':[0.,0.,0.]},
      'spacer':{'source':'official_release_step','source_url':'https://github.com/Nicolai-Electronics/tanmatsu-mechanical/releases/download/release-6/spacer.step','file_sha256':e.PINS['spacer.step'],'author_body':'Body','author_origin_mm':list(placements['spacer']),'frame':'part_local','apply_translation_mm':list(placements['spacer'])},
      'speaker_adapter':{'source':'accepted_research_package_member','package_sha256':ZIP_HASH,'package_url':'https://raw.githubusercontent.com/ttahc/engi-loom/ffbbe76ffd9c7d4549617f00d8de29bc906af020/experiments/public-tanmatsu-subset/evidence/package.zip','member':'speaker_adapter.step','member_sha256':sha(out/'speaker_adapter.step'),'author_body':'Body002','author_origin_mm':list(placements['speaker_adapter']),'frame':'part_local','apply_translation_mm':list(placements['speaker_adapter']),'revision':'research-floor-0.8'}}
    return {'contract':REQ,'author_commit':e.COMMIT,'author_release':'release-6','selected_reference_count':3,
      'parts':names,'derived_inventory':{'case':1,'spacer':1,'speaker_adapter':1},
      'unmodified_case_step_not_used':{'sha256':CASE_HASH,'reason':'source STEP not established as equivalent in tested reader; use original cached BRep reference'},
      'complete_single_step_exchange':'INCOMPLETE',
      'license':'CERN-OHL-P-2.0','notice':'Copyright 2024-2025 Nicolai Electronics; Copyright 2024-2025 Ytec Engineering; Copyright 2025 Jelle Haandrikman. Source release-6 and pinned commit. Modified 2026-12-27 by EngiLoom research: reference-only selected three-body manifest; speaker adapter research change from prior package. No original case data re-exported. No manufacturing approval.'}
def verify(e,inputs,package,unpacked,src,candidate,official,official_local):
    world,local,placements,props,diag=src;expected=manifest(e,inputs,package,unpacked,props,placements)
    part,_=e.load_part(unpacked/'speaker_adapter.step')
    source_accept=e.verify(inputs,unpacked,src)
    expected_world={'case':world['case'],'spacer':world['spacer'],'speaker_adapter':part.translate(placements['speaker_adapter'])}
    checks={'previous_two_body_package_verified':source_accept['status']=='PASS','manifest_contract_exact':candidate.get('contract')==REQ,
      'no_single_step_claim':candidate.get('complete_single_step_exchange')=='INCOMPLETE',
      'only_selected_three':set(candidate.get('parts',{}))==set(expected['parts']),'inventory_three_selected_references':candidate.get('derived_inventory')==expected['derived_inventory'],
      'reference_metadata_exact':candidate==expected}
    actual={};shapes=[]
    for name,ref in candidate.get('parts',{}).items():
        if name not in expected_world:continue
        kind=ref.get('source')
        # Resolve only three known licensed pinned references, never arbitrary user URL.
        if name=='case' and kind=='author_fcstd_cached_brep':s=world[name]
        elif name=='case' and kind=='official_release_step':s=official_local # intentional diagnostic control, never promoted
        elif name=='spacer' and kind=='official_release_step':s=local[name]
        elif name=='speaker_adapter' and kind=='accepted_research_package_member':s=part
        else:checks[name+'_known_source']=False;continue
        if s is None:checks[name+'_known_source']=False;continue
        t=ref.get('apply_translation_mm')
        if not isinstance(t,list) or len(t)!=3 or not all(isinstance(x,(int,float)) and __import__('math').isfinite(x) for x in t):checks[name+'_transform']=False;continue
        shape=s.translate(tuple(t));measurement=e.metric(shape);reference=e.metric(expected_world[name])
        checks[name+'_actual_world_geometry']=e.same(reference,measurement)
        checks[name+'_author_frame']=ref==expected['parts'][name]
        actual[name]={'actual':measurement,'expected':reference};shapes.append(shape)
    # A compound is only an in-memory readback for inventory/position, not
    # a new serialized assembly or a collision/mating certification.
    if len(shapes)==3:
        compound=e.cq.Compound.makeCompound(shapes);checks['actual_three_readable_solids']=len(compound.Solids())==3 and all(x.isValid() for x in compound.Solids())
        combined={'solids':len(compound.Solids()),'bbox':e.bbox(compound),'valid':compound.isValid()}
    else:checks['actual_three_readable_solids']=False;combined=None
    status='PASS' if all(checks.values()) else 'FAIL'
    return {'reference_status':status,'complete_three_single_step':'INCOMPLETE','checks':checks,'official_step_probe':official,
            'source_body_properties':props,'actual_world':actual,'in_memory_reference_compound':combined,
            'previous_two_body_checks':source_accept['checks'],'previous_package_sha256':ZIP_HASH}
def main():
    a=argparse.ArgumentParser();a.add_argument('verb',choices=['execute','verify']);a.add_argument('--inputs',type=Path,required=True);a.add_argument('--package',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True)
    a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');n=a.parse_args()
    start=time.perf_counter();cpu=time.process_time();r={'reference_status':'INCOMPLETE','complete_three_single_step':'INCOMPLETE','accepted_reference_manifest':False,'paid_api_calls':0,'charge_estimate':None};before=None
    try:
        e=base(n.base_engine);r['environment']=e.mounts()
        pins={**e.PINS,'case.step':CASE_HASH};before={k:sha(n.inputs/k) for k in pins}
        require(before==pins,'source revision mismatch')
        require(not (n.verb=='execute' and n.manifest.exists()),'output exists')
        src=e.sources(n.inputs);world,local,placements,props,diag=src
        official,official_local=official_probe(e,n.inputs,world,placements)
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);archive_unpack(n.package,p)
            candidate=manifest(e,n.inputs,n.package,p,props,placements) if n.verb=='execute' else json.loads(n.manifest.read_text())
            r.update(verify(e,n.inputs,n.package,p,src,candidate,official,official_local))
            require({k:sha(n.inputs/k) for k in pins}==before and sha(n.package)==ZIP_HASH,'source changed')
            if r['reference_status']=='PASS':
                if n.verb=='execute':
                    with n.manifest.open('x') as f:json.dump(candidate,f,indent=2);f.write('\n')
                r['accepted_reference_manifest']=True;r['manifest_sha256']=sha(n.manifest)
    except Exception as ex:r.update(reference_status='INCOMPLETE',reason=type(ex).__name__+': '+str(ex),accepted_reference_manifest=False)
    finally:
        r['source_sha256']=before;r['source_unchanged']=before is not None and all(sha(n.inputs/k)==h for k,h in before.items())
        r['wall_s']=round(time.perf_counter()-start,6);r['cpu_s']=round(time.process_time()-cpu,6)
    print(json.dumps(r,indent=2));return {'PASS':0,'FAIL':2,'INCOMPLETE':3}[r['reference_status']]
if __name__=='__main__':sys.exit(main())
