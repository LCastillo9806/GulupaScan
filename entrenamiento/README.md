# Entrenamiento y evaluación de los modelos (GulupaScan v2)

Código, resultados y figuras con los que se entrenaron, compararon y exportaron los modelos de segmentación de daños epidérmicos de gulupa (antracnosis, mancha de aceite y sarna) que usa la app desde la versión 0.4.0.

## Resumen

- **Datos:** export Roboflow «GulupaScan v2», 883 fotos con el fondo reemplazado por gris (114, 114, 114) y polígonos dibujados a mano. Clases: 0 fruto, 1 antracnosis, 2 mancha de aceite, 3 sarna. Partición 690 / 84 / 109 (entrenamiento / validación / prueba), sin fotos del mismo fruto en dos particiones (`00b_deduplicar.py`).
- **Modelos comparados (11):** en la ronda 1, YOLOv8, YOLO11 y YOLO26 de segmentación en tamaños n y s a 640 px, y una cadena de dos etapas (fruto con YOLO26n y lesiones con YOLO26s a 1024 px). En la ronda 2, la cadena de dos etapas con YOLO11s, Mask R-CNN R50-FPN v2 y dos modelos semánticos a 1024 px, U-Net ResNet34 y SegFormer-B2 (sección «Ronda 2»).
- **Modelo elegido para la app:** YOLO26n-seg a 640 px (`corridas/E1_yolo26n_640`). En la prueba igualó a la cadena de dos etapas sin diferencias significativas (bootstrap pareado, p ≥ 0,08). Es 10 veces más rápido en CPU y pesa 5 veces menos.
- **Severidad:** 100 × área de lesiones dentro del fruto / área del fruto. Se compara con la anotada mediante error absoluto medio (MAE), concordancia de Lin (CCC) y kappa con ponderación cuadrática sobre cinco grados de severidad (0, ≤ 5, ≤ 25, ≤ 50 y > 50 %). No es la escala 1–10 que muestra la app.

| Prueba (109 fotos) | mAP50-95 lesiones | mIoU lesiones | Severidad MAE (pp) | CCC | κ ponderado | CPU ONNX |
|---|---|---|---|---|---|---|
| YOLO26n-seg 640 (PyTorch) | 0,312 | 0,581 | 5,27 | 0,884 | 0,860 | 60 ms |
| Cadena de dos etapas | 0,308 | 0,511 | 4,65 | 0,898 | 0,880 | 614 ms |
| Cadena de la app v0.4.0 (ONNX fp32) | 0,319 | 0,581 | 5,15 | 0,892 | 0,863 | 243 ms* |
| Cadena de la app v0.3.0 (modelo anterior) | 0,044 | 0,195 | 16,32 | 0,143 | 0,100 | 184 ms* |

\* Latencia de la cadena completa de la app en la CPU del PC (localizador de fruto + recorte + modelo de lesiones), medida con `12_onnx_app.py`.

## Ronda 2: Mask R-CNN, modelos semánticos y dos etapas con YOLO11s

Entrenados el 10 de diciembre de 2026 con `codigo/ronda2.sh` y evaluados con el mismo evaluador sobre las mismas 109 fotos. Ninguno supera a YOLO26n en severidad: la app no cambia de modelo. Informe completo: [`docs/informe/INFORME_ronda2_11_modelos.md`](../docs/informe/INFORME_ronda2_11_modelos.md) (también en PDF).

| Prueba (109 fotos) | mAP50-95 lesiones | mIoU lesiones | Severidad MAE (pp) | CCC | κ ponderado | GPU RTX 3060 |
|---|---|---|---|---|---|---|
| YOLO26n-seg 640 (app, referencia) | 0,312 | 0,581 | 5,27 | 0,884 | 0,860 | 27 ms |
| Mask R-CNN R50-FPN v2 | 0,322 | 0,535 | 8,03 | 0,756 | 0,783 | 364 ms |
| Dos etapas YOLO26n → YOLO11s | 0,300 | 0,509 | 5,86 | 0,843 | 0,788 | 120 ms |
| U-Net ResNet34 semántico, 1024 px | 0,254 | 0,577 | 6,43 | 0,848 | 0,888 | 101 ms |
| SegFormer-B2 semántico, 1024 px | 0,245 | 0,492 | 7,03 | 0,843 | 0,854 | 379 ms |

