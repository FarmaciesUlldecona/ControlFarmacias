/**
 * H7-REAL: lecturas REAL del cashflow (migración 38, en producción) con cf_lectura. Solo SELECT, en una transacción READ
 * ONLY y REPEATABLE READ del llamador (una sola foto: la vigente y sus filas no pueden cambiar a mitad de la lectura).
 *
 *   1. Importaciones: la vigente (where vigente) y la última por importado_at (para el aviso de una ERROR posterior).
 *   2. Cuentas: cf_cashflow_cuentas (PIO, RITA, SL).
 *   3. Importes y saldos SOLO de la importación vigente y de las cuentas de la pantalla (PIO, RITA). Sin vigente, no se
 *      leen («Todavía no hay datos importados»).
 *   4. Otras cuentas (SL): solo recuentos de filas de la vigente, nunca importes.
 *   5. H7-AP1 (leerPrevisionesReal, migración 40): conceptos nuevos, recurrentes y apuntes de PIO y RITA, y las
 *      ocurrencias de la ventana con cf_cashflow_ocurrencias, en la misma transacción.
 *
 * Falla cerrado: cualquier valor con forma inesperada, más de una vigente, una vigente que no es OK, una fila de otra
 * importación, una farmacia que no es la de su cuenta o un saldo repetido lanzan error (nunca se inventa un 0).
 */
import { CATEGORIAS_TIPO_DOCUMENTAL, categoriaTipoDocumental, type Fila, type ValorDiagnostico } from '../contrato.ts';
import {
  CONFIG_CASHFLOW, CUENTAS_CASHFLOW, CUENTA_VENCIMIENTOS, ESTADO_NO_REQUIERE_CONCILIACION, MESES_INDICADOR, calcularCashflow, comercialDeConcepto, decenaDe, esDecenaInicio, esFecha, esModeloTrimestral, fechaMadrid, finDecena,
  moverDecena, variacionMensual, variacionOperativa, yaEnBanco,
  type Celda, type CuentaCashflow, type ResultadoCashflow, type VencimientoCashflow,
  type CuentaCashflowFila, type DatosCashflow, type ImportacionCashflow, type ImporteCashflow, type OtraCuentaCashflow, type SaldoCashflow,
} from './cashflow.ts';
import {
  FRECUENCIAS, entradaMotor, esCuentaCashflow, ventanaOcurrencias,
  type ApunteCashflow, type ConceptoCashflow, type Frecuencia, type OcurrenciaCashflow, type PrevisionesCashflow, type RecurrenteCashflow,
} from './apuntes.ts';
import { SQL_LECTURA_APUNTES } from './sql_apuntes.ts';
import { totalVencimientos, type AsignacionCifFila } from './cif_fila.ts';

export const OBJETOS_CASHFLOW = ['cf_cashflow_importaciones', 'cf_cashflow_cuentas', 'cf_cashflow_importes', 'cf_cashflow_saldos'] as const;

/** importes, saldos y otras_cuentas: $1 = id de la importación vigente (uuid), $2 = cuentas de la pantalla (text[]). */
export const SQL_CASHFLOW = {
  importaciones: `select i.id::text as id, i.archivo_nombre, i.origen, i.estado, i.detalle_error::text as detalle_error, i.filas, i.importado_at, i.vigente
  from public.cf_cashflow_importaciones i
  where i.vigente
     or i.id = (select u.id from public.cf_cashflow_importaciones u order by u.importado_at desc, u.id desc limit 1)
  order by i.importado_at desc, i.id desc`,
  cuentas: `select c.codigo, c.farmacia
  from public.cf_cashflow_cuentas c
  order by c.codigo`,
  importes: `select m.id::text as id, m.importacion_id::text as importacion_id, m.cuenta, m.farmacia, m.decena_inicio::text as decena_inicio,
         m.decena_fin::text as decena_fin, m.categoria, m.concepto, m.importe::text as importe
  from public.cf_cashflow_importes m
  where m.importacion_id = $1::uuid and m.cuenta = any($2::text[])
  order by m.cuenta, m.decena_inicio, m.categoria, m.concepto nulls last, m.id`,
  saldos: `select s.id::text as id, s.importacion_id::text as importacion_id, s.cuenta, s.farmacia, s.decena_inicio::text as decena_inicio,
         s.saldo_inicial::text as saldo_inicial, s.saldo_formulas::text as saldo_formulas, s.saldo_bancos::text as saldo_bancos
  from public.cf_cashflow_saldos s
  where s.importacion_id = $1::uuid and s.cuenta = any($2::text[])
  order by s.cuenta, s.decena_inicio`,
  otras_cuentas: `select x.cuenta, sum(x.importes)::int as importes, sum(x.saldos)::int as saldos
  from (
    select m.cuenta, count(*) as importes, 0::bigint as saldos
      from public.cf_cashflow_importes m
     where m.importacion_id = $1::uuid and not (m.cuenta = any($2::text[]))
     group by m.cuenta
    union all
    select s.cuenta, 0::bigint, count(*)
      from public.cf_cashflow_saldos s
     where s.importacion_id = $1::uuid and not (s.cuenta = any($2::text[]))
     group by s.cuenta
  ) x
  group by x.cuenta
  order by x.cuenta`,
} as const;

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
/** Largo máximo del detalle de error que se muestra (son códigos y celdas). */
export const LARGO_DETALLE_ERROR = 300;

function texto(v: unknown, campo: string): string {
  if (typeof v !== 'string' || v.trim() === '') throw new Error(`CASHFLOW_VALOR_NO_VALIDO: ${campo}`);
  return v;
}
function textoONull(v: unknown, campo: string): string | null {
  if (v === null || v === undefined) return null;
  if (typeof v !== 'string') throw new Error(`CASHFLOW_VALOR_NO_VALIDO: ${campo}`);
  return v.trim() === '' ? null : v;
}
function importeReal(v: unknown, campo: string): number | null {
  if (v === null || v === undefined) return null;
  const n = typeof v === 'number' ? v : typeof v === 'string' && /^-?\d+(\.\d+)?$/.test(v.trim()) ? Number(v) : NaN;
  if (!Number.isFinite(n)) throw new Error(`CASHFLOW_IMPORTE_NO_VALIDO: ${campo}`);
  return n;
}
function entero(v: unknown, campo: string): number {
  const n = typeof v === 'number' ? v : typeof v === 'string' && /^\d+$/.test(v.trim()) ? Number(v) : NaN;
  if (!Number.isSafeInteger(n) || n < 0) throw new Error(`CASHFLOW_VALOR_NO_VALIDO: ${campo}`);
  return n;
}
function decena(v: unknown, campo: string): string {
  const s = texto(v, campo).slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) throw new Error(`CASHFLOW_FECHA_NO_VALIDA: ${campo}`);
  return s;
}
/** timestamptz llega como texto de Postgres ("2026-11-10 07:45:00.123+00"): a ISO. */
function instante(v: unknown): string {
  const t = v instanceof Date ? v.getTime()
    : typeof v === 'string' ? Date.parse(v.trim().replace(' ', 'T').replace(/([+-]\d{2})$/, '$1:00')) : NaN;
  if (Number.isNaN(t)) throw new Error('CASHFLOW_FECHA_NO_VALIDA: importado_at');
  return new Date(t).toISOString();
}
function uuid(v: unknown, campo: string): string {
  const s = texto(v, campo);
  if (!UUID.test(s)) throw new Error(`CASHFLOW_VALOR_NO_VALIDO: ${campo}`);
  return s.toLowerCase();
}

function importacion(r: Fila): ImportacionCashflow {
  if (typeof r.vigente !== 'boolean') throw new Error('CASHFLOW_VALOR_NO_VALIDO: vigente');
  const estado = texto(r.estado, 'estado');
  if (estado !== 'OK' && estado !== 'ERROR') throw new Error('CASHFLOW_VALOR_NO_VALIDO: estado');
  const origen = texto(r.origen, 'origen');
  if (origen !== 'NOCHE' && origen !== 'MANUAL') throw new Error('CASHFLOW_VALOR_NO_VALIDO: origen');
  const detalle = textoONull(r.detalle_error, 'detalle_error');
  return {
    importacion_id: uuid(r.id, 'id'), archivo_nombre: texto(r.archivo_nombre, 'archivo_nombre'), origen, estado,
    // Solo en ERROR (códigos y celdas); en OK no se muestra aunque venga.
    detalle_error: estado === 'ERROR' && detalle !== null ? detalle.slice(0, LARGO_DETALLE_ERROR) : null,
    filas: r.filas === null || r.filas === undefined ? null : entero(r.filas, 'filas'),
    importado_at: instante(r.importado_at), vigente: r.vigente,
  };
}

/**
 * Ejecuta las lecturas con `consultar` (una transacción READ ONLY y REPEATABLE READ del llamador) y convierte las filas.
 */
