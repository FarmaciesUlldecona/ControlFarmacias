// H3b: genera web/fixtures/dto/*.json desde el contrato (web/app/server/contrato.ts).
//
// Fuente: los casos ficticios de H3a (web/fixtures/v_web_*.json, sin cambios) + los casos nuevos
// de H3b definidos aquí (ver web/fixtures/CASOS.md). Las filas se dan con la forma de las
// consultas del contrato y se pasan por los MISMOS constructores que usa el modo REAL.
// No conecta a ninguna base de datos. Todo es ficticio.
//
// Uso: node web/fixtures/scripts/gen_fixtures.mjs   (o `npm run fixtures:gen` en web/app)
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { CONSULTAS_BANCO_F2, TIPOS_ABONO_EN_BLOQUE, cifFactura, clasificarAbonoEnBloque, construir, idProveedorR9 } from '../../app/server/contrato.ts';

const RAIZ = join(import.meta.dirname, '..');
const DTO = join(RAIZ, 'dto');
/** Fecha fija de generación: los DTO son deterministas. */
export const GENERADO_AT = '2026-11-02T08:00:00+00:00';
const FICTICIO = { ficticio: true, fuente: 'FIXTURE_H3B' };

const h3a = (n) => JSON.parse(readFileSync(join(RAIZ, `v_web_${n}.json`), 'utf8'));
const sinFarmacia = ({ farmacia, ...resto }) => resto; // eslint-disable-line no-unused-vars

const P = (n) => `a0000000-0000-4000-8000-0000000000${String(n).padStart(2, '0')}`;
const D = (n) => `d0000000-0000-4000-8000-0000000000${String(n).padStart(2, '0')}`;

// ---------------------------------------------------------------------------
// Casos nuevos H3b
// ---------------------------------------------------------------------------

const PROVEEDOR_BEIERSDORF = {
  id: P(6), farmacia: 'PIO', codigo: 'BEIERSDORF', nombre: 'BEIERSDORF (FICTICIO)', farmatic_id_proveedor: null,
  extractor_codigo: null, nivel_confianza: 'NO_VERIFICADO', activo: true, alias: [],
};

/** Varios PDF PROVEEDOR_NO_SOPORTADO (además de D08 de H3a). */
const DOCUMENTOS_H3B = [
  { n: 11, proveedor: P(6), nombre: 'Beiersdorf_FV_2026_1029.pdf', hash: 'b3', fecha: '2026-10-29T21:00:00+00:00' },
  { n: 12, proveedor: null, nombre: 'Factura_sin_membrete_3010.pdf', hash: 'c4', fecha: '2026-10-30T21:00:00+00:00' },
  { n: 13, proveedor: P(5), nombre: 'Laboratorio_demo_factura_2.pdf', hash: 'd5', fecha: '2026-10-31T21:00:00+00:00' },
].map((x) => ({
  documento_id: D(x.n),
  archivo_nombre: x.nombre,
  archivo_hash: x.hash.repeat(32),
  fecha_importacion: x.fecha,
  estado_lectura: 'PROVEEDOR_NO_SOPORTADO',
  estado_persistencia: 'PENDIENTE',
  intentos_fallo_normalizacion: 1,
  ultima_clase_fallo: 'NO_SOPORTADO',
  ultimo_error_codigo: 'PROVEEDOR_NO_SOPORTADO',
  proximo_reintento_at: null,
  numero_paginas: 1,
  cantidad_documentos_detectados: null,
  facturas: 0,
  incidencias_documento_abiertas: 0,
  proveedor_id: x.proveedor,
}));

/** H3c (decisión 1A): PDF en REVISION → cuenta en "Documentos con defecto" junto a ERROR (D09). */
const DOCUMENTO_REVISION = {
  documento_id: D(14),
  archivo_nombre: 'Alliance_multifactura_incompleta_0111.pdf',
  archivo_hash: 'e6'.repeat(32),
  fecha_importacion: '2026-11-01T21:00:00+00:00',
  estado_lectura: 'REVISION',
  estado_persistencia: 'REQUIERE_REVISION',
  intentos_fallo_normalizacion: 0,
  ultima_clase_fallo: null,
  ultimo_error_codigo: 'FACTURA_INCOMPLETA',
  proximo_reintento_at: null,
  numero_paginas: 3,
  cantidad_documentos_detectados: 1,
  facturas: 0,
  incidencias_documento_abiertas: 0,
  proveedor_id: P(3),
};

const ALERTA_AUSENTE = [{
  cambio_id: 5001, id_contador: 900102, motivo: 'AUSENTE_EN_FARMATIC', detectado_at: '2026-10-30T03:00:00+00:00',
  origen: 'RESYNC_VENTANA', numero_albaran: '08X10002', id_proveedor: '0002', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)',
  fecha: '2026-10-02', importe_puc: 68.17, factura_id: 'f0000000-0000-4000-8000-000000000001',
  conciliacion_id: 'c0000000-0000-4000-8000-000000000101', numero_factura: 'AL-26-100231',
  proveedor_factura: 'ALLIANCEHEALTHCARECENCORA',
}];

/**
 * H3d, regla B (validada por Pío): candidatos que devuelve la consulta (mismo proveedor R9 + mismo número sin
 * letra final). El constructor exige además el mismo importe.
 *  - 08C66676 / 08C66676A, 57,40 € los dos → CUMPLE (alerta).
 *  - 08C70015 / 08C70015A, 61,20 € y 64,85 € → NO cumple (distinto importe; sin alerta).
 */
export const ALERTA_DUPLICADO = [
  {
    id_proveedor_comparable: '2', numero_base: '08C66676', albaranes: 2, fecha_max: '2026-10-21',
    detalle: [
      { id_contador: 900301, numero_albaran: '08C66676', id_proveedor: '0002', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)', fecha: '2026-10-20', importe_puc: 57.4 },
      { id_contador: 900302, numero_albaran: '08C66676A', id_proveedor: '2', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)', fecha: '2026-10-21', importe_puc: 57.4 },
    ],
  },
  {
    id_proveedor_comparable: '2', numero_base: '08C70015', albaranes: 2, fecha_max: '2026-10-18',
    detalle: [
      { id_contador: 900311, numero_albaran: '08C70015', id_proveedor: '0002', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)', fecha: '2026-10-18', importe_puc: 61.2 },
      { id_contador: 900312, numero_albaran: '08C70015A', id_proveedor: '0002', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)', fecha: '2026-10-18', importe_puc: 64.85 },
    ],
  },
];

const ALERTA_CORRECCIONES = [
  {
    aprobacion_id: 2, id_contador: 900160, motivo: 'CAMBIO_IDENTIDAD',
    cambio: [{ campo: 'id_proveedor', anterior: '0004', nuevo: '0001' }],
    aprobado_por: 'Pio', aprobado_at: '2026-10-31T09:00:00+00:00', referencia: 'H3B-FICTICIO-2',
    aplicada_at: null, valores_anteriores: null, valores_nuevos: null,
    numero_albaran: 'FD-ALB-55120', proveedor: 'FEDEFARMA (FICTICIO)', fecha: '2026-10-21',
  },
  {
    aprobacion_id: 1, id_contador: 900150, motivo: 'CAMBIO_IDENTIDAD',
    cambio: [{ campo: 'numero_albaran', anterior: '08X10050', nuevo: '08X10050A' }],
    aprobado_por: 'Pio', aprobado_at: '2026-10-29T10:00:00+00:00', referencia: 'H3B-FICTICIO-1',
    aplicada_at: '2026-10-29T10:05:00+00:00', valores_anteriores: { numero_albaran: '08X10050' },
    valores_nuevos: { numero_albaran: '08X10050A' },
    numero_albaran: '08X10050A', proveedor: 'ALLIANCE HEALTHCARE (FICTICIO)', fecha: '2026-10-15',
  },
];

const HISTORIAL_H3B = DOCUMENTOS_H3B.map((d, i) => ({
  evento_id: 101 + i, documento_id: d.documento_id, factura_id: null, evento: 'NORMALIZACION_ERROR', origen: 'RPC',
  actor: 'worker-manual', estado_anterior: { estado_lectura: 'NORMALIZANDO' },
  estado_nuevo: { estado_lectura: 'PROVEEDOR_NO_SOPORTADO' }, detalle: FICTICIO,
  created_at: d.fecha_importacion.replace('T21:00', 'T21:05'),
})).concat([{
  evento_id: 104, documento_id: DOCUMENTO_REVISION.documento_id, factura_id: null, evento: 'INVENTARIO_MULTIFACTURA',
  origen: 'RPC', actor: 'worker-manual', estado_anterior: { estado_lectura: 'NORMALIZANDO' },
  estado_nuevo: { estado_lectura: 'REVISION', estado_persistencia: 'REQUIERE_REVISION' }, detalle: FICTICIO,
  created_at: '2026-11-01T21:05:00+00:00',
}]);

/** Movimientos documentales (descripción literal de CASOS.md H3a). */
const MOVIMIENTOS = {
  'c0000000-0000-4000-8000-000000000001': { categoria: 'SERVICIO_OPERATIVO', descripcion_literal: 'SERVICIO INTEGRAL DE DISTRIBUCION', sentido: 'CARGO' },
  'c0000000-0000-4000-8000-000000000002': { categoria: 'DESCONOCIDA', descripcion_literal: 'REGULARIZACION', sentido: null },
};

// ---------------------------------------------------------------------------
// Filas con la forma de las consultas del contrato
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Casos H4b: proveedores agrupados por CIF (todo ficticio)
// ---------------------------------------------------------------------------

/** CIF ficticio por proveedor (H3a los tenía todos iguales). FEDEFARMA (P04) sin CIF → grupo "sin CIF". */
/**
 * H5-8: HEFAME (P02) con el CIF que su adaptador exige (src/facturas/grupos_funcionales.py:41; CIF de empresa que
 * consta en el código, no dato de Pío). El resto, ficticio.
 */
// H7-REAL-13 (decisión de Pío, 14/12/2026: «CIF en tabla manda»): Alliance (P03) con el CIF de su tabla (A50004324,
// alliance.py:308, en COMERCIAL_POR_CIF) en vez del ficticio B00000003, que ya no daría el nombre ALLIANCE.
const CIF_H4B = { [P(1)]: 'A00000001', [P(2)]: 'F30004444', [P(3)]: 'A50004324', [P(4)]: null };
/** F02: mismo CIF que Alliance escrito con guion y minúscula, y otro literal → alias del grupo. */
const AJUSTES_FACTURA_H4B = {
  'f0000000-0000-4000-8000-000000000002': { proveedor_cif: 'a-50004324', proveedor_literal: 'Alliance Healthcare España' },
  // H5-8: razón social que escribe el adaptador Hefame (src/facturas/motor_local/adaptadores/hefame.py:92).
  'f0000000-0000-4000-8000-000000000005': { proveedor_literal: 'HDAD.FMCTCA.MEDIT.,S.C.L.' },
};
/** H5-8: Hefame no documenta los tipos de IVA (TIPOS_FISCALES_NO_DOCUMENTADOS, hefame.py:378): tramo sin tipo. */
export const F05_SIN_TIPOS_FISCALES = 'f0000000-0000-4000-8000-000000000005';
/** Incidencia INFO (solo en el detalle de factura; nunca en Inicio). */
export const INCIDENCIAS_H4B = [{
  incidencia_id: '20000000-0000-4000-8000-000000000041', farmacia: 'PIO', documento_id: null,
  factura_id: 'f0000000-0000-4000-8000-000000000002', numero_factura: 'AL-26-100577',
  archivo_nombre: 'Alliance_AL-26-100577.pdf', codigo: 'MONEDA_NO_DOCUMENTADA', categoria: 'DATOS_DOCUMENTALES', severidad: 'INFO',
  bloqueante: false, estado: 'ABIERTA', mensaje_usuario: 'La moneda no consta en el documento; se asume EUR.',
  detalle_tecnico: { ...FICTICIO, fuente: 'FIXTURE_H4B' }, created_at: '2026-10-25T21:06:00+00:00',
  resuelta_at: null, resuelta_por: null,
}];

// ---------------------------------------------------------------------------
// Casos H4c: ajustes con la forma real de producción (todo ficticio)
// ---------------------------------------------------------------------------

/**
 * H4c: como en producción, facturas.proveedor_cif vacía y el CIF en datos_extraidos (proveedor.nif.valor).
 * Las filas de la consulta lo traen en `proveedor_nif_documental`. FEDEFARMA (F06) sin CIF: grupo de respaldo por
 * id_proveedor_albaranes R9 ('0004' → id:4).
 */
const conCifDocumental = (r) => ({ ...r, proveedor_cif: null, proveedor_nif_documental: r.proveedor_cif });

/** H4c: F05 (HEFAME) sin tipo de documento en datos_extraidos (la columna quedó en FACTURA por defecto). */
export const F05_SIN_TIPO_DOCUMENTAL = 'f0000000-0000-4000-8000-000000000005';
/**
 * H4c/H4c-2: tipo en datos_extraidos.tipo_documento.valor distinto del de H3a (el resto: el de H3a).
 *  - F05 null → NO_DOCUMENTADO;  F08 FACTURA_DUPLICADO → CARGO (copia de F01);
 *  - F03 FACTURA_RECTIFICATIVA → NO_DOCUMENTADO;  F06 'OTRO' literal → NO_DOCUMENTADO;  F07 ABONO (H3a) → ABONO.
 */
export const TIPO_DOCUMENTAL_H4C = {
  [F05_SIN_TIPO_DOCUMENTAL]: null,
  'f0000000-0000-4000-8000-000000000008': 'FACTURA_DUPLICADO',
  'f0000000-0000-4000-8000-000000000003': 'FACTURA_RECTIFICATIVA',
  'f0000000-0000-4000-8000-000000000006': 'OTRO',
};
const tipoDocumental = (r) => (Object.hasOwn(TIPO_DOCUMENTAL_H4C, r.factura_id) ? TIPO_DOCUMENTAL_H4C[r.factura_id] : r.tipo_documento);
/** Columna tipo_documento como la persistencia (migración 28): null → FACTURA; fuera de la lista → OTRO. */
const columnaTipo = (t) => (t === null ? 'FACTURA' : ['FACTURA', 'ABONO', 'FACTURA_RECTIFICATIVA', 'OTRO'].includes(t) ? t : 'OTRO');

// ---------------------------------------------------------------------------
// Casos H4d: "Necesita tu atención" agrupado (todo ficticio)
// ---------------------------------------------------------------------------

