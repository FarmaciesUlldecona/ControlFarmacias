# Contrato para la web: abonos de Dermofarm (migraciones 56B y 57)

Para AZUL. Aplicadas en producción el 2026-12-28 (ventana de Pio, commit d4344be). Fuente:
`sql/migrations/56_cf_abonos_siguiente_factura.sql` y `sql/migrations/57_cf_abonos_lectura_cf_lectura.sql`. Los tipos
de las columnas que vienen de las tablas salen de `sql/migrations/06_reestructurar_documentos_y_facturas.sql`
(`facturas_vencimientos`) y de `sql/migrations/10_cf_movimientos_incidencias_historial.sql` (`historial_facturas`).

## Acceso

- Lee solo `cf_lectura`, el rol con el que ya lee la web.
- Tiene `SELECT` sobre las tres vistas y `EXECUTE` sobre `public.cf_abonos_aplicacion()`.
- Las vistas usan `security_invoker`, así que se aplica la RLS de `cf_lectura`: solo salen las farmacias habilitadas (hoy, PIO).
- Nada para `cf_cashflow_web`, `anon`, `authenticated` ni `cf_lector_ia`.
- La tabla `cf_abonos_aplicacion_estado`, el recálculo y la RPC de promoción no los lee ni llama nadie más que su propietario.

**Qué cubre.** Solo los abonos de Dermofarm (CIF `A08283624`) de PIO que haya promovido la 56B, es decir, los que tienen `facturas.provenance->>'migracion' = '56'`.

**Cómo se guarda un abono:**
- tiene su fila en `facturas`, con el tipo en `datos_extraidos.tipo_documento.valor = 'ABONO'`;
- **no tiene ninguna fila en `facturas_vencimientos`**;
- el sitio donde resta se calcula en cada lectura.

**Abonos promovidos.** Esta lista es la del 2026-12-29 y no se actualiza sola; la fuente es siempre `cf_abonos_aplicacion()`. En la ventana de Pio del 2026-12-29 se promovieron dos, los dos `CALCULADA`:
- 2700279906, del 16/04: resta del cargo del 07/05 de 2001447268, neto 118,12;
- 2700282621, del 17/07: resta del cargo del 05/08 de 2001475903, neto 159,60.

## 1. `public.cf_vencimientos_con_abonos`

Son los vencimientos de siempre, más una fila negativa por cada abono que resta.

| columna | tipo | en filas `VENCIMIENTO` | en filas `APLICACION_ABONO` |
|---|---|---|---|
| `vencimiento_id` | uuid | `facturas_vencimientos.id` | `null` |
| `factura_id` | uuid | la factura del vencimiento | **el abono** (`facturas.id` del abono), no la factura del cargo |
| `fecha_vencimiento` | date | la del vencimiento; **puede ser `null`**, porque la columna de `facturas_vencimientos` admite nulos (`sql/migrations/06_reestructurar_documentos_y_facturas.sql:244`) | el día del cargo en que resta (`fecha_aplicacion`); no es `null` en los estados de esta vista |
| `importe` | numeric | el del vencimiento | el del abono, **negativo** |
| `orden` | integer | el del vencimiento | siempre 1, sin significado |
| `origen` | text | `'VENCIMIENTO'` | `'APLICACION_ABONO'` |
| `estado_aplicacion` | text | `null` | `CALCULADA` o `NETO_NEGATIVO` (`FIJADA` cuando exista, ver estados) |
| `facturas_destino` | jsonb | `null` | las facturas del cargo, ver abajo |

**Cómo se une con `facturas_vencimientos`:**
- **Fila `VENCIMIENTO`:** es 1:1, por `vencimiento_id = facturas_vencimientos.id`. Son los mismos `factura_id`, fecha, importe y orden.
- **Fila `APLICACION_ABONO`:** no tiene fila propia en `facturas_vencimientos`.
  - Su cargo son los vencimientos con `factura_id` dentro de `facturas_destino[*].factura_id`, `fecha_vencimiento` igual a la de la fila e `importe > 0`.
  - `facturas_destino` es un array de `{"factura_id": "<uuid>", "numero": "<numero_factura>"}`, ordenado por número.
  - Están todas las facturas de Dermofarm de PIO de tipo `FACTURA` o `FACTURA_DUPLICADO` (de `datos_extraidos`) con vencimiento positivo ese día. Una rectificativa no sale.
- **No contar el abono dos veces.** Un abono de la 56B solo entra en el cashflow por su fila `APLICACION_ABONO`. Su `facturas.importe_total` no se suma aparte.
- **Neto del cargo:** es `neto_cargo` de `cf_abonos_aplicacion()`. No se recalcula en la web, porque el cargo del día solo suma los vencimientos de Dermofarm de los tipos `FACTURA`, `FACTURA_DUPLICADO` y `ABONO`.

## 2. `public.cf_abonos_aplicacion_pendiente`

