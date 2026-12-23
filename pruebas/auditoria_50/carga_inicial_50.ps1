# Ventana de la 50, carga inicial del lector IA con el rol cf_lector_ia (la lanza Pio, DECISION DE PIO 2026-12-15).
# Desde la terminal de despliegue, en C:\ControlFarmacias\Programa:
#   powershell -NoProfile -ExecutionPolicy Bypass -File pruebas\auditoria_50\carga_inicial_50.ps1
# Es un proceso aparte: CONTROLFARMACIAS_LECTOR_IA_DB_URL existe solo dentro de el y se borra al terminar (ni la
# terminal, ni Windows, ni las tareas, ni los tests la ven). Host y puerto salen de CONTROLFARMACIAS_SUPABASE_DB_URL
# (la de despliegue); el usuario pasa a cf_lector_ia (pooler: cf_lector_ia.<ref>). Pide la contrasena sin mostrarla.
# No imprime la URL ni la contrasena. El escritor vuelve a comprobar proyecto y usuario antes de conectar.
# Falla cerrado (codigo 2, sin pedir contrasena ni conectar) si falta la conexion de despliegue, si su destino no es
# el proyecto vklaiuytvegkelgyspxc con el usuario postgres o si la puerta git no esta abierta (arbol limpio y HEAD
# subido). -Comprobar: solo comprueba el destino y sale (codigo 0). Si la URL de despliegue es la del pooler, la
# carga es tambien la prueba de acceso por el pooler que pide REGLAS tras fijar la contrasena.
param([switch]$Comprobar)
$ErrorActionPreference = "Stop"
$ref = "vklaiuytvegkelgyspxc"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
if (-not $env:CONTROLFARMACIAS_SUPABASE_DB_URL) { Write-Host "FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL (usa la terminal de despliegue)"; exit 2 }
try { $u = [uri]$env:CONTROLFARMACIAS_SUPABASE_DB_URL } catch { Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2 }
if (-not $u.IsAbsoluteUri) { Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2 }
$usuarioDespliegue = [uri]::UnescapeDataString($u.UserInfo.Split(":")[0])
if ($u.Host -eq "db.$ref.supabase.co" -and $usuarioDespliegue -eq "postgres") {
    $usuario = "cf_lector_ia"
} elseif ($u.Host.EndsWith(".pooler.supabase.com") -and $usuarioDespliegue -eq "postgres.$ref") {
    $usuario = "cf_lector_ia.$ref"
} else {
    Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2
}
$puerto = if ($u.Port -gt 0) { $u.Port } else { 5432 }
if ($Comprobar) { Write-Host "DESTINO_OK $($u.Host):$puerto como $usuario"; exit 0 }
# Puerta git (arbol limpio y HEAD ya subido al main del remoto) antes de pedir la contrasena.
Set-Location $raiz
& (Join-Path $raiz ".venv\Scripts\python.exe") -B (Join-Path $raiz "pruebas\auditoria_50\fijar_contrasena_cf_lector_ia.py") --puerta
if ($LASTEXITCODE -ne 0) { Write-Host "PUERTA_GIT_CERRADA"; exit 2 }
$s = Read-Host "Contrasena de cf_lector_ia" -AsSecureString
$b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
$codigo = 1
try {
    $pw = [Runtime.InteropServices.Marshal]::PtrToStringAuto($b)
    $env:CONTROLFARMACIAS_LECTOR_IA_DB_URL = "postgresql://" + [uri]::EscapeDataString($usuario) + ":" + [uri]::EscapeDataString($pw) + "@" + $u.Host + ":" + $puerto + "/postgres"
    Remove-Variable pw
    Write-Host "Destino: $($u.Host) como $usuario. Carga inicial..."
    Set-Location $raiz
    & (Join-Path $raiz ".venv\Scripts\python.exe") -B -m src.facturas.lector_ia.escritor_supabase --carga-inicial
    $codigo = $LASTEXITCODE
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)
    Remove-Item Env:CONTROLFARMACIAS_LECTOR_IA_DB_URL -ErrorAction SilentlyContinue
}
Write-Host "CODIGO DE SALIDA: $codigo"
exit $codigo
