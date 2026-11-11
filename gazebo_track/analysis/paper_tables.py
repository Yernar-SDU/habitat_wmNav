#!/usr/bin/env python
"""Paper tables from whatever runs exist (re-run at every milestone; run with the apexnav env python for scipy):
   ~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/paper_tables.py [--out docs/paper/tables]
Produces (Markdown) T2 scene-00861 executor conditions, T3 subset headline (+ paired stats), T4 per category, T5 failure
taxonomy, T9 repeatability, plus paired_subset.csv (per-episode, for F6/F7) and numbers.json (headline numbers for the text).
Statistics fixed in advance (PAPER_PLAN.md §5): 95 % bootstrap CIs (2000 resamples, seed 0), exact McNemar on paired success,
Wilcoxon signed-rank on paired SPL; Gazebo conditions as mean ± sd over repeats; only records passing aggregate.valid()."""
import argparse, csv, glob, json, os, random, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aggregate import load, outcome, frame_distinct_ratio, valid
from parse_apexnav_record import parse
from pair_subset import hab_rows
try:
    from scipy.stats import binomtest, wilcoxon
except Exception:  # stdlib fallback for McNemar only
    binomtest = wilcoxon = None
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
from decimal import Decimal as _D, ROUND_HALF_UP as _HU
def hu(x, sign=False):
    """one decimal, rounded half up (17.15 -> 17.2, 73.25 -> 73.3) so that tables and text agree; -0.0 prints as 0.0"""
    s = str(_D(repr(round(float(x), 9))).quantize(_D("0.1"), rounding=_HU)); s = "0.0" if s == "-0.0" else s
    return ("+" + s if sign and not s.startswith("-") else s)
# ApexNav's Habitat records: the live clone when present, else the copies committed under logs/habitat_records (third_party/ is not in git)
APEX = "gazebo_track/third_party/ApexNav/videos" if os.path.isdir("gazebo_track/third_party/ApexNav/videos") else "logs/habitat_records"
EXPL_STATE = {0: "explore", 1: "search_object", 2: "stucking", 3: "no_frontier", 4: "reach_object"}
CLASSES = ["success", "false_positive", "no_frontier", "stuck", "step_budget", "other"]
CLASS_LABEL = {"success": "success", "false_positive": "false-positive stop", "no_frontier": "no frontier left", "stuck": "stuck (planner)",
               "step_budget": "step budget exhausted", "other": "other / infeasible"}
CAT_NAME = {"tv_monitor": "TV"}   # display name of an HM3D category where it is not a plain word

# ---------------------------------------------------------------- statistics
def boot_ci(vals, n=2000, seed=0):
    if not vals: return (float("nan"), float("nan"))
    r = random.Random(seed); m = sorted(st.mean(r.choices(vals, k=len(vals))) for _ in range(n))
    return m[int(0.025 * n)], m[int(0.975 * n) - 1]

def mcnemar_p(b, c):
    """exact two-sided McNemar: b = successes only in A, c = only in B."""
    n = b + c
    if n == 0: return 1.0
    if binomtest: return binomtest(min(b, c), n, 0.5, alternative="two-sided").pvalue
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)

def wilcoxon_p(x, y):
    d = [a - b for a, b in zip(x, y) if abs(a - b) > 1e-9]
    if len(d) < 6 or wilcoxon is None: return float("nan")
    try: return wilcoxon(x, y, zero_method="wilcox").pvalue
    except Exception: return float("nan")

def pct(v): return f"{hu(100*v)}"
def pct_ci(vals):
    lo, hi = boot_ci(vals); return f"{pct(st.mean(vals))} [{pct(lo)}, {pct(hi)}]"
def fmt_p(p): return "—" if p != p else (f"{p:.3f}" if p >= 0.001 else "<0.001")

# ---------------------------------------------------------------- loading
def load_gz(run_dir):
    """valid Gazebo records; frame hashing only for records that lack the rgb_frames counters (early runs)."""
    if not os.path.isdir(run_dir): return []
    recs = load(run_dir, check_frames=False); out = []
    for r in recs:
        if r.get("rgb_frames") is None:
            r["_frame_distinct"] = frame_distinct_ratio(r["_file"], r); r["_valid"] = valid(r)
        if r["_valid"]: out.append(r)
    return out

def hab_class(result):
    s = result.lower()
    if s == "success": return "success"
    if "false positive" in s: return "false_positive"
    if "stepout" in s: return "step_budget"
    if "no frontier" in s: return "no_frontier"
    if "stucking" in s: return "stuck"
    return "other"

def agent_of(r):
    """agent that produced a record (field `agent` since 2026-10-06; earlier VLFM runs are recognised by their run name)"""
    return r.get("agent") or ("vlfm" if "/vlfm_" in r.get("_file", "") else "apexnav")

def gz_class(r):
    o = outcome(r)
    if o == "success": return "success"
    if o == "timeout": return "step_budget"
    if o == "false_stop":
        if agent_of(r) == "vlfm":   # VLFM's stop reason (/ros/expl_result): 1 target within its PointNav stop radius, 2 no frontier, 3 map edge
            return {1: "false_positive", 2: "no_frontier", 3: "other"}.get(r.get("expl_result"), "false_positive")
        return {4: "false_positive", 2: "stuck", 3: "no_frontier"}.get(r.get("expl_state"), "false_positive")
    return "other"

