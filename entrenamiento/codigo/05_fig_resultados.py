import matplotlib as mpl
"""Figuras y tablas de comparación de modelos a partir de resultados/eval_*.json y resultados/regs/*.pkl.

uso: python 05_fig_resultados.py <mejor> <segundo>
"""
import os, re, sys, glob, json, pickle
import numpy as np, pandas as pd, cv2
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from estilo import *  # noqa
from metricas import NAMES, LES, IOUS, CONF, agregar, ap_coco, grado

RES = os.path.join(R, 'resultados')


def cargar():
    filas, evs = [], {}
    efi = json.load(open(os.path.join(RES, 'eficiencia.json'))) if os.path.exists(os.path.join(RES, 'eficiencia.json')) else {}
    for f in sorted(glob.glob(os.path.join(RES, 'eval_*_test.json'))):
        n = os.path.basename(f)[5:-10]
        if not re.match(r'^(E1_[a-z0-9]+_\d+|E2_.*)$', n):  # solo los 7 modelos comparados (sin app, semillas ni tuning)
            continue
        e = json.load(open(f)); evs[n] = e
        g = e['global']; d = dict(modelo=n, etiqueta=etiqueta(n), familia=familia(n))
        d.update({k: g[k] for k in g})
        for c in NAMES:
            for k in ['AP50', 'AP50_95', 'P', 'R', 'F1', 'IoU_pix', 'Dice_pix']:
                d[f'{c}_{k}'] = e['clase'][c][k]
        for k, v in e.get('ic95', {}).items():
            d[k + '_lo'], d[k + '_hi'] = v
        d['lat_gpu_ms'] = e['latencia_ms_gpu']
        d.update(efi.get(n, {}))
        filas.append(d)
    return pd.DataFrame(filas).sort_values('mAP50_95_les', ascending=False), evs


def regs(n):
    return pickle.load(open(os.path.join(RES, 'regs', f'{n}_test.pkl'), 'rb'))


def tabla2(df):
    cols = ['etiqueta', 'params_M', 'GFLOPs', 'mAP50', 'mAP50_95', 'mAP50_les', 'mAP50_95_les',
            'anthracnose_AP50_95', 'oil_spot_AP50_95', 'scab_AP50_95', 'fruit_AP50_95', 'IoU_fruto', 'mIoU_les', 'mDice_les', 'F1_les',
            'sev_MAE', 'sev_RMSE', 'sev_R2', 'sev_CCC', 'sev_kappa', 'lat_gpu_ms', 'lat_cpu_onnx_ms', 'onnx_MB']
    t = df[[c for c in cols if c in df]].copy()
    t.to_csv(os.path.join(RES, 'tabla2_comparacion.csv'), index=False, float_format='%.4f')
    return t


def fig2_precision_eficiencia(df):
    """Precisión (mAP de lesiones) y concordancia de severidad (CCC) frente a la latencia ONNX en CPU (máquina libre)."""
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.3))
    mk = {'n': 'o', 's': 's', 'R50': 'D'}
    for ax, yk, yl in [(axs[0], 'mAP50_95_les', 'mAP50-95 de máscaras (lesiones)'), (axs[1], 'sev_CCC', 'CCC de severidad (Lin)')]:
        for _, r in df.iterrows():
            if pd.isna(r.get('lat_cpu_onnx_ms')):
                continue
            col = C_MOD[r.familia]
            ic = json.load(open(os.path.join(RES, f'eval_{r.modelo}_test.json')))['ic95'][yk]
            ax.errorbar(r.lat_cpu_onnx_ms, r[yk], yerr=[[r[yk] - ic[0]], [ic[1] - r[yk]]], fmt='none', ecolor=col, elinewidth=1.2, alpha=0.55)
            tam = 'R50' if 'maskrcnn' in r.modelo else ('s' if r.modelo.startswith('E2_') or r.modelo.split('_')[1].endswith('s') else 'n')
            ax.plot(r.lat_cpu_onnx_ms, r[yk], mk.get(tam, 'o'), ms=7.5, color=col, mec='white', mew=1.2, zorder=3)
            if r.modelo.startswith('E2_'):
                ax.annotate('2 etapas', (r.lat_cpu_onnx_ms, r[yk]), xytext=(-6, 6), textcoords='offset points', ha='right', fontsize=6.5, color=TXT2)
            if r.modelo == 'E1_yolo26n_640':
                ax.annotate('YOLO26n', (r.lat_cpu_onnx_ms, r[yk]), xytext=(-4, 9), textcoords='offset points', ha='left', fontsize=6.5, color=TXT2)
        ax.set_xscale('log'); ax.set_xlim(40, 1000)
        ax.set_xticks([50, 100, 200, 500, 1000], ['50', '100', '200', '500', '1000']); ax.xaxis.set_minor_formatter(mpl.ticker.NullFormatter())
        ax.set_xlabel('Latencia ONNX en CPU, 4 hilos (ms/imagen, log)'); ax.set_ylabel(yl)
    axs[0].set_title('Precisión de lesiones'); axs[1].set_title('Concordancia de severidad')
    panel(axs[0], 'a'); panel(axs[1], 'b')
    h = [Line2D([], [], marker='o', ls='', color=C_MOD[k], label=k) for k in C_MOD if k in set(df.familia)]
    h += [Line2D([], [], marker='o', ls='', color=TXT2, label='nano'), Line2D([], [], marker='s', ls='', color=TXT2, label='small / 2 etapas')]
    fig.legend(handles=h, ncol=len(h), loc='lower center', bbox_to_anchor=(0.5, -0.04), fontsize=7)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); guardar(fig, 'Fig2_precision_vs_eficiencia')


