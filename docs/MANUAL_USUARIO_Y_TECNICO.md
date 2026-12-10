# 🌿 Manual Técnico y de Usuario — GulupaScan (Android & iOS)

> **Documento de Construcción Técnica y Operación de la Herramienta**  
> **Resultado de Tesis de Maestría — Autor y desarrollador principal: Luis Alberto Castillo Sanabria**  
> **Con el apoyo de la Universidad Nacional de Colombia y del Laboratorio de Agrocomputación y Análisis Epidemiológico, Facultad de Ciencias Agrarias**  
> **Versión de la Aplicación:** `0.4.0` (Android e iOS)  
> **Inteligencia artificial:** dos modelos `YOLO26n-seg` en ONNX; el de lesiones es el modelo v2, entrenado con anotación manual  

---

## 📑 Tabla de Contenidos

1. [Resumen Ejecutivo y Propósito](#1-resumen-ejecutivo-y-propósito)
2. [Autoría, Equipo y Apoyo Institucional](#2-autoría-equipo-y-apoyo-institucional)
3. [Flujo de Trabajo Paso a Paso](#3-flujo-de-trabajo-paso-a-paso)
4. [Pipeline de Inteligencia Artificial (ONNX en 2 Etapas)](#4-pipeline-de-inteligencia-artificial-onnx-en-2-etapas)
5. [Impacto de las 5 Resoluciones de Entrada](#5-impacto-de-las-5-resoluciones-de-entrada)
6. [Desempeño del Modelo](#6-desempeño-del-modelo)
7. [Pantallazos y Funcionamiento Módulo por Módulo (Android & iOS)](#7-pantallazos-y-funcionamiento-módulo-por-módulo-android--ios)
   - [Módulo 1: Autenticación y Perfil del Productor](#módulo-1-autenticación-y-perfil-del-productor)
   - [Módulo 2: Cámara y Selector de 5 Resoluciones](#módulo-2-cámara-y-selector-de-5-resoluciones)
   - [Módulo 3: Procesamiento en el Teléfono (ONNX Offline)](#módulo-3-procesamiento-en-el-teléfono-onnx-offline)
   - [Módulo 4: Tipos de Daño Detectados](#módulo-4-tipos-de-daño-detectados)
   - [Módulo 5: Detalle del Daño y Escala Visual de Severidad 1–10](#módulo-5-detalle-del-daño-y-escala-visual-de-severidad-110)
   - [Módulo 6: Resultado Final, Exportación PDF y Compartir](#módulo-6-resultado-final-exportación-pdf-y-compartir)
   - [Módulo 7: Detalles Técnicos y Métricas de Inferencia](#módulo-7-detalles-técnicos-y-métricas-de-inferencia)
   - [Módulo 8: Información Técnica y Desempeño Medido](#módulo-8-información-técnica-y-desempeño-medido)
   - [Módulo 9: Historial Local de Diagnósticos](#módulo-9-historial-local-de-diagnósticos)
   - [Módulo 10: Alertas Fitosanitarias](#módulo-10-alertas-fitosanitarias)
   - [Módulo 11: Perfil, Configuración y Personalización](#módulo-11-perfil-configuración-y-personalización)
   - [Módulo 12: Guía de Toma de Fotografías](#módulo-12-guía-de-toma-de-fotografías)
   - [Módulo 13: Acerca de Nosotros](#módulo-13-acerca-de-nosotros)
8. [Versión iOS](#8-versión-ios)
9. [Arquitectura de Software y Código Fuente](#9-arquitectura-de-software-y-código-fuente)
10. [Instrucciones de Compilación y Ejecución](#10-instrucciones-de-compilación-y-ejecución)

---

## 1. Resumen Ejecutivo y Propósito

**GulupaScan** es una aplicación móvil nativa para **Android** (Jetpack Compose) e **iOS** (SwiftUI) que detecta y cuantifica los daños epidérmicos del fruto de la **gulupa** (*Passiflora edulis* f. *edulis*): **antracnosis** (*Colletotrichum gloeosporioides*), **mancha de aceite** (*Xanthomonas axonopodis* pv. *passiflorae*) y **sarna o roña** (*Cladosporium cladosporioides*).

La app funciona **sin conexión**: los modelos ONNX corren en el procesador del teléfono con **ONNX Runtime**. Entrega el porcentaje del fruto afectado por cada daño, el grado en una escala de 1 a 10 y la categoría comercial, y genera un reporte en PDF.

Desde la versión **0.4.0**, el modelo de lesiones es el **modelo v2** (YOLO26n-seg entrenado con 883 fotos anotadas a mano). En las 109 fotos de prueba, la severidad que calcula la app concuerda con la anotada con un **CCC de 0,89** y un **error medio de 5,2 puntos porcentuales**; la versión 0.3.0 tenía un CCC de 0,14. En un emulador de Android analiza una foto en unos **0,3 s**.

---

## 2. Autoría, Equipo y Apoyo Institucional

**GulupaScan** es un resultado de la **tesis de maestría de Luis Alberto Castillo Sanabria**, quien es el **autor principal y desarrollador principal de la herramienta**: diseño de la aplicación, implementación en Android e iOS, integración de los modelos ONNX y documentación técnica.

### Equipo
| Integrante | Rol en el proyecto |
|:---|:---|
| **Luis Alberto Castillo Sanabria** | Autor principal y desarrollador principal (tesis de maestría) |
| **Jesús Enrique Flores-Riera** | Coautor |
| **Joaquín Guillermo Ramírez-Gil** | Coautor — Profesor Asociado, Facultad de Ciencias Agrarias |
| **Diego Humberto Lavado González** | Coautor |
| **Daniel Felipe Ahumada Hernández** | Coautor |

Los integrantes del equipo son estudiantes de la **Universidad Nacional de Colombia (UNAL)**, con la participación del profesor asociado **Joaquín Guillermo Ramírez-Gil** de la Facultad de Ciencias Agrarias.

### Apoyo Institucional
El proyecto contó con el apoyo de la **Universidad Nacional de Colombia** y del **Laboratorio de Agrocomputación y Análisis Epidemiológico** de la **Facultad de Ciencias Agrarias**.

### Repositorio y documentos relacionados
- Código fuente, modelos ONNX (gestionados con **Git LFS**) y esta documentación: <https://github.com/LCastillo9806/GulupaScan>
- Informe completo del modelo v2: [`docs/informe/INFORME_GulupaScan_v2.md`](informe/INFORME_GulupaScan_v2.md)
- Artículo en formato IEEE (Word, PDF y LaTeX): [`docs/articulo/`](articulo/README.md)
- Código, resultados y figuras del entrenamiento: [`entrenamiento/`](../entrenamiento/README.md)

---

## 3. Flujo de Trabajo Paso a Paso

Las imágenes de este manual se generaron con la foto de prueba [`docs/fotos_prueba/2_mancha_aceite.jpg`](fotos_prueba/2_mancha_aceite.jpg) (`1536 × 2048` píxeles), la misma de las capturas de la app.

```mermaid
flowchart TD
    A["1. Foto (cámara o galería)"] --> B["2. Reducción según la resolución elegida"]
    B --> C["3. Modelo A: gulupa_fruto.onnx (480×480 px) localiza el fruto"]
    C -- fruto encontrado --> D["4. Recorte con margen del 10 % y fondo gris 114"]
    C -- sin fruto --> P["Plan B: la foto completa va al Modelo B"]
    D --> E["5. Modelo B: gulupa_lesiones.onnx (640×640 px) segmenta fruto y lesiones"]
    P --> E
    E --> F["6. Severidad: área de lesiones / área del fruto"]
    F --> G["7. Grado 1–10, categoría comercial y reporte PDF"]
```

---

## 4. Pipeline de Inteligencia Artificial (ONNX en 2 Etapas)

La aplicación encadena dos redes de segmentación de instancias **YOLO26n-seg**:

| | Modelo A (`gulupa_fruto.onnx`) | Modelo B (`gulupa_lesiones.onnx`) |
|:---|:---|:---|
| Función | Localiza el fruto en la foto completa | Segmenta el fruto y las tres lesiones sobre el recorte |
| Entrada | `480 × 480` px | `640 × 640` px |
| Formato | int8, 3,1 MB | fp32 con NMS dentro del grafo, 10,7 MB |
| Origen | Versión 0.3.0 (sin cambios) | Modelo v2, nuevo en la 0.4.0 |
| Clases | 0 fruto | 0 fruto, 1 antracnosis, 2 mancha de aceite, 3 sarna |

### 1. Etapa A: localización del fruto
- La foto se escala a `480 × 480` con *letterbox* (relleno gris 114).
- El modelo devuelve la caja y la máscara del fruto, que lo separan de hojas, manos, mesa o suelo.
- **En la foto de prueba:** fruto encontrado con **96,7 %** de confianza.

| 1. Foto original | 2. Detección y máscara del Modelo A | 3. Recorte con fondo gris |
|:---:|:---:|:---:|
| ![Original](manual/assets/onnx_01_original.jpg) | ![Etapa A](manual/assets/onnx_02_etapa_a_caja_mascara.jpg) | ![Recorte](manual/assets/onnx_03_recorte_fondo_gris.jpg) |

### 2. Recorte y supresión del fondo
- A la caja del fruto se le suma un **margen del 10 %**.
- Todo lo que queda fuera de la máscara del fruto se pinta de gris **`RGB(114, 114, 114)`**: es el mismo fondo de las fotos con las que se entrenó el Modelo B. La versión 0.3.0 usaba gris 128.
- **Plan B:** si el Modelo A no encuentra el fruto, el Modelo B analiza la foto completa, y el resultado se acepta solo si detecta el fruto con confianza ≥ 0,5. Si tampoco lo encuentra, la app pide repetir la foto.

### 3. Etapa B: segmentación de fruto y lesiones
- El recorte se escala a `640 × 640`.
- El modelo segmenta el fruto y cada lesión: **antracnosis**, **mancha de aceite** o **sarna**.
- **En la foto de prueba:** mancha de aceite en el **22,3 %** del fruto, sin otras lesiones; la app en el emulador da el mismo valor.

| 4. Máscara del Modelo B | 5. Superposición de lesiones | 6. Resultado final |
|:---:|:---:|:---:|
| ![Máscara B](manual/assets/onnx_04_etapa_b_mascara.png) | ![Overlay B](manual/assets/onnx_05_etapa_b_overlay.png) | ![Resultado Final](manual/assets/onnx_06_resultado_final.jpg) |

### 4. Severidad y clasificación
- **Severidad (%) = 100 × área(lesiones ∩ fruto) / área(fruto ∪ lesiones)**, total y por tipo de daño.
- Por debajo de **0,5 %** el fruto se informa como sano.
- **Categoría comercial** según la severidad total: sano o Calidad Extra (< 0,5 %), **Categoría I** (< 10 %), **Categoría II** (10–30 %) y **descarte** (≥ 30 %).

---

## 5. Impacto de las 5 Resoluciones de Entrada

> [!IMPORTANT]
> **No es necesario reentrenar los modelos** para usar resoluciones altas. Los modelos tienen fija su entrada (`480×480` y `640×640`); lo que cambia es cuántos píxeles conserva la foto antes de recortar el fruto.

La barra inferior de la cámara y la pantalla de **Configuración** ofrecen **5 niveles**: **Baja · 640 px**, **Media · 1024 px**, **Alta · 2048 px** (por defecto), **Original** (sensor completo) y **Ultra 2×2** (1 pasada global + 4 cuadrantes superpuestos del recorte).

![Comparativa de Resoluciones](manual/assets/onnx_07_comparativa_resoluciones.jpg)

### Comparación con la foto de prueba
Medida en el PC con la réplica en Python de la cadena (`scripts/generar_manual.py`); los tiempos son del PC, no de un teléfono.

| Modo de resolución | Foto que entra | Recorte del fruto | Confianza del fruto | Severidad | Tiempo (PC) |
|:---|:---:|:---:|:---:|:---:|:---:|
| **Baja (640 px)** | `480 × 640` | `314 × 292` | 96,7 % | 25,28 % | 248 ms |
| **Media (1024 px)** | `768 × 1024` | `505 × 469` | 96,8 % | 22,46 % | 300 ms |
| **Alta (2048 px, por defecto)** | `1536 × 2048` | `1009 × 936` | 96,7 % | **22,33 %** | 333 ms |
| **Original (sensor)** | `3024 × 4032` | `1981 × 1844` | 96,4 % | 22,33 % | 447 ms |

Desde la resolución media, la severidad apenas cambia; en baja el recorte queda por debajo de los 640 px que usa el modelo y la severidad sube unos 3 puntos. El modo **Alta** es el recomendado.

En el emulador de Pixel 8, con las 109 fotos de prueba, el tiempo total por foto fue de **285 ms** (baja), **314 ms** (media) y **318 ms** (alta) en mediana, porque los modelos reciben siempre 480 y 640 px.

---

## 6. Desempeño del Modelo

Medido con la misma cadena de la app sobre la partición de prueba: **109 fotos** de frutos que no se usaron para entrenar, con las lesiones dibujadas a mano.

| Cadena de la app | mAP50-95 lesiones | Severidad: error medio | Severidad: CCC | Grado: κ ponderado | Fotos en el grado correcto |
|:---|:---:|:---:|:---:|:---:|:---:|
| 0.3.0 (modelo anterior) | 0,044 | 16,3 pp | 0,143 | 0,100 | 36,7 % |
| **0.4.0 (modelo v2)** | **0,319** | **5,2 pp** | **0,892** | **0,863** | **79,8 %** |

Por tipo de lesión (Dice de píxeles dentro de la app): **sarna 0,88**, **mancha de aceite 0,78** y **antracnosis 0,49**. La antracnosis es la más difícil: el modelo encuentra menos de la mitad de su área y a veces la confunde con mancha de aceite. Las lesiones de sarna de pocos milímetros (menos del 1 % del fruto) pueden no detectarse.

**Android e iOS dan el mismo resultado.** Con las cinco fotos de [`docs/fotos_prueba/`](fotos_prueba/), las dos versiones difieren en 0,3 puntos como máximo, porque usan el mismo archivo ONNX:

| Foto | Severidad anotada | Android | iOS | Categoría |
|:---|:---:|:---:|:---:|:---|
| Antracnosis | 26,6 % | 22,7 % | 23,0 % | Daños moderados (II) |
| Mancha de aceite | 24,0 % | 22,3 % | 22,4 % | Daños moderados (II) |
| Antracnosis + mancha | 26,1 % | 24,9 % | 25,1 % | Daños moderados (II) |
| Fruto sano | 0 % | 0 % | 0 % | Sano (Calidad Extra) |
| Sarna pequeña | 2,9 % | 0 % | 0 % | Sano (Calidad Extra) |

Los detalles (comparación de 7 modelos, intervalos de confianza, ajuste de hiperparámetros, tiempos en los emuladores) están en el [informe completo](informe/INFORME_GulupaScan_v2.md).

---

## 7. Pantallazos y Funcionamiento Módulo por Módulo (Android & iOS)

Las capturas son de la app 0.4.0 en el **emulador de Pixel 8** (Android 17), analizando la foto de prueba con mancha de aceite. La versión iOS tiene los mismos módulos (ver la [sección 8](#8-versión-ios)).

### Módulo 1: Autenticación y Perfil del Productor
Registro e inicio de sesión locales para asociar cada análisis a un productor, asistente técnico y finca. Los datos se guardan en el teléfono: `DataStore` (Android) y `UserDefaults` (iOS).

| Pantalla de bienvenida | Crear cuenta |
|:---:|:---:|
| ![Bienvenida](manual/assets/app_00_bienvenida.png) | ![Crear cuenta](manual/assets/app_01_crear_cuenta.png) |

---

### Módulo 2: Cámara y Selector de 5 Resoluciones
Al iniciar una exploración, la app pide el permiso de cámara (también se puede elegir una imagen de la galería). El visor 4:3 tiene esquinas guía para centrar el fruto, enfoque táctil, flash, cambio de lente y la barra de resolución: **Baja·640p**, **Media·1024p**, **Alta·2K**, **Original** y **Ultra·2×2**.

| Permiso de cámara | Visor y selector de resolución |
|:---:|:---:|
| ![Permiso de cámara](manual/assets/app_02_permiso_camara.png) | ![Cámara](manual/assets/app_03_camara.png) |

---

### Módulo 3: Procesamiento en el Teléfono (ONNX Offline)
Mientras corren los dos modelos se muestra una animación. Todo el análisis ocurre en el teléfono (etiqueta **«Modelo en teléfono (Offline)»**), sin enviar la foto a ningún servidor.

| Procesando |
|:---:|
| ![Procesando](manual/assets/app_05_procesando.png) |

---

### Módulo 4: Tipos de Daño Detectados
Muestra el fruto aislado con cada lesión coloreada y el porcentaje del área por tipo. En la foto de prueba:
- **Mancha de aceite** (*Xanthomonas axonopodis*): **22,3 %** del área analizada.
- **Fruto sano:** **77,7 %**.

| Tipos de daño detectados |
|:---:|
| ![Tipos de daño](manual/assets/app_04_tipos_dano.png) |

---

### Módulo 5: Detalle del Daño y Escala Visual de Severidad 1–10
Ficha del daño seleccionado: descripción de los síntomas y ubicación en la **escala de 1 a 10**. En la foto de prueba, la mancha de aceite queda en el **grado 7 de 10** (*Moderada-Alta*, 21–40 %), con un área afectada del **22,3 %**.

| Detalle del daño y escala de severidad |
|:---:|
| ![Detalle del daño](manual/assets/app_08_detalle_dano.png) |

---

### Módulo 6: Resultado Final, Exportación PDF y Compartir
Resume el dictamen del fruto:
- **Clasificación general:** *Fruto con daños moderados (Categoría II)*, daño moderado (10–30 %): evaluar destino agroindustrial o mercado local y aplicar control fitosanitario preventivo.
- **Resumen de daños:** porcentaje por tipo de daño y de fruto sano.
- **Acciones:** guardar el resultado, exportar el reporte en **PDF**, descargar la foto original o la procesada, compartir por redes o **WhatsApp**, ver los detalles técnicos o iniciar una nueva exploración.

Si la severidad total es menor que 0,5 %, el fruto se clasifica como **Fruto sano (Calidad Extra)**.

| Resultado final | Acciones (otra foto, con antracnosis) | Fruto sano |
|:---:|:---:|:---:|
| ![Resultado final](manual/assets/app_06_resultado_final.png) | ![Acciones del resultado](manual/assets/app_07_resultado_acciones.png) | ![Fruto sano](manual/assets/app_17_resultado_sano.png) |

---

### Módulo 7: Detalles Técnicos y Métricas de Inferencia
Para agrónomos, desarrolladores e investigadores. Muestra las imágenes intermedias (foto original, fruto aislado por el Modelo A, recorte y resultado final) y las métricas del análisis. En la foto de prueba, en el emulador de Pixel 8:
- **Motor:** `YOLO26n-seg On-Device (ONNX CPU)` · **Diagnóstico principal:** mancha de aceite.
- **Confianza de detección:** 95 % · **confianza de localización:** 96 %.
- **Tiempo Modelo A:** 220 ms · **Modelo B:** 465 ms · **total:** 685 ms (primer análisis tras abrir la app; con los modelos ya cargados la foto completa tarda unos 300 ms).
- **Resolución de la foto:** `1536 × 2048 px` · **lado mayor del recorte:** 1010 px.
- **Peso de los modelos:** `gulupa_fruto` 3,1 MB int8 · `gulupa_lesiones` 10,7 MB fp32.

| Imágenes del pipeline | Métricas de inferencia |
|:---:|:---:|
| ![Detalles técnicos](manual/assets/app_09_detalles_tecnicos.png) | ![Métricas](manual/assets/app_10_metricas.png) |

---

### Módulo 8: Información Técnica y Desempeño Medido
Explica paso a paso cómo funciona la IA (captura, Modelo A, recorte, Modelo B, máscaras y severidad) y muestra al usuario el **desempeño medido** en las 109 fotos de prueba: CCC 0,89, error medio de 5,2 pp, κ 0,86 y el Dice por tipo de lesión, con la advertencia de que la antracnosis es la lesión que peor se delimita.

| Cómo funciona la IA | Desempeño medido |
|:---:|:---:|
| ![Información técnica](manual/assets/app_10a_info_tecnica.png) | ![Desempeño](manual/assets/app_10b_desempeno.png) |

---

### Módulo 9: Historial Local de Diagnósticos
Guarda en el teléfono todos los análisis, con fecha, hora, clasificación y severidad total. Cada reporte se puede abrir de nuevo o eliminar.

| Mis reportes anteriores |
|:---:|
| ![Historial](manual/assets/app_11_historial.png) |

---

### Módulo 10: Alertas Fitosanitarias
Avisa cuando un fruto supera los umbrales de severidad e incluye consejos agronómicos; por ejemplo, revisar el lote cuando varios frutos muestren severidad mayor al 10 %.

| Alertas y notificaciones |
|:---:|
| ![Alertas](manual/assets/app_12_alertas.png) |

---

### Módulo 11: Perfil, Configuración y Personalización
El perfil reúne los datos del productor (nombre, rol, ubicación, hectáreas y contacto). En **Configuración** se elige el idioma (**Español** o **Inglés**), el tema visual (**Verde campo** o **Morado gulupa**) y la resolución de cámara y procesamiento.

| Perfil de usuario | Configuración y preferencias |
|:---:|:---:|
| ![Perfil](manual/assets/app_13_perfil.png) | ![Configuración](manual/assets/app_14_configuracion.png) |

---

### Módulo 12: Guía de Toma de Fotografías
Instrucciones para obtener fotos comparables: un solo fruto por foto, retirar el polvo o la humedad sin frotar la cáscara, preferir luz natural difusa y evitar el sol directo y los reflejos.

| Instrucciones de uso |
|:---:|
| ![Instrucciones](manual/assets/app_15_instrucciones.png) |

---

### Módulo 13: Acerca de Nosotros
Presenta la misión de la herramienta y al equipo: GulupaScan es resultado de la tesis de maestría de **Luis Alberto Castillo Sanabria** (autor y desarrollador principal), con los coautores, estudiantes de la Universidad Nacional de Colombia, y el profesor asociado Joaquín Guillermo Ramírez-Gil, con el apoyo del **Laboratorio de Agrocomputación y Análisis Epidemiológico** de la Facultad de Ciencias Agrarias. Ver la [sección 2](#2-autoría-equipo-y-apoyo-institucional).

| Acerca de nosotros |
|:---:|
| ![Acerca](manual/assets/app_16_acerca.png) |

---

## 8. Versión iOS

La versión iOS (SwiftUI) tiene los mismos módulos y usa los mismos modelos, umbrales y cálculo de severidad. Se probó en el **simulador de iPhone 18 Pro** (iOS 27.2) con las cinco fotos de prueba: la severidad coincide con la de Android con una diferencia máxima de 0,3 puntos (ver la [sección 6](#6-desempeño-del-modelo)).

![Android arriba, iOS abajo](manual/assets/android_ios_pantallas.png)

*Arriba, Android (emulador de Pixel 8); abajo, iOS (simulador de iPhone): captura, lesiones segmentadas, clasificación, detalles técnicos, desempeño medido e historial.*

| Perfil (iOS) |
|:---:|
| ![Perfil iOS](manual/assets/ios_01_pantalla.png) |

> [!NOTE]
> En un simulador, la exactitud es la de un teléfono, porque el modelo y el cálculo son los mismos; los tiempos, en cambio, son los del computador donde corre el simulador. La guía paso a paso para correr la app en los emuladores está en [`GUIA_SIMULACION_ANDROID_IOS.md`](GUIA_SIMULACION_ANDROID_IOS.md).

---

## 9. Arquitectura de Software y Código Fuente

### Android (`app/`)
- **`MainActivity.kt`**: navegación con Jetpack Compose, temas e idioma en tiempo real ([`LocalizedContext`](../app/src/main/java/co/edu/unal/gulupascan/MainActivity.kt)).
- **`CameraScreen.kt`**: CameraX 1.4 y selector de resolución [`AnalysisResolution`](../app/src/main/java/co/edu/unal/gulupascan/ui/screens/CameraScreen.kt).
- **`OnnxAnalyzer.kt`**: la cadena de análisis con ONNX Runtime Android 1.20 (CPU, 4 hilos): Modelo A, recorte con fondo gris 114, Modelo B, plan B, decodificación de máscaras y severidad.
- **`ModeloInfo.kt`**: pesos y métricas del modelo que muestra la app; lo genera `entrenamiento/codigo/13_assets_app.py`.
- **`PdfReportGenerator.kt`**: reporte técnico en PDF.

### iOS (`iosApp/`)
- **`GulupaScanApp.swift`**: ciclo de vida SwiftUI, vistas y navegación por pestañas.
- **`GulupaAnalyzer.swift`**: la misma cadena en Swift con ONNX Runtime (paquete de Swift Package Manager; el módulo se importa como `OnnxRuntimeBindings`).
- **`ModeloInfo.swift`**: pesos y métricas del modelo, generado por el mismo script que la versión Android.

### Modelos
- `app/src/main/assets/` e `iosApp/GulupaScan/Resources/`: `gulupa_fruto.onnx`, `gulupa_lesiones.onnx` y sus metadatos (`metadata_*.json`, con el `sha256`).
- Fichas técnicas: [`models/MODELO_A_FRUTO.md`](../models/MODELO_A_FRUTO.md) y [`models/MODELO_B_LESIONES.md`](../models/MODELO_B_LESIONES.md).

---

## 10. Instrucciones de Compilación y Ejecución

Los modelos se guardan con **Git LFS**. Después de clonar, ejecute `git lfs pull`; si no, los `.onnx` quedan como archivos de texto de pocos bytes y la app no puede analizar.

### Android
```bash
# Compilar el APK de depuración
./gradlew app:assembleDebug

# Instalar y abrir en el teléfono conectado o en el emulador
adb install -r app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n co.edu.unal.gulupascan/.MainActivity
```

### iOS (macOS con Xcode)
```bash
cd iosApp
xcodebuild -project GulupaScan.xcodeproj -scheme GulupaScan \
           -destination 'platform=iOS Simulator,name=iPhone 18 Pro' build
```
También se puede abrir `iosApp/GulupaScan.xcodeproj` en Xcode, elegir un simulador de iPhone y pulsar **Run**. Los pasos completos, con las capturas esperadas, están en [`GUIA_SIMULACION_ANDROID_IOS.md`](GUIA_SIMULACION_ANDROID_IOS.md).

### Regenerar las imágenes y los formatos de este manual
```bash
python scripts/generar_manual.py                  # imágenes del pipeline (sección 4 y 5)
python scripts/generar_documentos_completos.py    # HTML, PDF y Word de este manual
```

---
*Manual de GulupaScan 0.4.0. Las imágenes del pipeline se generan con los modelos ONNX de la app; las capturas son de la app en el emulador de Pixel 8.*
