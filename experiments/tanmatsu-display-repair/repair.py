"""Bounded repair for actual Tanmatsu derived inspection DXF, verified before/after."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE_BLOB='8336606bd622d4bf7d4a6bd525cc8a5f2ed249f4'
GATE_BLOB='c68527cfe394b91e3f2788810885a91ae9c6259e'
ZIP_SHA='d781062ba513b54a08fff283b924d307d71da723c090a284df586cdf7f0eb2d8'
EXPECTED_FILES={'assembly.step','speaker_adapter.step','inventory.csv','section.dxf','NOTICE.txt','LICENSE-CERN-OHL-P-2.0'}
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def snapshot(p):
    files=list(p.iterdir());require({x.name for x in files}==EXPECTED_FILES and all(x.is_file() and not x.is_symlink() for x in files),'unsupported package inventory')
    return {x.name:sha(x) for x in files}
def module(path):
    s=importlib.util.spec_from_file_location('tanmatsu_original',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run_gate(n,p):
    start=time.perf_counter()
    r=subprocess.run([sys.executable,'-B',str(n.display_gate.resolve()),'verify','--inputs',str(n.inputs.resolve()),'--package-dir',str(p.resolve()),'--base-engine',str(n.base_engine.resolve())],capture_output=True,text=True,timeout=200)
    got=json.loads(r.stdout);require(r.returncode=={'PASS':0,'FAIL':2,'INCOMPLETE':3}[got['status']],'verification exit mismatch')
    return got,round(time.perf_counter()-start,6)
def patch_exact(data,targets):
    # Narrow ASCII alternating group-code/value lines. Use mature DXF reader
    # to select handles; never infer target from arbitrary occurrence of "0.6".
    lines=data.splitlines(keepends=True);require(len(lines)%2==0 and b''.join(lines)==data,'unsupported ASCII DXF line structure')
    codes=[int(lines[i].strip()) for i in range(0,len(lines),2)]
    records=[];start=None
    for i,c in enumerate(codes):
        if c==0:
            if start is not None:records.append((start,i))
            start=i
    if start is not None:records.append((start,len(codes)))
    changes=[];replace={}
    for target in targets:
        found=[]
        for a,b in records:
            if lines[2*a+1].strip().decode('ascii')!=target['type']:continue
            hs=[lines[2*i+1].strip().decode('ascii') for i in range(a,b) if codes[i]==5]
            if hs==[target['handle']]:found.append((a,b))
        require(len(found)==1,'target handle not uniquely matched')
        a,b=found[0];vals=[i for i in range(a,b) if codes[i]==1]
        require(len(vals)==1 and not any(codes[i]==3 for i in range(a,b) if target['type']=='MTEXT'),'unsupported split text')
        i=vals[0]*2+1;old=lines[i];body=old.rstrip(b'\r\n');suffix=old[len(body):]
        require(body.decode('ascii')==target['before'],'actual raw text not equal reader evidence')
        new=target['after'].encode('ascii')+suffix;require(i not in replace,'duplicate target')
        replace[i]=new;changes.append({**target,'group_code':1,'value_line_1based':i+1})
    patched=b''.join(replace.get(i,b) for i,b in enumerate(lines));again=patched.splitlines(keepends=True)
    require(len(again)==len(lines) and {i for i,(x,y) in enumerate(zip(lines,again)) if x!=y}==set(replace),'non-target DXF byte change')
    return patched,changes
def target_plan(path,display):
    import ezdxf
    d=ezdxf.readfile(path);dims=list(d.modelspace().query('DIMENSION'));require(len(dims)==1,'ambiguous dimension')
    dim=dims[0];require(dim.dxf.layer=='INSPECTION' and dim.dimtype in (0,1) and abs(dim.get_measurement()-.8)<1e-8,'wrong dimension measurement')
    block=dim.get_geometry_block();require(block is not None,'missing graphical content');texts=list(block.query('TEXT MTEXT'));require(len(texts)==1,'ambiguous graphical text')
    text=texts[0];targets=[]
    # Scope: exact two proven bad numeric fields, restore original fixture style.
    if display['declared_text']['status']=='FAIL':
        require(display['declared_text'].get('value_mm') is not None,'non-numeric declared text needs separate authorization')
        targets.append({'type':'DIMENSION','handle':dim.dxf.handle,'before':dim.dxf.text,'after':'<>'})
    if display['stored_display']['status']=='FAIL':
        require(display['stored_display'].get('value_mm') is not None,'non-numeric graphical text needs separate authorization')
        targets.append({'type':text.dxftype(),'handle':text.dxf.handle,'before':text.dxf.text,'after':'0,8'})
    require(targets and display['declared_text']['status']!='INCOMPLETE' and display['stored_display']['status']!='INCOMPLETE','display evidence incomplete')
    return targets
def model_diagnosis(n,candidate):
    try:
        e=module(n.base_engine);e.mounts();s,_=e.load_part(candidate/'speaker_adapter.step')
        floors={}
        for z in (.6,.8):
            try:floors[str(z)]=e.floor(s,z).Area()
            except ValueError:floors[str(z)]=None
        return {'actual_solid_valid':s.isValid(),'actual_volume_mm3':e.metric(s)['volume'],'actual_floor_plane_areas_mm2':floors}
    except Exception as ex:return {'status':'INCOMPLETE','error_type':type(ex).__name__}
def restore_reference_section(n,stage,before,pre):
    require(n.reference_package is not None and sha(n.reference_package)==ZIP_SHA,'reference package not verified')
    old=pre['old_full_receipt'];checks=old.get('checks',{})
    bad={k for k,v in checks.items() if not v}
    require(bad and bad<={'drawing_actual_section_lines','drawing_actual_dimension'},'failure not limited to stale drawing geometry/dimension')
    with zipfile.ZipFile(n.reference_package) as z:
        require(set(z.namelist())==EXPECTED_FILES and len(z.infolist())==len(EXPECTED_FILES),'reference package inventory')
        require(all(before[k]==hashlib.sha256(z.read(k)).hexdigest() for k in EXPECTED_FILES-{'section.dxf'}),'non-drawing members differ from exact accepted reference')
        (stage/'section.dxf').write_bytes(z.read('section.dxf'))
    return {'authorized_strategy':'restore_exact_reference_section','all_five_other_members_match_reference':True,'reference_zip_sha256':ZIP_SHA,
            'previous_drawing_failure_fields':sorted(bad),'restored_section_sha256':sha(stage/'section.dxf')}
def restore_reference_part(n,stage,before,pre):
    require(n.reference_package is not None and sha(n.reference_package)==ZIP_SHA,'reference package not verified')
    require(before['speaker_adapter.step']=='aabf1f20568a6b4aa2fa840f0dc5417279a0e0b1e87eed3a9284cf2ffc456ceb','wrong model is not exactly the known official 0.6 revision')
    require(pre['old_status']!='PASS','model recovery not required')
    model=model_diagnosis(n,n.candidate);floors=model.get('actual_floor_plane_areas_mm2',{})
    require(floors.get('0.6') is not None and floors.get('0.8') is None,'actual wrong model not resolved')
    with zipfile.ZipFile(n.reference_package) as z:
        require(set(z.namelist())==EXPECTED_FILES and len(z.infolist())==len(EXPECTED_FILES),'reference package inventory')
        require(all(before[k]==hashlib.sha256(z.read(k)).hexdigest() for k in EXPECTED_FILES-{'speaker_adapter.step'}),'non-part members differ from exact accepted reference')
        (stage/'speaker_adapter.step').write_bytes(z.read('speaker_adapter.step'))
    return {'authorized_strategy':'restore_exact_reference_part','actual_wrong_model':model,'all_five_other_members_match_reference':True,'reference_zip_sha256':ZIP_SHA,
            'restored_part_sha256':sha(stage/'speaker_adapter.step')}
def main():
    a=argparse.ArgumentParser();a.add_argument('--request',type=Path,required=True);a.add_argument('--inputs',type=Path,required=True);a.add_argument('--candidate',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');a.add_argument('--display-gate',type=Path,default=ROOT.parent/'tanmatsu-display-gate/dimension_gate.py')
    a.add_argument('--reference-package',type=Path);n=a.parse_args();start=time.perf_counter();before=None
    r={'status':'INCOMPLETE','published':False,'remaining':[],'paid_api_calls':0,'charge_estimate':None,'timings_s':{}}
    try:
        require(blob(n.base_engine)==BASE_BLOB and blob(n.display_gate)==GATE_BLOB,'prior verifier identity mismatch')
        before=snapshot(n.candidate);r['input_hashes']=before
        req=json.loads(n.request.read_text());require(req in (
            {'strategy':'display_text_only','authorized_scope':'dimension_group1_and_associated_text_group1','target_mm':0.8},
            {'strategy':'restore_reference_section','authorized_scope':'replace_exact_stale_section_only_with_accepted_reference','target_mm':0.8},
            {'strategy':'restore_reference_part','authorized_scope':'replace_exact_official_0.6_part_only_with_accepted_0.8_reference','target_mm':0.8}),
            'unverified repair authorization')
        r['request']=req
        require(not n.out.exists(),'output already exists')
        pre,dt=run_gate(n,n.candidate);r['pre']=pre;r['timings_s']['diagnosis']=dt
        if pre['status']=='PASS':
            r.update(status='ALREADY_VALID',remaining=[],reason='existing package verified; no edit required')
        elif req['strategy']=='display_text_only' and pre['old_status']!='PASS':
            r['model_evidence']=model_diagnosis(n,n.candidate)
            r['remaining']=['historical engineering contract is not satisfied; do not alter annotation to mask it']
            r['suggested_next']='reconcile geometry revision with explicit authorization. A stale section can be restored only if the five other members equal the accepted reference; the exact official 0.6 part can be restored to the fixed accepted 0.8 part only if all five other members prove the accepted revision.'
            if n.reference_package and sha(n.reference_package)==ZIP_SHA:
                with zipfile.ZipFile(n.reference_package) as z:
                    r['verified_reference_member_matches']={k:before[k]==hashlib.sha256(z.read(k)).hexdigest() for k in EXPECTED_FILES}
                r['verified_reference_scope']='byte equality to prior accepted package, not full current cross-file acceptance'
        elif req['strategy']=='display_text_only' and pre['display_gate']['status']=='INCOMPLETE':
            r['status']='PARTIAL_VERIFIED'
            r['remaining']=['display grammar or text evidence not established; preserve representation']
            r['verified_complete_parts']={'historical_21_engineering_checks':pre['old_full_receipt']['checks'],'actual_measurement_mm':pre['display_gate'].get('actual_measurement_mm'),'stored_texts':pre['display_gate'].get('stored_texts')}
            r['suggested_next']='retain actual drawing/model; if owner authorizes display-format normalization, use separately verified source representation rather than silently removing annotation meaning'
        else:
            with tempfile.TemporaryDirectory(dir=n.out.parent,prefix='repair-stage-') as td:
                stage=Path(td)/'package';shutil.copytree(n.candidate,stage)
                t=time.perf_counter()
                if req['strategy']=='display_text_only':
                    p=stage/'section.dxf';data=p.read_bytes();targets=target_plan(p,pre['display_gate']);changed,delta=patch_exact(data,targets)
                    p.write_bytes(changed);r['repair_evidence']={'targets':delta,'all_non_target_DXF_bytes_preserved':True,'before_sha256':hashlib.sha256(data).hexdigest(),'after_sha256':sha(p)}
                elif req['strategy']=='restore_reference_section':r['repair_evidence']=restore_reference_section(n,stage,before,pre)
                else:r['repair_evidence']=restore_reference_part(n,stage,before,pre)
                r['timings_s']['repair']=round(time.perf_counter()-t,6)
                after=snapshot(stage);member='speaker_adapter.step' if req['strategy']=='restore_reference_part' else 'section.dxf'
                require(all(after[k]==v for k,v in before.items() if k!=member),'non-authorized artifact changed')
                r['changed_member']=member
                post,dt=run_gate(n,stage);r['post']=post;r['timings_s']['independent_verification']=dt
                require(snapshot(n.candidate)==before,'candidate changed during repair')
                require(snapshot(stage)==after,'staged artifact changed during verification')
                if post['status']=='PASS':require(post['old_full_receipt'].get('output_hashes')==after,'post-verification bytes not bound to exact stage')
                if post['status']=='PASS':
                    require(not n.out.exists(),'output already exists');stage.rename(n.out);r.update(status='REPAIRED',published=True,output_hashes=after,all_non_authorized_members_preserved=True,all_non_drawing_members_preserved=member=='section.dxf')
                else:r['remaining']=['repaired candidate did not satisfy full independent contract; no delivery']
    except Exception as ex:r['remaining'].append(type(ex).__name__+': '+str(ex))
    finally:
        try:r['candidate_unchanged']=before is not None and snapshot(n.candidate)==before
        except Exception:r['candidate_unchanged']=False
        r['timings_s']['total_wall']=round(time.perf_counter()-start,6)
    print(json.dumps(r,indent=2));return 0 if r['status'] in ('REPAIRED','ALREADY_VALID') else 3
if __name__=='__main__':sys.exit(main())
