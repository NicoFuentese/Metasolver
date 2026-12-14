# Instancias de Croci et al. (2026, EJOR 332:31-51, Tetris Beam Search) en el PC de los experimentos del paper (i5-14400).
#  - 1400 instancias generadas (10 conjuntos de 140, generador de Gzara et al. 2020; pallet 1240 x 840 x 2200 mm; 100 a 2000 cajas)
#  - 30 instancias industriales (2020 a 2941 cajas; pallet 1200 x 800 x 2000 mm), con rotacion solo en torno al eje vertical y con seis orientaciones
# Configuracion B (70% de apoyo, particion) con --rot_z (giro en torno al eje vertical, como en el articulo); sin capacidad de carga ni limite de peso.
# Necesita un ejecutable NUEVO: el congelado del plan v2 no tiene --rot_z. El script lo compila desde esta rama (MSYS2/UCRT64, con HiGHS) en build_croci.
# Duracion estimada: ~3 h para las generadas y ~10 min para las industriales, con 4 procesos. Se puede reanudar: cada campana con .done se salta.
# Uso (PowerShell, desde cualquier carpeta):  powershell -ExecutionPolicy Bypass -File results\bpp\croci\chain_croci_i5.ps1
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_croci"
New-Item -ItemType Directory -Force -Path $R | Out-Null
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$M = "C:\Users\usuario\Desktop\Proyectos\Metasolver"
$MSYS = if ($env:BPP_MSYS) { $env:BPP_MSYS } else { "C:\msys64\ucrt64\bin" }
Set-Location $M
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }

# 1. ejecutable: compilar BSG_BPP desde esta rama (Release, -O3) y comprobar --rot_z y HiGHS
$B_DIR = Join-Path $M "build_croci"
$EXE = Join-Path $B_DIR "BSG_BPP.exe"
$env:PATH = "$MSYS;$env:PATH"
if (-not (Test-Path $EXE)) {
  & "$MSYS\cmake.exe" -S $M -B $B_DIR -G "MinGW Makefiles" -DCMAKE_BUILD_TYPE=Release | Out-File "$R\build.log"
  & "$MSYS\mingw32-make.exe" -C $B_DIR BSG_BPP -j4 | Out-File -Append "$R\build.log"
}
if (-not (Test-Path $EXE)) { Log "FALLO: no se pudo compilar (ver build.log)"; exit 1 }
$help = (& $EXE --help) -join "`n"
if ($help -notmatch "rot_z") { Log "FALLO: el ejecutable no tiene --rot_z (rama desactualizada?)"; exit 1 }
if ($help -notmatch "budget") { Log "FALLO: el ejecutable no tiene --budget (compilado sin HiGHS?)"; exit 1 }
$env:BPP_EXE = $EXE
$env:BPP_OUT = $R
(Get-FileHash $EXE -Algorithm MD5).Hash + "  " + (git rev-parse --short HEAD) | Set-Content "$R\version.txt"

# 2. instancias: solo la carpeta instances/ del repositorio publico de Croci (22 MB; el repositorio completo pesa 1.8 GB)
$SRC = Join-Path $H "tetris-beam-search-instances"
if (-not (Test-Path (Join-Path $SRC "instances"))) {
  git clone --depth 1 --filter=blob:none --sparse https://github.com/Daddeee/tetris-beam-search-instances $SRC
  git -C $SRC sparse-checkout set instances
}
$G = Join-Path $H "croci_gzara"; $E = Join-Path $H "croci_e80"
if (-not (Test-Path (Join-Path $G "d10_2000_c4_i5.txt"))) { & $py -I tools\instances\convert_croci.py (Join-Path $SRC "instances\gzara") $G }
if (-not (Test-Path (Join-Path $E "e80_175311.txt"))) { & $py -I tools\instances\convert_croci_e80.py (Join-Path $SRC "instances\e80") $E }
$ng = (Get-ChildItem $G -Filter "*.txt").Count; $ne = (Get-ChildItem $E -Filter "*.txt").Count
Log "instancias: $ng generadas (esperado 1400), $ne industriales (esperado 30)"
if ($ng -ne 1400 -or $ne -ne 30) { Log "FALLO: faltan instancias"; exit 1 }

# 3. corridas: configuracion B, una semilla
$VCS = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$BF  = "--budget 30 --swo_lim --support area --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500"
function Run($name, $dir, $opts, $extra) {
  if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; return }
  Log "inicia $name"
  & $py -I tools\runners\run_campaign.py $name --seed 1 --procs 4 --set flat --dir $dir @extra "B|$BF $opts"
  if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
}
Run "croci_gzara_s1" $G "--rot_z" @()
# industriales: se conservan las soluciones para revisar el peso de cada pallet (limite de 2000 kg, que B no considera)
Run "croci_e80_rotz_s1" $E "--rot_z" @("--keep-sol")
Run "croci_e80_rot_s1"  $E "--rot"   @("--keep-sol")
Log "listo: subir resultados_croci (sin las carpetas *_sol de las generadas) a results\bpp\croci\i5 en la rama nico/bpp-mejoras"