export async function leerCashflowReal(consultar: (sql: string, params: unknown[]) => Promise<Fila[]>): Promise<DatosCashflow> {
  const cuentasPantalla = [...CUENTAS_CASHFLOW] as string[];
  const importaciones = (await consultar(SQL_CASHFLOW.importaciones, [])).map(importacion);
  const vigentes = importaciones.filter((i) => i.vigente);
  if (vigentes.length > 1) throw new Error('CASHFLOW_VARIAS_VIGENTES');
  const vigente = vigentes[0] ?? null;
  if (vigente !== null && vigente.estado !== 'OK') throw new Error('CASHFLOW_VIGENTE_NO_OK');
  if (importaciones.length > 2) throw new Error('CASHFLOW_IMPORTACIONES_INESPERADAS');

  const cuentas: CuentaCashflowFila[] = (await consultar(SQL_CASHFLOW.cuentas, [])).map((r) => {
    const codigo = texto(r.codigo, 'codigo');
    const farmacia = textoONull(r.farmacia, 'farmacia');
    // PIO y RITA son cada una su farmacia (falla cerrado).
    if (cuentasPantalla.includes(codigo) && farmacia !== codigo) throw new Error('CASHFLOW_FARMACIA_NO_CUADRA');
    return { codigo, farmacia };
  });
  if (vigente === null) return { importaciones, cuentas, importes: [], saldos: [], otras_cuentas: [] };

  const id = vigente.importacion_id;
  const params = [id, cuentasPantalla];
  const farmaciaDe = new Map(cuentas.map((c) => [c.codigo, c.farmacia]));
  const comunes = (r: Fila) => {
    const cuenta = texto(r.cuenta, 'cuenta');
    if (!cuentasPantalla.includes(cuenta)) throw new Error('CASHFLOW_CUENTA_NO_PEDIDA');
    if (uuid(r.importacion_id, 'importacion_id') !== id) throw new Error('CASHFLOW_OTRA_IMPORTACION');
    const farmacia = textoONull(r.farmacia, 'farmacia');
    if (!farmaciaDe.has(cuenta) || farmacia !== farmaciaDe.get(cuenta)) throw new Error('CASHFLOW_FARMACIA_NO_CUADRA');
    const d = decena(r.decena_inicio, 'decena_inicio');
    if (!esDecenaInicio(d)) throw new Error('CASHFLOW_DECENA_NO_VALIDA');
    return { id: texto(r.id, 'id'), importacion_id: id, cuenta, farmacia, decena_inicio: d };
  };
  const importes: ImporteCashflow[] = (await consultar(SQL_CASHFLOW.importes, params)).map((r) => ({
    ...comunes(r), decena_fin: decena(r.decena_fin, 'decena_fin'), categoria: texto(r.categoria, 'categoria'),
    concepto: textoONull(r.concepto, 'concepto'), importe: importeReal(r.importe, 'importe'),
  }));
  const vistos = new Set<string>();
  const saldos: SaldoCashflow[] = (await consultar(SQL_CASHFLOW.saldos, params)).map((r) => {
    const c = comunes(r);
    const k = `${c.cuenta}|${c.decena_inicio}`;
    if (vistos.has(k)) throw new Error('CASHFLOW_SALDO_REPETIDO');
    vistos.add(k);
    return {
      ...c, saldo_inicial: importeReal(r.saldo_inicial, 'saldo_inicial'), saldo_formulas: importeReal(r.saldo_formulas, 'saldo_formulas'),
      saldo_bancos: importeReal(r.saldo_bancos, 'saldo_bancos'),
    };
  });
  const otras_cuentas: OtraCuentaCashflow[] = (await consultar(SQL_CASHFLOW.otras_cuentas, params)).map((r) => {
    const cuenta = texto(r.cuenta, 'cuenta');
    if (cuentasPantalla.includes(cuenta)) throw new Error('CASHFLOW_CUENTA_NO_PEDIDA');
    return { cuenta, importes: entero(r.importes, 'importes'), saldos: entero(r.saldos, 'saldos') };
  });
  return { importaciones, cuentas, importes, saldos, otras_cuentas };
}

// ---------------------------------------------------------------------------
// H7-AP1: apuntes manuales (migración 40) con cf_lectura, en la misma transacción READ ONLY del cashflow
// ---------------------------------------------------------------------------

function cuentaApunte(r: Fila): { cuenta: CuentaCashflow; farmacia: string } {
  const cuenta = texto(r.cuenta, 'cuenta');
  if (!esCuentaCashflow(cuenta)) throw new Error('CASHFLOW_CUENTA_NO_PEDIDA');
  // La farmacia la pone el trigger (igual a la cuenta): si no, falla cerrado.
  if (r.farmacia !== cuenta) throw new Error('CASHFLOW_FARMACIA_NO_CUADRA');
  return { cuenta, farmacia: cuenta };
}
function momento(v: unknown, campo: string): string {
  const t = v instanceof Date ? v.getTime() : typeof v === 'string' ? Date.parse(v.trim().replace(' ', 'T').replace(/([+-]\d{2})$/, '$1:00')) : NaN;
  if (Number.isNaN(t)) throw new Error(`CASHFLOW_FECHA_NO_VALIDA: ${campo}`);
  return new Date(t).toISOString();
}
function fechaDia(v: unknown, campo: string): string {
  const s = decena(v, campo);
  if (!esFecha(s)) throw new Error(`CASHFLOW_FECHA_NO_VALIDA: ${campo}`);
  return s;
}
function positivo(v: unknown, campo: string): number {
  const n = importeReal(v, campo);
  if (n === null || n <= 0) throw new Error(`CASHFLOW_IMPORTE_NO_VALIDO: ${campo}`);
  return n;
}
function comunesApunte(r: Fila) {
  if (typeof r.anulado !== 'boolean') throw new Error('CASHFLOW_VALOR_NO_VALIDO: anulado');
  return {
    id: uuid(r.id, 'id'), ...cuentaApunte(r), categoria: texto(r.categoria, 'categoria'), autor: texto(r.autor, 'autor'),
    creado_at: momento(r.creado_at, 'creado_at'), anulado: r.anulado,
    anulado_por: textoONull(r.anulado_por, 'anulado_por'), anulado_at: r.anulado_at === null || r.anulado_at === undefined ? null : momento(r.anulado_at, 'anulado_at'),
    motivo_anulacion: textoONull(r.motivo_anulacion, 'motivo_anulacion'),
  };
}
export function filaAConcepto(r: Fila): ConceptoCashflow {
  return { ...comunesApunte(r), nombre: texto(r.nombre, 'nombre'), proveedor_cif: textoONull(r.proveedor_cif, 'proveedor_cif') };
}
export function filaARecurrente(r: Fila): RecurrenteCashflow {
  const frecuencia = texto(r.frecuencia, 'frecuencia');
  if (!(FRECUENCIAS as readonly string[]).includes(frecuencia)) throw new Error('CASHFLOW_VALOR_NO_VALIDO: frecuencia');
  const dia = entero(r.dia, 'dia');
  if (dia < 1 || dia > 31) throw new Error('CASHFLOW_VALOR_NO_VALIDO: dia');
  return {
    ...comunesApunte(r), concepto: texto(r.concepto, 'concepto'), importe: positivo(r.importe, 'importe'), nota: textoONull(r.nota, 'nota'),
    frecuencia: frecuencia as Frecuencia, dia, inicio: fechaDia(r.inicio, 'inicio'), fin: r.fin === null || r.fin === undefined ? null : fechaDia(r.fin, 'fin'),
  };
}
export function filaAApunte(r: Fila): ApunteCashflow {
  const recurrente = r.recurrente_id === null || r.recurrente_id === undefined ? null : uuid(r.recurrente_id, 'recurrente_id');
  const importe = importeReal(r.importe, 'importe');
  // Dos tipos: suelto (importe > 0, sin recurrente) o anulación de una ocurrencia (recurrente y fecha, sin importe).
  if (recurrente === null ? importe === null || importe <= 0 : importe !== null || r.fecha_ocurrencia === null || r.fecha_ocurrencia === undefined) {
    throw new Error('CASHFLOW_VALOR_NO_VALIDO: tipo de apunte');
  }
  const orden = r.sustituido_vencimiento_orden === null || r.sustituido_vencimiento_orden === undefined ? null : entero(r.sustituido_vencimiento_orden, 'sustituido_vencimiento_orden');
  return {
    ...comunesApunte(r), fecha: fechaDia(r.fecha, 'fecha'), concepto: texto(r.concepto, 'concepto'), importe, nota: textoONull(r.nota, 'nota'),
    recurrente_id: recurrente, fecha_ocurrencia: recurrente === null ? null : fechaDia(r.fecha_ocurrencia, 'fecha_ocurrencia'),
    sustituido_factura_id: r.sustituido_factura_id === null || r.sustituido_factura_id === undefined ? null : uuid(r.sustituido_factura_id, 'sustituido_factura_id'),
    sustituido_vencimiento_orden: orden,
  };
}
export function filaAOcurrencia(r: Fila): OcurrenciaCashflow {
  return {
    recurrente_id: uuid(r.recurrente_id, 'recurrente_id'), ...cuentaApunte(r), categoria: texto(r.categoria, 'categoria'),
    concepto: texto(r.concepto, 'concepto'), importe: positivo(r.importe, 'importe'), fecha: fechaDia(r.fecha, 'fecha'),
  };
}

/**
 * H7-AP1: conceptos nuevos, recurrentes y apuntes de PIO y RITA, y las ocurrencias de la ventana (cf_cashflow_ocurrencias,
 * como dice el esquema: meses cortos → último día del mes; sin las anuladas una a una). Con `consultar` de la misma
 * transacción READ ONLY del cashflow. Falla cerrado ante una forma inesperada o una ocurrencia de un recurrente que no
 * se ha leído.
 */
