#!/bin/bash
# Control de una sola construccion en las instancias industriales (Instance_CG, 160): configuracion B frente a la misma
# configuracion sin squeaky wheel (una construccion BSG secuencial con tau=2 s por contenedor, mas la recombinacion de su pool).
# Ambas en la misma maquina, semilla 1, apoyo de 70 % sobre el area de la base validado de forma independiente.
# uso: BSG_BIN=<ejecutable> run.sh <dir> <carpeta con cg_c*_*.txt (convert_instance_cg.py)> <procesos>
dir=$1; inst=$2; procs=$3
root=$(cd "$(dirname "$0")/../../.." && pwd)
export BSG_BIN ROOT=$root DIR=$dir INST=$inst
mkdir -p "$dir/sol"
[ -f "$dir/runs.csv" ] || echo "config,seed,instance,bins,lb,swo,time,valid" > "$dir/runs.csv"
echo "$(date -Iseconds) commit $(git -C "$root" rev-parse --short HEAD) md5 $(md5sum "$BSG_BIN" | cut -d' ' -f1)" >> "$dir/version.txt"
run(){
	cfg=$1; seed=$2; name=$3
	grep -q "^$cfg,$seed,$name," "$DIR/runs.csv" && return
	f=$INST/$name.txt
	BF="--swo_lim --support area --partition --kappa 1 -t 2 --alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115 --min_fr 0.98 --max_bl 500"
	case $cfg in
		B) o="--budget 30 $BF";;
		Single) o="--budget 30 --no_swo --no_improve $BF";;
	esac
	sol=$DIR/sol/${cfg}_s${seed}_$name.csv
	out=$("$BSG_BIN" "$f" --seed "$seed" -o "$sol" $o 2>&1 | grep "^n_bins")
	v=$(python3 -I "$ROOT/problems/clp/validate_bpp.py" "$f" "$sol" --support 0.7 2>&1 | tail -1)
	echo "$out" | awk -v cfg=$cfg -v s=$seed -v name=$name -v v="$v" '{print cfg","s","name","$2","$4","$8","$12","v}' >> "$DIR/runs.csv"
}
export -f run
for x in $(ls "$inst" | sed 's/\.txt$//' | sort -t_ -k3,3nr); do for cfg in Single B; do echo "$cfg 1 $x"; done; done | xargs -P "$procs" -L 1 bash -c 'run "$@"' _
