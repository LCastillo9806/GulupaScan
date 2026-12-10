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
adb exec-out screencap -p > docs/capturas/05_resultado.png
```

Las capturas de Android están en `docs/capturas/` (00_bienvenida … 19_resultado_combinado); las de iOS van en `docs/capturas/ios/` con los mismos nombres.

## 2. Mac (iOS)

Objetivo: correr la app en el simulador de iPhone, analizar las mismas 5 fotos que en Android y tomar las 6 capturas de la figura del artículo (Android arriba, iOS abajo).

### 2.1 Requisitos (una sola vez)

| Requisito | Cómo |
|---|---|
| Xcode 16 o posterior | App Store. Ábralo una vez y acepte la instalación de componentes y del simulador de iOS |
| Herramientas de línea de comandos | `xcode-select --install` |
| Git LFS | `brew install git-lfs && git lfs install` (los `.onnx` están en LFS) |
| XcodeGen (solo si el proyecto no abre) | `brew install xcodegen` |

### 2.2 Traer el código

Primera vez:

```bash
git clone https://github.com/LCastillo9806/GulupaScan.git
cd GulupaScan
git checkout feature/modelo-v2-yolo26n
```

Si ya estaba clonado:

```bash
cd GulupaScan
git checkout feature/modelo-v2-yolo26n
git pull
```

En ambos casos:

```bash
git lfs pull
ls -lh iosApp/GulupaScan/Resources/*.onnx    # fruto ~3.1 MB, lesiones ~10.7 MB; si pesan bytes, repita git lfs pull
git config user.name     # debe salir el nombre del dueño del repo; si no: git config user.name "Nombre Apellido"
git config user.email    # el mismo correo de sus commits en el PC
open iosApp/GulupaScan.xcodeproj
```

Si Xcode no abre el proyecto o marca archivos en rojo: `cd iosApp && xcodegen generate && open GulupaScan.xcodeproj`.

### 2.3 Compilar y abrir en el simulador

1. Espere a que Xcode descargue el paquete `onnxruntime` (barra superior: *Resolving packages*). Si falla: **File → Packages → Reset Package Caches**.
2. Arriba, a la izquierda: esquema **GulupaScan**; destino **iPhone 16** (o el iPhone más reciente de la lista).
3. Proyecto **GulupaScan → Signing & Capabilities**: para el simulador basta *Sign to Run Locally*.
4. **Run ▶ (⌘R)**.

El código Swift nunca se compiló en Windows. Si Xcode marca errores en rojo, copie el mensaje completo con el archivo y la línea (o tome captura del panel de errores, ⌘5) y envíelo: se corrigen y se vuelve a subir. Los archivos nuevos de esta versión son `Models/ModeloInfo.swift` y la tarjeta `DesempenoCard` en `Views/GulupaScanApp.swift`.

### 2.4 Preparar el simulador

Con el simulador abierto, en la Terminal, desde la raíz del repositorio:

```bash
xcrun simctl status_bar booted override --time "12:00" --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3
xcrun simctl addmedia booted docs/fotos_prueba/*.jpg
mkdir -p docs/capturas/ios
```

Las 5 fotos quedan en la app Fotos del simulador. Son las mismas que se analizaron en Android:

| Archivo | Caso | Android: severidad total |
|---|---|---|
| `1_antracnosis.jpg` | Antracnosis | 22,7 % |
| `2_mancha_aceite.jpg` | Mancha de aceite | 22,3 % |
| `3_sano.jpg` | Fruto sano | 0 % |
| `4_sarna.jpg` | Sarna pequeña | 0 % (el modelo no la detecta) |
| `5_combinada.jpg` | Antracnosis + mancha | 24,9 % |

### 2.5 Cuenta y ajustes en la app

1. **Regístrate** con nombre `Productor Demo`, correo `demo@gulupascan.co`, contraseña `gulupa2026` (la cuenta vive solo en el simulador).
2. **Perfil → Configuración**: idioma **Español**, tema **Morado gulupa**, resolución **Alta (2K)**. Así queda igual que en Android.

### 2.6 Analizar las fotos y tomar las capturas

Cada captura se toma desde la Terminal con el comando indicado (o **⌘S** en el simulador, renombrando luego el archivo). Siga el orden: la foto de mancha de aceite va de última para que los tiempos sean con los modelos ya cargados.

**A. Fotos 1, 3, 4 y 5** (una por una):

1. Pestaña **Escanear → Galería** → elija la foto.
2. En *Tipos de daño detectados*, anote la severidad (tabla de 2.7).
3. **Ver informe completo → Guardar en historial**.
4. Vuelva a **Escanear** (o **Nuevo escaneo**) para la siguiente.

**B. Foto 2 (mancha de aceite) y capturas del resultado:**

| Paso | Pantalla | Comando |
|---|---|---|
| Escanear → Galería → `2_mancha_aceite` | Tipos de daño detectados | `xcrun simctl io booted screenshot docs/capturas/ios/05_resultado.png` |
| Ver informe completo | Resultado final | `xcrun simctl io booted screenshot docs/capturas/ios/06_resultado_completo.png` |
| Guardar en historial → desplazar abajo → Ver detalles técnicos del modelo | Detalles técnicos | `xcrun simctl io booted screenshot docs/capturas/ios/09_detalles_tecnicos.png` |

En la de detalles técnicos deben verse las cuatro imágenes (original, fruto aislado, resultado, recorte). Si quiere también la parte baja con los tiempos, desplace y guarde `09b_metricas_inferencia.png`.

**C. Resto de pantallas:**

| Paso | Comando |
|---|---|
| Pestaña **Historial** (deben verse los 5 análisis) | `xcrun simctl io booted screenshot docs/capturas/ios/11_historial.png` |
| **Perfil → Información técnica** (arriba, la tarjeta *Desempeño medido* con 0,89 · 5,2 pp · 0,86 y las tres barras) | `xcrun simctl io booted screenshot docs/capturas/ios/10_metricas.png` |
| Pestaña **Escanear** (el simulador no tiene cámara: saldrá el aviso o la vista vacía, está bien) | `xcrun simctl io booted screenshot docs/capturas/ios/03_camara.png` |

Opcionales, con los mismos nombres de `docs/capturas/`: `00_bienvenida`, `01_crear_cuenta`, `08_detalle_dano`, `12_alertas`, `13_perfil`, `14_configuracion`, `15_instrucciones`, `16_acerca`.

Revise rápido: `open docs/capturas/ios`.

### 2.7 Anotar resultados y tiempos

Para cada foto anote lo que muestra la app (resultado y **Detalles técnicos**). Puede dejarlo en `docs/capturas/ios/resultados_ios.md`:

| Foto | Severidad total | Por tipo | Categoría | Modelo A (ms) | Modelo B (ms) | Total (ms) |
|---|---|---|---|---|---|---|
| 1_antracnosis | | | | | | |
| 2_mancha_aceite | | | | | | |
| 3_sano | | | | | | |
| 4_sarna | | | | | | |
| 5_combinada | | | | | | |

La severidad debe quedar a menos de 1 punto porcentual de la de Android (tabla de 2.4). Si no:

- Severidad muy distinta → compare `shasum -a 256 iosApp/GulupaScan/Resources/gulupa_lesiones.onnx` con el `sha256` de `app/src/main/assets/metadata_lesiones.json`.
- Colores cambiados entre lesiones → revise el diccionario `lesiones` de `ConfigGulupa` en `GulupaAnalyzer.swift`.

Los tiempos son del simulador en el Mac, no de un iPhone: en el artículo se reportan como tales.

### 2.8 Subir

```bash
git add docs/capturas/ios
git commit -m "Capturas y resultados de iOS en el simulador"
git push
```

Si Xcode cambió archivos del proyecto o del código para poder compilar, súbalos en un commit aparte con una línea de qué se corrigió. Opcional: `pip3 install pillow && python3 scripts/figura_pantallas.py` arma la figura Android + iOS en `docs/capturas/figura_pantallas_android_ios.png`.

## 3. Cuando llegue el modelo ajustado (tuning)

En el PC de entrenamiento:

```bash
cd gulupa_v2
python 12_onnx_app.py <run_final>          # exporta (fp32 + int8, con NMS) y evalúa la cadena de la app
python 13_assets_app.py <run_final> fp32   # instala el modelo en Android e iOS y regenera ModeloInfo.kt y ModeloInfo.swift
```

Luego recompile en Android Studio y en Xcode; no hay que tocar código.
