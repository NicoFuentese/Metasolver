"""Campanas complementarias (v3), corridas en el PC de los experimentos con el ejecutable congelado del plan v2:
  1. ind_single_s{1,2,3}: una sola construccion BSG secuencial (mas la recombinacion de su pool) frente a la configuracion B de la campana ind_B (plan v2,
     misma maquina y semillas) en las 160 instancias de Instance_CG; tambien frente a LCGA (Elhedhli et al. 2019, Tablas A.1-A.4).
  2. rule_cls23_s{1,2}, rule_dev23_s{1,2}, rule_dev_s{1,2}: regla de actualizacion de Lim (BalLim) frente a la multiplicativa anterior (Bal), con los
     parametros del Balanced anterior, en las clases 2 y 3 originales (80), en el conjunto de desarrollo de las clases 2 y 3 (80 generadas) y en el de
     las clases 1 y 4-8 (240 generadas).
  3. serial_s1: A14, A100 y S100 con un solo proceso, frente a las mismas corridas con 4 procesos de la campana curve_orig (plan v2, semilla 1).
Uso: python an_v3.py [carpeta v3] [carpeta v2]   (por defecto: $BPP_V3 o results/bpp/campaigns/v3, y results/bpp/campaigns/v2)"""
import collections
import csv
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
V3 = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BPP_V3", os.path.join(REPO, "results", "bpp", "campaigns", "v3"))
V2 = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "results", "bpp", "campaigns", "v2")

LC = collections.defaultdict(list)
with open(os.path.join(HERE, "literature", "elhedhli_A.csv"), newline="") as fh:
    for r in csv.DictReader(fh):
        LC[(int(r["class"]), int(r["n"]))].append(float(r["bins"]))
LC = {k: st.mean(v) for k, v in LC.items()}


def seeds(folder, name, ss):
    out = []
    for s in ss:
        p = os.path.join(folder, "%s_s%d.csv" % (name, s))
        if not os.path.exists(p):
            continue
        d, e = C.load(p)
        out.append((s, d, e))
    return out


def inst_common(runs, cfgs):
    ok = None
    for _, d, _ in runs:
        k = {i for i, v in d.items() if all(c in v for c in cfgs)}
        ok = k if ok is None else ok & k
    return sorted(ok or [])


def mean_bins(runs, cfg, insts):
    return {i: float(np.mean([d[i][cfg]["bins"] for _, d, _ in runs])) for i in insts}


def per_seed(runs, cfg, insts):
    return [sum(d[i][cfg]["bins"] for i in insts) for _, d, _ in runs]


def mean_time(runs, cfg, insts):
    return float(np.mean([d[i][cfg]["time"] for _, d, _ in runs for i in insts]))


def n_invalid(runs, cfg, insts):
    return sum(1 for _, d, _ in runs for i in insts if not d[i][cfg]["valid"])


def paired(ma, mb, insts):
    """ma - mb sobre medias por instancia: dif total, (ma mejor, ma peor), p de Wilcoxon."""
    a = [ma[i] for i in insts]; b = [mb[i] for i in insts]
    return (sum(a) - sum(b), (sum(x < y - 1e-9 for x, y in zip(a, b)), sum(x > y + 1e-9 for x, y in zip(a, b))), C.wp(a, b))


def show_pair(label, ma, mb, insts):
    dif, (bet, wor), p = paired(ma, mb, insts)
    print("    %-38s %+7.1f bins   mejor/peor %d/%d   p=%.3g" % (label, dif, bet, wor, p))


