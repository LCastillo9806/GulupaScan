"""Ajuste de hiperparámetros de YOLO26n-seg (búsqueda evolutiva de Ultralytics) sobre la partición de VALIDACIÓN.

La partición de prueba no se toca: el modelo final se reentrena con los mejores hiperparámetros y se evalúa una sola vez.
Se puede reanudar si se corta: Ultralytics retoma desde runs/T1_yolo26n_tune/tune_results.csv.

uso: python 11_tuning.py [iteraciones] [epocas_por_iteracion]
"""
import os, sys
from ultralytics import YOLO

R = os.path.dirname(os.path.abspath(__file__))
it = int(sys.argv[1]) if len(sys.argv) > 1 else 30
ep = int(sys.argv[2]) if len(sys.argv) > 2 else 30

# espacio de búsqueda: optimización, pesos de pérdida y aumentos (sin geometría que no tenga sentido en un fruto)
ESPACIO = {
    'lr0': (1e-4, 2e-2), 'lrf': (0.01, 0.5), 'momentum': (0.8, 0.98, 0.3), 'weight_decay': (0.0, 0.001),
    'warmup_epochs': (0.0, 5.0), 'box': (3.0, 15.0), 'cls': (0.2, 3.0), 'dfl': (0.5, 3.0),
    'hsv_h': (0.0, 0.05), 'hsv_s': (0.0, 0.8), 'hsv_v': (0.0, 0.6), 'degrees': (0.0, 180.0),
    'translate': (0.0, 0.3), 'scale': (0.0, 0.6), 'fliplr': (0.0, 1.0), 'flipud': (0.0, 1.0),
    'mosaic': (0.0, 1.0), 'mixup': (0.0, 0.3), 'copy_paste': (0.0, 0.6),
}

if __name__ == '__main__':
    m = YOLO('yolo26n-seg.pt')
    m.tune(data=os.path.join(R, 'ds', 'multi', 'data.yaml'), imgsz=640, epochs=ep, iterations=it, batch=16,
           space=ESPACIO, optimizer='AdamW', cos_lr=True, close_mosaic=5, overlap_mask=False, workers=4,
           seed=0, deterministic=False, plots=False, save=False, val=True, verbose=False,
           project=os.path.join(R, 'runs'), name='T1_yolo26n_tune', exist_ok=True, resume=True)
