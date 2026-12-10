"""Construye el artículo de GulupaScan v2 en formato IEEE Transactions (Word y LaTeX) desde un único contenido.

Uso:  python docs/articulo/construir_articulo.py

Entradas: plantilla/word/IEEE_Transactions_plantilla.docx (plantilla oficial de IEEE) y las figuras de
entrenamiento/figuras/. Salidas:
  word/GulupaScan_IEEE.docx          artículo en la plantilla Word de IEEE
  latex/GulupaScan_IEEE.tex          el mismo artículo con IEEEtran.cls (compilar con pdflatex, p. ej. en Overleaf)
  latex/figuras/                     figuras usadas por el .tex
Las cifras salen del informe (docs/informe/INFORME_GulupaScan_v2.md); si el modelo cambia, actualizar aquí.
"""
import os
import re
import shutil
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(AQUI, '..', '..', 'entrenamiento', 'figuras')
PLANTILLA = os.path.join(AQUI, 'plantilla', 'word', 'IEEE_Transactions_plantilla.docx')
NB = ' '  # espacio fijo (miles, unidades)

# ============================================================== contenido ==============================================

TITULO = 'Segmentación de instancias con YOLO26 para estimar en el teléfono la severidad de daños epidérmicos en gulupa'
AUTORES = ['Luis Alberto Castillo Sanabria', 'Jesús Enrique Flores-Riera', 'Diego Humberto Lavado González',
           'Daniel Felipe Ahumada Hernández']
NOTAS = [
    'Manuscrito preparado el 9 de diciembre de 2026.',
    'L. A. Castillo Sanabria y J. E. Flores-Riera están con la Facultad de Ciencias Agrarias, Universidad Nacional de '
    'Colombia, Bogotá, Colombia (e-mail: alcastillosa@unal.edu.co; jfloresr@unal.edu.co). ORCID: '
    '0009-0000-2089-9381 (L. A. Castillo Sanabria); 0000-0002-8167-4212 (J. E. Flores-Riera).',
    'D. H. Lavado González y D. F. Ahumada Hernández están con la Facultad de Ingeniería, Universidad Nacional de '
    'Colombia, Bogotá, Colombia (e-mail: dahumada@unal.edu.co).',
    'El código, los modelos y los resultados están en https://github.com/LCastillo9806/GulupaScan.',
]
RESUMEN = (
    'La severidad de los daños epidérmicos, el porcentaje de cáscara afectada, define la categoría comercial de la '
    'gulupa (*Passiflora edulis* f. *edulis*) de exportación, pero hoy se estima a ojo. Este trabajo compara siete '
    'configuraciones de segmentación de instancias (YOLO26, YOLO11 y YOLOv8 en tamaños nano y small, y una cadena de '
    'dos etapas) para segmentar el fruto y tres daños, antracnosis, mancha de aceite y roña, en 883 imágenes anotadas, '
    'con un control explícito de fuga entre particiones. En la partición de prueba (109 frutos), YOLO26n-seg a 640 px '
    'obtuvo el mayor mAP50-95 de lesiones (0,312) y estimó la severidad con un coeficiente de concordancia de Lin (CCC) '
    'de 0,884 y un error absoluto medio de 5,3 puntos porcentuales; la cadena de dos etapas no fue significativamente '
    'mejor (p ≥ 0,08) y fue 10 veces más lenta. La roña se segmenta bien (Dice 0,88), mientras que la antracnosis y la '
    'mancha de aceite se confunden entre sí (AP50 ≈ 0,2), sin que eso degrade la severidad total. El modelo se exportó '
    'a ONNX con la supresión de no máximos dentro del grafo y se integró en la aplicación GulupaScan para Android e iOS, '
    'que funciona sin conexión. En la cadena completa de la aplicación la severidad alcanza un CCC de 0,892, frente a '
    '0,143 de la versión anterior, y el análisis tarda unos 0,3 s por foto en un emulador de Android.')
TERMINOS = ('Aplicación móvil, aprendizaje profundo, enfermedades de frutos, *Passiflora edulis*, segmentación de '
            'instancias, severidad de enfermedades, visión por computador, YOLO')

# Referencias en orden de primera cita (el número sale del orden de aparición en el texto).
REFS = {
    'bock2010': 'C. H. Bock, G. H. Poole, P. E. Parker y T. R. Gottwald, “Plant disease severity estimated visually, by '
                'digital photography and image analysis, and by hyperspectral imaging,” *Crit. Rev. Plant Sci.*, '
                'vol. 29, no. 2, pp. 59–107, 2010, doi: https://doi.org/10.1080/07352681003617285.',
    'bock2020': 'C. H. Bock, J. G. A. Barbedo, E. M. Del Ponte, D. Bohnenkamp y A.-K. Mahlein, “From visual estimates '
                'to fully automated sensor-based measurements of plant disease severity: Status and challenges for '
                'improving accuracy,” *Phytopathol. Res.*, vol. 2, 2020, Art. no. 9, doi: https://doi.org/10.1186/s42483-020-00049-8.',
    'mohanty': 'S. P. Mohanty, D. P. Hughes y M. Salathé, “Using deep learning for image-based plant disease '
               'detection,” *Front. Plant Sci.*, vol. 7, 2016, Art. no. 1419, doi: https://doi.org/10.3389/fpls.2016.01419.',
    'kamilaris': 'A. Kamilaris y F. X. Prenafeta-Boldú, “Deep learning in agriculture: A survey,” *Comput. Electron. '
                 'Agric.*, vol. 147, pp. 70–90, 2018, doi: https://doi.org/10.1016/j.compag.2018.02.016.',
    'barbedo': 'J. G. A. Barbedo, “Factors influencing the use of deep learning for plant disease recognition,” '
               '*Biosyst. Eng.*, vol. 172, pp. 84–91, 2018, doi: https://doi.org/10.1016/j.biosystemseng.2018.05.013.',
    'he': 'K. He, G. Gkioxari, P. Dollár y R. Girshick, “Mask R-CNN,” en *Proc. IEEE Int. Conf. Comput. Vis. (ICCV)*, '
          '2017, pp. 2980–2988, doi: https://doi.org/10.1109/ICCV.2017.322.',
    'bolya': 'D. Bolya, C. Zhou, F. Xiao y Y. J. Lee, “YOLACT: Real-time instance segmentation,” en *Proc. IEEE/CVF '
             'Int. Conf. Comput. Vis. (ICCV)*, 2019, pp. 9156–9165, doi: https://doi.org/10.1109/ICCV.2019.00925.',
    'redmon': 'J. Redmon, S. Divvala, R. Girshick y A. Farhadi, “You only look once: Unified, real-time object '
              'detection,” en *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016, pp. 779–788, doi: https://doi.org/10.1109/CVPR.2016.91.',
    'yolov8': 'G. Jocher, A. Chaurasia y J. Qiu, “Ultralytics YOLOv8,” 2023. [En línea]. Disponible: '
              'https://github.com/ultralytics/ultralytics',
    'yolo11': 'G. Jocher y J. Qiu, “Ultralytics YOLO11,” 2024. [En línea]. Disponible: '
              'https://github.com/ultralytics/ultralytics',
    'yolo26': 'G. Jocher, J. Qiu, M. Liu, S. Lyu, F. C. Akyon y M. E. Kalfaoglu, “Ultralytics YOLO26: Unified real-time '
              'end-to-end vision models,” 2026, *arXiv:2606.03748*, doi: https://doi.org/10.48550/arXiv.2606.03748.',
    'onnx': 'ONNX Runtime developers, “ONNX Runtime,” 2021. [En línea]. Disponible: https://onnxruntime.ai',
    'kapoor': 'S. Kapoor y A. Narayanan, “Leakage and the reproducibility crisis in machine-learning-based science,” '
              '*Patterns*, vol. 4, no. 9, 2023, Art. no. 100804, doi: https://doi.org/10.1016/j.patter.2023.100804.',
    'zauner': 'C. Zauner, “Implementation and benchmarking of perceptual image hash functions,” tesis de maestría, '
              'Upper Austria Univ. Appl. Sci., Hagenberg, Austria, 2010. [En línea]. Disponible: https://www.phash.org/docs/pubs/thesis_zauner.pdf',
    'coco': 'T.-Y. Lin *et al.*, “Microsoft COCO: Common objects in context,” en *Proc. Eur. Conf. Comput. Vis. '
            '(ECCV)*, 2014, pp. 740–755, doi: https://doi.org/10.1007/978-3-319-10602-1_48.',
    'lin1989': 'L. I.-K. Lin, “A concordance correlation coefficient to evaluate reproducibility,” *Biometrics*, '
               'vol. 45, no. 1, pp. 255–268, 1989, doi: https://doi.org/10.2307/2532051.',
    'bland': 'J. M. Bland y D. G. Altman, “Statistical methods for assessing agreement between two methods of clinical '
             'measurement,” *Lancet*, vol. 327, no. 8476, pp. 307–310, 1986, doi: https://doi.org/10.1016/S0140-6736(86)90837-8.',
    'cohen': 'J. Cohen, “Weighted kappa: Nominal scale agreement provision for scaled disagreement or partial '
             'credit,” *Psychol. Bull.*, vol. 70, no. 4, pp. 213–220, 1968, doi: https://doi.org/10.1037/h0026256.',
    'efron': 'B. Efron y R. J. Tibshirani, *An Introduction to the Bootstrap*. Nueva York, NY, EE. UU.: Chapman & Hall, '
             '1993, doi: https://doi.org/10.1201/9780429246593.',
    'jacob': 'B. Jacob *et al.*, “Quantization and training of neural networks for efficient integer-arithmetic-only '
             'inference,” en *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2018, pp. 2704–2713, doi: https://doi.org/10.1109/CVPR.2018.00286.',
}

