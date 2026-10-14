#!/usr/bin/env python
"""Transfer across agents (T13) and the wheeled body (T14) on the frozen 200-episode subset.
T13: per agent, Habitat through the Habitat ROS server (the same agent process and cadence as in Gazebo; ApexNav also native
habitat-lab C0) vs Gazebo C2-ps (cylinder robot, one observation per action), repeats pooled: SR / SPL, paired ΔSR with a 95 %
bootstrap CI over episodes (per-episode success averaged over repeats), agreement and McNemar per repeat, false-positive stops,
wedged episodes, contacts.
T14: ApexNav on the cylinder (C2-ps) vs the TurtleBot 4 with camera mast (C4-ps): all episodes, and the episodes whose shortest
path the wheeled robot can drive (gazebo_track/analysis/path_steps.py: no rise > 1.5 cm, no drop > 5 cm), plus tip-overs, climb
and cliff blocks.
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_agents.py
Writes docs/paper/tables/T13_agents.md, T14_turtlebot.md and numbers_agents.json. Runs that are missing or incomplete (< 200
valid episodes) are listed as pending and left out."""
import csv, glob, json, os, random, statistics as st, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX, mcnemar_p, fmt_p
from decimal import Decimal, ROUND_HALF_UP

def r1(x): return float(Decimal(repr(round(x, 9))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
def f1(x, sign=False): v = r1(x); return (f"{v:+.1f}" if sign else f"{v:.1f}").replace("-0.0", "0.0")
def boot(vals, n=2000, seed=0):
    rng = random.Random(seed); m = len(vals); bs = sorted(st.mean(vals[rng.randrange(m)] for _ in range(m)) for _ in range(n))
    return bs[int(0.025 * n)], bs[int(0.975 * n) - 1]
def ms(xs): return f1(st.mean(xs)) + (f" ± {f1(st.stdev(xs))}" if len(xs) > 1 else "")

sub = json.load(open("data/gazebo/subset200.json")); KEYS = None; pending = []
def runs(pattern, label):
    out = []
    for d in sorted(x for x in glob.glob(pattern) if os.path.isdir(x)):
        r = gazebo_run(d)
        if len(r) >= 200: out.append(r)
        else: pending.append(f"{label}: {os.path.basename(d)} ({len(r)}/200)")
    if not [x for x in glob.glob(pattern) if os.path.isdir(x)]: pending.append(f"{label}: not started")
    return out

native = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub); KEYS = sorted(native)
AGENTS = [  # name, Habitat-server runs, Gazebo C2-ps runs, native Habitat reference (or None)
    ("ApexNav", runs("logs/gz/hab_apexnav_srv_r*", "ApexNav Habitat server"), runs("logs/gz/c2s_subset200_r*", "ApexNav C2-ps"), native),
    ("VLFM", runs("logs/gz/vlfm_hab_r*", "VLFM Habitat server"), runs("logs/gz/vlfm_c2s_subset200_r*", "VLFM C2-ps"), None),
    ("ASCENT", runs("logs/gz/ascent_hab_r*", "ASCENT Habitat server"), runs("logs/gz/ascent_c2s_subset200_r*", "ASCENT C2-ps"), None),
]

def sr(r, keys=None): keys = keys or KEYS; return 100 * st.mean(float(r[k]["success"]) for k in keys)
def spl(r, keys=None): keys = keys or KEYS; return 100 * st.mean(r[k]["spl"] for k in keys)
def ep_mean(rs, keys): return [st.mean(float(r[k]["success"]) for r in rs) for k in keys]
def count(r, f, keys=None): return sum(1 for k in (keys or KEYS) if f(r[k]))
def paired(ref_runs, test_runs, keys):
    a = ep_mean(ref_runs, keys); b = ep_mean(test_runs, keys); d = [y - x for x, y in zip(a, b)]
    lo, hi = boot(d); return 100 * st.mean(d), 100 * lo, 100 * hi
def per_repeat(ref, test_runs, keys):
    ag, pm = [], []
    for r in test_runs:
        a = [ref[k]["success"] for k in keys]; b = [r[k]["success"] for k in keys]
        ho = sum(x and not y for x, y in zip(a, b)); go = sum(y and not x for x, y in zip(a, b))
        ag.append(100 * st.mean(x == y for x, y in zip(a, b))); pm.append(mcnemar_p(ho, go))
    return ag, pm

out = {"pending": pending}; rows = []
for name, hab, gz, nat in AGENTS:
    if not gz:
        continue
    if not hab:   # Gazebo repeats done, Habitat run still pending: Gazebo columns only
        o = dict(gz_SR=[sr(r) for r in gz], gz_SPL=[spl(r) for r in gz], FP_gz=[count(r, lambda v: v["cls"] == "false_positive") for r in gz],
                 wedged=[count(r, lambda v: v["wedge"]) for r in gz], contacts=st.mean(st.mean(r[k]["collisions"] for k in KEYS) for r in gz))
        out[name] = o
        rows.append([name, "pending", "pending", str(len(gz)), ms(o["gz_SR"]), ms(o["gz_SPL"]), "pending", "—", "—",
                     f"— → {' / '.join(map(str, o['FP_gz']))}", " / ".join(map(str, o["wedged"])), f1(o["contacts"])])
        continue
    href = hab[0]; d, lo, hi = paired(hab, gz, KEYS); ag, pm = per_repeat(href, gz, KEYS)
    o = dict(hab_SR=st.mean(sr(h) for h in hab), hab_SPL=st.mean(spl(h) for h in hab), gz_SR=[sr(r) for r in gz], gz_SPL=[spl(r) for r in gz], dSR=d, dSR_ci=[lo, hi],
             agree=ag, mcnemar=pm, FP_hab=count(href, lambda v: v["cls"] == "false_positive"),
             FP_gz=[count(r, lambda v: v["cls"] == "false_positive") for r in gz], wedged=[count(r, lambda v: v["wedge"]) for r in gz],
             contacts=st.mean(st.mean(r[k]["collisions"] for k in KEYS) for r in gz))
    if nat is not None:
        o["native_SR"] = sr(nat); o["native_SPL"] = spl(nat); o["server_vs_native"] = paired([nat], [href], KEYS)
    out[name] = o
    rows.append([name, f1(o["hab_SR"]) + (f" ({f1(o['native_SR'])})" if nat is not None else ""), f1(o["hab_SPL"]),
                 str(len(gz)), ms(o["gz_SR"]), ms(o["gz_SPL"]), f"{f1(d, True)} [{f1(lo, True)}, {f1(hi, True)}]",
                 " / ".join(f1(x) for x in ag), " / ".join(fmt_p(p) for p in pm), f"{o['FP_hab']} → {' / '.join(map(str, o['FP_gz']))}",
                 " / ".join(map(str, o["wedged"])), f1(o["contacts"])])
HEAD = ["agent", "Habitat SR % (native)", "Habitat SPL %", "Gz repeats", "Gz SR % (mean ± sd)", "Gz SPL %", "ΔSR pp [95 % CI]",
        "agree % per repeat", "McNemar p per repeat", "FP stops Hab → Gz", "wedged eps", "contacts/ep"]
def md(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows])
note = ("Habitat = the agent's own process through the Habitat ROS server (one observation per action); native habitat-lab C0 in "
        "parentheses where it exists. Gazebo = C2-ps (cylinder robot, one observation per action, progress-blocking executor). ΔSR = "
        "Gazebo − Habitat, per-episode success averaged over repeats, 95 % bootstrap CI over the 200 episodes.")