def gz_norm(r, scene):  # common per-episode row
    return dict(scene=scene, index=int(r["index"]), category=r["category"], success=bool(r["success"]), spl=float(r["spl"]),
                soft_spl=float(r["soft_spl"]), dtg=min(float(r["distance_to_goal"]), 99.0), steps=r["steps"], collisions=r["collisions"],
                blocked=r.get("blocked_forward", 0), wall=r["wall_time"], cls=gz_class(r), wedge=r.get("blocked_forward", 0) >= 10,
                agent=agent_of(r), tipped=bool(r.get("tipped")), fell=bool(r.get("fell")), climb_blocks=r.get("climb_blocks", 0), cliff_blocks=r.get("cliff_blocks", 0),
                turn_cliff_blocks=r.get("turn_cliff_blocks", 0))

def hab_norm(r, scene, index):
    return dict(scene=scene, index=index, category=r["category"], success=bool(r["success"]), spl=float(r["spl"]), soft_spl=float(r["soft_spl"]),
                dtg=min(float(r["distance_to_goal"]), 99.0), steps=None, collisions=None, blocked=None, wall=r["time_s"], cls=hab_class(r["result"]), wedge=False)

def per_episode_time(rows):
    """ApexNav's 'seconds spend in this task' is cumulative over the run: per-episode wall = difference of consecutive values."""
    prev = 0.0
    for r in sorted(rows, key=lambda r: r["task_no"]):
        t = r["time_s"] or 0.0; r["time_s"] = max(t - prev, 0.0); prev = t
    return rows

def habitat_subset(record, subset):
    per_scene = {}
    for e in subset["episodes"]: per_scene.setdefault(e["scene_id"], []).append(e)
    rows = {}
    for r in per_episode_time(hab_rows(record)):
        lst = per_scene.get(r["scene_id"], []); k = int(r["episode_id"]) if str(r["episode_id"]).isdigit() else -1
        if 0 <= k < len(lst): rows[(r["scene_id"], int(lst[k]["index"]))] = hab_norm(r, r["scene_id"], int(lst[k]["index"]))
    return rows

def habitat_00861(record):
    order = {o["task_no"]: o["index"] for o in json.load(open("data/gazebo/episodes/GLAQ4DNUx5U.habitat_order.json"))}
    return {("00861-GLAQ4DNUx5U", order[r["task_no"]]): hab_norm(r, "00861-GLAQ4DNUx5U", order[r["task_no"]]) for r in per_episode_time(parse(record)) if r["task_no"] in order}

def gazebo_run(run_dir):
    return {(r["_scene"], int(r["index"])): gz_norm(r, r["_scene"]) for r in load_gz(run_dir)}

# ---------------------------------------------------------------- table pieces
def cond_row(name, rows, ref=None):
    """summary row; if ref (dict of the same keys) is given, add paired agreement / McNemar / Wilcoxon on common episodes."""
    vals = list(rows.values()); s = [1.0 if v["success"] else 0.0 for v in vals]; p = [v["spl"] for v in vals]
    cells = [name, str(len(vals)), pct_ci(s), pct_ci(p), pct(st.mean(v["soft_spl"] for v in vals)), f"{st.mean(v['dtg'] for v in vals):.2f}"]
    cells += [f"{hu(st.mean(v['collisions'] for v in vals))}" if vals[0]["collisions"] is not None else "—",
              f"{hu(st.mean(v['blocked'] for v in vals))}" if vals[0]["blocked"] is not None else "—",
              f"{st.mean(v['wall'] for v in vals):.0f}"]
    if ref is not None:
        common = sorted(set(rows) & set(ref))
        if common:
            a = [ref[k]["success"] for k in common]; b = [rows[k]["success"] for k in common]
            ho = sum(x and not y for x, y in zip(a, b)); go = sum(y and not x for x, y in zip(a, b))
            cells += [str(len(common)), pct(st.mean(x == y for x, y in zip(a, b))), f"{ho} / {go}", fmt_p(mcnemar_p(ho, go)),
                      fmt_p(wilcoxon_p([ref[k]["spl"] for k in common], [rows[k]["spl"] for k in common]))]
        else: cells += ["0", "—", "—", "—", "—"]
    return cells

HEAD = ["condition", "n", "SR % [95 % CI]", "SPL % [95 % CI]", "SoftSPL %", "DTG m", "contacts/ep", "blocked fwd/ep", "wall s/ep"]
HEAD_P = HEAD + ["paired n", "agree %", "Hab-only / Gz-only", "McNemar p", "Wilcoxon p (SPL)"]

def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]; return "\n".join(out) + "\n"

