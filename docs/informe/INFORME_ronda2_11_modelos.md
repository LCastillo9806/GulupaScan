# GulupaScan v2: informe actualizado con los 11 modelos (rondas 1 y 2)

11 de diciembre de 2026 · Luis Alberto Castillo Sanabria, Jesús Enrique Flores-Riera, Diego Humberto Lavado González y Daniel Felipe Ahumada Hernández · Universidad Nacional de Colombia

Este informe amplía el [informe de la ronda 1](INFORME_GulupaScan_v2.md). Las cifras salen de `entrenamiento/resultados/` y las figuras de `entrenamiento/figuras/informe_11_modelos/`. Las Figuras 1 a 13 son las principales; las S1 a S9, el material suplementario, al final.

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

![Figura 1. Conjunto anotado](../../entrenamiento/figuras/informe_11_modelos/Figura1_dataset.png)

*Figura 1. Conjunto anotado. (a) Instancias por clase y partición. (b) Frutos según el daño anotado. (c) Píxeles anotados por clase y partición, en escala logarítmica, con el número exacto junto a cada barra y el total (Σ) junto a cada clase. (d) Composición del área total de fruto. (e) Tamaño de cada lesión en % del fruto (escala log; punto = mediana, barra = rango intercuartílico). (f) Severidad por fruto afectado, total y por clase (línea = mediana).*

![Figura 2. Ejemplos anotados](../../entrenamiento/figuras/informe_11_modelos/Figura2_ejemplos_anotados.png)

*Figura 2. Ejemplos anotados: fruto sano, antracnosis, mancha de aceite, roña y daños combinados. Arriba, la imagen; abajo, el contorno del fruto (verde) y las lesiones. Debajo de cada ejemplo se indican la severidad por clase, el número de lesiones y la severidad total.*

La severidad se calcula igual para todos los modelos: se segmenta el fruto, se quitan el fondo y las lesiones fuera del fruto, y se divide el área dañada por el área del fruto (Figura 3).

![Figura 3. Cadena de segmentación y severidad](../../entrenamiento/figuras/informe_11_modelos/Figura3_cadena_segmentacion_severidad.png)

*Figura 3. Cadena de segmentación y cálculo de severidad con YOLO26n-seg en imágenes de prueba. Columnas: (1) imagen de entrada; (2) máscara del fruto; (3) recorte sin fondo; (4) instancias de lesión; (5) tejido sano (verde claro) frente a tejido dañado por clase; (6) severidad estimada frente a anotada, desglosada por daño.*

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

![Figura 4. Cuatro estrategias](../../entrenamiento/figuras/informe_11_modelos/Figura4_estrategias.png)

*Figura 4. Las cuatro estrategias comparadas. Cada carril parte de la misma foto y termina en el mismo cálculo de severidad. Una etapa: un detector YOLO segmenta a la vez fruto y lesiones. Dos etapas: un modelo encuentra el fruto, se recorta con fondo gris y un segundo modelo segmenta las lesiones a 1024 px. Dos fases: Mask R-CNN propone regiones y luego clasifica y segmenta cada una. Semántico: cada píxel recibe una de cinco clases y las lesiones salen de los componentes conexos.*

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

En negrita, el mejor valor de cada columna. Los intervalos de CCC se solapan mucho: con 109 fotos, la mayoría de las diferencias entre modelos YOLO no son significativas. La Figura S7 resume las 13 métricas de los 11 modelos en un solo mapa.

Los modelos semánticos pierden en mAP (0,245–0,254) porque el AP castiga que una lesión salga partida en varios componentes, aunque los píxeles estén bien. Por eso U-Net iguala a YOLO26n en mIoU de píxel y queda muy por debajo en mAP. Su F1 de lesiones también es bajo: 0,289 en U-Net y 0,214 en SegFormer, frente a 0,447 en YOLO26n.

La Figura 5 resume el compromiso entre precisión y velocidad. YOLO26n está en la esquina buena de los dos paneles: alto y a la izquierda.

![Figura 5: precisión y concordancia de severidad frente a la latencia](../../entrenamiento/figuras/informe_11_modelos/Figura5_precision_vs_latencia.png)

*Figura 5. (a) mAP50-95 de máscaras de lesiones y (b) CCC de severidad frente a la latencia en GPU, en escala logarítmica, para los 11 modelos. Las barras son intervalos de confianza del 95 % por bootstrap. El color indica la familia; YOLO26n es el punto más grande.*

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

![Figura 6: métricas por daño](../../entrenamiento/figuras/informe_11_modelos/Figura6_metricas_por_dano.png)

