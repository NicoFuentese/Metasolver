"""Diagnostico de las clases 2 y 3: la brecha de A frente a Mahvash viene de los parametros de irace o de la regla de Lim?
Campana diag_dev23_s{1,2} (80 instancias de DESARROLLO de las clases 2 y 3; presupuesto 14 s; ejecutable congelado del plan v2):
  A       parametros de irace, regla de Lim
  AMult   parametros de irace, regla multiplicativa anterior
  OldLim  parametros por defecto (kappa 2, VCS por defecto, K=10, theta=0.95), regla de Lim
  OldMult parametros por defecto, regla multiplicativa anterior
Comparaciones apareadas (Wilcoxon sobre medias por instancia): efecto de la regla (con cada juego de parametros) y de los parametros (con cada regla).
Uso: BPP_RESULTS=<carpeta con diag_dev23_s*.csv> python an_diag.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

cp = C.camp(None, "diag_dev23", seeds=(1, 2))
cfgs = ["A", "AMult", "OldLim", "OldMult"]
ins = C.common([cp], [cfgs])
errs = sum(len(e) for _, e in cp)
print("diag_dev23 (desarrollo, clases 2 y 3): %d instancias comunes, %d filas con ERROR, 2 semillas" % (len(ins), errs))
for c in cfgs:
    t = C.tots(cp, c, ins)
    print("  %-8s total %7.1f (por semilla %s)  t medio %.1f s  invalidas %d"
          % (c, sum(t) / len(t), ", ".join("%d" % x for x in t), C.tmean(cp, c, ins)[0], C.invalid(cp, c, ins)))
print("Efecto de la regla (Lim - multiplicativa; negativo = Lim usa menos contenedores)")
C.cmp(cp, "A", cp, "AMult", ins, "parametros de irace")
C.cmp(cp, "OldLim", cp, "OldMult", ins, "parametros por defecto")
print("Efecto de los parametros (irace - por defecto; negativo = irace usa menos contenedores)")
C.cmp(cp, "A", cp, "OldLim", ins, "regla de Lim")
C.cmp(cp, "AMult", cp, "OldMult", ins, "regla multiplicativa")
