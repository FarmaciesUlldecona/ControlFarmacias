# Normalizador genérico de facturas segmentadas y `DERIVADO:LECTOR` en el contrato (diseño)

Estado: `IMPLEMENTADO` el 2026-11-30, **sin autoridad** y sin enchufar a la persistencia
(`src/facturas/runtime_supabase/normalizador_generico.py`, contrato 1.2.0; resultados en
`C:\ControlFarmacias\estrategia_facturas\normalizador\INFORME_NORMALIZADOR.md`). Fedefarma entra con la 1.3.1 (la
1.3.0 de la tabla del §1 era la vigente al diseñar). Sin migración.

Orden de Pio del 2026-11-29: «Normalizador genérico para PDF de una sola factura (Cofares, HEFAME, Suavinex) …» y
«el contrato aceptará DERIVADO:LECTOR (el lector reconoce el formato con puntuación única y el CIF sale del maestro)».
Pio añadió Fedefarma el 29/11 por la tarde.

## 0. Por qué hace falta

- El único puente de la salida del motor local a la estructura normalizada es `adaptar_resultado_local`
  (`src/facturas/runtime_supabase/multifactura.py:175-280`).
  - **Solo admite `alliance-local`.** Con cualquier otro lector lanza `ADAPTADOR_MULTIFACTURA_NO_CERTIFICADO`
    (`:202-203`).
  - Por eso el **contrato** (`certificacion/contrato.py`) y el **verificador de literalidad** 0.2.2, que trabajan
    sobre la salida normalizada, son **no evaluables** en Cofares (2.2.0), HEFAME (1.3.0), Suavinex (1.1.0) y
    Fedefarma (1.3.0). Bancos del 29/11: `cofares_220`, `fedefarma_130`.
- El puente lleva lógica que solo vale para Alliance:
  - completitud por paginación interna «PAGINA n DE m» (`:210-213`);
  - R14 para el importe del vencimiento (`:250-265`);
  - movimientos ligados por `relaciones_documentales` (`:215-222`);
  - tipo `FACTURA_DUPLICADO`.

## 1. Qué recibe

- **Entrada:** un `DocumentoExtraidoLocal` del motor local (`MotorDocumentoLocal.extraer`), con
  `documento.layout` (`adapter_id`), `layout_version`, `segmentos`, `facturas` (salida del lector por segmento),
  `otros` y `documento_completo_demostrado`.
- **Lista cerrada de pares lector–versión certificados para el normalizador genérico**, en una constante de
  `src/`, revisable y con test:

  | Lector | Versión | Facturas por PDF |
  |---|---|---|
  | `cofares-local` | 2.2.0 | 1 |
  | `hefame-local` | 1.3.0 | 1 |
  | `suavinex-local` | 1.1.0 | 1 o varias, una por segmento |
  | `fedefarma-local` | 1.3.0 | varias, una por segmento, más el resumen |

  Cualquier otro par falla cerrado con `NORMALIZADOR_GENERICO_NO_CERTIFICADO`. **Alliance no entra:** sigue por
  `adaptar_resultado_local`, sin tocarlo.
- **Contexto del reconocimiento**, que alimenta `DERIVADO:LECTOR` (§5):
  - el estado y la puntuación del lector elegido;
  - la lista de los demás lectores registrados (también en sombra) que reconocen el documento.

  Lo aporta el motor, que ya evalúa todos los lectores del registro para elegir uno. No se toma del nombre del
  fichero (R13).

## 2. Qué entrega

- **El mismo `resultado_json`** que `adaptar_resultado_local`: lista de `FacturaNormalizada`
  (`normalizador_v2.modelos`), validada con `validar_factura`, envuelta por `preparar_documento`, con
  `metadata_tecnica.version_normalizador = "generico-local-1"` y `metadata_tecnica.documento` (con `layout`).
  - Así el contrato, la literalidad, la barrera de farmacia, la persistencia y la conciliación lo consumen sin
    cambios.
- **Por factura:**

  | Campo | Contenido |
  |---|---|
  | Cabecera | `tipo_documento`, `numero_factura` (tal como está impreso), `fecha_factura`, `proveedor` y `destinatario` (nombre, NIF, dirección) |
  | `totales` | Base, IVA, RE, total y `otros` |
  | `impuestos` | Por tramo |
  | `vencimientos` | Fecha e importe |
  | `albaranes` | Número, fecha, tipo de pedido, base, total y sentido |
  | `movimientos_comerciales` | Tipo, literal, sentido e importes |
  | Validaciones, incidencias y extracción | `incidencias` (las bloqueantes del lector siguen siendo bloqueantes), `validaciones` y `extraccion_local` |
  | Completitud y procedencia | `factura_completa_demostrada` y `provenance` |

