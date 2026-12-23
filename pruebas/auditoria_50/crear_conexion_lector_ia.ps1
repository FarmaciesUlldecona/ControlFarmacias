# Crea (o sustituye) la conexion cifrada de las pasadas del lector IA (DECISION DE PIO, 2026-12-16). La lanza Pio
# como Usuari (el mismo usuario de la tarea: DPAPI solo descifra con ese usuario y en este equipo), desde la terminal
# de despliegue, en C:\ControlFarmacias\Programa:
#   powershell -NoProfile -ExecutionPolicy Bypass -File pruebas\auditoria_50\crear_conexion_lector_ia.ps1
# Host y puerto salen de CONTROLFARMACIAS_SUPABASE_DB_URL, como en carga_inicial_50.ps1; el usuario pasa a
# cf_lector_ia (pooler: cf_lector_ia.<ref>). Pide la contrasena dos veces sin mostrarla (la pega Pio desde su gestor),
# prueba la conexion (escritor_supabase --probar: destino demostrado, current_user = cf_lector_ia, sin escribir nada)
# y solo entonces guarda la URL cifrada con DPAPI de Usuari (ConvertFrom-SecureString) en -Archivo. Nunca en claro en un
# fichero, nunca como variable de usuario o de sistema; no imprime la URL ni la contrasena.
# Falla cerrado (codigo 2, sin pedir contrasena ni conectar) si falta la conexion de despliegue, si su destino no es el
# proyecto vklaiuytvegkelgyspxc con el usuario postgres, si la puerta git no esta abierta o si el fichero ya existe
# sin -Reemplazar. Contrasenas distintas, de menos de 24 caracteres o prueba fallida: codigo 2 y el fichero no cambia.
# -Comprobar: solo comprueba el destino y el fichero y sale (codigo 0).
param(
    [switch]$Comprobar,
    [switch]$Reemplazar,
    [string]$Archivo = "C:\ControlFarmacias\credenciales\lector_ia_db_url.dpapi"
)
$ErrorActionPreference = "Stop"
$ref = "vklaiuytvegkelgyspxc"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $raiz ".venv\Scripts\python.exe"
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
$existe = Test-Path -LiteralPath $Archivo
if ($existe -and -not $Reemplazar) { Write-Host "ARCHIVO_EXISTENTE (usa -Reemplazar para cambiar la contrasena)"; exit 2 }
if ($Comprobar) { Write-Host "DESTINO_OK $($u.Host):$puerto como $usuario; archivo $Archivo"; exit 0 }
# Puerta git (arbol limpio y HEAD ya subido al main del remoto) antes de pedir la contrasena.
Set-Location $raiz
& $python -B (Join-Path $raiz "pruebas\auditoria_50\fijar_contrasena_cf_lector_ia.py") --puerta
if ($LASTEXITCODE -ne 0) { Write-Host "PUERTA_GIT_CERRADA"; exit 2 }
$s1 = Read-Host "Contrasena de cf_lector_ia" -AsSecureString
$s2 = Read-Host "Repite la contrasena" -AsSecureString
$b1 = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s1)
$b2 = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s2)
$codigo = 2
$temporal = "$Archivo.nuevo"
try {
    $p1 = [Runtime.InteropServices.Marshal]::PtrToStringAuto($b1)
    $p2 = [Runtime.InteropServices.Marshal]::PtrToStringAuto($b2)
    if ($p1 -cne $p2) { Write-Host "NO_COINCIDEN"; exit 2 }
    if ($p1.Length -lt 24) { Write-Host "DEMASIADO_CORTA"; exit 2 }
    $url = "postgresql://" + [uri]::EscapeDataString($usuario) + ":" + [uri]::EscapeDataString($p1) + "@" + $u.Host + ":" + $puerto + "/postgres"
    Remove-Variable p1, p2
    $env:CONTROLFARMACIAS_LECTOR_IA_DB_URL = $url
    Write-Host "Destino: $($u.Host) como $usuario. Prueba de conexion..."
    & $python -B -m src.facturas.lector_ia.escritor_supabase --probar
    if ($LASTEXITCODE -ne 0) { Write-Host "PRUEBA_FALLIDA: el fichero no se toca"; exit 2 }
    $carpeta = Split-Path -Parent $Archivo
    if (-not (Test-Path -LiteralPath $carpeta)) { New-Item -ItemType Directory -Path $carpeta | Out-Null }
    $cifrada = ConvertFrom-SecureString -SecureString (ConvertTo-SecureString -String $url -AsPlainText -Force)
    Remove-Variable url
    [IO.File]::WriteAllText($temporal, $cifrada)
    # Comprobacion: el fichero nuevo se descifra con este usuario y da la misma URL (sin imprimirla).
    $bc = [Runtime.InteropServices.Marshal]::SecureStringToBSTR((ConvertTo-SecureString -String ([IO.File]::ReadAllText($temporal).Trim())))
    try {
        $igual = ([Runtime.InteropServices.Marshal]::PtrToStringAuto($bc) -ceq $env:CONTROLFARMACIAS_LECTOR_IA_DB_URL)
    } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bc) }
    if (-not $igual) { Write-Host "CIFRADO_NO_VERIFICADO: el fichero no se toca"; exit 2 }
    Move-Item -LiteralPath $temporal -Destination $Archivo -Force
    Write-Host "CONEXION_CIFRADA_OK $Archivo (DPAPI de $env:USERNAME)"
    $codigo = 0
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b1)
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b2)
    Remove-Item Env:CONTROLFARMACIAS_LECTOR_IA_DB_URL -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $temporal -ErrorAction SilentlyContinue
}
exit $codigo
