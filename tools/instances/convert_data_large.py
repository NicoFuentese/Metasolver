r"""Convierte las instancias grandes de Feng, Moon y Shin (2015) (Data_Large: L_<n>/L_<n>_<k>.txt, n = 100, 250, ..., 5000, 15 por tamano)
al formato de BSG_BPP: "n L W H" y una linea "l w h" por caja, en mm. El articulo (seccion 4.2) usa un contenedor de 20 x 8 x 8 pies
(6096 x 2438.4 x 2438.4 mm; usamos 6096 x 2438 x 2438, apenas mas chico) y permite las seis rotaciones; las cajas vienen en cm
(los archivos originales traen solo las cajas, como "{a,b,c,}") y se multiplican por 10.
Escribe L_<n>_<k>.txt.
uso: python convert_data_large.py <carpeta Data_Large> <carpeta de salida>"""
import os
import re
import sys

CONT = (6096, 2438, 2438)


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
                    o.write("%d %d %d\n" % tuple(10 * x for x in b))
            tot += 1
    print(tot, "instancias convertidas en", dst)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
