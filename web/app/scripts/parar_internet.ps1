# H10-3: parar la web en modo internet sin que el bucle de arranque_internet.ps1 la relance.
# Windows PowerShell 5.1. Solo ASCII en este fichero (PowerShell 5.1 lee como ANSI los ficheros sin BOM).
#
# Sin parametros:
#   1. crea el fichero de parada (PARAR_INTERNET) para que el bucle no relance;
#   2. para SOLO el proceso node que escucha en 127.0.0.1:<Puerto> (y su arbol); nunca otro node.
# Con -Reanudar: borra el fichero de parada y relanza arranque_internet.ps1 (por la tarea programada si existe;
#   si no, en segundo plano). Si el puerto ya esta ocupado, arranque_internet.ps1 sale sin arrancar nada.
#
# Registro: el mismo de arranque_internet.ps1; solo fecha, hora, evento y codigo.
[CmdletBinding()]
param(
  [switch]$Reanudar,
  [int]$Puerto = 4747,
  [string]$DirRegistro = 'C:\ControlFarmacias\logs_web',
  [string]$RutaTarea = '\ControlFarmacias\',
  [string]$NombreTarea = 'Web internet'
)

$ErrorActionPreference = 'Stop'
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

if ($Reanudar) {
  if (Test-Path -LiteralPath $FicheroParada) { Remove-Item -LiteralPath $FicheroParada -Force }
  Write-RegistroInternet 'reanudar_fichero_parada_borrado'
  $tarea = Get-ScheduledTask -TaskPath $RutaTarea -TaskName $NombreTarea -ErrorAction SilentlyContinue
  if ($null -ne $tarea) {
    Start-ScheduledTask -TaskPath $RutaTarea -TaskName $NombreTarea
    Write-RegistroInternet 'reanudar_tarea_programada_lanzada'
    Write-Output 'Reanudado: tarea programada lanzada.'
  } else {
    $script = Join-Path $PSScriptRoot 'arranque_internet.ps1'
    Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -ArgumentList @(
      '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $script + '"'),
      '-Puerto', $Puerto, '-DirRegistro', ('"' + $DirRegistro + '"')
    ) | Out-Null
    Write-RegistroInternet 'reanudar_script_lanzado_sin_tarea'
    Write-Output 'Reanudado: arranque_internet.ps1 lanzado en segundo plano.'
  }
  exit 0
}

# 1. Fichero de parada (antes de parar el proceso: el bucle lo mira al terminar node).
if (-not (Test-Path -LiteralPath $DirRegistro)) { New-Item -ItemType Directory -Force -Path $DirRegistro | Out-Null }
if (-not (Test-Path -LiteralPath $FicheroParada)) { New-Item -ItemType File -Path $FicheroParada | Out-Null }
Write-RegistroInternet 'parada_solicitada'

# 2. Solo el node que escucha en 127.0.0.1:<Puerto>.
$conexiones = @(Get-NetTCPConnection -State Listen -LocalAddress '127.0.0.1' -LocalPort $Puerto -ErrorAction SilentlyContinue)
if ($conexiones.Count -eq 0) {
  Write-RegistroInternet ('parada_sin_proceso_escuchando puerto=' + $Puerto)
  Write-Output ('Nada escuchando en 127.0.0.1:' + $Puerto + '. Fichero de parada creado.')
  exit 0
}
$codigoSalida = 0
foreach ($idProceso in @($conexiones | ForEach-Object { $_.OwningProcess } | Sort-Object -Unique)) {
  $proceso = Get-Process -Id $idProceso -ErrorAction SilentlyContinue
  if ($null -eq $proceso -or $proceso.ProcessName -ne 'node') {
    Write-RegistroInternet ('parada_no_es_node pid=' + $idProceso) '1'
    Write-Output ('El proceso ' + $idProceso + ' que escucha en 127.0.0.1:' + $Puerto + ' no es node: no se para.')
    $codigoSalida = 1
    continue
  }
  & taskkill.exe /PID $idProceso /T /F | Out-Null
  $codigo = $LASTEXITCODE
  Write-RegistroInternet ('parada_node_detenido pid=' + $idProceso) ([string]$codigo)
  Write-Output ('node ' + $idProceso + ' detenido (codigo ' + $codigo + ').')
  if ($codigo -ne 0) { $codigoSalida = $codigo }
}
exit $codigoSalida
