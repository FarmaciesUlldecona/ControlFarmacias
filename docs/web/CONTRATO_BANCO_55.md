# Contrato para la web: pagos del banco (migración 55, banco F2)

Para AZUL. **Preparada, no aplicada.** Fuente: `sql/migrations/55_cf_banco_f2.sql` (y su rollback,
`sql/migrations/55_cf_banco_f2.rollback.sql`); ensayo en PG17:
`tests/facturas/runtime_supabase/test_integracion_pg17_55.py`. Diseño y decisiones de Pio del 2026-12-29:
`C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\DISENO_55_F2.md` (fuera del repo).

## Calendario y tolerancia

- **Hasta el despliegue** (lunes 2027-01-04, `desplegar_55` con el flag apagado) las 5 vistas `cf_banco_*` no existen.
- **Del 04/01 a la ventana** (viernes 2027-01-08, 17:00) existen y están **vacías**: el flag de escritura está apagado
  y el F1 no escribe nada.
- **En la ventana** Pio enciende el flag y hace la carga inicial (desde el 30/12/2025). Ahí aparecen las primeras filas y
  el primer `FIJADA`, no con la tarea de las 07:00 del día siguiente.

Lo que tiene que hacer la web antes de la ventana (aprobado por Pio el 2026-12-29):
- el error SQLSTATE **42P01** (la relación no existe) se tolera **solo** en las 5 vistas `cf_banco_*`, y se muestra como
  «sin datos del banco todavía»;
- **42501** (sin permiso) y **cualquier otro error** fallan cerrado;
- una vista vacía **no es un error**: se muestra como «sin datos del banco todavía».

La tolerancia del 42P01 se quita con el primer commit de la web después de la ventana.

## Acceso

- Lee solo `cf_lectura`, el rol con el que ya lee la web. Tiene `SELECT` sobre las 5 vistas y sobre las 8 tablas de
  debajo (con RLS), y nada más: ni `INSERT`, `UPDATE`, `DELETE` ni `TRUNCATE`.
- **Ninguna función nueva para la web.** La lista cerrada de funciones de REGLAS no cambia: `cf_lectura` sigue con las
  mismas (el ensayo lo comprueba). `cf_abonos_aplicacion()` cambia por dentro, con la misma firma y las mismas columnas.
- Las vistas usan `security_invoker`: se aplica la RLS de `cf_lectura`.
  - Las filas de cada cuenta solo se ven si esa farmacia está en `cf_configuracion.farmacias_habilitadas` (hoy, PIO).
  - **RITA** (D55-3): su fila de `cf_banco_ultimo_extracto` existe pero **no se ve** hasta que RITA esté habilitada. No
    hay excepción de RLS.
  - Con PIO deshabilitada, `cf_lectura` no ve nada del banco.
- Nada para `cf_cashflow_web`, `cf_pagos_web`, `anon`, `authenticated` ni `cf_lector_ia`.
- Escribe solo el rol nuevo `cf_banco`, desde el F1 de las 07:00, por una RPC de solo inserción. La web nunca escribe en
  el banco.

**Solo inserción.** Nadie, ni el propietario, cambia ni borra una fila: un trigger lo rechaza
(`CF_BANCO_SOLO_INSERCION`). Una casación firme solo se deshace con una fila de anulación, en ventana y con una decisión
de Pio una a una (D55-6). Una casación anulada desaparece de las vistas.

**Qué sube del banco.** Solo los cargos y abonos de proveedor de PIO de la lista cerrada de clases. Ningún concepto ni
texto del banco, ningún movimiento de persona, nómina, Bizum ni transferencia. De RITA, solo desde, hasta y último saldo.

**Importes.** Todos `numeric(14,2)`. En los movimientos del banco, un cargo es **negativo** y un ingreso positivo. Los
importes de vencimientos y `importe_cargado` son **positivos**. Los de abonos son **negativos**.

**La foto.** Cada ejecución del F1 deja una foto de lo que no es firme. Las vistas usan **solo la foto de la última
ejecución** (el `id` más alto de `cf_banco_ejecuciones`). Lo casado en firme sale siempre, sea de la ejecución que sea.

## 1. `public.cf_banco_pagos_vencimiento`

Una fila por vencimiento de PIO que el banco ha visto. Clave: `(factura_id, vencimiento_orden)`, que se une 1:1 con
`facturas_vencimientos (factura_id, orden)` y con `vencimientos_marcas_pago (factura_id, vencimiento_orden)`.

