# Instala, actualiza y enciende el bot en Windows 11.
#   bot.ps1               abre un menu para elegir con que bot jugar; al pararlo vuelve al menu, para cambiar
#   bot.ps1 jugar         juega la partida que empieces, con el consejo de siempre y cualquier mazo
#   bot.ps1 jugar hog     con el especialista en el mazo Hog 2.6 (la primera vez baja 77 MB mas)
#   bot.ps1 parar         apaga el que este jugando (desde otra ventana; en la suya vale Ctrl+C)
# La primera vez baja unos 580 MB. Si se corta el internet o cierras la ventana, vuelve a ejecutarlo: sigue donde iba.
param([ValidateSet('jugar', 'parar')][string]$Orden, [ValidateSet('normal', 'hog')][string]$Cerebro = 'normal',
    [string]$Carpeta = "$env:SystemDrive\ClashAI", [switch]$SinEncender, [switch]$SinActualizar)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$rama = 'https://codeload.github.com/diegosandoval-stack/ClashAI/zip/refs/heads/claude/clever-fermat-edytxr'
$python = Join-Path $Carpeta '.venv/Scripts/python.exe'
$bajadas = Join-Path $Carpeta 'descargas'

function Parar($texto) { Write-Host "`n$texto" -ForegroundColor Yellow; Read-Host 'Pulsa Enter para cerrar' | Out-Null; exit 1 }

function Bajar($nombre, $url, $destino, $bytes, $sha) {
    if ((Test-Path $destino) -and (Get-Item $destino).Length -eq $bytes) { return }
    Write-Host "`n$nombre" -ForegroundColor Cyan
    $parte = "$destino.parte"
    $intentos = 0
    while (-not (Test-Path $parte) -or (Get-Item $parte).Length -lt $bytes) {
        curl.exe -L --fail -C - --connect-timeout 30 --speed-limit 1 --speed-time 60 -o $parte $url
        if ($LASTEXITCODE -ne 0) {
            if (++$intentos -ge 200) { Parar 'No hay internet. Vuelve a ejecutarlo cuando vuelva: no se pierde lo bajado.' }
            Write-Host 'Se corto. Sigo en 10 segundos donde iba...' -ForegroundColor Yellow
            Start-Sleep 10
        }
    }
    if ((Get-FileHash $parte -Algorithm SHA256).Hash -ne $sha) {
        Remove-Item $parte
        Parar 'El archivo llego dañado y lo borre. Vuelve a ejecutarlo para bajar solo esa parte.'
    }
    Move-Item -Force $parte $destino
}

function Insistir($nombre, [scriptblock]$orden) {
    Write-Host "`n$nombre" -ForegroundColor Cyan
    for ($i = 1; $i -le 30; $i++) {
        & $orden | Out-Host
        if ($LASTEXITCODE -eq 0) { return }
        Write-Host 'No termino. Lo intento otra vez en 10 segundos (lo ya bajado se guarda)...' -ForegroundColor Yellow
        Start-Sleep 10
    }
    Parar 'No se pudo. Mandame una foto de esta ventana.'
}

# Un acceso directo en el escritorio, solo la primera vez: con doble clic, Windows abre los .ps1 en el Bloc de notas.
function Acceso {
    $marca = Join-Path $Carpeta 'acceso.txt'
    if (-not $env:SystemRoot -or (Test-Path $marca) -or -not (Test-Path "$Carpeta/bot.ps1")) { return }
    try {
        $a = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'ClashAI.lnk'))
        $a.TargetPath = Join-Path $PSHOME 'powershell.exe'
        $a.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$Carpeta\bot.ps1`""
        $a.WorkingDirectory = $Carpeta
        $a.Save()
        Set-Content $marca 'hecho'
        Write-Host 'Te deje un acceso directo en el escritorio: ClashAI.' -ForegroundColor Green
    } catch { Write-Host 'No pude crear el acceso directo del escritorio. No pasa nada.' }
}

# Como esta el celular, para verlo en el menu. $null si aun no hay con que mirarlo.
function Celular {
    if (-not $script:adb) {
        $script:adb = @("$Carpeta/framework", "$Carpeta/.venv/Lib/site-packages/clashroyalebuildabot") | Where-Object { Test-Path $_ } |
            ForEach-Object { Get-ChildItem $_ -Recurse -Filter 'adb.exe' -ErrorAction SilentlyContinue } | Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $script:adb) { return $null }
    $ErrorActionPreference = 'Continue'
    try { $r = (& $script:adb devices 2>$null) -join "`n" } catch { return $null }
    if ($r -match '\tdevice') { return 'conectado' }
    if ($r -match '\tunauthorized') { return 'permiso' }
    return 'no'
}

