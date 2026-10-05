"""Check that every scene referenced by the ObjectNav episode files exists under DATASET_ROOT.

Mirrors the path construction in src/WMNav_env.py:_initialize_episode so a passing check
means the simulator will find the .glb and .navmesh for every episode.

Usage:  python scripts/check_scenes.py [hm3d_v0.1 hm3d_v0.2 mp3d]      (reads DATASET_ROOT from .env)
"""
import glob, gzip, json, os, sys
from collections import Counter
from dotenv import load_dotenv

load_dotenv()
ROOT = os.environ['DATASET_ROOT']
DATASETS = {
    'hm3d_v0.1': ('objectnav_hm3d_v1', 'hm3d_v0.1/hm3d_annotated_basis.scene_dataset_config.json'),
    'hm3d_v0.2': ('objectnav_hm3d_v2', 'hm3d_v0.2/hm3d_annotated_basis.scene_dataset_config.json'),
    'mp3d':      ('objectnav_mp3d',    'mp3d/mp3d_annotated_basis.scene_dataset_config.json'),
}

def scene_path(dataset, scene_id):
    if 'hm3d' in dataset:
        f = scene_id.split('/')[1:]                     # ['val', '00877-4ok3usBNeis', '4ok3usBNeis.basis.glb']
        return os.path.join(ROOT, dataset, f'val/{f[1]}/{f[2]}')
    return os.path.join(ROOT, scene_id)                 # 'mp3d/2azQ1b91cZZ/2azQ1b91cZZ.glb'

def check(dataset):
    objnav, cfg = DATASETS[dataset]
    ok = os.path.exists(os.path.join(ROOT, cfg))
    print(f'\n[{dataset}] scene config {"OK" if ok else "MISSING"}: {cfg}')
    files = sorted(glob.glob(os.path.join(ROOT, objnav, 'val/content/*.json.gz')))
    episodes, scenes = 0, Counter()
    for fn in files:
        with gzip.open(fn, 'rt') as gz:
            for ep in json.load(gz)['episodes']:
                episodes += 1
                scenes[ep['scene_id']] += 1
    missing = []
    for sid in sorted(scenes):
        glb = scene_path(dataset, sid)
        navmesh = glb.replace('.glb', '.navmesh')
        if not (os.path.exists(glb) and os.path.exists(navmesh)):
            missing.append((sid, scenes[sid]))
    print(f'  {len(files)} episode files, {episodes} episodes, {len(scenes)} scenes; '
          f'{len(scenes) - len(missing)}/{len(scenes)} scenes present '
          f'({episodes - sum(n for _, n in missing)}/{episodes} episodes runnable)')
    for sid, n in missing[:10]:
        print(f'    missing: {sid}  ({n} episodes)')
    if len(missing) > 10:
        print(f'    ... and {len(missing) - 10} more')
    return ok and not missing

if __name__ == '__main__':
    targets = sys.argv[1:] or list(DATASETS)
    results = [check(d) for d in targets]
    sys.exit(0 if all(results) else 1)
