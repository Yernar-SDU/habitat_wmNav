#!/usr/bin/env python3
"""Which subset episodes can a wheeled robot that cannot climb drive at all? For every episode of data/gazebo/subset200.json:
the geodesic shortest path (recomputed navmesh, start -> nearest goal view point), sampled every 2.5 cm, with the SCANNED floor
height under each sample (vertical ray cast onto the full-resolution collision mesh; the navmesh itself floats 2-18 cm above
the scan, see hm3d2gz/make_wheeled_worlds.py). Over every 5 cm of path the largest rise and drop are recorded.
  up step  > --climb (1.5 cm: the TurtleBot 4 model climbs 1.5 cm, not 2 cm; tb4_spike flat-world test)
  down step > --cliff (5 cm: the evaluator's cliff guard refuses to drive off it)
An episode whose shortest path contains either is "blocked on the shortest path" (a longer detour may still exist), and
"multi-storey" when the floor changes by more than 0.5 m along the path.
Runs in conda env apexnav (habitat-sim, open3d):
  python gazebo_track/analysis/path_steps.py  -> logs/gz/path_steps.csv + summary"""
import argparse, csv, json, math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, f"{ROOT}/gazebo_track/hm3d2gz")


def ros(p_hab):
    return np.array([-p_hab[2], -p_hab[0], p_hab[1]], dtype=np.float64)


def resample(pts, ds):
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b[:2] - a[:2]); n = max(1, int(math.ceil(L / ds)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=f"{ROOT}/data/gazebo/subset200.json")
    ap.add_argument("--climb", type=float, default=0.015); ap.add_argument("--cliff", type=float, default=0.05)
    ap.add_argument("--out", default=f"{ROOT}/logs/gz/path_steps.csv")
    a = ap.parse_args()
    import habitat_sim
    from make_wheeled_worlds import ScanFloor
    sub = json.load(open(a.subset)); rows = []
    for sid, idxs in sorted(sub["per_scene"].items()):
        eps = {e["index"]: e for e in json.load(open(f"{ROOT}/data/gazebo/episodes/{sid.split('-', 1)[1]}.json"))["episodes"]}
        pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"{ROOT}/data/gazebo/navmesh/{sid}.navmesh")
        sf = ScanFloor(sid)
        for i in idxs:
            e = eps[i]; best = None
            for g in e["goals"]:
                for vp in g["view_points_hab"]:
                    sp = habitat_sim.ShortestPath(); sp.requested_start = np.asarray(e["start_position_hab"], dtype=np.float32)
                    sp.requested_end = np.asarray(vp, dtype=np.float32)
                    if pf.find_path(sp) and (best is None or sp.geodesic_distance < best.geodesic_distance):
                        best = sp
            row = dict(scene=sid, index=i, category=e["category"], geodesic=float(e["geodesic_distance"]))
            if best is None or len(best.points) < 2:
                rows.append(dict(row, path="none")); continue
            P = resample(np.array([ros(p) for p in best.points]), 0.025)
            fl = sf.below(P, up=0.10, reach=0.60)
            ok = np.isfinite(fl); f = np.where(ok, fl, np.nan)
            # rise / drop over every 5 cm of path (two samples); holes in the scan are skipped
            d = f[2:] - f[:-2]; d = d[np.isfinite(d)]
            up = float(d.max()) if len(d) else 0.0; down = float(-d.min()) if len(d) else 0.0
            rng = float(np.nanmax(f) - np.nanmin(f)) if ok.any() else 0.0
            row.update(path="ok", path_len=float(best.geodesic_distance), max_up=round(up, 3), max_down=round(down, 3),
                       floor_range=round(rng, 3), holes=round(1 - ok.mean(), 3), n_up=int((d > a.climb).sum()), n_down=int((-d > a.cliff).sum()),
                       multi_storey=rng > 0.5, blocked=bool(up > a.climb or down > a.cliff))
            rows.append(row)
        print(sid, f"{sum(r.get('blocked', False) for r in rows if r['scene'] == sid)}/{len(idxs)} blocked", flush=True)
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    ok = [r for r in rows if r["path"] == "ok"]
    print(f"\n{len(rows)} episodes, {len(ok)} with a path -> {a.out}")
    print(f"blocked on the shortest path (up > {a.climb*100:.1f} cm or down > {a.cliff*100:.0f} cm): {sum(r['blocked'] for r in ok)} "
          f"({100*sum(r['blocked'] for r in ok)/len(ok):.1f} %); up only {sum(r['max_up'] > a.climb for r in ok)}, "
          f"down only {sum(r['max_down'] > a.cliff for r in ok)}; multi-storey {sum(r['multi_storey'] for r in ok)}")
    for t in (0.02, 0.05, 0.10, 0.20):
        print(f"  max rise per 5 cm > {t*100:.0f} cm: {sum(r['max_up'] > t for r in ok)} episodes")


if __name__ == "__main__":
    main()