*Figura 6. (a) AP50-95 de máscara y (b) Dice de píxel por daño para los 11 modelos, ordenados de abajo arriba por mAP50-95 de lesiones. Los nombres en color son los modelos de la ronda 2.*

Las curvas de precisión–sensibilidad (Figura S3) y la sensibilidad según el tamaño de la lesión (Figura S4) muestran lo mismo: los cuatro modelos encuentran casi todas las lesiones de roña grandes, y fallan sobre todo en lesiones de antracnosis y mancha de aceite de menos del 1 % del fruto.

La confusión de píxeles (Figura 7) explica la mayor diferencia entre arquitecturas:

| Error de píxeles (% de la fila anotada) | YOLO26n | Mask R-CNN | U-Net | SegFormer |
| --- | --- | --- | --- | --- |
| Mancha de aceite predicha como antracnosis | 25 | 50 | **8** | 15 |
| Antracnosis predicha como tejido sano | 26 | 13 | 18 | **12** |
| Antracnosis predicha como mancha de aceite | **6** | **6** | 16 | 15 |
| Roña predicha como tejido sano | 13 | **5** | 14 | **5** |

U-Net reparte el error de forma más simétrica entre antracnosis y mancha de aceite. YOLO26n y Mask R-CNN tienden a llamar antracnosis a todo daño grande y oscuro.

![Figura 7: confusión de píxeles](../../entrenamiento/figuras/informe_11_modelos/Figura7_confusion_pixeles.png)

*Figura 7. Confusión de píxeles en prueba, en % de cada fila anotada, para YOLO26n, Mask R-CNN, U-Net y SegFormer.*

![Figura 8: comparación cualitativa](../../entrenamiento/figuras/informe_11_modelos/Figura8_comparacion_cualitativa.png)

*Figura 8. Anotación frente a los cuatro modelos en cinco frutos de prueba, con la severidad total de cada uno. Los frutos se eligieron donde los cuatro modelos más discrepan, así que muestran errores típicos y no el rendimiento medio.*

## Severidad

YOLO26n casi no tiene sesgo (+0,4 pp), mientras que los cuatro modelos de la ronda 2 sobrestiman la severidad entre 3,0 y 6,3 pp. Mask R-CNN es el que más se aleja: sus límites de acuerdo son ±34,4 pp, frente a ±22,9 pp de YOLO26n (Figura 9).

| Modelo | Sesgo (pp) | Límites de acuerdo 95 % (pp) | Acierto de grado | κw grados |
| --- | --- | --- | --- | --- |
| YOLO26n-seg (app) | +0,4 | ±22,9 | 80,7 % | 0,860 |
| U-Net ResNet34 | +3,0 | ±25,7 | 79,8 % | 0,888 |
| SegFormer-B2 | +4,5 | ±25,9 | 73,4 % | 0,854 |
| Mask R-CNN R50-FPN v2 | +6,3 | ±34,4 | 72,5 % | 0,783 |

![Figura 9: severidad estimada frente a anotada](../../entrenamiento/figuras/informe_11_modelos/Figura9_severidad.png)

*Figura 9. (a) Severidad estimada frente a anotada, con el color del daño anotado, y (b) diagramas de Bland-Altman con el sesgo (línea continua) y los límites de acuerdo del 95 % (discontinuas), para los mismos cuatro modelos.*

La Figura S5 muestra la misma dispersión para los 11 modelos. Los errores grandes se concentran en los frutos con antracnosis o con daños combinados en todas las arquitecturas.

### Diagnóstico del fruto

Si la app solo tuviera que decir qué daño domina en el fruto, YOLO26n acierta en 83,5 % de los frutos (F1 macro 0,822), seguido de U-Net (82,6 %), SegFormer (80,7 %) y Mask R-CNN (75,2 %) (Figura S6).

| Modelo | Exactitud | F1 macro | Sensibilidad / especificidad antracnosis | Mancha de aceite | Roña |
| --- | --- | --- | --- | --- | --- |
| YOLO26n-seg (app) | **0,835** | **0,822** | 0,75 / **0,93** | 0,60 / **0,98** | 0,94 / **0,97** |
| U-Net ResNet34 | 0,826 | 0,811 | **0,95** / 0,81 | **0,83** / 0,88 | 0,97 / 0,87 |
| SegFormer-B2 | 0,807 | 0,784 | **0,95** / 0,88 | **0,83** / 0,84 | 0,97 / 0,63 |
| Mask R-CNN R50-FPN v2 | 0,752 | 0,740 | 0,90 / 0,78 | 0,72 / 0,89 | **1,00** / 0,80 |

