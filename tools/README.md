# tools/ — herramientas de experimentación de BSG_BPP

Todo lo necesario para regenerar las instancias, correr las campañas del paper (`escritos/bpp`) y reconstruir sus tablas. Nada depende de una máquina concreta:
las rutas se deducen de la ubicación del repo y se cambian con variables de entorno (ver `config.py`).

```
tools/
  config.py                    rutas, entorno del solver y validación (compartido por todo)
  instances/                   generadores y conversores de instancias
    gen_mpv_sets.py            conjuntos MPV nuevos con semillas registradas: blind2 (128 instancias) y large (36)
    convert_instance_cg.py     Instance_CG (Elhedhli, Gzara y Yildiz) -> formato BSG_BPP, pallet 1200x800x2055 mm
    convert_croci_e80.py       30 instancias industriales de Croci et al. (2026) -> formato BSG_BPP (con --lb: peso y capacidad de carga de cada caja)
  runners/
    run_campaign.py            corre varias configuraciones por instancia en paralelo, valida cada solución y escribe un CSV
  chains/
    paper_campaigns.ps1        todas las campañas del paper (configuraciones exactas, 3 semillas); -List las muestra
  analysis/
    common.py                  carga de CSV, totales, comparaciones apareadas (Wilcoxon), estadísticas del MILP
    support_stats.py           apoyo vertical de las soluciones conservadas (apoyo medio, cajas con ≥ 70 %, apoyo completo)
    an_*.py                    tablas del paper (ver abajo)
    literature/                cifras de la literatura (CSV) y los parsers que las extraen de los PDF
```

