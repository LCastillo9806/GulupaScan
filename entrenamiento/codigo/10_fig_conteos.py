"""Figura 1 (dataset por clase anotada, sin carpetas) y figura 2 (ejemplos anotados) + tabla de conteos.

Todo se define a partir de las anotaciones (no de la carpeta de origen, que es interna).
"""
import os, glob
import numpy as np, cv2, pandas as pd
import matplotlib.pyplot as plt
from estilo import *  # noqa
from metricas import leer_gt, NAMES

SPL = ['train', 'val', 'test']
LES = ['anthracnose', 'oil_spot', 'scab']
SANO = '#acdeb0'
TONOS = {'train': '#1b64be', 'val': '#6aabf1', 'test': '#b6d5f8'}
GRIS = '#666666'
ETQ = {'fruit': 'Fruto', 'anthracnose': 'Antrac-\nnosis', 'oil_spot': 'Mancha\nde aceite', 'scab': 'Roña', 'sano': 'Tejido\nsano'}


def contar():
    filas, inst = [], []
    for s in SPL:
        for p in sorted(glob.glob(os.path.join(R, 'ds', 'multi', s, 'images', '*.jpg'))):
            n = os.path.basename(p)[:-4]
            img = cv2.imread(p); h, w = img.shape[:2]
            gts = leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w)
            fr = np.zeros((h, w), bool); U = {c: np.zeros((h, w), bool) for c in LES}; ni = {c: 0 for c in LES}; nf = 0
            for c, m in gts:
                if c == 0:
                    fr |= m > 0; nf += 1
                else:
                    U[NAMES[c]] |= m > 0; ni[NAMES[c]] += 1
            if not fr.any():
                fr[:] = True
            for c, m in gts:
                inst.append(dict(particion=s, clase=NAMES[c], area_rel=100 * (m.astype(bool) & fr).sum() / fr.sum(), imagen=n))
            les = np.zeros((h, w), bool)
            d = dict(imagen=n, particion=s, n_fruto=nf, px_imagen=h * w, px_fondo=int((~fr).sum()), px_fruto=int(fr.sum()))
            for c in LES:
                u = U[c] & fr; les |= u
                d['n_' + c] = ni[c]; d['px_' + c] = int(u.sum()); d['sev_' + c] = 100 * u.sum() / fr.sum()
            d['px_sano'] = int((fr & ~les).sum()); d['px_lesion'] = int(les.sum()); d['sev_total'] = 100 * les.sum() / fr.sum()
            tipos = [c for c in LES if ni[c] > 0]
            d['tipo_dano'] = 'sin_dano' if not tipos else (tipos[0] if len(tipos) == 1 else 'combinado')
            filas.append(d)
    return pd.DataFrame(filas), pd.DataFrame(inst)


def tablas(df, ins):
    t_in = ins.groupby(['clase', 'particion']).size().unstack(fill_value=0)[SPL].loc[['fruit'] + LES]
    t_in['total'] = t_in.sum(axis=1); t_in.loc['total_lesiones'] = t_in.loc[LES].sum()
    t_ti = df.groupby(['tipo_dano', 'particion']).size().unstack(fill_value=0)[SPL].loc[['sin_dano'] + LES + ['combinado']]
    t_ti['total'] = t_ti.sum(axis=1); t_ti.loc['total'] = t_ti.sum()
    pc = ['px_sano'] + ['px_' + c for c in LES]
    t_px = df.groupby('particion')[pc + ['px_fruto', 'px_fondo']].sum().loc[SPL].T; t_px['total'] = t_px.sum(axis=1)
    pct = (100 * t_px.loc[pc] / t_px.loc['px_fruto']).round(3)
    with open(os.path.join(R, 'resultados', 'tabla_conteos.csv'), 'w', newline='', encoding='utf-8') as f:
        f.write('Instancias anotadas por clase y partición\n'); t_in.to_csv(f)
        f.write('\nImágenes según el daño anotado\n'); t_ti.to_csv(f)
        f.write('\nPíxeles por clase y partición (lesión = unión por clase dentro del fruto)\n'); t_px.to_csv(f)
        f.write('\nPorcentaje del área total de fruto por clase\n'); pct.to_csv(f)
    return t_in, t_ti, t_px, pct


