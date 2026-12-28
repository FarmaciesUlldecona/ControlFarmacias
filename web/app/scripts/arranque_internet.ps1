# H10-3: arranque automatico de la web en modo internet (npm run start:internet) con relanzamiento.
# Windows PowerShell 5.1. Solo ASCII en este fichero (PowerShell 5.1 lee como ANSI los ficheros sin BOM).
#
# - Si ya hay algo escuchando en el puerto (dev:real, Playwright u otra instancia): sale sin arrancar nada.
# - Si existe el fichero de parada (PARAR_INTERNET, lo crea parar_internet.ps1): sale sin arrancar.
# - Lanza "npm run start:internet" en web\app. Si el proceso termina, espera 30 s y lo relanza.
#   Maximo 5 relanzamientos por hora; si se supera, sale y lo anota.
# - Una sola instancia a la vez (mutex global).
# - Registro: solo fecha, hora, evento y codigo de salida. Nunca la salida de npm ni del servidor, ni .env*,
#   cookies, tokens o datos. Rotacion: si pasa de 1 MB, se renombra a .old.
# - No lee ni muestra .env.web (lo lee el propio servidor).
#
# Codigos de salida: 0 fichero de parada; 2 puerto ocupado; 3 limite de relanzamientos; 4 npm no encontrado;
# 5 otra instancia en marcha; 6 no se pudo comprobar el puerto (falla cerrado).
[CmdletBinding()]
param(
  [int]$Puerto = 4747,
  [string]$DirRegistro = 'C:\ControlFarmacias\logs_web',
  [int]$EsperaSegundos = 30,
  [int]$MaxRelanzamientosHora = 5
)

$ErrorActionPreference = 'Stop'
$DirApp = Split-Path -Parent $PSScriptRoot
$Registro = Join-Path $DirRegistro 'arranque_internet.log'
$FicheroParada = Join-Path $DirRegistro 'PARAR_INTERNET'

function Write-RegistroInternet {
  param([string]$Evento, [string]$Codigo = '')
  try {
    if (-not (Test-Path -LiteralPath $DirRegistro)) { New-Item -ItemType Directory -Force -Path $DirRegistro | Out-Null }
    if ((Test-Path -LiteralPath $Registro) -and ((Get-Item -LiteralPath $Registro).Length -gt 1MB)) {
      Move-Item -LiteralPath $Registro -Destination ($Registro + '.old') -Force
    }
    $linea = '{0} {1} codigo={2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Evento, $Codigo
    Add-Content -LiteralPath $Registro -Value $linea -Encoding UTF8
  } catch { }
}

function Test-PuertoOcupado {
  # Cualquier direccion local (no solo 127.0.0.1). Si no se puede comprobar, se trata como ocupado (falla cerrado).
  try {
    $c = @(Get-NetTCPConnection -State Listen -LocalPort $Puerto -ErrorAction SilentlyContinue)
    if ($c.Count -gt 0) { return 'ocupado' }
    return 'libre'
  } catch { return 'desconocido' }
}

# Una sola instancia del bucle (tambien entre la tarea programada y un -Reanudar manual).
$mutex = New-Object System.Threading.Mutex($false, 'Global\ControlFarmacias_arranque_internet')
$propio = $false
try { $propio = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $propio = $true }
if (-not $propio) { Write-RegistroInternet 'salida_otra_instancia_en_marcha' '5'; exit 5 }

try {
  $npm = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue
  if ($null -eq $npm) { Write-RegistroInternet 'salida_npm_no_encontrado' '4'; exit 4 }

  $relanzamientos = @()
  $primera = $true
  while ($true) {
    if (Test-Path -LiteralPath $FicheroParada) { Write-RegistroInternet 'salida_fichero_parada' '0'; exit 0 }
    $puerto = Test-PuertoOcupado
    if ($puerto -eq 'ocupado') { Write-RegistroInternet ('salida_puerto_ocupado puerto=' + $Puerto) '2'; exit 2 }
    if ($puerto -eq 'desconocido') { Write-RegistroInternet ('salida_puerto_no_comprobable puerto=' + $Puerto) '6'; exit 6 }

    if (-not $primera) {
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
    $codigo = ''
    try {
      # Sin redirigir la salida: nada de npm ni del servidor llega al registro.
      $p = Start-Process -FilePath $npm.Source -ArgumentList 'run', 'start:internet' -WorkingDirectory $DirApp -NoNewWindow -PassThru
      $null = $p.Handle # necesario en PowerShell 5.1 para leer ExitCode despues
      $p.WaitForExit()
      $codigo = [string]$p.ExitCode
    } catch {
      $codigo = 'error_al_lanzar'
    }
    Write-RegistroInternet 'proceso_terminado' $codigo
    $primera = $false

    if (Test-Path -LiteralPath $FicheroParada) { Write-RegistroInternet 'salida_fichero_parada' '0'; exit 0 }
    Start-Sleep -Seconds $EsperaSegundos
  }
} finally {
  if ($propio) { try { $mutex.ReleaseMutex() } catch { } }
  $mutex.Dispose()
}
