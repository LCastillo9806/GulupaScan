#!/bin/bash
# Ronda 2: Mask R-CNN -> SegFormer -> U-Net, en serie. Cada uno reanuda desde last.pth si se corta.
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
echo "$(date '+%F %T') INICIO E1_maskrcnn_r50" >> cola.log
$PY 02_maskrcnn.py 24 >> logs/E1_maskrcnn_r50.log 2>&1
echo "$(date '+%F %T') FIN E1_maskrcnn_r50 (rc=$?)" >> cola.log
for a in segformer_b2 unet_r34; do
  echo "$(date '+%F %T') INICIO E4_${a}_1024" >> cola.log
  $PY 08_semantico.py $a 80 1024 >> logs/E4_${a}_1024.log 2>&1
  echo "$(date '+%F %T') FIN E4_${a}_1024 (rc=$?)" >> cola.log
done
echo "$(date '+%F %T') TODO TERMINADO" >> cola.log