export async function leerPrevisionesReal(consultar: (sql: string, params: unknown[]) => Promise<Fila[]>, hoy: string): Promise<PrevisionesCashflow> {
  const cuentas = [...CUENTAS_CASHFLOW] as string[];
  const ventana = ventanaOcurrencias(hoy);
  const conceptos = (await consultar(SQL_LECTURA_APUNTES.conceptos, [cuentas])).map(filaAConcepto);
  const recurrentes = (await consultar(SQL_LECTURA_APUNTES.recurrentes, [cuentas])).map(filaARecurrente);
  const apuntes = (await consultar(SQL_LECTURA_APUNTES.apuntes, [cuentas])).map(filaAApunte);
  const ocurrencias = (await consultar(SQL_LECTURA_APUNTES.ocurrencias, [ventana.desde, ventana.hasta])).map(filaAOcurrencia);
  const ids = new Set(recurrentes.filter((r) => !r.anulado).map((r) => r.id));
  if (ocurrencias.some((o) => !ids.has(o.recurrente_id) || o.fecha < ventana.desde || o.fecha > ventana.hasta)) throw new Error('CASHFLOW_OCURRENCIA_INESPERADA');
  for (const xs of [conceptos, recurrentes, apuntes]) if (new Set(xs.map((x) => x.id)).size !== xs.length) throw new Error('CASHFLOW_ID_REPETIDO');
  return { conceptos, recurrentes, apuntes, ocurrencias, ventana };
}

/** Cuentas con recuento propio en el diagnóstico; cualquier otra suma en «otras». */
const CUENTAS_DIAGNOSTICO = ['PIO', 'RITA', 'SL'] as const;

/** Etiqueta de diagnóstico de una categoría: minúsculas, sin tildes, `_` por lo demás (nunca un importe ni un concepto). */
export function claveCategoria(categoria: string): string {
  const s = categoria.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
  return (s === '' ? 'sin_nombre' : s).slice(0, 60);
}
const normalDiag = (s: string | null) => (s ?? '').normalize('NFD').replace(/\p{M}/gu, '').toUpperCase().replace(/\s+/g, ' ').trim();
/** H7-VENC-3: textos que delatan un candidato a fila de CONCEPTOS_CON_CIF (conceptos_cif_candidatos). */
const CANDIDATOS_CIF = ['ALLIANCE', 'COFARES', 'FEDE', 'FEDERACI'] as const;
/** Categoría canónica del efectivo y textos que lo delatan en otra categoría o en el concepto (COBRO EFECTIU…). */
const CATEGORIA_EFECTIVO = 'RE COBRO EFECTIVO';
const PARECE_EFECTIVO = /EFECTIU|EFECTIVO|METAL·?LIC|METALICO/;

/**
 * check:real: diagnóstico del cashflow, solo números y sí/no (nunca importes, conceptos ni detalle de errores):
 * vigente sí/no, días desde la vigente, última ERROR sí/no, filas de importes y saldos por cuenta, decenas reales con
 * diferencia banco/fórmulas (E7) y decenas que no cuadran.
 * H7-REAL-2: por cuenta (PIO, RITA) y categoría, nº de importes reales (decena con saldo de banco) y anotados a futuro:
 * `cat_<cuenta>_<categoría>_reales|_futuros` (la etiqueta de la categoría, nunca el concepto ni el importe). Efectivo:
 * `efectivo_<cuenta>_reales|_futuros` (categoría «RE Cobro efectivo») y `efectivo_<cuenta>_en_otra_categoria` (filas
 * cuyo concepto o categoría parecen efectivo, p. ej. «COBRO EFECTIU», pero con otra categoría).
 */
export function diagnosticoCashflow(d0: DatosCashflow & { cif_fila?: AsignacionCifFila; previsiones?: PrevisionesCashflow }, hoy: string, vencimientos: readonly VencimientoCashflow[] = []): Record<string, ValorDiagnostico> {
  // Con las previsiones de la web (REAL: siempre, adaptador_real.leerCashflow), la misma entrada que la pantalla
  // (entradaMotor: apuntes vigentes y conceptos nuevos) en TODAS las llamadas al motor de este diagnóstico.
  const d = d0.previsiones === undefined ? d0 : entradaMotor({ ...d0, previsiones: d0.previsiones });
  const r = calcularCashflow({ ...d, hoy, vencimientos: [...vencimientos] });
  const vigente = r.importacion.vigente;
  const out: Record<string, ValorDiagnostico> = { vigente: vigente !== null };
  if (vigente !== null) {
    const fv = fechaMadrid(vigente.importado_at);
    out.dias_desde_vigente = fv === null ? 0 : Math.max(0, Math.round((Date.parse(`${hoy}T00:00:00Z`) - Date.parse(`${fv}T00:00:00Z`)) / 86400000));
  }
  out.ultima_error = r.importacion.ultima !== null && r.importacion.ultima.estado === 'ERROR';
  const cuenta = (c: string) => ((CUENTAS_DIAGNOSTICO as readonly string[]).includes(c) ? c.toLowerCase() : 'otras');
  for (const c of [...CUENTAS_DIAGNOSTICO.map((x) => x.toLowerCase()), 'otras']) { out[`importes_${c}`] = 0; out[`saldos_${c}`] = 0; }
  const sumar = (k: string, n: number) => { out[k] = (out[k] as number) + n; };
  for (const f of d.importes) sumar(`importes_${cuenta(f.cuenta)}`, 1);
  // H7-VENC-3 (corrección): candidatos a las filas de CONCEPTOS_CON_CIF en el Excel de PIO: «categoría__concepto» (clave
  // de diagnóstico: minúsculas, sin acentos, «_» por espacios y signos; solo nombres, nunca importes) de los conceptos que
  // contienen ALLIANCE, COFARES, FEDE o FEDERACI.
  out.conceptos_cif_candidatos = [...new Set(d.importes
    .filter((f) => f.cuenta === CUENTA_VENCIMIENTOS && f.concepto !== null && CANDIDATOS_CIF.some((t) => normalDiag(f.concepto).includes(t)))
    .map((f) => `${claveCategoria(f.categoria)}__${claveCategoria(f.concepto as string)}`.slice(0, 63)))].sort();
  for (const s of d.saldos) sumar(`saldos_${cuenta(s.cuenta)}`, 1);
  for (const o of d.otras_cuentas) { sumar(`importes_${cuenta(o.cuenta)}`, o.importes); sumar(`saldos_${cuenta(o.cuenta)}`, o.saldos); }
  let dif = 0;
  let noCuadran = 0;
  for (const c of CUENTAS_CASHFLOW) {
    const v = r.vistas[c];
    if (!v) continue;
    for (const x of Object.values(v.decenas)) {
      if (x.diferencia_banco !== null) dif += 1;
      if (x.cuadra === false) noCuadran += 1;
    }
  }
  out.decenas_diferencia_banco_formulas = dif;
  out.decenas_no_cuadran = noCuadran;
  for (const c of CUENTAS_CASHFLOW) {
    const k = c.toLowerCase();
    out[`efectivo_${k}_reales`] = 0;
    out[`efectivo_${k}_futuros`] = 0;
    out[`efectivo_${k}_en_otra_categoria`] = 0;
  }
  const porCategoria = new Map<string, number>();
  for (const f of d.importes) {
    if (!(CUENTAS_CASHFLOW as readonly string[]).includes(f.cuenta)) continue;
    const k = f.cuenta.toLowerCase();
    const ultima = r.vistas[f.cuenta as (typeof CUENTAS_CASHFLOW)[number]]?.ultima_real ?? null;
    const cuando = ultima !== null && f.decena_inicio <= ultima ? 'reales' : 'futuros';
    const clave = `cat_${k}_${claveCategoria(f.categoria)}_${cuando}`;
    porCategoria.set(clave, (porCategoria.get(clave) ?? 0) + 1);
    if (normalDiag(f.categoria) === CATEGORIA_EFECTIVO) sumar(`efectivo_${k}_${cuando}`, 1);
    else if (PARECE_EFECTIVO.test(normalDiag(f.categoria)) || PARECE_EFECTIVO.test(normalDiag(f.concepto))) sumar(`efectivo_${k}_en_otra_categoria`, 1);
  }
  for (const [clave, n] of [...porCategoria].sort(([a], [b]) => a.localeCompare(b))) out[clave] = n;

  // H7-VENC-2 (decisión de Pío, 11/12/2026): manda la factura (antes, H7-REAL-5: gana el mayor). Indicador consolidado
  // (variación media mensual, real 12 meses y prevista 12 meses) con la regla anterior («antes») y la nueva
  // («despues»), en euros enteros sin signo + sí/no «negativa» (la barrera de check:real solo admite enteros ≥ 0).
  out.vencimientos_leidos = vencimientos.length;
  const antes = calcularCashflow({ ...d, hoy, vencimientos: [...vencimientos], regla_vencimientos: 'MAYOR' });
  Object.assign(out, diagnosticoFacturas(r, antes));
  // H7-REAL-9: Excel frente a media del concepto (gana el mayor en valor absoluto), por cuenta y mayorista (su nombre
  // comercial de CORRESPONDENCIAS_PROVEEDOR, nunca el texto del Excel): decenas futuras en que ganó cada uno.
  const frente = new Map<string, number>();
  for (const c of CUENTAS_CASHFLOW) {
    for (const l of r.vistas[c]?.lineas ?? []) {
      // H7-REAL-12: una línea reclasificada a mayorista (COFARES de RITA) entra con su mayorista aunque el texto del Excel
      // no sea exactamente el nombre de CORRESPONDENCIAS_PROVEEDOR.
      const comercial = comercialDeConcepto(l.concepto) ?? l.reclasificada?.mayorista ?? null;
      if (comercial === null || !MAYORISTAS.includes(comercial)) continue;
      const k = `${claveCategoria(comercial)}_${c.toLowerCase()}`;
      for (const q of ['excel_gana_media', 'media_gana_excel']) if (!frente.has(`${q}_${k}`)) frente.set(`${q}_${k}`, 0);
      // H7-REAL-10: la comparación es por mes: una vez por concepto y mes (en su primera decena con algo conocido).
      for (const x of Object.values(l.celdas)) {
        if (x.real || x.mes === null || x.mes.decenas_conocidas[0] !== x.decena) continue;
        const q = `${x.mes.gana === 'MEDIA' ? 'media_gana_excel' : 'excel_gana_media'}_${k}`;
        frente.set(q, (frente.get(q) as number) + 1);
      }
    }
  }
  for (const [k, n] of [...frente].sort(([a], [b]) => a.localeCompare(b))) out[k] = n;
  for (const [cuando, x] of [['antes', antes], ['despues', r]] as const) {
    const v = variacionMensual(x.vistas.CONSOLIDADO, x.decenas);
    for (const [tramo, t] of [['real', v.real], ['prevista', v.prevista]] as const) {
      out[`indicador_${cuando}_${tramo}_disponible`] = t !== null;
      if (t === null) continue;
      out[`indicador_${cuando}_${tramo}_eur_mes`] = Math.round(Math.abs(t.por_mes));
      out[`indicador_${cuando}_${tramo}_negativa`] = t.por_mes < 0;
    }
  }
  Object.assign(out, diagnosticoPrevision(r, vencimientos));
  Object.assign(out, diagnosticoReglasPrevision(r));
  Object.assign(out, diagnosticoImpuestos(r));
  Object.assign(out, diagnosticoVencimientosCashflow(r, vencimientos));
  Object.assign(out, diagnosticoCifFila(d, r));
  // H7-REAL-8: media de 3 meses (la anterior) frente a la de 12 (decisión de Pío, 25/11/2026): indicador consolidado y
  // variación prevista por cuenta, mismo formato (entero sin signo + _negativa).
  const r3 = calcularCashflow({ ...d, hoy, vencimientos: [...vencimientos], config: { ...CONFIG_CASHFLOW, meses_media: 3 } });
  const r12 = CONFIG_CASHFLOW.meses_media === 12 ? r : calcularCashflow({ ...d, hoy, vencimientos: [...vencimientos], config: { ...CONFIG_CASHFLOW, meses_media: 12 } });
  for (const [m, x] of [['media3', r3], ['media12', r12]] as const) {
    const v = variacionMensual(x.vistas.CONSOLIDADO, x.decenas);
    eurMes(out, `indicador_${m}_real`, v.real === null ? null : Math.round(v.real.por_mes * 100));
    eurMes(out, `indicador_${m}_prevista`, v.prevista === null ? null : Math.round(v.prevista.por_mes * 100));
    for (const c of CUENTAS_CASHFLOW) {
      const vc = x.vistas[c];
      const t = vc ? variacionMensual(vc, x.decenas).prevista : null;
      eurMes(out, `prev_${c.toLowerCase()}_variacion_prevista_${m}`, t === null ? null : Math.round(t.por_mes * 100));
    }
  }
  return out;
}

