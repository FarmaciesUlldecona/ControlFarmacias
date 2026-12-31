# Crea (o sustituye) la conexion cifrada de ESCRITURA del banco F2 (migracion 55, D55-1; orden de Pio del 2026-12-31):
# rol cf_banco, que solo tiene EXECUTE de cf_banco_registrar_ejecucion(jsonb). Patron de crear_conexion_banco.ps1.
# La lanza Pio como Usuari (el mismo usuario de la tarea de las 07:00: DPAPI solo descifra con ese usuario y en este
# equipo), en la ventana de la 55, despues de pruebas\auditoria_55\fijar_contrasena_cf_banco.py, desde la terminal de
# despliegue, en C:\ControlFarmacias\Programa:
#   powershell -NoProfile -ExecutionPolicy Bypass -File pruebas\banco\crear_conexion_banco_f2.ps1
# Host y puerto salen de CONTROLFARMACIAS_SUPABASE_DB_URL; el usuario pasa a cf_banco (pooler: cf_banco.<ref>). Pide la
# contrasena dos veces sin mostrarla (la pega Pio desde su gestor; la misma que acaba de fijar), prueba la conexion
# (python -m src.banco.escritura_bd --probar: destino demostrado, current_user = cf_banco y EXECUTE de la RPC, en una
# transaccion de solo lectura que se cierra con rollback; no llama a la RPC ni escribe nada) y solo entonces guarda la
# URL cifrada con DPAPI de Usuari (ConvertFrom-SecureString) en -Archivo. Nunca en claro en un fichero, nunca como
# variable de usuario o de sistema; no imprime la URL ni la contrasena. No cambia nada en la base.
# Falla cerrado (codigo 2, sin pedir contrasena ni conectar) si falta la conexion de despliegue, si su destino no es el
# proyecto vklaiuytvegkelgyspxc con el usuario postgres, si -Archivo cae dentro de un repositorio git, si la puerta git
# no esta abierta o si el fichero ya existe sin -Reemplazar. Contrasenas distintas, de menos de 24 caracteres o prueba
# fallida: codigo 2 y el fichero no cambia.
# -Comprobar: solo comprueba el destino y el fichero y sale (codigo 0).
param(
    [switch]$Comprobar,
    [switch]$Reemplazar,
    [string]$Archivo = "C:\ControlFarmacias\credenciales\banco_f2_db_url.dpapi"
)
$ErrorActionPreference = "Stop"
$ref = "vklaiuytvegkelgyspxc"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $raiz ".venv\Scripts\python.exe"
$variable = "CONTROLFARMACIAS_BANCO_F2_DB_URL"
if (-not $env:CONTROLFARMACIAS_SUPABASE_DB_URL) { Write-Host "FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL (usa la terminal de despliegue)"; exit 2 }
try { $u = [uri]$env:CONTROLFARMACIAS_SUPABASE_DB_URL } catch { Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2 }
if (-not $u.IsAbsoluteUri) { Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2 }
$usuarioDespliegue = [uri]::UnescapeDataString($u.UserInfo.Split(":")[0])
if ($u.Host -eq "db.$ref.supabase.co" -and $usuarioDespliegue -eq "postgres") {
    $usuario = "cf_banco"
} elseif ($u.Host.EndsWith(".pooler.supabase.com") -and $usuarioDespliegue -eq "postgres.$ref") {
    $usuario = "cf_banco.$ref"
} else {
    Write-Host "DESTINO_NO_DEMOSTRADO"; exit 2
}
$puerto = if ($u.Port -gt 0) { $u.Port } else { 5432 }
# El fichero cifrado, fuera de cualquier repositorio (ni este ni otro: ninguna carpeta con .git en su camino).
$completo = [IO.Path]::GetFullPath($Archivo)
$carpetaRepo = $null
$d = Split-Path -Parent $completo
while ($d) {
    if (Test-Path -LiteralPath (Join-Path $d ".git")) { $carpetaRepo = $d; break }
    $padre = Split-Path -Parent $d
    if ($padre -eq $d) { break }
    $d = $padre
}
if ($carpetaRepo -or $completo.StartsWith($raiz + "\", [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host "ARCHIVO_DENTRO_DE_UN_REPOSITORIO"; exit 2
}
$existe = Test-Path -LiteralPath $Archivo
if ($existe -and -not $Reemplazar) { Write-Host "ARCHIVO_EXISTENTE (usa -Reemplazar para sustituirlo)"; exit 2 }
if ($Comprobar) { Write-Host "DESTINO_OK $($u.Host):$puerto como $usuario; archivo $Archivo"; exit 0 }
# Puerta git (arbol limpio y HEAD ya subido al main del remoto) antes de pedir la contrasena.
Set-Location $raiz
& $python -B -m src.banco.vencimientos_bd --puerta
if ($LASTEXITCODE -ne 0) { Write-Host "PUERTA_GIT_CERRADA"; exit 2 }
$s1 = Read-Host "Contrasena de cf_banco" -AsSecureString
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
    Set-Item -Path "Env:$variable" -Value $url
    Write-Host "Destino: $($u.Host) como $usuario. Prueba de conexion (solo lectura, sin llamar a la RPC)..."
    & $python -B -m src.banco.escritura_bd --probar
    if ($LASTEXITCODE -ne 0) { Write-Host "PRUEBA_FALLIDA: el fichero no se toca"; exit 2 }
    $carpeta = Split-Path -Parent $Archivo
    if (-not (Test-Path -LiteralPath $carpeta)) { New-Item -ItemType Directory -Path $carpeta | Out-Null }
    $cifrada = ConvertFrom-SecureString -SecureString (ConvertTo-SecureString -String $url -AsPlainText -Force)
    Remove-Variable url
    [IO.File]::WriteAllText($temporal, $cifrada)
    # Comprobacion: el fichero nuevo se descifra con este usuario y da la misma URL (sin imprimirla).
    $bc = [Runtime.InteropServices.Marshal]::SecureStringToBSTR((ConvertTo-SecureString -String ([IO.File]::ReadAllText($temporal).Trim())))
    try {
        $igual = ([Runtime.InteropServices.Marshal]::PtrToStringAuto($bc) -ceq (Get-Item -Path "Env:$variable").Value)
    } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bc) }
    if (-not $igual) { Write-Host "CIFRADO_NO_VERIFICADO: el fichero no se toca"; exit 2 }
    Move-Item -LiteralPath $temporal -Destination $Archivo -Force
    Write-Host "CONEXION_CIFRADA_OK $Archivo (DPAPI de $env:USERNAME)"
    $codigo = 0
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b1)
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b2)
    Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $temporal -ErrorAction SilentlyContinue
}
exit $codigo
