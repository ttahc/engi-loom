"""Reproducible, isolated EngiLoom DXF matched-contract pilot.
Requires ezdxf and optionally a documented FreeCAD Python/lib environment.
No GUI, real concurrency, or general-purpose DXF preservation is claimed.
"""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, time
from pathlib import Path
import ezdxf

P=(10.,10.)
OTHER=((50.,10.),(50.,30.),(10.,30.))
OUTLINE=(((0.,0.),(60.,0.)),((60.,0.),(60.,40.)),((60.,40.),(0.,40.)),((0.,40.),(0.,0.)))
LAYERS={"OUTLINE":7,"HOLES":3,"TITLE":2,"NOTES":4}
TOL=1e-8
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def xy(v):return (round(float(v[0]),8),round(float(v[1]),8),round(float(v[2]),8))
def num(v):return round(float(v),8)
def mkfile(path, r=3):
    d=ezdxf.new("R2000");d.units=4
    for l,c in LAYERS.items():d.layers.new(l,dxfattribs={"color":c})
    m=d.modelspace()
    for a,b in OUTLINE:m.add_line(a,b,dxfattribs={"layer":"OUTLINE"})
    for x,y in (P,*OTHER):m.add_circle((x,y),r if (x,y)==P else 3,dxfattribs={"layer":"HOLES"})
    b=d.blocks.new("TITLEBOX");b.add_line((0,0),(15,0));b.add_attdef("NAME",(1,1),height=2)
    m.add_blockref("TITLEBOX",(0,-10),dxfattribs={"layer":"TITLE"}).add_auto_attribs({"NAME":"SYNTHETIC"})
    d.saveas(path)
def target(d):
    found=[e for e in d.modelspace().query("CIRCLE") if e.dxf.layer=="HOLES" and xy(e.dxf.center)==(*P,0.)]
    if len(found)!=1:raise ValueError("target identity ambiguous or absent")
    return found[0]
def set_hole(d,r):
    t=target(d)
    if abs(t.dxf.radius-3)>TOL:raise ValueError("target precondition failed")
    t.dxf.radius=r
def note(d):d.modelspace().add_text("UNRELATED_NOTE",dxfattribs={"layer":"NOTES","insert":(22,-5),"height":2})
def ent(e):
    k=e.dxftype();l=e.dxf.layer
    if k=="LINE":return (k,l,xy(e.dxf.start),xy(e.dxf.end))
    if k=="CIRCLE":return (k,l,xy(e.dxf.center),num(e.dxf.radius))
    if k=="INSERT":return (k,l,e.dxf.name,xy(e.dxf.insert),num(e.dxf.xscale),num(e.dxf.yscale),num(e.dxf.zscale),num(e.dxf.rotation),tuple(sorted((a.dxf.tag,a.dxf.text,xy(a.dxf.insert),num(a.dxf.height)) for a in e.attribs)))
    if k=="ATTDEF":return (k,l,e.dxf.tag,e.dxf.text,xy(e.dxf.insert),num(e.dxf.height))
    if k=="TEXT":return (k,l,e.dxf.text,xy(e.dxf.insert),num(e.dxf.height))
    return ("UNSUPPORTED",k,l)
def ordered(v):return sorted(v,key=repr)
def expected(r,with_note=False):
    model=[("LINE","OUTLINE",(*a,0.),(*b,0.)) for a,b in OUTLINE]
    model += [("CIRCLE","HOLES",(*p,0.),r if p==P else 3.) for p in (P,*OTHER)]
    model += [("INSERT","TITLE","TITLEBOX",(0.,-10.,0.),1.,1.,1.,0.,(("NAME","SYNTHETIC",(1.,-9.,0.),2.),))]
    if with_note:model += [("TEXT","NOTES","UNRELATED_NOTE",(22.,-5.,0.),2.)]
    block=[("LINE","0",(0.,0.,0.),(15.,0.,0.)),("ATTDEF","0","NAME","",(1.,1.,0.),2.)]
    return {"units":4,"model":ordered(model),"block":ordered(block),"layers":LAYERS}
