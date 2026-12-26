"""Bounded additive leaf PRODUCT.id acceptance; original AP214 fixtures only."""
import argparse,hashlib,json,platform,re,subprocess,sys
from pathlib import Path
A='ROOT/A';B1='ROOT/S1/B';B2='ROOT/S2/B';TARGET=B1
LEAVES=sorted([A,B1,B2]);BEFORE={'shared':'d7bb3b88a602a6fd655b3d2b5f0baec2da4c8442d6ba7e67572d163c8c5ce7f0','split':'c834f32a96efd1ee445eebe0fa2e7a0ffa67347d8337359dd0b82d7a02015c24','leaf-copy':'e09c4c776cc37469a1488690ecf48045a251f7d99fa2657d3d97e4ac3b1cb279'}
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def near(a,b):return len(a)==len(b) and all(abs(x-y)<1e-6 for x,y in zip(a,b))
def product_snapshot(path):
    """Separate PRODUCT.id (1st field) and PRODUCT.name (2nd).
    Adapt only the in-memory name token for the old parser's equality restriction;
    use actual author paths, raw product fields and a verified def/formation chain.
    Unequal name on assembly/root, missing field or unsupported syntax is incomplete.
    """
    text=path.read_text()
    pattern=re.compile(r"(?m)^#(\d+) = PRODUCT\('([A-Za-z0-9_. -]+)','([A-Za-z0-9_. -]+)','',\(#(\d+)\)\);$")
    matches=list(pattern.finditer(text))
    require(len(matches)==len(re.findall(r'(?m)^#\d+ = PRODUCT\(',text)) and matches,'unsupported PRODUCT grammar')
    raw={}
    for m in matches:
        i,pid,name,ctx=m.groups();require(int(i) not in raw,'duplicate product entity')
        raw[int(i)]={'id':pid,'name':name,'context':int(ctx)}
    # The normalized text is never saved or fed to a native CAD reader.
    # The old parser requires name == id; normalize name only to reuse its
    # relation/placement parser after retaining independent actual fields.
    safe=pattern.sub(lambda m:f"#{m[1]} = PRODUCT('{m[2]}','{m[2]}','',({chr(35)}{m[4]}));",text)
    g=gm.Graph(safe)
    nodes=sep.nodes(g);leaf={}
    products={}
    for path,(defn,_) in nodes.items():
        form,ctx=g.match(defn,r"PRODUCT_DEFINITION\('design','',"+gm.REF+","+gm.REF+r"\)")
        prod=g.match(form,r"PRODUCT_DEFINITION_FORMATION\('','',"+gm.REF+r"\)")[0]
        require(prod in raw and g.product[defn]==raw[prod]['id'],'unresolved raw product chain')
        row={**raw[prod],'definition_entity':defn,'formation_entity':form,'product_entity':prod}
        products[path]=row
        if defn not in g.edges:leaf[path]=row
        else:require(row['id']==row['name'],'changed assembly/root display label unsupported')
    require(sorted(k for k,_,_,auth in g.leaves() if auth)==sorted(leaf)==LEAVES,'author leaf paths unsupported')
    return g,{'leaf_products':leaf,'all_products':products,'partition':sep.partition(g),'leaf_bom':sep.leaf_bom(g)}
def structure_checks(g0,g1):
    n0,n1=sep.nodes(g0),sep.nodes(g1)
    paths=set(n0)==set(n1)
    leaves0={k for k,_,_,a in g0.leaves() if a};leaves1={k for k,_,_,a in g1.leaves() if a}
    placement=paths
    if paths:
        for k,(_,t0) in n0.items():
            t1=n1[k][1];rot,v=t0
            expected=tuple(x+y for x,y in zip(v,gm.mul(rot,(3,0,0)))) if k==TARGET else v
            placement=placement and near(t1[1],expected) and all(near(a,b) for a,b in zip(t0[0],t1[0]))
    return {'paths':paths and leaves0==leaves1==set(LEAVES),'quantity':len(leaves0)==len(leaves1)==3,
      'placement':placement,'exact_authorized_definition_partition':sep.partition(g1)==sep.AFTER,
      'source_pre_partition':sep.partition(g0)==sep.BEFORE,'leaf_bom_unchanged':sep.leaf_bom(g0)==sep.leaf_bom(g1)==sep.LEAF_BOM}
