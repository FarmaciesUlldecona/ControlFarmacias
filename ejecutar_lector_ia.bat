@echo off
rem Lector generico con IA EN SOMBRA (orden de Pio del 2026-12-07): tarea "ControlFarmacias - Lector IA en sombra",
rem de lunes a viernes a las 10:30 y a las 16:00 (decision de Pio del 2026-11-29), identidad Usuari, oculta.
rem Solo lee PDF de PIO del Drive y escribe en C:\ControlFarmacias\estrategia_facturas\ia (staging local, fuera del
rem repositorio). No lee Farmatic y no la llama la noche; en Supabase solo registra lecturas y marcas con el rol
rem cf_lector_ia y sus dos funciones de la migracion 50 (orquestador 0.9.0). Puertas del orquestador: ninguna
rem credencial de API en el entorno, franja de 08:00 a 19:30 (tambien antes de cada documento), una sola pasada a la
rem vez y como mucho 20 PDF y 120 paginas por pasada.
rem Volver atras: Pio deshabilita la tarea. La tarea la crea Pio, con su confirmacion.
rem Registro: mismo patron que los otros .bat, en logs\lector_ia.log, con la ruta completa de Python.
rem Desde el 2026-12-16 (DECISION DE PIO) la pasada la lanza ejecutar_lector_ia.ps1, que descifra con DPAPI de Usuari
rem la conexion de cf_lector_ia (migracion 50) solo para su proceso; sin el fichero cifrado, la pasada es igual que antes.

cd /d C:\ControlFarmacias\Programa

if not exist logs mkdir logs

echo ================================================== >> logs\lector_ia.log
echo INICIO: %date% %time% >> logs\lector_ia.log

powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\ControlFarmacias\Programa\ejecutar_lector_ia.ps1 >> logs\lector_ia.log 2>&1

set CODIGO_SALIDA=%ERRORLEVEL%

echo CODIGO DE SALIDA: %CODIGO_SALIDA% >> logs\lector_ia.log
echo FIN: %date% %time% >> logs\lector_ia.log
echo ================================================== >> logs\lector_ia.log
echo. >> logs\lector_ia.log

exit /b %CODIGO_SALIDA%