**Un vencimiento sin fila aquí** es que el banco todavía no lo ha visto: no existía en la última ejecución, no tiene
fecha o importe, o aún no ha habido ninguna ejecución. No es un error ni un estado: la web lo trata como hasta ahora.

| columna | tipo | significado |
|---|---|---|
| `factura_id` | uuid | la factura del vencimiento |
| `vencimiento_orden` | integer | `facturas_vencimientos.orden` |
| `cuenta` | text | siempre `PIO` |
| `fecha_vencimiento` | date | la de hoy en `facturas_vencimientos`; `null` solo con `VENCIMIENTO_YA_NO_EXISTE` |
| `importe` | numeric(14,2) | el de hoy en `facturas_vencimientos`; `null` solo con `VENCIMIENTO_YA_NO_EXISTE` |
| `estado_banco` | text | ver la tabla de estados |
| `motivo` | text | ver la tabla de estados; puede ser `null` |
| `fecha_cargo` | date | la fecha del cargo en el banco. Solo en `PAGADO_BANCO` y `PAGADO_BANCO_A_REVISAR` |
| `importe_cargado` | numeric(14,2) | **el neto del recibo**, lo que cobró el banco (positivo). Si el recibo paga varios vencimientos o lleva abonos, es el total del recibo, no el de este vencimiento: el desglose está en `cf_banco_recibos`. Solo en los dos `PAGADO_*` |
| `movimiento_id` | bigint | el cargo (`cf_banco_movimientos.id`). Solo en los dos `PAGADO_*` |
| `movimiento_fecha` | date | igual que `fecha_cargo` |
| `movimiento_fecha_valor` | date | fecha valor del cargo |
| `movimiento_importe` | numeric(14,2) | el cargo, negativo (`= -importe_cargado`) |
| `casacion_id` | bigint | une con `cf_banco_recibos.casacion_id`. Solo en los dos `PAGADO_*` |
| `paso` | text | cómo casó: `1` (uno a uno), `2` (por suma del mismo proveedor y día), `NETO` (factura − abono), `BRUTO_SIN_ABONO` (la factura entera, el abono no se descontó). Solo en los dos `PAGADO_*` |
| `fecha_copiada` | date | la fecha del vencimiento cuando casó, o cuando se hizo la foto |
| `importe_copiado` | numeric(14,2) | el importe del vencimiento cuando casó, o cuando se hizo la foto |
| `candidatos` | bigint[] | en `AMBIGUO`, los `movimiento_id` posibles (2 o más); si no, `{}` |
| `fecha_movimiento` | date | en `REVISAR_TRANSFERENCIA`, la fecha del movimiento posible (que no sube a la base); si no, `null` |
| `ejecucion_id` | bigint | la ejecución de la casación, o la de la foto |

### Estados de un vencimiento

| `estado_banco` | `motivo` | significado | bandeja |
|---|---|---|---|
| `PAGADO_BANCO` | `null` o `ABONO_NO_DESCONTADO` | Casado en firme con un cargo. Con `ABONO_NO_DESCONTADO`, el banco cobró la factura entera y el abono sigue pendiente (paso `BRUTO_SIN_ABONO`) | no (`ABONO_NO_DESCONTADO` sí, ver 5) |
| `PAGADO_BANCO_A_REVISAR` | `FECHA_O_IMPORTE_CAMBIADO` | Casado en firme, pero la fecha o el importe de hoy no son los copiados al casar | sí |
| `PAGADO_BANCO_A_REVISAR` | `VENCIMIENTO_YA_NO_EXISTE` | Casado en firme, pero el vencimiento ya no está en `facturas_vencimientos` | sí |
| `PENDIENTE` | `null` | Sin cargo, y aún dentro de plazo (hasta 5 días laborables después de su fecha) | no |
| `VENCIDO_SIN_CARGO` | `null` | Pasado el plazo y sin cargo en el banco | sí |
| `AMBIGUO` | `VARIAS_SOLUCIONES` | Más de un cargo posible; nunca se elige en silencio. Ver `candidatos` | sí |
| `REVISAR_TRANSFERENCIA` | `POSIBLE_TRANSFERENCIA` | Sin cargo de proveedor, pero un movimiento sin proveedor tiene el importe exacto a ±3 días. Ver `fecha_movimiento` | sí |
| `FUERA_DEL_BANCO` | `S4_CAPITAL_SOCIAL` | No pasa por el banco (S4 de Fedefarma, capital social). Informativo | sí |
| `NETO_NEGATIVO` | `NETO_NEGATIVO_REVISAR` | Factura menos abono es negativo: ese día no se espera ningún cargo | sí |
| `FUERA_DEL_EXTRACTO` | `null` | La fecha es anterior al principio del extracto: el banco no puede decir nada | no |

