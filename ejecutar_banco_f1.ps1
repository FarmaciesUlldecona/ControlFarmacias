# Banco F1 en sombra con los vencimientos de PIO leidos de la base en solo lectura (rol cf_lectura; DECISIONES DE PIO
# 2026-12-19: F1-4 y cf_lectura con su contrasena de siempre). Para la tarea de las 07:00, que crea Pio (identidad
# Usuari: DPAPI solo descifra con ese usuario y en este equipo).
# La conexion esta cifrada con DPAPI de Usuari en C:\ControlFarmacias\credenciales\banco_db_url.dpapi (fuera del
# repositorio; la crea Pio con pruebas\banco\crear_conexion_banco.ps1). Se descifra aqui y CONTROLFARMACIAS_BANCO_DB_URL
# existe solo dentro de este proceso y de su Python: nunca en claro en un fichero ni como variable de usuario o de
# sistema; al terminar se borra. No imprime la URL.
# - Sin fichero: F1 corre igual, su informe dice "ATENCION: VENCIMIENTOS_BASE:CONEXION_NO_CONFIGURADA" y el codigo es 5.
# - Fichero ilegible (otro usuario, otro equipo o corrupto): CONEXION_DPAPI_ILEGIBLE, F1 sin la variable y codigo 3.
# - Registro e informes fuera de cualquier repositorio: F1 lo exige (SALIDA_DENTRO_DEL_REPOSITORIO, codigo 2).
# Codigos (DECISION DE PIO 2026-12-21; F1 1.2.0): 0 informe escrito (BANCO OK o ATENCION: lo dice la primera linea del
# informe); 1 excepcion de F1; 2 uso o salida en un repositorio; 3 fichero DPAPI ilegible; 4 Python no arranca;
# 5 conexion no configurada. Nunca 0 si algo falla. -Archivo y -Python, sobre todo para los tests.
param(
    [string]$Archivo = "C:\ControlFarmacias\credenciales\banco_db_url.dpapi",
    [string]$Python = "C:\ControlFarmacias\Programa\.venv\Scripts\python.exe",
    [string]$CarpetaBanco = "C:\GoogleDrive\BANCO",
    [string]$Registro = "C:\ControlFarmacias\banco_f1\registro_PIO.json",
    [string]$Salida = "C:\ControlFarmacias\informes_banco"
)
$ErrorActionPreference = "Stop"
$variable = "CONTROLFARMACIAS_BANCO_DB_URL"
Set-Location $PSScriptRoot
Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
$ilegible = $false
$sinFichero = $false
$codigo = $null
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
        $sinFichero = $true
        Write-Output "CONEXION_NO_CONFIGURADA"
    }
    # Continue: con la salida redirigida, lo que Python escribe en stderr no debe cortar la ejecucion (como el lector IA).
    $ErrorActionPreference = "Continue"
    try {
        & $Python -B -m src.banco.f1 $CarpetaBanco --base $Registro $Salida
        $codigo = $LASTEXITCODE
    } catch {
        $codigo = $null  # el ejecutable no existe o no arranca
    }
    $ErrorActionPreference = "Stop"
} finally {
    if ($b -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
    Remove-Item "Env:$variable" -ErrorAction SilentlyContinue
}
if ($null -eq $codigo) { $codigo = 4 }  # Python no llego a arrancar: nunca 0
elseif ($ilegible -and ($codigo -eq 0 -or $codigo -eq 5)) { $codigo = 3 }
elseif ($sinFichero -and $codigo -eq 0) { $codigo = 5 }
exit $codigo
