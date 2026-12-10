# Presentación interactiva de GulupaScan

`index.html` es la presentación de los resultados de GulupaScan v2 (22 diapositivas, 16:9). Es un solo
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
