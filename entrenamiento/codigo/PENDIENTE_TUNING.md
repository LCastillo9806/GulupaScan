# Al terminar el ajuste (T1) y el reentrenamiento (T2)

**Estado 2026-12-09 13:45:** T2 (semilla 0) quedó peor que E1 en validación (0,472 vs 0,498) y en prueba (CCC 0,789 vs 0,884; MAE 6,65 vs 5,27). Decisión provisional: la app se queda con E1. Informe ya actualizado (Tabla 8). Faltan las semillas s1/s2 para la media ± desviación y la limitación «Una sola semilla».

`despues_tune.sh` entrena y evalúa solo. Cuando `cola.log` diga «ONNX APP T2_yolo26n_640_tuned» (y luego «SEMILLAS EVALUADAS»):

## 1. Decidir el modelo de la app

Comparar en prueba, con `resultados/eval_*_test.json`:

| Corrida | Qué es |
|---|---|
| `E1_yolo26n_640` (+ `_s1`, `_s2`) | Modelo actual de la app, hiperparámetros comunes, lote 8 |
| `T2_yolo26n_640_tuned` (+ `_s1`, `_s2`) | Mejores hiperparámetros del ajuste, AdamW, lote 16 |

Criterio: severidad CCC y MAE, mAP50-95 de lesiones; media ± desviación de las 3 semillas. El ajuste se queda solo si mejora más que la variación entre semillas. Si empatan, se queda E1 (ya instalado y medido en el emulador).

## 2. Si gana T2

```bash
python 13_assets_app.py T2_yolo26n_640_tuned fp32        # modelo en Android e iOS + ModeloInfo.kt y ModeloInfo.swift
bash ../GulupaScan/scripts/benchmark_emulador.sh 'C:\Users\lab22\gulupa_v2\ds\multi\test\images' resultados/movil/T2_emulador
python 15_fig_movil.py T2_yolo26n_640_tuned resultados/movil/T2_emulador/out   # Figura 9 nueva
python 14_publicar_repo.py C:\Users\lab22\GulupaScan\entrenamiento T2_yolo26n_640_tuned
```

En `14_publicar_repo.py`, el 2.º argumento agrega el `best.pt` de T2.

## 3. Cifras y figuras del informe que cambian

| Lugar del informe | Qué actualizar |
|---|---|
| Resumen y Conclusión 1 | CCC, MAE, κ y mAP del modelo de la app |
| Tabla 1 y Figura 4 | Fila nueva «YOLO26n ajustado» (o nota si no mejora) |
| Elección del modelo | Corrida elegida y motivo |
| Limitación «Una sola semilla» | Reemplazar por la variación medida entre semillas |
| Tabla 4 (exportación) | Filas del modelo elegido (`paridad_<run>.json`, `eval_NUEVO_*`) |
| Tabla 5 (cadena de la app) | Fila 0.4.0 con `eval_APP_v040_<run>_test.json` |
| Tabla 6 y Figura 9 | Solo si gana T2: nuevo benchmark del emulador |
| Resumen (párrafo de la app), Tabla 7, Figura 10 | Solo si gana T2: repetir las 5 fotos y las capturas (05, 06, 09, 10) |
| Ajuste de hiperparámetros | Quitar «Resultados: pendientes»: tabla E1 vs T2 (3 semillas), mejores hiperparámetros, curva de aptitud (`runs/T1_yolo26n_tune/tune_fitness.png`) |
| Figuras 5, 6, 7, S1–S6 | Solo si gana T2: regenerar con `05_fig_resultados.py` y `07_fig_pipeline.py` |

## 4. Repos (ambos, sin Claude como autor)

- GulupaScan (Luis): `git add -A; git commit; gh auth switch --user LCastillo9806; git push`.
- gulupascaner (Jesús): copiar `entrenamiento/`, el modelo en `app/android/app/src/main/assets/`, `ModeloInfo.kt`; commit con `-c user.name="Jesus Enrique Flores Riera" -c user.email="jfloresr@unal.edu.co"`; `gh auth switch --user jf-floresriera; git push`.
- (Hecho 2026-12-09) README: κ cuadrático sobre 5 grados.

## 5. Lo que queda para el usuario

- iOS en el Mac: compilar, verificar 5 fotos contra Android, capturas en `docs/capturas/ios/` (guía: `GulupaScan/docs/GUIA_SIMULACION_ANDROID_IOS.md`).
- Capturas de Android: hechas, en `docs/capturas/`. iOS: el usuario corre el prompt del agente en el Mac; luego figura Android + iOS con `scripts/figura_pantallas.py`.