/**
 * H7-LAB-1: categorías del Excel de PIO cuyos conceptos se listan para que Pío elija la fila de cada CIF (clave de
 * diagnóstico de la categoría → nombre de la lista). «RS Proveedores» es la categoría de proveedores del código
 * (CATEGORIA_PROVEEDORES); si el Excel la llama «RS Pago proveedores», también entra.
 */
export const CATEGORIAS_CONCEPTOS_PIO: Readonly<Record<string, string>> = {
  rs_pago_proveedores: 'conceptos_pio_pago_proveedores',
  rs_proveedores: 'conceptos_pio_pago_proveedores',
  rs_pago_mayorista: 'conceptos_pio_pago_mayorista',
  rs_gastos_recurrentes: 'conceptos_pio_gastos_recurrentes',
};
/** Nombre normalizado para el diagnóstico (claveCategoria; empieza por letra o «_», como exige la barrera). */
const nombreDiagnostico = (s: string) => { const k = claveCategoria(s); return (/^[a-z_]/.test(k) ? k : `_${k}`).slice(0, 63); };
/**
 * H7-LAB-1: diagnóstico de la asignación CIF → fila (solo recuentos, sí/no y nombres normalizados; nunca importes ni CIF):
 *   cif_fila_disponible (se usa la tabla) | cif_fila_filas (vigentes) | cif_fila_manda_factura | cif_fila_gana_mayor;
 *   venc_sin_fila (vencimientos futuros con CIF sin fila: no suman) | venc_abonos_pendientes_aplicar (abonos de filas
 *   GANA_MAYOR: no suman ni restan); H7-LAB-1b: de cada uno y de venc_ambiguos (nombre comercial con varias filas),
 *   _eur + _negativa (neto de los conocidos), _eur_disponible y _sin_importe;
 *   conceptos_pio_pago_proveedores | _pago_mayorista | _gastos_recurrentes: conceptos de esas categorías del Excel de PIO
 *   (importación vigente), normalizados, sin importes, para que Pío elija la fila de cada CIF.
 */
export function diagnosticoCifFila(d: Pick<DatosCashflow, 'importes'>, r: ResultadoCashflow): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {
    cif_fila_disponible: r.facturas.cif_fila.disponible,
    cif_fila_filas: r.facturas.cif_fila.filas,
    cif_fila_manda_factura: r.facturas.cif_fila.manda_factura,
    cif_fila_gana_mayor: r.facturas.cif_fila.gana_mayor,
    // H7-LAB-1 (Pío, 16/12): filas de PIO cuyo concepto no coincide con ninguna fila del Excel de PIO (debe ser 0 tras la carga).
    cif_fila_concepto_sin_coincidencia: r.facturas.cif_fila.concepto_sin_coincidencia,
    cif_fila_concepto_ambiguo: r.facturas.cif_fila.concepto_ambiguo,
    venc_sin_fila: r.fuera.venc_sin_fila.length,
    venc_abonos_pendientes_aplicar: r.fuera.venc_abonos_pendientes.length,
  };
  // H7-LAB-1b: euros que no suman (neto = cargos − abonos de los conocidos; totalVencimientos). Sin ninguno conocido:
  // _eur_disponible false y sin _eur (nunca 0); _sin_importe: importe null o sentido no documentado.
  for (const [k, vs] of [['venc_sin_fila', r.fuera.venc_sin_fila], ['venc_abonos_pendientes_aplicar', r.fuera.venc_abonos_pendientes],
    ['venc_ambiguos', r.fuera.venc_ambiguos]] as const) {
    const t = totalVencimientos(vs);
    out[`${k}_eur_disponible`] = t.neto !== null;
    if (t.neto !== null) eurEntero(out, k, Math.round(t.neto * 100));
    out[`${k}_sin_importe`] = t.desconocidos;
  }
  const listas = new Map<string, Set<string>>([...new Set(Object.values(CATEGORIAS_CONCEPTOS_PIO))].map((k) => [k, new Set<string>()]));
  for (const f of d.importes) {
    const lista = CATEGORIAS_CONCEPTOS_PIO[claveCategoria(f.categoria)];
    if (f.cuenta !== CUENTA_VENCIMIENTOS || lista === undefined || f.concepto === null) continue;
    listas.get(lista)?.add(nombreDiagnostico(f.concepto));
  }
  for (const [k, s] of listas) out[k] = [...s].sort();
  return out;
}

/** Fuente de una cifra prevista, para la «fuente dominante» del diagnóstico (minúsculas: etiqueta permitida). */
function fuenteDiagnostico(c: Celda): string {
  if (c.fuente === 'MEDIA') return c.media?.regla === 'ANIO_ANTERIOR' ? 'anio_anterior' : 'media';
  return c.fuente.toLowerCase();
}
/**
 * H7-VENC-2: diagnóstico de «manda la factura» (recuentos y euros enteros; nunca un proveedor fuera de MAYORISTAS, una
 * factura ni un concepto):
 *   facturas_avisos_importe | _fecha | _negativo (bloque «Facturas que no coinciden con el Excel» y negativos fuera);
 *   facturas_decenas_factura | _provisional | _absorbida | _apunte_no_suma | _solo_abono;
 *   venc_regla_manda_factura (lista blanca CONCEPTOS_CON_CIF, FEDERACIÓ incluida) | venc_regla_gana_mayor (el resto);
 *   H7-VENC-3 (corrección 2): venc_decenas_parciales | venc_decenas_cerradas | venc_parcial_gana_estimacion |
 *     venc_parcial_gana_factura; plazo_mediana_<proveedor> (días) | plazo_disponible_<proveedor> | facturas_base_<proveedor>;
 *   vencimientos_servicio_fedefarma | _eur (H7-VENC-3: facturas NO_REQUIERE_CONCILIACION de Fedefarma que suman en
 *     FEDERACIÓ, decenas futuras; neto en euros enteros);
 *   venc_enlace_por_cif | _por_nombre | _sin_concepto | _ambiguos (vencimientos futuros) y conceptos_cif_aplicados |
 *     _sin_coincidencia | _ambiguos (CONCEPTOS_CON_CIF: ALLIANCE, COFARES o FEDERACIÓ sin fila en su categoría del
 *     Excel = sin_coincidencia) | _vuelta_regla_anterior (vencimientos de esas filas que entran por el enlace de d7b4611,
 *     con «gana el mayor»; nunca a «sin concepto»); conceptos_cif_candidatos (en diagnosticoCashflow);
 *   paralelo_<mayorista>_seguidas | _umbral | _ok | _con_aviso | _solo_factura | _solo_excel (contador en paralelo);
 *   regla nueva frente a la anterior (H7-REAL-5, gana el mayor), por mayorista y cuenta, decenas futuras:
 *     venc_factura_<k> (con factura), venc_antes_gana_base_<k> (antes ganaba el apunte o el Excel), venc_cambia_<k>
 *     (otra cifra en el saldo) y venc_cambia_<k>_eur + _negativa (Σ nueva − anterior de esas decenas).
 */
