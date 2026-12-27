"""overlap.py MOVEMENT.step(.gz) OUT.json : cuts every pair of bodies in the whole watch against each other, with Open CASCADE. Goes on where it stopped."""
import sys,os,gzip,json,tempfile,pathlib,time
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence,TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.XCAFDoc import XCAFDoc_ShapeTool
from OCP.TopLoc import TopLoc_Location
p,out=map(pathlib.Path,sys.argv[1:3]); b=p.read_bytes(); b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
doc=TDocStd_Document(TCollection_ExtendedString('x'))
with tempfile.NamedTemporaryFile(suffix='.step') as f:
    f.write(b); f.flush(); R=STEPCAFControl_Reader(); R.SetNameMode(True); R.ReadFile(f.name); R.Transfer(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); S=[]
def name(l):
    n=TDataStd_Name(); return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),n) else '?'
def go(l,loc,nm):
    r=TDF_Label()
    if XCAFDoc_ShapeTool.IsReference_s(l):
        XCAFDoc_ShapeTool.GetReferredShape_s(l,r); go(r,loc*XCAFDoc_ShapeTool.GetLocation_s(l),name(l)); return
    q=TDF_LabelSequence()
    if XCAFDoc_ShapeTool.IsAssembly_s(l):
        XCAFDoc_ShapeTool.GetComponents_s(l,q); [go(q.Value(i),loc,'') for i in range(1,q.Length()+1)]; return
    sh=XCAFDoc_ShapeTool.GetShape_s(l).Moved(loc); e=TopExp_Explorer(sh,TopAbs_SOLID)
    while e.More(): S.append((name(l) if not nm or nm.startswith('=>') or nm=='?' else nm,e.Current())); e.Next()
q=TDF_LabelSequence(); st.GetFreeShapes(q); [go(q.Value(i),TopLoc_Location(),'') for i in range(1,q.Length()+1)]
def box(s): x=Bnd_Box(); BRepBndLib.Add_s(s,x); return x
B=[box(s) for _,s in S]
D=json.loads(out.read_text()) if out.exists() else dict(done=-1,pairs=0,near=0,hits=[],names=[n for n,_ in S]); t=time.time(); k=-1
for i in range(len(S)):
    for j in range(i):
        k+=1
        if k<=D['done']: continue
        D['pairs']+=1; D['done']=k
        if B[i].IsOut(B[j]): continue
        D['near']+=1; c=BRepAlgoAPI_Common(S[i][1],S[j][1]); g=GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(),g)
        if abs(g.Mass())>1e-6: D['hits'].append([S[i][0],S[j][0],round(g.Mass(),6)])
        if time.time()-t>float(os.environ.get('SECONDS_MAX','45')): out.write_text(json.dumps(D)); print('so far',D['pairs'],D['near'],len(D['hits'])); sys.exit(3)
out.write_text(json.dumps(D)); print('all',len(S),'bodies',D['pairs'],'pairs',D['near'],'near',len(D['hits']),'overlap')
