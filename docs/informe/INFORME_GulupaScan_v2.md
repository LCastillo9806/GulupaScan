> Copia en Markdown del informe vivo (https://claude.ai/artifact/AWdEDnrYDsVrKo6eiHHqXm), exportada el 2026-12-09. Las figuras están en `entrenamiento/figuras/`. Si el informe vivo cambia, esta copia queda desactualizada.

# GulupaScan v2: segmentación de daños epidérmicos y estimación de severidad en gulupa

Dec 9, 2026 · @Luis Alberto Castillo

## Resumen

YOLO26n-seg a 640 px es el modelo elegido para la aplicación GulupaScan. En el conjunto de prueba (109 frutos) segmenta el fruto con IoU 0,993 y estima la severidad con CCC 0,884 \[IC 95 % 0,80–0,94\] y un error absoluto medio de 5,3 puntos porcentuales. Corre en 60 ms por imagen en CPU y pesa 10,6 MB en ONNX.

El conjunto tiene 883 imágenes de gulupa (*Passiflora edulis* f. *edulis*) anotadas con polígonos para cuatro clases: fruto, antracnosis, mancha de aceite y roña (1861 lesiones en total). Antes de entrenar se eliminaron dos fuentes de sesgo:

- **Fuga entre particiones:** había ráfagas de fotos casi idénticas repartidas entre entrenamiento y prueba. Se agruparon por nombre de archivo y hash perceptual, y 54 imágenes pasaron a entrenamiento.
- **Anotaciones erróneas:** se corrigieron dos polígonos que cubrían el fruto entero o la imagen completa.

Se compararon siete configuraciones de segmentación de instancias. Seis son modelos de una etapa: YOLO26, YOLO11 y YOLOv8 en tamaños nano y small, a 640 px. La séptima es una cadena de dos etapas: YOLO26n segmenta el fruto, el fondo se elimina y YOLO26s segmenta las lesiones sobre el recorte a 1024 px. Las métricas, todas sobre la partición de prueba, son:

- precisión media estilo COCO;
- IoU y Dice de píxel;
- concordancia de la severidad (% del fruto dañado) con la anotación;
- intervalos de confianza por *bootstrap*.

Los dos mejores fueron YOLO26n y la cadena de dos etapas:

- **YOLO26n:** mAP50-95 de lesiones 0,312 y mIoU de lesiones 0,581.
- **Cadena de dos etapas:** error de severidad 4,65 pp, CCC 0,898 y κ ponderado de grados 0,880.

Una prueba pareada por *bootstrap* (2000 remuestreos) no encontró diferencias significativas en ninguna métrica (p ≥ 0,08). Sin embargo, YOLO26n es 10 veces más rápido en CPU y 5 veces más liviano.

La roña se detecta bien (AP50 0,74; Dice de píxel 0,88). Antracnosis y mancha de aceite son el cuello de botella (AP50 ≈ 0,2), y el 25 % de los píxeles de mancha de aceite se confunden con antracnosis. Aun así, la severidad total se estima bien, porque el área dañada se detecta aunque su tipo se confunda.

El modelo elegido corre dentro de GulupaScan 0.4.0 (Android e iOS), sin conexión, exportado a ONNX con la NMS en el grafo. En la cadena completa de la app, con el localizador de fruto y el recorte sobre gris, la severidad concuerda con la anotada con CCC 0,892, frente a 0,143 de la versión anterior. En un emulador de Pixel 8 analiza una foto en unos 0,3 s.

## Introducción

Los daños epidérmicos deprecian la gulupa de exportación. Antracnosis, mancha de aceite y roña dejan lesiones en la cáscara que reducen la categoría comercial del fruto, aunque la pulpa esté intacta. Hoy la inspección es visual, y la severidad (el porcentaje de la superficie afectada) se estima a ojo, con poca repetibilidad entre evaluadores.

Medir la severidad exige delimitar cada píxel, no solo detectar el daño. La severidad es un cociente de áreas: tejido con lesión sobre tejido del fruto. Por eso el problema es de segmentación en tres pasos:

1. separar el fruto del fondo;
2. separar el tejido sano del dañado;
3. asignar cada lesión a su enfermedad.

Un clasificador por imagen o un detector de cajas no da esa medida.

Este informe compara arquitecturas de segmentación de instancias para esa tarea y elige la que se integrará en la aplicación móvil GulupaScan. Los objetivos fueron cuatro:

1. Construir un conjunto de evaluación libre de fugas entre particiones.
2. Comparar familias recientes de YOLO-seg (YOLO26, YOLO11, YOLOv8) y una cadena de dos etapas, que primero quita el fondo y luego segmenta las lesiones.
3. Evaluar la detección y la segmentación de lesiones, y la concordancia de la severidad estimada con la anotada.
4. Elegir el modelo para el despliegue según exactitud, velocidad y tamaño, integrarlo en la app y medir su exactitud y su costo en el teléfono.

## Materiales y métodos

### Conjunto de datos

Se usaron 883 fotografías de gulupa anotadas en Roboflow (versión 2) con polígonos de cuatro clases: fruto, antracnosis, mancha de aceite y roña. Las imágenes llegan recortadas al fruto, con el fondo gris uniforme (RGB 114). Se descartaron dos cajas de una clase espuria sin significado. Cada fruto lleva un polígono de contorno, y sobre él se anotan las lesiones como instancias independientes.

La partición final fue de 690 imágenes de entrenamiento, 84 de validación y 109 de prueba. Todas las métricas se informan sobre prueba, que no se usó para elegir épocas ni hiperparámetros.

### Control de fuga entre particiones

El conjunto contenía ráfagas: varias fotos del mismo fruto tomadas con segundos de diferencia. Dos imágenes se consideraron del mismo grupo si cumplían las tres condiciones siguientes:

1. Tienen la misma clase.
2. Tienen nombres de archivo próximos: diferencia ≤ 5 en la numeración IMG\_xxxx o ≤ 60 s en la marca de hora.
3. Su distancia de hash perceptual (pHash) es ≤ 12.

Los grupos se cerraron por unión transitiva. Los 54 grupos que cruzaban particiones se movieron completos a entrenamiento, para que ningún fruto de prueba tuviera una foto gemela en entrenamiento.

### Correcciones de anotación

Una revisión de áreas anómalas encontró dos polígonos erróneos, que se eliminaron:

- una mancha de aceite que cubría el fruto entero (IoU 0,99 con el contorno) en un fruto con roña;
- una roña que cubría el 100 % de la imagen, incluido el fondo.

### Definición de severidad

La severidad de un fruto es la fracción de su área cubierta por lesiones:

```latex
\mathrm{Sev}\,(\%) = 100 \cdot \frac{\left|\left(L_{a} \cup L_{m} \cup L_{r}\right) \cap F\right|}{|F|}
```

F es la máscara del fruto, y L con subíndice a, m o r es la unión de las máscaras de antracnosis, mancha de aceite o roña. La severidad por daño se calcula igual con la máscara de cada clase. Para el análisis ordinal se usaron cinco grados: 0 %, (0, 5\], (5, 25\], (25, 50\] y más de 50 %.

### Modelos comparados

| Configuración | Entrada | Parámetros (M) | GFLOPs | Idea |
| --- | --- | --- | --- | --- |
| YOLO26n-seg | 640 px | 3,08 | 10,4 | Una etapa, 4 clases |
| YOLO26s-seg | 640 px | 11,44 | 37,3 | Una etapa, 4 clases |
| YOLO11n-seg | 640 px | 2,86 | 9,9 | Una etapa, 4 clases |
| YOLO11s-seg | 640 px | 10,08 | 33,2 | Una etapa, 4 clases |
| YOLOv8n-seg | 640 px | 3,39 | 12,0 | Una etapa, 4 clases |
| YOLOv8s-seg | 640 px | 11,79 | 40,2 | Una etapa, 4 clases |
| Dos etapas: YOLO26n → YOLO26s | 640 px + 1024 px | 14,52 | 107,0 | Fruto, quitar el fondo, lesiones sobre el recorte |

En la cadena de dos etapas, la etapa A (YOLO26n-seg, 640 px) segmenta el fruto. La imagen se recorta a su caja con un margen del 3 % y los píxeles fuera de la máscara se pintan de gris. La etapa B (YOLO26s-seg, 1024 px) segmenta las tres lesiones sobre ese recorte, y sus máscaras se devuelven a las coordenadas originales. La etapa B se entrenó con recortes generados con la máscara anotada, así que ve frutos sin fondo y a mayor resolución relativa.

### Entrenamiento

Todos los YOLO partieron de pesos preentrenados en COCO (Ultralytics 8.4.193) y compartieron la misma configuración:

- **Optimización:** hasta 150 épocas, parada temprana con paciencia 40, tasa de aprendizaje coseno, semilla 0.
- **Lote:** 8, o 4 a 1024 px.
- **Aumentos geométricos:** rotación ±180°, volteos horizontal y vertical, escala ±30 %.
- **Aumentos de color:** tono ±0,01, saturación ±0,4, brillo ±0,3.
- **Mezcla de imágenes:** mosaico, desactivado en las últimas 15 épocas, y copy-paste 0,1.

Se guardó el punto de mayor fitness en validación. El hardware fue una NVIDIA RTX 3060 de 12 GB.

### Métricas y estadística

Todas las métricas se calcularon con un evaluador propio, idéntico a pycocotools en las cuatro clases:

- **Instancias:** precisión media de máscaras estilo COCO (101 puntos, IoU 0,50:0,95, hasta 100 detecciones). Se informa como mAP50 y mAP50-95, por clase y como promedio de las tres lesiones ("lesiones"). Precisión, sensibilidad y F1 se calcularon con confianza 0,25 e IoU 0,5, el umbral de despliegue.
- **Píxeles:** IoU y Dice por clase, y matriz de confusión de 5 clases (fondo, sano y las tres lesiones).
- **Severidad:**
  - error absoluto medio (MAE) y RMSE, en puntos porcentuales;
  - R² y coeficiente de concordancia de Lin (CCC);
  - análisis de Bland–Altman;
  - κ de Cohen con ponderación cuadrática sobre los cinco grados.
- **Diagnóstico del fruto:** el daño dominante, el de mayor área, comparado con el anotado.

Los IC 95 % son percentiles de 500 remuestreos *bootstrap* por imagen. Los dos mejores modelos se compararon con un *bootstrap* pareado de 2000 remuestreos sobre las mismas imágenes, con p bilateral.

La eficiencia se midió con la máquina libre, sobre el modelo exportado a ONNX: latencia por imagen en CPU con ONNX Runtime 1.32 y 4 hilos, tamaño del archivo, parámetros y GFLOPs. En la cadena de dos etapas se suman ambas etapas.

## Resultados

### Características del conjunto anotado

El conjunto está dominado por tejido sano, y las tres lesiones difieren en un orden de magnitud de tamaño.

- **Área:** los 886 frutos suman 440 033 209 píxeles, de los cuales el 82,3 % es tejido sano.
- **Píxeles por lesión:** antracnosis 9,7 % (42 829 618 px), mancha de aceite 6,9 % (30 396 063 px) y roña 1,1 % (4 928 602 px).
- **Instancias:** la roña es la lesión más numerosa (796) pero la más pequeña, con una mediana de 0,48 % del fruto. La antracnosis es la menos numerosa (474) pero la más extensa: ocupa una mediana del 31,7 % de los frutos que afecta.
- **Frutos según el daño:** 218 sin daño, 157 solo con antracnosis, 215 solo con mancha de aceite, 230 solo con roña y 63 con daños combinados.

La partición de validación tiene pocas lesiones de antracnosis (13 instancias), lo que hace inestable elegir el mejor punto de entrenamiento para esa clase.

![Figura 1. Conjunto anotado](../../entrenamiento/figuras/Figura1_dataset.png)

*Figura 1. Conjunto anotado. (a) Instancias por clase y partición. (b) Frutos según el daño anotado. (c) Píxeles anotados por clase y partición, en escala logarítmica, con el número exacto junto a cada barra y el total (Σ) junto a cada clase. (d) Composición del área total de fruto. (e) Tamaño de cada lesión en % del fruto (escala log; punto = mediana, barra = rango intercuartílico). (f) Severidad por fruto afectado, total y por clase (línea = mediana).*

![Figura 2. Ejemplos anotados](../../entrenamiento/figuras/Figura2_ejemplos_anotados.png)

*Figura 2. Ejemplos anotados: fruto sano, antracnosis, mancha de aceite, roña y daños combinados. Arriba, la imagen; abajo, el contorno del fruto (verde) y las lesiones. Debajo de cada ejemplo se indican la severidad por clase, el número de lesiones y la severidad total.*

### De la imagen a la severidad

La Figura 3 muestra la cadena completa con el modelo elegido: segmentación del fruto, eliminación del fondo, instancias de lesión, mapa de tejido sano frente a dañado y severidad. En los cuatro tipos de daño simple, la severidad estimada quedó a menos de 4 pp de la anotada. En el ejemplo combinado la severidad total coincide (25,2 % frente a 26,1 %), pero la lesión de antracnosis se asignó a mancha de aceite: es el error típico del modelo.

![Figura 3. Cadena de segmentación y severidad](../../entrenamiento/figuras/Figura3_cadena_segmentacion_severidad.png)

*Figura 3. Cadena de segmentación y cálculo de severidad con YOLO26n-seg en imágenes de prueba. Columnas: (1) imagen de entrada; (2) máscara del fruto; (3) recorte sin fondo; (4) instancias de lesión; (5) tejido sano (verde claro) frente a tejido dañado por clase; (6) severidad estimada frente a anotada, desglosada por daño.*

### Comparación de los siete modelos

Las siete configuraciones quedaron en un rango estrecho de mAP50-95 de lesiones (0,280–0,312), con intervalos de confianza solapados. YOLO26n obtuvo el valor más alto con el segundo modelo más pequeño. Los modelos small no superaron a los nano: con 690 imágenes de entrenamiento, la capacidad adicional no se tradujo en precisión. Todos separan el fruto del fondo casi perfectamente (AP50-95 del fruto 0,98; IoU de píxel 0,993–0,996).

| Modelo | mAP50-95 lesiones | mIoU lesiones | IoU fruto | MAE severidad (pp) | CCC severidad | κw grados | CPU ONNX (ms) | ONNX (MB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **YOLO26n-seg** | **0,312** | **0,581** | 0,994 | 5,27 | 0,884 | 0,860 | **60** | **10,6** |
| YOLO26s-seg | 0,308 | 0,457 | 0,993 | 5,50 | 0,849 | 0,797 | 196 | 39,8 |
| Dos etapas YOLO26n → YOLO26s | 0,308 | 0,511 | **0,996** | **4,65** | **0,898** | **0,880** | 614 | 50,7 |
| YOLOv8s-seg | 0,304 | 0,511 | 0,996 | 5,79 | 0,856 | 0,877 | 217 | 45,2 |
| YOLOv8n-seg | 0,299 | 0,462 | 0,995 | 6,26 | 0,849 | 0,829 | 73 | 13,2 |
| YOLO11s-seg | 0,295 | 0,509 | 0,996 | 5,74 | 0,858 | 0,784 | 191 | 38,7 |
| YOLO11n-seg | 0,280 | 0,478 | 0,994 | 5,43 | 0,856 | 0,791 | 68 | 11,1 |

*Tabla 1. Comparación en la partición de prueba (109 imágenes), ordenada por mAP50-95 de lesiones. Negrita: mejor valor de cada columna. Latencia por imagen con ONNX Runtime en CPU, 4 hilos.*

![Figura 4. Precisión frente a costo](../../entrenamiento/figuras/Figura4_precision_vs_eficiencia.png)

*Figura 4. Precisión frente a costo. (a) mAP50-95 de lesiones y (b) CCC de severidad frente a la latencia ONNX en CPU (escala log). Barras: IC 95 % por bootstrap. Color: familia; círculo: nano; cuadrado: small o dos etapas.*

### Desempeño por clase

La dificultad está en la clase, no en la arquitectura: los siete modelos ordenan las clases igual. Con YOLO26n:

| Clase | AP50 | AP50-95 | Precisión | Sensibilidad | IoU de píxel | Dice de píxel |
| --- | --- | --- | --- | --- | --- | --- |
| Fruto | 0,980 | 0,980 | 1,000 | 0,982 | 0,993 | 0,997 |
| Roña | 0,744 | 0,541 | 0,784 | 0,630 | 0,779 | 0,876 |
| Mancha de aceite | 0,248 | 0,196 | 0,647 | 0,234 | 0,620 | 0,765 |
| Antracnosis | 0,219 | 0,198 | 0,400 | 0,238 | 0,343 | 0,511 |

*Tabla 2. Métricas por clase de YOLO26n-seg en prueba (confianza 0,25, IoU 0,5 para precisión y sensibilidad).*

La roña, con lesiones pequeñas, de borde nítido y color contrastante, alcanza un Dice de píxel de 0,88. Antracnosis y mancha de aceite son lesiones grandes y amorfas cuyo borde es difícil de fijar, y la Figura S4 muestra cómo se mezclan:

- de los píxeles de mancha de aceite, el 60,6 % se clasifica bien, el 25,1 % se asigna a antracnosis y el 12,9 % a tejido sano;
- de los píxeles de antracnosis, el 65,9 % se clasifica bien y el 26,4 % se asigna a tejido sano.

Las lesiones menores al 1 % del fruto casi no se recuperan en esas dos clases (Figura S3).

![Figura 5. Métricas por clase](../../entrenamiento/figuras/Figura5_metricas_por_clase.png)

*Figura 5. Métricas por clase para los siete modelos: (a) AP50, (b) AP50-95 de máscara y (c) IoU de píxel.*

### Concordancia de la severidad

La severidad total se estima mejor que el tipo de lesión, porque un píxel dañado mal clasificado sigue contando como dañado. Los dos mejores modelos concuerdan así con la anotación:

|  | YOLO26n-seg | Dos etapas |
| --- | --- | --- |
| CCC \[IC 95 %\] | 0,884 \[0,80–0,94\] | 0,898 \[0,78–0,96\] |
| MAE (pp) | 5,27 | 4,65 |
| Sesgo (pp) | +0,4 | +1,5 |
| Límites de acuerdo al 95 % (pp) | ±22,9 | ±21,3 |
| Frutos en el grado correcto | 80,7 % | 81,7 % |

Los errores grandes se concentran en pocos frutos con lesiones extensas y difusas, donde el modelo omite o sobredimensiona una mancha (Figura 7).

![Figura 6. Concordancia de la severidad](../../entrenamiento/figuras/Figura6_severidad_concordancia.png)

*Figura 6. Concordancia de la severidad. (a, b) Severidad estimada frente a anotada; línea discontinua = identidad; color = daño anotado. (c, d) Bland–Altman: diferencia frente a media, con sesgo y límites de acuerdo al 95 %.*

### Comparación de los dos mejores modelos

Ninguna diferencia entre YOLO26n y la cadena de dos etapas fue estadísticamente significativa.

| Métrica | YOLO26n | Dos etapas | Diferencia (n − 2 etapas) \[IC 95 %\] | p |
| --- | --- | --- | --- | --- |
| mAP50-95 lesiones | 0,312 | 0,308 | +0,004 \[−0,022; +0,028\] | 0,74 |
| mAP50 lesiones | 0,404 | 0,390 | +0,014 \[−0,015; +0,045\] | 0,33 |
| mIoU lesiones | 0,581 | 0,511 | +0,070 \[−0,010; +0,144\] | 0,08 |
| MAE severidad (pp) | 5,27 | 4,65 | +0,62 \[−0,56; +1,89\] | 0,32 |
| CCC severidad | 0,884 | 0,898 | −0,014 \[−0,074; +0,047\] | 0,60 |

*Tabla 3. Prueba pareada por bootstrap (2000 remuestreos de las 109 imágenes de prueba).*

La cadena de dos etapas mejora la roña pequeña gracias a la mayor resolución relativa: la sensibilidad para lesiones menores al 0,05 % del fruto sube de 0,29 a 0,43 (Figura S3). En cambio, confunde más mancha de aceite con antracnosis (43 % de los píxeles, frente a 25 %).

En el diagnóstico del fruto por daño dominante, YOLO26n acertó el 83,5 % (F1 macro 0,822) y la cadena el 78,0 % (F1 macro 0,772) (Figura S5).

![Figura 7. Comparación cualitativa](../../entrenamiento/figuras/Figura7_comparacion_cualitativa.png)

*Figura 7. Casos de mayor desacuerdo entre los dos modelos: imagen, anotación, YOLO26n y dos etapas, con la severidad total de cada uno.*

## Elección del modelo para la aplicación

GulupaScan usará YOLO26n-seg a 640 px. La cadena de dos etapas estima la severidad 0,6 pp mejor, pero la diferencia no es significativa (p = 0,32) y cuesta mucho en el teléfono:

| Criterio | YOLO26n-seg | Dos etapas | Ventaja |
| --- | --- | --- | --- |
| Precisión de lesiones (mAP50-95) | 0,312 | 0,308 | Empate (p = 0,74) |
| Concordancia de severidad (CCC) | 0,884 | 0,898 | Empate (p = 0,60) |
| Diagnóstico por daño dominante | 83,5 % | 78,0 % | YOLO26n |
| Latencia ONNX en CPU | 60 ms | 614 ms | YOLO26n, 10 veces más rápido |
| Tamaño ONNX | 10,6 MB | 50,7 MB (dos archivos) | YOLO26n, 5 veces más liviano |
| Complejidad de integración | Un modelo, una inferencia | Dos modelos, recorte y reproyección | YOLO26n |

En la aplicación, la severidad se calcula con las máscaras del fruto y de las lesiones, tal como se definió en Métodos. La exportación que usa la app y su exactitud dentro del teléfono se describen en la sección siguiente.

El tipo de daño debería mostrarse junto con la confianza, y la combinación antracnosis/mancha de aceite debería advertirse como menos fiable, porque es donde el modelo más se confunde.

La cadena de dos etapas sigue siendo la opción si un análisis futuro prioriza la roña incipiente, donde detecta más lesiones pequeñas.

## Aplicación móvil

GulupaScan 0.4.0 ejecuta el modelo elegido dentro del teléfono, sin conexión, y entrega la severidad por tipo de daño en unos 0,3 s por foto en un emulador de Pixel 8. Esta sección describe la arquitectura de la app, la exportación del modelo, su exactitud dentro de la app y su costo en el dispositivo.

### Arquitectura y funcionamiento

La app existe en dos versiones nativas que comparten los modelos, los umbrales y el cálculo de severidad:

| Capa | Android | iOS |
| --- | --- | --- |
| Interfaz | Kotlin, Jetpack Compose, Material 3 | Swift, SwiftUI |
| Cámara y galería | CameraX, selector de fotos | AVFoundation, PhotosPicker |
| Inferencia | ONNX Runtime Android 1.20, CPU, 4 hilos | ONNX Runtime (Swift Package Manager) |
| Análisis | `OnnxAnalyzer.kt` | `GulupaAnalyzer.swift` |
| Versión mínima | Android 8.0 (API 26) | iOS 16 |

El análisis encadena dos modelos ONNX. El modelo A (YOLO26n-seg a 480 px, int8, 3,1 MB), heredado de la versión 0.3.0, localiza el fruto en la foto. La app recorta el fruto con un margen del 10 % y pinta de gris (114, 114, 114) todo lo que queda fuera de su máscara: es el mismo fondo con el que se entrenó el modelo B. El modelo B es el YOLO26n-seg elegido en este trabajo (640 px, fp32, 10,7 MB); segmenta el fruto y las tres lesiones sobre ese recorte.

La severidad se calcula con la fórmula de la sección de métodos sobre las máscaras de B. Un fruto con severidad total menor que 0,5 % se informa como sano. Si no, la app muestra la lesión de mayor área, el porcentaje por tipo, un grado de 1 a 10 y las máscaras superpuestas a la foto. La categoría comercial sigue la severidad total: sano (< 0,5 %), Categoría I (< 10 %), Categoría II (10–30 %) y descarte (≥ 30 %). Cada análisis guarda sus tiempos por etapa, la resolución y el tamaño del recorte.

**Plan B.** Si el modelo A no encuentra el fruto, el modelo B analiza la foto completa. El resultado se acepta solo si B detecta el fruto con confianza ≥ 0,5; en otro caso la app pide repetir la foto. En la partición de prueba, cuyas fotos ya vienen recortadas sobre gris, el modelo A falló en 28 de 109 fotos y el plan B las recuperó.

La foto se reduce antes del análisis según la resolución elegida por el usuario: baja (lado máximo 640 px), media (1024 px), alta (2048 px), original, o «ultra», que suma cuatro cuadrantes superpuestos del recorte.

```mermaid
flowchart LR
  F[Foto] --> R[Reducir según la resolución elegida]
  R --> A[Modelo A: localiza el fruto<br/>YOLO26n-seg 480 px, int8, 3,1 MB]
  A -- fruto encontrado --> C[Recorte +10 %<br/>fondo gris 114]
  A -- sin fruto --> P[Plan B: foto completa]
  C --> B[Modelo B: fruto y lesiones<br/>YOLO26n-seg 640 px, fp32, 10,7 MB]
  P --> B
  B --> S[Severidad por tipo de daño<br/>y categoría comercial]
```

*Figura 8. Cadena de análisis en el teléfono · 2 modelos ONNX, 1 plan B*

El modelo B (resaltado) es el YOLO26n-seg de este trabajo; si el modelo A no ve el fruto, la foto completa va directo al modelo B.

### Exportación a ONNX y paridad con PyTorch

El modelo se exportó a ONNX (opset 17) con la supresión de no máximos (NMS) dentro del grafo, en precisión fp32. Así reproduce al modelo PyTorch evaluado en este informe: la diferencia media de severidad por foto es 0,36 pp.

YOLO26 ofrece dos cabezas de detección. La cabeza «uno a uno» no necesita NMS y fue la que usó la versión 0.3.0 de la app. La cabeza «uno a muchos» requiere NMS y es la que se usó al entrenar y evaluar. Ambas exportaciones entregan la misma salida (300 detecciones × 38 valores y 32 prototipos de máscara de 160 × 160), de modo que la app las lee sin cambios, pero no rinden igual:

| Exportación (partición de prueba) | Tamaño | mAP50-95 lesiones | Severidad CCC | Severidad MAE (pp) | IoU de máscaras frente a PyTorch | Diferencia de severidad frente a PyTorch (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Uno a uno, fp32 | 10,6 MB | 0,283 | 0,810 | 6,82 | 0,87 | 4,37 |
| **Uno a muchos + NMS, fp32 (app)** | **10,7 MB** | **0,311** | **0,885** | **5,32** | **0,98** | **0,36** |
| Uno a muchos + NMS, int8 dinámico | 3,2 MB | 0,309 | 0,873 | 5,55 | 0,93 | 1,26 |

*Tabla 4. Exportaciones ONNX de YOLO26n-seg evaluadas sobre las fotos de prueba, sin el modelo A. La paridad compara las máscaras por clase y la severidad de cada foto con las del modelo PyTorch tal como se evaluó en este informe (con NMS), al umbral de confianza de la app (0,25). La NMS exportada usa confianza mínima 0,001 e IoU 0,7; la app filtra luego a 0,25.*

La cuantización dinámica a int8 reduce el archivo 3,3 veces, pero triplica la diferencia de severidad frente a PyTorch y en la CPU x86 resultó más lenta (198 ms frente a 131 ms por foto). La app usa fp32; el int8 queda como opción si el tamaño de la descarga llega a importar más que la exactitud.

### Exactitud de la cadena completa de la app

Con el modelo nuevo, la severidad que entrega la app concuerda con la anotada con CCC 0,892, frente a 0,143 de la versión 0.3.0. La cadena se midió con una réplica en Python de `OnnxAnalyzer.kt` (mismo recorte, mismo relleno, mismos umbrales) sobre las 109 fotos de prueba.

| Cadena (partición de prueba) | mAP50-95 lesiones | mIoU lesiones | IoU fruto | Severidad MAE (pp) | CCC | κ ponderado | Exactitud de grado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| App 0.3.0: modelo A + modelo B anterior (pseudoetiquetas) | 0,044 | 0,195 | 0,589 | 16,32 | 0,143 | 0,100 | 36,7 % |
| **App 0.4.0: modelo A + YOLO26n-seg + plan B** | **0,319** | **0,581** | **0,963** | **5,15** | **0,892** | **0,863** | **79,8 %** |
| YOLO26n-seg solo, PyTorch (Tabla 1) | 0,312 | 0,581 | 0,993 | 5,27 | 0,884 | 0,860 | 80,7 % |

*Tabla 5. Exactitud de la cadena de la app. IC 95 % de la versión 0.4.0 por bootstrap de imágenes: mAP50-95 lesiones 0,275–0,398; MAE 3,5–7,0 pp; CCC 0,82–0,94. La exactitud de grado usa los cinco grados de la sección de métodos.*

La cadena de la app no pierde exactitud frente al modelo evaluado solo: el recorte y el fondo gris reproducen las condiciones de entrenamiento. El modelo anterior fallaba porque se entrenó con máscaras automáticas y con otro gris de fondo (128).

Por tipo de lesión, el Dice de píxeles dentro de la app es 0,88 para la roña, 0,78 para la mancha de aceite y 0,49 para la antracnosis, el mismo orden de dificultad de la Figura 5.

### Desempeño en el dispositivo

En un emulador de Pixel 8, la app analiza una foto en 285–318 ms (mediana), según la resolución elegida, y usa unos 400 MB de memoria. La severidad que calcula en Kotlin concuerda con la anotada igual que la réplica en Python (CCC 0,887).

**Protocolo.** Una prueba instrumentada de Android (`BenchmarkInstrumentedTest`) recorre las 109 fotos de prueba con la clase de análisis de la app, sin la interfaz. Corre tres veces, una por resolución: baja, media y alta. Mide la carga de los modelos en el primer análisis, el tiempo de cada modelo y el total por foto, y la memoria del proceso (PSS). También guarda la severidad por tipo. El emulador corre Android 17 (x86\_64, 8 GB de RAM) sobre un Intel Core i9-11900; ONNX Runtime usa la CPU con 4 hilos.

| Resolución | Total por foto, mediana (P25–P75), ms | Modelo A, ms | Modelo B, ms | Carga en frío, ms | Memoria tras la carga, MB | Memoria máxima, MB | Severidad CCC frente a anotada | Diferencia media con Python, pp |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baja (640 px) | 285 (261–383) | 78 | 158 | 880 | 319 | 395 | 0,889 | 1,50 |
| Media (1024 px) | 314 (294–379) | 97 | 146 | 575 | 327 | 407 | 0,887 | 1,39 |
| Alta (2048 px) | 318 (271–400) | 93 | 142 | 540 | 331 | 401 | 0,884 | 1,27 |

*Tabla 6. La app en el emulador Pixel 8, 109 fotos de prueba por resolución. La primera resolución medida (baja) paga además la carga inicial de ONNX Runtime.*

El modelo B ocupa la mitad del tiempo, y el doble en las fotos que pasan por el plan B, porque se ejecuta dos veces (de ahí el cuartil superior del total); el resto se reparte entre el modelo A y el posproceso en Kotlin (decodificar máscaras, recortar y sumar áreas). La resolución apenas cambia el total, porque los dos modelos reciben siempre 480 y 640 px; solo crece el trabajo de reducir la foto y de proyectar las máscaras.

En el 88 % de las fotos (resolución media), la severidad de Kotlin difiere menos de 1 pp de la de Python con el mismo ONNX (Figura 9c). Las diferencias mayores vienen de que Kotlin recorta por la caja del fruto y Python por la extensión de su máscara, y de la interpolación al reducir la foto.

![Figura 9. La app en el emulador](../../entrenamiento/figuras/Figura9_app_emulador.png)

*Figura 9. La app en el emulador Pixel 8 (109 fotos de prueba). (a) Mediana del tiempo por foto, desglosada por etapa, en las tres resoluciones; el punto y la barra negra marcan la mediana y el rango intercuartílico del total. (b) Severidad calculada por la app frente a la anotada, resolución media; color = tipo de daño anotado. (c) Severidad de la app (Kotlin) frente a la réplica en Python con el mismo ONNX. Línea discontinua = concordancia perfecta.*

### Interfaz y prueba en Android e iOS

La Figura 10 muestra el recorrido del usuario en las dos versiones de la app 0.4.0: Android en el emulador de Pixel 8 e iOS en el simulador de iPhone.

- (a) Se toma o se elige la foto.
- (b) La app colorea cada lesión sobre el fruto aislado y da el porcentaje de área por tipo de daño.
- (c) Asigna la categoría comercial y el consejo de manejo.
- (d) Los detalles técnicos muestran los pasos intermedios, las confianzas y el tiempo de cada modelo.
- (e) La sección de desempeño muestra al usuario las cifras de la Tabla 5: CCC 0,89, error medio de 5,2 pp, κ 0,86 y Dice por lesión.
- (f) El historial guarda cada análisis en el teléfono.

Las dos versiones difieren en el diseño de algunas pantallas, pero comparten los modelos, los umbrales y el cálculo de severidad.

Se pasaron por ambas versiones cinco fotos completas, con fondo, una por tipo de caso (Tabla 7):

| Foto | Severidad anotada | Android | iOS | Categoría asignada |
| --- | --- | --- | --- | --- |
| Antracnosis | 26,6 % | 22,7 % | 23,0 % | Daños moderados (II) |
| Mancha de aceite | 24,0 % | 22,3 % | 22,4 % | Daños moderados (II) |
| Antracnosis + mancha | 26,1 % | 24,9 % | 25,1 % | Daños moderados (II) |
| Fruto sano | 0 % | 0 % | 0 % | Sano (Calidad Extra) |
| Roña pequeña | 2,9 % | 0 % | 0 % | Sano (Calidad Extra) |

Tabla 7. Fotos completas analizadas en la app, a resolución alta. Severidad anotada: la del polígono de referencia de cada foto. Android: emulador Pixel 8 (Android 17). iOS: simulador de iPhone 18 Pro (iOS 27.2) en un MacBook Air. Las dos versiones usan el mismo archivo ONNX (mismo SHA-256).

Android e iOS difieren en 0,3 pp como máximo, una diferencia que se atribuye a cómo cada sistema decodifica y reduce la foto. En los cuatro primeros casos la app queda entre 1 y 4 pp por debajo de la anotación, y la categoría coincide con la que daría la severidad anotada. En la foto de roña ninguna de las dos versiones detecta la lesión, de unos pocos milímetros, y el fruto queda como sano: es el límite de tamaño de la Figura S3. En la foto combinada, ambas asignan toda el área a mancha de aceite: es la confusión de la Figura S4.

**Tiempos.** Las cinco fotos se midieron también con la prueba instrumentada de Android, con el PC libre (Figura 11b). En el emulador, cada foto completa (1536 × 2048 píxeles) tarda 280–353 ms: 82–101 ms el modelo A, 101–109 ms el modelo B y el resto en reducir la foto, recortar y calcular. Es el mismo orden de la Tabla 6. En el simulador de iOS, la pantalla de detalles técnicos informa 290–403 ms para el modelo A y 173–285 ms para el modelo B (475–669 ms entre los dos), sin contar el resto del proceso. El modelo A es el que más cambia entre plataformas. Ninguna de las dos cifras es la de un teléfono: el emulador corre en la CPU del PC, y el simulador en la del Mac.

Al probar las dos versiones se corrigieron textos que no coincidían con el modelo nuevo: el peso de los modelos, la leyenda de colores y los rangos de las categorías y del consejo. En iOS se corrigió además el nombre del módulo de ONNX Runtime: con el nombre anterior la app compilaba, pero dejaba el análisis desactivado.

![Figura 10. Pantallas de la app en Android e iOS](../../entrenamiento/figuras/Figura10_pantallas_android_ios.png)

*Figura 10. Pantallas de GulupaScan 0.4.0 con la foto de mancha de aceite. Arriba, Android (emulador Pixel 8); abajo, iOS (simulador de iPhone). (a) Captura con selector de resolución. (b) Lesiones segmentadas y porcentaje de área. (c) Categoría comercial y consejo; en la captura de iOS se ve el rango anterior (5–15 %), corregido después. (d) Detalles técnicos: pasos intermedios, confianzas y tiempos. (e) Métricas de evaluación que ve el usuario. (f) Historial de análisis guardados en el teléfono.*

![Figura 11. Android frente a iOS](../../entrenamiento/figuras/Figura11_android_ios.png)

*Figura 11. Las cinco fotos completas en Android (emulador Pixel 8) e iOS (simulador de iPhone), con el mismo modelo ONNX, a resolución alta. (a) Severidad total: anillo = anotada; puntos = cada plataforma. Las dos plataformas difieren en 0,3 pp como máximo. (b) Tiempo por foto con los modelos ya cargados: modelo A (sólido), modelo B (rayado) y, solo en Android, el resto del proceso (gris). Android: prueba instrumentada con el PC libre. iOS: tiempos que muestra la app en Detalles técnicos.*

### Ajuste de hiperparámetros

Los hiperparámetros de YOLO26n-seg se ajustaron con la búsqueda evolutiva de Ultralytics, solo sobre la partición de validación, para no tocar la de prueba.

- **Búsqueda:** 30 variantes de 30 épocas cada una, AdamW, lote de 16, tasa de aprendizaje coseno. Cada variante muta la mejor encontrada hasta ese momento.
- **Espacio (19 hiperparámetros):** optimización (lr0, lrf, momentum, weight\_decay, warmup\_epochs), pesos de la pérdida (box, cls, dfl) y aumentos de datos (hsv\_h, hsv\_s, hsv\_v, degrees, translate, scale, fliplr, flipud, mosaic, mixup, copy\_paste).
- **Aptitud:** mAP50-95 de cajas + mAP50-95 de máscaras en validación.
- **Modelo final:** YOLO26n-seg reentrenado 150 épocas con la mejor variante, evaluado en prueba con el mismo evaluador y exportado como en la Tabla 4. Para separar el efecto del ajuste del azar del entrenamiento, el modelo ajustado y el de la Tabla 1 se repiten con tres semillas.

**Resultados.** El ajuste no mejoró el modelo. En las corridas cortas, la aptitud subió de 0,801 en la primera variante a 0,924 en la mejor (iteración 22). Reentrenada 150 épocas (T2), esa variante quedó por debajo del modelo sin ajustar (E1). Cada uno se entrenó con tres semillas (0, 1 y 2), que cambian el orden de las fotos y los aumentos aleatorios:

|  | E1, sin ajustar | T2, ajustado | E1, semilla 0 (app) |
| --- | --- | --- | --- |
| mAP50-95 de máscaras en validación | 0,491 ± 0,009 | 0,475 ± 0,003 | 0,498 |
| mAP50-95 lesiones | 0,312 ± 0,010 | 0,291 ± 0,023 | 0,312 |
| mIoU lesiones | 0,507 ± 0,065 | 0,474 ± 0,051 | 0,581 |
| IoU fruto | 0,994 ± 0,000 | 0,993 ± 0,002 | 0,993 |
| Severidad MAE (pp) | 5,47 ± 0,21 | 6,17 ± 0,69 | 5,27 |
| Severidad CCC | 0,867 ± 0,015 | 0,825 ± 0,042 | 0,884 |
| κ ponderado de grados | 0,863 ± 0,010 | 0,789 ± 0,020 | 0,859 |
| Dice de píxel: roña / mancha / antracnosis | 0,88 / 0,60 / 0,45 | 0,85 / 0,58 / 0,42 | 0,88 / 0,77 / 0,51 |

Tabla 8. Modelo sin ajustar (E1) frente al ajustado (T2): media ± desviación estándar de tres semillas en la partición de prueba (109 fotos), salvo la primera fila, que es de validación. La última columna es la corrida que usa la app y la que se informa en las Tablas 1 a 7.

E1 iguala o supera a T2 en todas las métricas. La ventaja es clara en κ (0,863 frente a 0,789) y en validación (0,491 frente a 0,475), donde la brecha es varias veces la desviación entre semillas. En CCC y MAE, T2 varía más entre semillas, y una de ellas (CCC 0,871) alcanza a E1.

La mejor variante usa AdamW con lr0 0,0034, más peso a la pérdida de cajas (box 11,2 frente a 7,5) y menos a la de clase (cls 0,2 frente a 0,5). También usa menos aumentos: rotación casi nula (±0,45° frente a ±180°), mosaico 0,28 en vez de 1,0, sin copy-paste, y escala ±54 %.

Hay dos causas probables de que no se transfiera. Primera: la aptitud se midió a las 30 épocas, cuando el modelo aún no converge, y a esa altura rinde más lo que acelera el aprendizaje (menos aumentos) que lo que generaliza. Segunda: la validación tiene 84 imágenes y 13 lesiones de antracnosis, y elegir entre 30 variantes sobre ella tiende a ajustarse a su ruido.

La app se queda con E1, semilla 0. Es además la mejor de sus tres semillas en severidad (CCC 0,884 frente a 0,857 y 0,858) y en mIoU (0,581 frente a 0,486 y 0,455), así que las cifras de las Tablas 1 a 7 corresponden a una corrida favorable. Con otra semilla, lo esperable es un CCC de 0,87 ± 0,02 y un MAE de 5,5 ± 0,2 pp.

## Discusión y limitaciones

**La severidad es más robusta que el diagnóstico.** El CCC de 0,88 entre severidad estimada y anotada coexiste con un AP50 de 0,2 en antracnosis y mancha de aceite. Las dos cosas son compatibles: el AP exige que cada instancia coincida en clase y en forma (IoU ≥ 0,5), mientras que la severidad solo suma píxeles dañados. Para una aplicación que reporte porcentaje de fruto afectado, el modelo ya es útil. Para un diagnóstico diferencial entre antracnosis y mancha de aceite, todavía no.

**La confusión entre antracnosis y mancha de aceite tiene razón visual.** En estados avanzados ambas son manchas oscuras, hundidas y de borde difuso, y aparecen juntas en el mismo fruto: 63 frutos tienen daños combinados. Además, sus límites son subjetivos: la misma mancha puede anotarse como un polígono grande o como varios pequeños, lo que penaliza el AP aunque el área sea correcta.

**El tamaño de la lesión limita la detección.** Las lesiones menores al 1 % del fruto casi no se recuperan en antracnosis y mancha de aceite. La roña, cuya mediana es 0,48 %, se beneficia de una mayor resolución de entrada: es la única ventaja clara de la cadena de dos etapas.

**Más capacidad no ayudó.** Con 690 imágenes de entrenamiento, los modelos small no superaron a los nano en ninguna familia. El límite parece estar en los datos y en la ambigüedad de la anotación, no en la arquitectura.

### Limitaciones

- **Tamaño de la prueba:** 109 imágenes, con 42 lesiones de antracnosis. Los intervalos de confianza son anchos (mAP50-95 de lesiones ±0,06), y diferencias menores a unos 0,03 no son detectables.
- **Variación entre semillas:** YOLO26n se entrenó con tres semillas; los demás modelos de la Tabla 1, una sola vez. Entre semillas, el mAP50-95 de lesiones varió ±0,010 y el CCC ±0,015, del orden de las diferencias entre familias de la Tabla 1 (0,280–0,312), así que ese orden no es firme. El mIoU de lesiones varió más (±0,065), sobre todo por la mancha de aceite (Dice de 0,49 a 0,77 según la semilla).
- **Validación escasa en antracnosis:** solo 13 instancias, lo que limita la selección del punto de entrenamiento para esa clase.
- **Sin validación externa:** todas las imágenes provienen de la misma campaña de captura y del mismo flujo de recorte con fondo gris. El desempeño con fotos de campo tomadas por el usuario, con fondo real y otra iluminación, está por medir.
- **Referencia de anotación única:** la severidad de referencia sale de una sola anotación por imagen. Sin una segunda anotación independiente no se conoce el acuerdo entre anotadores, que es el techo alcanzable.
- **Evaluación en emuladores:** la latencia de los modelos se midió en la CPU del PC, y la de la app en un emulador de Pixel 8 que corre sobre ese mismo PC (x86\_64). Un teléfono ARM real será más lento, aunque la proporción entre etapas debería mantenerse. La versión de iOS se probó en el simulador de iPhone de un Mac, con cinco fotos. La evaluación del proyecto se hace en estos dos emuladores: la exactitud es la que tendría un teléfono, porque el modelo y el cálculo no cambian, pero los tiempos son los del PC y del Mac.
- **Localizador de fruto heredado:** el modelo A de la app viene de la versión 0.3.0 y no se reentrenó. En las fotos de prueba, ya recortadas sobre gris, falló en el 26 % y el plan B las cubrió; con fotos de campo su tasa de fallo está por medir.

## Conclusiones

1. YOLO26n-seg estima la severidad de daños epidérmicos en gulupa con concordancia alta con la anotación: CCC 0,884, MAE 5,3 pp y κ ponderado de grados 0,86; entre tres semillas de entrenamiento, el CCC es 0,87 ± 0,02. Corre en 60 ms en CPU con 10,6 MB. Dentro de la app (ONNX fp32 con NMS en el grafo) conserva esa exactitud (CCC 0,892 frente a 0,143 de la versión anterior) y analiza una foto en unos 0,3 s en un emulador de Pixel 8.
2. Ni las variantes small ni la cadena de dos etapas mejoraron de forma significativa a YOLO26n. La cadena solo aporta en la roña pequeña, a un costo 10 veces mayor. Tampoco lo mejoró el ajuste evolutivo de hiperparámetros (Tabla 8).
3. La separación fruto/fondo está resuelta (IoU 0,99), y la roña se segmenta bien (Dice 0,88). Antracnosis y mancha de aceite siguen siendo el límite (AP50 ≈ 0,2) por su parecido visual y la ambigüedad de sus bordes.
4. Las mejoras siguientes deben venir de los datos, no del tamaño del modelo:
   - más ejemplos de antracnosis en validación;
   - una revisión fitopatológica de los frutos con ambos daños;
   - un criterio de anotación común para lesiones extensas;
   - una validación externa con fotos de campo.

## Material suplementario

### Tabla S1. Conteo de anotaciones por clase y partición

| Clase | Instancias train | Instancias val | Instancias test | Instancias total | Píxeles train | Píxeles val | Píxeles test | Píxeles total | % del área de fruto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fruto | 691 | 84 | 111 | 886 | 343 123 042 | 41 801 123 | 55 109 044 | 440 033 209 | 100 |
| Tejido sano | — | — | — | — | 281 667 882 | 35 476 994 | 44 907 688 | 362 052 564 | 82,28 |
| Antracnosis | 419 | 13 | 42 | 474 | 38 973 170 | 918 242 | 2 938 206 | 42 829 618 | 9,73 |
| Mancha de aceite | 359 | 91 | 141 | 591 | 19 239 025 | 4 509 858 | 6 647 180 | 30 396 063 | 6,91 |
| Roña | 600 | 69 | 127 | 796 | 3 381 291 | 919 351 | 627 960 | 4 928 602 | 1,12 |
| Total de lesiones | 1378 | 173 | 310 | 1861 | — | — | — | — | 17,72 |

Los píxeles de cada lesión son la unión de sus polígonos dentro del fruto. El tejido sano es el fruto menos la unión de todas las lesiones. Los solapes entre lesiones de distinta clase suman 173 638 píxeles (0,04 % del fruto). El fondo (389 704 449 píxeles) no se incluye.

![Figura S1. Curvas de entrenamiento](../../entrenamiento/figuras/FiguraS1_curvas_entrenamiento.png)

*Figura S1. Curvas de entrenamiento (pérdida de segmentación y mAP50-95 de máscaras en validación) de los seis modelos de una etapa.*

![Figura S2. Curvas precisión-sensibilidad](../../entrenamiento/figuras/FiguraS2_curvas_PR.png)

*Figura S2. Curvas de precisión–sensibilidad por clase de lesión para YOLO26n, YOLO26s y la cadena de dos etapas; los AP50 de cada panel siguen el orden de la leyenda.*

![Figura S3. Sensibilidad según tamaño](../../entrenamiento/figuras/FiguraS3_recall_vs_tamano.png)

*Figura S3. Sensibilidad (IoU ≥ 0,5) según el tamaño de la lesión, en % del fruto, por clase y modelo.*

![Figura S4. Confusión de píxeles](../../entrenamiento/figuras/FiguraS4_confusion_pixeles.png)

*Figura S4. Matrices de confusión de píxeles (fondo, tejido sano y tres lesiones) normalizadas por fila, para los dos mejores modelos.*

![Figura S5. Diagnóstico del fruto](../../entrenamiento/figuras/FiguraS5_diagnostico_fruto.png)

*Figura S5. Diagnóstico del fruto por daño dominante: matrices de confusión de YOLO26n (exactitud 0,835) y de la cadena de dos etapas (0,780).*


![Figura S6. Galería de severidad](../../entrenamiento/figuras/FiguraS6_galeria_severidad.png)

*Figura S6. Galería de prueba con YOLO26n ordenada por severidad dentro de cada tipo de daño: fruto sin fondo y mapa de tejido sano frente a dañado, con la severidad estimada.*

### Reproducibilidad

Los scripts y resultados están en `gulupa_v2/`:

- **Preparación:** `00_preparar.py`, `00b_deduplicar.py` y `00c_corregir.py`.
- **Entrenamiento:** `01_entrenar.py`.
- **Evaluación:** `03_evaluar.py` y `metricas.py`.
- **Eficiencia:** `06_eficiencia.py`.
- **Figuras:** `05_fig_resultados.py`, `07_fig_pipeline.py` y `10_fig_conteos.py`.

Las métricas por imagen quedan en `resultados/regs/`.

Exportación y app:

- Exportación ONNX y réplica de la cadena de la app: 12\_onnx\_app.py.
- Instalación del modelo en Android e iOS (copia el ONNX y genera ModeloInfo.kt y ModeloInfo.swift con las métricas): 13\_assets\_app.py.
- Figura del emulador: 15\_fig\_movil.py, a partir de la prueba instrumentada BenchmarkInstrumentedTest (scripts/benchmark\_emulador.sh en el repositorio de la app).
- Publicación de código, resultados y figuras en los repositorios: 14\_publicar\_repo.py.

El código de entrenamiento, los resultados y las figuras están en la carpeta entrenamiento/ de los repositorios de la app, LCastillo9806/GulupaScan (Android e iOS) y jf-floresriera/gulupascaner (Android), rama feature/modelo-v2-yolo26n. La guía para correr la app en los simuladores y las fotos de prueba de la Tabla 7 están en docs/.