La lista es cerrada: **con un estado o un motivo que no esté aquí, la web falla cerrado.**

## 2. `public.cf_banco_recibos`

Una fila por casación firme no anulada: un cargo del banco y lo que paga.

| columna | tipo | significado |
|---|---|---|
| `casacion_id` | bigint | clave |
| `cuenta` | text | siempre `PIO` |
| `movimiento_id` | bigint | el cargo |
| `fecha_cargo` | date | fecha del cargo |
| `fecha_valor` | date | fecha valor |
| `movimiento_importe` | numeric(14,2) | el cargo, negativo |
| `importe_cargado` | numeric(14,2) | el neto, positivo (`= -movimiento_importe`) |
| `paso` | text | `1`, `2`, `NETO` o `BRUTO_SIN_ABONO` |
| `motivo` | text | `ABONO_NO_DESCONTADO` con `BRUTO_SIN_ABONO`; si no, `null` |
| `total_vencimientos` | numeric(14,2) | suma de las líneas `VENCIMIENTO` (positiva) |
| `total_abonos` | numeric(14,2) | suma de las líneas `ABONO` (negativa, o 0) |
| `n_vencimientos` | integer | número de líneas `VENCIMIENTO` (1 o más) |
| `n_abonos` | integer | número de líneas `ABONO` (solo con `NETO`) |
| `lineas` | jsonb | array, primero los vencimientos y después los abonos, cada grupo por número de factura. Cada elemento: `{"tipo": "VENCIMIENTO" o "ABONO", "factura_id": uuid, "numero_factura": text o null, "vencimiento_orden": integer (null en ABONO), "fecha_copiada": "AAAA-MM-DD", "importe_copiado": número}`. En una línea `ABONO`, `factura_id` es el abono |
| `abonos_no_descontados` | uuid[] | con `BRUTO_SIN_ABONO`, los abonos que el banco no descontó (1 o más); si no, `{}` |
| `ejecucion_id` | bigint | la ejecución que casó |
| `registrada_at` | timestamptz | cuándo |

Siempre se cumple `total_vencimientos + total_abonos = importe_cargado` (lo comprueba la RPC). Los recibos que pagan
varios vencimientos (Cofares, o Dermofarm con abono) son los de `n_vencimientos + n_abonos > 1`.

## 3. `public.cf_banco_movimientos_sin_casar`

Los cargos e ingresos de proveedor de la última foto que no están casados en firme.

| columna | tipo | significado |
|---|---|---|
| `movimiento_id` | bigint | `cf_banco_movimientos.id` |
| `cuenta` | text | siempre `PIO` |
| `fecha` | date | fecha del movimiento |
| `fecha_valor` | date | fecha valor |
| `importe` | numeric(14,2) | negativo si es cargo, positivo si es ingreso |
| `clase` | text | el proveedor, de la lista cerrada (`ALLIANCE`, `COFARES`, `FEDEFARMA`, `HEFAME`, `DERMOFARM`…; 35 en total, en el CHECK de `cf_banco_movimientos`) |
| `proveedor_cif` | text | el CIF de la clase; `null` en las clases sin CIF |
| `marca` | text | `PRESTAMO_ALLIANCE`, `POR_CUENTA_DE_RITA` o `null` |
| `estado` | text | `SIN_CASAR` o `AMBIGUO` |
| `motivo` | text | ver abajo |
| `diferencia` | numeric(14,2) | solo con `IMPORTE_NO_CUADRA`: lo cargado (positivo) menos la suma del único grupo de vencimientos del mismo proveedor a ±3 días. Si no, `null` |
| `candidatos` | jsonb | array de `{"factura_id": uuid, "vencimiento_orden": integer}`; en `AMBIGUO`, 2 o más; si no, `[]` |
| `ejecucion_id` | bigint | la última ejecución |