def fig3_por_clase(df, evs):
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.6), sharey=True)
    orden = list(df.modelo)[::-1]
    for ax, k, tit in zip(axs, ['AP50', 'AP50_95', 'IoU_pix'], ['AP50 (máscara)', 'AP50-95 (máscara)', 'IoU de píxel']):
        for j, c in enumerate(['fruit', 'anthracnose', 'oil_spot', 'scab']):
            ys = np.arange(len(orden)) + (j - 1.5) * 0.18
            xs = [evs[m]['clase'][c][k] for m in orden]
            ax.plot(xs, ys, 'o', ms=4.5, color=C_CLS[c], label=NOM[c], mec='white', mew=0.6)
        ax.set_yticks(range(len(orden)), [etiqueta(m) for m in orden], fontsize=6.5)
        ax.set_xlim(0, 1); ax.set_title(tit); ax.grid(axis='y', alpha=0.3)
    for a, l in zip(axs, 'abc'):
        panel(a, l)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.05, 1, 1)); guardar(fig, 'Fig3_metricas_por_clase')


def curvas_entrenamiento(df):
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
    for n in df.modelo:
        f = os.path.join(R, 'runs', n, 'results.csv')
        if not os.path.exists(f):
            continue
        d = pd.read_csv(f); d.columns = [c.strip() for c in d.columns]
        ls = '-' if n.split('_')[1].endswith('s') else '--'
        axs[0].plot(d.epoch, d['metrics/mAP50-95(M)'], ls, lw=1.3, color=C_MOD[familia(n)], label=etiqueta(n))
        axs[1].plot(d.epoch, d['val/seg_loss'], ls, lw=1.3, color=C_MOD[familia(n)])
    axs[0].set_xlabel('Época'); axs[0].set_ylabel('mAP50-95 (M), validación'); axs[1].set_xlabel('Época'); axs[1].set_ylabel('Pérdida de segmentación, validación')
    axs[0].legend(fontsize=6, ncol=2); panel(axs[0], 'a'); panel(axs[1], 'b')
    fig.tight_layout(); guardar(fig, 'FigS2_curvas_entrenamiento')


def pr_curvas(modelos):
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.2), sharey=True)
    for ls, n in zip(['-', '--', ':'], modelos):
        rg = regs(n)
        for ax, c in zip(axs, range(4)):
            sc = np.concatenate([rg[i]['ap'][c][0.5][0] for i in rg]); tp = np.concatenate([rg[i]['ap'][c][0.5][1] for i in rg])
            ngt = sum(rg[i]['ngt'][c] for i in rg)
            o = np.argsort(-sc); ctp = np.cumsum(tp[o]); prec = ctp / np.arange(1, len(o) + 1); rec = ctp / max(ngt, 1)
            ax.plot(rec, np.maximum.accumulate(prec[::-1])[::-1], ls, color=C_MOD[familia(n)], lw=1.5,
                    label=f'{etiqueta(n)} (AP50={ap_coco(sc, tp, ngt):.2f})')
            ax.set_title(NOM[NAMES[c]], fontsize=8); ax.set_xlabel('Recall'); ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    axs[0].set_ylabel('Precisión')
    hh, ll = axs[0].get_legend_handles_labels()
    fig.legend(hh, [l.split(' (')[0] for l in ll], ncol=len(hh), loc='lower center', bbox_to_anchor=(0.5, -0.04), fontsize=7)
    for a in axs:
        h2, l2 = a.get_legend_handles_labels()
        a.text(0.97, 0.97, chr(10).join('AP50 ' + l.split('AP50=')[1].rstrip(')') for l in l2), transform=a.transAxes,
               ha='right', va='top', fontsize=6, color=TXT2, linespacing=1.4)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); guardar(fig, 'FigS3_curvas_PR')


