"""Public Tanmatsu two-body derived engineering case; no upstream program execution."""
import argparse,csv,hashlib,io,json,math,os,platform,re,resource,sys,tempfile,time,zipfile
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent
COMMIT='09a81249c02787f4dc9183d4df942b4111e8dded'
PINS={'upstream.FCStd':'0adaae78834c6298c1e16d8a454e0749c167caf44557b1ddd3e03527712b34df',
      'speaker_adapter.step':'aabf1f20568a6b4aa2fa840f0dc5417279a0e0b1e87eed3a9284cf2ffc456ceb',
      'spacer.step':'a6577c1ab12c8f373eb3ed857f0acd58236d84578e91fa3042abc73bba966f3f'}
PARTS={'spacer':('Body',(0.,0.,0.)),'speaker_adapter':('Body002',(29.6,-40.2,-5.8)),'case':('Body001',(0.,0.,-13.6))}
REQ=json.loads((ROOT/'contract.json').read_text())
GEOM=REQ['tolerances']['geometry_mm'];VOL=REQ['tolerances']['volume_mm3'];AREA=REQ['tolerances']['area_mm2']
def require(v,m):
    if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def near(a,b,t=GEOM):return len(a)==len(b) and all(abs(x-y)<=t for x,y in zip(a,b))
def mounts():
    global cq,ezdxf,OCP
    import cadquery as cq,ezdxf,OCP
    # Capability is probed through actual imports/read/export/geometry operations.
    # Version is evidence, not a standalone eligibility restriction.
    return {'python':platform.python_version(),'cadquery':cq.__version__,'ocp':OCP.__version__,'ezdxf':ezdxf.__version__}
def bbox(s):
    b=s.BoundingBox();return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
def metric(s):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    p=GProp_GProps();err=BRepGProp.VolumeProperties_s(s.wrapped,p,1e-8,True,False)
    return {'valid':s.isValid(),'solids':len(s.Solids()),'volume':p.Mass(),'integration_estimate':err,
            'center':list(p.CentreOfMass().Coord()),'bbox':bbox(s),'area':s.Area(),
            'face_types':dict(Counter(f.geomType() for f in s.Faces())),'default_volume':s.Volume()}
def same(a,b):
    return a['valid'] and b['valid'] and a['solids']==b['solids']==1 and abs(a['volume']-b['volume'])<VOL and abs(a['area']-b['area'])<AREA and near(a['bbox'],b['bbox']) and near(a['center'],b['center']) and a['face_types']==b['face_types']
def solid(s):require(s.isValid() and len(s.Solids())==1,'not one valid solid');return s
def native_diag(p):
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone,IFSelect_ItemsByEntity
    r=STEPControl_Reader();status=r.ReadFile(str(p));b=io.BytesIO();r.PrintCheckLoad(b,True,IFSelect_ItemsByEntity)
    return {'done':status==IFSelect_RetDone,'failures':b.getvalue().decode(errors='replace')}
def load_part(p):
    d=native_diag(p);require(d['done'] and not d['failures'],'STEP load diagnostics not clean')
    s=cq.importers.importStep(str(p)).solids().vals();require(len(s)==1,'STEP solid count')
    return solid(s[0]),d
