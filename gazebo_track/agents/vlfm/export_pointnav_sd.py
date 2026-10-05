"""One-time: VLFM's data/pointnav_weights.pth pickles a habitat-lab config next to the weights, so loading it needs habitat-lab.
Save the bare state_dict so the agent process (vlfm_node.py) loads it without habitat. Run with the apexnav env (habitat-lab 0.3.1):
  PYTHONPATH=gazebo_track/third_party/vlfm python gazebo_track/agents/vlfm/export_pointnav_sd.py gazebo_track/third_party/vlfm/data/pointnav_weights.pth"""
import sys
import torch

src = sys.argv[1]; dst = src.replace(".pth", ".state_dict.pth")
sd = dict(torch.load(src, map_location="cpu", weights_only=False)["state_dict"])
torch.save(sd, dst); print(f"wrote {dst} ({len(sd)} tensors)")
