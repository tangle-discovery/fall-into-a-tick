"""second_look.py FOLDER X Y : (X and Y of the balance, -4.29 and -10.11) sums done again from the STEP files and movement.yaml only, with nothing of the team's programs."""
import sys,os,gzip,json,tempfile,pathlib,math
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Ax1,gp_Pnt,gp_Dir
R=pathlib.Path(sys.argv[1])
def load(n):
    b=(R/f'cad/step/parts/{n}.step').read_bytes()
    with tempfile.NamedTemporaryFile(suffix='.step') as f:
        f.write(b); f.flush(); r=STEPControl_Reader(); r.ReadFile(f.name); r.TransferRoots(); return r.OneShape()
def props(n):
    g=GProp_GProps(); BRepGProp.VolumeProperties_s(load(n),g); return g
rho=dict(balance_wheel=8.4,balance_staff=7.85,roller_table=7.85,impulse_jewel=3.98,collet=8.4)
ax=gp_Ax1(gp_Pnt(*[float(x) for x in sys.argv[2:4]],0),gp_Dir(0,0,1)); I=m=0
for n,r in rho.items():
    g=props(n); a=g.Mass()*r; i=g.MomentOfInertia(ax)*r/100; I+=i; m+=a; c=g.CentreOfMass(); print(f'{n:14s} {g.Mass():8.4f} mm3 {a:8.2f} mg  {i:8.4f} mg cm2  centre {c.X():.3f} {c.Y():.3f}')
print('together',round(m,1),'mg',round(I,2),'mg cm2')
g=props('hairspring'); print('hairspring',g.Mass(),'mm3')
print(json.dumps(dict(I=I,m=m)))
