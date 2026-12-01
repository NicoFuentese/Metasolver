r"""Conjunto de ENTRENAMIENTO para ajustar la configuracion industrial con irace (no se usa para reportar).

Por cada clase (1-4) se juntan las cajas de las 40 instancias convertidas de Instance_CG de esa clase y se generan
instancias nuevas sacando cajas al azar con reposicion (bootstrap), con la semilla fija 20261201: 2 instancias por
clase y tamano n en {50, 100, 150, 200, 500, 1000, 1500, 2000}, 64 en total. Tienen la distribucion de las instancias
originales pero no son ninguna de ellas; como sus cajas salen de las mismas instancias, no son independientes del
material original, y el paper debe decirlo. Pallet 1200 x 800 x 2055 mm.

Salida: <carpeta>/tr_c<clase>_<n>_<i>.txt (formato "n L W H" y una linea "l w h" por caja).
uso: python gen_industrial_train.py <carpeta cg convertida> <carpeta de salida>"""
import os
import random
import sys

SIZES = (50, 100, 150, 200, 500, 1000, 1500, 2000)


def main(cg_dir, out):
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(20261201)
    L, W, H = 1200, 800, 2055
    for c in (1, 2, 3, 4):
        pool = []
        for n in SIZES:
            for i in range(1, 6):
                ls = open(os.path.join(cg_dir, "cg_c%d_%d_%d.txt" % (c, n, i))).read().split("\n")
                pool += [tuple(map(int, l.split()[:3])) for l in ls[1:1 + n]]
        for n in SIZES:
            for i in (1, 2):
                with open(os.path.join(out, "tr_c%d_%d_%d.txt" % (c, n, i)), "w") as f:
                    f.write("%d %d %d %d\n" % (n, L, W, H))
                    for _ in range(n):
                        f.write("%d %d %d\n" % rnd.choice(pool))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
