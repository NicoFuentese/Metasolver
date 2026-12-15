r"""Convierte las 30 instancias industriales de Croci et al. (2026, EJOR 332:31-51; repositorio
https://github.com/Daddeee/tetris-beam-search-instances, carpeta instances/e80) al formato de BSG_BPP: linea "n L W H" y luego una linea
"l w h" por caja (la tercera dimension es la altura). Cada archivo de origen es un CSV con columnas item,quantity,width,depth,height,weight,
maxload; la fila "bin" da el pallet (1200 x 800 x 2000 mm, 2000 kg). Junto a cada instancia se escribe <id>.weights con el peso de cada caja,
en el orden de las cajas, para revisar despues el peso de cada pallet (BSG_BPP no lo considera).

Con --lb, cada linea de caja lleva ademas el peso y la capacidad de carga ("l w h weight maxload"), para BSG_BPP --load_bearing.

uso: python convert_croci_e80.py <carpeta instances/e80> <destino> [--lb]"""
import csv
import os
import sys

src, dst = sys.argv[1], sys.argv[2]
lb = "--lb" in sys.argv
os.makedirs(dst, exist_ok=True)
for fn in sorted(os.listdir(src)):
    if not fn.endswith(".csv"): continue
    boxes, weights, binrow = [], [], None
    for r in csv.DictReader(open(os.path.join(src, fn))):
        if r["item"] == "bin": binrow = r; continue
        q = int(r["quantity"])
        box = (int(r["width"]), int(r["depth"]), int(r["height"]))
        boxes += [box + (r["weight"], r["maxload"]) if lb else box] * q
        weights += [float(r["weight"])] * q
    L, W, H = int(binrow["width"]), int(binrow["depth"]), int(binrow["height"])
    jid = "e80_" + fn[:-4]
    with open(os.path.join(dst, jid + ".txt"), "w") as out:
        out.write("%d %d %d %d\n" % (len(boxes), L, W, H))
        out.writelines(("%d %d %d %s %s\n" if lb else "%d %d %d\n") % b for b in boxes)
    with open(os.path.join(dst, jid + ".weights"), "w") as out:
        out.writelines("%g\n" % w for w in weights)
    print(jid, len(boxes), L, W, H, "max weight", binrow["weight"])