export function diagnosticoFacturas(r: ResultadoCashflow, antes: ResultadoCashflow): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {};
  const f = r.facturas;
  for (const t of ['IMPORTE', 'FECHA', 'NEGATIVO'] as const) out[`facturas_avisos_${t.toLowerCase()}`] = f.avisos.filter((a) => a.tipo === t).length;
  for (const [k, n] of Object.entries(f.decenas)) out[`facturas_decenas_${k}`] = n;
  // Lista blanca (CITA_MANDA_FACTURA): decenas con «manda la factura» frente a «gana el mayor» (el resto).
  out.venc_regla_manda_factura = f.regla.manda_factura;
  out.venc_regla_gana_mayor = f.regla.gana_mayor;
  // H7-VENC-3 (corrección 2): decenas parciales y cerradas de la lista blanca (las dos suman venc_regla_manda_factura) y,
  // en las parciales, si ganó la estimación (Excel o media) o lo facturado; plazo de pago (mediana, días) y facturas de
  // la base por proveedor (plazo_disponible_<p> = false si no hay ninguna factura con las dos fechas).
  out.venc_decenas_parciales = f.parcial.decenas_parciales;
  out.venc_decenas_cerradas = f.parcial.decenas_cerradas;
  out.venc_parcial_gana_estimacion = f.parcial.gana_estimacion;
  out.venc_parcial_gana_factura = f.parcial.gana_factura;
  for (const p of f.plazos) {
    const k = claveCategoria(p.comercial);
    out[`facturas_base_${k}`] = p.facturas_base;
    out[`plazo_disponible_${k}`] = p.plazo !== null;
    if (p.plazo !== null) out[`plazo_mediana_${k}`] = p.plazo;
  }
  // H7-VENC-3 (CITA_SERVICIO_FEDEFARMA): facturas de servicio de Fedefarma (NO_REQUIERE_CONCILIACION) que cuentan en
  // FEDERACIÓ, decenas futuras en que suman los vencimientos: cuántas y su neto en euros enteros.
  let servicioN = 0;
  let servicioC = 0;
  for (const l of r.vistas[CUENTA_VENCIMIENTOS]?.lineas ?? []) {
    if (comercialDeConcepto(l.concepto) !== 'FEDEFARMA') continue;
    for (const x of Object.values(l.celdas)) {
      if (x.real || !x.en_saldo || x.fuente !== 'VENCIMIENTOS' || x.vencimientos === null || x.vencimientos === undefined) continue;
      for (const v of x.vencimientos.incluidos) {
        if (v.estado_conciliacion_cf !== ESTADO_NO_REQUIERE_CONCILIACION) continue;
        servicioN += 1;
        if (v.importe !== null) servicioC += v.sentido === 'ABONO' ? -Math.abs(Math.round(v.importe * 100)) : Math.round(v.importe * 100);
      }
    }
  }
  out.vencimientos_servicio_fedefarma = servicioN;
  out.vencimientos_servicio_fedefarma_eur = Math.round(servicioC / 100);
  for (const [k, n] of Object.entries(f.enlace)) out[`venc_enlace_${k}`] = n;
  for (const [k, n] of Object.entries(f.conceptos_cif)) out[`conceptos_cif_${k}`] = n;
  for (const p of f.paralelo) {
    if (!MAYORISTAS.includes(p.comercial)) continue;
    const k = `paralelo_${claveCategoria(p.comercial)}`;
    out[`${k}_seguidas`] = p.seguidas;
    out[`${k}_umbral`] = p.umbral;
    out[`${k}_ok`] = p.ok;
    out[`${k}_con_aviso`] = p.con_aviso;
    out[`${k}_solo_factura`] = p.solo_factura;
    out[`${k}_solo_excel`] = p.solo_excel;
  }
  const c = CUENTA_VENCIMIENTOS;
  const enSaldo = (x: Celda | undefined) => (x === undefined || !x.en_saldo || x.importe === null ? 0 : Math.round(x.importe * 100));
  const claves: string[] = [];
  for (const l of r.vistas[c]?.lineas ?? []) {
    const comercial = comercialDeConcepto(l.concepto);
    if (comercial === null || !MAYORISTAS.includes(comercial)) continue;
    const k = `${claveCategoria(comercial)}_${c.toLowerCase()}`;
    if (claves.includes(k)) continue; // una línea por mayorista (la primera)
    claves.push(k);
    const la = antes.vistas[c]?.lineas.find((x) => x.clave === l.clave);
    let factura = 0;
    let ganaBase = 0;
    let cambia = 0;
    let dif = 0;
    for (const d of r.decenas) {
      const x = l.celdas[d];
      const y = la?.celdas[d];
      if (x?.real || y?.real) continue;
      if (x?.factura?.motivo === 'FACTURA' || x?.factura?.motivo === 'PARCIAL') factura += 1;
      if (y !== undefined && y.vencimientos !== null && y.fuente !== 'VENCIMIENTOS') ganaBase += 1;
      const delta = enSaldo(x) - enSaldo(y);
      if (delta !== 0) { cambia += 1; dif += delta; }
    }
    out[`venc_factura_${k}`] = factura;
    out[`venc_antes_gana_base_${k}`] = ganaBase;
    out[`venc_cambia_${k}`] = cambia;
    eurEntero(out, `venc_cambia_${k}`, dif);
  }
  return out;
}

/** H7-REAL-10: cifras mayores por mes previsto en el diagnóstico. */
export const TOP_MES_PREVISTO = 5;

/**
 * H7-REAL-10: diagnóstico de las reglas de la previsión (decisión de Pío, 26/11/2026). Por cuenta (PIO, RITA):
 *   operativo_<cuenta>_real|_prevista: «Operativo (solo farmacia)» mensual (entero sin signo + _negativa + _disponible);
 *   conceptos_esporadicos_<cuenta> / conceptos_terminados_<cuenta>: cuántos (nunca sus nombres);
 *   doble_computo_<cuenta>_casos: conceptos y meses en que la regla 4 evitó un doble cómputo; _evitado (entero sin
 *     signo + _negativa + _disponible);
 *   H7-REAL-11: conceptos_baja_aplicados_<cuenta>, conceptos_baja_sin_coincidencia, conceptos_baja_ambiguos y
 *     equivalencias_cuenta_distinta (recuentos);
 *   H7-REAL-13: sin_prevision_aplicados_<cuenta>, sin_prevision_sin_coincidencia, sin_prevision_ambiguos y
 *     sin_prevision_eur_mes_evitado (recuentos; euros enteros);
 *   H7-REAL-12: reclasificaciones_aplicadas, _sin_coincidencia, _ambiguas, reclasificaciones_filas_<cuenta> y
 *     siempre_visibles_<cuenta>_existen|_hueco|_sin_categoria|_ambiguos (recuentos);
 *   top_<cuenta>_<aaaa_mm>_categorias|_fuentes|_eur|_sentido: por cada mes previsto (12 tras la última decena real), las 5
 *     mayores cifras previstas por concepto y mes (Σ de lo que entra en el saldo), de mayor a menor en valor absoluto,
 *     con la etiqueta de su categoría, su fuente dominante y entrada/salida. Nunca el concepto.
 */
