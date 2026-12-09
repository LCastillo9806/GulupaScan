#!/bin/bash
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
until grep -q "FIN E1_maskrcnn_r50" cola.log; do sleep 60; done
for a in segformer_b2 unet_r34; do
  echo "$(date '+%F %T') INICIO E4_${a}_1024" >> cola.log
  $PY 08_semantico.py $a 80 1024 > logs/E4_${a}_1024.log 2>&1
  echo "$(date '+%F %T') FIN E4_${a}_1024 (rc=$?)" >> cola.log
done
echo "$(date '+%F %T') TODO TERMINADO" >> cola.log