- Bootstrap pareado frente a YOLO26n (`resultados/prueba_pareada_ronda2.json`): Mask R-CNN es peor en MAE (p = 0,038) y CCC (p = 0,040); U-Net y SegFormer, peores en mAP (p ≤ 0,01). Ningún modelo nuevo es mejor en ninguna métrica.
- U-Net confunde mucho menos la mancha de aceite con antracnosis (8 % de los píxeles, frente a 25 % de YOLO26n y 50 % de Mask R-CNN), pero es peor en roña. El modelo híbrido (YOLO para roña y U-Net para el resto) se descartó: no mejora la severidad de forma significativa.
- Todas las métricas de todos los modelos y variantes: `resultados/tabla_todos_resumen.csv` y `tabla_todos_modelos.csv` (`codigo/17_tabla_todos.py`). Figuras R1–R6: `figuras/ronda2/` (`codigo/18_fig_ronda2.py`). Las 22 figuras del informe con su numeración final (principales 1–13 y suplementarias S1–S9): `figuras/informe_11_modelos/` (`codigo/19_fig_completas.py`).
- Los pesos de la ronda 2 (100–184 MB cada uno) no se suben; `ronda2.sh` los regenera en unas 6 h. Cierre el emulador de Android antes de entrenar: ocupa memoria virtual y colgó a Mask R-CNN una vez.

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
| `05_fig_resultados.py`, `07_fig_pipeline.py`, `10_fig_conteos.py`, `estilo.py` | Figuras y tablas del informe (Figuras 1–7 y S1–S6) |
| `02_maskrcnn.py`, `08_semantico.py`, `ronda2.sh` | Ronda 2: Mask R-CNN y modelos semánticos (U-Net, SegFormer), en serie; reanudan desde `last.pth` si se cortan |
| `17_tabla_todos.py` | Reúne todas las evaluaciones en `resultados/tabla_todos_*.csv` |
| `18_fig_ronda2.py` | Figuras R1–R6 de la comparación de los 11 modelos y prueba pareada frente a YOLO26n |
| `19_fig_completas.py` | Figuras nuevas del informe de los 11 modelos (estrategias, cadena del teléfono, curvas PR, sensibilidad por tamaño, severidad de los 11, diagnóstico del fruto, mapa de métricas, semillas) y numeración final 1–13 y S1–S9 |
| `15_fig_movil.py` | Figura 9: la app en el emulador (a partir de `resultados/movil/`) |
| `16_fig_dispositivos.py` | Figura 11: Android frente a iOS con las cinco fotos completas |
| `06_eficiencia.py` | Parámetros, GFLOPs, tamaño y latencia ONNX en CPU |
| `11_tuning.py` | Ajuste evolutivo de hiperparámetros de YOLO26n-seg sobre validación |
| `12_onnx_app.py` | Exporta a ONNX y evalúa los modelos tal como corren en la app (réplica en Python de `OnnxAnalyzer.kt`) |
| `13_assets_app.py` | Instala el modelo en la app Android e iOS y regenera `ModeloInfo.kt` y `ModeloInfo.swift` con sus métricas |
| `14_publicar_repo.py` | Copia esta carpeta a un repositorio |
| `monitor.ps1` | Ventana de PowerShell con el avance del entrenamiento o del ajuste |
| `auto_eval.sh`, `despues_cola.sh`, `despues_mr.sh`, `despues_tune.sh` | Orquestación en el PC de entrenamiento: evaluar cada corrida al terminar y encadenar tareas |