export function diagnosticoReglasPrevision(r: ResultadoCashflow): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {};
  // H7-REAL-11: CONCEPTOS_DE_BAJA (aplicados por cuenta; prefijos sin coincidencia o ambiguos) y pares de equivalencia de
  // «misma cuenta» con los nombres en cuentas distintas (no fusionados).
  out.conceptos_baja_sin_coincidencia = r.bajas.sin_coincidencia;
  out.conceptos_baja_ambiguos = r.bajas.ambiguos;
  for (const c of CUENTAS_CASHFLOW) out[`conceptos_baja_aplicados_${c.toLowerCase()}`] = r.bajas.aplicados[c] ?? 0;
  out.equivalencias_cuenta_distinta = r.equivalencias.cuenta_distinta;
  // H7-REAL-13: CONCEPTOS_SIN_PREVISION (aplicados por cuenta; nombres sin coincidencia o ambiguos; euros al mes de
  // estimación evitada, entero ≥ 0). Solo recuentos.
  for (const c of CUENTAS_CASHFLOW) out[`sin_prevision_aplicados_${c.toLowerCase()}`] = r.sin_prevision.aplicados[c] ?? 0;
  out.sin_prevision_sin_coincidencia = r.sin_prevision.sin_coincidencia;
  out.sin_prevision_ambiguos = r.sin_prevision.ambiguos;
  out.sin_prevision_eur_mes_evitado = r.sin_prevision.eur_mes_evitado;
  // H7-REAL-12: RECLASIFICACION_CONCEPTOS (aplicadas; sin coincidencia o ambiguas: no se aplican) y
  // CONCEPTOS_SIEMPRE_VISIBLES por cuenta: en el Excel (o concepto nuevo), hueco (solo su categoría), sin categoría y
  // ambiguos. Solo recuentos (nunca el nombre del concepto).
  out.reclasificaciones_aplicadas = CUENTAS_CASHFLOW.reduce((a, c) => a + (r.reclasificaciones.aplicadas[c] ?? 0), 0);
  out.reclasificaciones_sin_coincidencia = r.reclasificaciones.sin_coincidencia;
  out.reclasificaciones_ambiguas = r.reclasificaciones.ambiguas;
  for (const c of CUENTAS_CASHFLOW) {
    const k = c.toLowerCase();
    out[`reclasificaciones_filas_${k}`] = r.reclasificaciones.filas[c] ?? 0;
    const sv = r.siempre_visibles[c] ?? [];
    out[`siempre_visibles_${k}_existen`] = sv.filter((x) => x.estado === 'EXISTE').length;
    out[`siempre_visibles_${k}_hueco`] = sv.filter((x) => x.estado === 'HUECO').length;
    out[`siempre_visibles_${k}_sin_categoria`] = sv.filter((x) => x.estado === 'SIN_CATEGORIA').length;
    out[`siempre_visibles_${k}_ambiguos`] = sv.filter((x) => x.estado === 'AMBIGUO').length;
  }
  for (const cuenta of CUENTAS_CASHFLOW) {
    const k = cuenta.toLowerCase();
    const v = r.vistas[cuenta];
    const L = v?.ultima_real ?? null;
    const op = v ? variacionOperativa(v, r.decenas) : { real: null, prevista: null };
    eurMes(out, `operativo_${k}_real`, op.real === null ? null : Math.round(op.real.por_mes * 100));
    eurMes(out, `operativo_${k}_prevista`, op.prevista === null ? null : Math.round(op.prevista.por_mes * 100));
    const p = r.prevision[cuenta];
    out[`conceptos_esporadicos_${k}`] = p?.esporadicos.length ?? 0;
    out[`conceptos_terminados_${k}`] = p?.terminados.length ?? 0;
    out[`doble_computo_${k}_casos`] = p?.doble_computo.casos ?? 0;
    eurMes(out, `doble_computo_${k}_evitado`, p ? Math.round(p.doble_computo.evitado * 100) : null);
    if (!v || L === null) continue;
    const hasta = moverDecena(L, 3 * MESES_INDICADOR);
    const previstas = r.decenas.filter((d) => d > L && d <= hasta);
    for (const ym of [...new Set(previstas.map((d) => d.slice(0, 7)))]) {
      const ds = previstas.filter((d) => d.slice(0, 7) === ym);
      const cifras: { cat: string; fuente: string; c: number }[] = [];
      for (const l of v.lineas) {
        if (l.clase === 'TRASPASO') continue;
        let c = 0;
        let hay = false;
        const fuentes = new Map<string, number>();
        for (const d of ds) {
          const x = l.celdas[d];
          if (!x || !x.en_saldo || x.importe === null) continue;
          const ct = Math.round(x.importe * 100);
          c += ct;
          hay = true;
          const f = fuenteDiagnostico(x);
          fuentes.set(f, (fuentes.get(f) ?? 0) + Math.abs(ct));
        }
        if (!hay || c === 0) continue;
        const dom = [...fuentes].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0][0];
        cifras.push({ cat: claveCategoria(l.clase === 'TRASPASO_EXTERNO' ? `${l.categoria} externo` : l.categoria), fuente: dom, c });
      }
      const top = cifras.sort((a, b) => Math.abs(b.c) - Math.abs(a.c) || a.cat.localeCompare(b.cat)).slice(0, TOP_MES_PREVISTO);
      const pre = `top_${k}_${ym.replace('-', '_')}`;
      out[`${pre}_categorias`] = top.map((x) => x.cat);
      out[`${pre}_fuentes`] = top.map((x) => x.fuente);
      out[`${pre}_eur`] = top.map((x) => Math.round(Math.abs(x.c) / 100));
      out[`${pre}_sentido`] = top.map((x) => (x.c > 0 ? 'entrada' : 'salida'));
    }
  }
  return out;
}
/**
 * Diagnóstico de impuestos (Pío, 20/12/2026), calculado con los apuntes (entradaMotor). Categorías «RS Modelo …»
 * (esModeloTrimestral: 100, 111, 115, 130, 303…), decenas previstas de los 12 meses tras la última real de cada cuenta:
 *   impuestos_<cuenta>_<aaaa_mm>_categorias | _fuentes | _eur: solo los meses con alguna cifra; por categoría, Σ de lo que
 *     entra en el saldo (euros enteros sin signo) y su fuente dominante (manual = apunte, anio_anterior, media, excel,
 *     vencimientos). Tres listas paralelas, como top_*: la barrera de check:real no admite «categoria:fuente:eur».
 *   impuestos_duplicado: meses (por cuenta) con un apunte en una categoría «RS Modelo …» y, a la vez, una cifra del año
 *     anterior en OTRA categoría «RS Modelo …» (p. ej., la renta apuntada en el 130 y la del año anterior en el 100). Debe ser 0.
 *   renta_prevista_12m_eur | renta_real_12m_eur: Modelo 100 + Modelo 130 de junio y noviembre, PIO + RITA; prevista (12
 *     meses tras la última real) frente a la real (12 meses hasta la última real). Euros enteros sin signo.
 */
export function diagnosticoImpuestos(r: ResultadoCashflow): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {};
  const n = (c: string) => normalDiag(c);
  const esRenta = (categoria: string, d: string) => /^RS MODELO 100\b/.test(n(categoria))
    || (/^RS MODELO 130\b/.test(n(categoria)) && (d.slice(5, 7) === '06' || d.slice(5, 7) === '11'));
  const esAnio = (x: Celda) => x.media?.regla === 'ANIO_ANTERIOR' && (x.fuente === 'MEDIA' || x.suma_media !== null);
  let duplicado = 0;
  let rentaPrev = 0;
  let rentaReal = 0;
  for (const cuenta of CUENTAS_CASHFLOW) {
    const k = cuenta.toLowerCase();
    const v = r.vistas[cuenta];
    const L = v?.ultima_real ?? null;
    if (!v || L === null) continue;
    const hasta = moverDecena(L, 3 * MESES_INDICADOR);
    const desdeReal = moverDecena(L, -3 * MESES_INDICADOR);
    const lineas = v.lineas.filter((l) => esModeloTrimestral(l.categoria));
    for (const l of lineas) {
      for (const x of Object.values(l.celdas)) {
        if (x.importe === null || !x.real || x.decena <= desdeReal || x.decena > L || !esRenta(l.categoria, x.decena)) continue;
        rentaReal += Math.round(x.importe * 100);
      }
    }
    const previstas = r.decenas.filter((d) => d > L && d <= hasta);
    for (const ym of [...new Set(previstas.map((d) => d.slice(0, 7)))]) {
      const ds = previstas.filter((d) => d.slice(0, 7) === ym);
      const porCat = new Map<string, { c: number; fuentes: Map<string, number> }>();
      const conApunte = new Set<string>();
      const conAnio = new Set<string>();
      for (const l of lineas) {
        const cat = claveCategoria(l.categoria);
        for (const d of ds) {
          const x = l.celdas[d];
          if (!x || !x.en_saldo || x.importe === null) continue;
          const ct = Math.round(x.importe * 100);
          if (esRenta(l.categoria, d)) rentaPrev += ct;
          if (x.fuente === 'MANUAL') conApunte.add(cat);
          if (esAnio(x)) conAnio.add(cat);
          const p = porCat.get(cat) ?? { c: 0, fuentes: new Map<string, number>() };
          p.c += ct;
          const f = fuenteDiagnostico(x);
          p.fuentes.set(f, (p.fuentes.get(f) ?? 0) + Math.abs(ct));
          porCat.set(cat, p);
        }
      }
      if ([...conApunte].some((a) => [...conAnio].some((b) => b !== a))) duplicado += 1;
      const cifras = [...porCat].filter(([, p]) => p.c !== 0).sort(([a], [b]) => a.localeCompare(b));
      if (cifras.length === 0) continue;
      const pre = `impuestos_${k}_${ym.replace('-', '_')}`;
      out[`${pre}_categorias`] = cifras.map(([c]) => c);
      out[`${pre}_fuentes`] = cifras.map(([, p]) => [...p.fuentes].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0][0]);
      out[`${pre}_eur`] = cifras.map(([, p]) => Math.round(Math.abs(p.c) / 100));
    }
  }
  out.impuestos_duplicado = duplicado;
  out.renta_prevista_12m_eur = Math.round(Math.abs(rentaPrev) / 100);
  out.renta_real_12m_eur = Math.round(Math.abs(rentaReal) / 100);
  return out;
}

