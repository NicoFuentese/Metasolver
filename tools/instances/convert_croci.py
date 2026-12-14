r"""Convierte las instancias generadas de Croci et al. (2026, EJOR 332:31-51), creadas con el generador de Gzara et al. (2020),
al formato de BSG_BPP: linea "n L W H" y luego una linea "l w h" por caja (la tercera dimension es la altura).

Repositorio de las instancias: https://github.com/Daddeee/tetris-beam-search-instances (instances/gzara/<conjunto>/<n>/*.txt).
Cada fila de un archivo es un grupo de cajas iguales, separado por tabuladores: ancho, profundidad, alto, dos columnas de peso y
carga (no usadas aqui), dos columnas mas (no usadas), tipo de superficie (FULL, ALL_EDGES, ...; no usado), cantidad e identificador.
Pallet: 1240 x 840 x 2200 mm (Croci et al., seccion 5).

Salida: <destino>/d<conjunto>_<n>_c<clase>_i<k>.txt
uso: python convert_croci.py <carpeta instances/gzara> <destino>"""
import os
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
L, W, H = 1240, 840, 2200
count = 0
for d in sorted(os.listdir(src), key=int):
    for n in sorted(os.listdir(os.path.join(src, d)), key=int):
        seen = set()
        for fn in sorted(os.listdir(os.path.join(src, d, n))):
            m = re.fullmatch(r"bin_pack_instance_i\((\d+)\)_c\((\d+)\)_s\((.+)\)\.txt", fn)
            assert m, fn
            k, c = int(m.group(1)), int(m.group(2))
            assert (c, k) not in seen, (d, n, fn)
            seen.add((c, k))
            boxes = []
            for line in open(os.path.join(src, d, n, fn)):
                f = line.rstrip("\n").split("\t")
                if len(f) < 9: continue
                boxes += [(int(f[0]), int(f[1]), int(f[2]))] * int(f[8])
            assert len(boxes) == int(n), (fn, len(boxes))
            with open(os.path.join(dst, "d%s_%s_c%d_i%d.txt" % (d, n, c, k)), "w") as out:
                out.write("%d %d %d %d\n" % (len(boxes), L, W, H))
                out.writelines("%d %d %d\n" % b for b in boxes)
            count += 1
print(count, "instancias en", dst)
