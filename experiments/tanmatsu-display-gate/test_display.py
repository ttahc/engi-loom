"""Actual historical full CLI and additive display acceptance on copies only."""
import argparse,csv,hashlib,importlib.util,json,shutil,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ZIP_HASH='d781062ba513b54a08fff283b924d307d71da723c090a284df586cdf7f0eb2d8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    s=importlib.util.spec_from_file_location('base',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    a=argparse.ArgumentParser();a.add_argument('--inputs',type=Path,required=True);a.add_argument('--package',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');n=a.parse_args()
    assert sha(n.package)==ZIP_HASH;out=n.out.resolve();out.mkdir();base=out/'original';base.mkdir();src=n.inputs.resolve()
    with zipfile.ZipFile(n.package) as z:
        names={'speaker_adapter.step','assembly.step','inventory.csv','section.dxf','NOTICE.txt','LICENSE-CERN-OHL-P-2.0'}
        assert len(z.infolist())==len(names) and set(z.namelist())==names
        for f in z.infolist():assert f.file_size<2_000_000;(base/f.filename).write_bytes(z.read(f))
    base_hashes={p.name:sha(p) for p in base.iterdir()}
    e=load(n.base_engine.resolve());e.mounts();ezdxf=e.ezdxf
    mutations=('explicit-wrong','stored-wrong','explicit-equivalent','stored-equivalent','unknown-format','missing-text')
    cases={'original':base}
    for k in mutations:
        path=out/k;shutil.copytree(base,path);f=path/'section.dxf';d=ezdxf.readfile(f);dim=d.modelspace().query('DIMENSION')[0]
        if k in ('explicit-wrong','explicit-equivalent'):
            dim.dxf.text='0.6' if k=='explicit-wrong' else '0.80';dim.render()
        else:
            block=dim.get_geometry_block();texts=list(block.query('TEXT MTEXT'));assert len(texts)==1
            if k=='missing-text':block.delete_entity(texts[0])
            else:texts[0].dxf.text={'stored-wrong':'0.6','stored-equivalent':'0,80','unknown-format':'0.8 mm'}[k]
        d.saveas(f);cases[k]=path
        assert all(sha(path/k2)==h for k2,h in base_hashes.items() if k2!='section.dxf')
    # Actual previous geometry and inventory negative tests; old accept gates remain in use.
    _,local,positions,_,_=e.sources(src)
    p=out/'old-stale-section';shutil.copytree(base,p);e.write_dxf(local['speaker_adapter'],p/'section.dxf',.6);cases[p.name]=p
    p=out/'old-bom';shutil.copytree(base,p)
    with (p/'inventory.csv').open() as f:rows=list(csv.DictReader(f))
    rows[0]['quantity']='2';e.write_bom(rows,p/'inventory.csv');cases[p.name]=p
    p=out/'old-placement';shutil.copytree(base,p);part,_=e.load_part(base/'speaker_adapter.step')
    e.make_assembly({'spacer':local['spacer'],'speaker_adapter':part},{**positions,'speaker_adapter':(30.6,-40.2,-5.8)},p/'assembly.step');cases[p.name]=p
    results={}
    for k,path in cases.items():
        p=subprocess.run([sys.executable,'-B',str(ROOT/'dimension_gate.py'),'verify','--inputs',str(src),'--package-dir',str(path),'--base-engine',str(n.base_engine.resolve())],capture_output=True,text=True,timeout=180)
        r=json.loads(p.stdout);results[k]={'returncode':p.returncode,'receipt':r,'section_sha256':sha(path/'section.dxf')}
        (out/(k+'-receipt.json')).write_text(json.dumps(r,indent=2)+'\n')
    def rr(k):return results[k]['receipt']
    def check(k,old,new,display):
        r=rr(k);return r['old_status']==old and r['status']==new and r['display_gate']['status']==display and results[k]['returncode']=={'PASS':0,'FAIL':2,'INCOMPLETE':3}[new]
    a={
      'actual_original_old_new_pass_decimal_comma':check('original','PASS','PASS','PASS') and rr('original')['display_gate']['stored_display']['raw']=='0,8',
      'actual_two_historical_false_accepts':all(rr(k)['old_status']=='PASS' and rr(k)['old_full_receipt']['checks']['drawing_actual_dimension'] and rr(k)['old_full_receipt']['checks']['drawing_actual_section_lines'] and rr(k)['display_gate']['actual_measurement_mm']==.8 for k in ('explicit-wrong','stored-wrong')),
      'explicit_wrong_rejected':check('explicit-wrong','PASS','FAIL','FAIL') and rr('explicit-wrong')['display_gate']['declared_text']['status']=='FAIL' and rr('explicit-wrong')['display_gate']['stored_display']['status']=='FAIL',
      'stored_wrong_rejected_with_live_default':check('stored-wrong','PASS','FAIL','FAIL') and rr('stored-wrong')['display_gate']['declared_text']['raw']=='<>' and rr('stored-wrong')['display_gate']['stored_display']['status']=='FAIL',
      'equivalent_dot_and_comma_trailing_zero_pass':all(check(k,'PASS','PASS','PASS') for k in ('explicit-equivalent','stored-equivalent')),
      'unsupported_format_not_misclassified':check('unknown-format','PASS','INCOMPLETE','INCOMPLETE'),
      'missing_stored_text_incomplete':check('missing-text','PASS','INCOMPLETE','INCOMPLETE'),
      'old_stale_section_remains_rejected':rr('old-stale-section')['old_status']==rr('old-stale-section')['status']=='FAIL',
      'old_bom_remains_rejected':rr('old-bom')['old_status']==rr('old-bom')['status']=='FAIL' and rr('old-bom')['display_gate']['status']=='PASS',
      'old_placement_remains_rejected':rr('old-placement')['old_status']==rr('old-placement')['status']=='FAIL' and rr('old-placement')['display_gate']['status']=='PASS',
      'source_archive_and_original_extracted_files_unchanged':sha(n.package)==ZIP_HASH and all(sha(base/k)==h for k,h in base_hashes.items()) and all(rr(k)['old_full_receipt']['source_unchanged'] for k in results)
    }
    summary={'original_zip_sha256':ZIP_HASH,'original_member_sha256':base_hashes,
      'cases':{k:{'old_status':v['receipt']['old_status'],'new_status':v['receipt']['status'],'display':v['receipt']['display_gate'],'section_sha256':v['section_sha256'],'old_geometry_checks':v['receipt']['old_full_receipt']['checks'],'wall_s':v['receipt']['wall_s']} for k,v in results.items()},
      'assertions':a,'passed':sum(a.values()),'total':len(a)}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('DIMENSION DISPLAY checks',sum(a.values()),'/',len(a));assert all(a.values()),[k for k,v in a.items() if not v]
if __name__=='__main__':main()
