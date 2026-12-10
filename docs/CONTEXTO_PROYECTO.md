# Contexto del proyecto GulupaScan v2 (estado al 9 de diciembre de 2026)

Para retomar el trabajo desde cualquier PC o Mac. Rama de trabajo en los dos repositorios: `feature/modelo-v2-yolo26n`.

## 1. En una frase

La app GulupaScan 0.4.0 (Android e iOS) estima, sin conexión, el porcentaje del fruto de gulupa dañado por antracnosis, mancha de aceite y roña (sarna). Usa un modelo YOLO26n-seg entrenado en este trabajo y exportado a ONNX.

## 2. Repositorios

| Repositorio | Dueño y autor de los commits | Qué tiene |
|---|---|---|
| [LCastillo9806/GulupaScan](https://github.com/LCastillo9806/GulupaScan) | Luis Alberto Castillo Sanabria | Android en `app/`, iOS en `iosApp/`, prueba de rendimiento `app/src/androidTest`, entrenamiento, documentación |
| [jf-floresriera/gulupascaner](https://github.com/jf-floresriera/gulupascaner) | Jesus Enrique Flores Riera | Android en `app/android/`, iOS en `iosApp/` (copia idéntica a la de GulupaScan), entrenamiento, documentación, backend |

**Regla de autoría:** los commits llevan solo autores humanos, cada repo con su dueño. No se agrega ninguna IA como autora ni coautora.

**Copias viejas de la app (no usar):** `GulupaScan/app/android/` y `gulupascaner/app/src/` son copias de la versión 0.3.0 con el modelo anterior (3,3 MB). Las vigentes son `GulupaScan/app/` y `gulupascaner/app/android/`. Cada copia vieja tiene un `LEEME_COPIA_ANTIGUA.md`.

## 3. Clonar en un PC o Mac nuevo

Los modelos (`.onnx`, `.pt`) están en Git LFS. Sin LFS se bajan como archivos de texto de unos bytes y la app dice que no encuentra el modelo.

```bash
git lfs install                     # una vez por equipo
git clone https://github.com/LCastillo9806/GulupaScan.git
cd GulupaScan
git checkout feature/modelo-v2-yolo26n
git lfs pull
ls -lh iosApp/GulupaScan/Resources/*.onnx app/src/main/assets/*.onnx
# gulupa_fruto.onnx ≈ 3,1 MB y gulupa_lesiones.onnx ≈ 10,7 MB. Si pesan bytes: git lfs pull
```

Si ya estaba clonado: `git checkout feature/modelo-v2-yolo26n && git pull && git lfs pull`.

Comprobar que el modelo es el correcto: `shasum -a 256 iosApp/GulupaScan/Resources/gulupa_lesiones.onnx` (o `sha256sum` en Windows con Git Bash) debe empezar por `afc250a6`.

## 4. Modelos

| Archivo | Qué es | Dónde se usa |
|---|---|---|
| `gulupa_fruto.onnx` (3,1 MB, int8, 480 px) | Modelo A: localiza el fruto. Viene de la versión 0.3.0 | App Android e iOS |
| `gulupa_lesiones.onnx` (10,7 MB, fp32, 640 px, NMS en el grafo) | Modelo B: YOLO26n-seg de este trabajo (corrida E1, semilla 0). Segmenta el fruto y las lesiones | App Android e iOS |
| `entrenamiento/corridas/E1_yolo26n_640/E1_yolo26n_640_fp32.onnx` | El mismo modelo B, con su `best.pt` | Referencia |
| `entrenamiento/corridas/T2_yolo26n_640_tuned/T2_yolo26n_640_tuned_fp32.onnx` | Modelo con hiperparámetros ajustados. Rindió menos; no se usa | Referencia |

Los ONNX ya están en el formato que leen las apps (ONNX Runtime en el teléfono). No hay que convertir nada.

## 5. Cifras principales (partición de prueba, 109 fotos)

| | Valor |
|---|---|
| Severidad CCC (modelo de la app) | 0,884; en la cadena completa de la app, 0,892 |
| Severidad CCC entre 3 semillas | 0,867 ± 0,015 |
| Error medio de severidad | 5,3 pp |
| κ ponderado de grados (cuadrático, 5 grados) | 0,86 |
| Dice de píxel: roña / mancha / antracnosis | 0,88 / 0,77 / 0,51 |
| Tiempo por foto en el emulador Pixel 8 | ≈ 0,3 s |
| Android frente a iOS (5 fotos) | diferencia ≤ 0,3 pp |

Límites conocidos: la roña muy pequeña no se detecta, y la antracnosis se confunde con la mancha de aceite.

## 6. Dónde está cada cosa

| Ruta | Contenido |
|---|---|
| `docs/informe/INFORME_GulupaScan_v2.md` | Copia del informe. El informe vivo está en https://claude.ai/artifact/AWdEDnrYDsVrKo6eiHHqXm |
| `entrenamiento/README.md` | Resumen del entrenamiento, de la exportación y de las semillas |
| `entrenamiento/codigo/` | Scripts numerados: preparación (00), entrenamiento (01), evaluación (03), figuras (05, 07, 10), eficiencia (06), tuning (11), exportación ONNX para la app (12), instalación en la app (13), publicación en el repo (14), figura del emulador (15) |
| `entrenamiento/corridas/` | Configuración, curvas y resultados de cada entrenamiento; `best.pt` y ONNX de E1 y T2 |
| `entrenamiento/resultados/` | Métricas en JSON y CSV; `semillas_E1_T2.json`; `movil/` (prueba del emulador) |
| `entrenamiento/figuras/` | Figuras del informe |
| `docs/GUIA_SIMULACION_ANDROID_IOS.md` | Paso a paso para Android Studio y para el simulador de iPhone en el Mac |
| `docs/fotos_prueba/` | Las 5 fotos usadas para comparar Android e iOS |
| `docs/capturas/` y `docs/capturas/ios/` | Capturas de Android e iOS, y `resultados_ios.md` |
| `scripts/figura_pantallas.py` | Arma la figura Android + iOS |
| `scripts/benchmark_emulador.sh` | Prueba de rendimiento en el emulador (solo GulupaScan) |

**Qué no está en el repo:** el conjunto de datos (883 fotos, export de Roboflow «GulupaScan v2») y las carpetas completas de entrenamiento (`runs/`). Están en el PC de entrenamiento, en `C:\Users\lab22\gulupa_v2\` (datos en `ds/`). Para reentrenar en otro equipo hay que copiar `ds/` o volver a descargar el export de Roboflow y correr `00_preparar.py`.

## 7. Decisiones tomadas

1. Modelo de la app: YOLO26n-seg a 640 px (E1). Igualó a la cadena de dos etapas (sin diferencia significativa), con 10 veces menos tiempo y 5 veces menos peso.
2. Exportación ONNX fp32 con NMS en el grafo (`nms=True, conf=0.001, iou=0.7`). La cabeza «uno a uno» y la cuantización int8 rinden menos.
3. Plan B: si el modelo A no ve el fruto, el modelo B analiza la foto completa y se acepta si ve el fruto con confianza ≥ 0,5.
4. Categorías de la app: sano < 0,5 %, Categoría I < 10 %, Categoría II 10–30 %, descarte ≥ 30 %.
5. El ajuste de hiperparámetros (30 variantes) no mejoró el modelo. Se queda E1.
6. En el informe, los frutos se agrupan por el daño anotado, no por la carpeta de origen de las fotos.

## 8. iOS: estado y qué falta

**Hecho:** compila y corre en el simulador (iPhone 18 Pro, iOS 27.2, Xcode 27.2). Con las 5 fotos de prueba da la misma severidad que Android (diferencia ≤ 0,3 pp), con el mismo archivo ONNX. Se corrigieron:
- el módulo de ONNX Runtime (`OnnxRuntimeBindings`): con el nombre anterior el análisis quedaba desactivado;
- los rangos de las categorías;
- la fecha del historial, que salía en inglés.

**El simulador no equivale a un iPhone.** El simulador ejecuta la app con el procesador del Mac. Elegir «iPhone 18 Pro» solo cambia el tamaño de pantalla y la versión de iOS, no el chip. Por eso:
- la exactitud (la severidad) sí vale, porque el modelo y el cálculo son los mismos;
- los tiempos no valen para un teléfono: son del Mac.

**Decisión (9 de diciembre de 2026): la evaluación se queda en los dos emuladores**, el emulador Pixel 8 en Android y el simulador de iPhone en iOS. No se mide en teléfonos físicos. La comparación de las 5 fotos está en la Figura 11 del informe y en `entrenamiento/resultados/dispositivos_E1.csv`:

| | Android (emulador Pixel 8) | iOS (simulador de iPhone) |
|---|---|---|
| Severidad, diferencia entre plataformas | — | ≤ 0,3 pp |
| Modelo A por foto | 82–101 ms | 290–403 ms |
| Modelo B por foto | 101–109 ms | 173–285 ms |
| Total por foto | 280–353 ms (todo el proceso) | 475–669 ms (solo los dos modelos) |

Si más adelante se quiere medir en un iPhone real: conectarlo por cable, elegirlo como destino en Xcode y, en *Signing & Capabilities*, elegir un Team (sirve una cuenta gratuita de Apple). Luego, en el iPhone, Ajustes → General → VPN y gestión de dispositivos → confiar en el desarrollador. Para publicar en la App Store hace falta la cuenta paga de Apple Developer.

## 9. Pendientes generales

- Artículo IEEE (en español, para *IEEE Transactions on AgriFood Electronics*): hecho en `docs/articulo/` (Word, PDF y LaTeX, generados por `construir_articulo.py`). Falta comprobar las referencias y compilar el LaTeX (no hay LaTeX en el PC de entrenamiento; usar Overleaf).
- Validación con fotos de campo tomadas por usuarios (fondo real, otra iluminación).
- Reentrenar el modelo A (localizador del fruto), heredado de la 0.3.0: falla en el 26 % de las fotos de prueba recortadas.
- Más ejemplos de antracnosis y un criterio común de anotación para lesiones extensas.

## 10. Si el modelo cambia

En el PC de entrenamiento:

```bash
cd gulupa_v2
python 12_onnx_app.py <corrida>              # exporta y evalúa la cadena de la app
python 13_assets_app.py <corrida> fp32       # copia el ONNX a Android e iOS y regenera ModeloInfo.kt y ModeloInfo.swift
python 14_publicar_repo.py <repo>/entrenamiento <corrida>
```

Luego recompilar en Android Studio y en Xcode, y repetir las capturas.
