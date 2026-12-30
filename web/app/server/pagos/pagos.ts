/**
 * H6: pantalla Vencimientos. Estados de pago por vencimiento, forma de pago por proveedor (por CIF), marcas de pago
 * manuales, totales por semana y mes, y filtros. Módulo puro: lo usan el servidor (rutas, almacén en memoria de FIXTURES
 * y adaptador REAL) y el front (filtros y totales sobre lo filtrado).
 *
 * Excepción autorizada por Marc: la web escribe SOLO en las tablas de marcas de pago y de forma de pago por proveedor
 * (migración 35, rol cf_pagos_web); nunca en facturas, vencimientos ni conciliación.
 *
 * H6-REAL (migración 35 en producción):
 *  - Un vencimiento se identifica por (factura_id, orden), nunca por el id de facturas_vencimientos (la marca no tiene
 *    FK al id: el circuito puede regenerar los vencimientos). Sin orden, no se puede marcar.
 *  - La marca guarda la fecha de vencimiento y el importe que tenía el vencimiento al marcarla (los copia un trigger; la
 *    web no los envía). Si ya no coinciden con el vencimiento actual, la marca queda A_REVISAR: «a revisar» (naranja),
 *    nunca «pagado», y no cuenta como pagado en ningún total ni en el cashflow. Una marca vigente cuyo vencimiento ya no
 *    existe (huérfana) también cuenta como «a revisar».
 *  - Reglas previas de la web (las mismas que la BD, antes de escribir): fecha de pago no posterior a hoy (Madrid); sin
 *    fecha o sin importe no se marca; confirmar domiciliados solo lo ya vencido y con fecha de pago = fecha de vencimiento.
 *
 * Estados (por vencimiento):
 *   PENDIENTE             no vencido y sin marca (también sin fecha: no se puede afirmar que haya vencido).
 *   VENCIDO_SIN_PAGAR     vencido, forma no domiciliada (TRANSFERENCIA, EFECTIVO, COMPENSACION_ABONO o sin
 *                         determinar por falta de CIF) y sin marca. Rojo.
 *   DOMICILIADO_PREVISTO  vencido, forma DOMICILIACION y sin marca. Color propio (no rojo).
 *   PAGADO_MANUAL         con marca vigente que coincide con el vencimiento: «pagado (marcado a mano)», fecha y forma.
 *   A_REVISAR             con marca vigente cuya fecha o importe copiados ya no coinciden con el vencimiento. Naranja.
 *   PAGADO_BANCO          M55-web: el banco F2 da PAGADO_BANCO (cf_banco_pagos_vencimiento): «Pagado según banco»,
 *                         verde. Manda sobre la marca manual (decisión de Pío, 29/12/2026) y no se ofrece marcar.
 *   BANCO_A_REVISAR       M55-web: el banco da PAGADO_BANCO_A_REVISAR (la fecha o el importe de hoy no son los copiados
 *                         al casar, o el vencimiento ya no existe): naranja, nunca pagado (tampoco con marca manual).
 *   FUERA_DEL_BANCO       H7-S4: factura con la marca S4 y el CIF de Fedefarma (esFueraDelBanco): «No pasa por banco»,
 *                         gris; manda sobre todo lo anterior. Ni suma ni resta en ningún total (tampoco con importe
 *                         negativo), fuera de los avisos y no se marca. M55-web: también si el banco da FUERA_DEL_BANCO.
 * M55-web, aviso marca manual / banco (lo calcula la web por (factura_id, orden)): MARCA_SIN_PAGO_BANCO (marca vigente y
 * el banco da VENCIDO_SIN_CARGO), FECHA_PAGO_DISTINTA (marca vigente y PAGADO_BANCO con otra fecha que fecha_cargo) y
 * MARCA_BANCO_A_REVISAR (marca vigente y PAGADO_BANCO_A_REVISAR; decisión de Pío del 30/12/2026). Con PENDIENTE, AMBIGUO,
 * REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO, FUERA_DEL_EXTRACTO o sin fila del banco no se avisa. Las marcas
 * manuales existentes quedan como histórico.
 * Vencido = fecha de vencimiento anterior a hoy (el mismo día aún no ha vencido).
 *
 * Totales (por semana ISO o por mes): cargos menos abonos (neto = Σ cargos − Σ |abonos|), por estado. Importe ausente
 * (null) nunca suma: se cuenta en «importe pendiente». Sentido no documentado nunca suma (regla H4c-2 de Pío): se cuenta
 * aparte. H6-3: un cargo con importe negativo tampoco suma («importe negativo: revisar»); un abono vencido sin marca es
 * ABONO_PENDIENTE_COMPENSAR (azul) y, al marcarlo, «compensado / cobrado (marcado a mano)».
 *
 * Solo sintaxis TypeScript borrable.
 */
import { PATRON_CIF_FILA, cifParaGuardar, normalizarCifComparable } from '../cashflow/cif_fila.ts';
import { TEXTO_FUERA_DEL_BANCO, avisoAbonoVisible, sumaConocida, type AbonosDermofarm, type BancoF2, type BancoVencimiento, type EstadoBancoF2, type EstadoPago, type EstadoSinCasar, type MotivoBanco, type MotivoSinCasar, type TipoExcepcionBanco, type Importe, type SentidoVencimiento, type VencimientoListado, type VencimientosDTO } from '../contrato.ts';

// ---------------------------------------------------------------------------
// Formas de pago
// ---------------------------------------------------------------------------

export const FORMAS_PAGO = ['DOMICILIACION', 'TRANSFERENCIA', 'EFECTIVO', 'COMPENSACION_ABONO'] as const;
export type FormaPago = (typeof FORMAS_PAGO)[number];
/** Sin configuración para el CIF: domiciliación. */
export const FORMA_POR_DEFECTO: FormaPago = 'DOMICILIACION';
/** Factura sin CIF: forma sin determinar (a efectos de estado, como TRANSFERENCIA). */
export type FormaEfectiva = FormaPago | 'SIN_DETERMINAR';
export const TEXTO_FORMA: Readonly<Record<FormaEfectiva, string>> = {
  DOMICILIACION: 'Domiciliación', TRANSFERENCIA: 'Transferencia', EFECTIVO: 'Efectivo',
  COMPENSACION_ABONO: 'Compensación con abono', SIN_DETERMINAR: 'Sin determinar',
};

// ---------------------------------------------------------------------------
// Estados
// ---------------------------------------------------------------------------

export const ESTADOS_PAGO = ['PENDIENTE', 'VENCIDO_SIN_PAGAR', 'DOMICILIADO_PREVISTO', 'ABONO_PENDIENTE_COMPENSAR', 'A_REVISAR', 'PAGADO_MANUAL', 'PAGADO_BANCO', 'BANCO_A_REVISAR', 'FUERA_DEL_BANCO'] as const;
export type EstadoPagoVencimiento = (typeof ESTADOS_PAGO)[number];
/** Color de cada estado: los de la web más uno propio para lo domiciliado previsto (no rojo: no es una incidencia). */
export type ColorEstadoPago = 'azul' | 'rojo' | 'domiciliado' | 'naranja' | 'verde' | 'gris';
export interface DefinicionEstado { texto: string; color: ColorEstadoPago; implementado: boolean; descripcion: string }
export const DICCIONARIO_ESTADOS: Readonly<Record<EstadoPagoVencimiento, DefinicionEstado>> = {
  PENDIENTE: { texto: 'Pendiente', color: 'azul', implementado: true, descripcion: 'Aún no ha vencido y no tiene marca de pago.' },
  VENCIDO_SIN_PAGAR: { texto: 'Vencido sin pagar', color: 'rojo', implementado: true, descripcion: 'Ha vencido, no se paga por domiciliación y nadie lo ha marcado como pagado.' },
  DOMICILIADO_PREVISTO: { texto: 'Domiciliado previsto', color: 'domiciliado', implementado: true, descripcion: 'Ha vencido y se paga por domiciliación: el banco debería haberlo cargado. Confírmalo.' },
  // H6-3 (Marc): un abono vencido es dinero a favor: nunca rojo ni «domiciliado previsto».
  ABONO_PENDIENTE_COMPENSAR: { texto: 'Abono pendiente de compensar', color: 'azul', implementado: true, descripcion: 'Abono vencido sin marca: falta compensarlo o cobrarlo.' },
  // H6-REAL: la fecha o el importe del vencimiento han cambiado desde que se marcó (o el vencimiento ya no existe).
  A_REVISAR: { texto: 'a revisar', color: 'naranja', implementado: true, descripcion: 'Tiene marca de pago, pero la fecha o el importe del vencimiento han cambiado desde que se marcó: no cuenta como pagado. Revísala: anúlala y vuelve a marcar si procede.' },
  PAGADO_MANUAL: { texto: 'pagado (marcado a mano)', color: 'verde', implementado: true, descripcion: 'Marcado como pagado a mano, con fecha y forma.' },
  // M55-web (banco F2): manda sobre la marca manual; no se ofrece marcar.
  PAGADO_BANCO: { texto: 'Pagado según banco', color: 'verde', implementado: true, descripcion: 'El banco tiene el cargo casado con este vencimiento: manda sobre la marca manual. No se marca.' },
  BANCO_A_REVISAR: { texto: 'banco: a revisar', color: 'naranja', implementado: true, descripcion: 'Un reproceso del banco ha cambiado la fecha o el importe que se copiaron al casar: no cuenta como pagado. Revísalo en la bandeja del banco.' },
  // H7-S4 (CITA_FUERA_DEL_BANCO): liquidación de intereses de capital de Fedefarma: se queda en el capital social.
  FUERA_DEL_BANCO: { texto: TEXTO_FUERA_DEL_BANCO, color: 'gris', implementado: true, descripcion: 'Liquidación de intereses de capital de Fedefarma: se queda en el capital social, no pasa por el banco. No suma ni resta en los totales ni en el cashflow, y no se marca.' },
};
/** Estados que la pantalla puede asignar (todos implementados desde M55-web). */
export const ESTADOS_IMPLEMENTADOS = ESTADOS_PAGO.filter((e) => DICCIONARIO_ESTADOS[e].implementado);
/** Estados que cuentan como pagado (nunca A_REVISAR). */
export function esPagado(e: EstadoPagoVencimiento): boolean {
  return e === 'PAGADO_MANUAL' || e === 'PAGADO_BANCO';
}

