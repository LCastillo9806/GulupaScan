"""Evaluación unificada para todos los modelos (mismo código para YOLO, Mask R-CNN y la cadena de dos etapas).

Predicción por imagen: lista de (clase, score, mascara_binaria HxW) en el espacio de 4 clases
  0 fruit, 1 anthracnose, 2 oil_spot, 3 scab.
Métricas:
  * AP de instancias estilo COCO (interpolación de 101 puntos, IoU 0.50:0.95, maxDets=100) por clase.
  * P, R, F1 de instancias a IoU 0.5 y score >= CONF.
  * IoU y Dice semánticos por clase (unión de instancias, score >= CONF), agregados a nivel de conjunto.
  * Severidad = |lesiones ∩ fruto| / |fruto| * 100, total y por daño.
  * Diagnóstico del fruto: presencia de cada daño (multietiqueta) y daño dominante (4 clases).
Los registros por imagen se guardan para bootstrap.
"""
import os, glob, pickle
import numpy as np, cv2, torch

NAMES = ['fruit', 'anthracnose', 'oil_spot', 'scab']
LES = [1, 2, 3]
IOUS = np.round(np.arange(0.5, 0.96, 0.05), 2)
CONF = 0.25
MAXDET = 100
R = os.path.dirname(os.path.abspath(__file__))
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'


def leer_gt(lbl, h, w):
    out = []
    if not os.path.exists(lbl):
        return out
    for ln in open(lbl):
        p = ln.split()
        if len(p) < 7:
            continue
        xy = (np.array(list(map(float, p[1:]))).reshape(-1, 2) * [w, h]).round().astype(np.int32)
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [xy], 1)
        if m.sum() > 0:
            out.append((int(p[0]), m))
    return out


def iou_matriz(P, G):
    if len(P) == 0 or len(G) == 0:
        return np.zeros((len(P), len(G)), np.float32)
    p = torch.from_numpy(np.stack(P).reshape(len(P), -1)).to(DEV, torch.float16)
    g = torch.from_numpy(np.stack(G).reshape(len(G), -1)).to(DEV, torch.float16)
    inter = (p @ g.T).float()
    a = p.float().sum(1, keepdim=True); b = g.float().sum(1, keepdim=True)
    return (inter / (a + b.T - inter).clamp(min=1)).cpu().numpy()


def emparejar(scores, iou, thr, devolver_gt=False):
    """Emparejamiento voraz COCO por score descendente. Devuelve tp por predicción."""
    orden = np.argsort(-scores, kind='stable')
    usados = set(); tp = np.zeros(len(scores), bool)
    if devolver_gt:
        r = emparejar(scores, iou, thr)
        gtm = np.zeros(iou.shape[1], bool)
        # repetir para conocer qué GT quedó emparejado
        us = set()
        for i in orden:
            best, bj = thr - 1e-9, -1
            for j in range(iou.shape[1]):
                if j not in us and iou[i, j] >= best:
                    best, bj = iou[i, j], j
            if bj >= 0:
                us.add(bj); gtm[bj] = True
        return r, gtm
    for i in orden:
        best, bj = thr - 1e-9, -1
        for j in range(iou.shape[1]):
            if j in usados:
                continue
            if iou[i, j] >= best:
                best, bj = iou[i, j], j
        if bj >= 0:
            usados.add(bj); tp[i] = True
    return tp


def ap_coco(scores, tps, ngt):
    if ngt == 0:
        return np.nan
    if len(scores) == 0:
        return 0.0
    o = np.argsort(-scores, kind='mergesort'); tp = tps[o].astype(float)
    ctp = np.cumsum(tp); cfp = np.cumsum(1 - tp)
    rec = ctp / ngt; prec = ctp / np.maximum(ctp + cfp, 1e-9)
    for i in range(len(prec) - 2, -1, -1):
        prec[i] = max(prec[i], prec[i + 1])
    rs = np.linspace(0, 1, 101); q = np.zeros(101)
    idx = np.searchsorted(rec, rs, side='left')
    for k, j in enumerate(idx):
        q[k] = prec[j] if j < len(prec) else 0
    return q.mean()


