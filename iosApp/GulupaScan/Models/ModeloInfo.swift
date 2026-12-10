// ARCHIVO GENERADO por gulupa_v2/13_assets_app.py (2026-12-09); no editar a mano.
// Cifras del modelo de lesiones instalado (E1_yolo26n_640, fp32) medidas con la cadena de la app
// sobre la partición de prueba (109 imágenes, anotación manual). Mismas cifras que ModeloInfo.kt.
import Foundation

enum ModeloInfo {
    static let run = "E1_yolo26n_640"
    static let formato = "fp32"
    static let mbFruto = 3.1
    static let mbLesiones = 10.7
    static let mbTotal = 13.8

    static let sevCCC = 0.89
    static let sevMAE = 5.2
    static let gradoKappa = 0.86

    static let fotosTotal = 883
    static let particion = "690 / 84 / 109"
    static let fotosPrueba = 109

    /// Por tipo de lesión: Dice e IoU de píxeles, AP50 de máscaras y número de lesiones anotadas.
    struct Fila {
        let es: String
        let en: String
        let dice: Double
        let iou: Double
        let ap50: Double
        let n: Int
    }

    static let porClase: [Fila] = [
        Fila(es: "Sarna (Roña)", en: "Scab", dice: 0.876, iou: 0.779, ap50: 0.750, n: 127),
        Fila(es: "Antracnosis", en: "Anthracnose", dice: 0.494, iou: 0.328, ap50: 0.240, n: 42),
        Fila(es: "Mancha de aceite", en: "Oil spot", dice: 0.777, iou: 0.635, ap50: 0.237, n: 141),
    ]
}