La presencia de un daño se cuenta cuando el modelo predice al menos una lesión de esa clase con confianza suficiente. YOLO26n es el más específico: casi no anuncia daños que no hay. Los semánticos y Mask R-CNN son más sensibles y anuncian más daños falsos. Para un productor, un falso aviso de antracnosis cuesta más que una lesión pequeña sin detectar, lo que también favorece a YOLO26n.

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

## La app en el teléfono

La app GulupaScan 0.4.0 usa YOLO26n en una cadena de dos modelos ONNX con un plan B (Figura 10). Con esa cadena, la severidad de la app concuerda con la anotada con CCC 0,892 y MAE 5,15 pp sobre las 109 fotos de prueba, igual que el modelo evaluado solo (CCC 0,884).

![Figura 10. Cadena de análisis en el teléfono](../../entrenamiento/figuras/informe_11_modelos/Figura10_cadena_telefono.png)

*Figura 10. Cadena de análisis en el teléfono, igual en Android e iOS. El modelo A (YOLO26n a 480 px, int8) encuentra el fruto; la foto se recorta con un margen del 10 % y fondo gris, y el modelo B (YOLO26n a 640 px, fp32, el modelo de este informe) segmenta las lesiones. Si A no encuentra el fruto, B analiza la foto completa y el resultado solo se acepta si B ve el fruto con confianza de al menos 0,5.*

En un emulador de Pixel 8 (Android 17, CPU, 4 hilos), la app tarda 285–318 ms por foto (mediana) según la resolución elegida y usa unos 400 MB de memoria. La severidad calculada en Kotlin concuerda con la anotada con CCC 0,887 a resolución media, y en el 88 % de las fotos difiere menos de 1 pp de la réplica en Python (Figura 11). Ninguno de los modelos de la ronda 2 cabría en ese presupuesto: en GPU ya son de 4 a 14 veces más lentos que YOLO26n.

![Figura 11. La app en el emulador](../../entrenamiento/figuras/informe_11_modelos/Figura11_app_emulador.png)

*Figura 11. La app en el emulador Pixel 8 (109 fotos de prueba). (a) Mediana del tiempo por foto, desglosada por etapa, en las tres resoluciones; el punto y la barra negra marcan la mediana y el rango intercuartílico del total. (b) Severidad calculada por la app frente a la anotada, resolución media; color = tipo de daño anotado. (c) Severidad de la app (Kotlin) frente a la réplica en Python con el mismo ONNX. Línea discontinua = concordancia perfecta.*

![Figura 12. Pantallas de la app en Android e iOS](../../entrenamiento/figuras/informe_11_modelos/Figura12_pantallas_android_ios.png)

*Figura 12. Pantallas de GulupaScan 0.4.0 con la foto de mancha de aceite. Arriba, Android (emulador Pixel 8); abajo, iOS (simulador de iPhone). (a) Captura con selector de resolución. (b) Lesiones segmentadas y porcentaje de área. (c) Categoría comercial y consejo; en la captura de iOS se ve el rango anterior (5–15 %), corregido después. (d) Detalles técnicos: pasos intermedios, confianzas y tiempos. (e) Métricas de evaluación que ve el usuario. (f) Historial de análisis guardados en el teléfono.*

![Figura 13. Android frente a iOS](../../entrenamiento/figuras/informe_11_modelos/Figura13_android_ios.png)

*Figura 13. Las cinco fotos completas en Android (emulador Pixel 8) e iOS (simulador de iPhone), con el mismo modelo ONNX, a resolución alta. (a) Severidad total: anillo = anotada; puntos = cada plataforma. Las dos plataformas difieren en 0,3 pp como máximo. (b) Tiempo por foto con los modelos ya cargados: modelo A (sólido), modelo B (rayado) y, solo en Android, el resto del proceso (gris). Android: prueba instrumentada con el PC libre. iOS: tiempos que muestra la app en Detalles técnicos.*

## Discusión

La ronda 2 confirma la elección de la ronda 1. El techo de rendimiento lo ponen los datos, no la arquitectura: once modelos muy distintos quedan entre 0,756 y 0,898 de CCC, con intervalos que se solapan.

### El modelo híbrido no se justifica

La idea era usar YOLO para la roña y un modelo semántico para la antracnosis y la mancha de aceite. U-Net gana a YOLO26n solo en antracnosis, y por 2,7 puntos de Dice. En mancha de aceite empatan (0,753 frente a 0,765). Correr dos redes en el teléfono duplicaría la latencia y el tamaño de la app por una mejora que no es significativa en severidad (p = 0,26 en CCC).

