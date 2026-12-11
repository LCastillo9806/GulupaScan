"""Juego completo de figuras del informe con los 11 modelos (rondas 1 y 2), numerado para publicación.

Genera las figuras nuevas y reúne en informe/final_11/ todas las del informe, con su número final:

  Principales                                    Origen
  Figura1_dataset                                informe/final (ronda 1)
  Figura2_ejemplos_anotados                      informe/final
  Figura3_cadena_segmentacion_severidad          informe/final
  Figura4_estrategias                            NUEVA: esquema de las cuatro estrategias comparadas
  Figura5_precision_vs_latencia                  18_fig_ronda2 (R1)
  Figura6_metricas_por_dano                      18_fig_ronda2 (R2)
  Figura7_confusion_pixeles                      18_fig_ronda2 (R3)
  Figura8_comparacion_cualitativa                18_fig_ronda2 (R4)
  Figura9_severidad                              18_fig_ronda2 (R5)
  Figura10_cadena_telefono                       NUEVA: la cadena de la app (antes un diagrama de texto)
  Figura11_app_emulador                          informe/final (Figura 9 de la ronda 1)
  Figura12_pantallas_android_ios                 informe/final (Figura 10)
  Figura13_android_ios                           informe/final (Figura 11)
  Suplementarias
  FiguraS1_curvas_entrenamiento_yolo             informe/final (S1)
  FiguraS2_curvas_validacion_ronda2              18_fig_ronda2 (R6)
  FiguraS3_curvas_PR                             NUEVA: precisión-sensibilidad por daño, 4 modelos
  FiguraS4_sensibilidad_vs_tamano                NUEVA: sensibilidad según el tamaño de la lesión, 4 modelos
  FiguraS5_severidad_11_modelos                  NUEVA: severidad estimada frente a anotada, los 11 modelos
  FiguraS6_diagnostico_fruto                     NUEVA: daño dominante del fruto, 4 modelos
  FiguraS7_mapa_metricas                         NUEVA: todas las métricas de los 11 modelos
  FiguraS8_semillas                              NUEVA: variación entre semillas de YOLO26n (E1 y T2)
  FiguraS9_galeria_severidad                     informe/final (S6)

uso: python 19_fig_completas.py   (antes: 18_fig_ronda2.py)
"""
import os, json, shutil, importlib.util
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D

spec = importlib.util.spec_from_file_location('r2', os.path.join(os.path.dirname(os.path.abspath(__file__)), '18_fig_ronda2.py'))
r2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r2)
from estilo import TXT, TXT2, C_CLS, NOM, C_TIPO, panel, tipo_dano  # noqa
from metricas import NAMES, LES, CONF, ap_coco

R, RES = r2.R, r2.RES
OUT = os.path.join(R, 'informe', 'final_11'); os.makedirs(OUT, exist_ok=True)
C_MOD, ev, regs, etiqueta, familia, REF, CUATRO, MODELOS = r2.C_MOD, r2.ev, r2.regs, r2.etiqueta, r2.familia, r2.REF, r2.CUATRO, r2.MODELOS
ESTILO_L = {'E1_yolo26n_640': '-', 'E1_maskrcnn_r50': '-', 'E4_unet_r34_1024': '-', 'E4_segformer_b2_1024': '--'}


def guardar(fig, nombre):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{nombre}.{ext}'))
    plt.close(fig)


def col(n):
    return C_MOD[familia(n)]


# ---------------------------------------------------------------- esquemas
def caja(ax, x, y, w, h, txt, c, fs=6.6, fuerte=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0,rounding_size=0.08',
                                fc=c, ec=c if c != 'white' else TXT2, lw=1.6 if fuerte else 0.9, alpha=1))
    ax.text(x, y, txt, ha='center', va='center', fontsize=fs, color=TXT, fontweight='bold' if fuerte else 'normal', linespacing=1.25)


def claro(hexc, a=0.16):
    h = hexc.lstrip('#'); rgb = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(1 - a * (1 - rgb))


def flecha(ax, x0, y0, x1, y1, txt=None, lado='arriba'):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=TXT2, lw=0.9, shrinkA=0, shrinkB=0, mutation_scale=8))
    if txt:
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        if lado == 'arriba':
            ax.text(xm, ym + 0.08, txt, ha='center', va='bottom', fontsize=5.8, color=TXT2, style='italic')
        else:  # a la izquierda de una flecha inclinada
            ax.text(xm - 0.1, ym, txt, ha='right', va='center', fontsize=5.8, color=TXT2, style='italic')


