"""Actual reference manifest execute/verify and two real geometry/location negatives."""
import argparse,copy,json,subprocess,sys,time
from pathlib import Path
from reference import sha,CASE_HASH,ZIP_HASH
ROOT=Path(__file__).resolve().parent
def main():
    a=argparse.ArgumentParser();a.add_argument('--inputs',type=Path,required=True);a.add_argument('--package',type=Path,required=True);a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');a.add_argument('--out',type=Path,required=True);a.add_argument('--archive-manifest',type=Path);n=a.parse_args()
    src=n.inputs.resolve();out=n.out.resolve();out.mkdir();pre={p.name:sha(p) for p in src.iterdir() if p.is_file()};ph=sha(n.package)
    results={}
    def run(name,verb,dest):
        t=time.perf_counter()
        p=subprocess.run([sys.executable,'-B',str(ROOT/'reference.py'),verb,'--inputs',str(src),'--package',str(n.package.resolve()),'--base-engine',str(n.base_engine.resolve()),'--manifest',str(dest)],capture_output=True,text=True,timeout=180)
        r=json.loads(p.stdout);results[name]={'returncode':p.returncode,'cli_wall_s':round(time.perf_counter()-t,6),'receipt':r}
        (out/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n');return r
    m=out/'manifest.json';p=run('execute','execute',m);assert p['reference_status']=='PASS',p
    run('verify','verify',m)
    q=json.loads(m.read_text())
    # Real wrong placement: original cache already uses source world coordinates.
    bad=copy.deepcopy(q);bad['parts']['case']['apply_translation_mm']=[0.,0.,-13.6]
    f=out/'double-transform-request.json';f.write_text(json.dumps(bad));run('double-transform','verify',f)
    # Real alternative official STEP, not fabricated invalid test geometry.
    bad=copy.deepcopy(q);r=bad['parts']['case'];r.update(source='official_release_step',frame='part_local',apply_translation_mm=[0.,0.,-13.6],file_sha256=CASE_HASH)
    f=out/'official-invalid-request.json';f.write_text(json.dumps(bad));run('official-invalid','verify',f)
    if n.archive_manifest:run('archive-verify','verify',n.archive_manifest)
    def ok(k,c,status):return results[k]['returncode']==c and results[k]['receipt']['reference_status']==status
    def info(k):return results[k]['receipt']
    assertions={
      'reference_execute_and_independent_verify':ok('execute',0,'PASS') and ok('verify',0,'PASS'),
      'actual_three_valid_readable_solids':p['checks']['actual_three_readable_solids'] and p['in_memory_reference_compound']['solids']==3,
      'exact_author_world_geometry':all(p['checks'][f'{k}_actual_world_geometry'] for k in ('case','spacer','speaker_adapter')),
      'previous_real_two_body_package_reverified':p['checks']['previous_two_body_package_verified'],
      'official_release_case_not_eligible':p['official_step_probe']['reference_eligible_in_this_backend'] is False and not p['official_step_probe']['unmodified_official_step_world']['valid'],
      'actual_double_placement_rejected':ok('double-transform',2,'FAIL') and not info('double-transform')['checks']['case_actual_world_geometry'],
      'actual_official_step_substitution_rejected':ok('official-invalid',2,'FAIL') and not info('official-invalid')['checks']['case_actual_world_geometry'],
      'no_full_exchange_claim':all(v['receipt']['complete_three_single_step']=='INCOMPLETE' for v in results.values()),
      'source_and_package_bytes_unchanged':all(sha(src/n)==h for n,h in pre.items()) and ph==ZIP_HASH and sha(Path(n.package))==ph and all(v['receipt']['source_unchanged'] for v in results.values())}
    if n.archive_manifest:assertions['archived_reference_manifest_verified']=ok('archive-verify',0,'PASS')
    summary={'results':{k:{'status':v['receipt']['reference_status'],'complete_three_single_step':v['receipt']['complete_three_single_step'],'checks':v['receipt'].get('checks'),'cli_wall_s':v['cli_wall_s'],'cpu_s':v['receipt']['cpu_s']} for k,v in results.items()},
         'assertions':assertions,'passed':sum(assertions.values()),'total':len(assertions)}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('REFERENCE SET checks',sum(assertions.values()),'/',len(assertions));assert all(assertions.values())
if __name__=='__main__':main()
