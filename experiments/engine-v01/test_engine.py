"""Invoke the actual CLI in fresh processes. Record real timing and receipts."""
import argparse,copy,hashlib,json,subprocess,sys,time
from pathlib import Path
from engine import DXF,STEP,USAGE,USAGE_MAP,CAT
ROOT=Path(__file__).resolve().parent;P=ROOT.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',required=True,type=Path);a.add_argument('--geometry',choices=['ocp','freecad'],default='ocp')
    n=a.parse_args();out=n.out.resolve();out.mkdir()
    d=ROOT/'evidence/base.dxf';s=P/'capability-route-contract/evidence/shared.step'
    badstep=P/'step-authorized-separation/evidence/leaf-copy.step';srcs={str(x):sha(x) for x in (d,s,badstep)}
    dreq={'capability':DXF,**copy.deepcopy(CAT[DXF])}
    sreq={'capability':STEP,**copy.deepcopy(CAT[STEP])}
    sreq['required'].append(USAGE);sreq['usage_permission']=USAGE_MAP
    cases={}
    def run(name,q,source,dest,verb='execute'):
        rp=out/(name+'-request.json');rp.write_text(json.dumps(q,indent=2)+'\n')
        pre=sha(dest) if dest.is_file() else None;t=time.perf_counter()
        p=subprocess.run([sys.executable,'-B',str(ROOT/'engine.py'),verb,'--request',str(rp),'--source',str(source),'--artifact',str(dest),'--geometry',n.geometry],capture_output=True,text=True,timeout=60)
        r=json.loads(p.stdout);cases[name]={'returncode':p.returncode,'cli_wall':round(time.perf_counter()-t,6),'receipt':r,
           'before_artifact_sha':pre,'after_artifact_sha':sha(dest) if dest.is_file() else None,'stderr':p.stderr}
        (out/(name+'-receipt.json')).write_text(json.dumps(r,indent=2)+'\n')
        return r
    cat=subprocess.check_output([sys.executable,'-B',str(ROOT/'engine.py'),'catalog'],text=True)
    assert set(json.loads(cat)['capabilities'])=={DXF,STEP}
    dp=out/'plate.dxf';sp=out/'assembly.step'
    run('dxf-execute',dreq,d,dp);run('step-execute',sreq,s,sp)
    run('dxf-verify',dreq,d,dp,'verify');run('step-verify',sreq,s,sp,'verify')
    run('dxf-unproven',{**dreq,'required':dreq['required']+['parametric_history']},d,out/'no-dxf.dxf')
    run('step-no-split-auth',{**sreq,'scope':{'geometry_paths':['ROOT/S1/B'],'definition_change':'none'}},s,out/'no-split.step')
    run('dxf-stale',{**dreq,'source_sha256':'0'*64},d,out/'stale.dxf')
    run('no-native-route',{**dreq,'route':'freecad-whole'},d,out/'unknown-route.dxf')
    run('missing-baseline',{**dreq,'required':['geometry']},d,out/'weakened.dxf')
    run('no-usage-permission',{**sreq,'usage_permission':{}},s,out/'no-usage.step')
    run('dxf-existing',dreq,d,dp);run('dxf-source-alias',dreq,d,d)
    run('dxf-verify-unchanged-source',dreq,d,ROOT/'evidence/base.dxf','verify') # source alias specifically rejected
    # Separate copy of unchanged DXF must fail radius contract without alias.
    untranslated=out/'unchanged-copy.dxf';untranslated.write_bytes(d.read_bytes())
    run('dxf-verify-wrong-radius',dreq,d,untranslated,'verify')
    run('step-verify-leaf-copy',sreq,s,badstep,'verify')
    run('step-verify-missing-file',sreq,s,out/'missing.step','verify')
    run('unproven-source',{**dreq,'source_sha256':sha(dp)},dp,out/'reedit.dxf')
    def ok(k,code,outcome,reason=None):
        c=cases[k];r=c['receipt'];return c['returncode']==code and r['outcome']==outcome and (reason is None or r['reason']==reason)
    accepts=('dxf-execute','step-execute','dxf-verify','step-verify')
    rejects={'dxf-unproven':'UNPROVEN_REQUIRED_SEMANTICS','step-no-split-auth':'EXACT_SCOPE_AUTHORIZATION_REQUIRED',
        'no-native-route':'NO_VERIFIED_ROUTE','no-usage-permission':'EXACT_USAGE_MAPPING_REQUIRED','unproven-source':'UNPROVEN_SOURCE_FIXTURE'}
    incomplete={'dxf-stale':'STALE_SOURCE','missing-baseline':'BASELINE_CONTRACT_REQUIRED'}
    assertions={
      'actual_cli_catalog_two':True,
      'two_execute_and_separate_verify':all(ok(k,0,'ACCEPTED') and cases[k]['receipt']['acceptance']['status']=='PASS' for k in accepts),
      'explicit_no_verified_route_early':all(ok(k,2,'REJECTED',v) and cases[k]['after_artifact_sha'] is None and cases[k]['receipt']['route'] is None for k,v in rejects.items()),
      'stale_and_baseline_incomplete':all(ok(k,3,'INCOMPLETE',v) and cases[k]['after_artifact_sha'] is None for k,v in incomplete.items()),
      'no_artifact_overwrite':ok('dxf-existing',2,'REJECTED','OUTPUT_EXISTS') and cases['dxf-existing']['before_artifact_sha']==cases['dxf-existing']['after_artifact_sha'],
      'alias_refused':ok('dxf-source-alias',2,'REJECTED','SOURCE_OUTPUT_ALIAS') and ok('dxf-verify-unchanged-source',2,'REJECTED','SOURCE_OUTPUT_ALIAS'),
      'actual_wrong_radius_rejected':ok('dxf-verify-wrong-radius',2,'REJECTED','ACCEPTANCE_FAIL') and cases['dxf-verify-wrong-radius']['receipt']['existing_destination_unchanged'],
      'actual_leaf_copy_rejected':ok('step-verify-leaf-copy',2,'REJECTED','ACCEPTANCE_FAIL') and cases['step-verify-leaf-copy']['receipt']['existing_destination_unchanged'],
      'missing_candidate_incomplete':ok('step-verify-missing-file',3,'INCOMPLETE','CANDIDATE_UNAVAILABLE') and 'backend_load' not in cases['step-verify-missing-file']['receipt']['timings_s'],
      'source_bytes_unchanged':all(sha(Path(p))==h for p,h in srcs.items()) and all(v['receipt']['source_unchanged'] for v in cases.values()),
      'accepted_receipts_bind_artifacts':all(cases[k]['receipt']['artifact']['sha256']==cases[k]['after_artifact_sha'] for k in accepts),
      'only_accepted_execute_outputs':all(v['after_artifact_sha'] is None for k,v in cases.items() if v['receipt']['mode']=='execute' and v['receipt']['outcome']!='ACCEPTED' and k not in ('dxf-existing','dxf-source-alias')),
      'zero_paid_api_calls_cost_not_invented':all(v['receipt']['paid_api_calls']==0 and v['receipt']['charge_estimate'] is None for v in cases.values()),
      'step_actual_expected_exact_bytes':sha(sp)=='c834f32a96efd1ee445eebe0fa2e7a0ffa67347d8337359dd0b82d7a02015c24',
      'step_usage_contract_verified':cases['step-execute']['receipt']['acceptance']['evidence']['usage_gate']['status']=='PASS',
      'source_and_output_timings_measured':all(cases[k]['receipt']['timings_s']['execution']>=0 and cases[k]['receipt']['timings_s']['acceptance']>0 for k in ('dxf-execute','step-execute'))}
    summary={k:{'outcome':v['receipt']['outcome'],'reason':v['receipt']['reason'],'route':v['receipt']['route'],
        'wall_s':v['receipt']['timings_s']['total_wall'],'cli_wall_s':v['cli_wall'],'timings_s':v['receipt']['timings_s'],
        'sha256':(v['receipt']['artifact'] or {}).get('sha256'),'artifact_bytes':(v['receipt']['artifact'] or {}).get('bytes'),
        'acceptance':(v['receipt'].get('acceptance') or {}).get('status'),'source_unchanged':v['receipt']['source_unchanged']}
        for k,v in cases.items()}
    report={'geometry_backend':n.geometry,'cases':summary,'assertions':assertions,'passed':sum(assertions.values()),'total':len(assertions)}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));print('ENGINE CLI checks',sum(assertions.values()),'/',len(assertions))
    assert all(assertions.values()),[k for k,v in assertions.items() if not v]
if __name__=='__main__':main()