def severidad(modelos):
    fig, axs = plt.subplots(2, len(modelos), figsize=(7.2, 6.2))
    for j, n in enumerate(modelos):
        rg = regs(n)
        im = pd.read_csv(os.path.join(RES, 'dataset_imagenes.csv')).set_index('imagen')
        g = np.array([rg[i]['sev']['gt']['total'] for i in rg]); p = np.array([rg[i]['sev']['pred']['total'] for i in rg])
        TD = tipo_dano(); cf = [TD.get(i, 'Healthy') for i in rg]
        colc = C_TIPO
        ax = axs[0, j]
        for k in colc:
            s = np.array([c == k for c in cf])
            ax.scatter(g[s], p[s], s=14, color=colc[k], label=NOM[k], alpha=0.8, lw=0.4, edgecolor='white')
        ax.plot([0, 100], [0, 100], color=TXT2, lw=1, ls='--')
        e = json.load(open(os.path.join(RES, f'eval_{n}_test.json')))['global']
        ax.text(0.03, 0.97, f"CCC = {e['sev_CCC']:.3f}\nR² = {e['sev_R2']:.3f}\nMAE = {e['sev_MAE']:.2f} pp\nκw (grados) = {e['sev_kappa']:.3f}",
                transform=ax.transAxes, va='top', fontsize=7, color=TXT)
        ax.set_xlabel('Severidad anotada (%)'); ax.set_ylabel('Severidad estimada (%)'); ax.set_title(etiqueta(n)); ax.set_xlim(-2, 102); ax.set_ylim(-2, 102)
        ax.set_aspect('equal'); panel(ax, 'ab'[j])
        if j == 0:
            ax.legend(fontsize=6, loc='lower right')
        ax = axs[1, j]
        m = (g + p) / 2; d = p - g; b = d.mean(); lo = 1.96 * d.std(ddof=1)
        ax.scatter(m, d, s=12, color=C_MOD[familia(n)], alpha=0.7, lw=0)
        for v, t in [(b, f'sesgo {b:+.2f}'), (b + lo, f'+1.96 DE {b + lo:+.1f}'), (b - lo, f'−1.96 DE {b - lo:+.1f}')]:
            ax.axhline(v, color=TXT2, lw=1, ls='-' if v == b else '--'); ax.text(101, v, t, fontsize=6, va='center', color=TXT2)
        ax.set_xlabel('Media (anotada, estimada) (%)'); ax.set_ylabel('Estimada − anotada (pp)'); ax.set_xlim(-2, 100)
        panel(ax, 'cd'[j])
    fig.tight_layout(); guardar(fig, 'Fig5_severidad_concordancia')


def tamano_recall(modelos):
    fig, ax = plt.subplots(figsize=(3.6, 2.8))
    bins = [0, 0.05, 0.2, 1, 5, 101]; lab = ['<0.05', '0.05–0.2', '0.2–1', '1–5', '>5']
    for ls, n in zip(['-', '--'], modelos):
        rg = regs(n)
        for c in LES:
            a = np.array([x[0] for i in rg for x in rg[i]['gt_det'][c]]); d = np.array([x[1] for i in rg for x in rg[i]['gt_det'][c]])
            idx = np.digitize(a, bins) - 1
            r = [d[idx == k].mean() if (idx == k).sum() >= 3 else np.nan for k in range(5)]
            ax.plot(range(5), r, ls, marker='o', ms=4, color=C_CLS[NAMES[c]], label=f'{NOM[NAMES[c]]} · {etiqueta(n)}' if True else None)
    ax.set_xticks(range(5), lab); ax.set_xlabel('Área de la lesión (% del fruto)'); ax.set_ylabel('Recall (IoU ≥ 0.5)'); ax.set_ylim(0, 1)
    ax.legend(fontsize=5, loc='upper left')
    fig.tight_layout(); guardar(fig, 'FigS4_recall_vs_tamano')


