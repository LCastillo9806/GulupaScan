"""Reúne en un solo CSV todas las evaluaciones en test (resultados/eval_*_test.json).

Incluye la ronda 1, la ronda 2 (YOLO11s en dos etapas, Mask R-CNN, SegFormer, U-Net), semillas,
ajuste de hiperparámetros y la cadena de la app. Se puede volver a correr cuando termine cada modelo.

uso: python 17_tabla_todos.py
salida: resultados/tabla_todos_modelos.csv (completa) y resultados/tabla_todos_resumen.csv (columnas principales)
"""
import os, re, glob, json
import pandas as pd

R = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(R, 'resultados')
CLASES = ['fruit', 'anthracnose', 'oil_spot', 'scab']
RONDA1 = {'E1_yolo26n_640', 'E1_yolo26s_640', 'E1_yolo11n_640', 'E1_yolo11s_640', 'E1_yolov8n_640', 'E1_yolov8s_640',
          'E2_E2A_yolo26n_fruto+E2B_yolo26s_lesiones_1024'}


def describir(n):
    """(grupo, etiqueta legible) a partir del nombre de la evaluación."""
    if n.startswith('APP_'):
        return 'app', 'Cadena de la app ' + n[4:].replace('_', ' ')
    if n.startswith('NUEVO_'):
        return 'exportación ONNX', 'ONNX ' + n[6:].replace('_', ' ')
    if n.startswith('T2_'):
        return 'ajuste de hiperparámetros', 'YOLO26n-seg@640 ajustado' + (' semilla ' + n[-1] if re.search(r'_s\d$', n) else '')
    m = re.match(r'^E1_(yolo\w+?)_(\d+)(?:_s(\d))?$', n)
    if m:
        et = m.group(1).replace('yolo', 'YOLO').replace('YOLOv', 'YOLOv') + f'-seg@{m.group(2)}'
        if m.group(3):
            return 'semillas', et + f' semilla {m.group(3)}'
        return ('ronda 1' if n in RONDA1 else 'ronda 2'), et
    if n == 'E1_maskrcnn_r50':
        return 'ronda 2', 'Mask R-CNN R50-FPN v2'
    m = re.match(r'^E2_E2A_(\w+?)_fruto\+E2B_(\w+?)_lesiones_(\d+)$', n)
    if m:
        return ('ronda 1' if n in RONDA1 else 'ronda 2'), f'2 etapas: {m.group(1)}→{m.group(2)}@{m.group(3)}'
    m = re.match(r'^E4_(\w+)_(\d+)$', n)
    if m:
        return 'ronda 2', {'segformer_b2': 'SegFormer-B2', 'unet_r34': 'U-Net ResNet34'}.get(m.group(1), m.group(1)) + f' semántico@{m.group(2)}'
    return 'otro', n


def main():
    efi = {}
    p = os.path.join(RES, 'eficiencia.json')
    if os.path.exists(p):
        efi = json.load(open(p))
    filas = []
    for f in sorted(glob.glob(os.path.join(RES, 'eval_*_test.json'))):
        n = os.path.basename(f)[5:-10]
        e = json.load(open(f))
        grupo, et = describir(n)
        d = dict(modelo=n, etiqueta=et, grupo=grupo)
        d.update(e['global'])
        for c in CLASES:
            for k, v in e.get('clase', {}).get(c, {}).items():
                d[f'{c}_{k}'] = v
        for k, v in e.get('ic95', {}).items():
            d[k + '_ic95_inf'], d[k + '_ic95_sup'] = v
        d['lat_gpu_ms'] = e.get('latencia_ms_gpu')
        d.update(efi.get(n, {}))
        filas.append(d)
    df = pd.DataFrame(filas)
    orden = {'ronda 1': 0, 'ronda 2': 1, 'semillas': 2, 'ajuste de hiperparámetros': 3, 'exportación ONNX': 4, 'app': 5, 'otro': 6}
    df = df.assign(_o=df.grupo.map(orden)).sort_values(['_o', 'mAP50_95_les'], ascending=[True, False]).drop(columns='_o')
    df.to_csv(os.path.join(RES, 'tabla_todos_modelos.csv'), index=False, float_format='%.4f', encoding='utf-8-sig')
    cols = ['grupo', 'etiqueta', 'modelo', 'mAP50', 'mAP50_95', 'mAP50_les', 'mAP50_95_les',
            'anthracnose_AP50_95', 'oil_spot_AP50_95', 'scab_AP50_95', 'fruit_AP50_95',
            'anthracnose_Dice_pix', 'oil_spot_Dice_pix', 'scab_Dice_pix', 'IoU_fruto', 'mIoU_les', 'mDice_les', 'F1_les',
            'sev_MAE', 'sev_RMSE', 'sev_R2', 'sev_CCC', 'sev_CCC_ic95_inf', 'sev_CCC_ic95_sup', 'sev_kappa', 'sev_acc_grado',
            'lat_gpu_ms', 'lat_cpu_onnx_ms', 'params_M', 'GFLOPs', 'onnx_MB']
    res = df[[c for c in cols if c in df]]
    res.to_csv(os.path.join(RES, 'tabla_todos_resumen.csv'), index=False, float_format='%.4f', encoding='utf-8-sig')
    with pd.option_context('display.width', 250, 'display.max_columns', 12):
        print(res[['grupo', 'etiqueta', 'mAP50_95', 'mAP50_95_les', 'mIoU_les', 'sev_MAE', 'sev_CCC', 'lat_gpu_ms']].to_string(index=False))


if __name__ == '__main__':
    main()
