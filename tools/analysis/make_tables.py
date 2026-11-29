"""Genera las tablas numericas del paper (entornos `tabular` de LaTeX) a partir de los CSV de las campanas.

Uso:  python tools/analysis/make_tables.py [carpeta_salida]        (por defecto escritos/bpp/tables)
      python tools/analysis/make_tables.py --list                  (tablas disponibles)
      python tools/analysis/make_tables.py main rot                (solo algunas)

Cada tabla se escribe en `tab_<nombre>.tex` y el paper la incluye con \\input dentro de su entorno `table` (con el pie de tabla y la etiqueta).
Los CSV se buscan como en el resto del analisis (BPP_RESULTS, por defecto results/bpp/campaigns). Las cifras de la literatura salen de
`problems/clp/benchs/MPV/literature_goncalves2013.csv` y de `tools/analysis/literature/*.csv`; los pocos valores que no estan en archivos
(totales de Zhu et al. 2012 y de Elhedhli et al. 2019, tiempos y valoraciones PassMark) estan declarados abajo con su fuente."""
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F403

CLS_MAIN = (1, 4, 5, 6, 7, 8)
SEEDS = (1, 2, 3)

# Valores de la literatura que no estan en los CSV (fuente entre parentesis)
ZHU_SD_TOTAL, ZHU_SD_TIME = 7269, "30 s"                        # Zhu et al. (2012), Tabla de resultados, 30 s de CPU por instancia
LCGA_TOTAL, LCGA_TIME = 7284, 3.17                              # Elhedhli et al. (2019), Tabla 7, 3.17 s por instancia
PASSMARK = {"ours": 3741, "brkga": 1215, "lcga": 1649}          # PassMark, rendimiento de un hilo (cpubenchmark.net, 2026-11-24)


def tex_num(x, d=1):
    return ("%." + str(d) + "f") % x


def pm(vals, d=1):
    return "$%s\\pm %s$" % (tex_num(np.mean(vals), d), tex_num(sd(vals), d))


def read_csv_skip(path):
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.reader(l for l in fh if not l.startswith("#"))
        hdr = next(rd)
        return [dict(zip(hdr, r)) for r in rd]


def gon():
    rows = read_csv_skip(os.path.join(REPO, "problems", "clp", "benchs", "MPV", "literature_goncalves2013.csv"))
    return {(int(r["class"]), int(r["n"])): r for r in rows}


def mahvash2():
    rows = read_csv_skip(os.path.join(LIT, "mahvash_table2.csv"))
    return {(int(r["class"]), int(r["n"])): r for r in rows}


def mahvash1():
    rows = read_csv_skip(os.path.join(LIT, "mahvash_table1.csv"))
    return {(int(r["class"]), int(r["n"])): r for r in rows}


def lit_total(table, key, classes):
    return 10 * sum(float(r[key]) for (c, n), r in table.items() if c in classes)


def mean_time(cp, cfg, insts):
    return tmean(cp, cfg, insts)


def tm(cp, cfg, insts):
    """'6.7 s (34 s)': tiempo medio por instancia y, entre parentesis, el maximo"""
    m = tmean(cp, cfg, insts)
    return "%s s (%d s)" % (tex_num(m[0]), round(m[3]))


def full(cp):
    """instancias comunes a las semillas de una campana"""
    return common([cp], [[c for c in cp[0][0][next(iter(cp[0][0]))].keys() if c != "lb"]])


