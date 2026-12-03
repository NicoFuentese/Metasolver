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
write("v2_brkga.tex", "\\begin{tabular}{@{}lrrrrrccc@{}}\n\\toprule\n & \\multicolumn{2}{c}{A with $T=$ time of BRKGA} & \\multicolumn{3}{c}{Published totals} & \\multicolumn{3}{c}{Cells: A below/equal/above}\\\\\n"
      "\\cmidrule(lr){2-3}\\cmidrule(lr){4-6}\\cmidrule(lr){7-9}\n & Bins & Time (s) & BRKGA & Mahvash & GVND & BRKGA & Mahvash & GVND\\\\\n\\midrule\n"
      + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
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

# tabla de comparacion con la literatura (totales)
def lit_row(name, v145, v23, v8, time):
    f = lambda v: "---" if v is None else fnum(v, 0)
    return f"{name} & {f(v145)} & {f(v23)} & {f(v8)} & {time}\\\\"
rows = []
for b in (4, 14, 40, 100):
    a = curves["curve_orig"][2][f"A{b}"]; a2 = curves["curve_cls23"][2][f"A{b}"]
    rows.append(f"A, $T={b}$ s (ours) & {pm(a.total, a.sd)} & {pm(a2.total, a2.sd)} & {fnum(a.total + a2.total)} & {fnum(st.mean(a.time + a2.time) if False else (a.t * 240 + a2.t * 80) / 320)} s\\\\")
rows.append("\\midrule")
rows.append(lit_row("Mahvash et al.", 7252, 2514, 9766, "not reported"))
rows.append(lit_row("BRKGA", 7258, 2519, 9777, f"{fnum(brk['Classes 1 and 4--8']['tbr'])} s ({fnum(brk['Classes 1 and 4--8']['bt'])} s scaled)$^\\ast$"))
rows.append(lit_row("GVND", 7286, 2527, 9813, "150 s"))
rows.append(lit_row("Space defragmentation", 7269, 2526, 9795, "30 s"))
rows.append(lit_row("LCGA", 7284, None, None, "3.17 s (1.4 s scaled)"))
write("v2_lit.tex", "\\begin{tabular}{@{}lrrrl@{}}\n\\toprule\nMethod & Classes 1, 4--8 & Classes 2, 3 & Eight classes & Time per instance\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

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
rows.append(lit_row("Mahvash et al. (CG)", litsum(mah1, "CG", G145), litsum(mah1, "CG", (2, 3)), litsum(mah1, "CG", CLASSES), "8 to 836 s per size"))
rows.append(lit_row("BRKGA$^\\dagger$", litsum(mah1, "BRKGA", G145), litsum(mah1, "BRKGA", (2, 3)), litsum(mah1, "BRKGA", CLASSES), "---"))
write("v2_rot.tex", "\\begin{tabular}{@{}lrrrl@{}}\n\\toprule\nConfiguration & Classes 1, 4--8 & Classes 2, 3 & Eight classes & Time per instance\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
summary["rot"] = {p: {c: (rot[p][2][c].total, rot[p][2][c].sd, rot[p][2][c].t) for c in rot[p][2]} for p in rot}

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

# ------------------------------------------------------------------ 4. efecto de la recombinacion por conjunto
sets = []
d = load("blind"); cf = [f"A{b}" for b in BUD3] + [f"S{b}" for b in BUD3]; inst = complete(d, cf)
blind = (d, inst, {c: Cfg(d, inst, c) for c in cf}); assert len(inst) == 128
d = load("large"); inst = complete(d, cf)
large = (d, inst, {c: Cfg(d, inst, c) for c in cf}); assert len(inst) == 36
sets = [("Original, classes 1 and 4--8 (240)", curves["curve_orig"][2], 3), ("Original, classes 2 and 3 (80)", curves["curve_cls23"][2], 3),
        ("Blind set (128)", blind[2], 3), ("Large, $n=500, 1000$ (36)", large[2], 3),
        ("Rotations, classes 1 and 4--8 (240)", rot["rot_orig"][2], 3), ("Rotations, classes 2 and 3 (80)", rot["rot_cls23"][2], 3)]
rows = []
effect = {}
for name, m, _ in sets:
    cells = []
    for b in BUD3:
        dd, bt, wr, p = diff(m[f"A{b}"], m[f"S{b}"])
        cells.append(f"{fdiff(dd)} ({bt}/{wr}, {fp(p)})")
        effect[(name, b)] = (dd, bt, wr, p)
    rows.append(f"{name} & " + " & ".join(cells) + "\\\\")
write("v2_sets.tex", "\\begin{tabular}{@{}lccc@{}}\n\\toprule\nSample (instances) & $T=4$ s & $T=14$ s & $T=100$ s\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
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
for name, (d, inst, m_) in (("Original, classes 1 and 4--8", curves["curve_orig"]), ("Original, classes 2 and 3", curves["curve_cls23"]), ("Blind set", blind), ("Large", large),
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
steps = [("ConsK1", None, "Construction, $\\kappa=1$"), ("ConsKA", "ConsK1", "Construction, $\\kappa=1.55$ ($\\kappa$ of A)"),
         ("Swo", "ConsKA", "+ squeaky wheel loop (limit 11.3 s)"), ("Recomb", "Swo", "+ recombination ($T=14$ s)"), ("Harvest", "Recomb", "+ harvest (= A, $T=14$ s)")]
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
write("v2_val.tex", "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\nSample & $T$ (s) & Previous & A & Diff. & Better/worse & $p$ & Diff. before recomb.\\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")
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
rows = []
for c in (1, 2, 3, 4):
    rows.append(f"{c} & " + " & ".join(fnum(st.mean(cellb[(c, n)]), 1) for n in (500, 1000, 1500, 2000)) + " & " + " & ".join(f"{lc[(c, n)]:.4g}" for n in (500, 1000, 1500, 2000)) + "\\\\")
big = [(c, n) for c in (1, 2, 3, 4) for n in (500, 1000, 1500, 2000)]
sb = sum(5 * st.mean(cellb[k]) for k in big); sl = sum(5 * lc[k] for k in big)
rows.append("\\midrule")
rows.append(f"Sum & \\multicolumn{{4}}{{c}}{{{fnum(sb)}}} & \\multicolumn{{4}}{{c}}{{{fnum(sl)}}}\\\\")
write("v2_ind.tex", "\\begin{tabular}{@{}lrrrrrrrr@{}}\n\\toprule\n & \\multicolumn{4}{c}{Ours (B)} & \\multicolumn{4}{c}{LCGA}\\\\\n\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nClass & 500 & 1000 & 1500 & 2000 & 500 & 1000 & 1500 & 2000\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
small = [(c, n) for c in (1, 2, 3, 4) for n in NS]
ssm = sum(5 * st.mean(cellb[k]) for k in small); sls = sum(5 * lc[k] for k in small)
cntbig = cnt([st.mean(cellb[k]) - lc[k] for k in big]); cntsmall = cnt([st.mean(cellb[k]) - lc[k] for k in small])
tbig = st.mean([indB.time[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) >= 500]); tsmall = st.mean([indB.time[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) < 500])
summary["ind"] = dict(big=(sb, sl, cntbig, tbig, st.mean(lt[k] for k in big)), small=(ssm, sls, cntsmall, tsmall, st.mean(lt[k] for k in small)), total=(sb + ssm, sl + sls),
                      seeds=indB.seed, support_lcga=(st.mean(ls[k] for k in big), st.mean(li[k] for k in big)), mimp=sum("improved 1" in t for ms in indB.milp for t in ms))

d = load("ind_support"); cfg = ["None", "A50", "A70", "A85", "Full"]; inst = complete(d, cfg); assert len(inst) == 160
sup = {c: Cfg(d, inst, c) for c in cfg}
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
    big_t = sum(a.bins[k] for k, i in enumerate(inst) if int(i[1:].split("_")[1]) >= 500)
    rows.append(f"{labels[c]} & {pm(a.total, a.sd)} & {fnum(big_t)} & {fdiff(dd) if c != 'A70' else '---'} & {fp(p_) if c != 'A70' else '---'} & {rtxt} & {fnum(a.t)}\\\\")
write("v2_support.tex", "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\nRequirement & Bins (160) & Bins ($n\\ge 500$) & Diff. & $p$ & Mean support (\\%) & Boxes $\\ge 70\\%$ (\\%) & Time (s)\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
cntsup = {c: cnt([st.mean([sup[c].bins[k] for k, i in enumerate(inst) if key == tuple(map(int, i[1:].split("_")[:2]))]) - lc[key] for key in big]) for c in cfg}
summary["support"] = {c: (sup[c].total, sup[c].sd, cntsup[c], diff(sup[c], sup["A70"])) for c in cfg}
summary["support_real"] = real

# ------------------------------------------------------------------ figura de la curva (coordenadas)
co = curves["curve_orig"][2]
def coords(kind):
    return " ".join(f"({co[f'{kind}{b}'].t:.2f},{co[f'{kind}{b}'].total:.1f}) +- (0,{co[f'{kind}{b}'].sd:.1f})" for b in BUD5)
write("v2_fig_curve.tex", "\\addplot[only marks,mark=*,mark size=2.2pt,error bars/.cd,y dir=both,y explicit] coordinates {" + coords("A") + "};\n\\addlegendentry{A}\n"
      "\\addplot[only marks,mark=triangle*,mark size=2.6pt,error bars/.cd,y dir=both,y explicit] coordinates {" + coords("S") + "};\n\\addlegendentry{squeaky wheel alone}\n"
      f"\\addplot[only marks,mark=square*,mark size=2.2pt] coordinates {{({brk['Classes 1 and 4--8']['bt']:.1f},7258)}};\n\\addlegendentry{{BRKGA, scaled time}}\n")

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
