#!/usr/bin/env python3
"""Target runner de irace para BSG_BPP.

irace lo llama como: target-runner.py <configID> <instanceID> <seed> <instance> [<bound>] <parametros...>
Escenario B (industriales): corre BSG_BPP con presupuesto total fijo (--budget 30), la regla de Lim et al., 70% de
apoyo y recombinacion por particion; el validador revisa tambien el apoyo, valida la solucion con el validador independiente y escribe el costo (numero de
contenedores) en la salida estandar. Una solucion invalida o un error terminan con codigo distinto de cero para que
irace lo informe. BPP_EXE elige el ejecutable (por defecto build/BSG_BPP del repositorio)."""
import os
import re
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
EXE = os.environ.get("BPP_EXE", os.path.join(REPO, "build", "BSG_BPP.exe" if os.name == "nt" else "BSG_BPP"))
FIXED = ["--budget", "30", "--swo_lim", "--support", "area", "--partition",
         "--alpha", "0.2884", "--beta", "3.4185", "--gamma", "0.8542", "-p", "0.0115"]  # VCS elegido por el escenario A
VALIDATE = ["--support", "0.7"]


def main():
    _cfg, _iid, seed, instance = sys.argv[1:5]
    params = sys.argv[5:]
    if params and not params[0].startswith("--"):  # irace pasa la cota solo si se configura boundMax
        params = params[1:]
    inst = instance if os.path.isabs(instance) else os.path.join(REPO, instance)
    with tempfile.TemporaryDirectory() as tmp:
        sol = os.path.join(tmp, "sol.csv")
        r = subprocess.run([EXE, inst, "--seed", seed, "-o", sol] + FIXED + params, capture_output=True, text=True)
        m = re.search(r"^n_bins (\d+)", r.stdout, re.M)
        if r.returncode != 0 or not m:
            sys.exit(f"BSG_BPP failed: {r.stderr.strip()[-300:]}")
        v = subprocess.run([sys.executable, "-I", os.path.join(REPO, "problems", "clp", "validate_bpp.py"), inst, sol] + VALIDATE,
                           capture_output=True, text=True)
        if v.returncode != 0 or v.stdout.strip() != m.group(1):
            sys.exit(f"invalid solution: {v.stderr.strip()[-300:]}")
    print(m.group(1))


if __name__ == "__main__":
    main()