# Bloques: ('h1', t) ('h2', t) ('p', t) ('eq',) ('fig', archivo, pie, ancha) ('tab', titulo, cabecera, filas, ancha, nota)
C = []
h1 = lambda t: C.append(('h1', t))
h2 = lambda t: C.append(('h2', t))
p = lambda t: C.append(('p', t))


def fig(archivo, pie, ancha=False):
    C.append(('fig', archivo, pie, ancha))


def tab(titulo, cab, filas, ancha=False, nota=None):
    C.append(('tab', titulo, cab, filas, ancha, nota))


h1('Introducción')
p('La gulupa (*Passiflora edulis* f. *edulis*) se cultiva en Colombia sobre todo para exportación, y su precio depende '
  'de la apariencia de la cáscara. La antracnosis, la mancha de aceite y la roña dejan lesiones epidérmicas que bajan '
  'la categoría comercial del fruto aunque la pulpa esté intacta. Hoy la inspección es visual, y la severidad, el '
  'porcentaje de la superficie afectada, se estima a ojo, con poca repetibilidad entre evaluadores [@bock2010,bock2020].')
p('El aprendizaje profundo ya reconoce enfermedades en imágenes de plantas con alta exactitud [@mohanty,kamilaris], '
  'aunque su desempeño depende mucho de cómo se construyen y se dividen los datos [@barbedo]. La mayoría de esos '
  'trabajos clasifica la imagen completa. Medir la severidad exige más: la severidad es un cociente de áreas, tejido '
  'con lesión sobre tejido del fruto, así que hay que separar el fruto del fondo, el tejido sano del dañado y asignar '
  'cada lesión a su daño. Es un problema de segmentación de instancias, resuelto en general por arquitecturas de dos '
  'fases como Mask R-CNN [@he] o de una fase como YOLACT [@bolya] y la familia YOLO [@redmon,yolov8,yolo11,yolo26]. '
  'Las variantes livianas de YOLO son candidatas naturales para correr dentro de un teléfono, sin conexión, mediante '
  'ONNX Runtime [@onnx].')
p('Este trabajo elige y lleva al teléfono un modelo de segmentación para la aplicación GulupaScan. Sus aportes son '
  'cuatro: 1) un conjunto de evaluación de 883 imágenes libre de fuga entre particiones [@kapoor]; 2) una comparación '
  'de siete configuraciones (YOLO26, YOLO11 y YOLOv8 en tamaños nano y small, y una cadena de dos etapas que primero '
  'quita el fondo); 3) una evaluación que mide, además de la precisión de las máscaras, la concordancia de la '
  'severidad estimada con la anotada; y 4) la integración del modelo elegido en la aplicación para Android e iOS, con '
  'su exactitud medida en la cadena completa de la aplicación y sus tiempos en emuladores de ambas plataformas.')

h1('Materiales y métodos')
h2('Conjunto de datos y control de fuga')
p('Se usaron 883 fotografías de gulupa anotadas en Roboflow (versión 2) con polígonos de cuatro clases: fruto, '
  'antracnosis, mancha de aceite y roña. Las imágenes llegan recortadas al fruto, con el fondo gris uniforme (RGB 114). '
  'Cada fruto lleva un polígono de contorno, y sobre él se anotan las lesiones como instancias independientes. La '
  'partición final fue de 690 imágenes de entrenamiento, 84 de validación y 109 de prueba; la prueba no se usó para '
  'elegir épocas ni hiperparámetros.')
p('El conjunto contenía ráfagas, varias fotos del mismo fruto tomadas con segundos de diferencia. Dos imágenes se '
  'consideraron del mismo grupo si tenían la misma clase, nombres de archivo próximos (diferencia ≤ 5 en la numeración '
  'o ≤ 60 s en la marca de hora) y una distancia de hash perceptual ≤ 12 [@zauner]. Los grupos se cerraron por unión '
  'transitiva, y los 54 que cruzaban particiones se movieron completos a entrenamiento. Una revisión de áreas anómalas '
  'eliminó además dos polígonos erróneos: una mancha de aceite que cubría el fruto entero y una roña que cubría la '
  'imagen completa.')
h2('Definición de severidad')
p('La severidad de un fruto es la fracción de su área cubierta por lesiones:')
C.append(('eq',))
p('donde *F* es la máscara del fruto y *L*a, *L*m y *L*r son las uniones de las máscaras de antracnosis, mancha de '
  'aceite y roña. La severidad por daño se calcula igual con la máscara de cada clase. Para el análisis ordinal se '
  'usaron cinco grados: 0 %, (0,' + NB + '5], (5,' + NB + '25], (25,' + NB + '50] y más de 50 %.')
h2('Modelos y entrenamiento')
p('Se compararon seis modelos de una etapa, YOLO26, YOLO11 y YOLOv8 en tamaños nano (n) y small (s) a 640 px, que '
  'segmentan las cuatro clases a la vez. La séptima configuración es una cadena de dos etapas: la etapa A (YOLO26n-seg, '
  '640 px) segmenta el fruto; la imagen se recorta a su caja con un margen del 3 % y los píxeles fuera de la máscara '
  'se pintan de gris; la etapa B (YOLO26s-seg, 1024 px) segmenta las tres lesiones sobre ese recorte, y sus máscaras '
  'se devuelven a las coordenadas originales.')
p('Todos los modelos partieron de pesos preentrenados en COCO [@coco] (Ultralytics 8.4.193) y compartieron la '
  'configuración: hasta 150 épocas con parada temprana (paciencia 40), tasa de aprendizaje coseno, lote de 8 (4 a '
  '1024 px), rotación ±180°, volteos, escala ±30 %, variación de tono, saturación y brillo, mosaico (desactivado en las '
  'últimas 15 épocas) y *copy-paste* 0,1. Se guardó el punto de mayor aptitud en validación. El hardware fue una '
  'NVIDIA RTX 3060 de 12 GB.')