### La confusión entre antracnosis y mancha de aceite es de los datos

Las 11 arquitecturas confunden estas dos clases, cada una en distinta dirección. Mask R-CNN lleva la mitad de los píxeles de mancha de aceite a antracnosis. U-Net solo el 8 %, pero a cambio lleva el 16 % de la antracnosis a mancha de aceite. Si la frontera entre las dos fuera clara en las fotos, algún modelo la habría aprendido. Lo más probable es que haya lesiones visualmente ambiguas o anotadas de forma inconsistente. Revisar con un fitopatólogo las fotos donde coexisten las dos clases es el paso con más impacto esperado.

### Semánticos frente a instancias

Los modelos semánticos pintan bien los píxeles: U-Net iguala a YOLO26n en mIoU (0,577 frente a 0,581) y en Dice medio (0,718 frente a 0,717). Lo que pierden es la noción de lesión: una lesión irregular sale partida en varios componentes y una lesión vecina se funde con otra. Eso hunde su F1 de lesiones (0,289 y 0,214) y su AP en roña. Para la severidad, que solo cuenta área, esa debilidad importa poco. Para contar lesiones, que la app también muestra, importa mucho.

### Inestabilidad en validación

Los dos semánticos alcanzaron su mejor mIoU de validación muy pronto, en la época 16 (SegFormer, 0,434) y en la 28 (U-Net, 0,475), y luego bajaron hasta 0,29–0,32 (Figura S2). El punto de control guardado es el del pico. Con solo 84 fotos de validación y 10 frutos con antracnosis, ese pico puede deberse en parte al azar. Lo mismo ocurrió en la ronda 1 con el ajuste de hiperparámetros, que mejoró en validación y empeoró en prueba.

### Limitaciones

- **Una sola semilla** para los modelos de la ronda 2. En la ronda 1, la desviación entre semillas de YOLO26n fue de ±0,015 en CCC, comparable a varias de las diferencias de esta tabla (Figura S8).
- **Sin latencia en CPU ni en el teléfono** para Mask R-CNN y los semánticos.
- **Hiperparámetros por defecto** en Mask R-CNN y en los semánticos, sin ajuste.
- **Figura 8 no representativa:** sus frutos se eligieron donde los cuatro modelos más discrepan, para mostrar los errores, y no reflejan el rendimiento medio.

## Conclusión

La app GulupaScan 0.4.0 se queda con YOLO26n-seg a 640 px, sin cambios. Es el único de los 11 modelos que está entre los mejores en severidad y a la vez entre los más rápidos y livianos. Ningún modelo de la ronda 2 lo supera de forma significativa en ninguna métrica.

Próximos pasos, en orden de impacto esperado:

1. Revisar con un fitopatólogo las fotos donde coexisten antracnosis y mancha de aceite, y corregir la anotación donde haga falta.
2. Ampliar la validación, sobre todo con frutos de antracnosis, para que elegir el mejor punto de control sea estable.
3. Si tras corregir los datos U-Net sigue ganando en antracnosis, medirlo en el teléfono antes de reconsiderar un modelo híbrido.
4. Repetir con semillas 1 y 2 los modelos de la ronda 2 si se van a publicar.

## Material suplementario

![Figura S1. Curvas de entrenamiento YOLO](../../entrenamiento/figuras/informe_11_modelos/FiguraS1_curvas_entrenamiento_yolo.png)

*Figura S1. Curvas de entrenamiento de los seis modelos YOLO de una etapa (ronda 1): pérdida de segmentación y mAP50-95 de máscaras en validación por época.*

![Figura S2. Curvas de validación de la ronda 2](../../entrenamiento/figuras/informe_11_modelos/FiguraS2_curvas_validacion_ronda2.png)

*Figura S2. Validación por época en la ronda 2. (a) mAP50-95 de Mask R-CNN, medido con el evaluador propio, junto a YOLO26n, medido por Ultralytics: las dos escalas no son directamente comparables. (b) mIoU de lesiones de U-Net y SegFormer, evaluado cada 4 épocas. Los dos semánticos llegan a su mejor valor pronto (épocas 16 y 28) y luego bajan.*

![Figura S3. Curvas de precisión–sensibilidad](../../entrenamiento/figuras/informe_11_modelos/FiguraS3_curvas_PR.png)

*Figura S3. Curvas de precisión–sensibilidad a IoU 0,5 por daño, en prueba, para YOLO26n, Mask R-CNN, U-Net y SegFormer. El recuadro de cada panel da el AP50 de cada modelo. En los semánticos la confianza de cada lesión es la probabilidad media de sus píxeles.*