def fig_estrategias():
    fig, ax = plt.subplots(figsize=(7.4, 4.4)); ax.set_xlim(0, 10.4); ax.set_ylim(0.25, 5.85); ax.axis('off')
    W, H, WF, XF = 1.32, 0.86, 0.8, 3.05
    carriles = [
        ('Una etapa', 'YOLOv8 · YOLO11 · YOLO26\ntamaños n y s · 640 px\n6 modelos', C_MOD['YOLO26'],
         ['Detector de\ninstancias\n(YOLO)', 'Máscaras de\nfruto y\nlesiones']),
        ('Dos etapas', 'A: YOLO26n · 640 px\nB: YOLO26s o YOLO11s\n1024 px · 2 cadenas', C_MOD['Dos etapas'],
         ['Modelo A:\nfruto', 'Recorte\ncon fondo\ngris', 'Modelo B:\nlesiones']),
        ('Dos fases', 'Mask R-CNN\nR50-FPN v2\nlado menor 800 px', C_MOD['Mask R-CNN'],
         ['Propuestas\nde región\n(RPN)', 'Clase, caja\ny máscara\npor región']),
        ('Semántico', 'U-Net ResNet34\nSegFormer-B2\n1024 px', C_MOD['Semántico'],
         ['Clase por\npíxel\n(5 clases)', 'Componentes\nconexos →\nlesiones']),
    ]
    ys = [5.0, 3.62, 2.24, 0.86]
    xS, wS = 9.45, 1.45
    for (tit, sub, c, cajas), y in zip(carriles, ys):
        ax.add_patch(FancyBboxPatch((0.05, y - 0.6), 2.4, 1.2, boxstyle='round,pad=0,rounding_size=0.08', fc=claro(c, 0.10), ec='none'))
        ax.plot([0.13, 0.13], [y - 0.48, y + 0.48], color=c, lw=3, solid_capstyle='round')
        ax.text(0.3, y + 0.3, tit, fontsize=8, fontweight='bold', color=TXT, va='center')
        ax.text(0.3, y - 0.17, sub, fontsize=5.7, color=TXT2, va='center', linespacing=1.3)
        xs = [4.6, 6.15, 7.7] if len(cajas) == 3 else [4.85, 7.45]
        caja(ax, XF, y, WF, 0.6, 'Foto', 'white')
        prev = XF + WF / 2
        for x, t in zip(xs, cajas):
            caja(ax, x, y, W, H, t, claro(c), fs=6.2)
            flecha(ax, prev, y, x - W / 2, y); prev = x + W / 2
        flecha(ax, prev, y, xS - wS / 2, y)
    caja(ax, xS, 2.93, wS, 4.6, 'Severidad (%)\n\n100 × área de\nlesiones dentro\ndel fruto\n÷\nárea del fruto\n\npor daño\ny total', claro(TXT2, 0.08), fs=6.6, fuerte=True)
    ax.text(0.05, 5.82, 'Cuatro estrategias comparadas con los mismos datos y el mismo evaluador', fontsize=8.5, fontweight='bold', color=TXT, va='top')
    guardar(fig, 'Figura4_estrategias')


