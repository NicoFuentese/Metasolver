"""Industriales (plan v2, paso 4): configuracion B (--budget 30, regla de Lim, apoyo por area >= 70 %, recombinacion por particion) en las 160 instancias
de Instance_CG, 3 semillas, contra LCGA (Elhedhli et al. 2019, Tablas A.1-A.4, promedio por celda de 5 instancias), y costo del criterio de apoyo
(ninguno, 50 %, 70 %, 85 %, completo). Uso: python an_ind_v2.py [carpeta]"""
import csv, os, statistics as st, sys, collections
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")


def wil(x):
    nz = [v for v in x if v != 0]
    return wilcoxon(nz).pvalue if nz else float("nan")


L = collections.defaultdict(list)
with open(os.path.join(HERE, "literature", "elhedhli_A.csv"), newline="") as fh:
    for r in csv.DictReader(fh):
        L[(int(r["class"]), int(r["n"]))].append(r)
lc = {k: st.mean(float(r["bins"]) for r in v) for k, v in L.items()}
lt = {k: st.mean(float(r["cpu"]) for r in v) for k, v in L.items()}
ls = {k: st.mean(float(r["support_avg"]) for r in v) for k, v in L.items()}
li = {k: st.mean(float(r["items_supported_pct"]) for r in v) for k, v in L.items()}