def sources(root):
    require(all(sha(root/n)==h for n,h in PINS.items()),'input revision not verified')
    world={};placements={};properties={}
    with zipfile.ZipFile(root/'upstream.FCStd') as z:
        info=z.getinfo('Document.xml');require(info.file_size<20_000_000,'unexpected source XML size')
        r=ET.fromstring(z.read(info));types={x.attrib['name']:x.attrib.get('type') for x in r.find('Objects') if 'name' in x.attrib}
        allprops={o.attrib['name']:{p.attrib['name']:p for p in o.find('Properties')} for o in r.find('ObjectData')}
        for name,(body,translation) in PARTS.items():
            p=allprops[body];require(types[body]=='PartDesign::Body' and p['Label'][0].attrib['value']==name,'body identity mismatch')
            pp=p['Placement'][0].attrib;t=tuple(float(pp[k]) for k in ('Px','Py','Pz'));rot=tuple(float(pp[k]) for k in ('Q0','Q1','Q2','Q3'))
            require(near(t,translation) and near(rot,(0,0,0,1)),'unsupported author placement')
            require(not any(body in [x.attrib.get('value') for x in q['Group'].iter('Link')] for n,q in allprops.items() if n!=body and 'Group' in q),'nested author placement unsupported')
            member=p['Shape'].find('Part').attrib['file'];require(member==body+'.Shape.brp' and z.getinfo(member).file_size<2_000_000,'unexpected cached shape')
            raw=z.read(member);world[name]=solid(cq.Shape.importBrep(io.BytesIO(raw)));placements[name]=translation;properties[name]={'body':body,'label':name,'placement_raw':pp,'cached_brep_sha256':hashlib.sha256(raw).hexdigest()}
    local={};diagnostics={}
    for name in ('spacer','speaker_adapter'):
        local[name],diagnostics[name]=load_part(root/(name+'.step'))
        require(same(metric(local[name].translate(placements[name])),metric(world[name])),'released part/cached source not resolved '+name)
    return world,local,placements,properties,diagnostics
def floor(s,z):
    fs=[f for f in s.Faces() if f.geomType()=='PLANE' and near([f.BoundingBox().zmin,f.BoundingBox().zmax],[z,z])]
    require(len(fs)==1,'floor selection ambiguous or absent');return fs[0]
def add_material(source):
    f=floor(source,.6);require(abs(f.Area()-214.48242615434935)<AREA,'unexpected floor area')
    add=solid(cq.Solid.extrudeLinear(f.outerWire(),f.innerWires(),cq.Vector(0,0,.2)))
    return solid(source.fuse(add).clean()),add
def write_part(s,path):
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    doc=TDocStd_Document(TCollection_ExtendedString('XmlXCAF'))
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());lab=st.AddShape(s.wrapped,False);TDataStd_Name.Set_s(lab,TCollection_ExtendedString('speaker_adapter'))
    w=STEPCAFControl_Writer();w.SetNameMode(True);require(w.Transfer(doc,STEPControl_AsIs) and w.Write(str(path))==IFSelect_RetDone,'STEP write failed')
def make_assembly(parts,placement,p):
    a=cq.Assembly(name='Tanmatsu_research_subset')
    for name,s in parts.items():a.add(s,name=name,loc=cq.Location(cq.Vector(*placement[name])))
    a.export(str(p))
def section(s):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    sec=BRepAlgoAPI_Section(s.wrapped,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,1,0)),True);require(sec.IsDone(),'section failed')
    def seg(e):
        require(e.geomType()=='LINE','unsupported section edge')
        a,b=e.startPoint().toTuple(),e.endPoint().toTuple();require(abs(a[1])<GEOM and abs(b[1])<GEOM,'not y0 section')
        return tuple(sorted(((round(a[0],6),round(a[2],6)),(round(b[0],6),round(b[2],6)))))
    return sorted(seg(e) for e in cq.Shape.cast(sec.Shape()).Edges())
def write_dxf(s,p,thickness):
    d=ezdxf.new('R2000');d.units=4;d.layers.new('SECTION');d.layers.new('INSPECTION')
    m=d.modelspace()
    for a,b in section(s):m.add_line(a,b,dxfattribs={'layer':'SECTION'})
    dim=m.add_aligned_dim(p1=(18,0),p2=(18,thickness),distance=8,dxfattribs={'layer':'INSPECTION'})
    dim.render()
    m.add_text('Research section y=0; floor thickness mm',dxfattribs={'layer':'INSPECTION','height':1,'insert':(-13,9)})
    d.saveas(str(p))
def inspect_dxf(p,s):
    d=ezdxf.readfile(str(p));m=d.modelspace();audit=d.audit()
    segs=sorted(tuple(sorted(((round(e.dxf.start.x,6),round(e.dxf.start.y,6)),(round(e.dxf.end.x,6),round(e.dxf.end.y,6))))) for e in m.query('LINE') if e.dxf.layer=='SECTION')
    dims=list(m.query('DIMENSION'))
    measure=dims[0].get_measurement() if len(dims)==1 else None
    anchors=[list(dims[0].dxf.defpoint2),list(dims[0].dxf.defpoint3)] if len(dims)==1 else []
    checks={'audit':not audit.errors and not audit.fixes,'units_mm':d.units==4,'actual_section_lines':segs==section(s),
        'actual_dimension':measure is not None and abs(measure-.8)<GEOM and len(anchors)==2 and near(anchors[0],(18,0,0)) and near(anchors[1],(18,.8,0))}
    return {'checks':checks,'segments':segs,'dimension_mm':measure,'anchors':anchors}
