# app — GulupaScan 0.4.0 (Android · Kotlin)

Aplicación móvil nativa de GulupaScan en **Kotlin + Jetpack Compose (Material 3)**. Analiza la
foto **en el propio teléfono, sin internet**, con dos modelos ONNX encadenados:

| Etapa | Modelo | Archivo en `src/main/assets/` | Tamaño |
|-------|--------|-------------------------------|--------|
| A · Fruto | YOLO26n-seg int8, 480 px | `gulupa_fruto.onnx` | 3,1 MB |
| B · Lesiones | YOLO26n-seg fp32 con NMS en el grafo (E1, dataset v2) | `gulupa_lesiones.onnx` | 10,7 MB |

Clases de la etapa B: 0 fruto, 1 antracnosis, 2 mancha de aceite, 3 roña. Detalle de los
modelos, métricas y tiempos: [`models/README.md`](../models/README.md).

```
app/                    ← módulo Android que compila el proyecto raíz (settings.gradle.kts)
├── src/main/assets/    ← modelos ONNX, etiquetas y metadatos
├── src/main/java/…     ← código Kotlin (data/, domain/, ui/)
├── android/            ← copia antigua 0.3.0, NO usar (ver LEEME_COPIA_ANTIGUA.md)
└── backend/            ← API del servidor de la versión 0.2 (opcional, ya no hace falta)
```

## Cómo analiza una foto

```
 Foto (cámara o galería)
   │
   ▼  Etapa A: encuentra el fruto (caja + máscara)
   │     └─ plan B: si la máscara falla, usa la caja si la confianza ≥ 0,5
   ▼  Recorta el fruto y pinta el fondo de gris (114, 114, 114)
   ▼  Etapa B: segmenta las lesiones dentro del fruto
   ▼  Severidad = área de lesión / área del fruto
   ▼  Grado: sano < 0,5 % · Cat. I < 10 % · Cat. II 10–30 % · descarte ≥ 30 %
```

El código está en `data/OnnxAnalyzer.kt` (inferencia), `domain/Severity.kt` (grados) y
`domain/DamageCatalog.kt` (nombres y recomendaciones). El historial se guarda en el teléfono
(`data/AnalysisRepository.kt`) y se puede exportar a CSV o a PDF (`data/PdfReportGenerator.kt`).

Desempeño de la app 0.4.0 en el conjunto de prueba (109 fotos): CCC 0,892, MAE 5,15 puntos
porcentuales, κ ponderado 0,863 y 79,8 % de acierto en el grado. Tarda 285–318 ms por foto en
el emulador Pixel. El script `scripts/referencia_onnx.py` repite el mismo cálculo en Python
para comparar resultados.

## Versión iPhone

La app de iOS está en [`iosApp/`](../iosApp) y la guía en
[`docs/migracion-ios.md`](../docs/migracion-ios.md). Usa los mismos dos modelos ONNX y da
resultados que difieren ≤ 0,3 puntos porcentuales de Android.

## Cómo poner la foto de Diego (o cambiar una foto del equipo)

1. Recorta la foto en formato cuadrado, con la cara centrada, de unos 320 × 320 px.
2. Guárdala como `team_diego.jpg` en `app/src/main/res/drawable-nodpi/`. El nombre solo admite
   minúsculas, números y guion bajo.
3. En `app/src/main/java/co/edu/unal/gulupascan/ui/screens/InfoScreens.kt`, dentro de la lista
   `team`, cambia `null` por `R.drawable.team_diego` en la línea de Diego:

   ```kotlin
   TeamMember("Diego Humberto Lavado González", R.string.team_role_systems, R.string.team_fac_engineering, R.drawable.team_diego),
   ```
4. Compila de nuevo el APK. Para cambiar otra foto, basta con reemplazar el archivo `team_*.jpg`
   correspondiente conservando su nombre.

## Pantallas

