"""Instala un modelo de lesiones exportado en la app GulupaScan (Android e iOS).

Uso:  python 13_assets_app.py <run> [fp32|int8] [ruta_repo_app]
      python 13_assets_app.py E1_yolo26n_640 fp32

Requiere haber corrido antes 12_onnx_app.py <run>, que exporta el ONNX (con NMS dentro del grafo)
y deja las métricas en resultados/eval_*_test.json y resultados/paridad_<run>.json.
Copia despliegue/<run>_<formato>.onnx como gulupa_lesiones.onnx y reescribe labels_lesiones.txt
y metadata_lesiones.json con las clases, el formato de salida y las métricas medidas.
"""
import datetime
import hashlib
import json
import os
import shutil
import sys

R = os.path.dirname(os.path.abspath(__file__))
RUN = sys.argv[1] if len(sys.argv) > 1 else 'E1_yolo26n_640'
FMT = sys.argv[2] if len(sys.argv) > 2 else 'fp32'
APP = sys.argv[3] if len(sys.argv) > 3 else r'C:\Users\lab22\GulupaScan'
DESTINOS = [os.path.join(APP, 'app', 'src', 'main', 'assets'), os.path.join(APP, 'iosApp', 'GulupaScan', 'Resources')]
CLASES = ['fruit', 'anthracnose', 'oil_spot', 'scab']


def cargar(nombre):
    p = os.path.join(R, 'resultados', nombre)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def resumen(ev):
    if ev is None:
        return None
    g = ev['global']
    claves = {'mAP50_95_les': 'mAP50-95_lesiones', 'mIoU_les': 'mIoU_lesiones', 'IoU_fruto': 'IoU_fruto',
              'sev_MAE': 'severidad_MAE_pp', 'sev_CCC': 'severidad_CCC', 'sev_kappa': 'grado_kappa_ponderado'}
    out = {v: round(float(g[k]), 4) for k, v in claves.items() if k in g}
    for k, v in claves.items():
        if k in ev.get('ic95', {}):
            out[v + '_IC95'] = [round(x, 4) for x in ev['ic95'][k]]
    if 'latencia_ms_cpu_canal' in ev:
        out['latencia_ms_cpu_pc'] = round(ev['latencia_ms_cpu_canal'], 1)
    return out


def escribir_kotlin(ev, par, mb_les):
    """Genera ModeloInfo.kt: las cifras que muestra la pantalla «Información técnica» de la app."""
    g, c = ev['global'], ev['clase']
    mb_fruto = os.path.getsize(os.path.join(DESTINOS[0], 'gulupa_fruto.onnx')) / 2 ** 20
    filas = []
    for clave, rec in (('scab', 'dmg_scab'), ('anthracnose', 'dmg_anthracnose'), ('oil_spot', 'dmg_oil_spot')):
        k = c[clave]
        filas.append(f'        Fila(R.string.{rec}, {k["Dice_pix"]:.3f}f, {k["IoU_pix"]:.3f}, {k["AP50"]:.3f}, {k["n_gt"]}),')
    f = par['fp32'] if FMT == 'fp32' else par['int8']
    kt = f"""package co.edu.unal.gulupascan.ui.screens

import co.edu.unal.gulupascan.R

// ARCHIVO GENERADO por gulupa_v2/13_assets_app.py ({datetime.date.today()}); no editar a mano.
// Cifras del modelo de lesiones instalado ({RUN}, {FMT}) medidas con la cadena de la app
// sobre la partición de prueba (109 imágenes, anotación manual).
object ModeloInfo {{
    const val RUN = "{RUN}"
    const val FORMATO = "{FMT}"
    const val MB_FRUTO = {mb_fruto:.1f}
    const val MB_LESIONES = {mb_les:.1f}
    const val MB_TOTAL = {mb_fruto + mb_les:.1f}
    const val CLASES_LESIONES = "{', '.join(CLASES)}"

    const val SEV_CCC = {g['sev_CCC']:.2f}
    const val SEV_MAE = {g['sev_MAE']:.1f}
    const val GRADO_KAPPA = {g['sev_kappa']:.2f}
    const val MIOU_LESIONES = {g['mIoU_les']:.2f}
    const val IOU_FRUTO = {g['IoU_fruto']:.2f}

    const val PARIDAD_IOU = {f['iou_medio']:.2f}
    const val PARIDAD_SEV_PP = {f['sev_dif_abs_media']:.2f}

    const val FOTOS_TOTAL = 883
    const val PARTICION = "690 / 84 / 109"
    const val FOTOS_PRUEBA = 109

    /** Por tipo de lesión: Dice e IoU de píxeles, AP50 de máscaras y número de lesiones anotadas. */
    data class Fila(val nombre: Int, val dice: Float, val iou: Double, val ap50: Double, val n: Int)

    val POR_CLASE = listOf(
{chr(10).join(filas)}
    )
}}
"""
    dst = os.path.join(APP, 'app', 'src', 'main', 'java', 'co', 'edu', 'unal', 'gulupascan', 'ui', 'screens', 'ModeloInfo.kt')
    open(dst, 'w', encoding='utf-8', newline='\n').write(kt)
    print('generado', dst)