def fig_dataset(df, ins, t_in, t_ti, t_px, pct):
    fig, axs = plt.subplots(2, 3, figsize=(11.0, 6.8), gridspec_kw=dict(hspace=0.75, wspace=0.45))
    wb = 0.26
    # a) instancias por clase y partición
    ax = axs[0, 0]; cl = ['fruit'] + LES; x = np.arange(4)
    for k, s in enumerate(SPL):
        b = ax.bar(x + (k - 1) * wb, t_in.loc[cl, s].values, wb - 0.03, color=TONOS[s], label=s)
        ax.bar_label(b, fontsize=5.5, color=TXT2, padding=1)
    for i, c in enumerate(cl):
        ax.text(i, 840, f'Σ {t_in.loc[c, "total"]}', ha='center', fontsize=6.5, color=TXT)
    ax.set_xticks(x, [ETQ[c] for c in cl]); ax.set_ylim(0, 900); ax.set_ylabel('Instancias anotadas')
    ax.legend(ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.22), fontsize=6.5)
    ax.set_title('Instancias anotadas'); panel(ax, 'a')
    # b) imágenes según daño anotado
    ax = axs[0, 1]; tk = ['sin_dano'] + LES + ['combinado']
    col = [SANO] + [C_CLS[c] for c in LES] + [GRIS]
    v = t_ti.loc[tk, 'total'].values
    b = ax.bar(range(5), v, 0.62, color=col); ax.bar_label(b, fontsize=6.5, color=TXT2, padding=1)
    ax.set_xticks(range(5), ['Sin\ndaño', 'Solo\nantrac.', 'Solo\nmancha', 'Solo\nroña', 'Combi-\nnados'], fontsize=6.5)
    ax.set_ylabel('Imágenes (frutos)'); ax.set_ylim(0, max(v) * 1.15)
    ax.set_title(f'Frutos por daño anotado (n = {int(t_ti.loc["total", "total"])})'); panel(ax, 'b')
    # c) píxeles por clase y partición
    ax = axs[0, 2]; pc = ['px_sano'] + ['px_' + c for c in LES]
    fmt = lambda u: f'{int(u):,}'.replace(',', ' ')  # separador de miles con espacio
    for k, s in enumerate(SPL):
        vv = t_px.loc[pc, s].values
        b = ax.barh(np.arange(4) + (k - 1) * wb, vv, wb - 0.03, color=TONOS[s], label=s)
        ax.bar_label(b, labels=[fmt(u) for u in vv], fontsize=5.3, color=TXT2, padding=2)
    ax.set_xscale('log'); ax.set_xlim(1e5, 1e10); ax.invert_yaxis(); ax.grid(axis='y', visible=False)
    ax.set_yticks(range(4), [f'{ETQ[c].replace(chr(10), " ").replace("- ", "")}{chr(10)}Σ {fmt(t_px.loc["px_" + c if c != "sano" else "px_sano", "total"])}'
                             for c in ['sano'] + LES], fontsize=6.5)
    ax.set_xticks([1e5, 1e6, 1e7, 1e8, 1e9], ['10⁵', '10⁶', '10⁷', '10⁸', '10⁹'], fontsize=6.5)
    ax.set_xlabel('Píxeles anotados (escala log)')
    ax.legend(ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.22), fontsize=6.5)
    ax.set_title('Píxeles por clase'); panel(ax, 'c')
    # d) % del área total de fruto
    ax = axs[1, 0]; P = pct['total'].values
    b = ax.bar(range(4), P, 0.62, color=[SANO] + [C_CLS[c] for c in LES])
    ax.bar_label(b, labels=[f'{u:.1f} %' for u in P], fontsize=6.5, color=TXT2, padding=1)
    ax.set_xticks(range(4), [ETQ[c] for c in ['sano'] + LES]); ax.set_ylabel('Área total de fruto (%)'); ax.set_ylim(0, 95)
    ax.set_title('Composición del área de fruto')
    ax.text(3.4, 88, f'Fruto: {int(t_px.loc["px_fruto", "total"]):,} px'.replace(',', ' '), ha='right', fontsize=6.5, color=TXT2); panel(ax, 'd')
    # e) tamaño de instancia
    ax = axs[1, 1]
    for k, c in enumerate(LES):
        vv = ins[ins.clase == c].area_rel.clip(lower=1e-3).values
        vp = ax.violinplot(np.log10(vv), [k], widths=0.8, showextrema=False)
        for bb in vp['bodies']:
            bb.set_facecolor(C_CLS[c]); bb.set_alpha(0.55); bb.set_edgecolor('white')
        q = np.percentile(vv, [25, 50, 75])
        ax.plot([k, k], np.log10(q[[0, 2]]), color=TXT, lw=2); ax.plot(k, np.log10(q[1]), 'o', ms=5, color='white', mec=TXT)
        ax.text(k, 2.35, f'med {q[1]:.2f} %', fontsize=6.5, color=TXT2, ha='center')
    ax.set_ylim(-3.2, 2.7); ax.set_xticks(range(3), [ETQ[c] for c in LES]); ax.set_ylabel('Área de la lesión (% del fruto)')
    ax.set_yticks([-3, -2, -1, 0, 1, 2], ['0.001', '0.01', '0.1', '1', '10', '100'])
    ax.set_title('Tamaño de cada lesión'); panel(ax, 'e')
    # f) % de fruto dañado por clase, en frutos que la presentan
    ax = axs[1, 2]; rng = np.random.default_rng(0)
    grupos = [('total', 'Total', GRIS)] + [(c, ETQ[c], C_CLS[c]) for c in LES]
    for k, (c, et, co) in enumerate(grupos):
        sub = df[df.sev_total > 0] if c == 'total' else df[df['n_' + c] > 0]
        vv = sub['sev_' + c].values
        ax.scatter(k + rng.uniform(-0.25, 0.25, len(vv)), vv, s=5, color=co, alpha=0.5, lw=0)
        q = np.median(vv); ax.plot([k - 0.3, k + 0.3], [q, q], color=TXT, lw=2)
        ax.text(k, 104, f'Md {q:.1f} %{chr(10)}n = {len(vv)}', ha='center', fontsize=5.8, color=TXT2)
    ax.set_xticks(range(4), [g[1] for g in grupos]); ax.set_ylim(-3, 118); ax.set_ylabel('Fruto dañado (%)')
    ax.set_title('Severidad por fruto'); panel(ax, 'f')
    for a in axs.flat:
        a.tick_params(axis='x', labelsize=7)
    guardar(fig, 'Fig1_dataset')


