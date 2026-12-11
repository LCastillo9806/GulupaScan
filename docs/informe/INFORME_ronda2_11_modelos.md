# GulupaScan v2: informe actualizado con los 11 modelos (rondas 1 y 2)

11 de diciembre de 2026 · Luis Alberto Castillo Sanabria, Jesús Enrique Flores-Riera, Diego Humberto Lavado González y Daniel Felipe Ahumada Hernández · Universidad Nacional de Colombia

Este informe amplía el [informe de la ronda 1](INFORME_GulupaScan_v2.md). Las cifras salen de `entrenamiento/resultados/` y las figuras de `entrenamiento/figuras/ronda2/`.

## Resumen

YOLO26n-seg a 640 px sigue siendo el mejor modelo para la app después de comparar 11 modelos en la misma prueba de 109 fotos. Estima la severidad con CCC 0,884 y MAE 5,27 puntos porcentuales (pp), y tarda 27 ms por imagen en GPU. Ninguno de los cuatro modelos de la ronda 2 lo supera en severidad, y todos son de 4 a 14 veces más lentos.

- **Ronda 1 (informe entregado):** YOLOv8, YOLO11 y YOLO26 en tamaños n y s, y la cadena de dos etapas YOLO26n → YOLO26s.
- **Ronda 2 (este informe):** la cadena de dos etapas con YOLO11s, Mask R-CNN R50-FPN v2 y dos modelos semánticos a 1024 px, U-Net ResNet34 y SegFormer-B2.
- **Mask R-CNN** tiene el mejor mAP50-95 de lesiones (0,322), pero la peor severidad: MAE 8,03 pp y CCC 0,756. Es significativamente peor que YOLO26n en MAE (p = 0,038) y en CCC (p = 0,040).
- **U-Net** iguala a YOLO26n en mIoU de lesiones (0,577 frente a 0,581) y tiene el kappa de grados más alto de los 11 (0,888). Es el modelo que menos confunde la mancha de aceite con antracnosis: 8 % de sus píxeles, frente a 25 % en YOLO26n.
- **El modelo híbrido se descarta:** ninguna arquitectura gana en todas las clases, y la mejora de U-Net en antracnosis no paga correr dos modelos en el teléfono.
- **La confusión entre antracnosis y mancha de aceite** aparece en las 11 arquitecturas. Apunta a los datos y la anotación más que al modelo.

## Datos y protocolo de evaluación

Los 11 modelos se entrenaron con los mismos datos y se midieron con el mismo evaluador sobre las mismas 109 fotos de prueba, que ninguno vio durante el entrenamiento.

- **Datos:** GulupaScan v2 en Roboflow, 883 fotos y 886 frutos con 1861 lesiones anotadas a mano. Las clases son fruto, antracnosis, mancha de aceite y roña. El fondo está reemplazado por gris.
- **Partición:** 690 fotos de entrenamiento, 84 de validación y 109 de prueba. Se movieron 54 fotos en ráfaga del mismo fruto a entrenamiento para que ningún fruto quedara en dos particiones.
- **Evaluador único (`03_evaluar.py`):** AP de máscaras calculado igual que pycocotools, IoU y Dice de píxel, F1 de lesiones a IoU ≥ 0,5 y confusión de píxeles.
- **Severidad:** 100 × área de lesiones dentro del fruto / área del fruto. Se compara con la anotada mediante MAE, la concordancia de Lin (CCC) y el kappa ponderado sobre cinco grados (0, ≤ 5, ≤ 25, ≤ 50 y > 50 %).
- **Incertidumbre:** intervalos de confianza del 95 % por bootstrap de imágenes. Cada modelo nuevo se compara con YOLO26n mediante un bootstrap pareado por imagen con 1000 remuestreos.
- **Modelos semánticos:** clasifican cada píxel. Para medirlos con el mismo evaluador, sus lesiones se convierten en instancias por componentes conexos.

## Modelos comparados

Los 11 modelos cubren cuatro maneras de resolver el problema: un detector YOLO de una etapa, una cadena de dos etapas, un detector de dos fases (Mask R-CNN) y la segmentación semántica píxel a píxel.

