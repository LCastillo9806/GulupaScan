"""Figura 8: la app en el dispositivo (emulador Pixel 8). Latencia por etapa y severidad calculada en Kotlin.

uso: python 15_fig_movil.py <run> <carpeta con latencia_*.csv>
     python 15_fig_movil.py E1_yolo26n_640 resultados/movil/E1_emulador/out

Compara la severidad que calcula la app (Kotlin, en el emulador) con la anotada y con la réplica en Python
(12_onnx_app.py, registros resultados/regs/APP_v040_<run>_test.pkl). Escribe resultados/movil_<run>.json.
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from estilo import R, TXT, TXT2, C_TIPO, TIPOS, NOM, guardar, panel, tipo_dano
from metricas import sev_metricas, ccc

RUN = sys.argv[1] if len(sys.argv) > 1 else 'E1_yolo26n_640'
DIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(R, 'resultados', 'movil', 'E1_emulador', 'out')
RES = [('low', 'Baja (640 px)'), ('medium', 'Media (1024 px)'), ('high', 'Alta (2048 px)')]
C_ETAPA = {'fruto_ms': '#acdeb0', 'lesiones_ms': '#257de0', 'resto_ms': '#c9c9c9'}
N_ETAPA = {'fruto_ms': 'Localizar fruto (modelo A)', 'lesiones_ms': 'Segmentar lesiones (modelo B)', 'resto_ms': 'Decodificar, recortar y calcular'}


def main():
    regs = pickle.load(open(os.path.join(R, 'resultados', 'regs', f'APP_v040_{RUN}_test.pkl'), 'rb'))
    gt = {k: float(v['sev']['gt']['total']) for k, v in regs.items()}
    py = {k: float(v['sev']['pred']['total']) for k, v in regs.items()}
    tipos = tipo_dano()
    resumen = pd.read_csv(os.path.join(DIR, 'resumen.csv')).set_index('resolucion')
    out, D = {'run': RUN, 'dispositivo': 'Emulador Pixel 8 (Android 17, x86_64, 8 GB)'}, {}
    for r, _ in RES:
        d = pd.read_csv(os.path.join(DIR, f'latencia_{r}.csv'))
        d['img'] = d.imagen.str.replace(r'\.(jpg|jpeg|png)$', '', regex=True)
        d = d[d.img.isin(gt)].copy()
        d['resto_ms'] = d.total_ms - d.fruto_ms - d.lesiones_ms
        d['sev_gt'], d['sev_py'] = d.img.map(gt), d.img.map(py)
        D[r] = d
        k, g, p = d.sev_total.to_numpy(), d.sev_gt.to_numpy(), d.sev_py.to_numpy()
        out[r] = dict(
            n=int(len(d)),
            latencia_ms={c: dict(mediana=float(d[c].median()), p25=float(d[c].quantile(.25)), p75=float(d[c].quantile(.75)),
                                 p90=float(d[c].quantile(.9))) for c in ('fruto_ms', 'lesiones_ms', 'resto_ms', 'total_ms')},
            carga_modelos_ms=float(resumen.loc[r, 'carga_modelos_ms']), pss_tras_carga_mb=float(resumen.loc[r, 'pss_tras_carga_mb']),
            pss_max_mb=float(resumen.loc[r, 'pss_max_mb']),
            kotlin_vs_anotada=sev_metricas(g, k),
            kotlin_vs_python=dict(MAE=float(np.abs(k - p).mean()), max=float(np.abs(k - p).max()), CCC=float(ccc(p, k)),
                                  dentro_1pp=float((np.abs(k - p) <= 1).mean())),
        )
    json.dump(out, open(os.path.join(R, 'resultados', f'movil_{RUN}.json'), 'w'), indent=1)

    fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.4), gridspec_kw=dict(width_ratios=[1.25, 1, 1], wspace=0.38))
    # (a) latencia por etapa: medianas apiladas (suman el total) + rango intercuartílico del total
    ax = axs[0]
    for i, (r, nom) in enumerate(RES):
        x0 = 0
        for c in ('fruto_ms', 'lesiones_ms', 'resto_ms'):
            v = out[r]['latencia_ms'][c]['mediana']
            ax.barh(i, v, left=x0, height=0.55, color=C_ETAPA[c], edgecolor='white', linewidth=1.5, label=N_ETAPA[c] if i == 0 else None)
            x0 += v
        t = out[r]['latencia_ms']['total_ms']
        ax.errorbar(t['mediana'], i + 0.38, xerr=[[t['mediana'] - t['p25']], [t['p75'] - t['mediana']]], fmt='o', ms=3,
                    color=TXT, elinewidth=1, capsize=2)
        ax.text(t['p75'] + 8, i + 0.38, f"{t['mediana']:.0f} ms", va='center', fontsize=7.5, color=TXT)
    ax.set_yticks(range(len(RES)), [n for _, n in RES]); ax.invert_yaxis()
    ax.set_xlabel('Tiempo por foto (ms, mediana)'); ax.grid(axis='y', visible=False)
    ax.set_xlim(0, max(out[r]['latencia_ms']['total_ms']['p75'] for r, _ in RES) * 1.25)
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=1, fontsize=7)
    ax.set_title('Latencia en el emulador'); panel(ax, 'a')

    d = D['medium']
    lim = max(d.sev_gt.max(), d.sev_total.max(), d.sev_py.max()) * 1.05
    for ax, (xc, yc, tit, xl, yl, m) in zip(axs[1:], [
            ('sev_gt', 'sev_total', 'App frente a anotación', 'Severidad anotada (%)', 'Severidad en la app (%)', out['medium']['kotlin_vs_anotada']),
            ('sev_py', 'sev_total', 'App (Kotlin) frente a Python', 'Severidad en Python, mismo ONNX (%)', 'Severidad en la app (%)', out['medium']['kotlin_vs_python'])]):
        ax.plot([0, lim], [0, lim], color=TXT2, lw=1, ls='--', zorder=1)
        for t in TIPOS:
            s = d[d.img.map(tipos) == t]
            ax.scatter(s[xc], s[yc], s=16, color=C_TIPO[t], edgecolor='white', linewidth=0.5, zorder=2, label=NOM[t])
        txt = (f"CCC {m['sev_CCC']:.2f} · MAE {m['sev_MAE']:.1f} pp" if 'sev_CCC' in m else
               f"CCC {m['CCC']:.3f} · MAE {m['MAE']:.2f} pp\n{100 * m['dentro_1pp']:.0f} % de fotos a ≤1 pp")
        ax.text(0.04, 0.96, txt, transform=ax.transAxes, va='top', fontsize=7.5, color=TXT)
        ax.set(xlim=(0, lim), ylim=(0, lim), xlabel=xl, ylabel=yl, title=tit); ax.set_aspect('equal')
    panel(axs[1], 'b'); panel(axs[2], 'c')
    axs[2].legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=7)
    guardar(fig, 'Fig8_app_movil')
    print(json.dumps({r: dict(total=out[r]['latencia_ms']['total_ms']['mediana'], carga=out[r]['carga_modelos_ms'],
                              pss=out[r]['pss_max_mb'], vs_gt=round(out[r]['kotlin_vs_anotada']['sev_CCC'], 3),
                              vs_py=round(out[r]['kotlin_vs_python']['MAE'], 3)) for r, _ in RES}, indent=1))


if __name__ == '__main__':
    main()
