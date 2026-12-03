"""Contribucion de los componentes (plan v2, paso 4): 240 originales, B=14, 3 semillas. Escalera: construccion sola con kappa=1 (VCS de A) ->
construccion con el kappa de A -> squeaky wheel (-T 0.81*14) -> + recombinacion (--budget 14, sin harvest) -> + harvest (= A14).
Uso: python an_comp.py [carpeta]"""
import csv, os, statistics as st, sys
from scipy.stats import wilcoxon

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")
CFG = ["ConsK1", "ConsKA", "Swo", "Recomb", "Harvest"]


def wil(x):
    nz = [v for v in x if v != 0]
    return wilcoxon(nz).pvalue if nz else float("nan")


d = {}
for s in (1, 2, 3):
    with open(os.path.join(R, f"comp_s{s}.csv"), newline="") as f:
        for r in csv.DictReader(f):
            d.setdefault(r["instance"], []).append(r)
inst = [i for i, rows in sorted(d.items())
        if len(rows) == 3 and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in CFG)]
print(f"{len(inst)}/{len(d)} instancias completas, 3 semillas")
m = {c: {k: [] for k in ("bins", "swo", "time")} for c in CFG}
seedtot = {c: [0, 0, 0] for c in CFG}
mimp = {c: 0 for c in CFG}; lpp = {c: 0 for c in CFG}
for i in inst:
    for c in CFG:
        for k in ("bins", "swo", "time"):
            m[c][k].append(st.mean(float(r[f"{c}_{k}"]) for r in d[i]))
        for s, r in enumerate(d[i]):
            seedtot[c][s] += int(r[c + "_bins"])
            if "improved 1" in r[c + "_milp"]: mimp[c] += 1
            if "lp_proof 1" in r[c + "_milp"]: lpp[c] += 1
print(f"{'config':8s} {'bins media':>10s} {'sd':>5s} {'por semilla':>18s} {'swo':>9s} {'t medio':>8s} {'MILP mejora':>11s}")
for c in CFG:
    print(f"{c:8s} {sum(m[c]['bins']):10.1f} {st.stdev(seedtot[c]):5.1f} {str(seedtot[c]):>18s} {sum(m[c]['swo']):9.1f} {st.mean(m[c]['time']):8.2f} {mimp[c]:>11}")
steps = [("ConsKA", "ConsK1", "kappa de A en vez de 1 (construccion sola)"),
         ("Swo", "ConsKA", "squeaky wheel sobre la construccion"),
         ("Recomb", "Swo", "recombinacion (la comparacion no es a igual tiempo: 14 vs 11.3 s)"),
         ("Harvest", "Recomb", "harvest")]
print()
for a, b, label in steps:
    x = [p - q for p, q in zip(m[a]["bins"], m[b]["bins"])]
    print(f"{a} - {b}: {sum(x):+8.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g})  [{label}]")
    ps = [sum(int(r[a + '_bins']) for r in [d[i][s] for i in inst]) - sum(int(r[b + '_bins']) for r in [d[i][s] for i in inst]) for s in range(3)]
    print(f"    por semilla: {ps}")
# SWO antes de recombinar: efecto del harvest sobre el SWO
x = [p - q for p, q in zip(m["Harvest"]["swo"], m["Recomb"]["swo"])]
print(f"\nswo antes de recombinar, Harvest - Recomb: {sum(x):+.1f} (p={wil(x):.2g})  (el harvest cuesta tiempo de busqueda)")
x = [p - q for p, q in zip(m["Recomb"]["swo"], m["Swo"]["swo"])]
print(f"swo antes de recombinar, Recomb - Swo: {sum(x):+.1f} (p={wil(x):.2g})  (Swo corre -T 11.34; Recomb --budget 14 usa 0.8*14 = 11.2 s de busqueda)")
# comprobacion cruzada con la curva: A14 de curve_orig contra Harvest de aqui
dc = {}
for s in (1, 2, 3):
    with open(os.path.join(R, f"curve_orig_s{s}.csv"), newline="") as f:
        for r in csv.DictReader(f): dc.setdefault(r["instance"], []).append(r)
a14 = [st.mean(int(r["A14_bins"]) for r in dc[i]) for i in inst]
print(f"\nreplica: Harvest de comp {sum(m['Harvest']['bins']):.1f} vs A14 de curve_orig {sum(a14):.1f} (misma configuracion, otra campana, mismas semillas)")