- **Toda conversión es mecánica y conserva las evidencias.** Un campo sin evidencia sale `null` (fail closed),
  como hoy en Alliance (`campo()`, `:192-200`).
  - **`otros_total` va a `totales.otros`:** gastos de giro de HEFAME o retención del capital de Fedefarma CF,
    fuera del cuadre del IVA por decisión de Pio.
  - **Las procedencias se conservan en `evidencia[].ubicacion.regla`:** `DERIVADO:TIPO` del lector con IA,
    `DERIVADO:LECTOR`, `linea_ausente_valor_cero`…, igual que hoy R14.

## 3. En qué se diferencia del de Alliance

| Aspecto | Alliance (`adaptar_resultado_local`) | Genérico (propuesta) |
|---|---|---|
| Completitud de la factura | Paginación «n de m» del segmento | La del lector: `completitud_documental` por `adapter_id` y sin incidencias bloqueantes en el segmento |
| Tipo de documento | `FACTURA_DUPLICADO` por la marca DUPLICADO | **D1, decidida por Pio:** por el signo del total impreso; positivo, FACTURA; negativo, ABONO. Casos fijados: el «Resumen de Suministros» de Cofares es FACTURA; la rectificativa positiva de condiciones, FACTURA de cargos; las CF de Fedefarma, ABONO. Sin total impreso, `null` y el contrato falla |
| Importe del vencimiento | R14 cuando la hoja no lo imprime | **R14 sí se aplica, como en Alliance** (decisión de Pio, 2026-11-29): con **un solo vencimiento sin importe impreso**, el importe es el total de la factura, con procedencia `DERIVADO:R14` en la evidencia. El contrato lo trata como hoy en Alliance: `NO_APLICA (DERIVADO R14)`, fuera de los cuadres. Con más de un vencimiento sin importe no se deriva nada y la factura no certifica sus vencimientos (`NO_CERTIFICADO`). Cualquier otra regla derivada necesita una decisión de Pio |
| Movimientos | Operaciones económicas más los no ligados por relación inequívoca | Todos los movimientos del lector, en su orden, sin relaciones documentales |
| Sentido de albaranes y movimientos | Del lector (decisiones de Pio de Alliance) | **D2, decidida por Pio:** según el signo impreso. CARGO: albaranes, cargos de servicio y retención. ABONO: devoluciones (TOTAL DEVOLUCIONES, EX.DEVOL, abonaments), bonificaciones e intereses. Un concepto fuera de esas listas queda en `null` y el contrato da `TOTAL_DOCUMENTAL_NO_EVALUABLE`. El control del total documental verifica el resultado |
| `requiere_conciliacion_albaranes` | Siempre `True` | `True` si la factura tiene albaranes. **D3, decidida por Pio:** las facturas de servicio sin albaranes van sin conciliación, en el estado «sin albarán, no aplica» con su motivo y a la lista mensual para Pio |
| `naturaleza_principal` | MERCANCIA o MIXTA | MERCANCIA, SERVICIO o MIXTA, según el layout del lector |
| Resumen multidocumento | No aplica | Fedefarma: el resumen va a `metadata_tecnica` y sus conciliaciones (resumen, pagos y compte financer) van como validaciones del documento |

## 4. Decisiones de Pio (2026-11-29, tarde; registradas en REGLAS_CRITICAS)

| Id | Decisión |
|---|---|
| D1 | **Tipo por el signo del total impreso:** positivo, FACTURA; negativo, ABONO. El «Resumen de Suministros» de Cofares es FACTURA. La rectificativa de condiciones comerciales positiva es FACTURA de cargos. Las CF de Fedefarma son ABONO. |
| D2 | **Sentido según el signo impreso.** CARGO: albaranes, cargos de servicio y la retención. ABONO: devoluciones (TOTAL DEVOLUCIONES, EX.DEVOL, abonaments), bonificaciones e intereses. El control del total documental lo verifica. |
| D3 | **Facturas de servicio sin albaranes:** sin conciliación, en el estado «sin albarán, no aplica» con su motivo y en una lista mensual para Pio. |
| D4 | **Contrato `BLOQUEANTE`** para todo lector con autoridad, sin excepción. |

