# Instala y abre el Android de prueba en Windows 11, sin Android Studio.
# Baja 2 GB de Google. Si se corta el internet o cierras la ventana, vuelve a ejecutarlo: sigue donde iba.
# La segunda vez que se ejecuta ya no baja nada: solo abre el Android.
param([string]$Carpeta = "$env:SystemDrive\ClashAI-Android", [switch]$SinAbrir)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$base = 'https://dl.google.com/android/repository'
$piezas = @(
    @{ n = '1 de 3: herramientas (8 MB)'; url = "$base/platform-tools_r37.0.4-win.zip"; bytes = 8186951
       sha = '1f41bf0a29e264e62226a9800c7e5b7c0f2b39e8'; en = '.'; queda = 'platform-tools' },
    @{ n = '2 de 3: emulador (457 MB)'; url = "$base/emulator-windows_x64-16970787.zip"; bytes = 456613348
       sha = '7599293267e61ce67423f87848ff8219da09258b'; en = '.'; queda = 'emulator' },
    @{ n = '3 de 3: Android 14 (1.511 MB)'; url = "$base/sys-img/google_apis_playstore/x86_64-34_r14.zip"; bytes = 1510752654
       sha = '01d32617fd1937e540faf8731d70cf50e35af854'; en = 'system-images/android-34/google_apis_playstore'
       queda = 'system-images/android-34/google_apis_playstore/x86_64' }
)

function Parar($texto) { Write-Host "`n$texto" -ForegroundColor Yellow; Read-Host 'Pulsa Enter para cerrar' | Out-Null; exit 1 }

New-Item -ItemType Directory -Force $Carpeta, "$Carpeta/descargas", "$Carpeta/platforms", "$Carpeta/avd" | Out-Null
$disco = (Get-Item $Carpeta).PSDrive
if (-not (Test-Path "$Carpeta/listo.txt") -and $disco.Free -lt 20GB) {
    Parar ('Hacen falta 20 GB libres y quedan {0:N0}. Libera espacio y vuelve a ejecutarlo.' -f ($disco.Free / 1GB))
}

foreach ($p in $piezas) {
    $marca = Join-Path $Carpeta "$($p.queda)/.completo"
    if (Test-Path $marca) { continue }
    $zip = Join-Path $Carpeta "descargas/$(Split-Path $p.url -Leaf)"
    Write-Host "`nParte $($p.n)" -ForegroundColor Cyan
    $intentos = 0
    while (-not (Test-Path $zip) -or (Get-Item $zip).Length -lt $p.bytes) {
        curl.exe -L --fail -C - --connect-timeout 30 --speed-limit 1 --speed-time 60 -o $zip $p.url
        if ($LASTEXITCODE -ne 0) {
            if (++$intentos -ge 200) { Parar 'No hay internet. Vuelve a ejecutarlo cuando vuelva: no se pierde lo bajado.' }
            Write-Host 'Se corto. Sigo en 10 segundos donde iba...' -ForegroundColor Yellow
            Start-Sleep 10
        }
    }
    Write-Host 'Compruebo que llego bien...'
    if ((Get-FileHash $zip -Algorithm SHA1).Hash -ne $p.sha) {
        Remove-Item $zip
        Parar 'El archivo llego dañado y lo borre. Vuelve a ejecutarlo para bajar solo esa parte.'
    }
    Write-Host 'Descomprimo...'
    $destino = Join-Path $Carpeta $p.en
    New-Item -ItemType Directory -Force $destino | Out-Null
    tar.exe -xf $zip -C $destino
    if ($LASTEXITCODE -ne 0) { Parar 'No se pudo descomprimir. Haz una foto de esta ventana y mandamela.' }
    New-Item -ItemType File -Force $marca | Out-Null
    Remove-Item $zip
}

# El telefono: vertical, 720x1280 (lo que lee el bot), 4 nucleos y 4 GB.
$avd = "$Carpeta/avd/clash.avd"
if (-not (Test-Path "$avd/config.ini")) {
    New-Item -ItemType Directory -Force $avd | Out-Null
    $config = @'
AvdId=clash
avd.ini.displayname=ClashAI
avd.ini.encoding=UTF-8
PlayStore.enabled=true
abi.type=x86_64
hw.cpu.arch=x86_64
hw.cpu.ncore=4
hw.ramSize=4096
vm.heapSize=512
disk.dataPartition.size=10G
image.sysdir.1=system-images/android-34/google_apis_playstore/x86_64/
tag.id=google_apis_playstore
tag.display=Google Play
target=android-34
hw.lcd.width=720
hw.lcd.height=1280
hw.lcd.density=320
hw.initialOrientation=portrait
hw.gpu.enabled=yes
hw.gpu.mode=auto
hw.keyboard=yes
hw.mainKeys=no
hw.audioInput=no
hw.camera.back=none
hw.camera.front=none
hw.sdCard=no
showDeviceFrame=no
'@
    [IO.File]::WriteAllText("$avd/config.ini", $config.Replace("`r", ''))
    [IO.File]::WriteAllText("$Carpeta/avd/clash.ini", "avd.ini.encoding=UTF-8`npath=$avd`ntarget=android-34`n")
}
New-Item -ItemType File -Force "$Carpeta/listo.txt" | Out-Null
$env:ANDROID_SDK_ROOT = $Carpeta
$env:ANDROID_HOME = $Carpeta
$env:ANDROID_AVD_HOME = "$Carpeta/avd"
# Si hay otro adb en el PC, los dos se cierran el uno al otro: aqui solo se ve el nuestro.
$env:PATH = (@("$Carpeta\platform-tools") + ($env:PATH -split ';' | Where-Object { $_ -and -not (Test-Path (Join-Path $_ 'adb.exe')) })) -join ';'
if ($SinAbrir) { Write-Host 'Instalado.'; exit 0 }

$emulador = Join-Path $Carpeta 'emulator/emulator.exe'
& $emulador -accel-check
if ($LASTEXITCODE -ne 0) {
    Write-Host "`nFalta encender una funcion de Windows para que el Android vaya rapido (Plataforma del hipervisor)." -ForegroundColor Yellow
    Write-Host 'Windows te pedira permiso: di que si. No cambia nada mas.'
    Read-Host 'Pulsa Enter para seguir' | Out-Null
    try {
        $r = Start-Process dism.exe '/Online /Enable-Feature /FeatureName:HypervisorPlatform /All /NoRestart' -Verb RunAs -Wait -PassThru
    } catch { Parar 'No se dio el permiso. Vuelve a ejecutarlo cuando quieras activarla.' }
    if ($r.ExitCode -notin 0, 3010) { Parar "Windows no la pudo encender (codigo $($r.ExitCode)). Mandame una foto de esta ventana." }
    Parar 'Hecho. REINICIA el PC y vuelve a ejecutar lo mismo.'
}
Write-Host "`nAbro el Android. La primera vez puede tardar varios minutos y verse negro un rato: es normal. No cierres esta ventana mientras lo uses." -ForegroundColor Green
& $emulador -avd clash -no-audio -no-metrics
if ($LASTEXITCODE -ne 0) { Parar 'El Android se cerro con un error. Mandame una foto de esta ventana.' }
