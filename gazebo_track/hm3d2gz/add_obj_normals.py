#!/usr/bin/env python3
"""Write a copy of a triangle-mesh OBJ with per-vertex normals (`vn` lines, faces `f a//a b//b c//c`).

DART's ODE mesh loader (OdeMesh::fillArrays) dereferences the assimp normals array and segfaults on the converter's
collision.obj, which has none — the "dartsim segfaults on the HM3D triangle mesh" failure of 2026-09-14. With normals the
wheeled-robot conditions can use dartsim, whose joint velocity control works (bullet-featherstone cannot turn a diff drive).
  python3 gazebo_track/hm3d2gz/add_obj_normals.py data/gazebo/models/<scene>/meshes/collision.obj   # -> collision_n.obj"""
import sys
import numpy as np


def main(src, dst=None):
    dst = dst or src.replace(".obj", "_n.obj")
    V, F = [], []
    for line in open(src):
        if line.startswith("v "):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            F.append([int(t.split("/")[0]) - 1 for t in line.split()[1:4]])
    V = np.asarray(V, dtype=np.float64); F = np.asarray(F, dtype=np.int64)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])          # area-weighted face normals
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    norm = np.linalg.norm(vn, axis=1, keepdims=True); vn = np.where(norm > 1e-12, vn / np.maximum(norm, 1e-12), [0.0, 0.0, 1.0])
    with open(dst, "w") as f:
        f.write(f"# {src} with per-vertex normals (add_obj_normals.py)\n")
        f.writelines(f"v {a:.8f} {b:.8f} {c:.8f}\n" for a, b, c in V)
        f.writelines(f"vn {a:.6f} {b:.6f} {c:.6f}\n" for a, b, c in vn)
        f.writelines(f"f {a+1}//{a+1} {b+1}//{b+1} {c+1}//{c+1}\n" for a, b, c in F)
    print(f"{dst}: {len(V)} vertices, {len(F)} faces")


if __name__ == "__main__":
    main(*sys.argv[1:3])
