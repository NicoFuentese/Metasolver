"""Tablas del paper (plan v2: una configuracion A para Martello y una B para las industriales; presupuesto total --budget B).
Lee los CSV de las campanas definitivas (results/bpp/campaigns/v2; argumento 1 para otra carpeta) y escribe fragmentos de LaTeX en escritos/bpp/tables/v2_*.tex.
Cada cifra del texto sale de estos archivos; no editar a mano. Uso: python make_tables_v2.py [carpeta de resultados] [carpeta de salida]"""
import csv, math, os, statistics as st, sys, collections
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "escritos", "bpp", "tables")
PASSMARK = 1215.0 / 3741.0
CLASSES, NS = (1, 2, 3, 4, 5, 6, 7, 8), (50, 100, 150, 200)
BUD5, BUD3 = [2, 4, 14, 40, 100], [4, 14, 100]


def fnum(x, d=1): return ("%.*f" % (d, x)).replace("-", "$-$")
def fdiff(x, d=1):
    if abs(x) < 0.5 * 10 ** (-d): return "0.0"
    return ("%+.*f" % (d, x)).replace("-", "$-$")
def pm(m, s, d=1): return "$%.*f\\pm %.*f$" % (d, m, d, s)
def fp(p):
    if p != p: return "---"
    if p >= 0.001: return ("%.2g" % p) if p < 0.1 else ("%.2f" % p)
    e = int(math.floor(math.log10(p))); mant = p / 10 ** e
    return "$%.0f\\cdot 10^{%d}$" % (mant, e) if mant != 1 else "$10^{%d}$" % e


def wil(x):
    nz = [v for v in x if v != 0]
    return wilcoxon(nz).pvalue if nz else float("nan")


def write(name, body):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("% Generado por tools/analysis/make_tables_v2.py; no editar a mano.\n" + body)


