"""Bounded independent reader for the synthetic OCCT AP214 STEP fixtures only.

Not an EXPRESS validator or general STEP parser. Deliberately rejects unsupported
placements, missing relationships, ambiguous roots/keys and non-mm contexts.
"""
import re
from collections import Counter
from math import sqrt

REF = r"#(\d+)"
NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
IDENT = r"'([A-Za-z0-9_. -]*)'"
TOL = 1e-6


def require(value, message):
    if not value:
        raise ValueError(message)


def near(a, b):
    return len(a) == len(b) and all(abs(x-y) < TOL for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def mul(r,v):
    return tuple(sum(a*b for a,b in zip(row,v)) for row in r)


def compose(parent, child):
    pr,pt=parent; cr,ct=child
    rot=tuple(tuple(sum(pr[i][k]*cr[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    return rot,tuple(a+b for a,b in zip(pt,mul(pr,ct)))


I=(((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),(0.,0.,0.))


class Graph:
    def __init__(self, text):
        self.text=text
        require("FILE_SCHEMA(('AUTOMOTIVE_DESIGN " in text, "unsupported fixture schema")
        require(text.count("\nDATA;")==1, "expected one DATA section")
        data=text.split("\nDATA;",1)[1].split("\nENDSEC;",1)[0]
        # Fixture grammar: ASCII and simple quoted strings; no semicolon inside strings,
        # comments, external references or entity types outside the supported inspection.
        entries=re.findall(r"\s*#(\d+)\s*=\s*(.*?);", data, re.S)
        require(len(entries)==len({i for i,_ in entries}), "duplicate entity number")
        require(re.sub(r"\s*#\d+\s*=\s*.*?;", "", data, flags=re.S).strip()=="", "unsupported record")
        self.records={int(i):re.sub(r"\s+", " ", item).strip() for i,item in entries}
        self.edges={}
        self.product={}
        self.rep={}
        self.refs=Counter(int(x) for value in self.records.values() for x in re.findall(REF,value))
        require(set(self.refs)<=set(self.records), "unresolved reference")
        for i,s in self.records.items():
            if s.startswith("PRODUCT_DEFINITION("):
                f=self.match(i,r"PRODUCT_DEFINITION\('design','',"+REF+","+REF+r"\)")
                p=self.match(f[0],r"PRODUCT_DEFINITION_FORMATION\('','',"+REF+r"\)")[0]
                m=re.fullmatch(r"PRODUCT\("+IDENT+r",\s*"+IDENT+r",'',\("+REF+r"\)\)",self.records[p])
                require(m and m[1]==m[2], "unsupported product name")
                self.product[i]=m[1]
            if s.startswith("SHAPE_DEFINITION_REPRESENTATION("):
                d,r=self.match(i,r"SHAPE_DEFINITION_REPRESENTATION\("+REF+","+REF+r"\)")
                # ignore representation records not associated with a product definition
                m=re.fullmatch(r"PRODUCT_DEFINITION_SHAPE\('','',"+REF+r"\)", self.records[d])
                if m:
                    p=int(m[1])
                    require(p not in self.rep, "multiple product representations")
                    self.rep[p]=r
        placements={}
        for i,s in self.records.items():
            if not s.startswith("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION("): continue
            rel,ds=self.match(i,r"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION\("+REF+","+REF+r"\)")
            # rel holds child representation first, then parent representation
            cr,pr,tr=self.match(rel,r"\( REPRESENTATION_RELATIONSHIP\('','',"+REF+","+REF+r"\) REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION\("+REF+r"\) SHAPE_REPRESENTATION_RELATIONSHIP\(\) \)")
            nauo=self.match(ds,r"PRODUCT_DEFINITION_SHAPE\('Placement','Placement of an item',"+REF+r"\s*\)")[0]
            src,dst=self.match(tr,r"ITEM_DEFINED_TRANSFORMATION\('','',"+REF+","+REF+r"\)")
            require(nauo not in placements, "duplicate occurrence placement")
            placements[nauo]=(cr,pr,src,dst)
        for i,s in self.records.items():
            if not s.startswith("NEXT_ASSEMBLY_USAGE_OCCURRENCE("): continue
            m=re.fullmatch(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\("+IDENT+","+IDENT+r",'',"+REF+","+REF+r",\$\)",s)
            require(m, "unsupported occurrence")
            p,c=int(m[3]),int(m[4]); cr,pr,src,dst=placements.pop(i)
            require(self.rep[c]==cr and self.rep[p]==pr,"representation/occurrence mismatch")
            require(src in self.rep_items(cr) and dst in self.rep_items(pr),"anchor outside related representations")
            require(self.frame(src)==I,"nonidentity source anchor unsupported")
            # An unnamed assembly edge in this exporter is identified by its unique child
            # product label. Leaf keys must be nonempty authored occurrence names.
            key=m[2] or self.product[c]
            self.edges.setdefault(p,[]).append((key,m[2],c,dst,self.frame(dst)))
        require(not placements, "unpaired placement")
        require(all(len({e[0] for e in es})==len(es) for es in self.edges.values()),"ambiguous sibling name")
        # Positive fixtures use only mm; reject any other length-unit declaration.
        units=[s for s in self.records.values() if "LENGTH_UNIT()" in s]
        require(units and all("SI_UNIT(.MILLI.,.METRE.)" in s for s in units),"non-mm or unknown units")

    def match(self,i,pattern):
        m=re.fullmatch(pattern,self.records[i])
        require(m,"unsupported entity #"+str(i)+": "+self.records[i][:80])
        return tuple(int(x) for x in m.groups())

    def rep_items(self, i):
        m=re.fullmatch(r"(?:ADVANCED_BREP_)?SHAPE_REPRESENTATION\('',\(([#0-9, ]+)\),"+REF+r"\)",self.records[i])
        require(m,"unsupported shape representation")
        return {int(x) for x in re.findall(REF,m[1])}

    def vec(self,i,kind):
        m=re.fullmatch(kind+r"\('',\(("+NUM+"),("+NUM+"),("+NUM+r")\)\)",self.records[i])
        require(m, "unsupported vector")
        return tuple(float(x) for x in m.groups())

    def frame(self,i):
        origin,axis,ref=self.match(i,r"AXIS2_PLACEMENT_3D\('',"+REF+","+REF+","+REF+r"\)")
        z=self.vec(axis,"DIRECTION"); x=self.vec(ref,"DIRECTION")
        require(abs(sum(a*b for a,b in zip(z,x)))<TOL and abs(sqrt(sum(a*a for a in z))-1)<TOL and abs(sqrt(sum(a*a for a in x))-1)<TOL,"nonorthonormal fixture")
        y=cross(z,x)
        return tuple(zip(x,y,z)),self.vec(origin,"CARTESIAN_POINT")

    def leaves(self):
        child={e[2] for es in self.edges.values() for e in es}
        roots=set(self.product)-child
        require(len(roots)==1,"not single rooted product")
        root=roots.pop()
        rows=[]
        def walk(p,path,t,active,authored=True):
            require(p not in active,"cycle")
            edges=self.edges.get(p,[])
            if not edges:
                rows.append((path,p,t,authored));return
            for key,auth,c,dst,frame in edges:
                walk(c,path+"/"+key,compose(t,frame),active|{p}, bool(auth) if c not in self.edges else authored)
        walk(root,self.product[root],I,set())
        return rows

    def patch_b(self):
        target=[]
        for key,auth,c,dst,frame in (e for p,es in self.edges.items() if self.product[p]=="S" for e in es):
            if key=="B" and auth=="B": target.append((dst,frame))
        require(len(target)==1,"B not uniquely located")
        dst,frame=target[0]
        require(frame[0]==I[0] and near(frame[1],(10,0,0)),"expected B initial local placement")
        point,*_=self.match(dst,r"AXIS2_PLACEMENT_3D\('',"+REF+","+REF+","+REF+r"\)")
        require(self.refs[point]==1 and self.refs[dst]==2,"point or placement unexpectedly shared")
        pattern=r"(#"+str(point)+r"\s*=\s*CARTESIAN_POINT\('',\()"+NUM+r"(,\s*"+NUM+r",\s*"+NUM+r"\)\);)"
        out,n=re.subn(pattern,lambda m:m[1]+"13."+m[2],self.text)
        require(n==1,"replacement not unique")
        return out,point
