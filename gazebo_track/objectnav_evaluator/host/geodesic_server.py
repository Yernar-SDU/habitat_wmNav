#!/usr/bin/env python
"""
Host-side geodesic distance service (needs habitat-sim, Python 3.9 conda env `apexnav` or `wmnav`).
The evaluator in the container queries it over HTTP so success can use Habitat's exact metric:
geodesic distance on the scene navmesh from the robot to the nearest goal view point.

  conda activate apexnav && python gazebo_track/objectnav_evaluator/host/geodesic_server.py --port 8765

POST /geodesic  {"navmesh": "/abs/path/scene.basis.navmesh", "from_hab": [x,y,z], "to_hab": [[x,y,z], ...],
                 "snap_radius": 0.2}
  -> {"distance": min geodesic distance (inf if unreachable), "snapped_from": [x,y,z], "n_targets": N}
POST /snap      {"navmesh": ..., "point_hab": [x,y,z]} -> {"point": [x,y,z], "navigable": bool}
All coordinates are in the Habitat scene frame (Y-up). The evaluator converts from the ROS frame:
  p_hab = (-y_ros, z_ros, -x_ros)   (inverse of p_ros = (-z_hab, -x_hab, y_hab)).
"""
import argparse, json, math
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np
import habitat_sim

_pf = {}


def pathfinder(navmesh):
    if navmesh not in _pf:
        pf = habitat_sim.PathFinder()
        assert pf.load_nav_mesh(navmesh), f"cannot load navmesh {navmesh}"
        _pf[navmesh] = pf
    return _pf[navmesh]


def snap(pf, p, radius):
    p = np.asarray(p, dtype=np.float32)
    if pf.is_navigable(p):
        return p, True
    s = pf.snap_point(p)
    if np.all(np.isfinite(s)) and np.linalg.norm(s - p) <= radius:
        return np.asarray(s, dtype=np.float32), True
    return p, False


def geodesic(pf, a, targets):
    best = math.inf
    for t in targets:
        path = habitat_sim.ShortestPath()
        path.requested_start = np.asarray(a, dtype=np.float32)
        path.requested_end = np.asarray(t, dtype=np.float32)
        if pf.find_path(path) and path.geodesic_distance < best:
            best = float(path.geodesic_distance)
    return best


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(n) or b"{}")
        try:
            pf = pathfinder(req["navmesh"])
            if self.path == "/geodesic":
                a, ok = snap(pf, req["from_hab"], float(req.get("snap_radius", 0.2)))
                d = geodesic(pf, a, req["to_hab"]) if ok else math.inf
                out = {"distance": d if math.isfinite(d) else None, "snapped_from": a.tolist(), "navigable": ok,
                       "n_targets": len(req["to_hab"])}
            elif self.path == "/snap":
                s, ok = snap(pf, req["point_hab"], float(req.get("snap_radius", 0.5)))
                out = {"point": s.tolist(), "navigable": ok}
            elif self.path == "/random_navigable":
                out = {"points": [pf.get_random_navigable_point().tolist() for _ in range(int(req.get("n", 1)))]}
            else:
                self.send_response(404); self.end_headers(); return
            body = json.dumps(out).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
        except Exception as e:
            self.send_response(500); self.end_headers(); self.wfile.write(json.dumps({"error": str(e)}).encode())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--host", default="0.0.0.0")
    a = ap.parse_args()
    print(f"geodesic server on {a.host}:{a.port}")
    HTTPServer((a.host, a.port), H).serve_forever()
