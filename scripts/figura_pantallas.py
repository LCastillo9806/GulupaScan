"""Arma la figura de pantallas de la app para el artículo: Android arriba, iOS abajo.

Uso (desde la raíz del repositorio):
    python scripts/figura_pantallas.py                 # Android + iOS si existen las capturas de iOS
    python scripts/figura_pantallas.py --solo-android

Lee docs/capturas/<nombre>.png (Android) y docs/capturas/ios/<nombre>.png (iOS) y escribe
docs/capturas/figura_pantallas_android_ios.png. Requiere Pillow (pip install pillow).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = os.path.join(RAIZ, 'docs', 'capturas')
PANTALLAS = [
    ('03_camara', 'Captura'),
    ('05_resultado', 'Daños detectados'),
    ('06_resultado_completo', 'Clasificación'),
    ('09_detalles_tecnicos', 'Detalles técnicos'),
    ('10_metricas', 'Desempeño medido'),
    ('11_historial', 'Historial'),
]
ALTO = 1000          # alto de cada pantalla en la figura, en píxeles
SEP = 30
RECORTE_ANDROID = 135  # barra de estado vacía del emulador (pantalla de 2400 px)


def fuente(tam, negrita=False):
    for f in (('segoeuib.ttf' if negrita else 'segoeui.ttf'),
              ('Arial Bold.ttf' if negrita else 'Arial.ttf'),
              ('DejaVuSans-Bold.ttf' if negrita else 'DejaVuSans.ttf')):
        for d in ('C:/Windows/Fonts', '/System/Library/Fonts/Supplemental', '/Library/Fonts',
                  '/usr/share/fonts/truetype/dejavu'):
            p = os.path.join(d, f)
            if os.path.exists(p):
                return ImageFont.truetype(p, tam)
    return ImageFont.load_default()


def cargar(ruta, recorte_sup):
    im = Image.open(ruta).convert('RGB')
    if recorte_sup:
        im = im.crop((0, recorte_sup, im.width, im.height))
    return im.resize((round(im.width * ALTO / im.height), ALTO), Image.LANCZOS)


def main():
    filas = [('Android (emulador Pixel 8)', CAP, RECORTE_ANDROID)]
    dir_ios = os.path.join(CAP, 'ios')
    if '--solo-android' not in sys.argv:
        faltan = [n for n, _ in PANTALLAS if not os.path.exists(os.path.join(dir_ios, n + '.png'))]
        if faltan:
            sys.exit(f'Faltan capturas de iOS en {dir_ios}: {", ".join(f + ".png" for f in faltan)}')
        filas.append(('iOS (simulador de iPhone)', dir_ios, 0))

    tiras = []
    for titulo, carpeta, rec in filas:
        tiras.append((titulo, [cargar(os.path.join(carpeta, n + '.png'), rec) for n, _ in PANTALLAS]))

    ancho_col = max(im.width for _, ims in tiras for im in ims)
    f_tit, f_rot = fuente(40, True), fuente(32, True)
    alto_fila = 60 + ALTO + SEP
    W = Image.new('RGB', (SEP + len(PANTALLAS) * (ancho_col + SEP), 70 + len(tiras) * alto_fila), 'white')
    d = ImageDraw.Draw(W)
    for j, (_, etiqueta) in enumerate(PANTALLAS):
        d.text((SEP + j * (ancho_col + SEP), 15), f'{chr(97 + j)}) {etiqueta}', fill=(30, 30, 30), font=f_rot)
    for i, (titulo, ims) in enumerate(tiras):
        y = 70 + i * alto_fila
        d.text((SEP, y), titulo, fill=(90, 90, 90), font=f_tit)
        for j, im in enumerate(ims):
            x = SEP + j * (ancho_col + SEP) + (ancho_col - im.width) // 2
            W.paste(im, (x, y + 55))
            d.rectangle((x - 1, y + 54, x + im.width, y + 55 + im.height), outline=(200, 200, 200), width=2)
    sal = os.path.join(CAP, 'figura_pantallas_android_ios.png')
    W.save(sal)
    print('figura:', sal, W.size)


if __name__ == '__main__':
    main()
