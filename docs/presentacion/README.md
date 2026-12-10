# Presentación interactiva de GulupaScan

`index.html` es la presentación de los resultados de GulupaScan v2 (33 diapositivas, 16:9). Es un solo
archivo: trae dentro las imágenes, el estilo y el código, y no usa librerías ni internet.

**Cómo verla:** descargue `index.html` y ábralo con cualquier navegador (doble clic). GitHub muestra el
código del archivo, no la presentación.

**Cómo moverse:**

| Acción | Teclas o gesto |
|---|---|
| Avanzar | → ↓ espacio, Av Pág, rueda del ratón hacia abajo, deslizar a la izquierda, botón › |
| Retroceder | ← ↑ Re Pág, rueda hacia arriba, deslizar a la derecha, botón ‹ |
| Primera o última | Inicio, Fin |
| Pantalla completa | F o el botón ⛶ |
| Fondo claro u oscuro | T o el botón ☀ (se recuerda en el navegador; también `index.html?tema=claro`) |
| Ampliar una figura o foto | clic sobre ella; clic o Esc para cerrar |
| Ver un valor exacto | pasar el cursor sobre una barra o un segmento |

Para abrir una diapositiva concreta, agregue su número al final de la dirección: `index.html#10`.

**Cómo regenerarla:** el texto, el estilo y los gráficos están en `fuente.html`; las imágenes se insertan
con

```bash
python docs/presentacion/construir_presentacion.py
```

El script reduce las figuras de `entrenamiento/figuras/`, las fotos de `docs/fotos_prueba/` y las capturas
de `docs/manual/assets/`, y las incrusta en `index.html`. Las cifras salen del informe
(`docs/informe/INFORME_GulupaScan_v2.md`) y del artículo (`docs/articulo/`). Las referencias siguen las
normas APA 7.ª edición, con su DOI o enlace.

**Contenido:** problema y objetivo; metodología del etiquetado (proceso en seis pasos, anatomía de una
anotación, control de fuga entre particiones); datos; definición de severidad; comparación de los siete
modelos; resultados por clase y concordancia; la cadena de la app, exportación, tiempos y pantallas de
Android e iOS; ajuste de hiperparámetros; material suplementario (Figuras S1 a S6); discusión en cuatro
partes; conclusiones; referencias. Usa todas las figuras del informe (1 a 7, 9 a 11 y S1 a S6).

**Autores:** Luis Alberto Castillo Sanabria (candidato a Magíster en Ciencias Agrarias, línea
Fitopatología), Jesús Enrique Flores-Riera (candidato a Magíster en Geomática), Diego Humberto Lavado
González y Daniel Felipe Ahumada Hernández (estudiantes de Ingeniería de Sistemas). Universidad Nacional de
Colombia.

**Escudo:** `assets/escudo_unal.png` es el escudo de la Universidad Nacional de Colombia tomado de
[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Escudo_de_la_Universidad_Nacional_de_Colombia_(2016).svg)
(autor: César Puertas Céspedes; licencia de atribución), reducido a PNG.