def inspect(path):
    d=ezdxf.readfile(path)
    audit=d.audit()
    if audit.errors or audit.fixes:raise ValueError(f"DXF audit: {len(audit.errors)} errors, {len(audit.fixes)} fixes")
    return {"units":d.units,"model":ordered(ent(e) for e in d.modelspace()),
      "block":ordered(ent(e) for e in d.blocks["TITLEBOX"]) if "TITLEBOX" in d.blocks else [],
      "layers":{l.name if hasattr(l,"name") else l.dxf.name:l.dxf.color for l in d.layers if l.dxf.name in LAYERS}}
def gate(path,r=4.,with_note=False):
    try:
        got=inspect(path); want=expected(r,with_note)
        bad=[k for k in want if got[k]!=want[k]]
        return {"pass":not bad,"mismatch":bad,"observed":got}
    except Exception as e:return {"pass":False,"mismatch":["read_or_audit"],"error":str(e)}
def mutate(src,dst,fn):
    d=ezdxf.readfile(src);fn(d);d.saveas(dst)
def native(mode,root,src=None):
    output=root/(mode+"-native.dxf"); receipt=root/(mode+"-receipt.json")
    command=[os.environ.get("FREECAD_PYTHON","/usr/bin/python3"),str(Path(__file__).with_name("native_backend.py").resolve()),mode,"--output",str(output),"--receipt",str(receipt)]
    if src:command+=["--input",str(src)]
    home=root/"freecad-home";home.mkdir(exist_ok=True)
    env={**os.environ,"HOME":str(home),"XDG_CONFIG_HOME":str(home/"config"),"XDG_CACHE_HOME":str(home/"cache"),"QT_QPA_PLATFORM":"offscreen"}
    start=time.perf_counter()
    try:
        proc=subprocess.run(command,env=env,capture_output=True,text=True,timeout=60)
        info=json.loads(receipt.read_text()) if receipt.exists() else {"status":"error","error":"missing native receipt"}
        info.update({"returncode":proc.returncode,"elapsed_s":round(time.perf_counter()-start,6),"stderr":proc.stderr[-3000:],"stdout":proc.stdout[-1000:]})
    except (OSError,subprocess.TimeoutExpired) as e:info={"status":"unavailable","error":str(e)}
    return output,info
def apply_native(d,partfile):
    # A narrow typed bridge: read back the single native CIRCLE before
    # applying its radius to the originally identified DXF entity.
    n=ezdxf.readfile(partfile);es=list(n.modelspace())
    if n.units!=4 or len(es)!=1 or es[0].dxftype()!="CIRCLE":raise ValueError("native payload contract")
    e=es[0]
    if xy(e.dxf.center)!=(*P,0.) or abs(e.dxf.radius-4)>TOL:raise ValueError("native geometry mismatch")
    set_hole(d,float(e.dxf.radius))
