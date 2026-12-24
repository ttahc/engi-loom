import os,sys,json,traceback
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad-python3/lib')
sys.path.append('/usr/share/freecad/Ext')
sys.path.extend(str(p) for p in sorted(Path('/usr/share/freecad/Mod').iterdir()) if p.is_dir())
import FreeCAD as A,Part,Import
mode=sys.argv[1]; src=str(Path(sys.argv[2]).resolve()); out=str(Path(sys.argv[3]).resolve())
doc=A.newDocument('Retry')
g='User parameter:BaseApp/Preferences/EngiLoomRetry'
p=A.ParamGet(g); p.SetBool('dxfUseDraftVisGroups',mode!='no_layers' and mode!='single_shapes')
p.SetBool('groupLayers',mode!='single_shapes');p.SetBool('dxfCreatePart',True)
p.SetBool('dxfGetOriginalColors',True)
p.SetBool('dxftext',True)
result={'mode':mode,'gui_up':bool(A.GuiUp),'version':list(A.Version()),'import_status':'error'}
try:
 if mode=='original': Import.readDXF(src,doc.Name,False)
 else: Import.readDXF(src,doc.Name,False,g)
 result['import_status']='ok';doc.recompute()
except Exception as e: result['exception']=str(e);traceback.print_exc()
objects=[]
for o in doc.Objects:
 d={'name':o.Name,'label':o.Label,'type':o.TypeId}
 if hasattr(o,'Shape'):
  d['edges']=[]
  for e in o.Shape.Edges:
   c=e.Curve
   x={'curve':str(type(c))}
   if hasattr(c,'Radius') and hasattr(c,'Center'):x.update({'radius':c.Radius,'center':[c.Center.x,c.Center.y,c.Center.z]})
   else:x['vertices']=[[v.Point.x,v.Point.y,v.Point.z] for v in e.Vertexes]
   d['edges'].append(x)
 objects.append(d)
result['objects']=objects
if result['import_status']=='ok':
 objs=[o for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull()]
 result['shape_count']=len(objs)
 hits=[o for o in objs if len(o.Shape.Edges)==1 and hasattr(o.Shape.Edges[0].Curve,'Radius') and abs(o.Shape.Edges[0].Curve.Radius-3)<1e-8 and abs(o.Shape.Edges[0].Curve.Center.x-10)<1e-8 and abs(o.Shape.Edges[0].Curve.Center.y-10)<1e-8]
 result['target_count']=len(hits)
 if len(hits)==1:
  hits[0].Shape=Part.makeCircle(4,A.Vector(10,10,0));doc.recompute()
  try:
   Import.writeDXFObject(objs,out+'.dxf',14,False)
   result['export_status']='ok' if Path(out+'.dxf').exists() else 'missing'
  except Exception as e:result['export_status']='error';result['export_exception']=str(e)
Path(out+'.json').write_text(json.dumps(result,indent=2)+'\n')
try:A.closeDocument(doc.Name)
except:pass
print(json.dumps(result,indent=2))
