"""Figura 11: la misma foto en Android (emulador Pixel 8) y en iOS (simulador de iPhone).

uso: python 16_fig_dispositivos.py <latencia_high.csv de Android> <resultados_ios.md>
     python 16_fig_dispositivos.py resultados/movil/E1_fotos_completas/out/latencia_high.csv \
            C:/Users/lab22/GulupaScan/docs/capturas/ios/resultados_ios.md

Android: BenchmarkInstrumentedTest sobre docs/fotos_prueba (resolución alta, 2048 px), con el PC libre.
iOS: tabla «Detalle por foto» de resultados_ios.md (pantalla Detalles técnicos, resolución alta).
Escribe resultados/dispositivos_E1.csv e informe/figuras/Fig11_android_ios.png.
"""
import os
import re
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from estilo import R, TXT, TXT2, GRID, guardar, panel

AND = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'resultados', 'movil', 'E1_fotos_completas', 'out', 'latencia_high.csv')
IOS = sys.argv[2] if len(sys.argv) > 2 else r'C:\Users\lab22\GulupaScan\docs\capturas\ios\resultados_ios.md'
FOTOS = ['1_antracnosis', '2_mancha_aceite', '5_combinada', '3_sano', '4_sarna']
NOMBRE = {'1_antracnosis': 'Antracnosis', '2_mancha_aceite': 'Mancha de aceite', '5_combinada': 'Antracnosis + mancha',
          '3_sano': 'Fruto sano', '4_sarna': 'Roña pequeña'}
ANOTADA = {'1_antracnosis': 26.6, '2_mancha_aceite': 24.0, '5_combinada': 26.1, '3_sano': 0.0, '4_sarna': 2.9}
C_DISP = {'Android': '#00b894', 'iOS': '#f47230'}  # validadas con validate_palette.js (CVD ΔE 12,6)
N_DISP = {'Android': 'Android · emulador Pixel 8', 'iOS': 'iOS · simulador de iPhone'}


def num(s):
    return float(re.sub(r'[^\d,.-]', '', s).replace(',', '.'))


def leer_ios(ruta):
    filas, dentro = {}, False
    for ln in open(ruta, encoding='utf-8'):
        if ln.startswith('## '):
            dentro = 'Detalle por foto' in ln
        if dentro and ln.startswith('| ') and ln.split('|')[1].strip() in NOMBRE:
            c = [x.strip() for x in ln.strip().strip('|').split('|')]
            filas[c[0]] = dict(sev=num(c[1]), a=num(c[4]), b=num(c[5]), total=num(c[6]))
    assert set(filas) == set(FOTOS), f'faltan fotos de iOS: {set(FOTOS) - set(filas)}'
    return filas


def main():
    a = pd.read_csv(AND)
    a['foto'] = a.imagen.str.replace(r'\.(jpg|jpeg|png)$', '', regex=True)
    a = a.set_index('foto')
    ios = leer_ios(IOS)
    filas = []
    for f in FOTOS:
        filas.append(dict(foto=f, caso=NOMBRE[f], anotada=ANOTADA[f],
                          sev_android=round(a.loc[f, 'sev_total'], 2), sev_ios=ios[f]['sev'],
                          a_android=a.loc[f, 'fruto_ms'], b_android=a.loc[f, 'lesiones_ms'],
                          resto_android=a.loc[f, 'total_ms'] - a.loc[f, 'fruto_ms'] - a.loc[f, 'lesiones_ms'],
                          total_android=a.loc[f, 'total_ms'], a_ios=ios[f]['a'], b_ios=ios[f]['b'], total_ios=ios[f]['total']))
    d = pd.DataFrame(filas)
    d['dif_pp'] = (d.sev_ios - d.sev_android).round(2)
    d.to_csv(os.path.join(R, 'resultados', 'dispositivos_E1.csv'), index=False)
    print(d.to_string(index=False))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.6), gridspec_kw=dict(width_ratios=[1, 1.35], wspace=0.55))
    y = np.arange(len(FOTOS))[::-1]
    # (a) severidad: anotada (anillo) y cada dispositivo (puntos desplazados)
    for i, r in d.iterrows():
        ax1.plot([0, 30], [y[i]] * 2, color=GRID, lw=0.8, zorder=0)
    ax1.scatter(d.anotada, y, s=70, facecolors='white', edgecolors=TXT, linewidths=1.5, zorder=3, label='Anotada')
    ax1.scatter(d.sev_android, y + 0.14, s=55, color=C_DISP['Android'], edgecolors='white', linewidths=2, zorder=4, label=N_DISP['Android'])
    ax1.scatter(d.sev_ios, y - 0.14, s=55, color=C_DISP['iOS'], edgecolors='white', linewidths=2, zorder=4, label=N_DISP['iOS'])
    ax1.set_yticks(y, d.caso)
    ax1.set_xlim(-1.5, 30)
    ax1.set_ylim(-0.7, len(FOTOS) - 0.3)
    ax1.set_xlabel('Severidad total (% del fruto)')
    ax1.legend(loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=3, frameon=False, fontsize=8, handletextpad=0.3, columnspacing=1)
    panel(ax1, 'a')

    # (b) tiempo por foto: modelo A sólido, modelo B rayado, resto (solo Android) gris
    h = 0.36
    for disp, off in (('Android', 0.2), ('iOS', -0.2)):
        c = C_DISP[disp]
        A, B = d[f'a_{disp.lower()}'], d[f'b_{disp.lower()}']
        ax2.barh(y + off, A, h, color=c, edgecolor='white', linewidth=2)
        ax2.barh(y + off, B, h, left=A, color='white', edgecolor=c, hatch='////', linewidth=1.2)
        tot = d[f'total_{disp.lower()}']
        if disp == 'Android':
            ax2.barh(y + off, d.resto_android, h, left=A + B, color='#d9d9d9', edgecolor='white', linewidth=2)
        for yy, t in zip(y + off, tot):
            ax2.text(t + 8, yy, f'{t:.0f}', va='center', fontsize=7.5, color=TXT2)
    ax2.set_yticks(y, d.caso)
    ax2.set_ylim(-0.7, len(FOTOS) - 0.3)
    ax2.set_xlim(0, 740)
    ax2.set_xlabel('Tiempo por foto (ms), modelos ya cargados')
    from matplotlib.patches import Patch
    hs = [Patch(color=C_DISP['Android'], label='Android'), Patch(color=C_DISP['iOS'], label='iOS'),
          Patch(facecolor='#777777', label='Modelo A (sólido)'), Patch(facecolor='white', edgecolor='#777777', hatch='////', label='Modelo B (rayado)'),
          Patch(color='#d9d9d9', label='Resto (solo medido en Android)')]
    ax2.legend(handles=hs, loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=3, frameon=False, fontsize=8, handletextpad=0.4, columnspacing=1)
    panel(ax2, 'b')
    for ax in (ax1, ax2):
        ax.grid(axis='x', color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    guardar(fig, 'Fig11_android_ios')


if __name__ == '__main__':
    main()
