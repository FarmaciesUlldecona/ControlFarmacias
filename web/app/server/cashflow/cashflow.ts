/**
 * H7: pantalla Cashflow. Módulo puro: lo usan el servidor (FIXTURES), el front (que recalcula al cambiar «Media / Excel»),
 * check_fixtures y las pruebas.
 *
 * Decisiones de Marc: el Excel es la referencia; la web solo lee lo importado (H7-AP1: escribe solo los apuntes de
 * previsión de la migración 40, en sus propias tablas: apuntes.ts). Decenas y mes. Por
 * cuenta bancaria (PIO, RITA) más consolidado. RITA activa en Cashflow solo con datos bancarios: a RITA nunca se le suman
 * vencimientos del sistema; solo lo que trae la importación del Excel y sus saldos de banco.
 *
 * Contrato de datos (migración 38, en producción; H7-REAL):
 *   cf_cashflow_importaciones (id, archivo_nombre, origen NOCHE|MANUAL, estado OK|ERROR, detalle_error, filas, importado_at,
 *                              vigente: como máximo una, siempre OK; una ERROR es solo cabecera, nunca vigente)
 *   cf_cashflow_cuentas       (codigo PIO|RITA|SL, farmacia: null en SL)
 *   cf_cashflow_importes      (id, importacion_id, cuenta, farmacia, decena_inicio, decena_fin, categoria "RE …"/"RS …",
 *                              concepto | null, importe ≠ 0 con el signo de la celda; sin fila = 0)
 *   cf_cashflow_saldos        (id, importacion_id, cuenta, farmacia, decena_inicio —el fin se deduce—, saldo_inicial,
 *                              saldo_formulas, saldo_bancos | null = decena aún no cuadrada con el banco)
 *   Solo se usan los importes y saldos de la importación vigente (nunca se mezclan importaciones).
 *
 * Reglas:
 *   Real = decenas hasta la última con saldo_bancos de cada cuenta; saldo de partida = ese saldo_bancos.
 *   Previsión (H7-REAL-2), por cuenta y categoría, en cada decena futura, por orden de prioridad (ORDEN_PRIORIDAD):
 *     a) PIO: vencimientos del sistema (contrato H6) de los conceptos del Excel enlazados por CIF o nombre comercial
 *        exacto (CONCEPTOS_CON_CIF y CORRESPONDENCIAS_PROVEEDOR, únicos puntos). H7-VENC-2: en la lista blanca
 *        (CONCEPTOS_CON_CIF, CITA_MANDA_FACTURA) manda la factura; si el Excel de esa decena (o de la contigua) no
 *        coincide, aviso naranja «Facturas que no coinciden con el Excel». El resto: gana el mayor en valor absoluto.
 *        H7-VENC-3: FEDERACIÓ en la lista blanca; sus facturas de servicio de Fedefarma (NO_REQUIERE_CONCILIACION)
 *        cuentan como factura suya.
 *     a') Apunte manual (H7-AP1, migración 40: sueltos y ocurrencias de recurrentes). Manda sobre el Excel y la media de
 *        su concepto y decena; con factura, no suma (H7-VENC-2).
 *     b) Lo anotado en las decenas futuras del Excel (RITA, y PIO para lo no cubierto por a).
 *     c) Si la categoría no tiene nada en esa decena (ni a, ni a', ni b): media de la misma posición de decena (1.ª, 2.ª o
 *        3.ª del mes) en los últimos N meses reales (N = CONFIG_CASHFLOW.meses_media, único punto). Todas las categorías
 *        RE y RS, también TPV, efectivo y SOE (cae en su decena); los traspasos, nunca (neutros). H7-REAL-10: ni las
 *        «no relacionadas» ni los traspasos externos (CATEGORIAS_SIN_MEDIA).
 *     d) «RS Modelo …» (impuestos trimestrales): la misma decena del mismo mes del año anterior, no la media.
 *     Sin doble cómputo: con a, a' o b en esa categoría y decena no se añade media. H7-REAL-3: en las categorías con
 *     vencimientos del sistema, por concepto: lo previsto sustituye solo a su concepto y el resto lleva la «media del
 *     resto» (la de la categoría sin esos conceptos). «Media / Excel» por categoría: con
 *     «Excel», solo lo anotado (la media queda a la vista sin sumar).
 *   H7-REAL-10 (decisión de Pío, 26/11/2026), por concepto:
 *     1) CATEGORIAS_SIN_MEDIA («no relacionadas con la farmacia» y traspasos externos): sin media; solo apunte o Excel.
 *     2) Esporádico (movimiento real en ≤ UMBRAL_ESPORADICO_MESES meses distintos de los últimos 12): el mismo mes del
 *        año anterior en la misma decena, como «RS Modelo …» (marca «año anterior»).
 *     3) Terminado (frecuente: ≥ 4 meses con movimiento en 12; sin movimiento en los últimos MESES_TERMINADO): sin media
 *        y aviso gris «Posible concepto terminado». Excel, apuntes y vencimientos siguen contando.
 *     4) Lo conocido (apunte, Excel, vencimientos: la cifra de cada decena) frente a la estimación se compara por concepto
 *        y MES, no por decena: si |Σ estimación del mes| > |Σ conocido del mes|, lo conocido en sus decenas y la
 *        diferencia en la decena habitual de la estimación; si no, solo lo conocido. Mes sin nada conocido: la
 *        estimación en cada decena. Con un apunte manual en el mes, el apunte manda: sin estimación ese mes. Así una
 *        paga extra o un Excel en otra decena no se suman dos veces.
 *   Saldo previsto = anterior + entradas − salidas. Traspasos entre cuentas propias: neutros en el consolidado. Los que no
 *   se compensan (traspasos a la SL, fondos…) no son aviso: solo una línea plegada con las decenas visibles.
 *   «No relacionadas con la farmacia»: cuentan en el saldo, no en el «cash flow generado farmacia».
 *   Importe ausente = null, nunca 0: no suma y se cuenta (el saldo queda «incompleto»).
 *
 * Signo (H7-2, decisión de Marc): el importe del Excel se usa con el signo de la celda, nunca en valor absoluto. RE suma
 * el valor tal cual; RS lo resta tal cual: un RS negativo (abono dentro de un proveedor, comisión devuelta) reduce las
 * salidas, y un RE negativo reduce las entradas. Categoría sin prefijo RE/RS: fuera, contada.
 *
 * H7-REAL:
 *   E7: en una decena real con saldo_bancos ≠ saldo_formulas se muestra la diferencia (informativa, nunca error).
 *   Cuadre de control: saldo_inicial + ΣRE − ΣRS = saldo_formulas por cuenta y decena (tolerancia 0,005 € por importe).
 *   Si no cuadra, aviso gris; la web no recalcula nada.
 *   Cuentas fuera de la pantalla (SL): contadas en «Fuera de la previsión».
 *
 * Solo sintaxis TypeScript borrable; sin dependencias del servidor (el front lo importa).
 */
import type { EstadoPago, Importe, SentidoVencimiento } from '../contrato.ts';
import { esPagado, type EstadoPagoVencimiento } from '../pagos/pagos.ts';
import type { EscrituraCashflow, PrevisionesCashflow } from './apuntes.ts';
import { cicloMotor, normalizarCifComparable, textoCifFilaNoDisponible, type AsignacionCifFila, type FilaCifCashflow, type ReglaCifFila } from './cif_fila.ts';

// ---------------------------------------------------------------------------
// Configuración (único punto)
// ---------------------------------------------------------------------------

export interface ConfigCashflow {
  /**
   * N de la media por posición de decena: últimos N meses reales (la misma decena del mes en cada uno). H7-REAL-8
   * (decisión de Pío, 25/11/2026): 12. Toda media: de categoría, «media del resto», por concepto y frente a vencimientos.
   */
  meses_media: number;
  // H7-VENC-2 (decisión de Pío, 11/12/2026): retirado `vencimientos_como_minimo` (H7-REAL-5, «gana el mayor»): manda
  // la factura (REGLA_VENCIMIENTOS). La regla anterior solo se calcula para compararla en check:real.
  /** Aviso gris si la importación vigente tiene más de estos días. */
  dias_importacion_antigua: number;
  /** Saldo mínimo de los avisos. */
  saldo_minimo: number;
  decenas_pasadas: number;
  decenas_proximas: number;
  meses_pasados: number;
  meses_proximos: number;
  /** Valores de `estado` de una importación correcta (cualquier otro = falló). */
  estados_importacion_ok: readonly string[];
}
export const CONFIG_CASHFLOW: ConfigCashflow = {
  meses_media: 12,
  dias_importacion_antigua: 5,
  saldo_minimo: 0,
  decenas_pasadas: 3,
  decenas_proximas: 9,
  meses_pasados: 3,
  meses_proximos: 9,
  estados_importacion_ok: ['OK'],
};

export const CUENTAS_CASHFLOW = ['PIO', 'RITA'] as const;
export type CuentaCashflow = (typeof CUENTAS_CASHFLOW)[number];
export type VistaCuenta = CuentaCashflow | 'CONSOLIDADO';
export const VISTAS_CUENTA: readonly VistaCuenta[] = ['PIO', 'RITA', 'CONSOLIDADO'];
/** Única cuenta a la que se suman vencimientos del sistema (RITA: solo datos bancarios). */
export const CUENTA_VENCIMIENTOS: CuentaCashflow = 'PIO';

export const TEXTO_SIN_DATOS = 'Todavía no hay datos importados';
/** Concepto de una fila del Excel sin concepto (concepto null). */
export const CONCEPTO_VACIO = 'Sin concepto';
/** Tolerancia del cuadre de control, por importe sumado (en euros). */
export const TOLERANCIA_CUADRE_POR_IMPORTE = 0.005;
export const TEXTO_POSIBLE_DUPLICADO = 'posible duplicado o diferencia';

/**
 * Orden de la previsión de una decena futura (MANUAL: hueco preparado, sin datos todavía). H7-VENC-2: en la decena con
 * factura (vencimientos del sistema que suman) manda la factura: ni el apunte, ni el Excel, ni la media suman allí.
 */
export const ORDEN_PRIORIDAD = ['VENCIMIENTOS', 'MANUAL', 'EXCEL', 'MEDIA'] as const;
/** Cómo se estima una categoría sin nada en la decena: media por posición o, en los modelos trimestrales, año anterior. */
export type ReglaEstimacion = 'POSICION' | 'ANIO_ANTERIOR';
// H7-REAL-9: ya no hay selector «Media / Excel» por categoría (la regla Excel frente a media aplica siempre) ni línea de
// «Media calculada» de categoría (cada concepto lleva su media en su línea).

/** Categoría donde se crea la línea de un proveedor del sistema que el Excel no tiene. */
export const CATEGORIA_PROVEEDORES = 'RS Proveedores';
/**
 * Correspondencias concepto del Excel → nombre comercial del sistema (H5-8). Único punto. El primer concepto de cada
 * entrada es el que se usa si el Excel no lo tiene.
 */
export const CORRESPONDENCIAS_PROVEEDOR: readonly { conceptos: readonly string[]; comercial: string }[] = [
  { conceptos: ['ALLIANCE'], comercial: 'ALLIANCE' },
  { conceptos: ['HEFAME'], comercial: 'HEFAME' },
  { conceptos: ['COFARES'], comercial: 'COFARES' },
  { conceptos: ['FEDERACIÓ', 'FEDERACIO', 'FEDEFARMA'], comercial: 'FEDEFARMA' },
  { conceptos: ['LOGISTA'], comercial: 'LOGISTA PHARMA' },
  // H7-REAL-7 (decisión de Pío, 25/11/2026): JNTL CONSUMER y JHONSON & JHONSON quedan como KENVUE (CONCEPTOS_EQUIVALENTES);
  // los vencimientos del sistema con nombre comercial KENVUE van a esa línea (proveedor_comercial.ts).
  { conceptos: ['KENVUE'], comercial: 'KENVUE' },
];

/**
 * H7-VENC-2 (decisiones de Pío, 04/12 y 11/12/2026): «manda la factura, con aviso si no coincide». En la decena futura
 * con factura (vencimientos del sistema que suman), cuenta la factura; el apunte manual, el Excel y la media de esa
 * decena no suman. Único punto de las constantes.
 *   TOLERANCIA_FACTURA_EXCEL: aviso de importe si |factura − Excel| ≥ 0,10 € (tolerancia de presentación; no es la R11
 *     del motor de conciliación).
 *   DIAS_DECENA_CONTIGUA: sin Excel en la decena de la factura, el Excel de la decena contigua es la misma factura con
 *     otra fecha si el vencimiento cae a 3 días o menos del borde: aviso de fecha y ese Excel no suma (un solo cómputo).
 *   UMBRAL_PARALELO_DECENAS: decenas reales seguidas sin avisos (factura frente al Excel) del contador en paralelo. Solo
 *     informativo.
 *   ESTADO_REVISION_PROVISIONAL: factura en revisión de Pío: entra con su importe, marcada como provisional.
 */
export const TOLERANCIA_FACTURA_EXCEL = 0.10;
export const DIAS_DECENA_CONTIGUA = 3;
export const UMBRAL_PARALELO_DECENAS = 3;
export const ESTADO_REVISION_PROVISIONAL = 'PENDIENTE_REVISION_PIO';
/** Regla de los vencimientos frente a la previsión base: la de ahora y la anterior (H7-REAL-5), solo para check:real. */
export type ReglaVencimientos = 'FACTURA_MANDA' | 'MAYOR';
/**
 * H7-VENC-2: concepto del Excel enlazado con las facturas de un proveedor. Primero por CIF (el comparable de la factura);
 * si no hay CIF, por nombre comercial exacto (normal(): sin mayúsculas, acentos ni espacios dobles; nunca por prefijo).
 * El concepto se busca exacto en su cuenta y categoría: 0 o varias líneas → no se aplica (se cuenta en check:real) y sus
 * vencimientos van a «sin concepto».
 */
export interface ConceptoConCif {
  cuenta: string;
  categoria: string;
  /** Nombre exacto en el Excel. */
  concepto: string;
  /** Nombre comercial del sistema (proveedor_comercial de sus facturas). */
  comercial: string;
  /** CIF comparable; null = pendiente de Pío (se enlaza por nombre comercial exacto). */
  cif: string | null;
  cita: string;
}
/**
 * Fila ALLIANCE y fila COFARES de PIO: solo facturas (la única excepción, el préstamo de Alliance, es otra fila del Excel
 * sin factura: los vencimientos nunca la sustituyen y sigue con la regla de siempre). Categoría «RS Proveedores»
 * (CATEGORIA_PROVEEDORES) y CIF pendientes de confirmar por Pío.
 * Lista blanca cerrada de «manda la factura» (CITA_MANDA_FACTURA): solo estas filas. Cualquier otro concepto enlazado
 * por nombre comercial (HEFAME, LOGISTA, KENVUE…) sigue con «gana el mayor en valor absoluto».
 * H7-VENC-3: fila FEDERACIÓ de PIO (nombre exacto del Excel, CIF vacío de momento: enlace por nombre comercial
 * FEDEFARMA). Sus facturas de servicio (NO_REQUIERE_CONCILIACION: Movistar, cuota cooperativa…) van en esa misma fila
 * del Excel y cuentan como factura de FEDERACIÓ (CITA_SERVICIO_FEDEFARMA).
 */
export const CITA_MANDA_FACTURA = 'Pío 11/12: solo filas de facturas con autoridad nocturna';
/**
 * H7-VENC-3 (corrección): en el Excel real de PIO los mayoristas están en «RS Pago mayorista» (check:real:
 * cat_pio_rs_pago_mayorista_futuros), no en «RS Proveedores». Los nombres de concepto son los de CORRESPONDENCIAS_PROVEEDOR,
 * con los que ya enlazaban (d7b4611); el exacto se confirma con conceptos_cif_candidatos. Fila sin coincidencia (0 o
 * varias líneas): sus vencimientos vuelven al enlace anterior por nombre comercial, con «gana el mayor» (red de seguridad;
 * nunca quedan fuera por la lista blanca).
 */
export const CATEGORIA_MAYORISTAS_PIO = 'RS Pago mayorista';
export const CITA_FEDERACIO = 'Pío 11/12: fila solo facturas, sin préstamos; Fedefarma con autoridad nocturna desde la noche 11→12/12 (fedefarma-local 1.3.2); condiciones confirmadas 13/12';
export const CONCEPTOS_CON_CIF: readonly ConceptoConCif[] = [
  { cuenta: 'PIO', categoria: CATEGORIA_MAYORISTAS_PIO, concepto: 'ALLIANCE', comercial: 'ALLIANCE', cif: null, cita: 'Pío 04/12 y 11/12' },
  { cuenta: 'PIO', categoria: CATEGORIA_MAYORISTAS_PIO, concepto: 'COFARES', comercial: 'COFARES', cif: null, cita: 'Pío 04/12 y 11/12' },
  { cuenta: 'PIO', categoria: CATEGORIA_MAYORISTAS_PIO, concepto: 'FEDERACIÓ', comercial: 'FEDEFARMA', cif: null, cita: CITA_FEDERACIO },
];
/**
 * H7-VENC-3: estado de conciliación de las facturas de servicio (migración 48). Las de Fedefarma cuentan como factura de
 * FEDERACIÓ (no se excluyen ni se separan: suman con las de mercancía en la decena, un solo cómputo).
 */
export const ESTADO_NO_REQUIERE_CONCILIACION = 'NO_REQUIERE_CONCILIACION';
export const CITA_SERVICIO_FEDEFARMA = 'Marc 13/12: en el Excel van dentro de la fila FEDERACIÓ';
/**
 * H7-VENC-3 (corrección 2): decena PARCIAL o CERRADA de un proveedor de la lista blanca (CONCEPTOS_CON_CIF). Una factura
 * suelta no sustituye a la previsión de una decena cuyo periodo de facturación aún no ha terminado.
 *   Plazo: mediana, en días, de (vencimiento − fecha de factura) de sus facturas leídas (CARGO, con las dos fechas; una
 *     por factura: su primer vencimiento). Sin ninguna: sin plazo.
 *   Ciclo de facturación por proveedor (CICLOS_FACTURACION): Alliance decena, Cofares quincena, Fedefarma mes.
 *   Decena CERRADA: hoy ≥ fin del último periodo de facturación cuyas facturas vencen en ella (fin_decena − plazo,
 *     ampliado al ciclo) + DIAS_MARGEN_CIERRE. Sin plazo o sin ciclo: nunca cerrada (falla hacia la previsión).
 *   PARCIAL (no cerrada) con factura: cuenta el mayor en valor absoluto entre lo facturado y la estimación (el Excel de
 *     la decena si lo hay; si no, la media); marca «p», sin aviso de importe.
 *   CERRADA con factura: manda la factura (H7-VENC-2), con aviso si difiere del Excel.
 */
export type CicloFacturacion = 'DECENA' | 'QUINCENA' | 'MES';
export const CITA_CICLO_FACTURACION = 'ciclo de facturación (REGLAS_CRITICAS ae8fbc4)';
export const CICLOS_FACTURACION: readonly { comercial: string; ciclo: CicloFacturacion; cita: string }[] = [
  { comercial: 'ALLIANCE', ciclo: 'DECENA', cita: CITA_CICLO_FACTURACION },
  { comercial: 'COFARES', ciclo: 'QUINCENA', cita: CITA_CICLO_FACTURACION },
  { comercial: 'FEDEFARMA', ciclo: 'MES', cita: CITA_CICLO_FACTURACION },
];
export const DIAS_MARGEN_CIERRE = 5;
/** Plazo de pago de un proveedor de la lista blanca (check:real: plazo_mediana_<proveedor>, facturas_base_<proveedor>). */
export interface PlazoProveedor {
  comercial: string;
  ciclo: CicloFacturacion | null;
  /** Mediana en días (entera, por defecto); null = sin facturas con las dos fechas. */
  plazo: number | null;
  facturas_base: number;
}
/** Fecha ISO + n días. */
export function sumarDias(fecha: string, n: number): string {
  return new Date(Date.parse(`${fecha}T00:00:00Z`) + n * 86400000).toISOString().slice(0, 10);
}
/** Periodo de facturación (inicio y fin) que contiene una fecha, según el ciclo. */
export function periodoCiclo(fecha: string, ciclo: CicloFacturacion): { inicio: string; fin: string } {
  const ym = fecha.slice(0, 7);
  if (ciclo === 'DECENA') { const i = decenaDe(fecha); return { inicio: i, fin: finDecena(i) }; }
  if (ciclo === 'QUINCENA') return Number(fecha.slice(8, 10)) <= 15 ? { inicio: `${ym}-01`, fin: `${ym}-15` } : { inicio: `${ym}-16`, fin: finDeMes(ym) };
  return { inicio: `${ym}-01`, fin: finDeMes(ym) };
}
/** Mediana entera (por defecto) de una lista de días; null si está vacía. */
export function medianaDias(xs: readonly number[]): number | null {
  if (xs.length === 0) return null;
  const s = [...xs].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 === 1 ? s[m] : Math.floor((s[m - 1] + s[m]) / 2);
}
/** Plazo de pago (mediana de vencimiento − fecha de factura) de unos vencimientos de un mismo proveedor. */
export function plazoDeVencimientos(vs: readonly VencimientoCashflow[]): { plazo: number | null; facturas_base: number } {
  const porFactura = new Map<string, { factura: string; venc: string }>();
  for (const v of vs) {
    const ff = v.fecha_factura?.slice(0, 10) ?? null;
    const fv = v.fecha_vencimiento?.slice(0, 10) ?? null;
    if (v.sentido !== 'CARGO' || ff === null || fv === null || !esFecha(ff) || !esFecha(fv) || fv < ff) continue;
    const p = porFactura.get(v.factura_id);
    if (p === undefined || fv < p.venc) porFactura.set(v.factura_id, { factura: ff, venc: fv });
  }
  const dias = [...porFactura.values()].map((x) => diasEntre(x.factura, x.venc));
  return { plazo: medianaDias(dias), facturas_base: dias.length };
}
/**
 * Fin del último periodo de facturación cuyas facturas vencen en la decena (fin_decena − plazo, ampliado al ciclo) y
 * fecha desde la que la decena está cerrada (+ DIAS_MARGEN_CIERRE). null sin plazo o sin ciclo.
 */
