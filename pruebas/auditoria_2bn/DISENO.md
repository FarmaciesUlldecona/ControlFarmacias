# Hito 2BN: rol PostgreSQL de solo lectura para la web y los preflights (migración 29)

Solo local. Sin push. Producción no tocada.

## 1. Objetivo

Un rol propio, `cf_lectura`, para que la web y los preflights lean sin usar nunca la credencial del sistema: lee
lo que necesitan, no puede escribir ni ejecutar RPC que escriban y no tiene acceso a secretos.

## 2. Migración 29 (`sql/migrations/29_cf_rol_lectura.sql`)

- **Rol:** `cf_lectura` con LOGIN, `NOSUPERUSER`, `NOBYPASSRLS`, `NOCREATEROLE`, `NOCREATEDB`, `NOREPLICATION`,
  `NOINHERIT`, límite de 5 conexiones. Ajustes del rol: `default_transaction_read_only = on`,
  `statement_timeout = 60s`, `idle_in_transaction_session_timeout = 60s`. No es miembro de ningún rol.
- **Credencial:** la migración **no** fija contraseña (el test lo comprueba). La fija Pio después, fuera del
  repositorio, en el editor SQL; la credencial se guarda fuera del repositorio y nunca es la del sistema.
- **Lectura (lista cerrada):** `USAGE` en `public` y `SELECT` sobre `documentos_facturas`, `facturas` y sus hijas
  (`facturas_vencimientos`, `facturas_impuestos`, `facturas_albaranes_extraidos`, `facturas_ajustes`,
  `facturas_movimientos`, `facturas_incidencias`), `historial_facturas`, `normalizacion_ejecuciones`,
  `conciliaciones`, `conciliacion_detalles`, `conciliacion_albaranes_reservados`, `albaranes`, `albaranes_cambios`,
  `albaranes_aprobaciones`, `albaranes_aprobaciones_aplicadas`, `proveedores`, `proveedores_alias`,
  `cf_configuracion` y las cuatro vistas (`v_facturas_listado`, `v_dashboard_diario`, `v_vencimientos_calendario`,
  `v_proveedores_estado`, todas con `security_invoker`). Las tablas nuevas no se conceden solas.
  - **Ampliación de la 38 (Cashflow, H7; desplegada el 2026-11-22; añadida aquí por orden de Pio del
    2026-11-24):** `SELECT` sobre `cf_cashflow_cuentas`, `cf_cashflow_importaciones`, `cf_cashflow_importes` y
    `cf_cashflow_saldos`, con RLS sin funciones security definer (cuentas, saldos e importes si su farmacia está en
    el módulo `CASHFLOW` o no tienen farmacia; importaciones, todas). Ver REGLAS_CRITICAS «Cashflow (H7)».
  - **Uso en H8-6 (web, 2026-11-26):** la reserva de un albarán se lee en `conciliacion_albaranes_reservados`
    (`albaran_farmacia`, `albaran_id_contador`), que ya está en la lista. No hace falta ampliarla. Comprobado en
    producción READ_ONLY:
    - `SELECT` concedido;
    - política `conciliacion_albaranes_reservados_lectura_select` para `cf_lectura`, que muestra las filas cuya
      factura es de una farmacia habilitada.
  - **Ampliación de la 40 (H7b, `DECISIÓN DE PIO`, 2026-11-24; desplegada en producción en el 40-D, 2026-11-26;
    privilegios comprobados en su postcheck por fila):**
    - `SELECT` sobre `cf_cashflow_conceptos`, `cf_cashflow_recurrentes`, `cf_cashflow_apuntes` y
      `cf_cashflow_apuntes_historial`, con la RLS del módulo `CASHFLOW`;
    - la 40 concede a `cf_lectura` el `EXECUTE` de `cf_cashflow_ocurrencias(date, date)` y
      `cf_cashflow_fechas_recurrente(text, integer, date, date, date, date)`
      (`sql/migrations/40_cf_cashflow_prevision.sql:616-618`), que son stable e immutable y no son security definer
      (`pruebas/auditoria_h7b/DISENO.md` §4 y §7). `cf_cashflow_farmacia_habilitada` es solo de `cf_cashflow_web`.
    - Nota: la RLS de lectura de esas cuatro tablas consulta `cf_modulos_farmacias`, que `cf_lectura` lee desde la
      31 (`sql/migrations/31_cf_trabajadores.sql:300-302`); la 40 no la concede de nuevo.
  - **Ampliación de la 57 (abonos de Dermofarm, `DECISIONES DE PIO` del 2026-12-23 y 2026-12-24; aplicada en
    producción el 2026-12-28 junto con la 56B, con su postcheck):** lo que lee la web para los abonos, solo con
    `cf_lectura` (`sql/migrations/57_cf_abonos_lectura_cf_lectura.sql:155-157`):
    - `EXECUTE` de `cf_abonos_aplicacion()`, stable y security invoker (`57_…sql:40-54`): de qué cargo se resta cada
      abono, calculado en cada lectura con la RLS de quien lee;
    - `SELECT` de tres vistas con `security_invoker = true`:
      - `cf_vencimientos_con_abonos`: los vencimientos de `facturas_vencimientos` más las filas de aplicación de los
        abonos, que salen de la función;
      - `cf_abonos_aplicacion_pendiente`: los abonos que no se pueden aplicar, también de la función;
      - `cf_abonos_avisos`: los eventos `ABONO_REASIGNADO` de `historial_facturas` (`57_…sql:143-150`).
    - Nada a `cf_cashflow_web`, `anon`, `authenticated` ni `cf_lector_ia`. Ninguna función security definer para
      `cf_lectura`: la 57 borra `cf_abonos_avisos_lista()` (definer) y pasa la función a invoker. La tabla de estado
      `cf_abonos_aplicacion_estado`, el recálculo, su trigger y la RPC de promoción siguen solo para su propietario.
    - Columnas, estados y cómo se une cada fila con `facturas_vencimientos`: `docs/web/CONTRATO_ABONOS_56B_57.md`.
