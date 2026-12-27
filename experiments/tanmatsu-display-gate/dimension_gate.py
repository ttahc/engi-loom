"""Additive numeric display-text acceptance for one Tanmatsu inspection dimension.
Not a DXF renderer or general dimension parser. Historical full gate stays unchanged.
"""
import argparse,decimal,hashlib,json,re,subprocess,sys,time
from pathlib import Path
BASE_BLOB='8336606bd622d4bf7d4a6bd525cc8a5f2ed249f4'
EXPECTED=decimal.Decimal('0.8')
ROOT=Path(__file__).resolve().parent
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def numeric(raw):
    # Bounded one plain numeric literal, dot/comma decimal, no units or formula.
    if not isinstance(raw,str) or not re.fullmatch(r'[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)',raw.strip()):
        return {'status':'INCOMPLETE','raw':raw,'reason':'unsupported plain decimal grammar'}
    value=decimal.Decimal(raw.strip().replace(',','.'))
    return {'status':'PASS' if value==EXPECTED else 'FAIL','raw':raw,'value_mm':str(value),'reason':None if value==EXPECTED else 'known wrong decimal display'}
def inspect_display(p):
    import ezdxf
    d=ezdxf.readfile(p);dims=list(d.modelspace().query('DIMENSION'))
    if len(dims)!=1:return {'status':'INCOMPLETE','reason':'expected one fixed inspection dimension'}
    dim=dims[0];r={'status':'INCOMPLETE','actual_measurement_mm':dim.get_measurement(),'dimtype':dim.dimtype,'layer':dim.dxf.layer}
    if dim.dimtype not in (0,1) or dim.dxf.layer!='INSPECTION':r['reason']='unsupported dimension context';return r
    raw=dim.dxf.text
    if raw in ('','<>'):declared={'status':'PASS','raw':raw,'mode':'default actual measurement'}
    elif raw==' ':declared={'status':'FAIL','raw':raw,'mode':'explicit suppression','reason':'dimension display explicitly suppressed'}
    else:declared=numeric(raw)
    r['declared_text']=declared
    block=dim.get_geometry_block()
    if block is None:
        stored={'status':'INCOMPLETE','reason':'associated geometry block unavailable'}
    else:
        texts=list(block.query('TEXT MTEXT'));r['associated_block']=block.name
        r['stored_texts']=[{'entity_type':x.dxftype(),'raw':x.dxf.text,'plain':x.plain_text()} for x in texts]
        if len(texts)!=1:stored={'status':'INCOMPLETE','reason':'expected exactly one associated text entity'}
        else:stored=numeric(texts[0].dxf.text)
    r['stored_display']=stored
    vals={declared['status'],stored['status']}
    r['status']='FAIL' if 'FAIL' in vals else 'INCOMPLETE' if 'INCOMPLETE' in vals else 'PASS'
    return r
def main():
    a=argparse.ArgumentParser();a.add_argument('verb',choices=['verify']);a.add_argument('--inputs',type=Path,required=True);a.add_argument('--package-dir',type=Path,required=True);a.add_argument('--base-engine',type=Path,default=ROOT.parent/'public-tanmatsu-subset/engine.py');n=a.parse_args()
    start=time.perf_counter();r={'status':'INCOMPLETE','old_status':'INCOMPLETE','display_gate':None,'wall_s':None}
    try:
        if blob(n.base_engine)!=BASE_BLOB:raise ValueError('historical verifier pin mismatch')
        p=subprocess.run([sys.executable,'-B',str(n.base_engine),'verify','--inputs',str(n.inputs),'--out',str(n.package_dir)],capture_output=True,text=True,timeout=180)
        old=json.loads(p.stdout);r['old_status']=old['status'];r['old_returncode']=p.returncode;r['old_full_receipt']=old
        display=inspect_display(n.package_dir/'section.dxf');r['display_gate']=display
        vals={old['status'],display['status']}
        r['status']='FAIL' if 'FAIL' in vals else 'INCOMPLETE' if 'INCOMPLETE' in vals else 'PASS'
    except Exception as e:r['reason']=f'{type(e).__name__}: {e}'
    r['wall_s']=round(time.perf_counter()-start,6);print(json.dumps(r,indent=2))
    return {'PASS':0,'FAIL':2,'INCOMPLETE':3}[r['status']]
if __name__=='__main__':sys.exit(main())
