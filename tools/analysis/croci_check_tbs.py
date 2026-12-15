r"""Revisa las soluciones que publican Croci et al. (2026) para sus instancias industriales (solutions/e80/k10 de su repositorio, ancho de haz 10)
con variantes del modelo de capacidad de carga: tolerancia vertical de 0 o 10 mm para decidir que cajas apoyan a otra, reparto normalizado por el area
apoyada (norm) o por el area de la base, y propagacion de la carga recibida hacia abajo (prop, grafo de Gzara et al. 2020) o solo el peso de las cajas
en contacto directo. Imprime, para cada variante, las cajas que reciben mas que su capacidad y la peor razon carga/capacidad.

uso: python croci_check_tbs.py <carpeta instances/e80> <carpeta solutions/e80/k10>"""
import csv, os, sys
src, sol = sys.argv[1], sys.argv[2]
data=[]
for fn in sorted(os.listdir(sol)):
    info={}
    for r in csv.DictReader(open(os.path.join(src,fn))):
        if r["item"]=="bin": continue
        info[r["item"]]=(int(r["width"]),int(r["depth"]),int(r["height"]),float(r["weight"]),float(r["maxload"]))
    P={}
    for r in csv.DictReader(open(os.path.join(sol,fn))):
        w,d,h,wt,cap=info[r["item"]]; o=r["orientation"]
        dims={"WDH":(w,d,h),"DWH":(d,w,h)}[o]
        x,y,z=int(r["x"]),int(r["y"]),int(r["z"])
        P.setdefault(r["bin"],[]).append([x,y,z,x+dims[0],y+dims[1],z+dims[2],wt,cap])
    data+=list(P.values())
def run(tol, norm, prop, own):
    tv=0; worst=0
    for B in data:
        order=sorted(range(len(B)),key=lambda i:-B[i][2]); load=[0.0]*len(B)
        for i in order:
            p=B[i]
            if p[2]==0: continue
            sup=[]
            for j,q in enumerate(B):
                if j!=i and p[2]-tol<=q[5]<=p[2]:
                    a=max(0,min(p[3],q[3])-max(p[0],q[0]))*max(0,min(p[4],q[4])-max(p[1],q[1]))
                    if a>0: sup.append((j,a))
            A=sum(a for _,a in sup) if norm else (p[3]-p[0])*(p[4]-p[1])
            if A==0: continue
            for j,a in sup: load[j]+=(p[6]+(load[i] if prop else 0))*a/A
        for i in range(len(B)):
            L=load[i]+(B[i][6] if own else 0)
            if L>B[i][7]+1e-9: tv+=1; worst=max(worst,L/B[i][7])
    return tv, worst
for tol in (0,10):
    for norm in (True,False):
        for prop in (True,False):
            print("tol",tol,"norm",norm,"prop",prop, run(tol,norm,prop,False))
