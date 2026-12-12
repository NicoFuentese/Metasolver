"""Totales por configuracion y semilla, por grupo (clases 2-3 generadas, clases 1 y 4-8 generadas, las 8), y Wilcoxon pareado
entre las dos reglas de cada par, solo sobre los pares (instancia, semilla) completos. uso: python analyze.py runs.csv"""
import csv, collections, sys
from scipy.stats import wilcoxon
r = list(csv.DictReader(open(sys.argv[1])))
print(len(r), "corridas,", sum(1 for x in r if x["valid"] != x["bins"]), "invalidas")
d = collections.defaultdict(dict)
for x in r: d[x["config"]][(x["seed"], x["instance"])] = int(x["bins"])
groups = {"clases 2-3": lambda i: i[:2] in ("c2", "c3"), "clases 1,4-8": lambda i: i[:2] not in ("c2", "c3"), "8 clases": lambda i: True}
for a, b in [("Bal", "BalLim"), ("A14Ours", "A14")]:
    keys = sorted(set(d[a]) & set(d[b]))
    for g, f in groups.items():
        k = [x for x in keys if f(x[1])]
        if not k: continue
        ta = [sum(d[a][x] for x in k if x[0] == s) for s in "12"]; tb = [sum(d[b][x] for x in k if x[0] == s) for s in "12"]
        diff = [d[a][x] - d[b][x] for x in k]
        w = sum(v < 0 for v in diff); l = sum(v > 0 for v in diff)
        p = wilcoxon(diff).pvalue if w + l else 1.0
        print(f"{g:13s} n={len(k):3d} {a}={ta} {b}={tb} propia-Lim={sum(diff)/2:+.1f} por semilla; propia mejor/peor={w}/{l} p={p:.4f}")