«Abonos pendientes de aplicar»: abonos que **no restan** de ningún cargo.

| columna | tipo | significado |
|---|---|---|
| `abono_factura_id` | uuid | `facturas.id` del abono |
| `numero_abono` | text | `facturas.numero_factura` del abono |
| `fecha_abono` | date | `facturas.fecha_factura`, la fecha impresa |
| `importe_abono` | numeric | negativo |
| `fecha_aplicacion` | date | `REVISION`: el cargo al que iría. `SIN_FACTURA_PENDIENTE`: `null` |
| `facturas_destino` | jsonb | como arriba; `[]` si es `SIN_FACTURA_PENDIENTE` |
| `estado` | text | `REVISION` o `SIN_FACTURA_PENDIENTE` |

Se une con `facturas_vencimientos` igual que una fila `APLICACION_ABONO`, pero solo para mostrar a qué cargo iría. No resta nada.

## 3. `public.cf_abonos_avisos`

Avisos «abono reasignado»: el evento `ABONO_REASIGNADO` de `historial_facturas`. La RLS va por `documento_id`, que es el documento del abono.

| columna | tipo | significado |
|---|---|---|
| `historial_id` | bigint | `historial_facturas.id`; la vista sale ordenada por él |
| `abono_factura_id` | uuid | `facturas.id` del abono |
| `created_at` | timestamptz | cuándo cambió |
| `estado_anterior` | jsonb | `{"estado", "fecha_aplicacion", "facturas_destino"}` antes del cambio |
| `estado_nuevo` | jsonb | lo mismo, después del cambio |
| `mensaje` | text | `abono <n> reasignado de <facturas> (<fecha>, <estado>) a <facturas> (<fecha>, <estado>)`. `<facturas>` son los números unidos con `+`, sin espacios, como `<n1>+<n2>` (`56_…sql:223-227`). Si no hay facturas, solo sale el estado |

Solo sale cuando cambia el cargo, sus facturas o el estado. La primera aplicación (`ABONO_APLICACION_CALCULADA`) no es un aviso. Un cambio solo del neto tampoco.

## 4. `public.cf_abonos_aplicacion()` (función, `EXECUTE` para `cf_lectura`)

Devuelve todos los abonos con su estado. Las vistas 1 y 2 salen de aquí.

Columnas:
- `abono_factura_id` uuid
- `numero_abono` text
- `fecha_abono` date
- `importe_abono` numeric (negativo)
- `fecha_aplicacion` date
- `facturas_destino` jsonb
- `neto_cargo` numeric
- `estado` text

## Estados de un abono

**Cómo se calculan:**
- Los abonos se recorren por fecha y, a igual fecha, por número.
- El cargo de cada abono es el primer día con un vencimiento positivo de una factura (`FACTURA` o `FACTURA_DUPLICADO`) de Dermofarm de PIO, con fecha igual o posterior a la del abono.
- Hasta la 55 (banco F2), todas las facturas cuentan como pendientes de pago.

| estado | significado | ¿resta? | dónde sale |
|---|---|---|---|
| `CALCULADA` | Cabe en su cargo y resta. `neto_cargo` es lo que queda del cargo después de este abono y de los anteriores del mismo día. | sí | vista 1 (fila negativa) y función |
| `NETO_NEGATIVO` | El primer abono de un cargo, y él solo supera el cargo. Resta y el neto queda negativo. Cierra el cargo: los posteriores de ese día van a `REVISION`. | sí | vista 1 y función |
| `REVISION` | No cabe en lo que queda del cargo, o el cargo ya está cerrado. El primero que no cabe también cierra el cargo: los posteriores de ese día van a `REVISION` aunque cupieran. `fecha_aplicacion` dice a qué cargo iría y `neto_cargo` es `null`. | no | vista 2 y función |
| `SIN_FACTURA_PENDIENTE` | No hay ningún cargo de Dermofarm con fecha igual o posterior a la del abono. Sin fecha ni facturas, y `neto_cargo` `null`. | no | vista 2 y función |
| `FIJADA` | Reservado para la 55: aplicación fijada con el pago del banco. **Hoy no sale nunca.** La vista 1 ya lo incluye. | sí (cuando exista) | vista 1 y función (condición de la 55, abajo) |

**`FIJADA` con la 55** (condiciones aprobadas por Pio el 2026-12-28):
- sale también de `cf_abonos_aplicacion()`, con su fecha, sus facturas y su neto;
- las tres vistas siguen leyendo solo de la función, nunca de `cf_abonos_aplicacion_estado`;
- un test en PG17 de la 55 compara, abono a abono, la función y la vista, también con `FIJADA`.

La web falla cerrado si la función y la vista no coinciden.

**Lo que la web no debe hacer:**
- tratar `REVISION` ni `SIN_FACTURA_PENDIENTE` como pagos ni como restas;
- tomar un estado que no esté en la lista: con uno desconocido, falla cerrado (no se muestra como cálculo válido).
