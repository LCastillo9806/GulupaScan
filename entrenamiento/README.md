# Entrenamiento y evaluación de los modelos (GulupaScan v2)

Código, resultados y figuras con los que se entrenaron, compararon y exportaron los modelos de segmentación de daños epidérmicos de gulupa (antracnosis, mancha de aceite y sarna) que usa la app desde la versión 0.4.0.

## Resumen

- **Datos:** export Roboflow «GulupaScan v2», 883 fotos con el fondo reemplazado por gris (114, 114, 114) y polígonos dibujados a mano. Clases: 0 fruto, 1 antracnosis, 2 mancha de aceite, 3 sarna. Partición 690 / 84 / 109 (entrenamiento / validación / prueba), sin fotos del mismo fruto en dos particiones (`00b_deduplicar.py`).
- **Modelos comparados:** YOLOv8, YOLO11 y YOLO26 de segmentación en tamaños n y s a 640 px, y una cadena de dos etapas (fruto con YOLO26n y lesiones con YOLO26s a 1024 px).
- **Modelo elegido para la app:** YOLO26n-seg a 640 px (`corridas/E1_yolo26n_640`). En la prueba igualó a la cadena de dos etapas sin diferencias significativas (bootstrap pareado, p ≥ 0,08). Es 10 veces más rápido en CPU y pesa 5 veces menos.
- **Severidad:** 100 × área de lesiones dentro del fruto / área del fruto. Se compara con la anotada mediante error absoluto medio (MAE), concordancia de Lin (CCC) y kappa con ponderación cuadrática sobre cinco grados de severidad (0, ≤ 5, ≤ 25, ≤ 50 y > 50 %). No es la escala 1–10 que muestra la app.

| Prueba (109 fotos) | mAP50-95 lesiones | mIoU lesiones | Severidad MAE (pp) | CCC | κ ponderado | CPU ONNX |
|---|---|---|---|---|---|---|
| YOLO26n-seg 640 (PyTorch) | 0,312 | 0,581 | 5,27 | 0,884 | 0,860 | 60 ms |
| Cadena de dos etapas | 0,308 | 0,511 | 4,65 | 0,898 | 0,880 | 614 ms |
| Cadena de la app v0.4.0 (ONNX fp32) | 0,319 | 0,581 | 5,15 | 0,892 | 0,863 | 243 ms* |
| Cadena de la app v0.3.0 (modelo anterior) | 0,044 | 0,195 | 16,32 | 0,143 | 0,100 | 184 ms* |

\* Latencia de la cadena completa de la app en la CPU del PC (localizador de fruto + recorte + modelo de lesiones), medida con `12_onnx_app.py`.

## Modelos ONNX listos para usar

Los dos en fp32, con la NMS dentro del grafo (`nms=True, conf=0.001, iou=0.7`, opset 17, entrada 640 × 640). La app los lee sin cambios.

| Archivo | Qué es | CCC severidad (prueba) | En la app |
|---|---|---|---|
| `corridas/E1_yolo26n_640/E1_yolo26n_640_fp32.onnx` | YOLO26n-seg con los hiperparámetros por defecto | 0,884 | **Sí**: es `gulupa_lesiones.onnx` (sha256 `afc250a6…`) |
| `corridas/T2_yolo26n_640_tuned/T2_yolo26n_640_tuned_fp32.onnx` | YOLO26n-seg reentrenado con los hiperparámetros del ajuste (`corridas/T1_yolo26n_tune/best_hyperparameters.yaml`) | 0,789 | No: rindió menos en validación y en prueba |

El ajuste evolutivo (30 variantes de 30 épocas) eligió hiperparámetros que rinden en corridas cortas pero no en el entrenamiento completo de 150 épocas. Cada corrida junto a su ONNX incluye `best.pt`, `args.yaml` y `results.csv`. Las carpetas `_s1` y `_s2` son las mismas configuraciones con otras semillas; miden la variación del entrenamiento.

**Semillas (3 por modelo, partición de prueba, media ± desviación; `resultados/semillas_E1_T2.json`):**

| | E1 sin ajustar | T2 ajustado |
|---|---|---|
| mAP50-95 lesiones | 0,312 ± 0,010 | 0,291 ± 0,023 |
| Severidad MAE (pp) | 5,47 ± 0,21 | 6,17 ± 0,69 |
| Severidad CCC | 0,867 ± 0,015 | 0,825 ± 0,042 |
| κ ponderado | 0,863 ± 0,010 | 0,789 ± 0,020 |