# El menu: flechas y Enter, o el numero. Devuelve la opcion elegida.
function Menu($opciones, $marcada, $celular) {
    $teclas = -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected
    $ancho = 62
    if ($teclas) { Clear-Host; [Console]::CursorVisible = $false }
    try {
        while ($true) {
            if ($teclas) { [Console]::SetCursorPosition(0, 0) }
            Write-Host ''
            Write-Host ('  ╔' + '═' * $ancho + '╗') -ForegroundColor DarkCyan
            Write-Host '  ║' -ForegroundColor DarkCyan -NoNewline
            Write-Host '   C L A S H   A I' -ForegroundColor Yellow -NoNewline
            Write-Host ('tu rival para practicar  '.PadLeft($ancho - 18)) -ForegroundColor DarkGray -NoNewline
            Write-Host '║' -ForegroundColor DarkCyan
            Write-Host ('  ╚' + '═' * $ancho + '╝') -ForegroundColor DarkCyan
            Write-Host '   Celular: ' -ForegroundColor Gray -NoNewline
            switch ($celular) {
                'conectado' { Write-Host ('● conectado'.PadRight(52)) -ForegroundColor Green }
                'permiso' { Write-Host ('● desbloquealo y acepta la depuracion por USB'.PadRight(52)) -ForegroundColor Yellow }
                'no' { Write-Host ('● no lo veo, revisa el cable'.PadRight(52)) -ForegroundColor Red }
                default { Write-Host ('○ se revisa al jugar'.PadRight(52)) -ForegroundColor DarkGray }
            }
            Write-Host ''
            for ($i = 0; $i -lt $opciones.Count; $i++) {
                $o = $opciones[$i]
                if ($teclas -and $i -eq $marcada) {
                    Write-Host (" ► $($o.Tecla)  $($o.Titulo)".PadRight($ancho + 4)) -ForegroundColor Black -BackgroundColor Cyan
                    Write-Host ("      $($o.Nota)".PadRight($ancho + 4)) -ForegroundColor Cyan
                } else {
                    Write-Host "   $($o.Tecla)" -ForegroundColor Yellow -NoNewline
                    Write-Host ("  $($o.Titulo)".PadRight($ancho)) -ForegroundColor White
                    Write-Host ("      $($o.Nota)".PadRight($ancho + 4)) -ForegroundColor DarkGray
                }
            }
            Write-Host ''
            if (-not $teclas) {
                $n = Read-Host '  Escribe el numero y pulsa Enter'
                if ($null -eq $n) { return '0' }
                if ($opciones.Tecla -contains $n.Trim()) { return $n.Trim() }
                Write-Host '  Ese numero no esta en la lista.' -ForegroundColor Yellow
                continue
            }
            Write-Host '   ↑ ↓ para moverte    Enter para elegir    o pulsa el numero' -ForegroundColor DarkGray
            $k = [Console]::ReadKey($true)
            if ($k.Key -eq 'UpArrow') { $marcada = ($marcada + $opciones.Count - 1) % $opciones.Count }
            elseif ($k.Key -eq 'DownArrow') { $marcada = ($marcada + 1) % $opciones.Count }
            elseif ($k.Key -eq 'Enter') { return $opciones[$marcada].Tecla }
            elseif ($k.Key -eq 'Escape') { return '0' }
            elseif ($opciones.Tecla -contains [string]$k.KeyChar) { return [string]$k.KeyChar }
        }
    } finally { if ($teclas) { [Console]::CursorVisible = $true } }
}

