# Artículo en formato IEEE Transactions (español)

Versión del informe de GulupaScan v2 en la plantilla de *IEEE Transactions on AgriFood Electronics*, preparada
como ejercicio académico. El texto está en español.

| Archivo | Qué es |
|---|---|
| `word/GulupaScan_IEEE.docx` | Artículo en la plantilla Word oficial de IEEE (7 páginas) |
| `word/GulupaScan_IEEE.pdf` | El mismo artículo exportado a PDF desde Word |
| `latex/GulupaScan_IEEE.tex` | El mismo artículo con `IEEEtran.cls`; compilar con pdflatex (por ejemplo, subir la carpeta `latex/` a Overleaf) |
| `latex/figuras/` | Figuras que usa el `.tex` |
| `construir_articulo.py` | Genera el Word y el LaTeX desde un único contenido; editar el texto ahí y volver a correrlo |
| `plantilla/` | Plantillas oficiales de IEEE (Word y LaTeX), sin modificar |

```bash
python docs/articulo/construir_articulo.py      # requiere Pillow
```

Después de generar el Word conviene abrirlo y guardarlo una vez en Word, que recalcula el diseño.

Pendiente de revisar antes de enviarlo:
- Las referencias se escribieron a mano: comprobar cada una (en especial el año de YOLO26) con la fuente original.
- El correo de D. H. Lavado González no está en la nota de afiliación.
- Las figuras conservan sus textos en español; las capturas muestran la app en español.
