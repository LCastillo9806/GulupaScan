#!/bin/bash
# Espera a que termine el ajuste (T1, 30 variantes) y entrena el modelo final con los mejores hiperparámetros.
# Luego lo evalúa en prueba, lo exporta como lo usa la app y repite semillas para medir la variación.
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
HYP=runs/T1_yolo26n_tune/best_hyperparameters.yaml
log() { echo "$(date '+%F %T') $*" >> cola.log; }

until grep -q "30/30 iterations complete" $HYP 2>/dev/null; do
  sleep 120
done
sleep 60  # deja que Ultralytics cierre el ajuste
log "TUNING TERMINADO: $(head -3 $HYP | tail -1)"

entrenar() {  # nombre semilla [hyp]
  log "INICIO $1"
  $PY 01_entrenar.py yolo26n-seg.pt multi 640 $1 150 16 $2 $3 >> logs/$1.log 2>&1
  log "FIN $1 (rc=$?)"
}

entrenar T2_yolo26n_640_tuned 0 $HYP
$PY 03_evaluar.py test T2_yolo26n_640_tuned >> logs/eval_T2.log 2>&1; log "EVALUADO T2_yolo26n_640_tuned"
$PY -u 12_onnx_app.py T2_yolo26n_640_tuned > logs/onnx_app_T2.log 2>&1; log "ONNX APP T2_yolo26n_640_tuned"

# variación entre semillas: modelo ajustado y modelo base E1 (batch 8, como E1)
entrenar T2_yolo26n_640_tuned_s1 1 $HYP
entrenar T2_yolo26n_640_tuned_s2 2 $HYP
log "INICIO E1_yolo26n_640_s1"; $PY 01_entrenar.py yolo26n-seg.pt multi 640 E1_yolo26n_640_s1 150 8 1 >> logs/E1_yolo26n_640_s1.log 2>&1; log "FIN E1_yolo26n_640_s1 (rc=$?)"
log "INICIO E1_yolo26n_640_s2"; $PY 01_entrenar.py yolo26n-seg.pt multi 640 E1_yolo26n_640_s2 150 8 2 >> logs/E1_yolo26n_640_s2.log 2>&1; log "FIN E1_yolo26n_640_s2 (rc=$?)"
$PY 03_evaluar.py test T2_yolo26n_640_tuned_s1 T2_yolo26n_640_tuned_s2 E1_yolo26n_640_s1 E1_yolo26n_640_s2 >> logs/eval_semillas.log 2>&1
log "SEMILLAS EVALUADAS"