def escribir_swift(ev, mb_les):
    """Genera ModeloInfo.swift: las mismas cifras de ModeloInfo.kt para la app iOS."""
    g, c = ev['global'], ev['clase']
    mb_fruto = os.path.getsize(os.path.join(DESTINOS[0], 'gulupa_fruto.onnx')) / 2 ** 20
    nombres = {'scab': ('Sarna (Roña)', 'Scab'), 'anthracnose': ('Antracnosis', 'Anthracnose'),
               'oil_spot': ('Mancha de aceite', 'Oil spot')}
    filas = []
    for clave in ('scab', 'anthracnose', 'oil_spot'):
        k = c[clave]; es, en = nombres[clave]
        filas.append(f'        Fila(es: "{es}", en: "{en}", dice: {k["Dice_pix"]:.3f}, iou: {k["IoU_pix"]:.3f}, '
                     f'ap50: {k["AP50"]:.3f}, n: {k["n_gt"]}),')
    sw = f"""// ARCHIVO GENERADO por gulupa_v2/13_assets_app.py ({datetime.date.today()}); no editar a mano.
// Cifras del modelo de lesiones instalado ({RUN}, {FMT}) medidas con la cadena de la app
// sobre la partición de prueba (109 imágenes, anotación manual). Mismas cifras que ModeloInfo.kt.
import Foundation

enum ModeloInfo {{
    static let run = "{RUN}"
    static let formato = "{FMT}"
    static let mbFruto = {mb_fruto:.1f}
    static let mbLesiones = {mb_les:.1f}
    static let mbTotal = {mb_fruto + mb_les:.1f}

    static let sevCCC = {g['sev_CCC']:.2f}
    static let sevMAE = {g['sev_MAE']:.1f}
    static let gradoKappa = {g['sev_kappa']:.2f}

    static let fotosTotal = 883
    static let particion = "690 / 84 / 109"
    static let fotosPrueba = 109

    /// Por tipo de lesión: Dice e IoU de píxeles, AP50 de máscaras y número de lesiones anotadas.
    struct Fila {{
        let es: String
        let en: String
        let dice: Double
        let iou: Double
        let ap50: Double
        let n: Int
    }}

    static let porClase: [Fila] = [
{chr(10).join(filas)}
    ]
}}
"""
    dst = os.path.join(APP, 'iosApp', 'GulupaScan', 'Models', 'ModeloInfo.swift')
    if os.path.isdir(os.path.dirname(dst)):
        open(dst, 'w', encoding='utf-8', newline='\n').write(sw)
        print('generado', dst)