def registro_imagen(gts, preds, h, w):
    """Calcula todo lo necesario de una imagen y descarta las máscaras."""
    preds = sorted(preds, key=lambda t: -t[1])
    reg = dict(ap={}, ngt={}, prf={}, pix={}, sev={}, gt_det={})
    fr_area = sum(int(m.sum()) for k, m in gts if k == 0) or h * w
    for c in range(4):
        G = [m for k, m in gts if k == c]
        P = [(s, m) for k, s, m in preds if k == c][:MAXDET]
        sc = np.array([s for s, _ in P], np.float32)
        iou = iou_matriz([m for _, m in P], G)
        reg['ngt'][c] = len(G)
        reg['ap'][c] = {t: (sc, emparejar(sc, iou, t)) for t in IOUS}
        sel = sc >= CONF
        if sel.any():
            tp, gtm = emparejar(sc[sel], iou[sel], 0.5, devolver_gt=True)
        else:
            tp, gtm = np.zeros(0, bool), np.zeros(len(G), bool)
        reg['prf'][c] = (int(tp.sum()), int(sel.sum() - tp.sum()), int(len(G) - tp.sum()))
        # por instancia GT: área relativa al fruto y si fue detectada (IoU>=0.5, score>=CONF)
        reg['gt_det'][c] = [(100 * m.sum() / fr_area, bool(d)) for m, d in zip(G, gtm)]
    # semántico
    sem_p = np.zeros((4, h, w), bool); sem_g = np.zeros((4, h, w), bool)
    for k, s, m in preds:
        if s >= CONF:
            sem_p[k] |= m.astype(bool)
    for k, m in gts:
        sem_g[k] |= m.astype(bool)
    for c in range(4):
        reg['pix'][c] = (int((sem_p[c] & sem_g[c]).sum()), int(sem_p[c].sum()), int(sem_g[c].sum()))
    # severidad: lesiones dentro del fruto
    for nombre, sem in [('gt', sem_g), ('pred', sem_p)]:
        fr = sem[0]
        if fr.sum() == 0:  # sin fruto predicho: todo lo no gris
            fr = np.ones((h, w), bool)
        les = sem[1] | sem[2] | sem[3]
        d = dict(total=100 * (les & fr).sum() / fr.sum())
        for c in LES:
            d[NAMES[c]] = 100 * (sem[c] & fr).sum() / fr.sum()
        d['area_fruto'] = int(fr.sum())
        reg['sev'][nombre] = d
    # mapa semántico compacto para figuras (prioridad: lesión más pequeña encima)
    lab = np.zeros((h, w), np.uint8)
    for c in [0, 2, 1, 3]:
        lab[sem_p[c]] = c + 1
    reg['mapa'] = cv2.imencode('.png', lab)[1]
    # matriz de confusión de píxeles: 0 fondo, 1 tejido sano, 2-4 daños (las lesiones prevalecen sobre el fruto)
    def sem_lab(sem):
        L = np.zeros((h, w), np.uint8); L[sem[0]] = 1
        for c in [2, 1, 3]:
            L[sem[c]] = c + 1
        return L
    lg, lp = sem_lab(sem_g), sem_lab(sem_p)
    reg['conf_pix'] = np.bincount(lg.ravel().astype(np.int64) * 5 + lp.ravel(), minlength=25).reshape(5, 5)
    # presencia de cada daño (diagnóstico multietiqueta) y máximo score por clase
    reg['presencia'] = {c: (reg['ngt'][c] > 0, max([s for k, s, _ in preds if k == c], default=0.0)) for c in LES}
    return reg


