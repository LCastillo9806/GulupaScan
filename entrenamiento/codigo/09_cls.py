"""Evalúa el clasificador de fruto (E3) en test: frente a la carpeta y frente al daño dominante anotado.
Figura S8: matrices de confusión del clasificador.
"""
import os, glob, json
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, f1_score, accuracy_score
from ultralytics import YOLO
from estilo import *  # noqa

RES = os.path.join(R, 'resultados')
CL = ['Healthy', 'Anthracnose', 'Oil_spot', 'Scab']


def main(name='E3_yolo26s_cls'):
    m = YOLO(os.path.join(R, 'runs', name, 'weights', 'best.pt'))
    im = pd.read_csv(os.path.join(RES, 'dataset_imagenes.csv')).set_index('imagen')
    filas = []
    for p in sorted(glob.glob(os.path.join(R, 'ds', 'cls', 'test', '*', '*.jpg'))):
        n = os.path.basename(p)[:-4]; r = m.predict(p, verbose=False)[0]
        pred = r.names[int(r.probs.top1)]
        s = im.loc[n]
        sev = {'Anthracnose': s.sev_anthracnose, 'Oil_spot': s.sev_oil_spot, 'Scab': s.sev_scab}
        dom = max(sev, key=sev.get) if s.sev_gt > 0 else 'Healthy'
        filas.append(dict(imagen=n, carpeta=s.clase_fruto, dominante_anotado=dom, pred=pred, conf=float(r.probs.top1conf)))
    df = pd.DataFrame(filas); df.to_csv(os.path.join(RES, 'cls_predicciones_test.csv'), index=False)
    out = {}
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.1))
    for ax, ref, tit in [(axs[0], 'carpeta', 'Referencia: carpeta'), (axs[1], 'dominante_anotado', 'Referencia: daño dominante anotado')]:
        cm = confusion_matrix(df[ref], df.pred, labels=CL); acc = accuracy_score(df[ref], df.pred); f1 = f1_score(df[ref], df.pred, average='macro')
        out[ref] = dict(exactitud=acc, f1_macro=f1, matriz=cm.tolist())
        cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        ax.imshow(cmn, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
        for i in range(4):
            for j in range(4):
                ax.text(j, i, cm[i, j], ha='center', va='center', fontsize=7, color='white' if cmn[i, j] > .55 else TXT)
        et = ['Sano', 'Antracn.', 'M. aceite', 'Roña']
        ax.set_xticks(range(4), et, fontsize=7); ax.set_yticks(range(4), et, fontsize=7); ax.set_xlabel('Predicción YOLO26s-cls')
        ax.set_title(f'{tit}\nexactitud {acc:.3f} · F1 macro {f1:.3f}', fontsize=7.5)
    panel(axs[0], 'a'); panel(axs[1], 'b')
    fig.tight_layout(); guardar(fig, 'FigS8_clasificador_fruto')
    json.dump(out, open(os.path.join(RES, 'cls_eval.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: {kk: v[kk] for kk in ['exactitud', 'f1_macro']} for k, v in out.items()}, indent=1))


if __name__ == '__main__':
    main()