def confusion_pixel(n):
    rg = regs(n); M = sum(rg[i]['conf_pix'] for i in rg).astype(float)
    Mn = M / M.sum(1, keepdims=True)
    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    ax.imshow(Mn, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
    et = ['Fondo', 'Tejido sano', 'Antracnosis', 'M. aceite', 'Roña']
    for i in range(5):
        for j in range(5):
            ax.text(j, i, f'{100 * Mn[i, j]:.1f}', ha='center', va='center', fontsize=6.5, color='white' if Mn[i, j] > .55 else TXT)
    ax.set_xticks(range(5), et, rotation=35, ha='right'); ax.set_yticks(range(5), et)
    ax.set_xlabel('Predicción'); ax.set_ylabel('Anotación'); ax.set_title(f'Confusión de píxeles (% por fila)\n{etiqueta(n)}', fontsize=8)
    fig.tight_layout(); guardar(fig, 'FigS5_confusion_pixeles')


def diagnostico(modelos):
    """Diagnóstico del fruto a partir de la segmentación: presencia por daño y daño dominante."""
    from sklearn.metrics import confusion_matrix, f1_score
    out = {}
    fig, axs = plt.subplots(1, len(modelos), figsize=(7.2, 3.1))
    for ax, n in zip(np.atleast_1d(axs), modelos):
        rg = regs(n); gt, pr = [], []
        for i in rg:
            sg, sp = rg[i]['sev']['gt'], rg[i]['sev']['pred']
            dg = max(LES, key=lambda c: sg[NAMES[c]]) if sg['total'] > 0 else 0
            dp = max(LES, key=lambda c: sp[NAMES[c]]) if sp['total'] > 0 else 0
            gt.append(dg); pr.append(dp)
        cm = confusion_matrix(gt, pr, labels=[0, 1, 2, 3])
        acc = np.trace(cm) / cm.sum(); f1 = f1_score(gt, pr, average='macro')
        pres = {}
        for c in LES:
            y = np.array([rg[i]['presencia'][c][0] for i in rg]); s = np.array([rg[i]['presencia'][c][1] for i in rg]) >= CONF
            pres[NAMES[c]] = dict(sens=float((s & y).sum() / max(y.sum(), 1)), espec=float((~s & ~y).sum() / max((~y).sum(), 1)))
        out[n] = dict(exactitud=acc, f1_macro=f1, presencia=pres, matriz=cm.tolist())
        cmn = cm / cm.sum(1, keepdims=True)
        ax.imshow(cmn, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
        for i in range(4):
            for j in range(4):
                ax.text(j, i, f'{cm[i, j]}', ha='center', va='center', fontsize=7, color='white' if cmn[i, j] > .55 else TXT)
        et = ['Sano', 'Antracn.', 'M. aceite', 'Roña']
        ax.set_xticks(range(4), et, fontsize=7); ax.set_yticks(range(4), et, fontsize=7)
        ax.set_xlabel('Daño dominante estimado'); ax.set_ylabel('Daño dominante anotado')
        ax.set_title(f'{etiqueta(n)}\nexactitud {acc:.3f} · F1 macro {f1:.3f}', fontsize=7.5)
    fig.tight_layout(); guardar(fig, 'FigS6_diagnostico_fruto')
    json.dump(out, open(os.path.join(RES, 'diagnostico_fruto.json'), 'w'), indent=1, default=float)
    return out


def prueba_pareada(a, b, n=2000):
    """Bootstrap pareado por imagen de la diferencia a−b."""
    ra, rb = regs(a), regs(b); ims = list(ra); rng = np.random.default_rng(1)
    claves = ['mAP50_95_les', 'mAP50_les', 'mIoU_les', 'sev_MAE', 'sev_CCC']
    dif = {k: [] for k in claves}
    for _ in range(n):
        s = [ims[i] for i in rng.integers(0, len(ims), len(ims))]
        ga = agregar({f'{k}#{j}': ra[k] for j, k in enumerate(s)})['global']
        gb = agregar({f'{k}#{j}': rb[k] for j, k in enumerate(s)})['global']
        for k in claves:
            dif[k].append(ga[k] - gb[k])
    g0a, g0b = agregar(ra)['global'], agregar(rb)['global']
    out = {}
    for k, v in dif.items():
        v = np.array(v)
        out[k] = dict(a=g0a[k], b=g0b[k], dif=g0a[k] - g0b[k], ic95=[float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                      p_bilateral=float(min(1, 2 * min((v <= 0).mean(), (v >= 0).mean()))))
    json.dump(dict(a=a, b=b, resultados=out), open(os.path.join(RES, 'prueba_pareada_top2.json'), 'w'), indent=1, default=float)
    return out


if __name__ == '__main__':
    df, evs = cargar()
    print(tabla2(df).to_string())
    top = sys.argv[1:3] if len(sys.argv) > 2 else list(df.modelo[:2])
    fig2_precision_eficiencia(df); fig3_por_clase(df, evs); curvas_entrenamiento(df[df.modelo.str.startswith('E1_') & ~df.modelo.str.contains('maskrcnn')])
    pr_curvas(top + [m for m in df.modelo if m not in top][:1]); severidad(top); tamano_recall(top); confusion_pixel(top[0])
    print(json.dumps(diagnostico(top), indent=1, default=float)[:1500])
    print(json.dumps(prueba_pareada(*top), indent=1))