h2('Métricas y estadística')
p('Las instancias se evaluaron con la precisión media de máscaras estilo COCO [@coco] (mAP50 y mAP50-95), por clase y '
  'como promedio de las tres lesiones; precisión y sensibilidad se calcularon con confianza 0,25 e IoU 0,5, el umbral '
  'de despliegue. Los píxeles se evaluaron con IoU y Dice por clase y con una matriz de confusión de cinco clases '
  '(fondo, tejido sano y las tres lesiones). La severidad se evaluó con el error absoluto medio (MAE, en puntos '
  'porcentuales, pp), el coeficiente de concordancia de Lin (CCC) [@lin1989], el análisis de Bland–Altman [@bland] y '
  'el κ de Cohen con ponderación cuadrática (κw) sobre los cinco grados [@cohen]. Los intervalos de confianza al 95 % '
  'son percentiles de 500 remuestreos *bootstrap* por imagen, y los dos mejores modelos se compararon con un '
  '*bootstrap* pareado de 2000 remuestreos [@efron]. La latencia se midió sobre el modelo exportado a ONNX, en CPU con '
  'ONNX Runtime 1.32 y 4 hilos.')
h2('Aplicación móvil')
p('GulupaScan tiene dos versiones nativas que comparten modelos, umbrales y cálculo de severidad: Android (Kotlin, '
  'Jetpack Compose, CameraX y ONNX Runtime 1.20 en CPU con 4 hilos; Android 8.0 o superior) e iOS (Swift, SwiftUI y '
  'ONNX Runtime; iOS 16 o superior). El análisis encadena dos modelos ONNX. El modelo A (YOLO26n-seg a 480 px, int8, '
  '3,1 MB), heredado de la versión 0.3.0, localiza el fruto; la aplicación lo recorta con un margen del 10 % y pinta de '
  'gris (114, 114, 114) lo que queda fuera de su máscara, el mismo fondo con el que se entrenó el modelo B. El modelo B '
  'es el elegido en este trabajo y segmenta el fruto y las tres lesiones sobre el recorte. Si el modelo A no encuentra '
  'el fruto, el modelo B analiza la foto completa y el resultado se acepta solo si detecta el fruto con confianza '
  '≥ 0,5. La severidad se calcula con (1); un fruto con severidad menor que 0,5 % se informa como sano, y la categoría '
  'comercial sigue la severidad total: Categoría I (< 10 %), Categoría II (10–30 %) y descarte (≥ 30 %).')
p('El modelo B se exportó a ONNX (opset 17) en fp32 con la supresión de no máximos (NMS) dentro del grafo (confianza '
  'mínima 0,001, IoU 0,7); la aplicación filtra luego a 0,25. También se evaluó la cuantización dinámica a int8 '
  '[@jacob]. La exactitud de la cadena completa se midió con una réplica en Python del analizador de la aplicación '
  '(mismo recorte, relleno y umbrales) sobre las 109 fotos de prueba. Los tiempos se midieron con una prueba '
  'instrumentada de Android que recorre esas fotos con la clase de análisis de la aplicación, en un emulador de '
  'Pixel' + NB + '8 (Android 17, x86_64, 8 GB de RAM) sobre un Intel Core i9-11900, a tres resoluciones de entrada. '
  'Por último, cinco fotos completas, con fondo, se analizaron en ese emulador y en el simulador de iPhone 18 Pro '
  '(iOS 27.2) de un MacBook Air.')
h2('Ajuste de hiperparámetros y variación entre semillas')
p('Los hiperparámetros de YOLO26n-seg se ajustaron con la búsqueda evolutiva de Ultralytics solo sobre la partición '
  'de validación: 30 variantes de 30 épocas, 19 hiperparámetros de optimización, pérdida y aumento de datos, y aptitud '
  'igual a la suma de los mAP50-95 de cajas y de máscaras. La mejor variante se reentrenó 150 épocas. El modelo sin '
  'ajustar (E1) y el ajustado (T2) se entrenaron con tres semillas cada uno para separar el efecto del ajuste del azar '
  'del entrenamiento.')

h1('Resultados')
h2('Conjunto anotado')
p('El conjunto está dominado por tejido sano (Fig. 1). Los 886 frutos suman 440' + NB + '033' + NB + '209 píxeles, de los '
  'cuales el 82,3 % es tejido sano, el 9,7 % antracnosis, el 6,9 % mancha de aceite y el 1,1 % roña. La roña es la '
  'lesión más numerosa (796 instancias) pero la más pequeña, con una mediana de 0,48 % del fruto; la antracnosis es la '
  'menos numerosa (474) pero la más extensa. Hay 218 frutos sin daño y 63 con daños combinados. La validación tiene '
  'solo 13 lesiones de antracnosis, lo que vuelve inestable elegir el mejor punto de entrenamiento para esa clase.')
fig('Figura1_dataset.png', 'Conjunto anotado. (a) Instancias por clase y partición. (b) Frutos según el daño anotado. '
    '(c) Píxeles anotados por clase y partición (escala logarítmica). (d) Composición del área total de fruto. '
    '(e) Tamaño de cada lesión en % del fruto (punto: mediana; barra: rango intercuartílico). (f) Severidad por fruto '
    'afectado, total y por clase.', ancha=True)
h2('Comparación de los siete modelos')
p('Las siete configuraciones quedaron en un rango estrecho de mAP50-95 de lesiones (0,280–0,312), con intervalos de '
  'confianza solapados (Tabla I, Fig. 3). YOLO26n obtuvo el valor más alto con el segundo modelo más pequeño. Los '
  'modelos small no superaron a los nano en ninguna familia: con 690 imágenes de entrenamiento, la capacidad adicional '
  'no se tradujo en precisión. Todos separan el fruto del fondo casi perfectamente (IoU de píxel del fruto '
  '0,993–0,996). La Fig. 2 muestra la cadena completa con el modelo elegido sobre imágenes de prueba.')
tab('Comparación de los siete modelos en la partición de prueba (109 imágenes)',
    ['Modelo', 'Parám. (M)', 'GFLOPs', 'mAP50-95 lesiones', 'mIoU lesiones', 'IoU fruto', 'MAE sev. (pp)',
     'CCC sev.', 'κw', 'CPU (ms)', 'ONNX (MB)'],
    [['**YOLO26n-seg**', '3,08', '10,4', '**0,312**', '**0,581**', '0,994', '5,27', '0,884', '0,860', '**60**', '**10,6**'],
     ['YOLO26s-seg', '11,44', '37,3', '0,308', '0,457', '0,993', '5,50', '0,849', '0,797', '196', '39,8'],
     ['Dos etapas', '14,52', '107,0', '0,308', '0,511', '**0,996**', '**4,65**', '**0,898**', '**0,880**', '614', '50,7'],
     ['YOLOv8s-seg', '11,79', '40,2', '0,304', '0,511', '0,996', '5,79', '0,856', '0,877', '217', '45,2'],
     ['YOLOv8n-seg', '3,39', '12,0', '0,299', '0,462', '0,995', '6,26', '0,849', '0,829', '73', '13,2'],
     ['YOLO11s-seg', '10,08', '33,2', '0,295', '0,509', '0,996', '5,74', '0,858', '0,784', '191', '38,7'],
     ['YOLO11n-seg', '2,86', '9,9', '0,280', '0,478', '0,994', '5,43', '0,856', '0,791', '68', '11,1']],
    ancha=True, nota='Negrita: mejor valor de cada columna. Dos etapas: YOLO26n (fruto, 640 px) → YOLO26s (lesiones, '
                     '1024 px). Latencia por imagen con ONNX Runtime en CPU, 4 hilos.')
fig('Figura3_cadena_segmentacion_severidad.png', 'Cadena de segmentación y severidad con YOLO26n-seg en imágenes de '
    'prueba: (1) imagen; (2) máscara del fruto; (3) recorte sin fondo; (4) instancias de lesión; (5) tejido sano frente '
    'a dañado; (6) severidad estimada frente a anotada, por daño.')