def mean_sd_row(name, runs, ref):
    """mean ± sd across repeats of the per-run SR / SPL / SoftSPL / contacts / blocked (each run on its own valid set)."""
    if len(runs) < 2: return None
    def ms(f): xs = [f(list(r.values())) for r in runs]; return f"{hu(st.mean(xs))} ± {hu(st.stdev(xs))}"
    cells = [name, "/".join(str(len(r)) for r in runs), ms(lambda v: 100 * st.mean(x["success"] for x in v)), ms(lambda v: 100 * st.mean(x["spl"] for x in v)),
             ms(lambda v: 100 * st.mean(x["soft_spl"] for x in v)), ms(lambda v: st.mean(x["dtg"] for x in v)), ms(lambda v: st.mean(x["collisions"] for x in v)),
             ms(lambda v: st.mean(x["blocked"] for x in v)), ms(lambda v: st.mean(x["wall"] for x in v))]
    # pooled paired comparison: per episode, Gazebo success = mean over the repeats that have it (fractional), agreement = all repeats agree with Habitat
    common = sorted(k for k in ref if any(k in r for r in runs))
    if common:
        gz_mean = [st.mean(r[k]["success"] for r in runs if k in r) for k in common]; a = [ref[k]["success"] for k in common]
        agree = st.mean(abs(float(x) - y) < 1e-9 for x, y in zip(a, gz_mean))
        cells += [str(len(common)), pct(agree) + " (all repeats)", f"pooled ΔSR {hu(100*(st.mean(gz_mean)-st.mean(a)), True)}", "—", "—"]
    else: cells += ["0", "—", "—", "—", "—"]
    return cells


def spearman(x, y):
    """rank correlation, average ranks for ties (per-scene SR correlation quoted in §6.3)"""
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]: j += 1
            for t in range(i, j + 1): r[order[t]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = rank(x), rank(y); mx = sum(rx) / len(rx); my = sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) ** 0.5) * (sum((b - my) ** 2 for b in ry) ** 0.5)
    return num / den if den else float("nan")

def scene_rho(ref, run, keys):
    """per-scene success rates of two conditions -> Spearman rho over scenes"""
    import collections
    h, g = collections.defaultdict(list), collections.defaultdict(list)
    for k in keys:
        h[k[0]].append(float(ref[k]["success"])); g[k[0]].append(float(run[k]["success"]) if not isinstance(run[k]["success"], float) else run[k]["success"])
    sc = sorted(h)
    return spearman([sum(h[s]) / len(h[s]) for s in sc], [sum(g[s]) / len(g[s]) for s in sc]), len(sc)

def taxonomy_table(conds, group=True):
    """conds: list of (name, rows). With group=True, repeats of one condition family (names differing only in a trailing ' rN')
    share one column whose cells join the per-repeat counts with ' / '."""
    import re as _re
    if group:
        fams = []
        for n, rows in conds:
            f = _re.sub(r"\s*r\d+$", "", n); f = {"Gazebo C2": "Gazebo C2 (r1 / r2 / r3)"}.get(f, f)
            if fams and fams[-1][0] == f: fams[-1][1].append(rows)
            else: fams.append((f, [rows]))
        head = ["failure class"] + [f for f, _ in fams]; body = []
        for c in CLASSES: body.append([CLASS_LABEL[c]] + [" / ".join(str(sum(1 for v in r.values() if v["cls"] == c)) for r in rs) for _, rs in fams])
        body.append(["*wedged episodes, any outcome (≥10 blocked fwd)*"] + [" / ".join(str(sum(1 for v in r.values() if v["wedge"])) for r in rs) if any(v["blocked"] is not None for r in rs for v in r.values()) else "—" for _, rs in fams])
        body.append(["**n**"] + [" / ".join(str(len(r)) for r in rs) for _, rs in fams]); return md_table(head, body)
    head = ["failure class"] + [n for n, _ in conds]; body = []
    for c in CLASSES:
        body.append([CLASS_LABEL[c]] + [str(sum(1 for v in rows.values() if v["cls"] == c)) for _, rows in conds])
    body.append(["*wedged episodes, any outcome (≥10 blocked forwards)*"] + [str(sum(1 for v in rows.values() if v["wedge"])) if any(v["blocked"] is not None for v in rows.values()) else "—" for _, rows in conds])
    body.append(["**n**"] + [str(len(rows)) for _, rows in conds]); return md_table(head, body)

def category_table(ref, runs):
    cats = sorted({v["category"] for v in ref.values()}); head = ["category", "n (paired)", "SR Habitat", "SR Gazebo (mean of repeats)", "per repeat", "SPL Habitat", "SPL Gazebo"]
    body = []
    for c in cats:
        keys = [k for k, v in ref.items() if v["category"] == c and any(k in r for r in runs)]
        if not keys: continue
        gs = [st.mean(r[k]["success"] for r in runs if k in r) for k in keys]; gp = [st.mean(r[k]["spl"] for r in runs if k in r) for k in keys]
        per = " / ".join(pct(st.mean(r[k]["success"] for k in keys if k in r)) if any(k in r for k in keys) else "—" for r in runs)
        body.append([CAT_NAME.get(c, c), str(len(keys)), pct(st.mean(ref[k]["success"] for k in keys)), pct(st.mean(gs)), per, pct(st.mean(ref[k]["spl"] for k in keys)), pct(st.mean(gp))])
    return md_table(head, body)

