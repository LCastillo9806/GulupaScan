"""Segmentación semántica de tejidos (E4): 0 fondo, 1 tejido sano, 2 antracnosis, 3 mancha de aceite, 4 roña.

uso: python 08_semantico.py <arq: segformer_b2|unet_r34> [epocas] [lado]
La salida se convierte a instancias (componentes conexos) para el evaluador unificado.
"""
import os, sys, glob, json, time, random, math
import numpy as np, cv2, torch, torch.nn.functional as F
import segmentation_models_pytorch as smp

R = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, R)
from metricas import leer_gt  # noqa: E402

DEV = 'cuda'
MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)
ARQ = {
    'segformer_b2': lambda: smp.Segformer('mit_b2', encoder_weights='imagenet', classes=5),
    'unet_r34': lambda: smp.Unet('resnet34', encoder_weights='imagenet', classes=5),
}


def mascara_semantica(path, h, w):
    g = leer_gt(path.replace('images', 'labels')[:-4] + '.txt', h, w)
    L = np.zeros((h, w), np.uint8)
    for k, m in g:
        if k == 0:
            L[m > 0] = 1
    fr = L == 1
    for k in (2, 1, 3):  # mancha, antracnosis, roña encima (las pequeñas al final)
        for kk, m in g:
            if kk == k:
                L[(m > 0) & fr] = k + 1
    return L


def redimensionar(img, lado):
    h, w = img.shape[:2]; s = lado / max(h, w)
    nh, nw = int(round(h * s / 32) * 32), int(round(w * s / 32) * 32)
    return cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA), s


class DS(torch.utils.data.Dataset):
    def __init__(self, split, lado, aug):
        self.ims = sorted(glob.glob(os.path.join(R, 'ds', 'multi', split, 'images', '*.jpg')))
        self.lado, self.aug = lado, aug
        self.cache = {}

    def __len__(self):
        return len(self.ims)

    def __getitem__(self, i):
        p = self.ims[i]
        img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB); h, w = img.shape[:2]
        L = mascara_semantica(p, h, w)
        lado = self.lado
        if self.aug:
            lado = int(self.lado * random.uniform(0.8, 1.2))
        s = lado / max(h, w)
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        L = cv2.resize(L, (int(w * s), int(h * s)), interpolation=cv2.INTER_NEAREST)
        if self.aug:
            if random.random() < .5:
                img, L = img[:, ::-1], L[:, ::-1]
            if random.random() < .5:
                img, L = img[::-1], L[::-1]
            k = random.randint(0, 3); img, L = np.rot90(img, k), np.rot90(L, k)
            img = np.ascontiguousarray(img); L = np.ascontiguousarray(L)
            ang = random.uniform(-30, 30); M = cv2.getRotationMatrix2D((img.shape[1] / 2, img.shape[0] / 2), ang, 1)
            img = cv2.warpAffine(img, M, img.shape[1::-1], borderValue=(114, 114, 114))
            L = cv2.warpAffine(L, M, L.shape[::-1], flags=cv2.INTER_NEAREST, borderValue=0)
            hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float32)
            hsv[..., 0] = (hsv[..., 0] + random.uniform(-3, 3)) % 180
            hsv[..., 1] *= random.uniform(0.7, 1.3); hsv[..., 2] *= random.uniform(0.75, 1.25)
            img = cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
        # rellenar a cuadrado fijo (lado del entrenamiento)
        T = self.lado if not self.aug else int(self.lado * 1.2 / 32 + 1) * 32
        H, W = img.shape[:2]
        if self.aug and (H > self.lado or W > self.lado):  # recorte aleatorio al lado base
            y = random.randint(0, max(H - self.lado, 0)); x = random.randint(0, max(W - self.lado, 0))
            img, L = img[y:y + self.lado, x:x + self.lado], L[y:y + self.lado, x:x + self.lado]
        T = self.lado; H, W = img.shape[:2]
        pi = np.full((T, T, 3), 114, np.uint8); pl = np.zeros((T, T), np.uint8)
        pi[:H, :W] = img; pl[:H, :W] = L
        x = ((pi.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)
        return torch.from_numpy(x), torch.from_numpy(pl.astype(np.int64))


class Perdida(torch.nn.Module):
    def __init__(self, pesos):
        super().__init__()
        self.ce = torch.nn.CrossEntropyLoss(weight=pesos)
        self.dice = smp.losses.DiceLoss('multiclass', classes=[1, 2, 3, 4])

    def forward(self, o, y):
        return self.ce(o, y) + self.dice(o, y)


@torch.no_grad()
def predecir_probs(m, img_bgr, lado):
    h, w = img_bgr.shape[:2]
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB); r, s = redimensionar(rgb, lado)
    x = torch.from_numpy(((r.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1))[None].to(DEV)
    with torch.autocast('cuda', dtype=torch.float16):
        o = m(x) + m(torch.flip(x, [3])).flip(3)
    p = F.interpolate(o.float().softmax(1), (h, w), mode='bilinear')[0]
    return p


def a_instancias(p, min_px=4):
    """Probabilidades -> instancias (clase de 4 del evaluador, score, mascara)."""
    lab = p.argmax(0).cpu().numpy().astype(np.uint8); pm = p.max(0).values.cpu().numpy()
    out = []
    fr = (lab >= 1)
    if fr.any():
        n, cc, st, _ = cv2.connectedComponentsWithStats(fr.astype(np.uint8), 8)
        k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); fm = (cc == k)
        out.append((0, float(pm[fm].mean()), fm.astype(np.uint8)))
    for c in (2, 3, 4):
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == c).astype(np.uint8), 8)
        for k in range(1, n):
            if st[k, cv2.CC_STAT_AREA] < min_px:
                continue
            m = cc == k
            out.append((c - 1, float(p[c].cpu().numpy()[m].mean()), m.astype(np.uint8)))
    return out


