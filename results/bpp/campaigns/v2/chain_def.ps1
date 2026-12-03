# Campañas definitivas del plan v2 (paso 4), 2026-12-02. Configuracion A (irace A, B=10 s) y B (irace B, B=30 s, = la manual).
# Ejecutable congelado: commit f7a47b1b7, sha256 09569A597F06C55E6E852587F9EF0EAE15D61F743E105D3F8757F17E6FB8E0C0.
# Orden por semilla (una semilla completa antes de la siguiente). Cada campana deja <nombre>.done: si se reanuda, se salta.
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_2026-12-02"
$env:BPP_EXE = Join-Path $H "bin_congelado\BSG_BPP_v2_f7a47b1b7.exe"
$env:BPP_OUT = $R
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
Set-Location "C:\Users\usuario\Desktop\Proyectos\Metasolver"
$BLIND = Join-Path $H "resultados_2026-11-30\instances\blind2"
$LARGE = Join-Path $H "resultados_2026-11-30\instances\large_mpv"
$IND   = Join-Path $H "industrial_nuevo\instances\cg"
$VCS  = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$AF   = "--swo_lim --kappa 1.5547 -t 0.0033 $VCS --min_fr 1.0 --max_bl 997"            # A sin harvest
$AH   = "$AF --harvest 8 --harvest_thr 0.8947"                                            # A completa
$BF   = "--swo_lim --support area --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500"  # B
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }
function Camp($name, $runargs, $cfgs) {
  if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; return }
  Log "inicia $name"
  & $py -I tools\runners\run_campaign.py $name @runargs --keep-sol @cfgs
  if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
}
# T del control = 0.81*B (A termina en ~0.81*B segun la validacion: 3.26 s con B=4, 11.3 s con B=14)
$Bs = @(2,4,14,40,100)
function Tc($b) { [math]::Round(0.81 * $b, 2).ToString([Globalization.CultureInfo]::InvariantCulture) }
$curve = @(); foreach ($b in $Bs) { $curve += "A$b|--budget $b $AH" }; foreach ($b in $Bs) { $curve += "S$b|-T $(Tc $b) $AF" }
$curve3 = @(); foreach ($b in 4,14,100) { $curve3 += "A$b|--budget $b $AH" }; foreach ($b in 4,14,100) { $curve3 += "S$b|-T $(Tc $b) $AF" }
$rot3 = @(); foreach ($b in 4,14,100) { $rot3 += "A$b|--budget $b $AH --rot" }; foreach ($b in 4,14,100) { $rot3 += "S$b|-T $(Tc $b) $AF --rot" }
$comp = @("ConsK1|--no_swo --no_improve --swo_lim --kappa 1 -t 0.0033 $VCS --min_fr 1.0 --max_bl 997",
          "ConsKA|--no_swo --no_improve $AF",
          "Swo|-T $(Tc 14) $AF",
          "Recomb|--budget 14 $AF",
          "Harvest|--budget 14 $AH")
$brkga = Import-Csv -Path (Join-Path "C:\Users\usuario\Desktop\Proyectos\Metasolver" "problems\clp\benchs\MPV\literature_goncalves2013.csv") | Where-Object { $_.class -match '^\d+$' }
$scale = 1215.0 / 3741.0
$indcfg = @("B|--budget 30 $BF")
$supcfg = @("None|--budget 30 --swo_lim --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500 --support none",
            "A50|--budget 30 $BF --min_overlap 0.5", "A70|--budget 30 $BF", "A85|--budget 30 $BF --min_overlap 0.85",
            "Full|--budget 30 --swo_lim --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500 --support full")
$allns = "50,100,150,200,500,1000,1500,2000"
foreach ($s in 1,2,3) {
  Camp "curve_orig_s$s"  @("--seed",$s,"--procs",4,"--set","original") $curve
  if ($s -eq 1) { Camp "val_cur100_orig_s1" @("--seed",1,"--procs",4,"--set","original") @("Cur100|--budget 100 -t 0.005 --harvest 10") }
  Camp "curve_cls23_s$s" @("--seed",$s,"--procs",4,"--set","original","--classes","2,3") $curve
  foreach ($r in $brkga) {
    $c = $r.class; $n = $r.n
    foreach ($col in "BRKGA_T200","BRKGA_aT") {
      $b = [math]::Max(0.05, [double]::Parse($r.$col, [Globalization.CultureInfo]::InvariantCulture) * $scale)
      $bs = $b.ToString("0.###", [Globalization.CultureInfo]::InvariantCulture)
      Camp "brkga_$($col.Substring(6))_c${c}_n${n}_s$s" @("--seed",$s,"--procs",4,"--set","original","--classes",$c,"--ns",$n) @("A|--budget $bs $AH")
    }
  }
  Camp "rot_orig_s$s"  @("--seed",$s,"--procs",4,"--set","original") $rot3
  Camp "rot_cls23_s$s" @("--seed",$s,"--procs",4,"--set","original","--classes","2,3") $rot3
  Camp "blind_s$s" @("--seed",$s,"--procs",4,"--set","flat","--dir",$BLIND) $curve3
  Camp "large_s$s" @("--seed",$s,"--procs",4,"--set","flat","--dir",$LARGE) $curve3
  Camp "comp_s$s"  @("--seed",$s,"--procs",4,"--set","original") $comp
  Camp "ind_B_s$s" @("--seed",$s,"--procs",4,"--set","industrial","--dir",$IND,"--ns",$allns) $indcfg
  Camp "ind_support_s$s" @("--seed",$s,"--procs",4,"--set","industrial","--dir",$IND,"--ns",$allns,"--vsupport","none") $supcfg
}
Log "FIN"