def repeat_table(runs, names, ref=None):
    if len(runs) < 2: return "_fewer than two repeats so far_\n"
    common = sorted(set.intersection(*[set(r) for r in runs])); head = ["", *names]; body = []
    for i, (ri, ni) in enumerate(zip(runs, names)):
        row = [ni]
        for j, rj in enumerate(runs):
            row.append("—" if i == j else pct(st.mean(ri[k]["success"] == rj[k]["success"] for k in common)))
        body.append(row)
    out = f"Pairwise outcome agreement (%) over the {len(common)} episodes common to all repeats:\n\n" + md_table(head, body)
    ident = st.mean(len({r[k]["success"] for r in runs}) == 1 for k in common) if common else float("nan")
    spl_sd = st.mean(st.pstdev([r[k]["spl"] for r in runs]) for k in common) if common else float("nan")
    out += f"\nEpisodes with identical outcome in all {len(runs)} repeats: {pct(ident)} %; mean per-episode SPL sd across repeats: {hu(100*spl_sd)} points.\n"
    if ref:
        ck = [k for k in common if k in ref]
        if ck:
            out += "Agreement of each repeat with Habitat C0 on the same episodes: " + ", ".join(f"{n} {pct(st.mean(r[k]['success'] == ref[k]['success'] for k in ck))} %" for r, n in zip(runs, names)) + f" (n = {len(ck)}).\n"
    return out


def pearson(x, y):
    n = len(x)
    if n < 3: return float("nan")
    mx, my = st.mean(x), st.mean(y); sx = (sum((a - mx) ** 2 for a in x)) ** 0.5; sy = (sum((b - my) ** 2 for b in y)) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else float("nan")

def restrict(rows, keys): return {k: v for k, v in rows.items() if k in keys}

def ablation_table(ref, base_runs, variants, keys):
    """T6: base_runs = list of C2 repeat dicts (restricted to the ablation episodes), variants = {name: [run dicts]}."""
    head = ["collision model (3 repeats)", "n/repeat", "SR %", "SPL %", "contacts/ep", "blocked/ep", "wedged/repeat", "agree Hab %", "Hab-only / Gz-only"]
    body = []
    def row(name, runs):
        runs = [restrict(r, keys) for r in runs]; runs = [r for r in runs if r]
        if not runs: return None
        f = lambda g: (lambda xs: f"{hu(st.mean(xs))} ± {hu(st.stdev(xs))}" if len(xs) > 1 else f"{hu(xs[0])}")([g(list(r.values())) for r in runs])
        common = [k for k in keys if k in ref and all(k in r for r in runs)]
        agree = st.mean(st.mean(r[k]["success"] == ref[k]["success"] for k in common) for r in runs) if common else float("nan")
        ho = sum(sum(ref[k]["success"] and not r[k]["success"] for k in common) for r in runs); go = sum(sum(r[k]["success"] and not ref[k]["success"] for k in common) for r in runs)
        return [name, "/".join(str(len(r)) for r in runs), f(lambda v: 100 * st.mean(x["success"] for x in v)), f(lambda v: 100 * st.mean(x["spl"] for x in v)),
                f(lambda v: st.mean(x["collisions"] for x in v)), f(lambda v: st.mean(x["blocked"] for x in v)), f(lambda v: sum(x["wedge"] for x in v)), pct(agree), f"{ho} / {go}"]
    hab = restrict(ref, keys)
    body.append(["Habitat C0 (reference)", str(len(hab)), pct(st.mean(v["success"] for v in hab.values())), pct(st.mean(v["spl"] for v in hab.values())), "—", "—", "—", "—", "—"])
    r = row("decimated mesh, r 0.18 m, clearance 0.10 m (baseline)", base_runs)
    if r: body.append(r)
    for name, runs in variants.items():
        r = row(name, runs)
        if r: body.append(r)
    return md_table(head, body)