function Volver { if (-not [Console]::IsInputRedirected) { Write-Host "`n  Pulsa una tecla para volver al menu." -ForegroundColor DarkGray; [Console]::ReadKey($true) | Out-Null } }

# Cada eleccion se hace en otro PowerShell, en esta misma ventana: si algo falla, se vuelve al menu.
function Elegir {
    $yo = (Get-Process -Id $PID).Path
    $alDia = $false
    $marcada = 0
    try { $Host.UI.RawUI.WindowTitle = 'ClashAI' } catch { }
    while ($true) {
        $falta = if (Test-Path "$Carpeta/especialista/hog26-specialist-v0.2.pt") { '' } else { ' (la primera vez baja 77 MB)' }
        $opciones = @(
            @{ Tecla = '1'; Titulo = 'Jugar con cualquier mazo'; Nota = 'El bot de siempre: varios cerebros votan cada jugada' },
            @{ Tecla = '2'; Titulo = 'Jugar con Hog 2.6'; Nota = "El especialista, solo con ese mazo$falta" },
            @{ Tecla = '3'; Titulo = 'Preparar las fotos de la ultima partida'; Nota = 'Deja un .zip listo para subirlo al chat' },
            @{ Tecla = '4'; Titulo = 'Apagar un bot que quedo encendido'; Nota = 'Por si esta jugando en otra ventana' },
            @{ Tecla = '0'; Titulo = 'Salir'; Nota = '' })
        $que = Menu $opciones $marcada (Celular)
        $guion = if (Test-Path "$Carpeta/bot.ps1") { "$Carpeta/bot.ps1" } else { $PSCommandPath }
        $con = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $guion)
        $mas = @('-Carpeta', $Carpeta)
        if ($alDia) { $mas += '-SinActualizar' }
        if ($que -ne '0' -and -not [Console]::IsOutputRedirected) { Clear-Host }
        switch ($que) {
            '1' { $marcada = 0; & $yo @con jugar normal @mas; $bien = $LASTEXITCODE -eq 0; $alDia = $true; Acceso; if ($bien) { Volver } }
            '2' { $marcada = 1; & $yo @con jugar hog @mas; $bien = $LASTEXITCODE -eq 0; $alDia = $true; Acceso; if ($bien) { Volver } }
            '3' {
                $marcada = 2
                if (-not (Test-Path $python)) { Write-Host '  Primero juega una partida.' -ForegroundColor Yellow; Volver; break }
                Write-Host '  Preparando las fotos...' -ForegroundColor Cyan
                Push-Location $Carpeta
                $zip = & $python -m juego.grabar | Select-Object -Last 1
                Pop-Location
                if ($zip -and (Test-Path $zip)) {
                    Write-Host "`n  Listo: $zip`n  Subelo al chat." -ForegroundColor Green
                    if ($env:SystemRoot) { explorer.exe "/select,$zip" }
                } else { Write-Host '  No pude preparar las fotos. Mandame una foto de esta ventana.' -ForegroundColor Yellow }
                Volver
            }
            '4' { $marcada = 3; & $yo @con parar @mas; Volver }
            '0' { return }
        }
    }
}