export function cierreDecena(decena: string, plazo: number | null, ciclo: CicloFacturacion | null): { fin_periodo: string; cerrada_desde: string } | null {
  if (plazo === null || ciclo === null) return null;
  const fin = periodoCiclo(sumarDias(finDecena(decena), -plazo), ciclo).fin;
  return { fin_periodo: fin, cerrada_desde: sumarDias(fin, DIAS_MARGEN_CIERRE) };
}
/** ¿Decena cerrada hoy para ese plazo y ciclo? Sin plazo o sin ciclo: nunca. */
export function decenaCerrada(decena: string, hoy: string, plazo: number | null, ciclo: CicloFacturacion | null): boolean {
  const c = cierreDecena(decena, plazo, ciclo);
  return c !== null && hoy >= c.cerrada_desde;
}
/** CIF comparable: la normalización única de cif_fila.ts (H7-LAB-1b: también sin el prefijo «ES» de un NIF válido). */
const cifComparable = (s: string) => normalizarCifComparable(s) ?? '';

const normal =(s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toUpperCase().replace(/\s+/g, ' ').trim();

/**
 * H7-REAL-7 y H7-REAL-8 (decisiones de Pío, 25/11/2026): conceptos del Excel que son el mismo proveedor con otro nombre.
 * Único punto. Al leer los importes (real, Excel y, por tanto, media) se suman bajo `queda`, por cuenta y decena. Se
 * comparan sin mayúsculas, acentos ni espacios dobles. Un nombre truncado («…» al final) es un PREFIJO, tanto en el
 * alias como en el nombre que queda; el que queda es entonces el texto completo del Excel. Si un prefijo coincide con
 * ningún nombre o con más de uno distinto, ese par no se fusiona (falla cerrado) y se cuenta (resolverEquivalencias).
 */
export const CITA_DERMOFARM = 'Pío 16/12: mismo CIF A08283624, dos marcas';
export const CONCEPTOS_EQUIVALENTES: readonly { alias: string; queda: string; misma_cuenta?: boolean; cita?: string }[] = [
  // H7-REAL-7
  { alias: 'JNTL CONSUMER (ORALDI…', queda: 'KENVUE' },
  { alias: 'JHONSON & JHONSON', queda: 'KENVUE' },
  // H7-REAL-8
  { alias: 'PROTECTFARMA', queda: 'PROTECFARMA' },
  { alias: 'SM NATURAL (SOLARAY)', queda: 'SOLARAY' },
  { alias: 'LAB. VILARDELL (NO USAR)', queda: 'LAB. VILARDELL' },
  { alias: 'BIODERMA (NAOS)', queda: 'BIODERMA' },
  // H7-LAB-1 (Pío, 16/12/2026): «DERMOFARM (CUMLAUDE)» ya no va a CUMLAUDE: las dos marcas de Dermofarm (mismo CIF) se
  // unen en DERMOFARM, en cada cuenta donde estén (como KENVUE). Su fila de cf_cashflow_cif_fila es DERMOFARM.
  { alias: 'DERMOFARM (CUMLAUDE)', queda: 'DERMOFARM', cita: CITA_DERMOFARM },
  { alias: 'DERMOFARM (SENSILIS)', queda: 'DERMOFARM', cita: CITA_DERMOFARM },
  { alias: 'DERMOPHARMACIE I PERF…', queda: 'DERMOFARMACIA PERFUM…' },
  { alias: 'AREAFAR (ENNA CYCLE)', queda: 'AREAFAR' },
  { alias: 'EXPOFARM CREU, CASH', queda: 'EXPOFARM' },
  { alias: 'PEROXIDOS', queda: 'PEROXFARMA' },
  // H7-REAL-11 (decisión de Pío, 27/11/2026): solo en la cuenta donde existan los dos nombres (misma_cuenta); si están en
  // cuentas distintas no se fusionan y se cuentan (equivalencias_cuenta_distinta).
  { alias: 'COBRO EFECTIU', queda: 'Ingresos en metálico RITA', misma_cuenta: true },
  { alias: 'COBRO TARJETA', queda: 'Cobros Tarjetas RITA', misma_cuenta: true },
];
/**
 * H7-REAL-11 (decisión de Pío, 27/11/2026): conceptos dados de baja. Único punto. `concepto` es un prefijo (sin
 * mayúsculas, acentos ni espacios dobles) que tiene que coincidir con exactamente un concepto de la cuenta; si coincide con
 * ninguno o con varios, no se aplica (falla cerrado) y se cuenta. Desde la decena de `desde` el concepto no se prevé por
 * ninguna fuente automática (media, Excel ni año anterior); el apunte manual y los vencimientos del sistema sí cuentan.
 */
export interface ConceptoDeBaja {
  /** Prefijo del concepto (exactamente un concepto de la cuenta). */
  concepto?: string;
  /** H7-REAL-12: o una categoría entera (sin «RE »/«RS »; exactamente una categoría de la cuenta): todos sus conceptos. */
  categoria?: string;
  cuentas: readonly CuentaCashflow[];
  desde: string;
  cita: string;
}
export const CONCEPTOS_DE_BAJA: readonly ConceptoDeBaja[] = [
  { concepto: 'INTELIA', cuentas: ['PIO', 'RITA'], desde: '2026-12-01', cita: 'decisión de Pío, 27/11/2026' },
  // H7-REAL-12: DERMOFARMACIA por prefijo (la grafía PARFUMS/PERFUMS de cada cuenta y la equivalencia DERMOPHARMACIE, ya
  // fusionada en «DERMOFARMACIA PERFUM…»); si una cuenta tiene dos nombres distintos con ese prefijo, no se aplica.
  { concepto: 'DERMOFARMACIA', cuentas: ['PIO', 'RITA'], desde: '2026-12-01', cita: 'decisión de Pío, 03/12/2026' },
  { categoria: 'Sueldo titular', cuentas: ['PIO', 'RITA'], desde: '2026-12-01', cita: 'decisión de Pío, 03/12/2026' },
];
/**
 * H7-REAL-13: conceptos SIN PREVISIÓN (pagos esporádicos al contado, sin mensualidades). Único punto. Nombre EXACTO
 * (normal(): sin mayúsculas, acentos ni espacios dobles; nunca por prefijo) que tiene que coincidir con exactamente una
 * línea (categoría + concepto) de la cuenta; con ninguna o con varias no se aplica (falla cerrado) y se cuenta. En las
 * decenas futuras no hay estimación (ni media ni año anterior): previsión 0. Lo real pasado se ve; el Excel futuro, los
 * apuntes manuales y los vencimientos del sistema sí cuentan. No es una baja: la fila sigue.
 */
export const CITA_SIN_PREVISION = 'Pío 14/12: pagos esporádicos al contado, sin mensualidades';
export interface ConceptoSinPrevision { concepto: string; cuentas: readonly CuentaCashflow[]; cita: string }
export const CONCEPTOS_SIN_PREVISION: readonly ConceptoSinPrevision[] = [
  { concepto: 'PAGOS MEJORAR FARMA', cuentas: ['PIO', 'RITA'], cita: CITA_SIN_PREVISION },
  { concepto: 'PAGOS PARA MEJORAR FARMA', cuentas: ['PIO', 'RITA'], cita: CITA_SIN_PREVISION },
];
export const TEXTO_SIN_PREVISION = 'Sin previsión: pagos esporádicos; anota un apunte si hay un pago previsto';
/** H7-REAL-13: CONCEPTOS_SIN_PREVISION de una cuenta contra sus pares categoría + concepto (tras equivalencias). */
export function resolverSinPrevision(cuenta: string, pares: Iterable<{ categoria: string; concepto: string }>,
  tabla: readonly ConceptoSinPrevision[] = CONCEPTOS_SIN_PREVISION): { mapa: Map<string, { cita: string }>; aplicados: number; sin_coincidencia: number; ambiguos: number } {
  const unicos = new Map<string, { categoria: string; concepto: string }>();
  for (const p of pares) unicos.set(`${p.categoria}\u0000${p.concepto}`, p);
  const mapa = new Map<string, { cita: string }>();
  let aplicados = 0;
  let sin = 0;
  let amb = 0;
  for (const e of tabla) {
    if (!(e.cuentas as readonly string[]).includes(cuenta)) continue;
    const xs = [...unicos.values()].filter((p) => normal(p.concepto) === normal(e.concepto));
    if (xs.length === 0) { sin += 1; continue; }
    if (xs.length > 1) { amb += 1; continue; }
    mapa.set(claveLinea(xs[0].categoria, xs[0].concepto), { cita: e.cita });
    aplicados += 1;
  }
  return { mapa, aplicados, sin_coincidencia: sin, ambiguos: amb };
}
/** Nombre de una categoría sin el prefijo RE/RS (sin mayúsculas, acentos ni espacios dobles). */
const nombreCategoria = (categoria: string) => normal(categoria).replace(/^R[ES]\s+/, '');
/** H7-REAL-12: ¿la categoría del Excel es la que se nombra (con o sin «RE »/«RS »)? */
export function esCategoria(categoria: string, nombre: string): boolean {
  return nombreCategoria(categoria) === nombreCategoria(nombre);
}
/**
 * H7-REAL-12 (decisión de Pío, 03/12/2026): conceptos que se muestran siempre en la tabla, aunque no tengan cifras en el
 * horizonte, para poder anotar apuntes. Único punto. `concepto` es un prefijo (sin mayúsculas, acentos ni espacios dobles)
 * que tiene que coincidir con exactamente un concepto de la cuenta (y de la categoría, si se da). Si no existe en el
 * Excel (ni como concepto nuevo) no se inventa: con la categoría en el Excel queda un HUECO visible con ese nombre (el
 * apunte lo crea como concepto nuevo al guardarse); sin categoría, o con varias coincidencias, no se muestra y se cuenta.
 */
export interface ConceptoSiempreVisible { cuenta: CuentaCashflow; concepto: string; categoria?: string; cita: string }
export const CONCEPTOS_SIEMPRE_VISIBLES: readonly ConceptoSiempreVisible[] = [
  { cuenta: 'RITA', categoria: 'Bizum (cobro)', concepto: 'Bizum', cita: 'decisión de Pío, 03/12/2026' },
  // Nombre real en el Excel (hoja PIO), según check:real del 08/12/2026: «LIQUIDACIÓ COLEGI PIO» en «RE Cobro SOE».
  { cuenta: 'PIO', categoria: 'Cobro SOE', concepto: 'LIQUIDACIÓ COLEGI PIO', cita: 'decisión de Pío, 03/12/2026' },
];
export type EstadoSiempreVisible = 'EXISTE' | 'HUECO' | 'SIN_CATEGORIA' | 'AMBIGUO';
export interface SiempreVisibleResuelto { entrada: ConceptoSiempreVisible; estado: EstadoSiempreVisible; categoria: string | null; concepto: string | null }
/**
 * Resuelve CONCEPTOS_SIEMPRE_VISIBLES de una cuenta contra sus pares categoría + concepto (Excel tras equivalencias y
 * reclasificaciones, apuntes y conceptos nuevos) y las categorías de su plantilla (las del Excel vigente).
 */
export function resolverSiempreVisibles(cuenta: string, pares: Iterable<{ categoria: string; concepto: string }>, categorias: Iterable<string>,
  tabla: readonly ConceptoSiempreVisible[] = CONCEPTOS_SIEMPRE_VISIBLES): SiempreVisibleResuelto[] {
  // Como las demás tablas: sin mayúsculas, acentos ni espacios dobles; nada más (sin coincidencias aproximadas).
  const n = normal;
  const unicos = new Map<string, { categoria: string; concepto: string }>();
  for (const p of pares) unicos.set(`${p.categoria}\u0000${n(p.concepto)}`, p);
  const cats = [...new Set(categorias)];
  return tabla.filter((e) => e.cuenta === cuenta).map((e): SiempreVisibleResuelto => {
    const pre = n(e.concepto);
    const xs = [...unicos.values()].filter((p) => n(p.concepto).startsWith(pre) && (e.categoria === undefined || esCategoria(p.categoria, e.categoria)));
    if (xs.length === 1) return { entrada: e, estado: 'EXISTE', categoria: xs[0].categoria, concepto: xs[0].concepto };
    if (xs.length > 1) return { entrada: e, estado: 'AMBIGUO', categoria: null, concepto: null };
    const cs = e.categoria === undefined ? [] : cats.filter((c) => esCategoria(c, e.categoria as string));
    if (cs.length === 1) return { entrada: e, estado: 'HUECO', categoria: cs[0], concepto: e.concepto };
    return { entrada: e, estado: cs.length > 1 ? 'AMBIGUO' : 'SIN_CATEGORIA', categoria: null, concepto: null };
  });
}
/**
 * H7-REAL-12 (decisión de Pío, 03/12/2026): reclasificación de un concepto a otra categoría. Único punto. Se aplica al
 * leer (real, Excel y, por tanto, media), a los apuntes manuales y, por la línea, a los vencimientos. Solo cambia la
 * categoría en que se muestra: el sentido y la clase tienen que ser los mismos (el saldo no cambia); si no, o si la
 * categoría de origen o el prefijo del concepto coinciden con ninguno o con varios, no se aplica (falla cerrado) y se
 * cuenta. Si la categoría de destino no está en el Excel, se crea con el prefijo de la de origen. Los apuntes se guardan
 * con la categoría del Excel (la de origen: la de la plantilla). `mayorista`: nombre comercial del diagnóstico de
 * check:real (lista de mayoristas).
 */
export interface Reclasificacion { cuenta: CuentaCashflow; concepto: string; de: string; a: string; mayorista: string | null; cita: string }
export const RECLASIFICACION_CONCEPTOS: readonly Reclasificacion[] = [
  { cuenta: 'RITA', concepto: 'COFARES', de: 'Pago proveedores', a: 'Pago mayorista', mayorista: 'COFARES', cita: 'decisión de Pío, 03/12/2026' },
];
/** Reclasificación aplicada a una línea: categoría del Excel (la de la plantilla), cita y mayorista. */
export interface ReclasificacionLinea { de: string; cita: string; mayorista: string | null }
export interface ReclasificacionesResueltas {
  /** categoría del Excel + concepto (tras equivalencias) → categoría en que se muestra. */
  mapa: Map<string, { categoria: string } & ReclasificacionLinea>;
  aplicadas: number;
  sin_coincidencia: number;
  ambiguas: number;
}
export function resolverReclasificaciones(cuenta: string, pares: Iterable<{ categoria: string; concepto: string }>,
  tabla: readonly Reclasificacion[] = RECLASIFICACION_CONCEPTOS): ReclasificacionesResueltas {
  const ps = [...pares];
  const cats = [...new Set(ps.map((p) => p.categoria))];
  const mapa: ReclasificacionesResueltas['mapa'] = new Map();
  let aplicadas = 0;
  let sin = 0;
  let amb = 0;
  for (const e of tabla) {
    if (e.cuenta !== cuenta) continue;
    const origen = cats.filter((c) => esCategoria(c, e.de));
    if (origen.length !== 1) { if (origen.length === 0) sin += 1; else amb += 1; continue; }
    const de = origen[0];
    const pre = normal(e.concepto);
    const nombres = [...new Set(ps.filter((p) => p.categoria === de && normal(p.concepto).startsWith(pre)).map((p) => normal(p.concepto)))];
    if (nombres.length !== 1) { if (nombres.length === 0) sin += 1; else amb += 1; continue; }
    const destinos = cats.filter((c) => esCategoria(c, e.a));
    if (destinos.length > 1) { amb += 1; continue; }
    const a = destinos[0] ?? `${/^\s*(R[ES])\s/i.exec(de)?.[1]?.toUpperCase() ?? 'RS'} ${e.a}`;
    const cd = clasificarCategoria(de);
    const ca = clasificarCategoria(a);
    if (cd === null || ca === null || cd.sentido !== ca.sentido || cd.clase !== ca.clase) { sin += 1; continue; }
    for (const p of ps) {
      if (p.categoria === de && normal(p.concepto) === nombres[0]) mapa.set(`${de}\u0000${p.concepto}`, { categoria: a, de, cita: e.cita, mayorista: e.mayorista });
    }
    aplicadas += 1;
  }
  return { mapa, aplicadas, sin_coincidencia: sin, ambiguas: amb };
}
/** Baja aplicada a una línea: desde cuándo, por qué y lo anotado en el Excel que ya no cuenta (por decena, con signo). */
export interface BajaLinea { desde: string; cita: string; excel_ignorado: Record<string, number> }
/** Equivalencias resueltas contra los conceptos del Excel: texto del Excel → nombre que queda, y pares no fusionados. */
export interface EquivalenciasResueltas {
  mapa: ReadonlyMap<string, string>;
  /** Pares con algún prefijo que coincide con más de un nombre distinto (no se fusionan). */
  ambiguas: number;
  /** Pares con algún prefijo que no coincide con ningún nombre (no se fusionan). */
  sin_coincidencia: number;
  /** H7-REAL-11: pares «misma_cuenta» con el alias en esta cuenta y el nombre que queda solo en otra (no se fusionan). */
  cuenta_distinta: number;
}
const TRUNCADO = /(…|\.\.\.)$/;
/**
 * Resuelve CONCEPTOS_EQUIVALENTES contra los conceptos presentes. Nombre exacto: el que coincide (sin mayúsculas ni
 * acentos); si el que queda está en el Excel con otra grafía, se usa la del Excel (misma línea). Prefijo: exactamente un
 * nombre distinto o el par no se fusiona.
 */
export function resolverEquivalencias(conceptos: Iterable<string>, tabla: typeof CONCEPTOS_EQUIVALENTES = CONCEPTOS_EQUIVALENTES, otrasCuentas: Iterable<string> = []): EquivalenciasResueltas {
  const otras = new Set([...otrasCuentas].map(normal));
  let cuentaDistinta = 0;
  const porNormal = new Map<string, string[]>();
  for (const c of new Set(conceptos)) porNormal.set(normal(c), [...(porNormal.get(normal(c)) ?? []), c]);
  const candidatos = (patron: string) => {
    const prefijo = TRUNCADO.test(patron);
    const p = normal(patron.replace(TRUNCADO, ''));
    return { prefijo, nombres: [...porNormal.keys()].filter((n) => (prefijo ? n.startsWith(p) : n === p)) };
  };
  const mapa = new Map<string, string>();
  let ambiguas = 0;
  let sinCoincidencia = 0;
  for (const e of tabla) {
    const a = candidatos(e.alias);
    const q = candidatos(e.queda);
    const fallos = [a, q].filter((x) => x.prefijo);
    if (fallos.some((x) => x.nombres.length > 1)) { ambiguas += 1; continue; }
    if (fallos.some((x) => x.nombres.length === 0)) { sinCoincidencia += 1; continue; }
    // H7-REAL-11: solo si los dos nombres están en esta cuenta.
    if (e.misma_cuenta && (a.nombres.length === 0 || q.nombres.length === 0)) {
      if (a.nombres.length > 0 && otras.has(normal(e.queda))) cuentaDistinta += 1;
      continue;
    }
    // Nombre que queda: el texto del Excel (truncado o con otra grafía); si no está, el de la tabla.
    const queda = q.nombres.length === 1 ? (porNormal.get(q.nombres[0]) as string[])[0] : e.queda;
    for (const n of a.nombres) {
      if (n === normal(queda)) continue;
      for (const original of porNormal.get(n) ?? []) mapa.set(original, queda);
    }
  }
  return { mapa, ambiguas, sin_coincidencia: sinCoincidencia, cuenta_distinta: cuentaDistinta };
}
/**
 * H7-REAL-11: CONCEPTOS_DE_BAJA resueltos contra los conceptos de una cuenta: concepto (texto de la línea) → baja; y los
 * prefijos que no se aplican (ninguno o varios conceptos distintos).
 */
export function resolverBajas(cuenta: string, conceptos: Iterable<string>, tabla: readonly ConceptoDeBaja[] = CONCEPTOS_DE_BAJA, categorias: Iterable<string> = []):
  { mapa: Map<string, { desde: string; cita: string }>; categorias: Map<string, { desde: string; cita: string }>; aplicadas: number; sin_coincidencia: number; ambiguos: number } {
  const porNormal = new Map<string, string[]>();
  for (const c of new Set(conceptos)) porNormal.set(normal(c), [...(porNormal.get(normal(c)) ?? []), c]);
  const cats = [...new Set(categorias)];
  const mapa = new Map<string, { desde: string; cita: string }>();
  const porCategoria = new Map<string, { desde: string; cita: string }>();
  let aplicadas = 0;
  let sin = 0;
  let amb = 0;
  for (const b of tabla) {
    if (!(b.cuentas as readonly string[]).includes(cuenta)) continue;
    // H7-REAL-12: baja de una categoría entera (exactamente una categoría de la cuenta).
    if (b.categoria !== undefined) {
      const cs = cats.filter((c) => esCategoria(c, b.categoria as string));
      if (cs.length === 0) { sin += 1; continue; }
      if (cs.length > 1) { amb += 1; continue; }
      porCategoria.set(cs[0], { desde: b.desde, cita: b.cita });
      aplicadas += 1;
      continue;
    }
    if (b.concepto === undefined || normal(b.concepto) === '') { sin += 1; continue; }
    const p = normal(b.concepto);
    const nombres = [...porNormal.keys()].filter((n) => n.startsWith(p));
    if (nombres.length === 0) { sin += 1; continue; }
    if (nombres.length > 1) { amb += 1; continue; }
    for (const original of porNormal.get(nombres[0]) ?? []) mapa.set(original, { desde: b.desde, cita: b.cita });
    aplicadas += 1;
  }
  return { mapa, categorias: porCategoria, aplicadas, sin_coincidencia: sin, ambiguos: amb };
}
/** Nombre que queda para un concepto del Excel (el mismo si no tiene equivalencia), dentro de `universo` (sus conceptos). */
export function conceptoEquivalente(concepto: string, universo: Iterable<string> = [concepto]): string {
  return resolverEquivalencias([concepto, ...universo]).mapa.get(concepto) ?? concepto;
}
/** Nombre comercial del sistema para un concepto del Excel (null = sin correspondencia). */
export function comercialDeConcepto(concepto: string): string | null {
  const n = normal(concepto);
  return CORRESPONDENCIAS_PROVEEDOR.find((c) => c.conceptos.some((x) => normal(x) === n))?.comercial ?? null;
}

/** Mismo concepto: igual sin mayúsculas ni acentos, o con el mismo nombre comercial (FEDERACIÓ = FEDEFARMA). */
export function mismoConcepto(a: string, b: string): boolean {
  return normal(a) === normal(b) || (comercialDeConcepto(a) !== null && comercialDeConcepto(a) === comercialDeConcepto(b));
}

export type SentidoMovimiento = 'ENTRADA' | 'SALIDA';
/**
 * TRASPASO = interno (PIO ↔ RITA): neutro en el consolidado y sin media. TRASPASO_EXTERNO (H7-REAL-4) = categoría de
 * traspasos con un concepto que no está en TRASPASOS_INTERNOS (a la SL, fondos, valores…): entrada o salida real, con
 * previsión (Excel y, si no, media por concepto) y en el saldo de su cuenta y del consolidado.
 */
export type ClaseMovimiento = 'FARMACIA' | 'NO_RELACIONADA' | 'TRASPASO' | 'TRASPASO_EXTERNO';
/**
 * H7-REAL-4 (decisión de Pío): conceptos de traspaso INTERNO entre PIO y RITA, por cuenta. Único punto. Se comparan sin
 * mayúsculas, acentos ni espacios. Cualquier otro concepto de una categoría de traspasos es externo.
 */
export const TRASPASOS_INTERNOS: Readonly<Record<string, readonly string[]>> = {
  PIO: ['TRANSFERENCIA DE RITA A PIO', 'La Caixa Rita', 'DEPOSITO CONECTADO'],
  RITA: ['TRASPÀS A PIO DEPOSITO CON.', 'DEPÓSITO CONECTADO'],
};
const compacto = (s: string) => normal(s).replace(/\s+/g, '');
/** ¿Concepto de traspaso interno (PIO ↔ RITA) de esa cuenta? */
export function esTraspasoInterno(cuenta: string, concepto: string | null): boolean {
  if (concepto === null) return false;
  const c = compacto(concepto);
  return (TRASPASOS_INTERNOS[cuenta] ?? []).some((x) => compacto(x) === c);
}
/** Clase de una fila: la de su categoría; en las de traspasos, interno o externo según el concepto. */
export function claseMovimiento(cuenta: string, categoria: string, concepto: string | null): { sentido: SentidoMovimiento; clase: ClaseMovimiento } | null {
  const c = clasificarCategoria(categoria);
  if (c === null || c.clase !== 'TRASPASO') return c;
  return { sentido: c.sentido, clase: esTraspasoInterno(cuenta, concepto) ? 'TRASPASO' : 'TRASPASO_EXTERNO' };
}
/** "RE …" = entrada, "RS …" = salida; traspasos y «no relacionadas» por su nombre. null = no reconocida. */
export function clasificarCategoria(categoria: string): { sentido: SentidoMovimiento; clase: ClaseMovimiento } | null {
  const m = /^(RE|RS)\s+(\S.*)$/.exec(categoria.trim());
  if (!m) return null;
  const resto = normal(m[2]);
  const clase: ClaseMovimiento = /TRASPAS/.test(resto) ? 'TRASPASO' : /NO RELACIONAD/.test(resto) ? 'NO_RELACIONADA' : 'FARMACIA';
  return { sentido: m[1] === 'RE' ? 'ENTRADA' : 'SALIDA', clase };
}
/**
 * H7-REAL-10 (decisión de Pío, 26/11/2026: «los movimientos ajenos a la farmacia son decisiones puntuales»: Otras
 * salidas no relacionadas, TRASPASO A MARC, PAGOS PARA MEJORAR…): clases de categoría SIN media. «Entradas / Salidas no
 * relacionadas con la farmacia» y traspasos externos (SL, fondos, valores; los internos PIO ↔ RITA ya no llevan media).
 * Su previsión: solo el apunte manual o el Excel. Único punto.
 */
export const CATEGORIAS_SIN_MEDIA: readonly ClaseMovimiento[] = ['NO_RELACIONADA', 'TRASPASO_EXTERNO'];
/** H7-REAL-10: ventana (meses reales) para decidir si un concepto es esporádico, frecuente o terminado. */
export const VENTANA_FRECUENCIA_MESES = 12;
/** H7-REAL-10: un concepto con movimiento en este número de meses distintos o menos (de la ventana) es esporádico. */
export const UMBRAL_ESPORADICO_MESES = 3;
/** H7-REAL-10: un concepto frecuente sin movimiento en estos últimos meses reales es un posible concepto terminado. */
export const MESES_TERMINADO = 3;
/** Por qué se estima así una celda: media por posición, modelo trimestral o concepto esporádico (año anterior). */
export type MotivoEstimacion = 'MEDIA' | 'MODELO' | 'ESPORADICO';
/** «RS Modelo …» (impuestos trimestrales): se estiman con el mismo mes del año anterior. */
export function esModeloTrimestral(categoria: string): boolean {
  return /^RS MODELO\b/.test(normal(categoria));
}
/**
 * Regla de estimación de una categoría (null = sin estimación por categoría: traspasos; los externos se estiman aparte,
 * por concepto, y los internos nunca).
 */
export function reglaEstimacion(categoria: string): ReglaEstimacion | null {
  const c = clasificarCategoria(categoria);
  // H7-REAL-10: tampoco las de CATEGORIAS_SIN_MEDIA (no relacionadas; los traspasos externos van por concepto).
  if (c === null || c.clase === 'TRASPASO' || CATEGORIAS_SIN_MEDIA.includes(c.clase)) return null;
  return esModeloTrimestral(categoria) ? 'ANIO_ANTERIOR' : 'POSICION';
}

// ---------------------------------------------------------------------------
// Decenas (ISO YYYY-MM-DD, sin zona): 1–10, 11–20 y 21–fin de mes
// ---------------------------------------------------------------------------

const DIA_INICIO = ['01', '11', '21'];
// H7-NAV-1 (rendimiento): finDeMes y sumarMeses con aritmética entera (antes, un Date por llamada: ≈ 40 % del motor en
// la previsión reconstruida). Mismo resultado: fuera de 1000–9999 o con un mes fuera de 1–12, el cálculo anterior.
const DIAS_MES = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
const bisiesto = (a: number) => (a % 4 === 0 && a % 100 !== 0) || a % 400 === 0;
const dos = (n: number) => (n < 10 ? `0${n}` : String(n));
function finDeMes(ym: string): string {
  const [a, m] = ym.split('-').map(Number);
  if (Number.isInteger(a) && Number.isInteger(m) && a >= 1000 && a <= 9999 && m >= 1 && m <= 12) {
    return `${a}-${dos(m)}-${m === 2 && bisiesto(a) ? 29 : DIAS_MES[m - 1]}`;
  }
  return new Date(Date.UTC(a, m, 0)).toISOString().slice(0, 10);
}
export function esFecha(v: unknown): v is string {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
}
export function esDecenaInicio(v: unknown): v is string {
  return esFecha(v) && DIA_INICIO.includes(v.slice(8));
}
export function decenaDe(fecha: string): string {
  const d = Number(fecha.slice(8, 10));
  return `${fecha.slice(0, 8)}${d <= 10 ? '01' : d <= 20 ? '11' : '21'}`;
}
export function finDecena(inicio: string): string {
  const dd = inicio.slice(8);
  return dd === '01' ? `${inicio.slice(0, 8)}10` : dd === '11' ? `${inicio.slice(0, 8)}20` : finDeMes(inicio.slice(0, 7));
}
export function sumarMeses(ym: string, n: number): string {
  if (ym.length === 7 && ym[4] === '-' && Number.isInteger(n)) {
    const a0 = Number(ym.slice(0, 4));
    const m0 = Number(ym.slice(5));
    if (Number.isInteger(a0) && Number.isInteger(m0) && a0 >= 1000 && m0 >= 1 && m0 <= 12) {
      const t = a0 * 12 + (m0 - 1) + n;
      const y = Math.floor(t / 12);
      if (y >= 1000 && y <= 9999) return `${y}-${dos(t - y * 12 + 1)}`;
    }
  }
  const [a, m] = ym.split('-').map(Number);
  const d = new Date(Date.UTC(a, m - 1 + n, 1));
  return d.toISOString().slice(0, 7);
}
export function siguienteDecena(inicio: string): string {
  const dd = inicio.slice(8);
  if (dd === '01') return `${inicio.slice(0, 8)}11`;
  if (dd === '11') return `${inicio.slice(0, 8)}21`;
  return `${sumarMeses(inicio.slice(0, 7), 1)}-01`;
}
export function anteriorDecena(inicio: string): string {
  const dd = inicio.slice(8);
  if (dd === '21') return `${inicio.slice(0, 8)}11`;
  if (dd === '11') return `${inicio.slice(0, 8)}01`;
  return `${sumarMeses(inicio.slice(0, 7), -1)}-21`;
}
export function moverDecena(inicio: string, n: number): string {
  let d = inicio;
  for (let i = 0; i < Math.abs(n); i++) d = n > 0 ? siguienteDecena(d) : anteriorDecena(d);
  return d;
}
/** 1, 2 o 3 (decena del mes). */
export function ordinalDecena(inicio: string): 1 | 2 | 3 {
  return (DIA_INICIO.indexOf(inicio.slice(8)) + 1) as 1 | 2 | 3;
}
export function decenasDelMes(ym: string): string[] {
  return DIA_INICIO.map((d) => `${ym}-${d}`);
}
/** Decenas de `desde` a `hasta`, ambas incluidas. */
export function rangoDecenas(desde: string, hasta: string): string[] {
  const out: string[] = [];
  for (let d = desde; d <= hasta; d = siguienteDecena(d)) out.push(d);
  return out;
}
function diasEntre(a: string, b: string): number {
  return Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000);
}
/** Fecha (Europe/Madrid) de un instante. */
export function fechaMadrid(instante: string): string | null {
  const t = Date.parse(instante);
  if (Number.isNaN(t)) return null;
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(t));
}

