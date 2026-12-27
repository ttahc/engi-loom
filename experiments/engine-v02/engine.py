"""v0.2: same bounded DXF contract, two real routes. Other v0.1 capabilities unchanged."""
import argparse,base64,hashlib,importlib.util,json,math,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
V01=Path(__file__).resolve().parent.parent/'engine-v01'
def load():
    s=importlib.util.spec_from_file_location('engine_v01',V01/'engine.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v=load()
DIRECT='ezdxf-direct';HYBRID='freecad-circle-backfill';NATIVE='native_circle_computation'
NATIVE_PIN='4612f4bdcbddcc81006f058e0a698cedea579ae8'
V01_PIN='ae993390c737a796a355bb8f748809b1fafea35f'
NATIVE_VERSION=['1','0','0','','https://code.launchpad.net/~vcs-imports/freecad/trunk','2026/08/25 11:49:11']
def normalize(q):
    """Reuse exact v0.1 baseline author/scope/fixture semantic gate."""
    return {**q,'route':DIRECT,'required':[x for x in q.get('required',[]) if x!=NATIVE]}
def validate_request(q,h):
    if q.get('capability')!=v.DXF:return v.select(q,h)
    # Validate types before stripping optional capability.
    required=q.get('required')
    if not isinstance(required,list) or not all(isinstance(x,str) for x in required) or len(required)!=len(set(required)):
        return 'incomplete','INVALID_REQUIRED_SEMANTICS',None
    status,reason,_=v.select(normalize(q),h)
    if status!='supported':return status,reason,None
    route=q.get('route','auto')
    if route not in ('auto',DIRECT,HYBRID):return 'unsupported','NO_VERIFIED_ROUTE',None
    native=NATIVE in required
    if route==DIRECT and native:return 'unsupported','NATIVE_REQUIREMENT_NOT_MET_BY_DIRECT',None
    return 'supported',None,HYBRID if native or route==HYBRID else DIRECT
def pinned():
    v.require(v.blob(V01/'engine.py')==V01_PIN,'v0.1 engine digest mismatch')
def preflight_native():
    """Check actual exact native backend, not presence of a package name."""
    path=v.ROOT/'dxf-matched-contract/native_backend.py'
    if not path.is_file() or v.blob(path)!=NATIVE_PIN:return {'status':'incomplete','reason':'NATIVE_ADAPTER_PIN_UNAVAILABLE'}
    try:
        cmd=['/usr/bin/python3','-I','-c',"""import sys,json
sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A,Part,Import
print(json.dumps({'version':list(A.Version()),'gui_up':bool(A.GuiUp),'occ':Part.OCC_VERSION}))
"""]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
        if p.returncode:return {'status':'unavailable','reason':'NATIVE_IMPORT_UNAVAILABLE','returncode':p.returncode}
        got=json.loads(p.stdout.strip().splitlines()[-1])
        return {**got,'status':'available' if got['version']==NATIVE_VERSION and not got['gui_up'] and got['occ']=='7.8.1' else 'incomplete',
                'reason':None if got['version']==NATIVE_VERSION and not got['gui_up'] and got['occ']=='7.8.1' else 'NATIVE_BUILD_NOT_VERIFIED'}
    except (OSError,ValueError,subprocess.SubprocessError,IndexError) as e:
        return {'status':'unavailable','reason':'NATIVE_PREFLIGHT_FAILED','error_type':type(e).__name__}
def native_receipt_valid(r):
    try:
        c=r['native_curve']
        return r['status']=='ok' and r['mode']=='circle' and r['version']==NATIVE_VERSION and not r['gui_up'] and r['returncode']==0 and abs(c['radius']-4)<1e-8 and c['center']==[10.,10.,0.] and abs(c['length']-8*math.pi)<1e-7
    except (ValueError,TypeError,KeyError):return False
def native_run(old,work):
    # Pinned deployment paths; no external native override.
    env={k:os.environ.get(k) for k in ('FREECAD_PYTHON','FREECAD_LIB','FREECAD_RESOURCES')}
    try:
        os.environ.update(FREECAD_PYTHON='/usr/bin/python3',FREECAD_LIB='/usr/lib/freecad-python3/lib',FREECAD_RESOURCES='/usr/share/freecad')
        return old.native('circle',work)
    finally:
        for k,val in env.items():
            if val is None:os.environ.pop(k,None)
            else:os.environ[k]=val
def explain(route,q,ready):
    if route==DIRECT:return {'selected':route,'why':'baseline contract satisfied; no native dependency required','native_preflight':'not needed'}
    return {'selected':route,'why':'native geometry explicitly required or route explicitly requested','native_preflight':ready,'fallback':'none'}
def run(q,source,dest,mode,verb,evidence=None):
    t0=time.perf_counter();cpu=time.process_time();child0=resource.getrusage(resource.RUSAGE_CHILDREN)
    r={'contract':q,'mode':verb,'capability_status':'incomplete','outcome':'INCOMPLETE','route':None,'reason':None,
       'artifact':None,'timings_s':{},'paid_api_calls':0,'charge_estimate':None}
    src=None;existing=None
    def mark(k,t):r['timings_s'][k]=round(time.perf_counter()-t,6)
    try:
        pinned()
        if not source.is_file():r['reason']='SOURCE_UNAVAILABLE';return r
        src=v.sha(source);r['source_sha256_before']=src
        if dest.exists():existing=v.sha(dest)
        if source.resolve()==dest.resolve() or dest.exists() and os.path.samefile(source,dest):
            r.update(reason='SOURCE_OUTPUT_ALIAS',outcome='REJECTED');return r
        t=time.perf_counter();status,reason,route=validate_request(q,src);mark('selection',t)
        r.update(capability_status=status,reason=reason,route=route)
        if status!='supported':
            if status=='unsupported':r['outcome']='REJECTED'
            return r
        if verb=='execute' and (dest.exists() or dest.is_symlink()):
            r.update(reason='OUTPUT_EXISTS',outcome='REJECTED');return r
        if verb=='verify' and not dest.is_file():r['reason']='CANDIDATE_UNAVAILABLE';return r
        if q.get('capability')!=v.DXF or route==DIRECT:
            req=normalize(q) if q.get('capability')==v.DXF else q
            rr=v.process(req,source,dest,mode,verb=='verify')
            r.update(rr,contract=q,selection=explain(route,q,None) if q.get('capability')==v.DXF else {'selected':route,'why':'unchanged v0.1 route'})
            return r
        # For independent verify, evidence readback uses bound producer bytes.
        # It does not need FreeCAD installed nor claim to rerun the producer.
        if verb=='execute':
            t=time.perf_counter();ready=preflight_native();mark('native_preflight',t)
            r['selection']=explain(route,q,ready)
            if ready['status']!='available':
                r.update(capability_status='incomplete',reason='NO_AVAILABLE_NATIVE_ROUTE');return r
        else:r['selection']=explain(route,q,'recorded evidence; no native re-execution')
        t=time.perf_counter();old,gate=v.backend(v.DXF);mark('backend_load',t)
        with tempfile.TemporaryDirectory(prefix='engine-v02-',dir=dest.parent) as tmp:
            root=Path(tmp);stage=root/dest.name
            if verb=='execute':
                v.require(gate.assess(source,3)['combined_pass'],'source gate unavailable')
                # Do not let the user-selected artifact name collide with native evidence.
                native_dir=root/'native';native_dir.mkdir()
                t=time.perf_counter();payload,receipt=native_run(old,native_dir);mark('native_generation',t)
                r['native_receipt']=receipt
                if not native_receipt_valid(receipt) or not payload.is_file():
                    r.update(reason='NATIVE_EXECUTION_INCOMPLETE');return r
                payload_bytes=payload.read_bytes()
                t=time.perf_counter();old.mutate(source,stage,lambda d:old.apply_native(d,payload));mark('backfill',t)
                v.require(payload.read_bytes()==payload_bytes,'native payload changed during backfill');candidate=v.sha(stage)
                bound={'source_sha256':src,'artifact_sha256':candidate,'payload_sha256':hashlib.sha256(payload_bytes).hexdigest(),
                       'payload_base64':base64.b64encode(payload_bytes).decode(),'receipt':receipt}
            else:
                stage=dest;candidate=v.sha(stage)
                if evidence is None:r.update(reason='NATIVE_EVIDENCE_REQUIRED');return r
                try:
                    bound=evidence['native_evidence'];payload_bytes=base64.b64decode(bound['payload_base64'],validate=True)
                    v.require(bound['source_sha256']==src and bound['artifact_sha256']==candidate,'native evidence artifact/source mismatch')
                    v.require(bound['payload_sha256']==hashlib.sha256(payload_bytes).hexdigest() and native_receipt_valid(bound['receipt']),'native evidence content mismatch')
                    payload=root/'native.dxf';payload.write_bytes(payload_bytes)
                    old.apply_native(old.ezdxf.readfile(source),payload)
                except (KeyError,ValueError,TypeError) as e:
                    r.update(outcome='REJECTED',reason='NATIVE_EVIDENCE_MISMATCH');return r
            # SAME baseline acceptance function as direct. No weakened quality.
            t=time.perf_counter();status,acceptance=v.check(normalize(q),source,stage,(old,gate),mode);mark('acceptance',t)
            r['acceptance']={'status':status,'evidence':acceptance}
            v.require(v.sha(stage)==candidate and v.sha(source)==src,'source or candidate changed')
            if status!='PASS':
                r.update(outcome='REJECTED' if status=='FAIL' else 'INCOMPLETE',reason='ACCEPTANCE_'+status);return r
            if verb=='execute':os.link(stage,dest)
            r.update(outcome='ACCEPTED',reason=None,artifact={'sha256':candidate,'bytes':dest.stat().st_size,'name':dest.name},
                     native_evidence=bound,native_evidence_scope='unsigned recorded producer evidence and payload readback, not cryptographic attestation')
    except Exception as e:r.update(outcome='INCOMPLETE',reason=f'{type(e).__name__}: {e}',artifact=None)
    finally:
        r['source_unchanged']=src is not None and source.is_file() and v.sha(source)==src
        r['existing_destination_unchanged']=None if existing is None else dest.is_file() and v.sha(dest)==existing
        r['timings_s']['v02_total_wall']=round(time.perf_counter()-t0,6)
        r['timings_s']['v02_parent_cpu']=round(time.process_time()-cpu,6)
        child=resource.getrusage(resource.RUSAGE_CHILDREN)
        r['timings_s']['v02_child_cpu']=round(child.ru_utime+child.ru_stime-child0.ru_utime-child0.ru_stime,6)
    return r
def main():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='verb',required=True)
    sub.add_parser('catalog');sub.add_parser('native-preflight')
    for n in ('execute','verify'):
        p=sub.add_parser(n);p.add_argument('--request',type=Path,required=True);p.add_argument('--source',type=Path,required=True)
        p.add_argument('--artifact',type=Path,required=True);p.add_argument('--evidence',type=Path);p.add_argument('--geometry',choices=['freecad','ocp'],default='ocp')
    ns=a.parse_args();pinned()
    if ns.verb=='catalog':
        print(json.dumps({'base':v.CAT,'DXF_additional_routes':[HYBRID],'optional_required':NATIVE,'auto':'direct unless native required; never fallback from failed native'},indent=2));return 0
    if ns.verb=='native-preflight':print(json.dumps(preflight_native(),indent=2));return 0
    try:
        q=json.loads(ns.request.read_text());e=json.loads(ns.evidence.read_text()) if ns.evidence else None
        r=run(q,ns.source,ns.artifact,ns.geometry,ns.verb,e)
    except Exception as e:r={'capability_status':'incomplete','outcome':'INCOMPLETE','reason':f'{type(e).__name__}: {e}'}
    print(json.dumps(r,indent=2));return {'ACCEPTED':0,'REJECTED':2,'INCOMPLETE':3}[r['outcome']]
if __name__=='__main__':sys.exit(main())
