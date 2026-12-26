"""Separate FreeCAD process, native geometry readback; not a separate kernel family."""
import json,sys
sys.path.append('/usr/lib/freecad-python3/lib')
import FreeCAD,Part
shape=Part.read(sys.argv[1])
def p(v): return [v.x,v.y,v.z]
rows=[]
for solid in shape.Solids:
    b=solid.BoundBox
    rows.append(dict(center=p(solid.CenterOfMass),bounds=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax],volume=solid.Volume,valid=solid.isValid()))
print(json.dumps(dict(freecad=FreeCAD.Version(),occt=Part.OCC_VERSION,total=shape.Volume,solids=rows)))
