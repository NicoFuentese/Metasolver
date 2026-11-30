#!/usr/bin/env python3
"""Analisis de la etapa 0: regla propia frente a la de Lim et al. (kappa=2), por presupuesto, pareado por instancia y
semilla. Reporta totales por semilla, diferencia, instancias mejores/peores (sobre la media por instancia) y Wilcoxon."""
import csv, math, os, sys
from collections import defaultdict

def wilcoxon(d):
    d = [x for x in d if x != 0]; n = len(d)
    if n == 0: return 1.0
    a = sorted((abs(x), x) for x in d); r = [0.0] * n; i = 0; t = 0
    while i < n:
        j = i
        while j + 1 < n and a[j + 1][0] == a[i][0]: j += 1
        for k in range(i, j + 1): r[k] = (i + j) / 2 + 1
        t += (j - i + 1) ** 3 - (j - i + 1); i = j + 1
    w = sum(rr for rr, (_, x) in zip(r, a) if x > 0); mu = n * (n + 1) / 4; v = n * (n + 1) * (2 * n + 1) / 24 - t / 48
    return math.erfc(max(abs(w - mu) - 0.5, 0) / math.sqrt(v) / math.sqrt(2)) if v > 0 else 1.0

d = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(d, "runs.csv"))))
bad = [r for r in rows if r["bins"] == "" or r["valid"] != r["bins"]]
print(f"{len(rows)} runs, {len(bad)} invalid or incomplete")
res = defaultdict(dict)
for r in rows:
    if r in bad: continue
    res[(r["config"], int(r["seed"]))][r["instance"]] = (int(r["bins"]), float(r["time"]), int(r["swo"]))
for base in ("Fast", "Quality"):
    lim = base + "Lim"
    seeds = sorted({s for c, s in res if c == base} & {s for c, s in res if c == lim})
    insts = set.intersection(*[set(res[(c, s)]) for c in (base, lim) for s in seeds]) if seeds else set()
    if not insts: print(base, "sin datos completos"); continue
    for key, idx in (("final", 0), ("before recombination", 2)):
        m = {c: {i: sum(res[(c, s)][i][idx] for s in seeds) / len(seeds) for i in insts} for c in (base, lim)}
        diff = [m[lim][i] - m[base][i] for i in insts]
        tot = {c: [sum(res[(c, s)][i][idx] for i in insts) for s in seeds] for c in (base, lim)}
        print(f"{base:8s} {key:21s} n={len(insts)} seeds={seeds} ours={tot[base]} lim={tot[lim]} "
              f"diff={sum(diff):+.1f} lim better/worse={sum(x < 0 for x in diff)}/{sum(x > 0 for x in diff)} p={wilcoxon(diff):.3f}")
    t = {c: sum(res[(c, s)][i][1] for s in seeds for i in insts) / (len(seeds) * len(insts)) for c in (base, lim)}
    print(f"{base:8s} mean time: ours {t[base]:.1f} s, lim {t[lim]:.1f} s")
