#!/usr/bin/env python3
"""Etapa 1 de la comparacion con la regla de Lim et al. (2012): Fast/Quality con la regla propia frente a FastLim/QualityLim,
kappa=2, 3 semillas, sobre las 240 originales, el conjunto ciego y las 36 instancias grandes. Pareado por instancia sobre la media de
semillas; Wilcoxon de dos colas. Lee results/bpp/campaigns/lim1_<conjunto>_s<semilla>.csv (orig_s2 se completa con lim1_orig_s2_resto.csv)."""
import csv, os, statistics as st, sys
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "results", "bpp", "campaigns")


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def load(kind, s):
    rows = read(os.path.join(R, f"lim1_{kind}_s{s}.csv"))
    extra = os.path.join(R, f"lim1_{kind}_s{s}_resto.csv")
    if os.path.exists(extra):
        rows += read(extra)
    return {r["instance"]: r for r in rows}


def pval(d):
    d = [x for x in d if x != 0]
    return 1.0 if not d else wilcoxon(d).pvalue


for kind, label in (("orig", "240 originales (1, 4-8)"), ("blind", "ciego (128)"), ("large", "grandes (36)")):
    data = {s: load(kind, s) for s in (1, 2, 3)}
    insts = sorted(set.intersection(*[set(d) for d in data.values()]))
    cfgs = ("Fast", "FastLim", "Quality", "QualityLim")
    bad = [(s, i, c) for s in data for i in insts for c in cfgs if data[s][i][c + "_valid"] != "True" or data[s][i][c + "_bins"] == ""]
    print(f"\n== {label}: {len(insts)} instancias x 3 semillas, {len(bad)} invalidas/incompletas, LB total {sum(int(data[1][i]['lb']) for i in insts)}")
    for base in ("Fast", "Quality"):
        lim = base + "Lim"
        for what, suf in (("final", "bins"), ("antes de recombinar", "swo")):
            tot = {c: [sum(int(data[s][i][f"{c}_{suf}"]) for i in insts) for s in (1, 2, 3)] for c in (base, lim)}
            mean = {c: {i: st.mean(int(data[s][i][f"{c}_{suf}"]) for s in (1, 2, 3)) for i in insts} for c in (base, lim)}
            diff = [mean[lim][i] - mean[base][i] for i in insts]
            print(f"{base:8s} {what:20s} propia {st.mean(tot[base]):8.1f} ± {st.stdev(tot[base]):4.1f}  Lim {st.mean(tot[lim]):8.1f} ± {st.stdev(tot[lim]):4.1f}"
                  f"  Lim-propia {sum(diff):+6.1f}  Lim mejor/peor {sum(x < 0 for x in diff):3d}/{sum(x > 0 for x in diff):3d}  p={pval(diff):.3f}")
        t = {c: st.mean(float(data[s][i][f"{c}_time"]) for s in (1, 2, 3) for i in insts) for c in (base, lim)}
        print(f"{base:8s} tiempo medio: propia {t[base]:.1f} s, Lim {t[lim]:.1f} s")