![Figura S4. Sensibilidad según tamaño](../../entrenamiento/figuras/informe_11_modelos/FiguraS4_sensibilidad_vs_tamano.png)

*Figura S4. Sensibilidad (IoU ≥ 0,5) según el área de la lesión anotada, en % del fruto, por daño y modelo. Bajo cada intervalo, el número de lesiones anotadas; solo se dibujan los intervalos con al menos 3 lesiones, por eso faltan puntos en algunas clases.*

![Figura S5. Severidad de los 11 modelos](../../entrenamiento/figuras/informe_11_modelos/FiguraS5_severidad_11_modelos.png)

*Figura S5. Severidad estimada frente a anotada en las 109 fotos de prueba para los 11 modelos, ordenados por CCC. Línea discontinua = concordancia perfecta; color = daño anotado; títulos en color = modelos de la ronda 2.*

![Figura S6. Diagnóstico del fruto](../../entrenamiento/figuras/informe_11_modelos/FiguraS6_diagnostico_fruto.png)

*Figura S6. Diagnóstico del fruto por daño dominante (el daño con más área; sano si no hay lesiones), en número de frutos, para YOLO26n, Mask R-CNN, U-Net y SegFormer. La diagonal son los aciertos.*

![Figura S7. Mapa de métricas](../../entrenamiento/figuras/informe_11_modelos/FiguraS7_mapa_metricas.png)

*Figura S7. Las 13 métricas principales de los 11 modelos. El color indica la posición de cada modelo dentro de la columna (más oscuro = mejor; en MAE y latencia, menor es mejor). En negrita, el mejor de cada columna. Filas ordenadas por CCC de severidad.*

![Figura S8. Variación entre semillas](../../entrenamiento/figuras/informe_11_modelos/FiguraS8_semillas.png)

*Figura S8. Variación entre semillas (0, 1 y 2) de YOLO26n sin ajustar (E1, el de la app) y con hiperparámetros ajustados (T2). Sin ajustar: CCC 0,867 ± 0,015, MAE 5,47 ± 0,21 pp. Ajustado: CCC 0,825 ± 0,042, MAE 6,17 ± 0,69 pp. La estrella es la semilla que usa la app. El ajuste mejoró la validación y empeoró la prueba en las tres semillas.*

![Figura S9. Galería de severidad](../../entrenamiento/figuras/informe_11_modelos/FiguraS9_galeria_severidad.png)

*Figura S9. Galería de prueba con YOLO26n, ordenada por severidad dentro de cada tipo de daño: fruto sin fondo y mapa de tejido sano frente a dañado, con la severidad estimada.*

## Reproducibilidad

Todo el proceso está en la carpeta `entrenamiento/` de los dos repositorios, en la rama `feature/modelo-v2-yolo26n`: [LCastillo9806/GulupaScan](https://github.com/LCastillo9806/GulupaScan/tree/feature/modelo-v2-yolo26n) y [jf-floresriera/gulupascaner](https://github.com/jf-floresriera/gulupascaner/tree/feature/modelo-v2-yolo26n).

| Qué | Dónde |
| --- | --- |
| Entrenar Mask R-CNN, SegFormer y U-Net en serie (reanudan desde `last.pth` si se cortan) | `codigo/ronda2.sh`, `codigo/02_maskrcnn.py`, `codigo/08_semantico.py` |
| Evaluar un modelo en prueba | `codigo/03_evaluar.py test <modelo>` |
| Tabla con todos los modelos | `codigo/17_tabla_todos.py` → `resultados/tabla_todos_resumen.csv` y `tabla_todos_modelos.csv` |
| Figuras de la comparación y prueba pareada | `codigo/18_fig_ronda2.py` → `figuras/ronda2/` y `resultados/prueba_pareada_ronda2.json` |
| Figuras de este informe con su numeración final (1–13 y S1–S9, PNG y PDF), diagnóstico del fruto | `codigo/19_fig_completas.py` → `figuras/informe_11_modelos/` y `resultados/diagnostico_fruto_ronda2.json` |
| Curvas por época de cada corrida | `corridas/<modelo>/historial.json` (Mask R-CNN y semánticos) o `results.csv` (YOLO) |
| Registros por imagen para regenerar figuras sin volver a evaluar | `resultados/regs/<modelo>_test.pkl` |

Los pesos de los modelos de la ronda 2 (100 a 184 MB cada uno) no se suben: se regeneran con `ronda2.sh` en unas 6 horas en una RTX 3060. Antes de entrenar hay que cerrar el emulador de Android: en este equipo ocupaba 11,6 GB de memoria virtual y dejó colgado a Mask R-CNN.
