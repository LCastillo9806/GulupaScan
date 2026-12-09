#!/bin/bash
# Cola de entrenamientos. Cada línea: modelo dataset imgsz nombre epocas batch
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
while read -r m d s n e b; do
  [ -z "$m" ] && continue; [[ "$m" == \#* ]] && continue
  [ -f runs/$n/fin.json ] && continue
  echo "$(date '+%F %T') INICIO $n" >> cola.log
  $PY 01_entrenar.py $m $d $s $n $e $b >> logs/$n.log 2>&1
  echo "$(date '+%F %T') FIN $n (rc=$?)" >> cola.log
done < cola.txt
echo "$(date '+%F %T') COLA TERMINADA" >> cola.log