La app usa E1 con semilla 0, que es la mejor de sus tres en severidad (CCC 0,884).

## Exportación para la app

La app lee la salida «de extremo a extremo» `[1, 300, 38]` + prototipos `[1, 32, 160, 160]`. YOLO26 la produce de dos maneras, y no rinden igual:

| Exportación ONNX | mAP50-95 lesiones | Severidad CCC | Paridad con PyTorch (IoU) |
|---|---|---|---|
| `nms=False`: cabeza uno a uno | 0,283 | 0,810 | 0,87 |
| **`nms=True`: cabeza uno a muchos + NMS en el grafo** | **0,311** | **0,885** | **0,98** |

Se usa `nms=True, conf=0.001, iou=0.7` en fp32. La cuantización int8 dinámica reduce el archivo de 10,7 a 3,2 MB. A cambio, baja la paridad (IoU 0,93; diferencia media de severidad de 1,3 pp frente a 0,4 pp) y en CPU x86 resultó más lenta.

**Plan B de la app:** el localizador de fruto heredado de la v0.3.0 no encuentra el fruto en 28 de las 109 fotos de prueba (ya recortadas sobre gris). En esos casos el modelo de lesiones analiza la foto completa, y el resultado se acepta solo si ese modelo detecta el fruto con confianza ≥ 0,5.

## Emulador (Pixel 8, Android 17, x86_64, 8 GB)

`resultados/movil/` guarda la salida de `BenchmarkInstrumentedTest` (app/src/androidTest) sobre las 109 fotos de prueba en las tres resoluciones de la app. Los tiempos son de emulador en un PC (Intel i9-11900); no equivalen a los de un teléfono.

## Scripts (`codigo/`)

Orden de ejecución. Las rutas absolutas apuntan al PC de entrenamiento (`C:\Users\lab22\...`); ajústelas al clonar.

| Script | Qué hace |
|---|---|
| `00_preparar.py` | Prepara los conjuntos derivados del export de Roboflow (multiclase, solo fruto, solo lesiones) |
| `00b_deduplicar.py` | Agrupa fotos en ráfaga del mismo fruto y lleva a entrenamiento los grupos que cruzaban particiones |
| `00c_corregir.py` | Elimina dos polígonos claramente erróneos (documentados en `resultados/correcciones_anotacion.csv`) |
| `01_entrenar.py`, `cola.sh`, `cola.txt` | Entrena cada configuración de `cola.txt` con hiperparámetros comunes; reanuda desde `last.pt` si se corta |
| `03_evaluar.py`, `metricas.py` | Evaluador único (AP como pycocotools, IoU/Dice de píxeles, severidad, intervalos bootstrap) |
| `05_fig_resultados.py`, `07_fig_pipeline.py`, `10_fig_conteos.py`, `estilo.py` | Figuras y tablas del informe |
| `06_eficiencia.py` | Parámetros, GFLOPs, tamaño y latencia ONNX en CPU |
| `11_tuning.py` | Ajuste evolutivo de hiperparámetros de YOLO26n-seg sobre validación |
| `12_onnx_app.py` | Exporta a ONNX y evalúa los modelos tal como corren en la app (réplica en Python de `OnnxAnalyzer.kt`) |
| `13_assets_app.py` | Instala el modelo en la app Android e iOS y regenera `ModeloInfo.kt` con sus métricas |
| `14_publicar_repo.py` | Copia esta carpeta a un repositorio |
| `monitor.ps1` | Ventana de PowerShell con el avance del entrenamiento o del ajuste |
| `02_maskrcnn.py`, `08_semantico.py`, `09_cls.py`, `04_fig_dataset.py` | Experimentos que no entraron en el informe final (se conservan como referencia) |

Entorno: Python 3.12, Ultralytics 8.4.193, PyTorch 2.11 + CUDA 12.8, ONNX Runtime; GPU RTX 3060 de 12 GB.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `codigo/` | Scripts |
| `corridas/<run>/` | `args.yaml`, `results.csv` por época, curvas finales; `best.pt` del modelo desplegado (Git LFS) |
| `resultados/` | Tablas CSV, evaluaciones JSON por modelo, paridad ONNX, `sin_nms/` (exportación descartada), `movil/` (emulador) |
| `figuras/` | Figuras principales (Figura1–7) y suplementarias (FiguraS1–S6) del informe |

Los datos (fotos y anotaciones) no se incluyen: están en el proyecto de Roboflow.
