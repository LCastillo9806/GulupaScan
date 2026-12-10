"""Agrupa fotos en ráfaga del mismo fruto y mueve a train los grupos que cruzan particiones.

Arista entre dos imágenes si: misma clase de fruto, nombres próximos (número de archivo
|Δ|<=5, o marca de hora con |Δ|<=60 s, o Gulupa_n con |Δ|<=2) y pHash <= 12.
"""
import glob, os, re, shutil, csv, datetime, itertools
import imagehash
from PIL import Image

R = os.path.dirname(os.path.abspath(__file__))
DS = os.path.join(R, 'ds')


def clave(n):
    cls, rest = n.split('__', 1)
    m = re.match(r'IMG_(\d{8})_(\d{6})', rest)
    if m:
        t = datetime.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S')
        return cls, 'ts', t.timestamp()
    m = re.match(r'IMG_(\d+)', rest)
    if m:
        return cls, 'img', int(m.group(1))
    m = re.match(r'Gulupa_(\d+)', rest)
    if m:
        return cls, 'gul', int(m.group(1))
    return cls, 'otro', None


def proximos(a, b):
    if a[0] != b[0] or a[1] != b[1] or a[2] is None:
        return False
    lim = {'ts': 60, 'img': 5, 'gul': 2}[a[1]]
    return abs(a[2] - b[2]) <= lim


def main():
    imgs = []
    for p in glob.glob(os.path.join(DS, 'multi', '*', 'images', '*.jpg')):
        s = os.path.basename(os.path.dirname(os.path.dirname(p)))
        n = os.path.basename(p)[:-4]
        imgs.append(dict(n=n, s=s, k=clave(n), h=imagehash.phash(Image.open(p))))
    par = list(range(len(imgs)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for i, j in itertools.combinations(range(len(imgs)), 2):
        a, b = imgs[i], imgs[j]
        if proximos(a['k'], b['k']) and a['h'] - b['h'] <= 12:
            par[find(i)] = find(j)
    grupos = {}
    for i, im in enumerate(imgs):
        grupos.setdefault(find(i), []).append(im)
    movs = []
    for g in grupos.values():
        sps = {im['s'] for im in g}
        if len(sps) > 1:
            for im in g:
                if im['s'] != 'train':
                    movs.append((im['n'], im['s'], 'train', ';'.join(sorted(x['n'] for x in g))))
    for n, s, d, _ in movs:
        for sub in ['multi', 'fruto', 'lesiones']:
            for kind, ext in [('images', '.jpg'), ('labels', '.txt')]:
                shutil.move(os.path.join(DS, sub, s, kind, n + ext), os.path.join(DS, sub, d, kind, n + ext))
        cf = n.split('__')[0]
        os.makedirs(os.path.join(DS, 'cls', d, cf), exist_ok=True)
        shutil.move(os.path.join(DS, 'cls', s, cf, n + '.jpg'), os.path.join(DS, 'cls', d, cf, n + '.jpg'))
    with open(os.path.join(R, 'resultados', 'reasignacion_fuga.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['imagen', 'de', 'a', 'grupo']); w.writerows(movs)
    # actualizar partición en la tabla del dataset
    tab = os.path.join(R, 'resultados', 'dataset_imagenes.csv')
    rows = list(csv.DictReader(open(tab)))
    mv = {n: d for n, s, d, _ in movs}
    for r in rows:
        r['particion_roboflow'] = r.get('particion_roboflow', r['particion'])
        r['particion'] = mv.get(r['imagen'], r['particion'])
    with open(tab, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('grupos multi-imagen', sum(len(g) > 1 for g in grupos.values()), 'movidas a train', len(movs))
    for m in movs:
        print('  ', m[0], m[1], '->', m[2])
    for s in ['train', 'val', 'test']:
        print(s, len(os.listdir(os.path.join(DS, 'multi', s, 'images'))))


if __name__ == '__main__':
    main()
