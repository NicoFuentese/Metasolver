"""A con --budget igual al tiempo escalado de BRKGA en cada celda (plan v2, paso 4). Dos columnas de tiempo de Goncalves y Resende (2013, Tabla 8):
BRKGA_T200 (200 generaciones) y BRKGA_aT (tiempo hasta la mejor solucion); B = tiempo * 1215/3741 (PassMark de un hilo: i7-2630QM / i5-14400), con
piso de 0.05 s. 32 celdas (8 clases x 4 tamanos), 10 instancias por celda, 3 semillas; cada celda es la suma de las 10 instancias de la media
de las semillas. Se compara con BRKGA (aNB, el que da 7258), Mahvash et al. y los demas metodos de la Tabla 8. Uso: python an_brkga.py [carpeta]"""
import csv, os, statistics as st, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns", "v2")


def read(path):
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        rd = csv.reader(l for l in fh if not l.startswith("#"))
        hdr = next(rd)
        return {(int(r[0]), int(r[1])): dict(zip(hdr, r)) for r in rd}


gon = read(os.path.join(REPO, "problems", "clp", "benchs", "MPV", "literature_goncalves2013.csv"))
mah = read(os.path.join(HERE, "literature", "mahvash_table2.csv"))
CLASSES, NS = (1, 2, 3, 4, 5, 6, 7, 8), (50, 100, 150, 200)


def budget(t):
    return max(0.05, round(t * 1215 / 3741, 2))


def cell(col, c, n):
    """(suma de bins de las 10 instancias [media de semillas], tiempo medio, bins por semilla) o None"""
    per = {}
    ts = []
    for s in (1, 2, 3):
        p = os.path.join(R, f"brkga_{col}_c{c}_n{n}_s{s}.csv")
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                if r["A_valid"] != "True" or not r["A_bins"].isdigit():
                    return None
                per.setdefault(r["instance"], []).append(int(r["A_bins"]))
                ts.append(float(r["A_time"]))
    if len(per) != 10 or any(len(v) != 3 for v in per.values()):
        return None
    seeds = [sum(v[k] for v in per.values()) for k in range(3)]
    return sum(st.mean(v) for v in per.values()), st.mean(ts), seeds


def cmp(a, b):
    d = round(a - b, 3)
    return "lower" if d < -0.05 else ("higher" if d > 0.05 else "equal")


for col in ("T200", "aT"):
    print(f"\n===== A con B = tiempo de BRKGA_{col} * 1215/3741 =====")
    print("clase    n  B(s)  t_A(s)  BRKGA_t  |   A   BRKGA  Mahv  TS3  GVND  |  A-BRKGA  A-Mahv  A-GVND")
    tot = collections.defaultdict(float)
    cnt = collections.defaultdict(lambda: collections.Counter())
    cells = {}
    sd_seed = [0, 0, 0]
    for c in CLASSES:
        for n in NS:
            g = gon[(c, n)]
            b = budget(float(g["BRKGA_" + col]))
            v = cell(col, c, n)
            if v is None:
                print(f"c{c} n{n}: INCOMPLETA"); continue
            sums, tA, seeds = v
            for k in range(3): sd_seed[k] += seeds[k]
            lit = {k: (10 * float(g[k]) if g.get(k, "") != "" else None) for k in ("BRKGA_aNB", "TS3", "GVND", "TS2P", "GLS")}
            mv = 10 * float(mah[(c, n)]["CG"])
            cells[(c, n)] = (sums, tA, b)
            tot["A"] += sums; tot["BRKGA"] += lit["BRKGA_aNB"]; tot["Mahvash"] += mv; tot["time"] += tA; tot["Tb"] += float(g["BRKGA_" + col])
            tot["B"] += b
            if lit["GVND"] is not None: tot["GVND"] += lit["GVND"]; tot["A_gvnd"] += sums
            if lit["TS3"] is not None: tot["TS3"] += lit["TS3"]
            cnt["BRKGA"][cmp(sums, lit["BRKGA_aNB"])] += 1
            cnt["Mahvash"][cmp(sums, mv)] += 1
            if lit["GVND"] is not None: cnt["GVND"][cmp(sums, lit["GVND"])] += 1
            print(f"c{c} {n:5d} {b:5.2f} {tA:6.2f} {float(g['BRKGA_' + col]):7.1f}  | {sums:6.1f} {lit['BRKGA_aNB']:6.1f} {mv:5.1f} "
                  f"{lit['TS3'] if lit['TS3'] is not None else float('nan'):5.1f} {lit['GVND'] if lit['GVND'] is not None else float('nan'):5.1f}  | "
                  f"{sums-lit['BRKGA_aNB']:+7.1f} {sums-mv:+7.1f} {(sums-lit['GVND']) if lit['GVND'] is not None else float('nan'):+7.1f}")
    # totales por conjunto de clases
    for name, cls in (("clases 1,4-8", (1, 4, 5, 6, 7, 8)), ("clases 2,3", (2, 3)), ("8 clases", CLASSES)):
        a = sum(cells[(c, n)][0] for c in cls for n in NS if (c, n) in cells)
        br = sum(10 * float(gon[(c, n)]["BRKGA_aNB"]) for c in cls for n in NS if (c, n) in cells)
        mv = sum(10 * float(mah[(c, n)]["CG"]) for c in cls for n in NS if (c, n) in cells)
        tA = st.mean([cells[(c, n)][1] for c in cls for n in NS if (c, n) in cells])
        tb = st.mean([float(gon[(c, n)]["BRKGA_" + col]) for c in cls for n in NS if (c, n) in cells])
        bb = st.mean([cells[(c, n)][2] for c in cls for n in NS if (c, n) in cells])
        print(f"TOTAL {name:13s}: A {a:8.1f} | BRKGA {br:7.0f} ({a-br:+.1f}) | Mahvash {mv:7.0f} ({a-mv:+.1f}) | "
              f"t medio A {tA:.1f} s, B medio {bb:.1f} s, BRKGA {tb:.1f} s")
    for k in ("BRKGA", "Mahvash", "GVND"):
        print(f"celdas A vs {k}: " + ", ".join(f"{x} {cnt[k][x]}" for x in ("lower", "equal", "higher")))
    for name, cls in (("clases 1,4-8", (1, 4, 5, 6, 7, 8)), ("clases 2,3", (2, 3))):
        ids = [(c, n) for c in cls for n in NS if (c, n) in cells]
        seeds = [0, 0, 0]
        for (c, n) in ids:
            sv = cell(col, c, n)[2]
            for k in range(3): seeds[k] += sv[k]
        print(f"A por semilla ({name}): {seeds}  sd {st.stdev(seeds):.1f}")