/** Importe mensual en euros enteros sin signo + sí/no «negativa» (la barrera de check:real solo admite enteros ≥ 0). */
function eurMes(out: Record<string, ValorDiagnostico>, k: string, centimosMes: number | null): void {
  out[`${k}_disponible`] = centimosMes !== null;
  if (centimosMes === null) return;
  out[`${k}_eur_mes`] = Math.round(Math.abs(centimosMes) / 100);
  out[`${k}_negativa`] = centimosMes < 0;
}
/** Importe en euros enteros sin signo + sí/no «negativa» (la barrera de check:real solo admite enteros ≥ 0). */
function eurEntero(out: Record<string, ValorDiagnostico>, k: string, centimos: number): void {
  out[`${k}_eur`] = Math.round(Math.abs(centimos) / 100);
  out[`${k}_negativa`] = centimos < 0;
}

/** H7-VENC-1: destino de un vencimiento futuro en Cashflow (exhaustivos y excluyentes; no_localizados = control, 0). */
export const DESTINOS_VENCIMIENTO_FUTURO = ['incluidos', 'excluidos_por_tipo', 'excluidos_cargo_negativo', 'excluidos_ya_en_banco',
  'excluidos_sin_concepto', 'excluidos_solo_abono', 'excluidos_concepto_ambiguo', 'excluidos_sin_fila', 'excluidos_abono_pendiente',
  'no_localizados'] as const;
export type DestinoVencimientoFuturo = (typeof DESTINOS_VENCIMIENTO_FUTURO)[number];
/** Etiqueta del tipo para el diagnóstico: la de categoriaTipoDocumental; «no_leido» si la lectura no trajo el campo. */
const etiquetaTipo = (t: string | null | undefined): string => (t === undefined ? 'no_leido' : categoriaTipoDocumental(t));

/**
 * H7-VENC-1 (circuito, 08/12/2026; decisión de Pío: diagnóstico antes de cambiar el origen del tipo). Solo informa: el
 * sentido sigue saliendo de datos_extraidos (regla H4c-2). Vencimientos del sistema (PIO) con fecha en una decena
 * futura de Cashflow (posterior a la última real de PIO), por destino en el cálculo:
 *   vencimientos_futuros (total), vencimientos_futuros_disponible (hay decena real), vencimientos_sin_fecha;
 *   H7-S4: vencimientos_fuera_del_banco (recuento, cualquier fecha; fuera de todas las demás claves);
 *   H7-LAB-1b: vencimientos_decena_real_sin_pagar (+ _eur, _negativa, _eur_disponible, _sin_importe);
 *   M48-WEB: vencimientos_no_requiere_conciliacion (futuros de facturas NO_REQUIERE_CONCILIACION; solo recuento);
 *   vencimientos_futuros_incluidos: entran en la previsión de su concepto y decena (comparados con la previsión base:
 *     gane quien gane); _eur + _negativa: neto (cargos − abonos) de los de importe conocido; _importe_null;
 *     _col_<tipo>: por la columna facturas.tipo_documento (etiqueta fija), con su _eur + _negativa;
 *   vencimientos_excluidos_por_tipo: sentido NO_DOCUMENTADO (no suman); _col_<tipo> y _ext_<tipo> (datos_extraidos);
 *     _eur + _negativa (suma literal de los importes conocidos);
 *   vencimientos_futuros_excluidos_cargo_negativo | _ya_en_banco | _sin_concepto (sin nombre comercial con concepto) |
 *     H7-VENC-2: _solo_abono (decena con solo abonos: no sustituye) | _concepto_ambiguo (enlace con varias líneas) |
 *     H7-LAB-1b: _sin_fila (CIF sin fila en la asignación) | _abono_pendiente (abono de una fila GANA_MAYOR) |
 *     _no_localizados (control: debería ser 0);
 *   por mayorista (MAYORISTAS, por su nombre comercial): vencimientos_futuros_<mayorista>_incluidos (+ _eur, _negativa),
 *     _excluidos_por_tipo y _excluidos_otros.
 * Etiquetas de tipo: CATEGORIAS_TIPO_DOCUMENTAL (nunca el valor libre) y «no_leido». Nunca un proveedor fuera de
 * MAYORISTAS, una factura ni un concepto.
 */
export function diagnosticoVencimientosCashflow(r: ResultadoCashflow, todos: readonly VencimientoCashflow[]): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {};
  // H7-S4: los que no pasan por el banco (esFueraDelBanco: marca S4 + CIF de Fedefarma), con cualquier fecha: solo su
  // recuento. No entran en ninguna otra clave (ni futuros ni decenas reales sin pagar; no_localizados sigue en 0).
  out.vencimientos_fuera_del_banco = r.fuera.venc_fuera_del_banco.length;
  // M56B: neto negativo tras abonos de Dermofarm (fuera del cálculo): solo su recuento, y solo si hay alguno (clave ausente con 0).
  const netoNeg = r.fuera.venc_abono_neto_negativo?.length ?? 0;
  if (netoNeg > 0) out.vencimientos_abono_neto_negativo = netoNeg;
  const vencimientos = todos.filter((v) => v.fuera_del_banco !== true && v.abono_neto_negativo !== true);
  const L = r.vistas[CUENTA_VENCIMIENTOS]?.ultima_real ?? null;
  const finReal = L === null ? null : finDecena(L);
  out.vencimientos_futuros_disponible = L !== null;
  out.vencimientos_sin_fecha = vencimientos.filter((v) => v.fecha_vencimiento === null).length;
  // H7-LAB-1b (cierre): sin pagar con fecha en una decena real (cashflow.ts, «decenas ya reales»: no suman, lo real es el
  // Excel); recuento y euros (totalVencimientos). Los pagados en decena real no tienen clave (lo previsto).
  const dr = r.fuera.venc_en_decenas_reales;
  const tdr = totalVencimientos(dr);
  out.vencimientos_decena_real_sin_pagar = dr.length;
  out.vencimientos_decena_real_sin_pagar_eur_disponible = tdr.neto !== null;
  if (tdr.neto !== null) eurEntero(out, 'vencimientos_decena_real_sin_pagar', Math.round(tdr.neto * 100));
  out.vencimientos_decena_real_sin_pagar_sin_importe = tdr.desconocidos;
  const futuros = L === null ? [] : vencimientos.filter((v) => v.fecha_vencimiento !== null && decenaDe(v.fecha_vencimiento.slice(0, 10)) > L);
  out.vencimientos_futuros = futuros.length;
  // M48-WEB: vencimientos futuros de facturas que no requieren conciliación (servicios; en Cashflow cuentan como los
  // demás desde aab5d58). Solo recuento.
  out.vencimientos_no_requiere_conciliacion = futuros.filter((v) => v.estado_conciliacion_cf === ESTADO_NO_REQUIERE_CONCILIACION).length;

  // Destino de cada uno, con la precedencia del motor (desgloseVencimientos): ya en el banco > sentido no documentado
  // (con importe) > cargo negativo > incluido. Un incluido de sentido no documentado (importe null) tampoco suma: por tipo.
  const destino = new Map<string, DestinoVencimientoFuturo>();
  const marcar = (vs: readonly VencimientoCashflow[], d: DestinoVencimientoFuturo) => { for (const v of vs) if (!destino.has(v.vencimiento_id)) destino.set(v.vencimiento_id, d); };
  // H7-VENC-2: decena con solo abonos (no sustituye; su desglose va en la celda, pero no suman).
  marcar(r.fuera.venc_solo_abono, 'excluidos_solo_abono');
  for (const l of r.vistas[CUENTA_VENCIMIENTOS]?.lineas ?? []) {
    for (const c of Object.values(l.celdas)) {
      if (c.real || c.vencimientos === null) continue;
      const dv = c.vencimientos;
      marcar(dv.ya_en_banco, 'excluidos_ya_en_banco');
      marcar(dv.no_documentado, 'excluidos_por_tipo');
      marcar(dv.cargo_negativo, 'excluidos_cargo_negativo');
      marcar(dv.incluidos.filter((v) => v.sentido === 'NO_DOCUMENTADO'), 'excluidos_por_tipo');
      marcar(dv.incluidos, 'incluidos');
    }
  }
  for (const v of r.fuera.venc_no_suman) {
    const ya = yaEnBanco(v, finReal); // M55-web: también lo pagado según banco
    marcar([v], ya ? 'excluidos_ya_en_banco' : v.importe !== null && v.sentido === 'NO_DOCUMENTADO' ? 'excluidos_por_tipo'
      : v.cargo_negativo ? 'excluidos_cargo_negativo' : 'no_localizados');
  }
  marcar(r.fuera.venc_sin_concepto, 'excluidos_sin_concepto');
  marcar(r.fuera.venc_ambiguos, 'excluidos_concepto_ambiguo');
  // H7-LAB-1b: asignación CIF → fila: con CIF sin fila (no suman) y abonos de filas GANA_MAYOR (ni suman ni restan).
  marcar(r.fuera.venc_sin_fila, 'excluidos_sin_fila');
  marcar(r.fuera.venc_abonos_pendientes, 'excluidos_abono_pendiente');
  const de = (d: DestinoVencimientoFuturo) => futuros.filter((v) => (destino.get(v.vencimiento_id) ?? 'no_localizados') === d);

  const cent = (v: VencimientoCashflow) => Math.round((v.importe as number) * 100);
  const neto = (vs: readonly VencimientoCashflow[]) => vs.reduce((a, v) => a + (v.importe === null ? 0 : v.sentido === 'ABONO' ? -Math.abs(cent(v)) : v.sentido === 'CARGO' ? cent(v) : 0), 0);
  const literal = (vs: readonly VencimientoCashflow[]) => vs.reduce((a, v) => a + (v.importe === null ? 0 : cent(v)), 0);
  const tipos = [...CATEGORIAS_TIPO_DOCUMENTAL, 'no_leido'];

  const incluidos = de('incluidos');
  out.vencimientos_futuros_incluidos = incluidos.length;
  eurEntero(out, 'vencimientos_futuros_incluidos', neto(incluidos));
  out.vencimientos_futuros_incluidos_importe_null = incluidos.filter((v) => v.importe === null).length;
  for (const t of tipos) {
    const vs = incluidos.filter((v) => etiquetaTipo(v.tipo_documento) === t);
    out[`vencimientos_futuros_incluidos_col_${t}`] = vs.length;
    eurEntero(out, `vencimientos_futuros_incluidos_col_${t}`, neto(vs));
  }
  const porTipo = de('excluidos_por_tipo');
  out.vencimientos_excluidos_por_tipo = porTipo.length;
  eurEntero(out, 'vencimientos_excluidos_por_tipo', literal(porTipo));
  for (const t of tipos) {
    out[`vencimientos_excluidos_por_tipo_col_${t}`] = porTipo.filter((v) => etiquetaTipo(v.tipo_documento) === t).length;
    out[`vencimientos_excluidos_por_tipo_ext_${t}`] = porTipo.filter((v) => etiquetaTipo(v.tipo_documento_documental) === t).length;
  }
  for (const d of DESTINOS_VENCIMIENTO_FUTURO) if (d !== 'incluidos' && d !== 'excluidos_por_tipo') out[`vencimientos_futuros_${d}`] = de(d).length;

  for (const m of MAYORISTAS) {
    const k = `vencimientos_futuros_${claveCategoria(m)}`;
    const vs = futuros.filter((v) => v.proveedor_comercial === m);
    const inc = vs.filter((v) => destino.get(v.vencimiento_id) === 'incluidos');
    out[`${k}_incluidos`] = inc.length;
    eurEntero(out, `${k}_incluidos`, neto(inc));
    out[`${k}_excluidos_por_tipo`] = vs.filter((v) => destino.get(v.vencimiento_id) === 'excluidos_por_tipo').length;
    out[`${k}_excluidos_otros`] = vs.length - inc.length - (out[`${k}_excluidos_por_tipo`] as number);
  }
  return out;
}

