"""Reproduce a synthetic STEP assembly placement edit and scoped acceptance controls."""
import argparse,hashlib,json,os,platform,subprocess,time
from pathlib import Path
import cadquery as cq
import OCP
from step_graph import Graph, near, mul, require, I

HERE=Path(__file__).resolve().parent
SROT=((0.,-1.,0.),(1.,0.,0.),(0.,0.,1.))
R0=I[0]

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def assembly(b=10,c=None,split=False,world_wrong=False):
    shape=cq.Workplane("XY").box(10,4,2,centered=(False,False,False))
    root=cq.Assembly(name="ROOT"); sub=cq.Assembly(name="S")
    root.add(shape,name="A")
    sub.add(shape.val().copy() if split else shape,name="B",loc=cq.Location(cq.Vector(b,-3 if world_wrong else 0,0)))
    if c is not None: sub.add(shape,name="C",loc=cq.Location(cq.Vector(c,0,0)))
    root.add(sub,name="S",loc=cq.Location(cq.Vector(40,10,0),cq.Vector(0,0,1),90))
    return root

def expected(b,c=None):
    a={"ROOT/A":dict(center=(5,2,1),bounds=(0,0,0,10,4,2),origin=(0,0,0),rotation=R0)}
    for k,x in [('B',b),('C',c)]:
        if x is not None: a['ROOT/S/'+k]=dict(center=(38,15+x,1),bounds=(36,10+x,0,40,20+x,2),origin=(40,10+x,0),rotation=SROT)
    return a

def assess(p,b=13,c=None,freecad_python="/usr/bin/python3"):
    exp=expected(b,c)
    result={"sha256":digest(p),"bytes":p.stat().st_size}
    geometry=json.loads(subprocess.check_output([freecad_python,str(HERE/'measure_freecad.py'),str(p)],text=True))
    result["geometry"]=geometry
    solids=geometry["solids"]
    # Independently check the unordered physical geometry; this does not establish identity.
    remaining=list(solids)
    for v in exp.values():
        hits=[s for s in remaining if near(s["center"],v["center"]) and near(s["bounds"],v["bounds"]) and abs(s["volume"]-80)<1e-6 and s["valid"]]
        if len(hits)==1: remaining.remove(hits[0])
    geom=len(remaining)==0 and len(solids)==len(exp) and abs(geometry["total"]-80*len(exp))<1e-6
    result["checks"]={"geometry":geom}
    try:
        graph=Graph(p.read_text())
        rows=graph.leaves()
        paths={k for k,_,_,_ in rows}
        names_available=all(auth for _,_,_,auth in rows)
        depth_match=sorted(k.count("/") for k in paths)==sorted(k.count("/") for k in exp)
        structure=(paths==set(exp) and len(rows)==len(exp)) if names_available else (None if depth_match else False)
        # Use IDs only inside a single file as definition equality, never compare across files.
        unique=len({i for _,i,_,_ in rows})
        sharing=unique==1 and len(rows)==len(exp)
        qty=len(rows)==len(exp)
        binding=(structure and all(near(t[1],exp[k]['origin']) and all(near(a,b) for a,b in zip(t[0],exp[k]['rotation'])) for k,_,t,_ in rows)) if names_available else None
        result["graph"]={"leaves":[dict(path=k,definition_entity=i,origin=t[1],rotation=t[0],authored_leaf_name=auth) for k,i,t,auth in rows],"unique_leaf_definitions":unique,"leaf_quantity":len(rows)}
        result["checks"].update(structure=structure,sharing=sharing,bom_quantity=qty,occurrence_placement=binding)
    except (ValueError,KeyError,IndexError) as e:
        # Unsupported structure is incomplete, not proof of a wrong artifact.
        result["graph_error"]=str(e)
        result["checks"].update(structure=None,sharing=None,bom_quantity=None,occurrence_placement=None)
    values=result["checks"].values()
    result["status"]="FAIL" if False in values else "INCOMPLETE" if None in values else "PASS"
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    ap.add_argument("--freecad-python",default="/usr/bin/python3")
    args=ap.parse_args(); out=args.output.resolve(); out.mkdir(parents=True,exist_ok=False)
    cases={}; elapsed={}
    def record(name,fn,b=13,c=None):
        p=out/(name+'.step'); t=time.monotonic(); fn(p)
        elapsed[name]=round(time.monotonic()-t,6)
        cases[name]=assess(p,b,c,args.freecad_python)
        print(name,cases[name]["status"],cases[name]["checks"],flush=True)
    record("base",lambda p:assembly().export(str(p)),b=10)
    base=out/"base.step"; original=digest(base)
    def direct(p):
        s,point=Graph(base.read_text()).patch_b()
        p.write_text(s)
        diff=[(a,b) for a,b in zip(base.read_text().splitlines(),s.splitlines()) if a!=b]
        require(len(diff)==1 and diff[0][0].startswith("#"+str(point)+" = CARTESIAN_POINT"),"unexpected direct diff")
    record("direct",direct)
    def api(p):
        a=cq.Assembly.load(str(base))
        require("S/B" in a.objects and near(a.objects["S/B"].loc.toTuple()[0],(10,0,0)),"wrong initial occurrence")
        a.objects["S/B"].loc=cq.Location(cq.Vector(13,0,0))
        a.export(str(p))
    record("api",api)
    record("flat",lambda p:cq.exporters.export(assembly(13).toCompound(),str(p)))
    record("split_definition",lambda p:assembly(13,split=True).export(str(p)))
    record("wrong_world",lambda p:assembly(10,world_wrong=True).export(str(p)))
    record("extended",lambda p:assembly(13,27).export(str(p)),c=27)
    record("swapped_identity",lambda p:assembly(27,13).export(str(p)),c=27)
    assertions={}
    for n in ["base","direct","api","extended"]: assertions[n+"_pass"]=cases[n]["status"]=="PASS"
    def checks(n,**v):
        return all(cases[n]["checks"].get(k)==x for k,x in v.items())
    assertions["flatten_geometry_not_structure"]=checks("flat",geometry=True,structure=False,sharing=False,bom_quantity=True,occurrence_placement=None)
    assertions["split_sharing_only"]=checks("split_definition",geometry=True,structure=True,sharing=False,bom_quantity=True,occurrence_placement=True)
    assertions["wrong_world_detected"]=checks("wrong_world",geometry=False,structure=True,sharing=True,bom_quantity=True,occurrence_placement=False)
    assertions["swap_identity_only"]=checks("swapped_identity",geometry=True,structure=True,sharing=True,bom_quantity=True,occurrence_placement=False)
    assertions["source_untouched"]=digest(base)==original
    report=dict(python=platform.python_version(),cadquery=cq.__version__,ocp=OCP.__version__,schema="AP214 AUTOMOTIVE_DESIGN",cases=cases,assertions=assertions,production_seconds=elapsed,limits="synthetic fixture, no CAD history, no generic schema validation or performance benchmark")
    (out/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print("assertions",sum(assertions.values()),"/",len(assertions))
    require(all(assertions.values()),"one or more acceptance controls failed")
if __name__=="__main__":main()