# ------------------------------------------------------------------ 1. control industrial de una construccion
print("=" * 100)
print("1. Control industrial: una sola construccion (Single) frente a la configuracion B (ind_B, plan v2); LCGA = promedios de las Tablas A.1-A.4")
sing = seeds(V3, "ind_single", (1, 2, 3))
base = seeds(V2, "ind_B", (1, 2, 3))
if sing and base:
    ns, nb = len(sing), len(base)
    # misma cantidad de semillas en ambos brazos: las de Single disponibles
    base = [b for b in base if b[0] in [s for s, _, _ in sing]]
    ins = sorted(set(inst_common(sing, ["Single"])) & set(inst_common(base, ["B"])))
    print("   semillas de Single: %s; instancias comunes: %d de 160; invalidas Single %d, B %d" % (
        [s for s, _, _ in sing], len(ins), n_invalid(sing, "Single", ins), n_invalid(base, "B", ins)))
    for _, d, e in sing:
        if e: print("   ERROR en", e)
    mS, mB = mean_bins(sing, "Single", ins), mean_bins(base, "B", ins)
    big = [i for i in ins if int(i.split("_")[1]) >= 500]
    small = [i for i in ins if int(i.split("_")[1]) < 500]
    print("   %-14s %10s %10s %14s %14s" % ("", "n>=500", "n<500", "todas", "t medio (s)"))
    for lab, runs, cfg, m in (("B", base, "B", mB), ("Single", sing, "Single", mS)):
        print("   %-14s %10.1f %10.1f %14.1f %14.1f   por semilla (todas) %s" % (
            lab, sum(m[i] for i in big), sum(m[i] for i in small), sum(m[i] for i in ins), mean_time(runs, cfg, ins), per_seed(runs, cfg, ins)))
    print("   Single - B:")
    show_pair("n>=500 (%d instancias)" % len(big), mS, mB, big)
    show_pair("n<500 (%d instancias)" % len(small), mS, mB, small)
    show_pair("todas (%d instancias)" % len(ins), mS, mB, ins)
    # frente a LCGA por celda (media de las instancias de cada celda)
    cells = collections.defaultdict(list)
    for i in ins:
        c, n, _ = i[1:].split("_"); cells[(int(c), int(n))].append(i)
    for lab, m in (("B", mB), ("Single", mS)):
        for g, sel in (("n>=500", lambda k: k[1] >= 500), ("n<500", lambda k: k[1] < 500)):
            ks = [k for k in cells if sel(k) and len(cells[k]) == 5]
            tot = sum(5 * st.mean(m[i] for i in cells[k]) for k in ks) / 5
            lc = sum(LC[k] for k in ks)
            cnt = collections.Counter("lower" if st.mean(m[i] for i in cells[k]) - LC[k] < -0.05 else ("higher" if st.mean(m[i] for i in cells[k]) - LC[k] > 0.05 else "equal") for k in ks)
            print("   %-7s %-7s: %.1f vs LCGA %.1f (%+.1f%%); celdas lower/equal/higher %d/%d/%d (%d celdas)" % (
                lab, g, 5 * tot, 5 * lc, 100 * (tot / lc - 1), cnt["lower"], cnt["equal"], cnt["higher"], len(ks)))
    # tabla del articulo: contribucion del bucle en las instancias industriales (escritos/bpp/tables/v3_ind_comp.tex)
    lc_big = sum(5 * LC[k] for k in LC if k[1] >= 500); lc_small = sum(5 * LC[k] for k in LC if k[1] < 500)
    def sd_all(runs, cfg): return float(np.std(per_seed(runs, cfg, ins), ddof=1))
    dif, (bet, wor), p = paired(mB, mS, ins)
    def fp(x): return ("$%.1f\\cdot 10^{%d}$" % (x / 10 ** int(np.floor(np.log10(x))), int(np.floor(np.log10(x))))) if x < 0.001 else ("%.2g" % x)
    rows = ["Construction (parameters of \\cfgB{}) & %.1f & %.1f & $%.1f\\pm %.1f$ & %.1f & & &\\\\" % (
                sum(mS[i] for i in big), sum(mS[i] for i in small), sum(mS[i] for i in ins), sd_all(sing, "Single"), mean_time(sing, "Single", ins)),
            "+ squeaky wheel loop (= \\cfgB{}) & %.1f & %.1f & $%.1f\\pm %.1f$ & %.1f & $%+.1f$ & %d/%d & %s\\\\" % (
                sum(mB[i] for i in big), sum(mB[i] for i in small), sum(mB[i] for i in ins), sd_all(base, "B"), mean_time(base, "B", ins),
                dif, bet, wor, fp(p)),
            "\\midrule",
            "LCGA \\citep{Elhedhli2019} & %.1f & %.1f & %.1f & & & &\\\\" % (lc_big, lc_small, lc_big + lc_small)]
    tex = ("% Generado por tools/analysis/an_v3.py; no editar a mano.\n\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\n"
           "Configuration & $n\\ge 500$ & $n<500$ & All & Time (s) & Diff. & Better/worse & $p$\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
    with open(os.path.join(REPO, "escritos", "bpp", "tables", "v3_ind_comp.tex"), "w") as fh:
        fh.write(tex)
    # MILP: cuantas corridas de Single mejoran con la recombinacion
    imp = sum(1 for _, d, _ in sing for i in ins if d[i]["Single"]["swo"] > d[i]["Single"]["bins"])
    print("   la recombinacion mejora %d de %d corridas de Single" % (imp, len(sing) * len(ins)))
else:
    print("   (faltan datos)")

# ------------------------------------------------------------------ 2. reglas de actualizacion
print("=" * 100)
print("2. Regla de Lim (BalLim) frente a la multiplicativa (Bal), Balanced anterior (T=20, tau=0.005, K=10, theta=0.95, MILP 60 s)")
sets = {}
for name, lab in (("rule_cls23", "clases 2 y 3 originales (80)"), ("rule_dev23", "desarrollo, clases 2 y 3 (80)"), ("rule_dev", "desarrollo, clases 1 y 4-8 (240)")):
    runs = seeds(V3, name, (1, 2))
    if not runs:
        print("   %s: sin datos" % lab); continue
    ins = inst_common(runs, ["Bal", "BalLim"])
    sets[name] = (runs, ins)
    mO, mL = mean_bins(runs, "Bal", ins), mean_bins(runs, "BalLim", ins)
    print("   %s: semillas %s, %d instancias, invalidas %d/%d" % (lab, [s for s, _, _ in runs], len(ins), n_invalid(runs, "Bal", ins), n_invalid(runs, "BalLim", ins)))
    print("     Bal    por semilla %s  media %.1f   t medio %.1f s" % (per_seed(runs, "Bal", ins), np.mean(per_seed(runs, "Bal", ins)), mean_time(runs, "Bal", ins)))
    print("     BalLim por semilla %s  media %.1f   t medio %.1f s" % (per_seed(runs, "BalLim", ins), np.mean(per_seed(runs, "BalLim", ins)), mean_time(runs, "BalLim", ins)))
    show_pair("BalLim - Bal (medias por instancia)", mL, mO, ins)
    for s, d, _ in runs:
        a = [d[i]["BalLim"]["bins"] for i in ins]; b = [d[i]["Bal"]["bins"] for i in ins]
        print("     semilla %d: BalLim - Bal %+d, mejor/peor %d/%d, p=%.3g" % (
            s, sum(a) - sum(b), sum(x < y for x, y in zip(a, b)), sum(x > y for x, y in zip(a, b)), C.wp(a, b)))
if "rule_dev" in sets and "rule_dev23" in sets:
    (r1, i1), (r2, i2) = sets["rule_dev"], sets["rule_dev23"]
    mO = {**mean_bins(r1, "Bal", i1), **{("23_" + k): v for k, v in mean_bins(r2, "Bal", i2).items()}}
    mL = {**mean_bins(r1, "BalLim", i1), **{("23_" + k): v for k, v in mean_bins(r2, "BalLim", i2).items()}}
    ins = sorted(mO)
    print("   desarrollo, las 8 clases (%d instancias):" % len(ins))
    show_pair("BalLim - Bal (medias por instancia)", mL, mO, ins)

# ------------------------------------------------------------------ 3. tiempos seriales
print("=" * 100)
print("3. Tiempos: un solo proceso (serial_s1) frente a 4 procesos (curve_orig_s1, plan v2), semilla 1, instancia 1 de cada clase y tamano")
ser = seeds(V3, "serial", (1,))
par = seeds(V2, "curve_orig", (1,))
if ser and par:
    ins = sorted(set(inst_common(ser, ["A14", "A100", "S100"])) & set(inst_common(par, ["A14", "A100", "S100"])))
    print("   %d instancias, invalidas (1 proceso) %d" % (len(ins), sum(n_invalid(ser, c, ins) for c in ("A14", "A100", "S100"))))
    _, ds, _ = ser[0]; _, dp, _ = par[0]
    print("   %-5s %10s %10s %10s %12s %14s %12s" % ("cfg", "bins 1p", "bins 4p", "dif", "t medio 1p", "t medio 4p", "razon 4p/1p"))
    for c in ("A14", "A100", "S100"):
        t1 = np.mean([ds[i][c]["time"] for i in ins]); t4 = np.mean([dp[i][c]["time"] for i in ins])
        b1 = sum(ds[i][c]["bins"] for i in ins); b4 = sum(dp[i][c]["bins"] for i in ins)
        rat = [dp[i][c]["time"] / ds[i][c]["time"] for i in ins]
        print("   %-5s %10d %10d %+10d %12.2f %14.2f %12.3f   (mediana por instancia %.3f)" % (c, b1, b4, b1 - b4, t1, t4, t4 / t1, float(np.median(rat))))
else:
    print("   (faltan datos)")
