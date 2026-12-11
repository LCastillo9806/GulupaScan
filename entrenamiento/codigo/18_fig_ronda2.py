"""Figuras de la comparación completa (rondas 1 y 2): los 11 modelos evaluados en test.

No toca las figuras del informe entregado (informe/final); escribe en informe/ronda2/.

Figuras:
  FiguraR1_precision_vs_latencia   mAP50-95 de lesiones y CCC de severidad frente a la latencia en GPU (IC 95 %)
  FiguraR2_metricas_por_clase      AP50-95 y Dice de píxel por daño, los 11 modelos
  FiguraR3_confusion_pixeles       confusión de píxeles (% por fila): YOLO26n, Mask R-CNN, U-Net y SegFormer
  FiguraR4_comparacion_cualitativa anotación frente a los 4 modelos en 5 frutos de test (donde más discrepan)
  FiguraR5_severidad               dispersión y Bland-Altman de los mismos 4 modelos
  FiguraR6_curvas_entrenamiento    validación por época de Mask R-CNN, SegFormer y U-Net
Además: resultados/prueba_pareada_ronda2.json (bootstrap pareado por imagen, YOLO26n frente a cada modelo nuevo).

uso: python 18_fig_ronda2.py [r1 r2 ...] [--sin-cualitativa] [--boot N]
"""
import os, sys, json, pickle, importlib.util
import numpy as np, pandas as pd, cv2
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import estilo
from estilo import TXT, TXT2, C_CLS, NOM, BGR, panel, tipo_dano, C_TIPO
from metricas import NAMES, LES, agregar

R = estilo.R
RES = os.path.join(R, 'resultados')
OUT = os.path.join(R, 'informe', 'ronda2'); os.makedirs(OUT, exist_ok=True)

REF = 'E1_yolo26n_640'
MODELOS = ['E1_yolo26n_640', 'E1_yolo26s_640', 'E1_yolo11n_640', 'E1_yolo11s_640', 'E1_yolov8n_640', 'E1_yolov8s_640',
           'E2_E2A_yolo26n_fruto+E2B_yolo26s_lesiones_1024', 'E2_E2A_yolo26n_fruto+E2B_yolo11s_lesiones_1024',
           'E1_maskrcnn_r50', 'E4_unet_r34_1024', 'E4_segformer_b2_1024']
CUATRO = ['E1_yolo26n_640', 'E1_maskrcnn_r50', 'E4_unet_r34_1024', 'E4_segformer_b2_1024']
RONDA2 = ['E2_E2A_yolo26n_fruto+E2B_yolo11s_lesiones_1024', 'E1_maskrcnn_r50', 'E4_unet_r34_1024', 'E4_segformer_b2_1024']
# familias: las 5 de la ronda 1 + semánticos (#6a4ce2, validado con el resto de la paleta)
C_MOD = dict(estilo.C_MOD, **{'Semántico': '#6a4ce2'})


def familia(n):
    return 'Semántico' if n.startswith('E4_') else estilo.familia(n)


def etiqueta(n):
    if n.startswith('E4_'):
        return {'segformer_b2': 'SegFormer-B2', 'unet_r34': 'U-Net R34'}[n[3:].rsplit('_', 1)[0]] + '@1024'
    if n.startswith('E2_'):
        return '2 etapas ' + n.split('+')[1].split('_')[1].replace('yolo', 'YOLO')
    return estilo.etiqueta(n).replace('-seg', '')


def guardar(fig, nombre):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{nombre}.{ext}'))
    plt.close(fig)


def ev(n):
    return json.load(open(os.path.join(RES, f'eval_{n}_test.json')))


def regs(n):
    return pickle.load(open(os.path.join(RES, 'regs', f'{n}_test.pkl'), 'rb'))


