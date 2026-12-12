# Campanas complementarias (2026-12-12), en el PC de los experimentos del paper (i5-14400), con el MISMO ejecutable congelado del plan v2.
# Reemplazan corridas hechas en la nube (Xeon 2.1 GHz) para que todos los numeros del paper salgan de la misma maquina.
# Orden por prioridad; cada campana deja <nombre>.done y se salta si se reanuda.
#   1. ind_single_s{1,2,3}: control de una sola construccion en las industriales (Seccion 5.6). ~15 min por semilla.
#   2. rule_cls23_s{1,2}:   regla de Lim frente a la anterior, Balanced anterior, clases 2 y 3 originales. ~20 min por semilla.
#   3. rule_dev_s{1,2} y rule_dev23_s{1,2}: lo mismo en el conjunto de desarrollo de 8 clases (240 + 80 generadas). ~70 min por semilla.
#   4. serial_s1: tiempos con un solo proceso (--procs 1), instancia 1 de cada clase 1,4-8 y tamano (24), A14, A100 y S100. ~40 min.
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_2026-12-12"
New-Item -ItemType Directory -Force -Path $R | Out-Null
$env:BPP_EXE = Join-Path $H "bin_congelado\BSG_BPP_v2_f7a47b1b7.exe"
$env:BPP_OUT = $R
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$M = "C:\Users\usuario\Desktop\Proyectos\Metasolver"
Set-Location $M
$IND   = Join-Path $H "industrial_nuevo\instances\cg"
$DEV   = Join-Path $M "problems\clp\benchs\MPV\instances"
$DEV23 = Join-Path $M "problems\clp\benchs\MPV\instances23"
$VCS  = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$AF   = "--swo_lim --kappa 1.5547 -t 0.0033 $VCS --min_fr 1.0 --max_bl 997"
$AH   = "$AF --harvest 8 --harvest_thr 0.8947"
$BF   = "--swo_lim --support area --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500"
$BAL  = "-T 20 -t 0.005 --harvest 10 --harvest_thr 0.95 --milp 60"     # Balanced anterior (kappa=2, VCS por defecto)
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }
function Camp($name, $runargs, $cfgs) {
  if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; return }
  Log "inicia $name"
  & $py -I tools\runners\run_campaign.py $name @runargs --keep-sol @cfgs
  if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
}
$rule = @("Bal|$BAL", "BalLim|$BAL --swo_lim")
foreach ($s in 1,2,3) { Camp "ind_single_s$s" @("--seed",$s,"--procs",4,"--set","industrial","--dir",$IND,"--ns","50,100,150,200,500,1000,1500,2000") @("Single|--budget 30 --no_swo --no_improve $BF") }
foreach ($s in 1,2)   { Camp "rule_cls23_s$s" @("--seed",$s,"--procs",4,"--set","original","--classes","2,3") $rule }
foreach ($s in 1,2)   { Camp "rule_dev23_s$s" @("--seed",$s,"--procs",4,"--set","flat","--dir",$DEV23) $rule
                        Camp "rule_dev_s$s"   @("--seed",$s,"--procs",4,"--set","flat","--dir",$DEV) $rule }
Camp "serial_s1" @("--seed",1,"--procs",1,"--set","original","--insts","1") @("A14|--budget 14 $AH", "A100|--budget 100 $AH", "S100|-T 81 $AF")
Log "cadena terminada"
