"""Exact navmesh floor height under a point, for the wheeled robot's cliff guard and fall check.

The geodesic service's /snap is not a height query: habitat-sim's is_navigable accepts points up to ~0.5 m above the navmesh and
/snap then returns the query point itself, and snapping from higher up picks the nearest navmesh patch in 3-D (a landing or a
bed top). This class projects vertically onto the navmesh triangles instead. It reads the safety-floor mesh that
hm3d2gz/make_wheeled_worlds.py writes for every wheeled world (the navmesh lowered by `drop`), so no habitat-sim is needed in
the simulator container."""
import math
import numpy as np


class NavmeshFloor:
    def __init__(self, obj_path, drop=0.06, cell=0.5):
        V, F = [], []
        for line in open(obj_path):
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                F.append([int(t.split("/")[0]) - 1 for t in line.split()[1:4]])
        V = np.asarray(V); F = np.asarray(F)
        F = np.unique(np.sort(F, axis=1), axis=0)             # both windings were written: keep one
        self.T = V[F]; self.T[:, :, 2] += drop                 # back to the navmesh surface
        self.cell = cell; self.grid = {}
        self.bmin = self.T.min(axis=1); self.bmax = self.T.max(axis=1)   # per-triangle bounding boxes (occupied())
        lo = self.T[:, :, :2].min(axis=1); hi = self.T[:, :, :2].max(axis=1)
        for i, (a, b) in enumerate(zip(lo, hi)):
            for gx in range(int(math.floor(a[0] / cell)), int(math.floor(b[0] / cell)) + 1):
                for gy in range(int(math.floor(a[1] / cell)), int(math.floor(b[1] / cell)) + 1):
                    self.grid.setdefault((gx, gy), []).append(i)

    def height(self, x, y, z, up=0.3, down=0.5):
        """highest navmesh surface at (x, y) within [z - down, z + up] of the robot's floor contact z; None if there is none.
        The band matters: next to a wall the point is off the (radius-eroded) navmesh of the robot's storey, and an unbounded
        lookup returned the storey below (2.75 m down) — a fake fall / fake cliff (00861 ep 24, 2026-10-05)."""
        best = None
        for i in self.grid.get((int(math.floor(x / self.cell)), int(math.floor(y / self.cell))), ()):
            (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = self.T[i]
            det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
            if abs(det) < 1e-12:
                continue
            l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / det
            l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / det
            l3 = 1.0 - l1 - l2
            if min(l1, l2, l3) < -1e-6:
                continue
            h = l1 * z1 + l2 * z2 + l3 * z3
            if z - down <= h <= z + up and (best is None or h > best):
                best = h
        return best

    def occupied(self, x, y, z0, z1, r=0.05):
        """True if any mesh triangle's bounding box reaches into the box [x±r] x [y±r] x [z0, z1]: there is scanned geometry (a wall,
        furniture) there. Used to tell a point inside an obstacle (no floor under it either, e.g. a wall) from an open void."""
        cand = set()
        for gx in range(int(math.floor((x - r) / self.cell)), int(math.floor((x + r) / self.cell)) + 1):
            for gy in range(int(math.floor((y - r) / self.cell)), int(math.floor((y + r) / self.cell)) + 1):
                cand.update(self.grid.get((gx, gy), ()))
        if not cand:
            return False
        idx = np.fromiter(cand, dtype=np.int64); lo = self.bmin[idx]; hi = self.bmax[idx]
        hit = (lo[:, 0] <= x + r) & (hi[:, 0] >= x - r) & (lo[:, 1] <= y + r) & (hi[:, 1] >= y - r) & (lo[:, 2] <= z1) & (hi[:, 2] >= z0)
        return bool(hit.any())
