"""Test actual public-case CLI, including stale derived drawing/BOM/placement."""
import argparse,csv,json,shutil,subprocess,sys,time
from pathlib import Path
import engine as e
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--archive',type=Path);ap.add_argument('--diagnose-three',action='store_true');n=ap.parse_args()
    src=n.inputs.resolve();out=n.out.resolve();out.mkdir();pre={k:e.sha(src/k) for k in e.PINS}
    results={}
    def run(name,verb,dest,request=None):
        cmd=[sys.executable,'-B',str(e.ROOT/'engine.py'),verb,'--inputs',str(src),'--out',str(dest)]
        if request:cmd+=['--request',str(request)]
        t=time.perf_counter();p=subprocess.run(cmd,capture_output=True,text=True,timeout=240)
        r=json.loads(p.stdout);results[name]={'returncode':p.returncode,'cli_wall_s':time.perf_counter()-t,'receipt':r}
        (out/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n');return r
    p=out/'positive';pos=run('execute','execute',p);assert pos['status']=='PASS',pos
    run('verify','verify',p)
    e.mounts();_,local,positions,_,_=e.sources(src)
    stale=out/'stale-drawing';shutil.copytree(p,stale);e.write_dxf(local['speaker_adapter'],stale/'section.dxf',.6)
    run('stale-drawing','verify',stale)
    wrong=out/'wrong-bom';shutil.copytree(p,wrong)
    rows=list(csv.DictReader((wrong/'inventory.csv').open()));rows[0]['quantity']='2';e.write_bom(rows,wrong/'inventory.csv')
    run('wrong-bom','verify',wrong)
    misplaced=out/'wrong-placement';shutil.copytree(p,misplaced);part,_=e.load_part(p/'speaker_adapter.step')
    # Actual export: same local part geometry, wrong author placement by +1mm.
    movement={**positions,'speaker_adapter':(30.6,-40.2,-5.8)}
    e.make_assembly({'spacer':local['spacer'],'speaker_adapter':part},movement,misplaced/'assembly.step')
    run('wrong-placement','verify',misplaced)
    unauthorized=out/'no-auth.json';q=dict(e.REQ);q['authorized_geometry']=[];unauthorized.write_text(json.dumps(q))
    run('no-auth','execute',out/'must-not-exist',unauthorized)
    if n.archive:run('archive-verify','verify',n.archive)
    if n.diagnose_three:run('three-incomplete','diagnose-three',out/'three-diagnostic')
    def ok(k,code,status):return results[k]['returncode']==code and results[k]['receipt']['status']==status
    def failed(k,c):return ok(k,2,'FAIL') and not results[k]['receipt']['checks'][c]
    assertions={'actual_execute_and_verify':ok('execute',0,'PASS') and ok('verify',0,'PASS'),
        'stale_real_section_and_dimension_rejected':failed('stale-drawing','drawing_actual_section_lines') and failed('stale-drawing','drawing_actual_dimension'),
        'wrong_inventory_rejected':failed('wrong-bom','derived_inventory_matches_assembly_and_part_bytes'),
        'wrong_actual_assembly_placement_rejected':failed('wrong-placement','speaker_adapter_placement') and results['wrong-placement']['receipt']['checks']['speaker_adapter_geometry'],
        'unauthorized_not_generated':ok('no-auth',3,'INCOMPLETE') and not (out/'must-not-exist').exists(),
        'source_unchanged':all(e.sha(src/k)==h for k,h in pre.items()),
        'positive_artifact_hashes_bound':pos['output_hashes']==results['verify']['receipt']['output_hashes'],
        'source_and_scope_binding':all(r['receipt']['source_unchanged'] for k,r in results.items() if k!='no-auth')}
    if n.archive:assertions['actual_archived_package_verify']=ok('archive-verify',0,'PASS')
    if n.diagnose_three:
        t=results['three-incomplete']['receipt'];assertions['three_body_not_accepted']=ok('three-incomplete',3,'INCOMPLETE') and not t.get('case_equal',True) and not t['accepted_artifact'] and t['case_original']['valid'] and not t['case_roundtrip']['valid']
    summary={'input_sha256':pre,'results':{k:{'returncode':v['returncode'],'status':v['receipt']['status'],'reason':v['receipt'].get('reason'),'checks':v['receipt'].get('checks'),'cli_wall_s':round(v['cli_wall_s'],6),'cpu_s':v['receipt'].get('cpu_s'),'output_hashes':v['receipt'].get('output_hashes')} for k,v in results.items()},
        'assertions':assertions,'passed':sum(assertions.values()),'total':len(assertions)}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('PUBLIC CASE checks',sum(assertions.values()),'/',len(assertions));assert all(assertions.values())
if __name__=='__main__':main()
