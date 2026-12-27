"""Straight sided tetrahedra from a solid with gmsh, for shapes the first mesher refuses. Runs as its own process: gmsh and NGSolve carry two copies of the CAD kernel."""
import sys
import gmsh, numpy as np
brep, out, h, hmin, turn = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
gmsh.initialize(); g = gmsh.model; gmsh.option.setNumber("General.Verbosity", 1); g.occ.importShapes(brep); g.occ.synchronize()
for k, v in dict(MeshSizeMax=h, MeshSizeMin=hmin, MeshSizeFromCurvature=turn, Algorithm3D=10).items(): gmsh.option.setNumber("Mesh." + k, v)
g.mesh.generate(3); tags, xyz, _ = g.mesh.getNodes(); at = np.zeros(int(tags.max()) + 1, int); at[tags] = np.arange(len(tags)); S = [t for _, t in g.getEntities(2)]
T = [at[g.mesh.getElementsByType(2, t)[1]].reshape(-1, 3) for t in S]
np.savez(out, xyz=xyz.reshape(-1, 3), tri=np.vstack(T), face=np.repeat(np.arange(len(S)), [len(t) for t in T]), box=np.array([g.getBoundingBox(2, t) for t in S]), tet=at[g.mesh.getElementsByType(4)[1]].reshape(-1, 4)); gmsh.finalize()
