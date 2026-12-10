# Modelo B (`gulupa_lesiones.onnx`): segmentación de fruto y lesiones

## 1. Descripción general

- **Versión:** GulupaScan v2 (app 0.4.0). Reemplaza al modelo de la 0.3.0, que se entrenó con pseudoetiquetas automáticas (PatchCore + SAM).
- **Rol en la cadena:** etapa B. Recibe el recorte del fruto con el fondo en gris `RGB(114, 114, 114)` y segmenta el fruto y sus lesiones. Si el Modelo A no encuentra el fruto, analiza la foto completa (plan B, ver sección 4).
- **Arquitectura:** YOLO26n-seg, 2,7 millones de parámetros, entrada de 640 px.
- **Entrenamiento:** 883 fotos con polígonos dibujados a mano (Roboflow «GulupaScan v2»), partición 690 / 84 / 109 sin el mismo fruto en dos particiones. Código y registros en [`entrenamiento/`](../entrenamiento/README.md) (corrida `E1_yolo26n_640`).
- **Exportación:** ONNX opset 17, fp32, **NMS dentro del grafo** (`nms=True`, confianza mínima 0,001, IoU 0,7). Tamaño 10,7 MB. El `sha256` está en `app/src/main/assets/metadata_lesiones.json`.

## 2. Tensores

| Tensor | Nombre | Forma | Tipo | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| Entrada | `images` | `[1, 3, 640, 640]` | float32 | RGB / 255, letterbox centrado con relleno 114 |
| Salida 0 | `output0` | `[1, 300, 38]` | float32 | Hasta 300 detecciones `[x1, y1, x2, y2, confianza, clase, coef_0 … coef_31]`; las filas sobrantes traen confianza 0 |
| Salida 1 | `output1` | `[1, 32, 160, 160]` | float32 | 32 prototipos de máscara |

### Clases

| ID | Clave | Nombre | Agente causal | Color en la app |
| :---: | :--- | :--- | :--- | :--- |
| 0 | `fruit` | Fruto | *Passiflora edulis* Sims | Verde |
| 1 | `anthracnose` | Antracnosis | *Colletotrichum gloeosporioides* | Morado `#8E24AA` |
| 2 | `oil_spot` | Mancha de aceite (bacteriosis) | *Xanthomonas axonopodis* pv. *passiflorae* | Naranja `#FB8C00` |
| 3 | `scab` | Sarna (roña) | *Cladosporium cladosporioides* | Rojo `#E53935` |

El orden cambió respecto a la versión 0.3.0 (1 sarna, 2 antracnosis, 3 mancha de aceite). `OnnxAnalyzer.kt` y `GulupaAnalyzer.swift` ya usan el orden nuevo.

## 3. Severidad

Severidad (%) = 100 × área(lesiones ∩ fruto) / área(fruto ∪ lesiones). Por debajo de 0,5 % el fruto se considera sano. La escala de grados 1–10 y el modo Ultra 2×2 no cambian.

## 4. Desempeño (partición de prueba, 109 fotos)

Medido en Python con la réplica exacta de la cadena de la app (`entrenamiento/codigo/12_onnx_app.py`).

| Configuración | mAP50-95 lesiones | mIoU lesiones | IoU fruto | Severidad MAE (pp) | CCC | κ ponderado |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Este modelo solo (fp32) | 0,311 | 0,579 | 0,992 | 5,32 | 0,885 | 0,856 |
| **Cadena de la app 0.4.0** (Modelo A + este + plan B) | **0,319** | **0,581** | 0,963 | **5,15** | **0,892** | **0,863** |
| Cadena de la app 0.3.0 (modelo anterior) | 0,044 | 0,195 | 0,589 | 16,32 | 0,143 | 0,100 |

Por tipo de lesión, en la cadena de la app (Dice de píxeles): sarna 0,88; mancha de aceite 0,78; antracnosis 0,49. La antracnosis es la más difícil: el 25 % de los píxeles de mancha de aceite se predicen como antracnosis.

**Plan B.** El Modelo A no encuentra el fruto en 28 de las 109 fotos de prueba, porque estas ya vienen recortadas sobre gris. En esos casos el Modelo B analiza la foto completa, y el resultado se acepta solo si este detecta el fruto con confianza ≥ 0,5.

## 5. Paridad con PyTorch y elección de formato

| | ONNX fp32 (en la app) | ONNX int8 dinámico |
| :--- | :---: | :---: |
| Tamaño | 10,7 MB | 3,2 MB |
| IoU medio de máscaras frente a PyTorch | 0,983 | 0,933 |
| Diferencia media de severidad | 0,36 pp | 1,26 pp |
| Severidad CCC en prueba | 0,885 | 0,873 |

Exportar sin NMS (`nms=False`, cabeza uno a uno de YOLO26) daba la misma forma de salida pero peor desempeño (mAP50-95 de lesiones 0,283; CCC 0,810), por eso se descartó.

## 6. Tiempos en los emuladores de Android e iOS

| Plataforma | Medición | Modelo A | Modelo B | Total por foto |
| :--- | :--- | :---: | :---: | :---: |
| Android, emulador de Pixel 8 (109 fotos de prueba, mediana) | Prueba instrumentada `BenchmarkInstrumentedTest` | 78–97 ms | 142–158 ms | 285–318 ms |
| Android, emulador de Pixel 8 (5 fotos completas) | Prueba instrumentada, modelos cargados | 82–101 ms | 101–109 ms | 280–353 ms |
| iOS, simulador de iPhone 18 Pro (5 fotos completas) | Tiempos de «Detalles técnicos» | 290–403 ms | 173–285 ms | 475–669 ms (solo modelos) |

Los emuladores corren en la CPU del computador (Intel i9-11900 en Android; Mac en iOS): la severidad es la de un teléfono, pero los tiempos no. Con las 5 fotos completas, Android e iOS difieren en 0,3 pp como máximo.

## 7. Ajuste de hiperparámetros y semillas

El ajuste evolutivo de Ultralytics (30 variantes de 30 épocas sobre la validación) no mejoró el modelo: reentrenado 150 épocas, el ajustado (T2) quedó por debajo de este (E1) en todas las métricas. Media ± desviación de tres semillas en prueba:

| | E1 (en la app) | T2 (ajustado) |
| :--- | :---: | :---: |
| mAP50-95 lesiones | 0,312 ± 0,010 | 0,291 ± 0,023 |
| Severidad MAE (pp) | 5,47 ± 0,21 | 6,17 ± 0,69 |
| Severidad CCC | 0,867 ± 0,015 | 0,825 ± 0,042 |
| κ ponderado | 0,863 ± 0,010 | 0,789 ± 0,020 |

La app usa E1 con semilla 0, que además es la mejor de sus tres semillas (CCC 0,884). El ONNX de T2 está en `entrenamiento/corridas/T2_yolo26n_640_tuned/` solo como referencia.
