# Resultados de las campañas del paper (`escritos/bpp`)

Un CSV por campaña y semilla (`<campaña>_s<semilla>.csv`), con una fila por instancia y configuración, validada con `problems/clp/validate_bpp.py`.
Protocolo: 3 semillas, 4 procesos en paralelo, prioridad inferior a la normal, un Intel i5-14400, tiempos de pared. Las tablas se reconstruyen con
`tools/analysis` (`BPP_RESULTS=results/bpp/campaigns`). Las soluciones y los registros de ejecución no se incluyen.

## Ejecutable de cada campaña (SHA-256)

| Campañas | Ejecutable | Código | SHA-256 |
|---|---|---|---|
| `orig`, `quality`, `ctl`, `cls23_fixed`, `blind2rep`, `abl`, `qharv`, `rot_orig`, `rot_cls23`, `rotctl`, `rotctl23` | `BSG_BPP_d62ea4a18.exe` | commit `d62ea4a18` (anterior al arreglo del greedy con `-t 0.005`) | `3E70773C7F3070A3153C5CF1BBFF4D2954FB20E6145BF83C03C2E139BBA2ECBA` |
| `sens` | compilado de una copia de `d62ea4a18` con `--swo_sigma` y `--swo_bins` (valores por defecto idénticos; las opciones están hoy en el repositorio) | `d62ea4a18` + opciones | `FE857EAC164131FE30F8670BC756E824EFEBE50FB42B1A69AC671FE98FE564C2` |
| `equiv_new`, `large`, `ind_large`, `ind_small`, `ind_kappa`, `ind_support` | `BSG_BPP_5c011841b.exe` | commit `5c011841b` (con el arreglo del greedy y `--partition`) | `ED5CE9A66DF7D798BFAFE2A3DF912B7CA7671C351B74F01C2122BC6DC3E65E62` |
| `lim` (regla de Lim et al. 2012 frente a la propia, κ=1 y κ=2, presupuesto Balanced) | `BSG_BPP_lim_b3d7807a.exe` | commit `b38aabd29` (opción `--swo_lim`; base `313607e6`) | `B3D7807AD5EAB0D4749B3C1E234C35B690ED886585C25D82BE2D812E2680DB59` |
| `irace_orig`, `irace_blind` (configuraciones del ajuste con irace frente a los valores anteriores, presupuesto Fast; ver `results/bpp/irace`) | `BSG_BPP_18361c2cf.exe` | commit `18361c2cf` | `836F5EA15B66F141DDF7608BB53C75F4251929FC73D813DF0828ACCA2B863AAD` |

## Filas con error
- `abl_s2.csv`: la instancia `c1_150_5` terminó con `a box does not fit in the bin` (error del greedy corregido en `5c011841b`). Se reejecutó sola con el mismo ejecutable y semilla: `abl_s2_rerun_c1_150_5.csv`.
- `rotctl_s1.csv`: ídem con `c4_100_7`; reejecución en `rotctl_s1_rerun_c4_100_7.csv` y el original en `rotctl_s1_original_con_ERROR.csv`. Los análisis usan la reejecución.
- Con el binario `d62ea4a18` y `-t 0.005` el error aparece en alrededor de 1 de cada 1500 corridas.

## Campañas definitivas del plan v2 (`v2/`, `val1_*`)

Todas con el ejecutable `BSG_BPP_v2_f7a47b1b7.exe` (commit `f7a47b1b7`, SHA-256 `09569A597F06C55E6E852587F9EF0EAE15D61F743E105D3F8757F17E6FB8E0C0`), 3 semillas, 4 procesos en paralelo, prioridad inferior a la normal, i5-14400; 0 soluciones inválidas y 0 filas con error en todas. Las cadenas de lanzamiento están en `v2/chain_def.ps1` y `v2/chain_brkga.ps1` (registro en `v2/chain.log`).
Configuración A: `--swo_lim --kappa 1.5547 -t 0.0033 --alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115 --min_fr 1.0 --max_bl 997 --harvest 8 --harvest_thr 0.8947 --budget T`; configuración B (industrial): `--budget 30 --swo_lim --support area --partition --kappa 1 -t 2` con los mismos parámetros de evaluación, `--min_fr 0.98 --max_bl 500`. Control S: A sin harvest ni recombinación con `-T 0.81·T`.