def superponer(img, gts, alfa=0.45):
    out = img.copy()
    # fruto: solo contorno; lesiones: relleno + contorno (orden: mayor área primero)
    les = sorted([(c, m) for c, m in gts if c != 0], key=lambda t: -t[1].sum())
    for c, m in les:
        col = BGR[NAMES[c]]
        out[m > 0] = (out[m > 0] * (1 - alfa) + np.array(col) * alfa).astype(np.uint8)
    for c, m in gts:
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        t = max(2, img.shape[0] // 250)
        cv2.drawContours(out, cs, -1, (255, 255, 255), t + 2); cv2.drawContours(out, cs, -1, BGR[NAMES[c]], t)
    return out


def recorte(img, gts):
    fr = np.zeros(img.shape[:2], np.uint8)
    for c, m in gts:
        if c == 0:
            fr |= m
    ys, xs = np.where(fr > 0)
    if len(ys) == 0:
        return img
    h, w = img.shape[:2]; mg = int(0.04 * max(np.ptp(ys), np.ptp(xs)))
    y0, y1, x0, x1 = max(0, ys.min() - mg), min(h, ys.max() + mg), max(0, xs.min() - mg), min(w, xs.max() + mg)
    return img[y0:y1, x0:x1]


def elegir(df):
    """Un ejemplo representativo por tipo de daño anotado (preferencia: test, severidad cercana a la mediana del grupo)."""
    sel = {}
    for t in ['sin_dano'] + LES + ['combinado']:
        sub = df[(df.tipo_dano == t) & (df.n_fruto == 1)].copy()
        if t == 'sin_dano':
            sub = sub[sub.imagen == 'Healthy__IMG_20250930_101738_jpg']  # elegido a mano: fruto sano representativo
        if t == 'combinado':
            sub = sub[(sub[['n_' + c for c in LES]] > 0).sum(axis=1) == 3] if ((sub[['n_' + c for c in LES]] > 0).sum(axis=1) == 3).any() else sub
        objetivo = sub.sev_total.median() if t != 'sin_dano' else 0
        if t in LES:  # lesiones visibles: severidad entre p50 y p75 del grupo
            objetivo = sub.sev_total.quantile(0.65)
        sub['d'] = (sub.sev_total - objetivo).abs() + np.where(sub.particion == 'test', 0, 0.5)
        sel[t] = sub.sort_values('d').iloc[0]
    return sel


def fig_ejemplos(df):
    sel = elegir(df)
    tit = {'sin_dano': 'Fruto sano', 'anthracnose': 'Antracnosis', 'oil_spot': 'Mancha de aceite', 'scab': 'Roña',
           'combinado': 'Daños combinados'}
    fig, axs = plt.subplots(2, 5, figsize=(10.0, 4.9), gridspec_kw=dict(hspace=0.08, wspace=0.05))
    filas = []
    for j, (t, r) in enumerate(sel.items()):
        p = os.path.join(R, 'ds', 'multi', r.particion, 'images', r.imagen + '.jpg')
        img = cv2.imread(p); h, w = img.shape[:2]
        gts = leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w)
        a = recorte(img, gts); b = recorte(superponer(img, gts), gts)
        for i, im_ in enumerate([a, b]):
            ax = axs[i, j]; ax.imshow(cv2.cvtColor(im_, cv2.COLOR_BGR2RGB)); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
            for s in ax.spines.values():
                s.set_visible(False)
        axs[0, j].set_title(tit[t], loc='center', fontsize=9)
        partes = [f'{NOM[c].split(" (")[0]} {r["sev_" + c]:.1f} % ({int(r["n_" + c])})' for c in LES if r['n_' + c] > 0]
        txt = 'Sin lesiones' if not partes else chr(10).join(partes)
        axs[1, j].set_xlabel(f'{txt}{chr(10)}Severidad total {r.sev_total:.1f} %', fontsize=6.8, color=TXT)
        filas.append(dict(tipo=t, imagen=r.imagen, particion=r.particion, sev_total=round(r.sev_total, 2)))
    axs[0, 0].set_ylabel('Imagen', fontsize=8); axs[1, 0].set_ylabel('Anotación', fontsize=8)
    from matplotlib.patches import Patch
    hs = [Patch(facecolor='none', edgecolor=C_CLS['fruit'], lw=2, label='Fruto (contorno)')] + \
         [Patch(facecolor=C_CLS[c], alpha=0.7, label=NOM[c].split(' (')[0]) for c in LES]
    fig.legend(handles=hs, ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.06), fontsize=7.5)
    guardar(fig, 'Fig2_ejemplos_anotados')
    pd.DataFrame(filas).to_csv(os.path.join(R, 'resultados', 'fig2_ejemplos.csv'), index=False)
    print(pd.DataFrame(filas))


def main():
    df, ins = contar()
    df.to_csv(os.path.join(R, 'resultados', 'conteos_por_imagen.csv'), index=False)
    ins.to_csv(os.path.join(R, 'resultados', 'instancias.csv'), index=False)
    t = tablas(df, ins)
    for x in t:
        print(x, '\n')
    fig_dataset(df, ins, *t)
    fig_ejemplos(df)


if __name__ == '__main__':
    main()
