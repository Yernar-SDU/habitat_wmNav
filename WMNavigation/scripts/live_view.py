"""Live viewer for a running WMNav episode.

Watches LOG_DIR/ObjectNav_<name>/ for new stepN/ folders and shows a 2x2 mosaic:
  top-left:  agent camera with proposed arrows (chosen one highlighted)
  top-right: six-view panorama scored by PredictVLM
  bottom-left:  curiosity value map      bottom-right: navigation / voxel map
Usage:  python scripts/live_view.py --name live      (press q to quit)
"""
import argparse, glob, os, re, time
import cv2, numpy as np
from dotenv import load_dotenv

load_dotenv()

def newest_step_dir(run_root):
    dirs = glob.glob(os.path.join(run_root, '*', '*', 'step*'))
    if not dirs:
        return None, -1
    def key(d):
        m = re.search(r'step(\d+)', os.path.basename(d))
        return (os.path.getmtime(os.path.dirname(d)), int(m.group(1)) if m else -1)
    d = max(dirs, key=key)
    return d, int(re.search(r'step(\d+)', os.path.basename(d)).group(1))

_cache = {}

def load(path, size):
    im = cv2.imread(path) if os.path.exists(path) else None
    if im is None and path in _cache:   # half-written PNG: keep last good frame
        return _cache[path].copy()
    if im is None:
        im = np.full((size[1], size[0], 3), 40, np.uint8)
        cv2.putText(im, 'waiting...', (20, size[1] // 2), cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)
        return im
    h, w = im.shape[:2]
    s = min(size[0] / w, size[1] / h)
    im = cv2.resize(im, (int(w * s), int(h * s)))
    canvas = np.zeros((size[1], size[0], 3), np.uint8)
    y, x = (size[1] - im.shape[0]) // 2, (size[0] - im.shape[1]) // 2
    canvas[y:y + im.shape[0], x:x + im.shape[1]] = im
    _cache[path] = canvas.copy()
    return canvas

def label(im, text):
    cv2.rectangle(im, (0, 0), (len(text) * 17 + 10, 34), (0, 0, 0), -1)
    cv2.putText(im, text, (6, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return im

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', default='live')
    ap.add_argument('--tile', type=int, nargs=2, default=[800, 600])
    args = ap.parse_args()
    run_root = os.path.join(os.environ['LOG_DIR'], f'ObjectNav_{args.name}')
    W, H = args.tile
    cv2.namedWindow('WMNav live', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('WMNav live', 2 * W, 2 * H)
    last = None
    while True:
        d, step = newest_step_dir(run_root)
        if d != last or True:
            files = os.listdir(d) if d else []
            # prefer the post-decision image (chosen arrow highlighted) once it exists
            cam = 'color_sensor_chosen.png' if 'color_sensor_chosen.png' in files else 'color_sensor.png'
            vox = 'voxel_map_chosen.png' if 'voxel_map_chosen.png' in files else 'voxel_map.png'
            p = lambda f: os.path.join(d, f) if d else ''
            tl = label(load(p(cam), (W, H)), f'step {step}  camera + actions' if d else 'waiting for episode')
            tr = label(load(p('panoramic.png'), (W, H)), 'panorama -> PredictVLM')
            bl = label(load(p('cvalue_map.png'), (W, H)), 'curiosity value map (dark = ruled out)')
            br = label(load(p(vox), (W, H)), 'nav map / chosen action')
            mosaic = np.vstack([np.hstack([tl, tr]), np.hstack([bl, br])])
            cv2.imshow('WMNav live', mosaic)
            last = d
        if cv2.waitKey(500) & 0xFF == ord('q'):
            break
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