| `estado` | `motivo` | significado | bandeja |
|---|---|---|---|
| `AMBIGUO` | `VARIAS_SOLUCIONES` | Varios grupos de vencimientos posibles | sí |
| `SIN_CASAR` | `SIN_VENCIMIENTO` | Cargo de proveedor sin ningún vencimiento que case | sí, como `CARGO_SIN_VENCIMIENTO` |
| `SIN_CASAR` | `IMPORTE_NO_CUADRA` | Hay un grupo, pero el importe no es exacto. Nunca se casa | sí |
| `SIN_CASAR` | `PRESTAMO_ALLIANCE` | Cuota del préstamo de Alliance; no es una factura | no |
| `SIN_CASAR` | `POR_CUENTA_DE_RITA` | Pago de PIO por cuenta de RITA; no se casa con vencimientos de PIO | no |
| `SIN_CASAR` | `ANTERIOR_AL_CORTE` | Anterior al corte de la carga inicial (D55-7); sin ATENCIÓN | no |
| `SIN_CASAR` | `PROVEEDOR_SIN_VENCIMIENTOS` | Proveedor del que no hay ningún vencimiento en la base | no |
| `SIN_CASAR` | `INGRESO_DE_PROVEEDOR` | Un ingreso (importe positivo) de un proveedor | no |

Lista cerrada: con un estado o un motivo desconocido, la web falla cerrado.

## 4. `public.cf_banco_ultimo_extracto`

Una fila por cuenta: la del extracto más reciente.

| columna | tipo | significado |
|---|---|---|
| `cuenta` | text | `PIO` o `RITA` (RITA no se ve hasta que esté habilitada) |
| `desde` | date | primer día del extracto |
| `hasta` | date | último día del extracto |
| `ultimo_saldo` | numeric(14,2) | saldo del último movimiento |
| `ejecucion_id` | bigint | la ejecución que lo leyó |
| `ejecutada_at` | timestamptz | cuándo |

## 5. `public.cf_banco_excepciones`

La bandeja: lo que pide una mirada de Pio. **No se oculta ningún tipo por antigüedad** (decisión de Pio del
2026-12-29; se revisa tras un mes de uso). No lleva texto del banco.

| columna | tipo | significado |
|---|---|---|
| `tipo` | text | ver abajo |
| `cuenta` | text | siempre `PIO` |
| `fecha` | date | la del movimiento, o la del vencimiento (la copiada si ya no existe), o la del cargo en `ABONO_NO_DESCONTADO` |
| `importe` | numeric(14,2) | el del movimiento (negativo si es cargo), el del vencimiento (positivo) o el del abono (negativo) |
| `factura_id` | uuid | la factura del vencimiento, o el abono en `ABONO_NO_DESCONTADO`; `null` en los de movimiento |
| `vencimiento_orden` | integer | en los de vencimiento; si no, `null` |
| `movimiento_id` | bigint | en los de movimiento, en `PAGADO_BANCO_A_REVISAR` y en `ABONO_NO_DESCONTADO` (el cargo que no lo descontó); si no, `null` |
| `clase` | text | en los de movimiento; si no, `null` |
| `motivo` | text | el de la vista de origen |
| `diferencia` | numeric(14,2) | solo en `IMPORTE_NO_CUADRA` |
| `ejecucion_id` | bigint | |

| `tipo` | de dónde sale |
|---|---|
| `CARGO_SIN_VENCIMIENTO` | vista 3, `SIN_CASAR` / `SIN_VENCIMIENTO` |
| `IMPORTE_NO_CUADRA` | vista 3 |
| `AMBIGUO` | vista 3 (con `movimiento_id`) o vista 1 (con `factura_id`) |
| `VENCIDO_SIN_CARGO`, `REVISAR_TRANSFERENCIA`, `FUERA_DEL_BANCO` (informativo), `NETO_NEGATIVO`, `PAGADO_BANCO_A_REVISAR` | vista 1, por `estado_banco` |
| `ABONO_NO_DESCONTADO` | un recibo `BRUTO_SIN_ABONO`, una fila por abono no descontado **mientras ese abono no esté `FIJADA`**. Cuando un cargo posterior lo descuenta, sale de la bandeja |

## 6. Abonos: `FIJADA` en `cf_abonos_aplicacion()`