# ---------------------------------------------------------------------------------------------------------------------------------------
def tab_main():
    """Tabla e-main: totales en las 240 originales (clases 1,4-8), orientacion fija, frente a la literatura."""
    orig, qual = camp(R11, "orig"), camp(R11, "quality")
    I = common([orig, qual], [["Fast", "Balanced"], ["Quality"]])
    g, m2 = gon(), mahvash2()
    brkga_t200 = np.mean([float(r["BRKGA_T200"]) for (c, n), r in g.items() if c in CLS_MAIN])
    brkga_best = np.mean([float(r["BRKGA_aT"]) for (c, n), r in g.items() if c in CLS_MAIN])
    sc_b, sc_l = PASSMARK["brkga"] / PASSMARK["ours"], PASSMARK["lcga"] / PASSMARK["ours"]
    L = [r"\begin{tabular}{@{}lrlll@{}}", r"\toprule",
         r"Method & Bins & Time per instance & Scaled to our machine & Machine\\", r"\midrule"]
    for lab, cp, cf in (("\\cfgfast{} (ours)", orig, "Fast"), ("\\cfgbal{} (ours)", orig, "Balanced"), ("\\cfgqual{} (ours)", qual, "Quality")):
        L.append("%s & %s & %s & --- & i5-14400\\\\" % (lab, pm(tots(cp, cf, I)), tm(cp, cf, I)))
    L.append(r"\midrule")
    L.append("\\citet{Mahvash2018} & %d & not reported & --- & Intel 2.2 GHz\\\\" % round(lit_total(m2, "CG", CLS_MAIN)))
    L.append("\\citet{Goncalves2013}, BRKGA & %d & %s s (best at %s s) & %s s (%s s)$^\\ast$ & i7-2630QM 2 GHz\\\\" % (
        round(lit_total(g, "BRKGA_aNB", CLS_MAIN)), tex_num(brkga_t200), tex_num(brkga_best), tex_num(brkga_t200 * sc_b), tex_num(brkga_best * sc_b)))
    L.append("\\citet{Zhu2012SD} & %d & %s & --- & not recorded\\\\" % (ZHU_SD_TOTAL, ZHU_SD_TIME))
    L.append("\\citet{Elhedhli2019}, LCGA & %d & %s s & %s s & i7-5500U 2.4 GHz\\\\" % (LCGA_TOTAL, tex_num(LCGA_TIME, 2), tex_num(LCGA_TIME * sc_l)))
    L += [r"\bottomrule", r"\end{tabular}"]
    return L


def tab_rot():
    """Tabla e-rot: rotacion (6 orientaciones), clases 1,4-8 y 2,3, con controles de squeaky wheel a igual tiempo."""
    ro, rc = camp(R22, "rot_orig"), camp(R22, "rot_cls23")
    co, cc = camp(R22, "rotctl"), camp(R22, "rotctl23")
    m1 = mahvash1()
    cf = ["Fast", "Balanced", "Quality"]
    I1 = common([ro, co], [cf, ["F4rot", "SwoT8rot", "SwoT27rot", "SwoT100rot"]])
    I2 = common([rc, cc], [cf, ["F4rot", "SwoT12rot", "SwoT36rot", "SwoT120rot"]])

    def cell(cp, cfg, I, d=1):
        t = tots(cp, cfg, I)
        return "%s (%s s)" % (pm(t), tex_num(tmean(cp, cfg, I)[0])), np.mean(t)

    def row(label, c1, c2):
        a, ma = cell(*c1)
        b, mb = cell(*c2)
        return "%s & %s & %s & %s\\\\" % (label, a, b, tex_num(ma + mb))

    L = [r"\begin{tabular}{@{}lrrr@{}}", r"\toprule", r"Method & Classes 1, 4--8 (240) & Classes 2, 3 (80) & All classes (320)\\", r"\midrule"]
    for lab, k1, k2, cfn in (("as \\cfgfast{}", "SwoT8rot", "SwoT12rot", "Fast"), ("as \\cfgbal{}", "SwoT27rot", "SwoT36rot", "Balanced"),
                             ("as \\cfgqual{}", "SwoT100rot", "SwoT120rot", "Quality")):
        L.append(row("Squeaky wheel alone, " + lab, (co, k1, I1), (cc, k2, I2)))
    L.append(r"\midrule")
    L.append(row("\\cfgfast{}", (ro, "Fast", I1), (rc, "Fast", I2)))
    L.append(row("\\cfgbal{}", (ro, "Balanced", I1), (rc, "Balanced", I2)))
    L.append(row("$T=33$, $T_{\\mathrm{milp}}=60$, no harvest", (co, "F4rot", I1), (cc, "F4rot", I2)))
    L.append(row("\\cfgqual{}", (ro, "Quality", I1), (rc, "Quality", I2)))
    L.append(r"\midrule")
    cg1, cg2 = lit_total(m1, "CG", CLS_MAIN), lit_total(m1, "CG", (2, 3))
    br1, br2 = lit_total(m1, "BRKGA", CLS_MAIN), lit_total(m1, "BRKGA", (2, 3))
    L.append("\\citet{Mahvash2018} & %d & %d & %d\\\\" % (round(cg1), round(cg2), round(cg1 + cg2)))
    L.append("BRKGA, \\citet{Goncalves2013} & %d (not reliable) & %d & %d\\\\" % (round(br1), round(br2), round(br1 + br2)))
    L += [r"\bottomrule", r"\end{tabular}"]
    return L