export const TEXTO_SENTIDO: Readonly<Record<SentidoVencimiento, string>> = { CARGO: 'Cargo', ABONO: 'Abono', NO_DOCUMENTADO: 'No documentado' };

/** H6-REAL: REAL sin CF_PAGOS_USER / CF_PAGOS_PASSWORD: la pantalla funciona en solo lectura. */
export const MENSAJE_FALTA_CREDENCIAL_PAGOS = 'Falta configurar la credencial de pagos';
/**
 * Máximo de vencimientos por petición de marcado: cada uno viaja como { factura_id, orden } (≈ 56 bytes) y el cuerpo de
 * la petición está limitado a 4 KB.
 */
export const MAX_VENCIMIENTOS_PETICION = 60;

// ---------------------------------------------------------------------------
// Fechas (ISO YYYY-MM-DD, sin zona)
// ---------------------------------------------------------------------------

export function esFechaIso(v: unknown): v is string {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
}
export function sumarDiasIso(iso: string, n: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export function lunesIso(iso: string): string {
  const d = new Date(`${iso}T00:00:00Z`);
  return sumarDiasIso(iso, -((d.getUTCDay() + 6) % 7));
}
function finDeMes(ym: string): string {
  const [a, m] = ym.split('-').map(Number);
  return new Date(Date.UTC(a, m, 0)).toISOString().slice(0, 10);
}
const fechaDe = (v: { fecha_vencimiento: string | null }) => v.fecha_vencimiento?.slice(0, 10) ?? null;

/** Hoy en Madrid (la regla de la BD: fecha de pago no posterior a hoy en Europe/Madrid). */
export function hoyMadrid(ahora: Date = new Date()): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit' }).format(ahora);
}

// ---------------------------------------------------------------------------
// Identificación del vencimiento: (factura_id, orden)
// ---------------------------------------------------------------------------

export interface IdVencimiento { factura_id: string; orden: number }
/** Clave interna de un vencimiento (selección, mapas de marcas). */
export function claveVencimiento(factura_id: string, orden: number): string {
  return `${factura_id}#${orden}`;
}
/** Clave de una fila; null si no tiene orden válido (no se puede marcar). */
export function claveDe(v: { factura_id: string; orden: number | null }): string | null {
  return v.orden !== null && Number.isSafeInteger(v.orden) && v.orden > 0 ? claveVencimiento(v.factura_id, v.orden) : null;
}

/** Por qué un vencimiento no se puede marcar (regla previa de la web; la BD también lo impide). */
export type MotivoNoMarcable = 'SIN_ORDEN' | 'SIN_FECHA' | 'SIN_IMPORTE' | 'FUERA_DEL_BANCO' | 'ABONO_APLICADO' | 'PAGADO_BANCO';
export const TEXTO_NO_MARCABLE: Readonly<Record<MotivoNoMarcable, string>> = {
  SIN_ORDEN: 'no tiene número de orden en su factura: no se puede marcar',
  SIN_FECHA: 'no tiene fecha de vencimiento: no se puede marcar hasta que la tenga',
  SIN_IMPORTE: 'no tiene importe (importe pendiente): no se puede marcar hasta que se complete',
  FUERA_DEL_BANCO: 'no pasa por el banco: no se marca',
  ABONO_APLICADO: 'abono aplicado a su cargo del día: se compensa al marcar el cargo',
  PAGADO_BANCO: 'pagado según banco: no se marca',
};
export const TEXTO_NO_MARCABLE_PLURAL: Readonly<Record<MotivoNoMarcable, string>> = {
  SIN_ORDEN: 'no tienen número de orden en su factura: no se pueden marcar',
  SIN_FECHA: 'no tienen fecha de vencimiento: no se pueden marcar hasta que la tengan',
  SIN_IMPORTE: 'no tienen importe (importe pendiente): no se pueden marcar hasta que se complete',
  FUERA_DEL_BANCO: 'no pasan por el banco: no se marcan',
  ABONO_APLICADO: 'son abonos aplicados a su cargo del día: se compensan al marcar el cargo',
  PAGADO_BANCO: 'están pagados según el banco: no se marcan',
};
/** M55-web: el banco F2 da el vencimiento por pagado (PAGADO_BANCO): manda sobre la marca y no se ofrece marcar. */
export function esPagadoBanco(v: Pick<VencimientoListado, 'banco'>): boolean {
  return v.banco?.estado === 'PAGADO_BANCO';
}
/** H7-S4: el vencimiento no pasa por el banco (esFueraDelBanco del contrato). */
export function esFueraDelBancoV(v: Pick<VencimientoListado, 'fuera_del_banco'>): boolean {
  return v.fuera_del_banco === true;
}
/** M56B: fila de un abono de Dermofarm aplicado a su cargo del día (cf_vencimientos_con_abonos). */
export function esAbonoAplicado(v: Pick<VencimientoListado, 'origen'>): boolean {
  return v.origen === 'APLICACION_ABONO';
}
/** M56B: cargo o abono de un día con neto negativo: fuera del saldo y de los totales hasta revisarlo (aviso naranja). */
export function esNetoNegativoAbono(v: Pick<VencimientoListado, 'abono_neto_negativo'>): boolean {
  return v.abono_neto_negativo === true;
}
export const TEXTO_NETO_NEGATIVO_ABONO = 'neto negativo tras los abonos: revisar (fuera de los totales)';
export function motivoNoMarcable(v: Pick<VencimientoListado, 'factura_id' | 'orden' | 'fecha_vencimiento' | 'importe' | 'fuera_del_banco' | 'origen' | 'banco'>): MotivoNoMarcable | null {
  if (esFueraDelBancoV(v)) return 'FUERA_DEL_BANCO';
  if (esAbonoAplicado(v)) return 'ABONO_APLICADO';
  if (esPagadoBanco(v)) return 'PAGADO_BANCO';
  if (claveDe(v) === null) return 'SIN_ORDEN';
  if (fechaDe(v) === null) return 'SIN_FECHA';
  if (v.importe === null) return 'SIN_IMPORTE';
  return null;
}

// ---------------------------------------------------------------------------
// Forma efectiva y estado
// ---------------------------------------------------------------------------

/** H7-LAB-1c: CIF ya normalizado y con el formato del CHECK de la migración 54 (= PATRON_CIF_FILA de la 51). */
export function esCifComparable(v: unknown): v is string {
  return typeof v === 'string' && PATRON_CIF_FILA.test(v);
}
/** H7-LAB-1c: CIF que se guarda (cifParaGuardar: normalizarCifComparable + formato de la 54); null si no cumple. */
export function normalizarCifPago(v: string): string | null {
  return cifParaGuardar(v);
}

/** H7-LAB-1c: formas vigentes por CIF normalizado (normalizarCifComparable); si dos coinciden, la primera (con aviso:
 *  cifDuplicadosFormas). */
export function formasPorCifNormalizado(formas: ReadonlyMap<string, FormaPago>): Map<string, FormaPago> {
  const m = new Map<string, FormaPago>();
  for (const [k, f] of formas) { const c = normalizarCifComparable(k); if (c !== null && !m.has(c)) m.set(c, f); }
  return m;
}

/** Dos o más formas vigentes con el mismo CIF normalizado (p. ej. «A50004324» y «ESA50004324»). */
export interface CifDuplicadoForma {
  /** CIF normalizado común. */
  cif: string;
  /** CIF tal como están guardados, en el orden de lectura. */
  guardados: string[];
  /** Forma de cada guardado (mismo orden). */
  formas: FormaPago[];
  /** La que se aplica (la primera, formasPorCifNormalizado). */
  aplicada: FormaPago;
  /** true si no todas son la misma forma (la elección cambia el estado de los vencimientos). */
  distintas: boolean;
}
/** Aviso de CIF duplicado: formas vigentes que dan el mismo CIF normalizado. Vacío si no hay ninguno. */
export function cifDuplicadosFormas(formas: ReadonlyMap<string, FormaPago>): CifDuplicadoForma[] {
  const g = new Map<string, [string, FormaPago][]>();
  for (const [k, f] of formas) { const c = normalizarCifComparable(k); if (c !== null) g.set(c, [...(g.get(c) ?? []), [k, f]]); }
  return [...g.entries()].filter(([, xs]) => xs.length > 1).map(([cif, xs]) => ({
    cif, guardados: xs.map(([k]) => k), formas: xs.map(([, f]) => f), aplicada: xs[0][1], distintas: new Set(xs.map(([, f]) => f)).size > 1,
  })).sort((a, b) => a.cif.localeCompare(b.cif));
}
/** Texto del aviso de un CIF duplicado. */
export function textoCifDuplicado(d: CifDuplicadoForma): string {
  const lista = d.guardados.map((k, i) => `${k} (${TEXTO_FORMA[d.formas[i]].toLowerCase()})`).join(', ');
  return `CIF ${d.cif} configurado ${d.guardados.length} veces: ${lista}. `
    + (d.distintas ? `Se aplica ${TEXTO_FORMA[d.aplicada].toLowerCase()}; revisa cuál es la buena.` : 'Misma forma de pago; conviene dejar solo una.');
}