class Semantico:
    def __init__(self, name):
        cfg = json.load(open(os.path.join(R, 'runs', name, 'fin.json')))
        self.lado = cfg['lado']; self.m = ARQ[cfg['arq']]().to(DEV)
        self.m.load_state_dict(torch.load(os.path.join(R, 'runs', name, 'best.pth'))); self.m.eval()

    def __call__(self, img):
        return a_instancias(predecir_probs(self.m, img, self.lado))


def miou_val(m, lado):
    m.eval(); I = np.zeros(5); U = np.zeros(5)
    for p in sorted(glob.glob(os.path.join(R, 'ds', 'multi', 'val', 'images', '*.jpg'))):
        img = cv2.imread(p); h, w = img.shape[:2]
        L = mascara_semantica(p, h, w); P = predecir_probs(m, img, lado).argmax(0).cpu().numpy()
        for c in range(5):
            I[c] += ((P == c) & (L == c)).sum(); U[c] += ((P == c) | (L == c)).sum()
    iou = I / np.maximum(U, 1)
    return iou, float(iou[2:].mean())


def main():
    arq = sys.argv[1]; ep = int(sys.argv[2]) if len(sys.argv) > 2 else 80; lado = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    name = f'E4_{arq}_{lado}'; out = os.path.join(R, 'runs', name); os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, 'fin.json')):
        print('ya existe'); return
    torch.manual_seed(0); random.seed(0); np.random.seed(0)
    # SegFormer a 1024 no cabe en 12 GB con lote 4: lote 2 y acumulación de 2 pasos (lote efectivo 4 en ambos)
    bs = int(os.environ.get('SEM_BS', 2 if 'segformer' in arq else 4)); acum = max(1, 4 // bs)
    tr = torch.utils.data.DataLoader(DS('train', lado, True), batch_size=bs, shuffle=True, num_workers=4, drop_last=True, persistent_workers=True)
    m = ARQ[arq]().to(DEV)
    # pesos de clase ~ 1/sqrt(frecuencia), estimados sobre train
    cnt = np.zeros(5)
    for p in tr.dataset.ims[::5]:
        h, w = cv2.imread(p).shape[:2]; cnt += np.bincount(mascara_semantica(p, h, w).ravel(), minlength=5)
    pesos = torch.tensor((cnt.sum() / np.maximum(cnt, 1)) ** 0.5, dtype=torch.float32); pesos /= pesos.mean()
    crit = Perdida(pesos.to(DEV))
    opt = torch.optim.AdamW(m.parameters(), lr=3e-4 if 'segformer' in arq else 5e-4, weight_decay=1e-2)
    pasos = len(tr) // acum; tot = ep * pasos; warm = 200
    sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(i, tot) / tot)))
    scaler = torch.amp.GradScaler(); best = -1; hist = []; t0 = time.time(); e0 = 0; previo = 0.0
    ck = os.path.join(out, 'last.pth')
    if os.path.exists(ck):  # reanudar tras un corte
        c = torch.load(ck, map_location=DEV, weights_only=False)
        m.load_state_dict(c['m']); opt.load_state_dict(c['opt']); sch.load_state_dict(c['sch']); scaler.load_state_dict(c['scaler'])
        best, hist, e0, previo = c['best'], c['hist'], c['e'], c.get('min', 0.0)
        torch.manual_seed(e0); random.seed(e0); np.random.seed(e0)
        print(f'reanudando desde la época {e0}', flush=True)
    for e in range(e0, ep):
        m.train(); tl = 0; opt.zero_grad()
        for k, (x, y) in enumerate(tr):
            x, y = x.to(DEV), y.to(DEV)
            with torch.autocast('cuda', dtype=torch.float16):
                loss = crit(m(x), y)
            scaler.scale(loss / acum).backward(); tl += loss.item()
            if (k + 1) % acum == 0:
                scaler.step(opt); scaler.update(); opt.zero_grad(); sch.step()
        if (e + 1) % 4 == 0 or e == ep - 1:
            iou, mi = miou_val(m, lado)
        else:
            iou, mi = [float('nan')] * 5, float('nan')
        hist.append(dict(epoch=e + 1, loss=tl / len(tr), mIoU_les_val=mi, iou=list(map(float, iou)))); print(hist[-1], flush=True)
        if mi == mi and mi > best:
            best = mi; torch.save(m.state_dict(), os.path.join(out, 'best.pth'))
        torch.save(dict(m=m.state_dict(), opt=opt.state_dict(), sch=sch.state_dict(), scaler=scaler.state_dict(), best=best, hist=hist,
                        e=e + 1, min=previo + (time.time() - t0) / 60), ck + '.tmp'); os.replace(ck + '.tmp', ck)
    json.dump(hist, open(os.path.join(out, 'historial.json'), 'w'), indent=1)
    json.dump(dict(arq=arq, lado=lado, epocas=ep, minutos=round(previo + (time.time() - t0) / 60, 1), lote=bs, acumulacion=acum, best_val_mIoU_les=best,
                   params_M=sum(p.numel() for p in m.parameters()) / 1e6), open(os.path.join(out, 'fin.json'), 'w'))


if __name__ == '__main__':
    main()
