# Guía de simulación: Android Studio y Mac (iOS)

Pasos para correr GulupaScan v0.4.0 en el emulador de Android y en el simulador de iPhone, medir su desempeño y tomar las capturas de pantalla del artículo.

**Modelo de lesiones instalado:** YOLO26n-seg (GulupaScan v2), exportado a ONNX en fp32 con la supresión de no máximos (NMS) dentro del grafo. Lo instala `gulupa_v2/13_assets_app.py`; las cifras que muestra la app están en `app/src/main/java/co/edu/unal/gulupascan/ui/screens/ModeloInfo.kt`, que genera ese mismo script.

**Rama:** `feature/modelo-v2-yolo26n`.

## 1. Android Studio (Windows)

### 1.1 Abrir y compilar

1. En Android Studio: **File → Open** y elija la carpeta `GulupaScan` (la raíz del repositorio, no `app/android`).
2. Espere la sincronización de Gradle. El proyecto usa Gradle 9.6 y AGP 9.5; el JDK que trae Android Studio sirve.
3. Si Gradle no encuentra el SDK, cree `local.properties` en la raíz con barras normales:
   ```
   sdk.dir=C:/Users/<usuario>/AppData/Local/Android/Sdk
   ```
   Las barras invertidas sin duplicar producen el error `Invalid file path`.

### 1.2 Emulador

1. **Device Manager → Pixel 8 → Edit → Show Advanced Settings → RAM: 8 GB** (lo mismo que un Pixel 8 real). Con 4 GB el sistema puede cerrar la app recién arrancado el emulador.
2. Seleccione el dispositivo **Pixel 8** y pulse **Run ▶** (configuración `app`).
3. Para analizar fotos sin cámara: arrastre archivos `.jpg` a la ventana del emulador. Quedan en **Descargas** y se eligen desde **Galería** en la app.
   Imágenes de prueba: `gulupa_v2/ds/multi/test/images` (las 109 de la partición de prueba).

### 1.3 Prueba de rendimiento en el emulador

Desde Git Bash, en la raíz del repositorio y con el emulador encendido:

```bash
export JAVA_HOME="/c/Program Files/Android/Android Studio/jbr"
export ADB="$LOCALAPPDATA/Android/Sdk/platform-tools/adb.exe"
bash scripts/benchmark_emulador.sh 'C:\Users\lab22\gulupa_v2\ds\multi\test\images' bench_out
```

El script compila, instala, copia las imágenes al almacenamiento interno de la app, corre `BenchmarkInstrumentedTest` y trae a `bench_out/out/`:

| Archivo | Contenido |
|---|---|
| `latencia_LOW.csv`, `latencia_MEDIUM.csv`, `latencia_HIGH.csv` | Por imagen: tiempo del modelo de fruto, del de lesiones y total; severidad por tipo; clase; confianza del fruto; lado del recorte; memoria (PSS) |
| `resumen.csv` | Por resolución: carga en frío de los modelos, memoria inicial, tras la carga y máxima |

Desde Android Studio también se puede correr: clic derecho en `app/src/androidTest/.../BenchmarkInstrumentedTest.kt` → **Run**. Las imágenes deben estar antes en el almacenamiento interno (pasos de `adb` del encabezado de ese archivo).

### 1.4 Capturas de Android

Con la app abierta en el emulador: botón de cámara de la barra lateral del emulador, o

```bash
adb exec-out screencap -p > docs/capturas/android/05_resultado.png
```

Use los mismos nombres de `docs/capturas/` (00_bienvenida … 15_instrucciones) dentro de `docs/capturas/android/`.

## 2. Mac (iOS)

### 2.1 Requisitos

| Requisito | Detalle |
|---|---|
| macOS con Xcode 16 o posterior | El proyecto pide iOS 16 |
| Git LFS | `brew install git-lfs && git lfs install`, antes de clonar: los `.onnx` están en LFS |
| XcodeGen (opcional) | `brew install xcodegen`, solo si hay que regenerar el proyecto desde `iosApp/project.yml` |

### 2.2 Clonar y abrir

```bash
git clone https://github.com/LCastillo9806/GulupaScan.git
cd GulupaScan
git checkout feature/modelo-v2-yolo26n
git lfs pull
ls -lh iosApp/GulupaScan/Resources/gulupa_lesiones.onnx   # debe pesar ~10.7 MB; si pesa bytes, falta git lfs pull
open iosApp/GulupaScan.xcodeproj
```

Si Xcode no abre el proyecto o faltan archivos, regenérelo: `cd iosApp && xcodegen generate`.

### 2.3 Compilar y correr en el simulador

1. Xcode descarga solo el paquete `onnxruntime` (Swift Package Manager). Si falla: **File → Packages → Reset Package Caches**.
2. Esquema **GulupaScan**, destino **iPhone 16** (o el simulador disponible) → **Run ▶ (⌘R)**.
3. **Signing & Capabilities:** para el simulador basta *Sign to Run Locally*. Para un iPhone real, elija su Team (una cuenta gratuita de Apple sirve).
4. El simulador no tiene cámara. Cargue fotos a la galería:
   ```bash
   xcrun simctl addmedia booted ruta/a/imagenes/*.jpg
   ```
   o arrástrelas a la ventana del simulador.

El código Swift sigue al de Kotlin: mismo gris de fondo (114), mismo orden de clases (1 antracnosis, 2 mancha de aceite, 3 sarna), mismo plan B cuando el localizador no ve el fruto. **Nunca se compiló en Windows**: si Xcode marca errores, anótelos con la línea y se corrigen.

### 2.4 Verificar que iOS da lo mismo que Android

Analice en ambos sistemas las mismas 5 imágenes de prueba (por ejemplo, una sana, una por cada tipo de lesión y una combinada) y anote la severidad total y por tipo. Deben coincidir con menos de 1 punto porcentual de diferencia. Si no:

- Severidad muy distinta → revise que `gulupa_lesiones.onnx` en `iosApp/GulupaScan/Resources` sea el mismo archivo que en `app/src/main/assets` (`shasum -a 256` contra el `sha256` de `app/src/main/assets/metadata_lesiones.json`).
- Colores cambiados entre lesiones → revise el diccionario `lesiones` de `ConfigGulupa` en `GulupaAnalyzer.swift`.

### 2.5 Tiempos en el simulador

En **Detalles técnicos** de cada resultado la app muestra el tiempo de cada modelo. Anote los de las 5 imágenes con las tres resoluciones. Son tiempos de simulador en el Mac, no de un iPhone: en el artículo se reportan como tales.

### 2.6 Capturas de iOS

```bash
xcrun simctl io booted screenshot docs/capturas/ios/05_resultado.png
```

o **⌘S** en la ventana del simulador. Use los mismos nombres que en Android. Para la barra de estado limpia (12:00, batería llena):

```bash
xcrun simctl status_bar booted override --time "12:00" --batteryState charged --batteryLevel 100
```

### 2.7 Subir los resultados

```bash
git add docs/capturas/ios
git commit -m "Agregar capturas de iOS"
git push
```

Si Xcode cambió archivos del proyecto o del código para compilar, súbalos en un commit aparte con una descripción de lo que se corrigió.

## 3. Cuando llegue el modelo ajustado (tuning)

En el PC de entrenamiento:

```bash
cd gulupa_v2
python 12_onnx_app.py <run_final>          # exporta (fp32 + int8, con NMS) y evalúa la cadena de la app
python 13_assets_app.py <run_final> fp32   # instala el modelo en Android e iOS y regenera ModeloInfo.kt
```

Luego recompile en Android Studio y en Xcode; no hay que tocar código.
