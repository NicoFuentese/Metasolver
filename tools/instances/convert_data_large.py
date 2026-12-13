r"""Convierte las instancias grandes de Feng, Moon y Shin (2015) (Data_Large: L_<n>/L_<n>_<k>.txt, n = 100, 250, ..., 5000, 15 por tamano)
al formato de BSG_BPP: "n L W H" y una linea "l w h" por caja. Contenedor de 20 pies, 609 x 243 x 243 cm (el que usa el codigo de G. Tello,
github.com/gtello79/MCLP_BinPackingProblem, benchs/Data_Large); los archivos originales traen solo las cajas, como "{l,w,h,}".
Escribe L_<n>_<k>.txt.
uso: python convert_data_large.py <carpeta Data_Large> <carpeta de salida>"""
import os
import re
import sys

CONT = (609, 243, 243)


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    tot = 0
    for d in sorted(os.listdir(src)):
        if not d.startswith("L_") or not os.path.isdir(os.path.join(src, d)):
            continue
        n = int(d[2:])
        for fn in sorted(os.listdir(os.path.join(src, d))):
            if not re.match(r"L_\d+_\d+\.txt$", fn):
                continue
            v = [int(x) for x in re.findall(r"\d+", open(os.path.join(src, d, fn)).read())]
            boxes = [v[i:i + 3] for i in range(0, len(v), 3)]
            assert len(v) % 3 == 0 and len(boxes) == n, (fn, len(boxes))
            with open(os.path.join(dst, fn), "w") as o:
                o.write("%d %d %d %d\n" % ((n,) + CONT))
                for b in boxes:
                    o.write("%d %d %d\n" % tuple(b))
            tot += 1
    print(tot, "instancias convertidas en", dst)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