def guarded_publish(stage,current,loaded_revision):
    # Sequential demonstration ONLY. Not an atomic compare-and-swap.
    if digest(current)!=loaded_revision:return "CONFLICT"
    if not gate(stage)["pass"]:return "REJECT_INVALID"
    shutil.copyfile(stage,current);return "PUBLISHED"
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(a.out).resolve()
    root.mkdir(parents=True,exist_ok=False)
    base=root/"base.dxf";mkfile(base);base_hash=digest(base)
    result={"python":sys.version.split()[0],"platform":platform.platform(),"ezdxf":ezdxf.__version__,"cases":{},"scope":"sequential synthetic DXF, no concurrency, no GUI"}
    c=result["cases"]
    c["base_control"]=gate(base,3)
    positive=root/"positive.dxf";mkfile(positive,4);c["independent_positive"]=gate(positive)
    direct=root/"direct.dxf";t=time.perf_counter();mutate(base,direct,lambda d:set_hole(d,4));c["direct"]={**gate(direct),"elapsed_s":round(time.perf_counter()-t,6)}
    whole,w=native("whole",root,base);c["native_whole"]={"receipt":w,"gate":gate(whole) if whole.exists() else None}
    part,h=native("circle",root);c["native_circle"]={"receipt":h}
    hybrid=root/"hybrid.dxf"
    if h["status"]=="ok":
      t=time.perf_counter();mutate(base,hybrid,lambda d:apply_native(d,part));c["hybrid"]={**gate(hybrid),"merge_elapsed_s":round(time.perf_counter()-t,6)}
    else:c["hybrid"]={"pass":False,"status":"UNAVAILABLE"}
    def wronghole(d):next(e for e in d.modelspace().query("CIRCLE") if xy(e.dxf.center)==(*OTHER[0],0.)).dxf.radius=4
    def move(d):target(d).dxf.center=(11,10,0)
    def deleteblock(d):d.modelspace().delete_entity(next(iter(d.modelspace().query("INSERT"))))
    def attr(d):next(iter(d.modelspace().query("INSERT"))).attribs[0].dxf.text="WRONG"
    def units(d):d.units=1
    for name,fn in [("wrong_hole",wronghole),("moved_center",move),("deleted_title",deleteblock),("wrong_attribute",attr),("wrong_units",units),("unrequested_note",note)]:
        # Start from the valid direct output to expose single independent
        # unintended mutations rather than score only an unchanged target.
        f=root/(name+".dxf");mutate(direct,f,fn);c[name]=gate(f)
    c["unchanged_target_negative"]=gate(base)
    stage=hybrid if hybrid.exists() and c["hybrid"]["pass"] else direct
    current=root/"current.dxf";shutil.copyfile(base,current)
    loadrev=digest(current);mutate(current,root/"fresh-note.dxf",note);shutil.copyfile(root/"fresh-note.dxf",current)
    note_hash=digest(current)
    blind=root/"blind-overwrite.dxf";shutil.copyfile(current,blind);shutil.copyfile(stage,blind)
    c["blind_stale_overwrite"]={"note_preserved":gate(blind,4,True)["pass"],"hole_only":gate(blind)["pass"]}
    c["guarded_stale"]={"status":guarded_publish(stage,current,loadrev),"current_intact":digest(current)==note_hash}
    rebased=root/"rebased.dxf"
    if h["status"]=="ok":mutate(current,rebased,lambda d:apply_native(d,part))
    else:mutate(current,rebased,lambda d:set_hole(d,4))
    c["explicit_replay"]=gate(rebased,4,True)
    conflict=root/"other-target-edit.dxf";mutate(base,conflict,lambda d:set_hole(d,5))
    before=digest(conflict)
    try:mutate(conflict,root/"conflicting-replay.dxf",lambda d:set_hole(d,4));status="UNEXPECTED_WRITE"
    except ValueError:status="TARGET_CONFLICT"
    c["same_target_conflict"]={"status":status,"input_intact":digest(conflict)==before,"no_output":not (root/"conflicting-replay.dxf").exists()}
    c["base_unchanged"]={"pass":digest(base)==base_hash,"sha256":base_hash}
    negatives=["wrong_hole","moved_center","deleted_title","wrong_attribute","wrong_units","unrequested_note","unchanged_target_negative"]
    assertions={"fixture_valid":c["base_control"]["pass"],"positive":c["independent_positive"]["pass"],"direct":c["direct"]["pass"],
                "negative_controls":all(not c[k]["pass"] for k in negatives),
                "blind_loss_detected":not c["blind_stale_overwrite"]["note_preserved"] and c["blind_stale_overwrite"]["hole_only"],
                "stale_refused":c["guarded_stale"]["status"]=="CONFLICT" and c["guarded_stale"]["current_intact"],
                "replay":c["explicit_replay"]["pass"],"target_conflict":c["same_target_conflict"]["status"]=="TARGET_CONFLICT" and c["same_target_conflict"]["input_intact"] and c["same_target_conflict"]["no_output"],
                "source_unchanged":c["base_unchanged"]["pass"]}
    if h["status"]=="ok":assertions["hybrid"]=c["hybrid"]["pass"]
    result["assertions"]=assertions
    result["artefact_sha256"]={f.name:digest(f) for f in sorted(root.glob("*.dxf"))}
    (root/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"assertions":assertions,"native_whole":w,"native_circle":h},indent=2))
    return 0 if all(assertions.values()) else 1
if __name__=="__main__":raise SystemExit(main())