$env:PYTHONUTF8 = '1'
if (-not $Orden -and -not $SinEncender) { Elegir; exit 0 }
if ($Orden -eq 'parar') {
    if (-not (Test-Path $python)) { Write-Host 'El bot no esta instalado: no hay nada que apagar.'; exit 0 }
    Set-Location $Carpeta
    & $python -m bot.control parar
    exit $LASTEXITCODE
}
# Con uno jugando no se actualiza nada: se le cambiarian los archivos en plena partida.
if ((Test-Path $python) -and (Test-Path "$Carpeta/bot/control.py")) {
    Set-Location $Carpeta
    & $python -m bot.control activo
    if ($LASTEXITCODE -eq 0) { Parar 'Ya hay un bot jugando. Para apagarlo: opcion 4 del menu, o pulsa P en su ventana.' }
}

New-Item -ItemType Directory -Force $Carpeta, $bajadas | Out-Null

# 1. El codigo del bot, siempre al dia. Si no hay internet, se usa el que ya esta. Desde el menu, solo la primera vez que se elige.
if (-not $SinActualizar -or -not (Test-Path "$Carpeta/requirements-pc.txt")) {
Write-Host "`n1 de 5: codigo del bot (4 MB)" -ForegroundColor Cyan
$zip = Join-Path $bajadas 'codigo.zip'
curl.exe -L --fail --retry 5 --retry-all-errors --connect-timeout 20 -o $zip $rama
if ($LASTEXITCODE -eq 0) {
    tar.exe -xf $zip -C $Carpeta --strip-components 1
    if ($LASTEXITCODE -ne 0) { Parar 'No se pudo descomprimir. Vuelve a ejecutarlo.' }
} elseif (-not (Test-Path "$Carpeta/requirements-pc.txt")) { Parar 'No hay internet. Vuelve a ejecutarlo cuando vuelva.' }
}

# 2. El cerebro de CR-Kata, de la pagina de su autor.
Bajar '2 de 5: cerebro (75 MB)' 'https://github.com/chen-006/CR-Kata-v2/releases/download/v1.2.0/enhanced_actor.npz' `
    (Join-Path $Carpeta 'kata/weights/enhanced_actor.npz') 78909442 '481a3f3a082368352cbbbbb829aeac351ab31f3057e95e0b6b1c6e5506adfb64'
Bajar '2 de 5: la parte que piensa antes de tirar (76 MB)' 'https://github.com/chen-006/CR-Kata-v2/releases/download/v1.1.0/actor_u008100.npz' `
    (Join-Path $Carpeta 'kata/weights/actor_u008100.npz') 78909442 'f6cdb92923ff4c8d8013bd33b068d7bab02b3f059f8dff25cedc08b87f3b539e'