def inventory(source,part,placements):
    return [{'name':name,'source_body':PARTS[name][0],'quantity':'1','px':str(placements[name][0]),'py':str(placements[name][1]),'pz':str(placements[name][2]),
        'part_sha256':sha(part if name=='speaker_adapter' else source/'spacer.step'),
        'revision':'research-floor-0.8' if name=='speaker_adapter' else 'release-6'} for name in ('spacer','speaker_adapter')]
def write_bom(rows,p):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(source,out,src):
    world,local,placements,props,diag=src
    part,partdiag=load_part(out/'speaker_adapter.step');orig=local['speaker_adapter'];_,add=add_material(orig)
    pm,om=metric(part),metric(orig);new_floor=floor(part,.8);original_area=floor(orig,.6).Area()
    delta=part.cut(orig);lost=orig.cut(part)
    intersections={n:add.translate(placements['speaker_adapter']).intersect(world[n]).Volume() for n in ('case','spacer')}
    checks={'actual_single_label':re.findall(r"PRODUCT\('([^']*)','[^']*'",(out/'speaker_adapter.step').read_text())==['speaker_adapter'],
      'valid_speaker':pm['valid'] and pm['solids']==1,'floor_z_area':abs(new_floor.Area()-original_area)<AREA,
      'same_outer_envelope':near(pm['bbox'],om['bbox']),'delta_volume':abs(pm['volume']-om['volume']-original_area*.2)<VOL,
      'no_lost_material':abs(lost.Volume())<VOL,'exact_added_volume':abs(delta.Volume()-add.Volume())<VOL,
      'delta_footprint':abs(delta.cut(add).Volume())<VOL and abs(add.cut(delta).Volume())<VOL,
      'no_added_intersection':all(abs(x)<VOL for x in intersections.values())}
    adiag=native_diag(out/'assembly.step');require(adiag['done'] and not adiag['failures'],'assembly STEP diagnostics not clean')
    a=cq.Assembly.load(str(out/'assembly.step'));names=set(a.objects)
    checks['selected_paths_only']=names=={'Tanmatsu_research_subset','spacer','speaker_adapter'}
    raw_names=re.findall(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','([^']*)'",(out/'assembly.step').read_text())
    checks['raw_occurrence_names']=sorted(raw_names)==['spacer','speaker_adapter']
    observed={}
    for name in ('spacer','speaker_adapter'):
        if name not in a.objects:checks[name+'_placement']=checks[name+'_geometry']=False;continue
        node=a.objects[name];pt,rot=node.loc.toTuple();checks[name+'_placement']=near(pt,placements[name]) and near(rot,(0,0,0))
        expect=metric(part if name=='speaker_adapter' else local[name]);got=metric(node.shapes[0]) if len(node.shapes)==1 else {}
        checks[name+'_geometry']=bool(got) and same(expect,got);observed[name]={'position':pt,'rotation':rot,'expected':expect,'actual':got}
    with (out/'inventory.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    checks['derived_inventory_matches_assembly_and_part_bytes']=rows==inventory(source,out/'speaker_adapter.step',placements) and checks['selected_paths_only']
    draw=inspect_dxf(out/'section.dxf',part);checks.update({'drawing_'+k:v for k,v in draw['checks'].items()})
    checks['license_notice_present']=(out/'LICENSE-CERN-OHL-P-2.0').read_bytes()==(ROOT/'LICENSE-CERN-OHL-P-2.0').read_bytes() and COMMIT in (out/'NOTICE.txt').read_text() and 'Modified 2026-12-27' in (out/'NOTICE.txt').read_text()
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'speaker_before':om,'speaker_after':pm,
        'added_volume':add.Volume(),'actual_delta_volume':delta.Volume(),'added_intersections':intersections,'assembly':observed,
        'drawing':draw,'source_author_bodies':props,'source_diagnostics':diag,'part_diagnostics':partdiag,'assembly_diagnostics':adiag,
        'output_hashes':{p.name:sha(p) for p in out.iterdir() if p.is_file()}}
def notice(out):
    (out/'NOTICE.txt').write_text("Derived Tanmatsu selected mechanical research files. CERN-OHL-P-2.0. Copyright 2024-2025 Nicolai Electronics; Copyright 2024-2025 Ytec Engineering; Copyright 2025 Jelle Haandrikman. Source https://github.com/Nicolai-Electronics/tanmatsu-mechanical/tree/"+COMMIT+" and release-6. Modified 2026-12-27 by EngiLoom research: speaker adapter recessed floor 0.6 to 0.8 mm, selected two-body assembly and derived inventory/section, not manufacturing approval. See included license; no warranty.\n")
    (out/'LICENSE-CERN-OHL-P-2.0').write_bytes((ROOT/'LICENSE-CERN-OHL-P-2.0').read_bytes())
def main():
    a=argparse.ArgumentParser();a.add_argument('verb',choices=['execute','verify','diagnose-three']);a.add_argument('--inputs',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--request',type=Path,default=ROOT/'contract.json');n=a.parse_args()
    start=time.perf_counter();cpu=time.process_time();r={'status':'INCOMPLETE','accepted_artifact':False,'limitations':REQ['not_claimed'],'paid_api_calls':0,'charge_estimate':None};pre=None
    try:
        require(json.loads(n.request.read_text())==REQ,'contract or explicit authorized scope not supported')
        r['environment']=mounts();pre={k:sha(n.inputs/k) for k in PINS};src=sources(n.inputs)
        world,local,placements,props,diag=src
        if n.verb=='diagnose-three':
            require(not n.out.exists(),'existing output')
            n.out.mkdir();s,_=add_material(local['speaker_adapter'])
            parts={'case':world['case'].translate(tuple(-x for x in placements['case'])),'spacer':local['spacer'],'speaker_adapter':s}
            make_assembly(parts,placements,n.out/'three.step');a3=cq.Assembly.load(str(n.out/'three.step'));old=world['case'];new=a3.objects['case'].shapes[0].located(a3.objects['case'].loc)
            m0,m1=metric(old),metric(new);r.update(status='INCOMPLETE',reason='three-body roundtrip not accepted; compare actual case',case_original=m0,case_roundtrip=m1,case_equal=same(m0,m1),
                boolean_cut_observation={'source_minus_output_mm3':old.cut(new).Volume(),'output_minus_source_mm3':new.cut(old).Volume()},experimental_sha256=sha(n.out/'three.step'))
        elif n.verb=='verify':
            r.update(verify(n.inputs,n.out,src));r['accepted_artifact']=r['status']=='PASS'
        else:
            require(not n.out.exists(),'existing output')
            with tempfile.TemporaryDirectory(dir=n.out.parent,prefix='tanmatsu-stage-') as tmp:
                stage=Path(tmp)/'package';stage.mkdir();s,_=add_material(local['speaker_adapter'])
                write_part(s,stage/'speaker_adapter.step')
                make_assembly({'spacer':local['spacer'],'speaker_adapter':s},placements,stage/'assembly.step')
                write_dxf(s,stage/'section.dxf',.8)
                write_bom(inventory(n.inputs,stage/'speaker_adapter.step',placements),stage/'inventory.csv');notice(stage)
                r.update(verify(n.inputs,stage,src));require({k:sha(n.inputs/k) for k in PINS}==pre,'source changed')
                if r['status']=='PASS':stage.rename(n.out);r['accepted_artifact']=True
    except Exception as e:r.update(status='INCOMPLETE',reason=type(e).__name__+': '+str(e),accepted_artifact=False)
    finally:
        r['input_hashes']=pre;r['source_unchanged']=pre is not None and all(sha(n.inputs/k)==h for k,h in pre.items())
        r['wall_s']=round(time.perf_counter()-start,6);r['cpu_s']=round(time.process_time()-cpu,6)
    print(json.dumps(r,indent=2));return {'PASS':0,'FAIL':2,'INCOMPLETE':3}[r['status']]
if __name__=='__main__':sys.exit(main())