| Modelo | Tipo | Entrada | Parámetros (M) | Entrenamiento | Ronda |
| --- | --- | --- | --- | --- | --- |
| YOLO26n-seg | Instancias, una etapa | 640 px | 3,1 | 150 épocas, lote 8 | 1 |
| YOLO26s-seg | Instancias, una etapa | 640 px | 11,4 | 150 épocas, lote 8 | 1 |
| YOLO11n-seg / YOLO11s-seg | Instancias, una etapa | 640 px | 2,9 / 10,1 | 150 épocas, lote 8 | 1 |
| YOLOv8n-seg / YOLOv8s-seg | Instancias, una etapa | 640 px | 3,4 / 11,8 | 150 épocas, lote 8 | 1 |
| 2 etapas YOLO26n → YOLO26s | Fruto y luego lesiones sobre el recorte sin fondo | 640 / 1024 px | 14,5 | 80 + 150 épocas | 1 |
| 2 etapas YOLO26n → YOLO11s | Igual, con YOLO11s para las lesiones | 640 / 1024 px | 13,2 | 80 + 150 épocas | 2 |
| Mask R-CNN R50-FPN v2 | Instancias, dos fases (torchvision) | lado menor 800 px | 45,9 | 24 épocas, lote 2, SGD | 2 |
| U-Net ResNet34 | Semántico, 5 clases de píxel | 1024 px | 24,4 | 80 épocas, lote 4 | 2 |
| SegFormer-B2 | Semántico, 5 clases de píxel | 1024 px | 24,7 | 80 épocas, lote 2 × 2 pasos | 2 |

Todos parten de pesos preentrenados (COCO para YOLO y Mask R-CNN, ImageNet para los semánticos). Los semánticos se entrenaron con entropía cruzada ponderada por clase más pérdida Dice. SegFormer acumula gradientes de 2 pasos porque con lote 4 a 1024 px no cabe en los 12 GB de la GPU.

## Resultados globales

La cadena de dos etapas con YOLO26s tiene la mejor severidad (CCC 0,898, MAE 4,65 pp), pero YOLO26n queda a 0,014 de CCC con un cuarto de la latencia, y la diferencia no es significativa. Las tres primeras filas son todas de la familia YOLO26.