def geometry(path,mode,step):
    if mode=='freecad':
        import json
        raw=json.loads(subprocess.check_output(['/usr/bin/python3',str(step/'measure_freecad.py'),str(path)],text=True))
        solids=raw['solids'];total=raw['total'];env={'freecad':raw['freecad'],'occt':raw['occt']}
    else:
        import cadquery as cq,OCP,importlib.metadata as md
        require((cq.__version__,OCP.__version__,md.version('cadquery-ocp'))==('2.7.0','7.8.1.1','7.8.1.1.post1'),'unexpected CAD release')
        solids=[]
        for v in cq.importers.importStep(str(path)).vals():
            for st in v.Solids():
                b=st.BoundingBox();solids.append(dict(center=st.Center().toTuple(),bounds=(b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),volume=st.Volume(),valid=st.isValid()))
        total=sum(s['volume'] for s in solids);env={'cadquery':cq.__version__,'ocp':OCP.__version__}
    # Independently fixed analytical expectations, not parsed names or shape fingerprints.
    expected=[((5,2,1),(0,0,0,10,4,2)),((38,28,1),(36,23,0,40,33,2)),((82,35,1),(80,30,0,84,40,2))]
    rem=list(solids)
    for center,bounds in expected:
        hits=[s for s in rem if near(s['center'],center) and near(s['bounds'],bounds) and abs(s['volume']-80)<1e-6 and s['valid']]
        if len(hits)==1:rem.remove(hits[0])
    return {'pass':not rem and len(solids)==3 and abs(total-240)<1e-6,'backend':mode,'environment':env,'solids':solids,'total':total}
def old_accept(src,dest,mode):
    # Only FreeCAD mode calls precisely the unchanged historical full gate.
    if mode=='freecad':return sep.accept(src,dest,sep.POLICY)
    try:
        gs=gm.Graph(src.read_text());gd=gm.Graph(dest.read_text())
        c=structure_checks(gs,gd)
        return {'status':'PASS_STRUCTURE_ONLY' if all(c.values()) else 'FAIL_STRUCTURE_ONLY','checks':c}
    except (ValueError,KeyError,IndexError) as e:return {'status':'INCOMPLETE_STRUCTURE_ONLY','reason':str(e)}
def new_accept(src,dest,geo,display_permission=None):
    try:
        g0,s0=product_snapshot(src);g1,s1=product_snapshot(dest)
        c=structure_checks(g0,g1);c['geometry']=geo['pass']
        prev={p:r['id'] for p,r in s0['leaf_products'].items()}
        new={p:r['id'] for p,r in s1['leaf_products'].items()}
        prev_names={p:r['name'] for p,r in s0['leaf_products'].items()}
        new_names={p:r['name'] for p,r in s1['leaf_products'].items()}
        c['leaf_product_id_preserved']=prev==new
        changed_names={p:v for p,v in new_names.items() if prev_names.get(p)!=v}
        c['leaf_product_display_name_within_contract']=changed_names==(display_permission or {})
        return {'status':'PASS' if all(c.values()) else 'FAIL','checks':c,'source':s0,'destination':s1,
                'id_before':prev,'id_after':new,'display_name_changes':changed_names,'explicit_display_permission':display_permission or {}}
    except (ValueError,KeyError,IndexError) as e:return {'status':'INCOMPLETE','reason':str(e)}
