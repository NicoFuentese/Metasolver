"""Rotaciones (6 orientaciones), plan v2, paso 4: A con --rot y --budget 4, 14 y 100 contra el squeaky wheel solo (-T 0.81*B, --rot), en las 240
originales (clases 1,4-8) y en las clases 2 y 3 (80), tres semillas. Referencias: Mahvash et al. (2018) Tabla 1 (CG, con CPU por celda) y BRKGA.
Uso: python an_rot2.py [carpeta]"""
import csv, os, statistics as st, sys, collections
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")
BUD = [4, 14, 100]
CFG = [f"A{b}" for b in BUD] + [f"S{b}" for b in BUD]


def mah_table():
    with open(os.path.join(HERE, "literature", "mahvash_table1.csv"), newline="") as f:
        return {(int(r["class"]), int(r["n"])): r for r in csv.DictReader(f)}


mah = mah_table()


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


res = {}
for prefix, label in (("rot_orig", "clases 1,4-8 (240)"), ("rot_cls23", "clases 2,3 (80)")):
    d = load(prefix)
    inst = [i for i, rows in sorted(d.items())
            if len(rows) == 3 and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in CFG)]
    print(f"\n===== {prefix}: {label}; {len(inst)}/{len(d)} instancias completas, 3 semillas =====")
    m = {c: {k: [] for k in ("bins", "swo", "time")} for c in CFG}
    seedtot = {c: [0, 0, 0] for c in CFG}
    mimp = {c: 0 for c in CFG}; unproven = {c: 0 for c in CFG}
    for i in inst:
        for c in CFG:
            for k in ("bins", "swo", "time"):
                m[c][k].append(st.mean(float(r[f"{c}_{k}"]) for r in d[i]))
            for s, r in enumerate(d[i]):
                seedtot[c][s] += int(r[c + "_bins"])
                if c[0] == "A":
                    if "improved 1" in r[c + "_milp"]: mimp[c] += 1
                    if "proven 0" in r[c + "_milp"]: unproven[c] += 1
    res[prefix] = (d, inst, m)
    print(f"{'config':6s} {'bins media':>10s} {'sd':>5s} {'por semilla':>18s} {'swo':>9s} {'t medio':>8s} {'t max':>6s} {'MILP mejora':>11s} {'sin prueba':>10s}")
    for c in CFG:
        tmax = max(float(r[c + "_time"]) for i in inst for r in d[i])
        print(f"{c:6s} {sum(m[c]['bins']):10.1f} {st.stdev(seedtot[c]):5.1f} {str(seedtot[c]):>18s} {sum(m[c]['swo']):9.1f} "
              f"{st.mean(m[c]['time']):8.2f} {tmax:6.1f} {mimp[c] if c[0]=='A' else '':>11} {unproven[c] if c[0]=='A' else '':>10}")
    print("A_B - S_B:")
    for b in BUD:
        x = [p - q for p, q in zip(m[f"A{b}"]["bins"], m[f"S{b}"]["bins"])]
        xs = [p - q for p, q in zip(m[f"A{b}"]["swo"], m[f"S{b}"]["swo"])]
        print(f"  B={b:3d}: {sum(x):+7.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g}); "
              f"antes de recombinar {sum(xs):+6.1f} (p={wil(xs):.2g}); t A {st.mean(m[f'A{b}']['time']):.1f} s vs S {st.mean(m[f'S{b}']['time']):.1f} s")
    print("A_B - A_(B anterior):")
    for b0, b1 in zip(BUD, BUD[1:]):
        x = [p - q for p, q in zip(m[f"A{b1}"]["bins"], m[f"A{b0}"]["bins"])]
        print(f"  A{b1}-A{b0}: {sum(x):+.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g})")

# frente a Mahvash CG, celda a celda (suma de las 10 instancias)
print("\n===== Frente a Mahvash et al. 2018 (CG, con rotacion), Tabla 1; BRKGA con rotacion =====")
for prefix, cls in (("rot_orig", (1, 4, 5, 6, 7, 8)), ("rot_cls23", (2, 3))):
    d, inst, m = res[prefix]
    cells = collections.defaultdict(lambda: collections.defaultdict(float))
    for k, i in enumerate(inst):
        c, n = int(d[i][0]["class"]), int(d[i][0]["n"])
        for cf in CFG:
            cells[(c, n)][cf] += m[cf]["bins"][k]
        cells[(c, n)]["t100"] += m["A100"]["time"][k] / 10
        cells[(c, n)]["t14"] += m["A14"]["time"][k] / 10
        cells[(c, n)]["t4"] += m["A4"]["time"][k] / 10
    cg = sum(10 * float(mah[k]["CG"]) for k in cells)
    br = sum(10 * float(mah[k]["BRKGA"]) for k in cells)
    print(f"\n{prefix}: Mahvash CG {cg:.0f}, BRKGA {br:.0f} (dudoso: c6,c7,c8 n=200 bajo la cota de Boschetti); ")
    for b in BUD:
        a = sum(cells[k][f"A{b}"] for k in cells)
        cnt = collections.Counter()
        for k in cells:
            dd = round(cells[k][f"A{b}"] - 10 * float(mah[k]["CG"]), 3)
            cnt["lower" if dd < -0.05 else ("higher" if dd > 0.05 else "equal")] += 1
        print(f"  A{b}: {a:.1f} -> vs CG {a-cg:+.1f}, vs BRKGA {a-br:+.1f}; celdas vs CG: lower {cnt['lower']}, equal {cnt['equal']}, higher {cnt['higher']}")
    print("  celda   n   CG(10x)  A4     A14    A100   | CPU CG(s)  t A4  t A14  t A100")
    for k in sorted(cells):
        print(f"  c{k[0]}  {k[1]:5d} {10*float(mah[k]['CG']):7.1f} {cells[k]['A4']:6.1f} {cells[k]['A14']:6.1f} {cells[k]['A100']:6.1f} |"
              f" {float(mah[k]['CPU']):8.1f} {cells[k]['t4']:6.1f} {cells[k]['t14']:6.1f} {cells[k]['t100']:6.1f}")
    # tiempo por tamano
    print("  por n (t medio por instancia): " + "; ".join(
        f"n={n}: CG {st.mean(float(mah[k]['CPU']) for k in cells if k[1]==n):.0f} s, A4 {st.mean(cells[k]['t4'] for k in cells if k[1]==n):.1f}, "
        f"A14 {st.mean(cells[k]['t14'] for k in cells if k[1]==n):.1f}, A100 {st.mean(cells[k]['t100'] for k in cells if k[1]==n):.1f}" for n in (50, 100, 150, 200)))

# 8 clases
print("\n===== 8 clases (suma de las dos particiones) =====")
tot = {b: sum(sum(res[p][2][f'A{b}']['bins']) for p in ("rot_orig", "rot_cls23")) for b in BUD}
tots = {b: sum(sum(res[p][2][f'S{b}']['bins']) for p in ("rot_orig", "rot_cls23")) for b in BUD}
for b in BUD:
    print(f"  A{b} {tot[b]:.1f} vs Mahvash CG 9013 ({tot[b]-9013:+.1f}), BRKGA 9009 ({tot[b]-9009:+.1f}); S{b} {tots[b]:.1f}")
