"""Construye docs/presentacion/index.html: la presentación interactiva de GulupaScan en un solo archivo.

Uso:  python docs/presentacion/construir_presentacion.py

Lee fuente.html (HTML, CSS y JS de la presentación) y reemplaza cada marca @@IMG:clave@@ por la imagen
correspondiente, reducida y codificada en base64, para que index.html funcione sin internet y sin archivos
adicionales. Las imágenes salen de entrenamiento/figuras, docs/fotos_prueba y docs/manual/assets.
Requiere Pillow.
"""
import base64
import io
import os
import re

from PIL import Image, ImageOps

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, '..', '..'))

# clave: (ruta desde la raíz del repositorio, lado mayor en px, formato)
IMAGENES = {
    'logo': ('app/src/main/res/drawable-nodpi/logo_gulupa.png', 320, 'WEBP'),
    'unal': ('docs/presentacion/assets/escudo_unal.png', 360, 'WEBP'),
    'and_00': ('docs/manual/assets/app_00_bienvenida.png', 380, 'WEBP'),
    'and_01': ('docs/manual/assets/app_01_crear_cuenta.png', 380, 'WEBP'),
    'and_02': ('docs/manual/assets/app_02_permiso_camara.png', 380, 'WEBP'),
    'and_03': ('docs/manual/assets/app_03_camara.png', 380, 'WEBP'),
    'and_05': ('docs/manual/assets/app_05_procesando.png', 380, 'WEBP'),
    'and_04': ('docs/manual/assets/app_04_tipos_dano.png', 380, 'WEBP'),
    'and_08': ('docs/manual/assets/app_08_detalle_dano.png', 380, 'WEBP'),
    'and_06': ('docs/manual/assets/app_06_resultado_final.png', 380, 'WEBP'),
    'and_07': ('docs/manual/assets/app_07_resultado_acciones.png', 380, 'WEBP'),
    'and_09': ('docs/manual/assets/app_09_detalles_tecnicos.png', 380, 'WEBP'),
    'and_10a': ('docs/manual/assets/app_10a_info_tecnica.png', 380, 'WEBP'),
    'and_10b': ('docs/manual/assets/app_10b_desempeno.png', 380, 'WEBP'),
    'and_11': ('docs/manual/assets/app_11_historial.png', 380, 'WEBP'),
    'and_12': ('docs/manual/assets/app_12_alertas.png', 380, 'WEBP'),
    'and_13': ('docs/manual/assets/app_13_perfil.png', 380, 'WEBP'),
    'and_14': ('docs/manual/assets/app_14_configuracion.png', 380, 'WEBP'),
    'and_15': ('docs/manual/assets/app_15_instrucciones.png', 380, 'WEBP'),
    'and_16': ('docs/manual/assets/app_16_acerca.png', 380, 'WEBP'),
    'and_17': ('docs/manual/assets/app_17_resultado_sano.png', 380, 'WEBP'),
    'fig2': ('entrenamiento/figuras/Figura2_ejemplos_anotados.png', 1800, 'WEBP'),
    'fig9': ('entrenamiento/figuras/Figura9_app_emulador.png', 2200, 'WEBP'),
    's1': ('entrenamiento/figuras/FiguraS1_curvas_entrenamiento.png', 1600, 'WEBP'),
    's2': ('entrenamiento/figuras/FiguraS2_curvas_PR.png', 1600, 'WEBP'),
    's3': ('entrenamiento/figuras/FiguraS3_recall_vs_tamano.png', 1100, 'WEBP'),
    's4': ('entrenamiento/figuras/FiguraS4_confusion_pixeles.png', 1000, 'WEBP'),
    's5': ('entrenamiento/figuras/FiguraS5_diagnostico_fruto.png', 1600, 'WEBP'),
    's6': ('entrenamiento/figuras/FiguraS6_galeria_severidad.png', 1800, 'WEBP'),
    'antracnosis': ('docs/fotos_prueba/1_antracnosis.jpg', 700, 'JPEG'),
    'mancha': ('docs/fotos_prueba/2_mancha_aceite.jpg', 700, 'JPEG'),
    'sano': ('docs/fotos_prueba/3_sano.jpg', 700, 'JPEG'),
    'rona': ('docs/fotos_prueba/4_sarna.jpg', 700, 'JPEG'),
    'combinada': ('docs/fotos_prueba/5_combinada.jpg', 700, 'JPEG'),
    'paso1': ('docs/manual/assets/onnx_01_original.jpg', 520, 'JPEG'),
    'paso2': ('docs/manual/assets/onnx_02_etapa_a_caja_mascara.jpg', 520, 'JPEG'),
    'paso3': ('docs/manual/assets/onnx_03_recorte_fondo_gris.jpg', 520, 'JPEG'),
    'paso4': ('docs/manual/assets/onnx_05_etapa_b_overlay.png', 520, 'WEBP'),
    'paso5': ('docs/manual/assets/onnx_06_resultado_final.jpg', 520, 'JPEG'),
    'fig1': ('entrenamiento/figuras/Figura1_dataset.png', 1800, 'WEBP'),
    'fig3': ('entrenamiento/figuras/Figura3_cadena_segmentacion_severidad.png', 1500, 'WEBP'),
    'fig4': ('entrenamiento/figuras/Figura4_precision_vs_eficiencia.png', 1800, 'WEBP'),
    'fig5': ('entrenamiento/figuras/Figura5_metricas_por_clase.png', 1800, 'WEBP'),
    'fig6': ('entrenamiento/figuras/Figura6_severidad_concordancia.png', 1600, 'WEBP'),
    'fig7': ('entrenamiento/figuras/Figura7_comparacion_cualitativa.png', 1500, 'WEBP'),
    'fig10': ('entrenamiento/figuras/Figura10_pantallas_android_ios.png', 2000, 'WEBP'),
    'fig11': ('entrenamiento/figuras/Figura11_android_ios.png', 2000, 'WEBP'),
    'app_camara': ('docs/manual/assets/app_03_camara.png', 400, 'WEBP'),
    'app_danos': ('docs/manual/assets/app_04_tipos_dano.png', 400, 'WEBP'),
    'app_resultado': ('docs/manual/assets/app_06_resultado_final.png', 400, 'WEBP'),
    'app_detalle': ('docs/manual/assets/app_08_detalle_dano.png', 400, 'WEBP'),
    'app_desempeno': ('docs/manual/assets/app_10b_desempeno.png', 400, 'WEBP'),
}