os.makedirs("docs/paper/tables", exist_ok=True)
open("docs/paper/tables/T13_agents.md", "w").write("# T13 Transfer across agents (frozen subset, n = 200)\n\n" + md(HEAD, rows) + "\n\n" + note +
                                                    ("\n\nPending: " + "; ".join(pending) if pending else "") + "\n")

# ---------------------------------------------------------------- T14: wheeled body
steps = {(r["scene"], int(r["index"])): r for r in csv.DictReader(open("logs/gz/path_steps.csv"))} if os.path.exists("logs/gz/path_steps.csv") else {}
drivable = [k for k in KEYS if k in steps and steps[k].get("blocked") == "False"]
c2 = runs("logs/gz/c2s_subset200_r*", "ApexNav C2-ps"); c4 = runs("logs/gz/c4f_subset200_r*", "ApexNav C4-ps")   # c4f: fresh repeats under the final guard rules (2026-10-13)
rows14 = []
if c2 and c4:
    for lab, keys in (("all episodes", KEYS), (f"drivable shortest path", drivable), ("blocked shortest path", [k for k in KEYS if k not in drivable])):
        d, lo, hi = paired(c2, c4, keys)
        rows14.append([lab, str(len(keys)), ms([sr(r, keys) for r in c2]), ms([sr(r, keys) for r in c4]), f"{f1(d, True)} [{f1(lo, True)}, {f1(hi, True)}]",
                       ms([spl(r, keys) for r in c2]), ms([spl(r, keys) for r in c4])])
    out["turtlebot"] = dict(n_drivable=len(drivable), rows=rows14,
                            tipped=[count(r, lambda v: v["tipped"]) for r in c4], fell=[count(r, lambda v: v.get("fell")) for r in c4],
                            wedged_c2=[count(r, lambda v: v["wedge"]) for r in c2],
                            wedged_c4=[count(r, lambda v: v["wedge"]) for r in c4],
                            wall_wedged_c4=[count(r, lambda v: v["blocked"] - v.get("cliff_blocks", 0) >= 10) for r in c4],
                            cliff_held_c4=[count(r, lambda v: v.get("cliff_blocks", 0) >= 10) for r in c4],
                            climb_blocks=[sum(r[k]["climb_blocks"] for k in KEYS) for r in c4], cliff_blocks=[sum(r[k]["cliff_blocks"] for k in KEYS) for r in c4])