def fig_telefono():
    fig, ax = plt.subplots(figsize=(7.4, 2.6)); ax.set_xlim(0, 10.4); ax.set_ylim(0.4, 3.1); ax.axis('off')
    y, H = 1.7, 0.95
    c = C_MOD['YOLO26']
    caja(ax, 0.62, y, 1.05, H, 'Foto\n(cámara\no galería)', 'white', fs=6.2)
    caja(ax, 2.2, y, 1.45, H, 'Reducir según\nla resolución\nelegida', claro(TXT2, 0.08), fs=6.2)
    caja(ax, 3.95, y, 1.5, H, 'Modelo A: fruto\nYOLO26n 480 px\nint8 · 3,1 MB', claro(TXT2, 0.12), fs=6.2)
    caja(ax, 6.05, 2.45, 1.45, 0.72, 'Recorte +10 %\nfondo gris (114)', claro(TXT2, 0.08), fs=6.2)
    caja(ax, 6.05, 0.9, 1.45, 0.72, 'Plan B:\nfoto completa', 'white', fs=6.2)
    caja(ax, 8.05, y, 1.75, H + 0.1, 'Modelo B: lesiones\nYOLO26n 640 px\nfp32 · 10,7 MB', claro(c, 0.22), fs=6.2, fuerte=True)
    caja(ax, 9.83, y, 1.05, H, 'Severidad\npor daño y\ncategoría', claro(TXT2, 0.08), fs=6.2)
    flecha(ax, 1.145, y, 2.2 - 0.725, y); flecha(ax, 2.925, y, 3.95 - 0.75, y)
    flecha(ax, 4.7, y + 0.15, 6.05 - 0.725, 2.45); flecha(ax, 4.7, y - 0.15, 6.05 - 0.725, 0.9)
    ax.text(5.05, 2.5, 'fruto encontrado', ha='right', va='bottom', fontsize=5.8, color=TXT2, style='italic')
    ax.text(5.05, 0.85, 'sin fruto', ha='right', va='top', fontsize=5.8, color=TXT2, style='italic')
    flecha(ax, 6.775, 2.45, 8.05 - 0.875, y + 0.15); flecha(ax, 6.775, 0.9, 8.05 - 0.875, y - 0.15)
    flecha(ax, 8.925, y, 9.83 - 0.525, y)
    ax.text(8.05, 0.95, 'El plan B se acepta solo si B\nve el fruto con confianza ≥ 0,5', ha='center', fontsize=5.6, color=TXT2, va='top')
    ax.text(0.05, 3.07, 'Cadena de análisis en el teléfono (Android e iOS): dos modelos ONNX y un plan B', fontsize=8.5, fontweight='bold', color=TXT, va='top')
    guardar(fig, 'Figura10_cadena_telefono')


# ---------------------------------------------------------------- suplementarias nuevas
def leyenda4(fig, y=-0.02):
    h = [Line2D([], [], color=col(n), ls=ESTILO_L[n], lw=1.6, label=etiqueta(n)) for n in CUATRO]
    fig.legend(handles=h, ncol=4, loc='lower center', bbox_to_anchor=(0.5, y), fontsize=7)


def fig_pr():
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.7), sharey=True)
    for ax, c in zip(axs, LES):
        txt = []
        for n in CUATRO:
            rg = regs(n)
            sc = np.concatenate([rg[i]['ap'][c][0.5][0] for i in rg]); tp = np.concatenate([rg[i]['ap'][c][0.5][1] for i in rg])
            ngt = sum(rg[i]['ngt'][c] for i in rg)
            o = np.argsort(-sc); ctp = np.cumsum(tp[o]); prec = ctp / np.arange(1, len(o) + 1); rec = ctp / max(ngt, 1)
            ax.plot(rec, np.maximum.accumulate(prec[::-1])[::-1], ESTILO_L[n], color=col(n), lw=1.4)
            txt.append(f'{etiqueta(n).split("@")[0]}  {ap_coco(sc, tp, ngt):.2f}')
        if c == 3:  # en roña las curvas ocupan la parte alta: el recuadro va abajo a la izquierda
            ax.text(0.03, 0.03, 'AP50\n' + '\n'.join(txt), transform=ax.transAxes, ha='left', va='bottom', fontsize=5.6, color=TXT2, linespacing=1.35)
        else:
            ax.text(0.97, 0.97, 'AP50\n' + '\n'.join(txt), transform=ax.transAxes, ha='right', va='top', fontsize=5.6, color=TXT2, linespacing=1.35)
        ax.set_title(NOM[NAMES[c]], fontsize=8); ax.set_xlabel('Sensibilidad (recall)'); ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    axs[0].set_ylabel('Precisión')
    for a, l in zip(axs, 'abc'):
        panel(a, l)
    leyenda4(fig); fig.tight_layout(rect=(0, 0.08, 1, 1)); guardar(fig, 'FiguraS3_curvas_PR')