// ---------------------------------------------------------------------------
// Contrato (filas tal como las crea el circuito)
// ---------------------------------------------------------------------------

export interface ImportacionCashflow {
  /** cf_cashflow_importaciones.id (uuid). */
  importacion_id: string;
  archivo_nombre: string;
  /** NOCHE | MANUAL. */
  origen: string;
  /** OK | ERROR. */
  estado: string;
  /** Solo en ERROR: códigos y celdas (nunca conceptos). */
  detalle_error: string | null;
  filas: number | null;
  importado_at: string;
  vigente: boolean;
}
export interface CuentaCashflowFila {
  codigo: string;
  farmacia: string | null;
}
export interface ImporteCashflow {
  id: string;
  importacion_id: string;
  cuenta: string;
  farmacia: string | null;
  decena_inicio: string;
  decena_fin: string;
  categoria: string;
  /** null = fila del Excel sin concepto (se muestra como CONCEPTO_VACIO). */
  concepto: string | null;
  importe: Importe;
}
export interface SaldoCashflow {
  id: string;
  importacion_id: string;
  cuenta: string;
  farmacia: string | null;
  /** El fin se deduce (días 10, 20 o fin de mes). */
  decena_inicio: string;
  saldo_inicial: Importe;
  saldo_formulas: Importe;
  saldo_bancos: Importe;
}
/** Filas de la importación vigente en cuentas fuera de la pantalla (SL): solo recuentos, nunca importes. */
export interface OtraCuentaCashflow {
  cuenta: string;
  importes: number;
  saldos: number;
}
/**
 * H7-AP1: de dónde sale un apunte manual (migración 40): un apunte suelto o una ocurrencia de un recurrente. Lo que sale
 * en el popup de la celda («Apunte manual: nota · Marc · fecha»).
 */
export interface OrigenApunte {
  tipo: 'SUELTO' | 'OCURRENCIA';
  /** SUELTO: id del apunte; OCURRENCIA: id del recurrente. */
  id: string;
  /** Fecha del apunte o de la ocurrencia. */
  fecha: string;
  nota: string | null;
  autor: string;
  creado_at: string;
  /** Importe del apunte (siempre positivo: el sentido lo da la categoría). */
  importe: number;
}
/**
 * H7-REAL-2: apunte manual. H7-AP1: los da la migración 40 (apuntes sueltos y ocurrencias de recurrentes, apuntes.ts). El
 * apunte manda sobre el Excel y la media de su concepto y decena; H7-VENC-2: con factura, manda la factura (el apunte no
 * suma y queda a la vista).
 */
export interface ApunteManualCashflow {
  cuenta: string;
  decena_inicio: string;
  categoria: string;
  concepto: string | null;
  /** Positivo, como en la BD: el sentido lo da la categoría (RE suma, RS resta). */
  importe: Importe;
  origen?: OrigenApunte;
}
/** Vencimiento del sistema (contrato H6, solo PIO) con lo que necesita el cashflow. */
export interface VencimientoCashflow {
  vencimiento_id: string;
  factura_id: string;
  /** H7-AP1: orden del vencimiento en su factura (la sustitución de un apunte lo guarda). null = sin orden. */
  vencimiento_orden?: number | null;
  /** H7-AP1: CIF comparable del proveedor (un concepto nuevo con CIF coincide con sus vencimientos). */
  proveedor_cif?: string | null;
  numero_factura: string | null;
  proveedor_comercial: string | null;
  proveedor_nombre: string;
  fecha_vencimiento: string | null;
  importe: Importe;
  /** Regla H4c-2 (contrato.ts, sentidoDocumental): solo desde datos_extraidos.tipo_documento.valor. */
  sentido: SentidoVencimiento;
  /**
   * H7-VENC-1: solo diagnóstico (check:real), nunca deciden el sentido: columna facturas.tipo_documento y
   * datos_extraidos #>> '{tipo_documento,valor}', literales. Ausentes = no leídos.
   */
  tipo_documento?: string | null;
  tipo_documento_documental?: string | null;
  /** H7-VENC-2: estado de revisión de la factura (ESTADO_REVISION_PROVISIONAL = importe provisional). Ausente = no leído. */
  estado_revision?: string | null;
  /** H7-VENC-3: estado de conciliación de la factura (ESTADO_NO_REQUIERE_CONCILIACION = servicio). Ausente = no leído. */
  estado_conciliacion_cf?: string | null;
  /** H7-VENC-3 (corrección 2): fecha de la factura (plazo de pago por proveedor). Ausente o null = sin fecha. */
  fecha_factura?: string | null;
  estado_pago: EstadoPagoVencimiento;
  /** Fecha de la marca de pago vigente (null = sin marca). */
  fecha_pago: string | null;
  cargo_negativo: boolean;
  /**
   * H7-LAB-1 (informativo): de dónde sale el vencimiento si lo indica (DERIVADO:R14, DERIVADO:PLAZO, DECLARADO:PIO).
   * Ausente o null = no viene (REAL: la lectura aún no lo trae; PENDIENTE de la columna del circuito).
   */
  marca_vencimiento?: MarcaVencimiento | null;
  /** H7-S4: no pasa por el banco (esFueraDelBanco): fuera de todo el cálculo (fuera.venc_fuera_del_banco). Ausente = false. */
  fuera_del_banco?: boolean;
  /** M56B: abono de Dermofarm aplicado a su cargo del día (resta con él; nunca «abono pendiente»). Ausente = false. */
  abono_aplicado?: boolean;
  /** M56B: cargo o abono de un día con neto negativo: fuera del cálculo hasta revisarlo (fuera.venc_abono_neto_negativo). */
  abono_neto_negativo?: boolean;
  /**
   * M55-web (decisión de Pío, 29/12/2026): pagado según el banco F2: sale de la previsión (cuenta como «ya en el banco»,
   * con cualquier fecha de cargo). Ausente = false.
   */
  pagado_banco?: boolean;
}
/** M55-web: el vencimiento ya está en el banco (pagado hasta el fin de lo real, o pagado según el banco F2). */
export function yaEnBanco(v: Pick<VencimientoCashflow, 'fecha_pago' | 'pagado_banco'>, finReal: string | null): boolean {
  return v.pagado_banco === true || (v.fecha_pago !== null && finReal !== null && v.fecha_pago <= finReal);
}
/** H7-LAB-1: marcas de origen del vencimiento (solo se muestran; no cambian ningún cálculo). */
export const MARCAS_VENCIMIENTO = ['DERIVADO:R14', 'DERIVADO:PLAZO', 'DECLARADO:PIO'] as const;
export type MarcaVencimiento = (typeof MARCAS_VENCIMIENTO)[number];
/** H7-LAB-1: origen de los vencimientos del sistema (la extracción la hace el lector IA; Pío la confirma al validar). */
export const ORIGEN_VENCIMIENTO_VALIDADO = 'Origen: lector IA, confirmada por Pío';
export const ORIGEN_VENCIMIENTO = 'Origen: lector IA';
export const ESTADO_VALIDADA_PIO = 'VALIDADA_PIO';
export function textoOrigenVencimiento(v: Pick<VencimientoCashflow, 'estado_revision'>): string {
  return v.estado_revision === ESTADO_VALIDADA_PIO ? ORIGEN_VENCIMIENTO_VALIDADO : ORIGEN_VENCIMIENTO;
}
export interface DatosCashflow {
  /** La vigente (si hay) y la última por importado_at. */
  importaciones: ImportacionCashflow[];
  cuentas: CuentaCashflowFila[];
  /** Solo de la importación vigente y de las cuentas de la pantalla. */
  importes: ImporteCashflow[];
  saldos: SaldoCashflow[];
  otras_cuentas: OtraCuentaCashflow[];
}
/** Respuesta de GET /api/cashflow: los datos de partida; el cálculo lo hace calcularCashflow (también en el front). */
export interface CashflowDTO extends DatosCashflow {
  farmacia: string;
  generado_at: string;
  /** Fecha de referencia (FIXTURES: la de la semilla; REAL: la del servidor, Europe/Madrid). */
  hoy: string;
  modo: 'FIXTURES' | 'REAL';
  config: ConfigCashflow;
  vencimientos: VencimientoCashflow[];
  pago: EstadoPago;
  /** H7-AP1: apuntes manuales, recurrentes, conceptos nuevos y ocurrencias (migración 40; REAL: leídos con cf_lectura). */
  previsiones: PrevisionesCashflow;
  /** H7-AP1: si se pueden crear y anular apuntes (REAL: credencial de cf_cashflow_web) y, si no, por qué. */
  escritura_cashflow: EscrituraCashflow;
  /**
   * H7-LAB-1: asignación CIF → fila (migración 51; REAL: leída con cf_lectura; FIXTURES: tabla de prueba). Ausente =
   * regla vigente sin aviso (pruebas puras); no disponible = regla vigente con aviso gris.
   */
  cif_fila?: AsignacionCifFila;
}

// ---------------------------------------------------------------------------
// Resultado
// ---------------------------------------------------------------------------

export type FuenteCelda = 'REAL' | 'VENCIMIENTOS' | 'MANUAL' | 'EXCEL' | 'MEDIA' | 'MIXTA';
export const TEXTO_FUENTE: Readonly<Record<FuenteCelda, string>> = {
  REAL: 'Real (Excel, decena con saldo de banco)',
  VENCIMIENTOS: 'Vencimientos del sistema',
  MANUAL: 'Apunte manual',
  EXCEL: 'Anotado en el Excel',
  MEDIA: 'Media calculada',
  MIXTA: 'Varias fuentes',
};

export interface DesgloseVencimientos {
  comercial: string;
  /** Los que suman. */
  incluidos: VencimientoCashflow[];
  /** Σ cargos − Σ |abonos| de los incluidos con importe (null si ninguno lo tiene). */
  neto: Importe;
  sin_importe: number;
  no_documentado: VencimientoCashflow[];
  cargo_negativo: VencimientoCashflow[];
  /** Pagados (marca) antes del último saldo de banco: ya están en el saldo. */
  ya_en_banco: VencimientoCashflow[];
}
export interface DesgloseMedia {
  regla: ReglaEstimacion;
  /** Posición (1.ª, 2.ª o 3.ª decena del mes) de la decena prevista. */
  posicion: 1 | 2 | 3;
  /** Decenas reales usadas, con el total de la categoría en cada una (0 = sin filas). */
  base: { clave: string; importe: number }[];
  /** POSICION: Σ base ÷ nº de decenas; ANIO_ANTERIOR: el total de la decena del año anterior. */
  media: Importe;
  /** Filas sin importe en la base (no suman). */
  sin_importe: number;
  /**
   * H7-REAL-3: conceptos que no entran en la media porque esa decena ya los prevé (vencimientos, apunte o Excel), en las
   * categorías con vencimientos: la cifra es la «media del resto». Vacío = media de toda la categoría.
   */
  excluidos: string[];
  /** H7-REAL-10: media por posición, modelo trimestral o concepto esporádico (ANIO_ANTERIOR). */
  motivo: MotivoEstimacion;
  /** H7-REAL-10: meses distintos con movimiento real del concepto en los últimos 12 (0 si no se ha contado). */
  meses_con_movimiento: number;
}
/**
 * H7-REAL-10 (regla 4): comparación por concepto y MES de lo conocido (apunte, Excel o vencimientos: la cifra de cada
 * decena) frente a la estimación (media o año anterior). Va en las celdas de ese concepto y mes.
 */
export interface ComparacionMes {
  mes: string;
  regla: ReglaEstimacion;
  /** Σ de lo conocido en las decenas futuras del mes (con signo). */
  conocido: number;
  /** Σ de la estimación en las decenas futuras del mes (con signo). */
  media: number;
  gana: 'CONOCIDO' | 'MEDIA';
  /** Si gana la media: media − conocido, en `decena_diferencia`. */
  diferencia: number | null;
  decena_diferencia: string | null;
  /** Decenas del mes con algo conocido. */
  decenas_conocidas: string[];
  /** Hay un apunte manual en el mes: manda (sin estimación ese mes). */
  apunte: boolean;
}
export interface Celda {
  cuenta: CuentaCashflow;
  decena: string;
  real: boolean;
  fuente: FuenteCelda;
  /** Movimiento con signo (+ entrada, − salida). null = importe desconocido. */
  importe: Importe;
  /** false = cifra a la vista que no entra en el saldo (Excel sustituido por la media o al revés). */
  en_saldo: boolean;
  /** Anotado en el Excel para esta línea y decena (con signo). null = sin fila o sin importe. */
  excel: Importe;
  excel_filas: number;
  vencimientos: DesgloseVencimientos | null;
  media: DesgloseMedia | null;
  /** H7-VENC-2: factura distinta del Excel (importe o fecha): aviso naranja (factura.aviso_importe | aviso_fecha). */
  diferencia: boolean;
  /**
   * Con vencimientos, la otra cifra (la que no suma): H7-VENC-2, la previsión base (apunte o Excel) cuando manda la
   * factura. Con la regla anterior (MAYOR, solo check:real), también los vencimientos si ganó la base. null = ninguna.
   */
  comparada: { fuente: 'VENCIMIENTOS' | 'MANUAL' | 'EXCEL' | 'MEDIA'; importe: number } | null;
  /** H7-VENC-2: factura de la decena (manda, solo abono o Excel absorbido por la factura de la decena contigua). */
  factura: FacturaCelda | null;
  /** H7-REAL-10: comparación del mes (lo conocido frente a la estimación). null = mes sin las dos cosas. */
  mes: ComparacionMes | null;
  /** H7-REAL-10: estimación (media o año anterior) que suma en esta celda; null = ninguna. */
  suma_media: Importe;
  /** Importes desconocidos (null) de la celda. */
  desconocidos: number;
  /** H7-AP1: apuntes manuales de la celda (también si los vencimientos les ganan). */
  apuntes: readonly OrigenApunte[];
  /** Consolidado: celdas de cada cuenta. */
  partes: Celda[];
}
/**
 * H7-VENC-2: la factura en una celda.
 *   FACTURA:    manda la factura (cuenta su neto); el Excel, el apunte y la media de la decena no suman.
 *   SOLO_ABONO: la decena solo tiene abonos: no sustituye (sigue la previsión base); se ve en el desglose.
 *   ABSORBIDA:  Excel de la decena contigua que es la factura de `absorbida_por` con otra fecha: no suma.
 *   PARCIAL:    H7-VENC-3 (corrección 2): decena aún no cerrada (faltan facturas por llegar): cuenta el mayor en valor
 *               absoluto entre lo facturado y la estimación (Excel o media); marca «p», sin aviso de importe.
 */
