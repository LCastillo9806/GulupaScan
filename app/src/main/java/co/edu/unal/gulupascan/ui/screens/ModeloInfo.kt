package co.edu.unal.gulupascan.ui.screens

import co.edu.unal.gulupascan.R

// ARCHIVO GENERADO por gulupa_v2/13_assets_app.py (2026-12-09); no editar a mano.
// Cifras del modelo de lesiones instalado (E1_yolo26n_640, fp32) medidas con la cadena de la app
// sobre la partición de prueba (109 imágenes, anotación manual).
object ModeloInfo {
    const val RUN = "E1_yolo26n_640"
    const val FORMATO = "fp32"
    const val MB_FRUTO = 3.1
    const val MB_LESIONES = 10.7
    const val MB_TOTAL = 13.8
    const val CLASES_LESIONES = "fruit, anthracnose, oil_spot, scab"

    const val SEV_CCC = 0.89
    const val SEV_MAE = 5.2
    const val GRADO_KAPPA = 0.86
    const val MIOU_LESIONES = 0.58
    const val IOU_FRUTO = 0.96

    const val PARIDAD_IOU = 0.98
    const val PARIDAD_SEV_PP = 0.36

    const val FOTOS_TOTAL = 883
    const val PARTICION = "690 / 84 / 109"
    const val FOTOS_PRUEBA = 109

    /** Por tipo de lesión: Dice e IoU de píxeles, AP50 de máscaras y número de lesiones anotadas. */
    data class Fila(val nombre: Int, val dice: Float, val iou: Double, val ap50: Double, val n: Int)

    val POR_CLASE = listOf(
        Fila(R.string.dmg_scab, 0.876f, 0.779, 0.750, 127),
        Fila(R.string.dmg_anthracnose, 0.494f, 0.328, 0.240, 42),
        Fila(R.string.dmg_oil_spot, 0.777f, 0.635, 0.237, 141),
    )
}