def agregar(regs, imgs=None):
    """Agrega registros (opcionalmente un remuestreo de imágenes) en métricas globales."""
    if imgs is None:
        imgs = list(regs)
    res = {'clase': {}, 'global': {}}
    aps50, aps = [], []
    for c in range(4):
        ngt = sum(regs[i]['ngt'][c] for i in imgs)
        ap_t = []
        for t in IOUS:
            sc = np.concatenate([regs[i]['ap'][c][t][0] for i in imgs]) if imgs else np.zeros(0)
            tp = np.concatenate([regs[i]['ap'][c][t][1] for i in imgs]) if imgs else np.zeros(0, bool)
            ap_t.append(ap_coco(sc, tp, ngt))
        tp_, fp_, fn_ = (sum(regs[i]['prf'][c][k] for i in imgs) for k in range(3))
        P = tp_ / max(tp_ + fp_, 1); Rr = tp_ / max(tp_ + fn_, 1)
        it, pp, gg = (sum(regs[i]['pix'][c][k] for i in imgs) for k in range(3))
        res['clase'][NAMES[c]] = dict(AP50=ap_t[0], AP75=ap_t[5], AP50_95=float(np.nanmean(ap_t)), n_gt=ngt,
                                      P=P, R=Rr, F1=2 * P * Rr / max(P + Rr, 1e-9),
                                      IoU_pix=it / max(pp + gg - it, 1), Dice_pix=2 * it / max(pp + gg, 1))
        aps50.append(ap_t[0]); aps.append(np.nanmean(ap_t))
    g = res['global']
    g['mAP50'] = float(np.nanmean(aps50)); g['mAP50_95'] = float(np.nanmean(aps))
    g['mAP50_les'] = float(np.nanmean(aps50[1:])); g['mAP50_95_les'] = float(np.nanmean(aps[1:]))
    g['mIoU_les'] = float(np.mean([res['clase'][NAMES[c]]['IoU_pix'] for c in LES]))
    g['mDice_les'] = float(np.mean([res['clase'][NAMES[c]]['Dice_pix'] for c in LES]))
    g['IoU_fruto'] = res['clase']['fruit']['IoU_pix']
    g['F1_les'] = float(np.mean([res['clase'][NAMES[c]]['F1'] for c in LES]))
    # severidad
    sg = np.array([regs[i]['sev']['gt']['total'] for i in imgs]); sp = np.array([regs[i]['sev']['pred']['total'] for i in imgs])
    g.update(sev_metricas(sg, sp))
    return res


def ccc(x, y):
    mx, my = x.mean(), y.mean(); vx, vy = x.var(), y.var(); cov = ((x - mx) * (y - my)).mean()
    return 2 * cov / (vx + vy + (mx - my) ** 2 + 1e-12)


def grado(s):
    return np.digitize(s, [1e-9, 5, 25, 50])  # 0: 0 %, 1: (0,5], 2: (5,25], 3: (25,50], 4: >50


def sev_metricas(sg, sp):
    from sklearn.metrics import cohen_kappa_score
    if len(sg) < 2:
        return {}
    ss_res = ((sg - sp) ** 2).sum(); ss_tot = ((sg - sg.mean()) ** 2).sum()
    return dict(sev_MAE=float(np.abs(sg - sp).mean()), sev_RMSE=float(np.sqrt(((sg - sp) ** 2).mean())),
                sev_R2=float(1 - ss_res / max(ss_tot, 1e-9)), sev_CCC=float(ccc(sg, sp)),
                sev_sesgo=float((sp - sg).mean()), sev_LoA=float(1.96 * (sp - sg).std(ddof=1)),
                sev_kappa=float(cohen_kappa_score(grado(sg), grado(sp), weights='quadratic')),
                sev_acc_grado=float((grado(sg) == grado(sp)).mean()))


def bootstrap(regs, n=500, seed=0, claves=('mAP50', 'mAP50_95', 'mAP50_les', 'mAP50_95_les', 'mIoU_les', 'sev_MAE', 'sev_CCC')):
    rng = np.random.default_rng(seed); ims = list(regs); out = {k: [] for k in claves}
    for _ in range(n):
        smp = [ims[i] for i in rng.integers(0, len(ims), len(ims))]
        # renombrar duplicados para que cuenten como imágenes distintas
        rr = {f'{k}#{j}': regs[k] for j, k in enumerate(smp)}
        g = agregar(rr)['global']
        for k in claves:
            out[k].append(g[k])
    return {k: np.array(v) for k, v in out.items()}


class Evaluador:
    def __init__(self, split='test'):
        self.split = split; self.regs = {}

    def agregar_imagen(self, path, preds):
        img = cv2.imread(path); h, w = img.shape[:2]
        lbl = path.replace(os.sep + 'images' + os.sep, os.sep + 'labels' + os.sep).replace('/images/', '/labels/')[:-4] + '.txt'
        self.regs[os.path.basename(path)[:-4]] = registro_imagen(leer_gt(lbl, h, w), preds, h, w)

    def resultado(self):
        return agregar(self.regs)

    def guardar(self, f):
        pickle.dump(self.regs, open(f, 'wb'))


def evaluar_conjunto(preds_por_path, split):
    ev = Evaluador(split)
    for p, pr in preds_por_path.items():
        ev.agregar_imagen(p, pr)
    return ev.resultado()


def imagenes(split):
    return sorted(glob.glob(os.path.join(R, 'ds', 'multi', split, 'images', '*.jpg')))