def fig_r1():
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 6.6))
    for ax, k, yl in [(axs[0], 'mAP50_95_les', 'mAP50-95 de máscaras (lesiones)'), (axs[1], 'sev_CCC', 'CCC de severidad (Lin)')]:
        for n in MODELOS:
            e = ev(n); x = e['latencia_ms_gpu']; y = e['global'][k]; lo, hi = e['ic95'][k]; col = C_MOD[familia(n)]
            ax.errorbar(x, y, yerr=[[y - lo], [hi - y]], fmt='none', ecolor=col, elinewidth=1.1, alpha=0.5)
            ax.plot(x, y, 'o', ms=8 if n == REF else 6.5, color=col, mec='white', mew=1.1, zorder=3)
            if n in CUATRO or n.startswith('E2_'):
                dy = {'E2_E2A_yolo26n_fruto+E2B_yolo11s_lesiones_1024': -11}.get(n, 7)
                ax.annotate(etiqueta(n), (x, y), xytext=(5, dy), textcoords='offset points', fontsize=6.2, color=TXT,
                            fontweight='bold' if n == REF else 'normal')
        ax.set_xscale('log'); ax.set_xlim(12, 700)
        ax.set_xticks([20, 50, 100, 200, 500], ['20', '50', '100', '200', '500'])
        ax.xaxis.set_minor_formatter(plt.NullFormatter())
        ax.set_xlabel('Latencia en GPU RTX 3060 (ms/imagen, escala log)'); ax.set_ylabel(yl)
    axs[0].set_title('Precisión de lesiones'); axs[1].set_title('Concordancia de severidad')
    panel(axs[0], 'a'); panel(axs[1], 'b')
    h = [Line2D([], [], marker='o', ls='', color=C_MOD[f], label=f) for f in C_MOD]
    fig.legend(handles=h, ncol=len(h), loc='lower center', bbox_to_anchor=(0.5, -0.01), fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); guardar(fig, 'FiguraR1_precision_vs_latencia')


def fig_r2():
    orden = sorted(MODELOS, key=lambda n: ev(n)['global']['mAP50_95_les'])
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 4.0), sharey=True)
    for ax, k, tit in [(axs[0], 'AP50_95', 'AP50-95 de máscara'), (axs[1], 'Dice_pix', 'Dice de píxel')]:
        for j, c in enumerate(['anthracnose', 'oil_spot', 'scab']):
            ys = np.arange(len(orden)) + (j - 1) * 0.22
            ax.plot([ev(m)['clase'][c][k] for m in orden], ys, 'o', ms=5, color=C_CLS[c], mec='white', mew=0.6, label=NOM[c])
        ax.set_yticks(range(len(orden)), [etiqueta(m) for m in orden], fontsize=7)
        for t, m in zip(ax.get_yticklabels(), orden):
            t.set_color(C_MOD[familia(m)] if m in RONDA2 else TXT); t.set_fontweight('bold' if m in RONDA2 or m == REF else 'normal')
        ax.set_xlim(0, 1); ax.set_title(tit); ax.grid(axis='y', alpha=0.3)
    panel(axs[0], 'a'); panel(axs[1], 'b')
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, loc='lower center', bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.05, 1, 1)); guardar(fig, 'FiguraR2_metricas_por_clase')


def fig_r3():
    TD = tipo_dano()
    fig, axs = plt.subplots(2, 4, figsize=(7.4, 4.3))
    for j, n in enumerate(CUATRO):
        rg = regs(n); ims = list(rg)
        g = np.array([rg[i]['sev']['gt']['total'] for i in ims]); p = np.array([rg[i]['sev']['pred']['total'] for i in ims])
        cf = [TD.get(i, 'Healthy') for i in ims]
        ax = axs[0, j]
        for k in C_TIPO:
            s = np.array([c == k for c in cf])
            ax.scatter(g[s], p[s], s=9, color=C_TIPO[k], label=NOM[k], alpha=0.85, lw=0.3, edgecolor='white')
        ax.plot([0, 100], [0, 100], color=TXT2, lw=0.9, ls='--')
        e = ev(n)['global']
        ax.text(0.04, 0.96, f"CCC {e['sev_CCC']:.3f}\nMAE {e['sev_MAE']:.2f} pp\nκw {e['sev_kappa']:.3f}", transform=ax.transAxes, va='top', fontsize=6, color=TXT)
        ax.set_xlim(-2, 102); ax.set_ylim(-2, 102); ax.set_aspect('equal'); ax.set_title(etiqueta(n), fontsize=7.5)
        ax.set_xlabel('Anotada (%)', fontsize=7); ax.set_ylabel('Estimada (%)' if j == 0 else '', fontsize=7); ax.tick_params(labelsize=6)
        ax = axs[1, j]
        m = (g + p) / 2; d = p - g; b = d.mean(); lo = 1.96 * d.std(ddof=1)
        ax.scatter(m, d, s=8, color=C_MOD[familia(n)], alpha=0.7, lw=0)
        for v, ls in [(b, '-'), (b + lo, '--'), (b - lo, '--')]:
            ax.axhline(v, color=TXT2, lw=0.9, ls=ls)
        ax.text(0.97, 0.04, f'sesgo {b:+.1f}\nLdA ±{lo:.1f} pp', transform=ax.transAxes, ha='right', va='bottom', fontsize=6, color=TXT)
        ax.set_ylim(-72, 72); ax.set_xlim(-2, 100); ax.tick_params(labelsize=6)
        ax.set_xlabel('Media (%)', fontsize=7); ax.set_ylabel('Estimada − anotada (pp)' if j == 0 else '', fontsize=7)
    panel(axs[0, 0], 'a'); panel(axs[1, 0], 'b')
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, ncol=5, loc='lower center', bbox_to_anchor=(0.5, -0.02), fontsize=6.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); guardar(fig, 'FiguraR5_severidad')


