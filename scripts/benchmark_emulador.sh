#!/usr/bin/env bash
# Evaluación de GulupaScan en un emulador o teléfono Android conectado por adb.
#
# Uso:  scripts/benchmark_emulador.sh <carpeta con imágenes .jpg> [carpeta de salida]
#
# Instala la app y la app de pruebas (variante debug), copia las imágenes al almacenamiento interno de la app,
# corre BenchmarkInstrumentedTest y trae los CSV (latencia por etapa, severidad y memoria) a la carpeta de salida.
set -euo pipefail

IMAGENES=${1:?"indique la carpeta con imágenes"}
SALIDA=${2:-bench_out}
PKG=co.edu.unal.gulupascan
RAIZ=$(cd "$(dirname "$0")/.." && pwd)
ADB=${ADB:-adb}
export MSYS_NO_PATHCONV=1  # Git Bash en Windows: no traducir las rutas del dispositivo

mkdir -p "$SALIDA"; SALIDA=$(cd "$SALIDA" && pwd)
cd "$RAIZ"
./gradlew assembleDebug assembleDebugAndroidTest --console=plain -q
"$ADB" install -r -t app/build/outputs/apk/debug/app-debug.apk
"$ADB" install -r -t app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk

"$ADB" shell rm -rf /data/local/tmp/bench_in
"$ADB" push "$IMAGENES" /data/local/tmp/bench_in
"$ADB" shell "run-as $PKG sh -c 'rm -rf files/bench; mkdir -p files/bench/in; cp -r /data/local/tmp/bench_in/. files/bench/in/'"
echo "Imágenes en el dispositivo: $("$ADB" shell run-as $PKG ls files/bench/in | wc -l)"

"$ADB" shell getprop ro.product.model
"$ADB" shell am instrument -w -r -e class $PKG.BenchmarkInstrumentedTest $PKG.test/androidx.test.runner.AndroidJUnitRunner \
  | tee "$SALIDA/instrument.log" | grep -E "OK \(|FAILURES|Error in|AssertionError" || true


"$ADB" exec-out run-as $PKG tar -cf - -C files/bench out | tar -xf - -C "$SALIDA"
echo "Resultados en $SALIDA/out:"; ls -la "$SALIDA/out"
