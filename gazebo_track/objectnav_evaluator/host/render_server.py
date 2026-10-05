#!/usr/bin/env python
"""Render-swap service: Habitat-Sim renders the HM3D scene at the Gazebo robot's pose so the perception stack sees Habitat's
renderer while physics, contacts and the executor stay in Gazebo (condition "C2-hr"). One process per evaluation slot / scene.
  conda activate apexnav && python gazebo_track/objectnav_evaluator/host/render_server.py --scene-id 00800-TEEsavR23oF --port 8770
GET  /health                       -> {"ready": true, "scene": ...}
POST /render  {"pos_ros": [x,y,z], "yaw_ros": yaw, "pitch": pitch_habitat (+ = look up), "width": 640, "height": 480}
     -> raw rgb8 bytes (height*width*3), headers X-Width / X-Height.  Frames: p_hab = (-y_ros, z_ros, -x_ros); yaw is the same
     angle in both frames (rotation about +Y_hab == rotation about +Z_ros for the agent's forward axis)."""
import argparse, json, math, os, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np, quaternion  # noqa: F401 (numpy-quaternion, used by habitat_sim.AgentState)
import habitat_sim, magnum as mn
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

def make_sim(scene_id, width, height):
    key = scene_id.split("-", 1)[1]; glb = f"{ROOT}/data/hm3d_v0.2/val/{scene_id}/{key}.basis.glb"
    cfg = habitat_sim.SimulatorConfiguration(); cfg.scene_id = glb; cfg.scene_dataset_config_file = f"{ROOT}/data/hm3d_v0.2/hm3d_annotated_basis.scene_dataset_config.json"
    cfg.enable_physics = False
    rgb = habitat_sim.CameraSensorSpec(); rgb.uuid = "rgb"; rgb.sensor_type = habitat_sim.SensorType.COLOR
    rgb.resolution = [height, width]; rgb.position = [0.0, 0.88, 0.0]; rgb.hfov = 79
    agent = habitat_sim.agent.AgentConfiguration(); agent.sensor_specifications = [rgb]; agent.radius = 0.18; agent.height = 0.88
    return habitat_sim.Simulator(habitat_sim.Configuration(cfg, [agent]))

class Renderer:
    def __init__(self, scene_id, width, height):
        self.sim = make_sim(scene_id, width, height); self.agent = self.sim.get_agent(0)
        self.sensor = self.agent._sensors["rgb"]; self.n = 0; self.t = 0.0
    def render(self, pos_ros, yaw, pitch):
        st = habitat_sim.AgentState(); st.position = np.array([-pos_ros[1], pos_ros[2], -pos_ros[0]], dtype=np.float32)
        st.rotation = np.quaternion(math.cos(yaw / 2), 0.0, math.sin(yaw / 2), 0.0)
        self.agent.set_state(st, reset_sensors=True)
        # camera tilt: Habitat's look_up/down rotate the sensor node about the agent's +X axis (+pitch = look up)
        self.sensor.node.rotation = mn.Quaternion.rotation(mn.Rad(float(pitch)), mn.Vector3.x_axis())
        t0 = time.time(); obs = self.sim.get_sensor_observations()["rgb"][:, :, :3]; self.t += time.time() - t0; self.n += 1
        return np.ascontiguousarray(obs, dtype=np.uint8)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scene-id", required=True); ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--width", type=int, default=640); ap.add_argument("--height", type=int, default=480); a = ap.parse_args()
    R = Renderer(a.scene_id, a.width, a.height); print(f"render server: {a.scene_id} ready on :{a.port}", flush=True)
    class H(BaseHTTPRequestHandler):
        def log_message(self, *x): pass
        def do_GET(self):
            body = json.dumps({"ready": True, "scene": a.scene_id, "renders": R.n, "mean_ms": (1000 * R.t / R.n) if R.n else None}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0)); req = json.loads(self.rfile.read(n) or b"{}")
            try:
                img = R.render(req["pos_ros"], float(req.get("yaw_ros", 0.0)), float(req.get("pitch", 0.0)))
                self.send_response(200); self.send_header("Content-Type", "application/octet-stream")
                self.send_header("X-Width", str(img.shape[1])); self.send_header("X-Height", str(img.shape[0])); self.send_header("Content-Length", str(img.nbytes))
                self.end_headers(); self.wfile.write(img.tobytes())
            except Exception as e:
                self.send_response(500); self.end_headers(); self.wfile.write(json.dumps({"error": str(e)}).encode())
    HTTPServer(("0.0.0.0", a.port), H).serve_forever()

if __name__ == "__main__":
    main()