export interface ParcialCelda {
  /** Neto facturado hasta hoy (con signo de la línea). */
  facturado: Importe;
  /** Facturas distintas que suman. */
  facturas: number;
  /** Estimación (con signo): el Excel de la decena si lo hay; si no, la media. null = ninguna. */
  esperado: Importe;
  esperado_fuente: 'EXCEL' | 'MEDIA' | null;
  /** Falta por facturar aprox. (esperado − facturado) si gana la estimación; 0 si gana la factura; null = desconocido. */
  pendiente: Importe;
  gana: 'ESTIMACION' | 'FACTURA';
  plazo: number | null;
  ciclo: CicloFacturacion | null;
  /** Fecha desde la que la decena estará cerrada (null = sin plazo o sin ciclo: nunca). */
  cerrada_desde: string | null;
}
export interface FacturaCelda {
  motivo: 'FACTURA' | 'SOLO_ABONO' | 'ABSORBIDA' | 'PARCIAL';
  /** PARCIAL: facturado frente a la estimación. */
  parcial?: ParcialCelda;
  /** Excel comparado (con signo) y su decena (la misma o la contigua). null = sin Excel. */
  excel: Importe;
  excel_decena: string | null;
  /** |factura − Excel| ≥ TOLERANCIA_FACTURA_EXCEL. */
  aviso_importe: boolean;
  /** El Excel la anota en la decena contigua (DIAS_DECENA_CONTIGUA). */
  aviso_fecha: boolean;
  /** factura − Excel (con signo) si aviso_importe; null = sin aviso. */
  diferencia: number | null;
  /** Apunte manual de la decena que no suma (con signo); null = ninguno. */
  apunte_no_suma: Importe;
  /** Alguna factura en revisión de Pío (ESTADO_REVISION_PROVISIONAL): importe provisional. */
  provisional: boolean;
  /** ABSORBIDA: decena de la factura; FACTURA con aviso de fecha: la decena del Excel absorbido. */
  absorbida_por: string | null;
  /** Con aviso de fecha: el vencimiento más cercano al borde. */
  fecha: string | null;
}
export interface Linea {
  clave: string;
  categoria: string;
  concepto: string;
  sentido: SentidoMovimiento;
  clase: ClaseMovimiento;
  /** Línea de la media (no viene del Excel). */
  media: boolean;
  /** H7-REAL-7: conceptos del Excel sumados en esta línea por CONCEPTOS_EQUIVALENTES (vacío = ninguno). */
  incluye: string[];
  /** H7-REAL-11: cuenta de la línea (en el consolidado, una línea por cuenta y concepto). */
  cuenta: CuentaCashflow;
  /** H7-REAL-11: concepto dado de baja (CONCEPTOS_DE_BAJA); null = no. */
  baja: BajaLinea | null;
  /** H7-REAL-13: concepto de CONCEPTOS_SIN_PREVISION (sin estimación en las decenas futuras); null = no. */
  sin_prevision?: { cita: string } | null;
  /** H7-REAL-12: concepto de CONCEPTOS_SIEMPRE_VISIBLES (hueco = no está en el Excel: se crea al guardar un apunte). */
  siempre_visible: { cita: string; hueco: boolean } | null;
  /** H7-REAL-12: línea reclasificada (RECLASIFICACION_CONCEPTOS): categoría del Excel, cita y mayorista. */
  reclasificada: ReclasificacionLinea | null;
  celdas: Record<string, Celda>;
}
export interface ResumenDecena {
  decena: string;
  real: boolean;
  /** Σ de lo que entra en el saldo; null = ningún movimiento. */
  entradas: Importe;
  salidas: Importe;
  /** Cash flow generado farmacia (sin «no relacionadas» ni traspasos). */
  farmacia: Importe;
  no_relacionadas: Importe;
  /** Traspasos internos (PIO ↔ RITA): en el consolidado deberían sumar 0. */
  traspasos: Importe;
  /** H7-REAL-4: traspasos externos (SL, fondos, valores…): cuentan en el saldo, también en el consolidado. */
  traspasos_externos: Importe;
  neto: Importe;
  saldo: Importe;
  saldo_bancos: Importe;
  saldo_formulas: Importe;
  /** E7: decena real con saldo_bancos ≠ saldo_formulas: banco − fórmulas (informativa). null = no hay diferencia. */
  diferencia_banco: Importe;
  /** Cuadre de control de la importación (por cuenta; en el consolidado, null). */
  cuadre: CuadreDecena | null;
  /** false = alguna cuenta no cuadra en esta decena; null = no se ha podido comprobar. */
  cuadra: boolean | null;
  desconocidos: number;
  /** Hay importes desconocidos en esta decena o antes (desde la partida). */
  incompleto: boolean;
}
/** saldo_inicial + ΣRE − ΣRS frente a saldo_formulas (valores de la importación, sin recalcular nada). */
export interface CuadreDecena {
  saldo_inicial: number;
  /** Σ de los RE tal cual (con su signo). */
  entradas: number;
  /** Σ de los RS tal cual (con su signo). */
  salidas: number;
  esperado: number;
  saldo_formulas: number;
  /** saldo_formulas − esperado. */
  diferencia: number;
  filas: number;
  cuadra: boolean;
}
export interface ResultadoVista {
  vista: VistaCuenta;
  ultima_real: string | null;
  saldo_partida: Importe;
  lineas: Linea[];
  decenas: Record<string, ResumenDecena>;
}
export type CodigoAviso =
  | 'CUENTA_CUBIERTA' | 'CONSOLIDADO_NEGATIVO' | 'IMPORTACION_ANTIGUA' | 'IMPORTACION_FALLIDA' | 'SIN_IMPORTACION_VIGENTE'
  | 'SIN_SALDO_BANCO' | 'IMPORTACION_NO_CUADRA' | 'CONCEPTO_TERMINADO' | 'CIF_FILA_NO_DISPONIBLE';
export interface AvisoCashflow {
  tipo: 'naranja' | 'rojo' | 'gris';
  codigo: CodigoAviso;
  texto: string;
  /** Primera decena del episodio. */
  decena: string | null;
  hasta: string | null;
  cuenta: CuentaCashflow | null;
  cubre: CuentaCashflow | null;
  /** Naranja: mayor importe cubierto; rojo: mayor importe que falta. */
  importe: Importe;
  /** Naranja: primera decena en que la cuenta recupera saldo suficiente (null = no dentro del horizonte). */
  devolucion: string | null;
  /** Detalle por decena. */
  decenas: { decena: string; importe: number }[];
  /** Saldo calculado con importes desconocidos. */
  incompleto: boolean;
  /** H7-REAL-11: CONCEPTO_TERMINADO: categoría, concepto, último movimiento y media mensual (positiva) cuando estaba activo. */
  detalle?: { categoria: string; concepto: string; ultimo: string; media_mensual: number };
}
export interface FueraDeCashflow {
  /** Cuentas declaradas fuera de la pantalla (SL). */
  cuentas_fuera: string[];
  filas_otras_cuentas: number;
  /** Filas de una importación que no es la vigente (en REAL la lectura ya las filtra: debería ser 0). */
  filas_otra_importacion: number;
  categorias_no_reconocidas: string[];
  filas_no_reconocidas: number;
  filas_decena_no_valida: number;
  venc_sin_concepto: VencimientoCashflow[];
  /** Con concepto, pero ninguno de su decena suma (ya en el banco, sentido no documentado, cargo negativo). */
  venc_no_suman: VencimientoCashflow[];
  /** H7-VENC-2: decena con solo abonos: no sustituyen a la previsión base. */
  venc_solo_abono: VencimientoCashflow[];
  /** H7-VENC-2: su enlace (CIF o nombre comercial) coincide con varias líneas: no se aplica. */
  venc_ambiguos: VencimientoCashflow[];
  venc_sin_fecha: number;
  /** Sin pagar con fecha en decenas reales: no entran en la previsión (lo real es el Excel). */
  venc_en_decenas_reales: VencimientoCashflow[];
  /** H7-LAB-1: con CIF sin fila en la asignación CIF → fila (decenas futuras): no suman. */
  venc_sin_fila: VencimientoCashflow[];
  /** H7-LAB-1: abonos de una fila GANA_MAYOR (laboratorios), decenas futuras: no suman ni restan. */
  venc_abonos_pendientes: VencimientoCashflow[];
  /**
   * H7-S4 (CITA_FUERA_DEL_BANCO): no pasan por el banco (esFueraDelBanco): fuera de todo el cálculo (previsión, decenas
   * reales sin pagar, plazos, comparación con el Excel, avisos), con cualquier fecha, sentido o importe.
   */
  venc_fuera_del_banco: VencimientoCashflow[];
  /**
   * M56B: cargo y abonos de Dermofarm de un día con neto negativo: fuera de todo el cálculo hasta revisarlo (aviso
   * naranja). Ausente si no hay ninguno (los resultados de siempre no cambian).
   */
  venc_abono_neto_negativo?: VencimientoCashflow[];
}
export interface EstadoImportacion {
  vigente: ImportacionCashflow | null;
  ultima: ImportacionCashflow | null;
  dias: number | null;
}
export interface ResultadoCashflow {
  hoy: string;
  decenas: string[];
  vistas: Record<VistaCuenta, ResultadoVista>;
  avisos: AvisoCashflow[];
  importacion: EstadoImportacion;
  fuera: FueraDeCashflow;
  /** Categorías con alguna cifra estimada (media o año anterior) en alguna cuenta. */
  categorias_media: string[];
  /** H7-REAL-8: equivalencias de concepto: filas sumadas bajo otro nombre (por cuenta) y pares no fusionados (suma de las cuentas). */
  equivalencias: { filas: Record<string, number>; ambiguas: number; sin_coincidencia: number; cuenta_distinta: number };
  /** H7-REAL-11: CONCEPTOS_DE_BAJA: aplicados por cuenta y prefijos sin aplicar (ninguno o varios conceptos). */
  bajas: { aplicados: Record<string, number>; sin_coincidencia: number; ambiguos: number };
  /**
   * H7-REAL-13: CONCEPTOS_SIN_PREVISION: aplicados por cuenta, sin aplicar (ninguna o varias líneas) y euros al mes de
   * estimación evitada (Σ |estimación por decena| que habría antes de la regla por mes ÷ meses futuros, en euros enteros).
   */
  sin_prevision: { aplicados: Record<string, number>; sin_coincidencia: number; ambiguos: number; eur_mes_evitado: number };
  /** H7-REAL-12: RECLASIFICACION_CONCEPTOS: aplicadas y filas del Excel reclasificadas por cuenta; sin aplicar (ninguno o varios). */
  reclasificaciones: { aplicadas: Record<string, number>; filas: Record<string, number>; sin_coincidencia: number; ambiguas: number };
  /** H7-REAL-12: CONCEPTOS_SIEMPRE_VISIBLES resueltos, por cuenta (estado, categoría y concepto exactos). */
  siempre_visibles: Record<string, SiempreVisibleResuelto[]>;
  /** H7-REAL-10: por cuenta, conceptos esporádicos y terminados, y doble cómputo evitado por la regla 4. */
  prevision: Record<string, ResumenPrevision>;
  /** H7-VENC-2: facturas frente al Excel (avisos, enlace, contador en paralelo). */
  facturas: ResumenFacturas;
}
/** H7-VENC-2: factura que no coincide con el Excel (IMPORTE, FECHA) o importe negativo fuera (NEGATIVO). */
export interface AvisoFactura {
  tipo: 'IMPORTE' | 'FECHA' | 'NEGATIVO';
  cuenta: CuentaCashflow;
  categoria: string;
  concepto: string;
  comercial: string;
  decena: string;
  /** Neto de la factura con signo de la línea (NEGATIVO: Σ de los negativos, literal). */
  factura: Importe;
  excel: Importe;
  excel_decena: string | null;
  /** factura − Excel (IMPORTE). */
  diferencia: number | null;
  /** FECHA: vencimiento más cercano al borde. */
  fecha: string | null;
  provisional: boolean;
}
/** H7-VENC-2: contador en paralelo (decenas reales: factura frente al movimiento real del Excel). Solo informativo. */
export interface ParaleloConcepto {
  cuenta: CuentaCashflow;
  categoria: string;
  concepto: string;
  comercial: string;
  /** Decenas reales seguidas sin avisos, desde la última (las decenas sin factura ni Excel no cortan ni suman). */
  seguidas: number;
  umbral: number;
  ok: number;
  con_aviso: number;
  solo_factura: number;
  solo_excel: number;
}
export interface ResumenFacturas {
  avisos: AvisoFactura[];
  paralelo: ParaleloConcepto[];
  /** Vencimientos futuros por cómo se enlazan con su línea. */
  enlace: { por_cif: number; por_nombre: number; sin_concepto: number; ambiguos: number };
  /**
   * CONCEPTOS_CON_CIF contra las líneas de su cuenta: una línea (aplicados), ninguna o varias. vuelta_regla_anterior:
   * vencimientos futuros de una fila sin coincidencia que entran por el enlace anterior (nombre comercial, gana el mayor).
   */
  conceptos_cif: { aplicados: number; sin_coincidencia: number; ambiguos: number; vuelta_regla_anterior: number };
  /** Decenas en que manda la factura, con importe provisional, Excel absorbido, apunte que no suma y solo abono. */
  decenas: { factura: number; provisional: number; absorbida: number; apunte_no_suma: number; solo_abono: number };
  /**
   * Decenas futuras con vencimientos que suman, por regla: manda la factura (lista blanca CONCEPTOS_CON_CIF) o gana el
   * mayor en valor absoluto (el resto de conceptos enlazados por nombre comercial).
   */
  regla: { manda_factura: number; gana_mayor: number };
  /**
   * H7-VENC-3 (corrección 2): decenas futuras de la lista blanca con factura, parciales o cerradas (las dos cuentan en
   * regla.manda_factura), y en las parciales quién gana (la estimación o lo facturado).
   */
  parcial: { decenas_parciales: number; decenas_cerradas: number; gana_estimacion: number; gana_factura: number };
  /** H7-VENC-3 (corrección 2): plazo de pago y ciclo de cada fila de CONCEPTOS_CON_CIF de PIO. */
  plazos: PlazoProveedor[];
  /**
   * H7-LAB-1: asignación CIF → fila: si se usa (disponible), filas vigentes (todas las cuentas) y cuántas con cada regla.
   * No disponible: la regla vigente (lista blanca en código y red de seguridad).
   */
  cif_fila: {
    disponible: boolean; filas: number; manda_factura: number; gana_mayor: number;
    /** Filas (cuenta de los vencimientos) cuyo concepto no coincide (normal(), tras CONCEPTOS_EQUIVALENTES) con ninguna fila del Excel. */
    concepto_sin_coincidencia: number;
    /** Filas cuyo concepto coincide con más de una línea (no se aplican; red de seguridad). */
    concepto_ambiguo: number;
  };
}
export interface ResumenPrevision {
  /** Conceptos (categoría y concepto) esporádicos con algún movimiento real en 12 meses (sin «RS Modelo …»). */
  esporadicos: { categoria: string; concepto: string }[];
  /** Uno por concepto (si está en varias categorías, la del último movimiento). */
  terminados: { categoria: string; concepto: string; ultimo: string; media_mensual: number }[];
  /** Conceptos y meses en que la regla 4 da otra cifra que la comparación por decena, e importe (absoluto) evitado. */
  doble_computo: { casos: number; evitado: number };
}

// ---------------------------------------------------------------------------
// Sumas en céntimos
// ---------------------------------------------------------------------------

const cent = (x: number) => Math.round(x * 100);
const eur = (c: number) => c / 100;
/** Σ de importes conocidos (null si no hay ninguno) y nº de desconocidos. */
export function sumar(vs: readonly Importe[]): { suma: Importe; desconocidos: number } {
  let c: number | null = null;
  let desconocidos = 0;
  for (const v of vs) {
    if (v === null) desconocidos += 1;
    else c = (c ?? 0) + cent(v);
  }
  return { suma: c === null ? null : eur(c), desconocidos };
}
const sumaOnull = (vs: readonly Importe[]) => sumar(vs).suma;
export const mismoImporte = (a: number, b: number) => cent(a) === cent(b);

// ---------------------------------------------------------------------------
// Importación
// ---------------------------------------------------------------------------

export function estadoImportacion(imps: readonly ImportacionCashflow[], hoy: string, config: ConfigCashflow = CONFIG_CASHFLOW): { estado: EstadoImportacion; avisos: AvisoCashflow[] } {
  // Vigente: como máximo una y siempre OK (una ERROR nunca es vigente): si no, ninguna (falla cerrado).
  const vigentes = imps.filter((i) => i.vigente);
  const vigente = vigentes.length === 1 && config.estados_importacion_ok.includes(vigentes[0].estado) ? vigentes[0] : null;
  const ultima = [...imps].sort((a, b) => Date.parse(b.importado_at) - Date.parse(a.importado_at))[0] ?? null;
  const fv = vigente ? fechaMadrid(vigente.importado_at) : null;
  const dias = fv === null ? null : diasEntre(fv, hoy);
  const avisos: AvisoCashflow[] = [];
  const base = { decena: null, hasta: null, cuenta: null, cubre: null, importe: null, devolucion: null, decenas: [], incompleto: false };
  if (vigente === null) {
    avisos.push({ ...base, tipo: 'gris', codigo: 'SIN_IMPORTACION_VIGENTE',
      texto: vigentes.length === 0 ? 'No hay ninguna importación vigente del Excel.'
        : vigentes.length > 1 ? 'Hay más de una importación marcada como vigente: no se sabe cuál usar.'
          : 'La importación marcada como vigente no es correcta: no se usa.' });
  } else if (dias !== null && dias > config.dias_importacion_antigua) {
    avisos.push({ ...base, tipo: 'gris', codigo: 'IMPORTACION_ANTIGUA', texto: `La importación vigente del Excel tiene ${dias} días.` });
  }
  if (ultima !== null && !config.estados_importacion_ok.includes(ultima.estado)) {
    const detalle = ultima.detalle_error === null ? 'sin detalle' : ultima.detalle_error;
    avisos.push({ ...base, tipo: 'gris', codigo: 'IMPORTACION_FALLIDA',
      texto: `La última importación del Excel falló (${fechaMadrid(ultima.importado_at) ?? 'sin fecha'}; ${detalle}): ${vigente ? 'se muestran los datos de la vigente' : 'no hay ninguna vigente'}.` });
  }
  return { estado: { vigente, ultima, dias }, avisos };
}

// ---------------------------------------------------------------------------
// Cálculo
// ---------------------------------------------------------------------------

const claveLinea = (categoria: string, concepto: string) => `${categoria}\u0000${concepto}`;
const NEUTRO = { vencimientos: null, media: null, diferencia: false, desconocidos: 0, partes: [], comparada: null, mes: null, suma_media: null, apuntes: [], factura: null } as const;
/** dd/mm/aaaa de una fecha ISO. */
const fechaTexto = (f: string) => `${f.slice(8, 10)}/${f.slice(5, 7)}/${f.slice(0, 4)}`;

interface Valida extends Omit<ImporteCashflow, 'concepto'> {
  cuenta: CuentaCashflow; concepto: string; sentido: SentidoMovimiento; clase: ClaseMovimiento;
  /** H7-REAL-7: concepto tal como viene del Excel, si una equivalencia lo ha cambiado (null = el mismo). */
  alias: string | null;
}

/**
 * Estimación de una categoría en una decena futura (c y d de la previsión), con los totales reales de la categoría por
 * decena (céntimos, con signo). `primera`: primera decena con datos de la cuenta (antes no hay real: no cuenta como 0).
 *   POSICION:      últimas N decenas reales de la misma posición (1.ª, 2.ª o 3.ª del mes); sin filas = 0.
 *   ANIO_ANTERIOR: la misma decena del mismo mes del año anterior (tiene que ser real).
 * null = sin base (ninguna decena real que usar).
 */
export function estimarCategoria(
  regla: ReglaEstimacion, decena: string, porDecena: ReadonlyMap<string, { c: number; sin_importe: number }>,
  primera: string, ultimaReal: string, config: ConfigCashflow = CONFIG_CASHFLOW): DesgloseMedia | null {
  const posicion = ordinalDecena(decena);
  const de = (d: string) => porDecena.get(d) ?? { c: 0, sin_importe: 0 };
  let base: string[];
  if (regla === 'ANIO_ANTERIOR') {
    const d = `${sumarMeses(decena.slice(0, 7), -12)}-${decena.slice(8)}`;
    base = d >= primera && d <= ultimaReal ? [d] : [];
  } else {
    base = [];
    let d = ultimaReal;
    while (ordinalDecena(d) !== posicion) d = anteriorDecena(d);
    for (; base.length < config.meses_media && d >= primera; d = `${sumarMeses(d.slice(0, 7), -1)}-${d.slice(8)}`) base.unshift(d);
  }
  if (base.length === 0) return null;
  const total = base.reduce((a, d) => a + de(d).c, 0);
  return {
    regla, posicion, base: base.map((d) => ({ clave: d, importe: eur(de(d).c) })),
    media: eur(Math.round(total / base.length)), sin_importe: base.reduce((a, d) => a + de(d).sin_importe, 0), excluidos: [],
    motivo: regla === 'ANIO_ANTERIOR' ? 'MODELO' : 'MEDIA', meses_con_movimiento: 0,
  };
}
const signo = (f: { sentido: SentidoMovimiento }) => (f.sentido === 'ENTRADA' ? 1 : -1);

