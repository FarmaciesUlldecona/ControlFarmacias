# H10-3: arranque automatico de la web en modo internet (npm run start:internet) con relanzamiento.
# Windows PowerShell 5.1. Solo ASCII en este fichero (PowerShell 5.1 lee como ANSI los ficheros sin BOM).
#
# - Si ya hay algo escuchando en el puerto (dev:real, Playwright u otra instancia): sale sin arrancar nada.
# - Si existe el fichero de parada (PARAR_INTERNET, lo crea parar_internet.ps1): sale sin arrancar.
# - Lanza "npm run start:internet" en web\app. Si el proceso termina, espera 30 s y lo relanza.
#   Maximo 5 relanzamientos por hora; si se supera, sale y lo anota.
# - Una sola instancia por puerto (mutex global).
# - Registro: solo fecha, hora, evento y codigo de salida. Nunca la salida de npm ni del servidor, ni .env*,
#   cookies, tokens o datos. Rotacion: si pasa de 1 MB, se renombra a .old.
# - No lee ni muestra .env.web (lo lee el propio servidor).
#
# Modo prueba (H10-3b; sin estos parametros el comportamiento normal no cambia):
#   -Puerto <n>  -CarpetaLog <carpeta>  -ComandoPrueba "<orden>" (se lanza con cmd /c en lugar de npm)
#   -EsperaSegundos <n>  -MaxRelanzamientosHora <n>
#
# H10-3b: PowerShell no distingue mayusculas en los nombres de variable: ninguna variable del script puede
# llamarse como un parametro (antes "$puerto = ..." escribia "libre" en [int]$Puerto y el script fallaba).
#
# Codigos de salida: 0 fichero de parada; 2 puerto ocupado; 3 limite de relanzamientos; 4 npm no encontrado;
# 5 otra instancia en marcha; 6 no se pudo comprobar el puerto (falla cerrado).
[CmdletBinding()]
param(
  [int]$Puerto = 4747,
  [string]$CarpetaLog = 'C:\ControlFarmacias\logs_web',
  [string]$ComandoPrueba = '',
  [int]$EsperaSegundos = 30,
  [int]$MaxRelanzamientosHora = 5
)

$ErrorActionPreference = 'Stop'
$rutaApp = Split-Path -Parent $PSScriptRoot
$rutaRegistro = Join-Path $CarpetaLog 'arranque_internet.log'
$rutaParada = Join-Path $CarpetaLog 'PARAR_INTERNET'

function Write-RegistroInternet {
  param([string]$Evento, [string]$Resultado = '')
  try {
    if (-not (Test-Path -LiteralPath $CarpetaLog)) { New-Item -ItemType Directory -Force -Path $CarpetaLog | Out-Null }
    if ((Test-Path -LiteralPath $rutaRegistro) -and ((Get-Item -LiteralPath $rutaRegistro).Length -gt 1MB)) {
      Move-Item -LiteralPath $rutaRegistro -Destination ($rutaRegistro + '.old') -Force
    }
    $linea = '{0} {1} codigo={2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Evento, $Resultado
    Add-Content -LiteralPath $rutaRegistro -Value $linea -Encoding UTF8
  } catch { }
}

function Get-EstadoPuerto {
  # Devuelve exactamente una cadena: 'ocupado', 'libre' o 'desconocido'. Cualquier direccion local, no solo
  # 127.0.0.1. Si no se puede comprobar: 'desconocido' (falla cerrado).
  try {
    $conexiones = @(Get-NetTCPConnection -State Listen -LocalPort $Puerto -ErrorAction SilentlyContinue)
    if ($conexiones.Count -gt 0) { return 'ocupado' }
    return 'libre'
  } catch { return 'desconocido' }
}

# Una sola instancia del bucle por puerto (tambien entre la tarea programada y un -Reanudar manual).
$mutex = New-Object System.Threading.Mutex($false, ('Global\ControlFarmacias_arranque_internet_' + $Puerto))
$mutexPropio = $false
try { $mutexPropio = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $mutexPropio = $true }
if (-not $mutexPropio) { Write-RegistroInternet 'salida_otra_instancia_en_marcha' '5'; exit 5 }

try {
  if ($ComandoPrueba -ne '') {
    $ejecutable = $env:ComSpec
    $argumentos = @('/d', '/c', $ComandoPrueba)
    Write-RegistroInternet ('modo_prueba puerto=' + $Puerto)
  } else {
    $npm = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue
    if ($null -eq $npm) { Write-RegistroInternet 'salida_npm_no_encontrado' '4'; exit 4 }
    $ejecutable = $npm.Source
    $argumentos = @('run', 'start:internet')
  }

  $relanzamientos = @()
  $esPrimera = $true
  while ($true) {
    if (Test-Path -LiteralPath $rutaParada) { Write-RegistroInternet 'salida_fichero_parada' '0'; exit 0 }
    $estadoPuerto = Get-EstadoPuerto
    if ($estadoPuerto -eq 'ocupado') { Write-RegistroInternet ('salida_puerto_ocupado puerto=' + $Puerto) '2'; exit 2 }
    if ($estadoPuerto -ne 'libre') { Write-RegistroInternet ('salida_puerto_no_comprobable puerto=' + $Puerto) '6'; exit 6 }

    if (-not $esPrimera) {
      $haceUnaHora = (Get-Date).AddHours(-1)
      $relanzamientos = @($relanzamientos | Where-Object { $_ -ge $haceUnaHora })
      if ($relanzamientos.Count -ge $MaxRelanzamientosHora) {
        Write-RegistroInternet ('salida_limite_relanzamientos max=' + $MaxRelanzamientosHora + '_por_hora') '3'
        exit 3
      }
      $relanzamientos += (Get-Date)
      Write-RegistroInternet ('relanzamiento n=' + $relanzamientos.Count + '_en_la_ultima_hora')
    }

    Write-RegistroInternet 'arranque_start_internet'
    $codigoProceso = ''
    try {
      # Sin redirigir la salida: nada de npm ni del servidor llega al registro.
      $proceso = Start-Process -FilePath $ejecutable -ArgumentList $argumentos -WorkingDirectory $rutaApp -NoNewWindow -PassThru
      $null = $proceso.Handle # necesario en PowerShell 5.1 para leer ExitCode despues
      $proceso.WaitForExit()
      $codigoProceso = [string]$proceso.ExitCode
    } catch {
      $codigoProceso = 'error_al_lanzar'
    }
    Write-RegistroInternet 'proceso_terminado' $codigoProceso
    $esPrimera = $false

    if (Test-Path -LiteralPath $rutaParada) { Write-RegistroInternet 'salida_fichero_parada' '0'; exit 0 }
    Start-Sleep -Seconds $EsperaSegundos
  }
} finally {
  if ($mutexPropio) { try { $mutex.ReleaseMutex() } catch { } }
  $mutex.Dispose()
}
