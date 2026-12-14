r"""Compara la configuracion B con Tetris Beam Search (TBS, Croci et al. 2026, EJOR 332:31-51) en las 1400 instancias generadas que
publican (10 conjuntos de 140, generador de Gzara et al. 2020). Los resultados por instancia de TBS (beam width 40, su Tabla 6) estan en
solutions/gzara-k40/<conjunto>/results.csv del repositorio de las instancias, sin el nombre del archivo: cada fila da el numero de cajas,
de familias (grupos de cajas iguales) y la clase. Se emparejan por (conjunto, n, clase, familias); cuando varias instancias comparten esa
clave se comparan las sumas del grupo (102 grupos, de los cuales 3 tienen resultados distintos en TBS), asi los totales son exactos y la
prueba pareada se hace sobre grupos.

Diferencias de problema: TBS respeta ademas capacidad de carga, peso maximo por pallet, tipos de superficie y la ventana de 400 cajas del
planograma, y admite una holgura de 10 mm en el apoyo; B exige contacto exacto y no considera lo demas.

uso: python an_croci.py <csv de la campana> <repo tetris-beam-search-instances> [tabla.tex]"""
import collections
import csv
import json
import os
import re
import statistics as st
import sys

from scipy.stats import wilcoxon

ours_csv, repo = sys.argv[1], sys.argv[2]
out_tex = sys.argv[3] if len(sys.argv) > 3 else None
PM_OURS, PM_TBS = 3741.0, 2533.0  # PassMark single thread: Intel Core i5-14400 y AMD EPYC 7453
NS = (100, 150, 200, 500, 1000, 1500, 2000)

# familias por instancia
fam = {}
for d in os.listdir(os.path.join(repo, "instances", "gzara")):
    for n in os.listdir(os.path.join(repo, "instances", "gzara", d)):
        for fn in os.listdir(os.path.join(repo, "instances", "gzara", d, n)):
            m = re.fullmatch(r"bin_pack_instance_i\((\d+)\)_c\((\d+)\)_s\((.+)\)\.txt", fn)
            rows = sum(1 for l in open(os.path.join(repo, "instances", "gzara", d, n, fn)) if l.strip())
            fam["d%s_%s_c%s_i%s" % (d, n, m.group(2), m.group(1))] = (int(d), int(n), int(m.group(2)), rows)

ours = collections.defaultdict(list); t_ours = collections.defaultdict(list); bad = 0
for r in csv.DictReader(open(ours_csv)):
    if r.get("B_bins") in (None, "", "ERROR") or r["B_valid"] != "True":
        bad += 1; continue
    k = fam[r["instance"]]
    ours[k].append(int(r["B_bins"])); t_ours[k[1]].append(float(r["B_time"]))

tbs = collections.defaultdict(list); t_tbs = collections.defaultdict(list)
for d in range(1, 11):
    for r in csv.DictReader(open(os.path.join(repo, "solutions", "gzara-k40", str(d), "results.csv")), delimiter=";"):
        k = (d, int(r["N_BOXES"]), int(r["CLASS"]), int(r["N_FAMILIES"]))
        tbs[k].append(float(r["N_BINS"].replace(",", "."))); t_tbs[k[1]].append(float(r["SECS"].replace(",", ".")))

keys = [k for k in tbs if len(ours.get(k, [])) == len(tbs[k])]
print("instancias con resultado valido de B:", sum(len(ours[k]) for k in keys), "de 1400; invalidas o con error:", bad)
res = {"by_n": {}}
rows = []
for n in NS + (None,):
    ks = [k for k in keys if n is None or k[1] == n]
    if not ks: continue
    a = sum(sum(ours[k]) for k in ks); b = sum(sum(tbs[k]) for k in ks); m = sum(len(tbs[k]) for k in ks)
    diff = [sum(ours[k]) - sum(tbs[k]) for k in ks]
    better, worse = sum(x < 0 for x in diff), sum(x > 0 for x in diff)
    p = wilcoxon(diff).pvalue if any(diff) else 1.0
    to = st.mean(x for k_ in ([n] if n else NS) for x in t_ours.get(k_, []))
    tt = st.mean(x for k_ in ([n] if n else NS) for x in t_tbs[k_])
    e = dict(instances=m, groups=len(ks), ours=a / m, tbs=b / m, sum_ours=a, sum_tbs=b, better=better, worse=worse, p=p,
             t_ours=to, t_tbs=tt, t_tbs_scaled=tt * PM_TBS / PM_OURS)
    res["by_n" if n else "all"] = res["by_n"] if n is None else res["by_n"]
    if n: res["by_n"][n] = e
    else: res["all"] = e
    print("%-5s m=%4d grupos=%4d B=%.3f TBS=%.3f (%.1f%%) mejor %d peor %d p=%.2g  t B=%.1f s  TBS=%.1f s (%.1f s escalado)" %
          (n or "todas", m, len(ks), a / m, b / m, 100 * (a - b) / b, better, worse, p, to, tt, tt * PM_TBS / PM_OURS))
    rows.append((n, e))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(ours_csv)), "croci_summary.json"), "w"), indent=1, default=str)

if out_tex:
    def f(x): return "%.2f" % x
    lines = ["% Generado por tools/analysis/an_croci.py; no editar a mano.",
             "\\begin{tabular}{@{}rrrrrrrr@{}}", "\\toprule",
             " & & \\multicolumn{2}{c}{Mean pallets} & & & \\multicolumn{2}{c}{Time (s)}\\\\",
             "\\cmidrule(lr){3-4}\\cmidrule(lr){7-8}",
             "$n$ & Instances & Ours (B) & TBS & Better/worse & $p$ & Ours (B) & TBS$^\\ast$\\\\", "\\midrule"]
    for n, e in rows:
        if n is None: lines.append("\\midrule")
        bo = lambda x, y: ("\\textbf{%s}" % f(x)) if x < y - 1e-9 else f(x)
        lines.append("%s & %d & %s & %s & %d/%d & %s & %.1f & %.1f\\\\" % (
            n if n else "All", e["instances"], bo(e["ours"], e["tbs"]), bo(e["tbs"], e["ours"]), e["better"], e["worse"],
            ("%.2g" % e["p"]).replace("e-0", "\\cdot 10^{-").replace("e-", "\\cdot 10^{-") + ("}" if "e-" in "%.2g" % e["p"] else "") if e["p"] < 0.01 else "%.2f" % e["p"],
            e["t_ours"], e["t_tbs_scaled"]))
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(out_tex, "w").write("\n".join(lines))
