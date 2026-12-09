# Changelog — GulupaScan

Todos los cambios relevantes de este proyecto se documentan en este archivo siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Semantic Versioning](https://semver.org/lang/es/).

## [0.4.0] — 2026-12-09

### Agregado
- Modelo de lesiones GulupaScan v2 (YOLO26n-seg) entrenado con anotación manual: 883 fotos, clases 1 antracnosis, 2 mancha de aceite, 3 sarna. Exportado a ONNX fp32 con NMS dentro del grafo.
- Plan B del análisis: si el localizador no encuentra el fruto, el modelo de lesiones analiza la foto completa y se acepta si detecta el fruto con confianza ≥ 0,5 (Android e iOS).
- `BenchmarkInstrumentedTest` y `scripts/benchmark_emulador.sh`: latencia por etapa, severidad y memoria en el dispositivo, en tres resoluciones.
- `entrenamiento/`: código, corridas, resultados y figuras del entrenamiento y la comparación de modelos.
- `docs/GUIA_SIMULACION_ANDROID_IOS.md`: simulación en Android Studio y en Mac, pruebas de rendimiento y capturas.

### Cambiado
- Fondo del recorte en gris 114 (antes 128), el mismo del entrenamiento.
- Pantalla «Información técnica»: cifras del modelo nuevo medidas sobre la partición de prueba (`ModeloInfo.kt`, generado por `entrenamiento/codigo/13_assets_app.py`).
- Ficha `models/MODELO_B_LESIONES.md` actualizada.

### Desempeño (prueba, 109 fotos)
- Severidad: CCC 0,892 y error medio 5,2 pp, frente a 0,143 y 16,3 pp del modelo anterior.

## [0.3.0] — 2026-11-05

### Agregado (Added)
- **Aplicación Nativa iOS (`iosApp/`)**: Paridad funcional y visual 1:1 con Android usando SwiftUI, Canvas nativo, `PhotosPicker`, `UIGraphicsPDFRenderer` y `onnxruntime-objc:1.24.2`.
- **Selector de 5 Niveles de Resolución de Cámara e IA (`AnalysisResolution`)**:
  - `Baja (640 px · VGA)` para captura ultrarrápida de baja latencia.
  - `Media (1024 px · HD)` para monitoreo rápido en campo.
  - `Alta (2048 px · 2K)` como estándar recomendado de exportación.
  - `Original del Equipo (Sensor Nativo 100 %)` sin reescalado previo.
  - `Ultra 2×2 (Nativa + Tiling 2×2)` con 5 inferencias de `gulupa_lesiones.onnx` (`1280×1280` píxeles efectivos sobre la corteza).
- **Documentación Científica y Fichas de Modelos ONNX**:
  - [`models/MODELO_A_FRUTO.md`](./models/MODELO_A_FRUTO.md): Ficha técnica y métricas de `gulupa_fruto.onnx` (`IoU = 0.9813` INT8).
  - [`models/MODELO_B_LESIONES.md`](./models/MODELO_B_LESIONES.md): Ficha técnica y métricas de `gulupa_lesiones.onnx` (`IoU = 0.9022` INT8).
  - [`CITATION.cff`](./CITATION.cff): Metadatos oficiales de citación científica para GitHub.

### Mejorado (Changed)
- **Identidad Visual y Animaciones**: `AnimatedBrandLockup`, `Wordmark` tipográfico (`Patrick Hand`) y `OrganicBlobs` sincronizados entre Android e iOS.
- **Contraste en Tema Morado**: Tarjetas y formularios sobre fondo blanco de alto contraste e independencia del modo oscuro del sistema.
- **Calidad de Código Python (PEP 8)**: Tipado estático (`typing`), docstrings y flag `--resolucion` en [`scripts/referencia_onnx.py`](./scripts/referencia_onnx.py), [`app/backend/api.py`](./app/backend/api.py) y [`app/backend/gulupa_pipeline.py`](./app/backend/gulupa_pipeline.py).