def fig_tamano():
    bins = [0, 0.05, 0.2, 1, 5, 101]; lab = ['<0,05', '0,05–0,2', '0,2–1', '1–5', '>5']
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.7), sharey=True)
    for ax, c in zip(axs, LES):
        for n in CUATRO:
            rg = regs(n)
            a = np.array([x[0] for i in rg for x in rg[i]['gt_det'][c]]); d = np.array([x[1] for i in rg for x in rg[i]['gt_det'][c]])
            idx = np.digitize(a, bins) - 1
            r = [d[idx == k].mean() if (idx == k).sum() >= 3 else np.nan for k in range(5)]
            ax.plot(range(5), r, ESTILO_L[n], marker='o', ms=3.5, color=col(n), lw=1.4)
        cnt = np.bincount(np.digitize(np.array([x[0] for i in regs(REF) for x in regs(REF)[i]['gt_det'][c]]), bins) - 1, minlength=5)[:5]
        ax.set_xticks(range(5), [f'{l}\nn={k}' for l, k in zip(lab, cnt)], fontsize=5.8)
        ax.set_title(NOM[NAMES[c]], fontsize=8); ax.set_xlabel('Área de la lesión (% del fruto)', fontsize=7); ax.set_ylim(0, 1.02)
    axs[0].set_ylabel('Sensibilidad (IoU ≥ 0,5)')
    for a, l in zip(axs, 'abc'):
        panel(a, l)
    leyenda4(fig); fig.tight_layout(rect=(0, 0.08, 1, 1)); guardar(fig, 'FiguraS4_sensibilidad_vs_tamano')


def fig_sev11():
    TD = tipo_dano()
    orden = sorted(MODELOS, key=lambda n: -ev(n)['global']['sev_CCC'])
    fig, axs = plt.subplots(3, 4, figsize=(7.4, 5.9))
    for ax, n in zip(axs.flat, orden):
        rg = regs(n); ims = list(rg)
        g = np.array([rg[i]['sev']['gt']['total'] for i in ims]); p = np.array([rg[i]['sev']['pred']['total'] for i in ims])
        cf = np.array([TD.get(i, 'Healthy') for i in ims])
        for k in C_TIPO:
            s = cf == k
            ax.scatter(g[s], p[s], s=6, color=C_TIPO[k], alpha=0.85, lw=0.2, edgecolor='white')
        ax.plot([0, 100], [0, 100], color=TXT2, lw=0.7, ls='--')
        e = ev(n)['global']
        ax.text(0.04, 0.96, f"CCC {e['sev_CCC']:.3f}\nMAE {e['sev_MAE']:.2f}", transform=ax.transAxes, va='top', fontsize=5.6, color=TXT)
        ax.set_title(etiqueta(n), fontsize=6.6, color=col(n) if n in r2.RONDA2 else TXT, fontweight='bold')
        ax.set_xlim(-2, 102); ax.set_ylim(-2, 102); ax.set_aspect('equal'); ax.tick_params(labelsize=5.5)
        ax.set_xticks([0, 50, 100]); ax.set_yticks([0, 50, 100])
    for ax in axs[:, 0]:
        ax.set_ylabel('Estimada (%)', fontsize=6.5)
    for ax in axs[-1, :]:
        ax.set_xlabel('Anotada (%)', fontsize=6.5)
    axs.flat[-1].axis('off')
    axs.flat[-1].legend(handles=[Patch(color=C_TIPO[k], label=NOM[k]) for k in C_TIPO], loc='center', fontsize=6.5, title='Daño anotado', title_fontsize=6.5)
    axs[1, 3].set_xlabel('Anotada (%)', fontsize=6.5)
    fig.tight_layout(); guardar(fig, 'FiguraS5_severidad_11_modelos')