- **Sin escritura ni RPC:** ningún `INSERT/UPDATE/DELETE/TRUNCATE`, ninguna secuencia, ningún `EXECUTE`
  concedido por la 29. Las únicas excepciones posteriores son las dos funciones de lectura de la 40 y
  `cf_abonos_aplicacion()` de la 57 (arriba). Las únicas funciones de `public` ejecutables por `PUBLIC` son dos de trigger y una inmutable de
  cálculo (`cf_resultado_conciliacion`); ninguna `SECURITY DEFINER` ni volátil es ejecutable por el rol.
- **RLS coherente:** las 15 políticas de lectura de `authenticated` pasan a aplicarse también a `cf_lectura`
  (`ALTER POLICY … TO authenticated, cf_lectura`: la misma regla, farmacias habilitadas). Las 5 tablas sin política
  de lectura (`albaranes`, `albaranes_cambios`, `albaranes_aprobaciones`, `albaranes_aprobaciones_aplicadas`,
  `conciliacion_albaranes_reservados`) reciben una equivalente solo para `cf_lectura`.
- **Secretos:** sin `USAGE` en `auth`, `storage`, `vault`, `pgsodium`, `supabase_functions`, `net`, `cron`,
  `realtime` ni `graphql` (postcondición del despliegue para los que existan). El rol no se concede a
  `authenticator`, así que la API (PostgREST) no puede cambiar a él.
- Requiere la 28 (`MIGRACION_28_AUSENTE`). Sin cambios de datos ni de funciones.
- **Atributos solo en `CREATE ROLE` (2BN-D):** en Supabase `postgres` no es superusuario y un `ALTER ROLE` que
  nombre `SUPERUSER` (aunque sea `NOSUPERUSER`) se rechaza; el primer despliegue se revirtió por eso. Los
  `ALTER ROLE` de la 29 solo fijan ajustes (`SET`); las postcondiciones comprueban los atributos.

