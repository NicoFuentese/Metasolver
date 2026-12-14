# Instancias grandes de Feng, Moon y Shin (2015) (Data_Large, 315 instancias, n = 100..5000) en el PC de los experimentos del paper (i5-14400),
# con el MISMO ejecutable congelado del plan v2. Reemplaza la corrida hecha en la nube (runs.csv, Xeon 2.1 GHz) para que la Tabla 7 salga de la misma maquina.
# Escenario del articulo: contenedor de 20 x 8 x 8 pies (6096 x 2438 x 2438 mm), seis rotaciones, sin apoyo; configuracion B sin --support ni --partition.
# Duracion estimada: ~1 h con 4 procesos. Se puede reanudar: si data_large_s1.done existe, no hace nada.
# Uso (PowerShell, desde cualquier carpeta):  powershell -ExecutionPolicy Bypass -File results\bpp\data_large\chain_i5.ps1
$H = "C:\Users\usuario\Desktop\Proyectos\Herramientas\bpp_experimentos"
$R = Join-Path $H "resultados_data_large"
New-Item -ItemType Directory -Force -Path $R | Out-Null
$env:BPP_EXE = Join-Path $H "bin_congelado\BSG_BPP_v2_f7a47b1b7.exe"
$env:BPP_OUT = $R
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$M = "C:\Users\usuario\Desktop\Proyectos\Metasolver"
Set-Location $M
function Log($m) { "$(Get-Date -Format s) $m" | Add-Content "$R\chain.log" }

# 1. instancias: repositorio publico de Gonzalo Tello (benchs/Data_Large) convertido al formato de BSG_BPP (mm)
$SRC  = Join-Path $H "MCLP_BinPackingProblem"
$INST = Join-Path $H "data_large_instances"
if (-not (Test-Path $SRC)) { git clone --depth 1 https://github.com/gtello79/MCLP_BinPackingProblem $SRC }
if (-not (Test-Path (Join-Path $INST "L_5000_15.txt"))) { & $py -I tools\instances\convert_data_large.py (Join-Path $SRC "benchs\Data_Large") $INST }
$n = (Get-ChildItem $INST -Filter "L_*.txt").Count
Log "instancias: $n (esperado 315)"
if ($n -ne 315) { Log "FALLO: faltan instancias"; exit 1 }

# 2. corrida: configuracion B con rotaciones, sin apoyo, una semilla
$VCS = "--alpha 0.2884 --beta 3.4185 --gamma 0.8542 -p 0.0115"
$BF  = "--swo_lim --kappa 1 -t 2 $VCS --min_fr 0.98 --max_bl 500"
$name = "data_large_s1"
if (Test-Path "$R\$name.done") { Log "salta $name (hecha)"; exit 0 }
Log "inicia $name"
(Get-FileHash $env:BPP_EXE -Algorithm MD5).Hash + "  " + (git rev-parse --short HEAD) | Set-Content "$R\version.txt"
& $py -I tools\runners\run_campaign.py $name --seed 1 --procs 4 --set flat --dir $INST "B|--rot --budget 30 $BF"
if ($LASTEXITCODE -eq 0 -and (Test-Path "$R\$name.csv")) { "ok" | Set-Content "$R\$name.done"; Log "fin $name" } else { Log "FALLO $name (codigo $LASTEXITCODE)" }