Bajar '2 de 5: la parte que piensa antes de tirar (1 MB)' 'https://github.com/chen-006/CR-Kata-v2/releases/download/v1.1.0/aux_heads_u008100.npz' `
    (Join-Path $Carpeta 'kata/weights/aux_heads_u008100.npz') 705342 '45ccf4bc1cc3cd9eb592af1fd4420db6cdf584e7f04ffad1ec4526b2a3a551c6'

# El cerebro Mastermind v1, tambien de la pagina de su autor (licencia AGPL-3.0, que se baja con el).
# Solo si es el elegido en ajustes.yaml, o para el especialista, que usa su programa.
if ($Cerebro -eq 'hog' -or (Select-String -Quiet -Path (Join-Path $Carpeta 'ajustes.yaml') -Pattern '^cerebro:\s*(mastermind|consejo)')) {
$autor = 'https://raw.githubusercontent.com/Mr-Badass2/mastermind-v1/ca07ef4e56e1af3bc80d3e6a61b13f8f03bda0f8'
$mm = Join-Path $Carpeta 'mastermind-v1'
New-Item -ItemType Directory -Force $mm, "$mm/mastermind/data", "$mm/weights" | Out-Null
foreach ($a in @(
    @('bot.py', 25249, '3d1986624f068da8e4df24b2da911fe28a38f90a548d7980b03e375a88e9e6ec'),
    @('LICENSE', 34020, 'd8a6cc31abc16b6748c7a21f21611f5a1ec33f67d22ca23d7da1c19b95496bee'),
    @('mastermind/__init__.py', 276, 'ccc9ff6be942e55686288b1f4374cef45d7b2b16495a7214f98e8363ffdc86f8'),
    @('mastermind/encoder.py', 70328, '5aa5f0c0d220b7ba825a02e7913183a190b404c321cdfd611cedaa0afa9115e9'),
    @('mastermind/features.py', 9615, '0b543c8a802d0dce9d946ed3acded656a6a186b0f750830c157a62830d010a25'),
    @('mastermind/history.py', 8683, '710d3bac2ce972452b67e33e2461ab8a6d29d1f119259ebb5372ee6942046b91'),
    @('mastermind/model.py', 36360, 'e48c36e2695686239fe5fcb10d7b2b19c243c1084afdd382b95030e2bc016d82'),
    @('mastermind/tables.py', 9523, '0a90e6a78cb267e822f5ea526c80e015e56e37005dad37765de54486edd38bb2'),
    @('mastermind/data/tables.json.gz', 30787, 'cae81bb2f7bc44603aacb1c399b3f40faf4fe5724f3be24a70be196a652d9f7e'),
    @('weights/mastermind_v1.pt', 77502779, 'b6cdfdbeb722ad5202749f63187d874ef12c1113d7c7d38af689fc4946186514')
)) { Bajar "2 de 5: cerebro nuevo, $($a[0])" "$autor/$($a[0])" (Join-Path $mm $a[0]) $a[1] $a[2] }
}

# El segundo cerebro. Ss-babaaini, si ya esta: su autor lo retiro el 30-12-2026 y no se puede volver a bajar. Si no, GolemSmash v2
# (licencia MIT), la red de la que salio.
if (Select-String -Quiet -Path (Join-Path $Carpeta 'ajustes.yaml') -Pattern '^cerebro:\s*(babaaini|consejo)') {
$bb = Join-Path $Carpeta 'babaaini'
New-Item -ItemType Directory -Force $bb | Out-Null
if (-not (Test-Path (Join-Path $bb 'Ss-babaaini.onnx'))) {
$autor = 'https://huggingface.co/willyy5/GolemSmash/resolve/96e7f8c22b3edd16bc37923f167c602011a6be89'
foreach ($a in @(
    @('LICENSE', 1056, '1126322e2cc8d165adc4c792eeb195717de2bcc7b39be1ce77959d78e87ef685'),
    @('golemsmash_v2.onnx', 36429723, 'c18d6988a061694575f7752b5d85b02efb68a508649cd44c5929c9bf5526d95c')
)) { Bajar "2 de 5: segundo cerebro, $($a[0])" "$autor/$($a[0])" (Join-Path $bb $a[0]) $a[1] $a[2] }
}
}

# El especialista en Hog 2.6 (riccont/crai, AGPL-3.0, afinado de Mastermind), de la pagina de su autor y siempre la misma version.
# Solo si se pide, y solo si falta.
if ($Cerebro -eq 'hog') {
$autor = 'https://raw.githubusercontent.com/riccont/crai/e8713a3ce7c9044648967bff40cb228703fd96b3'
$es = Join-Path $Carpeta 'especialista'
New-Item -ItemType Directory -Force $es | Out-Null
Bajar '2 de 5: especialista en Hog 2.6 (77 MB, una sola vez)' "$autor/checkpoints/2_6hog_expert/hog26-specialist-v0.2.pt" `
    (Join-Path $es 'hog26-specialist-v0.2.pt') 77484367 '69f9756b678d44cf72a3837066a34dc6b5bad11fbbf70920a05646a6f8adc7fb'
Bajar '2 de 5: su licencia' "$autor/LICENSE" (Join-Path $es 'LICENSE') 34020 'd8a6cc31abc16b6748c7a21f21611f5a1ec33f67d22ca23d7da1c19b95496bee'
}