def fig_diag():
    from sklearn.metrics import confusion_matrix, f1_score
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.35)); out = {}
    et = ['Sano', 'Antr.', 'M. ac.', 'Roña']
    for ax, n in zip(axs, CUATRO):
        rg = regs(n); gt, pr = [], []
        for i in rg:
            sg, sp = rg[i]['sev']['gt'], rg[i]['sev']['pred']
            gt.append(max(LES, key=lambda c: sg[NAMES[c]]) if sg['total'] > 0 else 0)
            pr.append(max(LES, key=lambda c: sp[NAMES[c]]) if sp['total'] > 0 else 0)
        cm = confusion_matrix(gt, pr, labels=[0, 1, 2, 3]); acc = np.trace(cm) / cm.sum(); f1 = f1_score(gt, pr, average='macro')
        pres = {}
        for c in LES:
            y = np.array([rg[i]['presencia'][c][0] for i in rg]); s = np.array([rg[i]['presencia'][c][1] for i in rg]) >= CONF
            pres[NAMES[c]] = dict(sensibilidad=float((s & y).sum() / max(y.sum(), 1)), especificidad=float((~s & ~y).sum() / max((~y).sum(), 1)))
        out[n] = dict(exactitud=float(acc), f1_macro=float(f1), presencia=pres, matriz=cm.tolist())
        cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        ax.imshow(cmn, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
        for i in range(4):
            for j in range(4):
                ax.text(j, i, cm[i, j], ha='center', va='center', fontsize=6.5, color='white' if cmn[i, j] > .55 else TXT)
        ax.set_xticks(range(4), et, fontsize=5.8); ax.set_yticks(range(4), et if n == CUATRO[0] else [''] * 4, fontsize=5.8)
        ax.set_title(f'{etiqueta(n)}\nexactitud {acc:.3f} · F1 {f1:.3f}', fontsize=6.3, loc='center')
    axs[0].set_ylabel('Daño dominante anotado', fontsize=6.5)
    fig.text(0.5, 0.01, 'Daño dominante estimado (número de frutos)', ha='center', fontsize=6.8)
    fig.tight_layout(rect=(0, 0.04, 1, 1)); guardar(fig, 'FiguraS6_diagnostico_fruto')
    json.dump(out, open(os.path.join(RES, 'diagnostico_fruto_ronda2.json'), 'w'), indent=1)
    return out


def fig_mapa():
    met = [('mAP50-95\nlesiones', lambda e: e['global']['mAP50_95_les'], 1), ('mIoU\nlesiones', lambda e: e['global']['mIoU_les'], 1),
           ('F1\nlesiones', lambda e: e['global']['F1_les'], 1),
           ('AP50-95\nantracn.', lambda e: e['clase']['anthracnose']['AP50_95'], 1), ('AP50-95\nm. aceite', lambda e: e['clase']['oil_spot']['AP50_95'], 1),
           ('AP50-95\nroña', lambda e: e['clase']['scab']['AP50_95'], 1),
           ('Dice\nantracn.', lambda e: e['clase']['anthracnose']['Dice_pix'], 1), ('Dice\nm. aceite', lambda e: e['clase']['oil_spot']['Dice_pix'], 1),
           ('Dice\nroña', lambda e: e['clase']['scab']['Dice_pix'], 1),
           ('MAE\nsev. (pp)', lambda e: e['global']['sev_MAE'], -1), ('CCC\nsev.', lambda e: e['global']['sev_CCC'], 1),
           ('κw\ngrados', lambda e: e['global']['sev_kappa'], 1), ('Latencia\nGPU (ms)', lambda e: e['latencia_ms_gpu'], -1)]
    orden = sorted(MODELOS, key=lambda n: -ev(n)['global']['sev_CCC'])
    V = np.array([[f(ev(n)) for _, f, _ in met] for n in orden])
    N = np.zeros_like(V)
    for j, (_, _, s) in enumerate(met):
        v = V[:, j] if s > 0 else -np.log(V[:, j]) if 'Latencia' in met[j][0] else -V[:, j]
        N[:, j] = (v - v.min()) / (v.max() - v.min())
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    ax.imshow(0.08 + 0.72 * N, cmap='Blues', vmin=0, vmax=1, aspect='auto'); ax.grid(False)
    for i in range(len(orden)):
        for j, (nm, _, _) in enumerate(met):
            v = V[i, j]; t = f'{v:.0f}' if 'Latencia' in nm else f'{v:.2f}' if 'MAE' in nm else f'{v:.3f}'.lstrip('0')
            ax.text(j, i, t, ha='center', va='center', fontsize=5.6, color='white' if 0.08 + 0.72 * N[i, j] > 0.55 else TXT,
                    fontweight='bold' if N[i, j] == 1 else 'normal')
    ax.set_xticks(range(len(met)), [m[0] for m in met], fontsize=5.8); ax.xaxis.tick_top()
    ax.set_yticks(range(len(orden)), [etiqueta(n) for n in orden], fontsize=6.5)
    for t, n in zip(ax.get_yticklabels(), orden):
        t.set_color(col(n) if n in r2.RONDA2 else TXT); t.set_fontweight('bold' if n in r2.RONDA2 or n == REF else 'normal')
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    fig.text(0.01, 0.01, 'Color: posición del modelo en cada columna (más oscuro = mejor; MAE y latencia invertidas, latencia en escala log). '
             'En negrita, el mejor de cada columna. Filas ordenadas por CCC.', fontsize=5.6, color=TXT2)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); guardar(fig, 'FiguraS7_mapa_metricas')