fig('Figura4_precision_vs_eficiencia.png', 'Precisión frente a costo. (a) mAP50-95 de lesiones y (b) CCC de severidad '
    'frente a la latencia ONNX en CPU (escala logarítmica). Barras: IC 95 % por *bootstrap*. Color: familia; círculo: '
    'nano; cuadrado: small o dos etapas.')
h2('Desempeño por clase')
p('La dificultad está en la clase, no en la arquitectura: los siete modelos ordenan las clases igual (Tabla II). La '
  'roña, con lesiones pequeñas, de borde nítido y color contrastante, alcanza un Dice de píxel de 0,88. La antracnosis '
  'y la mancha de aceite son lesiones grandes y amorfas cuyo borde es difícil de fijar, y se mezclan: el 25,1 % de los '
  'píxeles de mancha de aceite se asigna a antracnosis y el 12,9 % a tejido sano, y el 26,4 % de los de antracnosis '
  'se asigna a tejido sano. Las lesiones menores al 1 % del fruto casi no se recuperan en esas dos clases.')
tab('Métricas por clase de YOLO26n-seg en prueba',
    ['Clase', 'AP50', 'AP50-95', 'Prec.', 'Sens.', 'IoU píxel', 'Dice píxel'],
    [['Fruto', '0,980', '0,980', '1,000', '0,982', '0,993', '0,997'],
     ['Roña', '0,744', '0,541', '0,784', '0,630', '0,779', '0,876'],
     ['Mancha de aceite', '0,248', '0,196', '0,647', '0,234', '0,620', '0,765'],
     ['Antracnosis', '0,219', '0,198', '0,400', '0,238', '0,343', '0,511']],
    nota='Precisión y sensibilidad con confianza 0,25 e IoU 0,5.')
h2('Concordancia de la severidad')
p('La severidad total se estima mejor que el tipo de lesión, porque un píxel dañado mal clasificado sigue contando '
  'como dañado (Fig. 4). YOLO26n concuerda con la anotación con CCC 0,884 [IC 95 %: 0,80–0,94], sesgo +0,4 pp y '
  'límites de acuerdo de ±22,9 pp, y ubica el 80,7 % de los frutos en el grado correcto; la cadena de dos etapas, con '
  'CCC 0,898 [0,78–0,96], sesgo +1,5 pp, ±21,3 pp y 81,7 %. Los errores grandes se concentran en pocos frutos con '
  'lesiones extensas y difusas, donde el modelo omite o sobredimensiona una mancha.')
fig('Figura6_severidad_concordancia.png', 'Concordancia de la severidad. (a, b) Severidad estimada frente a anotada '
    '(línea discontinua: identidad; color: daño anotado). (c, d) Bland–Altman: diferencia frente a media, con sesgo y '
    'límites de acuerdo al 95 %.')
p('Ninguna diferencia entre YOLO26n y la cadena de dos etapas fue estadísticamente significativa (Tabla III). La cadena '
  'mejora la roña pequeña gracias a la mayor resolución relativa (la sensibilidad para lesiones menores al 0,05 % del '
  'fruto sube de 0,29 a 0,43), pero confunde más mancha de aceite con antracnosis (43 % de los píxeles, frente a 25 %). '
  'En el diagnóstico del fruto por daño dominante, YOLO26n acertó el 83,5 % y la cadena el 78,0 %. Como YOLO26n es '
  'además 10 veces más rápido en CPU y 5 veces más liviano, fue el elegido para la aplicación.')
tab('Prueba pareada por bootstrap entre YOLO26n y la cadena de dos etapas',
    ['Métrica', 'YOLO26n', 'Dos etapas', 'Diferencia [IC 95 %]', 'p'],
    [['mAP50-95 lesiones', '0,312', '0,308', '+0,004 [−0,022; +0,028]', '0,74'],
     ['mAP50 lesiones', '0,404', '0,390', '+0,014 [−0,015; +0,045]', '0,33'],
     ['mIoU lesiones', '0,581', '0,511', '+0,070 [−0,010; +0,144]', '0,08'],
     ['MAE severidad (pp)', '5,27', '4,65', '+0,62 [−0,56; +1,89]', '0,32'],
     ['CCC severidad', '0,884', '0,898', '−0,014 [−0,074; +0,047]', '0,60']],
    nota='2000 remuestreos de las 109 imágenes de prueba; diferencia = YOLO26n − dos etapas.')
h2('Exportación y exactitud dentro de la aplicación')
p('La exportación importa. YOLO26 ofrece una cabeza «uno a uno», que no necesita NMS y fue la que usó la versión 0.3.0 '
  'de la aplicación, y una cabeza «uno a muchos», que requiere NMS y fue la usada al entrenar y evaluar. Exportada con '
  'la cabeza uno a uno, la severidad baja a CCC 0,810; con la NMS dentro del grafo (fp32, 10,7 MB) llega a CCC 0,885 y '
  'difiere del modelo PyTorch en 0,36 pp por foto. La cuantización dinámica a int8 reduce el archivo a 3,2 MB, pero '
  'triplica esa diferencia (1,26 pp) y en la CPU x86 resultó más lenta (198 ms frente a 131 ms), así que la aplicación '
  'usa fp32.')
p('En la cadena completa de la aplicación, con el localizador del fruto y el recorte sobre gris, la severidad concuerda '
  'con la anotada con CCC 0,892, frente a 0,143 de la versión anterior (Tabla IV). La cadena no pierde exactitud frente '
  'al modelo evaluado solo, porque el recorte y el fondo gris reproducen las condiciones de entrenamiento; el modelo '
  'anterior fallaba porque se entrenó con máscaras automáticas y con otro gris de fondo (128). En las fotos de prueba, '
  'ya recortadas, el modelo A no encontró el fruto en 28 de 109 casos, y la ruta alternativa los recuperó.')
tab('Exactitud de la cadena de la aplicación en prueba (109 fotos)',
    ['Cadena', 'mAP50-95 lesiones', 'MAE (pp)', 'CCC', 'κw', 'Grado correcto'],
    [['App 0.3.0', '0,044', '16,32', '0,143', '0,100', '36,7 %'],
     ['**App 0.4.0**', '**0,319**', '**5,15**', '**0,892**', '**0,863**', '79,8 %'],
     ['YOLO26n solo', '0,312', '5,27', '0,884', '0,860', '**80,7 %**']],
    nota='App 0.4.0: modelo A + YOLO26n-seg + ruta alternativa; IC 95 % del CCC: 0,82–0,94.')
h2('Tiempos en emuladores de Android e iOS')
p('En el emulador de Pixel' + NB + '8 la aplicación analiza una foto de prueba en 285–318 ms (mediana), según la '
  'resolución elegida, y usa unos 400 MB de memoria (Tabla V). El modelo B ocupa cerca de la mitad del tiempo; la '
  'resolución apenas cambia el total, porque los modelos reciben siempre 480 y 640 px. La severidad calculada en Kotlin '
  'concuerda con la anotada igual que la réplica en Python (CCC 0,887).')
tab('La aplicación en el emulador de Pixel 8 (109 fotos de prueba)',
    ['Resolución', 'Total, mediana (P25–P75), ms', 'Modelo A (ms)', 'Modelo B (ms)', 'Memoria máx. (MB)', 'CCC'],
    [['Baja (640 px)', '285 (261–383)', '78', '158', '395', '0,889'],
     ['Media (1024 px)', '314 (294–379)', '97', '146', '407', '0,887'],
     ['Alta (2048 px)', '318 (271–400)', '93', '142', '401', '0,884']],
    nota='La primera resolución medida paga además la carga inicial de ONNX Runtime.')
