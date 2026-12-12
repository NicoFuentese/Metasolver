#!/bin/bash
# Etapa 0 bis: regla de actualizacion (Lim et al. 2012 frente a la propia) en el conjunto de desarrollo completo de 8 clases:
# las 240 generadas de las clases 1 y 4-8 (MPV/instances) y las 80 generadas de las clases 2 y 3 (MPV/instances23, mismo
# generador y esquema de semillas). No usa las clases 2 y 3 originales (conjunto de prueba) ni el conjunto ciego.
# Motivo: en las clases 2 y 3 originales la regla de Lim pierde 4.5 contenedores frente a la propia (results/bpp/check_cls23).
# Dos pares de configuraciones, cada uno con ambas reglas, semillas 1 y 2, pareadas por instancia y semilla:
#   Bal / BalLim   Balanced anterior: -T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60 (kappa=2, VCS por defecto)
#   A14 / A14Ours  configuracion A del plan v2 (irace) con --budget 14, con la regla de Lim (A14) o la propia (A14Ours)
# Orden: primero las 80 de las clases 2 y 3, luego las 240.
# uso: BSG_BIN=<ejecutable> run.sh <dir> <procesos>
dir=$1; procs=$2
root=$(cd "$(dirname "$0")/../../.." && pwd)
export BSG_BIN ROOT=$root DIR=$dir
mkdir -p "$dir/sol"
[ -f "$dir/runs.csv" ] || echo "config,seed,instance,bins,lb,swo,time,valid" > "$dir/runs.csv"
echo "$(date -Iseconds) commit $(git -C "$root" rev-parse --short HEAD) md5 $(md5sum "$BSG_BIN" | cut -d' ' -f1)" >> "$dir/version.txt"
A="--kappa 1.5547 -t 0.0033 --alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115 --min_fr 1.0 --max_bl 997 --harvest 8 --harvest_thr 0.8947"
export A
run(){
	cfg=$1; seed=$2; name=$3
	grep -q "^$cfg,$seed,$name," "$DIR/runs.csv" && return
	case $name in c2_*|c3_*) f=$ROOT/problems/clp/benchs/MPV/instances23/$name.txt;; *) f=$ROOT/problems/clp/benchs/MPV/instances/$name.txt;; esac
	case $cfg in
		Bal) o="-T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60";;
		BalLim) o="-T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60 --swo_lim";;
		A14) o="--budget 14 --swo_lim $A";;
		A14Ours) o="--budget 14 $A";;
	esac
	sol=$DIR/sol/${cfg}_s${seed}_$name.csv
	out=$("$BSG_BIN" "$f" --seed "$seed" -o "$sol" $o 2>&1 | grep "^n_bins")
	v=$(python3 -I "$ROOT/problems/clp/validate_bpp.py" "$f" "$sol" 2>&1 | tail -1)
	echo "$out" | awk -v cfg=$cfg -v s=$seed -v name=$name -v v="$v" '{print cfg","s","name","$2","$4","$8","$12","v}' >> "$DIR/runs.csv"
}
export -f run
{ for set in instances23 instances; do for s in 1 2; do for x in $(ls "$root/problems/clp/benchs/MPV/$set" | sed 's/\.txt$//' | sort -V); do
	for cfg in Bal BalLim A14 A14Ours; do echo "$cfg $s $x"; done; done; done; done; } | xargs -P "$procs" -L 1 bash -c 'run "$@"' _
