#!/bin/bash
cd /c/Users/lab22/gulupa_v2
until grep -q "COLA TERMINADA" cola.log; do sleep 60; done
echo "$(date '+%F %T') INICIO E1_maskrcnn_r50" >> cola.log
/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe 02_maskrcnn.py 24 > logs/E1_maskrcnn_r50.log 2>&1
echo "$(date '+%F %T') FIN E1_maskrcnn_r50 (rc=$?)" >> cola.log