def load(prefix):
    d = {}
    for s in (1, 2, 3):
        with open(os.path.join(R, f"{prefix}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                d.setdefault(r["instance"], []).append(r)
    return d


def key(i):
    c, n, _ = i[1:].split("_")
    return int(c), int(n)


def cmpc(d):
    return "lower" if d < -0.05 else ("higher" if d > 0.05 else "equal")


# ---------- B frente a LCGA ----------
d = load("ind_B")
inst = [i for i, rows in sorted(d.items()) if len(rows) == 3 and all(r["B_valid"] == "True" and r["B_bins"].isdigit() for r in rows)]
print(f"===== ind_B: {len(inst)}/{len(d)} instancias completas, 3 semillas; validador con apoyo >= 70% por caja =====")
cells = collections.defaultdict(list)
for i in inst: cells[key(i)].append(i)
seedtot = [sum(int(d[i][s]["B_bins"]) for i in inst) for s in range(3)]
mean = {i: st.mean(int(r["B_bins"]) for r in d[i]) for i in inst}
tm = {i: st.mean(float(r["B_time"]) for r in d[i]) for i in inst}
mimp = sum("improved 1" in r["B_milp"] for i in inst for r in d[i])
print(f"B por semilla {seedtot} (media {st.mean(seedtot):.1f}, sd {st.stdev(seedtot):.1f}); MILP mejora {mimp} de {3*len(inst)} corridas; t medio {st.mean(tm.values()):.1f} s")
print(f"cota inferior del solver (suma): {sum(int(d[i][0]['lb']) for i in inst)}")
print("celda        B(media 5 inst)  LCGA   dif    t B(s)  t LCGA(s)")
tot = collections.defaultdict(float); cnt = {g: collections.Counter() for g in ("big", "small", "all")}
for k in sorted(cells):
    ii = cells[k]
    b = sum(mean[i] for i in ii) / len(ii)
    print(f"c{k[0]} n={k[1]:5d}   {b:8.2f}      {lc[k]:5.2f}  {b-lc[k]:+5.2f}  {st.mean(tm[i] for i in ii):6.1f}  {lt[k]:8.1f}")
    for g, ok in (("big", k[1] >= 500), ("small", k[1] < 500), ("all", True)):
        if ok:
            tot[g + "B"] += b * 5; tot[g + "L"] += lc[k] * 5
            cnt[g][cmpc(b - lc[k])] += 1
    if k[1] >= 500:
        tot["tB"] += st.mean(tm[i] for i in ii); tot["tL"] += lt[k]; tot["nb"] += 1
        tot["sL"] += ls[k]; tot["iL"] += li[k]
for g, label in (("big", "n >= 500 (16 celdas)"), ("small", "n < 500 (16 celdas)"), ("all", "32 celdas")):
    B, Lc = tot[g + "B"], tot[g + "L"]
    print(f"{label}: B {B:.1f} vs LCGA {Lc:.1f} ({B-Lc:+.1f}, {100*(B/Lc-1):+.1f}%); celdas lower {cnt[g]['lower']}, equal {cnt[g]['equal']}, higher {cnt[g]['higher']}")
print(f"tiempo medio n>=500: B {tot['tB']/tot['nb']:.1f} s vs LCGA {tot['tL']/tot['nb']:.0f} s; soporte medio LCGA {tot['sL']/tot['nb']:.1f} %, cajas >= 70 % LCGA {tot['iL']/tot['nb']:.1f} %")
for name, sel in (("n>=500", lambda i: key(i)[1] >= 500), ("n<500", lambda i: key(i)[1] < 500)):
    ii = [i for i in inst if sel(i)]
    print(f"B {name}: {sum(mean[i] for i in ii):.1f} en {len(ii)} instancias; por semilla {[sum(int(d[i][s]['B_bins']) for i in ii) for s in range(3)]}; t medio {st.mean(tm[i] for i in ii):.1f} s")
print("Por clase y n (B, media de 5 inst. x 5 = suma; LCGA igual):")
for n in (50, 100, 150, 200, 500, 1000, 1500, 2000):
    print(f"  n={n:5d}: " + "  ".join(f"c{c}: {sum(mean[i] for i in cells[(c,n)]):5.1f}/{5*lc[(c,n)]:5.1f}" for c in (1, 2, 3, 4) if (c, n) in cells))

# ---------- costo del apoyo ----------
print("\n===== ind_support: criterio de apoyo con B=30 (construccion SWO+harvest+particion), 3 semillas =====")
ds = load("ind_support")
cfg = ["None", "A50", "A70", "A85", "Full"]
ok = [i for i, rows in sorted(ds.items()) if len(rows) == 3 and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in cfg)]
print(f"{len(ok)}/{len(ds)} instancias completas")
m = {c: {i: st.mean(int(r[c + "_bins"]) for r in ds[i]) for i in ok} for c in cfg}
mt = {c: st.mean(float(r[c + "_time"]) for i in ok for r in ds[i]) for c in cfg}
mi = {c: sum("improved 1" in r[c + "_milp"] for i in ok for r in ds[i]) for c in cfg}
big = [i for i in ok if key(i)[1] >= 500]; small = [i for i in ok if key(i)[1] < 500]
print(f"{'criterio':8s} {'bins(todas)':>12s} {'por semilla':>20s} {'n>=500':>8s} {'n<500':>7s} {'t medio':>8s} {'MILP mejora':>11s}")
for c in cfg:
    sl = [sum(int(ds[i][s][c + "_bins"]) for i in ok) for s in range(3)]
    print(f"{c:8s} {sum(m[c].values()):12.1f} {str(sl):>20s} {sum(m[c][i] for i in big):8.1f} {sum(m[c][i] for i in small):7.1f} {mt[c]:8.1f} {mi[c]:11d}")
print("frente a A70 (la configuracion B):")
for c in cfg:
    if c == "A70": continue
    x = [m[c][i] - m["A70"][i] for i in ok]
    print(f"  {c} - A70: {sum(x):+.1f} ({100*sum(x)/sum(m['A70'].values()):+.1f}%) mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={wil(x):.2g}")
lcg = sum(lc[key(i)] for i in big)
print(f"LCGA n>=500 (suma de promedios por celda x 5): {sum(lc[k]*5 for k in cells if k[1]>=500):.1f}")
for c in cfg:
    ccells = collections.defaultdict(list)
    for i in big: ccells[key(i)].append(m[c][i])
    cnt2 = collections.Counter(cmpc(st.mean(v) - lc[k]) for k, v in ccells.items())
    print(f"  {c}: n>=500 celdas vs LCGA lower {cnt2['lower']}, equal {cnt2['equal']}, higher {cnt2['higher']}")
