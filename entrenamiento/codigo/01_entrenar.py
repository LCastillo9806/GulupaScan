"""Entrena un modelo Ultralytics con hiperparámetros comunes a todos los experimentos.

uso: python 01_entrenar.py <modelo.pt> <dataset: multi|fruto|lesiones|cls> <imgsz> <nombre> [epocas] [batch] [seed] [hiperparametros.yaml]

Con hiperparametros.yaml (p. ej. runs/T1_yolo26n_tune/best_hyperparameters.yaml) esos valores reemplazan a los comunes
y se entrena con AdamW, igual que en el ajuste.
"""
import sys, os, json, time
from ultralytics import YOLO

R = os.path.dirname(os.path.abspath(__file__))


def main():
    w, ds, imgsz, name = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    ep = int(sys.argv[5]) if len(sys.argv) > 5 else 150
    batch = int(sys.argv[6]) if len(sys.argv) > 6 else 8
    seed = int(sys.argv[7]) if len(sys.argv) > 7 else 0
    out = os.path.join(R, 'runs', name)
    if os.path.exists(os.path.join(out, 'weights', 'best.pt')) and os.path.exists(os.path.join(out, 'fin.json')):
        print('ya existe', name); return
    data = os.path.join(R, 'ds', ds) if ds == 'cls' else os.path.join(R, 'ds', ds, 'data.yaml')
    t0 = time.time()
    last = os.path.join(out, 'weights', 'last.pt')
    if os.path.exists(last):  # corte inesperado: reanudar
        print('reanudando', name)
        YOLO(last).train(resume=True)
        json.dump(dict(modelo=w, dataset=ds, imgsz=imgsz, epocas=ep, batch=batch, seed=seed, reanudado=True,
                       minutos=round((time.time() - t0) / 60, 2)), open(os.path.join(out, 'fin.json'), 'w'))
        return
    m = YOLO(w)
    kw = dict(data=data, imgsz=imgsz, epochs=ep, batch=batch, patience=40, seed=seed, deterministic=False,
              project=os.path.join(R, 'runs'), name=name, exist_ok=True, workers=4, plots=True,
              cos_lr=True, close_mosaic=15, verbose=False)
    if ds != 'cls':
        # el fruto ya viene sin fondo y centrado: aumentos geométricos y de color moderados
        kw.update(degrees=180, flipud=0.5, fliplr=0.5, hsv_h=0.01, hsv_s=0.4, hsv_v=0.3,
                  scale=0.3, mosaic=1.0, mixup=0.0, copy_paste=0.1, overlap_mask=False)
    else:
        kw.update(degrees=180, flipud=0.5, fliplr=0.5, hsv_h=0.01)
    hyp = sys.argv[8] if len(sys.argv) > 8 else None
    if hyp:
        import yaml
        kw.update({k: v for k, v in yaml.safe_load(open(hyp)).items()}, optimizer='AdamW')
    m.train(**kw)
    json.dump(dict(modelo=w, dataset=ds, imgsz=imgsz, epocas=ep, batch=batch, seed=seed, hiperparametros=hyp,
                   minutos=round((time.time() - t0) / 60, 2)), open(os.path.join(out, 'fin.json'), 'w'))


if __name__ == '__main__':
    main()