export interface FormaResuelta { forma: FormaEfectiva; por_defecto: boolean; sin_cif: boolean }
/** Forma de un CIF: la configurada vigente; si no hay, DOMICILIACION; sin CIF, sin determinar. H7-LAB-1c: por CIF
 *  normalizado (normalizarCifComparable) en los dos lados. */
export function formaEfectiva(cif: string | null, formas: ReadonlyMap<string, FormaPago>): FormaResuelta {
  const c = normalizarCifComparable(cif);
  if (c === null) return { forma: 'SIN_DETERMINAR', por_defecto: false, sin_cif: true };
  const f = formasPorCifNormalizado(formas).get(c);
  return f === undefined ? { forma: FORMA_POR_DEFECTO, por_defecto: true, sin_cif: false } : { forma: f, por_defecto: false, sin_cif: false };
}

/** true si la fecha de vencimiento es anterior a hoy. Sin fecha: false (no se afirma que haya vencido). */
export function estaVencido(fecha: string | null, hoy: string): boolean {
  return fecha !== null && fecha.slice(0, 10) < hoy;
}

/**
 * Estado de un vencimiento. Sin determinar (sin CIF) cuenta como no domiciliado: rojo si ha vencido.
 * H6-3: un ABONO vencido sin marca es ABONO_PENDIENTE_COMPENSAR (nunca VENCIDO_SIN_PAGAR ni DOMICILIADO_PREVISTO).
 * H6-REAL: con marca que ya no coincide con el vencimiento (revisar), A_REVISAR.
 */
export function estadoPago(fecha: string | null, forma: FormaEfectiva, marcado: boolean, hoy: string,
  sentido: SentidoVencimiento = 'CARGO', revisar = false, fueraDelBanco = false, banco: EstadoBancoF2 | null = null): EstadoPagoVencimiento {
  // H7-S4: no pasa por el banco: siempre FUERA_DEL_BANCO (gris), con cualquier fecha, sentido, importe o marca.
  if (fueraDelBanco || banco === 'FUERA_DEL_BANCO') return 'FUERA_DEL_BANCO';
  // M55-web: manda el banco sobre la marca manual; lo que el banco tiene a revisar nunca cuenta como pagado.
  if (banco === 'PAGADO_BANCO') return 'PAGADO_BANCO';
  if (banco === 'PAGADO_BANCO_A_REVISAR') return 'BANCO_A_REVISAR';
  if (marcado) return revisar ? 'A_REVISAR' : 'PAGADO_MANUAL';
  if (!estaVencido(fecha, hoy)) return 'PENDIENTE';
  if (sentido === 'ABONO') return 'ABONO_PENDIENTE_COMPENSAR';
  return forma === 'DOMICILIACION' ? 'DOMICILIADO_PREVISTO' : 'VENCIDO_SIN_PAGAR';
}

/** H6-3: texto del estado; un abono marcado es «compensado / cobrado (marcado a mano)». */
export const TEXTO_ABONO_COMPENSADO = 'compensado / cobrado (marcado a mano)';
/** M56B: abono aplicado cuyo cargo del día está pagado. */
export const TEXTO_ABONO_APLICADO_COMPENSADO = 'compensado con el pago del cargo';
export function textoEstadoPago(estado: EstadoPagoVencimiento, sentido: SentidoVencimiento, aplicado = false): string {
  // M55-web: un abono aplicado cuyo cargo está pagado según banco también se compensa con el pago del cargo.
  if (aplicado && sentido === 'ABONO' && esPagado(estado)) return TEXTO_ABONO_APLICADO_COMPENSADO;
  if (estado === 'PAGADO_MANUAL' && sentido === 'ABONO') return TEXTO_ABONO_COMPENSADO;
  return DICCIONARIO_ESTADOS[estado].texto;
}

/** H6-3: forma por defecto al marcar: la del proveedor; un abono, COMPENSACION_ABONO. */
export function formaPorDefectoMarca(x: Pick<FilaVencimientoPago, 'sentido' | 'forma_pago'>): FormaEfectiva {
  return x.sentido === 'ABONO' ? 'COMPENSACION_ABONO' : x.forma_pago;
}

/** H6-3: cargo con importe negativo (sentido CARGO por la regla de Pío): aviso y fuera de los totales. */
export function esCargoNegativo(x: Pick<FilaVencimientoPago, 'sentido' | 'importe'>): boolean {
  return x.sentido === 'CARGO' && x.importe !== null && x.importe < 0;
}
export const TEXTO_CARGO_NEGATIVO = 'importe negativo: revisar';

// ---------------------------------------------------------------------------
// Marcas y configuración
// ---------------------------------------------------------------------------

export type OrigenMarca = 'MANUAL' | 'DOMICILIADOS';
export const ORIGENES_MARCA: readonly OrigenMarca[] = ['MANUAL', 'DOMICILIADOS'];
export interface MarcaPago {
  marca_id: string;
  farmacia: string;
  factura_id: string;
  vencimiento_orden: number;
  /** Copiados del vencimiento al marcar (trigger de la BD; la web no los envía). */
  fecha_vencimiento: string;
  importe: number;
  fecha_pago: string;
  forma: FormaPago;
  /** MANUAL = «Marcar pagado»; DOMICILIADOS = «Confirmar domiciliados». */
  origen: OrigenMarca;
  anulada: boolean;
  creada_at: string;
  /** Autor (historial). null si no consta en el historial leído. */
  creada_por: string | null;
  anulada_at: string | null;
  anulada_por: string | null;
}
export interface FormaProveedor {
  cif: string;
  forma: FormaPago;
  anulada: boolean;
  creada_at: string;
  creada_por: string;
  anulada_at: string | null;
  anulada_por: string | null;
}
export type AccionPago = 'MARCA' | 'ANULA_MARCA' | 'FORMA' | 'FORMA_POR_DEFECTO';
export interface EventoPago {
  evento_id: number;
  accion: AccionPago;
  autor: string;
  at: string;
  factura_id: string | null;
  vencimiento_orden: number | null;
  marca_id: string | null;
  cif: string | null;
  fecha_pago: string | null;
  forma: FormaPago | null;
  forma_anterior: FormaPago | null;
  origen: OrigenMarca | null;
}

export type DiferenciaMarca = 'FECHA' | 'IMPORTE';
/**
 * Diferencias entre lo copiado en la marca y el vencimiento actual (A_REVISAR si hay alguna). Fecha: día; importe: al
 * céntimo. Un vencimiento que ahora no tiene fecha o importe también difiere.
 */
export function diferenciasMarca(m: Pick<MarcaPago, 'fecha_vencimiento' | 'importe'>, v: Pick<VencimientoListado, 'fecha_vencimiento' | 'importe'>): DiferenciaMarca[] {
  const d: DiferenciaMarca[] = [];
  if (fechaDe(v) !== m.fecha_vencimiento.slice(0, 10)) d.push('FECHA');
  if (v.importe === null || Math.round(v.importe * 100) !== Math.round(m.importe * 100)) d.push('IMPORTE');
  return d;
}

/** Marca vigente mostrada en la fila (con lo que tenía el vencimiento al marcarla). */
export interface MarcaVista extends Pick<MarcaPago, 'marca_id' | 'fecha_pago' | 'forma' | 'origen' | 'creada_at' | 'creada_por' | 'fecha_vencimiento' | 'importe'> {
  /** Vacío = coincide con el vencimiento actual; si no, A_REVISAR. */
  diferencias: DiferenciaMarca[];
}
const vistaMarca = (m: MarcaPago, diferencias: DiferenciaMarca[]): MarcaVista => ({
  marca_id: m.marca_id, fecha_pago: m.fecha_pago, forma: m.forma, origen: m.origen, creada_at: m.creada_at, creada_por: m.creada_por,
  fecha_vencimiento: m.fecha_vencimiento, importe: m.importe, diferencias,
});

export interface FilaVencimientoPago extends VencimientoListado {
  /** (factura_id, orden) como texto; null si el vencimiento no tiene orden (no se puede marcar). */
  clave: string | null;
  /** Regla previa de la web: sin orden, sin fecha o sin importe no se marca. */
  no_marcable: MotivoNoMarcable | null;
  estado_pago: EstadoPagoVencimiento;
  forma_pago: FormaEfectiva;
  /** true si el CIF no tiene configuración (DOMICILIACION por defecto). */
  forma_por_defecto: boolean;
  /** Factura sin CIF: forma sin determinar; se trata como TRANSFERENCIA (rojo si vence) con aviso «sin CIF». */
  sin_cif: boolean;
  vencido: boolean;
  marca: MarcaVista | null;
  /** H6-3: sentido CARGO con importe negativo: aviso «importe negativo: revisar» y fuera de los totales. */
  cargo_negativo: boolean;
  /** M56B: abono aplicado con su cargo del día pagado: fecha de pago del cargo (Cashflow). Ausente en los demás. */
  fecha_pago_cargo?: string;
  /** M55-web: la marca manual vigente no coincide con el banco F2 (aviso naranja). Ausente = sin aviso. */
  aviso_banco?: AvisoBanco;
}