function desgloseVencimientos(comercial: string, vs: readonly VencimientoCashflow[], finReal: string | null): DesgloseVencimientos {
  const ya = vs.filter((v) => yaEnBanco(v, finReal));
  const resto = vs.filter((v) => !ya.includes(v));
  const noDoc = resto.filter((v) => v.importe !== null && v.sentido === 'NO_DOCUMENTADO');
  const neg = resto.filter((v) => v.cargo_negativo);
  const incluidos = resto.filter((v) => !noDoc.includes(v) && !neg.includes(v));
  const cargos = sumar(incluidos.filter((v) => v.sentido === 'CARGO').map((v) => v.importe));
  const abonos = sumar(incluidos.filter((v) => v.sentido === 'ABONO').map((v) => (v.importe === null ? null : -Math.abs(v.importe))));
  const neto = sumaOnull([cargos.suma, abonos.suma].filter((x) => x !== null));
  return { comercial, incluidos, neto, sin_importe: cargos.desconocidos + abonos.desconocidos, no_documentado: noDoc, cargo_negativo: neg, ya_en_banco: ya };
}

function resumen(lineas: readonly Linea[], d: string, real: boolean):
  Omit<ResumenDecena, 'saldo' | 'saldo_bancos' | 'saldo_formulas' | 'incompleto' | 'diferencia_banco' | 'cuadre' | 'cuadra'> {
  const celdas = lineas.map((l) => ({ l, c: l.celdas[d] })).filter((x) => x.c !== undefined && x.c.en_saldo);
  const de = (f: (l: Linea) => boolean) => sumaOnull(celdas.filter((x) => f(x.l)).map((x) => x.c.importe).filter((v) => v !== null));
  return {
    decena: d,
    real,
    entradas: de((l) => l.clase === 'FARMACIA' && l.sentido === 'ENTRADA'),
    salidas: de((l) => l.clase === 'FARMACIA' && l.sentido === 'SALIDA'),
    farmacia: de((l) => l.clase === 'FARMACIA'),
    no_relacionadas: de((l) => l.clase === 'NO_RELACIONADA'),
    traspasos: de((l) => l.clase === 'TRASPASO'),
    traspasos_externos: de((l) => l.clase === 'TRASPASO_EXTERNO'),
    neto: de(() => true),
    desconocidos: celdas.reduce((a, x) => a + x.c.desconocidos, 0),
  };
}

function ordenarLineas(ls: Linea[]): Linea[] {
  const rango = (l: Linea) => (l.clase === 'FARMACIA' ? 0 : l.clase === 'NO_RELACIONADA' ? 1 : l.clase === 'TRASPASO_EXTERNO' ? 2 : 3) * 2 + (l.sentido === 'ENTRADA' ? 0 : 1);
  return ls.sort((a, b) => rango(a) - rango(b) || a.categoria.localeCompare(b.categoria, 'es') || Number(a.media) - Number(b.media) || a.concepto.localeCompare(b.concepto, 'es')
    || a.cuenta.localeCompare(b.cuenta));
}