def fig_r4():
    et = ['Fondo', 'Sano', 'Antracn.', 'M. aceite', 'Roña']
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.4))
    out = {}
    for ax, n in zip(axs, CUATRO):
        rg = regs(n); M = sum(rg[i]['conf_pix'] for i in rg).astype(float); Mn = M / M.sum(1, keepdims=True)
        out[n] = Mn.tolist()
        ax.imshow(Mn, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
        for i in range(5):
            for j in range(5):
                ax.text(j, i, f'{100 * Mn[i, j]:.0f}', ha='center', va='center', fontsize=5.5, color='white' if Mn[i, j] > .55 else TXT)
        ax.set_xticks(range(5), et, rotation=40, ha='right', fontsize=5.5); ax.set_yticks(range(5), et if n == CUATRO[0] else [''] * 5, fontsize=5.5)
        ax.set_title(etiqueta(n), fontsize=7, loc='center')
    axs[0].set_ylabel('Anotación', fontsize=7); fig.text(0.5, 0.01, 'Predicción (% de los píxeles de cada fila)', ha='center', fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); guardar(fig, 'FiguraR3_confusion_pixeles')
    json.dump(out, open(os.path.join(RES, 'confusion_pixeles_ronda2.json'), 'w'), indent=1)
    return out


def fig_r5():
    spec = importlib.util.spec_from_file_location('fp', os.path.join(R, '07_fig_pipeline.py'))
    fp = importlib.util.module_from_spec(spec); spec.loader.exec_module(fp)
    preds = {m: fp.ev.construir(m) for m in CUATRO}
    TD = tipo_dano(); rgs = {m: regs(m) for m in CUATRO}
    # un fruto por daño anotado: donde los 4 modelos más discrepan en severidad
    sel = []
    for cf in ['Anthracnose', 'Oil_spot', 'Scab', 'Combinado', 'Anthracnose']:
        cand = [i for i in rgs[REF] if TD.get(i) == cf and i not in sel]
        cand.sort(key=lambda i: -np.std([rgs[m][i]['sev']['pred']['total'] for m in CUATRO]))
        sel.append(cand[0])
    fig, axs = plt.subplots(len(sel), 6, figsize=(7.4, 1.4 * len(sel) + 0.3))
    for i, n in enumerate(sel):
        p = os.path.join(R, 'ds', 'multi', 'test', 'images', n + '.jpg'); img = cv2.imread(p); g = fp.gt_sev(p, img)
        y0, y1, x0, x1 = fp.recorte(g['fm'] if g['fm'].any() else np.ones(img.shape[:2], bool))
        pan = [(img, NOM[TD[n]]), (fp.capa_lesiones(img, g['inst'], g['fm'], False), f"Anotación {g['sev']['total']:.1f} %")]
        for m in CUATRO:
            a = fp.analizar(preds[m], img)
            pan.append((fp.capa_lesiones(img, a['inst'], a['fm'], False), f"{etiqueta(m)} {a['sev']['total']:.1f} %"))
        for j, (P, t) in enumerate(pan):
            ax = axs[i, j]; ax.imshow(cv2.cvtColor(P[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)); ax.axis('off')
            ax.set_title(t, fontsize=5.6, loc='center', fontweight='bold' if j == 0 else 'normal')
    fig.legend(handles=[Patch(color=C_CLS[c], label=NOM[c]) for c in ['anthracnose', 'oil_spot', 'scab']], ncol=3, loc='lower center', fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); guardar(fig, 'FiguraR4_comparacion_cualitativa')
    return sel


def fig_r6():
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.8))
    h = json.load(open(os.path.join(R, 'runs', 'E1_maskrcnn_r50', 'historial.json')))
    e = [x['epoch'] for x in h if x['val_mAP50_95_M'] == x['val_mAP50_95_M']]; v = [x['val_mAP50_95_M'] for x in h if x['val_mAP50_95_M'] == x['val_mAP50_95_M']]
    axs[0].plot(e, v, 'o-', ms=3.5, color=C_MOD['Mask R-CNN'], label='Mask R-CNN R50')
    d = pd.read_csv(os.path.join(R, 'runs', REF, 'results.csv')); d.columns = [c.strip() for c in d.columns]
    axs[0].plot(d.epoch, d['metrics/mAP50-95(M)'], '-', lw=1.2, color=C_MOD['YOLO26'], label='YOLO26n (referencia)')
    axs[0].set_xlabel('Época'); axs[0].set_ylabel('mAP50-95 (máscara), validación'); axs[0].legend(fontsize=6.5)
    for n, ls in [('E4_unet_r34_1024', '-'), ('E4_segformer_b2_1024', '--')]:
        h = json.load(open(os.path.join(R, 'runs', n, 'historial.json')))
        ok = [x for x in h if x['mIoU_les_val'] == x['mIoU_les_val']]
        axs[1].plot([x['epoch'] for x in ok], [x['mIoU_les_val'] for x in ok], ls, marker='o', ms=3, color=C_MOD['Semántico'], label=etiqueta(n))
    axs[1].set_xlabel('Época'); axs[1].set_ylabel('mIoU de lesiones, validación'); axs[1].legend(fontsize=6.5)
    panel(axs[0], 'a'); panel(axs[1], 'b')
    fig.tight_layout(); guardar(fig, 'FiguraR6_curvas_entrenamiento')


