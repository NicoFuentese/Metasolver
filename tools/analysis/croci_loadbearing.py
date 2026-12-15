r"""Revisa la capacidad de carga en las soluciones de B en las instancias industriales de Croci et al. (2026), restriccion que B no
considera. Modelo de Gzara et al. (2020) y Croci et al. (seccion 3.2): cada caja transmite su peso mas la carga que recibe a las cajas que
la apoyan directamente, en proporcion al area de contacto con cada una (normalizada por el area apoyada); una caja viola la restriccion si
la carga que recibe supera su capacidad (columna maxload). Las cajas en el piso solo cargan sobre el pallet.

uso: python croci_loadbearing.py <carpeta instances/e80 original> <carpeta de soluciones (*_B.csv)>"""
import csv
import os
import sys

src, sol_dir = sys.argv[1], sys.argv[2]
tot_boxes = tot_viol = tot_pal = pal_viol = 0
worst = 0.0
for fn in sorted(os.listdir(sol_dir)):
    if not fn.endswith("_B.csv"): continue
    jid = fn[:-6]
    w, cap = [], []
    for r in csv.DictReader(open(os.path.join(src, jid.replace("e80_", "") + ".csv"))):
        if r["item"] == "bin": continue
        q = int(r["quantity"]); w += [float(r["weight"])] * q; cap += [float(r["maxload"])] * q
    pallets = {}
    for ln in open(os.path.join(sol_dir, fn)).read().strip().split("\n")[1:]:
        b, it, x, y, z, l, ww, h = map(int, ln.split(";"))
        pallets.setdefault(b, []).append((it, x, y, z, x + l, y + ww, z + h))
    for b, P in pallets.items():
        P.sort(key=lambda p: -p[3])  # de arriba hacia abajo
        load = {p[0]: 0.0 for p in P}
        for p in P:
            if p[3] == 0: continue
            sup = []
            for q in P:
                if q[6] == p[3]:
                    a = max(0, min(p[4], q[4]) - max(p[1], q[1])) * max(0, min(p[5], q[5]) - max(p[2], q[2]))
                    if a > 0: sup.append((q[0], a))
            s = sum(a for _, a in sup)
            for qi, a in sup: load[qi] += (w[p[0]] + load[p[0]]) * a / s
        v = [i for i in load if load[i] > cap[i] + 1e-9]
        tot_boxes += len(P); tot_viol += len(v); tot_pal += 1; pal_viol += bool(v)
        worst = max([worst] + [load[i] / cap[i] for i in v if cap[i] > 0])
    name = fn
print("cajas %d, que reciben mas que su capacidad %d (%.1f%%); pallets %d, con alguna violacion %d; peor razon carga/capacidad %.1f" %
      (tot_boxes, tot_viol, 100 * tot_viol / tot_boxes, tot_pal, pal_viol, worst))