/** Calcula las vistas, los avisos y lo que queda fuera. `decenas`: horizonte (por defecto, el de los datos y las vistas). */
export function calcularCashflow(
  entrada: Pick<CashflowDTO, 'hoy' | 'importaciones' | 'cuentas' | 'importes' | 'saldos' | 'vencimientos'> & Partial<Pick<CashflowDTO, 'otras_cuentas' | 'cif_fila'>>
    & {
      config?: ConfigCashflow; apuntes_manuales?: readonly ApunteManualCashflow[];
      /** H7-REAL-12: conceptos nuevos de la web (migración 40) para CONCEPTOS_SIEMPRE_VISIBLES (los anulados no cuentan). */
      conceptos_nuevos?: readonly { cuenta: string; categoria: string; nombre: string; anulado?: boolean }[];
      /** H7-REAL-12: tablas de decisiones (por defecto, las constantes; las pruebas comparan con otras, p. ej. vacías). */
      tablas?: {
        reclasificaciones?: readonly Reclasificacion[]; bajas?: readonly ConceptoDeBaja[]; siempre_visibles?: readonly ConceptoSiempreVisible[];
        /** H7-REAL-13: CONCEPTOS_SIN_PREVISION. */
        sin_prevision?: readonly ConceptoSinPrevision[];
        /** H7-VENC-2: CONCEPTOS_CON_CIF. */
        conceptos_cif?: readonly ConceptoConCif[];
      };
      /** H7-VENC-2: por defecto FACTURA_MANDA; MAYOR = la regla anterior (H7-REAL-5), solo para compararla en check:real. */
      regla_vencimientos?: ReglaVencimientos;
    }): ResultadoCashflow {
  // H7-S4: los que no pasan por el banco se apartan antes de cualquier regla (ninguna los ve).
  const vencFueraDelBanco = entrada.vencimientos.filter((v) => v.fuera_del_banco === true);
  // M56B: cargo y abonos de Dermofarm de un día con neto negativo: fuera del saldo hasta revisarlo (decisión de Pío).
  const vencNetoNegativo = entrada.vencimientos.filter((v) => v.fuera_del_banco !== true && v.abono_neto_negativo === true);
  const dto = vencFueraDelBanco.length === 0 && vencNetoNegativo.length === 0 ? entrada
    : { ...entrada, vencimientos: entrada.vencimientos.filter((v) => v.fuera_del_banco !== true && v.abono_neto_negativo !== true) };
  const config = dto.config ?? CONFIG_CASHFLOW;
  const reglaVenc: ReglaVencimientos = dto.regla_vencimientos ?? 'FACTURA_MANDA';
  const tablaCif = dto.tablas?.conceptos_cif ?? CONCEPTOS_CON_CIF;
  const facturas: ResumenFacturas = {
    avisos: [], paralelo: [], enlace: { por_cif: 0, por_nombre: 0, sin_concepto: 0, ambiguos: 0 },
    conceptos_cif: { aplicados: 0, sin_coincidencia: 0, ambiguos: 0, vuelta_regla_anterior: 0 },
    decenas: { factura: 0, provisional: 0, absorbida: 0, apunte_no_suma: 0, solo_abono: 0 },
    regla: { manda_factura: 0, gana_mayor: 0 },
    parcial: { decenas_parciales: 0, decenas_cerradas: 0, gana_estimacion: 0, gana_factura: 0 },
    plazos: [],
    cif_fila: { disponible: false, filas: 0, manda_factura: 0, gana_mayor: 0, concepto_sin_coincidencia: 0, concepto_ambiguo: 0 },
  };
  // H7-LAB-1: asignación CIF → fila. Se usa si está disponible y tiene filas vigentes de la cuenta de los vencimientos;
  // si no, la regla vigente (CONCEPTOS_CON_CIF y red de seguridad). Ausente (pruebas puras): sin aviso.
  const filasCif: FilaCifCashflow[] = dto.cif_fila?.disponible === true ? dto.cif_fila.filas.filter((f) => f.vigente) : [];
  const modoTabla = filasCif.some((f) => f.cuenta === CUENTA_VENCIMIENTOS);
  if (modoTabla) {
    facturas.cif_fila = { disponible: true, filas: filasCif.length, manda_factura: filasCif.filter((f) => f.regla === 'MANDA_FACTURA').length,
      gana_mayor: filasCif.filter((f) => f.regla === 'GANA_MAYOR').length, concepto_sin_coincidencia: 0, concepto_ambiguo: 0 };
  }
  /** Nombre comercial de un CIF de la tabla: el más frecuente en sus vencimientos (para la red de seguridad y los plazos). */
  const comercialDeCif = (cif: string): string | null => {
    const n = new Map<string, number>();
    for (const v of dto.vencimientos) {
      if (v.proveedor_comercial && v.proveedor_cif && cifComparable(v.proveedor_cif) === cifComparable(cif)) n.set(v.proveedor_comercial, (n.get(v.proveedor_comercial) ?? 0) + 1);
    }
    return [...n].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0]?.[0] ?? null;
  };
  const tablaReclas = dto.tablas?.reclasificaciones ?? RECLASIFICACION_CONCEPTOS;
  const tablaBajas = dto.tablas?.bajas ?? CONCEPTOS_DE_BAJA;
  const tablaSinPrevision = dto.tablas?.sin_prevision ?? CONCEPTOS_SIN_PREVISION;
  const tablaVisibles = dto.tablas?.siempre_visibles ?? CONCEPTOS_SIEMPRE_VISIBLES;
  const hoy = dto.hoy;
  // Cuentas: solo PIO y RITA, y solo si figuran en cf_cashflow_cuentas (falla cerrado).
  const declaradas = new Set(dto.cuentas.map((c) => c.codigo));
  const cuentas = CUENTAS_CASHFLOW.filter((c) => declaradas.has(c));
  const esCuenta = (c: string): c is CuentaCashflow => (cuentas as readonly string[]).includes(c);
  const otras = dto.otras_cuentas ?? [];
  const fuera: FueraDeCashflow = {
    cuentas_fuera: [...new Set([...dto.cuentas.map((c) => c.codigo).filter((c) => !esCuenta(c)), ...otras.map((o) => o.cuenta)])].sort(),
    filas_otras_cuentas: otras.reduce((a, o) => a + o.importes + o.saldos, 0), filas_otra_importacion: 0,
    categorias_no_reconocidas: [], filas_no_reconocidas: 0, filas_decena_no_valida: 0,
    venc_sin_concepto: [], venc_no_suman: [], venc_solo_abono: [], venc_ambiguos: [], venc_sin_fecha: 0, venc_en_decenas_reales: [],
    venc_sin_fila: [], venc_abonos_pendientes: [], venc_fuera_del_banco: vencFueraDelBanco,
    ...(vencNetoNegativo.length ? { venc_abono_neto_negativo: vencNetoNegativo } : {}),
  };
  const imp = estadoImportacion(dto.importaciones, hoy, config);
  // Solo la importación vigente (sin vigente, ninguna fila): nunca se mezclan importaciones.
  const vigenteId = imp.estado.vigente?.importacion_id ?? null;
  const deVigente = <T extends { importacion_id: string }>(xs: readonly T[]) => {
    const si = xs.filter((x) => vigenteId !== null && x.importacion_id === vigenteId);
    fuera.filas_otra_importacion += xs.length - si.length;
    return si;
  };
  const validas: Valida[] = [];
  const noReconocidas = new Set<string>();
  const importesVigente = deVigente(dto.importes);
  // H7-REAL-7/8: equivalencias resueltas contra los conceptos de cada cuenta (su hoja del Excel) en la importación
  // vigente; un prefijo ambiguo o sin coincidencia deja ese par sin fusionar en esa cuenta (falla cerrado).
  const equivalenciasDe = new Map<string, EquivalenciasResueltas>();
  const conceptosDe = (pred: (cuenta: string) => boolean) => importesVigente.filter((f) => pred(f.cuenta)).flatMap((f) => (f.concepto === null ? [] : [f.concepto]));
  for (const c of CUENTAS_CASHFLOW) {
    // H7-REAL-11: con los conceptos de las otras cuentas (pares «misma_cuenta» en cuentas distintas: se cuentan).
    equivalenciasDe.set(c, resolverEquivalencias(conceptosDe((x) => x === c), CONCEPTOS_EQUIVALENTES, conceptosDe((x) => x !== c && esCuenta(x))));
  }
  const mapaDe = (cuenta: string) => equivalenciasDe.get(cuenta)?.mapa ?? new Map<string, string>();
  // H7-REAL-12: reclasificaciones de concepto por cuenta, contra los pares categoría + concepto (tras equivalencias) y las
  // categorías del Excel de esa cuenta.
  const categoriasExcel = (cuenta: string) => importesVigente.filter((f) => f.cuenta === cuenta && clasificarCategoria(f.categoria) !== null).map((f) => f.categoria);
  const reclasDe = new Map<string, ReclasificacionesResueltas>();
  for (const c of CUENTAS_CASHFLOW) {
    const pares = importesVigente.filter((f) => f.cuenta === c && clasificarCategoria(f.categoria) !== null)
      .map((f) => { const k = f.concepto ?? CONCEPTO_VACIO; return { categoria: f.categoria, concepto: mapaDe(c).get(k) ?? k }; });
    reclasDe.set(c, resolverReclasificaciones(c, pares, tablaReclas));
  }
  const reclasificar = (cuenta: string, categoria: string, concepto: string) => reclasDe.get(cuenta)?.mapa.get(`${categoria}\u0000${concepto}`) ?? null;
  const filasReclasificadas: Record<string, number> = {};
  for (const f0 of importesVigente) {
    const f = { ...f0, concepto: f0.concepto ?? CONCEPTO_VACIO };
    if (!esCuenta(f.cuenta)) { fuera.filas_otras_cuentas += 1; continue; }
    if (!esDecenaInicio(f.decena_inicio) || f.decena_fin !== finDecena(f.decena_inicio)) { fuera.filas_decena_no_valida += 1; continue; }
    const c = claseMovimiento(f.cuenta, f.categoria, f0.concepto);
    if (c === null) { fuera.filas_no_reconocidas += 1; noReconocidas.add(f.categoria); continue; }
    // H7-REAL-7: equivalencias de concepto al leer (la clase ya se ha decidido con el concepto del Excel).
    const queda = mapaDe(f.cuenta).get(f.concepto) ?? f.concepto;
    // H7-REAL-12: reclasificación (mismo sentido y clase: solo cambia la categoría en que se muestra).
    const rc = reclasificar(f.cuenta, f.categoria, queda);
    if (rc !== null) filasReclasificadas[f.cuenta] = (filasReclasificadas[f.cuenta] ?? 0) + 1;
    validas.push({ ...f, cuenta: f.cuenta, ...c, categoria: rc?.categoria ?? f.categoria, concepto: queda, alias: queda === f.concepto ? null : f.concepto });
  }
  fuera.categorias_no_reconocidas = [...noReconocidas].sort();
  const saldosVigente = deVigente(dto.saldos);
  const saldos = saldosVigente.filter((s) => esCuenta(s.cuenta) && esDecenaInicio(s.decena_inicio));
  fuera.filas_otras_cuentas += saldosVigente.filter((s) => !esCuenta(s.cuenta)).length;

  // Horizonte: de la primera decena con datos (o de la ventana) a la última (o a la ventana).
  const actual = decenaDe(hoy);
  const mesActual = hoy.slice(0, 7);
  const extremos = [
    ...validas.map((f) => f.decena_inicio), ...saldos.map((s) => s.decena_inicio),
    // H7-AP1: un apunte manual más allá de los datos del Excel también entra en el horizonte.
    ...(dto.apuntes_manuales ?? []).map((a) => a.decena_inicio).filter(esDecenaInicio),
    moverDecena(actual, -config.decenas_pasadas), moverDecena(actual, config.decenas_proximas - 1),
    `${sumarMeses(mesActual, -config.meses_pasados)}-01`, `${sumarMeses(mesActual, config.meses_proximos - 1)}-21`,
    // H7-REAL-11: todo el horizonte de previsión (12 meses tras la última decena real, hasta fin de ese mes).
    ...cuentas.flatMap((c) => {
      const u = saldos.filter((s) => s.cuenta === c && s.saldo_bancos !== null).map((s) => s.decena_inicio).sort().pop();
      return u === undefined ? [] : [`${moverDecena(u, 3 * MESES_INDICADOR).slice(0, 7)}-21`];
    }),
  ].sort();
  const decenas = rangoDecenas(extremos[0], extremos[extremos.length - 1]);

  const avisos: AvisoCashflow[] = [];
  const base = { decena: null, hasta: null, cuenta: null, cubre: null, importe: null, devolucion: null, decenas: [], incompleto: false };
  avisos.push(...imp.avisos);
  // H7-LAB-1: asignación CIF → fila no disponible (o sin filas de la cuenta de los vencimientos): regla vigente, aviso gris.
  if (dto.cif_fila !== undefined && !modoTabla) {
    avisos.push({ ...base, tipo: 'gris', codigo: 'CIF_FILA_NO_DISPONIBLE', texto: textoCifFilaNoDisponible(dto.cif_fila.disponible ? 'SIN_FILAS' : dto.cif_fila.motivo) });
  }

  const vistas = {} as Record<VistaCuenta, ResultadoVista>;
  const categoriasMedia = new Set<string>();
  const resumenPrevision: Record<string, ResumenPrevision> = {};
  let bajasSinCoincidencia = 0;
  let bajasAmbiguas = 0;
  const bajasAplicadas: Record<string, number> = {};
  const sinPrev = { aplicados: {} as Record<string, number>, sin_coincidencia: 0, ambiguos: 0, evitado_c: 0, meses: 0 };
  const siempreVisibles: Record<string, SiempreVisibleResuelto[]> = {};

  for (const cuenta of cuentas) {
    const filas = validas.filter((f) => f.cuenta === cuenta);
    const ss = new Map(saldos.filter((s) => s.cuenta === cuenta).map((s) => [s.decena_inicio, s]));
    const conBanco = [...ss.values()].filter((s) => s.saldo_bancos !== null).map((s) => s.decena_inicio).sort();
    const ultimaReal = conBanco.length ? conBanco[conBanco.length - 1] : null;
    const finReal = ultimaReal === null ? null : finDecena(ultimaReal);
    /** Primera decena con datos de la cuenta (antes no hay real: no entra en las medias). */
    const primeraCuenta: string | null = [...filas.map((f) => f.decena_inicio), ...ss.keys()].sort()[0] ?? null;
    const esReal = (d: string) => ultimaReal !== null && d <= ultimaReal;
    // Sin importación vigente no hay saldos que echar de menos («Todavía no hay datos importados»).
    if (ultimaReal === null && vigenteId !== null) avisos.push({ ...base, tipo: 'gris', codigo: 'SIN_SALDO_BANCO', cuenta, texto: `${cuenta}: ninguna decena tiene saldo de banco; no se puede calcular el saldo previsto.` });

    // Líneas del Excel.
    const lineas = new Map<string, Linea>();
    const linea = (categoria: string, concepto: string, sentido: SentidoMovimiento, clase: ClaseMovimiento, media = false): Linea => {
      const k = claveLinea(categoria, concepto);
      let l = lineas.get(k);
      if (!l) {
        const rc = reclasLinea.get(k) ?? null;
        l = { clave: k, categoria, concepto, sentido, clase, media, incluye: [], cuenta, baja: null, siempre_visible: null, reclasificada: rc, celdas: {} };
        lineas.set(k, l);
      }
      return l;
    };
    // H7-REAL-12: líneas reclasificadas (categoría en que se muestran + concepto → de dónde vienen).
    const reclasLinea = new Map<string, ReclasificacionLinea>();
    for (const [k, x] of reclasDe.get(cuenta)?.mapa ?? []) reclasLinea.set(claveLinea(x.categoria, k.split('\u0000')[1]), { de: x.de, cita: x.cita, mayorista: x.mayorista });
    // H7-REAL-11: conceptos dados de baja en esta cuenta (por el texto de la línea, tras las equivalencias). H7-REAL-12:
    // también categorías enteras.
    const bajas = resolverBajas(cuenta, filas.map((f) => f.concepto), tablaBajas, filas.map((f) => f.categoria));
    bajasSinCoincidencia += bajas.sin_coincidencia;
    bajasAmbiguas += bajas.ambiguos;
    bajasAplicadas[cuenta] = bajas.aplicadas;
    const bajaDe = (l: Linea) => bajas.mapa.get(l.concepto) ?? bajas.categorias.get(l.categoria) ?? null;
    // H7-REAL-13: conceptos sin previsión de esta cuenta (nombre exacto, contra las líneas del Excel tras equivalencias).
    const sp = resolverSinPrevision(cuenta, filas, tablaSinPrevision);
    sinPrev.aplicados[cuenta] = sp.aplicados;
    sinPrev.sin_coincidencia += sp.sin_coincidencia;
    sinPrev.ambiguos += sp.ambiguos;
    const grupos = new Map<string, Valida[]>();
    for (const f of filas) {
      const k = `${claveLinea(f.categoria, f.concepto)}\u0000${f.decena_inicio}`;
      grupos.set(k, [...(grupos.get(k) ?? []), f]);
    }
    // H7-REAL-7: conceptos del Excel fusionados en cada línea (para el desglose: «incluye: …»).
    for (const f of filas) {
      if (f.alias === null) continue;
      const l = linea(f.categoria, f.concepto, f.sentido, f.clase);
      if (!l.incluye.includes(f.alias)) l.incluye = [...l.incluye, f.alias].sort((a, b) => a.localeCompare(b, 'es'));
    }
    for (const g of grupos.values()) {
      const f = g[0];
      const l = linea(f.categoria, f.concepto, f.sentido, f.clase);
      const s = sumar(g.map((x) => (x.importe === null ? null : signo(x) * x.importe)));
      const real = esReal(f.decena_inicio);
      l.celdas[f.decena_inicio] = {
        ...NEUTRO, partes: [], cuenta, decena: f.decena_inicio, real, fuente: real ? 'REAL' : 'EXCEL',
        importe: s.desconocidos > 0 && s.suma === null ? null : s.suma, en_saldo: true, excel: s.suma, excel_filas: g.length, desconocidos: s.desconocidos,
      };
    }

    // a) Apuntes manuales (H7-AP1: migración 40): mandan sobre el Excel y la media de su concepto y decena. Solo decenas
    // futuras (lo real es el Excel). H7-REAL-8: van antes que los vencimientos, que se comparan con ellos (c).
    for (const a of dto.apuntes_manuales ?? []) {
      if (a.cuenta !== cuenta || !esDecenaInicio(a.decena_inicio) || esReal(a.decena_inicio) || ultimaReal === null) continue;
      const c = claseMovimiento(cuenta, a.categoria, a.concepto);
      if (c === null) { fuera.filas_no_reconocidas += 1; noReconocidas.add(a.categoria); continue; }
      const ca = a.concepto === null ? CONCEPTO_VACIO : mapaDe(cuenta).get(a.concepto) ?? a.concepto;
      // H7-REAL-12: el apunte se guarda con la categoría del Excel; se muestra en la reclasificada, como el Excel.
      const l = linea(reclasificar(cuenta, a.categoria, ca)?.categoria ?? a.categoria, ca, c.sentido, c.clase);
      const previa = l.celdas[a.decena_inicio];
      const s = sumar([...(previa?.fuente === 'MANUAL' ? [previa.importe] : []), a.importe === null ? null : eur(cent(signo(c) * a.importe))]);
      l.celdas[a.decena_inicio] = {
        ...NEUTRO, partes: [], cuenta, decena: a.decena_inicio, real: false, fuente: 'MANUAL', importe: s.suma, en_saldo: true,
        excel: previa?.excel ?? null, excel_filas: previa?.excel_filas ?? 0, desconocidos: (previa?.fuente === 'MANUAL' ? previa.desconocidos : 0) + s.desconocidos,
        apuntes: [...(previa?.fuente === 'MANUAL' ? previa.apuntes : []), ...(a.origen ? [a.origen] : [])],
      };
    }

    // b) Vencimientos del sistema (solo PIO; RITA solo con datos bancarios), por línea y decena. Se combinan en c).
    //    H7-VENC-2: enlace con su línea. CONCEPTOS_CON_CIF primero por CIF y, si no, por su nombre comercial exacto (la
    //    línea exacta de su cuenta y categoría); un proveedor fuera de la tabla, la única línea cuyo concepto es
    //    exactamente uno de los de su nombre comercial en CORRESPONDENCIAS_PROVEEDOR. Nunca por prefijo. 0 líneas →
    //    «sin concepto» (ya no se crea la línea); varias → ambiguo (no se aplica). Una decena con solo abonos no
    //    sustituye; los importes negativos (HEFAME) quedan fuera, con aviso.
    const vencDe = new Map<string, Map<string, { dv: DesgloseVencimientos; importe: Importe }>>();
    const abonoDe = new Map<string, Map<string, DesgloseVencimientos>>();
    const excelLineas = [...lineas.values()].filter((l) => !l.media);
    // H7-LAB-1: el concepto de la fila, por CONCEPTOS_EQUIVALENTES de su cuenta (p. ej., PEROXIDOS → PEROXFARMA), como los apuntes.
    const equivalente = (concepto: string) => {
      for (const [alias, queda] of mapaDe(cuenta)) if (normal(alias) === normal(concepto)) return queda;
      return concepto;
    };
    const lineasDe = (categoria: string, concepto: string) => {
      const c = equivalente(concepto);
      return excelLineas.filter((l) => normal(l.categoria) === normal(categoria) && normal(l.concepto) === normal(c));
    };
    const contarFila = (n: number) => {
      if (n === 1) facturas.conceptos_cif.aplicados += 1;
      else if (n === 0) facturas.conceptos_cif.sin_coincidencia += 1;
      else facturas.conceptos_cif.ambiguos += 1;
    };
    // H7-LAB-1: filas de la asignación CIF → fila (modo tabla) con su regla y su ciclo; su nombre comercial es el de sus
    // facturas (para el enlace sin CIF, la red de seguridad y los plazos). La lista blanca en código (CONCEPTOS_CON_CIF)
    // sigue solo para los proveedores que la tabla no cubre, y solo para vencimientos sin CIF (por nombre comercial).
    // Sin tabla: la regla vigente (todas las filas de CONCEPTOS_CON_CIF, MANDA_FACTURA, ciclo de CICLOS_FACTURACION).
    type FilaResuelta = {
      e: Omit<ConceptoConCif, 'cif'> & { cif: string | null; regla: ReglaCifFila; ciclo: CicloFacturacion | null; tabla: boolean };
      ls: Linea[];
    };
    const tablaRes: FilaResuelta[] = !modoTabla || cuenta !== CUENTA_VENCIMIENTOS ? [] : filasCif.filter((f) => f.cuenta === cuenta).map((f) => {
      const ls = lineasDe(f.categoria, f.concepto);
      contarFila(ls.length);
      if (ls.length === 0) facturas.cif_fila.concepto_sin_coincidencia += 1;
      else if (ls.length > 1) facturas.cif_fila.concepto_ambiguo += 1;
      return { e: { cuenta, categoria: f.categoria, concepto: f.concepto, comercial: comercialDeCif(f.cif) ?? f.concepto, cif: f.cif, cita: f.cita,
        regla: f.regla, ciclo: cicloMotor(f.ciclo), tabla: true }, ls };
    });
    const cubiertos = new Set(tablaRes.map((x) => normal(x.e.comercial)));
    const codigoRes: FilaResuelta[] = cuenta !== CUENTA_VENCIMIENTOS ? [] : tablaCif.filter((e) => e.cuenta === cuenta && !cubiertos.has(normal(e.comercial))).map((e) => {
      const ls = lineasDe(e.categoria, e.concepto);
      contarFila(ls.length);
      return { e: { ...e, regla: 'MANDA_FACTURA' as const, ciclo: CICLOS_FACTURACION.find((c) => normal(c.comercial) === normal(e.comercial))?.ciclo ?? null, tabla: false }, ls };
    });
    const cifResueltos: FilaResuelta[] = [...tablaRes, ...codigoRes];
    // Lista blanca de «manda la factura» (CITA_MANDA_FACTURA): las líneas MANDA_FACTURA resueltas a una sola.
    const listaBlanca = new Set(cifResueltos.filter((x) => x.ls.length === 1 && x.e.regla === 'MANDA_FACTURA').map((x) => x.ls[0].clave));
    // H7-LAB-1: líneas GANA_MAYOR de la tabla (sin apunte ni Excel en la decena, la estimación es la media).
    const ganaMayorTabla = new Set(tablaRes.filter((x) => x.ls.length === 1 && x.e.regla === 'GANA_MAYOR' && !listaBlanca.has(x.ls[0].clave)).map((x) => x.ls[0].clave));
    const manda = (l: Linea) => reglaVenc === 'FACTURA_MANDA' && listaBlanca.has(l.clave);
    /**
     * Fila de un vencimiento. Modo tabla y con CIF: la fila de su CIF (si no hay: sin fila, no suma). Si no (sin tabla, o
     * sin CIF): por CIF y, si no, por nombre comercial exacto (regla vigente).
     */
    const filaDe = (v: VencimientoCashflow): { tabla: FilaResuelta | undefined; via: 'CIF' | 'NOMBRE'; sinFila: boolean } => {
      const cif = v.proveedor_cif ? cifComparable(v.proveedor_cif) : '';
      if (modoTabla && cif !== '') {
        const t = tablaRes.find((x) => x.e.cif !== null && cifComparable(x.e.cif) === cif);
        return { tabla: t, via: 'CIF', sinFila: t === undefined };
      }
      const porCif = cif === '' ? undefined : cifResueltos.find((x) => x.e.cif !== null && cifComparable(x.e.cif) === cif);
      const comercial = v.proveedor_comercial;
      const porNombre = porCif !== undefined || comercial === null ? undefined : cifResueltos.find((x) => normal(x.e.comercial) === normal(comercial));
      return { tabla: porCif ?? porNombre, via: porCif !== undefined ? 'CIF' : 'NOMBRE', sinFila: false };
    };
    const enlazar = (v: VencimientoCashflow): { linea: Linea | null; n: number; via: 'CIF' | 'NOMBRE'; vuelta: boolean; sinFila: boolean; fila: FilaResuelta | undefined } => {
      const { tabla, via, sinFila } = filaDe(v);
      if (sinFila) return { linea: null, n: 0, via, vuelta: false, sinFila: true, fila: undefined };
      const comercial = v.proveedor_comercial;
      if (tabla !== undefined && tabla.ls.length !== 1) {
        // Red de seguridad: fila de la tabla sin coincidencia (0 o varias líneas) → el enlace de d7b4611, con «gana el
        // mayor» (no es una línea de la lista blanca): la línea de su nombre comercial (primero en RS Proveedores; si no,
        // la primera; si no hay, se crea en RS Proveedores). Nunca queda fuera un vencimiento que antes entraba.
        const corr = CORRESPONDENCIAS_PROVEEDOR.find((c) => normal(c.comercial) === normal(tabla.e.comercial));
        const cands = [...lineas.values()].filter((l) => !l.media && corr !== undefined && comercialDeConcepto(l.concepto) === corr.comercial);
        const l = cands.find((x) => x.categoria === CATEGORIA_PROVEEDORES) ?? cands[0]
          ?? (corr === undefined ? null : linea(CATEGORIA_PROVEEDORES, corr.conceptos[0], 'SALIDA', 'FARMACIA'));
        return { linea: l, n: l === null ? 0 : 1, via, vuelta: l !== null, sinFila: false, fila: tabla };
      }
      const ls = tabla !== undefined ? tabla.ls
        : comercial === null ? [] : excelLineas.filter((l) => comercialDeConcepto(l.concepto) === comercial);
      return { linea: ls.length === 1 ? ls[0] : null, n: ls.length, via, vuelta: false, sinFila: false, fila: tabla };
    };
    // H7-VENC-3 (corrección 2): plazo de pago (sus facturas leídas, pasadas y futuras, enlazadas a la fila como arriba) y
    // ciclo de cada fila MANDA_FACTURA; por línea de la lista blanca, para decidir si una decena está cerrada. H7-LAB-1:
    // en modo tabla, el ciclo es el de su fila (ciclo de facturación, REGLAS_CRITICAS ae8fbc4).
    const cierreDe = new Map<string, { plazo: number | null; ciclo: CicloFacturacion | null }>();
    for (const x of cifResueltos) {
      if (x.e.regla !== 'MANDA_FACTURA') continue;
      const p = plazoDeVencimientos(dto.vencimientos.filter((v) => filaDe(v).tabla === x));
      const ciclo = x.e.ciclo;
      facturas.plazos.push({ comercial: x.e.comercial, ciclo, plazo: p.plazo, facturas_base: p.facturas_base });
      if (x.ls.length === 1) cierreDe.set(x.ls[0].clave, { plazo: p.plazo, ciclo });
    }
    const cerradaEn = (l: Linea, d: string) => { const c = cierreDe.get(l.clave); return c !== undefined && decenaCerrada(d, hoy, c.plazo, c.ciclo); };
    if (cuenta === CUENTA_VENCIMIENTOS) {
      const porClave = new Map<string, { l: Linea; d: string; vs: VencimientoCashflow[] }>();
      for (const v of dto.vencimientos) {
        if (v.fecha_vencimiento === null) { fuera.venc_sin_fecha += 1; continue; }
        const d = decenaDe(v.fecha_vencimiento.slice(0, 10));
        if (esReal(d) || ultimaReal === null) {
          if (!esPagado(v.estado_pago)) fuera.venc_en_decenas_reales.push(v); // A_REVISAR tampoco cuenta como pagado
          continue;
        }
        const e = enlazar(v);
        // H7-LAB-1: con CIF sin fila en la asignación: no suma (bloque gris «Facturas sin fila del cashflow»).
        if (e.sinFila) { fuera.venc_sin_fila.push(v); continue; }
        // H7-LAB-1: abonos de una fila GANA_MAYOR de la tabla (laboratorios): no suman ni restan; bloque gris aparte.
        // M56B: un abono de Dermofarm aplicado a su cargo del día no es «pendiente»: resta con su cargo (neto del día).
        if (e.fila?.e.tabla === true && e.fila.e.regla === 'GANA_MAYOR' && v.sentido === 'ABONO' && v.abono_aplicado !== true) { fuera.venc_abonos_pendientes.push(v); continue; }
        if (e.linea === null) {
          if (e.n > 1) { fuera.venc_ambiguos.push(v); facturas.enlace.ambiguos += 1; }
          else { fuera.venc_sin_concepto.push(v); facturas.enlace.sin_concepto += 1; }
          continue;
        }
        if (e.via === 'CIF') facturas.enlace.por_cif += 1; else facturas.enlace.por_nombre += 1;
        if (e.vuelta) facturas.conceptos_cif.vuelta_regla_anterior += 1;
        const k = `${e.linea.clave}\u0000${d}`;
        const g = porClave.get(k) ?? { l: e.linea, d, vs: [] };
        g.vs.push(v);
        porClave.set(k, g);
      }
      for (const { l, d, vs } of porClave.values()) {
        const comercial = comercialDeConcepto(l.concepto) ?? vs[0].proveedor_comercial ?? l.concepto;
        const dv = desgloseVencimientos(comercial, vs, finReal);
        // Importe negativo: fuera, con aviso, en cualquier concepto (también fuera de la lista blanca, como HEFAME).
        if (reglaVenc === 'FACTURA_MANDA' && dv.cargo_negativo.length > 0) {
          facturas.avisos.push({ tipo: 'NEGATIVO', cuenta, categoria: l.categoria, concepto: l.concepto, comercial, decena: d,
            factura: sumaOnull(dv.cargo_negativo.map((v) => v.importe).filter((x) => x !== null)), excel: l.celdas[d]?.excel ?? null,
            excel_decena: null, diferencia: null, fecha: null, provisional: false });
        }
        // Ninguno suma (ya en el banco, sentido no documentado o cargo negativo): manda el Excel; se cuentan aparte.
        if (dv.incluidos.length === 0) { fuera.venc_no_suman.push(...vs); continue; }
        if (manda(l) && dv.incluidos.some((v) => v.sentido === 'ABONO') && dv.incluidos.every((v) => v.sentido === 'ABONO')) {
          fuera.venc_solo_abono.push(...dv.incluidos);
          facturas.decenas.solo_abono += 1;
          const m = abonoDe.get(l.clave) ?? new Map<string, DesgloseVencimientos>();
          abonoDe.set(l.clave, m);
          m.set(d, dv);
          continue;
        }
        // neto = lo que se paga (cargos − abonos): en una línea de salida resta.
        const m = vencDe.get(l.clave) ?? new Map<string, { dv: DesgloseVencimientos; importe: Importe }>();
        vencDe.set(l.clave, m);
        m.set(d, { dv, importe: dv.neto === null ? null : eur(cent(signo(l) * dv.neto)) });
      }
    }

    // c) H7-REAL-9/10 (decisiones de Pío, 25 y 26/11/2026): previsión POR CONCEPTO en las decenas futuras.
    //   Lo conocido de cada decena: el apunte manual (manda sobre el Excel) o el Excel. H7-VENC-2: con factura
    //   (vencimientos que suman), manda la factura: el apunte y el Excel de la decena no suman (se ven), con aviso si la
    //   factura y el Excel no coinciden (importe: TOLERANCIA_FACTURA_EXCEL; fecha: Excel en la decena contigua a
    //   DIAS_DECENA_CONTIGUA o menos del borde, que tampoco suma). La media no suma en una decena con factura.
    //   Estimación del concepto (regla 1–3): ninguna en CATEGORIAS_SIN_MEDIA y en los terminados; año anterior en los
    //   «RS Modelo …» y en los esporádicos; si no, media de la misma posición de decena en los últimos N meses reales.
    //   Regla 4: por MES. Con algo conocido en el mes: si |Σ estimación| > |Σ conocido|, la diferencia va a la decena
    //   habitual de la estimación (la de mayor estimación, primero entre las que no tienen nada conocido); si no, nada de
    //   estimación. Sin nada conocido: la estimación en cada decena. Con un apunte manual en el mes: manda, sin
    //   estimación (H7-AP1: el apunte manda sobre la media). Lo conocido con importe desconocido: sin estimación
    //   ese mes (cuenta como desconocido). Traspasos internos: nunca (neutros).
    const resumenCuenta: ResumenPrevision = { esporadicos: [], terminados: [], doble_computo: { casos: 0, evitado: 0 } };
    if (ultimaReal !== null) {
      const primera = primeraCuenta ?? ultimaReal;
      const futuras = decenas.filter((d) => !esReal(d));
      sinPrev.meses = Math.max(sinPrev.meses, new Set(futuras.map((d) => d.slice(0, 7))).size);
      const desde12 = moverDecena(ultimaReal, -3 * VENTANA_FRECUENCIA_MESES);
      const desdeTerminado = moverDecena(ultimaReal, -3 * MESES_TERMINADO);
      const absC = (x: number) => Math.abs(cent(x));
      let evitadoC = 0;
      // H7-NAV-1 (rendimiento): filas por categoría y concepto (mismo orden), una vez por cuenta y no una por línea.
      const filasDe = new Map<string, Valida[]>();
      for (const f of filas) {
        const k = claveLinea(f.categoria, f.concepto);
        const xs = filasDe.get(k);
        if (xs) xs.push(f); else filasDe.set(k, [f]);
      }
      // Decenas futuras de cada mes (las mismas para todas las líneas de la cuenta).
      const futurasDe = new Map<string, string[]>();
      for (const d of futuras) {
        const xs = futurasDe.get(d.slice(0, 7));
        if (xs) xs.push(d); else futurasDe.set(d.slice(0, 7), [d]);
      }
      for (const l of [...lineas.values()]) {
        if (l.clase === 'TRASPASO') continue;
        const porDecena = new Map<string, { c: number; sin_importe: number }>();
        for (const f of filasDe.get(claveLinea(l.categoria, l.concepto)) ?? []) {
          if (f.categoria !== l.categoria || f.concepto !== l.concepto || !esReal(f.decena_inicio)) continue;
          const x = porDecena.get(f.decena_inicio) ?? { c: 0, sin_importe: 0 };
          if (f.importe === null) x.sin_importe += 1; else x.c += cent(signo(f) * f.importe);
          porDecena.set(f.decena_inicio, x);
        }
        const conMovimiento = [...porDecena].filter(([, x]) => x.c !== 0 || x.sin_importe > 0).map(([d]) => d).sort();
        const meses = new Set(conMovimiento.filter((d) => d > desde12).map((d) => d.slice(0, 7))).size;
        const ultimo = conMovimiento[conMovimiento.length - 1] ?? null;
        // H7-REAL-11: concepto dado de baja: desde su decena, ni media, ni Excel, ni año anterior (apuntes y vencimientos sí).
        const bj = bajaDe(l);
        const desdeBaja = bj === null ? null : decenaDe(bj.desde);
        const deBaja = (d: string) => desdeBaja !== null && d >= desdeBaja;
        if (bj !== null) {
          l.baja = { desde: bj.desde, cita: bj.cita, excel_ignorado: {} };
          for (const d of futuras) {
            const c = l.celdas[d];
            if (!deBaja(d) || c === undefined || c.fuente !== 'EXCEL') continue;
            if (c.importe !== null) l.baja.excel_ignorado[d] = c.importe;
            delete l.celdas[d];
          }
        }
        // H7-REAL-13: concepto sin previsión: ni esporádico ni terminado en los resúmenes (es esporádico por decisión).
        const spl = sp.mapa.get(l.clave) ?? null;
        if (spl !== null) l.sin_prevision = { cita: spl.cita };
        let regla: ReglaEstimacion | null = null;
        let motivo: MotivoEstimacion = 'MEDIA';
        if (CATEGORIAS_SIN_MEDIA.includes(l.clase)) regla = null;
        else if (esModeloTrimestral(l.categoria)) { regla = 'ANIO_ANTERIOR'; motivo = 'MODELO'; }
        else if (meses <= UMBRAL_ESPORADICO_MESES) {
          regla = 'ANIO_ANTERIOR'; motivo = 'ESPORADICO';
          if (meses > 0 && spl === null) resumenCuenta.esporadicos.push({ categoria: l.categoria, concepto: l.concepto });
        } else if (ultimo !== null && ultimo <= desdeTerminado) {
          // H7-REAL-11: media mensual cuando estaba activo (Σ de la ventana ÷ meses del primero al último con movimiento).
          if (bj === null && spl === null) {
            const enVentana = conMovimiento.filter((d) => d > desde12);
            const primerMes = (enVentana[0] ?? ultimo).slice(0, 7);
            let n = 1;
            while (sumarMeses(primerMes, n) <= ultimo.slice(0, 7)) n += 1;
            const total = enVentana.reduce((a, d) => a + (porDecena.get(d)?.c ?? 0), 0);
            resumenCuenta.terminados.push({ categoria: l.categoria, concepto: l.concepto, ultimo: finDecena(ultimo), media_mensual: eur(Math.abs(Math.round(total / n))) });
          }
        } else regla = 'POSICION';
        const mediaDe = new Map<string, DesgloseMedia>();
        if (regla !== null) {
          for (const d of futuras) {
            if (deBaja(d)) continue;
            const m0 = estimarCategoria(regla, d, porDecena, primera, ultimaReal, config);
            if (m0 !== null && m0.media !== null && cent(m0.media) !== 0) mediaDe.set(d, { ...m0, motivo, meses_con_movimiento: meses });
          }
        }
        // H7-REAL-13: sin previsión: la estimación que habría (antes de la regla por mes) solo se cuenta; no se aplica.
        if (spl !== null) {
          for (const m of mediaDe.values()) sinPrev.evitado_c += absC(m.media as number);
          mediaDe.clear();
        }
        // Lo conocido de cada decena (y, para el recuento del doble cómputo evitado, la cifra de la regla por decena).
        const porDecenaAntes = new Map<string, number | null>();
        const ven = vencDe.get(l.clave);
        const abonos = abonoDe.get(l.clave);
        // H7-VENC-2: Excel de la decena contigua que la factura puede absorber (futuro, solo Excel, sin factura propia).
        const contiguaLibre = (dc: string) => !esReal(dc) && decenas.includes(dc) && !ven?.has(dc)
          && l.celdas[dc]?.fuente === 'EXCEL' && l.celdas[dc].excel_filas > 0 && l.celdas[dc].factura === null;
        for (const d of futuras) {
          const previa = l.celdas[d];
          const v = ven?.get(d);
          const med = mediaDe.get(d) ?? null;
          const mayor = (a: number, b: number) => (absC(a) > absC(b) ? a : b);
          // Regla anterior (por decena), solo para el recuento: apunte; si no, el mayor entre Excel y estimación.
          let antes: number | null | undefined = previa === undefined ? med?.media ?? undefined
            : previa.importe === null ? null : previa.fuente === 'MANUAL' || med === null ? previa.importe : mayor(med.media as number, previa.importe);
          let c = previa;
          const ab = abonos?.get(d);
          if (ab && previa !== undefined) {
            // Solo abonos: no sustituyen; se ven en el desglose.
            c = { ...previa, vencimientos: ab, factura: {
              motivo: 'SOLO_ABONO', excel: previa.excel, excel_decena: previa.excel_filas > 0 ? d : null, aviso_importe: false, aviso_fecha: false,
              diferencia: null, apunte_no_suma: null, provisional: ab.incluidos.some((x) => x.estado_revision === ESTADO_REVISION_PROVISIONAL), absorbida_por: null, fecha: null } };
          }
          if (v && !manda(l)) {
            // Regla anterior (H7-REAL-5 a H7-REAL-12): gana el mayor en valor absoluto, con la otra cifra como «comparada».
            // Para los conceptos fuera de la lista blanca (CITA_MANDA_FACTURA) y, con regla MAYOR, en check:real.
            const excel = previa?.excel ?? null;
            const diferencia = previa !== undefined && previa.excel_filas > 0 && (v.importe === null || excel === null || !mismoImporte(v.importe, excel));
            const base = previa !== undefined && previa.importe !== null ? { fuente: previa.fuente as 'MANUAL' | 'EXCEL', importe: previa.importe } : null;
            const ganaBase = v.importe !== null && base !== null && absC(base.importe) > absC(v.importe);
            // H7-LAB-1: fila GANA_MAYOR de la tabla sin apunte ni Excel en la decena: la suma de sus vencimientos (varios
            // CIF) frente a la media de la fila; cuenta la mayor en valor absoluto.
            const baseMedia: number | null = previa === undefined && ganaMayorTabla.has(l.clave) && med !== null && med.media !== null ? med.media : null;
            const ganaMedia = v.importe !== null && baseMedia !== null && absC(baseMedia) > absC(v.importe);
            if (reglaVenc === 'FACTURA_MANDA') {
              facturas.regla.gana_mayor += 1;
              // Importe provisional (factura en revisión de Pío) también aquí, si cuentan los vencimientos.
              if (!ganaBase && !ganaMedia && v.dv.incluidos.some((x) => x.estado_revision === ESTADO_REVISION_PROVISIONAL)) facturas.decenas.provisional += 1;
            }
            if (ganaMedia) categoriasMedia.add(l.categoria);
            c = ganaBase && previa !== undefined
              ? { ...previa, vencimientos: v.dv, diferencia, desconocidos: 0, comparada: { fuente: 'VENCIMIENTOS', importe: v.importe as number } }
              : ganaMedia
                ? {
                  ...NEUTRO, partes: [], cuenta, decena: d, real: false, fuente: 'MEDIA', importe: baseMedia, en_saldo: true, excel: null, excel_filas: 0,
                  vencimientos: v.dv, diferencia: false, desconocidos: 0, suma_media: baseMedia, comparada: { fuente: 'VENCIMIENTOS', importe: v.importe as number },
                }
                : {
                  ...NEUTRO, partes: [], cuenta, decena: d, real: false, fuente: 'VENCIMIENTOS', importe: v.importe, en_saldo: true,
                  excel, excel_filas: previa?.excel_filas ?? 0, vencimientos: v.dv, diferencia, desconocidos: v.dv.sin_importe, apuntes: previa?.apuntes ?? [],
                  comparada: base !== null ? { fuente: base.fuente, importe: base.importe } : baseMedia !== null ? { fuente: 'MEDIA', importe: baseMedia } : null,
                };
            if (v.importe === null) antes = null;
            else if (antes === undefined) antes = v.importe;
            else if (antes !== null) antes = absC(v.importe) >= absC(antes) ? v.importe : antes;
          } else if (v && !cerradaEn(l, d)) {
            // H7-VENC-3 (corrección 2): decena PARCIAL (lista blanca, periodo de facturación aún abierto): faltan facturas
            // por llegar. Cuenta el mayor en valor absoluto entre lo facturado y la estimación (el Excel de la decena si lo
            // hay; si no, la media). Sin aviso de importe ni Excel absorbido de la contigua; el apunte no suma (se ve).
            facturas.regla.manda_factura += 1;
            facturas.parcial.decenas_parciales += 1;
            const conExcel = previa !== undefined && previa.excel_filas > 0;
            const esperado: Importe = conExcel ? previa.excel : med?.media ?? null;
            const esperadoFuente = conExcel ? 'EXCEL' as const : med !== null && med.media !== null ? 'MEDIA' as const : null;
            const ganaEst = v.importe !== null && esperado !== null && absC(esperado) > absC(v.importe);
            if (ganaEst) facturas.parcial.gana_estimacion += 1; else facturas.parcial.gana_factura += 1;
            const provisional = v.dv.incluidos.some((x) => x.estado_revision === ESTADO_REVISION_PROVISIONAL);
            const apunteNoSuma = previa?.fuente === 'MANUAL' ? previa.importe : null;
            const base = previa !== undefined && previa.importe !== null ? { fuente: previa.fuente as 'MANUAL' | 'EXCEL', importe: previa.importe } : null;
            const ci = cierreDe.get(l.clave);
            const pendiente: Importe = !ganaEst ? (v.importe === null ? null : 0) : eur(cent(esperado as number) - cent(v.importe as number));
            c = {
              ...NEUTRO, partes: [], cuenta, decena: d, real: false, fuente: 'VENCIMIENTOS', importe: ganaEst ? esperado : v.importe, en_saldo: true,
              excel: previa?.excel ?? null, excel_filas: previa?.excel_filas ?? 0, vencimientos: v.dv, diferencia: false,
              desconocidos: ganaEst ? 0 : v.dv.sin_importe, apuntes: previa?.apuntes ?? [], comparada: base,
              factura: { motivo: 'PARCIAL', excel: conExcel ? previa.excel : null, excel_decena: conExcel ? d : null, aviso_importe: false, aviso_fecha: false,
                diferencia: null, apunte_no_suma: apunteNoSuma, provisional, absorbida_por: null, fecha: null,
                parcial: {
                  facturado: v.importe, facturas: new Set(v.dv.incluidos.map((x) => x.factura_id)).size, esperado, esperado_fuente: esperadoFuente,
                  pendiente, gana: ganaEst ? 'ESTIMACION' : 'FACTURA', plazo: ci?.plazo ?? null, ciclo: ci?.ciclo ?? null,
                  cerrada_desde: cierreDecena(d, ci?.plazo ?? null, ci?.ciclo ?? null)?.cerrada_desde ?? null,
                } },
            };
            if (provisional) facturas.decenas.provisional += 1;
            if (apunteNoSuma !== null) facturas.decenas.apunte_no_suma += 1;
            if (v.importe === null) antes = null;
            else if (antes === undefined) antes = v.importe;
            else if (antes !== null) antes = absC(v.importe) >= absC(antes) ? v.importe : antes;
          } else if (v) {
            // H7-VENC-2: manda la factura (solo lista blanca). H7-VENC-3 (corrección 2): solo en una decena CERRADA.
            facturas.regla.manda_factura += 1;
            facturas.parcial.decenas_cerradas += 1;
            const excel = previa?.excel ?? null;
            let excelCmp: Importe = previa !== undefined && previa.excel_filas > 0 ? excel : null;
            let excelDecena: string | null = previa !== undefined && previa.excel_filas > 0 ? d : null;
            let absorbida: string | null = null;
            let fecha: string | null = null;
            if (excelDecena === null) {
              // Sin Excel en su decena: ¿el de la contigua, a DIAS_DECENA_CONTIGUA o menos del borde? (la más cercana)
              const fechas = v.dv.incluidos.map((x) => (x.fecha_vencimiento as string).slice(0, 10)).sort();
              const ant = anteriorDecena(d);
              const sig = siguienteDecena(d);
              const opciones = [
                { dc: ant, f: fechas[0], dist: diasEntre(finDecena(ant), fechas[0]) },
                { dc: sig, f: fechas[fechas.length - 1], dist: diasEntre(fechas[fechas.length - 1], sig) },
              ].filter((o) => o.dist <= DIAS_DECENA_CONTIGUA && contiguaLibre(o.dc)).sort((a, b) => a.dist - b.dist);
              if (opciones.length > 0) {
                absorbida = opciones[0].dc;
                fecha = opciones[0].f;
                excelCmp = l.celdas[absorbida].excel;
                excelDecena = absorbida;
              }
            }
            const avisoImporte = v.importe !== null && excelCmp !== null && Math.abs(cent(v.importe) - cent(excelCmp)) >= Math.round(TOLERANCIA_FACTURA_EXCEL * 100);
            const avisoFecha = absorbida !== null;
            const provisional = v.dv.incluidos.some((x) => x.estado_revision === ESTADO_REVISION_PROVISIONAL);
            const apunteNoSuma = previa?.fuente === 'MANUAL' ? previa.importe : null;
            const diferencia = avisoImporte ? eur(cent(v.importe as number) - cent(excelCmp as number)) : null;
            const base = previa !== undefined && previa.importe !== null ? { fuente: previa.fuente as 'MANUAL' | 'EXCEL', importe: previa.importe } : null;
            c = {
              ...NEUTRO, partes: [], cuenta, decena: d, real: false, fuente: 'VENCIMIENTOS', importe: v.importe, en_saldo: true,
              excel, excel_filas: previa?.excel_filas ?? 0, vencimientos: v.dv, diferencia: avisoImporte || avisoFecha, desconocidos: v.dv.sin_importe,
              apuntes: previa?.apuntes ?? [], comparada: base,
              factura: { motivo: 'FACTURA', excel: excelCmp, excel_decena: excelDecena, aviso_importe: avisoImporte, aviso_fecha: avisoFecha, diferencia,
                apunte_no_suma: apunteNoSuma, provisional, absorbida_por: absorbida, fecha },
            };
            if (absorbida !== null) {
              const p = l.celdas[absorbida];
              l.celdas[absorbida] = { ...p, en_saldo: false, factura: {
                motivo: 'ABSORBIDA', excel: p.excel, excel_decena: absorbida, aviso_importe: avisoImporte, aviso_fecha: true, diferencia,
                apunte_no_suma: null, provisional, absorbida_por: d, fecha } };
              facturas.decenas.absorbida += 1;
            }
            facturas.decenas.factura += 1;
            if (provisional) facturas.decenas.provisional += 1;
            if (apunteNoSuma !== null) facturas.decenas.apunte_no_suma += 1;
            const comun = { cuenta, categoria: l.categoria, concepto: l.concepto, comercial: v.dv.comercial, decena: d, factura: v.importe, excel: excelCmp, excel_decena: excelDecena, provisional };
            if (avisoImporte) facturas.avisos.push({ ...comun, tipo: 'IMPORTE', diferencia, fecha: null });
            if (avisoFecha) facturas.avisos.push({ ...comun, tipo: 'FECHA', diferencia: null, fecha });
            // Recuento del doble cómputo (H7-REAL-10): su referencia por decena no cambia (el mayor).
            if (v.importe === null) antes = null;
            else if (antes === undefined) antes = v.importe;
            else if (antes !== null) antes = absC(v.importe) >= absC(antes) ? v.importe : antes;
          }
          if (c !== undefined) l.celdas[d] = { ...c, media: med };
          if (antes !== undefined) porDecenaAntes.set(d, antes);
        }
        if (mediaDe.size === 0) continue;
        for (const [ym, ds] of futurasDe) {
          const conMedia = ds.filter((d) => mediaDe.has(d));
          if (conMedia.length === 0) continue;
          const conocidas = ds.filter((d) => l.celdas[d] !== undefined);
          const nueva = (d: string, importe: number): Celda => ({
            ...NEUTRO, partes: [], cuenta, decena: d, real: false, fuente: 'MEDIA', importe, en_saldo: true, excel: null, excel_filas: 0,
            media: mediaDe.get(d) as DesgloseMedia, suma_media: importe,
          });
          if (conocidas.length === 0) {
            for (const d of conMedia) l.celdas[d] = nueva(d, (mediaDe.get(d) as DesgloseMedia).media as number);
            categoriasMedia.add(l.categoria);
            continue;
          }
          // H7-VENC-2: el Excel absorbido por la factura de la decena contigua no suma (no entra en lo conocido).
          const suman = conocidas.filter((d) => l.celdas[d].en_saldo);
          if (suman.some((d) => l.celdas[d].importe === null)) continue;
          const K = suman.reduce((a, d) => a + cent(l.celdas[d].importe as number), 0);
          const M = conMedia.reduce((a, d) => a + cent((mediaDe.get(d) as DesgloseMedia).media as number), 0);
          // El apunte manual manda (H7-AP1) también frente a la estimación del mes: con un apunte en el mes, sin estimación.
          const conApunte = conocidas.some((d) => l.celdas[d].fuente === 'MANUAL' || l.celdas[d].apuntes.length > 0);
          const libres = conMedia.filter((d) => !conocidas.includes(d));
          // H7-VENC-2: la media no suma en una decena con factura (ni en la del Excel que absorbe).
          // H7-VENC-3 (corrección 2): la decena PARCIAL no cuenta aquí: es una estimación más (el mayor entre lo facturado y
          // el Excel o la media), como una decena con solo Excel; la diferencia del mes (M − K) ya descuenta lo que suma.
          const conFactura = (d: string) => { const m = l.celdas[d]?.factura?.motivo; return m === 'FACTURA' || m === 'ABSORBIDA'; };
          const candidatas = (libres.length > 0 ? libres : conMedia).filter((d) => !conFactura(d));
          const ganaMedia = !conApunte && Math.abs(M) > Math.abs(K) && candidatas.length > 0;
          const destino = !ganaMedia ? null
            : candidatas.reduce((a, d) => (Math.abs(cent((mediaDe.get(d) as DesgloseMedia).media as number)) > Math.abs(cent((mediaDe.get(a) as DesgloseMedia).media as number)) ? d : a));
          const mes: ComparacionMes = {
            mes: ym, regla: regla as ReglaEstimacion, conocido: eur(K), media: eur(M), gana: ganaMedia ? 'MEDIA' : 'CONOCIDO',
            diferencia: ganaMedia ? eur(M - K) : null, decena_diferencia: destino, decenas_conocidas: conocidas, apunte: conApunte,
          };
          for (const d of conocidas) l.celdas[d] = { ...l.celdas[d], mes };
          if (destino !== null) {
            const p = l.celdas[destino];
            l.celdas[destino] = p === undefined ? { ...nueva(destino, eur(M - K)), mes }
              : { ...p, importe: eur(cent(p.importe as number) + M - K), suma_media: eur(M - K), mes };
            categoriasMedia.add(l.categoria);
          }
          // Recuento: cifra del mes con la regla anterior (por decena) frente a la de ahora.
          const antes = ds.map((d) => porDecenaAntes.get(d)).filter((x): x is number | null => x !== undefined);
          if (antes.some((x) => x === null)) continue;
          const A = (antes as number[]).reduce((a, x) => a + cent(x), 0);
          const N = ganaMedia ? M : K;
          if (A !== N) { resumenCuenta.doble_computo.casos += 1; evitadoC += Math.abs(A) - Math.abs(N); }
        }
      }
      resumenCuenta.doble_computo.evitado = eur(evitadoC);
      // H7-REAL-11: un aviso por cuenta y concepto (si el concepto está en varias categorías, la del último movimiento).
      const unicos = new Map<string, ResumenPrevision['terminados'][number]>();
      for (const t of resumenCuenta.terminados) {
        const k = normal(t.concepto);
        const prev = unicos.get(k);
        if (!prev || t.ultimo > prev.ultimo) unicos.set(k, t);
      }
      resumenCuenta.terminados = [...unicos.values()];
      for (const t of resumenCuenta.terminados) {
        avisos.push({ ...base, tipo: 'gris', codigo: 'CONCEPTO_TERMINADO', cuenta, texto: `Posible concepto terminado: ${t.concepto} (último movimiento ${fechaTexto(t.ultimo)})`,
          detalle: { categoria: t.categoria, concepto: t.concepto, ultimo: t.ultimo, media_mensual: t.media_mensual } });
      }
    }
    resumenPrevision[cuenta] = resumenCuenta;

    // H7-VENC-2 (regla 3, solo informativo): contador en paralelo de los conceptos de CONCEPTOS_CON_CIF con una línea. En
    // las decenas reales de la ventana (VENTANA_FRECUENCIA_MESES), la factura (neto de los vencimientos con fecha en la
    // decena, enlazados igual que en b) frente al movimiento real del Excel: OK (|diferencia| < TOLERANCIA_FACTURA_EXCEL),
    // con aviso (importe, o fecha: factura sola y Excel solo en la contigua a DIAS_DECENA_CONTIGUA o menos), solo
    // factura o solo Excel. «Seguidas»: decenas OK desde la última real (las decenas sin nada no cortan ni suman).
    if (reglaVenc === 'FACTURA_MANDA' && ultimaReal !== null) {
      const desdeP = moverDecena(ultimaReal, -3 * VENTANA_FRECUENCIA_MESES);
      const reales = decenas.filter((d) => esReal(d) && d > desdeP);
      for (const { e, ls } of cifResueltos) {
        if (ls.length !== 1 || e.regla !== 'MANDA_FACTURA') continue;
        const l = ls[0];
        const fac = new Map<string, { c: number; fechas: string[] }>();
        for (const v of dto.vencimientos) {
          if (v.fecha_vencimiento === null || v.importe === null || v.cargo_negativo || (v.sentido !== 'CARGO' && v.sentido !== 'ABONO')) continue;
          const f = v.fecha_vencimiento.slice(0, 10);
          const d = decenaDe(f);
          if (!reales.includes(d) || enlazar(v).linea !== l) continue;
          const x = fac.get(d) ?? { c: 0, fechas: [] };
          x.c += signo(l) * (v.sentido === 'CARGO' ? cent(v.importe) : -Math.abs(cent(v.importe)));
          x.fechas.push(f);
          fac.set(d, x);
        }
        const excelC = (d: string) => { const c = l.celdas[d]; return c === undefined || c.importe === null || cent(c.importe) === 0 ? null : cent(c.importe); };
        type Estado = 'OK' | 'AVISO' | 'F' | 'E' | null;
        const estado = new Map<string, Estado>(reales.map((d) => {
          const f = fac.get(d);
          const x = excelC(d);
          const hayF = f !== undefined && f.c !== 0;
          return [d, hayF && x !== null ? (Math.abs(f.c - x) < Math.round(TOLERANCIA_FACTURA_EXCEL * 100) ? 'OK' : 'AVISO') : hayF ? 'F' : x !== null ? 'E' : null];
        }));
        for (const d of reales) {
          if (estado.get(d) !== 'F') continue;
          const fs = (fac.get(d) as { fechas: string[] }).fechas.sort();
          const ant = anteriorDecena(d);
          const sig = siguienteDecena(d);
          const par = estado.get(ant) === 'E' && diasEntre(finDecena(ant), fs[0]) <= DIAS_DECENA_CONTIGUA ? ant
            : estado.get(sig) === 'E' && diasEntre(fs[fs.length - 1], sig) <= DIAS_DECENA_CONTIGUA ? sig : null;
          if (par !== null) { estado.set(d, 'AVISO'); estado.set(par, null); }
        }
        const est = reales.map((d) => estado.get(d) ?? null).filter((x): x is Exclude<Estado, null> => x !== null);
        let seguidas = 0;
        for (let i = est.length - 1; i >= 0 && est[i] === 'OK'; i--) seguidas += 1;
        facturas.paralelo.push({
          cuenta, categoria: l.categoria, concepto: l.concepto, comercial: e.comercial, seguidas, umbral: UMBRAL_PARALELO_DECENAS,
          ok: est.filter((x) => x === 'OK').length, con_aviso: est.filter((x) => x === 'AVISO').length,
          solo_factura: est.filter((x) => x === 'F').length, solo_excel: est.filter((x) => x === 'E').length,
        });
      }
    }

    // H7-REAL-12: conceptos siempre visibles (sin cifras no cambian nada: solo se muestran). Contra las líneas (Excel,
    // apuntes, vencimientos) y los conceptos nuevos de la web; el hueco, solo en una categoría del Excel de la cuenta.
    const nuevos = (dto.conceptos_nuevos ?? []).filter((x) => x.cuenta === cuenta && !x.anulado && clasificarCategoria(x.categoria) !== null)
      .map((x) => ({ categoria: reclasificar(cuenta, x.categoria, x.nombre)?.categoria ?? x.categoria, concepto: x.nombre }));
    const visibles = resolverSiempreVisibles(cuenta, [...[...lineas.values()].filter((l) => !l.media), ...nuevos], categoriasExcel(cuenta), tablaVisibles);
    siempreVisibles[cuenta] = visibles;
    for (const sv of visibles) {
      if ((sv.estado !== 'EXISTE' && sv.estado !== 'HUECO') || sv.categoria === null || sv.concepto === null) continue;
      const c = claseMovimiento(cuenta, sv.categoria, sv.concepto);
      if (c === null) continue;
      const l = linea(sv.categoria, sv.concepto, c.sentido, c.clase);
      l.siempre_visible = { cita: sv.entrada.cita, hueco: sv.estado === 'HUECO' };
    }

    // Cuadre de control (H7-REAL): saldo_inicial + ΣRE − ΣRS = saldo_formulas, con los valores de la importación tal
    // cual (también traspasos y «no relacionadas»; sin medias ni vencimientos). Solo se comprueba, nunca se corrige.
    const filasPorDecena = new Map<string, Valida[]>();
    for (const f of filas) filasPorDecena.set(f.decena_inicio, [...(filasPorDecena.get(f.decena_inicio) ?? []), f]);
    const cuadreDe = (d: string): CuadreDecena | null => {
      const s = ss.get(d);
      if (!s || s.saldo_inicial === null || s.saldo_formulas === null) return null;
      const fs = filasPorDecena.get(d) ?? [];
      if (fs.some((f) => f.importe === null)) return null; // con un importe desconocido no se puede comprobar
      const suma = (sentido: SentidoMovimiento) => fs.filter((f) => f.sentido === sentido).reduce((a, f) => a + cent(f.importe as number), 0);
      const e = suma('ENTRADA');
      const sa = suma('SALIDA');
      const esperado = cent(s.saldo_inicial) + e - sa;
      const dif = cent(s.saldo_formulas) - esperado;
      return {
        saldo_inicial: s.saldo_inicial, entradas: eur(e), salidas: eur(sa), esperado: eur(esperado), saldo_formulas: s.saldo_formulas,
        diferencia: eur(dif), filas: fs.length, cuadra: Math.abs(dif) <= TOLERANCIA_CUADRE_POR_IMPORTE * 100 * fs.length + 1e-9,
      };
    };

    // Saldos.
    const ls = ordenarLineas([...lineas.values()]);
    const res: Record<string, ResumenDecena> = {};
    let saldo: Importe = null;
    let incompleto = false;
    for (const d of decenas) {
      const real = esReal(d);
      const r = resumen(ls, d, real);
      const s = ss.get(d);
      let saldoD: Importe;
      if (real) {
        // Real: el saldo del banco de la decena (null si falta: no se rellena).
        saldoD = s?.saldo_bancos ?? null;
        saldo = saldoD;
        incompleto = false;
      } else {
        // Previsto: anterior + entradas − salidas (desde el saldo de partida).
        if (saldo !== null) saldo = eur(cent(saldo) + cent(r.neto ?? 0));
        incompleto = incompleto || r.desconocidos > 0;
        saldoD = saldo;
      }
      const bancos = s?.saldo_bancos ?? null;
      const formulas = s?.saldo_formulas ?? null;
      // E7: solo en decenas reales; informativa (el saldo real sigue siendo el del banco).
      const diferencia = real && bancos !== null && formulas !== null && !mismoImporte(bancos, formulas) ? eur(cent(bancos) - cent(formulas)) : null;
      const cuadre = cuadreDe(d);
      res[d] = {
        ...r, saldo: saldoD, saldo_bancos: bancos, saldo_formulas: formulas, diferencia_banco: diferencia, cuadre, cuadra: cuadre?.cuadra ?? null,
        incompleto: !real && incompleto,
      };
    }
    const noCuadran = decenas.filter((d) => res[d].cuadra === false);
    if (noCuadran.length > 0) {
      avisos.push({ ...base, tipo: 'gris', codigo: 'IMPORTACION_NO_CUADRA', cuenta, decena: noCuadran[0], hasta: noCuadran[noCuadran.length - 1],
        decenas: noCuadran.map((d) => ({ decena: d, importe: (res[d].cuadre as CuadreDecena).diferencia })),
        texto: `Datos de la importación no cuadran en ${cuenta}, ${noCuadran.join(', ')}.` });
    }
    vistas[cuenta] = { vista: cuenta, ultima_real: ultimaReal, saldo_partida: ultimaReal === null ? null : ss.get(ultimaReal)?.saldo_bancos ?? null, lineas: ls, decenas: res };
  }

  // Consolidado: suma de las cuentas; traspasos fuera (neutros). H7-REAL-11: una línea por cuenta y concepto (el mismo
  // concepto en las dos cuentas: dos líneas, cada una con su cuenta).
  const partesV = cuentas.map((c) => vistas[c]);
  const lineasC = new Map<string, Linea>();
  for (const v of partesV) {
    for (const l of v.lineas) {
      if (l.clase === 'TRASPASO') continue;
      const kc = `${l.cuenta}\u0000${l.clave}`;
      let lc = lineasC.get(kc);
      if (!lc) { lc = { ...l, clave: kc, celdas: {} }; lineasC.set(kc, lc); }
      lc.incluye = [...new Set([...lc.incluye, ...l.incluye])].sort((a, b) => a.localeCompare(b, 'es'));
      for (const [d, c] of Object.entries(l.celdas)) {
        const prev = lc.celdas[d];
        const partes = [...(prev?.partes ?? []), c];
        const cuentan = partes.filter((p) => p.en_saldo);
        const s = sumar(cuentan.map((p) => p.importe));
        const fuentes = new Set(cuentan.map((p) => p.fuente));
        lc.celdas[d] = {
          ...NEUTRO, cuenta: c.cuenta, decena: d, real: partes.every((p) => p.real),
          fuente: fuentes.size === 1 ? [...fuentes][0] : fuentes.size === 0 ? c.fuente : 'MIXTA',
          // Si ninguna parte entra en el saldo (cifra a la vista sin sumar), la suma de todas las partes.
          importe: cuentan.length === 0 ? sumar(partes.map((p) => p.importe)).suma : s.suma, en_saldo: cuentan.length > 0,
          excel: sumaOnull(partes.map((p) => p.excel).filter((x) => x !== null)), excel_filas: partes.reduce((a, p) => a + p.excel_filas, 0),
          diferencia: partes.some((p) => p.diferencia), desconocidos: cuentan.reduce((a, p) => a + p.desconocidos, 0), partes,
          media: partes.find((p) => p.media)?.media ?? null, vencimientos: partes.find((p) => p.vencimientos)?.vencimientos ?? null,
          comparada: partes.find((p) => p.comparada)?.comparada ?? null, mes: partes.length === 1 ? partes[0].mes : null,
          suma_media: sumaOnull(cuentan.map((p) => p.suma_media).filter((x) => x !== null)),
          apuntes: partes.flatMap((p) => p.apuntes),
          factura: partes.find((p) => p.factura)?.factura ?? null,
        };
      }
    }
  }
  const lsC = ordenarLineas([...lineasC.values()]);
  const resC: Record<string, ResumenDecena> = {};
  for (const d of decenas) {
    const real = partesV.length > 0 && partesV.every((v) => v.decenas[d].real);
    const r = resumen(lsC, d, real);
    const saldosD = partesV.map((v) => v.decenas[d].saldo);
    const sum = (f: (x: ResumenDecena) => Importe) => {
      const vs = partesV.map((v) => f(v.decenas[d]));
      return vs.some((x) => x === null) ? null : eur(vs.reduce((a: number, x) => a + cent(x as number), 0));
    };
    resC[d] = {
      ...r, traspasos: sumaOnull(partesV.map((v) => v.decenas[d].traspasos).filter((x) => x !== null)),
      saldo: partesV.length === 0 || saldosD.some((x) => x === null) ? null : eur(saldosD.reduce((a: number, x) => a + cent(x as number), 0)),
      saldo_bancos: sum((x) => x.saldo_bancos), saldo_formulas: sum((x) => x.saldo_formulas),
      diferencia_banco: sumaOnull(partesV.map((v) => v.decenas[d].diferencia_banco).filter((x) => x !== null)),
      cuadre: null,
      cuadra: partesV.some((v) => v.decenas[d].cuadra === false) ? false : partesV.length > 0 && partesV.every((v) => v.decenas[d].cuadra === true) ? true : null,
      incompleto: partesV.some((v) => v.decenas[d].incompleto),
    };
  }
  const ultimasC = partesV.map((v) => v.ultima_real);
  vistas.CONSOLIDADO = {
    vista: 'CONSOLIDADO',
    ultima_real: ultimasC.length && ultimasC.every((x) => x !== null) ? (ultimasC as string[]).sort()[0] : null,
    saldo_partida: sumaOnull(partesV.map((v) => v.saldo_partida)),
    lineas: lsC,
    decenas: resC,
  };

  avisos.push(...avisosSaldo(vistas, cuentas, decenas, config));
  fuera.categorias_no_reconocidas = [...noReconocidas].sort();
  // H7-VENC-2: por decena (y, en la misma, IMPORTE, FECHA, NEGATIVO).
  const ordenTipo = ['IMPORTE', 'FECHA', 'NEGATIVO'];
  facturas.avisos.sort((a, b) => a.decena.localeCompare(b.decena) || ordenTipo.indexOf(a.tipo) - ordenTipo.indexOf(b.tipo) || a.concepto.localeCompare(b.concepto, 'es'));
  return {
    hoy, decenas, vistas, avisos, importacion: imp.estado, fuera,
    categorias_media: [...categoriasMedia].sort(),
    equivalencias: {
      filas: Object.fromEntries(cuentas.map((c) => [c, validas.filter((f) => f.cuenta === c && f.alias !== null).length])),
      ambiguas: cuentas.reduce((a, c) => a + (equivalenciasDe.get(c)?.ambiguas ?? 0), 0),
      sin_coincidencia: cuentas.reduce((a, c) => a + (equivalenciasDe.get(c)?.sin_coincidencia ?? 0), 0),
      cuenta_distinta: cuentas.reduce((a, c) => a + (equivalenciasDe.get(c)?.cuenta_distinta ?? 0), 0),
    },
    bajas: { aplicados: bajasAplicadas, sin_coincidencia: bajasSinCoincidencia, ambiguos: bajasAmbiguas },
    sin_prevision: {
      aplicados: sinPrev.aplicados, sin_coincidencia: sinPrev.sin_coincidencia, ambiguos: sinPrev.ambiguos,
      eur_mes_evitado: sinPrev.meses === 0 ? 0 : Math.round(sinPrev.evitado_c / 100 / sinPrev.meses),
    },
    reclasificaciones: {
      aplicadas: Object.fromEntries(cuentas.map((c) => [c, reclasDe.get(c)?.aplicadas ?? 0])),
      filas: Object.fromEntries(cuentas.map((c) => [c, filasReclasificadas[c] ?? 0])),
      sin_coincidencia: cuentas.reduce((a, c) => a + (reclasDe.get(c)?.sin_coincidencia ?? 0), 0),
      ambiguas: cuentas.reduce((a, c) => a + (reclasDe.get(c)?.ambiguas ?? 0), 0),
    },
    siempre_visibles: siempreVisibles,
    prevision: resumenPrevision,
    facturas,
  };
}

