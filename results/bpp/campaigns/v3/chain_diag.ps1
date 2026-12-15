# Diagnostico (2026-12-14): en las clases 2 y 3, la brecha de A frente a Mahvash, viene de los parametros de irace o de la regla de Lim?
# Instancias de DESARROLLO de las clases 2 y 3 (problems/clp/benchs/MPV/instances23, 80 generadas): el conjunto de prueba (clases 2 y 3 originales) no se toca.
# Cuatro configuraciones con presupuesto 14 s y 2 semillas: A (parametros de irace, regla de Lim), A con la regla multiplicativa, parametros por defecto con
# regla de Lim y con regla multiplicativa. Mismo ejecutable congelado del plan v2. ~40 min con 4 procesos.
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_2026-12-14"
$env:BPP_EXE = Join-Path $H "bin_congelado\BSG_BPP_v2_f7a47b1b7.exe"
$env:BPP_OUT = $R
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$M = "C:\Users\usuario\Desktop\Proyectos\Metasolver"
Set-Location $M
$DEV23 = Join-Path $M "problems\clp\benchs\MPV\instances23"
$VCS = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$AF  = "--kappa 1.5547 -t 0.0033 $VCS --min_fr 1.0 --max_bl 997 --harvest 8 --harvest_thr 0.8947"
$OLD = "-t 0.005 --harvest 10 --harvest_thr 0.95"
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }
foreach ($s in 1,2) {
  $name = "diag_dev23_s$s"
  if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; continue }
  Log "inicia $name"
  & $py -I tools\runners\run_campaign.py $name --seed $s --procs 4 --set flat --dir $DEV23 `
    "A|--budget 14 --swo_lim $AF" "AMult|--budget 14 $AF" "OldLim|--budget 14 --swo_lim $OLD" "OldMult|--budget 14 $OLD"
  if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
}
Log "cadena terminada"