/** M55-web: aviso de marca manual distinta del banco (lo calcula la web; la base no lo da). */
export const AVISOS_BANCO = ['MARCA_SIN_PAGO_BANCO', 'FECHA_PAGO_DISTINTA', 'MARCA_BANCO_A_REVISAR'] as const;
export type AvisoBanco = (typeof AVISOS_BANCO)[number];
/**
 * MARCA_SIN_PAGO_BANCO: hay marca vigente y el banco da VENCIDO_SIN_CARGO. FECHA_PAGO_DISTINTA: hay marca vigente y el
 * banco da PAGADO_BANCO con otra fecha que fecha_cargo. MARCA_BANCO_A_REVISAR: hay marca vigente y el banco da
 * PAGADO_BANCO_A_REVISAR (decisión de Pío, 30/12/2026). Cualquier otro estado del banco (PENDIENTE, AMBIGUO,
 * REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO, FUERA_DEL_EXTRACTO), sin marca o sin fila del banco: sin aviso.
 */
export function avisoBanco(m: Pick<MarcaPago, 'fecha_pago'> | null, b: Pick<BancoVencimiento, 'estado' | 'fecha_cargo'> | undefined): AvisoBanco | null {
  if (m === null || b === undefined) return null;
  if (b.estado === 'VENCIDO_SIN_CARGO') return 'MARCA_SIN_PAGO_BANCO';
  if (b.estado === 'PAGADO_BANCO' && b.fecha_cargo !== null && b.fecha_cargo.slice(0, 10) !== m.fecha_pago.slice(0, 10)) return 'FECHA_PAGO_DISTINTA';
  if (b.estado === 'PAGADO_BANCO_A_REVISAR') return 'MARCA_BANCO_A_REVISAR';
  return null;
}
export const TEXTO_AVISO_BANCO: Readonly<Record<AvisoBanco, string>> = {
  MARCA_SIN_PAGO_BANCO: 'marcado a mano, pero el banco no tiene el cargo (vencido sin cargo): revisar',
  FECHA_PAGO_DISTINTA: 'marcado a mano con otra fecha que la del cargo del banco: manda el banco',
  MARCA_BANCO_A_REVISAR: 'marcado a mano, y el pago del banco está a revisar: no cuenta como pagado',
};
/** M55-web: motivos de cf_banco_pagos_vencimiento y de la bandeja (contrato §1 y §5), en palabras. */
export const TEXTO_MOTIVO_BANCO: Readonly<Record<MotivoBanco | 'SIN_VENCIMIENTO' | 'IMPORTE_NO_CUADRA' | 'INGRESO_CON_VENCIMIENTO_NEGATIVO', string>> = {
  ABONO_NO_DESCONTADO: 'el banco cobró la factura entera: el abono sigue pendiente',
  FECHA_O_IMPORTE_CAMBIADO: 'la fecha o el importe de hoy no son los de cuando casó',
  VENCIMIENTO_YA_NO_EXISTE: 'el vencimiento ya no existe',
  VARIAS_SOLUCIONES: 'varias soluciones posibles: no se elige',
  POSIBLE_TRANSFERENCIA: 'posible transferencia con el importe exacto',
  S4_CAPITAL_SOCIAL: 'capital social S4 de Fedefarma (no pasa por banco)',
  NETO_NEGATIVO_REVISAR: 'factura menos abono negativo: no se espera cargo',
  SIN_VENCIMIENTO: 'cargo de proveedor sin vencimiento que case',
  IMPORTE_NO_CUADRA: 'hay un grupo de vencimientos, pero el importe no es exacto',
  // 58e0fbd (Pío 30/12): la casación es solo de cargos; esos vencimientos siguen pendientes.
  INGRESO_CON_VENCIMIENTO_NEGATIVO: 'ingreso del proveedor que casaría con vencimientos negativos: no se casa; siguen pendientes',
};
/** M55-web: el banco F2 de la fila (texto y color) si su estado no es ya el estado de pago (PAGADO_BANCO y FUERA_DEL_BANCO). */
export const TEXTO_ESTADO_BANCO: Readonly<Record<EstadoBancoF2, { texto: string; color: ColorEstadoPago }>> = {
  PAGADO_BANCO: { texto: 'banco: pagado', color: 'verde' },
  PAGADO_BANCO_A_REVISAR: { texto: 'banco: a revisar', color: 'naranja' },
  PENDIENTE: { texto: 'banco: pendiente', color: 'azul' },
  VENCIDO_SIN_CARGO: { texto: 'banco: vencido sin cargo', color: 'naranja' },
  AMBIGUO: { texto: 'banco: ambiguo', color: 'naranja' },
  REVISAR_TRANSFERENCIA: { texto: 'banco: revisar transferencia', color: 'naranja' },
  FUERA_DEL_BANCO: { texto: 'banco: no pasa por banco', color: 'gris' },
  NETO_NEGATIVO: { texto: 'banco: neto negativo', color: 'naranja' },
  FUERA_DEL_EXTRACTO: { texto: 'banco: fuera del extracto', color: 'gris' },
};
/** M55-web: bandeja de excepciones del banco (cf_banco_excepciones): texto y color por tipo (lista cerrada). */
export const TEXTO_TIPO_EXCEPCION_BANCO: Readonly<Record<TipoExcepcionBanco, { texto: string; color: ColorEstadoPago }>> = {
  CARGO_SIN_VENCIMIENTO: { texto: 'Cargo sin vencimiento', color: 'naranja' },
  VENCIDO_SIN_CARGO: { texto: 'Vencido sin cargo', color: 'rojo' },
  REVISAR_TRANSFERENCIA: { texto: 'Revisar transferencia', color: 'naranja' },
  FUERA_DEL_BANCO: { texto: 'No pasa por banco', color: 'gris' },
  // 58e0fbd: AMBIGUO con 1 o más candidatos (con uno, la duda es qué vencimientos forman el cargo): no «varios cargos».
  AMBIGUO: { texto: 'Ambiguo (no se elige en silencio)', color: 'naranja' },
  INGRESO_CON_VENCIMIENTO_NEGATIVO: { texto: 'Ingreso con vencimiento negativo', color: 'naranja' },
  NETO_NEGATIVO: { texto: 'Neto negativo', color: 'naranja' },
  PAGADO_BANCO_A_REVISAR: { texto: 'Pagado a revisar', color: 'naranja' },
  ABONO_NO_DESCONTADO: { texto: 'Abono no descontado', color: 'naranja' },
  IMPORTE_NO_CUADRA: { texto: 'Importe no cuadra', color: 'naranja' },
};
/** M55-web: movimientos sin casar (cf_banco_movimientos_sin_casar): estado y motivo (listas cerradas). */
export const TEXTO_ESTADO_SIN_CASAR: Readonly<Record<EstadoSinCasar, string>> = { SIN_CASAR: 'Sin casar', AMBIGUO: 'Ambiguo' };
/**
 * Los de la bandeja (VARIAS_SOLUCIONES, SIN_VENCIMIENTO, IMPORTE_NO_CUADRA, INGRESO_CON_VENCIMIENTO_NEGATIVO) salen en
 * ella por cf_banco_excepciones; los
 * demás no piden mirada (contrato §3): gris, en la lista aparte.
 */
export const TEXTO_MOTIVO_SIN_CASAR: Readonly<Record<MotivoSinCasar, { texto: string; color: ColorEstadoPago }>> = {
  VARIAS_SOLUCIONES: { texto: 'varias soluciones posibles', color: 'naranja' },
  SIN_VENCIMIENTO: { texto: 'sin vencimiento', color: 'naranja' },
  IMPORTE_NO_CUADRA: { texto: 'importe no cuadra', color: 'naranja' },
  INGRESO_CON_VENCIMIENTO_NEGATIVO: { texto: 'ingreso con vencimiento negativo', color: 'naranja' },
  PRESTAMO_ALLIANCE: { texto: 'cuota del préstamo de Alliance (no es factura)', color: 'gris' },
  POR_CUENTA_DE_RITA: { texto: 'pago por cuenta de RITA', color: 'gris' },
  ANTERIOR_AL_CORTE: { texto: 'anterior al corte de la carga inicial', color: 'gris' },
  PROVEEDOR_SIN_VENCIMIENTOS: { texto: 'proveedor sin vencimientos en la base', color: 'gris' },
  INGRESO_DE_PROVEEDOR: { texto: 'ingreso de un proveedor', color: 'gris' },
};

/**
 * M56B: estado de un abono aplicado = el de su cargo del día (vencimientos de las facturas del cargo, misma fecha,
 * importe > 0): todos pagados → PAGADO_MANUAL «compensado con el pago del cargo» (fecha: la última de pago); si no, el
 * del primer cargo sin pagar. Nunca se marca por sí mismo. Sin cargo: falla cerrado.
 */
function heredarEstadoAbonos(fs: FilaVencimientoPago[]): FilaVencimientoPago[] {
  return fs.map((a) => {
    if (!esAbonoAplicado(a) || !a.abono_aplicado) return a;
    const ids = new Set(a.abono_aplicado.facturas_destino.map((d) => d.factura_id));
    const dia = fechaDe(a);
    const cargos = fs.filter((c) => !esAbonoAplicado(c) && ids.has(c.factura_id) && fechaDe(c) === dia && c.importe !== null && c.importe > 0);
    if (cargos.length === 0) throw new Error(`ABONO_SIN_CARGO: ${a.factura_id}`);
    const sinPagar = cargos.find((c) => !esPagado(c.estado_pago));
    if (sinPagar) return { ...a, estado_pago: sinPagar.estado_pago };
    // M55-web: un cargo pagado según banco lleva la fecha del cargo del banco (manda sobre la marca).
    const fechas = cargos.map((c) => (c.estado_pago === 'PAGADO_BANCO' ? c.banco?.fecha_cargo ?? null : c.marca?.fecha_pago ?? null))
      .filter((x): x is string => x !== null).sort();
    return { ...a, estado_pago: cargos[0].estado_pago, ...(fechas.length ? { fecha_pago_cargo: fechas[fechas.length - 1] } : {}) };
  });
}

