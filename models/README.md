# Modelos de Visión Computacional — GulupaScan (`YOLO26n-seg` ONNX)

Esta carpeta documenta los dos modelos de segmentación de instancias que usa **GulupaScan 0.4.0** en **Android** (`onnxruntime-android` 1.20) e **iOS** (ONNX Runtime por Swift Package Manager, módulo `OnnxRuntimeBindings`). Los dos corren **sin conexión**, en la CPU del teléfono.

## Cadena de análisis

```mermaid
flowchart LR
    A["Foto\n(640 / 1024 / 2048 px, Original o Ultra 2×2)"] --> B["Modelo A: gulupa_fruto.onnx\n480×480 · int8 · 3,1 MB"]
    B -- fruto encontrado --> C["Recorte +10 %\nfondo gris RGB(114,114,114)"]
    B -- sin fruto --> P["Plan B: foto completa"]
    C --> D["Modelo B: gulupa_lesiones.onnx\n640×640 · fp32 · NMS en el grafo · 10,7 MB"]
    P --> D
    D --> E["Severidad (%) por tipo de daño\ngrado 1–10 y categoría comercial"]
```

## Resumen de los modelos

| Etapa | Archivo | Arquitectura | Entrada | Salidas (`output0` / `output1`) | Formato | Tamaño | Versión | Ficha |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **A: localizador del fruto** | `gulupa_fruto.onnx` | YOLO26n-seg | `[1, 3, 480, 480]` | `[1, 300, 38]` / `[1, 32, 120, 120]` | int8 | 3,1 MB | 0.3.0, sin cambios | [`MODELO_A_FRUTO.md`](./MODELO_A_FRUTO.md) |
| **B: fruto y lesiones** | `gulupa_lesiones.onnx` | YOLO26n-seg | `[1, 3, 640, 640]` | `[1, 300, 38]` / `[1, 32, 160, 160]` | fp32, NMS en el grafo | 10,7 MB | **v2 (0.4.0)** | [`MODELO_B_LESIONES.md`](./MODELO_B_LESIONES.md) |

Clases del Modelo B: `0` fruto, `1` antracnosis, `2` mancha de aceite, `3` sarna (roña).

## Desempeño de la cadena de la app (partición de prueba, 109 fotos)

| Cadena | mAP50-95 lesiones | Severidad: error medio | Severidad: CCC | Grado: κ ponderado | Grado correcto |
| :--- | :---: | :---: | :---: | :---: | :---: |
| App 0.3.0 (modelo B anterior) | 0,044 | 16,3 pp | 0,143 | 0,100 | 36,7 % |
| **App 0.4.0 (modelo B v2)** | **0,319** | **5,2 pp** | **0,892** | **0,863** | **79,8 %** |

Dice de píxeles por lesión dentro de la app: sarna 0,88, mancha de aceite 0,78, antracnosis 0,49.

**Tiempos.** En el emulador de Pixel 8 (Android 17, CPU de un Intel i9-11900), la app analiza una foto en 285–318 ms (mediana, según la resolución). En el simulador de iPhone 18 Pro los dos modelos suman 475–669 ms por foto. Son tiempos de emulador: un teléfono real será distinto. Android e iOS dan la misma severidad (diferencia ≤ 0,3 pp), porque usan el mismo archivo ONNX.

Cómo se eligió el Modelo B (comparación de 7 configuraciones, ajuste de hiperparámetros y semillas): [informe completo](../docs/informe/INFORME_GulupaScan_v2.md) y [`entrenamiento/`](../entrenamiento/README.md).

---

## ¿Por qué la entrada de los modelos es `480×480` y `640×640` si la cámara llega hasta la resolución original?

1. **La resolución de captura** (Baja 640 px, Media 1024 px, Alta 2048 px, Original del sensor o Ultra 2×2) define cuántos píxeles conserva la foto antes de recortar el fruto. Con la resolución alta, el recorte del fruto suele conservar más de 640 px reales, y el Modelo B no tiene que ampliar la imagen.
2. **La entrada de cada red es fija:**
   - El **Modelo A (`480×480`)** solo necesita ubicar el contorno del fruto en la foto completa.
   - El **Modelo B (`640×640`)** recibe solo el fruto recortado sobre gris, así que dedica toda su entrada a la cáscara.
   - En el modo **Ultra 2×2**, el Modelo B se ejecuta 5 veces (1 vista global + 4 cuadrantes superpuestos del recorte), con una resolución efectiva de unos `1280×1280` píxeles sobre el fruto, sin reentrenar.

Con la foto de prueba de mancha de aceite, la severidad es 25,3 % en baja resolución y 22,3–22,5 % desde la media en adelante (ver el [manual](../docs/MANUAL_USUARIO_Y_TECNICO.md#5-impacto-de-las-5-resoluciones-de-entrada)).

---

## Ubicación de los modelos en el repositorio

Los `.onnx` y `.pt` se guardan con **Git LFS**: después de clonar, ejecute `git lfs pull`.

- **Android:** `app/src/main/assets/gulupa_fruto.onnx` y `app/src/main/assets/gulupa_lesiones.onnx`, con `metadata_*.json` (incluye el `sha256`) y `labels_*.txt`.
- **iOS:** `iosApp/GulupaScan/Resources/gulupa_fruto.onnx` y `iosApp/GulupaScan/Resources/gulupa_lesiones.onnx` (el mismo archivo que Android).
- **Pesos de entrenamiento y ONNX de referencia:** `entrenamiento/corridas/E1_yolo26n_640/` (`best.pt` y `E1_yolo26n_640_fp32.onnx`).
- **Instalar un modelo nuevo en las dos apps:** `entrenamiento/codigo/13_assets_app.py` (copia el ONNX y regenera `ModeloInfo.kt` y `ModeloInfo.swift`).
- **Verificación cruzada en Python:** [`scripts/referencia_onnx.py`](../scripts/referencia_onnx.py).