Lo de `docs/web/CONTRATO_ABONOS_56B_57.md` sigue igual, con estos cambios:

- **`FIJADA` ya sale.** Un abono que está en una línea `ABONO` de un recibo (casación firme, paso `NETO`) sale `FIJADA`:
  - `fecha_aplicacion` = la fecha del vencimiento del recibo (la copiada, no la del cargo del banco);
  - `facturas_destino` = las facturas de las líneas `VENCIMIENTO` del recibo, como siempre `{"factura_id", "numero"}`
    ordenadas por número;
  - `neto_cargo` = `importe_cargado` del recibo.
  - Resta, como `CALCULADA`. En `cf_vencimientos_con_abonos` sale como fila `APLICACION_ABONO` con
    `estado_aplicacion = 'FIJADA'`.
- **Pendiente** es ahora un vencimiento de Dermofarm que no está casado en firme. Los demás abonos se calculan como en la
  57, saltando los cargos ya pagados.
- **Abono no descontado** (paso `BRUTO_SIN_ABONO`): el abono no se fija, sigue `CALCULADA` y pasa al siguiente cargo
  pendiente (ensayado con el caso real: 31,50 del 17/11 cobrado entero el 23/12 y que pasa al cargo del 13/01, neto
  1.018,40).
- **Las tres condiciones de Pio del 2026-12-28 se cumplen**, y el ensayo las comprueba como propietario y como
  `cf_lectura`:
  - `FIJADA` sale de la función;
  - las tres vistas de la 57 no cambian y siguen leyendo solo de ella;
  - función y vista coinciden abono a abono.
- **La web falla cerrado** si la función y `cf_vencimientos_con_abonos` / `cf_abonos_aplicacion_pendiente` no coinciden.
- **Aviso al fijarse.** El paso de `CALCULADA` a `FIJADA` deja un `ABONO_REASIGNADO` en `cf_abonos_avisos`, aunque no
  cambien el cargo ni las facturas, porque cambia el estado. Ejemplo:
  `abono 2700279906 reasignado de 2001447268 (2026-05-07, CALCULADA) a 2001447268 (2026-05-07, FIJADA)`.
  En la carga inicial saldrán así los abonos promovidos que case el banco. Una anulación deja el aviso al revés.

## 7. Lo que hace la web con esto (decisiones de Pio del 2026-12-29)

1. **Manda el banco** (D55-8). La 55 no toca las marcas manuales (`vencimientos_marcas_pago`); la precedencia y los
   avisos los calcula la web, uniendo las marcas no anuladas con la vista 1 por `(factura_id, vencimiento_orden)`:
   - `MARCA_SIN_PAGO_BANCO`: hay marca manual de pago y el banco dice `VENCIDO_SIN_CARGO`;
   - `FECHA_PAGO_DISTINTA`: hay marca manual y el banco dice `PAGADO_BANCO` con `fecha_cargo` distinta de
     `fecha_pago` de la marca;
   - **sin aviso** con `PENDIENTE`, `AMBIGUO` o `REVISAR_TRANSFERENCIA`.
2. **`PAGADO_BANCO`:** la web no ofrece marcarlo; muestra «Pagado según banco».
3. **Cashflow:** lo `PAGADO_BANCO` sale de la previsión (ya está en el saldo real). `FUERA_DEL_BANCO` no resta.
4. **Bandeja:** la vista 5 entera, sin ocultar nada por antigüedad.

**Pendiente de Pio** (no está decidido; hasta que lo esté, la web no lo da por hecho):
- avisos de marca manual con `FUERA_DEL_BANCO`, `NETO_NEGATIVO`, `FUERA_DEL_EXTRACTO`, `PAGADO_BANCO_A_REVISAR` o sin
  fila en la vista 1;
- en el cashflow, `PAGADO_BANCO_A_REVISAR` (el dinero salió, pero algo cambió), y la fila `APLICACION_ABONO` de un abono
  `FIJADA` (su recibo ya está pagado, así que saldría de la previsión con sus vencimientos).

**Lo que la web no debe hacer:**
- escribir nada en el banco, ni tratar una casación como deshecha (solo la anulación la quita, y entonces desaparece);
- calcular sus propias casaciones o sumar importes del banco por su cuenta: el neto es `importe_cargado`;
- tomar un estado, motivo, paso o tipo que no esté en estas listas: con uno desconocido, falla cerrado.
