# Abre Clash Royale en el emulador y copia al portapapeles por que se cierra. No cambia nada.
# Solo copia lineas del juego y de su cierre, y datos del telefono de prueba.
$ErrorActionPreference = 'Continue'
$adb = "$env:SystemDrive\ClashAI-Android\platform-tools\adb.exe"
$juego = 'com.supercell.clashroyale'
if ((& $adb get-state) -ne 'device') { Write-Host 'El emulador no esta abierto o aun esta cargando.' -ForegroundColor Yellow; Read-Host 'Pulsa Enter' | Out-Null; exit 1 }
if (-not (& $adb shell pm path $juego)) { Write-Host 'Clash Royale no esta instalado en el emulador.' -ForegroundColor Yellow; Read-Host 'Pulsa Enter' | Out-Null; exit 1 }
Write-Host 'Abro el juego y miro 40 segundos. No toques el emulador...' -ForegroundColor Cyan
& $adb shell am force-stop $juego
& $adb logcat -b all -c
& $adb shell monkey -p $juego -c android.intent.category.LAUNCHER 1 | Out-Null
$id = $null
for ($i = 0; $i -lt 10 -and -not $id; $i++) { Start-Sleep 1; $id = & $adb shell pidof $juego }
Start-Sleep 35
$vivo = & $adb shell pidof $juego
$que = "$juego|FATAL|Fatal signal|DEBUG   |AndroidRuntime|ndk_translation|am_crash|am_proc_died|am_kill|lowmemorykiller|OutOfMemory|has died|exited|backtrace|signal \d"
if ($id) { $que += "|\(\s*$(([string]$id).Trim())\)" }
$lineas = & $adb logcat -b all -d -v time | Select-String -Pattern $que | Select-Object -Last 160 | ForEach-Object { $_.Line }
$datos = @(
    "sigue abierto: $([bool]$vivo)"
    "android: $(& $adb shell getprop ro.build.version.release)  $(& $adb shell getprop ro.product.cpu.abilist)"
    "version del juego: $((& $adb shell dumpsys package $juego | Select-String 'versionName|primaryCpuAbi') -join ' ')"
    "memoria: $((& $adb shell cat /proc/meminfo | Select-Object -First 3) -join ' ')"
    "espacio: $((& $adb shell df -h /data | Select-Object -Last 1))"
    "graficos: $((& $adb shell dumpsys SurfaceFlinger | Select-String 'GLES' | Select-Object -First 1))"
)
($datos + '----' + $lineas) -join "`r`n" | Set-Clipboard
Write-Host "`nListo. Ya esta copiado: ve al chat y pulsa Control + V." -ForegroundColor Green
Read-Host 'Pulsa Enter para cerrar' | Out-Null