Con D1 y D2 desaparece el `TOTAL_DOCUMENTAL_NO_EVALUABLE` previsto en §6. Cada banco tendrá su lista cerrada con
los rechazos que queden. Abajo se conservan las preguntas tal como se plantearon.

### 4.1 Preguntas planteadas (histórico)

- **D1. Tipo de documento por lector:**
  - Cofares: el «Resumen de Suministros» y la rectificativa mensual de condiciones comerciales, ¿son FACTURA y
    FACTURA_RECTIFICATIVA?
  - HEFAME: FACTURA.
  - Suavinex: FACTURA o ABONO, según el literal.
  - Fedefarma CF: la cabecera dice «Factura» y el resumen «FACTURA (ABONAMENT)». ¿Se toma ABONO?
- **D2. Sentido por lector (CARGO o ABONO), sin inferirlo del signo:**
  - albaranes de mercancía de Cofares, HEFAME y Fedefarma;
  - Fedefarma: ABONAMENTS, BONIFICACIO PAGAMENT, CONDICIO OPERATIVA e INTERESES_CAPITAL_SOCIAL;
  - HEFAME: ya hay decisiones H1 y H2 (cargo cooperativo de 80 €, APROAFA como CARGO) y faltan las demás filas;
  - Suavinex: albaranes y abonos;
  - Cofares: cargos de servicio y devoluciones.

  **Sin D2, el control 5 del contrato da `TOTAL_DOCUMENTAL_NO_EVALUABLE` en todas sus facturas.** No es un error
  del normalizador: es el fallo cerrado de siempre.
- **D3.** Si las facturas de servicio sin albaranes no requieren conciliación de albaranes.
- **D4.** Si el contrato en `BLOQUEANTE` se aplica también a estos lectores cuando tengan autoridad. Hoy no tienen
  ninguna.

## 5. `DERIVADO:LECTOR` en el contrato (1.2.0)

- **Caso:** el CIF del emisor no está en la capa de texto, como en Cofares (lo imprime como imagen junto a «COFARES
  CATALUÑA Y ARAGÓN») o en el formato anterior de HEFAME. Hoy el control 1 da
  `CIF_EMISOR_NO_CERTIFICADO:SIN_CIF`.
- **Regla (decisión de Pio):** si el lector reconoce el formato con puntuación única, el CIF sale del maestro de
  emisores.
- **Dónde va:**
  - **En el normalizador genérico.** Cuando la cabecera no trae `proveedor.nif` con evidencia, pero se cumplen las
    condiciones, pone `proveedor.nif = <CIF del maestro>` con `evidencia[].ubicacion.regla = "DERIVADO:LECTOR"` y
    la evidencia del reconocimiento: lector, versión, puntuación y lista de los otros lectores que reconocen.
  - **Condiciones, todas obligatorias:**
    1. el lector elegido está en estado RECONOCIDO;
    2. ningún otro lector registrado, en sombra o con autoridad, reconoce el documento: la puntuación es única;
    3. el maestro tiene una entrada cuyo lector es exactamente el `adapter_id` elegido, y solo una;
    4. si hay algún CIF impreso del emisor en el texto, coincide con el del maestro. Si contradice, no se deriva y
       falla cerrado.
  - **En el contrato** (`_cif`), si `proveedor.nif` tiene la regla `DERIVADO:LECTOR`:
    - el control 1 da **`OK (DERIVADO:LECTOR)`** solo si el CIF es válido, está en el maestro, el lector del
      maestro es el del documento y la evidencia del reconocimiento lo demuestra;
    - si falla cualquiera de esas condiciones: `CIF_EMISOR_NO_CERTIFICADO`, con un motivo nuevo
      (`DERIVADO_LECTOR_NO_DEMOSTRADO`, `DERIVADO_LECTOR_AMBIGUO`, `DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO`);
    - el control `CIF_FUERA_DE_SU_LITERAL` no se aplica a un derivado, porque no hay literal impreso;
    - en `controles.cif_emisor` queda `procedencia: "DERIVADO:LECTOR"`.
  - **Persistencia:** `proveedor_cif` lleva el CIF del maestro con procedencia `DERIVADO:LECTOR` en `datos_extraidos`.
    La web lo verá distinto de un CIF literal.
- **El lector con IA** (`pruebas/auditoria_generico/DISENO.md` §5.3) usa la misma regla cuando la IA no ve el CIF.

