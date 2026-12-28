# H10-3: parar la web en modo internet sin que el bucle de arranque_internet.ps1 la relance.
# Windows PowerShell 5.1. Solo ASCII en este fichero (PowerShell 5.1 lee como ANSI los ficheros sin BOM).
#
# Sin parametros:
#   1. crea el fichero de parada (PARAR_INTERNET) para que el bucle no relance;
#   2. para SOLO el proceso node que escucha en 127.0.0.1:<Puerto> (y su arbol); nunca otro node.
# Con -Reanudar: borra el fichero de parada y relanza arranque_internet.ps1: con los valores normales, por la tarea
#   programada si existe; en modo prueba (otro puerto, otra carpeta o -ComandoPrueba), siempre el script directo
#   con esos parametros. Si el puerto ya esta ocupado, arranque_internet.ps1 sale sin arrancar nada.
#
# Modo prueba (H10-3b): -Puerto <n>  -CarpetaLog <carpeta>; con -Reanudar, tambien -ComandoPrueba,
#   -EsperaSegundos y -MaxRelanzamientosHora, que pasan a arranque_internet.ps1.
# H10-3b: ninguna variable del script se llama como un parametro (PowerShell no distingue mayusculas).
#
# Registro: el mismo de arranque_internet.ps1; solo fecha, hora, evento y codigo.
[CmdletBinding()]
param(
  [switch]$Reanudar,
  [int]$Puerto = 4747,
  [string]$CarpetaLog = 'C:\ControlFarmacias\logs_web',
  [string]$ComandoPrueba = '',
  [int]$EsperaSegundos = 30,
  [int]$MaxRelanzamientosHora = 5,
  [string]$RutaTarea = '\ControlFarmacias\',
  [string]$NombreTarea = 'Web internet'
)

$ErrorActionPreference = 'Stop'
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

if ($Reanudar) {
  if (Test-Path -LiteralPath $rutaParada) { Remove-Item -LiteralPath $rutaParada -Force }
  Write-RegistroInternet 'reanudar_fichero_parada_borrado'
  $esNormal = ($Puerto -eq 4747) -and ($CarpetaLog -eq 'C:\ControlFarmacias\logs_web') -and ($ComandoPrueba -eq '')
  $tarea = $null
  if ($esNormal) { $tarea = Get-ScheduledTask -TaskPath $RutaTarea -TaskName $NombreTarea -ErrorAction SilentlyContinue }
  if ($null -ne $tarea) {
    Start-ScheduledTask -TaskPath $RutaTarea -TaskName $NombreTarea
    Write-RegistroInternet 'reanudar_tarea_programada_lanzada'
    Write-Output 'Reanudado: tarea programada lanzada.'
  } else {
    $rutaArranque = Join-Path $PSScriptRoot 'arranque_internet.ps1'
    $argumentos = @(
      '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $rutaArranque + '"'),
      '-Puerto', [string]$Puerto, '-CarpetaLog', ('"' + $CarpetaLog + '"'),
      '-EsperaSegundos', [string]$EsperaSegundos, '-MaxRelanzamientosHora', [string]$MaxRelanzamientosHora
    )
    if ($ComandoPrueba -ne '') { $argumentos += @('-ComandoPrueba', ('"' + $ComandoPrueba + '"')) }
    Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -ArgumentList $argumentos | Out-Null
    Write-RegistroInternet 'reanudar_script_lanzado_sin_tarea'
    Write-Output 'Reanudado: arranque_internet.ps1 lanzado en segundo plano.'
  }
  exit 0
}

# 1. Fichero de parada (antes de parar el proceso: el bucle lo mira al terminar node).
if (-not (Test-Path -LiteralPath $CarpetaLog)) { New-Item -ItemType Directory -Force -Path $CarpetaLog | Out-Null }
if (-not (Test-Path -LiteralPath $rutaParada)) { New-Item -ItemType File -Path $rutaParada | Out-Null }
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
  $codigoTaskkill = $LASTEXITCODE
  Write-RegistroInternet ('parada_node_detenido pid=' + $idProceso) ([string]$codigoTaskkill)
  Write-Output ('node ' + $idProceso + ' detenido (codigo ' + $codigoTaskkill + ').')
  if ($codigoTaskkill -ne 0) { $codigoSalida = $codigoTaskkill }
}
exit $codigoSalida