def eb_table(root="logs/eb/subset20"):
    """T8: renderer comparison per scene and pooled from render_parity.py pairs.json."""
    rows = []; pooled = dict(ssim=[], ssim_m=[], mad=[], mad_m=[], gain=[], dh=[], dg=[], dgm=[], jac=[], ident=[], adiff=[], adiff_m=[])
    for f in sorted(glob.glob(os.path.join(root, "*", "pairs.json"))):
        P = json.load(open(f)); sc = os.path.basename(os.path.dirname(f))[:5]
        h = [p["cos_hab"][k] for p in P for k in p["cos_hab"]]; g = [p["cos_gz"][k] for p in P for k in p["cos_hab"]]; gm = [p["cos_gz_matched"][k] for p in P for k in p["cos_hab"]]
        jac = [len(set(p["yolo_hab"]) & set(p["yolo_gz"])) / len(set(p["yolo_hab"]) | set(p["yolo_gz"])) if (set(p["yolo_hab"]) | set(p["yolo_gz"])) else 1.0 for p in P]
        ident = [set(p["yolo_hab"]) == set(p["yolo_gz"]) for p in P]
        rows.append([sc, str(len(P)), f"{st.mean(p['ssim'] for p in P):.2f} / {st.mean(p['ssim_matched'] for p in P):.2f}", f"{st.mean(p['mad'] for p in P):.0f} / {st.mean(p['mad_matched'] for p in P):.0f}",
                     f"{st.mean(p['brightness_gain'] for p in P):.2f}", f"{st.mean(abs(a - b) for a, b in zip(h, g)):.3f} / {st.mean(abs(a - b) for a, b in zip(h, gm)):.3f}",
                     f"{pearson(h, g):.2f} / {pearson(h, gm):.2f}", f"{st.mean(g) - st.mean(h):+.3f} / {st.mean(gm) - st.mean(h):+.3f}", f"{st.mean(jac):.2f}", pct(st.mean(ident))])
        pooled["ssim"] += [p["ssim"] for p in P]; pooled["ssim_m"] += [p["ssim_matched"] for p in P]; pooled["mad"] += [p["mad"] for p in P]; pooled["mad_m"] += [p["mad_matched"] for p in P]
        pooled["gain"] += [p["brightness_gain"] for p in P]; pooled["dh"] += h; pooled["dg"] += g; pooled["dgm"] += gm; pooled["jac"] += jac; pooled["ident"] += ident
    if not rows: return "_no renderer-study data_\n"
    h, g, gm = pooled["dh"], pooled["dg"], pooled["dgm"]
    ym = os.path.join(root, "yolo_matched.json")
    if os.path.exists(ym):
        Y = json.load(open(ym)); jac = lambda a, b: (len(set(a) & set(b)) / len(set(a) | set(b))) if (set(a) | set(b)) else 1.0
        cats = ["bed", "chair", "potted plant", "couch", "toilet", "tv"]
        eb_table.extra = (f"\nYOLOv7 on the brightness-matched Gazebo renders ({len(Y)} poses, `yolo_matched.py`): label sets identical to Habitat on "
                 f"{pct(st.mean(set(o['yolo_hab']) == set(o['yolo_gz_matched']) for o in Y))} % of poses (raw {pct(st.mean(set(o['yolo_hab']) == set(o['yolo_gz']) for o in Y))} %), "
                 f"mean Jaccard {st.mean(jac(o['yolo_hab'], o['yolo_gz_matched']) for o in Y):.2f} (raw {st.mean(jac(o['yolo_hab'], o['yolo_gz']) for o in Y):.2f}). "
                 f"Target-class labels present only in the Gazebo render: raw {sum(1 for o in Y for c in cats if c in o['yolo_gz'] and c not in o['yolo_hab'])}, matched {sum(1 for o in Y for c in cats if c in o['yolo_gz_matched'] and c not in o['yolo_hab'])}; "
                 f"only in the Habitat render: raw {sum(1 for o in Y for c in cats if c in o['yolo_hab'] and c not in o['yolo_gz'])}, matched {sum(1 for o in Y for c in cats if c in o['yolo_hab'] and c not in o['yolo_gz_matched'])}.\n")
    rows.append(["**all**", str(len(pooled["ssim"])), f"{st.mean(pooled['ssim']):.2f} / {st.mean(pooled['ssim_m']):.2f}", f"{st.mean(pooled['mad']):.0f} / {st.mean(pooled['mad_m']):.0f}", f"{st.mean(pooled['gain']):.2f}",
                 f"{st.mean(abs(a - b) for a, b in zip(h, g)):.3f} / {st.mean(abs(a - b) for a, b in zip(h, gm)):.3f}", f"{pearson(h, g):.2f} / {pearson(h, gm):.2f}", f"{st.mean(g) - st.mean(h):+.3f} / {st.mean(gm) - st.mean(h):+.3f}",
                 f"{st.mean(pooled['jac']):.2f}", pct(st.mean(pooled['ident']))])
    head = ["scene", "poses", "SSIM raw / brightness-matched", "MAD (8-bit) raw / matched", "gain Gz→Hab", "BLIP-2 |Δcos| raw / matched", "BLIP-2 corr raw / matched", "BLIP-2 mean shift (Gz−Hab) raw / matched", "YOLO label Jaccard", "identical label sets %"]
    return md_table(head, rows)

# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="docs/paper/tables"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    subset = json.load(open("data/gazebo/subset200.json")); numbers = {}
    W = lambda name, text: open(os.path.join(a.out, name), "w").write(text)

    # ---- T2: scene 00861 executor conditions
    c0 = habitat_00861(f"{APEX}/c0_GLAQ4DNUx5U/record.txt")
    conds = [("Habitat C0 (sliding off)", c0)]
    if os.path.exists(f"{APEX}/c1_GLAQ4DNUx5U/record.txt"): conds.append(("Habitat C1 (sliding on)", habitat_00861(f"{APEX}/c1_GLAQ4DNUx5U/record.txt")))
    for name, d in [("Gazebo, contact-abort executor", "logs/gz/c2_gt_00861"), ("Gazebo, final executor", "logs/gz/c2p_gt_00861"), ("Gazebo, final executor (repeat)", "logs/gz/c2p_rep2_gt_00861")]:
        rows = gazebo_run(d)
        if rows: conds.append((name, rows))
    t2 = "# T2 — Scene 00861 (GLAQ4DNUx5U), 28 episodes, ApexNav: executor conditions\n\n"
    t2 += "Paired columns compare each condition with Habitat C0 on identical episodes (exact McNemar on success; Wilcoxon signed-rank on SPL).\n\n"
    t2 += md_table(HEAD_P, [cond_row(n, r, c0 if n != conds[0][0] else None) if n != conds[0][0] else cond_row(n, r) + ["—"] * 5 for n, r in conds])
    t2 += "\n## Failure taxonomy (T5a)\n\n" + taxonomy_table(conds, group=False)
    gz_final = [r for n, r in conds if n.startswith("Gazebo, final")]
    if len(gz_final) >= 2: t2 += "\n## Repeatability of the final executor (T9a)\n\n" + repeat_table(gz_final, ["final", "final (repeat)"], c0)
    W("T2_scene00861.md", t2)
    numbers["scene00861"] = {n: {"n": len(r), "SR": round(100 * st.mean(v["success"] for v in r.values()), 1), "SPL": round(100 * st.mean(v["spl"] for v in r.values()), 1)} for n, r in conds}

    # ---- T3/T4/T5/T9: frozen subset
    ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", subset)
    hab_reps = [habitat_subset(f, subset) for f in sorted(glob.glob(f"{APEX}/c0_subset200_rep*/record.txt"))]
    run_dirs = sorted(d for d in glob.glob("logs/gz/c2p_subset200_r*") if os.path.isdir(d)); runs = [gazebo_run(d) for d in run_dirs]; names = [os.path.basename(d) for d in run_dirs]
    runs, names = zip(*[(r, n) for r, n in zip(runs, names) if r]) if any(runs) else ((), ())
    runs, names = list(runs), list(names)
    t3 = f"# T3 — Frozen subset ({subset['n']} episodes, {len(subset['per_scene'])} scenes), ApexNav: Habitat C0 vs Gazebo C2 (final executor, GT pose)\n\n"
    t3 += "Each Gazebo repeat is summarised on its own valid records; paired columns use the episodes it shares with Habitat C0. "
    t3 += "The mean ± sd row treats each repeat as one draw. Incomplete repeats are marked with their n.\n\n"
    body = [cond_row("Habitat C0", ref) + ["—"] * 5]
    for r, n in zip(hab_reps, [f"Habitat C0 repeat {i+1}" for i in range(len(hab_reps))]): body.append(cond_row(n, r, ref))
    for r, n in zip(runs, names): body.append(cond_row(f"Gazebo C2 {n[-2:]}" + ("" if len(r) >= subset["n"] else f" (in progress)"), r, ref))
    ms = mean_sd_row("Gazebo C2 mean ± sd over repeats", runs, ref)
    if ms: body.append(ms)
    c3 = gazebo_run("logs/gz/c3p_subset200_r1")
    if c3: body.append(cond_row("Gazebo C3 (slam pose) r1" + ("" if len(c3) >= subset["n"] else " (in progress)"), c3, ref))
    c2c = gazebo_run("logs/gz/c2c_subset200_r1")
    if c2c: body.append(cond_row("Gazebo, contact-abort executor (ablation) r1" + ("" if len(c2c) >= subset["n"] else " (in progress)"), c2c, ref))
    c2g = [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2g_subset200_r*")) if os.path.isdir(d)]; c2g = [r for r in c2g if r]
    for i, r in enumerate(c2g, 1): body.append(cond_row(f"Gazebo C2, exposure-matched bridge r{i}" + ("" if len(r) >= subset["n"] else f" (in progress)"), r, ref))
    c2h = [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2h_subset200_r*")) if os.path.isdir(d)]; c2h = [r for r in c2h if r]
    for i, r in enumerate(c2h, 1): body.append(cond_row(f"Gazebo C2-hr, Habitat renderer (render swap) r{i}" + ("" if len(r) >= subset["n"] else f" (in progress)"), r, ref))
    c2s = [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2s_subset200_r*")) if os.path.isdir(d)]; c2s = [r for r in c2s if r]
    for i, r in enumerate(c2s, 1): body.append(cond_row(f"Gazebo C2-ps, one observation per step r{i}" + ("" if len(r) >= subset["n"] else f" (in progress)"), r, ref))
    t3 += md_table(HEAD_P, body)
    if runs:
        t3 += "\n# T4 — Per-category success on the paired episodes\n\n" + category_table(ref, runs)
        t3 += "\n# T5 — Failure taxonomy on the subset\n\nHabitat classes come from ApexNav's own `result` string (its `[stepout]/[stucking]/[no frontier] false negative` variants are folded into the bracketed class); Gazebo classes from the evaluator outcome and the planner's final state (`reach_object` → false-positive stop, `stucking`, `no_frontier`; step budget = 500 steps).\n\n"
        t5conds = [("Habitat C0", ref)] + [(f"Gazebo C2 {n[-2:]}", r) for r, n in zip(runs, names)] + ([("Gazebo C3 slam r1", c3)] if c3 else []) + ([("Gz contact-abort r1", c2c)] if c2c else []) + [(f"Gz C2 exposure-matched r{i}", r) for i, r in enumerate(c2g, 1) if len(r) >= subset["n"]] + [(f"Gz C2-hr Habitat render r{i}", r) for i, r in enumerate(c2h, 1) if len(r) >= subset["n"]] + [(f"Gz C2-ps 1 obs/step r{i}", r) for i, r in enumerate(c2s, 1) if len(r) >= subset["n"]]
        t3 += taxonomy_table(t5conds)
        t3 += "\n# T9 — Repeatability across Gazebo repeats\n\n" + repeat_table(runs, [n[-2:] for n in names], ref)
        if hab_reps:   # Habitat-side repeatability: the same real-time planner drives Habitat too
            for hi, hr in enumerate(hab_reps, 1):
                common = sorted(set(ref) & set(hr)); agree = st.mean(ref[k]["success"] == hr[k]["success"] for k in common)
                spl_sd = st.mean(st.pstdev([ref[k]["spl"], hr[k]["spl"]]) for k in common)
                gz_pair = st.mean(st.mean(a[k]["success"] == b[k]["success"] for k in common if k in a and k in b) for i, a in enumerate(runs) for b in runs[i + 1:]) if len(runs) > 1 else float("nan")
                t3 += f"\nHabitat C0 vs Habitat C0 repeat {hi} (n = {len(common)}): outcome agreement {pct(agree)} %, SR {pct(st.mean(ref[k]['success'] for k in common))} vs {pct(st.mean(hr[k]['success'] for k in common))} %, mean per-episode SPL sd {hu(100*spl_sd)} points (Gazebo repeats: pairwise agreement {pct(gz_pair)} %).\n"
                numbers.setdefault("habitat_repeat", {})[f"rep{hi}"] = {"n": len(common), "agree": round(100 * agree, 1), "SR": round(100 * st.mean(hr[k]["success"] for k in common), 1), "SPL": round(100 * st.mean(hr[k]["spl"] for k in common), 1), "spl_sd": round(100 * spl_sd, 1)}
        # T5b: change of each failure class vs Habitat, mean over repeats, in percentage points of the 200 episodes
        n_ep = len(ref); body = []
        for c in CLASSES:
            hab_c = sum(1 for v in ref.values() if v["cls"] == c); gz_c = [sum(1 for v in r.values() if v["cls"] == c) for r in runs]
            body.append([CLASS_LABEL[c], str(hab_c), " / ".join(map(str, gz_c)), f"{hu(100 * (st.mean(gz_c) - hab_c) / n_ep, True)}"] + ([str(sum(1 for v in c3.values() if v["cls"] == c)), f"{hu(100 * (sum(1 for v in c3.values() if v['cls'] == c) - hab_c) / n_ep, True)}"] if c3 else []))
        t3 += "\n## T5b — Where the success-rate gap comes from (percentage points of the 200 episodes)\n\n" + md_table(["class", "Habitat C0", "Gazebo C2 r1 / r2 / r3", "Δ C2 mean − Habitat (pp)"] + (["Gazebo C3", "Δ C3 − Habitat (pp)"] if c3 else []), body)
        if c3:
            # T7: pose source — C3 vs each C2 repeat on identical episodes
            head = ["comparison", "n", "SR A", "SR B", "agree %", "A-only / B-only", "McNemar p", "Wilcoxon p (SPL)"]; body = []
            for r, n in zip(runs, names):
                common = sorted(set(r) & set(c3)); sa = [r[k]["success"] for k in common]; sb = [c3[k]["success"] for k in common]
                ao = sum(x and not y for x, y in zip(sa, sb)); bo = sum(y and not x for x, y in zip(sa, sb))
                body.append([f"C2 {n[-2:]} (GT pose) vs C3 r1 (SLAM pose)", str(len(common)), pct(st.mean(sa)), pct(st.mean(sb)), pct(st.mean(x == y for x, y in zip(sa, sb))), f"{ao} / {bo}", fmt_p(mcnemar_p(ao, bo)), fmt_p(wilcoxon_p([r[k]["spl"] for k in common], [c3[k]["spl"] for k in common]))])
            cats = sorted({v["category"] for v in ref.values()})
            body2 = [[CAT_NAME.get(c, c), str(sum(1 for v in c3.values() if v["category"] == c)), pct(st.mean(v["success"] for v in ref.values() if v["category"] == c)), pct(st.mean(st.mean(r[k]["success"] for r in runs if k in r) for k in ref if ref[k]["category"] == c and any(k in r for r in runs))), pct(st.mean(v["success"] for v in c3.values() if v["category"] == c))] for c in cats]
            t3 += "\n# T7 — Pose source: ground truth (C2) vs SLAM Toolbox (C3)\n\nSummary rows are in T3; here the paired comparison of C3 with each C2 repeat and the per-category success.\n\n" + md_table(head, body) + "\n" + md_table(["category", "n", "SR Habitat", "SR C2 (mean of repeats)", "SR C3 SLAM"], body2)
    W("T3_subset.md", t3)

    # ---- T6: collision-model ablation on the 3-scene subset
    if os.path.exists("data/gazebo/subset_col3.json"):
        col = json.load(open("data/gazebo/subset_col3.json")); keys = [(e["scene_id"], int(e["index"])) for e in col["episodes"]]
        variants = {"full-res mesh, r 0.18 m, clearance 0.20 m": [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2p_col3_c20fc_r*"))],
                    "full-res mesh, r 0.23 m (navmesh radius), clearance 0.20 m": [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2p_col3_r23fc_r*"))]}
        t6 = f"# T6 — Collision-model ablation ({col['n']} episodes on scenes {', '.join(s[:5] for s in sorted(col['per_scene']))}, progress executor, GT pose, 3 repeats each)\n\n"
        t6 += "The baseline rows are the same episodes taken from the three subset repeats. Wedged = episodes with ≥ 10 blocked forwards.\n\n" + ablation_table(ref, runs, variants, keys)
        W("T6_collision.md", t6); print(t6)
    # ---- T8: renderer comparison
    t8 = "# T8 — Renderer comparison (E-B): Habitat vs Gazebo renders at identical poses, 20 scenes × 12 navigable poses\n\n"
    eb_table.extra = ""
    t8 += "Per pose: SSIM and mean absolute pixel difference (raw, and after matching Gazebo's brightness to Habitat by one global gain), BLIP-2 ITM cosine scores for the six category prompts (|Δ| per prompt, Pearson correlation over all pose×prompt pairs, mean shift), YOLOv7 label-set agreement (Jaccard; fraction of poses with identical label sets).\n\n" + eb_table() + eb_table.extra
    W("T8_renderer.md", t8); print(t8)

    # ---- paired CSV for figures
    keys = sorted(set(ref) | set().union(*[set(r) for r in runs]) if runs else set(ref))
    with open(os.path.join(a.out, "paired_subset.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["scene", "index", "category", "hab_success", "hab_spl", "hab_cls"] + sum([[f"gz_success_{n[-2:]}", f"gz_spl_{n[-2:]}", f"gz_cls_{n[-2:]}", f"gz_blocked_{n[-2:]}", f"gz_contacts_{n[-2:]}"] for n in names], []))
        for k in keys:
            h = ref.get(k); row = [k[0], k[1], (h or next((r[k] for r in runs if k in r), {})).get("category"), h and int(h["success"]), h and round(h["spl"], 3), h and h["cls"]]
            for r in runs:
                g = r.get(k); row += [g and int(g["success"]), g and round(g["spl"], 3), g and g["cls"], g and g["blocked"], g and g["collisions"]]
            w.writerow(row)
    # ---- headline numbers
    numbers["subset"] = {"habitat_C0": {"n": len(ref), "SR": round(100 * st.mean(v["success"] for v in ref.values()), 1), "SPL": round(100 * st.mean(v["spl"] for v in ref.values()), 1)}}
    for r, n in zip(runs, names):
        common = sorted(set(r) & set(ref)); a_ = [ref[k]["success"] for k in common]; b_ = [r[k]["success"] for k in common]
        numbers["subset"][n] = {"n_valid": len(r), "SR": round(100 * st.mean(v["success"] for v in r.values()), 1), "SPL": round(100 * st.mean(v["spl"] for v in r.values()), 1),
                                "paired_n": len(common), "SR_hab_paired": round(100 * st.mean(a_), 1) if common else None, "SR_gz_paired": round(100 * st.mean(b_), 1) if common else None,
                                "agree": round(100 * st.mean(x == y for x, y in zip(a_, b_)), 1) if common else None,
                                "hab_only": sum(x and not y for x, y in zip(a_, b_)), "gz_only": sum(y and not x for x, y in zip(a_, b_)),
                                "mcnemar_p": round(mcnemar_p(sum(x and not y for x, y in zip(a_, b_)), sum(y and not x for x, y in zip(a_, b_))), 4) if common else None}
    for name, rr in [("contact_abort_r1", c2c)] + [(f"exposure_r{i}", r) for i, r in enumerate(c2g, 1)] + [(f"renderswap_r{i}", r) for i, r in enumerate(c2h, 1)] + [(f"perstep_r{i}", r) for i, r in enumerate(c2s, 1)]:
        if rr:
            common = sorted(set(rr) & set(ref)); a_ = [ref[k]["success"] for k in common]; b_ = [rr[k]["success"] for k in common]
            numbers["subset"][name] = {"n_valid": len(rr), "SR": round(100 * st.mean(v["success"] for v in rr.values()), 1), "SPL": round(100 * st.mean(v["spl"] for v in rr.values()), 1),
                                       "wedged": sum(1 for v in rr.values() if v["wedge"]), "blocked_per_ep": round(st.mean(v["blocked"] for v in rr.values()), 1), "contacts_per_ep": round(st.mean(v["collisions"] for v in rr.values()), 1),
                                       "agree": round(100 * st.mean(x == y for x, y in zip(a_, b_)), 1) if common else None, "hab_only": sum(x and not y for x, y in zip(a_, b_)), "gz_only": sum(y and not x for x, y in zip(a_, b_)),
                                       "classes": {c: sum(1 for v in rr.values() if v["cls"] == c) for c in CLASSES}}
    # per-scene rank correlation between the simulators (quoted in §6.3)
    try:
        keys_c2 = sorted(k for k in ref if all(k in r for r in runs))
        gz_mean = {k: {"success": st.mean(float(r[k]["success"]) for r in runs)} for k in keys_c2}
        rho, nsc = scene_rho(ref, gz_mean, keys_c2); numbers["subset"]["scene_rho_c2"] = round(rho, 3); numbers["subset"]["scene_rho_n"] = nsc
        if c3:
            k3 = sorted(k for k in ref if k in c3); numbers["subset"]["scene_rho_c3"] = round(scene_rho(ref, c3, k3)[0], 3)
    except Exception as e:
        print("scene rho skipped:", e)
    json.dump(numbers, open(os.path.join(a.out, "numbers.json"), "w"), indent=1)
    print(open(os.path.join(a.out, "T2_scene00861.md")).read()); print(open(os.path.join(a.out, "T3_subset.md")).read())
    print("numbers:", json.dumps(numbers["subset"], indent=None)[:600])

if __name__ == "__main__":
    main()