def fig_semillas():
    s = json.load(open(os.path.join(RES, 'semillas_E1_T2.json')))
    met = [('mAP50_95_les', 'mAP50-95 lesiones'), ('sev_MAE', 'MAE severidad (pp)'), ('sev_CCC', 'CCC severidad'), ('sev_kappa', 'κw grados')]
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.4))
    grupos = [('E1_yolo26n_640', 'Sin ajustar\n(E1, app)', C_MOD['YOLO26']), ('T2_yolo26n_640_tuned', 'Ajustado\n(T2)', TXT2)]
    for ax, (k, t) in zip(axs, met):
        for x, (n, lb, c) in enumerate(grupos):
            v = np.array(s[n][k]); m, sd = v.mean(), v.std(ddof=1)
            ax.errorbar(x, m, yerr=sd, fmt='_', color=c, ms=16, mew=2, elinewidth=1.2, capsize=0, zorder=2)
            for j, vv in enumerate(v):
                app = j == 0 and x == 0
                ax.plot(x + (j - 1) * 0.12, vv, marker='*' if app else 'o', ms=11 if app else 5.5, color=c, mec='white', mew=0.8, zorder=3, ls='none')
        ax.set_xticks([0, 1], [g[1] for g in grupos], fontsize=6.3); ax.set_xlim(-0.6, 1.6); ax.set_title(t, fontsize=7.5)
        ax.tick_params(axis='y', labelsize=6)
    for a, l in zip(axs, 'abcd'):
        panel(a, l)
    fig.text(0.5, 0.005, 'Puntos: semillas 0, 1 y 2 (estrella: la semilla 0 de E1, que usa la app). Raya y barra: media ± desviación estándar.',
             ha='center', fontsize=6, color=TXT2)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); guardar(fig, 'FiguraS8_semillas')


def numerar():
    F, R2 = os.path.join(R, 'informe', 'final'), os.path.join(R, 'informe', 'ronda2')
    copias = {
        'Figura1_dataset': (F, 'Figura1_dataset'), 'Figura2_ejemplos_anotados': (F, 'Figura2_ejemplos_anotados'),
        'Figura3_cadena_segmentacion_severidad': (F, 'Figura3_cadena_segmentacion_severidad'),
        'Figura5_precision_vs_latencia': (R2, 'FiguraR1_precision_vs_latencia'), 'Figura6_metricas_por_dano': (R2, 'FiguraR2_metricas_por_clase'),
        'Figura7_confusion_pixeles': (R2, 'FiguraR3_confusion_pixeles'), 'Figura8_comparacion_cualitativa': (R2, 'FiguraR4_comparacion_cualitativa'),
        'Figura9_severidad': (R2, 'FiguraR5_severidad'), 'Figura11_app_emulador': (F, 'Figura9_app_emulador'),
        'Figura12_pantallas_android_ios': (F, 'Figura10_pantallas_android_ios'), 'Figura13_android_ios': (F, 'Figura11_android_ios'),
        'FiguraS1_curvas_entrenamiento_yolo': (F, 'FiguraS1_curvas_entrenamiento'), 'FiguraS2_curvas_validacion_ronda2': (R2, 'FiguraR6_curvas_entrenamiento'),
        'FiguraS9_galeria_severidad': (F, 'FiguraS6_galeria_severidad'),
    }
    for dst, (d, src) in copias.items():
        for ext in ('png', 'pdf'):
            p = os.path.join(d, f'{src}.{ext}')
            if os.path.exists(p):
                shutil.copy2(p, os.path.join(OUT, f'{dst}.{ext}'))
    print(sorted(f for f in os.listdir(OUT) if f.endswith('.png')))


if __name__ == '__main__':
    fig_estrategias(); fig_telefono(); fig_pr(); fig_tamano(); fig_sev11(); print(json.dumps(fig_diag(), indent=0)[:600]); fig_mapa(); fig_semillas()
    numerar()
