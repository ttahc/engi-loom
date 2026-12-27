"""Optional scoped occurrence usage-ID preservation for the fixed AP214 experiment."""
import argparse,json,platform,re,sys
from contextlib import contextmanager
from pathlib import Path

PINS={'step_graph.py':'acb7c295430d62c3bc81e683fc31638b68d825c5',
      'measure_freecad.py':'65bc3a529ff758f25c924ae2d7158d866bff57b0',
      'run_capability.py':'18641d3f85b1594d85d01215ca37882fdc1f1371',
      'run_separation.py':'81d662e40d31b83a2cbcf255a680128bcb49bfa4',
      'probe_product_id.py':'e608ff2920cf967e370da45eaef48815b5b285f6',
      'probe_units.py':'f279f37fdff24b96d4a2d0c91f8e08c9d71607c8'}
ID_RE=re.compile(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('([A-Za-z0-9_. -]+)','([A-Za-z0-9_. -]+)','',#(\d+),#(\d+),\$\)")
SPLIT='ROOT/S1/B'

@contextmanager
def quoted_context_adapter(gm):
    # Narrow in-memory compatibility adapter. Never edits candidate bytes
    # or feeds adjusted text to native readers. Only known Context #n
    # labels are allowed; any other quoted hash grammar remains incomplete.
    original=gm.Graph
    class BoundedGraph(original):
        def __init__(self,text):
            def mask(m):
                value=m[0]
                if '#' not in value:return value
                units.require(re.fullmatch(r"'Context #\d+'",value),'unsupported quoted hash grammar')
                return value.replace('#','ENGILOOM_QUOTED_HASH_')
            units.require('ENGILOOM_QUOTED_HASH_' not in text,'sentinel collision')
            adjusted=re.sub(r"'[^']*'",mask,text)
            super().__init__(adjusted)
            self.text=text
            self.records={n:v.replace('ENGILOOM_QUOTED_HASH_','#') for n,v in self.records.items()}
    gm.Graph=BoundedGraph
    try:yield
    finally:gm.Graph=original

def usage_snapshot(g):
    # Do not identify occurrences by globally unique ID. Match the actual
    # validated parent/child relation and authored edge, expand rooted paths.
    edges={}
    for n,s in g.records.items():
        if not s.startswith('NEXT_ASSEMBLY_USAGE_OCCURRENCE('):continue
        m=ID_RE.fullmatch(s)
        units.require(m,'unsupported or unnamed NAUO identity grammar')
        usage,auth,p,c=m.groups();p,c=int(p),int(c)
        units.require((p,auth,c) not in edges,'ambiguous NAUO relation')
        edges[p,auth,c]={'usage_id':usage,'entity':n}
    child={e[2] for es in g.edges.values() for e in es}
    roots=set(g.product)-child
    units.require(len(roots)==1,'root ambiguity')
    root=roots.pop();rows={};seen=set()
    def visit(parent,path):
        for key,auth,c,_,_ in g.edges.get(parent,()):
            units.require(auth==key and (parent,auth,c) in edges,'no authored occurrence match')
            k=path+'/'+key
            units.require(k not in rows,'ambiguous rooted path')
            rows[k]=edges[parent,auth,c]
            seen.add((parent,auth,c));visit(c,k)
    visit(root,g.product[root])
    units.require(seen==set(edges),'unreachable NAUO unsupported')
    return rows

def usage_gate(src,dst,permission=None):
    if permission is None:
        return {'status':'NOT_REQUESTED'}
    try:
        s=usage_snapshot(pid.product_snapshot(src)[0])
        d=usage_snapshot(pid.product_snapshot(dst)[0])
        if set(s)!=set(d):return {'status':'INCOMPLETE','reason':'unmatched rooted paths'}
        changes={k:{'from':s[k]['usage_id'],'to':d[k]['usage_id']}
                 for k in sorted(s) if s[k]['usage_id']!=d[k]['usage_id']}
        # This synthetic contract lists exact old/new values for explicitly
        # authorized changes. Unspecified changes fail only this optional gate.
        return {'status':'PASS' if changes==permission else 'FAIL',
                'source':s,'destination':d,'observed_changes':changes,'authorized_changes':permission}
    except (ValueError,KeyError,IndexError) as e:
        return {'status':'INCOMPLETE','reason':str(e)}

def overall(prior,gate):
    if 'FAIL' in (prior,gate):return 'FAIL'
    if prior=='PASS' and gate in ('PASS','NOT_REQUESTED'):return 'PASS'
    return 'INCOMPLETE'

def main():
    ap=argparse.ArgumentParser()
    for n in ('shared','split','leaf-copy','product-negative','valid-context','invalid-context','step-tools','capability-tools','separation-tools','product-tools','unit-tools','out'):
        ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--geometry',choices=['freecad','ocp'],required=True)
    ns=ap.parse_args();out=ns.out.resolve();out.mkdir()
    import importlib.metadata as md,OCP
    assert (platform.python_version(),OCP.__version__,md.version('cadquery-ocp'))==('3.12.16','7.8.1.1','7.8.1.1.post1')
    paths=[ns.step_tools,ns.capability_tools,ns.separation_tools,ns.product_tools,ns.unit_tools]
    sys.path[:0]=[str(p.resolve()) for p in paths]
    global pid,units
    import step_graph as gm,run_capability as cap,run_separation as sep,probe_product_id as pid,probe_units as units
    for n,b in PINS.items():
        f=next(p/n for p in paths if (p/n).is_file());units.require(units.blob(f)==b,'pin mismatch '+n)
    sep.gm=gm;sep.cap=cap;cap.GRAPH_TOOLS=ns.step_tools.resolve()
    pid.gm=gm;pid.sep=sep;pid.cap=cap;units.gm=gm;units.sep=sep;units.pid=pid
    src=ns.shared.resolve()
    fixtures={'shared':src,'split':ns.split.resolve(),'leaf-copy':ns.leaf_copy.resolve(),
        'product-negative':ns.product_negative.resolve(),'valid-context':ns.valid_context.resolve(),
        'invalid-context':ns.invalid_context.resolve()}
    hashes={**pid.BEFORE,'product-negative':'7d6ae31b1363729789c65cd66b3512d1ea53e93f83b54e254ece91c2b53952e7',
        'valid-context':'1c03b6d72309edb2df6ad4fc8ee8272582d076784e245e6969adf5b1b4b490bc',
        'invalid-context':'374aa906edc008439208d61d2c14260f7e54cfb9442ba55866432da3a930945f'}
    assert all(units.sha(p)==hashes[k] for k,p in fixtures.items())
    raw=fixtures['valid-context'].read_bytes()
    old=b"#431 = NEXT_ASSEMBLY_USAGE_OCCURRENCE('8','S2','',#5,#384,$);"
    new=old.replace(b"'8'",b"'8-export-renumbered'")
    assert raw.count(old)==1 and raw.count(new)==0
    bad=out/'usage-id-renumbered.step';bad.write_bytes(raw.replace(old,new))
    assert bad.read_bytes().replace(new,old)==raw
    ren=out/'entity-renumbered.step'
    # Preserve #characters inside quoted strings (e.g. Context #1).
    # Bounded fixture grammar: ordinary strings, no escaped quote syntax.
    def shift(data,offset):
        return re.sub(rb"'[^']*'|#(\d+)",lambda m:m[0] if m[1] is None else b'#'+str(int(m[1])+offset).encode(),data)
    ren.write_bytes(shift(raw,1000))
    assert shift(ren.read_bytes(),-1000)==raw
    compat=out/'entity-and-context-label-renumbered.step'
    compat.write_bytes(re.sub(rb'#(\d+)',lambda m:b'#'+str(int(m[1])+1000).encode(),raw))
    assert compat.read_bytes().replace(b'Context #1001',b'Context #1')==ren.read_bytes()
    files={k:v for k,v in fixtures.items() if k!='shared'}
    files.update({'usage-id-renumbered':bad,'entity-renumbered':ren,'entity-and-context-label-renumbered':compat})
    contract={SPLIT:{'from':'5','to':'split-local-B'}}
    permitted={**contract,'ROOT/S2':{'from':'8','to':'8-export-renumbered'}}
    cases={}
    for k,p in files.items():
        try:
            prev=units.run_case(src,p,ns.geometry,ns.step_tools.resolve())
        except ValueError as e:
            # Preserve the actual historical exception; the legacy parser counts
            # the quoted Context #1 label as a reference. No synthetic normalization
            # is used to conceal an incomplete old gate.
            if k!='entity-renumbered' or str(e)!='unresolved reference':raise
            old=pid.old_accept(src,p,ns.geometry)
            geo=pid.geometry(p,ns.geometry,ns.step_tools.resolve())
            native=units.native_diagnostic(p)
            prev={'old':old,'prior_product_gate':pid.new_accept(src,p,geo),
                  'geometry':geo,'native_load_diagnostics':native,'new_status':'INCOMPLETE',
                  'prior_entry_exception':str(e)}

        gate=usage_gate(src,p,contract);disabled=usage_gate(src,p)
        adapted=None
        if k=='entity-renumbered' and prev.get('prior_entry_exception')=='unresolved reference':
            with quoted_context_adapter(gm):
                alt_product=pid.new_accept(src,p,prev['geometry'])
                alt_context=units.context_gate(pid.product_snapshot(p)[0])
                alt_gate=usage_gate(src,p,contract)
            native=prev['native_load_diagnostics']
            adapted={'product_status':alt_product['status'],'context_status':alt_context['status'],
                'usage_gate':alt_gate,'status':overall('PASS' if alt_product['status']==alt_context['status']=='PASS' and native['read_done'] and not native['fails_only'] else 'INCOMPLETE',alt_gate['status'])}

        # compact reproducible evidence, actual previous entry point executed.
        cases[k]={'sha256':units.sha(p),'old_status':prev['old']['status'],
            'product_status':prev['prior_product_gate']['status'],'context_status':prev['new_status'],
            'native_load_diagnostics':prev['native_load_diagnostics'],'geometry':prev['geometry'],
            'bounded_quoted_label_adapter':adapted,'prior_entry_exception':prev.get('prior_entry_exception'),'prior_checks':prev['prior_product_gate'].get('checks'),
            'usage_gate':gate,'conditional_status':overall(prev['new_status'],gate['status']),
            'without_usage_requirement':overall(prev['new_status'],disabled['status'])}
    cases['usage-id-renumbered']['explicit_exact_mapping']=usage_gate(src,bad,permitted)
    cases['usage-id-renumbered']['wrong_mapping']=usage_gate(src,bad,{**contract,'ROOT/S2':{'from':'8','to':'wrong'}})
    pos=cases['valid-context'];neg=cases['usage-id-renumbered'];r=cases['entity-and-context-label-renumbered'];pure=cases['entity-renumbered']
    oldpass='PASS' if ns.geometry=='freecad' else 'PASS_STRUCTURE_ONLY'
    c={
       'old_and_optional_gate_positive':pos['old_status']==oldpass and pos['conditional_status']=='PASS',
       'old_accepts_single_usage_id_change':neg['old_status']==oldpass and neg['product_status']==neg['context_status']=='PASS',
       'native_diagnostics_clean_for_positive_and_changed_id':all(x['native_load_diagnostics']['read_done'] and not x['native_load_diagnostics']['fails_only'] for x in (pos,neg,r)),
       'geometry_unchanged':all(x['geometry']['pass'] for x in (pos,neg,r)),
       'split_local_id_change_explicit':pos['usage_gate']['observed_changes']==contract,
       'unapproved_s2_usage_change_rejected_only_if_required':neg['usage_gate']['observed_changes']==permitted and neg['conditional_status']=='FAIL' and neg['without_usage_requirement']=='PASS',
       'exact_authorized_mapping_passes':neg['explicit_exact_mapping']['status']=='PASS',
       'wrong_mapping_fails':neg['wrong_mapping']['status']=='FAIL',
       'entity_and_context_label_shift_passes':r['conditional_status']=='PASS' and r['usage_gate']['destination']['ROOT/S2']['entity']==pos['usage_gate']['destination']['ROOT/S2']['entity']+1000,
       'strict_entity_only_shift_old_parser_incomplete_but_native_passes':pure['prior_entry_exception']=='unresolved reference' and pure['conditional_status']=='INCOMPLETE' and pure['geometry']['pass'] and pure['native_load_diagnostics']['read_done'] and not pure['native_load_diagnostics']['fails_only'],
       'bounded_adapter_preserves_quoted_label_and_accepts_only_entity_shift':pure['bounded_quoted_label_adapter']['status']=='PASS' and pure['bounded_quoted_label_adapter']['usage_gate']['destination']['ROOT/S2']['entity']==pos['usage_gate']['destination']['ROOT/S2']['entity']+1000,
       'prior_leaf_copy_still_fails':cases['leaf-copy']['conditional_status']=='FAIL' and cases['leaf-copy']['product_status']=='FAIL',
       'prior_product_change_still_fails':cases['product-negative']['conditional_status']=='FAIL' and cases['product-negative']['product_status']=='FAIL',
       'prior_invalid_context_still_fails':cases['invalid-context']['conditional_status']=='FAIL' and cases['invalid-context']['native_load_diagnostics']['confirmed_representation_context_type_error'],
       'original_split_passes':cases['split']['conditional_status']=='PASS',
       'no_input_changed':all(units.sha(p)==hashes[k] for k,p in fixtures.items())}
    result={'backend':ns.geometry,'python':platform.python_version(),'ocp':OCP.__version__,
        'old_scope':'unchanged historical full FreeCAD gate' if ns.geometry=='freecad' else 'old structure comparator plus real OCP geometry and native load diagnostics; not full FreeCAD gate',
        'source_hashes':hashes,'verifier_blobs':PINS,'cases':cases,'assertions':c,
        'limits':'fixed synthetic ASCII AP214 rooted authored paths; no cross-format or persistent identity, no native write guarantee, no universal strict ID preservation; unknown path mapping incomplete'}
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    for k,v in c.items():print(k,v,flush=True)
    print('OCCURRENCE ID checks',sum(c.values()),'/',len(c),flush=True)
    assert all(c.values())
if __name__=='__main__':main()
