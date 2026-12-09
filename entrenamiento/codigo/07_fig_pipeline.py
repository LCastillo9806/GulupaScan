"""Figura 4: cadena de análisis paso a paso para cada daño, con el modelo elegido.
Figura 6: comparación cualitativa de los dos mejores modelos frente a la anotación.
uso: python 07_fig_pipeline.py <mejor> <segundo>
"""
import os, sys, glob, json, pickle, importlib.util
import numpy as np, cv2, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from estilo import *  # noqa
from metricas import leer_gt, NAMES, CONF

spec = importlib.util.spec_from_file_location('ev', os.path.join(R, '03_evaluar.py'))
ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
RES = os.path.join(R, 'resultados')
GRIS = 114


def rgb(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def analizar(pred, img):
    """Ejecuta el modelo y deriva fruto, recorte sin fondo, lesiones y severidad."""
    h, w = img.shape[:2]
    P = [t for t in pred(img) if t[1] >= CONF]
    fr = [t for t in P if t[0] == 0]
    fm = (max(fr, key=lambda t: t[1])[2] > 0) if fr else np.ones((h, w), bool)
    les = {c: np.zeros((h, w), bool) for c in (1, 2, 3)}
    inst = []
    for c, s, m in P:
        if c > 0:
            les[c] |= (m > 0) & fm; inst.append((c, s, (m > 0) & fm))
    dano = les[1] | les[2] | les[3]
    sev = {NAMES[c]: 100 * les[c].sum() / fm.sum() for c in les}
    sev['total'] = 100 * dano.sum() / fm.sum()
    return dict(fm=fm, les=les, inst=inst, dano=dano, sev=sev)


def gt_sev(path, img):
    h, w = img.shape[:2]
    g = leer_gt(path.replace('images', 'labels')[:-4] + '.txt', h, w)
    fm = np.zeros((h, w), bool); les = {c: np.zeros((h, w), bool) for c in (1, 2, 3)}
    for k, m in g:
        if k == 0:
            fm |= m > 0
        else:
            les[k] |= m > 0
    for c in les:
        les[c] &= fm
    d = les[1] | les[2] | les[3]
    s = {NAMES[c]: 100 * les[c].sum() / max(fm.sum(), 1) for c in les}; s['total'] = 100 * d.sum() / max(fm.sum(), 1)
    return dict(fm=fm, les=les, sev=s, inst=[(k, 1.0, m > 0) for k, m in g if k > 0])


def recorte(mask, m=0.04):
    ys, xs = np.where(mask); h, w = mask.shape
    return max(ys.min() - int(m * h), 0), min(ys.max() + int(m * h), h), max(xs.min() - int(m * w), 0), min(xs.max() + int(m * w), w)


def capa_lesiones(img, inst, fm, sinfondo=True):
    base = img.copy()
    if sinfondo:
        base[~fm] = GRIS
    ov = base.copy()
    for c, s, m in sorted(inst, key=lambda t: -t[2].sum()):
        col = np.array(BGR[NAMES[c]])
        ov[m] = (0.35 * ov[m] + 0.65 * col).astype(np.uint8)
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(ov, cs, -1, tuple(int(v) for v in col), max(2, img.shape[1] // 350))
    return ov


def mapa_tejido(a, shape):
    h, w = shape
    M = np.full((h, w, 3), 255, np.uint8)
    M[a['fm']] = (172, 222, 176)  # tejido sano: verde claro (BGR)
    for c in (2, 1, 3):
        M[a['les'][c]] = BGR[NAMES[c]]
    return M


def elegir_ejemplos(rg):
    im = pd.read_csv(os.path.join(RES, 'dataset_imagenes.csv'))
    im = im[im.particion == 'test'].copy(); im['clase_fruto'] = im.imagen.map(tipo_dano())
    ej = []
    for cf in TIPOS:
        sub = im[im.clase_fruto == cf].copy()
        # ejemplo representativo: severidad cercana a la mediana de la clase y buena estimación
        sub['err'] = [abs(rg[n]['sev']['pred']['total'] - rg[n]['sev']['gt']['total']) if n in rg else 99 for n in sub.imagen]
        med = sub.sev_gt.median()
        sub['score'] = sub.err + 0.3 * (sub.sev_gt - med).abs()
        ej.append(sub.sort_values('score').imagen.iloc[0])
    return ej


def fig_pipeline(mejor):
    pred = ev.construir(mejor)
    rg = pickle.load(open(os.path.join(RES, 'regs', f'{mejor}_test.pkl'), 'rb'))
    ejemplos = elegir_ejemplos(rg)
    cols = ['1 · Imagen\nde entrada', '2 · Segmentación\ndel fruto', '3 · Recorte\nsin fondo', '4 · Instancias\nde lesión',
            '5 · Tejido sano\nvs. dañado', '6 · Severidad\n(% del fruto)']
    fig = plt.figure(figsize=(7.2, 1.45 * len(ejemplos) + 0.6))
    gs = fig.add_gridspec(len(ejemplos), 7, width_ratios=[1, 1, 1, 1, 1, 0.32, 1.15], wspace=0.06, hspace=0.12)
    filas = []
    for i, n in enumerate(ejemplos):
        p = glob.glob(os.path.join(R, 'ds', 'multi', 'test', 'images', n + '.jpg'))[0]
        img = cv2.imread(p); a = analizar(pred, img); g = gt_sev(p, img)
        y0, y1, x0, x1 = recorte(a['fm'])
        seg = img.copy(); ov = seg.copy(); ov[a['fm']] = (0.6 * ov[a['fm']] + 0.4 * np.array(BGR['fruit'])).astype(np.uint8)
        cs, _ = cv2.findContours(a['fm'].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(ov, cs, -1, BGR['fruit'], max(3, img.shape[1] // 200))
        sinf = img.copy(); sinf[~a['fm']] = GRIS
        paneles = [img, ov, sinf[y0:y1, x0:x1], capa_lesiones(img, a['inst'], a['fm'])[y0:y1, x0:x1], mapa_tejido(a, img.shape[:2])[y0:y1, x0:x1]]
        for j, P in enumerate(paneles):
            ax = fig.add_subplot(gs[i, j]); ax.imshow(rgb(P)); ax.set_xticks([]); ax.set_yticks([])
            for s in ax.spines.values():
                s.set_visible(False)
            ax.grid(False)
            if i == 0:
                ax.set_title(cols[j], fontsize=6.5, loc='center', fontweight='bold')
            if j == 0:
                cf = tipo_dano()[n]
                ax.set_ylabel(NOM[cf].replace(' ', chr(10)), fontsize=8, fontweight='bold')
            if j == 3:
                ax.text(0.02, 0.02, f"{len(a['inst'])} lesión" + ("" if len(a['inst']) == 1 else "es"), transform=ax.transAxes, fontsize=5.5, color='white',
                        bbox=dict(boxstyle='round,pad=0.2', fc='#191919', alpha=0.6, lw=0))
        # barra de severidad: estimada vs anotada
        ax = fig.add_subplot(gs[i, 6])
        for k, (lbl, s) in enumerate([('Estimada', a['sev']), ('Anotada', g['sev'])]):
            left = 0
            for c in ['anthracnose', 'oil_spot', 'scab']:
                ax.barh(k, s[c], left=left, color=C_CLS[c], height=0.6, edgecolor='white', lw=0.8); left += s[c]
            ax.barh(k, 100 - left, left=left, color='#acdeb0', height=0.6, edgecolor='white', lw=0.8)
            ax.text(101, k, f"{s['total']:.1f} %", va='center', fontsize=6.5, color=TXT)
        ax.set_yticks([0, 1], ['Estimada', 'Anotada'], fontsize=6); ax.tick_params(axis='y', length=0); ax.set_xlim(0, 125); ax.set_xticks([0, 50, 100], ['0', '50', '100 %'], fontsize=5.5)
        ax.invert_yaxis(); ax.grid(False); ax.spines['left'].set_visible(False)
        if i == 0:
            ax.set_title(cols[5], fontsize=6.5, loc='center', fontweight='bold')
        filas.append(dict(imagen=n, **{f'pred_{k}': v for k, v in a['sev'].items()}, **{f'gt_{k}': v for k, v in g['sev'].items()}))
    fig.legend(handles=[Patch(color='#acdeb0', label='Tejido sano')] + [Patch(color=C_CLS[c], label=NOM[c]) for c in ['anthracnose', 'oil_spot', 'scab']],
               ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.005), fontsize=7)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.95, bottom=0.07)
    guardar(fig, 'Fig4_cadena_segmentacion_severidad')
    pd.DataFrame(filas).to_csv(os.path.join(RES, 'fig4_ejemplos.csv'), index=False)


def fig_cualitativa(mejor, segundo, n_ej=6):
    preds = {m: ev.construir(m) for m in (mejor, segundo)}
    ra = pickle.load(open(os.path.join(RES, 'regs', f'{mejor}_test.pkl'), 'rb'))
    rb = pickle.load(open(os.path.join(RES, 'regs', f'{segundo}_test.pkl'), 'rb'))
    # casos donde los modelos difieren más en severidad + casos difíciles (lesiones muy pequeñas)
    dif = sorted(ra, key=lambda n: -abs(ra[n]['sev']['pred']['total'] - rb[n]['sev']['pred']['total']))
    sel = []; TD = tipo_dano()
    for n in dif:
        cf = TD[n]
        if sum(TD[s] == cf for s in sel) < 2 and cf != 'Healthy':
            sel.append(n)
        if len(sel) >= n_ej:
            break
    fig, axs = plt.subplots(len(sel), 4, figsize=(7.2, 1.85 * len(sel)))
    for i, n in enumerate(sel):
        p = os.path.join(R, 'ds', 'multi', 'test', 'images', n + '.jpg'); img = cv2.imread(p); g = gt_sev(p, img)
        y0, y1, x0, x1 = recorte(g['fm'] if g['fm'].any() else np.ones(img.shape[:2], bool))
        a1 = analizar(preds[mejor], img); a2 = analizar(preds[segundo], img)
        pan = [(img, 'Imagen'), (capa_lesiones(img, g['inst'], g['fm'], False), f"Anotación · {g['sev']['total']:.1f} %"),
               (capa_lesiones(img, a1['inst'], a1['fm'], False), f"{etiqueta(mejor)} · {a1['sev']['total']:.1f} %"),
               (capa_lesiones(img, a2['inst'], a2['fm'], False), f"{etiqueta(segundo)} · {a2['sev']['total']:.1f} %")]
        for j, (P, t) in enumerate(pan):
            ax = axs[i, j]; ax.imshow(rgb(P[y0:y1, x0:x1])); ax.axis('off'); ax.set_title(t, fontsize=6.5, loc='center', fontweight='normal')
    fig.legend(handles=[Patch(color=C_CLS[c], label=NOM[c]) for c in ['anthracnose', 'oil_spot', 'scab']], ncol=3, loc='lower center', fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); guardar(fig, 'Fig6_comparacion_cualitativa')


def fig_galeria(mejor, por_clase=4):
    """Figura S7: galería por daño (fruto sin fondo + lesiones) con el modelo elegido."""
    pred = ev.construir(mejor)
    im = pd.read_csv(os.path.join(RES, 'dataset_imagenes.csv')); im = im[im.particion == 'test'].copy(); im['clase_fruto'] = im.imagen.map(tipo_dano())
    fig, axs = plt.subplots(5, por_clase * 2, figsize=(7.2, 5.5))
    for i, cf in enumerate(TIPOS):
        sub = im[im.clase_fruto == cf].sort_values('sev_gt')
        idx = np.linspace(0, len(sub) - 1, por_clase).round().astype(int)
        for k, n in enumerate(sub.imagen.iloc[idx]):
            p = os.path.join(R, 'ds', 'multi', 'test', 'images', n + '.jpg'); img = cv2.imread(p); a = analizar(pred, img)
            y0, y1, x0, x1 = recorte(a['fm'])
            sinf = img.copy(); sinf[~a['fm']] = GRIS
            axs[i, 2 * k].imshow(rgb(sinf[y0:y1, x0:x1])); axs[i, 2 * k + 1].imshow(rgb(mapa_tejido(a, img.shape[:2])[y0:y1, x0:x1]))
            axs[i, 2 * k + 1].set_title(f"{a['sev']['total']:.1f} %", fontsize=6, loc='center', fontweight='normal', pad=2)
        axs[i, 0].set_ylabel(NOM[cf].replace(' ', chr(10)), fontsize=7, fontweight='bold')
    for ax in axs.ravel():
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.legend(handles=[Patch(color='#acdeb0', label='Tejido sano')] + [Patch(color=C_CLS[c], label=NOM[c]) for c in ['anthracnose', 'oil_spot', 'scab']],
               ncol=4, loc='lower center', fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); guardar(fig, 'FigS7_galeria_severidad')


if __name__ == '__main__':
    mejor, segundo = sys.argv[1], sys.argv[2]
    fig_pipeline(mejor); fig_cualitativa(mejor, segundo); fig_galeria(mejor)
