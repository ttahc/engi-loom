"""Actual CLI repair tests on the pinned public derivative. No production files."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys,zipfile
from pathlib import Path
from repair import sha, ZIP_SHA, snapshot, patch_exact
ROOT=Path(__file__).resolve().parent
def main():
    a=argparse.ArgumentParser();a.add_argument('--inputs',type=Path,required=True);a.add_argument('--package',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');a.add_argument('--display-gate',type=Path,default=ROOT.parent/'tanmatsu-display-gate/dimension_gate.py');a.add_argument('--negatives',type=Path,default=ROOT.parent/'tanmatsu-display-gate/evidence');n=a.parse_args()
    assert sha(n.package)==ZIP_SHA;root=n.out.resolve();root.mkdir();base=root/'original';base.mkdir()
    with zipfile.ZipFile(n.package) as z:
        for f in z.infolist():assert '/' not in f.filename and f.file_size<2_000_000;(base/f.filename).write_bytes(z.read(f))
    before=snapshot(base);src_hashes={p.name:sha(p) for p in n.inputs.iterdir() if p.is_file()}
    cases={}
    def copy(k):p=root/k;shutil.copytree(base,p);return p
    for k in ('explicit-wrong','stored-wrong'):
        p=copy(k);shutil.copyfile(n.negatives/f'NEGATIVE-{k}.dxf',p/'section.dxf');cases[k]=p
    # Actual wrong model: copy the official original 0.6mm speaker STEP
    # into a research candidate, with the newer assembly/drawing still unchanged.
    p=copy('model-wrong');shutil.copyfile(n.inputs/'speaker_adapter.step',p/'speaker_adapter.step');cases[p.name]=p
    # Actual stale geometry section derived from original release 0.6 part.
    s=importlib.util.spec_from_file_location('base',n.base_engine);e=importlib.util.module_from_spec(s);s.loader.exec_module(e);e.mounts()
    oldpart,_=e.load_part(n.inputs/'speaker_adapter.step');p=copy('stale-section');e.write_dxf(oldpart,p/'section.dxf',.6);cases[p.name]=p
    # Recognizable but not covered by the previous bounded plain display grammar.
    p=copy('unknown-format');d=e.ezdxf.readfile(p/'section.dxf');texts=list(d.modelspace().query('DIMENSION')[0].get_geometry_block().query('TEXT MTEXT'));assert len(texts)==1;texts[0].dxf.text='0.8 mm';d.saveas(p/'section.dxf');cases[p.name]=p
    cases['original']=base
    results={}
    def run(name,candidate,request):
        output=root/(name+'-output')
        cmd=[sys.executable,'-B',str(ROOT/'repair.py'),'--request',str(ROOT/request),'--inputs',str(n.inputs.resolve()),'--candidate',str(candidate),'--out',str(output),'--base-engine',str(n.base_engine.resolve()),'--display-gate',str(n.display_gate.resolve()),'--reference-package',str(n.package.resolve())]
        before=snapshot(candidate);p=subprocess.run(cmd,capture_output=True,text=True,timeout=360)
        r=json.loads(p.stdout);results[name]={'returncode':p.returncode,'receipt':r,'actual_published':output.is_dir(),'input_unchanged':before==snapshot(candidate)}
        if output.is_dir():results[name]['output_hashes']=snapshot(output)
        (root/(name+'-receipt.json')).write_text(json.dumps(r,indent=2)+'\n')
    for k,p in cases.items():run(k,p,'display-request.json')
    run('stale-restore-authorized',cases['stale-section'],'stale-section-request.json')
    run('model-restore-authorized',cases['model-wrong'],'wrong-model-request.json')
    def success(k):r=results[k];return r['receipt']['status']=='REPAIRED' and r['returncode']==0 and r['actual_published'] and r['receipt']['post']['old_status']=='PASS' and r['receipt']['post']['display_gate']['status']=='PASS' and r['receipt']['all_non_drawing_members_preserved']
    def reject(k):r=results[k];return r['returncode']==3 and not r['actual_published'] and not r['receipt']['published']
    asserts={
      'two_actual_bad_inputs_repaired_and_full_verified':all(success(k) for k in ('explicit-wrong','stored-wrong')),
      'explicit_repairs_only_two_text_fields':len(results['explicit-wrong']['receipt']['repair_evidence']['targets'])==2,
      'stored_repairs_only_one_text_field':len(results['stored-wrong']['receipt']['repair_evidence']['targets'])==1,
      'all_non_target_dxf_bytes_verified':all(results[k]['receipt']['repair_evidence']['all_non_target_DXF_bytes_preserved'] for k in ('explicit-wrong','stored-wrong')),
      'actual_wrong_model_no_annotation_mask':reject('model-wrong') and results['model-wrong']['receipt']['model_evidence']['actual_floor_plane_areas_mm2']['0.6'] is not None and results['model-wrong']['receipt']['model_evidence']['actual_floor_plane_areas_mm2']['0.8'] is None,
      'stale_section_not_hidden_by_text_only':reject('stale-section') and results['stale-section']['receipt']['pre']['old_status']=='FAIL',
      'authorized_reference_recovers_stale_actual_section':success('stale-restore-authorized') and results['stale-restore-authorized']['output_hashes']==before,
      'authorized_known_model_reference_recovery':results['model-restore-authorized']['returncode']==0 and results['model-restore-authorized']['receipt']['status']=='REPAIRED' and results['model-restore-authorized']['output_hashes']==before and results['model-restore-authorized']['receipt']['changed_member']=='speaker_adapter.step' and results['model-restore-authorized']['receipt']['all_non_authorized_members_preserved'] and results['model-restore-authorized']['receipt']['post']['status']=='PASS',
      'unknown_format_not_destroyed':reject('unknown-format') and results['unknown-format']['receipt']['pre']['old_status']=='PASS' and results['unknown-format']['receipt']['pre']['display_gate']['status']=='INCOMPLETE',
      'already_correct_no_edit':results['original']['returncode']==0 and results['original']['receipt']['status']=='ALREADY_VALID' and not results['original']['actual_published'],
      'all_inputs_unchanged':all(v['input_unchanged'] and v['receipt']['candidate_unchanged'] for v in results.values()) and sha(n.package)==ZIP_SHA and snapshot(base)==before and all(sha(n.inputs/k)==h for k,h in src_hashes.items())}
    summary={'source_package_sha256':ZIP_SHA,'assertions':asserts,'passed':sum(asserts.values()),'total':len(asserts),
       'cases':{k:{'status':v['receipt']['status'],'pre_old':v['receipt']['pre']['old_status'],'pre_display':v['receipt']['pre']['display_gate']['status'] if v['receipt']['pre'].get('display_gate') else None,'post_status':(v['receipt'].get('post') or {}).get('status'),'published':v['actual_published'],'input_unchanged':v['input_unchanged'],'output_hashes':v.get('output_hashes'),'timings_s':v['receipt']['timings_s'],'remaining':v['receipt']['remaining'],'repair_evidence':v['receipt'].get('repair_evidence'),'model_evidence':v['receipt'].get('model_evidence')} for k,v in results.items()}}
    (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('DISPLAY REPAIR checks',sum(asserts.values()),'/',len(asserts));assert all(asserts.values()),[k for k,v in asserts.items() if not v]
if __name__=='__main__':main()
