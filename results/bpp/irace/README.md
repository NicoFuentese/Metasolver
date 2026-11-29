# Ajuste de parametros con irace

Escenario en `tools/irace` (parametros, instancias de entrenamiento, target runner). Esta carpeta guarda la salida de la corrida.

| | |
|---|---|
| irace | 4.5.1 (R 4.6.2) |
| Ejecutable | `BSG_BPP` compilado desde el commit `18361c2cf` con HiGHS 1.15.1; SHA-256 `836F5EA15B66F141DDF7608BB53C75F4251929FC73D813DF0828ACCA2B863AAD` |
| Instancias de entrenamiento | las 240 del conjunto de desarrollo (`problems/clp/benchs/MPV/instances`) |
| Presupuesto de BSG_BPP | el de Fast: `-T 4 -t 0.005 --milp 30` |
| Costo | numero de contenedores de la solucion, validada con `problems/clp/validate_bpp.py` |
| Bloques | 24 instancias (una por clase y tamano), `firstTest = eachTest = 1` bloque |
| Procesos | 4 |
| Experimentos usados | 2928 de 3000, en 4 iteraciones (2.35 h); termino por presupuesto insuficiente para otra carrera |

## Parametros ajustados (rangos en `tools/irace/parameters.txt`)

`kappa` [1, 3], `swo_rate` [0.05, 1], `swo_sigma` [0, 0.2], `swo_bins` [0.05, 0.3], `harvest` [0, 30] (entero), `harvest_thr` [0.8, 1] (solo si `harvest > 0`).

## Configuraciones elite

| id | kappa | swo_rate | swo_sigma | swo_bins | harvest | harvest_thr |
|---|---|---|---|---|---|---|
| 17 (mejor) | 2.3388 | 0.1225 | 0.0027 | 0.1511 | 10 | 0.8390 |
| 27 | 2.7233 | 0.1502 | 0.0162 | 0.2024 | 10 | 0.8279 |
| 16 | 2.0209 | 0.3331 | 0.0073 | 0.1952 | 22 | 0.8100 |
| valores usados antes | 2.0 | 0.3 | 0.05 | 0.1 | 10 | 0.95 |

Costo medio de la configuracion 17 en el entrenamiento: 29.965 contenedores por instancia.

## Archivos

- `irace.Rdata`: resultado completo de irace.
- `irace_run.log`: salida de la ejecucion.
- `scenario_ejecutado.txt`: escenario con las rutas con que se ejecuto (en Windows, con un envoltorio `.bat` para el target runner).

## Evaluacion posterior

Las configuraciones 17 y 27 se comparan con los valores anteriores en las 240 instancias originales y en el conjunto ciego, con el presupuesto de Fast y tres semillas (campanas `irace_orig_s{1,2,3}` e `irace_blind_s{1,2,3}`; ver `results/bpp/campaigns`). Totales de contenedores, media ± desviacion muestral de las tres semillas:

| Conjunto | valores anteriores | configuracion 17 | configuracion 27 |
|---|---|---|---|
| 240 originales | 7256.3 ± 3.1 | 7256.0 ± 2.0 | 7257.7 ± 1.2 |
| Ciego (128) | 3884.7 ± 1.5 | 3884.0 ± 1.7 | 3884.0 ± 1.7 |

Wilcoxon apareado sobre medias por instancia, frente a los valores anteriores: originales, 17 → p=0.82 y 27 → p=0.90; ciego, 17 → p=0.59 y 27 → p=0.41. El signo cambia entre semillas; ninguna configuracion se distingue de los valores anteriores, que se conservan.