p('Las dos versiones de la aplicación (Fig. 5) se probaron con cinco fotos completas, con fondo, una por tipo de caso '
  '(Fig. 6). Android e iOS difieren en 0,3 pp como máximo, porque usan el mismo archivo ONNX; la diferencia se atribuye '
  'a cómo cada sistema decodifica y reduce la foto. En las fotos de antracnosis, mancha de aceite y daño combinado la '
  'aplicación queda entre 1 y 4 pp por debajo de la anotación (26,6, 24,0 y 26,1 %) y asigna la categoría correcta; '
  'el fruto sano queda en 0 %. En la foto de roña ninguna versión detecta la lesión, de unos pocos milímetros (2,9 %), '
  'y en la combinada ambas asignan toda el área a mancha de aceite: son los límites descritos arriba. En el emulador de '
  'Android cada foto completa tarda 280–353 ms; en el simulador de iOS los dos modelos suman 475–669 ms.')
fig('Figura10_pantallas_android_ios.png', 'Pantallas de GulupaScan 0.4.0 con la foto de mancha de aceite. Arriba, '
    'Android (emulador de Pixel 8); abajo, iOS (simulador de iPhone). (a) Captura con selector de resolución. '
    '(b) Lesiones segmentadas y porcentaje de área. (c) Categoría comercial y consejo. (d) Detalles técnicos. '
    '(e) Métricas de evaluación que ve el usuario. (f) Historial guardado en el teléfono.', ancha=True)
fig('Figura11_android_ios.png', 'Cinco fotos completas en Android (emulador de Pixel 8) e iOS (simulador de iPhone), '
    'con el mismo modelo ONNX. (a) Severidad total (anillo: anotada; puntos: cada plataforma). (b) Tiempo por foto con '
    'los modelos ya cargados: modelo A (sólido), modelo B (rayado) y, solo en Android, el resto del proceso (gris).')
h2('Ajuste de hiperparámetros')
p('El ajuste no mejoró el modelo (Tabla VI). En las corridas cortas la aptitud subió de 0,801 a 0,924, pero, reentrenada '
  '150 épocas, la mejor variante (T2) quedó por debajo del modelo sin ajustar (E1) en todas las métricas, con una '
  'brecha clara en κw y en validación. Dos causas probables: la aptitud se midió a las 30 épocas, cuando rinde más lo '
  'que acelera el aprendizaje (la variante usa menos aumentos) que lo que generaliza, y la validación tiene solo 84 '
  'imágenes, así que elegir entre 30 variantes sobre ella tiende a ajustarse a su ruido. La aplicación usa E1 con '
  'semilla 0, que es además la mejor de sus tres semillas; con otra semilla lo esperable es un CCC de 0,87 ± 0,02.')
tab('Modelo sin ajustar (E1) frente al ajustado (T2): media ± desviación estándar de tres semillas',
    ['Métrica', 'E1', 'T2'],
    [['mAP50-95 de máscaras (validación)', '0,491 ± 0,009', '0,475 ± 0,003'],
     ['mAP50-95 lesiones', '0,312 ± 0,010', '0,291 ± 0,023'],
     ['mIoU lesiones', '0,507 ± 0,065', '0,474 ± 0,051'],
     ['MAE severidad (pp)', '5,47 ± 0,21', '6,17 ± 0,69'],
     ['CCC severidad', '0,867 ± 0,015', '0,825 ± 0,042'],
     ['κw de grados', '0,863 ± 0,010', '0,789 ± 0,020']],
    nota='Partición de prueba, salvo la primera fila.')

h1('Discusión')
p('**La severidad es más robusta que el diagnóstico.** Un CCC de 0,88 coexiste con un AP50 de 0,2 en antracnosis y '
  'mancha de aceite, y las dos cosas son compatibles: el AP exige que cada instancia coincida en clase y forma, '
  'mientras que la severidad solo suma píxeles dañados. Para informar el porcentaje de fruto afectado y la categoría '
  'comercial el modelo ya es útil; para un diagnóstico diferencial entre esas dos enfermedades, todavía no. Su '
  'confusión tiene razón visual: en estados avanzados ambas son manchas oscuras, hundidas y de borde difuso, aparecen '
  'juntas en el mismo fruto y sus límites son subjetivos, porque la misma mancha puede anotarse como un polígono grande '
  'o como varios pequeños.')
p('**Más capacidad no ayudó.** Ni los modelos small, ni la cadena de dos etapas, ni el ajuste de hiperparámetros '
  'superaron de forma significativa a YOLO26n. El límite parece estar en los datos y en la ambigüedad de la anotación, '
  'no en la arquitectura; la única ventaja clara de la cadena, la roña incipiente, se paga con un costo 10 veces mayor '
  'en el teléfono.')
p('**Limitaciones.** La prueba tiene 109 imágenes y 42 lesiones de antracnosis, así que diferencias menores a unos 0,03 '
  'en mAP50-95 no son detectables; entre semillas, el mAP50-95 de lesiones varió ±0,010, del orden de las diferencias '
  'entre familias. Todas las imágenes vienen de la misma campaña y del mismo flujo de recorte con fondo gris: falta una '
  'validación externa con fotos de campo y una segunda anotación independiente para conocer el acuerdo entre '
  'anotadores. La evaluación en dispositivos se hizo en emuladores: la exactitud es la que tendría un teléfono, porque '
  'el modelo y el cálculo no cambian, pero los tiempos corresponden a la CPU del computador anfitrión. Por último, el '
  'localizador del fruto de la aplicación se heredó de la versión anterior y no se reentrenó.')

h1('Conclusiones')
p('YOLO26n-seg estima la severidad de daños epidérmicos en gulupa con alta concordancia con la anotación (CCC 0,884, '
  'MAE 5,3 pp, κw 0,86), corre en 60 ms en CPU y ocupa 10,6 MB. Dentro de la aplicación GulupaScan, exportado a ONNX '
  'con la NMS en el grafo, conserva esa exactitud (CCC 0,892) y analiza una foto en unos 0,3 s en un emulador de '
  'Android, con resultados iguales en iOS. La separación fruto/fondo está resuelta y la roña se segmenta bien; la '
  'antracnosis y la mancha de aceite siguen siendo el límite. Las mejoras siguientes deben venir de los datos: más '
  'ejemplos de antracnosis, una revisión fitopatológica de los frutos con ambos daños, un criterio común para anotar '
  'lesiones extensas y una validación con fotos de campo.')

# ============================================================== utilidades =============================================

TOKEN = re.compile(r'\*\*(.+?)\*\*|\*(.+?)\*|\[@([\w,]+)\]|(https?://\S+?)(?=[.,;]?(?:\s|$))')
ORDEN_REFS = []


def citar(claves):
    for k in claves:
        if k not in ORDEN_REFS:
            ORDEN_REFS.append(k)
    return [ORDEN_REFS.index(k) + 1 for k in claves]


def piezas(texto):
    """Divide el texto con marcas en piezas (tipo, texto): n normal, b negrita, i cursiva, c cita, u url."""
    out, i = [], 0
    for m in TOKEN.finditer(texto):
        if m.start() > i:
            out.append(('n', texto[i:m.start()]))
        if m.group(1):
            out.append(('b', m.group(1)))
        elif m.group(2):
            out.append(('i', m.group(2)))
        elif m.group(3):
            out.append(('c', m.group(3).split(',')))
        else:
            out.append(('u', m.group(4)))
        i = m.end()
    if i < len(texto):
        out.append(('n', texto[i:]))
    return out


def romano(n):
    return ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'][n - 1]


def subindices(texto):
    """'*L*a' -> L con subíndice a (variables de la ecuación en el texto)."""
    return texto


# Asignar números de cita en orden de aparición (resumen sin citas; cuerpo y pies en orden).
for b in C:
    if b[0] == 'p':
        for t, v in piezas(b[1]):
            if t == 'c':
                citar(v)
for k in REFS:  # referencias no citadas al final (no debería haber)
    if k not in ORDEN_REFS:
        raise SystemExit(f'Referencia sin citar: {k}')

# ============================================================== LaTeX ==================================================

