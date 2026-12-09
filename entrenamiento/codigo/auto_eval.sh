#!/bin/bash
# Evalúa cada run en cuanto aparece su FIN en cola.log
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
hecho() { grep -qx "$1" auto_eval.hecho 2>/dev/null; }
marca() { echo "$1" >> auto_eval.hecho; }
touch auto_eval.hecho
while true; do
  for n in $(grep -oE "FIN [^ ]+ \(rc=0\)" cola.log | awk '{print $2}'); do
    case $n in
      E1_*|E4_*)
        if ! hecho $n; then
          $PY 03_evaluar.py test $n >> logs/auto_eval.log 2>&1
          [[ $n == E1_yolo* ]] && $PY 06_eficiencia.py $n >> logs/auto_eval.log 2>&1
          marca $n; echo "$(date '+%F %T') EVALUADO $n" >> cola.log
        fi;;
    esac
  done
  for b in E2B_yolo26s_lesiones_1024 E2B_yolo11s_lesiones_1024; do
    c="E2_E2A_yolo26n_fruto+$b"
    if grep -q "FIN E2A_yolo26n_fruto (rc=0)" cola.log && grep -q "FIN $b (rc=0)" cola.log && ! hecho "$c"; then
      $PY 03_evaluar.py test "$c" >> logs/auto_eval.log 2>&1
      $PY 06_eficiencia.py "$c" >> logs/auto_eval.log 2>&1
      marca "$c"; echo "$(date '+%F %T') EVALUADO $c" >> cola.log
    fi
  done
  if grep -q "TODO TERMINADO" cola.log && hecho E4_unet_r34_1024; then break; fi
  sleep 60
done
echo "$(date '+%F %T') EVALUACION AUTOMATICA TERMINADA" >> cola.log