/**
 * Filas de la pantalla: estado, forma y marca vigente de cada vencimiento (por factura_id + orden). No cambia importes
 * ni fechas. `marcas`: vigentes por clave.
 */
export function filasPagos(vs: readonly VencimientoListado[], formas: ReadonlyMap<string, FormaPago>,
  marcas: ReadonlyMap<string, MarcaPago>, hoy: string): FilaVencimientoPago[] {
  return heredarEstadoAbonos(vs.map((v): FilaVencimientoPago => {
    const f = formaEfectiva(v.proveedor_cif_comparable, formas);
    const clave = claveDe(v);
    const m = clave === null ? null : marcas.get(clave) ?? null;
    const dif = m === null ? [] : diferenciasMarca(m, v);
    const aviso = avisoBanco(m, v.banco);
    return {
      ...v,
      clave,
      no_marcable: motivoNoMarcable(v),
      estado_pago: estadoPago(v.fecha_vencimiento, f.forma, m !== null, hoy, v.sentido, dif.length > 0, esFueraDelBancoV(v), v.banco?.estado ?? null),
      ...(aviso ? { aviso_banco: aviso } : {}),
      // H7-S4: fuera de cualquier aviso (tampoco «importe negativo: revisar»).
      cargo_negativo: !esFueraDelBancoV(v) && esCargoNegativo(v),
      forma_pago: f.forma, forma_por_defecto: f.por_defecto, sin_cif: f.sin_cif,
      vencido: estaVencido(v.fecha_vencimiento, hoy),
      marca: m === null ? null : vistaMarca(m, dif),
    };
  }));
}

// ---------------------------------------------------------------------------
// Totales por semana y mes
// ---------------------------------------------------------------------------

export interface BloqueTotal {
  /** Cargos menos abonos. null si no hay ningún importe conocido (nunca 0 inventado). */
  neto: Importe;
  cargos: Importe;
  /** Suma de abonos en negativo (−|importe|). */
  abonos: Importe;
  /** Vencimientos que suman (importe conocido y sentido CARGO o ABONO). */
  vencimientos: number;
}
export interface TotalPeriodo {
  /** Lunes de la semana o YYYY-MM; null = vencimientos sin fecha. */
  clave: string | null;
  desde: string | null;
  hasta: string | null;
  vencimientos: number;
  /**
   * H6-6 (decisión de Marc): agrupación por ESTADO. «Falta por pagar» = PENDIENTE (no vencido, cualquier forma,
   * también domiciliación) + VENCIDO_SIN_PAGAR.
   */
  por_pagar: BloqueTotal;
  /** Solo DOMICILIADO_PREVISTO (domiciliado y ya vencido, sin marca). */
  domiciliado: BloqueTotal;
  /** PAGADO_MANUAL (y PAGADO_BANCO). Nunca A_REVISAR. */
  pagado: BloqueTotal;
  /** ABONO_PENDIENTE_COMPENSAR: aparte. */
  abonos: BloqueTotal;
  /** H6-REAL: A_REVISAR (marca que ya no coincide con el vencimiento): aparte, nunca como pagado. */
  revisar: BloqueTotal;
  /** Importe ausente: excluido de los totales. */
  sin_importe: number;
  /** Sentido no documentado con importe: excluido de los totales (no se sabe si es cargo o abono). */
  sentido_no_documentado: number;
  /** H6-3: cargos con importe negativo: excluidos de los totales («importe negativo: revisar»). */
  cargo_negativo: number;
  /** H7-S4: FUERA_DEL_BANCO (intereses de capital de Fedefarma): ni suman ni restan; solo se cuentan. */
  fuera_del_banco: number;
  /** M56B: cargos y abonos de Dermofarm de un día con neto negativo: fuera de los totales hasta revisarlo. */
  abono_neto_negativo: number;
}
export type FilaTotal = Pick<FilaVencimientoPago, 'fecha_vencimiento' | 'importe' | 'sentido' | 'estado_pago' | 'forma_pago' | 'abono_neto_negativo'>;
/** H7-S4: FUERA_DEL_BANCO no suma ni resta en ningún total ni cuenta en los avisos de lo que no suma. */
const enBanco = <T extends { estado_pago?: EstadoPagoVencimiento }>(x: T) => x.estado_pago !== 'FUERA_DEL_BANCO';
/** M56B: suma en los totales (en el banco y sin neto negativo de abonos). */
const sumable = <T extends { estado_pago?: EstadoPagoVencimiento; abono_neto_negativo?: boolean }>(x: T) => enBanco(x) && !esNetoNegativoAbono(x);
export type ExcluidosTotal = { sin_importe: number; sentido_no_documentado: number; cargo_negativo: number; fuera_del_banco: number; abono_neto_negativo: number };
/** Recuentos de lo que no suma en un total (siempre a la vista). H7-S4: los FUERA_DEL_BANCO, solo en fuera_del_banco.
 *  M56B: los de neto negativo tras abonos, solo en abono_neto_negativo. */
export function excluidosTotal(g0: readonly (Pick<FilaTotal, 'importe' | 'sentido'> & { estado_pago?: EstadoPagoVencimiento; abono_neto_negativo?: boolean })[]): ExcluidosTotal {
  const g = g0.filter(sumable);
  return {
    sin_importe: g.filter((x) => x.importe === null).length,
    sentido_no_documentado: g.filter((x) => x.importe !== null && x.sentido === 'NO_DOCUMENTADO').length,
    cargo_negativo: g.filter(esCargoNegativo).length,
    fuera_del_banco: g0.length - g0.filter(enBanco).length,
    abono_neto_negativo: g0.filter((x) => enBanco(x) && esNetoNegativoAbono(x)).length,
  };
}
export type Periodo = 'semana' | 'mes';

/**
 * Bloque de totales (regla única de H6, también para el calendario de H6-4): suman los importes conocidos de sentido
 * CARGO o ABONO, salvo los cargos con importe negativo; neto = Σ cargos − Σ |abonos|; null si no suma nada.
 */
export function bloqueTotal(fs: readonly FilaTotal[]): BloqueTotal {
  return bloque(fs);
}
function bloque(fs: readonly FilaTotal[]): BloqueTotal {
  const suman = fs.filter((x) => sumable(x) && x.importe !== null && x.sentido !== 'NO_DOCUMENTADO' && !esCargoNegativo(x));
  const cargos = sumaConocida(suman.filter((x) => x.sentido === 'CARGO').map((x) => x.importe)).suma;
  const abonos = sumaConocida(suman.filter((x) => x.sentido === 'ABONO').map((x) => -Math.abs(x.importe as number))).suma;
  const neto = sumaConocida([cargos, abonos].filter((x) => x !== null)).suma;
  return { neto, cargos, abonos, vencimientos: suman.length };
}

/**
 * Bloque al que va cada fila en los totales (H6-6: por estado; la misma regla en la cabecera de totales y en el resumen
 * del periodo del calendario). Cada vencimiento va a un solo bloque.
 */
export type Bloque = 'pagado' | 'domiciliado' | 'por_pagar' | 'abonos' | 'revisar' | 'fuera_banco';
export const BLOQUE_DE_ESTADO: Readonly<Record<EstadoPagoVencimiento, Bloque>> = {
  PAGADO_MANUAL: 'pagado', PAGADO_BANCO: 'pagado', DOMICILIADO_PREVISTO: 'domiciliado',
  PENDIENTE: 'por_pagar', VENCIDO_SIN_PAGAR: 'por_pagar', ABONO_PENDIENTE_COMPENSAR: 'abonos', A_REVISAR: 'revisar',
  // M55-web: lo que el banco tiene a revisar, con lo «a revisar» (nunca como pagado).
  BANCO_A_REVISAR: 'revisar',
  // H7-S4: bloque propio que nunca suma (bloque() los excluye); solo se cuenta.
  FUERA_DEL_BANCO: 'fuera_banco',
};
export function bloqueDe(x: Pick<FilaTotal, 'estado_pago'>): Bloque {
  return BLOQUE_DE_ESTADO[x.estado_pago];
}

/** Totales de un conjunto de filas (todo lo filtrado o un periodo). */
export function totalGeneral(g: readonly FilaTotal[]): Omit<TotalPeriodo, 'clave' | 'desde' | 'hasta'> {
  return {
    vencimientos: g.length,
    por_pagar: bloque(g.filter((x) => bloqueDe(x) === 'por_pagar')),
    domiciliado: bloque(g.filter((x) => bloqueDe(x) === 'domiciliado')),
    pagado: bloque(g.filter((x) => bloqueDe(x) === 'pagado')),
    abonos: bloque(g.filter((x) => bloqueDe(x) === 'abonos')),
    revisar: bloque(g.filter((x) => bloqueDe(x) === 'revisar')),
    ...excluidosTotal(g),
  };
}

/** Totales por semana (lunes a domingo) o por mes, en orden; los sin fecha, al final. */
export function totalesPorPeriodo(fs: readonly FilaTotal[], periodo: Periodo): TotalPeriodo[] {
  const grupos = new Map<string, FilaTotal[]>();
  for (const x of fs) {
    const f = fechaDe(x);
    const k = f === null ? '' : periodo === 'semana' ? lunesIso(f) : f.slice(0, 7);
    grupos.set(k, [...(grupos.get(k) ?? []), x]);
  }
  return [...grupos.entries()]
    .sort(([a], [b]) => (a === '' ? 1 : b === '' ? -1 : a.localeCompare(b)))
    .map(([k, g]) => ({
      clave: k === '' ? null : k,
      desde: k === '' ? null : periodo === 'semana' ? k : `${k}-01`,
      hasta: k === '' ? null : periodo === 'semana' ? sumarDiasIso(k, 6) : finDeMes(k),
      ...totalGeneral(g),
    }));
}