Entorno: Python 3.12, Ultralytics 8.4.193, PyTorch 2.11 + CUDA 12.8, ONNX Runtime; GPU RTX 3060 de 12 GB.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `codigo/` | Scripts |
| `corridas/<run>/` | `args.yaml`, `results.csv` por época, curvas finales; `best.pt` del modelo desplegado (Git LFS) |
| `resultados/` | Tablas CSV, evaluaciones JSON por modelo, paridad ONNX, `sin_nms/` (exportación descartada), `movil/` (emulador) |
| `figuras/` | Figuras del informe con su numeración final (Figura1–11, FiguraS1–S6) |
| `figuras/fuente/` | Las mismas figuras tal como las escriben los scripts, en PNG y PDF vectorial, con sus nombres de trabajo |
| `figuras/ronda2/` | Figuras R1–R6 de la comparación de los 11 modelos (PNG y PDF) |
| `figuras/informe_11_modelos/` | Las 22 figuras del informe de los 11 modelos con su numeración final: principales 1–13 y suplementarias S1–S9 (PNG, y PDF vectorial de las generadas por código) |
| `resultados/regs/` | Registros por imagen (`.pkl`) de cada evaluación: permiten regenerar las figuras sin volver a evaluar |

Los datos (fotos y anotaciones, unos 830 MB entre el export de Roboflow y los conjuntos derivados) no se incluyen:
están en el proyecto de Roboflow (versión 2) y `00_preparar.py` regenera los derivados.

## Qué no hace falta

Todo el proceso está en el repositorio, pero no todo se necesita para usar o reproducir el modelo de la app:

| Archivo o carpeta | Por qué no hace falta |
|---|---|
| `codigo/02_maskrcnn.py`, `codigo/08_semantico.py`, `codigo/ronda2.sh` | Ronda 2 (Mask R-CNN, U-Net, SegFormer): referencias de la comparación; ninguno se usa en la app |
| `codigo/PENDIENTES_ronda2.md`, `codigo/PENDIENTE_TUNING.md` | Notas de trabajo internas con el plan de la ronda 2 y del ajuste, conservadas como registro |
| `codigo/09_cls.py` | Clasificador de fruto completo; el informe usa el daño dominante de la segmentación |
| `codigo/04_fig_dataset.py` | Primera versión de la Figura 1; la reemplazó `10_fig_conteos.py` |
| `codigo/auto_eval.sh`, `despues_*.sh`, `monitor.ps1` | Solo sirven en el PC de entrenamiento, para encadenar y vigilar la cola |
| `corridas/T2_yolo26n_640_tuned/` | Modelo ajustado: quedó por debajo de E1 y no se usa en la app (se guarda para la Tabla 8) |
| `corridas/*_s1/`, `*_s2/` | Semillas extra de E1 y T2: solo miden la variación entre entrenamientos |
| `corridas/E2B_yolo11s_lesiones_1024/` | Variante YOLO11s de la etapa B, probada en la ronda 2 y descartada |
| `corridas/E1_maskrcnn_r50/`, `corridas/E4_*/` | Curvas por época (`historial.json`) de los modelos de la ronda 2; sin pesos |
| `figuras/ronda2/` | Comparación de los 11 modelos; no hace falta para usar la app |
| `figuras/informe_11_modelos/` | Copia numerada de las figuras para el informe; no hace falta para usar la app ni para entrenar |
| `resultados/sin_nms/` | Exportación ONNX sin NMS (cabeza uno a uno), descartada |
| `figuras/fuente/` | Copias de trabajo de las figuras; las del informe están en `figuras/` |
| `resultados/regs/` | Solo para regenerar figuras; las cifras ya están en los JSON y CSV |

Para usar el modelo basta `corridas/E1_yolo26n_640/` (`best.pt` y `E1_yolo26n_640_fp32.onnx`).
