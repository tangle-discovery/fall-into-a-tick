"""spring_mesh.py HAIRSPRING.step OUT.json : the hairspring as triangles, for whole_glb.mjs"""
import sys,os,gzip,tempfile,pathlib,struct,json
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
b=pathlib.Path(sys.argv[1]).read_bytes()
with tempfile.NamedTemporaryFile(suffix='.step') as f:
    f.write(b); f.flush(); r=STEPControl_Reader(); r.ReadFile(f.name); r.TransferRoots(); s=r.OneShape()
BRepMesh_IncrementalMesh(s,.004,False,.2,False); V=[];I=[]; e=TopExp_Explorer(s,TopAbs_FACE)
while e.More():
    q=TopoDS.Face_s(e.Current()); L=TopLoc_Location(); t=BRep_Tool.Triangulation_s(q,L); o=len(V)
    for i in range(1,t.NbNodes()+1): p=t.Node(i).Transformed(L.Transformation()); V.append((p.X(),p.Y(),p.Z()))
    for i in range(1,t.NbTriangles()+1):
        a,b_,c=t.Triangle(i).Get(); I.append((o+a-1,o+c-1,o+b_-1) if q.Orientation()==TopAbs_REVERSED else (o+a-1,o+b_-1,o+c-1))
    e.Next()
json.dump(dict(v=[[round(x,5) for x in p] for p in V],i=I),open(sys.argv[2],'w')); print(len(V),len(I))