// ---------------------------------------------------------------------------
// Filtros (front y pruebas)
// ---------------------------------------------------------------------------

export const PERIODOS = [
  { clave: 'atrasados', texto: 'Atrasados' },
  { clave: 'semana', texto: 'Esta semana' },
  { clave: 'mes', texto: 'Este mes' },
  { clave: 'p30', texto: 'Próximos 30 días' },
  { clave: 'p60', texto: 'Próximos 60 días' },
  { clave: 'p90', texto: 'Próximos 90 días' },
  { clave: 'rango', texto: 'Rango' },
] as const;
export type ClavePeriodo = (typeof PERIODOS)[number]['clave'];

/**
 * Filtro de fecha. Atrasados = vencido y no pagado (A_REVISAR tampoco cuenta como pagado). Esta semana = lunes a domingo
 * de hoy. Este mes = el mes de hoy. Próximos N días = de hoy a hoy + N. Rango = desde/hasta inclusive (cualquiera puede
 * faltar). Sin fecha: fuera de cualquier filtro de fecha.
 */
export function cumplePeriodo(x: Pick<FilaVencimientoPago, 'fecha_vencimiento' | 'estado_pago'>, periodo: string, hoy: string,
  rango: { desde?: string; hasta?: string } = {}): boolean {
  if (periodo === '') return true;
  const f = fechaDe(x);
  if (f === null) return false;
  switch (periodo) {
    case 'atrasados': return f < hoy && !esPagado(x.estado_pago);
    case 'semana': { const l = lunesIso(hoy); return f >= l && f <= sumarDiasIso(l, 6); }
    case 'mes': return f.slice(0, 7) === hoy.slice(0, 7);
    case 'p30': return f >= hoy && f <= sumarDiasIso(hoy, 30);
    case 'p60': return f >= hoy && f <= sumarDiasIso(hoy, 60);
    case 'p90': return f >= hoy && f <= sumarDiasIso(hoy, 90);
    case 'rango': return (!esFechaIso(rango.desde) || f >= rango.desde) && (!esFechaIso(rango.hasta) || f <= rango.hasta);
    default: return true;
  }
}

/** Minúsculas y sin acentos. */
export function textoPlano(s: string): string {
  return s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
}

/** Búsqueda por proveedor (nombre comercial, razón social, literal), CIF (también con guiones o puntos) o nº de factura. */
export function cumpleBusquedaPago(x: Pick<FilaVencimientoPago, 'proveedor_comercial' | 'proveedor_razon_social' | 'proveedor' | 'proveedor_cif_comparable' | 'numero_factura'>, q: string): boolean {
  if (q.trim() === '') return true;
  const cifQ = q.toUpperCase().replace(/[^A-Z0-9]/g, '');
  if (cifQ.length >= 5 && /\d/.test(cifQ) && x.proveedor_cif_comparable?.includes(cifQ)) return true;
  const texto = textoPlano([x.proveedor_comercial ?? '', x.proveedor_razon_social ?? '', x.proveedor ?? '',
    x.proveedor_cif_comparable ?? '', x.numero_factura ?? ''].join(' '));
  return textoPlano(q).split(/\s+/).every((p) => texto.includes(p));
}

// ---------------------------------------------------------------------------
// DTO de la pantalla
// ---------------------------------------------------------------------------

export interface ProveedorPagoVista {
  cif: string;
  nombre: string;
  razon_social: string | null;
  forma: FormaPago;
  por_defecto: boolean;
  vencimientos: number;
  sin_pagar: number;
}
export interface EventoPagoVista extends EventoPago {
  /** Sentido del vencimiento (H6-3: un abono se «compensa / cobra»). */
  sentido: SentidoVencimiento | null;
  numero_factura: string | null;
  fecha_vencimiento: string | null;
  proveedor_nombre: string | null;
}
/** H6-REAL: marca vigente sin vencimiento actual (factura_id + orden ya no existe): cuenta como «a revisar». */
export interface MarcaHuerfana extends MarcaVista {
  factura_id: string;
  vencimiento_orden: number;
  /** De otro vencimiento de la misma factura, si queda alguno; si no, null. */
  numero_factura: string | null;
  proveedor_nombre: string | null;
}
export interface PantallaVencimientosDTO {
  farmacia: string;
  generado_at: string;
  /** Fecha de referencia de los estados (REAL: hoy en Madrid; FIXTURES: la de la semilla). */
  hoy: string;
  modo: 'FIXTURES' | 'REAL';
  /** true si se puede marcar, anular y cambiar formas; false en REAL sin la credencial de pagos (solo lectura). */
  marcas_disponibles: boolean;
  /** Por qué no se puede escribir (mensaje llano); null si se puede. */
  mensaje_escritura: string | null;
  filas: FilaVencimientoPago[];
  /** Marcas vigentes cuyo vencimiento ya no existe: a revisar. */
  marcas_huerfanas: MarcaHuerfana[];
  /** Vencimientos A_REVISAR + marcas huérfanas. */
  a_revisar: number;
  proveedores: ProveedorPagoVista[];
  sin_cif: { vencimientos: number };
  /** Formas vigentes con el mismo CIF normalizado: aviso (se aplica la primera). Vacío si no hay. */
  cif_duplicados: CifDuplicadoForma[];
  historial: EventoPagoVista[];
  /** Banco: sin datos bancarios en esta fase (gris). */
  pago: EstadoPago;
  /** M56B: abonos de Dermofarm que no restan (REVISION naranja, SIN_FACTURA_PENDIENTE gris) y avisos de reasignación
   *  visibles hoy (hasta que vence el cargo afectado). Ausente si no hay ninguno. */
  abonos_dermofarm?: AbonosDermofarm;
  /** M55-web: banco F2 (no desplegado, o extracto, excepciones y movimientos sin casar). Ausente = DTO anteriores. */
  banco_f2?: BancoF2;
}

export interface FuentePagos {
  hoy: string;
  formas: ReadonlyMap<string, FormaPago>;
  /** Marcas vigentes por clave (factura_id#orden). */
  marcas: ReadonlyMap<string, MarcaPago>;
  historial: readonly EventoPago[];
}
export function fuenteVacia(hoy: string): FuentePagos {
  return { hoy, formas: new Map(), marcas: new Map(), historial: [] };
}

const nombreFila = (v: Pick<VencimientoListado, 'proveedor_comercial' | 'proveedor_razon_social' | 'proveedor'>) =>
  v.proveedor_comercial ?? v.proveedor_razon_social ?? v.proveedor ?? 'Proveedor sin identificar';

/**
 * Construye la pantalla a partir del contrato `vencimientos` y de las marcas y formas. fuente null = sin marcas ni
 * formas (pruebas), con la fecha de referencia `opciones.hoy`.
 */
export function construirPantalla(dto: VencimientosDTO, f: FuentePagos | null,
  opciones: { modo: 'FIXTURES' | 'REAL'; hoy?: string; mensajeEscritura?: string | null }): PantallaVencimientosDTO {
  if (f === null && !esFechaIso(opciones.hoy)) throw new Error('PANTALLA_SIN_FECHA_DE_REFERENCIA');
  const fuente = f ?? fuenteVacia(opciones.hoy as string);
  const hoy = fuente.hoy;
  // Orden de la lista: fecha de vencimiento (sin fecha, al final), nº de factura y orden del vencimiento.
  const filas = filasPagos(dto.vencimientos, fuente.formas, fuente.marcas, hoy)
    .map((f, i) => ({ f, i }))
    .sort((a, b) => (fechaDe(a.f) ?? '9999').localeCompare(fechaDe(b.f) ?? '9999')
      || (a.f.numero_factura ?? '').localeCompare(b.f.numero_factura ?? '') || (a.f.orden ?? 0) - (b.f.orden ?? 0) || a.i - b.i)
    .map((x) => x.f);
  const porCif = new Map<string, FilaVencimientoPago[]>();
  // H7-LAB-1c: un proveedor por CIF normalizado (con o sin «ES» es el mismo).
  for (const f of filas) {
    const c = normalizarCifComparable(f.proveedor_cif_comparable);
    if (c !== null) porCif.set(c, [...(porCif.get(c) ?? []), f]);
  }
  const proveedores: ProveedorPagoVista[] = [...porCif.entries()].map(([cif, fs]) => ({
    cif,
    nombre: nombreFila(fs[0]),
    razon_social: fs[0].proveedor_razon_social,
    forma: fs[0].forma_pago as FormaPago,
    por_defecto: fs[0].forma_por_defecto,
    vencimientos: fs.length,
    sin_pagar: fs.filter((x) => !esPagado(x.estado_pago)).length,
  })).sort((a, b) => a.nombre.localeCompare(b.nombre, 'es') || a.cif.localeCompare(b.cif));
  const venc = new Map(dto.vencimientos.flatMap((v) => { const c = claveDe(v); return c === null ? [] : [[c, v] as const]; }));
  const deFactura = new Map(dto.vencimientos.map((v) => [v.factura_id, v]));
  const nombreCif = new Map(proveedores.map((p) => [p.cif, p.nombre]));
  const historial: EventoPagoVista[] = [...fuente.historial].sort((a, b) => b.at.localeCompare(a.at) || b.evento_id - a.evento_id).map((e) => {
    const v = e.factura_id === null || e.vencimiento_orden === null ? undefined : venc.get(claveVencimiento(e.factura_id, e.vencimiento_orden));
    const fa = e.factura_id === null ? undefined : deFactura.get(e.factura_id);
    return {
      ...e,
      sentido: v?.sentido ?? null,
      numero_factura: (v ?? fa)?.numero_factura ?? null,
      fecha_vencimiento: v?.fecha_vencimiento ?? null,
      proveedor_nombre: v ?? fa ? nombreFila((v ?? fa) as VencimientoListado) : e.cif === null ? null : nombreCif.get(normalizarCifComparable(e.cif) ?? '') ?? null,
    };
  });
  const marcas_huerfanas: MarcaHuerfana[] = [...fuente.marcas.entries()].filter(([k]) => !venc.has(k)).map(([, m]) => {
    const fa = deFactura.get(m.factura_id);
    return {
      ...vistaMarca(m, ['FECHA', 'IMPORTE']), factura_id: m.factura_id, vencimiento_orden: m.vencimiento_orden,
      numero_factura: fa?.numero_factura ?? null, proveedor_nombre: fa ? nombreFila(fa) : null,
    };
  }).sort((a, b) => a.fecha_vencimiento.localeCompare(b.fecha_vencimiento) || a.marca_id.localeCompare(b.marca_id));
  const mensaje = opciones.mensajeEscritura ?? null;
  const ad = dto.abonos_dermofarm;
  const avisosHoy = ad ? ad.avisos.filter((a) => avisoAbonoVisible(a, hoy)) : [];
  const abonosDermofarm = ad && (ad.no_restan.length || avisosHoy.length) ? { no_restan: ad.no_restan, avisos: avisosHoy } : null;
  return {
    ...(abonosDermofarm ? { abonos_dermofarm: abonosDermofarm } : {}),
    ...(dto.banco_f2 ? { banco_f2: dto.banco_f2 } : {}),
    farmacia: dto.farmacia, generado_at: dto.generado_at, hoy, modo: opciones.modo,
    marcas_disponibles: mensaje === null, mensaje_escritura: mensaje,
    filas, marcas_huerfanas, a_revisar: filas.filter((f) => f.estado_pago === 'A_REVISAR').length + marcas_huerfanas.length,
    proveedores, sin_cif: { vencimientos: filas.filter((f) => f.sin_cif).length },
    cif_duplicados: cifDuplicadosFormas(fuente.formas), historial, pago: dto.pago,
  };
}

