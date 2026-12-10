package co.edu.unal.gulupascan

import android.os.Debug
import android.os.SystemClock
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import co.edu.unal.gulupascan.data.AnalysisResolution
import co.edu.unal.gulupascan.data.NoFruitException
import co.edu.unal.gulupascan.data.OnnxLocalAnalyzer
import co.edu.unal.gulupascan.domain.DamageCatalog
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 * Evaluación en el dispositivo del análisis completo (modelo de fruto + modelo de lesiones) sobre las imágenes de prueba.
 *
 * Las imágenes van en el almacenamiento interno de la app (desde Android 11 la app no puede leer lo que adb copia en
 * /sdcard/Android/data). Preparación (desde el PC, con la app de depuración instalada):
 *   adb push <carpeta con .jpg> /data/local/tmp/bench_in
 *   adb shell run-as co.edu.unal.gulupascan sh -c 'mkdir -p files/bench/in; cp -r /data/local/tmp/bench_in/. files/bench/in/'
 * Ejecución:
 *   adb shell am instrument -w -e class co.edu.unal.gulupascan.BenchmarkInstrumentedTest co.edu.unal.gulupascan.test/androidx.test.runner.AndroidJUnitRunner
 * Resultado:
 *   adb exec-out run-as co.edu.unal.gulupascan tar -cf - -C files/bench out > bench_out.tar
 * El script scripts/benchmark_emulador.sh hace los tres pasos.
 *
 * Por cada resolución de análisis escribe un CSV con la latencia por etapa, la severidad por clase y la memoria del proceso.
 */
@RunWith(AndroidJUnit4::class)
class BenchmarkInstrumentedTest {

    private val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    private val base = File(ctx.filesDir, "bench")

    private fun pssMb() = Debug.getPss() / 1024.0

    @Test
    fun analisisCompletoEnDispositivo(): Unit = runBlocking {
        val entrada = File(base, "in")
        val imagenes = entrada.listFiles { f -> f.extension.lowercase() in setOf("jpg", "jpeg", "png") }?.sortedBy { it.name }.orEmpty()
        assertTrue("No hay imágenes en ${entrada.absolutePath}", imagenes.isNotEmpty())
        val salida = File(base, "out").apply { mkdirs() }
        val trabajo = File(ctx.cacheDir, "bench_work").apply { mkdirs() }

        val resumen = StringBuilder("resolucion,lado_max,n,carga_modelos_ms,pss_inicial_mb,pss_tras_carga_mb,pss_max_mb\n")
        for (res in listOf(AnalysisResolution.LOW, AnalysisResolution.MEDIUM, AnalysisResolution.HIGH)) {
            System.gc(); SystemClock.sleep(500)
            val pss0 = pssMb()
            val analizador = OnnxLocalAnalyzer(ctx, res)
            // Arranque en frío: la primera llamada crea las dos sesiones de ONNX Runtime
            val t0 = SystemClock.elapsedRealtime()
            try { analizador.analyze("calentamiento", imagenes.first().readBytes(), trabajo) } catch (_: NoFruitException) {}
            val carga = SystemClock.elapsedRealtime() - t0
            val pssCarga = pssMb()
            var pssMax = pssCarga

            val csv = StringBuilder("imagen,fruto_ms,lesiones_ms,total_ms,fruto_detectado,sev_total,sev_anthracnose,sev_oil_spot,sev_scab,clase,confianza_fruto,lado_recorte,pss_mb\n")
            for (img in imagenes) {
                val bytes = img.readBytes()
                val t = SystemClock.elapsedRealtime()
                val fila = try {
                    val a = analizador.analyze(img.nameWithoutExtension, bytes, trabajo)
                    val total = SystemClock.elapsedRealtime() - t
                    fun sev(k: String) = a.damages.firstOrNull { it.key == k }?.pct ?: 0.0
                    "${img.name},${a.clsTimeMs},${a.segTimeMs},$total,1,${"%.4f".format(java.util.Locale.US, a.totalDamagePct)}," +
                        "${"%.4f".format(java.util.Locale.US, sev(DamageCatalog.ANTHRACNOSE))},${"%.4f".format(java.util.Locale.US, sev(DamageCatalog.OIL_SPOT))}," +
                        "${"%.4f".format(java.util.Locale.US, sev(DamageCatalog.SCAB))},${a.modelClass},${a.leafConfidence},${a.cropSidePx}"
                } catch (_: NoFruitException) {
                    "${img.name},,,${SystemClock.elapsedRealtime() - t},0,,,,,,,"
                }
                val pss = pssMb(); if (pss > pssMax) pssMax = pss
                csv.append(fila).append(",${"%.1f".format(java.util.Locale.US, pss)}\n")
            }
            File(salida, "latencia_${res.id}.csv").writeText(csv.toString())
            resumen.append("${res.id},${res.maxSidePx},${imagenes.size},$carga,${"%.1f".format(java.util.Locale.US, pss0)}," +
                "${"%.1f".format(java.util.Locale.US, pssCarga)},${"%.1f".format(java.util.Locale.US, pssMax)}\n")
            analizador.close()
            Log.i("GulupaBench", "resolución ${res.id}: ${imagenes.size} imágenes, carga $carga ms")
        }
        File(salida, "resumen.csv").writeText(resumen.toString())
        trabajo.deleteRecursively()
    }
}
