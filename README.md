<div align="center">

# 🟣 GulupaScan v0.4.0 
### Detección y Cuantificación de Severidad de Daños Epidérmicos en Gulupa (*Passiflora edulis* Sims) mediante Modelos ONNX `YOLO26n-seg` en Dos Etapas (Android & iOS)

[![Release](https://img.shields.io/badge/version-0.4.0-5D2741?style=for-the-badge)](https://github.com/LCastillo9806/GulupaScan/releases)
[![Android CI](https://img.shields.io/github/actions/workflow/status/LCastillo9806/GulupaScan/build-apk.yml?branch=main&style=for-the-badge&logo=android&label=Android%20APK)](https://github.com/LCastillo9806/GulupaScan/actions)
[![iOS SwiftUI](https://img.shields.io/badge/iOS-16.0%2B%20SwiftUI-005828?style=for-the-badge&logo=apple)](./iosApp)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-Offline-00A85A?style=for-the-badge&logo=onnx)](./models/README.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](./scripts/referencia_onnx.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-FEDC7A?style=for-the-badge&labelColor=2A1A22)](./CITATION.cff)

**Tesis de Maestría** · *Luis Alberto Castillo Sanabria*

[Manual Técnico y de Usuario](./docs/MANUAL_USUARIO_Y_TECNICO.md) · [Explorar Modelos ONNX](./models/README.md) · [Informe del modelo v2](./docs/informe/INFORME_GulupaScan_v2.md) · [Informe con los 11 modelos](./docs/informe/INFORME_ronda2_11_modelos.md) · [Artículo IEEE](./docs/articulo/README.md) · [Presentación interactiva](./docs/presentacion/README.md) · [Descargar APK (Actions)](https://github.com/LCastillo9806/GulupaScan/actions) · [Guía de Reproducción](#5-instalación-y-ejecución-paso-a-paso) · [Cómo Citar](#8-cómo-citar-esta-investigación--how-to-cite)

</div>

---

## 📑 Índice de Contenidos

1. [Descripción General del Proyecto](#1-descripción-general-del-proyecto)
2. [Arquitectura de Inteligencia Artificial en Dos Etapas (`YOLO26n-seg`)](#2-arquitectura-de-inteligencia-artificial-en-dos-etapas-yolo26n-seg)
3. [Modos de Resolución de Cámara e Inferencia Multi-Escala `2×2`](#3-modos-de-resolución-de-cámara-e-inferencia-multi-escala-22)
4. [Stack Tecnológico por Sistema Operativo](#4-stack-tecnológico-por-sistema-operativo)
5. [Instalación y Ejecución Paso a Paso (Android, iOS, Anaconda y Docker)](#5-instalación-y-ejecución-paso-a-paso)
6. [Estructura del Repositorio](#6-estructura-del-repositorio)
7. [Equipo de Investigación y Desarrollo](#7-equipo-de-investigación-y-desarrollo)
8. [Cómo Citar esta Investigación / How to Cite](#8-cómo-citar-esta-investigación--how-to-cite)

---

## 1. Descripción General del Proyecto

**GulupaScan** es una herramienta científica y agronómica de **diagnóstico fitosanitario asistido por visión computacional en el borde (*Edge AI*)** para frutos de gulupa (*Passiflora edulis* f. *edulis* Sims). Funciona **100 % sin conexión a internet** directamente en teléfonos **Android** e **iPhone (iOS)**, permitiendo a productores, asistentes técnicos y empacadoras de exportación cuantificar en segundos:

- **Sarna o Roña** (*Cladosporium cladosporioides*)
- **Antracnosis** (*Colletotrichum gloeosporioides*)
- **Mancha de Aceite / Bacteriosis** (*Xanthomonas axonopodis* pv. *passiflorae*)
- **Porcentaje exacto de área epidérmica afectada (%)**, clasificación en **escala de severidad 1–10** y generación de **informes técnicos en PDF**.

### Capturas de la aplicación

Capturas de la versión 0.4.0 en el emulador de Pixel 8, analizando un fruto con mancha de aceite (22,3 % del fruto, Categoría II). El recorrido completo está en el [Manual Técnico y de Usuario](./docs/MANUAL_USUARIO_Y_TECNICO.md#6-pantallazos-y-funcionamiento-módulo-por-módulo-android--ios).

<p align="center">
  <img src="docs/manual/assets/app_03_camara.png" width="200" alt="Cámara con selector de resolución">
  <img src="docs/manual/assets/app_04_tipos_dano.png" width="200" alt="Tipos de daño detectados">
  <img src="docs/manual/assets/app_08_detalle_dano.png" width="200" alt="Detalle del daño y escala de severidad">
  <img src="docs/manual/assets/app_06_resultado_final.png" width="200" alt="Resultado final">
</p>
<p align="center">
  <img src="docs/manual/assets/app_09_detalles_tecnicos.png" width="200" alt="Detalles técnicos del pipeline">
  <img src="docs/manual/assets/app_11_historial.png" width="200" alt="Historial de reportes">
  <img src="docs/manual/assets/app_10b_desempeno.png" width="200" alt="Desempeño medido del modelo">
  <img src="docs/manual/assets/app_14_configuracion.png" width="200" alt="Configuración">
</p>

---

## 2. Arquitectura de Inteligencia Artificial en Dos Etapas (`YOLO26n-seg`)

```mermaid
flowchart LR
    A["Foto del fruto\n(640p / 1024p / 2048p / Sensor nativo / Ultra 2×2)"] --> B["Modelo A: gulupa_fruto.onnx\nYOLO26n-seg int8 (480×480)"]
    B -- fruto encontrado --> C["Recorte + aislamiento\nMargen 10 % · Dilatación 0,4 %\nFondo gris RGB(114,114,114)"]
    B -- sin fruto --> P["Plan B: foto completa"]
    C --> D["Modelo B: gulupa_lesiones.onnx\nYOLO26n-seg v2 fp32 (640×640)"]
    P --> D
    D --> E["Severidad (%) por daño + escala 1–10\n+ categoría comercial + reporte PDF"]
```

| Etapa | Archivo ONNX | Entrada | Salidas (`output0` / `output1`) | Formato | Tamaño | Versión | Documentación |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **Modelo A (fruto)** | `gulupa_fruto.onnx` | `[1, 3, 480, 480]` | `[1, 300, 38]` / `[1, 32, 120, 120]` | int8 | 3,1 MB | 0.3.0 | [`MODELO_A_FRUTO.md`](./models/MODELO_A_FRUTO.md) |
| **Modelo B (fruto y lesiones)** | `gulupa_lesiones.onnx` | `[1, 3, 640, 640]` | `[1, 300, 38]` / `[1, 32, 160, 160]` | fp32, NMS en el grafo | 10,7 MB | **v2 (0.4.0)** | [`MODELO_B_LESIONES.md`](./models/MODELO_B_LESIONES.md) |

La severidad se calcula píxel a píxel sobre la rejilla del recorte:

$$\text{Severidad (\%)} = 100 \times \frac{\text{Área}(\text{Lesiones} \cap \text{Fruto})}{\text{Área}(\text{Fruto} \cup \text{Lesiones})}$$

Por debajo de 0,5 % el fruto se informa como sano. **Categoría comercial:** sano o Calidad Extra (< 0,5 %), Categoría I (< 10 %), Categoría II (10–30 %) y descarte (≥ 30 %).

### Desempeño del modelo v2 (partición de prueba, 109 fotos)

El Modelo B de la versión 0.4.0 es un YOLO26n-seg entrenado con 883 fotos anotadas a mano. Se eligió entre 7 configuraciones (YOLO26, YOLO11 y YOLOv8 nano y small, y una cadena de dos etapas).

| Cadena de la app | mAP50-95 lesiones | Severidad: error medio | Severidad: CCC | Grado: κ ponderado | Grado correcto |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 0.3.0 (modelo B anterior) | 0,044 | 16,3 pp | 0,143 | 0,100 | 36,7 % |
| **0.4.0 (modelo B v2)** | **0,319** | **5,2 pp** | **0,892** | **0,863** | **79,8 %** |

- **Por lesión** (Dice de píxeles): sarna 0,88, mancha de aceite 0,78, antracnosis 0,49.
- **Tiempo:** unos 0,3 s por foto en el emulador de Pixel 8; Android e iOS dan la misma severidad (diferencia ≤ 0,3 pp).
- **Documentos:** [informe completo](./docs/informe/INFORME_GulupaScan_v2.md) · [informe actualizado con los 11 modelos (ronda 2, también en PDF)](./docs/informe/INFORME_ronda2_11_modelos.md) · [artículo IEEE (Word, PDF y LaTeX)](./docs/articulo/README.md) · [código y resultados del entrenamiento](./entrenamiento/README.md).

---

## 3. Modos de Resolución de Cámara e Inferencia Multi-Escala `2×2`

Tanto en la barra inferior de la cámara como en la pantalla de **Configuración**, el usuario puede elegir entre **5 niveles de resolución** según la capacidad del teléfono y el tamaño de las lesiones:

| Nivel | Resolución de Entrada | Descripción Técnica |
| :--- | :---: | :--- |
| **Baja (`LOW`)** | `640 px` (VGA) | Captura rápida de baja latencia para teléfonos básicos. |
| **Media (`MEDIUM`)** | `1024 px` (HD) | Balance ágil de 1 pasada para monitoreo rápido en lote. |
| **Alta (`HIGH`)** | `2048 px` (2K) | Estándar recomendado: garantiza que el recorte del fruto conserve $\ge 640\text{ px}$ reales. |
| **Original (`ORIGINAL`)** | **100 % Sensor Nativo** | Conserva la resolución nativa completa del sensor de la cámara (12 MP – 48 MP) sin reescalado previo. |
| **Ultra `2×2` (`ULTRA`)** | **Nativa / 4K + Tiling `2×2`** | Ejecuta 1 pasada global + 4 cuadrantes superpuestos al 60 % con `gulupa_lesiones.onnx`, alcanzando **`1280×1280` píxeles efectivos** sobre el fruto sin necesidad de reentrenar los pesos ONNX. |

---

## 4. Stack Tecnológico por Sistema Operativo

| Componente | Android (`app/` y `app/android/`) | iOS (`iosApp/`) | Backend / Validación (`app/backend/`, `scripts/`) |
| :--- | :--- | :--- | :--- |
| **Lenguaje** | Kotlin `2.0.21` (JVM 17) | Swift `5.9+` | Python `3.10+` |
| **Framework UI** | Jetpack Compose + Material 3 | SwiftUI + Canvas nativo | Flask + Gunicorn REST API |
| **Motor de Inferencia** | `onnxruntime-android:1.20.0` | ONNX Runtime (Swift Package Manager, módulo `OnnxRuntimeBindings`) | `onnxruntime` / `ultralytics` |
| **Cámara y Galería** | CameraX `1.4.1` (`ResolutionSelector` 4:3) | `PhotosPicker` + `UIImagePickerController` | OpenCV (`cv2`) + NumPy |
| **Reportes** | Android `PdfDocument` | `UIGraphicsPDFRenderer` | JSON + Capas PNG/JPEG Base64 |

---

## 5. Instalación y Ejecución Paso a Paso

### A. Validador de Referencia y Entorno Python con **Anaconda / Conda**

```bash
# 1. Clonar el repositorio
git clone https://github.com/LCastillo9806/GulupaScan.git
cd GulupaScan

# 2. Descargar los modelos (Git LFS)
git lfs pull

# 3. Crear y activar entorno Conda
conda create -n gulupascan python=3.11 -y
conda activate gulupascan

# 4. Instalar dependencias de inferencia ONNX y visión por computador
pip install onnxruntime opencv-python numpy flask PyGithub

# 5. Ejecutar la validación de referencia (debe coincidir con la app: severidad ±1 pp)
python scripts/referencia_onnx.py --resolucion high docs/fotos_prueba/*.jpg
```

### B. Despliegue del Backend API con **Docker**

```bash
# Construir imagen del servidor de inferencia a partir del proyecto base
docker build -t gulupascan-api -f proyecto-base/powderyvision7/Dockerfile .

# Ejecutar contenedor en el puerto 5000
docker run --rm -p 5000:5000 -e PORT=5000 gulupascan-api
```

### C. Compilación de la App **Android** (Android Studio / Gradle)

```bash
# Compilar APK Debug desde la raíz del proyecto
./gradlew :app:assembleDebug

# El APK instalable se genera en:
# app/build/outputs/apk/debug/app-debug.apk
```

### D. Compilación de la App **iOS** (macOS con Xcode)

```bash
# Compilar e instalar en el simulador (probado en iPhone 18 Pro, iOS 27.2)
xcodebuild -project iosApp/GulupaScan.xcodeproj \
           -scheme GulupaScan \
           -destination 'platform=iOS Simulator,name=iPhone 18 Pro' \
           -derivedDataPath /tmp/GulupaScanBuild build

xcrun simctl install "iPhone 18 Pro" /tmp/GulupaScanBuild/Build/Products/Debug-iphonesimulator/GulupaScan.app
xcrun simctl launch "iPhone 18 Pro" co.edu.unal.gulupascan
```

---

## 6. Estructura del Repositorio

```text
GulupaScan/
├── app/                        # Proyecto Android principal (Kotlin + Jetpack Compose + ONNX)
│   ├── src/main/assets/        # Modelos gulupa_fruto.onnx, gulupa_lesiones.onnx y metadatos JSON
│   └── android/                # Copia antigua (0.3.0), ver LEEME_COPIA_ANTIGUA.md
├── iosApp/                     # Proyecto nativo iOS (SwiftUI + ONNX Runtime)
│   ├── GulupaScan.xcodeproj/   # Proyecto Xcode listo para abrir y ejecutar
│   └── GulupaScan/             # Modelos, Servicios ONNX, Vistas SwiftUI y Recursos
├── models/                     # Fichas técnicas detalladas (MODELO_A_FRUTO.md y MODELO_B_LESIONES.md)
├── scripts/                    # Validador de referencia ONNX, generadores del manual y benchmark del emulador
├── entrenamiento/              # Código, corridas, resultados y figuras del entrenamiento del modelo v2
├── docs/                       # Manual, informe del modelo v2, artículo IEEE, guías, capturas y fotos de prueba
├── CITATION.cff                # Metadatos oficiales de citación científica para GitHub
└── README.md                   # Este documento
```

---

## 7. Equipo de Investigación y Desarrollo

GulupaScan es el resultado de la tesis de maestría de **Luis Alberto Castillo Sanabria**, autor principal y desarrollador principal de la herramienta. Los integrantes son estudiantes de la **Universidad Nacional de Colombia (UNAL)**, con la participación del profesor asociado Joaquín Guillermo Ramírez-Gil, y el proyecto contó con el apoyo de la UNAL y del **Laboratorio de Agrocomputación y Análisis Epidemiológico** de la Facultad de Ciencias Agrarias.

- **Luis Alberto Castillo Sanabria** — *Autor principal y desarrollador principal (tesis de maestría)*
- **Jesús Enrique Flores-Riera** — *Coautor*
- **Joaquín Guillermo Ramírez-Gil** — *Coautor, Profesor Asociado, Facultad de Ciencias Agrarias*
- **Diego Humberto Lavado González** — *Coautor*
- **Daniel Felipe Ahumada Hernández** — *Coautor*

---

## 8. Cómo Citar esta Investigación / How to Cite

Si utilizas **GulupaScan**, sus modelos ONNX cuantizados o su arquitectura móvil en tus trabajos académicos, tesis o desarrollos tecnológicos, por favor cita este repositorio:

### Formato BibTeX
```bibtex
@software{castillo_sanabria_gulupascan_2026,
  author       = {Castillo Sanabria, Luis Alberto and
                  Flores-Riera, Jes{\'u}s Enrique and
                  Ram{\'i}rez-Gil, Joaqu{\'i}n Guillermo and
                  Lavado Gonz{\'a}lez, Diego Humberto and
                  Ahumada Hern{\'a}ndez, Daniel Felipe},
  title        = {{GulupaScan: Detection and Severity Quantification of Epidermal Damage in Purple Passion Fruit (Passiflora edulis Sims) Using Dual-Stage YOLO26n-seg ONNX Models}},
  year         = {2026},
  publisher    = {GitHub},
  version      = {0.4.0},
  note         = {Resultado de tesis de maestr{\'i}a},
  url          = {https://github.com/LCastillo9806/GulupaScan}
}
```

### Formato APA (7.ª Edición)
> Castillo Sanabria, L. A., Flores-Riera, J. E., Ramírez-Gil, J. G., Lavado González, D. H., & Ahumada Hernández, D. F. (2026). *GulupaScan: Detection and Severity Quantification of Epidermal Damage in Purple Passion Fruit (Passiflora edulis Sims) Using Dual-Stage YOLO26n-seg ONNX Models* (Versión 0.4.0) [Software de computador]. https://github.com/LCastillo9806/GulupaScan