## 6. Tests y bancos que lo certifican

- **Tests unitarios, sin red ni producción:**
  - **par lector–versión:** fuera de la lista falla `NORMALIZADOR_GENERICO_NO_CERTIFICADO`; Alliance sigue por su
    puente;
  - **conversión mecánica:** campo sin evidencia sale `null`; `otros_total` va a `totales.otros`; las
    procedencias se conservan; las incidencias bloqueantes del lector siguen bloqueantes;
  - **completitud:** una factura con incidencia bloqueante no es `factura_completa_demostrada`;
  - **contrato 1.2.0:** `DERIVADO:LECTOR`, con todos los casos:

    | Caso | Resultado |
    |---|---|
    | Único y con maestro | OK |
    | Otro lector también reconoce | Falla (ambiguo) |
    | Lector distinto del maestro | Falla |
    | CIF impreso que contradice | Falla |
    | Sin evidencia del reconocimiento | Falla |

    Los seis controles anteriores siguen iguales.
- **Bancos** (fuera del repositorio; los tests cargan con la regla de `tests/espejo_local.py`):

  | Banco | Qué se exige |
  |---|---|
  | Alliance 179 (`test_contrato_banco_alliance`) | **Sin cambios:** 168 cumplen con la 1.3.2 y 172 con la 1.3.3. Garantiza que no se toca el puente de Alliance. |
  | Cofares 23 PDF (`cofares_220`) | El normalizador funciona en los 23. Literalidad 0.2.2 OK. El CIF pasa por `DERIVADO:LECTOR`. Contrato con lista cerrada de rechazos esperados (hoy, `TOTAL_DOCUMENTAL_NO_EVALUABLE` hasta D2). La 5450053097 (de RITA) falla `DESTINATARIO_NO_ES_PIO`. |
  | HEFAME 17 PDF del formato actual | Igual. El formato anterior (25 PDF) no lo lee la 1.3.0 y queda fuera hasta que tenga lector. |
  | Suavinex 26 documentos | Igual, con la verdad conocida escrita a mano (`estrategia_facturas\suavinex\verdad_conocida.json`). |
  | Fedefarma: 33 PDF que lee la 1.3.0 y las 56 lecturas de la IA | Igual. Además, la retención CF en `totales.otros` y las conciliaciones del resumen como validaciones. |
  | Banco de regresión de la IA (296 lecturas) | Número, fecha y total de la salida normalizada iguales a la lectura IA AUTO_OK de los mismos PDF. Es un testigo independiente del lector. |

- **Repetición:** el normalizador sobre los bancos dos veces con la misma salida (hash funcional), y sin red.
- **Criterio para aceptarlo:**
  - todos los bancos cumplen su lista cerrada;
  - la literalidad da 0 fallos no explicados;
  - Alliance no cambia;
  - suite completa en verde y revisor PASS.

## 7. Orden de trabajo para el lunes (cada paso con su commit)

1. `src/facturas/runtime_supabase/normalizador_generico.py`, con la lista cerrada de pares y la conversión mecánica,
   más sus tests unitarios. Alliance, sin tocar.
2. Contexto del reconocimiento en el motor (lectores que reconocen y puntuaciones), sin cambiar qué lector se elige.
3. `DERIVADO:LECTOR` en el normalizador y contrato 1.2.0, con sus tests.
4. Bancos Cofares, HEFAME, Suavinex y Fedefarma con el normalizador, el contrato y la literalidad, con su lista
   cerrada de rechazos esperados. Informe fuera del repositorio.
5. Con D1–D3 de Pio, tablas de tipo y sentido por lector, y se repiten los bancos.
6. **Fuera de este diseño:** enchufar el normalizador a la ruta de persistencia de estos lectores. Necesita
   autoridad, y esa la decide Pio.

## 8. Riesgos

| Riesgo | Cómo se controla |
|---|---|
| Romper Alliance | El puente de Alliance no se toca; banco de 179 en cada commit. |
| Derivar un CIF de un formato que reconocen dos lectores | Condición de unicidad. Test del caso ambiguo. |
| Inferir sentido o tipo sin decisión | Tablas cerradas por lector; sin entrada, `null` y fallo del contrato. Revisor (S7). |
| Persistir con datos derivados sin saberlo | Procedencia en la evidencia y en `datos_extraidos`; `DERIVADO:LECTOR` visible en el contrato. |