def main():
    ap=argparse.ArgumentParser()
    for n in ('shared','split','leaf-copy','step-tools','capability-tools','separation-tools','out'):ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--geometry',choices=['freecad','ocp'],required=True)
    ns=ap.parse_args();out=ns.out.resolve();out.mkdir()
    step=ns.step_tools.resolve();capa=ns.capability_tools.resolve();sdir=ns.separation_tools.resolve()
    for p,b in [(step/'step_graph.py','acb7c295430d62c3bc81e683fc31638b68d825c5'),(step/'measure_freecad.py','65bc3a529ff758f25c924ae2d7158d866bff57b0'),(capa/'run_capability.py','18641d3f85b1594d85d01215ca37882fdc1f1371'),(sdir/'run_separation.py','81d662e40d31b83a2cbcf255a680128bcb49bfa4')]:
        require(blob(p)==b,'unexpected prior verifier '+p.name)
    sys.path[:0]=[str(step),str(capa),str(sdir)]
    global gm,sep,cap
    import step_graph as gm,run_capability as cap,run_separation as sep
    sep.gm=gm;sep.cap=cap;cap.GRAPH_TOOLS=step
    src=ns.shared.resolve();split=ns.split.resolve();bad=ns.leaf_copy.resolve()
    for k,p in [('shared',src),('split',split),('leaf-copy',bad)]:require(sha(p)==BEFORE[k],'source mismatch '+k)
    old=split.read_text();pattern="PRODUCT('A','A','',(#38));"
    require(old.count(pattern)==1,'unexpected fixture record')
    variants={'both-change':"PRODUCT('A-ALT','A-ALT','',(#38));",
              'id-only':"PRODUCT('A-ALT','A','',(#38));",
              'name-only':"PRODUCT('A','A-display','',(#38));"}
    paths={'split':split,'leaf-copy':bad}
    for k,v in variants.items():
        p=out/(k+'.step');p.write_text(old.replace(pattern,v));paths[k]=p
        changes=[(a,b) for a,b in zip(old.splitlines(),p.read_text().splitlines()) if a!=b]
        require(len(changes)==1 and changes[0][0].endswith(pattern),'unexpected fixture mutation')
    ren=out/'renumber-positive.step'
    ren.write_text(re.sub(r'#(\d+)',lambda m:'#'+str(int(m[1])+1000),old));paths['renumber-positive']=ren
    cases={}
    for key,p in paths.items():
        geo=geometry(p,ns.geometry,step);old_result=old_accept(src,p,ns.geometry)
        new_result=new_accept(src,p,geo)
        cases[key]={'sha256':sha(p),'geometry':geo,'old':old_result,'new':new_result}
    name_permitted={p:'A-display' for p in LEAVES}
    cases['name-only']['new_explicit_display_permission']=new_accept(src,paths['name-only'],cases['name-only']['geometry'],name_permitted)
    cases['name-only']['new_partial_display_permission']=new_accept(src,paths['name-only'],cases['name-only']['geometry'],{TARGET:'A-display'})
    oldpass='PASS' if ns.geometry=='freecad' else 'PASS_STRUCTURE_ONLY'
    oldinc='INCOMPLETE' if ns.geometry=='freecad' else 'INCOMPLETE_STRUCTURE_ONLY'
    def check(k):return cases[k]['new']['checks']
    c={
      'original-positive-old-and-new-pass':cases['split']['old']['status']==oldpass and cases['split']['new']['status']=='PASS',
      'old-both-change-false-accept':cases['both-change']['old']['status']==oldpass and cases['both-change']['geometry']['pass'],
      'new-both-change-rejects-id':cases['both-change']['new']['status']=='FAIL' and not check('both-change')['leaf_product_id_preserved'],
      'legacy-equal-name-assumption-incomplete-id-only':cases['id-only']['old']['status']==oldinc,
      'legacy-equal-name-assumption-incomplete-name-only':cases['name-only']['old']['status']==oldinc,
      'id-only-rejected-with-name-unchanged':cases['id-only']['new']['status']=='FAIL' and not check('id-only')['leaf_product_id_preserved'] and check('id-only')['leaf_product_display_name_within_contract'],
      'name-only-id-preserved-but-unapproved-name-rejected':cases['name-only']['new']['status']=='FAIL' and check('name-only')['leaf_product_id_preserved'] and not check('name-only')['leaf_product_display_name_within_contract'],
      'explicit-name-only-three-paths-pass':cases['name-only']['new_explicit_display_permission']['status']=='PASS',
      'partial-name-permission-rejected':cases['name-only']['new_partial_display_permission']['status']=='FAIL',
      'all-three-variants-geometry-structure-retained':all(v['geometry']['pass'] and all(check(k)[f] for f in ('paths','quantity','placement','exact_authorized_definition_partition','leaf_bom_unchanged')) for k,v in cases.items() if k in variants),
      'leaf-copy-still-rejected':cases['leaf-copy']['new']['status']=='FAIL' and not check('leaf-copy')['leaf_bom_unchanged'],
      'renumbered-entities-do-not-change-product-id':cases['renumber-positive']['new']['status']=='PASS' and cases['renumber-positive']['new']['destination']['leaf_products'][A]['product_entity']!=cases['split']['new']['destination']['leaf_products'][A]['product_entity'],
      'all-prior-input-bytes-unchanged':all(sha(p)==BEFORE[k] for k,p in [('shared',src),('split',split),('leaf-copy',bad)])}
    report={'python':platform.python_version(),'geometry_backend':ns.geometry,'old_gate_scope':'unchanged full historical FreeCAD gate' if ns.geometry=='freecad' else 'original Graph + equivalent pre-existing structure conditions only; not old full FreeCAD gate','cases':cases,'assertions':c,'limits':'fixed ASCII AP214 fixtures, bounded Product.id and name tokens; no global business identity outside fixed contract; no native write, no general parser or schema validation'}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    for k,v in c.items():print(k,v,flush=True)
    print('PRODUCT ID checks',sum(c.values()),'/',len(c),flush=True)
    require(all(c.values()),'unexpected control')
if __name__=='__main__':main()
