"""Copia a un repositorio de la app el código de entrenamiento y evaluación, los resultados y las figuras de gulupa_v2.

Uso:  python 14_publicar_repo.py <carpeta destino>
      python 14_publicar_repo.py C:\\Users\\lab22\\GulupaScan\\entrenamiento

No copia los datos (ds/, datos/: 830 MB, se descargan de Roboflow y se regeneran con 00_preparar.py), los pesos
preentrenados de COCO (los descarga Ultralytics), los registros de consola ni las imágenes de lote de Ultralytics. De cada corrida copia la configuración, las curvas por época y las curvas finales; los pesos
best.pt solo del modelo desplegado (van por Git LFS). Se puede correr de nuevo: reemplaza lo copiado antes.
"""
import glob
import os
import shutil
import sys

R = os.path.dirname(os.path.abspath(__file__))
DST = sys.argv[1]
PESOS = {'E1_yolo26n_640'}  # corridas cuyo best.pt se publica (modelo de la app)
if len(sys.argv) > 2:
    PESOS |= set(sys.argv[2].split(','))

# todo el código del proceso: scripts numerados, módulos comunes y la orquestación de la cola de entrenamiento
CODIGO = sorted(glob.glob(os.path.join(R, '*.py')) + glob.glob(os.path.join(R, '*.sh')) +
                glob.glob(os.path.join(R, '*.ps1')) + glob.glob(os.path.join(R, '*.md')) + [os.path.join(R, 'cola.txt')])
DE_CORRIDA = ('args.yaml', 'results.csv', 'fin.json', 'results.png', 'MaskPR_curve.png', 'BoxPR_curve.png',
              'confusion_matrix_normalized.png', 'multitrain_results.json', 'tune_results.ndjson', 'tune_results.csv',
              'best_hyperparameters.yaml', 'tune_fitness.png', 'tune_scatter_plots.png',
              'historial.json')  # historial.json: curvas por época de Mask R-CNN y de los semánticos (ronda 2)


def copiar(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main():
    for sub in ('resultados', 'figuras', 'corridas'):
        shutil.rmtree(os.path.join(DST, sub), ignore_errors=True)
    for f in CODIGO:
        if os.path.exists(f):
            copiar(f, os.path.join(DST, 'codigo', os.path.basename(f)))
    # resultados: tablas, evaluaciones, paridad ONNX, mediciones del emulador y registros por imagen (.pkl,
    # necesarios para regenerar las figuras sin volver a evaluar)
    for f in glob.glob(os.path.join(R, 'resultados', '**', '*'), recursive=True):
        if os.path.isfile(f):
            copiar(f, os.path.join(DST, 'resultados', os.path.relpath(f, os.path.join(R, 'resultados'))))
    for f in glob.glob(os.path.join(R, 'informe', 'final', '*.png')):
        copiar(f, os.path.join(DST, 'figuras', os.path.basename(f)))
    # figuras tal como las escriben los scripts (PNG y PDF vectorial), con sus nombres de trabajo
    # ronda 2: comparación de los 11 modelos (18_fig_ronda2.py), PNG y PDF
    for f in glob.glob(os.path.join(R, 'informe', 'ronda2', '*.*')):
        copiar(f, os.path.join(DST, 'figuras', 'ronda2', os.path.basename(f)))
    # informe completo con los 11 modelos (19_fig_completas.py): figuras 1-13 y S1-S9, PNG y PDF
    for f in glob.glob(os.path.join(R, 'informe', 'final_11', '*.*')):
        copiar(f, os.path.join(DST, 'figuras', 'informe_11_modelos', os.path.basename(f)))
    for f in glob.glob(os.path.join(R, 'informe', 'figuras', '*.*')):
        copiar(f, os.path.join(DST, 'figuras', 'fuente', os.path.basename(f)))
    for d in sorted(glob.glob(os.path.join(R, 'runs', '*'))):
        run = os.path.basename(d)
        if run.startswith('multitrain'):
            continue
        for f in DE_CORRIDA:
            p = os.path.join(d, f)
            if os.path.exists(p):
                copiar(p, os.path.join(DST, 'corridas', run, f))
        if run in PESOS and os.path.exists(os.path.join(d, 'weights', 'best.pt')):
            copiar(os.path.join(d, 'weights', 'best.pt'), os.path.join(DST, 'corridas', run, 'best.pt'))
        # ONNX listo para la app: fp32, NMS en el grafo (exportado por 12_onnx_app.py)
        onnx = os.path.join(R, 'despliegue', f'{run}_fp32.onnx')
        if run in PESOS and os.path.exists(onnx):
            copiar(onnx, os.path.join(DST, 'corridas', run, f'{run}_fp32.onnx'))
    n = sum(len(fs) for _, _, fs in os.walk(DST))
    mb = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(DST) for f in fs) / 2 ** 20
    print(f'{n} archivos, {mb:.1f} MB en {DST}')


if __name__ == '__main__':
    main()