| Pantalla | Qué hace | Archivo |
|----------|----------|---------|
| Bienvenida, inicio de sesión, registro | Splash con logo y cuenta local | `ui/screens/AuthScreens.kt` |
| Cámara | FOTO/GALERÍA, flash, cambiar cámara, consejos | `ui/screens/CameraScreen.kt` |
| Procesando | Progreso de las etapas A y B, cancelar | `ui/screens/ScanFlowScreens.kt` |
| Tipos de daño | Lista de lesiones con % del área del fruto | `ui/screens/ScanFlowScreens.kt` |
| Detalle del daño | Máscara con opacidad ajustable | `ui/screens/ScanFlowScreens.kt` |
| Resultado | Grado, recomendaciones, guardar, compartir, PDF | `ui/screens/ScanFlowScreens.kt` |
| Detalles técnicos | Original, recorte, máscaras, tiempos | `ui/screens/ScanFlowScreens.kt` |
| Información del modelo y desempeño | Métricas del modelo E1 | `ui/screens/ModeloInfo.kt` |
| Perfil, configuración, historial, alertas | Menú, tema, exportar CSV | `ui/screens/ManagementScreens.kt` |
| Instrucciones, Acerca de | Guía de uso, equipo y alcance | `ui/screens/InfoScreens.kt` |

Las capturas de todas las pantallas están en
[`docs/MANUAL_USUARIO_Y_TECNICO.md`](../docs/MANUAL_USUARIO_Y_TECNICO.md).

## Descargar el APK (sin Android Studio)

GitHub compila el APK con el flujo `.github/workflows/build-apk.yml`:

- **Cada push** que cambie `app/`, `gradle/` o los archivos `*.gradle.kts` genera el APK:
  pestaña **Actions** › *Compilar APK* › la ejecución más reciente › sección **Artifacts** ›
  `GulupaScan-apk` (un .zip con el .apk adentro; requiere haber iniciado sesión en GitHub; se
  guarda 30 días).
- **Releases** (enlace público y permanente): *Releases › Draft a new release* › crea una
  etiqueta como `v0.4.0` › *Publish release*. En 5–10 minutos el APK aparece en *Assets*.
- Para instalarlo: abre el .apk en el celular y permite "Instalar apps de origen desconocido".

## Cómo ejecutar la app

1. Instala **Android Studio** (versión reciente, con el SDK 37).
2. Ejecuta `git lfs pull` para bajar los modelos ONNX.
3. *File › Open…* y elige la **carpeta raíz del repositorio** (no `app/android`).
4. Espera a que termine *Gradle Sync*.
5. Crea un emulador (por ejemplo Pixel) y pulsa **Run ▶**.
6. Crea tu cuenta (se guarda solo en el teléfono).

Versiones: Kotlin 2.4.21 · AGP 9.5.0 · Gradle 9.6.0 · compileSdk 37 · targetSdk 37 ·
minSdk 26 (Android 8.0).

## Modos de análisis

- **En el teléfono (ONNX)**: el modo normal desde la versión 0.3.0.
- **Modo demostración** (`DemoAnalyzer`): devuelve valores fijos, sin modelos, para exponer en clase.
- **Servidor** (`RemoteAnalyzer`, opcional): llama a `/api/analyze` de `backend/api.py`. Se
  conserva de la versión 0.2 y no hace falta para usar la app. La URL por defecto está en
  `app/build.gradle.kts` (`DEFAULT_SERVER_URL`).

## Identidad visual

- Logo y letrero: `res/drawable-nodpi/logo_gulupa.png`, `word_gulupa.png`, `word_scan.png`
  (las palabras se colorean desde el código, ver `ui/components/Brand.kt`).
- Paleta: ciruela `#5D2741`, verde `#005828`, amarillo `#FEDC7A`, morado `#9034BD`,
  hoja `#00A85A`, fondo `#F7F7F7`.
- *Perfil › Configuración de cuenta › Tema de la app*: **Verde** o **Morado gulupa**.

## Limitaciones conocidas

- El inicio de sesión es local (prototipo).
- La antracnosis es la clase más difícil (Dice 0,49, frente a 0,88 en roña y 0,78 en mancha de
  aceite); revisar a mano los frutos con esa lesión.
- El modelo de fruto (etapa A) puede fallar con fotos ya recortadas muy de cerca: conviene
  tomar el fruto completo con algo de fondo.
- La severidad es un porcentaje del área visible en la foto, no de toda la superficie del fruto.
