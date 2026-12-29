# Pasa las pruebas en el PC del dueño sin tocar C:\ClashAI: usa su Python y sus redes, y guarda pytest en su
# carpeta de usuario (unos 10 MB, una vez): esta carpeta la sube OneDrive y el wifi es malo.
# Tres quedan para la nube: test_calidad, test_extraer y test_importancia necesitan polars, que pesa mas de 20 MB.
$bot = 'C:\ClashAI'; $py = "$bot\.venv\Scripts\python.exe"; $raiz = Split-Path $PSScriptRoot; $piezas = "$HOME\.clashai-pruebas"
if (-not (Test-Path "$piezas\pytest") -or -not (Test-Path "$piezas\royalesim")) {
    $env:UV_CACHE_DIR = "$env:TEMP\clashai-uv"
    & "$bot\descargas\uv.exe" pip install --python $py --target $piezas pytest
    & "$bot\descargas\uv.exe" pip install --no-deps --python $py --target $piezas royalesim==0.1.75
}
$env:PYTHONPATH = "$raiz;$piezas"; $env:PYTHONUTF8 = 1; $env:PYTHONDONTWRITEBYTECODE = 1
$env:CLASHAI_PARTIDAS = "$bot\partidas"                       # si hay partida, las pruebas esperan (conftest.py)
$env:KATA = "$bot\kata"; $env:MASTERMIND = "$bot\mastermind-v1"; $env:BABAAINI = "$bot\babaaini"
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'                 # que no frene al bot si esta jugando
$nube = 'test_calidad.py', 'test_extraer.py', 'test_importancia.py'
# Mastermind trae su propio bot.py: si se carga antes que nuestra carpeta bot, test_bot falla. Por eso van en grupos distintos.
$lentas = @('test_kata.py', 'test_v4.py'), @('test_cerebros.py', 'test_encender.py')
$resto = (Get-ChildItem $PSScriptRoot -Filter 'test_*.py').Name | Where-Object { $_ -notin $nube -and $_ -notin ($lentas | ForEach-Object { $_ }) }
$trabajos = foreach ($g in $lentas[0], $lentas[1], @($resto)) {
    Start-Job -ArgumentList $py, $raiz, $g -ScriptBlock {
        param($py, $raiz, $g)
        Set-Location $raiz
        $dice = & $py -m pytest -q -p no:cacheprovider --tb=short @($g | ForEach-Object { "pruebas/$_" }) 2>&1 | Select-Object -Last 30 | Out-String
        $dice
        # No vale el codigo de salida: Python se rompe al cerrarse (0xC0000005) aunque todo haya pasado.
        if ($dice -notmatch '\d+ passed' -or $dice -match '\d+ (failed|error)') { 'HAY FALLOS' }
    }
}
$salida = $trabajos | Wait-Job | Receive-Job
$salida
if ($salida -contains 'HAY FALLOS') { exit 1 }
