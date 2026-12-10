"""Parámetros, GFLOPs, tamaño ONNX y latencia ONNX en CPU (4 hilos, proxy de un teléfono de gama media).
uso: python 06_eficiencia.py <run> [...]   (E2_A+B suma las dos etapas)
"""
import os, sys, json, glob, time
import numpy as np, cv2, onnxruntime as ort
from ultralytics import YOLO

R = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(R, 'resultados')
F = os.path.join(RES, 'eficiencia.json')


def imgsz(n):
    for ln in open(os.path.join(R, 'runs', n, 'args.yaml')):
        if ln.startswith('imgsz:'):
            return int(ln.split(':')[1])


def uno(n):
    w = os.path.join(R, 'runs', n, 'weights', 'best.pt'); sz = imgsz(n)
    from ultralytics.utils.torch_utils import get_flops, get_num_params
    m = YOLO(w); info = (None, get_num_params(m.model), None, get_flops(m.model, sz))
    onx = w.replace('.pt', '.onnx')
    if not os.path.exists(onx):
        YOLO(w).export(format='onnx', imgsz=sz, simplify=True, dynamic=False, verbose=False)
    so = ort.SessionOptions(); so.intra_op_num_threads = 4
    s = ort.InferenceSession(onx, so, providers=['CPUExecutionProvider'])
    x = np.random.rand(1, 3, sz, sz).astype(np.float32)
    for _ in range(3):
        s.run(None, {s.get_inputs()[0].name: x})
    t = time.perf_counter(); k = 15
    for _ in range(k):
        s.run(None, {s.get_inputs()[0].name: x})
    return dict(params_M=info[1] / 1e6, GFLOPs=info[3], onnx_MB=os.path.getsize(onx) / 2**20,
                lat_cpu_onnx_ms=(time.perf_counter() - t) / k * 1000, imgsz=sz)


def main():
    d = json.load(open(F)) if os.path.exists(F) else {}
    for n in sys.argv[1:]:
        if n.startswith('E2_'):
            a, b = n[3:].split('+'); ea, eb = uno(a), uno(b)
            d[n] = {k: ea[k] + eb[k] for k in ['params_M', 'GFLOPs', 'onnx_MB', 'lat_cpu_onnx_ms']}
        elif 'maskrcnn' in n:
            import torch, importlib.util
            spec = importlib.util.spec_from_file_location('mr', os.path.join(R, '02_maskrcnn.py'))
            mr = importlib.util.module_from_spec(spec); spec.loader.exec_module(mr)
            m = mr.modelo(); d[n] = dict(params_M=sum(p.numel() for p in m.parameters()) / 1e6, GFLOPs=None, onnx_MB=None, lat_cpu_onnx_ms=None)
        else:
            d[n] = uno(n)
        print(n, d[n], flush=True)
        json.dump(d, open(F, 'w'), indent=1)


if __name__ == '__main__':
    main()
