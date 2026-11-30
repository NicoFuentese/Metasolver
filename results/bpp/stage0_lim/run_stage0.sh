#!/bin/bash
# Etapa 0: regla de actualizacion de Lim et al. (2012) frente a la propia, kappa=2, en las 52 instancias "sensibles"
# de las 240 originales (las que cambian de resultado entre configuraciones o semillas en las campanas existentes).
# Fast con semillas 1-3 y Quality con semillas 1-2; ambas reglas en la misma maquina, pareadas por instancia y semilla.
# uso: BSG_BIN=<ejecutable> run_stage0.sh <dir> <procesos>
dir=$1; procs=$2
root=$(cd "$(dirname "$0")/../../.." && pwd)
export BSG_BIN ROOT=$root DIR=$dir
mkdir -p "$dir/sol"
[ -f "$dir/runs.csv" ] || echo "config,seed,instance,bins,lb,swo,time,valid" > "$dir/runs.csv"
echo "$(date -Iseconds) commit $(git -C "$root" rev-parse --short HEAD) md5 $(md5sum "$BSG_BIN" | cut -d' ' -f1)" >> "$dir/version.txt"
run(){
	cfg=$1; seed=$2; name=$3
	grep -q "^$cfg,$seed,$name," "$DIR/runs.csv" && return
	c=${name#c}; c=${c%%_*}; rest=${name#*_}; n=${rest%%_*}; i=${rest#*_}
	f=$ROOT/problems/clp/benchs/MPV/original/class$c/$n.txt
	case $cfg in
		Fast) o="-T 4 -t 0.005 --harvest 10 --milp 30";;
		FastLim) o="-T 4 -t 0.005 --harvest 10 --milp 30 --swo_lim";;
		Quality) o="-T 100 --milp 100";;
		QualityLim) o="-T 100 --milp 100 --swo_lim";;
	esac
	sol=$DIR/sol/${cfg}_s${seed}_$name.csv
	out=$("$BSG_BIN" "$f" -i "$i" --seed "$seed" -o "$sol" $o 2>&1 | grep "^n_bins")
	v=$(python3 -I "$ROOT/problems/clp/validate_bpp.py" "$f" "$sol" -i "$i" 2>&1 | tail -1)
	echo "$out" | awk -v cfg=$cfg -v s=$seed -v name=$name -v v="$v" '{print cfg","s","name","$2","$4","$8","$12","v}' >> "$DIR/runs.csv"
}
export -f run
{ for s in 1 2; do for cfg in Quality QualityLim; do while read x; do echo "$cfg $s $x"; done < "$dir/../stage0_lim/instances.txt"; done; done
  for s in 1 2 3; do for cfg in Fast FastLim; do while read x; do echo "$cfg $s $x"; done < "$dir/../stage0_lim/instances.txt"; done; done; } |
	xargs -P "$procs" -L 1 bash -c 'run "$@"' _
