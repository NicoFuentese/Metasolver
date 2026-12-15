# Instancias industriales de Croci et al. (2026, EJOR 332:31-51, Tetris Beam Search) en el PC de los experimentos del paper (i5-14400).
#  30 instancias (2020 a 2941 cajas; pallet 1200 x 800 x 2000 mm, 2000 kg), con rotacion solo en torno al eje vertical (--rot_z) y con seis
#  orientaciones (--rot), como en su Tabla 7.
# Configuracion B (70% de apoyo, particion) CON capacidad de carga y limite de peso (--load_bearing --max_weight 2000; seccion 5.5 del paper),
# y las mismas corridas sin capacidad de carga (columna "No LB" de la tabla).
# Necesita un ejecutable NUEVO (--load_bearing): el script lo compila desde esta rama (MSYS2/UCRT64, con HiGHS) en build_lb.
# Duracion estimada: ~25 min con 4 procesos. Se puede reanudar: cada campana con .done se salta.
# Al final revisa la capacidad de carga de las soluciones con un programa independiente (debe dar 0 cajas sobre su capacidad con --load_bearing).
# Uso (PowerShell, desde cualquier carpeta):  powershell -ExecutionPolicy Bypass -File results\bpp\croci\chain_croci_i5.ps1
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_croci"
New-Item -ItemType Directory -Force -Path $R | Out-Null
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$M = "C:\Users\usuario\Desktop\Proyectos\Metasolver"
$MSYS = if ($env:BPP_MSYS) { $env:BPP_MSYS } else { "C:\msys64\ucrt64\bin" }
Set-Location $M
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }

# 1. ejecutable: compilar BSG_BPP desde esta rama (Release, -O3) y comprobar --load_bearing y HiGHS
$B_DIR = Join-Path $M "build_lb"
$EXE = Join-Path $B_DIR "BSG_BPP.exe"
$env:PATH = "$MSYS;$env:PATH"
if (-not (Test-Path $EXE)) {
  & "$MSYS\cmake.exe" -S $M -B $B_DIR -G "MinGW Makefiles" -DCMAKE_BUILD_TYPE=Release | Out-File "$R\build.log"
  & "$MSYS\mingw32-make.exe" -C $B_DIR BSG_BPP -j4 | Out-File -Append "$R\build.log"
}
if (-not (Test-Path $EXE)) { Log "FALLO: no se pudo compilar (ver build.log)"; exit 1 }
$help = (& $EXE --help) -join "`n"
if ($help -notmatch "load_bearing") { Log "FALLO: el ejecutable no tiene --load_bearing (rama desactualizada? hacer git pull y borrar build_lb)"; exit 1 }
if ($help -notmatch "--milp") { Log "FALLO: el ejecutable no tiene --milp (compilado sin HiGHS)"; exit 1 }
$env:BPP_EXE = $EXE
$env:BPP_OUT = $R
(Get-FileHash $EXE -Algorithm MD5).Hash + "  " + (git rev-parse --short HEAD) | Set-Content "$R\version.txt"

# 2. instancias: solo la carpeta instances/ del repositorio publico de Croci (22 MB; el repositorio completo pesa 1.8 GB)
$SRC = Join-Path $H "tetris-beam-search-instances"
if (-not (Test-Path (Join-Path $SRC "instances"))) {
  git clone --depth 1 --filter=blob:none --sparse https://github.com/Daddeee/tetris-beam-search-instances $SRC
  git -C $SRC sparse-checkout set instances
}
$E = Join-Path $H "croci_e80"; $EL = Join-Path $H "croci_e80_lb"
if (-not (Test-Path (Join-Path $E "e80_175311.txt"))) { & $py -I tools\instances\convert_croci_e80.py (Join-Path $SRC "instances\e80") $E }
# con peso y capacidad de cada caja (columnas 4 y 5)
if (-not (Test-Path (Join-Path $EL "e80_175311.txt"))) { & $py -I tools\instances\convert_croci_e80.py (Join-Path $SRC "instances\e80") $EL --lb }
$ne = (Get-ChildItem $E -Filter "*.txt").Count; $nl = (Get-ChildItem $EL -Filter "*.txt").Count
Log "instancias: $ne industriales y $nl con peso y capacidad (esperado 30 y 30)"
if ($ne -ne 30 -or $nl -ne 30) { Log "FALLO: faltan instancias"; exit 1 }

# 3. corridas: configuracion B, una semilla
$VCS = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$BF  = "--budget 30 --swo_lim --support area --partition --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500"
function Run($name, $dir, $opts, $extra) {
  if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; return }
  Log "inicia $name"
  & $py -I tools\runners\run_campaign.py $name --seed 1 --procs 4 --set flat --dir $dir @extra "B|$BF $opts"
  if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
}
# se conservan las soluciones para revisar la capacidad de carga y el peso de cada pallet
$LB = "--load_bearing --max_weight 2000"
Run "croci_e80lb_rotz_s1" $EL "$LB --rot_z" @("--keep-sol")
Run "croci_e80lb_rot_s1"  $EL "$LB --rot"   @("--keep-sol")
Run "croci_e80_rotz_s1" $E "--rot_z" @("--keep-sol")
Run "croci_e80_rot_s1"  $E "--rot"   @("--keep-sol")

# 4. revision independiente de la capacidad de carga (con --load_bearing debe dar 0 cajas sobre su capacidad)
foreach ($n in "croci_e80lb_rotz_s1", "croci_e80lb_rot_s1", "croci_e80_rotz_s1", "croci_e80_rot_s1") {
  $out = & $py -I tools\analysis\croci_loadbearing.py (Join-Path $SRC "instances\e80") "$R\${n}_sol"
  Log "carga $n : $out"
}
Log "listo: subir la carpeta resultados_croci completa (con las carpetas *_sol) a results\bpp\croci\i5 en la rama nico/bpp-mejoras"
