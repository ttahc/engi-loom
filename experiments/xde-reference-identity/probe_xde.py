"""Read-only OCCT XDE comparison against pinned raw products of AP214 synthetic fixtures."""
import argparse,hashlib,importlib.metadata as md,json,platform,sys
from pathlib import Path

A='ROOT/A';S1='ROOT/S1';S2='ROOT/S2';B1=S1+'/B';B2=S2+'/B'
ROOT='ROOT';PATHS=sorted([ROOT,A,S1,S2,B1,B2])
BEFORE=sorted([['ROOT'],[A,B1,B2],[S1,S2]])
SPLIT=sorted([['ROOT'],[A,B1,B2],[S1],[S2]])
LEAF_COPY=sorted([['ROOT'],[A,B2],[B1],[S1],[S2]])
EXPECTED_HASHES={
    'shared':'d7bb3b88a602a6fd655b3d2b5f0baec2da4c8442d6ba7e67572d163c8c5ce7f0',
    'split':'c834f32a96efd1ee445eebe0fa2e7a0ffa67347d8337359dd0b82d7a02015c24',
    'leaf-copy':'e09c4c776cc37469a1488690ecf48045a251f7d99fa2657d3d97e4ac3b1cb279',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):raw=p.read_bytes();return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def require(v,msg):
    if not v:raise ValueError(msg)
def near(a,b):return len(a)==len(b) and all(abs(x-y)<1e-6 for x,y in zip(a,b))
def transform_close(a,b):return len(a)==len(b)==3 and all(near(x,y) for x,y in zip(a,b))
def raw_matrix(t):r,p=t;return [[*row,p[i]] for i,row in enumerate(r)]
def raw_snapshot(gm,p):
    g=gm.Graph(p.read_text());children={e[2] for es in g.edges.values() for e in es}
    root=set(g.product)-children;require(len(root)==1,'raw root ambiguous')
    root=next(iter(root));rows={}
    def visit(i,path,t,local,active):
        require(i not in active and path not in rows,'raw cycle or duplicate path')
        rows[path]={'definition_entity':i,'definition_name':g.product[i],'shape_representation_entity':g.rep[i],
                    'assembly':i in g.edges,'local_matrix':raw_matrix(local),'world_matrix':raw_matrix(t)}
        for key,auth,c,dst,frame in g.edges.get(i,()):
            require(auth==key,'raw author path missing')
            visit(c,path+'/'+key,gm.compose(t,frame),frame,active|{i})
    visit(root,g.product[root],gm.I,gm.I,set())
    groups={}
    for path,row in rows.items():groups.setdefault(row['definition_entity'],[]).append(path)
    return {'nodes':rows,'partition':sorted(sorted(v) for v in groups.values())}