| Campaña | Contenido |
|---|---|
| `curve_orig`, `curve_cls23` | A con T = 2, 4, 14, 40 y 100 s y controles S; 240 originales (clases 1, 4–8) y 80 de las clases 2 y 3 |
| `val_cur100_orig` (solo semilla 1) | configuración anterior a irace con T = 100 s |
| `brkga_T200_c<c>_n<n>`, `brkga_aT_c<c>_n<n>` | A con T igual al tiempo de BRKGA (200 generaciones, o hasta su mejor solución) escalado por PassMark (×1215/3741, mínimo 0.05 s), una celda por archivo |
| `rot_orig`, `rot_cls23` | rotaciones (`--rot`), T = 4, 14 y 100 s y controles |
| `blind`, `large` | conjunto ciego (128) y 36 instancias grandes (n = 500 y 1000), T = 4, 14 y 100 s y controles |
| `comp` | componentes con T = 14 s (construcción κ = 1, construcción κ de A, + bucle, + recombinación, + harvest) |
| `ind_B`, `ind_support` | 160 instancias industriales con la configuración B; criterios de apoyo ninguno / 50 % / 70 % / 85 % / completo |
| `val1_{orig,blind,large}` (en esta carpeta, fuera de `v2/`) | A frente a la configuración anterior con T = 4 y 14 s |

Las tablas del paper se regeneran con `python tools/analysis/make_tables_v2.py` (lee `v2/` y `val1_*`; escribe `escritos/bpp/tables/v2_*.tex`, idénticas a las incluidas) y los análisis con `an_curve.py`, `an_brkga.py`, `an_rot2.py`, `an_blind_large.py`, `an_comp.py` y `an_ind_v2.py`; sus salidas de texto están en `v2/analisis_*.txt`. Las soluciones (unas 20 000 por semilla) no se incluyen.

Datos de irace del plan v2 en `results/bpp/irace_v2`.

## Etapa 1 de la comparación con la regla de Lim (`lim1_*`)
Fast, FastLim (`--swo_lim`), Quality y QualityLim, κ=2 y parámetros por defecto de la fecha (anteriores al ajuste con irace), con `BSG_BPP_lim_b3d7807a.exe` (SHA-256 en la tabla de arriba), 3 semillas, 4 procesos. Conjuntos: `lim1_orig` (240 originales), `lim1_blind` (128) y `lim1_large` (36). `lim1_orig_s2.csv` quedó con 238 filas por un corte de energía; las dos que faltan (`c8_200_9`, `c8_200_10`) están en `lim1_orig_s2_resto.csv`, reejecutadas con el mismo ejecutable, semilla y configuración. Análisis: `python tools/analysis/an_lim1.py`.

## Campañas complementarias del plan v2 (`v3/`)
Con el mismo ejecutable `BSG_BPP_v2_f7a47b1b7.exe` (SHA-256 `09569A59…E0C0`), en el i5-14400, 4 procesos en paralelo con prioridad inferior a la normal (1 proceso en `serial_s1`); 0 soluciones inválidas y 0 filas con error. Lanzadas con `v3/chain_extra.ps1` (registro en `v3/chain.log`). Las cifras del paper salen de estas campañas, no de las que se corrieron en la nube.

| Campaña | Qué mide |
|---|---|
| `ind_single_s{1,2,3}` | una sola construcción (`--budget 30 --no_swo --no_improve` con las opciones de B) en las 160 instancias industriales, 3 semillas |
| `rule_cls23_s{1,2}` | regla de Lim frente a la multiplicativa (Balanced anterior, κ=2, parámetros por defecto) en las 80 instancias originales de las clases 2 y 3 |
| `rule_dev23_s{1,2}`, `rule_dev_s{1,2}` | lo mismo en las 80 instancias de desarrollo de las clases 2 y 3 y en las 240 de las clases 1 y 4–8 |
| `serial_s1` | A14, A100 y S100 con un solo proceso, instancia 1 de cada clase y tamaño (24), semilla 1 |

Análisis: `python tools/analysis/an_v3.py` (salida en `v3/analisis_v3.txt`). Las soluciones (`*_sol`) no se incluyen.

### Diagnostico de las clases 2 y 3 (2026-12-14, `v3/diag_dev23_s{1,2}.csv`)
Cuatro configuraciones (A, A con la regla multiplicativa, parametros por defecto con la regla de Lim y con la multiplicativa), presupuesto 14 s, 2 semillas, en las 80 instancias de desarrollo de las clases 2 y 3 (`problems/clp/benchs/MPV/instances23`); mismo ejecutable congelado del plan v2. Script: `v3/chain_diag.ps1`; analisis: `tools/analysis/an_diag.py` (salida en `v3/analisis_diag.txt`).
