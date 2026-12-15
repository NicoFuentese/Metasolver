r"""Compara la configuracion B con Tetris Beam Search (Croci et al. 2026, Tabla 7) en sus 30 instancias industriales: con rotacion solo
en torno al eje vertical (--rot_z, columna "restricted") y con las seis orientaciones (--rot, columna "all"). Revisa tambien el peso de
cada pallet de B contra el limite del pallet (2000 kg), que B no considera, con las soluciones guardadas (--keep-sol) y los archivos
<id>.weights de tools/instances/convert_croci_e80.py.

Con un tercer argumento (prefijo, por ejemplo croci_e80lb) se analizan las corridas <prefijo>_rotz_s1 y <prefijo>_rot_s1.

uso: python an_croci_e80.py <carpeta de resultados> <carpeta de instancias convertidas> [prefijo]"""
import csv
import json
import os
import statistics as st
import sys

from scipy.stats import wilcoxon

res_dir, inst_dir = sys.argv[1], sys.argv[2]
pre = sys.argv[3] if len(sys.argv) > 3 else "croci_e80"
HERE = os.path.dirname(os.path.abspath(__file__))
PM_OURS, PM_TBS = 3741.0, 2533.0
LIMIT = 2000.0
tbs = {r["instance"]: r for r in csv.DictReader(l for l in open(os.path.join(HERE, "literature", "croci2026_table7.csv")) if not l.startswith("#"))}
summary = {}
for name, col in ((pre + "_rotz_s1", "restricted"), (pre + "_rot_s1", "all")):
    path = os.path.join(res_dir, name + ".csv")
    if not os.path.exists(path): continue
    ours = {r["instance"]: r for r in csv.DictReader(open(path)) if r.get("B_valid") == "True"}
    ids = sorted(set(ours) & set(tbs))
    if not ids: continue
    a = [int(ours[i]["B_bins"]) for i in ids]; b = [int(tbs[i]["bins_" + col]) for i in ids]
    d = [x - y for x, y in zip(a, b)]
    p = wilcoxon(d).pvalue if any(d) else 1.0
    # peso por pallet
    heavy, pallets, maxw = 0, 0, 0.0
    for i in ids:
        w = [float(x) for x in open(os.path.join(inst_dir, i + ".weights"))]
        sol = os.path.join(res_dir, name + "_sol", "%s_B.csv" % i)
        if not os.path.exists(sol): continue
        load = {}
        for ln in open(sol).read().strip().split("\n")[1:]:
            f = ln.split(";"); load[f[0]] = load.get(f[0], 0.0) + w[int(f[1])]
        pallets += len(load); heavy += sum(v > LIMIT for v in load.values()); maxw = max(maxw, max(load.values()))
    to = st.mean(float(ours[i]["B_time"]) for i in ids); tt = st.mean(float(tbs[i]["time_" + col]) for i in ids)
    e = dict(instances=len(ids), ours=st.mean(a), tbs=st.mean(b), better=sum(x < 0 for x in d), worse=sum(x > 0 for x in d), p=p,
             t_ours=to, t_tbs=tt, t_tbs_scaled=tt * PM_TBS / PM_OURS, pallets=pallets, over_limit=heavy, max_weight=maxw)
    summary[col] = e
    print("%-10s m=%d B=%.2f TBS=%.2f (%.1f%%) mejor %d peor %d p=%.2g | t B=%.1f s TBS=%.1f s (%.1f escalado) | pallets %d sobre %g kg: %d (max %.0f kg)" % (
        col, len(ids), e["ours"], e["tbs"], 100 * (e["ours"] - e["tbs"]) / e["tbs"], e["better"], e["worse"], p, to, tt, e["t_tbs_scaled"], pallets, LIMIT, heavy, maxw))
json.dump(summary, open(os.path.join(res_dir, pre + "_summary.json"), "w"), indent=1)
