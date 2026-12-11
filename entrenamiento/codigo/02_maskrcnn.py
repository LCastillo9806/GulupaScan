"""Mask R-CNN R50-FPN v2 (torchvision, preentrenado COCO) como referencia de dos fases fuera de YOLO.
Mismo dataset ds/multi (4 clases). Selección del mejor checkpoint por mAP50-95 de máscaras en val.
uso: python 02_maskrcnn.py [epocas]
"""
import os, sys, glob, json, time, random, math
import numpy as np, cv2, torch, torchvision
from torchvision.models.detection import maskrcnn_resnet50_fpn_v2, MaskRCNN_ResNet50_FPN_V2_Weights
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor

R = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, R)
from metricas import Evaluador, leer_gt  # noqa: E402

OUT = os.path.join(R, 'runs', os.environ.get('MR_NOMBRE', 'E1_maskrcnn_r50'))
NC = 4
DEV = 'cuda'


class DS(torch.utils.data.Dataset):
    def __init__(self, split, aug):
        self.ims = sorted(glob.glob(os.path.join(R, 'ds', 'multi', split, 'images', '*.jpg')))
        self.aug = aug

    def __len__(self):
        return len(self.ims)

    def __getitem__(self, i):
        p = self.ims[i]
        img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]
        gts = leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w)
        masks = np.stack([g[1] for g in gts]) if gts else np.zeros((0, h, w), np.uint8)
        labels = np.array([g[0] + 1 for g in gts], np.int64)
        if self.aug:
            if random.random() < 0.5:
                img = img[:, ::-1]; masks = masks[:, :, ::-1]
            if random.random() < 0.5:
                img = img[::-1]; masks = masks[:, ::-1]
            k = random.randint(0, 3)
            img = np.rot90(img, k); masks = np.rot90(masks, k, axes=(1, 2))
            hsv = cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_RGB2HSV).astype(np.float32)
            hsv[..., 1] *= random.uniform(0.6, 1.4); hsv[..., 2] *= random.uniform(0.7, 1.3)
            img = cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB)
        img = np.ascontiguousarray(img); masks = np.ascontiguousarray(masks)
        boxes = []
        keep = []
        for j, m in enumerate(masks):
            ys, xs = np.where(m)
            if len(xs) == 0:
                continue
            x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            if x1 - x0 < 1 or y1 - y0 < 1:
                continue
            boxes.append([x0, y0, x1, y1]); keep.append(j)
        t = dict(boxes=torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4),
                 labels=torch.tensor(labels[keep]), masks=torch.tensor(masks[keep]))
        return torch.from_numpy(img).permute(2, 0, 1).float() / 255, t


def juntar(b):
    return tuple(zip(*b))


def modelo():
    m = maskrcnn_resnet50_fpn_v2(weights=MaskRCNN_ResNet50_FPN_V2_Weights.COCO_V1, min_size=800, max_size=1333,
                                 box_detections_per_img=300, box_score_thresh=0.001)
    inf = m.roi_heads.box_predictor.cls_score.in_features
    m.roi_heads.box_predictor = FastRCNNPredictor(inf, NC + 1)
    m.roi_heads.mask_predictor = MaskRCNNPredictor(256, 256, NC + 1)
    # anclas más pequeñas para lesiones diminutas
    return m


@torch.no_grad()
def predecir_uno(m, p, maxdet=400):
    m.eval()
    img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
    x = torch.from_numpy(img).permute(2, 0, 1).float().div(255).to(DEV)
    r = m([x])[0]
    ms = (r['masks'][:maxdet, 0] > 0.5).cpu().numpy().astype(np.uint8)
    return [(int(l) - 1, float(s), mk) for l, s, mk in zip(r['labels'][:maxdet].cpu(), r['scores'][:maxdet].cpu(), ms)]


def evaluar(m, paths, split):
    ev = Evaluador(split)
    for p in paths:
        ev.agregar_imagen(p, predecir_uno(m, p))
    return ev.resultado()


def main():
    ep = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(os.path.join(OUT, 'fin.json')):
        print('ya existe'); return
    torch.manual_seed(0); random.seed(0); np.random.seed(0)
    tr = torch.utils.data.DataLoader(DS('train', True), batch_size=2, shuffle=True, num_workers=2, persistent_workers=True,
                                     collate_fn=juntar)
    vpaths = sorted(glob.glob(os.path.join(R, 'ds', 'multi', 'val', 'images', '*.jpg')))
    m = modelo().to(DEV)
    params = [p for p in m.parameters() if p.requires_grad]
    opt = torch.optim.SGD(params, lr=0.01, momentum=0.9, weight_decay=1e-4)
    it_tot = ep * len(tr); warm = 300
    sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / warm) * 0.5 * (1 + math.cos(math.pi * i / it_tot)))
    scaler = torch.amp.GradScaler()
    best, hist, t0, e0, previo = -1, [], time.time(), 0, 0.0
    ck = os.path.join(OUT, 'last.pth')
    if os.path.exists(ck):  # reanudar tras un corte
        c = torch.load(ck, map_location=DEV, weights_only=False)
        m.load_state_dict(c['m']); opt.load_state_dict(c['opt']); sch.load_state_dict(c['sch']); scaler.load_state_dict(c['scaler'])
        best, hist, e0, previo = c['best'], c['hist'], c['e'], c.get('min', 0.0)
        torch.manual_seed(e0); random.seed(e0); np.random.seed(e0)
        print(f'reanudando desde la época {e0}', flush=True)
    for e in range(e0, ep):
        m.train(); tl = 0
        for imgs, tg in tr:
            imgs = [i.to(DEV) for i in imgs]; tg = [{k: v.to(DEV) for k, v in t.items()} for t in tg]
            with torch.autocast('cuda', dtype=torch.float16):
                loss = sum(m(imgs, tg).values())
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sch.step()
            tl += loss.item()
        if e % 2 == 1 or e == ep - 1:
            res = evaluar(m, vpaths, 'val')
            map_m = res['global']['mAP50_95']
        else:
            map_m = float('nan')
        hist.append(dict(epoch=e + 1, loss=tl / len(tr), val_mAP50_95_M=map_m))
        print(hist[-1], flush=True)
        if map_m == map_m and map_m > best:
            best = map_m; torch.save(m.state_dict(), os.path.join(OUT, 'best.pth'))
        torch.save(dict(m=m.state_dict(), opt=opt.state_dict(), sch=sch.state_dict(), scaler=scaler.state_dict(), best=best, hist=hist,
                        e=e + 1, min=previo + (time.time() - t0) / 60), ck + '.tmp'); os.replace(ck + '.tmp', ck)
    json.dump(hist, open(os.path.join(OUT, 'historial.json'), 'w'), indent=1)
    json.dump(dict(modelo='maskrcnn_resnet50_fpn_v2', epocas=ep, minutos=round(previo + (time.time() - t0) / 60, 1),
                   best_val=best), open(os.path.join(OUT, 'fin.json'), 'w'))


if __name__ == '__main__':
    main()