/**
 * Avisos de saldo (solo decenas previstas, saldo mínimo de la configuración):
 *   naranja: una cuenta queda por debajo y la otra la cubre (el consolidado no baja del mínimo). Episodio = decenas
 *            seguidas; importe = el mayor cubierto; devolución = primera decena posterior en que la cuenta recupera.
 *   rojo:    el consolidado queda por debajo; importe = lo que falta (el mayor del episodio).
 */
function avisosSaldo(vistas: Record<VistaCuenta, ResultadoVista>, cuentas: readonly CuentaCashflow[], decenas: readonly string[], config: ConfigCashflow): AvisoCashflow[] {
  const min = config.saldo_minimo;
  const base = { cubre: null, devolucion: null };
  const out: AvisoCashflow[] = [];
  const episodios = (marcas: { decena: string; importe: number; incompleto: boolean }[]) => {
    const eps: { decena: string; importe: number; incompleto: boolean }[][] = [];
    for (const m of marcas) {
      const ult = eps[eps.length - 1];
      if (ult && siguienteDecena(ult[ult.length - 1].decena) === m.decena) ult.push(m); else eps.push([m]);
    }
    return eps;
  };
  const C = vistas.CONSOLIDADO;
  // H7-REAL-7: solo dentro del horizonte mostrado, el mismo que el indicador: los 12 meses previstos tras la última
  // decena real (antes salían avisos hasta el final de los datos del Excel).
  const finHorizonte = C.ultima_real === null ? null : moverDecena(C.ultima_real, 3 * MESES_INDICADOR);
  const enHorizonte = (d: string) => finHorizonte !== null && d <= finHorizonte;
  const previstas = decenas.filter((d) => !C.decenas[d].real && C.decenas[d].saldo !== null && enHorizonte(d));
  const rojas = previstas.filter((d) => (C.decenas[d].saldo as number) < min);
  for (const ep of episodios(rojas.map((d) => ({ decena: d, importe: eur(cent(min) - cent(C.decenas[d].saldo as number)), incompleto: C.decenas[d].incompleto })))) {
    const mayor = Math.max(...ep.map((x) => x.importe));
    out.push({
      ...base, tipo: 'rojo', codigo: 'CONSOLIDADO_NEGATIVO', decena: ep[0].decena, hasta: ep[ep.length - 1].decena, cuenta: null, importe: mayor,
      decenas: ep.map(({ decena, importe }) => ({ decena, importe })), incompleto: ep.some((x) => x.incompleto),
      texto: 'El saldo consolidado queda en negativo.',
    });
  }
  if (cuentas.length < 2) return out;
  for (const a of cuentas) {
    const b = cuentas.find((x) => x !== a)!;
    const A = vistas[a];
    const marcas = previstas
      .filter((d) => A.decenas[d].saldo !== null && (A.decenas[d].saldo as number) < min && !rojas.includes(d))
      .map((d) => ({ decena: d, importe: eur(cent(min) - cent(A.decenas[d].saldo as number)), incompleto: A.decenas[d].incompleto }));
    for (const ep of episodios(marcas)) {
      const fin = ep[ep.length - 1].decena;
      const devolucion = decenas.find((d) => d > fin && enHorizonte(d) && A.decenas[d].saldo !== null && (A.decenas[d].saldo as number) >= min) ?? null;
      const mayor = Math.max(...ep.map((x) => x.importe));
      out.push({
        tipo: 'naranja', codigo: 'CUENTA_CUBIERTA', decena: ep[0].decena, hasta: fin, cuenta: a, cubre: b, importe: mayor, devolucion,
        decenas: ep.map(({ decena, importe }) => ({ decena, importe })), incompleto: ep.some((x) => x.incompleto),
        texto: `${a} queda en negativo y ${b} la cubre.`,
      });
    }
  }
  return out.sort((x, y) => (x.decena ?? '').localeCompare(y.decena ?? ''));
}