LTX = {'κ': r'$\kappa$', '±': r'$\pm$', '≥': r'$\geq$', '≤': r'$\leq$', '×': r'$\times$', '→': r'$\rightarrow$',
       '°': r'$^{\circ}$', '²': r'$^{2}$', '≈': r'$\approx$', '−': r'$-$', '—': '---', '–': '--', '%': r'\%',
       '&': r'\&', '_': r'\_', '#': r'\#', '$': r'\$', '·': r'$\cdot$', '“': '``', '”': "''", NB: '~',
       '«': r'\guillemotleft{}', '»': r'\guillemotright{}', '[': '[', ']': ']', '<': r'$<$', '>': r'$>$',
       '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '\\': r'\textbackslash{}'}


def lx(s):
    return ''.join(LTX.get(ch, ch) for ch in s)


def latex_texto(texto):
    out = []
    pz = piezas(texto)
    for j, (t, v) in enumerate(pz):
        if t == 'n':
            out.append(lx(v))
        elif t == 'b':
            out.append(r'\textbf{' + latex_texto(v) + '}')
        elif t == 'i':
            # variable de la ecuación seguida de subíndice: *L*a -> $L_a$
            sig = pz[j + 1][1] if j + 1 < len(pz) and pz[j + 1][0] == 'n' else ''
            if v in ('L',) and sig[:1] in ('a', 'm', 'r'):
                out.append(r'$L_' + sig[0] + '$')
                pz[j + 1] = ('n', sig[1:])
            elif v == 'F':
                out.append('$F$')
            else:
                out.append(r'\textit{' + lx(v) + '}')
        elif t == 'c':
            out.append(r'~\cite{' + ','.join(v) + '}')
        else:
            out.append(r'\protect\url{' + v + '}')  # \protect: hay URL dentro de \thanks
    s = ''.join(out)
    return s.replace(' ~\\cite', '~\\cite')


def latex():
    L = [r'\documentclass[lettersize,journal]{IEEEtran}',
         r'\usepackage[utf8]{inputenc}', r'\usepackage[T1]{fontenc}',
         r'\usepackage[spanish,es-noshorthands,es-tabla,es-nodecimaldot]{babel}',
         r'\usepackage{amsmath,amssymb}', r'\usepackage{graphicx}', r'\usepackage{cite}', r'\usepackage{url}', r'\usepackage[hidelinks]{hyperref}',
         r'\usepackage{array}', r'\usepackage{stfloats}',
         r'\addto\captionsspanish{\renewcommand{\figurename}{Fig.}\renewcommand{\tablename}{TABLA}}',
         r'\renewcommand{\IEEEkeywordsname}{Términos de indexación}',
         r'\graphicspath{{figuras/}}', '', r'\begin{document}', '',
         r'\title{' + lx(TITULO) + '}', '',
         r'\author{' + ', '.join(a.replace(' ', '~') for a in AUTORES[:-1]) + ' y ' + AUTORES[-1].replace(' ', '~')
         + ''.join(r'\thanks{' + latex_texto(n) + '}' for n in NOTAS) + '}', '',
         r'\markboth{IEEE Transactions on AgriFood Electronics}{Castillo Sanabria \MakeLowercase{\textit{et al.}}: '
         r'Severidad de daños epidérmicos en gulupa con YOLO26}', '',
         r'\maketitle', '', r'\begin{abstract}', latex_texto(RESUMEN), r'\end{abstract}', '',
         r'\begin{IEEEkeywords}', latex_texto(TERMINOS) + '.', r'\end{IEEEkeywords}', '']
    nfig = ntab = 0
    primero = True
    for b in C:
        if b[0] == 'h1':
            L += ['', r'\section{' + lx(b[1]) + '}']
        elif b[0] == 'h2':
            L += [r'\subsection{' + lx(b[1]) + '}']
        elif b[0] == 'p':
            t = latex_texto(b[1])
            if primero:  # letra capital de IEEE
                m = re.match(r'La (\w+)', t)
                t = r'\IEEEPARstart{L}{a} ' + t[3:] if m else t
                primero = False
            L += [t, '']
        elif b[0] == 'eq':
            L += [r'\begin{equation}', r'\mathrm{Sev}\,(\%) = 100\cdot\frac{\left|\left(L_{a}\cup L_{m}\cup L_{r}\right)'
                  r'\cap F\right|}{|F|}', r'\label{eq:sev}', r'\end{equation}']
        elif b[0] == 'fig':
            nfig += 1
            env = 'figure*' if b[3] else 'figure'
            ancho = r'0.95\textwidth' if b[3] else r'\columnwidth'
            L += [r'\begin{' + env + '}[!t]', r'\centering', r'\includegraphics[width=' + ancho + ']{' + b[1] + '}',
                  r'\caption{' + latex_texto(b[2]) + '}', r'\label{fig:' + str(nfig) + '}', r'\end{' + env + '}', '']
        elif b[0] == 'tab':
            ntab += 1
            _, titulo, cab, filas, ancha, nota = b
            env = 'table*' if ancha else 'table'
            cols = 'l' + 'c' * (len(cab) - 1)
            L += [r'\begin{' + env + '}[!t]', r'\caption{' + latex_texto(titulo) + '}', r'\label{tab:' + str(ntab) + '}',
                  r'\centering', r'\footnotesize', r'\setlength{\tabcolsep}{3pt}',
                  r'\begin{tabular}{' + cols + '}', r'\hline',
                  ' & '.join(r'\textbf{' + latex_texto(c) + '}' for c in cab) + r' \\', r'\hline']
            L += [' & '.join(latex_texto(c) for c in f) + r' \\' for f in filas]
            L += [r'\hline', r'\end{tabular}']
            if nota:
                L += [r'\par\vspace{2pt}{\scriptsize ' + latex_texto(nota) + '}']
            L += [r'\end{' + env + '}', '']
    L += ['', r'\begin{thebibliography}{' + str(len(ORDEN_REFS)) + '}']
    for k in ORDEN_REFS:
        L += [r'\bibitem{' + k + '}', latex_texto(REFS[k]), '']
    L += [r'\end{thebibliography}', '', r'\end{document}', '']
    return '\n'.join(L)


# ============================================================== Word ===================================================

PPR_TEXTO = ('<w:pPr><w:widowControl w:val="0"/><w:spacing w:line="252" w:lineRule="auto"/>'
             '<w:ind w:firstLine="202"/><w:jc w:val="both"/></w:pPr>')
SECT_2COL = ('<w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="12240" w:h="15840"/>'
             '<w:pgMar w:top="1008" w:right="936" w:bottom="1008" w:left="936" w:header="432" w:footer="432" w:gutter="0"/>'
             '<w:cols w:num="2" w:space="288"/></w:sectPr>')
SECT_1COL = ('<w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="12240" w:h="15840"/>'
             '<w:pgMar w:top="1008" w:right="936" w:bottom="1008" w:left="936" w:header="432" w:footer="432" w:gutter="0"/>'
             '<w:cols w:space="288"/></w:sectPr>')


def run(t, b=False, i=False, sz=None, sc=False):
    rp = ('<w:b/>' if b else '') + ('<w:i/>' if i else '') + ('<w:smallCaps/>' if sc else '') + \
         (f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' if sz else '')
    return f'<w:r>{"<w:rPr>" + rp + "</w:rPr>" if rp else ""}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


HIPER = []


def runs_word(texto, sz=None, b=False):
    out = []
    pz = piezas(texto)
    for j, (t, v) in enumerate(pz):
        if t == 'n':
            out.append(run(v, b=b, sz=sz))
        elif t == 'b':
            out.append(runs_word(v, sz=sz, b=True))
        elif t == 'i':
            sig = pz[j + 1][1] if j + 1 < len(pz) and pz[j + 1][0] == 'n' else ''
            if v == 'L' and sig[:1] in ('a', 'm', 'r'):  # L con subíndice
                out.append(run('L', i=True, sz=sz))
                out.append(f'<w:r><w:rPr><w:vertAlign w:val="subscript"/>'
                           f'{f"<w:sz w:val=\"{sz}\"/>" if sz else ""}</w:rPr><w:t>{sig[0]}</w:t></w:r>')
                pz[j + 1] = ('n', sig[1:])
            else:
                out.append(run(v, i=True, b=b, sz=sz))
        elif t == 'c':
            out.append(run('[' + '], ['.join(str(n) for n in citar(v)) + ']', sz=sz))
        else:
            HIPER.append(v)  # hipervínculo real (relación externa en document.xml.rels)
            szx = f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' if sz else ''
            out.append(f'<w:hyperlink r:id="rIdLnk{len(HIPER)}" w:history="1"><w:r><w:rPr><w:rStyle w:val="Hyperlink"/>'
                       f'{szx}</w:rPr><w:t xml:space="preserve">{escape(v)}</w:t></w:r></w:hyperlink>')
    return ''.join(out)


def par(texto, ppr=PPR_TEXTO, sz=None):
    return f'<w:p>{ppr}{runs_word(texto, sz=sz)}</w:p>'


def ecuacion_omml():
    def r(t, sty=None):
        return f'<m:r>{"<m:rPr><m:sty m:val=\"p\"/></m:rPr>" if sty else ""}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'

    def sub(a, b):
        return f'<m:sSub><m:e>{r(a)}</m:e><m:sub>{r(b)}</m:sub></m:sSub>'
    num = r('|(') + sub('L', 'a') + r('∪') + sub('L', 'm') + r('∪') + sub('L', 'r') + r(')∩F|')
    om = r('Sev', 1) + r(' (%)=100·') + f'<m:f><m:num>{num}</m:num><m:den>{r("|F|")}</m:den></m:f>'
    return ('<w:p><w:pPr><w:tabs><w:tab w:val="center" w:pos="2520"/><w:tab w:val="right" w:pos="5040"/></w:tabs>'
            '<w:spacing w:before="120" w:after="120"/></w:pPr><w:r><w:tab/></w:r>'
            f'<m:oMath>{om}</m:oMath><w:r><w:tab/><w:t>(1)</w:t></w:r></w:p>')


class Word:
    def __init__(self):
        self.imgs = []  # (rid, nombre, ruta)
        self.nfig = 0
        self.ntab = 0
        self.ids = 100

    def imagen(self, archivo, ancho_in):
        self.ids += 1
        rid = f'rIdArt{self.ids}'
        nombre = f'art_{self.ids}.png'
        ruta = os.path.join(FIGS, archivo)
        self.imgs.append((rid, nombre, ruta))
        w, h = Image.open(ruta).size
        cx = int(ancho_in * 914400)
        cy = int(cx * h / w)
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
                f'<wp:docPr id="{self.ids}" name="{nombre}"/><wp:cNvGraphicFramePr/>'
                '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:nvPicPr><pic:cNvPr id="0" name="{nombre}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                '</wp:inline></w:drawing></w:r>')

    def figura(self, archivo, pie, ancha):
        self.nfig += 1
        x = []
        if ancha:
            x.append(f'<w:p><w:pPr>{SECT_2COL}</w:pPr></w:p>')
        x.append('<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/></w:pPr>'
                 + self.imagen(archivo, 6.8 if ancha else 3.45) + '</w:p>')
        x.append('<w:p><w:pPr><w:spacing w:after="160"/><w:jc w:val="both"/></w:pPr>'
                 + run(f'Fig. {self.nfig}. ', sz=16) + runs_word(pie, sz=16) + '</w:p>')
        if ancha:
            x.append(f'<w:p><w:pPr>{SECT_1COL}</w:pPr></w:p>')
        return ''.join(x)

    def tabla(self, titulo, cab, filas, ancha, nota):
        self.ntab += 1
        total = 10200 if ancha else 5000
        # ancho mínimo de cada columna: la celda más larga (los números no se parten) o la palabra más larga
        # de la cabecera; el sobrante se reparte en proporción
        limpio = lambda t: re.sub(r'\*', '', str(t))
        largos = [max([len(limpio(f[j])) for f in filas] + [1.2 * len(w) for w in limpio(cab[j]).split()]) + 1.5
                  for j in range(len(cab))]
        anchos = [int(total * l / sum(largos)) for l in largos]
        anchos[-1] += total - sum(anchos)
        x = []
        if ancha:
            x.append(f'<w:p><w:pPr>{SECT_2COL}</w:pPr></w:p>')
        cent = '<w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr>'
        x.append(f'<w:p>{cent}{run("TABLA " + romano(self.ntab), sz=16)}</w:p>')
        x.append('<w:p><w:pPr><w:keepNext/><w:spacing w:after="60"/><w:jc w:val="center"/></w:pPr>'
                 + run(re.sub(r'\*', '', titulo), sz=16, sc=True) + '</w:p>')
        borde = '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>' \
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        x.append(f'<w:tbl><w:tblPr><w:jc w:val="center"/><w:tblW w:w="{total}" w:type="dxa"/>'
                 f'<w:tblBorders>{borde}</w:tblBorders><w:tblLayout w:type="fixed"/>'
                 '<w:tblCellMar><w:left w:w="45" w:type="dxa"/><w:right w:w="45" w:type="dxa"/></w:tblCellMar>'
                 '</w:tblPr><w:tblGrid>' + ''.join(f'<w:gridCol w:w="{a}"/>' for a in anchos) + '</w:tblGrid>')
        for k, fila in enumerate([cab] + filas):
            x.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' if k else '<w:tr><w:trPr><w:tblHeader/></w:trPr>')
            for j, celda in enumerate(fila):
                tc = f'<w:tcW w:w="{anchos[j]}" w:type="dxa"/><w:vAlign w:val="center"/>'
                if k == 0:
                    tc += '<w:tcBorders><w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/></w:tcBorders>'
                jc = 'left' if j == 0 else 'center'
                x.append(f'<w:tc><w:tcPr>{tc}</w:tcPr><w:p><w:pPr><w:keepNext/><w:spacing w:before="10" w:after="10"/>'
                         f'<w:jc w:val="{jc}"/></w:pPr>{runs_word(celda, sz=15, b=(k == 0))}</w:p></w:tc>')
            x.append('</w:tr>')
        x.append('</w:tbl>')
        if nota:
            x.append('<w:p><w:pPr><w:spacing w:before="40" w:after="160"/><w:jc w:val="both"/></w:pPr>'
                     + runs_word(nota, sz=14) + '</w:p>')
        else:
            x.append('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')
        if ancha:
            x.append(f'<w:p><w:pPr>{SECT_1COL}</w:pPr></w:p>')
        return ''.join(x)


def word(salida):
    tmp = salida + '.d'
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(PLANTILLA) as z:
        z.extractall(tmp)
    dpath = os.path.join(tmp, 'word', 'document.xml')
    d = open(dpath, encoding='utf-8').read()
    cuerpo_ini = d.index('<w:body>') + len('<w:body>')
    ps = list(re.finditer(r'<w:p[ >].*?</w:p>', d, re.S))
    # párrafos de la plantilla que se conservan: 0 título, 2 autores, 4 fin de la sección de una columna,
    # 5 llamada a la nota de afiliación
    p_tit, p_aut, p_sec, p_nota = (ps[i].group(0) for i in (0, 2, 4, 5))
    sect_final = re.search(r'<w:sectPr(?:(?!<w:sectPr).)*?</w:sectPr>\s*</w:body>', d, re.S).group(0)
    sect_final = sect_final.replace('</w:body>', '')
    sect_final = sect_final.replace('<w:pgNumType w:start="1"/>', '')  # la numeración sigue desde la primera sección

    titulo = re.sub(r'(<w:pPr>.*?</w:pPr>).*</w:p>', lambda m: m.group(1) + run(TITULO) + '</w:p>', p_tit, flags=re.S)
    aut = ', '.join(AUTORES[:-1]) + ' y ' + AUTORES[-1]
    autores = re.sub(r'(<w:pPr>.*?</w:pPr>).*</w:p>', lambda m: m.group(1) + run(aut, sz=22) + '</w:p>', p_aut, flags=re.S)
    resumen = ('<w:p><w:pPr><w:spacing w:before="20"/><w:ind w:firstLine="202"/><w:jc w:val="both"/></w:pPr>'
               + run('Resumen', b=True, i=True, sz=18) + run('—', b=True, sz=18) + runs_word(RESUMEN, sz=18, b=True)
               + '</w:p>')
    terminos = ('<w:p><w:pPr><w:spacing w:before="120" w:after="200"/><w:ind w:firstLine="202"/><w:jc w:val="both"/></w:pPr>'
                + run('Términos de indexación', b=True, i=True, sz=18) + run('—', b=True, sz=18)
                + runs_word(TERMINOS + '.', sz=18, b=True) + '</w:p>')

    W = Word()
    x = [titulo, autores, p_sec, p_nota, resumen, terminos]
    n1 = n2 = 0
    primero = True
    for b in C:
        if b[0] == 'h1':
            n1 += 1
            n2 = 0
            x.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{run(romano(n1) + ". " + b[1])}</w:p>')
        elif b[0] == 'h2':
            n2 += 1
            x.append('<w:p><w:pPr><w:pStyle w:val="Heading2"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>'
                     f'</w:pPr>{run(chr(64 + n2) + ". " + b[1])}</w:p>')
        elif b[0] == 'p':
            if primero:  # primera palabra en versalitas, como en la plantilla
                primero = False
                pal, resto = b[1].split(' ', 1)
                x.append(f'<w:p>{PPR_TEXTO.replace("<w:ind w:firstLine=\"202\"/>", "")}{run(pal.upper(), sc=False)}'
                         f'{runs_word(" " + resto)}</w:p>')
            else:
                x.append(par(b[1]))
        elif b[0] == 'eq':
            x.append(ecuacion_omml())
        elif b[0] == 'fig':
            x.append(W.figura(b[1], b[2], b[3]))
        elif b[0] == 'tab':
            x.append(W.tabla(*b[1:]))
    x.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{run("Referencias")}</w:p>')
    for k in ORDEN_REFS:
        x.append('<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:ind w:left="360" w:hanging="360"/>'
                 f'<w:jc w:val="left"/></w:pPr>{runs_word(REFS[k], sz=16)}</w:p>')
    d = d[:cuerpo_ini] + ''.join(x) + sect_final + '</w:body></w:document>'
    open(dpath, 'w', encoding='utf-8').write(d)

    # nota al pie de afiliación (id 1) y sin la nota de ejemplo (id 2)
    fpath = os.path.join(tmp, 'word', 'footnotes.xml')
    f = open(fpath, encoding='utf-8').read()
    nota = ''.join('<w:p><w:pPr><w:ind w:firstLine="202"/><w:jc w:val="both"/></w:pPr>' + runs_word(n, sz=16) + '</w:p>'
                   for n in NOTAS)
    # en la nota al pie el enlace va como texto: sus relaciones vivirían en footnotes.xml.rels
    nota = re.sub(r'<w:hyperlink [^>]*>(.*?)</w:hyperlink>', lambda m: m.group(1), nota)
    f = re.sub(r'(<w:footnote [^>]*w:id="1"[^>]*>).*?(</w:footnote>)', lambda m: m.group(1) + nota + m.group(2), f, flags=re.S)
    f = re.sub(r'<w:footnote [^>]*w:id="2"[^>]*>.*?</w:footnote>', '', f, flags=re.S)
    open(fpath, 'w', encoding='utf-8').write(f)

    hpath = os.path.join(tmp, 'word', 'header1.xml')
    h = open(hpath, encoding='utf-8').read()
    h = h.replace('&gt; REPLACE THIS LINE WITH YOUR MANUSCRIPT ID NUMBER (DOUBLE-CLICK HERE TO EDIT) &lt;',
                  '&gt; IEEE TRANSACTIONS ON AGRIFOOD ELECTRONICS: MANUSCRITO EN PREPARACIÓN &lt;')
    open(hpath, 'w', encoding='utf-8').write(h)

    # idioma español para la revisión ortográfica
    spath = os.path.join(tmp, 'word', 'styles.xml')
    s = open(spath, encoding='utf-8').read()
    s = s.replace('<w:lang w:val="en-US" w:eastAsia="en-US" w:bidi="ar-SA"/>',
                  '<w:lang w:val="es-CO" w:eastAsia="en-US" w:bidi="ar-SA"/>', 1)
    open(spath, 'w', encoding='utf-8').write(s)

    # imágenes y relaciones
    rpath = os.path.join(tmp, 'word', '_rels', 'document.xml.rels')
    r = open(rpath, encoding='utf-8').read()
    rels = ''.join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                   f'Target="media/{nom}"/>' for rid, nom, _ in W.imgs)
    rels += ''.join(f'<Relationship Id="rIdLnk{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                    f'relationships/hyperlink" Target="{escape(u)}" TargetMode="External"/>' for i, u in enumerate(HIPER))
    r = r.replace('</Relationships>', rels + '</Relationships>')
    open(rpath, 'w', encoding='utf-8').write(r)
    for _, nom, ruta in W.imgs:
        shutil.copy(ruta, os.path.join(tmp, 'word', 'media', nom))

    # propiedades del documento
    cpath = os.path.join(tmp, 'docProps', 'core.xml')
    c = open(cpath, encoding='utf-8').read()
    c = re.sub(r'<dc:title>.*?</dc:title>', f'<dc:title>{escape(TITULO)}</dc:title>', c, flags=re.S)
    c = re.sub(r'<dc:creator>.*?</dc:creator>', f'<dc:creator>{escape("; ".join(AUTORES))}</dc:creator>', c, flags=re.S)
    c = re.sub(r'<cp:lastModifiedBy>.*?</cp:lastModifiedBy>', f'<cp:lastModifiedBy>{escape(AUTORES[0])}</cp:lastModifiedBy>', c)
    open(cpath, 'w', encoding='utf-8').write(c)

    if os.path.exists(salida):
        os.remove(salida)
    with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED) as z:
        for raiz, _, fs in os.walk(tmp):
            for fn in fs:
                full = os.path.join(raiz, fn)
                z.write(full, os.path.relpath(full, tmp).replace(os.sep, '/'))
    shutil.rmtree(tmp)
    return W


if __name__ == '__main__':
    os.makedirs(os.path.join(AQUI, 'word'), exist_ok=True)
    os.makedirs(os.path.join(AQUI, 'latex', 'figuras'), exist_ok=True)
    W = word(os.path.join(AQUI, 'word', 'GulupaScan_IEEE.docx'))
    tex = latex()
    open(os.path.join(AQUI, 'latex', 'GulupaScan_IEEE.tex'), 'w', encoding='utf-8').write(tex)
    shutil.copy(os.path.join(AQUI, 'plantilla', 'latex', 'IEEEtran.cls'), os.path.join(AQUI, 'latex', 'IEEEtran.cls'))
    for b in C:
        if b[0] == 'fig':
            shutil.copy(os.path.join(FIGS, b[1]), os.path.join(AQUI, 'latex', 'figuras', b[1]))
    raros = sorted({ch for ch in tex if ord(ch) > 0xFF and ch not in 'ŁłŒœ'})
    palabras = sum(len(re.sub(r'\*|\[@[\w,]+\]', '', b[1]).split()) for b in C if b[0] == 'p') + len(RESUMEN.split())
    print(f'Word: {W.nfig} figuras, {W.ntab} tablas, {len(ORDEN_REFS)} referencias; {palabras} palabras de texto')
    if raros:
        print('Caracteres fuera de Latin-1 en el .tex (revisar):', raros)