const incidenciaH4d = (n, factura, numero, codigo, severidad, created_at, extra = {}) => ({
  incidencia_id: `20000000-0000-4000-8000-0000000000${n}`, farmacia: 'PIO', documento_id: null,
  factura_id: `f0000000-0000-4000-8000-0000000000${factura}`, numero_factura: numero, archivo_nombre: null,
  codigo, categoria: 'NORMALIZACION', severidad, bloqueante: false, estado: 'ABIERTA',
  // Como la persistencia (migración 28): mensaje_usuario = descripción técnica o el propio código.
  mensaje_usuario: codigo, detalle_tecnico: { ...FICTICIO, fuente: 'FIXTURE_H4D' }, created_at,
  resuelta_at: null, resuelta_por: null, ...extra,
});
/**
 * H4d: varios casos del mismo código (agrupación), un SENTIDO_NO_DOCUMENTADO con severidad ERROR (nunca rojo), un
 * MONEDA_NO_DOCUMENTADA AVISO (como lo guarda producción: fuera de Inicio), un código sin traducción y
 * CANDIDATO_ALBARAN_NO_PROMOVIDO con dos motivos (el texto se precisa con detalle_tecnico.motivo).
 */
export const INCIDENCIAS_H4D = [
  incidenciaH4d(51, '06', 'FD-26/04471', 'IMPORTE_VENCIMIENTO_NO_DOCUMENTADO', 'AVISO', '2026-10-28T21:06:00+00:00'),
  incidenciaH4d(52, '03', 'CF-2026-55810', 'SENTIDO_NO_DOCUMENTADO', 'AVISO', '2026-10-27T21:06:00+00:00'),
  incidenciaH4d(53, '02', 'AL-26-100577', 'SENTIDO_NO_DOCUMENTADO', 'ERROR', '2026-10-29T21:06:00+00:00'),
  incidenciaH4d(54, '04', 'CF-2026-55811', 'MONEDA_NO_DOCUMENTADA', 'AVISO', '2026-10-20T21:06:00+00:00'),
  incidenciaH4d(55, '05', 'HF-0563-889120', 'CODIGO_FICTICIO_SIN_TRADUCCION', 'AVISO', '2026-10-22T21:06:00+00:00'),
  incidenciaH4d(56, '01', 'AL-26-100231', 'CANDIDATO_ALBARAN_NO_PROMOVIDO', 'AVISO', '2026-10-24T21:07:00+00:00',
    { mensaje_usuario: 'TIPO_PEDIDO_NO_CERTIFICADO', detalle_tecnico: { ...FICTICIO, motivo: 'TIPO_PEDIDO_NO_CERTIFICADO', tipos_pedido: ['PEDIDO X'] } }),
  incidenciaH4d(57, '02', 'AL-26-100577', 'CANDIDATO_ALBARAN_NO_PROMOVIDO', 'AVISO', '2026-10-25T21:07:00+00:00',
    { mensaje_usuario: 'SENTIDO_O_SIGNO_NO_COHERENTE', detalle_tecnico: { ...FICTICIO, motivo: 'SENTIDO_O_SIGNO_NO_COHERENTE' } }),
  // H4d-3: incidencia de sentido de línea: su propio grupo en el nivel 7 (no en el grupo 4 de vencimientos).
  incidenciaH4d(62, '04', 'CF-2026-55811', 'SENTIDO_NO_ETIQUETADO_DOCUMENTALMENTE', 'AVISO', '2026-10-26T21:07:00+00:00'),
  // H4d-2: códigos informativos solo de detalle (guardados como AVISO, como en producción).
  incidenciaH4d(58, '03', 'CF-2026-55810', 'REPRESENTACIONES_CONSOLIDADAS', 'AVISO', '2026-10-30T21:06:00+00:00'),
  incidenciaH4d(59, '07', 'CF-AB-2026-0912', 'FILAS_DUPLICADAS_EVIDENCIA_IDENTICA', 'AVISO', '2026-10-30T21:07:00+00:00'),
  incidenciaH4d(60, '01', 'AL-26-100231', 'FILA_IMPORTE_CERO_INFORMATIVA', 'AVISO', '2026-10-30T21:08:00+00:00'),
  incidenciaH4d(61, '05', 'HF-0563-889120', 'ALBARANES_CONSUMIBLES_SOLO_REFERENCIA_DOCUMENTAL', 'AVISO', '2026-10-30T21:09:00+00:00'),
];

// ---------------------------------------------------------------------------
// M48-WEB: factura de servicio de Fedefarma (soporte Movistar), todo ficticio
// ---------------------------------------------------------------------------

/**
 * M48-WEB (migración 48): factura de servicio de FEDEFARMA (P04, sin CIF, como F06) en NO_REQUIERE_CONCILIACION y
 * requiere_conciliacion_albaranes = false; sin conciliación, sin líneas ni incidencias; un vencimiento FACTURA futuro
 * (28/12/2026, 42,35 €; en diciembre para no mover los totales de octubre y noviembre de Pagos). Fecha 02/10/2026 (la
 * más antigua): no cambia el orden ni el primer «próximo vencimiento» de las demás. No está en la lista «para revisar»
 * de la noche (NOCHE_H8).
 */
export const F09_SERVICIO = 'f0000000-0000-4000-8000-000000000009';
export const M48_SERVICIO = { factura_id: F09_SERVICIO, numero_factura: 'FD-SRV-26/0912', importe: 42.35, base: 35, iva: 7.35,
  fecha_factura: '2026-10-02', vencimiento_id: '90000000-0000-4000-8000-000000000014', fecha_vencimiento: '2026-12-28',
  documento_id: D(15), archivo_nombre: 'Fedefarma_soporte_movistar_1002.pdf' };
const PROV_H3A_M48 = { ficticio: true, fuente: 'FIXTURE_M48' };
const FACTURA_M48 = {
  ...h3a('factura_detalle').find((r) => r.factura_id === 'f0000000-0000-4000-8000-000000000006'),
  factura_id: F09_SERVICIO, documento_id: M48_SERVICIO.documento_id, archivo_nombre: M48_SERVICIO.archivo_nombre,
  archivo_ruta: `PIO/2026-10/${M48_SERVICIO.archivo_nombre}`, archivo_hash: 'f9'.repeat(32), fecha_importacion: '2026-10-03T21:00:00+00:00',
  estado_persistencia: 'COMPLETA', categoria: 'SERVICIO', numero_factura: M48_SERVICIO.numero_factura, fecha_factura: M48_SERVICIO.fecha_factura,
  proveedor_literal: 'FEDEFARMA', id_proveedor_albaranes: '0004',
  base_imponible_total: M48_SERVICIO.base, iva_total: M48_SERVICIO.iva, recargo_equivalencia_total: null, importe_total: M48_SERVICIO.importe,
  cuadre_fiscal_correcto: true, diferencia_cuadre: 0,
  estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA',
  requiere_conciliacion_albaranes: false, normalizacion_ejecucion_id: 'e0000000-0000-4000-8000-000000000009',
  normalizacion_ejecucion_estado: 'COMPLETADA', extractor_usado: 'fedefarma-local', uso_ocr: false, uso_luna: false, luna_modelo: null,
  luna_campos: [], tokens_total: null, coste_luna: null, normalizacion_finalizada_at: '2026-10-03T21:05:00+00:00',
  factura_provenance: PROV_H3A_M48, updated_at: '2026-10-03T21:05:00+00:00',
};
const DOCUMENTO_M48 = {
  documento_id: M48_SERVICIO.documento_id, farmacia: 'PIO', archivo_nombre: M48_SERVICIO.archivo_nombre, archivo_hash: 'f9'.repeat(32),
  fecha_importacion: '2026-10-03T21:00:00+00:00', estado_lectura: 'NORMALIZADA', estado_persistencia: 'COMPLETA',
  intentos_fallo_normalizacion: 0, ultima_clase_fallo: null, ultimo_error_codigo: null, proximo_reintento_at: null, numero_paginas: 1,
  cantidad_documentos_detectados: 1, facturas: 1, incidencias_documento_abiertas: 0,
};
const VENCIMIENTO_M48 = {
  vencimiento_id: M48_SERVICIO.vencimiento_id, factura_id: F09_SERVICIO, farmacia: 'PIO', numero_factura: M48_SERVICIO.numero_factura,
  tipo_documento: 'FACTURA', proveedor: 'FEDEFARMA', orden: 1, fecha_vencimiento: M48_SERVICIO.fecha_vencimiento, importe: M48_SERVICIO.importe,
  importe_conocido: true, literal: 'Vto: 28/12/2026  42,35', importe_factura: M48_SERVICIO.importe, vencimientos_factura: 1,
  estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA',
  estado_pago: 'SIN_PAGAR', provenance: PROV_H3A_M48,
};

const detalle = [...h3a('factura_detalle'), FACTURA_M48].map((r) => conCifDocumental({
  ...r,
  tipo_documento: columnaTipo(tipoDocumental(r)),
  tipo_documento_documental: tipoDocumental(r),
  proveedor_cif: Object.hasOwn(CIF_H4B, r.proveedor_id) ? CIF_H4B[r.proveedor_id] : r.proveedor_cif,
  ...(AJUSTES_FACTURA_H4B[r.factura_id] ?? {}),
}));
const lineasH3a = h3a('conciliacion_lineas').filter((l) => l.es_actual);
const incidenciasH3a = [...h3a('incidencias'), ...INCIDENCIAS_H4B, ...INCIDENCIAS_H4D];
const historialH3a = h3a('historial');
const vencimientosH3a = h3a('vencimientos');
const proveedoresH3a = h3a('proveedores_estado');

const abiertasDe = (id) => incidenciasH3a.filter((i) => i.factura_id === id && i.estado === 'ABIERTA');
const filaFactura = (r) => ({
  ...sinFarmacia(r),
  incidencias_abiertas: abiertasDe(r.factura_id).length,
  incidencias_bloqueantes: abiertasDe(r.factura_id).filter((i) => i.bloqueante).length,
});

const proveedorDeDocumento = new Map(detalle.map((r) => [r.documento_id, [r.proveedor_id, r.proveedor]]));
proveedorDeDocumento.set(D(8), [P(5), 'LABORATORIO DEMO (FICTICIO)']);
const nombreProveedor = new Map([...proveedoresH3a, PROVEEDOR_BEIERSDORF].map((p) => [p.id, p.nombre]));

const documentos = [
  ...[...h3a('documentos_estado'), DOCUMENTO_M48].map((d) => {
    const [proveedor_id, proveedor] = proveedorDeDocumento.get(d.documento_id) ?? [null, null];
    // CIF (columna o datos_extraidos), id R9 y literal de la primera factura del PDF que los tenga (como la consulta `documentos`).
    const fs = detalle.filter((f) => f.documento_id === d.documento_id).sort((a, b) => a.pagina_inicio - b.pagina_inicio);
    const proveedor_cif = fs.map((f) => cifFactura(f.proveedor_cif, f.proveedor_nif_documental)).find((c) => c !== null) ?? null;
    const id_proveedor_albaranes = fs.find((f) => idProveedorR9(f.id_proveedor_albaranes) !== null)?.id_proveedor_albaranes ?? null;
    const proveedor_literal = fs.find((f) => f.proveedor_literal)?.proveedor_literal ?? null;
    return { ...sinFarmacia(d), proveedor_id, proveedor, proveedor_cif, id_proveedor_albaranes, proveedor_literal };
  }),
  ...[...DOCUMENTOS_H3B, DOCUMENTO_REVISION].map((d) => ({
    ...d, proveedor: d.proveedor_id ? nombreProveedor.get(d.proveedor_id) : null, proveedor_cif: null,
    id_proveedor_albaranes: null, proveedor_literal: null,
  })),
].sort((a, b) => b.fecha_importacion.localeCompare(a.fecha_importacion) || a.documento_id.localeCompare(b.documento_id));

const facturas = detalle.map(filaFactura)
  .sort((a, b) => (b.fecha_factura ?? '').localeCompare(a.fecha_factura ?? '') || a.factura_id.localeCompare(b.factura_id));
const facturaDe = new Map(detalle.map((r) => [r.factura_id, r]));
/**
 * H6-3 (todo ficticio): fechas anteriores al 02/11/2026 (generado_at) para no cambiar el «próximo vencimiento» de
 * Facturas ni los próximos de Inicio.
 *  - V11: F04 (CF-2026-55811, FACTURA → CARGO) con un vencimiento negativo «a cuenta» (−25,00 €, 31/10): cargo negativo.
 *  - V12: F07 (CF-AB-2026-0912, ABONO) con un segundo vencimiento ya vencido (−20,00 €, 29/10): abono vencido.
 * vencimientos_factura se recalcula (F04: 4; F07: 2).
 */
const copiaH3a = (n, cambios) => ({ ...vencimientosH3a.find((v) => v.vencimiento_id === `90000000-0000-4000-8000-0000000000${n}`), ...cambios });
export const VENCIMIENTOS_H6_3 = [
  copiaH3a('04', { vencimiento_id: '90000000-0000-4000-8000-000000000011', orden: 4, fecha_vencimiento: '2026-10-31', importe: -25,
    literal: '31/10/2026  -25,00 A CUENTA' }),
  copiaH3a('09', { vencimiento_id: '90000000-0000-4000-8000-000000000012', orden: 2, fecha_vencimiento: '2026-10-29', importe: -20,
    literal: 'VTO. 29/10/2026  -20,00' }),
];
/**
 * H6-REAL (todo ficticio): F06 (FEDEFARMA, sin CIF) con un segundo vencimiento CON importe (96,80 €, 19/12/2026), para
 * marcar un vencimiento sin CIF (el primero, V08, no tiene importe y no se puede marcar). Sentido no documentado (el de
 * su factura): no suma en ningún total. Después del 02/11/2026 y del primero de F06: no cambia el «próximo vencimiento»
 * de Facturas ni los próximos de Inicio. vencimientos_factura de F06: 2.
 */