# 3. Python y sus piezas, dentro de la carpeta: no toca nada mas del PC.
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Carpeta 'python'
$env:UV_CACHE_DIR = Join-Path $Carpeta 'cache'
$env:UV_HTTP_TIMEOUT = '600'
$env:UV_CONCURRENT_DOWNLOADS = '2'
$env:VIRTUAL_ENV = Join-Path $Carpeta '.venv'
$lista = Join-Path $Carpeta 'requirements-pc.txt'
$hecho = Join-Path $Carpeta 'instalado.txt'
$huella = (Get-FileHash $lista -Algorithm SHA256).Hash
# El 31-12-2026 solo se quito Discord de la lista: quien ya tenia la de antes no tiene que instalar (ni bajar) nada.
if ((Test-Path $hecho) -and (Get-Content $hecho) -eq 'be902cca456486fc6308c3443f1aa21b0ceda89eec611c9eb5ce1f22625cdf0c') { Set-Content $hecho $huella }
if (-not (Test-Path $hecho) -or (Get-Content $hecho) -ne $huella) {
    $uvzip = Join-Path $bajadas 'uv.zip'
    Bajar '3 de 5: instalador de Python (16 MB)' 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' `
        $uvzip 15809813 '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'
    tar.exe -xf $uvzip -C $bajadas
    if ($LASTEXITCODE -ne 0) { Parar 'No se pudo descomprimir. Vuelve a ejecutarlo.' }
    $uv = Join-Path $bajadas 'uv.exe'
    $torch = Join-Path $bajadas 'torch-2.16.0+cpu-cp312-cp312-win_amd64.whl'
    Bajar '3 de 5: calculadora del cerebro (132 MB)' 'https://download.pytorch.org/whl/cpu/torch-2.16.0%2Bcpu-cp312-cp312-win_amd64.whl' `
        $torch 132041201 '3ad05a0f6755d26f741ef6433f69e3ce22a7ccb8e2a8a9ec96d1900fa0c49be8'
    if (-not (Test-Path $python)) {
        Insistir '3 de 5: Python (22 MB)' { & $uv venv --clear --python-preference only-managed -p 3.12 $env:VIRTUAL_ENV }
    }
    Insistir '3 de 5: piezas del bot (unos 200 MB)' { & $uv pip install $torch -r $lista }
    if ($env:SystemRoot -and -not (Test-Path "$env:SystemRoot\System32\msvcp140_1.dll")) {
        $vc = Join-Path $bajadas 'vc_redist.x64.exe'
        Insistir '3 de 5: piezas de Microsoft (26 MB)' { curl.exe -L --fail -o $vc 'https://aka.ms/vs/17/release/vc_redist.x64.exe' }
        Write-Host 'Windows te pedira permiso: di que si.'
        Start-Process $vc '/install /passive /norestart' -Verb RunAs -Wait
    }
    Set-Content $hecho $huella
}

# 4. Los ojos: los modelos que leen la pantalla. Si ya estan, no baja nada.
Set-Location $Carpeta
Insistir '4 de 5: ojos del bot (25 MB la primera vez)' { & $python -c 'from clashroyalebuildabot.cli import main; main()' install }

Write-Host "`n5 de 5: prueba del cerebro en este PC" -ForegroundColor Cyan
if ($Cerebro -eq 'hog') { & $python -m juego.comprobar hog } else { & $python -m juego.comprobar }
if ($LASTEXITCODE -ne 0) { Write-Host 'Mandame una foto de esta ventana.' -ForegroundColor Yellow }
if ($SinEncender) { exit 0 }

Write-Host "`nEnciendo el bot. Deja esta ventana abierta." -ForegroundColor Green
if ($Cerebro -eq 'hog') { & $python -m bot.control jugar hog } else { & $python -m bot.control jugar }
if ($LASTEXITCODE -ne 0) { Parar 'El bot se cerro con un fallo. Mandame una foto de esta ventana.' }