## Requisitos
- `BSG_BPP` compilado con HiGHS (opción `--milp`); Python 3 con `numpy` y `scipy` para el análisis.
- En Windows, la carpeta `bin` de MSYS2/UCRT64 con las DLL de g++ (`BPP_MSYS`, por defecto `C:\msys64\ucrt64\bin`); sin ella el `.exe` termina en silencio.
- **Datos que no están en el repo.** Las instancias industriales (`Instance_CG`), el catálogo `products.csv` y las demás colecciones del equipo están en el
  Drive compartido del equipo (https://drive.google.com/drive/folders/1Zio_xcEqKU9dFtCF_993NUQHiYxorrf7?usp=drive_link; pedir acceso a los autores si no se puede abrir). Se descargan fuera del repo y `BPP_DATA` apunta a esa carpeta (con `Instance_CG/` y `products.csv`).
  Las instancias MPV originales sí están en el repo (`problems/clp/benchs/MPV/original`).

## Flujo
```powershell
# 1. Instancias (fuera del repo si se quiere: BPP_OUT / -Instances)
python tools/instances/gen_mpv_sets.py blind2 results/bpp/campaigns/instances/blind2
python tools/instances/gen_mpv_sets.py large  results/bpp/campaigns/instances/large_mpv
python tools/instances/convert_instance_cg.py results/bpp/campaigns/instances/cg  $env:BPP_DATA/Instance_CG

# 2. Campañas (una a la vez; 4 procesos; los CSV quedan en $BPP_OUT)
powershell -File tools/chains/paper_campaigns.ps1 -Only orig,quality,ctl -Exe build/BSG_BPP.exe

# 3. Tablas (leen los CSV de $BPP_RESULTS, por defecto $BPP_OUT)
python tools/analysis/an_mpv.py
```
Una sola campaña o instancia suelta: `python tools/runners/run_campaign.py prueba --seed 1 --classes 1 --ns 50 --insts 1 "Fast|-T 4 -t 0.005 --harvest 10 --milp 30"`
(`--only c1_150_5` reejecuta solo esa instancia, útil para filas ERROR). Cada solución se valida con `problems/clp/validate_bpp.py` (con `--rot` y/o `--support`
según la configuración; en las campañas industriales `--vsupport` fija el apoyo que exige el validador, o `none` para validar solo la geometría); una fila con `valid=False`
o `ERROR` nunca debe entrar en una tabla sin explicarlo. `--keep-sol` conserva las soluciones (necesario para `support_stats.py`).

## Qué script produce qué
| Script | Campañas (CSV) | Contenido |
|---|---|---|
| `an_mpv.py` | `orig`, `quality`, `ctl`, `equiv_new`, `cls23_fixed` | MPV sin rotación: totales por configuración, controles de squeaky wheel a igual tiempo, equivalencia entre versiones del código, clases 2 y 3, estadísticas del MILP |
| `an_abl_sens.py` | `abl`, `sens`, `ctl` | réplica de la ablación en la máquina de los demás experimentos y sensibilidad de ρ, σ, fracción de bins, K, θ y τ |
| `an_cloud.py` | `abl` + `results/bpp/ablation_2026-11/runs.csv` | comparación de la réplica con la ablación principal (Linux) |
| `an_rot.py` | `rot_orig`, `rot_cls23` | rotación frente a Mahvash CG y BRKGA, por celda y por tamaño |
| `an_blind.py` | `blind2rep` | conjunto ciego: harvest, MILP con objetivo frente al simple, cota LP |
| `an_ind.py` | `ind_large`, `ind_small` | industrial con apoyo ≥ 70 % frente a LCGA |
| `an_ind_extra.py` | `ind_kappa`, `ind_support` | tiempo por contenedor y κ al mismo tiempo; costo de los criterios de apoyo (con `support_stats.py`) |
| `an_extra.py` | `rotctl`, `rotctl23`, `qharv`, `large` | controles de squeaky wheel con rotación a igual tiempo y configuración de 33 s con rotación, Quality con harvest, escala con 500 y 1000 cajas (usa las semillas e instancias disponibles, sirve con campañas a medias) |
| `an_cells.py` | `orig`, `quality`, `cls23_fixed` | celdas frente a BRKGA (comparación estricta con `TOL=0.0001`; el paper usa la estricta) |
| `table_cells.py` | `orig`, `quality`, `cls23_fixed` | tabla por clase y tamaño del apéndice (8 clases) con Mahvash, BRKGA, TS3, GVND, TS2P y GLS; los valores de Mahvash salen de `literature/mahvash_table2.csv` (`parse_mahvash_t2.py`) |
| `an_croci_e80.py` | `croci_e80*_s1` (`results/bpp/croci/i5`) | configuración B frente a Tetris Beam Search de Croci et al. (2026, Tabla 7), con y sin capacidad de carga; peso de cada pallet |
| `croci_loadbearing.py` | soluciones `*_sol` de Croci | revisión independiente de la capacidad de carga (cajas sobre su capacidad); con `--load_bearing` debe dar 0 |
| `croci_check_tbs.py` | soluciones publicadas de TBS | la misma revisión sobre las soluciones de TBS (carga transmitida o pesos directos) |
| `plot_croci_pallets.py` | una solución de B y la de TBS | figura de los pallets de una instancia de Croci (Figura de la Sección 5.5); ver abajo |
| `check_instance_cg.py` | (instancias) | compara Instance_CG con lo que publican Elhedhli et al. (distribución, cotas por celda) |

**Figura de los pallets (Sección 5.5).** Necesita `matplotlib` y las soluciones publicadas de TBS, que están en `solutions/e80/k10` del repositorio público de Croci
(`git sparse-checkout add solutions/e80/k10`, 1,7 MB). Desde la raíz del repo, con la solución de B de la instancia 178455 (campaña `croci_e80lb_rotz_s1`):

```
python tools/analysis/plot_croci_pallets.py <croci>/instances/e80 <croci>/solutions/e80/k10 results/bpp/croci/i5/croci_e80lb_rotz_s1_sol/e80_178455_B.csv 178455 escritos/bpp/figures/croci_pallets
```

La campaña completa de Croci en el i5 se lanza con `results/bpp/croci/chain_croci_i5.ps1`.

La ablación principal del paper es la de `results/bpp/ablation_2026-11/` (`problems/clp/experiments/run_ablation.sh` y `table_ablation.py`).

## Condiciones y advertencias
- Compare solo campañas corridas en las mismas condiciones (misma máquina, mismo número de procesos, misma prioridad, un binario). Las diferencias de unos
  pocos bins entre campañas distintas son ruido de reloj de pared (los límites `-T`, `--milp` son de tiempo real).
- Los binarios anteriores al arreglo del greedy pueden terminar con `a box does not fit in the bin` con `-t 0.005`; `run_campaign.py` anota esas filas
  como `ERROR` y deja el mensaje en `<nombre>.errors.log`.
- `paper_campaigns.ps1`: la campaña `sens` usa `--swo_sigma` y `--swo_bins`, ya incluidos en `BSG_BPP` (`-SensExe` permite indicar otro ejecutable).

## Tablas del paper generadas por script
`python tools/analysis/make_tables.py` escribe en `escritos/bpp/tables/` los entornos `tabular` de las tablas `e-main`, `e-rot`, `e-milp`, `e-ind`, `e-budget`, `e-time`, `e-within`, `e-recomb`, `e-indkappa`, `e-sens`, `e-indsw`, `e-harvest` y `e-cells` a partir de los CSV de `results/bpp/campaigns` (`--list` muestra las disponibles; pueden pedirse por nombre). El paper las incluye con `\input{tables/tab_<nombre>}`; el pie de tabla y la etiqueta siguen en el `.tex` del paper. Los valores de la literatura que no están en archivos (Zhu 2012, Elhedhli 2019 y los puntajes PassMark) están declarados al principio del script con su fuente. No se genera `e-support` (necesita las soluciones conservadas, que no están en el repo) ni `e-ablation` (la tabla de la nube, `tab_ablation.tex`).
