"""Evaluación de los modelos ONNX tal como corren en la app (réplica en Python de OnnxAnalyzer.kt).

- Exporta el modelo elegido a ONNX fp32 (end-to-end, salida [1,300,38] + prototipos [1,32,160,160]) y lo cuantiza a int8.
- Verifica la paridad PyTorch ↔ ONNX fp32 ↔ ONNX int8 en la partición de prueba.
- Compara, con el mismo evaluador y la misma partición de prueba:
    APP_v030  : canal de la app publicada (fruto int8 480 px → recorte gris 128 → lesiones int8 viejas, pseudoetiquetas)
    NUEVO_fp32: modelo nuevo ONNX fp32 (una etapa, 640 px)
    NUEVO_int8: modelo nuevo ONNX int8 (una etapa, 640 px)
    APP_v040  : canal de la app actualizada (fruto int8 480 px → recorte gris 114 → modelo nuevo int8)
- Mide la latencia en CPU (ONNX Runtime, 4 hilos) de cada canal.

uso: python 12_onnx_app.py <run> [app_assets_dir]
"""
import os, sys, json, time, glob, shutil
import numpy as np, cv2, onnxruntime as ort
from metricas import Evaluador, imagenes, bootstrap

R = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(R, 'resultados'); OUT = os.path.join(R, 'despliegue'); os.makedirs(OUT, exist_ok=True)
RUN = sys.argv[1] if len(sys.argv) > 1 else 'E1_yolo26n_640'
ASSETS = sys.argv[2] if len(sys.argv) > 2 else r'C:\Users\lab22\GulupaScan\app\src\main\assets'
CONF_EVAL = 0.001  # para AP (curva completa)
CONF_APP = 0.25    # umbral de despliegue


