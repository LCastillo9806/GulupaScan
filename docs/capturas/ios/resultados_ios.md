# Resultados de GulupaScan en iOS (simulador) frente a Android

Las 5 fotos de `docs/fotos_prueba/` se analizaron en la app iOS (rama `feature/modelo-v2-yolo26n`) y se compararon con los valores de la versión Android.

**Entorno de la prueba**

- Simulador: iPhone 18 Pro, iOS 27.2, en un Mac (MacBook Air), Xcode 27.2.
- Resolución de procesamiento: Alta (2K, 2048 px). Tema Morado gulupa. Idioma Español.
- Modelos: `gulupa_fruto.onnx` (modelo A) y `gulupa_lesiones.onnx` (modelo B). El SHA-256 del modelo de lesiones de iOS (`afc250a6398ef8c21f6354dfd364435f8b32e36418f12df07d328750c15c7351`) es **idéntico** al de `app/src/main/assets/metadata_lesiones.json` de Android.
- Orden de análisis: 1, 3, 4, 5 y, por último, 2 (mancha de aceite), con los modelos ya cargados.

> **Los tiempos son del simulador en un Mac, no de un iPhone.** Sirven para comparar las fotos entre sí, no como rendimiento en un teléfono real. El "total" es la suma de los tiempos del modelo A y del modelo B que muestra la pantalla "Detalles técnicos".

## Severidad: iOS frente a Android

| Foto | Severidad total iOS | Android | Diferencia (pp) |
|---|---|---|---|
| 1_antracnosis | 23,0 % | 22,7 % | +0,3 |
| 2_mancha_aceite | 22,4 % | 22,3 % | +0,1 |
| 3_sano | 0,0 % | 0 % | 0,0 |
| 4_sarna | 0,0 % | 0 % (no la detecta) | 0,0 |
| 5_combinada | 25,1 % | 24,9 % (todo como mancha de aceite) | +0,2 |

Las cinco diferencias son menores de 1 punto porcentual, así que no hizo falta revisar el diccionario `lesiones` ni los modelos. Como en Android, el modelo no detecta la sarna de `4_sarna` y clasifica `5_combinada` completa como mancha de aceite.

## Detalle por foto (iOS)

| Foto | Severidad total | Por tipo de daño | Categoría | Modelo A (ms) | Modelo B (ms) | Total (ms) |
|---|---|---|---|---|---|---|
| 1_antracnosis | 23,0 % | Antracnosis 23,0 % (nivel 7/10) | Daño moderado | 324 | 227 | 551 |
| 2_mancha_aceite | 22,4 % | Mancha de aceite 22,4 % (nivel 7/10) | Daño moderado | 347 | 285 | 632 |
| 3_sano | 0,0 % | Sin daños (tejido sano 100,0 %) | Fruto sano | 399 | 173 | 572 |
| 4_sarna | 0,0 % | Sin daños (tejido sano 100,0 %) | Fruto sano | 290 | 185 | 475 |
| 5_combinada | 25,1 % | Mancha de aceite 25,1 % (nivel 8/10) | Daño moderado | 403 | 266 | 669 |

Confianza de los modelos (pantalla Detalles técnicos): modelo A entre 97 y 98 %; modelo B entre 94 y 97 %.

## Capturas

Las capturas están en esta carpeta. `05_resultado.png`, `06_resultado_completo.png` y `09_detalles_tecnicos.png` corresponden a la foto `2_mancha_aceite`. `11_historial.png` muestra los 5 análisis guardados y `10_metricas.png` la tarjeta "Desempeño medido" (0,89 · 5,2 pp · 0,86). `03_camara.png` sale con la vista vacía porque el simulador no tiene cámara.

## Observaciones

- **Fechas en inglés en el historial** ("9 Dec 2026 at 3:43 PM"): la app formatea la fecha con `Date.formatted(...)` y no tiene localización al español, aunque el idioma de la app sea Español. Es solo un detalle de presentación.
- La pantalla "Detalles técnicos" muestra las cuatro vistas (Resultado, Sin fondo, Máscara, Original) como pestañas, una a la vez, no las cuatro imágenes juntas.
- Para compilar fue necesario corregir el nombre del módulo de ONNX Runtime en `GulupaAnalyzer.swift` (`onnxruntime_objc` → `OnnxRuntimeBindings`); sin ese cambio la app compilaba pero el análisis quedaba desactivado.