def main():
    src = os.path.join(R, 'despliegue', f'{RUN}_{FMT}.onnx')
    assert os.path.exists(src), f'No existe {src}: corra antes 12_onnx_app.py {RUN}'
    sha = hashlib.sha256(open(src, 'rb').read()).hexdigest()
    meta = {
        'proyecto': 'GulupaScan v2: segmentación de daños epidérmicos en gulupa',
        'rol': 'lesiones',
        'descripcion': 'Modelo B: segmenta el fruto y las lesiones sobre el recorte con fondo gris 114. '
                       'Plan B de la app: si el modelo A no ve el fruto, este modelo analiza la foto completa.',
        'arquitectura': 'YOLO26n-seg',
        'run': RUN,
        'formato': FMT,
        'fecha_instalacion': datetime.datetime.now().isoformat(timespec='seconds'),
        'sha256': sha,
        'MB': round(os.path.getsize(src) / 2 ** 20, 2),
        'clases': {str(i): c for i, c in enumerate(CLASES)},
        'entrada': {'nombre': 'images', 'forma': [1, 3, 640, 640], 'tipo': 'float32', 'canales': 'RGB',
                    'normalizacion': 'pixel / 255.0', 'redimension': 'letterbox 640x640 centrado, relleno (114,114,114)',
                    'fondo_fuera_del_fruto': [114, 114, 114]},
        'salidas': {'output0': {'forma': [1, 300, 38]}, 'output1': {'forma': [1, 32, 160, 160]}},
        'formato_output0': ['x1', 'y1', 'x2', 'y2', 'confianza', 'clase'] + [f'coef_{i}' for i in range(32)],
        'nms': 'incluida en el grafo (cabeza uno-a-muchos, IoU 0.7, confianza mínima 0.001); filas sobrantes con confianza 0',
        'decodificacion_mascara': 'mascara = sigmoide(coef[32] · prototipos[32, 160·160]) → ampliar a 640×640 (bilineal); '
                                  'conservar solo dentro de la caja; umbral 0.5; quitar letterbox; escalar a la imagen',
        'umbrales': {'confianza': 0.25, 'mascara': 0.5, 'respaldo_fruto': 0.5},
        'severidad': {'formula': '100 × área(lesiones ∩ fruto) / área(fruto ∪ lesiones)', 'id_fruto': 0, 'umbral_sano_%': 0.5,
                      'lesion_a_clase': {'anthracnose': 'Anthracnose', 'oil_spot': 'Oil_spot', 'scab': 'Scab'}},
        'evaluacion_test_109_imagenes': {
            'modelo_solo': resumen(cargar(f'eval_NUEVO_{FMT}_{RUN}_test.json')),
            'cadena_app_v040': resumen(cargar(f'eval_APP_v040_{RUN}_test.json')),
            'cadena_app_v030_modelo_anterior': resumen(cargar('eval_APP_v030_test.json')),
        },
        'paridad_vs_pytorch': cargar(f'paridad_{RUN}.json'),
    }
    for d in DESTINOS:
        if not os.path.isdir(d):
            print('omitido (no existe):', d)
            continue
        shutil.copy(src, os.path.join(d, 'gulupa_lesiones.onnx'))
        if d.endswith('assets'):  # los metadatos solo viven en Android; iOS lleva el modelo
            open(os.path.join(d, 'labels_lesiones.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(CLASES) + '\n')
            json.dump(meta, open(os.path.join(d, 'metadata_lesiones.json'), 'w', encoding='utf-8', newline='\n'),
                      indent=2, ensure_ascii=False)
        print('instalado en', d)
    ev_app = cargar(f'eval_APP_v040_{RUN}_test.json'); par = cargar(f'paridad_{RUN}.json')
    if ev_app and par:
        escribir_kotlin(ev_app, par, meta['MB'])
        escribir_swift(ev_app, meta['MB'])
    print(json.dumps(meta['evaluacion_test_109_imagenes'], indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
