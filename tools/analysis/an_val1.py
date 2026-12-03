import csv, glob, os, sys, statistics as st, math
from scipy.stats import wilcoxon
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results", "bpp", "campaigns")
def load(kind):
    data={}
    for s in (1,2,3):
        with open(f"{R}\\val1_{kind}_s{s}.csv",newline="") as f:
            for r in csv.DictReader(f):
                data.setdefault(r["instance"],[]).append(r)
    return data
cfgs=["Cur4","A4","Cur14","A14"]
for kind in ("orig","blind","large"):
    d=load(kind)
    inst=sorted(d)
    bad=0; m={c:{"bins":[], "swo":[], "time":[]} for c in cfgs}
    for i in inst:
        rows=d[i]
        ok=all(r[c+"_valid"]=="True" and r[c+"_bins"].isdigit() for r in rows for c in cfgs) and len(rows)==3
        if not ok: bad+=1; continue
        for c in cfgs:
            for k in ("bins","swo","time"):
                m[c][k].append(st.mean(float(r[f"{c}_{k}"]) for r in rows))
    print(f"== {kind}: {len(inst)-bad}/{len(inst)} instancias completas")
    for c in cfgs:
        print(f"  {c:6s} bins {sum(m[c]['bins']):9.1f}  swo {sum(m[c]['swo']):9.1f}  t {st.mean(m[c]['time']):6.2f}")
    for a,b in (("A4","Cur4"),("A14","Cur14")):
        for k in ("bins","swo"):
            x=[p-q for p,q in zip(m[a][k],m[b][k])]
            nz=[v for v in x if v!=0]
            p=wilcoxon(nz).pvalue if len(nz)>0 else float('nan')
            print(f"  {a}-{b} {k}: {sum(x):+.1f} (mejor {sum(v<0 for v in x)}, peor {sum(v>0 for v in x)}, p={p:.3g})")
# por semilla totales
for kind in ("orig","blind","large"):
    d=load(kind)
    for c in cfgs:
        tot=[0,0,0]
        for i in d:
            for s,r in enumerate(d[i]): tot[s]+=int(r[c+"_bins"])
        print(kind,c,tot)