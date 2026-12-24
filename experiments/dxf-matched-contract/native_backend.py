"""Optional FreeCAD 1.0 native backend: whole document and isolated circle."""
import argparse, json, sys, os, traceback
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["whole","circle"])
    p.add_argument("--output",required=True)
    p.add_argument("--receipt",required=True)
    p.add_argument("--input")
    p.add_argument("--x",type=float,default=10)
    p.add_argument("--y",type=float,default=10)
    p.add_argument("--old-radius",type=float,default=3)
    p.add_argument("--radius",type=float,default=4)
    a=p.parse_args()
    receipt={"mode":a.mode,"status":"error"}
    doc=None
    try:
        lib=Path(os.environ.get("FREECAD_LIB","/usr/lib/freecad-python3/lib"))
        resources=Path(os.environ.get("FREECAD_RESOURCES","/usr/share/freecad"))
        sys.path.insert(0,str(lib))
        sys.path.append(str(resources/"Ext"))
        sys.path.extend(str(p) for p in sorted((resources/"Mod").iterdir()) if p.is_dir())
        import FreeCAD as App, Part, Import
        receipt["version"]=list(App.Version())
        receipt["gui_up"]=bool(App.GuiUp)
        if a.mode=="whole":
            doc=App.newDocument("Pilot")
            try: Import.readDXF(str(Path(a.input).resolve()),doc.Name,False)
            except Exception as e:
                receipt["stage"]="native_import"
                receipt["partial_objects"]=[{"name":x.Name,"type":x.TypeId} for x in doc.Objects]
                raise
            doc.recompute()
            candidates=[]
            for o in doc.Objects:
                if not hasattr(o,"Shape") or len(o.Shape.Edges)!=1: continue
                c=o.Shape.Edges[0].Curve
                if hasattr(c,"Radius") and hasattr(c,"Center"):
                    if abs(c.Center.x-a.x)<1e-8 and abs(c.Center.y-a.y)<1e-8 and abs(c.Radius-a.old_radius)<1e-8:
                        candidates.append(o)
            if len(candidates)!=1: raise RuntimeError("native target not uniquely identified")
            o=candidates[0]
            o.Shape=Part.makeCircle(a.radius,App.Vector(a.x,a.y,0))
            doc.recompute()
            objs=[x for x in doc.Objects if hasattr(x,"Shape") and not x.Shape.isNull()]
            Import.writeDXFObject(objs,str(Path(a.output).resolve()),14,False)
        else:
            edge=Part.makeCircle(a.radius,App.Vector(a.x,a.y,0))
            receipt["native_curve"]={"radius":edge.Curve.Radius,"center":[edge.Curve.Center.x,edge.Curve.Center.y,edge.Curve.Center.z],"length":edge.Length}
            Import.writeDXFShape([edge],str(Path(a.output).resolve()),14,False)
        if not Path(a.output).is_file(): raise RuntimeError("native output missing")
        receipt["status"]="ok"
    except Exception as e:
        receipt["error_type"]=type(e).__name__
        receipt["error"]=str(e)
        traceback.print_exc()
    finally:
        if doc is not None:
            try: App.closeDocument(doc.Name)
            except Exception: pass
        Path(a.receipt).write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    return 0 if receipt["status"]=="ok" else 2
if __name__=="__main__":raise SystemExit(main())