// ---------------------------------------------------------------------------
// Validación de peticiones (falla cerrado: claves exactas)
// ---------------------------------------------------------------------------

type Errores = Record<string, string>;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const esObjeto = (v: unknown): v is Record<string, unknown> => v !== null && typeof v === 'object' && !Array.isArray(v);

/** [{ factura_id: uuid, orden: entero 1–9999 }], sin repetir (nunca el id del vencimiento). */
function listaVencimientos(v: unknown, errores: Errores): IdVencimiento[] {
  if (!Array.isArray(v) || v.length === 0) { errores.vencimientos = 'Selecciona al menos un vencimiento'; return []; }
  if (v.length > MAX_VENCIMIENTOS_PETICION) { errores.vencimientos = `Como máximo ${MAX_VENCIMIENTOS_PETICION} vencimientos a la vez`; return []; }
  const ok = v.every((x) => esObjeto(x) && Object.keys(x).length === 2 && typeof x.factura_id === 'string' && UUID.test(x.factura_id)
    && typeof x.orden === 'number' && Number.isInteger(x.orden) && x.orden >= 1 && x.orden <= 9999);
  if (!ok) { errores.vencimientos = 'Vencimiento no válido: se identifica por factura y orden'; return []; }
  const ids = (v as IdVencimiento[]).map((x) => ({ factura_id: x.factura_id, orden: x.orden }));
  if (new Set(ids.map((x) => claveVencimiento(x.factura_id, x.orden))).size !== ids.length) { errores.vencimientos = 'Vencimiento repetido'; return []; }
  return ids;
}

export interface PeticionMarcar { vencimientos: IdVencimiento[]; fecha_pago: string; forma: FormaPago | null }
/** { vencimientos: [{factura_id, orden}], fecha_pago: 'YYYY-MM-DD' (≤ hoy), forma: FormaPago | null (null = la de cada proveedor) }. */
export function validarMarcar(cuerpo: unknown, hoy: string): { ok: true; datos: PeticionMarcar } | { ok: false; errores: Errores } {
  const errores: Errores = {};
  if (!esObjeto(cuerpo) || Object.keys(cuerpo).some((k) => !['vencimientos', 'fecha_pago', 'forma'].includes(k))) return { ok: false, errores: { cuerpo: 'Petición no válida' } };
  const ids = listaVencimientos(cuerpo.vencimientos, errores);
  const fecha = cuerpo.fecha_pago;
  if (!esFechaIso(fecha)) errores.fecha_pago = 'Fecha no válida';
  else if (fecha > hoy) errores.fecha_pago = 'La fecha de pago no puede ser posterior a hoy';
  else if (fecha < '2000-01-01') errores.fecha_pago = 'Fecha no válida';
  const forma = cuerpo.forma ?? null;
  if (!('forma' in cuerpo) || (forma !== null && !(FORMAS_PAGO as readonly unknown[]).includes(forma))) errores.forma = 'Forma de pago no válida';
  if (Object.keys(errores).length) return { ok: false, errores };
  return { ok: true, datos: { vencimientos: ids, fecha_pago: fecha as string, forma: forma as FormaPago | null } };
}

/** { vencimientos: [{factura_id, orden}] } (solo DOMICILIADO_PREVISTO; lo comprueba prepararDomiciliados). */
export function validarDomiciliados(cuerpo: unknown): { ok: true; vencimientos: IdVencimiento[] } | { ok: false; errores: Errores } {
  const errores: Errores = {};
  if (!esObjeto(cuerpo) || Object.keys(cuerpo).some((k) => k !== 'vencimientos')) return { ok: false, errores: { cuerpo: 'Petición no válida' } };
  const ids = listaVencimientos(cuerpo.vencimientos, errores);
  return Object.keys(errores).length ? { ok: false, errores } : { ok: true, vencimientos: ids };
}

/** { forma: FormaPago | null } (null = volver a la forma por defecto: anula la configuración vigente). */
export function validarFormaProveedor(cuerpo: unknown): { ok: true; forma: FormaPago | null } | { ok: false; errores: Errores } {
  if (!esObjeto(cuerpo) || Object.keys(cuerpo).length !== 1 || !('forma' in cuerpo)
    || (cuerpo.forma !== null && !(FORMAS_PAGO as readonly unknown[]).includes(cuerpo.forma))) {
    return { ok: false, errores: { forma: 'Forma de pago no válida' } };
  }
  return { ok: true, forma: cuerpo.forma as FormaPago | null };
}

/** { confirmar: true }. */
export function validarConfirmacion(cuerpo: unknown): boolean {
  return esObjeto(cuerpo) && Object.keys(cuerpo).length === 1 && cuerpo.confirmar === true;
}

// ---------------------------------------------------------------------------
// Reglas previas a la escritura (las de la BD, en la web; iguales en FIXTURES y REAL). Todo o nada.
// ---------------------------------------------------------------------------

export interface ItemMarca { factura_id: string; vencimiento_orden: number; fecha_pago: string; forma: FormaPago; origen: OrigenMarca }
export type CodigoRegla = 'VENCIMIENTO_NO_ENCONTRADO' | 'VENCIMIENTO_SIN_FECHA' | 'VENCIMIENTO_SIN_IMPORTE' | 'YA_PAGADO'
  | 'FORMA_SIN_CIF' | 'NO_DOMICILIADO_PREVISTO' | 'NO_PASA_POR_BANCO' | 'ABONO_APLICADO' | 'PAGADO_BANCO';
const CODIGO_NO_MARCABLE: Readonly<Record<MotivoNoMarcable, CodigoRegla>> = {
  SIN_ORDEN: 'VENCIMIENTO_NO_ENCONTRADO', SIN_FECHA: 'VENCIMIENTO_SIN_FECHA', SIN_IMPORTE: 'VENCIMIENTO_SIN_IMPORTE',
  FUERA_DEL_BANCO: 'NO_PASA_POR_BANCO', ABONO_APLICADO: 'ABONO_APLICADO', PAGADO_BANCO: 'PAGADO_BANCO',
};
type Preparado = { ok: true; items: ItemMarca[] } | { ok: false; codigo: CodigoRegla };

/** «Marcar pagado»: cada vencimiento existe, se puede marcar y no tiene marca vigente (tampoco «a revisar»). */
export function prepararMarcas(filas: ReadonlyMap<string, FilaVencimientoPago>, d: PeticionMarcar): Preparado {
  const items: ItemMarca[] = [];
  for (const id of d.vencimientos) {
    const f = filas.get(claveVencimiento(id.factura_id, id.orden));
    if (!f) return { ok: false, codigo: 'VENCIMIENTO_NO_ENCONTRADO' };
    if (f.no_marcable) return { ok: false, codigo: CODIGO_NO_MARCABLE[f.no_marcable] };
    if (f.marca !== null) return { ok: false, codigo: 'YA_PAGADO' };
    // Forma por defecto: la del proveedor; un abono, COMPENSACION_ABONO (H6-3; también sin CIF).
    const defecto = formaPorDefectoMarca(f);
    if (d.forma === null && defecto === 'SIN_DETERMINAR') return { ok: false, codigo: 'FORMA_SIN_CIF' };
    items.push({ factura_id: id.factura_id, vencimiento_orden: id.orden, fecha_pago: d.fecha_pago, forma: d.forma ?? (defecto as FormaPago), origen: 'MANUAL' });
  }
  return { ok: true, items };
}

/**
 * «Confirmar domiciliados» (origen DOMICILIADOS): solo DOMICILIADO_PREVISTO, ya vencido (fecha anterior a hoy), con
 * forma DOMICILIACION y fecha de pago = fecha de vencimiento (la regla de la BD).
 */