def load(prefix, seeds=(1, 2, 3)):
    d = {}
    for s in seeds:
        with open(os.path.join(R, f"{prefix}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                d.setdefault(r["instance"], []).append(r)
    return d


def complete(d, cfgs, n=3):
    return [i for i, rows in sorted(d.items())
            if len(rows) == n and all(r[c + "_valid"] == "True" and r[c + "_bins"].isdigit() for r in rows for c in cfgs)]


class Cfg:
    """resumen de una configuracion en un conjunto de instancias: media por instancia sobre las semillas"""
    def __init__(self, d, inst, c):
        self.inst = inst
        self.bins = [st.mean(int(r[c + "_bins"]) for r in d[i]) for i in inst]
        self.swo = [st.mean(int(r[c + "_swo"]) for r in d[i]) for i in inst]
        self.time = [st.mean(float(r[c + "_time"]) for r in d[i]) for i in inst]
        self.seed = [sum(int(d[i][s][c + "_bins"]) for i in inst) for s in range(3)]
        self.milp = [[r.get(c + "_milp", "") for r in d[i]] for i in inst]
        self.total = sum(self.bins)
        self.sd = st.stdev(self.seed)
        self.t = st.mean(self.time)
        self.tmax = max(float(r[c + "_time"]) for i in inst for r in d[i])


def diff(a, b, what="bins"):
    x = [p - q for p, q in zip(getattr(a, what), getattr(b, what))]
    return sum(x), sum(v < 0 for v in x), sum(v > 0 for v in x), wil(x)


# ------------------------------------------------------------------ literatura
def read_lit(path):
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.reader(l for l in fh if not l.startswith("#"))
        hdr = next(rd)
        return {(int(r[0]), int(r[1])): dict(zip(hdr, r)) for r in rd}


gon = read_lit(os.path.join(REPO, "problems", "clp", "benchs", "MPV", "literature_goncalves2013.csv"))
mah2 = read_lit(os.path.join(HERE, "literature", "mahvash_table2.csv"))
mah1 = read_lit(os.path.join(HERE, "literature", "mahvash_table1.csv"))
G145 = (1, 4, 5, 6, 7, 8)
def litsum(tab, col, cls, scale=10): return sum(scale * float(tab[(c, n)][col]) for c in cls for n in NS)

summary = {}

# ------------------------------------------------------------------ 1. curva (sin rotacion)
curves = {}
for prefix in ("curve_orig", "curve_cls23"):
    d = load(prefix)
    cfgs = [f"A{b}" for b in BUD5] + [f"S{b}" for b in BUD5]
    inst = complete(d, cfgs)
    assert len(inst) == (240 if prefix == "curve_orig" else 80), (prefix, len(inst))
    curves[prefix] = (d, inst, {c: Cfg(d, inst, c) for c in cfgs})

rows = []
for prefix, label in (("curve_orig", "Classes 1 and 4--8 (240 instances)"), ("curve_cls23", "Classes 2 and 3 (80 instances)")):
    d, inst, m = curves[prefix]
    rows.append("\\multicolumn{8}{@{}l}{\\textit{%s}}\\\\" % label)
    for b in BUD5:
        a, s = m[f"A{b}"], m[f"S{b}"]
        dd, bt, wr, p = diff(a, s)
        rows.append(f"{b} & {fnum(a.t)} & {pm(a.total, a.sd)} & {fnum(s.t)} & {pm(s.total, s.sd)} & {fdiff(dd)} & {bt}/{wr} & {fp(p)}\\\\")
    rows.append("\\addlinespace")
# tercer bloque: las ocho clases (320 instancias), sumando los totales por semilla de los dos grupos
rows.append("\\multicolumn{8}{@{}l}{\\textit{Eight classes (320 instances)}}\\\\")
for b in BUD5:
    ao, so = curves["curve_orig"][2][f"A{b}"], curves["curve_orig"][2][f"S{b}"]
    ac, sc = curves["curve_cls23"][2][f"A{b}"], curves["curve_cls23"][2][f"S{b}"]
    seeds_a = [x + y for x, y in zip(ao.seed, ac.seed)]; seeds_s = [x + y for x, y in zip(so.seed, sc.seed)]
    dl = [p - q for p, q in zip(ao.bins + ac.bins, so.bins + sc.bins)]
    ta = (ao.t * 240 + ac.t * 80) / 320; ts_ = (so.t * 240 + sc.t * 80) / 320
    rows.append(f"{b} & {fnum(ta)} & {pm(sum(ao.bins) + sum(ac.bins), st.stdev(seeds_a))} & {fnum(ts_)} & {pm(sum(so.bins) + sum(sc.bins), st.stdev(seeds_s))} & {fdiff(sum(dl))} & {sum(x < 0 for x in dl)}/{sum(x > 0 for x in dl)} & {fp(wil(dl))}\\\\")
rows.append("\\addlinespace")
write("v2_curve.tex", "\\begin{tabular}{@{}rrrrrrrr@{}}\n\\toprule\n$T$ (s) & Time (s) & Bins, A & Time (s) & Bins, S & A$-$S & Better/worse & $p$\\\\\n"
      "\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")
summary["curve"] = {p: {b: (curves[p][2][f"A{b}"].total, curves[p][2][f"S{b}"].total) for b in BUD5} for p in curves}

# efecto de A_B frente a A_B anterior
# ------------------------------------------------------------------ 2. BRKGA a igual tiempo (celdas)
def budget_for(t): return max(0.05, round(t * PASSMARK, 2))


def brkga_cell(col, c, n):
    per, ts = {}, []
    for s in (1, 2, 3):
        with open(os.path.join(R, f"brkga_{col}_c{c}_n{n}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                assert r["A_valid"] == "True" and r["A_bins"].isdigit(), (col, c, n, s, r["instance"])
                per.setdefault(r["instance"], []).append(int(r["A_bins"])); ts.append(float(r["A_time"]))
    assert len(per) == 10 and all(len(v) == 3 for v in per.values())
    seeds = [sum(v[k] for v in per.values()) for k in range(3)]
    return sum(st.mean(v) for v in per.values()), st.mean(ts), seeds


def cnt(diffs):
    c = collections.Counter("lower" if x < -0.05 else ("higher" if x > 0.05 else "equal") for x in diffs)
    return f"{c['lower']}/{c['equal']}/{c['higher']}"


eq = {}
for col in ("T200", "aT"):
    cells = {(c, n): brkga_cell(col, c, n) for c in CLASSES for n in NS}
    eq[col] = cells
rows = []
groups = (("Classes 1 and 4--8", G145), ("Classes 2 and 3", (2, 3)), ("Eight classes", CLASSES))
brk = {}
for name, cls in groups:
    ks = [(c, n) for c in cls for n in NS]
    cells = eq["T200"]
    a = sum(cells[k][0] for k in ks)
    bt = st.mean([budget_for(float(gon[k]["BRKGA_T200"])) for k in ks])
    ta = st.mean([cells[k][1] for k in ks])
    br = sum(10 * float(gon[k]["BRKGA_aNB"]) for k in ks)
    mv = sum(10 * float(mah2[k]["CG"]) for k in ks)
    gv = sum(10 * float(gon[k]["GVND"]) for k in ks)
    cb = cnt([cells[k][0] - 10 * float(gon[k]["BRKGA_aNB"]) for k in ks])
    cm = cnt([cells[k][0] - 10 * float(mah2[k]["CG"]) for k in ks])
    cg = cnt([cells[k][0] - 10 * float(gon[k]["GVND"]) for k in ks])
    aa = eq["aT"]; a_at = sum(aa[k][0] for k in ks); t_at = st.mean([aa[k][1] for k in ks])
    cb_at = cnt([aa[k][0] - 10 * float(gon[k]["BRKGA_aNB"]) for k in ks])
    sds = st.stdev([sum(cells[k][2][s] for k in ks) for s in range(3)])
    sds_at = st.stdev([sum(aa[k][2][s] for k in ks) for s in range(3)])
    tbr = st.mean([float(gon[k]["BRKGA_T200"]) for k in ks]); tbr_at = st.mean([float(gon[k]["BRKGA_aT"]) for k in ks])
    brk[name] = dict(a=a, sd=sds, bt=bt, ta=ta, br=br, mv=mv, gv=gv, cb=cb, cm=cm, cg=cg, a_at=a_at, t_at=t_at, cb_at=cb_at, sd_at=sds_at, tbr=tbr, tbr_at=tbr_at)
    rows.append(f"{name} & {pm(a, sds)} & {fnum(ta)} & {fnum(br, 0)} & {fnum(mv, 0)} & {fnum(gv, 0)} & {cb} & {cm} & {cg}\\\\")
pass  # (tabla v2_brkga.tex retirada del articulo)
summary["brkga"] = brk

# tabla por celda (apendice)
rows = []
for c in CLASSES:
    for n in NS:
        g, m_ = gon[(c, n)], mah2[(c, n)]
        a, ta, _ = eq["T200"][(c, n)]
        best = min(v for v in (10 * float(m_["CG"]), 10 * float(g["BRKGA_aNB"]), 10 * float(g["GVND"])))
        def cellf(v): return f"\\textbf{{{fnum(v)}}}" if abs(v - best) < 1e-9 else fnum(v)
        rows.append(f"{c} & {n} & {fnum(budget_for(float(g['BRKGA_T200'])), 2)} & {fnum(ta, 2)} & {fnum(a)} & {cellf(10 * float(m_['CG']))} & {cellf(10 * float(g['BRKGA_aNB']))} & "
                    f"{fnum(10 * float(g['TS3']))} & {cellf(10 * float(g['GVND']))}\\\\")
    if c != 8: rows.append("\\addlinespace[2pt]")
write("v2_cells.tex", "\\begin{tabular}{@{}rrrrrrrrr@{}}\n\\toprule\nClass & $n$ & $T$ (s) & Time (s) & A & Mahvash & BRKGA & TS3 & GVND\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# tiempos de la literatura escalados a nuestra maquina con la clasificacion de un hilo de PassMark (regla de tres):
# t_nuestra = t_ajena * R_ajena / R_nuestra.
PM = {"ours": 3741.0, "BRKGA": 1215.0, "SD": 1214.0, "GVND": 323.0, "LCGA": 1649.0}
def scaled(t, who): return t * PM[who] / PM["ours"]
BRKGA_CORES = 4  # i7-2630QM: cuatro nucleos; BRKGA paraleliza la evaluacion con OpenMP "con un speed-up casi lineal" (Goncalves y Resende 2013, sec. 2.4)
t_brkga = brk["Classes 1 and 4--8"]["tbr"]
assert abs(scaled(t_brkga, "BRKGA") - brk["Classes 1 and 4--8"]["bt"]) < 0.06, (scaled(t_brkga, "BRKGA"), brk["Classes 1 and 4--8"]["bt"])
t_brkga_core = BRKGA_CORES * scaled(t_brkga, "BRKGA")
rng_b = f"{fnum(scaled(t_brkga, 'BRKGA'))}--{fnum(t_brkga_core)}"
mach = [("Ours", "Intel Core i5-14400", "ours", None, "---", "---"),
        ("BRKGA \\citep{Goncalves2013}", "Intel Core i7-2630QM, 2.0 GHz", "BRKGA", t_brkga, f"{fnum(t_brkga)} s, mean of 200 generations, wall-clock$^\\ast$", rng_b + " s$^\\ast$"),
        ("GVND \\citep{Parreno2010}", "Pentium M, 1.5 GHz", "GVND", 150.0, "150 s, time limit", fnum(scaled(150.0, "GVND")) + " s"),
        ("Space defragmentation \\citep{Zhu2012SD}", "Intel Core i7-920, 2.66 GHz", "SD", 30.0, "30 s, CPU time limit", fnum(scaled(30.0, "SD")) + " s"),
        ("LCGA \\citep{Elhedhli2019}", "Intel Core i7-5500U, 2.4 GHz", "LCGA", 3.17, "3.17 s, mean", fnum(scaled(3.17, "LCGA")) + " s"),
        ("Mahvash et al. \\citep{Mahvash2018}", "Intel, 2.2 GHz (model not given)", None, None, "not reported with fixed orientation", "---")]
# Mahvash et al. no dan el modelo del procesador (Intel, 2.2 GHz) ni tiempos sin rotacion. Como indicacion usamos su CPU con rotacion
# (Tabla 1, clases 1 y 4-8) y escalamos con el rango de PassMark de dos Intel de 2.2 GHz anteriores al articulo:
# Core i7-2670QM (1302) y Xeon E5-2650 v4 (1678).
MAH_PM = (1302, 1678)
with open(os.path.join(HERE, "literature", "mahvash_table1.csv"), newline="") as fh:
    mah_t1 = list(csv.DictReader(fh))
mah_cpu = [float(r["CPU"]) for r in mah_t1 if r["class"] in "145678"]
mah_mean = sum(mah_cpu) / len(mah_cpu)
mah_rng = f"{mah_mean * MAH_PM[0] / PM['ours']:.0f}--{mah_mean * MAH_PM[1] / PM['ours']:.0f}"
mah_mean8 = sum(float(r["CPU"]) for r in mah_t1) / len(mah_t1)
mah_rng8 = f"{mah_mean8 * MAH_PM[0] / PM['ours']:.0f}--{mah_mean8 * MAH_PM[1] / PM['ours']:.0f}"
mah_size = {n: sum(float(r["CPU"]) for r in mah_t1 if r["n"] == str(n)) / 8 for n in (50, 200)}
summary["mahvash_rot"] = {"mean_cpu_cl1458": mah_mean, "scaled_range": mah_rng,
                          "size50": [mah_size[50] * x / PM["ours"] for x in MAH_PM], "size200": [mah_size[200] * x / PM["ours"] for x in MAH_PM]}
mach[-1] = ("Mahvash et al. \\citep{Mahvash2018}", "Intel, 2.2 GHz (model not given)", None, None,
            f"not reported; {mah_mean:.0f} s, mean with rotations$^\\ddagger$", mah_rng + " s$^\\ddagger$")
# HGA-L (Feng et al. 2015): Pentium 4 de 3.4 GHz; tiempo medio de su Tabla 5 (21 tamanos); misma constante que tools/analysis/an_data_large.py
PM["HGAL"] = 654.0
with open(os.path.join(HERE, "literature", "feng2015_large.csv"), newline="") as fh:
    t_hgal = st.mean(60 * float(r["time_min"]) for r in csv.DictReader(l for l in fh if not l.startswith("#")))
mach.append(("HGA-L \\citep{Feng2015}", "Intel Pentium 4, 3.4 GHz", "HGAL", t_hgal, f"{t_hgal:.0f} s, mean, instances of Section~\\ref{{sec:e-large}}", f"{scaled(t_hgal, 'HGAL'):.0f} s"))
# BRKGA/VND (Zudio et al. 2018), Tabla 2: bins y tiempo total medio por celda; procesador Intel Core i5 de 2.5 GHz (i5-2450M)
PM["BRKGAVND"] = 1286.0
with open(os.path.join(HERE, "literature", "zudio2018_table2.csv"), newline="") as fh:
    zud = [r for r in csv.DictReader(l for l in fh if not l.startswith("#"))]
zud_145 = round(sum(10 * float(r["z"]) for r in zud if int(r["class"]) in G145))
zud_8 = round(sum(10 * float(r["z"]) for r in zud))
assert (zud_145, zud_8) == (7253, 9771), (zud_145, zud_8)  # totales que el articulo da en su Tabla 2
t_zud = st.mean(float(r["tt_s"]) for r in zud if int(r["class"]) in G145)
mach.insert(2, ("BRKGA/VND \\citep{Zudio2018}", "Intel Core i5-2450M, 2.5 GHz", "BRKGAVND", t_zud, f"{t_zud:.0f} s, mean of 200 generations", fnum(scaled(t_zud, "BRKGAVND")) + " s"))
summary["zudio"] = dict(total145=zud_145, total8=zud_8, time=t_zud, scaled=scaled(t_zud, "BRKGAVND"))
rows = []
for name, cpu, key, _, rep, sc in mach:
    rows.append(f"{name} & {cpu} & {'%d' % PM[key] if key else '1302--1678'} & {rep} & {sc}\\\\")
write("v2_machines.tex", "\\begin{tabular}{@{}llrll@{}}\n\\toprule\nMethod & Processor & PassMark & Reported time per instance & Scaled to our machine\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["scaled_times"] = {k: scaled(t, k) for k, t in (("BRKGA", t_brkga), ("GVND", 150.0), ("SD", 30.0), ("LCGA", 3.17))}
summary["brkga_core_time"] = t_brkga_core

# tabla compacta (v2_scaled.tex): se escribe despues de las rotaciones (seccion 3)

# tabla por clase frente a la literatura (suma de los cuatro tamanos de cada clase)
with open(os.path.join(HERE, "literature", "zhu2012_table3.csv"), newline="") as fh:
    sd_cls = {int(r["class"]): 10 * float(r["BS_EPSD_30s"]) for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
def cls_of(name): return int(name[1:].split("_")[0])
def per_class_cfg(cfg):
    out = collections.defaultdict(float)
    for nm, b in zip(cfg.inst, cfg.bins): out[cls_of(nm)] += b
    return out
a100, a40 = {}, {}
for key in ("curve_orig", "curve_cls23"):
    for c, v in per_class_cfg(curves[key][2]["A100"]).items(): a100[c] = v
    for c, v in per_class_cfg(curves[key][2]["A40"]).items(): a40[c] = v
aeq = {c: sum(eq["T200"][(c, n)][0] for n in NS) for c in CLASSES}
lit = {c: dict(GVND=sum(10 * float(gon[(c, n)]["GVND"]) for n in NS), SD=sd_cls[c], BRKGA=sum(10 * float(gon[(c, n)]["BRKGA_aNB"]) for n in NS),
               Mahvash=sum(10 * float(mah2[(c, n)]["CG"]) for n in NS), Aeq=aeq[c], A40=a40[c], A100=a100[c]) for c in CLASSES}
COLS = ("GVND", "SD", "BRKGA", "Mahvash", "Aeq", "A40", "A100")
def lrow(label, cls):
    vals = [sum(lit[c][k] for c in cls) for k in COLS]
    best = min(vals)
    def f(v, i): return fnum(v, 1 if i >= 4 else 0)
    return label + " & " + " & ".join(("\\textbf{%s}" % f(v, i) if abs(v - best) < 0.05 else f(v, i)) for i, v in enumerate(vals)) + "\\\\"
rows = [lrow(str(c), (c,)) for c in CLASSES]
rows.append("\\midrule")
rows += [lrow("Classes 1, 4--8", G145), lrow("Classes 2, 3", (2, 3)), lrow("Eight classes", CLASSES)]
rows.append("\\midrule")
ta_eq = brk["Eight classes"]["ta"]
t100 = (curves["curve_orig"][2]["A100"].t * 240 + curves["curve_cls23"][2]["A100"].t * 80) / 320
t40 = (curves["curve_orig"][2]["A40"].t * 240 + curves["curve_cls23"][2]["A40"].t * 80) / 320
rows.append("Time per instance (s)$^\\dagger$ & %s & %s & %s$^\\ast$ & --- & %s & %s & %s\\\\" % (fnum(scaled(150.0, "GVND")), fnum(scaled(30.0, "SD")), rng_b, fnum(ta_eq), fnum(t40), fnum(t100)))
write("v2_lit.tex", "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\n & GVND & SD & BRKGA & Mahvash & \\multicolumn{3}{c}{A (ours)}\\\\\n\\cmidrule(lr){6-8}\nClass & & & & & equal time & $T=40$ s & $T=100$ s\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["lit_class"] = lit


def lit_row(name, v145, v23, v8, time):
    f = lambda v: "---" if v is None else fnum(v, 0)
    return f"{name} & {f(v145)} & {f(v23)} & {f(v8)} & {time}\\\\"

# ------------------------------------------------------------------ 3. rotaciones
rot = {}
for prefix in ("rot_orig", "rot_cls23"):
    d = load(prefix)
    cfgs = [f"A{b}" for b in BUD3] + [f"S{b}" for b in BUD3]
    inst = complete(d, cfgs)
    assert len(inst) == (240 if prefix == "rot_orig" else 80)
    rot[prefix] = (d, inst, {c: Cfg(d, inst, c) for c in cfgs})
rows = []
for b in BUD3:
    for kind in ("A", "S"):
        c = f"{kind}{b}"
        o, q = rot["rot_orig"][2][c], rot["rot_cls23"][2][c]
        t = (o.t * 240 + q.t * 80) / 320
        rows.append(f"{'A' if kind == 'A' else 'Squeaky wheel alone'}, $T={b}$ s & {pm(o.total, o.sd)} & {pm(q.total, q.sd)} & {fnum(o.total + q.total)} & {fnum(t)} s\\\\")
    rows.append("\\addlinespace[2pt]")
rows[-1] = "\\midrule"
rows.append(lit_row("Mahvash et al. (CG)", litsum(mah1, "CG", G145), litsum(mah1, "CG", (2, 3)), litsum(mah1, "CG", CLASSES), mah_rng8 + " s$^\\ddagger$"))
rows.append(lit_row("BRKGA$^\\S$", litsum(mah1, "BRKGA", G145), litsum(mah1, "BRKGA", (2, 3)), litsum(mah1, "BRKGA", CLASSES), "---"))
write("v2_rot.tex", "\\begin{tabular}{@{}lrrrl@{}}\n\\toprule\nConfiguration & Classes 1, 4--8 & Classes 2, 3 & Eight classes & Time per instance\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["rot"] = {p: {c: (rot[p][2][c].total, rot[p][2][c].sd, rot[p][2][c].t) for c in rot[p][2]} for p in rot}

# tabla compacta: totales de las clases 1 y 4-8 y de las ocho clases, con orientacion fija y con rotaciones, y tiempo por instancia escalado
def lit8(k): return fnum(sum(lit[c][k] for c in CLASSES), 0)
rows = [f"\\citet{{Mahvash2018}} & 7252 & {lit8('Mahvash')} & --- & {fnum(litsum(mah1, 'CG', G145), 0)} & {fnum(litsum(mah1, 'CG', CLASSES), 0)} & {mah_rng}$^\\ddagger$\\\\",
        f"BRKGA/VND \\citep{{Zudio2018}} & {zud_145} & {zud_8} & {fnum(scaled(t_zud, 'BRKGAVND'))} & --- & --- & ---\\\\",
        f"BRKGA \\citep{{Goncalves2013}} & 7258 & {lit8('BRKGA')} & {rng_b}$^\\ast$ & --- & --- & ---\\\\",
        f"SD \\citep{{Zhu2012SD}} & 7269 & {lit8('SD')} & {fnum(scaled(30.0, 'SD'))} & --- & --- & ---\\\\",
        f"LCGA \\citep{{Elhedhli2019}} & 7284 & --- & {fnum(scaled(3.17, 'LCGA'))} & --- & --- & ---\\\\",
        f"GVND \\citep{{Parreno2010}} & 7286 & {lit8('GVND')} & {fnum(scaled(150.0, 'GVND'))} & --- & --- & ---\\\\",
        "\\midrule"]
for b in (14, 100):
    a_ = curves["curve_orig"][2][f"A{b}"]; a2 = curves["curve_cls23"][2][f"A{b}"]
    r_ = rot["rot_orig"][2][f"A{b}"]; r2 = rot["rot_cls23"][2][f"A{b}"]
    rows.append(f"\\cfgA{{}}, $T={b}$ s (ours) & {pm(a_.total, a_.sd)} & {fnum(a_.total + a2.total)} & {fnum(a_.t)} & {pm(r_.total, r_.sd)} & {fnum(r_.total + r2.total)} & {fnum(r_.t)}\\\\")
write("v2_scaled.tex", "\\begin{tabular}{@{}lrrrrrr@{}}\n\\toprule\n & \\multicolumn{3}{c}{Fixed orientation} & \\multicolumn{3}{c}{Rotations}\\\\\n\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\n"
      "Method & Cl.~1, 4--8 & Cl.~1--8 & Time (s) & Cl.~1, 4--8 & Cl.~1--8 & Time (s)\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# comparacion por celda con Mahvash CG (rotacion): conteos y tiempos por n
rotcells = {}
for prefix, cls in (("rot_orig", G145), ("rot_cls23", (2, 3))):
    d, inst, m = rot[prefix]
    for b in BUD3:
        per = collections.defaultdict(float)
        for k, i in enumerate(inst):
            per[(int(d[i][0]["class"]), int(d[i][0]["n"]))] += m[f"A{b}"].bins[k]
        rotcells[(prefix, b)] = per
rotcnt = {}
for b in BUD3:
    ds_ = []
    for prefix in ("rot_orig", "rot_cls23"):
        ds_ += [v - 10 * float(mah1[k]["CG"]) for k, v in rotcells[(prefix, b)].items()]
    rotcnt[b] = cnt(ds_)
summary["rotcnt"] = rotcnt
# tiempo por n de CG y de A
tn = {}
for n in NS:
    cg_t = st.mean(float(mah1[(c, n)]["CPU"]) for c in CLASSES)
    tn[n] = [cg_t] + [st.mean([rot[p][2][f"A{b}"].time[k] for p in rot for k, i in enumerate(rot[p][1]) if int(rot[p][0][i][0]["n"]) == n]) for b in BUD3]
summary["rot_time_by_n"] = tn

# ---- tabla combinada: orientacion fija (arriba) y rotaciones (abajo), clases como filas
rotA = {b: collections.defaultdict(float) for b in BUD3}
for prefix in ("rot_orig", "rot_cls23"):
    for b in BUD3:
        for c, v in per_class_cfg(rot[prefix][2][f"A{b}"]).items(): rotA[b][c] += v
rotCG = {c: sum(10 * float(mah1[(c, n)]["CG"]) for n in NS) for c in CLASSES}
def fmt1(v, i=0): return fnum(v, 1 if i >= 4 else 0)
def panel_row(label, cls, cols):
    vals = [None if col is None else sum(col[c] for c in cls) for col in cols]
    real = [v for v in vals if v is not None]
    best = min(real)
    return label + " & " + " & ".join("" if v is None else ("\\textbf{%s}" % fmt1(v, i) if abs(v - best) < 0.05 else fmt1(v, i)) for i, v in enumerate(vals)) + "\\\\"
fixed_cols = [{c: lit[c][k] for c in CLASSES} for k in COLS]
rot_cols = [None, None, None, rotCG, rotA[4], rotA[14], rotA[100]]
rows = ["\\multicolumn{8}{@{}l}{\\textit{Fixed orientation}}\\\\"]
rows += [panel_row(str(c), (c,), fixed_cols) for c in CLASSES]
rows.append("\\addlinespace[2pt]")
rows += [panel_row("Classes 1, 4--8", G145, fixed_cols), panel_row("Classes 2, 3", (2, 3), fixed_cols), panel_row("Eight classes", CLASSES, fixed_cols)]
rows.append("Time per instance (s)$^\\dagger$ & %s & %s & %s$^\\ast$ & --- & %s & %s & %s\\\\" % (fnum(scaled(150.0, "GVND")), fnum(scaled(30.0, "SD")), rng_b, fnum(ta_eq), fnum(t40), fnum(t100)))
rows.append("\\midrule")
rows.append("\\multicolumn{8}{@{}l}{\\textit{Rotations (six orientations)}}\\\\")
rows.append(" & & & & Mahvash CG & $T=4$ s & $T=14$ s & $T=100$ s\\\\")
rows += [panel_row(str(c), (c,), rot_cols) for c in CLASSES]
rows.append("\\addlinespace[2pt]")
rows += [panel_row("Classes 1, 4--8", G145, rot_cols), panel_row("Classes 2, 3", (2, 3), rot_cols), panel_row("Eight classes", CLASSES, rot_cols)]
rt = [(rot["rot_orig"][2][f"A{b}"].t * 240 + rot["rot_cls23"][2][f"A{b}"].t * 80) / 320 for b in BUD3]
rows.append("Time per instance (s)$^\\ddagger$ & & & & %s & %s & %s & %s\\\\" % ((mah_rng8,) + tuple(fnum(x) for x in rt)))
write("v2_lit.tex", "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\n & \\multicolumn{4}{c}{Published} & \\multicolumn{3}{c}{A (ours)}\\\\\n\\cmidrule(lr){2-5}\\cmidrule(lr){6-8}\n"
      "Class & GVND & SD & BRKGA & Mahvash & equal time & $T=40$ s & $T=100$ s\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["rot_class"] = {str(b): dict(rotA[b]) for b in BUD3}

# ------------------------------------------------------------------ 4. efecto de la recombinacion por conjunto
sets = []
d = load("blind"); cf = [f"A{b}" for b in BUD3] + [f"S{b}" for b in BUD3]; inst = complete(d, cf)
blind = (d, inst, {c: Cfg(d, inst, c) for c in cf}); assert len(inst) == 128
sets = [("Original, classes 1 and 4--8 (240)", curves["curve_orig"][2], 3), ("Original, classes 2 and 3 (80)", curves["curve_cls23"][2], 3),
        ("Blind set (128)", blind[2], 3),
        ("Rotations, classes 1 and 4--8 (240)", rot["rot_orig"][2], 3), ("Rotations, classes 2 and 3 (80)", rot["rot_cls23"][2], 3)]
rows = []
effect = {}
def comb_diff(m1, m2, b):
    dl = [p - q for p, q in zip(m1[f"A{b}"].bins + m2[f"A{b}"].bins, m1[f"S{b}"].bins + m2[f"S{b}"].bins)]
    return sum(dl), sum(x < 0 for x in dl), sum(x > 0 for x in dl), wil(dl)
rowtxt = {}
LABEL = {"Original, classes 1 and 4--8 (240)": "Benchmark, classes 1 and 4--8 & 240", "Original, classes 2 and 3 (80)": "Benchmark, classes 2 and 3 & 80", "Eight classes (320)": "Benchmark, eight classes & 320",
         "Blind set (128)": "Blind set & 128", "Large, $n=500, 1000$ (36)": "Large instances & 36",
         "Rotations, classes 1 and 4--8 (240)": "Benchmark, classes 1 and 4--8 & 240", "Rotations, classes 2 and 3 (80)": "Benchmark, classes 2 and 3 & 80", "Rotations, eight classes (320)": "Benchmark, eight classes & 320"}
def sig_cell(dd, p):
    a, b = fdiff(dd), fp(p)
    return ("\\textbf{%s} & \\textbf{%s}" % (a, b)) if p < 0.05 else ("%s & %s" % (a, b))
for name, m, _ in sets:
    cells = []
    for b in BUD3:
        dd, bt, wr, p = diff(m[f"A{b}"], m[f"S{b}"])
        cells.append(sig_cell(dd, p))
        effect[(name, b)] = (dd, bt, wr, p)
    rowtxt[name] = f"{LABEL[name]} & " + " & ".join(cells) + "\\\\"
for name, m1, m2 in (("Eight classes (320)", curves["curve_orig"][2], curves["curve_cls23"][2]), ("Rotations, eight classes (320)", rot["rot_orig"][2], rot["rot_cls23"][2])):
    cells = []
    for b in BUD3:
        dd, bt, wr, p = comb_diff(m1, m2, b)
        cells.append(sig_cell(dd, p))
        effect[(name, b)] = (dd, bt, wr, p)
    rowtxt[name] = f"{LABEL[name]} & " + " & ".join(cells) + "\\\\"
order = ["Original, classes 1 and 4--8 (240)", "Original, classes 2 and 3 (80)", "Eight classes (320)", "Blind set (128)",
         "Rotations, classes 1 and 4--8 (240)", "Rotations, classes 2 and 3 (80)", "Rotations, eight classes (320)"]
rows = ["\\multicolumn{8}{@{}l}{\\textit{Fixed orientation}}\\\\"] + [rowtxt[k] for k in order[:4]]
rows += ["\\addlinespace[3pt]", "\\multicolumn{8}{@{}l}{\\textit{With rotations}}\\\\"] + [rowtxt[k] for k in order[4:]]
write("v2_sets.tex", "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\n & & \\multicolumn{2}{c}{$T=4$ s} & \\multicolumn{2}{c}{$T=14$ s} & \\multicolumn{2}{c}{$T=100$ s}\\\\\n\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\\cmidrule(lr){7-8}\nSet & Instances & A$-$S & $p$ & A$-$S & $p$ & A$-$S & $p$\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["effect"] = {f"{k[0]}|{k[1]}": v for k, v in effect.items()}

# cierre de las corridas: A en B=14 y B=100
def outcome(m, c, d, inst):
    n = lp = mp = un = imp = tot = 0
    for i in inst:
        for r in d[i]:
            t = r[c + "_milp"]; tot += 1
            if "improved 1" in t: imp += 1
            if "at the lower bound" in t or "cols 0 " in t: n += 1
            elif "lp_proof 1" in t: lp += 1
            elif "proven 1" in t: mp += 1
            else: un += 1
    return tot, n, lp, mp, un, imp
rows = []
oc = {}
for name, (d, inst, m_) in (("Original, classes 1 and 4--8", curves["curve_orig"]), ("Original, classes 2 and 3", curves["curve_cls23"]), ("Blind set", blind),
                            ("Rotations, classes 1 and 4--8", rot["rot_orig"]), ("Rotations, classes 2 and 3", rot["rot_cls23"])):
    for b in (14, 100):
        t, n, lp, mp, un, imp = outcome(m_, f"A{b}", d, inst)
        oc[(name, b)] = (t, n, lp, mp, un, imp)
        rows.append(f"{name} & {b} & {t} & {fnum(100 * (n + lp) / t, 0)} & {fnum(100 * mp / t, 0)} & {fnum(100 * un / t, 0)} & {fnum(100 * imp / t)}\\\\")
write("v2_outcome.tex", "\\begin{tabular}{@{}lrrrrrr@{}}\n\\toprule\nSample & $T$ (s) & Runs & Proved at once (\\%) & Proved by MILP (\\%) & Unproved (\\%) & MILP improves (\\%)\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["outcome"] = {f"{k[0]}|{k[1]}": v for k, v in oc.items()}

# ------------------------------------------------------------------ 5. componentes
d = load("comp"); cfgs = ["ConsK1", "ConsKA", "Swo", "Recomb", "Harvest"]; inst = complete(d, cfgs); assert len(inst) == 240
comp = {c: Cfg(d, inst, c) for c in cfgs}
# la ultima fila es la configuracion A con T=14 s: se usan las corridas principales (curve_orig) para que coincida con las demas tablas
assert all(i in curves["curve_orig"][0] for i in inst)
comp["Harvest"] = Cfg(curves["curve_orig"][0], inst, "A14")
# la fila del bucle solo es el control S con T=14 s de las corridas principales (misma configuracion y limite de tiempo)
comp["Swo"] = Cfg(curves["curve_orig"][0], inst, "S14")
steps = [("ConsK1", None, "Construction, $\\kappa=1$"), ("ConsKA", "ConsK1", "Construction, $\\kappa=1.55$ ($\\kappa$ of A)"),
         ("Swo", "ConsKA", "+ squeaky wheel loop (control S, $T=14$ s)"), ("Recomb", "Swo", "+ recombination ($T=14$ s)"), ("Harvest", "Recomb", "+ harvest (= A, $T=14$ s)")]
rows = []
for c, ref, label in steps:
    a = comp[c]
    if ref:
        dd, bt, wr, p = diff(a, comp[ref]); extra = f"{fdiff(dd)} & {bt}/{wr} & {fp(p)}"
    else:
        extra = "& &"
    rows.append(f"{label} & {pm(a.total, a.sd)} & {fnum(a.t, 2)} & {extra}\\\\")
write("v2_comp.tex", "\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\nConfiguration & Bins & Time (s) & Diff. & Better/worse & $p$\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["comp"] = {c: (comp[c].total, comp[c].sd, comp[c].t) for c in comp}
summary["comp_swo"] = (diff(comp["Recomb"], comp["Swo"], "swo"), diff(comp["Harvest"], comp["Recomb"], "swo"))

# ------------------------------------------------------------------ 6. validacion de A frente a la configuracion anterior
rows = []
val = {}
for kind, label, N in (("orig", "Original, classes 1 and 4--8 (240)", 240), ("blind", "Blind set (128)", 128), ("large", "Large (36)", 36)):
    d = {}
    for s in (1, 2, 3):
        with open(os.path.join(os.path.join(R, ".."), f"val1_{kind}_s{s}.csv"), newline="") as f:
            for r in csv.DictReader(f): d.setdefault(r["instance"], []).append(r)
    cf = ["Cur4", "A4", "Cur14", "A14"]; inst = complete(d, cf); assert len(inst) == N
    mm = {c: Cfg(d, inst, c) for c in cf}
    for b in (4, 14):
        a, cu = mm[f"A{b}"], mm[f"Cur{b}"]
        dd, bt, wr, p = diff(a, cu); ds, _, _, ps = diff(a, cu, "swo")
        val[(kind, b)] = (cu.total, a.total, dd, bt, wr, p, ds, ps)
        rows.append(f"{label if b == 4 else ''} & {b} & {pm(cu.total, cu.sd)} & {pm(a.total, a.sd)} & {fdiff(dd)} & {bt}/{wr} & {fp(p)} & {fdiff(ds)}\\\\")
    rows.append("\\addlinespace[2pt]")
pass  # (tabla v2_val.tex retirada del articulo)
summary["val"] = {f"{k[0]}|{k[1]}": v for k, v in val.items()}

# ------------------------------------------------------------------ 7. industrial
Lcg = collections.defaultdict(list)
with open(os.path.join(HERE, "literature", "elhedhli_A.csv"), newline="") as fh:
    for r in csv.DictReader(fh): Lcg[(int(r["class"]), int(r["n"]))].append(r)
lc = {k: st.mean(float(r["bins"]) for r in v) for k, v in Lcg.items()}
lt = {k: st.mean(float(r["cpu"]) for r in v) for k, v in Lcg.items()}
ls = {k: st.mean(float(r["support_avg"]) for r in v) for k, v in Lcg.items()}
li = {k: st.mean(float(r["items_supported_pct"]) for r in v) for k, v in Lcg.items()}
d = load("ind_B"); inst = complete(d, ["B"]); assert len(inst) == 160
indB = Cfg(d, inst, "B")
cellb = collections.defaultdict(list)
for k, i in enumerate(inst):
    c, n, _ = i[1:].split("_"); cellb[(int(c), int(n))].append(indB.bins[k])
NB = (500, 1000, 1500, 2000)
def pairrow(c):
    ours, lcg = [st.mean(cellb[(c, n)]) for n in NB], [lc[(c, n)] for n in NB]
    o = [("\\textbf{%s}" % fnum(a, 1)) if a < b - 1e-9 else fnum(a, 1) for a, b in zip(ours, lcg)]
    l = [("\\textbf{%.4g}" % b) if b < a - 1e-9 else ("%.4g" % b) for a, b in zip(ours, lcg)]
    return f"{c} & " + " & ".join(o) + " & " + " & ".join(l) + "\\\\"
rows = [pairrow(c) for c in (1, 2, 3, 4)]
big = [(c, n) for c in (1, 2, 3, 4) for n in NB]
small = [(c, n) for c in (1, 2, 3, 4) for n in (50, 100, 150, 200)]
sb = sum(5 * st.mean(cellb[k]) for k in big); sl = sum(5 * lc[k] for k in big)
ss = sum(5 * st.mean(cellb[k]) for k in small); ssl = sum(5 * lc[k] for k in small)
t_ours = st.mean([indB.time[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) >= 500])
t_lcga = st.mean([lt[k] for k in big])
def two(a, b): return f"\\multicolumn{{4}}{{c}}{{{fnum(a)}}} & \\multicolumn{{4}}{{c}}{{{fnum(b)}}}"
rows.append("\\midrule")
rows.append("Sum, $n\\ge 500$ (80 instances) & " + two(sb, sl) + "\\\\")
rows.append("Sum, $n<500$ (80 instances) & " + two(ss, ssl) + "\\\\")
rows.append("Sum, all sizes (160 instances) & " + two(sb + ss, sl + ssl) + "\\\\")
rows.append("\\midrule")
rows.append("Time per instance, $n\\ge 500$ (s)$^\\dagger$ & \\multicolumn{4}{c}{" + fnum(t_ours) + "} & \\multicolumn{4}{c}{" + fnum(scaled(t_lcga, "LCGA"), 0) + "}\\\\")
summary["ind_table"] = dict(sum_big=(sb, sl), sum_small=(ss, ssl), sum_all=(sb + ss, sl + ssl), time=(t_ours, t_lcga, scaled(t_lcga, "LCGA")))
write("v2_ind.tex", "\\begin{tabular}{@{}lrrrrrrrr@{}}\n\\toprule\n & \\multicolumn{4}{c}{Ours (B)} & \\multicolumn{4}{c}{LCGA}\\\\\n\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nClass & $n=500$ & 1000 & 1500 & 2000 & $n=500$ & 1000 & 1500 & 2000\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
small = [(c, n) for c in (1, 2, 3, 4) for n in NS]
ssm = sum(5 * st.mean(cellb[k]) for k in small); sls = sum(5 * lc[k] for k in small)
cntbig = cnt([st.mean(cellb[k]) - lc[k] for k in big]); cntsmall = cnt([st.mean(cellb[k]) - lc[k] for k in small])
tbig = st.mean([indB.time[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) >= 500]); tsmall = st.mean([indB.time[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) < 500])
# prueba pareada frente a LCGA en las instancias cuya cota coincide con la de las Tablas A.1-A.4 (la correspondencia de las demas no es segura)
Lrow = {(int(r["class"]), int(r["n"]), int(r["inst"])): r for v in Lcg.values() for r in v}
pa, pl, pbig = [], [], []
for k, i in enumerate(inst):
    c_, n_, j_ = map(int, i[1:].split("_")); r = Lrow[(c_, n_, j_)]
    if abs(float(d[i][0]["lb"]) - float(r["lb_L2"])) < 1e-9:
        pa.append(indB.bins[k]); pl.append(float(r["bins"])); pbig.append(n_ >= 500)
def pair_stats(sel):
    a_ = [x for x, s_ in zip(pa, sel) if s_]; b_ = [x for x, s_ in zip(pl, sel) if s_]
    return dict(n=len(a_), ours=sum(a_), lcga=sum(b_), better=sum(x < y - 1e-9 for x, y in zip(a_, b_)), worse=sum(x > y + 1e-9 for x, y in zip(a_, b_)), p=wil([x - y for x, y in zip(a_, b_)]))
summary["ind_paired"] = {"all": pair_stats([True] * len(pa)), "big": pair_stats(pbig)}
print("pareada vs LCGA:", summary["ind_paired"])
summary["ind"] = dict(big=(sb, sl, cntbig, tbig, st.mean(lt[k] for k in big)), small=(ssm, sls, cntsmall, tsmall, st.mean(lt[k] for k in small)), total=(sb + ssm, sl + sls),
                      seeds=indB.seed, support_lcga=(st.mean(ls[k] for k in big), st.mean(li[k] for k in big)), mimp=sum("improved 1" in t for ms in indB.milp for t in ms))

d = load("ind_support"); cfg = ["None", "A50", "A70", "A85", "Full"]; inst = complete(d, cfg); assert len(inst) == 160
sup = {c: Cfg(d, inst, c) for c in cfg}
# la fila del 70 % es la configuracion B: se usan las corridas principales (ind_B) para que coincida con las demas tablas
dB = load("ind_B"); assert all(i in dB for i in inst)
sup["A70"] = Cfg(dB, inst, "B")
labels = {"None": "No requirement", "A50": "50\\%", "A70": "70\\% (B)", "A85": "85\\%", "Full": "Full support"}
# apoyo real (semilla 1): archivo analisis_ind_apoyo_real.txt
real = {}
p = os.path.join(R, "analisis_ind_apoyo_real.txt")
if os.path.exists(p):
    import re
    for line in open(p, encoding="utf-8-sig", errors="replace"):
        m_ = re.match(r"(\S+)\s+soluciones\s+\d+\s+cajas\s+\d+\s+apoyo medio ([\d.]+)%\s+cajas con >=70% ([\d.]+)%", line)
        if m_: real[m_.group(1)] = (float(m_.group(2)), float(m_.group(3)))
rows = []
for c in cfg:
    a = sup[c]
    dd, bt, wr, p_ = diff(a, sup["A70"])
    rs = real.get("B" if c == "A70" else c)
    rtxt = f"{fnum(rs[0])} & {fnum(rs[1])}" if rs else "--- & ---"
    rel = 100.0 * dd / sup["A70"].total
    chg = "---" if c == "A70" else f"{fdiff(dd)} ({fdiff(rel)}\\%)"
    lab = labels[c].replace(" (B)", " (configuration B)")
    rows.append(f"{lab} & {pm(a.total, a.sd)} & {chg} & {rtxt} & {fnum(a.t)}\\\\")
allk = list(Lcg.keys()); assert len(allk) == 32
lcga_tot = sum(5 * lc[k] for k in allk); lcga_d = lcga_tot - sup["A70"].total
rows.append("\\midrule")
rows.append(f"LCGA \\citep{{Elhedhli2019}}, as reported$^\\S$ & {fnum(lcga_tot)} & {fdiff(lcga_d)} ({fdiff(100.0 * lcga_d / sup['A70'].total)}\\%) & "
            f"{fnum(st.mean(ls[k] for k in allk))} & {fnum(st.mean(li[k] for k in allk))} & {fnum(scaled(st.mean(lt[k] for k in allk), 'LCGA'))}\\\\")
summary["support_lcga_all"] = (lcga_tot, st.mean(ls[k] for k in allk), st.mean(li[k] for k in allk))
write("v2_support.tex", "\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\nSupport required & Bins & Change vs.\\ 70\\% & Mean support (\\%) & Boxes $\\ge 70\\%$ (\\%) & Time (s)\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
cntsup = {c: cnt([st.mean([sup[c].bins[k] for k, i in enumerate(inst) if key == tuple(map(int, i[1:].split("_")[:2]))]) - lc[key] for key in big]) for c in cfg}
summary["support"] = {c: (sup[c].total, sup[c].sd, cntsup[c], diff(sup[c], sup["A70"])) for c in cfg}
summary["support_real"] = real

# ------------------------------------------------------------------ figura de la curva (coordenadas)
co = curves["curve_orig"][2]
def coords(kind):
    return " ".join(f"({co[f'{kind}{b}'].t:.2f},{co[f'{kind}{b}'].total:.1f}) +- (0,{co[f'{kind}{b}'].sd:.1f})" for b in BUD5)
write("v2_fig_curve.tex", "\\addplot[only marks,mark=*,mark size=2.2pt,error bars/.cd,y dir=both,y explicit] coordinates {" + coords("A") + "};\n\\addlegendentry{A}\n"
      "\\addplot[only marks,mark=triangle*,mark size=2.6pt,error bars/.cd,y dir=both,y explicit] coordinates {" + coords("S") + "};\n\\addlegendentry{squeaky wheel alone}\n"
      f"\\addplot[only marks,mark=square*,mark size=2.2pt,error bars/.cd,x dir=plus,x explicit] coordinates {{({scaled(t_brkga, 'BRKGA'):.1f},7258) +- ({t_brkga_core - scaled(t_brkga, 'BRKGA'):.1f},0)}};\n\\addlegendentry{{BRKGA}}\n"
      f"\\addplot[only marks,mark=diamond*,mark size=2.8pt] coordinates {{({scaled(30.0, 'SD'):.1f},7269)}};\n\\addlegendentry{{space defragmentation}}\n"
      f"\\addplot[only marks,mark=pentagon*,mark size=2.6pt] coordinates {{({scaled(150.0, 'GVND'):.1f},7286)}};\n\\addlegendentry{{GVND}}\n"
      f"\\addplot[only marks,mark=star,mark size=3pt] coordinates {{({scaled(3.17, 'LCGA'):.1f},7284)}};\n\\addlegendentry{{LCGA}}\n")

import json
with open(os.path.join(R, "resumen_v2.json"), "w") as f:
    json.dump(summary, f, indent=1, default=str)
print("tablas escritas en", OUT)
for k in ("brkga",):
    for g, v in summary[k].items(): print(g, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()})
print("rot_time_by_n", {n: [round(x, 1) for x in v] for n, v in summary["rot_time_by_n"].items()}, "rotcnt", summary["rotcnt"])
print("ind", summary["ind"]); print("support", summary["support"]); print("support_real", real)
print("comp_swo", summary["comp_swo"])
for k, v in summary["val"].items(): print("val", k, [round(x, 3) if isinstance(x, float) else x for x in v])
for k, v in summary["effect"].items(): print("effect", k, [round(x, 4) if isinstance(x, float) else x for x in v])
for k, v in summary["outcome"].items(): print("outcome", k, v)
