# Plan: una configuración por tipo de benchmark, ajustada con irace

Reemplaza las tres configuraciones (Fast, Balanced, Quality) y la etapa 1. El método queda con:

- **la regla de actualización de Lim et al. (2012)** (`--swo_lim`), sin parámetros ni ruido: con kappa=2 empata con la
  nuestra con Balanced (240 instancias) y con Fast y Quality (etapa 0, `results/bpp/stage0_lim`), y antes de recombinar
  busca mejor. Desaparecen rho, sigma y la fracción de contenedores menos cargados;
- **un presupuesto total de tiempo** `--budget B`, recombinación incluida: la búsqueda usa el 80 % de B y la
  recombinación lo que queda (mínimo 0.5 s). Así, comparar con otro método a igual tiempo es correr con B igual a su
  tiempo escalado;
- **una configuración por tipo de benchmark**, ajustada una vez con irace en un conjunto de entrenamiento propio y
  reportada en instancias que no participaron del ajuste.

| Tipo | Configuración | Entrenamiento (irace) | Reporte |
|---|---|---|---|
| Martello, sin rotación | A | conjunto de desarrollo (240 generadas) | 240 originales, clases 2–3, conjunto ciego, grandes |
| Martello, con rotación | la misma A | — | las 320 con `--rot` |
| Industriales, 70 % de apoyo | B | 64 instancias remuestreadas (`gen_industrial_train.py`) | las 160 de Instance_CG |

## Paso 1. irace, escenario A (Martello)

Parámetros (`tools/irace/v2_mpv/parameters.txt`): kappa [1, 3], tau [0.002, 0.05] (log), K [0, 30], theta [0.8, 1]
(si K > 0), los de VCS: alpha [0, 4], beta [0.5, 4.75], gamma [0, 1], q [0, 0.088], y los de la generación de bloques:
f_min en {0.98, 1.0} y N_max [500, 20000] (escala logarítmica). Con B fijo, un N_max mayor cuesta tiempo de generación en cada
llamada a BSG, así que irace ve ese compromiso. Fijos: `--budget 10 --swo_lim`.
La configuración inicial son los valores actuales. Presupuesto: 5000 corridas (10 parámetros), ~3.6 h con 4 procesos.

    irace --scenario tools/irace/v2_mpv/scenario.txt --parallel 4

Con B fijo, tau ya no controla la duración de la corrida sino cómo se reparte el tiempo (pocas construcciones con
contenedores bien cargados o muchas rápidas), por eso entra al ajuste. kappa=1 está en el rango: si irace lo elige con
VCS ajustado, el método pierde un parámetro.

## Paso 2. irace, escenario B (industriales)

1. Generar el entrenamiento (64 instancias, 2 por clase y tamaño, bootstrap de las cajas de cada clase con semilla fija):

       python tools/instances/gen_industrial_train.py <Instance_CG convertidas> results/bpp/campaigns/instances/ind_train

   Sus cajas salen de las mismas instancias que se reportan: el paper debe decir que el entrenamiento tiene la misma
   distribución pero no es independiente del material original.
2. Copiar a `FIXED` de `tools/irace/v2_ind/target-runner.py` los valores de VCS que eligió el escenario A
   (`--alpha ... --beta ... --gamma ... -p ...`).
3. Parámetros: kappa [1, 3], tau [0.05, 2] (log), K [0, 30], theta [0.8, 1], f_min en {0.98, 1.0} y N_max [500, 20000] (log). Fijos: `--budget 30 --swo_lim --support area
   --partition`; el validador revisa el apoyo. Presupuesto: 1000 corridas, ~2.2 h.

       irace --scenario tools/irace/v2_ind/scenario.txt --parallel 4

## Paso 3. Validación de A

La configuración A contra la configuración actual (nuestra regla, valores actuales, `-T 4 -t 0.005 --harvest 10 --milp 30`
y equivalentes) en las 240 originales, el conjunto ciego y las grandes, con `--budget` 4, 14 y 100 y tres semillas.
Comparación pareada por instancia sobre la media de las semillas, del total final y del total antes de recombinar.
Si A pierde en algún conjunto, se vuelve a la regla propia y se repite el paso 1 con ella.

## Paso 4. Campañas definitivas

- **Curva calidad–tiempo (Martello, sin rotación):** A con `--budget` 2, 4, 14, 40 y 100 en las 240 originales y en las
  clases 2 y 3; el squeaky wheel solo (sin `--milp`) con el tiempo medio de cada presupuesto como control.
- **Igual tiempo que BRKGA, celda por celda:** A con `--budget` igual al tiempo escalado de BRKGA en cada clase y tamaño
  (columnas `BRKGA_aT` y `BRKGA_T200` de `problems/clp/benchs/MPV/literature_goncalves2013.csv`, por 3741/1215).
- **Rotaciones:** A con `--rot` y `--budget` 4, 14 y 100 en las 320 instancias, con sus controles.
- **Conjunto ciego y grandes:** A con `--budget` 4, 14 y 100, con sus controles.
- **Contribución de los componentes:** construcción sola (kappa=1 y el kappa de A), squeaky wheel, más recombinación,
  más harvest, con `--budget 14`; el control del squeaky wheel con el mismo tiempo.
- **Industriales:** B en las 160 instancias, tres semillas; el costo del apoyo (criterios de 0 %, 50 %, 70 %, 85 % y
  100 %) con B.

Tres semillas en todo. Guardar el SHA-256 del ejecutable y, si se puede, las soluciones (`--keep-sol`).

## Qué cambia en el paper

- Sección 4.4 y Algoritmo 2: la regla de Lim et al.; la Tabla 1 queda con kappa, tau, K, theta, f_min, N_max y los de VCS, con los
  valores de A y de B, los rangos y el procedimiento de irace.
- Desaparece la tabla de configuraciones; la Tabla 3 y la Figura 3 pasan a ser la curva calidad–tiempo, con BRKGA en sus
  tiempos escalados.
- La configuración industrial deja de estar elegida con las instancias que se reportan, y sale de las limitaciones.
- Los análisis de sensibilidad de rho, sigma y la fracción desaparecen; la sensibilidad queda cubierta por irace.
