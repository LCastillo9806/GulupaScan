"""Evalúa en test (o val) todos los modelos entrenados con el evaluador unificado.

uso: python 03_evaluar.py [split] [nombre_run ...]
Configs reconocidas:
  E1_*          modelo de una etapa (4 clases) Ultralytics
  E1_maskrcnn*  Mask R-CNN torchvision
  E2_<A>+<B>    cadena de dos etapas: runs/<A> fruto, runs/<B> lesiones sobre recorte sin fondo
"""
import os, sys, json, glob, time, pickle
import numpy as np, cv2, torch
from ultralytics import YOLO

R = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, R)
from metricas import Evaluador, imagenes, bootstrap  # noqa: E402

RES = os.path.join(R, 'resultados')
GRIS, MARGEN, CONF_PRED = 114, 0.03, 0.001


def masks_yolo(r, h, w):
    if r.masks is None or len(r.boxes) == 0:
        return []
    m = r.masks.data
    if m.shape[1:] != (h, w):
        m = torch.nn.functional.interpolate(m[None].float(), (h, w), mode='bilinear')[0]
    m = (m > 0.5).cpu().numpy().astype(np.uint8)
    return list(zip(r.boxes.cls.int().cpu().tolist(), r.boxes.conf.cpu().tolist(), m))


def run_imgsz(name):
    a = os.path.join(R, 'runs', name, 'args.yaml')
    for ln in open(a):
        if ln.startswith('imgsz:'):
            return int(ln.split(':')[1])
    return 640


class UnaEtapa:
    def __init__(self, name):
        self.m = YOLO(os.path.join(R, 'runs', name, 'weights', 'best.pt')); self.sz = run_imgsz(name)

    def __call__(self, img):
        h, w = img.shape[:2]
        r = self.m.predict(img, imgsz=self.sz, conf=CONF_PRED, max_det=300, retina_masks=True, verbose=False)[0]
        return masks_yolo(r, h, w)


class DosEtapas:
    def __init__(self, a, b):
        self.A = YOLO(os.path.join(R, 'runs', a, 'weights', 'best.pt')); self.sa = run_imgsz(a)
        self.B = YOLO(os.path.join(R, 'runs', b, 'weights', 'best.pt')); self.sb = run_imgsz(b)

    def __call__(self, img):
        h, w = img.shape[:2]
        ra = masks_yolo(self.A.predict(img, imgsz=self.sa, conf=CONF_PRED, max_det=10, retina_masks=True, verbose=False)[0], h, w)
        out = [(0, s, m) for _, s, m in ra]
        if ra:
            _, s0, fm = max(ra, key=lambda t: t[1])
        else:
            fm = np.ones((h, w), np.uint8)
        ys, xs = np.where(fm > 0)
        if len(xs) == 0:
            fm = np.ones((h, w), np.uint8); ys, xs = np.where(fm > 0)
        mx, my = int(MARGEN * w), int(MARGEN * h)
        x0, y0 = max(xs.min() - mx, 0), max(ys.min() - my, 0)
        x1, y1 = min(xs.max() + mx + 1, w), min(ys.max() + my + 1, h)
        sinf = img.copy(); sinf[fm == 0] = GRIS
        crop = np.ascontiguousarray(sinf[y0:y1, x0:x1])
        rb = masks_yolo(self.B.predict(crop, imgsz=self.sb, conf=CONF_PRED, max_det=300, retina_masks=True, verbose=False)[0], y1 - y0, x1 - x0)
        for c, s, m in rb:
            full = np.zeros((h, w), np.uint8); full[y0:y1, x0:x1] = m
            out.append((c + 1, s, full))
        return out


class MaskRCNN:
    def __init__(self, name):
        import importlib.util
        spec = importlib.util.spec_from_file_location('mr', os.path.join(R, '02_maskrcnn.py'))
        mr = importlib.util.module_from_spec(spec); spec.loader.exec_module(mr)
        self.mr = mr; self.m = mr.modelo().cuda()
        self.m.load_state_dict(torch.load(os.path.join(R, 'runs', name, 'best.pth'))); self.m.eval()

    def __call__(self, img):
        x = torch.from_numpy(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float().div(255).cuda()
        with torch.no_grad():
            r = self.m([x])[0]
        ms = (r['masks'][:300, 0] > 0.5).cpu().numpy().astype(np.uint8)
        return [(int(l) - 1, float(s), mk) for l, s, mk in zip(r['labels'][:300].cpu(), r['scores'][:300].cpu(), ms)]


def construir(name):
    if name.startswith('E4_'):
        import importlib.util
        spec = importlib.util.spec_from_file_location('sem', os.path.join(R, '08_semantico.py'))
        sem = importlib.util.module_from_spec(spec); spec.loader.exec_module(sem)
        return sem.Semantico(name)
    if name.startswith('E2_'):
        a, b = name[3:].split('+')
        return DosEtapas(a, b)
    if 'maskrcnn' in name:
        return MaskRCNN(name)
    return UnaEtapa(name)


def latencia(pred, paths, n=40):
    """Latencia de extremo a extremo en GPU (incluye pre y posproceso, sin la métrica)."""
    global CONF_PRED
    viejo, CONF_PRED = CONF_PRED, 0.25  # umbral de despliegue
    ims = [cv2.imread(p) for p in paths[:n]]
    for im in ims[:5]:
        pred(im)
    torch.cuda.synchronize(); t = time.perf_counter()
    for im in ims:
        pred(im)
    torch.cuda.synchronize()
    CONF_PRED = viejo
    return (time.perf_counter() - t) / len(ims) * 1000


def evaluar(name, split='test'):
    os.makedirs(os.path.join(RES, 'regs'), exist_ok=True)
    pred = construir(name)
    ev = Evaluador(split)
    paths = imagenes(split)
    for p in paths:
        ev.agregar_imagen(p, pred(cv2.imread(p)))
    ev.guardar(os.path.join(RES, 'regs', f'{name}_{split}.pkl'))
    res = ev.resultado()
    res['latencia_ms_gpu'] = latencia(pred, paths)
    if split == 'test':
        bs = bootstrap(ev.regs, n=500)
        res['ic95'] = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in bs.items()}
    json.dump(res, open(os.path.join(RES, f'eval_{name}_{split}.json'), 'w'), indent=1, default=float)
    g = res['global']
    print(f"{name:45s} mAP50={g['mAP50']:.3f} mAP50-95={g['mAP50_95']:.3f} lesiones mAP50={g['mAP50_les']:.3f} "
          f"mIoU_les={g['mIoU_les']:.3f} sevMAE={g['sev_MAE']:.2f} CCC={g['sev_CCC']:.3f} {res['latencia_ms_gpu']:.1f} ms", flush=True)
    return res


if __name__ == '__main__':
    split = sys.argv[1] if len(sys.argv) > 1 else 'test'
    for n in sys.argv[2:]:
        evaluar(n, split)
