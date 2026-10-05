#!/usr/bin/env python3
"""ASCENT's RAM++ and D-FINE servers (model_api/ram_out.py, model_api/dfine_out.py) with the device as a parameter: their own
__main__ blocks pin RAM++ to CUDA. Same classes, payloads and responses. Run from the ASCENT clone in ~/venvs/ascent:
  python <this file> ram   --port 13185 --device cuda|cpu
  python <this file> dfine --port 13186 --device cuda|cpu"""
import argparse, os, sys
sys.path.insert(0, os.getcwd())
import torch
from model_api.server_wrapper_out import ServerMixin, host_model, str_to_image

ap = argparse.ArgumentParser(); ap.add_argument("model", choices=["ram", "dfine"]); ap.add_argument("--port", type=int, required=True)
ap.add_argument("--device", default="cuda"); a = ap.parse_args()
if a.model == "ram":
    from model_api.ram_out import RAM

    class Server(ServerMixin, RAM):
        def process_payload(self, payload):
            if payload is None:
                return {"status": "ok", "message": "Ram service is running"}
            return self.predict(str_to_image(payload["image"]))
    host_model(Server(device=torch.device(a.device)), name="ram", port=a.port)
else:
    from model_api.dfine_out import DFine

    class Server(ServerMixin, DFine):
        def process_payload(self, payload):
            if payload is None:
                return {"status": "ok", "message": "DFine service is running"}
            return self.predict(str_to_image(payload["image"])).to_json()
    host_model(Server("third_party/D-FINE/configs/dfine/objects365/dfine_hgnetv2_x_obj2coco.yml", "pretrained_weights/dfine_x_obj2coco.pth",
                      device=a.device), name="dfine", port=a.port)
