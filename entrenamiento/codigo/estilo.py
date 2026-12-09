"""Estilo común de figuras (paletas validadas para daltonismo con el validador dataviz)."""
import os
import matplotlib as mpl
import matplotlib.pyplot as plt

R = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(R, 'informe', 'figuras')
os.makedirs(FIG, exist_ok=True)

TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
# familias de modelos (orden fijo)
C_MOD = {'YOLO26': '#257de0', 'YOLO11': '#f47230', 'YOLOv8': '#00b894', 'Mask R-CNN': '#f2a600', 'Dos etapas': '#ee7fac'}
# clases de daño (y tejido sano)
C_CLS = {'fruit': '#008a17', 'anthracnose': '#ec4647', 'oil_spot': '#f2a600', 'scab': '#6a4ce2'}
NOM = {'fruit': 'Fruto', 'anthracnose': 'Antracnosis', 'oil_spot': 'Mancha de aceite', 'scab': 'Roña (scab)',
       'Healthy': 'Sin daño', 'Combinado': 'Daños combinados', 'Anthracnose': 'Antracnosis', 'Oil_spot': 'Mancha de aceite', 'Scab': 'Roña'}
# BGR para superposiciones en OpenCV
BGR = {k: tuple(int(v[i:i + 2], 16) for i in (5, 3, 1)) for k, v in C_CLS.items()}

mpl.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 9, 'axes.labelsize': 8,
    'axes.edgecolor': TXT2, 'axes.labelcolor': TXT, 'xtick.color': TXT2, 'ytick.color': TXT2,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID,
    'grid.linewidth': 0.6, 'axes.axisbelow': True, 'legend.frameon': False, 'lines.linewidth': 2,
    'figure.dpi': 150, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'axes.titleweight': 'bold',
    'axes.titlelocation': 'left', 'pdf.fonttype': 42,
})


def familia(name):
    n = name.lower()
    if name.startswith('E2_'):
        return 'Dos etapas'
    if 'maskrcnn' in n:
        return 'Mask R-CNN'
    if 'yolo26' in n:
        return 'YOLO26'
    if 'yolo11' in n:
        return 'YOLO11'
    return 'YOLOv8'


def etiqueta(name):
    if name.startswith('E2_'):
        a, b = name[3:].split('+')
        return f"2 etapas: {a.split('_')[1]}→{b.split('_')[1]}@{b.split('_')[-1]}"
    if 'maskrcnn' in name:
        return 'Mask R-CNN R50'
    p = name.split('_')
    return f"{p[1].replace('yolo', 'YOLO').replace('YOLOv', 'YOLOv')}-seg@{p[2]}"


def guardar(fig, nombre):
    fig.savefig(os.path.join(FIG, nombre + '.png'))
    fig.savefig(os.path.join(FIG, nombre + '.pdf'))
    plt.close(fig)


def panel(ax, letra):
    ax.text(-0.12, 1.06, letra, transform=ax.transAxes, fontsize=11, fontweight='bold', va='bottom', color=TXT)


TIPOS = ['Healthy', 'Anthracnose', 'Oil_spot', 'Scab', 'Combinado']
C_TIPO = {'Healthy': '#acdeb0', 'Anthracnose': C_CLS['anthracnose'], 'Oil_spot': C_CLS['oil_spot'], 'Scab': C_CLS['scab'], 'Combinado': '#666666'}


def tipo_dano():
    """imagen -> tipo de daño ANOTADO (no la carpeta): Healthy (sin daño), Anthracnose, Oil_spot, Scab o Combinado."""
    import pandas as pd
    df = pd.read_csv(os.path.join(R, 'resultados', 'conteos_por_imagen.csv'))
    m = {'sin_dano': 'Healthy', 'anthracnose': 'Anthracnose', 'oil_spot': 'Oil_spot', 'scab': 'Scab', 'combinado': 'Combinado'}
    return dict(zip(df.imagen, df.tipo_dano.map(m)))
