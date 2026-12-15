r"""Compara la configuracion B (seis rotaciones, sin apoyo) con HGA-L de Feng, Moon y Shin (2015) en las 315 instancias de Data_Large.
HGA-L reporta el desperdicio medio (m3) por tamano; lo convertimos en contenedores medios con el volumen real de las cajas de cada instancia:
contenedores = (desperdicio + volumen medio de las cajas) / volumen del contenedor del articulo (20 x 8 x 8 pies).
Con un tercer argumento escribe la tabla corta del paper (LaTeX) en ese archivo.
uso: python an_data_large.py <runs.csv o CSV de run_campaign.py> <carpeta con L_*_*.txt (convert_data_large.py, en mm)> [tabla.tex]"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
VC_FT = 6.096 * 2.4384 * 2.4384          # m3, contenedor del articulo
VC_US = 6.096 * 2.438 * 2.438            # m3, nuestro contenedor (mm enteros)


SHOW = (500, 1000, 2000, 3000, 4000, 5000)
# PassMark single-thread: Pentium 4 3.4 GHz (HGA-L) y el i5-14400 de los demas experimentos; los tiempos de HGA-L se escalan a ese procesador
PM_P4, PM_REF = 654.0, 3741.0
SC = PM_P4 / PM_REF


def main(runs, inst, tex=None):
    lit = {int(r["n"]): (float(r["waste_m3"]), float(r["time_min"]))
           for r in csv.DictReader(l for l in open(os.path.join(HERE, "literature", "feng2015_large.csv")) if not l.startswith("#"))}
    rows = list(csv.DictReader(open(runs)))
    if rows and "B_bins" in rows[0]:  # formato de tools/runners/run_campaign.py (corrida del i5)
        rows = [dict(instance=r["instance"], lb=r["lb"], bins=r["B_bins"], time=r["B_time"],
                     valid=r["B_bins"] if r["B_valid"] == "True" else "") for r in rows]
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
    trows = []
    for n in sorted(by):
        v = by[n]; k = len(v)
        lb = sum(x[1] for x in v) / k; b = sum(x[0] for x in v) / k; t = sum(x[2] for x in v) / k; vol = sum(x[3] for x in v) / k
        w, tm = lit[n]
        hb = (w + vol) / VC_FT
        wb = b * VC_US - vol
        print("%6d %4d %7.2f %7.2f %8.2f %+7.2f %9.1f %9.1f %9.1f %9.0f" % (n, k, lb, b, hb, b - hb, wb, w, t, tm * 60))
        if n in SHOW:
            trows.append("%d & %.1f & %s & %.1f & %.1f & %.0f\\\\" % (n, lb, ("\\textbf{%.1f}" if b < hb - 1e-9 else "%.1f") % b, t, hb, tm * 60 * SC))
        tot[0] += k; tot[1] += lb * k; tot[2] += hb * 15; tot[3] += b * k; tot[4] += t * k; tot[5] += tm * 60 * 15
    # Chequeo de procedencia: si la copia de las instancias es la de Feng et al., desperdicio medio + volumen medio de las cajas
    # da un numero entero de contenedores en la suma de las 15 instancias de cada tamano (HGA-L x 15 entero).
    ok = [n for n in sorted(by) if abs(15 * (lit[n][0] + sum(x[3] for x in by[n]) / len(by[n])) / VC_FT - round(15 * (lit[n][0] + sum(x[3] for x in by[n]) / len(by[n])) / VC_FT)) < 0.02]
    print("Procedencia: HGA-L x 15 entero (+-0.02) en %d de %d tamanos; no en %s" % (len(ok), len(by), [n for n in sorted(by) if n not in ok]))
    print("Total: LB %.0f, B %.0f, HGA-L %.1f (%.1f%% menos), t medio B %.1f s vs HGA-L %.0f s" %
          (tot[1], tot[3], tot[2], 100 * (1 - tot[3] / tot[2]), tot[4] / tot[0], tot[5] / tot[0]))
    if tex:
        trows += ["\\midrule", "Sum, all 21 sizes (315 instances) & %.0f & %.0f & & %.1f &\\\\" % (tot[1], tot[3], tot[2]),
                  "\\midrule", "Time per instance, all sizes (s)$^\\dagger$ & & & %.1f & & %.0f\\\\" % (tot[4] / tot[0], tot[5] / tot[0] * SC)]
        with open(tex, "w") as f:
            f.write("% Generado por tools/analysis/an_data_large.py; no editar a mano.\n"
                    "\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\n"
                    " & & \\multicolumn{2}{c}{Ours (B)} & \\multicolumn{2}{c}{HGA-L}\\\\\n\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\n"
                    "$n$ & LB & Containers & Time (s) & Containers & Time (s)\\\\\n\\midrule\n" + "\n".join(trows) + "\n\\bottomrule\n\\end{tabular}\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
