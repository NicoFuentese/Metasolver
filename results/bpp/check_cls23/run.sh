#!/bin/bash
# Diagnostico: por que la configuracion A (irace, plan v2) queda peor que la version anterior en las clases 2 y 3.
# Tres configuraciones con el mismo presupuesto total (--budget 100) en las 80 instancias originales de las clases 2 y 3,
# semillas 1 y 2, en la misma maquina y con el mismo ejecutable:
#   A        configuracion ajustada por irace (Tabla 1 del paper)
#   OldLim   valores anteriores (kappa=2, tau=0.02, VCS por defecto, f_min 0.98, N_max 500, sin harvest) con la regla de Lim
#   OldOurs  los mismos valores con la regla anterior (multiplicativa con ruido), es decir Quality de la version anterior
#   OldBal   Balanced anterior exacto: -T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60, regla anterior
#   OldBalLim  lo mismo con la regla de Lim
# uso: BSG_BIN=<ejecutable> run.sh <dir> <procesos>
dir=$1; procs=$2
root=$(cd "$(dirname "$0")/../../.." && pwd)
export BSG_BIN ROOT=$root DIR=$dir CFGS
mkdir -p "$dir/sol"
[ -f "$dir/runs.csv" ] || echo "config,seed,instance,bins,lb,swo,time,valid" > "$dir/runs.csv"
echo "$(date -Iseconds) commit $(git -C "$root" rev-parse --short HEAD) md5 $(md5sum "$BSG_BIN" | cut -d' ' -f1)" >> "$dir/version.txt"
run(){
	cfg=$1; seed=$2; c=$3; n=$4; i=$5; name=c${c}_${n}_${i}
	grep -q "^$cfg,$seed,$name," "$DIR/runs.csv" && return
	f=$ROOT/problems/clp/benchs/MPV/original/class$c/$n.txt
	case $cfg in
		A) o="--budget 100 --swo_lim --kappa 1.5547 -t 0.0033 --alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115 --min_fr 1.0 --max_bl 997 --harvest 8 --harvest_thr 0.8947";;
		OldLim) o="--budget 100 --swo_lim";;
		OldOurs) o="--budget 100";;
		OldBal) o="-T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60";;
		OldBalLim) o="-T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60 --swo_lim";;
	esac
	sol=$DIR/sol/${cfg}_s${seed}_$name.csv
	out=$("$BSG_BIN" "$f" -i "$i" --seed "$seed" -o "$sol" $o 2>&1 | grep "^n_bins")
	v=$(python3 -I "$ROOT/problems/clp/validate_bpp.py" "$f" "$sol" -i "$i" 2>&1 | tail -1)
	echo "$out" | awk -v cfg=$cfg -v s=$seed -v name=$name -v v="$v" '{print cfg","s","name","$2","$4","$8","$12","v}' >> "$DIR/runs.csv"
}
export -f run
for s in 1 2; do for c in 2 3; do for n in 50 100 150 200; do for i in $(seq 1 10); do for cfg in ${CFGS:-A OldLim OldOurs}; do
	echo "$cfg $s $c $n $i"; done; done; done; done; done | xargs -P "$procs" -L 1 bash -c 'run "$@"' _