/** H7-REAL-9: mayoristas (nombre comercial de CORRESPONDENCIAS_PROVEEDOR) del diagnóstico «Excel frente a media». */
export const MAYORISTAS: readonly string[] = ['ALLIANCE', 'HEFAME', 'COFARES', 'FEDEFARMA', 'LOGISTA PHARMA'];
/** Hasta 10 categorías por cuenta en «mayor diferencia». */
export const TOP_DIFERENCIA_PREVISION = 10;
/** H7-REAL-7: proveedores del grupo KENVUE (decisión de Pío, 25/11/2026) en los vencimientos: por el nombre. */
const PARECE_KENVUE = /JNTL|KENVUE|J(OH|HO)NSON/;

/**
 * H7-REAL-7: diagnóstico de la previsión (solo informa; no cambia ninguna regla). Ventanas del indicador: los 12 meses
 * reales hasta la última decena real de la cuenta y los 12 previstos tras ella (o lo que haya). Por cuenta (PIO, RITA) y
 * categoría (sin los traspasos internos, neutros), lo que entra en el saldo:
 *   prev_<cuenta>_<categoría>_real|_prevista: media mensual (`_eur_mes` entero sin signo, `_negativa`, `_disponible`);
 *   prev_<cuenta>_<categoría>_fuente: fuente dominante de la previsión (vencimientos, manual, excel, media, anio_anterior;
 *     ninguna si no hay previsión), por importe absoluto;
 *   prev_<cuenta>_top_diferencia: las 10 categorías con mayor |prevista − real| mensual, de mayor a menor;
 *   prev_<cuenta>_variacion_real|_prevista: variación media mensual del saldo de la cuenta (como el indicador);
 *   prev_<cuenta>_solo_prevision / _solo_real: categorías con previsión y ningún real en 12 meses, y al revés.
 * Equivalencias de concepto: `equivalencias_filas_<cuenta>` (filas del Excel sumadas bajo otro nombre) y, de los
 * vencimientos del sistema que parecen KENVUE por el nombre, cuántos tienen nombre comercial KENVUE y cuántos no.
 * Nunca un concepto ni un proveedor por su nombre: categorías como etiqueta (claveCategoria).
 */
export function diagnosticoPrevision(r: ResultadoCashflow, vencimientos: readonly VencimientoCashflow[]): Record<string, ValorDiagnostico> {
  const out: Record<string, ValorDiagnostico> = {};
  for (const cuenta of CUENTAS_CASHFLOW) {
    const k = cuenta.toLowerCase();
    const v = r.vistas[cuenta];
    const L = v?.ultima_real ?? null;
    out[`prev_${k}_disponible`] = v !== undefined && L !== null;
    if (!v || L === null) continue;
    const desde = moverDecena(L, -3 * MESES_INDICADOR);
    const hasta = moverDecena(L, 3 * MESES_INDICADOR);
    const reales = r.decenas.filter((x) => x > desde && x <= L && v.decenas[x]?.real);
    const previstas = r.decenas.filter((x) => x > L && x <= hasta);
    const cats = new Map<string, { real: number; prev: number; nReal: number; fuentes: Map<string, number> }>();
    for (const l of v.lineas) {
      if (l.clase === 'TRASPASO') continue;
      const ck = claveCategoria(l.clase === 'TRASPASO_EXTERNO' ? `${l.categoria} externo` : l.categoria);
      const x = cats.get(ck) ?? { real: 0, prev: 0, nReal: 0, fuentes: new Map<string, number>() };
      cats.set(ck, x);
      for (const dd of reales) {
        const c = l.celdas[dd];
        if (!c || !c.en_saldo || c.importe === null) continue;
        x.real += Math.round(c.importe * 100);
        x.nReal += 1;
      }
      for (const dd of previstas) {
        const c = l.celdas[dd];
        if (!c || !c.en_saldo || c.importe === null) continue;
        const ct = Math.round(c.importe * 100);
        x.prev += ct;
        const f = fuenteDiagnostico(c);
        x.fuentes.set(f, (x.fuentes.get(f) ?? 0) + Math.abs(ct));
      }
    }
    const mesesReal = reales.length / 3;
    const mesesPrev = previstas.length / 3;
    const diferencias: { ck: string; dif: number }[] = [];
    const soloPrev: string[] = [];
    const soloReal: string[] = [];
    for (const [ck, x] of [...cats].sort(([a], [b]) => a.localeCompare(b))) {
      const realMes = mesesReal > 0 ? x.real / mesesReal : null;
      const prevMes = mesesPrev > 0 ? x.prev / mesesPrev : null;
      eurMes(out, `prev_${k}_${ck}_real`, realMes);
      eurMes(out, `prev_${k}_${ck}_prevista`, prevMes);
      const dom = [...x.fuentes].filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0];
      out[`prev_${k}_${ck}_fuente`] = [dom ? dom[0] : 'ninguna'];
      diferencias.push({ ck, dif: Math.abs((prevMes ?? 0) - (realMes ?? 0)) });
      const hayPrev = [...x.fuentes.values()].some((n) => n > 0);
      if (hayPrev && x.nReal === 0) soloPrev.push(ck);
      if (!hayPrev && x.nReal > 0) soloReal.push(ck);
    }
    out[`prev_${k}_top_diferencia`] = diferencias.sort((a, b) => b.dif - a.dif || a.ck.localeCompare(b.ck)).slice(0, TOP_DIFERENCIA_PREVISION).map((x) => x.ck);
    out[`prev_${k}_solo_prevision`] = soloPrev;
    out[`prev_${k}_solo_real`] = soloReal;
    const vm = variacionMensual(v, r.decenas);
    eurMes(out, `prev_${k}_variacion_real`, vm.real === null ? null : Math.round(vm.real.por_mes * 100));
    eurMes(out, `prev_${k}_variacion_prevista`, vm.prevista === null ? null : Math.round(vm.prevista.por_mes * 100));
  }
  for (const cuenta of CUENTAS_CASHFLOW) out[`equivalencias_filas_${cuenta.toLowerCase()}`] = r.equivalencias.filas[cuenta] ?? 0;
  // H7-REAL-8: pares no fusionados por un prefijo que coincide con varios nombres o con ninguno (falla cerrado).
  out.equivalencias_ambiguas = r.equivalencias.ambiguas;
  out.equivalencias_sin_coincidencia = r.equivalencias.sin_coincidencia;
  const kenvue = vencimientos.filter((x) => PARECE_KENVUE.test(normalDiag(x.proveedor_nombre)) || x.proveedor_comercial === 'KENVUE');
  out.kenvue_venc_con_comercial = kenvue.filter((x) => x.proveedor_comercial === 'KENVUE').length;
  out.kenvue_venc_sin_comercial = kenvue.filter((x) => x.proveedor_comercial !== 'KENVUE').length;
  return out;
}
