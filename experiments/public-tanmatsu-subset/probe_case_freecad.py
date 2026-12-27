"""Separate native FreeCAD cached BRep roundtrip; no FCStd opening or script execution."""
import argparse,hashlib,json,sys,tempfile,time,zipfile
from pathlib import Path
sys.path.append('/usr/lib/freecad-python3/lib')
import FreeCAD as App,Part
a=argparse.ArgumentParser();a.add_argument('--source',type=Path,required=True);n=a.parse_args()
assert hashlib.sha256(n.source.read_bytes()).hexdigest()=='0adaae78834c6298c1e16d8a454e0749c167caf44557b1ddd3e03527712b34df'
t=time.perf_counter()
with zipfile.ZipFile(n.source) as z,tempfile.TemporaryDirectory() as tdir:
 p=Path(tdir);(p/'case.brep').write_bytes(z.read('Body001.Shape.brp'))
 s=Part.Shape();s.read(str(p/'case.brep'));s.exportStep(str(p/'case.step'));r=Part.read(str(p/'case.step'))
 print(json.dumps({'version':list(App.Version()),'occt':Part.OCC_VERSION,'source_valid':s.isValid(),'source_volume_mm3':s.Volume,'output_valid':r.isValid(),'output_volume_mm3':r.Volume,'source_sha256':hashlib.sha256(n.source.read_bytes()).hexdigest(),'output_step_sha256':hashlib.sha256((p/'case.step').read_bytes()).hexdigest(),'wall_s':time.perf_counter()-t,'status':'INCOMPLETE' if not r.isValid() or abs(s.Volume-r.Volume)>.001 else 'PASS'},indent=2))