class OnnxSeg:
    """Réplica de ModeloSegmentacion (Kotlin): letterbox centrado con relleno 114, RGB/255, salida end-to-end."""

    def __init__(self, ruta, lado, mapa=None, hilos=4):
        so = ort.SessionOptions(); so.intra_op_num_threads = hilos
        self.s = ort.InferenceSession(ruta, so, providers=['CPUExecutionProvider'])
        self.inp = self.s.get_inputs()[0].name; self.lado = lado; self.mapa = mapa or {}

    def __call__(self, img_bgr, conf=CONF_EVAL):
        h, w = img_bgr.shape[:2]; L = self.lado
        e = min(L / h, L / w); nw, nh = round(w * e), round(h * e); px, py = (L - nw) // 2, (L - nh) // 2
        lb = np.full((L, L, 3), 114, np.uint8)
        lb[py:py + nh, px:px + nw] = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        x = lb[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        o0, o1 = self.s.run(None, {self.inp: x})
        filas, protos = o0[0], o1[0]; ph, pw = protos.shape[1:]
        out = []
        for f in filas[filas[:, 4] >= conf]:
            m = 1 / (1 + np.exp(-(f[6:38] @ protos.reshape(32, -1)).reshape(ph, pw)))
            m = cv2.resize(m, (L, L), interpolation=cv2.INTER_LINEAR)
            caja = np.zeros((L, L), bool)
            x0, y0 = max(int(f[0]), px), max(int(f[1]), py)
            x1, y1 = min(int(np.ceil(f[2])), L - px), min(int(np.ceil(f[3])), L - py)
            caja[y0:y1, x0:x1] = True
            mb = ((m > 0.5) & caja)[py:py + nh, px:px + nw].astype(np.uint8)
            mb = cv2.resize(mb, (w, h), interpolation=cv2.INTER_NEAREST)
            c = int(f[5]); c = self.mapa.get(c, c)
            if mb.any():
                out.append((c, float(f[4]), mb))
        return out


class CanalApp:
    """Réplica de OnnxLocalAnalyzer.analyze: fruto → recorte con margen 10 % → fondo gris → lesiones → coordenadas originales."""

    def __init__(self, fruto, lesiones, gris, margen=0.10, holgura=0.004, respaldo=None):
        self.A, self.B, self.gris, self.margen, self.holgura = fruto, lesiones, gris, margen, holgura
        self.respaldo = respaldo  # umbral de confianza del plan B (None = sin plan B, como la app v0.3.0)

    def __call__(self, img, conf=CONF_EVAL):
        h, w = img.shape[:2]
        fr = [d for d in self.A(img, conf=CONF_APP) if d[0] == 0]
        if not fr:
            # Plan B (app v0.4.0): si el localizador no ve el fruto, el modelo de lesiones analiza la foto completa,
            # siempre que él mismo detecte el fruto con confianza >= respaldo
            if self.respaldo is None:
                return []
            out = self.B(img, conf=conf)
            ok = any(c == 0 and s >= self.respaldo for c, s, _ in out)
            return out if ok else []
        _, sc, fm = max(fr, key=lambda d: d[1])
        ys, xs = np.where(fm > 0)
        mg = round(self.margen * max(np.ptp(xs), np.ptp(ys)))
        x0, y0, x1, y1 = max(0, xs.min() - mg), max(0, ys.min() - mg), min(w, xs.max() + mg + 1), min(h, ys.max() + mg + 1)
        crop = img[y0:y1, x0:x1].copy()
        r = max(1, round(self.holgura * max(crop.shape[:2])))
        dentro = cv2.dilate(fm[y0:y1, x0:x1], np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0
        crop[~dentro] = self.gris
        out = []
        for c, s, m in self.B(crop, conf=conf):
            M = np.zeros((h, w), np.uint8); M[y0:y1, x0:x1] = m
            out.append((c, s, M))
        return out


def exportar(run):
    from ultralytics import YOLO
    pt = os.path.join(R, 'runs', run, 'weights', 'best.pt')
    fp32 = os.path.join(OUT, f'{run}_fp32.onnx'); int8 = os.path.join(OUT, f'{run}_int8.onnx')
    if not os.path.exists(fp32):
        # nms=True: cabeza uno-a-muchos + NMS dentro del grafo, la misma con la que se evaluó el modelo en PyTorch.
        # La salida conserva el formato que lee la app ([1,300,38] + prototipos [1,32,160,160]).
        # conf=0.001 deja pasar todo para medir AP; la app filtra luego a 0,25. La cabeza uno-a-uno (nms=False) rinde menos
        # (mAP lesiones 0,283 frente a 0,311 en E1).
        f = YOLO(pt).export(format='onnx', imgsz=640, opset=17, simplify=True, dynamic=False, nms=True, conf=0.001, iou=0.7, device='cpu')
        shutil.copy(f, fp32)
    if not os.path.exists(int8):
        from onnxruntime.quantization import quantize_dynamic, QuantType
        from onnxruntime.quantization.shape_inference import quant_pre_process
        pre = fp32.replace('.onnx', '_pre.onnx')
        quant_pre_process(fp32, pre, skip_symbolic_shape=True)
        quantize_dynamic(pre, int8, weight_type=QuantType.QUInt8)
        os.remove(pre)
    s = ort.InferenceSession(fp32, providers=['CPUExecutionProvider'])
    print('salidas', [(o.name, o.shape) for o in s.get_outputs()])
    return fp32, int8


def evaluar(nombre, pred, paths):
    ev = Evaluador('test')
    for p in paths:
        ev.agregar_imagen(p, pred(cv2.imread(p)))
    ev.guardar(os.path.join(RES, 'regs', f'{nombre}_test.pkl'))
    res = ev.resultado()
    bs = bootstrap(ev.regs, n=500)
    res['ic95'] = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in bs.items()}
    ims = [cv2.imread(p) for p in paths[:40]]
    for im in ims[:3]:
        pred(im, conf=CONF_APP)
    t = time.perf_counter()
    for im in ims:
        pred(im, conf=CONF_APP)
    res['latencia_ms_cpu_canal'] = (time.perf_counter() - t) / len(ims) * 1000
    json.dump(res, open(os.path.join(RES, f'eval_{nombre}_test.json'), 'w'), indent=1, default=float)
    g = res['global']
    print(f"{nombre:28s} mAP50-95_les={g['mAP50_95_les']:.3f} mIoU_les={g['mIoU_les']:.3f} IoU_fruto={g['IoU_fruto']:.3f} "
          f"MAE={g['sev_MAE']:.2f} CCC={g['sev_CCC']:.3f} κw={g['sev_kappa']:.3f} CPU={res['latencia_ms_cpu_canal']:.0f} ms", flush=True)
    return res


def paridad(run, fp32, int8, paths):
    """Concordancia de máscaras PyTorch vs ONNX fp32 vs ONNX int8 (umbral de despliegue)."""
    from ultralytics import YOLO
    m = YOLO(os.path.join(R, 'runs', run, 'weights', 'best.pt'))
    A, B = OnnxSeg(fp32, 640), OnnxSeg(int8, 640)

    def union_por_clase(dets, h, w):
        U = np.zeros((4, h, w), bool)
        for c, s, mk in dets:
            U[c] |= mk > 0
        return U

    filas = []
    for p in paths:
        img = cv2.imread(p); h, w = img.shape[:2]
        r = m.predict(img, imgsz=640, conf=CONF_APP, retina_masks=True, verbose=False)[0]
        pt = [] if r.masks is None else [(int(c), float(s), (mk > 0.5).astype(np.uint8)) for c, s, mk in
                                         zip(r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.masks.data.cpu().numpy())]
        Up, Uf, Ui = union_por_clase(pt, h, w), union_por_clase(A(img, CONF_APP), h, w), union_por_clase(B(img, CONF_APP), h, w)
        for nom, U in (('fp32', Uf), ('int8', Ui)):
            for c in range(4):
                inter, uni = (Up[c] & U[c]).sum(), (Up[c] | U[c]).sum()
                if uni:
                    filas.append(dict(imagen=os.path.basename(p), formato=nom, clase=c, iou=inter / uni))
            les_p, les_o = Up[1:].any(0) & Up[0], U[1:].any(0) & U[0]
            sp = 100 * les_p.sum() / max(Up[0].sum(), 1); so = 100 * les_o.sum() / max(U[0].sum(), 1)
            filas.append(dict(imagen=os.path.basename(p), formato=nom, clase='sev', dif_sev=so - sp))
    import pandas as pd
    df = pd.DataFrame(filas); df.to_csv(os.path.join(RES, f'paridad_{run}.csv'), index=False)
    res = {}
    for nom in ('fp32', 'int8'):
        d = df[df.formato == nom]
        res[nom] = dict(iou_medio=float(d.iou.mean()), iou_p5=float(d.iou.quantile(0.05)),
                        sev_dif_abs_media=float(d.dif_sev.abs().mean()), sev_dif_abs_max=float(d.dif_sev.abs().max()))
    res['MB'] = {'fp32': os.path.getsize(fp32) / 2**20, 'int8': os.path.getsize(int8) / 2**20}
    json.dump(res, open(os.path.join(RES, f'paridad_{run}.json'), 'w'), indent=1)
    print('paridad', json.dumps(res, indent=1))


if __name__ == '__main__':
    paths = imagenes('test')
    fp32, int8 = exportar(RUN)
    paridad(RUN, fp32, int8, paths)
    fruto_app = OnnxSeg(os.path.join(ASSETS, 'gulupa_fruto.onnx'), 480)
    viejo = OnnxSeg(os.path.join(ASSETS, 'gulupa_lesiones.onnx'), 640, mapa={1: 3, 2: 1, 3: 2})  # viejo: 1 scab, 2 anthr, 3 oil
    nuevo32, nuevo8 = OnnxSeg(fp32, 640), OnnxSeg(int8, 640)
    if not os.path.exists(os.path.join(RES, 'eval_APP_v030_test.json')):
        evaluar('APP_v030', CanalApp(fruto_app, viejo, gris=128), paths)
    evaluar(f'NUEVO_fp32_{RUN}', nuevo32, paths)
    evaluar(f'NUEVO_int8_{RUN}', nuevo8, paths)
    evaluar(f'APP_v040_{RUN}', CanalApp(fruto_app, nuevo32, gris=114, respaldo=0.5), paths)