def prueba_pareada(nb=1000):
    claves = ['mAP50_95_les', 'mIoU_les', 'sev_MAE', 'sev_CCC']
    ra = regs(REF); ims = list(ra); rng = np.random.default_rng(1)
    muestras = [[ims[i] for i in rng.integers(0, len(ims), len(ims))] for _ in range(nb)]
    def boot(rg):
        return [agregar({f'{k}#{j}': rg[k] for j, k in enumerate(s)})['global'] for s in muestras]
    ba = boot(ra); g0a = agregar(ra)['global']; out = {}
    for b in RONDA2:
        rb = regs(b); bb = boot(rb); g0b = agregar(rb)['global']; out[b] = {}
        for k in claves:
            v = np.array([x[k] - y[k] for x, y in zip(ba, bb)])
            out[b][k] = dict(yolo26n=g0a[k], otro=g0b[k], dif=g0a[k] - g0b[k], ic95=[float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                             p_bilateral=float(min(1, 2 * min((v <= 0).mean(), (v >= 0).mean()))))
        print(b, {k: (round(out[b][k]['dif'], 4), round(out[b][k]['p_bilateral'], 3)) for k in claves}, flush=True)
    json.dump(dict(referencia=REF, n_bootstrap=nb, resultados=out), open(os.path.join(RES, 'prueba_pareada_ronda2.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    nb = int(sys.argv[sys.argv.index('--boot') + 1]) if '--boot' in sys.argv else 1000
    solo = [a for a in sys.argv[1:] if a.startswith('r')]  # p. ej. r1 r2: solo esas figuras
    for k, f in [('r1', fig_r1), ('r2', fig_r2), ('r3', fig_r3), ('r4', fig_r4), ('r6', fig_r6)]:
        if not solo or k in solo:
            f()
    if ('--sin-cualitativa' not in sys.argv) and (not solo or 'r5' in solo):
        print('R5:', fig_r5(), flush=True)
    if not solo:
        prueba_pareada(nb)
