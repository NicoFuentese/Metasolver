#!/usr/bin/env python3
"""
Validador independiente de soluciones del 3D-BPP (no comparte codigo con BSG_BPP).
Revisa: cada caja de la instancia cargada exactamente una vez, dimensiones de una orientacion
permitida (fija, las 6 con --rot, o las 2 con la altura vertical con --rot_z), dentro del contenedor y sin intersecciones. Con --support f, ademas,
que al menos la proporcion f del area de la base de cada caja que no esta en el piso se apoye directamente
en las caras superiores de otras cajas del mismo contenedor (criterio de area, f=0.7 en el paper).
uso: validate_bpp.py <instancia> <solucion> [--rot | --rot_z] [-i k] [--support f]
(-i: instancia k, desde 1, en los archivos de Martello, Pisinger y Vigo con varias instancias)
Imprime el numero de contenedores o termina con error.
"""
import sys
from itertools import permutations

def main():
    inst, sol = sys.argv[1], sys.argv[2]
    rot = "--rot" in sys.argv
    rot_z = "--rot_z" in sys.argv
    k = int(sys.argv[sys.argv.index("-i") + 1]) if "-i" in sys.argv else 1
    sup = float(sys.argv[sys.argv.index("--support") + 1]) if "--support" in sys.argv else None
    num = lambda t: int(t) if t.lstrip("-").isdigit() else float(t)
    rows = [list(map(num, l.split())) for l in open(inst) if l.strip()]
    r = 0
    while len(rows[r]) != 4 or (r > 0 and len(rows[r - 1]) == 3 and rows[r - 1][0] != k):
        r += 1 + (rows[r][0] if len(rows[r]) == 4 else 0)
    n, L, W, H = rows[r]
    boxes = [tuple(rows[r + 1 + i][:3]) for i in range(n)]  # columnas extra (peso, capacidad) se ignoran
    lines = open(sol).read().strip().split("\n")[1:]
    seen = [False] * n
    bins = {}
    for ln in lines:
        b, item, x, y, z, l, w, h = map(int, ln.split(";"))
        assert 0 <= item < n and not seen[item], f"item {item} repeated or invalid"
        seen[item] = True
        dims = (l, w, h)
        bl, bw, bh = boxes[item]
        allowed = set(permutations(boxes[item])) if rot else ({(bl, bw, bh), (bw, bl, bh)} if rot_z else {boxes[item]})
        assert dims in allowed, f"item {item}: invalid dimensions {dims}"
        assert x >= 0 and y >= 0 and z >= 0 and x + l <= L and y + w <= W and z + h <= H, f"item {item} outside the bin"
        bins.setdefault(b, []).append((x, y, z, x + l, y + w, z + h))
    assert all(seen), "some items are not loaded"
    for b, P in bins.items():
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                p, q = P[i], P[j]
                if all(p[k] < q[k + 3] and q[k] < p[k + 3] for k in range(3)):
                    raise AssertionError(f"bin {b}: boxes overlap")
    if sup is not None:
        for b, P in bins.items():
            for p in P:
                if p[2] == 0:
                    continue
                area = 0
                for q in P:
                    if q is not p and q[5] == p[2]:
                        dx = min(p[3], q[3]) - max(p[0], q[0])
                        dy = min(p[4], q[4]) - max(p[1], q[1])
                        if dx > 0 and dy > 0:
                            area += dx * dy
                base = (p[3] - p[0]) * (p[4] - p[1])
                assert area >= sup * base - 1e-9, f"bin {b}: box at {p[:3]} supported on {area / base:.3f} of its base"
    print(len(bins))

if __name__ == "__main__":
    main()
