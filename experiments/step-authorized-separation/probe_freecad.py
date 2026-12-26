"""Diagnostic on the fixed synthetic STEP, native FreeCAD import/edit/export."""
import json,sys
sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as App,Import
src,dst=sys.argv[1:]
r={'version':list(App.Version()),'gui_up':bool(App.GuiUp),'stage':'load'}
def vec(v):return [v.x,v.y,v.z]
def row(o):
    return {'name':o.Name,'label':o.Label,'type':o.TypeId,'group':[x.Name for x in getattr(o,'Group',[])],
            'linked':getattr(getattr(o,'LinkedObject',None),'Name',None),
            'placement_mm':vec(o.Placement.Base) if hasattr(o,'Placement') else None}
doc=App.newDocument('SyntheticSeparation')
try:
    Import.insert(src,doc.Name)
    r['imported_objects']=[row(o) for o in doc.Objects if o.TypeId in ('App::Part','Part::Feature','App::Link')]
    r['stage']='diagnostic_fixed_fixture_edit'
    # The original occurrence author names S1/S2 and B are not retained in this
    # configuration. Geometry-based choice is only a diagnostic on the explicitly
    # known synthetic fixture; it is NOT an acceptable general identity resolver.
    root=doc.getObject('ROOT')
    assert root is not None and root.TypeId=='App::Part'
    candidates=[o for o in root.Group if o.TypeId=='App::Part' and vec(o.Placement.Base)==[40,10,0]]
    assert len(candidates)==1 and len(candidates[0].Group)==1
    b=candidates[0].Group[0]
    assert b.TypeId=='Part::Feature' and vec(b.Placement.Base)==[10,0,0]
    p=b.Placement;p.Base=App.Vector(13,0,0);b.Placement=p
    doc.recompute()
    r['edited_internal_object']=row(b)
    r['stage']='export'
    Import.export([root],dst)
    r['stage']='exported'
except Exception as e:
    r['error_type']=type(e).__name__;r['reason']=str(e)
finally:
    App.closeDocument(doc.Name)
print(json.dumps(r))
