"""Elimina dos polígonos de lesión claramente erróneos (cubren el fruto entero o la imagen entera).
Se documentan en resultados/correcciones_anotacion.csv. Ambos están en val/test (no afectan train).
"""
import os, csv, glob
import numpy as np, cv2

R = os.path.dirname(os.path.abspath(__file__))
# (imagen, id de clase en ds/multi, criterio)
ERRORES = [('Scab__IMG_20250930_195059_jpg', 2, 'oil_spot que cubre el fruto entero (IoU 0.99) en fruto con roña'),
           ('Scab__IMG_20250928_112937_1_jpg', 3, 'scab que cubre el 100 % de la imagen, incluido el fondo')]


def area(xy):
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


def main():
    log = []
    for n, c, why in ERRORES:
        fm = glob.glob(os.path.join(R, 'ds', 'multi', '*', 'labels', n + '.txt'))[0]
        ls = open(fm).read().splitlines()
        les_idx = [i for i, l in enumerate(ls) if l.split()[0] != '0']
        cand = [(area(np.array(list(map(float, ls[i].split()[1:]))).reshape(-1, 2)), i) for i in les_idx if int(ls[i].split()[0]) == c]
        if not cand:
            print('ya corregido', n); continue
        a, i = max(cand)
        j = les_idx.index(i)
        open(fm, 'w').write('\n'.join(l for k, l in enumerate(ls) if k != i) + '\n')
        fl = fm.replace(os.sep + 'multi' + os.sep, os.sep + 'lesiones' + os.sep)
        ll = open(fl).read().splitlines()
        open(fl, 'w').write('\n'.join(l for k, l in enumerate(ll) if k != j) + '\n')
        log.append((n, c, round(a, 4), why))
        print('corregido', n, 'area_rel', round(a, 3))
    if log:
        with open(os.path.join(R, 'resultados', 'correcciones_anotacion.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['imagen', 'clase_multi', 'area_rel_imagen', 'motivo']); w.writerows(log)
    # borrar cachés de etiquetas de ultralytics de val/test
    for c in glob.glob(os.path.join(R, 'ds', '*', '*', 'labels.cache')):
        if os.path.basename(os.path.dirname(c)) != 'train':
            os.remove(c)
    # recalcular severidad de referencia de las imágenes corregidas
    import sys
    sys.path.insert(0, R)
    from metricas import leer_gt
    tab = os.path.join(R, 'resultados', 'dataset_imagenes.csv')
    rows = list(csv.DictReader(open(tab)))
    for r in rows:
        if r['imagen'] in [e[0] for e in ERRORES]:
            p = glob.glob(os.path.join(R, 'ds', 'multi', '*', 'images', r['imagen'] + '.jpg'))[0]
            h, w = cv2.imread(p).shape[:2]
            g = leer_gt(p.replace('images', 'labels')[:-4] + '.txt', h, w)
            fr = np.zeros((h, w), bool); un = np.zeros((h, w), bool); per = {1: np.zeros((h, w), bool), 2: np.zeros((h, w), bool), 3: np.zeros((h, w), bool)}
            for k, m in g:
                if k == 0:
                    fr |= m > 0
                else:
                    un |= m > 0; per[k] |= m > 0
            r['sev_gt'] = round(100 * (un & fr).sum() / fr.sum(), 4)
            for k, nm in [(1, 'anthracnose'), (2, 'oil_spot'), (3, 'scab')]:
                r['sev_' + nm] = round(100 * (per[k] & fr).sum() / fr.sum(), 4)
                r['n_' + nm] = sum(1 for kk, _ in g if kk == k)
            print(r['imagen'], 'sev', r['sev_gt'])
    with open(tab, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    main()