**Rollback:** retira las políticas nuevas, devuelve las 15 a `authenticated`, revoca todo y elimina el rol. Un rol
es del clúster: si otra base aún le concede algo (en los tests, las bases del contenedor; en producción, una sola
base), no se elimina y queda sin privilegios en esta base. Esquema idéntico al de la 28 (test).

## 3. Despliegue (`pruebas/auditoria_2bn/desplegar_29.py`)

Patrón de `desplegar_28.py`: SQL igual al del commit, SHA, destino productivo demostrado, 9 precondiciones en la
misma transacción (29 ausente en esta base, 28 presente, políticas de la 28 solo para `authenticated`, privilegios
mínimos, flags, locks, NORMALIZANDO, reservas, owners) y postcondiciones (datos sin cambios; atributos del rol;
lectura de la lista y nada más, ninguna escritura, ninguna secuencia, ninguna función privilegiada o volátil, sin
`USAGE` en los esquemas vedados; políticas). No contiene ni fija contraseña.

Tras el despliegue, Pio fija la contraseña en el editor SQL (fuera del repositorio) y se comprueba el inicio de
sesión del rol por el pooler (usuario `cf_lectura.<project_ref>`).

## 4. Tests (`test_integracion_pg17_2bn.py`, 48)

- Lee cada objeto previsto (24); no lee nada fuera de la lista.
- La RLS oculta las filas de una farmacia no habilitada (documentos y albaranes) y deja ver las hijas a través de
  facturas de farmacias habilitadas; roles de las 20 políticas.
- Ningún privilegio de escritura ni de secuencias; intentos reales de `UPDATE`, `DELETE`, `INSERT`, `TRUNCATE` y de
  cambiar `cf_configuracion`: denegados.
- Ninguna función `SECURITY DEFINER` ni volátil ejecutable; llamadas reales a RPC de escritura: denegadas.
- Inicio de sesión real del rol: `default_transaction_read_only = on`; lee; una escritura falla.
- Atributos del rol, sin contraseña, sin pertenencia a otros roles, ninguna `password` en la migración.
- Rollback igual a la 28; exige la 28; no altera datos; `desplegar_29.py` ensayado (aplicada; el segundo intento se
  revierte) y rechazo de un SQL distinto del commit.
- 2BN-D: el ensayo de despliegue y el rollback se hacen con `cf_postgres_supabase` (imitación del `postgres` de
  Supabase, sin superusuario); la imitación rechaza `ALTER ROLE … NOSUPERUSER` y no puede adoptar `postgres`; ningún
  `ALTER ROLE` de la 29 nombra atributos.
- 2BN-D (segundo intento): la postcondición de privilegios excluye las funciones `event_trigger` (no se pueden
  llamar directamente); el ensayo incluye una copia de `rls_auto_enable()` de Supabase con sus permisos y un test
  comprueba que `cf_lectura` no puede llamarla.
- 2BN-D (prueba de acceso): `pruebas/auditoria_2bn_d/probar_acceso_cf_lectura.py` ensayado contra PostgreSQL 17 local
  por TCP con contraseña (lee, solo ve PIO, INSERT y RPC denegados con 42501); sin contraseña no conecta; la
  contraseña nunca se imprime.

## 5. Pendiente (con confirmación de Pio)

El punto 1 está hecho: la 29 se desplegó en producción el 2026-11-06 (tercer intento; ver ESTADO_ACTUAL, Hito 2BN-D).

1. Preflight READ_ONLY, despliegue de la 29 con `desplegar_29.py` (commit y SHA) y postcheck 2AX.
2. Contraseña del rol fijada por Pio fuera del repositorio; prueba de inicio de sesión de solo lectura.
3. Adaptar la web y los preflights para usar `cf_lectura` en lugar de la conexión actual.