| Modelo (ordenado por CCC) | mAP50-95 lesiones | mIoU lesiones | MAE severidad (pp) | CCC [IC 95 %] | κw grados | Latencia GPU (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 etapas YOLO26n → YOLO26s | 0,308 | 0,511 | **4,65** | **0,898** [0,778–0,964] | 0,880 | 112 |
| **YOLO26n-seg (app)** | 0,312 | **0,581** | 5,27 | 0,884 [0,802–0,940] | 0,860 | 27 |
| YOLO11s-seg | 0,295 | 0,509 | 5,74 | 0,858 [0,758–0,934] | 0,784 | 30 |
| YOLOv8s-seg | 0,304 | 0,511 | 5,79 | 0,856 [0,744–0,943] | 0,877 | **17** |
| YOLO11n-seg | 0,280 | 0,478 | 5,43 | 0,856 [0,712–0,938] | 0,791 | 32 |
| YOLO26s-seg | 0,308 | 0,457 | 5,50 | 0,849 [0,691–0,944] | 0,797 | 100 |
| YOLOv8n-seg | 0,299 | 0,462 | 6,26 | 0,849 [0,728–0,929] | 0,829 | 17 |
| U-Net ResNet34 | 0,254 | 0,577 | 6,43 | 0,848 [0,723–0,922] | **0,888** | 101 |
| 2 etapas YOLO26n → YOLO11s | 0,300 | 0,509 | 5,86 | 0,843 [0,721–0,932] | 0,788 | 120 |
| SegFormer-B2 | 0,245 | 0,492 | 7,03 | 0,843 [0,747–0,912] | 0,854 | 379 |
| Mask R-CNN R50-FPN v2 | **0,322** | 0,535 | 8,03 | 0,756 [0,587–0,891] | 0,783 | 364 |

En negrita, el mejor valor de cada columna. Los intervalos de CCC se solapan mucho: con 109 fotos, la mayoría de las diferencias entre modelos YOLO no son significativas.

Los modelos semánticos pierden en mAP (0,245–0,254) porque el AP castiga que una lesión salga partida en varios componentes, aunque los píxeles estén bien. Por eso U-Net iguala a YOLO26n en mIoU de píxel y queda muy por debajo en mAP. Su F1 de lesiones también es bajo: 0,289 en U-Net y 0,214 en SegFormer, frente a 0,447 en YOLO26n.

La figura R1 resume el compromiso entre precisión y velocidad. YOLO26n está en la esquina buena de los dos paneles: alto y a la izquierda.

![Figura R1: precisión y concordancia de severidad frente a la latencia](../../entrenamiento/figuras/ronda2/FiguraR1_precision_vs_latencia.png)

*Figura R1. (a) mAP50-95 de máscaras de lesiones y (b) CCC de severidad frente a la latencia en GPU, en escala logarítmica, para los 11 modelos. Las barras son intervalos de confianza del 95 % por bootstrap. El color indica la familia; YOLO26n es el punto más grande.*

## Resultados por daño

Ningún modelo gana en los tres daños. La roña es fácil para todos los detectores de instancias, la mancha de aceite la resuelven bien YOLO26n, U-Net y Mask R-CNN, y la antracnosis sigue siendo la clase más difícil.

| Daño | Mejor Dice de píxel | YOLO26n (app) | Peor Dice de píxel |
| --- | --- | --- | --- |
| Antracnosis | U-Net 0,538 | 0,511 | YOLO11n 0,357 |
| Mancha de aceite | YOLO26n 0,765 | 0,765 | YOLO11n 0,580 |
| Roña | 2 etapas YOLO26n → YOLO11s 0,907 | 0,876 | SegFormer 0,736 |

- **Antracnosis:** U-Net y SegFormer ganan unos 2 puntos de Dice a YOLO26n. En AP50-95, U-Net llega a 0,229 frente a 0,198 de YOLO26n.
- **Roña:** los semánticos son los peores en AP50-95 (U-Net 0,382, SegFormer 0,448, frente a 0,541 de YOLO26n). Las lesiones de roña son pequeñas y separadas, justo donde contar instancias favorece a YOLO y a Mask R-CNN (0,595).
- **Mancha de aceite:** su AP50-95 no pasa de 0,196 en ningún modelo, aunque el Dice llegue a 0,765. El modelo pinta bien el área, pero no la parte en las mismas manchas que el anotador.

![Figura R2: métricas por daño](../../entrenamiento/figuras/ronda2/FiguraR2_metricas_por_clase.png)

*Figura R2. (a) AP50-95 de máscara y (b) Dice de píxel por daño para los 11 modelos, ordenados de abajo arriba por mAP50-95 de lesiones. Los nombres en color son los modelos de la ronda 2.*

La confusión de píxeles (figura R3) explica la mayor diferencia entre arquitecturas:

| Error de píxeles (% de la fila anotada) | YOLO26n | Mask R-CNN | U-Net | SegFormer |
| --- | --- | --- | --- | --- |
| Mancha de aceite predicha como antracnosis | 25 | 50 | **8** | 15 |
| Antracnosis predicha como tejido sano | 26 | 13 | 18 | **12** |
| Antracnosis predicha como mancha de aceite | **6** | **6** | 16 | 15 |
| Roña predicha como tejido sano | 13 | **5** | 14 | **5** |

U-Net reparte el error de forma más simétrica entre antracnosis y mancha de aceite. YOLO26n y Mask R-CNN tienden a llamar antracnosis a todo daño grande y oscuro.

![Figura R3: confusión de píxeles](../../entrenamiento/figuras/ronda2/FiguraR3_confusion_pixeles.png)

*Figura R3. Confusión de píxeles en prueba, en % de cada fila anotada, para YOLO26n, Mask R-CNN, U-Net y SegFormer.*

![Figura R4: comparación cualitativa](../../entrenamiento/figuras/ronda2/FiguraR4_comparacion_cualitativa.png)

*Figura R4. Anotación frente a los cuatro modelos en cinco frutos de prueba, con la severidad total de cada uno. Los frutos se eligieron donde los cuatro modelos más discrepan, así que muestran errores típicos y no el rendimiento medio.*

## Severidad

YOLO26n casi no tiene sesgo (+0,4 pp), mientras que los cuatro modelos de la ronda 2 sobrestiman la severidad entre 3,0 y 6,3 pp. Mask R-CNN es el que más se aleja: sus límites de acuerdo son ±34,4 pp, frente a ±22,9 pp de YOLO26n (figura R5).

| Modelo | Sesgo (pp) | Límites de acuerdo 95 % (pp) | Acierto de grado | κw grados |
| --- | --- | --- | --- | --- |
| YOLO26n-seg (app) | +0,4 | ±22,9 | 80,7 % | 0,860 |
| U-Net ResNet34 | +3,0 | ±25,7 | 79,8 % | 0,888 |
| SegFormer-B2 | +4,5 | ±25,9 | 73,4 % | 0,854 |
| Mask R-CNN R50-FPN v2 | +6,3 | ±34,4 | 72,5 % | 0,783 |

![Figura R5: severidad estimada frente a anotada](../../entrenamiento/figuras/ronda2/FiguraR5_severidad.png)

*Figura R5. (a) Severidad estimada frente a anotada, con el color del daño anotado, y (b) diagramas de Bland-Altman con el sesgo (línea continua) y los límites de acuerdo del 95 % (discontinuas), para los mismos cuatro modelos.*

La prueba pareada (1000 remuestreos por imagen) compara cada modelo nuevo con YOLO26n. La diferencia es YOLO26n menos el otro modelo: en MAE, un valor negativo favorece a YOLO26n.

| Frente a YOLO26n | Δ mAP50-95 lesiones | Δ MAE (pp) | Δ CCC |
| --- | --- | --- | --- |
| 2 etapas YOLO26n → YOLO11s | +0,012 (p = 0,50) | −0,59 (p = 0,55) | +0,041 (p = 0,51) |
| Mask R-CNN | −0,010 (p = 0,45) | **−2,76 (p = 0,038)** | **+0,128 (p = 0,040)** |
| U-Net ResNet34 | **+0,057 (p = 0,010)** | −1,16 (p = 0,084) | +0,036 (p = 0,26) |
| SegFormer-B2 | **+0,067 (p = 0,002)** | **−1,76 (p = 0,030)** | +0,041 (p = 0,17) |

En negrita, las diferencias significativas al 5 %. YOLO26n es significativamente mejor que Mask R-CNN en severidad y que los dos semánticos en mAP. Ningún modelo nuevo es significativamente mejor que YOLO26n en ninguna métrica.

## Eficiencia

YOLO26n es el modelo más liviano que compite en severidad: 3,1 millones de parámetros, 10,6 MB en ONNX y 27 ms por imagen en GPU. Los modelos de la ronda 2 pesan entre 5 y 17 veces más.

| Modelo | Parámetros (M) | Pesos fp32 (MB) | Latencia GPU (ms) | Latencia CPU ONNX (ms) | Entrenamiento (min) |
| --- | --- | --- | --- | --- | --- |
| YOLO26n-seg (app) | 3,1 | 10,6 (ONNX) | 27 | 60 | ~39 |
| 2 etapas YOLO26n → YOLO11s | 13,2 | 49,5 (ONNX) | 120 | 562 | — |
| U-Net ResNet34 | 24,4 | 98 (PyTorch) | 101 | sin medir | 93 |
| SegFormer-B2 | 24,7 | 99 (PyTorch) | 379 | sin medir | 234 |
| Mask R-CNN R50-FPN v2 | 45,9 | 184 (PyTorch) | 364 | sin medir | 50 |

- Todas las latencias en GPU se midieron en la RTX 3060 con la GPU libre e incluyen el posprocesado. En los semánticos eso abarca pasar de píxeles a componentes conexos.
- La latencia en CPU con ONNX solo existe para los modelos YOLO, porque `06_eficiencia.py` no exporta Mask R-CNN ni los semánticos. Medirla requiere exportarlos a ONNX, y no hace falta para la decisión: ya son 4 a 14 veces más lentos en GPU.
- La primera evaluación de Mask R-CNN dio 1726 ms porque se midió mientras SegFormer entrenaba en la misma GPU (`resultados/eval_E1_maskrcnn_r50_test_gpu_compartida.json`). El valor de la tabla se repitió el 11 de diciembre con la GPU libre.

## Discusión

La ronda 2 confirma la elección de la ronda 1. El techo de rendimiento lo ponen los datos, no la arquitectura: once modelos muy distintos quedan entre 0,756 y 0,898 de CCC, con intervalos que se solapan.

### El modelo híbrido no se justifica

La idea era usar YOLO para la roña y un modelo semántico para la antracnosis y la mancha de aceite. U-Net gana a YOLO26n solo en antracnosis, y por 2,7 puntos de Dice. En mancha de aceite empatan (0,753 frente a 0,765). Correr dos redes en el teléfono duplicaría la latencia y el tamaño de la app por una mejora que no es significativa en severidad (p = 0,26 en CCC).

### La confusión entre antracnosis y mancha de aceite es de los datos

Las 11 arquitecturas confunden estas dos clases, cada una en distinta dirección. Mask R-CNN lleva la mitad de los píxeles de mancha de aceite a antracnosis. U-Net solo el 8 %, pero a cambio lleva el 16 % de la antracnosis a mancha de aceite. Si la frontera entre las dos fuera clara en las fotos, algún modelo la habría aprendido. Lo más probable es que haya lesiones visualmente ambiguas o anotadas de forma inconsistente. Revisar con un fitopatólogo las fotos donde coexisten las dos clases es el paso con más impacto esperado.

### Semánticos frente a instancias

Los modelos semánticos pintan bien los píxeles: U-Net iguala a YOLO26n en mIoU (0,577 frente a 0,581) y en Dice medio (0,718 frente a 0,717). Lo que pierden es la noción de lesión: una lesión irregular sale partida en varios componentes y una lesión vecina se funde con otra. Eso hunde su F1 de lesiones (0,289 y 0,214) y su AP en roña. Para la severidad, que solo cuenta área, esa debilidad importa poco. Para contar lesiones, que la app también muestra, importa mucho.

### Inestabilidad en validación

Los dos semánticos alcanzaron su mejor mIoU de validación muy pronto, en la época 16 (SegFormer, 0,434) y en la 28 (U-Net, 0,475), y luego bajaron hasta 0,29–0,32 (figura R6). El punto de control guardado es el del pico. Con solo 84 fotos de validación y 10 frutos con antracnosis, ese pico puede deberse en parte al azar. Lo mismo ocurrió en la ronda 1 con el ajuste de hiperparámetros, que mejoró en validación y empeoró en prueba.

![Figura R6: curvas de validación](../../entrenamiento/figuras/ronda2/FiguraR6_curvas_entrenamiento.png)

*Figura R6. Validación por época. (a) mAP50-95 de Mask R-CNN, medido con el evaluador propio, junto a YOLO26n, medido por Ultralytics: las dos escalas no son directamente comparables. (b) mIoU de lesiones de U-Net y SegFormer, evaluado cada 4 épocas.*

### Limitaciones

- **Una sola semilla** para los modelos de la ronda 2. En la ronda 1, la desviación entre semillas de YOLO26n fue de ±0,015 en CCC, comparable a varias de las diferencias de esta tabla.
- **Sin latencia en CPU ni en el teléfono** para Mask R-CNN y los semánticos.
- **Hiperparámetros por defecto** en Mask R-CNN y en los semánticos, sin ajuste.
- **Figura R4 no representativa:** sus frutos se eligieron donde los cuatro modelos más discrepan, para mostrar los errores, y no reflejan el rendimiento medio.

## Conclusión

La app GulupaScan 0.4.0 se queda con YOLO26n-seg a 640 px, sin cambios. Es el único de los 11 modelos que está entre los mejores en severidad y a la vez entre los más rápidos y livianos. Ningún modelo de la ronda 2 lo supera de forma significativa en ninguna métrica.

Próximos pasos, en orden de impacto esperado:

1. Revisar con un fitopatólogo las fotos donde coexisten antracnosis y mancha de aceite, y corregir la anotación donde haga falta.
2. Ampliar la validación, sobre todo con frutos de antracnosis, para que elegir el mejor punto de control sea estable.
3. Si tras corregir los datos U-Net sigue ganando en antracnosis, medirlo en el teléfono antes de reconsiderar un modelo híbrido.
4. Repetir con semillas 1 y 2 los modelos de la ronda 2 si se van a publicar.

## Reproducibilidad

Todo el proceso está en la carpeta `entrenamiento/` de los dos repositorios, en la rama `feature/modelo-v2-yolo26n`: [LCastillo9806/GulupaScan](https://github.com/LCastillo9806/GulupaScan/tree/feature/modelo-v2-yolo26n) y [jf-floresriera/gulupascaner](https://github.com/jf-floresriera/gulupascaner/tree/feature/modelo-v2-yolo26n).

| Qué | Dónde |
| --- | --- |
| Entrenar Mask R-CNN, SegFormer y U-Net en serie (reanudan desde `last.pth` si se cortan) | `codigo/ronda2.sh`, `codigo/02_maskrcnn.py`, `codigo/08_semantico.py` |
| Evaluar un modelo en prueba | `codigo/03_evaluar.py test <modelo>` |
| Tabla con todos los modelos | `codigo/17_tabla_todos.py` → `resultados/tabla_todos_resumen.csv` y `tabla_todos_modelos.csv` |
| Figuras R1–R6 y prueba pareada | `codigo/18_fig_ronda2.py` → `figuras/ronda2/` y `resultados/prueba_pareada_ronda2.json` |
| Curvas por época de cada corrida | `corridas/<modelo>/historial.json` (Mask R-CNN y semánticos) o `results.csv` (YOLO) |
| Registros por imagen para regenerar figuras sin volver a evaluar | `resultados/regs/<modelo>_test.pkl` |

Los pesos de los modelos de la ronda 2 (100 a 184 MB cada uno) no se suben: se regeneran con `ronda2.sh` en unas 6 horas en una RTX 3060. Antes de entrenar hay que cerrar el emulador de Android: en este equipo ocupaba 11,6 GB de memoria virtual y dejó colgado a Mask R-CNN.
