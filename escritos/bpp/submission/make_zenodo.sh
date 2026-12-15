#!/usr/bin/env bash
# Arma el zip para el registro de Zenodo desde el commit indicado (por defecto HEAD) del repositorio.
# Deja fuera lo que no es del paper o no podemos redistribuir:
#   escritos/ (borradores de papers), results/server, problems/clp/benchs/ULD y BR (otros proyectos),
#   y todo lo que permite reconstruir las instancias industriales de Elhedhli et al. (2019):
#   results/bpp/campaigns/instances/ind_train (cajas remuestreadas) y results/bpp/ind_single/sol (soluciones con las medidas de las cajas).
# uso: bash make_zenodo.sh [commit] [salida.zip]
set -euo pipefail
REF=${1:-HEAD}
ROOT=$(git rev-parse --show-toplevel)
SHA=$(git -C "$ROOT" rev-parse --short=10 "$REF")
OUT=${2:-$ROOT/escritos/bpp/submission/out/BSG_BPP_${SHA}.zip}
mkdir -p "$(dirname "$OUT")"
git -C "$ROOT" archive --format=zip --prefix="BSG_BPP_${SHA}/" -o "$OUT" "$REF" -- . \
  ':(exclude)escritos' ':(exclude)results/server' \
  ':(exclude)problems/clp/benchs/ULD' ':(exclude)problems/clp/benchs/BR' \
  ':(exclude)results/bpp/campaigns/instances/ind_train' ':(exclude)results/bpp/ind_single/sol'
echo "$OUT ($(du -h "$OUT" | cut -f1), $(unzip -l "$OUT" | tail -1 | awk '{print $2}') archivos, commit $SHA)"
