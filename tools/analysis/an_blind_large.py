"""Conjunto ciego (128 instancias, n=50-200) y conjunto de instancias grandes (36, n=500 y 1000), plan v2, paso 4: A con --budget 4, 14 y 100
contra el squeaky wheel solo (-T 0.81*B), tres semillas. Uso: python an_blind_large.py [carpeta]"""
import csv, os, re, statistics as st, sys, collections
from scipy.stats import wilcoxon

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")
BUD = [4, 14, 100]
CFG = [f"A{b}" for b in BUD] + [f"S{b}" for b in BUD]


def wil(x):
    nz = [v for v in x if v != 0]
    return wilcoxon(nz).pvalue if nz else float("nan")


def load(prefix):
    d = {}
    for s in (1, 2, 3):
        with open(os.path.join(R, f"{prefix}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                d.setdefault(r["instance"], []).append(r)
    return d


def key(name):
    m = re.search(r"c(\d+)_(\d+)", name)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


for prefix, label in (("blind", "conjunto ciego"), ("large", "instancias grandes")):
    d = load(prefix)
    inst = [i for i, rows in sorted(d.items())
            if len(rows) == 3 and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in CFG)]
    print(f"\n===== {prefix}: {label}; {len(inst)}/{len(d)} instancias completas, 3 semillas =====")
    lb = sum(int(d[i][0]["lb"]) for i in inst)
    m = {c: {k: [] for k in ("bins", "swo", "time")} for c in CFG}
    seedtot = {c: [0, 0, 0] for c in CFG}
    mimp = {c: 0 for c in CFG}; unproven = {c: 0 for c in CFG}; lpproof = {c: 0 for c in CFG}; atlb = {c: 0 for c in CFG}
    for i in inst:
        for c in CFG:
            for k in ("bins", "swo", "time"):
                m[c][k].append(st.mean(float(r[f"{c}_{k}"]) for r in d[i]))
            for s, r in enumerate(d[i]):
                seedtot[c][s] += int(r[c + "_bins"])
                if c[0] == "A":
                    t = r[c + "_milp"]
                    if "improved 1" in t: mimp[c] += 1
                    if "proven 0" in t: unproven[c] += 1
                    if "lp_proof 1" in t: lpproof[c] += 1
                    if "at the lower bound" in t: atlb[c] += 1
    print(f"cota inferior (suma): {lb}")
    print(f"{'config':6s} {'bins media':>10s} {'sd':>5s} {'por semilla':>18s} {'swo':>9s} {'t medio':>8s} {'t max':>6s} {'MILP mejora':>11s} {'sin prueba':>10s} {'LP prueba':>9s}")
    for c in CFG:
        tmax = max(float(r[c + "_time"]) for i in inst for r in d[i])
        print(f"{c:6s} {sum(m[c]['bins']):10.1f} {st.stdev(seedtot[c]):5.1f} {str(seedtot[c]):>18s} {sum(m[c]['swo']):9.1f} "
              f"{st.mean(m[c]['time']):8.2f} {tmax:6.1f} {mimp[c] if c[0]=='A' else '':>11} {unproven[c] if c[0]=='A' else '':>10} {lpproof[c] if c[0]=='A' else '':>9}")
    print("A_B - S_B:")
    for b in BUD:
        x = [p - q for p, q in zip(m[f"A{b}"]["bins"], m[f"S{b}"]["bins"])]
        xs = [p - q for p, q in zip(m[f"A{b}"]["swo"], m[f"S{b}"]["swo"])]
        print(f"  B={b:3d}: {sum(x):+7.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g}); "
              f"antes de recombinar {sum(xs):+6.1f} (p={wil(xs):.2g}); t A {st.mean(m[f'A{b}']['time']):.1f} s vs S {st.mean(m[f'S{b}']['time']):.1f} s")
    print("A_B - A_(B anterior)  |  S_B - S_(B anterior):")
    for b0, b1 in zip(BUD, BUD[1:]):
        x = [p - q for p, q in zip(m[f"A{b1}"]["bins"], m[f"A{b0}"]["bins"])]
        y = [p - q for p, q in zip(m[f"S{b1}"]["bins"], m[f"S{b0}"]["bins"])]
        print(f"  {b1} vs {b0}: A {sum(x):+.1f} (p={wil(x):.2g})  |  S {sum(y):+.1f} (p={wil(y):.2g})")
    # por clase y por tamano
    for what, kf in (("clase", lambda i: key(i)[0]), ("n", lambda i: key(i)[1])):
        groups = sorted({kf(i) for i in inst})
        if len(groups) < 2: continue
        print(f"Por {what} (suma de medias de semillas): " + "  ".join(f"A{b}" for b in BUD) + "  |  " + "  ".join(f"S{b}" for b in BUD) + "  | LB")
        for g in groups:
            sel = [k for k, i in enumerate(inst) if kf(i) == g]
            print(f"  {what}={g}: " + "  ".join(f"{sum(m[f'A{b}']['bins'][k] for k in sel):7.1f}" for b in BUD) + "  |  " +
                  "  ".join(f"{sum(m[f'S{b}']['bins'][k] for k in sel):7.1f}" for b in BUD) + f"  | {sum(int(d[inst[k]][0]['lb']) for k in sel)}")