// ---------------------------------------------------------------------------
// Vistas: columnas (decenas o meses) y agregados por columna
// ---------------------------------------------------------------------------

export type Escala = 'decenas' | 'mes';
export interface Columna {
  clave: string;
  escala: Escala;
  desde: string;
  hasta: string;
  decenas: string[];
  /** Contiene hoy. */
  actual: boolean;
}
/**
 * Decenas: las 3 pasadas y las 9 próximas (con la actual). Mes: los 3 pasados y los 9 próximos (con el actual).
 * H7-REAL-11: con `ultimaReal` (la última decena real del consolidado), hasta el final del horizonte de previsión: 12
 * meses tras ella (Decenas: hasta esa decena; Mes: hasta su mes), si llega más lejos que lo anterior.
 */
export function columnasVista(hoy: string, escala: Escala, config: ConfigCashflow = CONFIG_CASHFLOW, ultimaReal: string | null = null): Columna[] {
  const fin = ultimaReal === null ? null : moverDecena(ultimaReal, 3 * MESES_INDICADOR);
  if (escala === 'decenas') {
    const actual = decenaDe(hoy);
    const hasta = [moverDecena(actual, config.decenas_proximas - 1), fin ?? ''].sort().reverse()[0];
    return rangoDecenas(moverDecena(actual, -config.decenas_pasadas), hasta)
      .map((d) => ({ clave: d, escala, desde: d, hasta: finDecena(d), decenas: [d], actual: d === actual }));
  }
  const out: Columna[] = [];
  const ultimoMes = [sumarMeses(hoy.slice(0, 7), config.meses_proximos - 1), fin?.slice(0, 7) ?? ''].sort().reverse()[0];
  for (let i = -config.meses_pasados; sumarMeses(hoy.slice(0, 7), i) <= ultimoMes; i++) {
    const ym = sumarMeses(hoy.slice(0, 7), i);
    out.push({ clave: ym, escala, desde: `${ym}-01`, hasta: finDeMes(ym), decenas: decenasDelMes(ym), actual: i === 0 });
  }
  return out;
}

export type TipoColumna = 'real' | 'previsto' | 'mixto';
export interface CeldaColumna {
  importe: Importe;
  tipo: TipoColumna;
  fuentes: FuenteCelda[];
  diferencia: boolean;
  desconocidos: number;
  /** Cifra a la vista que no entra en el saldo (la otra opción de «Media / Excel»). */
  sin_usar: Importe;
  celdas: Celda[];
}
function tipoDe(reales: boolean[]): TipoColumna {
  return reales.every((x) => x) ? 'real' : reales.some((x) => x) ? 'mixto' : 'previsto';
}
export function tipoColumna(v: Pick<ResultadoVista, 'decenas'>, col: Columna): TipoColumna {
  return tipoDe(col.decenas.map((d) => v.decenas[d]?.real ?? false));
}
/** Celda de una línea en una columna (null = sin movimientos). */
export function celdaColumna(l: Linea, col: Columna, v: Pick<ResultadoVista, 'decenas'>): CeldaColumna | null {
  const cs = col.decenas.map((d) => l.celdas[d]).filter((c): c is Celda => c !== undefined);
  if (cs.length === 0) return null;
  const usadas = cs.filter((c) => c.en_saldo);
  const s = sumar(usadas.map((c) => c.importe));
  return {
    importe: s.suma, tipo: tipoColumna(v, col), fuentes: [...new Set(cs.map((c) => c.fuente))],
    diferencia: cs.some((c) => c.diferencia), desconocidos: usadas.reduce((a, c) => a + c.desconocidos, 0),
    sin_usar: sumaOnull(cs.filter((c) => !c.en_saldo).map((c) => c.importe).filter((x) => x !== null)), celdas: cs,
  };
}
/** Total de una categoría en una columna. */
export function totalCategoria(ls: readonly Linea[], col: Columna, v: Pick<ResultadoVista, 'decenas'>): CeldaColumna | null {
  const cs = ls.map((l) => celdaColumna(l, col, v)).filter((c): c is CeldaColumna => c !== null);
  if (cs.length === 0) return null;
  return {
    importe: sumaOnull(cs.map((c) => c.importe).filter((x) => x !== null)), tipo: tipoColumna(v, col),
    fuentes: [...new Set(cs.flatMap((c) => c.fuentes))], diferencia: cs.some((c) => c.diferencia),
    desconocidos: cs.reduce((a, c) => a + c.desconocidos, 0),
    sin_usar: sumaOnull(cs.map((c) => c.sin_usar).filter((x) => x !== null)), celdas: cs.flatMap((c) => c.celdas),
  };
}
export type CampoResumen = 'entradas' | 'salidas' | 'farmacia' | 'no_relacionadas' | 'traspasos' | 'traspasos_externos' | 'neto';
export function resumenColumna(v: ResultadoVista, col: Columna, campo: CampoResumen): Importe {
  return sumaOnull(col.decenas.map((d) => v.decenas[d]?.[campo] ?? null).filter((x) => x !== null));
}
/** Saldo al cierre de la columna (el de su última decena). */
export function saldoColumna(v: ResultadoVista, col: Columna): {
  saldo: Importe; incompleto: boolean; bancos: Importe; formulas: Importe; diferencia_banco: Importe; no_cuadra: boolean;
} {
  const r = v.decenas[col.decenas[col.decenas.length - 1]];
  return {
    saldo: r?.saldo ?? null, incompleto: r?.incompleto ?? false, bancos: r?.saldo_bancos ?? null, formulas: r?.saldo_formulas ?? null,
    // E7 al cierre de la columna; el cuadre, en cualquiera de sus decenas.
    diferencia_banco: r?.diferencia_banco ?? null, no_cuadra: col.decenas.some((d) => v.decenas[d]?.cuadra === false),
  };
}
/** Avisos de saldo que tocan una columna. */
export function avisosColumna(avisos: readonly AvisoCashflow[], col: Columna): AvisoCashflow[] {
  return avisos.filter((a) => a.tipo !== 'gris' && a.decenas.some((x) => col.decenas.includes(x.decena)));
}
/**
 * H7-REAL-2: decenas de las columnas visibles cuyos traspasos no se compensan en el consolidado (traspasos a la SL,
 * fondos…). No es un aviso: solo una línea plegada en la tabla del consolidado.
 */
export function traspasosNoCompensados(v: ResultadoVista, cols: readonly Columna[]): { decena: string; importe: number }[] {
  return cols.flatMap((c) => c.decenas).flatMap((d) => {
    const t = v.decenas[d]?.traspasos ?? null;
    return t !== null && cent(t) !== 0 ? [{ decena: d, importe: t }] : [];
  });
}
/** Variación media mensual del saldo entre dos decenas (cierre de cada una). */
export interface TramoVariacion {
  desde: string;
  hasta: string;
  meses: number;
  saldo_desde: number;
  saldo_hasta: number;
  /** (saldo_hasta − saldo_desde) ÷ meses. */
  por_mes: number;
}
/** Meses del indicador de control (12: los últimos reales y los primeros previstos). */
export const MESES_INDICADOR = 12;
/**
 * H7-REAL-4: indicador de control de la previsión: variación media mensual REAL del saldo en los últimos 12 meses (o
 * desde la primera decena real con saldo, si hay menos) frente a la PREVISTA en los 12 siguientes (o hasta el final del
 * horizonte). Si la prevista se aleja mucho de la real, la previsión merece revisión. null = sin saldos para calcularla.
 */
export function variacionMensual(v: ResultadoVista, decenas: readonly string[]): { real: TramoVariacion | null; prevista: TramoVariacion | null } {
  const L = v.ultima_real;
  const s = (d: string) => v.decenas[d]?.saldo ?? null;
  if (L === null || s(L) === null) return { real: null, prevista: null };
  const tramo = (desde: string, hasta: string): TramoVariacion | null => {
    const n = rangoDecenas(desde, hasta).length - 1;
    const a = s(desde);
    const b = s(hasta);
    if (n <= 0 || a === null || b === null) return null;
    const meses = n / 3;
    return { desde, hasta, meses: Math.round(meses * 100) / 100, saldo_desde: a, saldo_hasta: b, por_mes: eur(Math.round((cent(b) - cent(a)) / meses)) };
  };
  const inicioReal = decenas.find((d) => d >= moverDecena(L, -3 * MESES_INDICADOR) && d <= L && v.decenas[d]?.real && s(d) !== null);
  const objetivo = moverDecena(L, 3 * MESES_INDICADOR);
  const finPrevisto = [...decenas].reverse().find((d) => d > L && d <= objetivo && s(d) !== null);
  return {
    real: inicioReal === undefined ? null : tramo(inicioReal, L),
    prevista: finPrevisto === undefined ? null : tramo(L, finPrevisto),
  };
}
/** H7-REAL-10: tramo del indicador operativo: Σ del cash flow generado farmacia y su media mensual. */
export interface TramoOperativo {
  desde: string;
  hasta: string;
  meses: number;
  /** Σ de «Cash flow generado farmacia» de las decenas del tramo (sin «no relacionadas» ni traspasos). */
  total: number;
  por_mes: number;
}
/**
 * H7-REAL-10 (decisión de Pío, 26/11/2026): «Operativo (solo farmacia)»: lo que genera la farmacia sola, sin los
 * movimientos ajenos (no relacionadas, traspasos internos y externos). Mismos tramos que variacionMensual: real (12
 * meses hasta la última decena real) y previsto (12 siguientes): Σ farmacia de las decenas (desde, hasta] ÷ meses.
 */
export function variacionOperativa(v: ResultadoVista, decenas: readonly string[]): { real: TramoOperativo | null; prevista: TramoOperativo | null } {
  const x = variacionMensual(v, decenas);
  const tramo = (t: TramoVariacion | null): TramoOperativo | null => {
    if (t === null) return null;
    const n = rangoDecenas(t.desde, t.hasta).length - 1;
    const total = rangoDecenas(t.desde, t.hasta).slice(1).reduce((a, d) => a + cent(v.decenas[d]?.farmacia ?? 0), 0);
    return { desde: t.desde, hasta: t.hasta, meses: t.meses, total: eur(total), por_mes: eur(Math.round(total / (n / 3))) };
  };
  return { real: tramo(x.real), prevista: tramo(x.prevista) };
}
/** Agrupa las líneas por categoría (en el orden de las líneas). */
export function porCategoria(ls: readonly Linea[]): { categoria: string; sentido: SentidoMovimiento; clase: ClaseMovimiento; lineas: Linea[] }[] {
  const out: { categoria: string; sentido: SentidoMovimiento; clase: ClaseMovimiento; lineas: Linea[] }[] = [];
  for (const l of ls) {
    // Por categoría y clase: una categoría de traspasos puede tener conceptos internos y externos (H7-REAL-4).
    const g = out.find((x) => x.categoria === l.categoria && x.clase === l.clase);
    if (g) g.lineas.push(l); else out.push({ categoria: l.categoria, sentido: l.sentido, clase: l.clase, lineas: [l] });
  }
  return out;
}
