"""Graphical abstract for the BIR submission (Elsevier: >= 1328 x 531 px, readable at 13 x 5 cm)."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.image import imread

out, cyl, tb = sys.argv[1], sys.argv[2], sys.argv[3]
NAVY, ORANGE, TEAL, GREY, INK = "#2C2E57", "#E0623A", "#1B7A6E", "#9AA0AA", "#222222"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
fig = plt.figure(figsize=(13.28, 5.31), dpi=200)

# left: the two bodies in a converted HM3D house
for k, (img, lab) in enumerate([(cyl, "Habitat-equivalent cylinder"), (tb, "wheeled TurtleBot 4")]):
    ax = fig.add_axes([0.015 + k * 0.215, 0.20, 0.205, 0.56])
    ax.imshow(imread(img)); ax.set_axis_off()
    ax.set_title(lab, fontsize=12, color=INK, pad=4)
fig.text(0.232, 0.89, "Same agents, same 200 HM3D episodes:\nHabitat (kinematic) vs Gazebo (physics)",
         ha="center", va="center", fontsize=14, color=NAVY, weight="bold")
fig.text(0.232, 0.09, "ApexNav, VLFM, ASCENT run unmodified in both simulators",
         ha="center", va="center", fontsize=11, color=INK)

# right: where the ApexNav gap comes from
ax = fig.add_axes([0.53, 0.20, 0.45, 0.62])
labels = ["Habitat C0\n(this subset)", "naive port\n(stop on contact)", "+ executor\ncontract", "+ 1 image\nper action"]
vals = [76.5, 53.5, 64.0, 72.7]
cols = [NAVY, ORANGE, TEAL, TEAL]
bars = ax.bar(range(4), vals, color=cols, width=0.62)
for i, v in enumerate(vals):
    ax.text(i, v - 2.5, f"{v:.1f} %", ha="center", va="top", fontsize=13, weight="bold", color="white")
for i, d in [(1, "−23.0"), (2, "+10.5"), (3, "+8.7")]:
    ax.text(i, 8, d, ha="center", va="bottom", fontsize=13, weight="bold", color="white")
ax.axhline(76.5, color=NAVY, lw=1.2, ls="--")
ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=11.5)
ax.set_ylim(0, 92); ax.set_ylabel("success rate, ApexNav (%)", fontsize=12)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", labelsize=11)
fig.text(0.755, 0.89, "Most of the naive-port loss: action execution\nand perception cadence", ha="center", va="center",
         fontsize=14, color=NAVY, weight="bold")
fig.text(0.755, 0.045, "remaining gap −3.8 points (n.s.)\nwheeled TurtleBot 4: −11.8 points (−37.0 on paths with steps)",
         ha="center", va="center", fontsize=11, color=INK)
fig.savefig(out + ".png", dpi=200)
fig.savefig(out + ".pdf")
print("saved", out)
