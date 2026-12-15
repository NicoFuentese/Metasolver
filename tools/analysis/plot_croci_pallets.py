r"""Dibuja todos los pallets de una instancia industrial de Croci et al. (2026): la solucion de B (con capacidad de carga) y la que publican
para TBS (solutions/e80/k10 de su repositorio, ancho de haz 10), en vista isometrica, ordenados por ocupacion del volumen de mayor a menor.
Cada caja se dibuja con sus tres caras visibles (superior, frontal y lateral) en un solo tono; el orden de dibujo es topologico (una caja
se dibuja despues de las que oculta); los ciclos de oclusion, posibles con cajas que sobresalen, se rompen y dejan errores de pocos centimetros.

uso: python plot_croci_pallets.py <carpeta instances/e80> <carpeta solutions/e80/k10> <solucion de B (*_B.csv)> <id, p. ej. 178455> <salida sin extension>"""
import csv
import os
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

src, k10, bsol, iid, out = sys.argv[1:6]
L, W, H = 1200, 800, 2000
C30, S30 = 0.8660254, 0.5
TOP, FRONT, SIDE, EDGE = "#b6d5f8", "#84b9f3", "#519ced", "#0f4a96"
INK, INK2 = "#191919", "#666666"


def proj(x, y, z):
    return ((x - y) * C30, (x + y) * S30 + z)


def read_info():
    info = {}
    for r in csv.DictReader(open(os.path.join(src, iid + ".csv"))):
        if r["item"] == "bin": continue
        info[r["item"]] = (int(r["width"]), int(r["depth"]), int(r["height"]))
    return info


def read_tbs(info):
    P = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(k10, iid + ".csv"))):
        w, d, h = info[r["item"]]
        dims = {"WDH": (w, d, h), "DWH": (d, w, h), "WHD": (w, h, d), "HWD": (h, w, d), "DHW": (d, h, w), "HDW": (h, d, w)}[r["orientation"]]
        x, y, z = int(r["x"]), int(r["y"]), int(r["z"])
        P[r["bin"]].append((x, y, z, x + dims[0], y + dims[1], z + dims[2]))
    return list(P.values())


def read_b():
    P = defaultdict(list)
    for ln in open(bsol).read().strip().split("\n")[1:]:
        b, it, x, y, z, l, w, h = map(int, ln.split(";"))
        P[b].append((x, y, z, x + l, y + w, z + h))
    return list(P.values())


def util(B):
    return sum((p[3] - p[0]) * (p[4] - p[1]) * (p[5] - p[2]) for p in B) / (L * W * H)


def order(B):
    """orden de dibujo: A despues de B si A puede ocultar a B (A delante en x o y, o encima en z) segun todos sus ejes de separacion"""
    n = len(B)
    after = [[] for _ in range(n)]
    indeg = [0] * n
    for i in range(n):
        a = B[i]
        for j in range(i + 1, n):
            b = B[j]
            # solo importan los pares cuyas proyecciones (hexagonos) se intersectan: rangos de x-y, y+z y x+z
            if (a[3] - a[1] <= b[0] - b[4] or b[3] - b[1] <= a[0] - a[4] or a[4] + a[5] <= b[1] + b[2] or
                    b[4] + b[5] <= a[1] + a[2] or a[3] + a[5] <= b[0] + b[2] or b[3] + b[5] <= a[0] + a[2]):
                continue
            votes = set()
            if a[3] <= b[0]: votes.add(i)      # a delante en x
            if b[3] <= a[0]: votes.add(j)
            if a[4] <= b[1]: votes.add(i)      # a delante en y
            if b[4] <= a[1]: votes.add(j)
            if b[5] <= a[2]: votes.add(i)      # a encima
            if a[5] <= b[2]: votes.add(j)
            if len(votes) == 1:
                k = votes.pop(); o = j if k == i else i  # k se dibuja despues de o
                after[o].append(k); indeg[k] += 1
    q = [i for i in range(n) if indeg[i] == 0]
    res, done = [], [False] * n
    while len(res) < n:
        if not q:
            # ciclo de oclusion (posible con cajas que sobresalen de sus apoyos): se rompe en la caja con menos dependencias
            # pendientes y, a igualdad, la mas lejana; el error queda en franjas de pocos centimetros
            i = min((i for i in range(n) if not done[i]), key=lambda i: (indeg[i], -(B[i][0] + B[i][1]), B[i][2]))
            indeg[i] = 0; q.append(i)
        i = q.pop()
        if done[i]: continue
        done[i] = True
        res.append(i)
        for k in after[i]:
            indeg[k] -= 1
            if indeg[k] == 0 and not done[k]: q.append(k)
    return [B[i] for i in res]


