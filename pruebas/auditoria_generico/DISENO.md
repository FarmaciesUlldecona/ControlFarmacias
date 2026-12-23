# Lector genérico con IA, en staging y de día (diseño)

Estado: `PROPUESTA`, sin migración y sin tarea programada. Orden de Pio del 2026-11-29: «Medición v2 aceptada: se
construye el lector con IA».
**2026-12-04 (orden de Pio):** orquestador en sombra en `src/facturas/lector_ia/orquestador_staging.py`, solo a mano,
sin producción y con staging local; reglas en REGLAS_CRITICAS y diferencias con este diseño en ESTADO_ACTUAL.

Evidencias, fuera del repositorio: `C:\ControlFarmacias\estrategia_facturas\generico\`, con `INFORME_MEDICION.md`,
`validacion_v2.json`, `banco_alliance_179.json`, los scripts y `SHA256SUMS.txt`.

## 0. Decisiones de Pio que fijan este diseño (2026-11-29)

| Id | Decisión |
|---|---|
| G1 | Medición v2 aceptada: se construye el lector con IA. |
| G2 | Un % de IVA o de RE no impreso se acepta deducido de cuota/base si da un tipo legal (IVA 4/10/21; RE 0,5/1,4/5,2) dentro de la tolerancia por línea. Procedencia `DERIVADO:TIPO`. Se admite el 21 % sin RE. Sin regla especial para las columnas de HEFAME. |
| G3 | El esquema separa `dudas_lectura`, que bloquean, de `notas`, que no bloquean. |
| G4 | El número de factura se guarda tal como está impreso. El sufijo `-NVE` solo se quita para cruzar con Fedicom. |
| G5 | Normalizador genérico para PDF de una sola factura y `DERIVADO:LECTOR` en el contrato (decisiones del 29/11; implantación el lunes). |
| G6 | Sigue vigente: **nunca IA leyendo facturas por la noche** (REGLAS_CRITICAS, fábrica de lectores). |

## 1. De qué parte: la medición v2

Datos de `INFORME_MEDICION.md` §A.

| Grupo | Facturas | AUTO_OK | AUTO_OK falsos |
|---|---|---|---|
| Alliance, banco completo, frente al lector 1.3.2 | 179 | 179 (100 %) | 0 |
| Fedefarma (los 28 PDF en que cae su lector) | 58 | 56 (96,6 %) | 0 de 19 con testigo Fedicom (fecha y total) |
| HEFAME, formato anterior | 24 | 17 (70,8 %, todas con `DERIVADO:TIPO`) | 0 de 24 con testigo de la capa de texto |
| Otros sin CIF en la capa de texto | 35 | 16 (45,7 %) | 0 de 1 con testigo |
| **Total** | **296** | **268 (90,5 %)** | **0 de 223 con verdad** |

- **Errores de lectura reales:** el CIF de Sisfarma, leído 3 veces mal (F-59815124 en lugar de F-59816124), lo
  paró el dígito de control. Hay además 8 dudas de lectura reales.
- **El resto de las REVISION son del documento:** retenciones, abonos en positivo, facturas sin vencimientos y
  destinatario de otra titular (10 PDF).
- **Corrección de `hefame/FORMATO_NUEVO.md`** (comprobado en la imagen, 29/11). El formato anterior de HEFAME **sí**
  imprime la razón social y `CIF: F-30004444` en la cabecera, pero como imagen, fuera de la capa de texto. La IA
  los lee; el identificador por texto no los encuentra. La IA no los inventó.

## 2. Los tres niveles

| Nivel | Cuándo | Quién lee | Autoridad |
|---|---|---|---|
| **1. Lector** | El proveedor tiene un lector determinista registrado | El lector (`alliance-local`, `cofares-local`…) | La de su registro y su tupla, como hoy |
| **2. IA en staging** | Proveedor sin lector, o lector que no reconoce el PDF o cae | La IA, como imagen, de día | Ninguna en producción: el resultado queda en staging hasta su promoción (§5.5) |
| **3. Code escribe el lector** | El proveedor reúne **K** facturas confirmadas (§3) | Claude Code escribe un lector determinista con esas K como banco | Pasa al nivel 1 por el camino de siempre: sombra, banco, repetición, contrato y decisión de Pio |

- **Entrada al nivel 2:** documentos de PIO en `PROVEEDOR_NO_SOPORTADO`, o `REVISION` por un defecto del lector
  (`EXTRACCION_LOCAL_ERROR`). Lo decide el selector de staging (§4.3), nunca la noche.
- **Salida del nivel 2:** cuando un proveedor llega a K, el staging lo marca `LISTO_PARA_LECTOR`. Mientras no haya
  lector registrado, sus facturas siguen en el nivel 2.
- **Un lector que no reconoce o cae no bloquea la vía:** el documento baja al nivel 2. Es el caso de Fedefarma
  (§8) y del formato anterior de HEFAME.
- **Fuera de la vía:** RITA sigue bloqueada (solo Trabajadores y Cashflow) y no entra en staging. Una factura cuyo
  destinatario no es PIO falla cerrado.

## 3. Arranque: N y K (propuesta a partir de la medición)

### 3.1 N = 5: las 5 primeras facturas de cada proveedor nuevo las confirma Pio, aunque salgan AUTO_OK

- La medición no tiene AUTO_OK falsos (0 de 223 con verdad). Los riesgos que sí aparecieron son **sistemáticos por
  proveedor** y se ven en sus primeras facturas:
  - el CIF de Sisfarma, mal leído en 3 de 3;
  - Neovital, con el nombre de la farmacia de PIO y el NIF de otra titular en 3 de 4.
- Con 5 confirmaciones:
  - se ve el error sistemático, si existe;
  - suelen aparecer las variantes de un proveedor de cadencia decenal: factura, abono y factura con varios tramos.
- **Además de las 5, se exige:**
  - al menos 2 PDF distintos;
  - ninguna corrección de Pio en las 5. Si Pio corrige un campo, el contador vuelve a 0 para ese proveedor.
- **El contador vuelve a N cuando cambia la plantilla.** Ocurre si cambia el perfil de validadores del proveedor
  (tramos, columnas, vencimientos) o si aparece un tipo de documento nuevo. Es el caso de HEFAME entre el 31/05 y el
  10/06/2026.

### 3.2 K = 12: con 12 facturas confirmadas, Code escribe su lector

- **Por qué no menos:**
  - `fedefarma-local` se escribió con 2 PDF de corpus y cae en 28 de 58, con 4 causas (C1–C4) que salen a lo largo
    de un año;
  - `suavinex-local` se escribió con 26 documentos y no cae en ninguno;
  - HEFAME cambió de plantilla a mitad de año.
- **Condiciones de K:**
  - 12 facturas confirmadas por Pio, o AUTO_OK promovidas tras el arranque;
  - de al menos 3 meses distintos;
  - todas las variantes vistas: abono si lo hay, multipágina si lo hay, cada perfil de validadores;
  - ninguna en REVISION sin resolver.
- **Proveedores de poco volumen** (menos de 12 facturas al año): se quedan en el nivel 2 salvo decisión de Pio.
  Escribirles un lector no compensa.
- **Las K son el banco del lector nuevo, con verdad conocida.** El lector se certifica como los demás:
  - banco con los cuadres;
  - verificador de literalidad;
  - contrato;
  - repetición versión contra versión;
  - la IA y el lector tienen que dar lo mismo en las K.

## 4. Ejecución: de día, en staging, nunca en la ruta nocturna

### 4.1 Horario (propuesta)

- **Una pasada de lunes a viernes a las 10:30**, y una segunda opcional a las 16:00.
  - La importación de Drive corre a las 21:00, así que lo nuevo de la noche está disponible por la mañana.
  - Las dos pasadas quedan lejos de la noche (22:15 Alliance y 23:45 Cashflow) y de la sincronización de las 21:30.
- **Puerta horaria en el propio orquestador:** solo arranca entre las 08:00 y las 19:30. Fuera de esa franja, o
  con la noche en curso (`cf_noches_automaticas` `EN_CURSO`), termina sin hacer nada y lo registra.
- **Bloqueo exclusivo:** nunca dos pasadas a la vez. Una pasada que llegue a las 19:30 sin terminar para entre
  documentos; el que esté a medias no se guarda.
- **Límite por pasada:** 20 PDF o 120 páginas, lo que llegue antes. Así no se agota el plan que Pio usa en
  interactivo (§6).

### 4.2 Cómo se lanza: `claude -p`, sin API

- La tarea programada **la crea Pio** y lanza el orquestador de staging: `.venv\Scripts\python.exe -B -m …`. Va en
  `src/`, no aquí.
- El orquestador llama a **`claude -p`** (Claude Code sin interfaz), con la sesión del plan de Pio:
  - **sin clave de API:** si `ANTHROPIC_API_KEY` u otra credencial de API está en el entorno, el orquestador
    **aborta** (fallo cerrado);
  - una llamada por documento: prompt versionado (§5.1) y las páginas en PNG en un directorio temporal del
    documento;
  - herramientas: solo `Read`, limitada a ese directorio (`--allowedTools`), con un tope de turnos (`--max-turns`) y
    salida `--output-format json`;
  - opciones a confirmar en el ensayo con la versión instalada del CLI.
- **La IA no toca nada:**
  - no lee Farmatic ni Supabase, no escribe ficheros y no ve el repositorio;
  - solo devuelve el JSON v2.
  - Todo lo demás lo hace Python determinista: selector, renderizado, validadores, normalizador, contrato y
    staging.
- **Las imágenes son temporales:** contienen datos de clientes, se borran al terminar cada documento y nunca van al
  repositorio ni a los registros.

### 4.3 Selector y staging

- **Selector:** lectura READ_ONLY de `documentos_facturas`. Solo PIO, solo los estados de §2, por orden de
  importación, con el límite de §4.1.
- **Staging (propuesta):** una tabla propia, `cf_lecturas_ia` (migración **44**; la 43 es «Actualizar ahora»).
  - Contenido por documento y por factura:
    - el JSON v2, sin el NIF del destinatario: solo su clasificación;
    - los validadores y el resultado: `AUTO_OK` / `REVISION` / `PENDIENTE` / `LIMITE_PLAN`;
    - las procedencias (`DERIVADO:TIPO`, `DERIVADO:LECTOR`);
    - el coste en tokens;
    - la versión del prompt y la de los validadores;
    - la confirmación de Pio.
  - Sin claves foráneas que afecten a `facturas` ni a la conciliación.
  - **No cambia el estado del documento en `documentos_facturas`.** La noche no lo ve.
- **Hasta que exista la 44:** el staging es local, fuera del repositorio, con JSON y SHA256SUMS. Las decisiones de
  Pio se recogen igual.

## 5. Esquema, validadores y salida

### 5.1 Esquema v2 (el de la medición, con G3)

Por factura:

| Campo | Contenido |
|---|---|
| `emisor_nombre`, `emisor_cif` | Emisor. |
| `destinatario_nif` | Se usa para clasificar y no se guarda. |
| `numero` | Tal como está impreso (G4). |
| `fecha`, `tipo_documento_literal` | Fecha y tipo. |
| `tramos[]` | `base`, `pct_iva`, `cuota_iva`, `pct_re`, `cuota_re`, con `null` si no está impreso. |
| `total_factura`, `total_a_pagar` | Totales. |
| `vencimientos[]` | `fecha`, `importe`. |
| `paginas[]` | Páginas de la factura. |
| `dudas_lectura[]` | Bloquean. |
| `notas` | No bloquean. |

- **Reglas del prompt:** solo transcribir, sin calcular ni completar. Las páginas de resumen o de detalle no son
  facturas. Una columna de IVA sin importes no es un tramo.
- **El prompt va versionado.** Cambiarlo es una versión nueva y obliga a repetir el banco de regresión (§7).

### 5.2 Validadores v2 en `src/facturas/certificacion/` (propuesta: `validacion_lectura_ia.py`)

Son los de `scripts/validar_lecturas_v2.py`, llevados a `src/` con tests:

- `CAMPOS`: número, fecha y total presentes.
- `EMISOR_CIF`: CIF, o NIF de persona física, con dígito de control válido. Si no está impreso, vale
  `DERIVADO:LECTOR` (§5.3).
- `DESTINATARIO`: tiene que ser PIO, con la regla de `barrera_farmacia` (NIF con evidencia). El NIF no se guarda.
- `TRAMO`: base × % = cuota, con 0,01 por línea. Si el % no está impreso: `DERIVADO:TIPO` (G2), con tipo legal y
  único. Si dos tipos explican la cuota, va a REVISION.
- `RE_CORRESPONDE`:
  - el RE cuadra y su % es el de su IVA;
  - el 21 % sin RE se admite;
  - un 4 o un 10 sin RE en una factura con RE es `RE_FALTA`, salvo que la RE esperada redondee a 0,00.
- `SUMA_TRAMOS`: suma de base + IVA + RE = total, con mín(0,01 × tramos; 0,50).
- `VENCIMIENTOS`: suma = total a pagar o total. También R14: un único vencimiento con fecha y sin importe, o
  vencimientos comunes del documento.
- `TEXTO`: si hay capa de texto, el número y la fecha están en ella. Se propone ampliarlo al verificador de
  literalidad: cada importe en su fila.
- `DUDAS_LECTURA`: cualquier duda de lectura manda la factura a REVISION.

### 5.3 `DERIVADO:LECTOR` y `DERIVADO:TIPO`

- **`DERIVADO:LECTOR` (G5):** se aplica si la IA no ve el CIF y un lector registrado, aunque sea en sombra,
  reconoce el formato con puntuación única. El CIF sale entonces del maestro de emisores.
  - En el resto de casos, sin CIF legible la factura va a REVISION.
  - El nombre del fichero nunca cuenta (R13).
- **`DERIVADO:TIPO` (G2):** queda registrado por tramo, no solo por factura, para que la web y el contrato sepan
  qué % se dedujo.

### 5.4 La salida pasa por el normalizador genérico y el contrato, como cualquier lector

- El JSON validado se convierte en la salida estándar de un lector local, con evidencias de página y procedencia
  `IA_STAGING:<versión del prompt>`.
- De ahí pasa por el **normalizador genérico** de PDF de una sola factura (G5, el lunes) y por el **contrato
  mínimo** (`contrato.py`, con `DESTINATARIO_NO_ES_PIO` y `DERIVADO:LECTOR`).
- Las facturas de Alliance multifactura siguen por su lector, en el nivel 1.

### 5.5 Promoción a producción (decisión de Pio)

- **Arranque:** solo con confirmación expresa de Pio, factura a factura.
  - Las N primeras de cada proveedor se confirman siempre.
  - Las REVISION, siempre.
- **Después del arranque (`PROPUESTA`):** las AUTO_OK se promueven solas, de día, por la misma ruta de persistencia
  que un lector (contrato en `BLOQUEANTE` para ellas). La noche solo las concilia.
- **Mientras Pio no decida la promoción automática:** todo se promueve con su confirmación.
- **Vencimiento común de un documento con varias facturas (CONDICIÓN DE PIO D1, 2026-12-10):** cuenta como
  vencimiento «con fecha e importe» para `AUTO_OK`, pero **entra en el cashflow una sola vez por documento, no una
  por factura**. En sombra lo calcula `orquestador_staging.vencimientos_para_cashflow` (0.6.0: clave fecha + importe
  + sentido, con la lista de facturas que lo comparten); cualquier promoción que escriba vencimientos tiene que
  respetarlo.

## 6. Coste medido y límites del plan

### 6.1 Coste medido (29/11), con 20 agentes de Claude Code en la misma sesión

| Lote | PDF | Páginas | Facturas | Tokens | Por página | Por PDF | Por factura |
|---|---|---|---|---|---|---|---|
| Mañana (mixto) | 97 | 287 | 138 | 1.203.347 | 4.193 | 12.406 | 8.720 |
| Tarde (Alliance) | 71 | 427 | 158 | 1.767.750 | 4.140 | 24.898 | 11.188 |

- **Tiempo:** de 2 a 3 minutos por cada 36 páginas, con un agente; unos 5 segundos por página.
- **Volumen esperado en staging:** el de los proveedores sin lector, unos 5 documentos nuevos por noche (noche
  24→25/11). Con unas 3 páginas por documento y 4.200 tokens por página, son unos **63.000 tokens al día**.
- **El histórico** (204 no soportados) se procesaría aparte, en tandas de día, decidiendo Pio el ritmo.

### 6.2 Si se agota el plan

- `claude -p` termina con error o con aviso de límite. El orquestador:
  1. no reintenta en la misma pasada y nunca recurre a una API: no hay clave (§4.2);
  2. marca el documento `LIMITE_PLAN` en staging, con la hora, y lo deja `PENDIENTE` para la siguiente pasada;
  3. no cambia nada en `documentos_facturas`, `facturas`, la conciliación ni la noche. **Nada se rompe:** el
     documento sigue como estaba, en `PROVEEDOR_NO_SOPORTADO`;
  4. termina la pasada y lo deja en el informe del día.
- **Atomicidad por documento:**
  - un JSON incompleto, que no cumpla el esquema o que falle por tiempo se descarta entero y el documento queda
    `PENDIENTE`;
  - nunca se guarda media factura.
- **El tope por pasada (§4.1)** deja margen para el uso interactivo de Pio.

## 7. Banco de regresión: las 296 lecturas v2

- **Contenido:** los 168 documentos y las 296 facturas.
  - Se guardan el JSON v2 de la IA y el resultado esperado de los validadores (`validacion_v2.json`).
  - En Alliance, la verdad del lector.
- **Sin datos personales:**
  - el NIF del destinatario se sustituye por su clasificación;
  - el emisor persona física, por `PERSONA_FISICA`;
  - de las dudas y notas no se guarda texto libre.
- **Dónde:** fuera del repositorio, como el espejo, con SHA256SUMS. Se carga desde `tests/` con la regla del espejo
  local: sin banco entero se salta; con el banco presente, una lectura que falte hace fallar.
- **Primer paso, urgente:** sacar el banco saneado. Las lecturas crudas hoy solo están en las transcripciones de los
  agentes de esta sesión, y se pueden perder.
- **Criterio de regresión de los validadores en `src/`:** sobre las 296 tienen que salir 268 AUTO_OK, 0 falsos
  frente a la verdad y las mismas causas por factura. Cualquier cambio de clasificación se lista y lo aprueba Pio.
- **Cambios de prompt o de modelo:** se vuelve a leer una muestra fija del banco (los 10 Alliance de la mañana y 10
  de cada grupo) y se compara campo a campo con las lecturas guardadas.

## 8. Fedefarma: arreglar su lector con las 56 lecturas como banco

- **Banco:** las 56 facturas AUTO_OK de los 28 PDF en que cae `fedefarma-local`, más las 19 con testigo Fedicom.
  - Cuando RO deje el CSV de bases (`C:\ControlFarmacias\fedicom_0\fedicom_fedefarma_bases.py`), se compara también
    la base.
- **Versión nueva** (`fedefarma-local` 1.1.0, sin autoridad), por causa (`estrategia_facturas\fedefarma\INFORME_FALLOS_28.md`):

  | Causa | PDF | Arreglo |
  |---|---|---|
  | C1. Factura en dos páginas | 21 | Segmentos de dos páginas: cabecera en la primera y cuadro fiscal y vencimientos en la última. |
  | C2. Sin bloque de abonaments | 4 | Bloque opcional, que solo vale 0 si la factura cuadra sin él, como `cofares-local` 2.2.0. |
  | C3. Sufijo `-NVE` | 2 | Número tal como está impreso (G4). `FACTURA_RE` admite el sufijo. Sin el sufijo solo para Fedicom. |
  | C4. Serie `CF` | 1 | Admitir la serie CF (abonos). La línea «Retenciones intereses capital socios» necesita una decisión de Pio (concepto y signo). |

  En todos los casos, un elemento obligatorio ausente da un código de incidencia propio, nunca
  `KeyError`/`StopIteration`. Una factura fallida no tumba el documento.
- **Certificación:**
  - la 1.1.0 tiene que dar en las 56 lo mismo que la IA en fecha, total, tramos y vencimientos;
  - repetición 1.0.0 → 1.1.0 sobre los 58 PDF: solo cambian los 28;
  - verificador de literalidad y contrato;
  - los 25 PDF que no reconoce se tratan aparte.

## 9. Riesgos y cómo se prueban antes de activar

| Riesgo | Prueba |
|---|---|
| La IA inventa un dato que pasa los validadores | Banco de regresión con verdad. Arranque con N confirmaciones. Control periódico de una muestra frente a Fedicom o un lector. |
| Error sistemático de un proveedor (CIF, destinatario) | N por proveedor y reinicio del contador al corregir. Dígito de control. `DESTINATARIO`. |
| Se usa la API sin querer | Aborto si hay credencial de API en el entorno. Test del orquestador. |
| Corre de noche o choca con la noche | Puerta horaria, bloqueo y `EN_CURSO`. La tarea la crea Pio, con su horario. Test de la puerta. |
| Se agota el plan | `LIMITE_PLAN` / `PENDIENTE` sin efectos. Test con un `claude -p` simulado que devuelve límite. |
| Datos de clientes en logs o en el repositorio | Imágenes temporales que se borran. JSON sin NIF. Revisor de reglas. |
| Cambio de modelo o de prompt | Versión en cada lectura. Muestra fija del banco antes de aceptar. |

## 10. Decisiones de Pio (2026-11-29, tarde; registradas en REGLAS_CRITICAS)

1. **N = 5**, con reinicio al corregir o al cambiar la plantilla, y **K = 12**, con 3 meses y todas las variantes:
   aprobado.
2. **Horario:** de lunes a viernes, **a las 10:30 y a las 16:00**, con la puerta de 08:00 a 19:30 y **20 PDF o 120
   páginas** por pasada: aprobado.
3. **Staging en local durante la sombra.** La tabla `cf_lecturas_ia` va en la **migración 44**, después de la 43.
4. **La promoción automática de las AUTO_OK no está aprobada.** Se decide tras **dos semanas de sombra con 0 AUTO_OK
   falsos**. Hasta entonces, todo pasa a producción con la confirmación de Pio.
5. **Retención de Fedefarma CF:** pendiente del concepto que diga Pio. La comparación con Fedicom confirma que
   Fedicom la registra como un tramo al −19 % (`INFORME_MEDICION.md` §A).
6. **Facturas de otra titular:** fallan cerradas y van a una lista para Pio.

## 11. Orden de trabajo propuesto (cada paso con su commit y su orden)

1. Banco de regresión saneado, fuera del repositorio (urgente, §7).
2. Comparación de la base de Fedefarma cuando RO deje el CSV.
3. Validadores v2 en `src/facturas/certificacion/`, con tests y el banco de regresión.
4. `fedefarma-local` 1.1.0 (§8).
5. Normalizador genérico y `DERIVADO:LECTOR` en el contrato (G5).
6. Orquestador de staging con `claude -p`, ensayado en local con un `claude -p` simulado. Después, una pasada real
   con un PDF, autorizada por Pio.
7. Migración 44 y despliegue, con preflight y la confirmación de Pio. Después, la tarea programada, creada por Pio.
