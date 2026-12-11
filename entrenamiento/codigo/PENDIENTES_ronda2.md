# GulupaScan v2: modelos aplazados para la ronda 2 (uso interno)

Documento interno. **No forma parte del informe de la primera ronda.**
Fecha: 2026-12-09.

> **Estado (2026-12-11): ronda 2 terminada.** Los cuatro modelos se entrenaron con `ronda2.sh` y se evaluaron en prueba. Resultados: `resultados/tabla_todos_resumen.csv`, figuras R1–R6 de `18_fig_ronda2.py` y el informe `docs/informe/INFORME_ronda2_11_modelos.md` de los repositorios. Ninguno supera a YOLO26n en severidad; el híbrido se descarta. Lo que sigue abajo es el plan original, conservado como registro.

## Por qué se aplazaron

El PC se reinició el 2026-12-09 hacia las 00:32 y cortó la cola de entrenamiento. Como había poco tiempo, el alcance de la primera ronda se redujo a:

- los 6 modelos de una etapa: YOLO26n/s, YOLO11n/s y YOLOv8n/s, a 640 px;
- la cadena de dos etapas con YOLO26: YOLO26n para el fruto y YOLO26s a 1024 px para las lesiones;
- el clasificador YOLO26s-cls.

La comparación final de la primera ronda es entre 3 modelos, todos YOLO26: YOLO26n de una etapa, YOLO26s de una etapa y la cadena de dos etapas.

## Modelos que quedan pendientes

| Modelo | Para qué sirve en la comparación | Estado | Tiempo estimado (RTX 3060, sin otra tarea en la GPU) |
|---|---|---|---|
| Dos etapas con YOLO11s a 1024 px (`E2B_yolo11s_lesiones_1024`) | Probar si la cadena mejora también con otra arquitectura. Reutiliza el modelo de fruto `E2A_yolo26n_fruto`, que ya está entrenado. | No empezó | ~2 h |
| Mask R-CNN R50-FPN v2 (`E1_maskrcnn_r50`) | Referencia clásica de dos fases fuera de la familia YOLO, que los revisores suelen pedir. | Solo hubo una prueba de 1 época (con la GPU compartida tardó ~14 min por época) | ~3–4 h con 24 épocas |
| SegFormer-B2 semántico a 1024 px (`E4_segformer_b2_1024`) | Clasifica cada píxel: fondo, sano, antracnosis, mancha de aceite o roña. Debería servir para las lesiones grandes y amorfas y para la confusión entre antracnosis y mancha de aceite. | El script está escrito pero nunca se ejecutó completo | ~2–3 h |
| U-Net con ResNet34 semántico a 1024 px (`E4_unet_r34_1024`) | La misma idea que SegFormer con una arquitectura más liviana, más fácil de exportar a ONNX para Android. | El script está escrito pero nunca se ejecutó completo | ~1,5–2 h |

## Cómo reentrenarlos

Todo se corre desde `C:\Users\lab22\gulupa_v2` con el Python que tiene la GPU:

```bash
cd /c/Users/lab22/gulupa_v2
PY=/c/Users/lab22/rosas_dataset/.venv/Scripts/python.exe
```

### 1. Dos etapas con YOLO11s

```bash
$PY 01_entrenar.py yolo11s-seg.pt lesiones 1024 E2B_yolo11s_lesiones_1024 150 4
$PY 03_evaluar.py test "E2_E2A_yolo26n_fruto+E2B_yolo11s_lesiones_1024"
$PY 06_eficiencia.py   "E2_E2A_yolo26n_fruto+E2B_yolo11s_lesiones_1024"
```

`01_entrenar.py` reanuda solo desde `weights/last.pt` si el entrenamiento se corta.

### 2. Mask R-CNN

```bash
$PY 02_maskrcnn.py 24          # la salida queda en runs/E1_maskrcnn_r50 (otro nombre: variable de entorno MR_NOMBRE)
$PY 03_evaluar.py test E1_maskrcnn_r50
```

- Esta prueba **no se puede reanudar**: si se corta, empieza de cero. Antes de una corrida larga conviene añadir un guardado por época con su reanudación.
- No hay que correrla junto con otro entrenamiento. Compartiendo la GPU, cada época pasó de unos minutos a ~14 min y además frenó a YOLO.

### 3. Modelos semánticos

```bash
$PY 08_semantico.py segformer_b2 80 1024
$PY 08_semantico.py unet_r34     80 1024
$PY 03_evaluar.py test E4_segformer_b2_1024 E4_unet_r34_1024
```

- Ninguno de los dos se puede reanudar.
- **Antes de la corrida larga**, conviene probarlos con 2 épocas (`08_semantico.py unet_r34 2 1024`) y evaluar ese resultado. Así se confirma que todo el proceso funciona: el entrenamiento, el paso a componentes conexos y el evaluador. No se ha comprobado de punta a punta.
- La latencia y el tamaño en ONNX de estos modelos no salen de `06_eficiencia.py`, que solo cubre YOLO. Hay que medirlos aparte.

### 4. Todo en cola desatendida

Hay que añadir la línea de YOLO11s a `cola.txt` y lanzar los cuatro scripts en paralelo. Encadenan solos Mask R-CNN y los semánticos y evalúan cada modelo cuando termina.

```bash
echo "yolo11s-seg.pt lesiones 1024 E2B_yolo11s_lesiones_1024 150 4" >> cola.txt
nohup bash cola.sh & nohup bash despues_cola.sh & nohup bash despues_mr.sh & nohup bash auto_eval.sh &
```

- `cola.sh` se salta los modelos que ya tienen `runs/<nombre>/fin.json`.
- `despues_cola.sh` espera la línea "COLA TERMINADA" en `cola.log` y `despues_mr.sh` espera "FIN E1_maskrcnn_r50". Si esas líneas ya están en el log de la ronda 1, los scripts no esperan. Por eso, antes de lanzarlos, hay que renombrar `cola.log` a `cola_ronda1.log`.

### 5. Regenerar figuras con todos los modelos

```bash
$PY 05_fig_resultados.py <mejor> <segundo>
$PY 07_fig_pipeline.py   <mejor> <segundo>
```

## Ideas para la ronda 2 (de los hallazgos de la ronda 1)

- **Híbrido:** YOLO26 para la roña, que tiene lesiones pequeñas y bien definidas, y un modelo semántico para la antracnosis y la mancha de aceite, que son grandes y amorfas. Solo vale la pena si E4 supera a YOLO en esas dos clases.
- **Confusión entre antracnosis y mancha de aceite:** el 59 % de los píxeles de mancha de aceite se predicen como antracnosis. Hay que revisar con un fitopatólogo las imágenes donde aparecen las dos clases, unas 15 % de las imágenes de esas carpetas.
- **Carpeta "Sano" con lesiones anotadas:** tiene 49 lesiones (11 de antracnosis, 2 de mancha de aceite y 36 de roña). Hay que confirmar si son daños reales o errores de anotación. Detalle en `resultados/conteos_por_imagen.csv`.
- **Más datos de antracnosis en validación:** solo hay 10 frutos de antracnosis en val, lo que hace inestable elegir el mejor checkpoint para esa clase.
- **Varias semillas:** repetir los 3 mejores con semillas 1 y 2 para dar media ± desviación estándar en la publicación.
