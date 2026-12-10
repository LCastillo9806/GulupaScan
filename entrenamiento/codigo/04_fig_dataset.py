"""Figura 1 (dataset) y figura S1 (ejemplos anotados por clase) + tabla 1."""
import os, glob, csv, collections
import numpy as np, cv2, pandas as pd
import matplotlib.pyplot as plt
from estilo import *  # noqa
from metricas import leer_gt, NAMES

SPL = ['train', 'val', 'test']


def instancias():
    filas = []
    for s in SPL:
        for p in glob.glob(os.path.join(R, 'ds', 'multi', s, 'images', '*.jpg')):
            img = cv2.imread(p); h, w = img.shape[:2]
            gts = leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w)
            fr = sum(m.sum() for c, m in gts if c == 0) or h * w
            for c, m in gts:
                filas.append(dict(particion=s, clase=NAMES[c], area_px=int(m.sum()), area_rel=100 * m.sum() / fr,
                                  imagen=os.path.basename(p)[:-4]))
    return pd.DataFrame(filas)


def main():
    df = instancias(); df.to_csv(os.path.join(R, 'resultados', 'instancias.csv'), index=False)
    im = pd.read_csv(os.path.join(R, 'resultados', 'dataset_imagenes.csv'))
    # Tabla 1
    t = df.groupby(['clase', 'particion']).size().unstack(fill_value=0)[SPL]
    t['total'] = t.sum(1)
    ti = im.groupby(['clase_fruto', 'particion']).size().unstack(fill_value=0)[SPL]; ti['total'] = ti.sum(1)
    with open(os.path.join(R, 'resultados', 'tabla1_dataset.csv'), 'w', newline='') as f:
        f.write('Imágenes por clase de fruto\n'); ti.to_csv(f); f.write('\nInstancias anotadas\n'); t.to_csv(f)
        f.write('\nÁrea de instancia (% del fruto)\n')
        df[df.clase != 'fruit'].groupby('clase').area_rel.describe(percentiles=[.1, .5, .9]).to_csv(f)
    print(ti); print(t)

    fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.6))
    # a) instancias por clase y partición
    ax = axs[0, 0]; cl = ['anthracnose', 'oil_spot', 'scab']
    x = np.arange(len(cl)); wbar = 0.26
    tonos = {'train': '#1b64be', 'val': '#6aabf1', 'test': '#b6d5f8'}
    for k, s in enumerate(SPL):
        v = [t.loc[c, s] for c in cl]
        b = ax.bar(x + (k - 1) * wbar, v, wbar - 0.02, color=tonos[s], label=s)
        ax.bar_label(b, fontsize=6, color=TXT2, padding=1)
    ax.set_xticks(x, [NOM[c].replace(' de ', chr(10) + 'de ') for c in cl]); ax.set_ylabel('Instancias anotadas'); ax.set_ylim(0, 720); ax.legend(ncol=3, loc='upper left')
    ax.set_title('Instancias de lesión por partición'); panel(ax, 'a')
    # b) tamaño de lesión
    ax = axs[0, 1]
    for k, c in enumerate(cl):
        v = df[df.clase == c].area_rel.values
        vp = ax.violinplot(np.log10(v), [k], widths=0.8, showextrema=False)
        for b in vp['bodies']:
            b.set_facecolor(C_CLS[c]); b.set_alpha(0.55); b.set_edgecolor('white')
        q = np.percentile(v, [25, 50, 75])
        ax.plot([k, k], np.log10(q[[0, 2]]), color=TXT, lw=2); ax.plot(k, np.log10(q[1]), 'o', ms=5, color='white', mec=TXT)
        ax.text(k, 2.45, f'med {q[1]:.2f} %', fontsize=6.5, color=TXT2, ha='center')
    ax.set_ylim(-3.2, 2.7); ax.set_xticks(range(3), [NOM[c].replace(' de ', chr(10) + 'de ') for c in cl]); ax.set_ylabel('Área de la lesión (% del fruto)')
    tk = [-3, -2, -1, 0, 1, 2]; ax.set_yticks(tk, ['0.001', '0.01', '0.1', '1', '10', '100'])
    ax.set_title('Tamaño de instancia (escala log)'); panel(ax, 'b')
    # c) severidad de referencia por clase de fruto
    ax = axs[1, 0]; cf = ['Healthy', 'Anthracnose', 'Oil_spot', 'Scab']
    colc = {'Healthy': C_CLS['fruit'], 'Anthracnose': C_CLS['anthracnose'], 'Oil_spot': C_CLS['oil_spot'], 'Scab': C_CLS['scab']}
    rng = np.random.default_rng(0)
    for k, c in enumerate(cf):
        v = im[im.clase_fruto == c].sev_gt.values
        ax.scatter(k + rng.uniform(-0.25, 0.25, len(v)), v, s=6, color=colc[c], alpha=0.55, lw=0)
        q = np.percentile(v, [25, 50, 75])
        ax.plot([k - 0.3, k + 0.3], [q[1]] * 2, color=TXT, lw=2)
        ax.text(k, 103, f'med {q[1]:.1f} %', ha='center', fontsize=6.5, color=TXT2)
    ax.set_xticks(range(4), [NOM[c].replace(' de ', chr(10) + 'de ') for c in cf]); ax.set_ylabel('Severidad anotada (% del fruto)'); ax.set_ylim(-3, 110)
    ax.set_title('Severidad de referencia por carpeta'); panel(ax, 'c')
    # d) coocurrencia: carpeta vs daños anotados
    ax = axs[1, 1]
    M = np.zeros((4, 4))
    for i, c in enumerate(cf):
        sub = im[im.clase_fruto == c]
        M[i, 0] = ((sub.n_anthracnose + sub.n_oil_spot + sub.n_scab) == 0).mean()
        for j, d in enumerate(cl):
            M[i, j + 1] = (sub['n_' + d] > 0).mean()
    ax.imshow(M, cmap='Blues', vmin=0, vmax=1); ax.grid(False)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f'{100 * M[i, j]:.0f}', ha='center', va='center', fontsize=7, color='white' if M[i, j] > .55 else TXT)
    ax.set_xticks(range(4), ['Sin lesión', 'Antracn.', 'M. aceite', 'Roña'], fontsize=7)
    ax.set_yticks(range(4), [NOM[c] for c in cf]); ax.set_xlabel('Daño anotado presente (% de imágenes)'); ax.set_ylabel('Carpeta (clase del fruto)')
    ax.set_title('Concordancia carpeta–anotación'); panel(ax, 'd')
    fig.tight_layout(); guardar(fig, 'Fig1_dataset')

    # Figura S1: ejemplos anotados
    fig, axs = plt.subplots(4, 4, figsize=(7.2, 7.4))
    rng = np.random.default_rng(3)
    for i, c in enumerate(cf):
        sub = im[(im.clase_fruto == c) & (im.particion == 'test')].sample(4, random_state=i)
        for j, (_, r) in enumerate(sub.iterrows()):
            p = glob.glob(os.path.join(R, 'ds', 'multi', '*', 'images', r.imagen + '.jpg'))[0]
            img = cv2.imread(p); h, w = img.shape[:2]
            ov = img.copy()
            for k, m in leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w):
                if k == 0:
                    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    cv2.drawContours(ov, cs, -1, BGR['fruit'], max(2, w // 250))
                else:
                    col = BGR[NAMES[k]]; ov[m > 0] = (0.45 * ov[m > 0] + 0.55 * np.array(col)).astype(np.uint8)
                    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    cv2.drawContours(ov, cs, -1, col, max(1, w // 400))
            ax = axs[i, j]; ax.imshow(cv2.cvtColor(ov, cv2.COLOR_BGR2RGB)); ax.axis('off')
            ax.set_title(f'sev. {r.sev_gt:.1f} %', fontsize=7, color=TXT2, loc='center', fontweight='normal')
        axs[i, 0].text(-0.08, 0.5, NOM[c], transform=axs[i, 0].transAxes, rotation=90, va='center', ha='right', fontsize=9, fontweight='bold')
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=C_CLS[k], label=NOM[k]) for k in C_CLS], ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0.02, 0.03, 1, 1)); guardar(fig, 'FigS1_ejemplos_anotados')


if __name__ == '__main__':
    main()