H14 = ["episodes", "n", "C2-ps SR % (cylinder)", "C4-ps SR % (TurtleBot)", "ΔSR pp [95 % CI]", "C2-ps SPL %", "C4-ps SPL %"]
open("docs/paper/tables/T14_turtlebot.md", "w").write("# T14 Wheeled body: ApexNav, cylinder (C2-ps) vs TurtleBot 4 with camera mast (C4-ps)\n\n" +
    (md(H14, rows14) + (f"\n\nTip-overs per repeat: {out['turtlebot']['tipped']}; falls down a drop: {out['turtlebot']['fell']}; wedged episodes C2-ps {out['turtlebot']['wedged_c2']}, C4-ps "
                        f"{out['turtlebot']['wedged_c4']} (against walls {out['turtlebot']['wall_wedged_c4']}, held at drops by the cliff guard {out['turtlebot']['cliff_held_c4']}); climb blocks {out['turtlebot']['climb_blocks']}; cliff blocks {out['turtlebot']['cliff_blocks']}.")
     if rows14 else "pending") + "\n")
json.dump(out, open("docs/paper/tables/numbers_agents.json", "w"), indent=1, default=float)

# ---------------------------------------------------------------- T13c: compact main-paper table (agents + wheeled body)
def rng(xs): return str(min(xs)) if min(xs) == max(xs) else f"{min(xs)}–{max(xs)}"
crow = []
for name, *_ in AGENTS:
    o = out.get(name)
    if not o: continue
    hab = f1(o["hab_SR"]) if "hab_SR" in o else "pending"
    gzs = ms(o["gz_SR"]) + ("" if len(o["gz_SR"]) > 1 else f" ({len(o['gz_SR'])} rep.)")
    dsr = f"{f1(o['dSR'], True)} [{f1(o['dSR_ci'][0], True)}, {f1(o['dSR_ci'][1], True)}]" if "dSR" in o else "pending"
    crow.append([f"{name}: Habitat → Gazebo", hab, gzs, dsr, (f"{o['FP_hab']} → " if "FP_hab" in o else "— → ") + rng(o["FP_gz"]), rng(o["wedged"])])
if rows14:
    tb = out["turtlebot"]
    for lab, n_, a, b, d, *_ in rows14:
        short = {"all episodes": "ApexNav: cylinder → TurtleBot", "drivable shortest path": "of which drivable path", "blocked shortest path": "of which a step on the path"}[lab]
        crow.append([f"{short} ({n_})", a.split(" ±")[0], b, d,
                     "" if lab != "all episodes" else rng([count(r, lambda v: v["cls"] == "false_positive") for r in c2]) + " → " + rng([count(r, lambda v: v["cls"] == "false_positive") for r in c4]),
                     "" if lab != "all episodes" else rng(tb["wedged_c2"]) + " → " + rng(tb["wall_wedged_c4"]) + " (+" + rng(tb["cliff_held_c4"]) + ")"])
HC = ["agent: comparison (episodes)", "reference SR %", "test SR %", "ΔSR pp [95 % CI]", "FP stops", "wedged"]
open("docs/paper/tables/T13c_generalisation.md", "w").write("# T13c Other agents and a wheeled body (compact, main paper)\n\n" + md(HC, crow) + "\n\n"
    "Reference / test: Habitat (the agent's process through the Habitat ROS server) / Gazebo C2-ps (cylinder, one observation per action), "
    "and cylinder C2-ps / TurtleBot 4 C4-ps for ApexNav. Test SR mean ± sd over repeats; ΔSR paired over episodes, per-episode success "
    "averaged over repeats. FP stops and wedged episodes per repeat (range).\n")
print(open("docs/paper/tables/T13_agents.md").read()); print(open("docs/paper/tables/T14_turtlebot.md").read())
