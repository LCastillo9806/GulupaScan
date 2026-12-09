"""Copia a un repositorio de la app el código de entrenamiento y evaluación, los resultados y las figuras de gulupa_v2.

Uso:  python 14_publicar_repo.py <carpeta destino>
      python 14_publicar_repo.py C:\\Users\\lab22\\GulupaScan\\entrenamiento

No copia los datos (ds/, datos/), los pesos preentrenados, los registros de consola ni las imágenes de lote
de Ultralytics. De cada corrida copia la configuración, las curvas por época y las curvas finales; los pesos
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

CODIGO = sorted(glob.glob(os.path.join(R, '[0-9][0-9]*.py'))) + [os.path.join(R, f) for f in (
    'metricas.py', 'estilo.py', 'cola.sh', 'cola.txt', 'auto_eval.sh', 'monitor.ps1')]
DE_CORRIDA = ('args.yaml', 'results.csv', 'fin.json', 'results.png', 'MaskPR_curve.png', 'BoxPR_curve.png',
              'confusion_matrix_normalized.png', 'multitrain_results.json', 'tune_results.ndjson', 'tune_results.csv',
              'best_hyperparameters.yaml', 'tune_fitness.png', 'tune_scatter_plots.png')


def copiar(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main():
    for sub in ('resultados', 'figuras', 'corridas'):
        shutil.rmtree(os.path.join(DST, sub), ignore_errors=True)
    for f in CODIGO:
        if os.path.exists(f):
            copiar(f, os.path.join(DST, 'codigo', os.path.basename(f)))
    # resultados: tablas, evaluaciones, paridad ONNX y mediciones del emulador (sin los .pkl intermedios)
    for f in glob.glob(os.path.join(R, 'resultados', '**', '*'), recursive=True):
        if os.path.isfile(f) and not f.endswith('.pkl'):
            copiar(f, os.path.join(DST, 'resultados', os.path.relpath(f, os.path.join(R, 'resultados'))))
    for f in glob.glob(os.path.join(R, 'informe', 'final', '*.png')):
        copiar(f, os.path.join(DST, 'figuras', os.path.basename(f)))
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