def draw(ax, B):
    # piso y aristas traseras del volumen del pallet
    ax.add_patch(Polygon([proj(0, 0, 0), proj(L, 0, 0), proj(L, W, 0), proj(0, W, 0)], closed=True, fc="#efefef", ec="#9c9c9c", lw=0.3))
    for a, b in (((L, W, 0), (L, W, H)), ((0, W, 0), (0, W, H)), ((L, 0, 0), (L, 0, H)), ((0, W, H), (L, W, H)), ((L, 0, H), (L, W, H))):
        ax.plot(*zip(proj(*a), proj(*b)), color="#c8c8c8", lw=0.3, zorder=0)
    for x1, y1, z1, x2, y2, z2 in order(B):
        for pts, c in (([(x1, y1, z2), (x2, y1, z2), (x2, y2, z2), (x1, y2, z2)], TOP),
                       ([(x1, y1, z1), (x2, y1, z1), (x2, y1, z2), (x1, y1, z2)], SIDE),   # cara y = y1
                       ([(x1, y1, z1), (x1, y2, z1), (x1, y2, z2), (x1, y1, z2)], FRONT)):  # cara x = x1
            ax.add_patch(Polygon([proj(*p) for p in pts], closed=True, fc=c, ec=EDGE, lw=0.12))
    # aristas delanteras del volumen
    for a, b in (((0, 0, 0), (0, 0, H)), ((0, 0, H), (L, 0, H)), ((0, 0, H), (0, W, H))):
        ax.plot(*zip(proj(*a), proj(*b)), color="#c8c8c8", lw=0.3, zorder=5)
    ax.set_xlim(-W * C30 - 20, L * C30 + 20)
    ax.set_ylim(-20, H + (L + W) * S30 + 20)
    ax.set_aspect("equal")
    ax.axis("off")


info = read_info()
groups = [("B (load bearing)", sorted(read_b(), key=util, reverse=True)),
          ("TBS (published solution, beam width 10)", sorted(read_tbs(info), key=util, reverse=True))]
COLS = 11
rows = sum((len(P) + COLS - 1) // COLS for _, P in groups)
fig = plt.figure(figsize=(6.5, 1.32 * rows + 0.35 * len(groups)))
top = 1.0
row_h = 1.32 * rows + 0.35 * len(groups)
y = 1.0
for name, P in groups:
    y -= 0.30 / row_h
    fig.text(0.005, y, "%s: %d pallets, mean occupancy %.0f%%" % (name, len(P), 100 * sum(util(B) for B in P) / len(P)),
             fontsize=8, color=INK, va="bottom")
    for k, B in enumerate(P):
        r, c = divmod(k, COLS)
        ax = fig.add_axes([c / COLS, y - (r + 1) * 1.32 / row_h + 0.12 / row_h, 1 / COLS, 1.12 / row_h])
        draw(ax, B)
        fig.text((c + 0.5) / COLS, y - (r + 1) * 1.32 / row_h + 0.02 / row_h, "%.0f%%" % (100 * util(B)), fontsize=6, color=INK2, ha="center")
    y -= ((len(P) + COLS - 1) // COLS) * 1.32 / row_h + 0.05 / row_h
fig.savefig(out + ".pdf")
fig.savefig(out + ".png", dpi=200)
print("pallets B %d, TBS %d" % (len(groups[0][1]), len(groups[1][1])))
