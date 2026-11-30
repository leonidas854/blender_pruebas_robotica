param([switch]$Synthetic, [int]$Camera = 0, [int]$Seconds = 0)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonExe = Join-Path $projectRoot '.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $pythonExe)) { throw 'Crear .venv e instalar config/requirements-mocap.txt. Ver docs/mocap/GUIA_USO.md.' }
Push-Location -LiteralPath $projectRoot
try {
    $env:SSLKEYLOGFILE = ''
    $env:PYTHONPATH = Join-Path $projectRoot 'src'
    if ($Synthetic) { & $pythonExe src/camino_1/mocap_producer.py --synthetic --seconds $Seconds }
    else { & $pythonExe src/camino_1/mocap_producer.py --camera $Camera --seconds $Seconds }
} finally { Pop-Location }