export const VENCIMIENTOS_H6_REAL = [
  copiaH3a('08', { vencimiento_id: '90000000-0000-4000-8000-000000000013', orden: 2, fecha_vencimiento: '2026-12-19', importe: 96.8,
    literal: 'VTO. 19/12/2026  96,80' }),
];
const vencimientosBase = [...vencimientosH3a, ...VENCIMIENTOS_H6_3, ...VENCIMIENTOS_H6_REAL, VENCIMIENTO_M48];
const vencimientos = vencimientosBase.map(({ farmacia, importe_conocido, estado_pago, provenance, ...r }) => ({ // eslint-disable-line no-unused-vars
  ...r,
  vencimientos_factura: vencimientosBase.filter((x) => x.factura_id === r.factura_id).length,
  tipo_documento: facturaDe.get(r.factura_id).tipo_documento,
  tipo_documento_documental: facturaDe.get(r.factura_id).tipo_documento_documental,
  // H6: CIF (columna y datos_extraidos) y literal de la factura, como la consulta `vencimientos` del contrato.
  proveedor_cif: facturaDe.get(r.factura_id).proveedor_cif,
  proveedor_nif_documental: facturaDe.get(r.factura_id).proveedor_nif_documental,
  proveedor_literal: facturaDe.get(r.factura_id).proveedor_literal,
}));
// ---------------------------------------------------------------------------
// H7-REAL-13: variante aparte (dto/h7_real13.json), sin tocar el juego base (sus recuentos no cambian). Todo ficticio
// salvo los números de factura y CIF que da el ticket.
//  - F10 «Interhogar»: copia de F05 (HEFAME) con el nombre del PDF «HEFAME» y CIF B30462451 (datos_extraidos): se
//    muestra «ARTICULOS DE CONSUMO INTERHOGAR», nunca HEFAME; un vencimiento futuro (21/12/2026, 18,90 €).
//  - F11 COFARES 5460017198: copia de F04 sin CIF, columna tipo_documento FACTURA y tipo documental vacío. El sentido
//    sigue la regla general («sentido no documentado», no suma; nunca la columna: corrección S7). La excepción de
//    presentación solo muestra el CIF A80904576 «derivado, no impreso» y la etiqueta gris «Tipo no impreso…» en vez del
//    aviso naranja; un vencimiento futuro (22/12/2026, 250,00 €).
// ---------------------------------------------------------------------------
export const F10_INTERHOGAR = 'f0000000-0000-4000-8000-000000000010';
export const F11_COFARES_EXCEPCION = 'f0000000-0000-4000-8000-000000000011';
export const H7_REAL13 = {
  interhogar: { factura_id: F10_INTERHOGAR, numero_factura: '1132029554', cif: 'B30462451', literal: 'HEFAME', importe: 18.9,
    vencimiento_id: '90000000-0000-4000-8000-000000000015', fecha_vencimiento: '2026-12-21', documento_id: D(16) },
  cofares: { factura_id: F11_COFARES_EXCEPCION, numero_factura: '5460017198', importe: 250,
    vencimiento_id: '90000000-0000-4000-8000-000000000016', fecha_vencimiento: '2026-12-22', documento_id: D(17) },
};
const filaH7R13 = (base, x, cambios) => ({
  ...facturaDe.get(base), factura_id: x.factura_id, documento_id: x.documento_id, numero_factura: x.numero_factura,
  archivo_nombre: `H7R13_${x.numero_factura}.pdf`, archivo_ruta: `PIO/2026-11/H7R13_${x.numero_factura}.pdf`,
  importe_total: x.importe, base_imponible_total: null, iva_total: null, recargo_equivalencia_total: null, cuadre_fiscal_correcto: null,
  diferencia_cuadre: null, conciliacion_id: null, factura_provenance: { ficticio: true, fuente: 'FIXTURE_H7_REAL13' }, ...cambios,
});
const FACTURAS_H7R13 = [
  filaH7R13('f0000000-0000-4000-8000-000000000005', H7_REAL13.interhogar, { proveedor_literal: H7_REAL13.interhogar.literal, proveedor_cif: null,
    proveedor_nif_documental: H7_REAL13.interhogar.cif, tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA' }),
  filaH7R13('f0000000-0000-4000-8000-000000000004', H7_REAL13.cofares, { proveedor_cif: null, proveedor_nif_documental: null,
    tipo_documento: 'FACTURA', tipo_documento_documental: null }),
];
const vencimientoH7R13 = (f, x, literal) => ({
  vencimiento_id: x.vencimiento_id, factura_id: f.factura_id, numero_factura: f.numero_factura, proveedor: f.proveedor, orden: 1,
  fecha_vencimiento: x.fecha_vencimiento, importe: x.importe, literal, importe_factura: x.importe, vencimientos_factura: 1,
  estado_normalizacion: f.estado_normalizacion, estado_conciliacion_cf: f.estado_conciliacion_cf, estado_revision: f.estado_revision,
  tipo_documento: f.tipo_documento, tipo_documento_documental: f.tipo_documento_documental, proveedor_cif: f.proveedor_cif,
  proveedor_nif_documental: f.proveedor_nif_documental, proveedor_literal: f.proveedor_literal,
});
const VENCIMIENTOS_H7R13 = [
  vencimientoH7R13(FACTURAS_H7R13[0], H7_REAL13.interhogar, 'Vto: 21/12/2026  18,90'),
  vencimientoH7R13(FACTURAS_H7R13[1], H7_REAL13.cofares, 'VTO. 22/12/2026  250,00'),
];
/** Variante H7-REAL-13: juego base + F10 y F11 (Facturas, Vencimientos y sus detalles). Solo para pruebas y e2e. */
export function generarH7Real13() {
  const c = { ...comunes, facturas: [...comunes.facturas, ...FACTURAS_H7R13.map(filaFactura)], vencimientos: [...comunes.vencimientos, ...VENCIMIENTOS_H7R13] };
  return {
    facturas: construir.facturas(c, GENERADO_AT),
    vencimientos: construir.vencimientos(conAbonos(c), GENERADO_AT, NO_DESPLEGADO),
    detalles: Object.fromEntries(FACTURAS_H7R13.map((r) => [r.factura_id, construir.facturaDetalle(filasDetalle(r, VENCIMIENTOS_H7R13), GENERADO_AT)])),
  };
}

// ---------------------------------------------------------------------------
// H7-LAB-2: variante aparte (dto/h7_lab2.json), sin tocar el juego base (sus recuentos no cambian). Todo ficticio.
//  - F12 «LABORATORIO DEMO (FICTICIO)»: copia de F06 (sin conciliación) en PENDIENTE_REGLA_CONCILIACION (migración 52:
//    laboratorio sin regla de conciliación todavía), requiere_conciliacion_albaranes = true, FACTURA (CARGO), 1.234,56 €;
//    un vencimiento futuro (23/12/2026). Fuera de la bandeja, de los pendientes y del denominador de las coberturas;
//    visible en Facturas, en su detalle y en Vencimientos.
// ---------------------------------------------------------------------------
export const F12_SIN_REGLA = 'f0000000-0000-4000-8000-000000000012';
export const H7_LAB2 = { factura_id: F12_SIN_REGLA, numero_factura: 'LAB-26/0042', importe: 1234.56, fecha_factura: '2026-10-01',
  proveedor: 'LABORATORIO DEMO (FICTICIO)', vencimiento_id: '90000000-0000-4000-8000-000000000017', fecha_vencimiento: '2026-12-23',
  documento_id: D(18) };
const FACTURA_H7_LAB2 = {
  ...facturaDe.get('f0000000-0000-4000-8000-000000000006'), factura_id: F12_SIN_REGLA, documento_id: H7_LAB2.documento_id,
  numero_factura: H7_LAB2.numero_factura, fecha_factura: H7_LAB2.fecha_factura,
  archivo_nombre: `H7LAB2_${H7_LAB2.numero_factura.replace('/', '-')}.pdf`, archivo_ruta: `PIO/2026-10/H7LAB2_${H7_LAB2.numero_factura.replace('/', '-')}.pdf`,
  proveedor_id: P(5), proveedor_codigo: 'LABDEMO', proveedor: H7_LAB2.proveedor, proveedor_literal: H7_LAB2.proveedor,
  proveedor_cif: null, proveedor_nif_documental: null, id_proveedor_albaranes: null,
  importe_total: H7_LAB2.importe, base_imponible_total: null, iva_total: null, recargo_equivalencia_total: null, cuadre_fiscal_correcto: null,
  diferencia_cuadre: null, tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA',
  estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'PENDIENTE_REGLA_CONCILIACION', estado_revision: 'NO_REQUERIDA',
  requiere_conciliacion_albaranes: true, conciliacion_id: null, factura_provenance: { ficticio: true, fuente: 'FIXTURE_H7_LAB2' },
};
const VENCIMIENTO_H7_LAB2 = {
  vencimiento_id: H7_LAB2.vencimiento_id, factura_id: F12_SIN_REGLA, numero_factura: H7_LAB2.numero_factura, proveedor: H7_LAB2.proveedor,
  orden: 1, fecha_vencimiento: H7_LAB2.fecha_vencimiento, importe: H7_LAB2.importe, literal: 'Vto: 23/12/2026  1.234,56',
  importe_factura: H7_LAB2.importe, vencimientos_factura: 1, estado_normalizacion: 'NORMALIZADA',
  estado_conciliacion_cf: 'PENDIENTE_REGLA_CONCILIACION', estado_revision: 'NO_REQUERIDA', tipo_documento: 'FACTURA',
  tipo_documento_documental: 'FACTURA', proveedor_cif: null, proveedor_nif_documental: null, proveedor_literal: H7_LAB2.proveedor,
};
/** Variante H7-LAB-2: juego base + F12 (Inicio, Facturas, Conciliación, Vencimientos y su detalle). Solo para pruebas y e2e. */
export function generarH7Lab2() {
  const c = { ...comunes, facturas: [...comunes.facturas, filaFactura(FACTURA_H7_LAB2)], vencimientos: [...comunes.vencimientos, VENCIMIENTO_H7_LAB2] };
  return {
    inicio: construir.inicio(conAbonos(c), GENERADO_AT),
    facturas: construir.facturas(c, GENERADO_AT),
    conciliacion: construir.conciliacionBandeja(c, GENERADO_AT),
    vencimientos: construir.vencimientos(conAbonos(c), GENERADO_AT, NO_DESPLEGADO),
    detalles: { [F12_SIN_REGLA]: construir.facturaDetalle(filasDetalle(FACTURA_H7_LAB2, [VENCIMIENTO_H7_LAB2]), GENERADO_AT) },
  };
}

// ---------------------------------------------------------------------------
// H7-S4: variante aparte (dto/h7_s4.json), sin tocar el juego base. Todo ficticio (ni números ni importes reales).
//  - F13 «FEDEFARMA (FICTICIO)», CIF F08173395, marca de servicio S4 (servicio_s4 = la columna de SQL_SERVICIO_S4):
//    liquidación de intereses de capital social, ABONO de −98,76 € con vencimiento ya pasado (05/07/2026). No pasa por
//    el banco: «No pasa por banco» (gris), fuera de los totales, de los avisos y del cashflow.
//  - F14 «OTRO PROVEEDOR S4 (FICTICIO)»: la misma marca S4 con otro CIF: factura normal (CARGO 50,00 €, 04/12/2026).
// ---------------------------------------------------------------------------
export const F13_S4 = 'f0000000-0000-4000-8000-000000000013';
export const F14_S4_OTRO_CIF = 'f0000000-0000-4000-8000-000000000014';
export const H7_S4 = {
  s4: { factura_id: F13_S4, numero_factura: 'CF26-S4-0001', importe: -98.76, fecha_factura: '2026-06-30', proveedor: 'FEDEFARMA (FICTICIO)',
    cif: 'F08173395', vencimiento_id: '90000000-0000-4000-8000-000000000018', fecha_vencimiento: '2026-07-05', documento_id: D(19), tipo: 'ABONO' },
  otro: { factura_id: F14_S4_OTRO_CIF, numero_factura: 'OT-S4-0002', importe: 50, fecha_factura: '2026-11-04', proveedor: 'OTRO PROVEEDOR S4 (FICTICIO)',
    cif: 'B00000013', vencimiento_id: '90000000-0000-4000-8000-000000000019', fecha_vencimiento: '2026-12-04', documento_id: D(20), tipo: 'FACTURA' },
};
const facturaH7S4 = (x) => ({
  ...facturaDe.get('f0000000-0000-4000-8000-000000000006'), factura_id: x.factura_id, documento_id: x.documento_id,
  numero_factura: x.numero_factura, fecha_factura: x.fecha_factura,
  archivo_nombre: `H7S4_${x.numero_factura}.pdf`, archivo_ruta: `PIO/2026-11/H7S4_${x.numero_factura}.pdf`,
  proveedor_id: null, proveedor_codigo: null, proveedor: x.proveedor, proveedor_literal: x.proveedor,
  proveedor_cif: x.cif, proveedor_nif_documental: x.cif, id_proveedor_albaranes: null,
  importe_total: x.importe, base_imponible_total: null, iva_total: null, recargo_equivalencia_total: null, cuadre_fiscal_correcto: null,
  diferencia_cuadre: null, tipo_documento: x.tipo, tipo_documento_documental: x.tipo,
  estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA',
  requiere_conciliacion_albaranes: false, conciliacion_id: null, factura_provenance: { ficticio: true, fuente: 'FIXTURE_H7_S4' },
});
const vencimientoH7S4 = (x) => ({
  vencimiento_id: x.vencimiento_id, factura_id: x.factura_id, numero_factura: x.numero_factura, proveedor: x.proveedor,
  orden: 1, fecha_vencimiento: x.fecha_vencimiento, importe: x.importe, literal: `Vto: ${x.fecha_vencimiento}  ${x.importe}`,
  importe_factura: x.importe, vencimientos_factura: 1, estado_normalizacion: 'NORMALIZADA',
  estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA', tipo_documento: x.tipo,
  tipo_documento_documental: x.tipo, proveedor_cif: x.cif, proveedor_nif_documental: x.cif, proveedor_literal: x.proveedor,
  fecha_factura: x.fecha_factura,
  // La columna servicio_s4 de la consulta (SQL_SERVICIO_S4): las dos llevan la marca S4.
  servicio_s4: true,
});
const H7S4 = [H7_S4.s4, H7_S4.otro];
/** Variante H7-S4: juego base + F13 (S4 de Fedefarma) y F14 (S4 con otro CIF): Facturas y Vencimientos. Solo pruebas y e2e. */
export function generarH7S4() {
  const c = { ...comunes, facturas: [...comunes.facturas, ...H7S4.map((x) => filaFactura(facturaH7S4(x)))], vencimientos: [...comunes.vencimientos, ...H7S4.map(vencimientoH7S4)] };
  return {
    facturas: construir.facturas(c, GENERADO_AT),
    vencimientos: construir.vencimientos(conAbonos(c), GENERADO_AT, NO_DESPLEGADO),
  };
}

// ---------------------------------------------------------------------------
// M56B: fuente de Vencimientos = cf_vencimientos_con_abonos (+ cf_abonos_aplicacion(), cf_abonos_aplicacion_pendiente y
// cf_abonos_avisos). En el juego base y en las demás variantes: las filas de siempre con origen VENCIMIENTO y las tres
// consultas de abonos vacías (los DTO no cambian).
// ---------------------------------------------------------------------------
const filaConAbonos = (v) => ({ ...v, origen: 'VENCIMIENTO', estado_aplicacion: null, facturas_destino: null });
function conAbonos(c, a = {}) {
  return {
    ...c,
    vencimientos_con_abonos: [...c.vencimientos.map(filaConAbonos), ...(a.aplicados ?? [])],
    abonos_aplicacion: a.motor ?? [], abonos_pendientes: a.pendientes ?? [], abonos_avisos: a.avisos ?? [],
  };
}

// ---------------------------------------------------------------------------
// M56B: variante aparte (dto/m56_abonos.json), sin tocar el juego base. Todo ficticio (ni números ni importes reales).
//  - Cargo del 10/12/2026: DF1 300,00 + DF2 200,00; abono A1 −120,00 CALCULADA (neto del motor 380,00).
//  - Cargo del 20/12/2026: DF3 100,00; abono A2 −150,00 NETO_NEGATIVO (neto −50,00): cargo y abono fuera de los totales
//    y del cashflow, aviso naranja. A3 −40,00 REVISION (el cargo ya está cerrado): no resta.
//  - A4 −25,00 SIN_FACTURA_PENDIENTE (sin cargo): no resta, gris.
//  - Avisos: uno visible (A1 pasa del cargo del 20/12 al del 10/12) y uno caducado (cargos de octubre).
// ---------------------------------------------------------------------------
const FM = (n) => `f0000000-0000-4000-8000-0000000000${n}`;
export const M56 = {
  cif: 'A08283624', proveedor: 'DERMOFARM (FICTICIO)',
  cargos: [
    { factura_id: FM(15), numero_factura: 'DF-FIC-0001', importe: 300, fecha_factura: '2026-10-10', fecha_vencimiento: '2026-12-10', vencimiento_id: '90000000-0000-4000-8000-000000000020', documento_id: D(21) },
    { factura_id: FM(16), numero_factura: 'DF-FIC-0002', importe: 200, fecha_factura: '2026-10-10', fecha_vencimiento: '2026-12-10', vencimiento_id: '90000000-0000-4000-8000-000000000021', documento_id: D(22) },
    { factura_id: FM(17), numero_factura: 'DF-FIC-0003', importe: 100, fecha_factura: '2026-10-20', fecha_vencimiento: '2026-12-20', vencimiento_id: '90000000-0000-4000-8000-000000000022', documento_id: D(23) },
  ],
  abonos: [
    { factura_id: FM(18), numero_factura: 'DF-FIC-AB01', importe: -120, fecha_factura: '2026-12-01', estado: 'CALCULADA', fecha_aplicacion: '2026-12-10', destino: [0, 1], neto: 380, documento_id: D(24) },
    { factura_id: FM(19), numero_factura: 'DF-FIC-AB02', importe: -150, fecha_factura: '2026-12-15', estado: 'NETO_NEGATIVO', fecha_aplicacion: '2026-12-20', destino: [2], neto: -50, documento_id: D(25) },
    { factura_id: FM(20), numero_factura: 'DF-FIC-AB03', importe: -40, fecha_factura: '2026-12-16', estado: 'REVISION', fecha_aplicacion: '2026-12-20', destino: [2], neto: null, documento_id: D(26) },
    { factura_id: FM(21), numero_factura: 'DF-FIC-AB04', importe: -25, fecha_factura: '2026-12-22', estado: 'SIN_FACTURA_PENDIENTE', fecha_aplicacion: null, destino: [], neto: null, documento_id: D(27) },
  ],
};
const destinoM56 = (ix) => ix.map((i) => ({ factura_id: M56.cargos[i].factura_id, numero: M56.cargos[i].numero_factura }));
const facturaM56 = (x, tipo) => ({
  ...facturaDe.get('f0000000-0000-4000-8000-000000000006'), factura_id: x.factura_id, documento_id: x.documento_id,
  numero_factura: x.numero_factura, fecha_factura: x.fecha_factura,
  archivo_nombre: `M56_${x.numero_factura}.pdf`, archivo_ruta: `PIO/2026-12/M56_${x.numero_factura}.pdf`,
  proveedor_id: null, proveedor_codigo: null, proveedor: M56.proveedor, proveedor_literal: M56.proveedor,
  proveedor_cif: M56.cif, proveedor_nif_documental: M56.cif, id_proveedor_albaranes: null,
  importe_total: x.importe, base_imponible_total: null, iva_total: null, recargo_equivalencia_total: null, cuadre_fiscal_correcto: null,
  diferencia_cuadre: null, tipo_documento: tipo, tipo_documento_documental: tipo,
  estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA',
  requiere_conciliacion_albaranes: false, conciliacion_id: null, factura_provenance: { ficticio: true, fuente: 'FIXTURE_M56' },
});
const filaVencM56 = (x, tipo, cambios) => ({
  factura_id: x.factura_id, numero_factura: x.numero_factura, proveedor: M56.proveedor,
  importe_factura: x.importe, estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION',
  estado_revision: 'NO_REQUERIDA', tipo_documento: tipo, tipo_documento_documental: tipo, proveedor_cif: M56.cif,
  proveedor_nif_documental: M56.cif, proveedor_literal: M56.proveedor, fecha_factura: x.fecha_factura, ...cambios,
});
const VENC_M56 = M56.cargos.map((x) => filaVencM56(x, 'FACTURA', { vencimiento_id: x.vencimiento_id, orden: 1,
  fecha_vencimiento: x.fecha_vencimiento, importe: x.importe, literal: `Vto: ${x.fecha_vencimiento}  ${x.importe}`, vencimientos_factura: 1 }));
const restaM56 = (a) => ['CALCULADA', 'NETO_NEGATIVO', 'FIJADA'].includes(a.estado);
const APLICADOS_M56 = M56.abonos.filter(restaM56).map((a) => filaVencM56(a, 'ABONO', { vencimiento_id: null, orden: 1,
  fecha_vencimiento: a.fecha_aplicacion, importe: a.importe, literal: null, vencimientos_factura: 0,
  origen: 'APLICACION_ABONO', estado_aplicacion: a.estado, facturas_destino: destinoM56(a.destino) }));
const MOTOR_M56 = M56.abonos.map((a) => ({ abono_factura_id: a.factura_id, numero_abono: a.numero_factura, fecha_abono: a.fecha_factura,
  importe_abono: a.importe, fecha_aplicacion: a.fecha_aplicacion, facturas_destino: destinoM56(a.destino), neto_cargo: a.neto, estado: a.estado }));
const PENDIENTES_M56 = MOTOR_M56.filter((a) => !restaM56(a)).map(({ neto_cargo, ...p }) => p); // eslint-disable-line no-unused-vars
const situacionM56 = (estado, fecha, destino) => ({ estado, fecha_aplicacion: fecha, facturas_destino: destinoM56(destino) });
export const AVISOS_M56 = [
  { historial_id: 9001, abono_factura_id: M56.abonos[0].factura_id, created_at: '2026-10-20T09:00:00+00:00',
    estado_anterior: situacionM56('CALCULADA', '2026-10-20', [1]), estado_nuevo: situacionM56('CALCULADA', '2026-10-25', [0]),
    mensaje: 'abono DF-FIC-AB01 reasignado de DF-FIC-0002 (2026-10-20, CALCULADA) a DF-FIC-0001 (2026-10-25, CALCULADA)' },
  { historial_id: 9002, abono_factura_id: M56.abonos[0].factura_id, created_at: '2026-11-01T09:00:00+00:00',
    estado_anterior: situacionM56('CALCULADA', '2026-12-20', [2]), estado_nuevo: situacionM56('CALCULADA', '2026-12-10', [0, 1]),
    mensaje: 'abono DF-FIC-AB01 reasignado de DF-FIC-0003 (2026-12-20, CALCULADA) a DF-FIC-0001 + DF-FIC-0002 (2026-12-10, CALCULADA)' },
];
/** Variante M56B: juego base + 3 cargos y 4 abonos de Dermofarm ficticios (Inicio y Vencimientos). Solo pruebas y e2e. */
export function generarM56() {
  const c = { ...comunes, facturas: [...comunes.facturas, ...M56.cargos.map((x) => filaFactura(facturaM56(x, 'FACTURA'))),
    ...M56.abonos.map((x) => filaFactura(facturaM56(x, 'ABONO')))], vencimientos: [...comunes.vencimientos, ...VENC_M56] };
  const a = { aplicados: APLICADOS_M56, motor: MOTOR_M56, pendientes: PENDIENTES_M56, avisos: AVISOS_M56 };
  return {
    inicio: construir.inicio(conAbonos(c, a), GENERADO_AT),
    vencimientos: construir.vencimientos(conAbonos(c, a), GENERADO_AT, NO_DESPLEGADO),
  };
}

// ---------------------------------------------------------------------------
// M55-web: banco F2 (migración 55; contrato de VERDE docs/web/CONTRATO_BANCO_55.md, commit 284ad08). En el juego base y
// en las demás variantes, las vistas cf_banco_* aún no existen («sin datos del banco todavía»), como en producción hasta
// el despliegue del 04/01. Variante aparte (dto/m55_banco.json), todo ficticio: cada estado_banco con su motivo, los tres
// avisos de marca manual (y marcas sin aviso: FUERA_DEL_BANCO, NETO_NEGATIVO, sin fila), recibos de paso 1, 2, NETO y
// BRUTO_SIN_ABONO, un abono FIJADA con su cargo pagado según banco (y su aviso CALCULADA → FIJADA, que no sale), un abono
// no descontado que pasa al cargo siguiente, un vencimiento que ya no existe, la bandeja con cada tipo (también uno de
// abril: no se oculta por antigüedad), cada motivo sin casar, y las variantes «no desplegado» y «vistas vacías».
// ---------------------------------------------------------------------------
export const NO_DESPLEGADO = CONSULTAS_BANCO_F2;
const V55 = (n) => `90000000-0000-4000-8000-0000000000${n}`;
export const M55 = {
  cif: 'B00000055', proveedor: 'BANCO DEMO (FICTICIO)', hoy: '2026-11-16', extracto: ['2025-12-30', '2026-11-13'],
  // estado_banco por vencimiento (cargo; orden 1). cargo [fecha, neto del recibo] y cas (casación) solo en los PAGADO_*.
  // sinFila: el banco aún no lo ha visto (sin fila en cf_banco_pagos_vencimiento).
  cargos: [
    { k: 'V1', factura_id: FM(22), numero_factura: 'BD-FIC-0001', importe: 110, fecha: '2026-11-02', estado: 'PAGADO_BANCO', cargo: ['2026-11-02', 200], cas: 5501, paso: '2' },
    { k: 'V2', factura_id: FM(23), numero_factura: 'BD-FIC-0002', importe: 120, fecha: '2026-11-03', estado: 'PAGADO_BANCO', cargo: ['2026-11-04', 120], cas: 5502, paso: '1', marca: '2026-11-03' },
    { k: 'V3', factura_id: FM(24), numero_factura: 'BD-FIC-0003', importe: 135, fecha: '2026-11-06', estado: 'PAGADO_BANCO_A_REVISAR', motivo: 'FECHA_O_IMPORTE_CAMBIADO', cargo: ['2026-11-09', 130], copiado: ['2026-11-06', 130], cas: 5503, paso: '1', marca: '2026-11-09' },
    { k: 'V4', factura_id: FM(25), numero_factura: 'BD-FIC-0004', importe: 140, fecha: '2026-12-05', estado: 'PENDIENTE' },
    { k: 'V5', factura_id: FM(26), numero_factura: 'BD-FIC-0005', importe: 150, fecha: '2026-11-07', estado: 'VENCIDO_SIN_CARGO', marca: '2026-11-07' },
    { k: 'V6', factura_id: FM(27), numero_factura: 'BD-FIC-0006', importe: 160, fecha: '2026-11-08', estado: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: ['9101'], marca: '2026-11-08' }, // 58e0fbd: 1 basta
    { k: 'V7', factura_id: FM(28), numero_factura: 'BD-FIC-0007', importe: 170, fecha: '2026-11-09', estado: 'REVISAR_TRANSFERENCIA', motivo: 'POSIBLE_TRANSFERENCIA', fecha_movimiento: '2026-11-10' },
    { k: 'V8', factura_id: FM(29), numero_factura: 'BD-FIC-0008', importe: 180, fecha: '2026-11-10', estado: 'FUERA_DEL_BANCO', motivo: 'S4_CAPITAL_SOCIAL', marca: '2026-11-10' },
    { k: 'V9', factura_id: FM(30), numero_factura: 'BD-FIC-0009', importe: 190, fecha: '2026-12-28', estado: 'FUERA_DEL_EXTRACTO' },
    // Cargo con abono FIJADA (paso NETO: 400 − 100 = 300, pagado según banco); cargo con abono NETO_NEGATIVO (neto −30).
    { k: 'C10', factura_id: FM(31), numero_factura: 'BD-FIC-0010', importe: 400, fecha: '2026-11-11', estado: 'PAGADO_BANCO', cargo: ['2026-11-11', 300], cas: 5510, paso: 'NETO' },
    { k: 'C11', factura_id: FM(32), numero_factura: 'BD-FIC-0011', importe: 50, fecha: '2026-11-12', estado: 'NETO_NEGATIVO', motivo: 'NETO_NEGATIVO_REVISAR', marca: '2026-11-12' },
    // El banco cobró la factura entera; el abono AB12 no se descontó: sigue CALCULADA y pasa al cargo siguiente (V4).
    { k: 'V12', factura_id: FM(35), numero_factura: 'BD-FIC-0012', importe: 200, fecha: '2026-11-13', estado: 'PAGADO_BANCO', motivo: 'ABONO_NO_DESCONTADO', cargo: ['2026-11-13', 200], cas: 5512, paso: 'BRUTO_SIN_ABONO' },
    { k: 'V13', factura_id: FM(37), numero_factura: 'BD-FIC-0013', importe: 75, fecha: '2026-11-05', sinFila: true, marca: '2026-11-05' },
    // Mismo recibo que V1 (paso 2: suma del mismo proveedor y día, 110 + 90 = 200).
    { k: 'V14', factura_id: FM(39), numero_factura: 'BD-FIC-0014', importe: 90, fecha: '2026-11-02', estado: 'PAGADO_BANCO', cargo: ['2026-11-02', 200], cas: 5501, paso: '2' },
  ],
  abonos: [
    { factura_id: FM(33), numero_factura: 'BD-FIC-AB10', importe: -100, fecha_factura: '2026-11-01', estado: 'FIJADA', cargo: 'C10', neto: 300 },
    { factura_id: FM(34), numero_factura: 'BD-FIC-AB11', importe: -80, fecha_factura: '2026-11-05', estado: 'NETO_NEGATIVO', cargo: 'C11', neto: -30 },
    { factura_id: FM(36), numero_factura: 'BD-FIC-AB12', importe: -45, fecha_factura: '2026-11-01', estado: 'CALCULADA', cargo: 'V4', neto: 95 },
  ],
  // Casado en firme, pero el vencimiento ya no está en facturas_vencimientos (sin fila en la lista).
  yaNoExiste: { factura_id: FM(38), cargo: ['2026-11-03', 60], copiado: ['2026-11-02', 60], cas: 5520 },
};
const cargoM55 = (k) => M55.cargos.find((x) => x.k === k);
const facturaM55 = (x, tipo, i) => ({
  ...facturaM56({ ...x, fecha_factura: x.fecha_factura ?? '2026-10-01', documento_id: D(28 + i) }, tipo),
  archivo_nombre: `M55_${x.numero_factura}.pdf`, archivo_ruta: `PIO/2026-11/M55_${x.numero_factura}.pdf`,
  proveedor: M55.proveedor, proveedor_literal: M55.proveedor, proveedor_cif: M55.cif, proveedor_nif_documental: M55.cif,
  factura_provenance: { ficticio: true, fuente: 'FIXTURE_M55' },
});
const filaVencM55 = (x, tipo, cambios) => ({
  ...filaVencM56({ ...x, fecha_factura: x.fecha_factura ?? '2026-10-01' }, tipo, cambios),
  proveedor: M55.proveedor, proveedor_cif: M55.cif, proveedor_nif_documental: M55.cif, proveedor_literal: M55.proveedor,
});
const VENC_M55 = M55.cargos.map((x, i) => filaVencM55(x, 'FACTURA', { vencimiento_id: V55(23 + i), orden: 1,
  fecha_vencimiento: x.fecha, importe: x.importe, literal: `Vto: ${x.fecha}  ${x.importe}`, vencimientos_factura: 1 }));
const destinoM55 = (k) => [{ factura_id: cargoM55(k).factura_id, numero: cargoM55(k).numero_factura }];
const APLICADOS_M55 = M55.abonos.map((a) => filaVencM55(a, 'ABONO', { vencimiento_id: null, orden: 1,
  fecha_vencimiento: cargoM55(a.cargo).fecha, importe: a.importe, literal: null, vencimientos_factura: 0,
  origen: 'APLICACION_ABONO', estado_aplicacion: a.estado, facturas_destino: destinoM55(a.cargo) }));
const MOTOR_M55 = M55.abonos.map((a) => ({ abono_factura_id: a.factura_id, numero_abono: a.numero_factura, fecha_abono: a.fecha_factura,
  importe_abono: a.importe, fecha_aplicacion: cargoM55(a.cargo).fecha, facturas_destino: destinoM55(a.cargo), neto_cargo: a.neto, estado: a.estado }));
/** Fila de cf_banco_pagos_vencimiento (contrato §1; las columnas que lee la web, más las demás del contrato). */
const filaBanco = (x) => ({
  factura_id: x.factura_id, vencimiento_orden: 1, cuenta: 'PIO',
  fecha_vencimiento: x.fecha ?? null, importe: x.importe ?? null, estado_banco: x.estado, motivo: x.motivo ?? null,
  fecha_cargo: x.cargo?.[0] ?? null, importe_cargado: x.cargo?.[1] ?? null, movimiento_id: x.cas ? String(x.cas + 1000) : null,
  movimiento_fecha: x.cargo?.[0] ?? null, movimiento_fecha_valor: x.cargo?.[0] ?? null, movimiento_importe: x.cargo ? -x.cargo[1] : null,
  casacion_id: x.cas ? String(x.cas) : null, paso: x.paso ?? null,
  fecha_copiada: x.copiado?.[0] ?? x.fecha ?? null, importe_copiado: x.copiado?.[1] ?? x.importe ?? null,
  candidatos: x.candidatos ?? [], fecha_movimiento: x.fecha_movimiento ?? null, ejecucion_id: '7',
});
const lineaV = (x) => ({ tipo: 'VENCIMIENTO', factura_id: x.factura_id, numero_factura: x.numero_factura ?? null, vencimiento_orden: 1,
  fecha_copiada: x.copiado?.[0] ?? x.fecha, importe_copiado: x.copiado?.[1] ?? x.importe });
const lineaA = (a) => ({ tipo: 'ABONO', factura_id: a.factura_id, numero_factura: a.numero_factura, vencimiento_orden: null,
  fecha_copiada: a.fecha_factura, importe_copiado: a.importe });
/** Fila de cf_banco_recibos (contrato §2): totales y recuentos tal cual (la web no los recalcula). */
const recibo = (cas, paso, venc, abonos = [], noDescontados = []) => {
  const x = venc[0];
  return {
    casacion_id: String(cas), cuenta: 'PIO', movimiento_id: String(cas + 1000), fecha_cargo: x.cargo[0], fecha_valor: x.cargo[0],
    movimiento_importe: -x.cargo[1], importe_cargado: x.cargo[1], paso, motivo: paso === 'BRUTO_SIN_ABONO' ? 'ABONO_NO_DESCONTADO' : null,
    total_vencimientos: venc.reduce((s, v) => s + (v.copiado?.[1] ?? v.importe), 0), total_abonos: abonos.reduce((s, a) => s + a.importe, 0),
    n_vencimientos: venc.length, n_abonos: abonos.length, lineas: [...venc.map(lineaV), ...abonos.map(lineaA)],
    abonos_no_descontados: noDescontados, ejecucion_id: '7', registrada_at: `${x.cargo[0]}T07:00:00+00:00`,
  };
};
/** Marcas manuales vigentes de la variante (semilla de pagos propia de m55_banco.json). */
const marcaM55 = (x, i) => ({
  marca_id: `70000000-0000-4000-8000-0000000000${55 + i}`, farmacia: 'PIO', factura_id: x.factura_id, vencimiento_orden: 1,
  fecha_vencimiento: x.fecha, importe: x.importe, fecha_pago: x.marca, forma: 'TRANSFERENCIA', origen: 'MANUAL', anulada: false,
  creada_at: `${x.marca}T10:00:00+00:00`, creada_por: 'Marc', anulada_at: null, anulada_por: null,
});
/** Fila de cf_banco_excepciones (contrato §5). v: vencimiento de la variante; f: factura (abono o vencimiento que ya no existe). */
const excepcion = (tipo, o) => {
  const fid = o.v ? cargoM55(o.v).factura_id : o.f ?? null;
  return { tipo, cuenta: 'PIO', fecha: o.fecha, importe: o.importe ?? null, factura_id: fid, vencimiento_orden: o.v || o.orden ? 1 : null,
    movimiento_id: o.mov ?? null, clase: o.clase ?? null, motivo: o.motivo ?? null, diferencia: o.diferencia ?? null, ejecucion_id: '7' };
};
export const EXCEPCIONES_M55 = [
  // De abril: sigue a la vista (no se oculta ningún tipo por antigüedad).
  excepcion('CARGO_SIN_VENCIMIENTO', { fecha: '2026-04-02', importe: -64.2, clase: 'COFARES', motivo: 'SIN_VENCIMIENTO', mov: '8001' }),
  excepcion('CARGO_SIN_VENCIMIENTO', { fecha: '2026-11-05', importe: -75.5, clase: 'COFARES', motivo: 'SIN_VENCIMIENTO', mov: '8002' }),
  excepcion('IMPORTE_NO_CUADRA', { fecha: '2026-11-13', importe: -212.5, clase: 'ALLIANCE', motivo: 'IMPORTE_NO_CUADRA', diferencia: 2.5, mov: '8003' }),
  // 58e0fbd: un ingreso del proveedor que casaría con un vencimiento negativo: no se casa (importe positivo).
  excepcion('INGRESO_CON_VENCIMIENTO_NEGATIVO', { fecha: '2026-11-12', importe: 45, clase: 'DERMOFARM', motivo: 'INGRESO_CON_VENCIMIENTO_NEGATIVO', mov: '8010' }),
  excepcion('AMBIGUO', { fecha: '2026-11-13', importe: -88, clase: 'HEFAME', motivo: 'VARIAS_SOLUCIONES', mov: '8004' }),
  excepcion('AMBIGUO', { fecha: '2026-11-08', importe: 160, v: 'V6', motivo: 'VARIAS_SOLUCIONES' }),
  excepcion('VENCIDO_SIN_CARGO', { fecha: '2026-11-07', importe: 150, v: 'V5' }),
  excepcion('REVISAR_TRANSFERENCIA', { fecha: '2026-11-09', importe: 170, v: 'V7', motivo: 'POSIBLE_TRANSFERENCIA' }),
  excepcion('FUERA_DEL_BANCO', { fecha: '2026-11-10', importe: 180, v: 'V8', motivo: 'S4_CAPITAL_SOCIAL' }),
  excepcion('NETO_NEGATIVO', { fecha: '2026-11-12', importe: 50, v: 'C11', motivo: 'NETO_NEGATIVO_REVISAR' }),
  excepcion('PAGADO_BANCO_A_REVISAR', { fecha: '2026-11-06', importe: 135, v: 'V3', motivo: 'FECHA_O_IMPORTE_CAMBIADO', mov: '6503' }),
  excepcion('PAGADO_BANCO_A_REVISAR', { fecha: '2026-11-02', importe: 60, f: M55.yaNoExiste.factura_id, orden: 1, motivo: 'VENCIMIENTO_YA_NO_EXISTE', mov: '6520' }),
  excepcion('ABONO_NO_DESCONTADO', { fecha: '2026-11-13', importe: -45, f: FM(36), motivo: 'ABONO_NO_DESCONTADO', mov: '6512' }),
];
/** CIF de las clases usadas aquí, copiado a mano del contrato §3 (f07b7fd); CINFA no tiene CIF. */
const CIF_CLASE_M55 = { ALLIANCE: 'A50004324', COFARES: 'A80904576', FEDEFARMA: 'F08173395', HEFAME: 'F30004444', DERMOFARM: 'A08283624', CINFA: null };
/** Fila de cf_banco_movimientos_sin_casar (contrato §3). */
const sinCasar = (estado, motivo, fecha, importe, clase, o = {}) => ({
  movimiento_id: o.mov ?? null, cuenta: 'PIO', fecha, fecha_valor: fecha, importe, clase, proveedor_cif: CIF_CLASE_M55[clase], marca: o.marca ?? null,
  estado, motivo, diferencia: o.diferencia ?? null, candidatos: o.candidatos ?? [], ejecucion_id: '7',
});
export const SIN_CASAR_M55 = [
  sinCasar('AMBIGUO', 'VARIAS_SOLUCIONES', '2026-11-13', -88, 'HEFAME', { mov: '8004',
    candidatos: [{ factura_id: FM(27), vencimiento_orden: 1 }, { factura_id: FM(28), vencimiento_orden: 1 }] }),
  sinCasar('SIN_CASAR', 'SIN_VENCIMIENTO', '2026-04-02', -64.2, 'COFARES', { mov: '8001' }),
  sinCasar('SIN_CASAR', 'SIN_VENCIMIENTO', '2026-11-05', -75.5, 'COFARES', { mov: '8002' }),
  sinCasar('SIN_CASAR', 'IMPORTE_NO_CUADRA', '2026-11-13', -212.5, 'ALLIANCE', { mov: '8003', diferencia: 2.5 }),
  // 58e0fbd: candidatos = los vencimientos negativos con los que casaría (aquí, el abono AB12).
  sinCasar('SIN_CASAR', 'INGRESO_CON_VENCIMIENTO_NEGATIVO', '2026-11-12', 45, 'DERMOFARM', { mov: '8010',
    candidatos: [{ factura_id: FM(36), vencimiento_orden: 1 }] }),
  // No piden mirada (contrato §3): se listan aparte, en gris.
  sinCasar('SIN_CASAR', 'PRESTAMO_ALLIANCE', '2026-11-10', -500, 'ALLIANCE', { mov: '8005', marca: 'PRESTAMO_ALLIANCE' }),
  sinCasar('SIN_CASAR', 'POR_CUENTA_DE_RITA', '2026-11-11', -42, 'FEDEFARMA', { mov: '8006', marca: 'POR_CUENTA_DE_RITA' }),
  sinCasar('SIN_CASAR', 'ANTERIOR_AL_CORTE', '2025-12-15', -12.34, 'COFARES', { mov: '8007' }),
  sinCasar('SIN_CASAR', 'PROVEEDOR_SIN_VENCIMIENTOS', '2026-11-12', -61, 'CINFA', { mov: '8008' }),
  sinCasar('SIN_CASAR', 'INGRESO_DE_PROVEEDOR', '2026-11-12', 18, 'COFARES', { mov: '8009' }),
];
/** Recibos de la variante: paso 2 (V1 + V14), 1 (V2, V3, el que ya no existe), NETO (C10 − AB10) y BRUTO_SIN_ABONO (V12). */
const RECIBOS_M55 = [
  recibo(5501, '2', [cargoM55('V1'), cargoM55('V14')]),
  recibo(5502, '1', [cargoM55('V2')]),
  recibo(5503, '1', [cargoM55('V3')]),
  recibo(5510, 'NETO', [cargoM55('C10')], [M55.abonos[0]]),
  recibo(5512, 'BRUTO_SIN_ABONO', [cargoM55('V12')], [], [FM(36)]),
  recibo(M55.yaNoExiste.cas, '1', [{ ...M55.yaNoExiste, numero_factura: null, fecha: M55.yaNoExiste.copiado[0], importe: 60 }]),
];
/** El paso CALCULADA → FIJADA de AB10 en el mismo cargo: la base lo deja en cf_abonos_avisos; la web no lo muestra. */
const AVISOS_M55 = [{
  historial_id: 9550, abono_factura_id: FM(33), created_at: '2026-11-11T07:00:00+00:00',
  estado_anterior: { estado: 'CALCULADA', fecha_aplicacion: '2026-11-11', facturas_destino: destinoM55('C10') },
  estado_nuevo: { estado: 'FIJADA', fecha_aplicacion: '2026-11-11', facturas_destino: destinoM55('C10') },
  mensaje: 'abono BD-FIC-AB10 reasignado de BD-FIC-0010 (2026-11-11, CALCULADA) a BD-FIC-0010 (2026-11-11, FIJADA)',
}];
/** Filas de las consultas de la variante M55 (también las usan las pruebas de falla cerrado). */
export function filasM55() {
  const c = { ...comunes, facturas: [...comunes.facturas, ...M55.cargos.map((x, i) => filaFactura(facturaM55(x, 'FACTURA', i))),
    ...M55.abonos.map((x, i) => filaFactura(facturaM55(x, 'ABONO', M55.cargos.length + i)))], vencimientos: [...comunes.vencimientos, ...VENC_M55] };
  const f = conAbonos(c, { aplicados: APLICADOS_M55, motor: MOTOR_M55, pendientes: [], avisos: AVISOS_M55 });
  // Los vencimientos del juego base y V13: sin fila (el banco aún no los ha visto; contrato §1).
  const y = M55.yaNoExiste;
  return {
    ...f,
    banco_pagos_vencimiento: [...M55.cargos.filter((x) => !x.sinFila).map(filaBanco),
      filaBanco({ factura_id: y.factura_id, estado: 'PAGADO_BANCO_A_REVISAR', motivo: 'VENCIMIENTO_YA_NO_EXISTE', fecha: null, importe: null,
        cargo: y.cargo, copiado: y.copiado, cas: y.cas, paso: '1' })],
    banco_recibos: RECIBOS_M55,
    banco_ultimo_extracto: [{ cuenta: 'PIO', desde: M55.extracto[0], hasta: M55.extracto[1], ultimo_saldo: 12345.67, ejecucion_id: '7',
      ejecutada_at: '2026-11-14T07:00:00+00:00' }],
    banco_excepciones: EXCEPCIONES_M55,
    banco_sin_casar: SIN_CASAR_M55,
  };
}
/** Las vistas creadas y vacías (del 04/01 a la ventana): el juego base con las 5 vistas sin filas. */
export function filasM55Vacias() {
  return { ...conAbonos(comunes), banco_pagos_vencimiento: [], banco_recibos: [], banco_ultimo_extracto: [], banco_excepciones: [], banco_sin_casar: [] };
}
/**
 * Variante M55-web: Vencimientos con el banco F2, la misma sin desplegar (42P01), el juego base con las vistas vacías y
 * las marcas manuales de la variante.
 */
export function generarM55() {
  const f = filasM55();
  return {
    hoy: M55.hoy,
    marcas: M55.cargos.filter((x) => x.marca).map(marcaM55),
    vencimientos: construir.vencimientos(f, GENERADO_AT),
    no_desplegado: construir.vencimientos(f, GENERADO_AT, NO_DESPLEGADO),
    vacias: construir.vencimientos(filasM55Vacias(), GENERADO_AT),
  };
}

// ---------------------------------------------------------------------------
// Casos H5: tipos de casado del detalle (todo ficticio; mismos importes que H3a, la conciliación no cambia)
// ---------------------------------------------------------------------------

const FX = (n) => `f0000000-0000-4000-8000-0000000000${n}`;
/** Ajustes de líneas H3a (factura, orden) → campos. */
const AJUSTES_LINEAS_H5 = [
  // F02 (Alliance) línea 8: mismo número con letra final (08X20008A = 08X20008).
  [FX('02'), 8, { numero_albaran_farmatic: '08X20008A', clase_numero: 'LETRA_FINAL', coincidencia_numero: 'DIFERENTE', coincidencia_numero_literal: false }],
  // F02 línea 7: albarán de la plataforma ECO360 (id 154), que Farmatic registra como compra a Alliance (R19).
  [FX('02'), 7, { farmatic_id_proveedor: '154', farmatic_proveedor: '6PLATAFECO360AH' }],
  // F04 (Cofares) línea 3: el número de Farmatic (8 dígitos) es el final del número de la factura.
  [FX('04'), 3, { numero_albaran_documental: 'CF-26007012', numero_albaran_farmatic: '26007012', clase_numero: 'FINAL_DOCUMENTAL',
    coincidencia_numero: 'DIFERENTE', coincidencia_numero_literal: false }],
  // H5-3: F07 línea 1 sin número en el PDF → clase NO_DISPONIBLE (casa por PUC, ±3 días).
  [FX('07'), 1, { numero_albaran_documental: null, clase_numero: 'NO_DISPONIBLE', coincidencia_numero: 'NO_DISPONIBLE', coincidencia_numero_literal: false }],
  // H5-3: F04 línea 2 con una clase_numero que el código no escribe (sin descripción; diagnóstico no_previsto).
  [FX('04'), 2, { clase_numero: 'CLASE_FUTURA_PRUEBA' }],
  // H5-5: F01 (Alliance) con estados de la versión anterior del motor (2T/2V): sin clase_numero en provenance.
  [FX('01'), 1, { estado_matching: 'EXACTO', clase_numero: null }],
  [FX('01'), 2, { estado_matching: 'ECONOMICO_UNICO', clase_numero: null, numero_albaran_farmatic: '08X10002B',
    coincidencia_numero: 'DIFERENTE', coincidencia_numero_literal: false }],
  // H8-5: reglas nuevas del circuito con etiqueta propia (provenance.regla). Solo cambia el código de regla: importes,
  // estados y relación siguen igual. F05 línea 3: R21 (complementarios de la misma recepción); F04 línea 1: R22 (cargo
  // anulado por su abono, neto 0).
  // H7-REAL-8: con su estado del motor MATCH_R21 (estado conocido).
  [FX('05'), 3, { regla: 'R21', estado_matching: 'MATCH_R21' }],
  [FX('04'), 1, { regla: 'R22' }],
];
/**
 * H5-3: líneas sin casar de F07 (abono) con estados de motor: uno no previsto con forma de código, uno que no es
 * código (en el diagnóstico solo suma en otros_no_codigo) y ALBARAN_YA_CONCILIADO. importe_aplicado 0: el explicado no cambia.
 */
const SIN_CASAR_H5_3 = [
  [3, '77091', 'ESTADO_FUTURO_PRUEBA'],
  [4, '77092', 'valor raro (no es código)'],
  [5, '77093', 'ALBARAN_YA_CONCILIADO'],
];
function sinCasarF07(plantilla) {
  return SIN_CASAR_H5_3.map(([orden, numero, estado]) => ({
    ...plantilla, detalle_id: `10000000-0000-4000-8000-0000000007${orden}0`, orden, tipo_relacion: 'SIN_COINCIDENCIA',
    estado_linea: 'DIFERENCIA', estado_matching: estado, coincidencia_numero: null, clase_numero: null, coincidencia_numero_literal: false,
    factura_albaran_extraido_id: `b0000000-0000-4000-8000-0000000007${orden}0`, factura_movimiento_id: null,
    numero_albaran_documental: numero, fecha_albaran_documental: '2026-10-20', sentido_documental: 'ABONO', importe_documental: -10 * orden,
    albaran_farmacia: null, albaran_id_contador: null, numero_albaran_farmatic: null, fecha_albaran_farmatic: null,
    farmatic_id_proveedor: null, importe_puc: null, importe_pvp: null, importe_farmatic: null, importe_aplicado: 0, diferencia: null,
  }));
}
/**
 * F03 línea 2 (98,70 €): R17, una línea = dos albaranes de la misma recepción: 77002 (60,00, su número) + Q039904/2026
 * (38,70, numeración interna). La línea sin coincidencia pasa al orden 4. R17 cuenta como una línea casada (R11).
 */
function r17F03(l) {
  const comun = { tipo_relacion: 'UNO_A_VARIOS', estado_matching: 'MATCH_R17', regla: 'R17', coincidencia_numero: null };
  return [
    { ...l, ...comun, papel_r17: 'NUMERO', clase_numero: 'EXACTA', importe_puc: 60, importe_pvp: 81, importe_farmatic: 60, importe_aplicado: 60, diferencia: 0 },
    { ...l, ...comun, detalle_id: '10000000-0000-4000-8000-000000000131', orden: 3, papel_r17: 'INTERNO', clase_numero: 'INTERNO',
      coincidencia_numero_literal: false, albaran_id_contador: 900131, numero_albaran_farmatic: 'Q039904/2026',
      importe_puc: 38.7, importe_pvp: 52.25, importe_farmatic: 38.7, importe_aplicado: 38.7, diferencia: 0 },
  ];
}
/**
 * H8 (migración 36), F02 (Alliance): R20, una línea del PDF = 2 filas con el mismo factura_albaran_extraido_id
 * (tipo_relacion UNO_A_VARIOS, como R17): el albarán con el número exacto (papel_r20 NUMERO, clase EXACTA, coincidencia
 * literal) y su variante (LETRA_FINAL, sin coincidencia literal). Lo aplicado suma lo mismo que la línea H3a: el
 * explicado de la conciliación no cambia.
 *  - línea 4 (08X20004, 156,73 aplicados): 100,00 + 56,73 → diferencia 0,01, COINCIDE;
 *  - línea 2 (08X20002, 43,09 aplicados): 30,00 + 13,09; el PDF trae 44,30 (AJUSTES_PDF_H5_7) → 1,21, DIFERENCIA.
 * La segunda fila lleva el orden de la línea hasta ordenSegundaFilaR20 (así las dos reciben el mismo ajuste del PDF); después,
 * un orden propio tras los de F02 (9 y 10), sin mover los demás (agruparLineas la une a su línea por el albarán documental).
 */
export const R20_F02 = {
  4: { exacto: 100, variante: ['08D20004', 56.73], contador: 900141, detalle: '10000000-0000-4000-8000-000000000141', orden: 10 },
  2: { exacto: 30, variante: ['08D20002', 13.09], contador: 900142, detalle: '10000000-0000-4000-8000-000000000142', orden: 9 },
};
const r2 = (v) => Math.round(v * 100) / 100;
function r20F02(l) {
  const c = R20_F02[l.orden];
  const comun = { tipo_relacion: 'UNO_A_VARIOS', estado_matching: 'MATCH_R20', regla: 'R20', coincidencia_numero: null, papel_r17: null };
  const { exacto } = c;
  const [numeroVariante, variante] = c.variante;
  return [
    { ...l, ...comun, papel_r20: 'NUMERO', clase_numero: 'EXACTA', coincidencia_numero_literal: true,
      numero_albaran_farmatic: l.numero_albaran_documental, importe_puc: exacto, importe_pvp: r2(exacto * 1.35), importe_aplicado: exacto },
    { ...l, ...comun, detalle_id: c.detalle, papel_r20: 'LETRA_FINAL', clase_numero: 'LETRA_FINAL', coincidencia_numero_literal: false,
      albaran_id_contador: c.contador, numero_albaran_farmatic: numeroVariante,
      importe_puc: variante, importe_pvp: r2(variante * 1.35), importe_aplicado: variante },
  ];
}
/** H8: orden propio de la segunda fila de cada línea R20 (un orden por detalle, como la persistencia). */
function ordenSegundaFilaR20(ls) {
  const orden = new Map(Object.values(R20_F02).map((c) => [c.detalle, c.orden]));
  return ls.map((l) => (orden.has(l.detalle_id) ? { ...l, orden: orden.get(l.detalle_id) } : l));
}

/**
 * H5-2: forma de producción de las líneas.
 *  - Aquí se dejan null importe_documental, importe_farmatic y diferencia; H5-7: valoresPorLinea los rellena después como
 *    la migración 30 (antes de la 30 la persistencia solo escribía importe_aplicado, 24_cf_r17_recepcion.sql:338-354).
 *  - Importes del albarán en el PDF (facturas_albaranes_extraidos): importe_total = el importe documental H3a (total
 *    con IVA y RE, lo que compara el motor) e importe_base = su base sin IVA (ficticia: IVA 10 % + RE 1,4 %).
 *    Hefame (F05): el total del albarán es la base neta (hefame.py:155-161) e importe_base no consta.
 *  - F05: número exacto, como lo clasifica el motor en Hefame (comparar_numeros_albaran, conciliacion.py:290).
 *  - Movimiento de F04: magnitud_usada IMPORTE (conciliacion.py:722).
 */
const HEFAME = FX('05');
const base114 = (v) => (v === null ? null : Math.round((v / 1.114) * 100) / 100);
function formaProduccion(l) {
  const conAlbaran = l.factura_albaran_extraido_id !== null;
  const hefame = l.factura_id === HEFAME;
  const total = conAlbaran ? (hefame ? base114(l.importe_documental) : l.importe_documental) : null;
  return {
    ...l,
    importe_movimiento_fixture: l.importe_documental, // solo para generar facturas_movimientos (no está en el contrato)
    albaran_importe_total: total,
    albaran_importe_base: conAlbaran && !hefame ? base114(l.importe_documental) : null,
    magnitud_usada: l.tipo_relacion === 'MOVIMIENTO_NO_FARMATIC' && l.sentido_documental !== null ? 'IMPORTE' : null,
    ...(hefame && l.tipo_relacion === 'UNO_A_UNO'
      ? { clase_numero: 'EXACTA', coincidencia_numero: 'EXACTA', coincidencia_numero_literal: true, numero_albaran_farmatic: l.numero_albaran_documental }
      : {}),
    importe_documental: null, importe_farmatic: null, diferencia: null,
  };
}

function lineasH5(ls) {
  const out = [];
  for (const l0 of ls) {
    const mov = l0.factura_movimiento_id ? MOVIMIENTOS[l0.factura_movimiento_id] : null;
    // sentido_documental como la consulta: coalesce(fae.tipo_movimiento, fm.sentido) (H3a lo dejaba null en F04).
    let l = { ...l0, sentido_documental: l0.sentido_documental ?? mov?.sentido ?? null, papel_r17: null, papel_r20: null, regla: null, farmatic_proveedor: null,
      concepto_movimiento: mov?.descripcion_literal ?? null, categoria_movimiento: mov?.categoria ?? null };
    for (const [factura, orden, campos] of AJUSTES_LINEAS_H5) if (l.factura_id === factura && l.orden === orden) l = { ...l, ...campos };
    if (l.factura_id === FX('03') && l.orden === 2) { out.push(...r17F03(l).map(formaProduccion)); continue; }
    if (l.factura_id === FX('02') && Object.hasOwn(R20_F02, l.orden)) { out.push(...r20F02(l).map(formaProduccion)); continue; }
    if (l.factura_id === FX('03') && l.orden === 3) l = { ...l, orden: 4 };
    out.push(formaProduccion(l));
    if (l.factura_id === FX('07') && l.orden === 1) extrasF07.push(...sinCasarF07(l).map(formaProduccion));
  }
  // Las líneas sin casar de F07 van tras las suyas (mismo orden que la consulta: factura_id, orden).
  const ultimaF07 = out.findLastIndex((x) => x.factura_id === FX('07'));
  out.splice(ultimaF07 + 1, 0, ...extrasF07);
  return ordenSegundaFilaR20(valoresPorLinea(out.map((l) => {
    const a = AJUSTES_PDF_H5_7.find(([f, o]) => l.factura_id === f && l.orden === o);
    return a ? { ...l, ...a[2] } : l;
  })));
}
/**
 * H5-7: importes del PDF (facturas_albaranes_extraidos) ajustados para cubrir los estados por línea (todo ficticio):
 *  - F03 línea 1: el PDF trae 0,10 € más que Farmatic → DIFERENCIA en una línea casada (no Hefame);
 *  - F02 línea 6: el PDF no trae importe → NO_EVALUABLE con importe de Farmatic ("Sin importe del PDF para comparar");
 *  - F07 línea 5 (sin casar): el PDF no trae importe → NO_EVALUABLE sin Farmatic ("Sin contraparte en Farmatic").
 */
const AJUSTES_PDF_H5_7 = [
  [FX('03'), 1, { albaran_importe_total: 234.65 }],
  [FX('02'), 6, { albaran_importe_total: null, albaran_importe_base: null }],
  [FX('07'), 5, { albaran_importe_total: null, albaran_importe_base: null }],
  // H8: F02 línea 2 (R20): el PDF trae 44,30 € y los dos albaranes suman 43,09 → diferencia 1,21 (DIFERENCIA).
  [FX('02'), 2, { albaran_importe_total: 44.3, albaran_importe_base: base114(44.3) }],
];

/**
 * H5-7: detalle por línea como lo deja la migración 30 en producción (cf_detalles_por_linea,
 * 30_cf_detalle_por_linea.sql:43-70; espejo en conciliacion.py:695-730). En FIXTURES este generador hace de BD:
 *  - PDF = facturas_albaranes_extraidos.importe_total con signo (ABONO en negativo); movimiento: el importe aplicado;
 *  - Farmatic = importe aplicado, salvo movimiento o sin coincidencia (null);
 *  - diferencia = PDF − suma de lo aplicado en esa línea del PDF (R17: los dos detalles); sin coincidencia: = PDF;
 *    null si es movimiento o el PDF no trae importe;
 *  - estado: NO_EVALUABLE (movimiento o sin importe del PDF), DIFERENCIA (sin coincidencia), COINCIDE si |dif| ≤ 0,05.
 * Hefame (F05): el importe_total del PDF es la base neta y Farmatic va con IVA: la diferencia mezcla bases, como en producción.
 */
const r4 = (v) => Math.round(v * 10000) / 10000;
const CASADOS = ['UNO_A_UNO', 'UNO_A_VARIOS', 'VARIOS_A_UNO'];
function valoresPorLinea(ls) {
  const suma = new Map();
  for (const l of ls) {
    if (!CASADOS.includes(l.tipo_relacion)) continue;
    const k = `${l.factura_id}|${l.factura_albaran_extraido_id}`;
    suma.set(k, r4((suma.get(k) ?? 0) + l.importe_aplicado));
  }
  return ls.map((l) => {
    const mov = l.tipo_relacion === 'MOVIMIENTO_NO_FARMATIC';
    const sin = l.tipo_relacion === 'SIN_COINCIDENCIA';
    const t = l.albaran_importe_total;
    const documental = mov || t === null ? null : l.sentido_documental === 'ABONO' ? -Math.abs(r4(t)) : r4(t);
    const dif = mov || documental === null ? null : sin ? documental
      : r4(documental - (suma.get(`${l.factura_id}|${l.factura_albaran_extraido_id}`) ?? 0));
    return {
      ...l,
      // null nunca se convierte en 0 (en la BD, round(null) = null).
      importe_documental: mov ? (l.importe_aplicado === null ? null : r4(l.importe_aplicado)) : documental,
      importe_farmatic: mov || sin || l.importe_aplicado === null ? null : r4(l.importe_aplicado),
      diferencia: dif,
      estado_linea: mov || documental === null ? 'NO_EVALUABLE' : sin ? 'DIFERENCIA' : Math.abs(dif) <= 0.05 ? 'COINCIDE' : 'DIFERENCIA',
    };
  });
}
const extrasF07 = [];
/** Impuestos: un tramo por factura con base e IVA conocidos (IVA 10 % y recargo 1,4 %, los de los totales H3a). */
function impuestosH5(r) {
  if (r.base_imponible_total === null || r.iva_total === null) return [];
  const re = r.recargo_equivalencia_total;
  if (r.factura_id === F05_SIN_TIPOS_FISCALES) {
    return [{
      id: `90000000-0000-4000-8000-0000000000${r.factura_id.slice(-2)}`, orden: 1, concepto: null,
      base_imponible: r.base_imponible_total, tipo_iva: null, cuota_iva: r.iva_total,
      tipo_recargo_equivalencia: null, cuota_recargo_equivalencia: re,
      total_tramo: Math.round((r.base_imponible_total + r.iva_total + (re ?? 0)) * 100) / 100, literal: null,
    }];
  }
  return [{
    id: `90000000-0000-4000-8000-0000000000${r.factura_id.slice(-2)}`, orden: 1, concepto: 'IVA 10 %',
    base_imponible: r.base_imponible_total, tipo_iva: 10, cuota_iva: r.iva_total,
    tipo_recargo_equivalencia: re === null ? null : 1.4, cuota_recargo_equivalencia: re,
    total_tramo: Math.round((r.base_imponible_total + r.iva_total + (re ?? 0)) * 100) / 100, literal: null,
  }];
}

const lineas = lineasH5(lineasH3a.map(({ farmacia, es_actual, ...r }) => r)); // eslint-disable-line no-unused-vars
const incidenciasAbiertas = incidenciasH3a.filter((i) => i.estado === 'ABIERTA').map(sinFarmacia);
const luna = detalle.filter((r) => r.uso_luna);

/**
 * H8 (migración 36): la noche automática más reciente (01/11/2026, antes de generado_at) y su lista «para revisar»,
 * con la forma de la consulta noche_revisar (fecha, para_revisar jsonb). Todo ficticio. Las facturas siguen en
 * PENDIENTE_CONCILIAR (la noche no las reclama). Cubre:
 *  - DIFERENCIA de F08 «118.1600» → 118,16 € (2 decimales) y de F03 «2.0350» → 2,0350 € (4: el 3.º y 4.º no son cero);
 *  - NO_ALLIANCE (F07), R18_PENDIENTE (F06, con fallo y r18 en la evidencia) y DEFECTO (PDF D09 tras 3 intentos);
 *  - un tipo no previsto (F03: «sin descripción») y un elemento de otra farmacia (factura inexistente en PIO: no sale).
 */
export const NOCHE_H8 = {
  fecha: '2026-11-01',
  para_revisar: [
    { tipo: 'DIFERENCIA', factura_id: FX('08'), numero_factura: 'AL-26-100231', resultado_simulado: 'DIFERENCIA', diferencia: '118.1600', fallo: null, r18: null },
    { tipo: 'DIFERENCIA', factura_id: FX('03'), numero_factura: 'CF-2026-55810', resultado_simulado: 'DIFERENCIA', diferencia: '2.0350', fallo: null, r18: null },
    { tipo: 'NO_ALLIANCE', factura_id: FX('07'), numero_factura: 'CF-AB-2026-0912', resultado_simulado: null, diferencia: null, fallo: 'PROVEEDOR_SIN_CONCILIACION_AUTOMATICA', r18: null },
    { tipo: 'R18_PENDIENTE', factura_id: FX('06'), numero_factura: 'FD-26/04471', resultado_simulado: 'NO_EVALUABLE', diferencia: null,
      fallo: 'R18_SIN_EVIDENCIA_FICTICIO', r18: { estado: 'PENDIENTE', ficticio: true } },
    { tipo: 'DEFECTO', documento_id: D(9), estado: 'ERROR', intentos: 3, ejecucion: 'e0000000-0000-4000-8000-000000000809' },
    { tipo: 'TIPO_FUTURO_PRUEBA', factura_id: FX('03'), numero_factura: 'CF-2026-55810', fallo: null },
    { tipo: 'DIFERENCIA', factura_id: 'f0000000-0000-4000-8000-000000000099', numero_factura: 'OTRA-FARMACIA', diferencia: '9.9900' },
  ],
};

/**
 * H8, pestaña «Sin factura»: filas con la forma de la consulta albaranes_sin_factura (todo ficticio; hoy = 02/11/2026,
 * plazo 30 días). `desde` (lo que cubren las facturas leídas de cada proveedor) es ficticio: en REAL lo calcula la consulta.
 *  - Cofares (id 1, con lector): 77501 (12/09, 51 días, 84,30) y 77502 (28/09, 35 días, sin importe) → alerta;
 *    77510 (25/10, 8 días) → reciente, sin alerta.
 *  - Fedefarma (id 4): facturas leídas (F06) pero sin conciliación automática (H8-2) → gris «Leído, sin conciliación
 *    automática»: 3 albaranes, 455,00 € (FD-ALB-3301, de 38 días, ya no es alerta).
 *  - H8-2: 2 albaranes (130,50 €) cuyo último evento de presencia es AUSENTE → excluidos, solo recuento.
 *  - Alliance (id 2, con lector; ECO360 154 cuenta como 2): 08X29001 (28/10) reciente; 412 anteriores a lo que cubren
 *    sus facturas leídas (sin alerta).
 *  - Sin lector (gris): ISDIN (id 37, 18 albaranes) y Distribuciones Beta (id 88, 5, uno sin importe); 2 albaranes sin
 *    proveedor comparable («Proveedor sin identificar», nunca alerta).
 * H8-3: forma agregada de la consulta (una fila por grupo y proveedor; DETALLE_ALERTA para el detalle; TOTAL contado
 * aparte). Además: Fedefarma tiene 6 albaranes anteriores a lo que cubren sus facturas (512,80 €) y Hefame (id 9,
 * ficticio) tiene conciliación automática pero sin fecha de inicio de lectura: 2 albaranes (96,40 €), nota naranja.
 * Total: 454 albaranes (más de 50), 42.460,25 €, 5 sin importe; los grupos suman el total.
 * H8-4: literales de Farmatic con el prefijo numérico. `desde` de los proveedores con conciliación = su albarán reservado
 * más antiguo. Hefame (id 9, «3.- HEFAME») pasa a 134 anteriores (9.876,50 €) y se muestra como HEFAME; «sin poder
 * comprobar» queda en LOGISTAPHARMA (id 7, ningún albarán conciliado con fecha): 1 albarán, 23,40 €. Traspasos entre
 * farmacias: «4.- FFARMACIA RITA» (id 40), 12 albaranes, 1.840,00 €. Total: 599 albaranes, 54.103,75 €, 5 sin importe.
 * H8-5: cada bloque con desplegable trae su detalle (los más antiguos, hasta 100): sin poder comprobar (LOGISTAPHARMA),
 * leído (Fedefarma), pendiente de automatizar (ISDIN, Beta, sin identificar, y los nuevos) y traspasos (RITA).
 * Nuevos pendientes de automatizar: «2.- COFARES» (id 41, 6 albaranes, 742,10 €), que en la cobertura va en la misma
 * fila que sus facturas leídas (antes salía dos veces), y «12.- HPLUS CONSUMO» (id 42, 3 albaranes, 87,60 €), que se
 * muestra como HEFAME (decisión de Pío) y va en la fila HEFAME de la cobertura.
 * Total: 608 albaranes, 54.933,45 €, 5 sin importe.
 */
const sf = (clase, idp, extra) => ({ clase, idp, id_contador: null, numero_albaran: null, proveedor: null, fecha: null, importe: null,
  albaranes: 1, sin_importe: 0, desde: null, ...extra });
const restarDias = (f, n) => new Date(Date.parse(`${f}T00:00:00Z`) - n * 86_400_000).toISOString().slice(0, 10);
/** H8-5: n filas de detalle, del más antiguo (ultima − (n−1)·paso días) a `ultima`; los `sinImporte` primeros sin importe. */
function detallesSf(clase, idp, proveedor, { n, ultima, importe, sinImporte = 0, base, prefijo, paso = 2 }) {
  const conImporte = n - sinImporte;
  const cent = Math.round(importe * 100);
  const cada = Math.floor(cent / conImporte);
  return Array.from({ length: n }, (_, i) => {
    const sin = i < sinImporte;
    const k = i - sinImporte;
    const imp = sin ? null : (k === conImporte - 1 ? cent - cada * (conImporte - 1) : cada) / 100;
    return sf(clase, idp, { id_contador: base + i, numero_albaran: `${prefijo}${String(i + 1).padStart(3, '0')}`, proveedor,
      fecha: restarDias(ultima, (n - 1 - i) * paso), importe: imp, sin_importe: sin ? 1 : 0 });
  });
}
/**
 * H8-6: devoluciones Alliance como «abono en bloque» (todo ficticio). Albaranes de Farmatic de PIO con la forma que ve la
 * regla; se clasifican con clasificarAbonoEnBloque (la réplica en TS del SQL) y la fixture exige `esperado`:
 *  - SAFA ×2 (−123,36 €), SAFA reciente (posterior a la última factura Alliance ficticia, 20/10/2026), ECO360 y SAFA
 *    CADUCITATS → grupo «Devoluciones (abono en bloque)»;
 *  - no entran: importe 0,00 (ECO360), reservada (no está en «Sin factura»: la reserva una conciliación vigente), positiva
 *    de SAFA, id 2 con literal «SAFA» (no casa: no clasificada, cuenta en discrepancia) y una devolución de COFARES. Las no
 *    reservadas siguen en su grupo (`grupo`: en plazo de ALLIANCE o de COFARES).
 */
export const ULTIMA_FACTURA_ALLIANCE_H8_6 = '2026-10-20';
export const DEVOLUCIONES_H8_6 = [
  { caso: 'safa', id_contador: 970001, numero_albaran: 'DV-SAFA-01', id_proveedor: '0002', proveedor: '1.- SAFA', fecha: '2026-06-12', importe_puc: -45.2, esperado: 'SAFA' },
  { caso: 'safa', id_contador: 970002, numero_albaran: 'DV-SAFA-02', id_proveedor: '2', proveedor: '1.- SAFA', fecha: '2026-10-10', importe_puc: -78.16, esperado: 'SAFA' },
  { caso: 'safa_reciente', id_contador: 970003, numero_albaran: 'DV-SAFA-03', id_proveedor: '2', proveedor: '1.- SAFA', fecha: '2026-10-28', importe_puc: -12.4, esperado: 'SAFA_RECIENTE' },
  { caso: 'eco360', id_contador: 970004, numero_albaran: 'DV-ECO-01', id_proveedor: '154', proveedor: '6- PLATAF. ECO360 AH', fecha: '2026-08-03', importe_puc: -30, esperado: 'ECO360' },
  { caso: 'safa_caducitats', id_contador: 970005, numero_albaran: 'DV-CAD-01', id_proveedor: '143', proveedor: 'SAFA CADUCITATS I DEVOLUCIONS', fecha: '2026-07-01', importe_puc: -8.9, esperado: 'SAFA_CADUCITATS' },
  { caso: 'importe_cero', id_contador: 970006, numero_albaran: 'DV-ECO-02', id_proveedor: '154', proveedor: '6- PLATAF. ECO360 AH', fecha: '2026-10-21', importe_puc: 0, esperado: null, grupo: ['AUTO_RECIENTE', '2'] },
  { caso: 'reservada', id_contador: 970007, numero_albaran: 'DV-SAFA-04', id_proveedor: '2', proveedor: '1.- SAFA', fecha: '2026-10-15', importe_puc: -20, reservado: true, esperado: null, grupo: null },
  { caso: 'positiva', id_contador: 970008, numero_albaran: 'DV-SAFA-05', id_proveedor: '2', proveedor: '1.- SAFA', fecha: '2026-10-22', importe_puc: 25, esperado: null, grupo: ['AUTO_RECIENTE', '2'] },
  { caso: 'discrepancia', id_contador: 970009, numero_albaran: 'DV-SAFA-06', id_proveedor: '2', proveedor: 'SAFA', fecha: '2026-10-23', importe_puc: -9.99, esperado: null, discrepancia: true, grupo: ['AUTO_RECIENTE', '2'] },
  { caso: 'otro_proveedor', id_contador: 970010, numero_albaran: 'DV-COF-01', id_proveedor: '1', proveedor: 'COFARES', fecha: '2026-10-24', importe_puc: -15, esperado: null, grupo: ['AUTO_RECIENTE', '1'] },
].map((d) => ({ farmacia: 'PIO', reservado: false, discrepancia: false, ...d }));
const IDP_BLOQUE = { SAFA: '2', SAFA_RECIENTE: '2', ECO360: '2', SAFA_CADUCITATS: '143' };
const centimos = (xs) => xs.reduce((a, x) => a + Math.round(x * 100), 0) / 100;
function clasificadasH8_6() {
  return DEVOLUCIONES_H8_6.map((d) => {
    const c = clasificarAbonoEnBloque(d, ULTIMA_FACTURA_ALLIANCE_H8_6);
    if (c.tipo !== d.esperado || c.discrepancia !== d.discrepancia) throw new Error(`H8-6 fixture: ${d.numero_albaran} clasificado ${c.tipo}/${c.discrepancia}`);
    return { ...d, tipo: c.tipo };
  });
}
/** Filas de la consulta: una por (grupo, proveedor, tipo) con su detalle; las no clasificadas, en su grupo (sin detalle). */
function filasDevolucionesH8_6() {
  const xs = clasificadasH8_6();
  const out = [];
  for (const t of TIPOS_ABONO_EN_BLOQUE) {
    const ys = xs.filter((d) => d.tipo === t);
    if (ys.length === 0) continue;
    out.push(sf('DEVOLUCION_BLOQUE', IDP_BLOQUE[t], { proveedor: ys[0].proveedor, fecha: ys.map((d) => d.fecha).sort().at(-1),
      importe: centimos(ys.map((d) => d.importe_puc)), albaranes: ys.length, tipo_bloque: t }));
    for (const d of [...ys].sort((a, b) => a.fecha.localeCompare(b.fecha))) {
      out.push(sf('DETALLE_DEVOLUCION_BLOQUE', IDP_BLOQUE[t], { id_contador: d.id_contador, numero_albaran: d.numero_albaran,
        proveedor: d.proveedor, fecha: d.fecha, importe: d.importe_puc, tipo_bloque: t }));
    }
  }
  for (const d of xs.filter((x) => x.tipo === null && x.grupo)) {
    const [clase, idp] = d.grupo;
    out.push(sf(clase, idp, { proveedor: d.proveedor, fecha: d.fecha, importe: d.importe_puc, desde: idp === '2' ? '2026-10-06' : '2026-09-01' }));
  }
  return out;
}
/** TOTAL de antes más los albaranes H8-6 que están en «Sin factura» (todos menos la reservada). */
function totalConDevoluciones(t) {
  const ys = DEVOLUCIONES_H8_6.filter((d) => !d.reservado);
  return { ...t, albaranes: t.albaranes + ys.length, importe: centimos([t.importe, ...ys.map((d) => d.importe_puc)]) };
}

export const SIN_FACTURA_H8 = [
  sf('AUTO_ALERTA', '1', { proveedor: 'COFARES', fecha: '2026-09-28', importe: 84.3, albaranes: 2, sin_importe: 1, desde: '2026-09-01' }),
  sf('AUTO_RECIENTE', '1', { proveedor: 'COFARES', fecha: '2026-10-25', importe: 120, desde: '2026-09-01' }),
  sf('AUTO_RECIENTE', '2', { proveedor: '1.- SAFA', fecha: '2026-10-28', importe: 64.1, desde: '2026-10-06' }),
  sf('AUTO_ANTERIOR', '2', { proveedor: '1.- SAFA', fecha: '2026-10-05', importe: 38211.4, albaranes: 412, sin_importe: 3, desde: '2026-10-06' }),
  sf('AUTO_ANTERIOR', '9', { proveedor: '3.- HEFAME', fecha: '2026-09-30', importe: 9876.5, albaranes: 134, desde: '2026-10-01' }),
  sf('AUTO_SIN_DESDE', '7', { proveedor: '7.- LOGISTAPHARMA', fecha: '2026-10-14', importe: 23.4 }),
  sf('LEIDO', '4', { proveedor: 'FEDEFARMA', fecha: '2026-10-29', importe: 455, albaranes: 3, desde: '2026-09-20' }),
  sf('LEIDO_ANTERIOR', '4', { proveedor: 'FEDEFARMA', fecha: '2026-09-18', importe: 512.8, albaranes: 6, desde: '2026-09-20' }),
  sf('SIN_LECTOR', '37', { proveedor: '37.- LABORATORIOS ISDIN (FICTICIO)', fecha: '2026-10-30', importe: 2430.55, albaranes: 18 }),
  sf('SIN_LECTOR', '88', { proveedor: 'DISTRIBUCIONES BETA (FICTICIO)', fecha: '2026-10-21', importe: 310, albaranes: 5, sin_importe: 1 }),
  sf('SIN_PROVEEDOR', null, { proveedor: 'VARIOS', fecha: '2026-10-11', importe: 45.2, albaranes: 2 }),
  sf('SIN_LECTOR', '41', { proveedor: '2.- COFARES', fecha: '2026-10-31', importe: 742.1, albaranes: 6 }),
  sf('SIN_LECTOR', '42', { proveedor: '12.- HPLUS CONSUMO', fecha: '2026-10-26', importe: 87.6, albaranes: 3 }),
  sf('TRASPASO', '40', { proveedor: '4.- FFARMACIA RITA', fecha: '2026-10-27', importe: 1840, albaranes: 12 }),
  sf('AUSENTE', null, { importe: 130.5, albaranes: 2 }),
  sf('DETALLE_ALERTA', '1', { id_contador: 950001, numero_albaran: '77501', proveedor: 'COFARES', fecha: '2026-09-12', importe: 84.3, desde: '2026-09-01' }),
  sf('DETALLE_ALERTA', '1', { id_contador: 950002, numero_albaran: '77502', proveedor: 'COFARES', fecha: '2026-09-28', importe: null, sin_importe: 1, desde: '2026-09-01' }),
  // H8-5: detalle de los demás bloques con desplegable.
  sf('DETALLE_SIN_DESDE', '7', { id_contador: 960001, numero_albaran: 'LG-26-0141', proveedor: '7.- LOGISTAPHARMA', fecha: '2026-10-14', importe: 23.4 }),
  sf('DETALLE_LEIDO', '4', { id_contador: 960011, numero_albaran: 'FD-ALB-3301', proveedor: 'FEDEFARMA', fecha: '2026-09-25', importe: 200, desde: '2026-09-20' }),
  sf('DETALLE_LEIDO', '4', { id_contador: 960012, numero_albaran: 'FD-ALB-3302', proveedor: 'FEDEFARMA', fecha: '2026-10-12', importe: 130, desde: '2026-09-20' }),
  sf('DETALLE_LEIDO', '4', { id_contador: 960013, numero_albaran: 'FD-ALB-3303', proveedor: 'FEDEFARMA', fecha: '2026-10-29', importe: 125, desde: '2026-09-20' }),
  ...detallesSf('DETALLE_SIN_LECTOR', '37', '37.- LABORATORIOS ISDIN (FICTICIO)', { n: 18, ultima: '2026-10-30', importe: 2430.55, base: 960100, prefijo: 'IS-' }),
  ...detallesSf('DETALLE_SIN_LECTOR', '88', 'DISTRIBUCIONES BETA (FICTICIO)', { n: 5, ultima: '2026-10-21', importe: 310, sinImporte: 1, base: 960200, prefijo: 'DB-' }),
  ...detallesSf('DETALLE_SIN_LECTOR', '41', '2.- COFARES', { n: 6, ultima: '2026-10-31', importe: 742.1, base: 960300, prefijo: 'CO-' }),
  ...detallesSf('DETALLE_SIN_LECTOR', '42', '12.- HPLUS CONSUMO', { n: 3, ultima: '2026-10-26', importe: 87.6, base: 960400, prefijo: 'HP-' }),
  ...detallesSf('DETALLE_SIN_PROVEEDOR', null, 'VARIOS', { n: 2, ultima: '2026-10-11', importe: 45.2, base: 960500, prefijo: 'SP-' }),
  ...detallesSf('DETALLE_TRASPASO', '40', '4.- FFARMACIA RITA', { n: 12, ultima: '2026-10-27', importe: 1840, base: 960600, prefijo: 'TR-' }),
  ...filasDevolucionesH8_6(),
  sf('TOTAL', null, totalConDevoluciones({ importe: 54933.45, albaranes: 608, sin_importe: 5 })),
];

const comunes = {
  documentos,
  noche_revisar: [NOCHE_H8],
  albaranes_sin_factura: SIN_FACTURA_H8,
  facturas,
  vencimientos,
  lineas,
  incidencias_abiertas: incidenciasAbiertas,
  luna_mes: [{ ejecuciones_luna: luna.length, coste_luna: luna.reduce((a, r) => a + (r.coste_luna ?? 0), 0) || null }],
  proveedores: [...proveedoresH3a.map((p) => ({
    id: p.id, codigo: p.codigo, nombre: p.nombre, farmatic_id_proveedor: p.farmatic_id_proveedor,
    extractor_codigo: p.extractor_codigo, nivel_confianza: p.nivel_confianza, activo: p.activo, alias: p.alias ?? [],
  })), sinFarmacia(PROVEEDOR_BEIERSDORF)].sort((a, b) => a.nombre.localeCompare(b.nombre)),
  // H8: interruptor de R20 (cf_configuracion.conciliacion_r20, migración 36).
  configuracion: h3a('configuracion').map((c) => ({ ...c, conciliacion_r20: true })),
  alertas_albaran_no_en_farmatic: ALERTA_AUSENTE,
  alertas_duplicado_farmatic: ALERTA_DUPLICADO,
  alertas_correcciones_aprobadas: ALERTA_CORRECCIONES,
};

function filasDetalle(r, extra = []) {
  const id = r.factura_id;
  const ls = lineas.filter((l) => l.factura_id === id);
  const historial = [...historialH3a.map(sinFarmacia), ...HISTORIAL_H3B]
    .filter((h) => h.factura_id === id || (h.factura_id === null && h.documento_id === r.documento_id))
    .sort((a, b) => a.created_at.localeCompare(b.created_at) || a.evento_id - b.evento_id);
  return {
    factura_cabecera: [{
      ...filaFactura(r),
      // Forma del motor: cada campo documentado es { valor, ... } (H4c: CIF en proveedor.nif.valor).
      datos_extraidos: {
        ...FICTICIO,
        numero_factura: { valor: r.numero_factura }, fecha_factura: { valor: { iso: r.fecha_factura } },
        tipo_documento: r.tipo_documento_documental === null ? null : { valor: r.tipo_documento_documental },
        proveedor: { nombre: { valor: r.proveedor_literal }, nif: r.proveedor_nif_documental === null ? null : { valor: r.proveedor_nif_documental } },
        totales: { base_imponible: { valor: r.base_imponible_total }, iva: { valor: r.iva_total },
          recargo_equivalencia: { valor: r.recargo_equivalencia_total }, total: { valor: r.importe_total } },
      },
    }],
    factura_lineas: ls,
    factura_impuestos: impuestosH5(r),
    factura_vencimientos: [...vencimientos, ...extra].filter((v) => v.factura_id === id),
    // Una fila por albarán documental (R17: dos detalles con el mismo origen).
    factura_albaranes_extraidos: ls.filter((l, i) => l.factura_albaran_extraido_id
      && ls.findIndex((x) => x.factura_albaran_extraido_id === l.factura_albaran_extraido_id) === i).map((l) => ({
      id: l.factura_albaran_extraido_id, orden: l.orden, numero_albaran: l.numero_albaran_documental,
      fecha_albaran: l.fecha_albaran_documental, tipo_movimiento: l.sentido_documental, importe_base: l.albaran_importe_base,
      importe_total: l.albaran_importe_total, descripcion: null, literal: null,
    })),
    factura_movimientos: ls.filter((l) => l.factura_movimiento_id).map((l) => ({
      id: l.factura_movimiento_id, orden: l.orden, ...MOVIMIENTOS[l.factura_movimiento_id],
      base: base114(l.importe_movimiento_fixture), iva: null, recargo_equivalencia: null, importe: l.importe_movimiento_fixture,
      independiente: true, conciliable_farmatic: false,
    })),
    factura_ajustes: [],
    factura_incidencias: incidenciasH3a.filter((i) => i.factura_id === id || i.documento_id === r.documento_id).map(sinFarmacia),
    factura_historial: historial,
    factura_otras_pdf: detalle.filter((x) => x.documento_id === r.documento_id && x.factura_id !== id)
      .sort((a, b) => a.pagina_inicio - b.pagina_inicio)
      .map((x) => ({ factura_id: x.factura_id, numero_factura: x.numero_factura, pagina_inicio: x.pagina_inicio, pagina_fin: x.pagina_fin })),
  };
}

// ---------------------------------------------------------------------------
// DTO
// ---------------------------------------------------------------------------

export function generar() {
  const detalles = {};
  for (const r of detalle) detalles[r.factura_id] = construir.facturaDetalle(filasDetalle(r), GENERADO_AT);
  return {
    'inicio.json': construir.inicio(conAbonos(comunes), GENERADO_AT),
    'facturas.json': construir.facturas(comunes, GENERADO_AT),
    'factura_detalle.json': detalles,
    'conciliacion_bandeja.json': construir.conciliacionBandeja(comunes, GENERADO_AT),
    'vencimientos.json': construir.vencimientos(conAbonos(comunes), GENERADO_AT, NO_DESPLEGADO),
    'proveedores.json': construir.proveedores(comunes, GENERADO_AT),
    'configuracion.json': construir.configuracion(comunes, GENERADO_AT),
  };
}

if (import.meta.main) {
  mkdirSync(DTO, { recursive: true });
  for (const [fichero, dto] of Object.entries(generar())) {
    writeFileSync(join(DTO, fichero), JSON.stringify(dto, null, 2) + '\n', 'utf8');
    console.log(`escrito dto/${fichero}`);
  }
  // H7-REAL-13: variante aparte (no cambia el juego base).
  writeFileSync(join(DTO, 'h7_real13.json'), JSON.stringify(generarH7Real13(), null, 2) + '\n', 'utf8');
  console.log('escrito dto/h7_real13.json');
  // H7-LAB-2: variante aparte (no cambia el juego base).
  writeFileSync(join(DTO, 'h7_lab2.json'), JSON.stringify(generarH7Lab2(), null, 2) + '\n', 'utf8');
  console.log('escrito dto/h7_lab2.json');
  // H7-S4: variante aparte (no cambia el juego base).
  writeFileSync(join(DTO, 'h7_s4.json'), JSON.stringify(generarH7S4(), null, 2) + '\n', 'utf8');
  console.log('escrito dto/h7_s4.json');
  // M56B: variante aparte (no cambia el juego base).
  writeFileSync(join(DTO, 'm56_abonos.json'), JSON.stringify(generarM56(), null, 2) + '\n', 'utf8');
  console.log('escrito dto/m56_abonos.json');
  // M55-web: variante aparte (el juego base, «sin datos del banco todavía»).
  writeFileSync(join(DTO, 'm55_banco.json'), JSON.stringify(generarM55(), null, 2) + '\n', 'utf8');
  console.log('escrito dto/m55_banco.json');
}
