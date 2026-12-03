"""Curva calidad-tiempo de la configuracion A (plan v2, paso 4): A con --budget B contra el squeaky wheel solo (S_B,
-T 0.81*B, sin recombinacion) en las 240 originales (clases 1,4-8) y en las clases 2 y 3. Tres semillas.
Uso: python an_curve.py [carpeta de resultados]. Comparacion pareada por instancia sobre la media de las semillas."""
import csv, statistics as st, sys, os
from scipy.stats import wilcoxon

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")
BUD = [2, 4, 14, 40, 100]
# literatura sin rotacion (totales de bins): 1,4-8 y 2,3
LIT = {"curve_orig": {"Mahvash 2018": 7252, "BRKGA": 7258, "SD (Zhu 2012)": 7269, "LCGA": 7284},
       "curve_cls23": {"Mahvash 2018": 2514, "BRKGA": 2519, "GVND": 2527, "TS3": 2543}}


def load(prefix):
    d = {}
    for s in (1, 2, 3):
        with open(os.path.join(R, f"{prefix}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                d.setdefault(r["instance"], []).append(r)
    return d


def wil(x):
    nz = [v for v in x if v != 0]
    return wilcoxon(nz).pvalue if nz else float("nan")


for prefix in ("curve_orig", "curve_cls23"):
    d = load(prefix)
    cfgs = [f"A{b}" for b in BUD] + [f"S{b}" for b in BUD]
    inst, bad = [], 0
    for i, rows in sorted(d.items()):
        ok = len(rows) == 3 and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in cfgs)
        if ok: inst.append(i)
        else: bad += 1
    print(f"\n===== {prefix}: {len(inst)} instancias completas ({bad} descartadas), 3 semillas =====")
    lb = sum(int(d[i][0]["lb"]) for i in inst)
    m = {c: {k: [] for k in ("bins", "swo", "time")} for c in cfgs}
    seedtot = {c: [0, 0, 0] for c in cfgs}
    mimp = {c: 0 for c in cfgs}
    for i in inst:
        for c in cfgs:
            for k in ("bins", "swo", "time"):
                m[c][k].append(st.mean(float(r[f"{c}_{k}"]) for r in d[i]))
            for s, r in enumerate(d[i]):
                seedtot[c][s] += int(r[c + "_bins"])
                if c[0] == "A" and "improved 1" in r[c + "_milp"]: mimp[c] += 1
    print(f"cota inferior del solver (suma): {lb}")
    print(f"{'config':6s} {'bins media':>11s} {'sd':>5s} {'por semilla':>18s} {'swo':>9s} {'t medio':>8s} {'t max':>7s} {'MILP mejora':>12s}")
    for c in cfgs:
        tmax = max(float(r[c + "_time"]) for i in inst for r in d[i])
        sd = st.stdev(seedtot[c])
        print(f"{c:6s} {sum(m[c]['bins'])/1:11.1f} {sd:5.1f} {str(seedtot[c]):>18s} {sum(m[c]['swo']):9.1f} "
              f"{st.mean(m[c]['time']):8.2f} {tmax:7.1f} {mimp[c] if c[0]=='A' else '':>12}")
    print("\nA_B - S_B (recombinacion + harvest sobre el control a tiempo parecido):")
    for b in BUD:
        a, s_ = m[f"A{b}"], m[f"S{b}"]
        x = [p - q for p, q in zip(a["bins"], s_["bins"])]
        xs = [p - q for p, q in zip(a["swo"], s_["swo"])]
        print(f"  B={b:3d}: bins {sum(x):+7.1f} (mejor {sum(v<0 for v in x):3d}, peor {sum(v>0 for v in x):3d}, p={wil(x):.2g}); "
              f"antes de recombinar {sum(xs):+7.1f} (p={wil(xs):.2g}); tiempos A {st.mean(a['time']):.1f} s vs S {st.mean(s_['time']):.1f} s")
    print("\nA con presupuesto B vs el siguiente menor:")
    for b0, b1 in zip(BUD, BUD[1:]):
        x = [p - q for p, q in zip(m[f"A{b1}"]["bins"], m[f"A{b0}"]["bins"])]
        print(f"  A{b1} - A{b0}: {sum(x):+7.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g})")
    print("\nSWO solo, presupuesto vs el siguiente menor:")
    for b0, b1 in zip(BUD, BUD[1:]):
        x = [p - q for p, q in zip(m[f"S{b1}"]["bins"], m[f"S{b0}"]["bins"])]
        print(f"  S{b1} - S{b0}: {sum(x):+7.1f} (p={wil(x):.2g})")
    print("\nFrente a la literatura (otras maquinas, tiempos no comparables 1:1):")
    for k, v in LIT[prefix].items():
        print(f"  {k}: {v}  | " + "  ".join(f"A{b} {sum(m[f'A{b}']['bins'])-v:+.1f}" for b in BUD))
    # por clase
    print("\nPor clase (suma de medias de semillas):")
    classes = sorted({int(d[i][0]["class"]) for i in inst})
    print("  clase  " + "  ".join(f"A{b:>3d}" for b in BUD) + "   |  " + "  ".join(f"S{b:>3d}" for b in BUD))
    for c in classes:
        sel = [k for k, i in enumerate(inst) if int(d[i][0]["class"]) == c]
        print(f"  c{c}     " + "  ".join(f"{sum(m[f'A{b}']['bins'][k] for k in sel):5.1f}" for b in BUD) + "   |  " +
              "  ".join(f"{sum(m[f'S{b}']['bins'][k] for k in sel):5.1f}" for b in BUD))

# val_cur100: configuracion actual (regla propia, kappa 2) con B=100, semilla 1, frente a A100 de la semilla 1
p = os.path.join(R, "val_cur100_orig_s1.csv")
if os.path.exists(p):
    print("\n===== val_cur100_orig_s1 (semilla 1) frente a A100 de curve_orig_s1 =====")
    with open(p, newline="") as f: vc = {r["instance"]: r for r in csv.DictReader(f)}
    with open(os.path.join(R, "curve_orig_s1.csv"), newline="") as f: ca = {r["instance"]: r for r in csv.DictReader(f)}
    cols = [c[:-5] for c in next(iter(vc.values())).keys() if c.endswith("_bins")]
    print("configuraciones en el archivo:", cols)
    for c in cols:
        ids = [i for i in vc if i in ca and vc[i][c + "_valid"] == "True" and vc[i][c + "_bins"].isdigit() and ca[i]["A100_bins"].isdigit()]
        x = [int(ca[i]["A100_bins"]) - int(vc[i][c + "_bins"]) for i in ids]
        print(f"  {c}: {sum(int(vc[i][c+'_bins']) for i in ids)} bins (t {st.mean(float(vc[i][c+'_time']) for i in ids):.1f} s), "
              f"A100 {sum(int(ca[i]['A100_bins']) for i in ids)}; A100-{c} = {sum(x):+d} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g}), n={len(ids)}")