export function prepararDomiciliados(filas: ReadonlyMap<string, FilaVencimientoPago>, ids: readonly IdVencimiento[], hoy: string): Preparado {
  const items: ItemMarca[] = [];
  for (const id of ids) {
    const f = filas.get(claveVencimiento(id.factura_id, id.orden));
    if (!f) return { ok: false, codigo: 'VENCIMIENTO_NO_ENCONTRADO' };
    if (f.no_marcable) return { ok: false, codigo: CODIGO_NO_MARCABLE[f.no_marcable] };
    const fecha = fechaDe(f);
    if (f.marca !== null || f.estado_pago !== 'DOMICILIADO_PREVISTO' || fecha === null || !estaVencido(fecha, hoy)) return { ok: false, codigo: 'NO_DOMICILIADO_PREVISTO' };
    items.push({ factura_id: id.factura_id, vencimiento_orden: id.orden, fecha_pago: fecha, forma: 'DOMICILIACION', origen: 'DOMICILIADOS' });
  }
  return { ok: true, items };
}

// ---------------------------------------------------------------------------
// Almacén en memoria (FIXTURES). Nunca borra: anula. Una marca vigente por vencimiento y una forma vigente por CIF.
// Simula el trigger de la BD: copia la fecha y el importe del vencimiento al marcar.
// ---------------------------------------------------------------------------

export interface SemillaPagos {
  hoy: string;
  formas: Omit<FormaProveedor, 'anulada_at' | 'anulada_por'>[] | FormaProveedor[];
  marcas: MarcaPago[];
}
/** Lo que copia el trigger: la fecha y el importe actuales del vencimiento. */
export type CopiaVencimiento = Pick<VencimientoListado, 'fecha_vencimiento' | 'importe'>;
export type ErrorAlmacen = 'YA_PAGADO' | 'VENCIMIENTO_NO_ENCONTRADO' | 'VENCIMIENTO_SIN_FECHA' | 'VENCIMIENTO_SIN_IMPORTE' | 'FECHA_PAGO_FUTURA';

export interface AlmacenPagos {
  hoy: string;
  fuente(): FuentePagos;
  /** Todo o nada: si alguno ya tiene marca vigente (o no se puede copiar su vencimiento), no marca ninguno. */
  marcar(items: readonly ItemMarca[], autor: string, copia: (clave: string) => CopiaVencimiento | undefined): MarcaPago[] | ErrorAlmacen;
  anular(marcaId: string, autor: string): MarcaPago | 'MARCA_NO_ENCONTRADA' | 'MARCA_YA_ANULADA';
  /** forma null = volver a la forma por defecto (anula la vigente). */
  fijarForma(cif: string, forma: FormaPago | null, autor: string): { cif: string; forma: FormaPago; por_defecto: boolean } | 'SIN_CAMBIOS';
  /** Todas las marcas (también anuladas) y formas: para las pruebas. */
  datos(): { marcas: MarcaPago[]; formas: FormaProveedor[] };
}

const claveMarca = (m: Pick<MarcaPago, 'factura_id' | 'vencimiento_orden'>) => claveVencimiento(m.factura_id, m.vencimiento_orden);

export function crearAlmacenPagos(semilla: SemillaPagos, o: { ahora?: () => string; nuevoId?: () => string } = {}): AlmacenPagos {
  if (!esFechaIso(semilla.hoy)) throw new Error('SEMILLA_PAGOS_HOY_NO_VALIDO');
  const ahora = o.ahora ?? (() => new Date().toISOString());
  const nuevoId = o.nuevoId ?? (() => crypto.randomUUID());
  const marcas: MarcaPago[] = semilla.marcas.map((m) => ({ ...m }));
  for (const m of marcas) {
    if (!UUID.test(m.factura_id) || !Number.isInteger(m.vencimiento_orden) || !esFechaIso(m.fecha_vencimiento) || typeof m.importe !== 'number') {
      throw new Error('SEMILLA_PAGOS_MARCA_NO_VALIDA');
    }
  }
  const formas: FormaProveedor[] = semilla.formas.map((f) => ({ anulada_at: null, anulada_por: null, ...f }));
  const historial: EventoPago[] = [];
  let n = 0;
  const evento = (e: Omit<EventoPago, 'evento_id'>) => { historial.push({ evento_id: ++n, ...e }); };
  const base = { factura_id: null, vencimiento_orden: null, marca_id: null, cif: null, fecha_pago: null, forma: null, forma_anterior: null, origen: null };
  const deMarca = (m: MarcaPago) => ({ factura_id: m.factura_id, vencimiento_orden: m.vencimiento_orden, marca_id: m.marca_id, fecha_pago: m.fecha_pago, forma: m.forma, origen: m.origen });
  // Historial de la semilla, en orden de fecha.
  const sembrado: Omit<EventoPago, 'evento_id'>[] = [];
  // Un cambio de forma anula la anterior y crea la nueva en el mismo instante: un solo evento FORMA con la anterior.
  const sustituida = (f: FormaProveedor) => formas.find((x) => x !== f && x.cif === f.cif && x.anulada && x.anulada_at === f.creada_at);
  const sustituta = (f: FormaProveedor) => formas.find((x) => x !== f && x.cif === f.cif && x.creada_at === f.anulada_at);
  for (const f of formas) {
    sembrado.push({ ...base, accion: 'FORMA', autor: f.creada_por, at: f.creada_at, cif: f.cif, forma: f.forma, forma_anterior: sustituida(f)?.forma ?? null });
    if (f.anulada && f.anulada_at && !sustituta(f)) sembrado.push({ ...base, accion: 'FORMA_POR_DEFECTO', autor: f.anulada_por ?? f.creada_por, at: f.anulada_at, cif: f.cif, forma_anterior: f.forma });
  }
  for (const m of marcas) {
    sembrado.push({ ...base, ...deMarca(m), accion: 'MARCA', autor: m.creada_por ?? 'Marc', at: m.creada_at });
    if (m.anulada && m.anulada_at) sembrado.push({ ...base, ...deMarca(m), accion: 'ANULA_MARCA', autor: m.anulada_por ?? m.creada_por ?? 'Marc', at: m.anulada_at });
  }
  sembrado.sort((a, b) => a.at.localeCompare(b.at)).forEach(evento);
  const vigentes = () => new Map(marcas.filter((m) => !m.anulada).map((m) => [claveMarca(m), m]));
  const formasVigentes = () => new Map(formas.filter((f) => !f.anulada).map((f) => [f.cif, f.forma]));
  if (vigentes().size !== marcas.filter((m) => !m.anulada).length) throw new Error('SEMILLA_PAGOS_MARCA_DUPLICADA');
  if (formasVigentes().size !== formas.filter((f) => !f.anulada).length) throw new Error('SEMILLA_PAGOS_FORMA_DUPLICADA');

  return {
    hoy: semilla.hoy,
    fuente: () => ({ hoy: semilla.hoy, formas: formasVigentes(), marcas: vigentes(), historial: [...historial] }),
    marcar(items, autor, copia) {
      const v = vigentes();
      // Trigger simulado, para todas antes de escribir ninguna (todo o nada).
      const copias: CopiaVencimiento[] = [];
      for (const i of items) {
        if (v.has(claveMarca(i))) return 'YA_PAGADO';
        if (i.fecha_pago > semilla.hoy) return 'FECHA_PAGO_FUTURA';
        const c = copia(claveMarca(i));
        if (!c) return 'VENCIMIENTO_NO_ENCONTRADO';
        if (c.fecha_vencimiento === null) return 'VENCIMIENTO_SIN_FECHA';
        if (c.importe === null) return 'VENCIMIENTO_SIN_IMPORTE';
        copias.push(c);
      }
      const at = ahora();
      return items.map((i, k) => {
        const m: MarcaPago = {
          marca_id: nuevoId(), farmacia: 'PIO', ...i, fecha_vencimiento: (copias[k].fecha_vencimiento as string).slice(0, 10), importe: copias[k].importe as number,
          anulada: false, creada_at: at, creada_por: autor, anulada_at: null, anulada_por: null,
        };
        marcas.push(m);
        evento({ ...base, ...deMarca(m), accion: 'MARCA', autor, at });
        return { ...m };
      });
    },
    anular(marcaId, autor) {
      const m = marcas.find((x) => x.marca_id === marcaId);
      if (!m) return 'MARCA_NO_ENCONTRADA';
      if (m.anulada) return 'MARCA_YA_ANULADA';
      const at = ahora();
      Object.assign(m, { anulada: true, anulada_at: at, anulada_por: autor });
      evento({ ...base, ...deMarca(m), accion: 'ANULA_MARCA', autor, at });
      return { ...m };
    },
    fijarForma(cif, forma, autor) {
      const actual = formas.find((f) => f.cif === cif && !f.anulada);
      if ((actual?.forma ?? null) === forma) return 'SIN_CAMBIOS';
      const at = ahora();
      if (actual) Object.assign(actual, { anulada: true, anulada_at: at, anulada_por: autor });
      if (forma === null) {
        evento({ ...base, accion: 'FORMA_POR_DEFECTO', autor, at, cif, forma_anterior: actual?.forma ?? null });
        return { cif, forma: FORMA_POR_DEFECTO, por_defecto: true };
      }
      formas.push({ cif, forma, anulada: false, creada_at: at, creada_por: autor, anulada_at: null, anulada_por: null });
      evento({ ...base, accion: 'FORMA', autor, at, cif, forma, forma_anterior: actual?.forma ?? null });
      return { cif, forma, por_defecto: false };
    },
    datos: () => ({ marcas: marcas.map((m) => ({ ...m })), formas: formas.map((f) => ({ ...f })) }),
  };
}
