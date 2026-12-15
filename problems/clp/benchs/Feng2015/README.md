# Instancias grandes de Feng, Moon y Shin (2015)

315 instancias (Data_Large: 21 tamaños, n = 100, 250, ..., 5000, 15 instancias cada uno) de
X. Feng, I. Moon, J. Shin, "Hybrid genetic algorithms for the three-dimensional multiple container
packing problem", Flexible Services and Manufacturing Journal 27 (2015) 451-477.

Tomadas de https://github.com/gtello79/MCLP_BinPackingProblem (benchs/Data_Large, commit 938b251) y
convertidas al formato de BSG_BPP con `tools/instances/convert_data_large.py`: primera línea "n L W H"
(contenedor de 20 x 8 x 8 pies = 6096 x 2438 x 2438 mm), luego una línea "l w h" por caja en mm
(los originales vienen en cm). El artículo permite las seis orientaciones y no exige apoyo.
Son las instancias de la Sección 5.4 del paper (`escritos/bpp`); las corridas están en `results/bpp/data_large/i5`.