def data_uri(ruta, lado, formato):
    im = ImageOps.exif_transpose(Image.open(os.path.join(RAIZ, ruta)))
    im.thumbnail((lado, lado), Image.LANCZOS)
    if formato == 'JPEG':
        im = im.convert('RGB')
    buf = io.BytesIO()
    im.save(buf, formato, quality=80 if formato == 'JPEG' else 82, method=6) if formato == 'WEBP' \
        else im.save(buf, formato, quality=80, optimize=True, progressive=True)
    mime = 'image/webp' if formato == 'WEBP' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def main():
    with open(os.path.join(AQUI, 'fuente.html'), encoding='utf-8') as f:
        html = f.read()
    usadas = set(re.findall(r'@@IMG:(\w+)@@', html))
    faltan = usadas - IMAGENES.keys()
    if faltan:
        raise SystemExit(f'Imágenes sin definir: {sorted(faltan)}')
    cache = {k: data_uri(*IMAGENES[k]) for k in sorted(usadas)}
    html = re.sub(r'@@IMG:(\w+)@@', lambda m: cache[m.group(1)], html)
    salida = os.path.join(AQUI, 'index.html')
    with open(salida, 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    print(f'{salida}: {os.path.getsize(salida) / 1e6:.1f} MB, {len(usadas)} imágenes')


if __name__ == '__main__':
    main()