def fmt_p(p):
    """p-valor con una cifra significativa, sin notacion cientifica (0.0005, 0.00002)"""
    return np.format_float_positional(float("%.1g" % p), trim="-")


def tab_milp():
    """Tabla e-milp: bins del squeaky wheel solo frente al squeaky wheel con recombinacion, a tiempo parecido."""
    orig, qual, ctl = camp(R11, "orig"), camp(R11, "quality"), camp(R22, "ctl")
    bl = camp(R11, "blind2rep")
    Io = common([orig, qual, ctl], [["Fast", "Balanced"], ["Quality"], ["SwoT7", "SwoT26", "SwoT111"]])
    Ib = common([bl], [["Fast", "Balanced", "SwoT26"]])
    rows = [(r"Blind set (%d), \cfgbal{}" % len(Ib), bl, "SwoT26", bl, "Balanced", Ib),
            (r"Blind set (%d), \cfgfast{}" % len(Ib), bl, "SwoT26", bl, "Fast", Ib),
            (r"Original instances (%d), \cfgfast{}" % len(Io), ctl, "SwoT7", orig, "Fast", Io),
            (r"Original instances (%d), \cfgbal{}" % len(Io), ctl, "SwoT26", orig, "Balanced", Io),
            (r"Original instances (%d), \cfgqual{}" % len(Io), ctl, "SwoT111", qual, "Quality", Io)]
    L = [r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule", r"Sample & Alone & With recomb. & Diff. & $p$\\", r"\midrule"]
    for lab, ca, fa, cb, fb, I in rows:
        a, b = np.mean(tots(ca, fa, I)), np.mean(tots(cb, fb, I))
        ma = [np.mean([d[i][fa]["bins"] for d, _ in ca]) for i in I]
        mb = [np.mean([d[i][fb]["bins"] for d, _ in cb]) for i in I]
        L.append("%s & %s & %s & $%s%s$ & %s\\\\" % (lab, tex_num(a), tex_num(b), "-" if b < a else "+", tex_num(abs(b - a)), fmt_p(wp(mb, ma))))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_ind():
    """Tabla e-ind: industrial, n>=500, bins medios por celda, construccion sola frente a LCGA."""
    big = camp(IND, "ind_large")
    I = common([big], [["C2"]])
    cells = {}
    for i in I:
        c, n, k = i[1:].split("_")
        cells.setdefault((int(c), int(n)), []).append(i)
    lc = collections.defaultdict(list)
    for r in read_csv_skip(os.path.join(LIT, "elhedhli_A.csv")):
        lc[(int(r["class"]), int(r["n"]))].append(float(r["bins"]))
    ns = (500, 1000, 1500, 2000)
    mine = {k: np.mean(tots(big, "C2", ii)) / len(ii) for k, ii in cells.items()}
    lit = {k: np.mean(v) for k, v in lc.items()}

    def litfmt(x):
        return str(int(round(x))) if abs(x - round(x)) < 1e-9 else tex_num(x)
    L = [r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule", r" & \multicolumn{4}{c}{Ours} & \multicolumn{4}{c}{LCGA}\\",
         r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}", r"Class & 500 & 1000 & 1500 & 2000 & 500 & 1000 & 1500 & 2000\\", r"\midrule"]
    for c in (1, 2, 3, 4):
        L.append("%d & %s & %s\\\\" % (c, " & ".join(tex_num(mine[(c, n)]) for n in ns), " & ".join(litfmt(lit[(c, n)]) for n in ns)))
    L.append(r"\midrule")
    L.append("Sum & \\multicolumn{4}{c}{%s} & \\multicolumn{4}{c}{%s}\\\\" % (
        tex_num(sum(mine[(c, n)] for c in (1, 2, 3, 4) for n in ns)), tex_num(sum(lit[(c, n)] for c in (1, 2, 3, 4) for n in ns))))
    return L + [r"\bottomrule", r"\end{tabular}"]


def fmt_p2(p):
    """p-valor: dos cifras significativas si p >= 0.001 (0.0027, 0.066, 0.10); una si es menor (0.0003)"""
    if p < 0.001:
        return fmt_p(p)
    return "%.*f" % (1 - int(np.floor(np.log10(p))), p)


def fmt_p_sci(p):
    """p-valor: decimal con una cifra significativa si p >= 1e-4; en caso contrario a por 10^-k"""
    if p >= 1e-4:
        return fmt_p2(p)
    s = "%.0e" % p
    m, e = s.split("e")
    return r"$%s\cdot 10^{%d}$" % (m, int(e))


def per_seed_p(cpa, fa, key_a, cpb, fb, key_b, I, seed):
    a = [cpa[seed][0][i][fa][key_a] for i in I]
    b = [cpb[seed][0][i][fb][key_b] for i in I]
    return wp(a, b)


def _pmt(cp, cfg, I):
    return pm(tots(cp, cfg, I))


def tab_budget():
    """Tabla e-budget: presupuestos en las 240 originales y squeaky wheel solo con el tiempo medio de cada fila."""
    orig, qual, ctl, qh = camp(R11, "orig"), camp(R11, "quality"), camp(R22, "ctl"), camp(R22, "qharv")
    I = common([orig, qual, ctl, qh], [["Fast", "Balanced"], ["Quality"], ["SwoT7", "SwoT26", "SwoT111"], ["QualityHarvest"]])
    rows = [(r"\cfgfast{}", 4, 30, 10, orig, "Fast", "SwoT7"), (r"\cfgbal{}", 20, 60, 10, orig, "Balanced", "SwoT26"),
            (r"$T=100$, harvest", 100, 100, 10, qh, "QualityHarvest", "SwoT111"), (r"\cfgqual{}", 100, 100, 0, qual, "Quality", "SwoT111")]
    L = [r"\begin{tabular}{@{}lrrrrrl@{}}", r"\toprule", r" & $T$ & $T_{\mathrm{milp}}$ & $K$ & Bins & Time (s) & Squeaky wheel alone\\", r"\midrule"]
    for lab, T, Tm, K, cp, cf, ctlc in rows:
        L.append(r"%s & %d & %d & %d & %s & %s & %s (%s s)\\" % (lab, T, Tm, K, _pmt(cp, cf, I), tex_num(tmean(cp, cf, I)[0]), _pmt(ctl, ctlc, I),
                                                                   tex_num(tmean(ctl, ctlc, I)[0])))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_time():
    """Tabla e-time: distribucion del tiempo por instancia de cada configuracion (240 originales, 3 semillas)."""
    orig, qual = camp(R11, "orig"), camp(R11, "quality")
    I = common([orig, qual], [["Fast", "Fastnh", "Balanced"], ["Quality"]])
    i50 = [i for i in I if i.split("_")[1] == "50"]
    i200 = [i for i in I if i.split("_")[1] == "200"]
    L = [r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule",
         r"Configuration & Mean & Median & 90th pct. & Maximum & Mean, $n=50$ & Mean, $n=200$ & Limit\\", r"\midrule"]
    for lab, cp, cf in ((r"\cfgfast{}", orig, "Fast"), (r"\cfgfast{} without harvest", orig, "Fastnh"), (r"\cfgbal{}", orig, "Balanced"),
                        (r"\cfgqual{}", qual, "Quality")):
        t = tmean(cp, cf, I)
        n, imp, lp, pr, tml = milp_stats(cp, cf, I)
        L.append(r"%s & %s & %s & %s & %s & %s & %s & %d\\" % (lab, tex_num(t[0]), tex_num(t[1]), tex_num(t[2]), tex_num(t[3]),
                                                               tex_num(tmean(cp, cf, i50)[0]), tex_num(tmean(cp, cf, i200)[0]), len(SEEDS) * len(I) - pr))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_within():
    """Tabla e-within: contribucion de la recombinacion dentro de cada corrida (por semilla)."""
    orig, qual = camp(R11, "orig"), camp(R11, "quality")
    I = common([orig, qual], [["Fast", "Fastnh", "Balanced"], ["Quality"]])
    L = [r"\begin{tabular}{@{}llrrrrrr@{}}", r"\toprule", r"Configuration & Seed & Before & After & Diff. & Better & $p$ & $t_{\mathrm{milp}}$ (s)\\", r"\midrule"]
    for lab, cp, cf in ((r"\cfgfast{}", orig, "Fast"), (r"\cfgfast{} without harvest", orig, "Fastnh"), (r"\cfgbal{}", orig, "Balanced"),
                        (r"\cfgqual{}", qual, "Quality")):
        for s in range(3):
            d = cp[s][0]
            before = sum(d[i][cf]["swo"] for i in I)
            after = sum(d[i][cf]["bins"] for i in I)
            better = sum(1 for i in I if d[i][cf]["swo"] > d[i][cf]["bins"])
            p = per_seed_p(cp, cf, "swo", cp, cf, "bins", I, s)
            tmilp = milp_stats([cp[s]], cf, I)[4]
            L.append(r"%s & %d & %d & %d & $-%d$ & %d & %s & %s\\" % (lab if s == 0 else "", s + 1, before, after, before - after, better, fmt_p_sci(p), tex_num(tmilp)))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_recomb():
    """Tabla e-recomb: conjunto ciego, comportamiento de la recombinacion (3 semillas)."""
    b = camp(R11, "blind2rep")
    cf = ["SwoT26", "FastNoHarvest", "Fast", "Balanced", "BalancedPlain"]
    I = common([b], [cf])

    def pool(cfg):
        v = []
        for d, _ in b:
            for i in I:
                m = re.search(r"cols (\d+)", d[i][cfg]["milp"])
                if m:
                    v.append(int(m.group(1)))
        return np.mean(v)
    L = [r"\begin{tabular}{@{}lrrrrrrr@{}}", r"\toprule", r"Configuration & Bins & Time (s) & Pool & MILP improves & Proven & Unproven & MILP time (s)\\", r"\midrule",
         r"Squeaky wheel alone, $T=26$ s & %s & %s & --- & --- & --- & --- & ---\\" % (_pmt(b, "SwoT26", I), tex_num(tmean(b, "SwoT26", I)[0]))]
    for lab, cfg in ((r"\cfgfast{} without harvest", "FastNoHarvest"), (r"\cfgfast{}", "Fast"), (r"\cfgbal{}", "Balanced"), (r"\cfgbal{}, plain MILP", "BalancedPlain")):
        n, imp, lp, pr, tml = milp_stats(b, cfg, I)
        proven, unproven = (str(pr), str(n - pr)) if cfg != "BalancedPlain" else ("---", "---")
        L.append(r"%s & %s & %s & %d & %d & %s & %s & %s\\" % (lab, _pmt(b, cfg, I), tex_num(tmean(b, cfg, I)[0]), round(pool(cfg)), imp, proven, unproven, tex_num(tml)))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_indkappa():
    """Tabla e-indkappa: tiempo por contenedor y kappa, industrial n>=500 (3 semillas)."""
    cp = camp(IND, "ind_kappa")
    I = common([cp], [["T", "D", "E"]])
    L = [r"\begin{tabular}{@{}lrr@{}}", r"\toprule", r"Configuration & Bins & Time (s)\\", r"\midrule"]
    for lab, cf in ((r"$\kappa=1$, $\tau=2$ s (used)", "T"), (r"$\kappa=2$, $\tau=2$ s", "E"), (r"$\kappa=2$, $\tau=0.02$ s (default for MPV)", "D")):
        L.append(r"%s & %s & %s\\" % (lab, _pmt(cp, cf, I), tex_num(tmean(cp, cf, I)[0])))
    return L + [r"\bottomrule", r"\end{tabular}"]


SENS_ROWS = [(r"$\rho$", "Rho", ("0.1", "0.6", "1.0")), (r"$\sigma$", "Sigma", ("0", "0.02", "0.1", "0.2")),
             ("Fraction of bins", "Frac", ("0.05", "0.2", "0.3")), (r"$K$", "K", ("1", "3", "30")),
             (r"$\theta$", "Thr", ("0.8", "0.9", "0.99")), (r"$\tau$ (s)", "t", ("0.002", "0.01", "0.02"))]


def tab_sens():
    """Tabla e-sens: sensibilidad a los parametros del bucle y del harvest (72 originales, 3 semillas)."""
    cp = camp(R22, "sens")
    names = [k for k in next(iter(cp[0][0].values())).keys() if k != "lb"]
    I = common([cp], [names])
    base_t = tots(cp, "Base", I)
    base_m = [np.mean([d[i]["Base"]["bins"] for d, _ in cp]) for i in I]
    L = [r"\begin{tabular}{@{}llrrrrr@{}}", r"\toprule", r"Parameter & Value & Total & Diff. & Better/worse & $p$ & Time (s)\\", r"\midrule",
         r" & default & %s & --- & --- & --- & %s\\" % (_pmt(cp, "Base", I), tex_num(tmean(cp, "Base", I)[0])), r"\midrule"]
    for lab, pre, vals in SENS_ROWS:
        for k, v in enumerate(vals):
            cfg = pre + v
            t = tots(cp, cfg, I)
            m = [np.mean([d[i][cfg]["bins"] for d, _ in cp]) for i in I]
            diff = np.mean(t) - np.mean(base_t)
            sg = "+" if diff > 0 else "-"
            bet = sum(x < y for x, y in zip(m, base_m))
            wor = sum(x > y for x, y in zip(m, base_m))
            L.append(r"%s & %s & %s & $%s%s$ & %d/%d & %s & %s\\" % (lab if k == 0 else "", v, pm(t), sg, tex_num(abs(diff)), bet, wor,
                                                                      fmt_p2(wp(m, base_m)), tex_num(tmean(cp, cfg, I)[0])))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_indsw():
    """Tabla e-indsw: industrial, bucle del squeaky wheel y recombinacion con apoyo (n>=500 y n<500)."""
    big, sm = camp(IND, "ind_large"), camp(IND, "ind_small")
    Ib, Is = common([big], [["C2", "S02", "S05", "P02", "P05", "S05_60", "P05_60"]]), common([sm], [["Imp", "C2", "S05", "P05"]])
    lc, lcpu = collections.defaultdict(list), collections.defaultdict(list)
    for r in read_csv_skip(os.path.join(LIT, "elhedhli_A.csv")):
        lc[int(r["n"])].append(float(r["bins"]))
        lcpu[int(r["n"])].append(float(r["cpu"]))

    def lit(ns):
        return sum(sum(lc[n]) for n in ns), np.mean([x for n in ns for x in lcpu[n]])
    L = [r"\begin{tabular}{@{}lrr@{}}", r"\toprule", r"Configuration & Bins & Time (s)\\", r"\midrule", r"\multicolumn{3}{@{}l}{$n\ge 500$ (%d instances)}\\" % len(Ib)]
    for lab, cf in ((r"Construction alone, $\tau=2$ s", "C2"), (r"Loop, $T=18$ s, $\tau=0.2$ s", "S02"), (r"Loop, $T=18$ s, $\tau=0.5$ s", "S05"),
                    (r"Loop and recomb., $T=18$ s, $\tau=0.2$ s", "P02"), (r"Loop and recomb., $T=18$ s, $\tau=0.5$ s", "P05"),
                    (r"Loop, $T=60$ s, $\tau=0.5$ s", "S05_60"), (r"Loop and recomb., $T=60$ s, $\tau=0.5$ s", "P05_60")):
        L.append(r"%s & %s & %s\\" % (lab, _pmt(big, cf, Ib), tex_num(tmean(big, cf, Ib)[0])))
    lb, lt = lit((500, 1000, 1500, 2000))
    L.append(r"LCGA & %s & %d\\" % (tex_num(lb), round(lt)))
    L += [r"\midrule", r"\multicolumn{3}{@{}l}{$n<500$ (%d instances)}\\" % len(Is)]
    for lab, cf in ((r"Construction alone, $\tau=2$ s", "C2"), (r"Loop, $T=10$ s, $\tau=0.5$ s", "S05"), (r"Loop and recomb., $T=10$ s, $\tau=0.5$ s", "P05"),
                    (r"Improvement phase, $T=30$ s", "Imp")):
        L.append(r"%s & %s & %s\\" % (lab, _pmt(sm, cf, Is), tex_num(tmean(sm, cf, Is)[0])))
    lb, lt = lit((50, 100, 150, 200))
    L.append(r"LCGA & %s & %d\\" % (tex_num(lb), round(lt)))
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_harvest():
    """Tabla e-harvest: efecto del harvest con el presupuesto de Fast (240 originales)."""
    orig = camp(R11, "orig")
    I = common([orig], [["Fast", "Fastnh"]])
    a, b = tots(orig, "Fastnh", I), tots(orig, "Fast", I)
    L = [r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule", r" & Seed 1 & Seed 2 & Seed 3 & Mean $\pm$ sd & Time (s)\\", r"\midrule",
         r"Without harvest & %s & %s & %s\\" % (" & ".join(str(x) for x in a), pm(a), tex_num(tmean(orig, "Fastnh", I)[0])),
         r"With harvest ($K=10$) & %s & %s & %s\\" % (" & ".join(str(x) for x in b), pm(b), tex_num(tmean(orig, "Fast", I)[0])),
         r"Difference & %s & $%s$ & $+%s$\\" % (" & ".join("$%+d$" % (y - x) for x, y in zip(a, b)).replace("+", "").replace("$-", "$-"), "%+.1f" % (np.mean(b) - np.mean(a)),
                                                  tex_num(tmean(orig, "Fast", I)[0] - tmean(orig, "Fastnh", I)[0])),
         r"$p$ (Wilcoxon, per seed) & %s & & \\" % " & ".join(fmt_p2(per_seed_p(orig, "Fast", "bins", orig, "Fastnh", "bins", I, s)) for s in range(3))]
    return L + [r"\bottomrule", r"\end{tabular}"]


def tab_cells():
    """Tabla e-cells: total por clase y tamano con la literatura (usa table_cells.py)."""
    import subprocess
    out = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "table_cells.py")], capture_output=True, text=True, check=True,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8")).stdout.strip().split("\n")
    L = [r"\begin{tabular}{@{}rrrrrrrrrrrr@{}}", r"\toprule",
         r"Class & $n$ & LB & Mahvash & BRKGA & TS3 & GVND & TS2P & GLS & \cfgfast{} & \cfgbal{} & \cfgqual{}\\", r"\midrule"]
    for k, l in enumerate(out):
        if l.startswith("Total, classes 1"):
            L.append(r"\midrule")
        L.append(l)
    return L + [r"\bottomrule", r"\end{tabular}"]


TABLES = {"main": tab_main, "rot": tab_rot, "milp": tab_milp, "ind": tab_ind, "budget": tab_budget, "time": tab_time, "within": tab_within,
          "recomb": tab_recomb, "indkappa": tab_indkappa, "sens": tab_sens, "indsw": tab_indsw, "harvest": tab_harvest, "cells": tab_cells}



if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    if "--list" in args:
        for k, f in TABLES.items():
            print("%-8s %s" % (k, (f.__doc__ or "").strip().split("\n")[0]))
        sys.exit(0)
    out = os.path.join(REPO, "escritos", "bpp", "tables")
    names = [a for a in args if a in TABLES]
    rest = [a for a in args if a not in TABLES]
    if rest:
        out = rest[0]
    os.makedirs(out, exist_ok=True)
    for k in names or TABLES:
        lines_ = TABLES[k]()
        p = os.path.join(out, "tab_%s.tex" % k)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("% Generado por tools/analysis/make_tables.py; no editar a mano.\n" + "\n".join(lines_) + "\n")
        print("escrito", p)
