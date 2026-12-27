"""Sequential alternating-order actual CLI comparison, with independent CI evidence replay."""
import argparse,copy,json,subprocess,sys,time,hashlib,statistics
from pathlib import Path
from engine import v,DIRECT,HYBRID,NATIVE
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT.parent/'engine-v01/evidence/base.dxf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);a.add_argument('--expect-native',choices=['available','unavailable'],required=True);a.add_argument('--runs',type=int,default=3)
    ns=a.parse_args();out=ns.out.resolve();out.mkdir();before=sha(SOURCE)
    native=json.loads(subprocess.check_output([sys.executable,'-B',str(ROOT/'engine.py'),'native-preflight'],text=True))
    supported=native['status']=='available';assert supported==(ns.expect_native=='available'),native
    q={'capability':v.DXF,**copy.deepcopy(v.CAT[v.DXF])}
    qd={**q,'route':DIRECT};qh={**q,'route':HYBRID};qa={**q,'route':'auto'};qn={**qa,'required':q['required']+[NATIVE]}
    cases={}
    def run(name,req,artifact,verb='execute',evidence=None):
        rp=out/(name+'-request.json');rp.write_text(json.dumps(req,indent=2)+'\n')
        cmd=[sys.executable,'-B',str(ROOT/'engine.py'),verb,'--source',str(SOURCE),'--request',str(rp),'--artifact',str(artifact)]
        if evidence:cmd+=['--evidence',str(evidence)]
        t=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
        r=json.loads(p.stdout);wall=time.perf_counter()-t
        path=out/(name+'-receipt.json');path.write_text(json.dumps(r,indent=2)+'\n')
        cases[name]={'returncode':p.returncode,'outcome':r['outcome'],'route':r['route'],'reason':r['reason'],'source_unchanged':r['source_unchanged'],
          'artifact_sha256':sha(artifact) if artifact.is_file() else None,'receipt_sha256':sha(path),
          'acceptance':(r.get('acceptance') or {}).get('status'),'timings_s':r['timings_s'],'cli_wall_s':round(wall,6),
          'paid_api_calls':r['paid_api_calls'],'charge_estimate':r['charge_estimate']}
        return r,path
    order=[]
    for i in range(1,ns.runs+1):
        for route in ['direct','hybrid'] if i%2 else ['hybrid','direct']:
            if route=='hybrid' and not supported:continue
            order.append(f'{i}-{route}');run(f'{i}-{route}',qd if route=='direct' else qh,out/f'{i}-{route}.dxf')
    first=out/'1-direct.dxf';run('verify-direct',qd,first,'verify')
    run('auto-baseline',qa,out/'auto.dxf')
    _,an=run('auto-native-required',qn,out/'auto-native.dxf')
    if supported:
        hfile=out/'1-hybrid.dxf';href=out/'1-hybrid-receipt.json'
        run('verify-hybrid',qh,hfile,'verify',href)
        run('verify-required-native',qn,out/'auto-native.dxf','verify',an)
        _,nr=run('native-filename-collision-control',qh,out/'circle-native.dxf')
        run('verify-native-filename-control',qh,out/'circle-native.dxf','verify',nr)
    else:
        run('explicit-native-unavailable',qh,out/'unavailable.dxf')
        hfile=ROOT/'evidence/hybrid.dxf';href=ROOT/'evidence/hybrid-receipt.json'
        run('verify-hybrid',qh,hfile,'verify',href)
    run('verify-missing-evidence',qh,hfile,'verify')
    bad=json.loads(href.read_text());bad['native_evidence']['payload_sha256']='0'*64
    wrong=out/'wrong-evidence.json';wrong.write_text(json.dumps(bad)+'\n')
    run('verify-tampered-evidence',qh,hfile,'verify',wrong)
    # Guaranteed differing bytes, not reliant on volatile DXF timestamps.
    wrong_art=out/'wrong-artifact.dxf';wrong_art.write_bytes(SOURCE.read_bytes())
    run('verify-wrong-artifact',qh,wrong_art,'verify',href)
    # Fair identical geometry-semantic negative on both real route outputs.
    # Rebind the unsigned hybrid test receipt to its negative file only to
    # isolate the same baseline acceptance gate from provenance mismatch.
    old,gate=v.backend(v.DXF)
    direct_tilt=out/'direct-tilted.dxf';hybrid_tilt=out/'hybrid-tilted.dxf'
    def tilt(doc):old.target(doc).dxf.extrusion=(0,1,0)
    old.mutate(first,direct_tilt,tilt);old.mutate(hfile,hybrid_tilt,tilt)
    run('verify-direct-tilted',qd,direct_tilt,'verify')
    tilt_receipt=json.loads(href.read_text());tilt_receipt['native_evidence']['artifact_sha256']=sha(hybrid_tilt)
    tr=out/'synthetic-rebound-negative.json';tr.write_text(json.dumps(tilt_receipt)+'\n')
    run('verify-hybrid-tilted',qh,hybrid_tilt,'verify',tr)

    run('explicit-direct-native-required',{**qn,'route':DIRECT},out/'wrong-direct.dxf')
    run('whole-unsupported',{**q,'route':'freecad-whole'},out/'whole.dxf')
    run('unproven-semantic',{**qh,'required':q['required']+['parametric_history']},out/'unknown.dxf')
    run('no-auth',{**qh,'scope':{'geometry_paths':[],'definition_change':'none'}},out/'no-auth.dxf')
    run('stale',{**qh,'source_sha256':'0'*64},out/'stale.dxf')
    before_existing=sha(first);run('no-overwrite',qh,first)
    def is_(k,code,outcome,reason=None):
        c=cases[k];return c['returncode']==code and c['outcome']==outcome and (not reason or c['reason']==reason)
    def rej(k,reason):return is_(k,2,'REJECTED',reason)
    def inc(k,reason):return is_(k,3,'INCOMPLETE',reason)
    def ac(k):return is_(k,0,'ACCEPTED') and cases[k]['acceptance']=='PASS'
    assertions={
      'actual_native_preflight_classified':supported==(ns.expect_native=='available'),
      'all_direct_executions_pass':all(ac(f'{i}-direct') for i in range(1,ns.runs+1)),
      'all_available_hybrid_executions_pass_or_not_run':all(ac(f'{i}-hybrid') for i in range(1,ns.runs+1)) if supported else all(f'{i}-hybrid' not in cases for i in range(1,ns.runs+1)),
      'auto_prefers_direct_for_baseline':ac('auto-baseline') and cases['auto-baseline']['route']==DIRECT,
      'auto_native_no_fallback':ac('auto-native-required') and cases['auto-native-required']['route']==HYBRID if supported else inc('auto-native-required','NO_AVAILABLE_NATIVE_ROUTE') and cases['auto-native-required']['artifact_sha256'] is None,
      'explicit_unavailable_no_artifact':True if supported else inc('explicit-native-unavailable','NO_AVAILABLE_NATIVE_ROUTE') and cases['explicit-native-unavailable']['artifact_sha256'] is None,
      'separate_direct_and_hybrid_readback':ac('verify-direct') and ac('verify-hybrid'),
      'required_native_recorded_readback':ac('verify-required-native') if supported else True,
      'native_filename_collision_control':ac('native-filename-collision-control') and ac('verify-native-filename-control') if supported else True,
      'missing_and_tampered_receipt_rejected_or_incomplete':inc('verify-missing-evidence','NATIVE_EVIDENCE_REQUIRED') and rej('verify-tampered-evidence','NATIVE_EVIDENCE_MISMATCH'),
      'native_receipt_bound_to_actual_candidate':rej('verify-wrong-artifact','NATIVE_EVIDENCE_MISMATCH'),
      'same_physical_semantic_negative_rejected_both_routes':rej('verify-direct-tilted','ACCEPTANCE_FAIL') and rej('verify-hybrid-tilted','ACCEPTANCE_FAIL'),
      'direct_cannot_satisfy_native_requirement':rej('explicit-direct-native-required','NATIVE_REQUIREMENT_NOT_MET_BY_DIRECT'),
      'unsupported_whole_not_attempted':rej('whole-unsupported','NO_VERIFIED_ROUTE'),
      'unknown_semantics_no_outputs':rej('unproven-semantic','UNPROVEN_REQUIRED_SEMANTICS'),
      'scope_and_stale_refused':rej('no-auth','EXACT_SCOPE_AUTHORIZATION_REQUIRED') and inc('stale','STALE_SOURCE'),
      'existing_output_not_overwritten':rej('no-overwrite','OUTPUT_EXISTS') and sha(first)==before_existing,
      'source_and_rejected_artifacts_unchanged':sha(SOURCE)==before and all(c['source_unchanged'] for c in cases.values()) and all(cases[k]['artifact_sha256'] is None for k in ('explicit-direct-native-required','whole-unsupported','unproven-semantic','no-auth','stale')),
      'cost_not_invented':all(c['paid_api_calls']==0 and c['charge_estimate'] is None for c in cases.values())}
    not_applicable=['explicit_unavailable_no_artifact'] if supported else ['required_native_recorded_readback','native_filename_collision_control']
    for k in not_applicable:assertions.pop(k)
    measured={}
    for route in ('direct','hybrid'):
        rows=[cases[f'{i}-{route}'] for i in range(1,ns.runs+1) if f'{i}-{route}' in cases]
        if rows:
            vals=[c['cli_wall_s'] for c in rows];cpu=[c['timings_s']['v02_parent_cpu']+c['timings_s']['v02_child_cpu'] for c in rows]
            measured[route]={'cli_wall_s':vals,'median_wall_s':statistics.median(vals),'parent_plus_child_cpu_s':cpu,'median_cpu_s':statistics.median(cpu)}
    result={'native_preflight':native,'ordered_execution':order,'measured':measured,'cases':cases,'assertions':assertions,'not_applicable':not_applicable,'passed':sum(assertions.values()),'total':len(assertions)}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));print('DUAL ROUTE checks',sum(assertions.values()),'/',len(assertions))
    assert all(assertions.values()),[k for k,v in assertions.items() if not v]
if __name__=='__main__':main()
