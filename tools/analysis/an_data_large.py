r"""Compara la configuracion B (seis rotaciones, sin apoyo) con HGA-L de Feng, Moon y Shin (2015) en las 315 instancias de Data_Large.
HGA-L reporta el desperdicio medio (m3) por tamano; lo convertimos en contenedores medios con el volumen real de las cajas de cada instancia:
contenedores = (desperdicio + volumen medio de las cajas) / volumen del contenedor del articulo (20 x 8 x 8 pies).
uso: python an_data_large.py <runs.csv> <carpeta con L_*_*.txt (convert_data_large.py, en mm)>"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
VC_FT = 6.096 * 2.4384 * 2.4384          # m3, contenedor del articulo
VC_US = 6.096 * 2.438 * 2.438            # m3, nuestro contenedor (mm enteros)


def main(runs, inst):
    lit = {int(r["n"]): (float(r["waste_m3"]), float(r["time_min"]))
           for r in csv.DictReader(l for l in open(os.path.join(HERE, "literature", "feng2015_large.csv")) if not l.startswith("#"))}
    rows = list(csv.DictReader(open(runs)))
    bad = [r for r in rows if r["valid"] != r["bins"]]
    by = defaultdict(list)
    for r in rows:
        n = int(r["instance"].split("_")[1])
        vol = 0.0
        for ln in open(os.path.join(inst, r["instance"] + ".txt")).read().split("\n")[1:]:
            if ln.strip():
                a, b, c = map(int, ln.split()); vol += a * b * c / 1e9
        by[n].append((int(r["bins"]), int(r["lb"]), float(r["time"]), vol))
    print("Data_Large (Feng et al. 2015), config. B con seis rotaciones; %d corridas, %d invalidas" % (len(rows), len(bad)))
    print("%6s %4s %7s %7s %8s %7s %9s %9s %9s" % ("n", "inst", "LB", "B", "HGA-L", "B-HGA", "desp.B", "desp.HGA", "t B (s)") + "  t HGA (s)")
    tot = [0, 0, 0.0, 0, 0.0, 0.0]
    for n in sorted(by):
        v = by[n]; k = len(v)
        lb = sum(x[1] for x in v) / k; b = sum(x[0] for x in v) / k; t = sum(x[2] for x in v) / k; vol = sum(x[3] for x in v) / k
        w, tm = lit[n]
        hb = (w + vol) / VC_FT
        wb = b * VC_US - vol
        print("%6d %4d %7.2f %7.2f %8.2f %+7.2f %9.1f %9.1f %9.1f %9.0f" % (n, k, lb, b, hb, b - hb, wb, w, t, tm * 60))
        tot[0] += k; tot[1] += lb * k; tot[2] += hb * 15; tot[3] += b * k; tot[4] += t * k; tot[5] += tm * 60 * 15
    print("Total: LB %.0f, B %.0f, HGA-L %.1f (%.1f%% menos), t medio B %.1f s vs HGA-L %.0f s" %
          (tot[1], tot[3], tot[2], 100 * (1 - tot[3] / tot[2]), tot[4] / tot[0], tot[5] / tot[0]))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