def xde_snapshot(p):
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.Interface import Interface_Static
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString,TCollection_AsciiString
    from OCP.TDF import TDF_Label,TDF_LabelSequence,TDF_Tool
    from OCP.TDataStd import TDataStd_Name
    from OCP.XCAFDoc import XCAFDoc_DocumentTool

    def entry(label):
        val=TCollection_AsciiString();TDF_Tool.Entry_s(label,val);return val.ToCString()
    def name(label):
        att=TDataStd_Name();return att.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(),att) else None
    def matrix(loc):
        tr=loc.Transformation();return [[tr.Value(i,j) for j in range(1,5)] for i in range(1,4)]
    reader=STEPCAFControl_Reader()
    # Match the reader configuration of CadQuery 2.7.0 importStep, but do not
    # call its _importDoc or any assembly-layer reconstruction.
    reader.SetColorMode(True);reader.SetNameMode(True);reader.SetLayerMode(True);reader.SetSHUOMode(True)
    Interface_Static.SetIVal_s('read.stepcaf.subshapes.name',1)
    require(reader.ReadFile(str(p))==IFSelect_RetDone,'XDE read failed')
    doc=TDocStd_Document(TCollection_ExtendedString('XmXCAF'))
    require(reader.Transfer(doc),'XDE transfer failed')
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free=TDF_LabelSequence();tool.GetFreeShapes(free);require(free.Length()==1,'XDE free root count')
    root=free.Value(1)
    require(tool.IsAssembly_s(root) and not tool.IsReference_s(root),'unsupported XDE root label')
    rows={};defs={};comps={}
    def visit(defn,comp,path,local,world,active):
        require(path not in rows and not any(defn.IsEqual(a) for a in active),'XDE cyclic or duplicate occurrence path')
        require(name(comp),'XDE occurrence name unavailable')
        assem=tool.IsAssembly_s(defn)
        require(assem or tool.IsSimpleShape_s(defn),'XDE unsupported definition')
        rows[path]={'occurrence_name':name(comp),'occurrence_label':entry(comp),
                    'referred_definition_label':entry(defn),'definition_name':name(defn),'assembly':assem,
                    'is_reference':tool.IsReference_s(comp),'local_matrix':matrix(local),'world_matrix':matrix(world)}
        defs[path]=defn;comps[path]=comp
        seq=TDF_LabelSequence();tool.GetComponents_s(defn,seq)
        require(assem==(seq.Length()>0),'XDE assembly/children mismatch')
        for j in range(1,seq.Length()+1):
            c=seq.Value(j);require(tool.IsReference_s(c) and name(c),'XDE child reference/name missing')
            d=TDF_Label();require(tool.GetReferredShape_s(c,d),'XDE referred shape missing')
            l=tool.GetLocation_s(c)
            visit(d,c,path+'/'+name(c),l,world.Multiplied(l),active+[defn])
    rootloc=tool.GetLocation_s(root);visit(root,root,name(root),rootloc,rootloc,[])
    # Compare label identity via OCCT IsEqual (not Python wrapper identity, shape hash,
    # or equal numeric geometry). Label entries are diagnostic only within this doc.
    groups=[]
    for path,d in defs.items():
        grp=next((v for v in groups if d.IsEqual(defs[v[0]])),None)
        if grp is None:groups.append([path])
        else:grp.append(path)
    pair_checks={'subassembly_definition_same':defs[S1].IsEqual(defs[S2]),
                 'subassembly_occurrence_label_same':comps[S1].IsEqual(comps[S2]),
                 'leaf_B_component_label_same':comps[B1].IsEqual(comps[B2]),
                 'leaf_B_definition_same':defs[B1].IsEqual(defs[B2])}
    shapes=TDF_LabelSequence();tool.GetShapes(shapes)
    top_shape_labels=[{'label':entry(shapes.Value(j)),'name':name(shapes.Value(j)),
                       'assembly':tool.IsAssembly_s(shapes.Value(j)),'simple':tool.IsSimpleShape_s(shapes.Value(j))}
                       for j in range(1,shapes.Length()+1)]
    leaf_groups=[sorted(p for p in group if not rows[p]['assembly']) for group in groups]
    leaf_bom=sorted([{'paths':g,'quantity':len(g)} for g in leaf_groups if g],key=lambda x:x['paths'])
    return {'nodes':rows,'partition':sorted(sorted(v) for v in groups),'reference_identity':pair_checks,
            'all_top_shape_labels':top_shape_labels,'leaf_bom':leaf_bom}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--shared',type=Path,required=True);ap.add_argument('--split',type=Path,required=True)
    ap.add_argument('--leaf-copy',type=Path,required=True);ap.add_argument('--graph',type=Path,required=True)
    ap.add_argument('--out',type=Path)
    ns=ap.parse_args()
    import OCP
    require(platform.python_version()=='3.12.16','unexpected Python')
    require(OCP.__version__=='7.8.1.1' and md.version('cadquery-ocp')=='7.8.1.1.post1','unexpected OCP release')
    require(blob(ns.graph)=='acb7c295430d62c3bc81e683fc31638b68d825c5','unexpected raw verifier blob')
    sys.path.insert(0,str(ns.graph.parent.resolve()))
    import step_graph as gm
    cases={};checks={}
    def check(k,v):checks[k]=bool(v)
    expected_raw={'shared':BEFORE,'split':SPLIT,'leaf-copy':LEAF_COPY}
    expected_xde={'shared':BEFORE,'split':SPLIT,'leaf-copy':SPLIT}
    origin0={ROOT:(0,0,0),A:(0,0,0),S1:(40,10,0),S2:(80,50,0),B1:(40,20,0),B2:(80,40,0)}
    for key,p in [('shared',ns.shared),('split',ns.split),('leaf-copy',ns.leaf_copy)]:
        h=sha(p);require(h==EXPECTED_HASHES[key],'source hash mismatch '+key)
        raw=raw_snapshot(gm,p);xde=xde_snapshot(p)
        check(key+'-authored-paths',sorted(raw['nodes'])==sorted(xde['nodes'])==PATHS)
        check(key+'-raw-partition',raw['partition']==expected_raw[key])
        check(key+'-xde-partition',xde['partition']==expected_xde[key])
        matrix_match=all(k in xde['nodes'] and transform_close(row['world_matrix'],xde['nodes'][k]['world_matrix'])
                          and transform_close(row['local_matrix'],xde['nodes'][k]['local_matrix'])
                          for k,row in raw['nodes'].items())
        check(key+'-all-local-world-matrices',matrix_match)
        origins=dict(origin0);origins[B1]=(40,20 if key=='shared' else 23,0)
        check(key+'-independent-analytic-world-origins',all(near([row[3] for row in xde['nodes'][k]['world_matrix']],v) for k,v in origins.items()))
        check(key+'-leaf-bom-xde-3',xde['leaf_bom']==[{'paths':[A,B1,B2],'quantity':3}])
        check(key+'-source-unchanged',sha(p)==h)
        # Same contract must compare against RAW PRODUCT_DEFINITION equivalence;
        # XDE-only acceptance is an intentionally weak control, not production.
        permitted=BEFORE if key=='shared' else SPLIT
        cases[key]={'sha256':h,'raw':raw,'xde':xde,'matrix_match':matrix_match,'expected_authorized_partition':permitted,
                    'raw_partition_gate_pass':raw['partition']==permitted,
                    'xde_only_partition_gate_pass':xde['partition']==permitted}
    shared,split,neg=(cases[k] for k in ('shared','split','leaf-copy'))
    check('shared-two-distinct-occurrence-labels-one-definition',shared['xde']['reference_identity']=={
      'subassembly_definition_same':True,'subassembly_occurrence_label_same':False,
      'leaf_B_component_label_same':True,'leaf_B_definition_same':True})
    check('split-distinct-definitions-unchanged-leaf-reference',split['xde']['reference_identity']=={
      'subassembly_definition_same':False,'subassembly_occurrence_label_same':False,
      'leaf_B_component_label_same':False,'leaf_B_definition_same':True})
    # Raw negative fixture declares 2 different ProductDefinitions that reference
    # the same representation; XDE collapses the reachable occurrence ownership.
    rn=neg['raw']['nodes'];xn=neg['xde']['nodes']
    check('leaf-copy-raw-product-def-distinct-same-representation',
          rn[B1]['definition_entity']!=rn[A]['definition_entity'] and rn[B2]['definition_entity']==rn[A]['definition_entity']
          and len({rn[k]['shape_representation_entity'] for k in (A,B1,B2)})==1)
    check('leaf-copy-XDE-collapses-reachable-definition-identity',
          xn[B1]['referred_definition_label']==xn[A]['referred_definition_label']==xn[B2]['referred_definition_label']
          and neg['xde']['reference_identity']['leaf_B_definition_same'])
    check('negative-no-A-copy-top-shape-label',not any(x['name']=='A-copy' for x in neg['xde']['all_top_shape_labels']))
    check('negative-false-accept-by-XDE-partition-only-but-raw-reject',
          not neg['raw_partition_gate_pass'] and neg['xde_only_partition_gate_pass']
          and neg['matrix_match'])
    report={'python':platform.python_version(),'ocp':OCP.__version__,'cadquery_ocp_distribution':md.version('cadquery-ocp'),
            'reader':'STEPCAFControl_Reader with CadQuery 2.7.0 importStep reader configuration; no _importDoc',
            'cases':cases,'assertions':checks,'limits':'read-only bounded synthetic AP214; XDE label identity within one document, not persistent IDs; same OCCT family; no safe write/export, no generalized schema or other STEP files'}
    if ns.out:
        require(not ns.out.exists(),'output exists')
        ns.out.write_text(json.dumps(report,indent=2)+'\n')
    for name,value in checks.items():print(name,value,flush=True)
    print('XDE actual checks',sum(checks.values()),'/',len(checks),flush=True)
    print('RESULT',json.dumps({key:{'raw_partition':v['raw']['partition'],'xde_partition':v['xde']['partition'],
           'raw_gate':v['raw_partition_gate_pass'],'xde_gate':v['xde_only_partition_gate_pass']} for key,v in cases.items()}),flush=True)
    require(all(checks.values()),'unexpected observation; inspect actual report')
if __name__=='__main__':main()
