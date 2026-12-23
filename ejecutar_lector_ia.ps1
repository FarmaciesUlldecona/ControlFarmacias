# Pasada del lector IA en sombra con la conexion de cf_lector_ia (DECISION DE PIO, 2026-12-16). Lo lanza
# ejecutar_lector_ia.bat (tarea «ControlFarmacias - Lector IA en sombra», identidad Usuari).
# La conexion esta cifrada con DPAPI de Usuari en C:\ControlFarmacias\credenciales\lector_ia_db_url.dpapi (fuera del
# repositorio; la crea Pio con pruebas\auditoria_50\crear_conexion_lector_ia.ps1). Se descifra aqui y
# CONTROLFARMACIAS_LECTOR_IA_DB_URL existe solo dentro de este proceso y de su Python: nunca en claro en un fichero ni
# como variable de usuario o de sistema; al terminar se borra. No imprime la URL.
# - Sin fichero: pasada sin la variable (el escritor queda en NO_CONFIGURADO, como antes de la DPAPI); codigo de la pasada.
# - Fichero ilegible (otro usuario, otro equipo o corrupto): CONEXION_DPAPI_ILEGIBLE, pasada sin la variable y codigo 3
#   si la pasada acaba bien (falla cerrado: no se escribe nada en Supabase y la tarea no queda en 0).
# -Archivo y -Python solo para los tests.
param(
    [string]$Archivo = "C:\ControlFarmacias\credenciales\lector_ia_db_url.dpapi",
    [string]$Python = "C:\ControlFarmacias\Programa\.venv\Scripts\python.exe"
)
$ErrorActionPreference = "Stop"
$variable = "CONTROLFARMACIAS_LECTOR_IA_DB_URL"
Set-Location $PSScriptRoot
Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
$ilegible = $false
$b = [IntPtr]::Zero
try {
    if (Test-Path -LiteralPath $Archivo -PathType Leaf) {
        try {
            $s = ConvertTo-SecureString -String ((Get-Content -LiteralPath $Archivo -Raw).Trim())
            $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
            Set-Item -Path "Env:$variable" -Value ([Runtime.InteropServices.Marshal]::PtrToStringAuto($b))
            Write-Output "CONEXION_DPAPI_OK"
        } catch {
            $ilegible = $true
            Write-Output "CONEXION_DPAPI_ILEGIBLE"
        }
    } else {
        Write-Output "CONEXION_NO_CONFIGURADA"
    }
    # Continue: en Windows PowerShell 5.1, con la salida redirigida (el .bat hace 2>&1), lo que Python escribe en stderr
    # llega como error; con Stop cortaria la pasada a medias. El resultado lo da su codigo de salida.
    $ErrorActionPreference = "Continue"
    & $Python -B -m src.facturas.lector_ia.orquestador_staging
    $codigo = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
} finally {
    if ($b -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
    Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
}
if ($null -eq $codigo) { $codigo = 1 }  # Python no llego a arrancar: nunca 0
if ($ilegible -and $codigo -eq 0) { $codigo = 3 }
exit $codigo
