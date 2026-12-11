"""Convierte un informe Markdown de esta carpeta en PDF (A4) con Chrome sin interfaz.

uso: python construir_pdf.py INFORME_ronda2_11_modelos.md
requiere: pip install markdown; Google Chrome instalado.
Las imágenes se incrustan en el HTML intermedio, así que el PDF no depende de rutas.
"""
import base64, os, re, subprocess, sys, tempfile
import markdown

AQUI = os.path.dirname(os.path.abspath(__file__))
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #191919; }
h1 { font-size: 18pt; margin: 0 0 4pt; } h2 { font-size: 13pt; margin: 16pt 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; } p, li { margin: 3pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 8pt; font-size: 8.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #ccc; padding: 3pt 5pt; text-align: left; vertical-align: top; } th { background: #f1f1f1; }
img { max-width: 100%; display: block; margin: 8pt auto 2pt; page-break-inside: avoid; }
p:has(> img) { page-break-inside: avoid; } em { color: #444; } code { font-size: 8.5pt; background: #f4f4f4; padding: 0 2pt; }
a { color: #1a5fb4; text-decoration: none; }
"""


def incrustar(html, base):
    def rep(m):
        ruta = os.path.normpath(os.path.join(base, m.group(1)))
        tipo = 'png' if ruta.lower().endswith('.png') else 'jpeg'
        return f'src="data:image/{tipo};base64,{base64.b64encode(open(ruta, "rb").read()).decode()}"'
    return re.sub(r'src="([^"]+\.(?:png|jpg|jpeg))"', rep, html)


def main():
    md = os.path.join(AQUI, sys.argv[1])
    cuerpo = markdown.markdown(open(md, encoding='utf-8').read(), extensions=['tables'])
    html = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{incrustar(cuerpo, AQUI)}</body></html>'
    tmp = os.path.join(tempfile.gettempdir(), 'informe_tmp.html')
    open(tmp, 'w', encoding='utf-8').write(html)
    pdf = md[:-3] + '.pdf'
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={pdf}', 'file:///' + tmp.replace('\\', '/')],
                   check=True, capture_output=True)
    print(pdf, os.path.getsize(pdf) // 1024, 'KB')


if __name__ == '__main__':
    main()
