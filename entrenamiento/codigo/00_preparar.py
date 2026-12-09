"""Prepara los datasets derivados del export Roboflow GulupaScan v2.

Salidas (en gulupa_v2/ds):
  multi/    4 clases: fruit, anthracnose, oil_spot, scab   (modelo de una etapa)
  fruto/    1 clase: fruit                                  (etapa A)
  lesiones/ recorte al fruto, fondo gris, 3 clases de daño  (etapa B)
  cls/      clasificación del fruto por carpeta (Healthy/Anthracnose/Oil_spot/Scab), recorte sin fondo
Se elimina la clase espuria '0' (2 cajas sin polígono).
"""
import glob, os, shutil, json, csv, collections
import numpy as np, cv2
from PIL import Image
import imagehash

R = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(R, 'datos', 'yolo26')
DS = os.path.join(R, 'ds')
SPL = {'train': 'train', 'valid': 'val', 'test': 'test'}
# ids originales: 0:'0' 1:anthracnose 2:fruit 3:oil_spot 4:scab
MAP_MULTI = {2: 0, 1: 1, 3: 2, 4: 3}
NAMES_MULTI = ['fruit', 'anthracnose', 'oil_spot', 'scab']
MAP_LES = {1: 0, 3: 1, 4: 2}
NAMES_LES = ['anthracnose', 'oil_spot', 'scab']
GRIS = 114
MARGEN = 0.03


def leer(lbl):
    out = []
    if not os.path.exists(lbl):
        return out
    for ln in open(lbl):
        p = ln.split()
        if len(p) < 7:  # caja sin polígono
            continue
        c = int(p[0]); xy = np.array(list(map(float, p[1:]))).reshape(-1, 2)
        out.append((c, xy))
    return out


def escribir(path, items):
    with open(path, 'w') as f:
        for c, xy in items:
            f.write(str(c) + ' ' + ' '.join(f'{v:.6f}' for v in xy.clip(0, 1).ravel()) + '\n')


def yaml(path, names):
    with open(os.path.join(path, 'data.yaml'), 'w') as f:
        f.write(f"path: {path.replace(os.sep, '/')}\ntrain: train/images\nval: val/images\ntest: test/images\n")
        f.write(f"nc: {len(names)}\nnames: {names}\n")


def clase_fruto(nombre):
    return nombre.split('__')[0]


def main():
    if os.path.exists(DS):
        shutil.rmtree(DS)
    stats = []
    hashes = []
    for s_src, s in SPL.items():
        for sub in ['multi', 'fruto', 'lesiones']:
            for d in ['images', 'labels']:
                os.makedirs(os.path.join(DS, sub, s, d), exist_ok=True)
        for img_p in sorted(glob.glob(os.path.join(SRC, s_src, 'images', '*'))):
            base = os.path.splitext(os.path.basename(img_p))[0]
            lbl = os.path.join(SRC, s_src, 'labels', base + '.txt')
            objs = [(c, xy) for c, xy in leer(lbl) if c != 0]
            img = cv2.imread(img_p); h, w = img.shape[:2]
            name = base.split('.rf.')[0]
            ext = '.jpg'
            # multi y fruto
            shutil.copy(img_p, os.path.join(DS, 'multi', s, 'images', name + ext))
            shutil.copy(img_p, os.path.join(DS, 'fruto', s, 'images', name + ext))
            escribir(os.path.join(DS, 'multi', s, 'labels', name + '.txt'), [(MAP_MULTI[c], xy) for c, xy in objs])
            escribir(os.path.join(DS, 'fruto', s, 'labels', name + '.txt'), [(0, xy) for c, xy in objs if c == 2])
            # máscara del fruto (unión de polígonos fruit)
            fm = np.zeros((h, w), np.uint8)
            for c, xy in objs:
                if c == 2:
                    cv2.fillPoly(fm, [(xy * [w, h]).astype(np.int32)], 1)
            if fm.sum() == 0:
                fm[:] = 1
            ys, xs = np.where(fm > 0)
            mx, my = int(MARGEN * w), int(MARGEN * h)
            x0, y0 = max(xs.min() - mx, 0), max(ys.min() - my, 0)
            x1, y1 = min(xs.max() + mx + 1, w), min(ys.max() + my + 1, h)
            sinf = img.copy(); sinf[fm == 0] = GRIS
            crop = sinf[y0:y1, x0:x1]; ch, cw = crop.shape[:2]
            cv2.imwrite(os.path.join(DS, 'lesiones', s, 'images', name + ext), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
            les = []
            lesion_px = collections.Counter()
            for c, xy in objs:
                if c in MAP_LES:
                    pxy = xy * [w, h]
                    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [pxy.astype(np.int32)], 1)
                    lesion_px[c] += int((m & fm).sum())
                    nxy = (pxy - [x0, y0]) / [cw, ch]
                    les.append((MAP_LES[c], nxy))
            escribir(os.path.join(DS, 'lesiones', s, 'labels', name + '.txt'), les)
            # cls
            cf = clase_fruto(name)
            dcls = os.path.join(DS, 'cls', s, cf); os.makedirs(dcls, exist_ok=True)
            cv2.imwrite(os.path.join(dcls, name + ext), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
            # severidad de referencia (unión de lesiones / fruto)
            um = np.zeros((h, w), np.uint8)
            for c, xy in objs:
                if c in MAP_LES:
                    cv2.fillPoly(um, [(xy * [w, h]).astype(np.int32)], 1)
            sev = float((um & fm).sum() / fm.sum() * 100)
            cnt = collections.Counter(c for c, _ in objs)
            stats.append(dict(imagen=name, particion=s, clase_fruto=cf, ancho=w, alto=h,
                              n_fruit=cnt[2], n_anthracnose=cnt[1], n_oil_spot=cnt[3], n_scab=cnt[4],
                              area_fruto_px=int(fm.sum()), sev_gt=round(sev, 4),
                              sev_anthracnose=round(lesion_px[1] / fm.sum() * 100, 4),
                              sev_oil_spot=round(lesion_px[3] / fm.sum() * 100, 4),
                              sev_scab=round(lesion_px[4] / fm.sum() * 100, 4)))
            hashes.append((name, s, imagehash.phash(Image.open(img_p))))
    yaml(os.path.join(DS, 'multi'), NAMES_MULTI)
    yaml(os.path.join(DS, 'fruto'), ['fruit'])
    yaml(os.path.join(DS, 'lesiones'), NAMES_LES)
    os.makedirs(os.path.join(R, 'resultados'), exist_ok=True)
    with open(os.path.join(R, 'resultados', 'dataset_imagenes.csv'), 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(stats[0])); wr.writeheader(); wr.writerows(stats)
    # casi-duplicados entre particiones
    dup = []
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            if hashes[i][1] != hashes[j][1] and hashes[i][2] - hashes[j][2] <= 6:
                dup.append((hashes[i][0], hashes[i][1], hashes[j][0], hashes[j][1], hashes[i][2] - hashes[j][2]))
    with open(os.path.join(R, 'resultados', 'duplicados_entre_particiones.csv'), 'w', newline='') as f:
        wr = csv.writer(f); wr.writerow(['img_a', 'part_a', 'img_b', 'part_b', 'dist_phash']); wr.writerows(dup)
    print('imagenes', len(stats), 'casi-duplicados entre particiones', len(dup))
    for d in dup[:10]:
        print('  ', d)


if __name__ == '__main__':
    main()
