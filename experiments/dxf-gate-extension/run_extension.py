"""Scoped additive DXF acceptance probe for the synthetic matched-contract fixture.
Run beside the pinned original run_pilot.py (as pinned_run_pilot.py), with ezdxf 1.4.5.
Three earlier-run artifact sets; no edits to original scripts/files. Independent
ASCII tag reading and analytic transforms for only the three new conditions.
This is not a general-purpose DXF parser or complete semantic verifier.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import ezdxf
import pinned_run_pilot as old

PINNED_BLOB = "fa8bef4844b54b6800818a278266c37fe979e1e0"
TOL = 1e-8

def tags(path):
    raw = path.read_bytes().decode("latin-1").splitlines()
    if len(raw) % 2:
        raise ValueError("odd ASCII DXF line count")
    return [(int(raw[i].strip()), raw[i+1].strip()) for i in range(0, len(raw), 2)]

def section(t, name):
    starts = [i+2 for i in range(len(t)-1)
              if t[i:i+2] == [(0,"SECTION"), (2,name)]]
    if len(starts) != 1:
        raise ValueError(f"expected one {name} section")
    i = starts[0]
    j = t.index((0,"ENDSEC"), i)
    return t[i:j]

def records(t):
    out = []
    for tag in t:
        if tag[0] == 0:
            out.append([tag])
        elif out:
            out[-1].append(tag)
    return out

def values(record, code):
    return [v for c,v in record if c == code]

def val(record, code, default=None):
    v = values(record, code)
    if len(v)>1:
        raise ValueError(f"duplicated group {code}")
    if v:
        return v[0]
    if default is not None:
        return default
    raise ValueError(f"missing group {code}")

def xyz(r, code, default=(0,0,0)):
    return tuple(float(val(r,code+10*i,str(default[i]))) for i in range(3))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit(v):
    mag=math.sqrt(sum(x*x for x in v))
    if mag <= TOL: raise ValueError("zero vector")
    return tuple(x/mag for x in v)

def vclose(a,b):
    return len(a)==len(b) and all(abs(x-y)<=TOL for x,y in zip(a,b))

def ocs_to_wcs(p,n):
    # Autodesk arbitrary-axis algorithm: no ezdxf geometry code in this reader.
    n=unit(n)
    ref=(0.,1.,0.) if abs(n[0])<1/64 and abs(n[1])<1/64 else (0.,0.,1.)
    x=unit(cross(ref,n))
    y=cross(n,x)
    return tuple(p[0]*x[i]+p[1]*y[i]+p[2]*n[i] for i in range(3))

def extra(path):
    try:
        t=tags(path)
        hdr=section(t,"HEADER")
        i=hdr.index((9,"$ACADVER"))
        version=val(hdr[i+1:i+2],1)
        er=records(section(t,"ENTITIES"))
        circles=[]
        for r in er:
            if r[0] == (0,"CIRCLE"):
                p=xyz(r,10); n=unit(xyz(r,210,(0,0,1))); w=ocs_to_wcs(p,n)
                circles.append({"ocs":p,"normal":n,"wcs":w})
        expected=[(10.,10.,0.),(50.,10.,0.),(50.,30.,0.),(10.,30.,0.)]
        circle_ok=(len(circles)==4 and all(
            any(vclose(c["wcs"],p) and vclose(c["normal"],(0,0,1)) for c in circles)
            for p in expected))
        # Compute the one fixture line's placement independently of ezdxf.
        block=None; in_title=False; lines=[]
        for r in records(section(t,"BLOCKS")):
            if r[0] == (0,"BLOCK"):
                in_title=val(r,2)=="TITLEBOX"
                if in_title:
                    if block is not None: raise ValueError("duplicate TITLEBOX")
                    block=xyz(r,10)
            elif r[0] == (0,"ENDBLK"):
                in_title=False
            elif in_title and r[0] == (0,"LINE"):
                lines.append((xyz(r,10),xyz(r,11)))
        inserts=[r for r in er if r[0]==(0,"INSERT") and val(r,2)=="TITLEBOX"]
        if block is None or len(lines)!=1 or len(inserts)!=1: raise ValueError("fixture structure")
        ins=inserts[0]; pos=xyz(ins,10)
        scale=tuple(float(val(ins,k,"1")) for k in (41,42,43))
        angle=math.radians(float(val(ins,50,"0")))
        n=unit(xyz(ins,210,(0,0,1)))
        def transform(p):
            x,y,z=[(p[k]-block[k])*scale[k] for k in range(3)]
            v=(x*math.cos(angle)-y*math.sin(angle)+pos[0],
               x*math.sin(angle)+y*math.cos(angle)+pos[1],z+pos[2])
            return ocs_to_wcs(v,n)
        ends=[transform(p) for p in lines[0]]
        title_ok=(vclose(ends[0],(0,-10,0)) and vclose(ends[1],(15,-10,0))
                  and vclose(block,(0,0,0)))
        checks={"version":version=="AC1015","circle_wcs_and_normal":circle_ok,"title_base_and_world_line":title_ok}
        return {"pass":all(checks.values()),"checks":checks,"version":version,"circles":circles,
                "title_base":block,"title_world_line":ends}
    except (ValueError,IndexError,KeyError) as e:
        return {"pass":False,"error":str(e)}

def assess(path,r):
    prior=old.gate(path,r)
    addon=extra(path)
    return {"old_pass":prior["pass"],"old_mismatch":prior["mismatch"],"additive_pass":addon["pass"],
            "combined_pass":prior["pass"] and addon["pass"],"extra":addon,"sha256":old.digest(path)}

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--prior",type=Path,required=True,help="directory containing original run1 .. run3")
    a.add_argument("--out",type=Path,required=True)
    ns=a.parse_args(); ns.out.mkdir(parents=True,exist_ok=False)
    b=Path(old.__file__).read_bytes()
    sha=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    if sha != PINNED_BLOB: raise RuntimeError("original script blob mismatch")
    result={"pinned_blob":sha,"python":sys.version.split()[0],"ezdxf":ezdxf.__version__,
            "runs":[],"scope":"synthetic ASCII DXF; old gate + independent tag-level additive checks only"}
    for i in range(1,4):
        src=ns.prior/f"run{i}"; out=ns.out/f"run{i}";out.mkdir()
        base=src/"base.dxf"; direct=src/"direct.dxf"; hybrid=src/"hybrid.dxf"
        before={p.name:old.digest(p) for p in (base,direct,hybrid)}
        cases={}
        for name,p,r in [("base",base,3),("direct",direct,4),("hybrid",hybrid,4)]:
            cases[name]=assess(p,r)
        mutations={
            "circle_tilt":lambda d:setattr(old.target(d).dxf,"extrusion",(0,1,0)),
            "format_version":lambda d:setattr(d,"dxfversion","AC1024"),
            "block_base":lambda d:setattr(d.blocks["TITLEBOX"].block.dxf,"base_point",(5,0,0)),
        }
        for name,fn in mutations.items():
            p=out/f"{name}.dxf";old.mutate(direct,p,fn);cases[name]=assess(p,4)
        untouched=before=={p.name:old.digest(p) for p in (base,direct,hybrid)}
        expected_false={"circle_tilt":"circle_wcs_and_normal","format_version":"version","block_base":"title_base_and_world_line"}
        assertions={
            "all_positive_combined":all(cases[k]["combined_pass"] for k in ("base","direct","hybrid")),
            "old_gate_misses_three":all(cases[k]["old_pass"] for k in mutations),
            "new_gate_rejects_only_intended_field":all(
                cases[k]["extra"].get("checks") and
                {f for f,p in cases[k]["extra"]["checks"].items() if not p}=={field}
                for k,field in expected_false.items()),
            "original_artifacts_unchanged":untouched
        }
        result["runs"].append({"run":i,"positive_hashes":before,"cases":cases,"assertions":assertions})
    result["summary"]={
        "positive_count":9,"negative_count":9,
        "old_gate_positive_passes":sum(r["cases"][k]["old_pass"] for r in result["runs"] for k in ("base","direct","hybrid")),
        "old_gate_negative_false_accepts":sum(r["cases"][k]["old_pass"] for r in result["runs"] for k in mutations),
        "combined_positive_passes":sum(r["cases"][k]["combined_pass"] for r in result["runs"] for k in ("base","direct","hybrid")),
        "combined_negative_false_accepts":sum(r["cases"][k]["combined_pass"] for r in result["runs"] for k in mutations),
        "all_assertions_pass":all(all(r["assertions"].values()) for r in result["runs"])
    }
    (ns.out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["summary"],indent=2))
    return 0 if result["summary"]["all_assertions_pass"] else 1

if __name__=="__main__":raise SystemExit(main())
