# Ventana de la 55 (banco F2): guion

Migración 55 PREPARADA, NO APLICADA: `sql/migrations/55_cf_banco_f2.sql`, sha256 LF
`92ec8e1e38251c19a7d6fa31d80a58f1a08a97c04bb8991c26df8377ca0611c8`. Diseño y DECISIONES DE PIO del 2026-12-29 y del
2026-12-30 (`C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\DISENO_55_F2.md`, §9). Ventana: martes
05/01/2027, 17:00 (calendario de Pio del 2026-12-30; regla de las 14:00 del 04/01: si queda código sin cerrar, viernes
08/01, 17:00).

Todo lo hace Pio, en la terminal de despliegue, desde `C:\ControlFarmacias\Programa`, con el commit de la ventana ya
subido (HEAD = origin/main, árbol limpio). Las evidencias, en `C:\ControlFarmacias\evidencias_55\v0501\`, fuera de
cualquier repositorio. Ninguna contraseña en el chat ni en claro en disco.

**Orden corregido (orden de Pio del 2026-12-31):** el flag `banco_f2_escritura` se enciende ANTES de la carga
inicial. Con el flag apagado la RPC responde `FLAG_APAGADO` y no escribe nada: la carga inicial no se haría. El
postcheck de la 55 exige el flag apagado (`FLAG_NO_APAGADO`), así que va antes de encenderlo.

## Pasos

1. **Flags de la noche apagados** (como en las ventanas anteriores). Si algo falla a partir de aquí: parar, sin
   reintentar, y decide Pio.
2. **Preflight** (solo lectura, menos de 3 horas antes del despliegue):
   `.\.venv\Scripts\python.exe -B pruebas\auditoria_55\preflight_readonly.py precondiciones C:\ControlFarmacias\evidencias_55\v0501\preflight_55.json`
   Tiene que dar `PRECONDICIONES_OK`.
3. **Despliegue con su postcheck** (una sola vez; flag de escritura apagado):
   `.\.venv\Scripts\python.exe -B pruebas\auditoria_55\desplegar_55.py <commit> 92ec8e1e38251c19a7d6fa31d80a58f1a08a97c04bb8991c26df8377ca0611c8 C:\ControlFarmacias\evidencias_55\v0501\preflight_55.json C:\ControlFarmacias\evidencias_55\v0501\despliegue_55.json`
   Tiene que acabar con el postcheck OK (`despliegue_55_postcheck.json`, flag apagado).
4. **Contraseña de `cf_banco`** (D55-1; Pio la escribe dos veces, sin que se muestre; solo sale de este PC el
   verificador SCRAM):
   `.\.venv\Scripts\python.exe -B pruebas\auditoria_55\fijar_contrasena_cf_banco.py`
   Tiene que dar `CONTRASENA_FIJADA cf_banco`.
5. **Conexión cifrada de `cf_banco`** (la misma contraseña, dos veces; prueba en solo lectura como `cf_banco`, sin
   llamar a la RPC, y guarda `C:\ControlFarmacias\credenciales\banco_f2_db_url.dpapi` con DPAPI de Usuari):
   `powershell -NoProfile -ExecutionPolicy Bypass -File pruebas\banco\crear_conexion_banco_f2.ps1 -Comprobar`
   y después, sin `-Comprobar`:
   `powershell -NoProfile -ExecutionPolicy Bypass -File pruebas\banco\crear_conexion_banco_f2.ps1`
   Tiene que dar `CONEXION_CIFRADA_OK`.
6. **Encender `banco_f2_escritura`** (con la conexión de despliegue):
   `update public.cf_banco_configuracion set escritura = true, actualizado_at = now() where id;`
   y comprobar `select escritura from public.cf_banco_configuracion where id;` = `t`.
7. **Carga inicial: F1 a mano una vez, con escritura** (desde el primer movimiento del registro, 30/12/2025, hasta
   hoy, en una sola transacción de la RPC). Antes, copiar a las evidencias el informe de las 07:00 del día, que el F1
   sobrescribe:
   `powershell -NoProfile -ExecutionPolicy Bypass -File ejecutar_banco_f1.ps1`
   El informe `C:\ControlFarmacias\informes_banco\banco_<hoy>.md` tiene que decir `ESCRITURA_DPAPI_OK` en la salida
   y, en el `.json`, `escritura.estado` = `ESCRITA` con el resumen de la RPC. Si sale `FLAG_APAGADO`, el paso 6 no
   se hizo; si sale `NO_ESCRITA` o `ERROR`, parar: la RPC falla cerrada y no ha escrito nada.
8. **Si la carga falla**: apagar el flag (`update public.cf_banco_configuracion set escritura = false,
   actualizado_at = now() where id;`) y decide Pio. El rollback de la 55 solo en ventana y con su decisión.
9. **Flags de la noche encendidos**. Desde el día siguiente, la tarea de las 07:00 escribe sola.
