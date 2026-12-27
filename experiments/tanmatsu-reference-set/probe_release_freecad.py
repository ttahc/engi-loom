"""Read-only official release STEP in available FreeCAD, no export."""
import argparse,hashlib,json,sys,time
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('--case',type=Path,required=True);n=a.parse_args()
h=hashlib.sha256(n.case.read_bytes()).hexdigest();assert h=='5efdf8292146aa8eaea10ac5a91289a21d3ba5f1f5cd8ddd4adb2a8e042a534f'
sys.path.append('/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
t=time.perf_counter();s=Part.read(str(n.case));b=s.BoundBox
print(json.dumps({'source_sha256':h,'version':list(App.Version()),'occt':Part.OCC_VERSION,'valid':s.isValid(),'solids':len(s.Solids),'volume_mm3':s.Volume,'local_bbox_mm':[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax],'source_unchanged':hashlib.sha256(n.case.read_bytes()).hexdigest()==h,'wall_s':time.perf_counter()-t},indent=2))
