"""steps.py FOLDER OUT.json : opens every .step / .step.gz below FOLDER with Open CASCADE and writes what is really in it.
For each file: solids, closed or not, valid or not, volume mm3, box mm, faces, and whether it is only a box."""
import sys,os,gzip,json,tempfile,pathlib,time
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE,TopAbs_SHELL
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS
root,out=pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]); only=sys.argv[3:]
rows=json.loads(out.read_text()) if out.exists() else {}
files=sorted([p for p in root.rglob('*') if p.name.endswith(('.step','.step.gz','.stp'))],key=lambda p:p.stat().st_size)
t0=time.time()
def walk(s,k):
    e=TopExp_Explorer(s,k); r=[]
    while e.More(): r.append(e.Current()); e.Next()
    return r
for p in files:
    r=str(p.relative_to(root))
    if r in rows or (only and not any(o in r for o in only)): continue
    if time.time()-t0>float(os.environ.get('SECONDS_MAX','45')): print('time',r); break
    b=p.read_bytes(); b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
    with tempfile.NamedTemporaryFile(suffix='.step') as f:
        f.write(b); f.flush(); R=STEPControl_Reader(); st=int(R.ReadFile(f.name)); R.TransferRoots(); s=R.OneShape()
    sol=walk(s,TopAbs_SOLID); vol=0; bad=0; opn=0
    for q in sol:
        g=GProp_GProps(); BRepGProp.VolumeProperties_s(q,g); vol+=g.Mass()
        bad+=not BRepCheck_Analyzer(q).IsValid(); opn+=any(not BRep_Tool.IsClosed_s(TopoDS.Shell_s(h)) for h in walk(q,TopAbs_SHELL))
    bx=Bnd_Box(); BRepBndLib.AddOptimal_s(s,bx,False,False); a=bx.Get(); size=[round(a[i+3]-a[i],3) for i in range(3)]
    n=len(walk(s,TopAbs_FACE)); boxvol=size[0]*size[1]*size[2]
    rows[r]=dict(read=st,solids=len(sol),faces=n,volume=round(vol,6),box=size,not_closed=opn,not_valid=bad,only_a_box=bool(n==6 and abs(vol/boxvol-1)<1e-3) if boxvol else None,seconds=round(time.time()-t0,1))
    out.write_text(json.dumps(rows,indent=0)); 
print(len(rows),'of',len(files),round(time.time()-t0,1),'s')
