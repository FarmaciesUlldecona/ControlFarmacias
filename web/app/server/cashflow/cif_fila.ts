/**
 * H7-LAB-1 (decisión 5 de Pío, 14/12/2026): fila del Cashflow por CIF. Tabla cf_cashflow_cif_fila de la migración 51
 * (preparada, no aplicada): el vencimiento de una factura con CIF va a la fila (categoría y concepto exactos del Excel)
 * de su cuenta, con su regla y su ciclo de facturación.
 *   MANDA_FACTURA: la lógica de H7-VENC-3 (decena parcial o cerrada; cerrada → manda la factura, con aviso si difiere).
 *   GANA_MAYOR:    el mayor en valor absoluto entre la suma de los vencimientos de la fila (varios CIF suman juntos) y la
 *                  estimación (el apunte o el Excel de la decena; si no hay, la media). Sus abonos no suman ni restan:
 *                  bloque gris «Abonos pendientes de aplicar».
 * Vencimiento con CIF sin fila: no suma (bloque gris «Facturas sin fila del cashflow»). Sin CIF: la regla vigente
 * (nombre comercial). Tabla ausente, lectura fallida, filas no válidas o ninguna vigente: la regla vigente de hoy (lista
 * blanca CONCEPTOS_CON_CIF en código y red de seguridad) con aviso gris; nunca se dejan vencimientos fuera por ello.
 *
 * Módulo puro (sin dependencias del servidor): lo usan el motor (también en el front), la lectura REAL y las pruebas.
 */

export type ReglaCifFila = 'MANDA_FACTURA' | 'GANA_MAYOR';
export type CicloCifFila = 'decena' | 'quincena' | 'mes';
export const REGLAS_CIF_FILA: readonly ReglaCifFila[] = ['MANDA_FACTURA', 'GANA_MAYOR'];
export const CICLOS_CIF_FILA: readonly CicloCifFila[] = ['decena', 'quincena', 'mes'];

/** Fila de cf_cashflow_cif_fila (las columnas que lee la web). */
export interface FilaCifCashflow {
  cif: string;
  cuenta: string;
  categoria: string;
  concepto: string;
  regla: ReglaCifFila;
  ciclo: CicloCifFila;
  cita: string;
  vigente: boolean;
}
export type MotivoCifFilaNoDisponible = 'TABLA_AUSENTE' | 'ERROR_LECTURA' | 'FILAS_NO_VALIDAS' | 'SIN_FILAS';
export type AsignacionCifFila =
  | { disponible: true; filas: FilaCifCashflow[] }
  | { disponible: false; motivo: MotivoCifFilaNoDisponible };

export const TEXTO_CIF_FILA_NO_DISPONIBLE = 'asignación CIF → fila no disponible';
const TEXTO_MOTIVO: Record<MotivoCifFilaNoDisponible, string> = {
  TABLA_AUSENTE: 'la tabla aún no existe',
  ERROR_LECTURA: 'no se ha podido leer',
  FILAS_NO_VALIDAS: 'tiene filas no válidas',
  SIN_FILAS: 'sin filas vigentes',
};
/** Texto del aviso gris: la asignación no se usa y sigue la regla vigente. */
export function textoCifFilaNoDisponible(motivo: MotivoCifFilaNoDisponible): string {
  return `Cashflow: ${TEXTO_CIF_FILA_NO_DISPONIBLE} (${TEXTO_MOTIVO[motivo]}); los vencimientos siguen la regla vigente (lista blanca y nombre comercial).`;
}
export const TEXTO_SIN_FILA = 'Facturas sin fila del cashflow';
export const TEXTO_ABONOS_PENDIENTES = 'Abonos pendientes de aplicar';
/** H7-LAB-1b: notas de los bloques grises y motivo de los ambiguos en «Fuera de la previsión». */
export const NOTA_SIN_FILA = 'Su CIF no tiene fila vigente en la asignación CIF → fila. Estos importes NO suman en la previsión.';
export const NOTA_ABONOS_PENDIENTES = 'Abonos de proveedores con regla «gana el mayor»: ni suman ni restan hasta aplicarlos.';
export const MOTIVO_AMBIGUO = 'el nombre coincide con varias filas';
/** H7-LAB-1b (2.ª parte): bloque propio de los ambiguos y avisos de cabecera (uno por caso, con importe). */
export const TEXTO_AMBIGUOS = 'Vencimientos ambiguos';
export const NOTA_AMBIGUOS = 'Su nombre comercial coincide con varias filas del Excel. Estos importes NO suman en la previsión.';
export const MOTIVO_SIN_FILA = 'su CIF no tiene fila';
/** «N vencimientos (X) no suman: motivo», en singular con N = 1. `importe`: ya formateado (o «importe pendiente»). */
export function textoAvisoExclusion(n: number, importe: string, motivo: string): string {
  return `${n} ${n === 1 ? 'vencimiento' : 'vencimientos'} (${importe}) no ${n === 1 ? 'suma' : 'suman'}: ${motivo}`;
}

/**
 * H7-LAB-1b: total de una lista de vencimientos que no suman (bloques grises y check:real). neto = cargos − abonos, en
 * euros (2 decimales), de los de importe y sentido conocidos; null si no hay ninguno (nunca 0). Importe null o sentido
 * no documentado: no entran en el neto y se cuentan en `desconocidos`.
 */
export interface TotalVencimientos { neto: number | null; conocidos: number; desconocidos: number }
export function totalVencimientos(vs: readonly { importe: number | null; sentido: string }[]): TotalVencimientos {
  let c = 0;
  let conocidos = 0;
  for (const v of vs) {
    if (v.importe === null || (v.sentido !== 'CARGO' && v.sentido !== 'ABONO')) continue;
    const x = Math.abs(Math.round(v.importe * 100));
    c += v.sentido === 'ABONO' ? -x : Math.round(v.importe * 100);
    conocidos += 1;
  }
  return { neto: conocidos === 0 ? null : c / 100, conocidos, desconocidos: vs.length - conocidos };
}

/** Formato de CIF, NIF o NIE (el CHECK de la migración 51). */
export const PATRON_CIF_FILA = /^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$/;

/**
 * H7-LAB-1b (chat de facturas, 17/12/2026): NIF, NIE o CIF español válido, con formato Y dígito de control.
 *  - DNI (8 cifras + letra) y K/L/M (letra + 7 cifras + letra): letra = TRWAGMYFPDXBNJZSQVHLCKE[número mod 23].
 *  - NIE (X/Y/Z + 7 cifras + letra): X→0, Y→1, Z→2 y la regla del DNI.
 *  - CIF (letra de entidad + 7 cifras + control): suma de las cifras pares + suma de las cifras de 2× las impares;
 *    control = (10 − suma mod 10) mod 10, como cifra o como letra JABCDEFGHI[control]. A, B, E y H: solo cifra;
 *    K, P, Q, S, N y W: solo letra; el resto, cualquiera de las dos.
 */
const LETRAS_DNI = 'TRWAGMYFPDXBNJZSQVHLCKE';
export function nifEspanolValido(c: string): boolean {
  if (/^[0-9]{8}[A-Z]$/.test(c)) return LETRAS_DNI[Number(c.slice(0, 8)) % 23] === c[8];
  if (/^[XYZ][0-9]{7}[A-Z]$/.test(c)) return LETRAS_DNI[Number('XYZ'.indexOf(c[0]) + c.slice(1, 8)) % 23] === c[8];
  if (/^[KLM][0-9]{7}[A-Z]$/.test(c)) return LETRAS_DNI[Number(c.slice(1, 8)) % 23] === c[8];
  const m = /^([ABCDEFGHJNPQRSUVW])([0-9]{7})([0-9A-J])$/.exec(c);
  if (m === null) return false;
  const d = [...m[2]].map(Number);
  let suma = 0;
  d.forEach((x, i) => { suma += i % 2 === 1 ? x : Math.floor((2 * x) / 10) + ((2 * x) % 10); });
  const control = (10 - (suma % 10)) % 10;
  const comoCifra = m[3] === String(control);
  const comoLetra = m[3] === 'JABCDEFGHI'[control];
  if ('ABEH'.includes(m[1])) return comoCifra;
  if ('KPQSNW'.includes(m[1])) return comoLetra;
  return comoCifra || comoLetra;
}

/**
 * H7-LAB-1b (chat de facturas, 17/12/2026): CIF comparable, la ÚNICA normalización para comparar CIF en la web
 * (enlace vencimiento → fila de cf_cashflow_cif_fila, nombre comercial por CIF y, por el motor, check:real):
 *  1. mayúsculas y sin separadores (espacios, guiones, puntos y cualquier otro carácter que no sea A-Z o 0-9);
 *  2. sin el prefijo de país «ES» SOLO si lo que queda es un NIF/NIE/CIF español válido (nifEspanolValido); si no, el
 *     valor queda tal cual. «ESA61674347» → «A61674347»; «ES A-61674347» → «A61674347»; «ESX» → «ESX».
 * Vacío → null.
 */
export function normalizarCifComparable(v: string | null | undefined): string | null {
  if (v === null || v === undefined) return null;
  const t = v.toUpperCase().replace(/[^A-Z0-9]/g, '');
  if (t === '') return null;
  return t.startsWith('ES') && nifEspanolValido(t.slice(2)) ? t.slice(2) : t;
}

/**
 * H7-LAB-1c: CIF que la web guarda (proveedores_forma_pago.cif y cf_cashflow_conceptos.proveedor_cif): el normalizado
 * (normalizarCifComparable) que cumple el formato del CHECK de la migración 54, el mismo que la 51 (PATRON_CIF_FILA).
 * Solo formato, como la BD. Es el de la forma de pago por proveedor: ese CIF no se teclea, sale de las facturas y
 * tiene que existir (404 si no), y exigir el control impediría configurar un proveedor con el CIF extraído mal.
 * No cumple → null.
 */
export function cifParaGuardar(v: string | null | undefined): string | null {
  const c = normalizarCifComparable(v);
  return c !== null && PATRON_CIF_FILA.test(c) ? c : null;
}
/**
 * CIF tecleado a mano (proveedor de un concepto nuevo de Cashflow): cifParaGuardar y, además, el dígito o la letra de
 * control (nifEspanolValido; pendiente de Pío del 18/12). La BD lo aceptaría, pero no puede existir. No cumple → null.
 */
export function cifEscritoParaGuardar(v: string | null | undefined): string | null {
  const c = cifParaGuardar(v);
  return c !== null && nifEspanolValido(c) ? c : null;
}
/** H7-LAB-1c: mensaje llano de un CIF que no cumple cifParaGuardar. */
export const MENSAJE_CIF_NO_VALIDO = 'CIF no válido: escribe un NIF, CIF o NIE español con su letra o dígito de control '
  + '(por ejemplo B12345674). Se admiten espacios, guiones, puntos y el prefijo ES; se guarda sin ellos.';
/** H7-LAB-1c: texto en pantalla de cómo se guardará el CIF escrito (null si no hay nada que avisar). */
export function textoCifNormalizado(v: string): string | null {
  if (v.trim() === '') return null;
  const c = cifEscritoParaGuardar(v);
  return c === null || c === v.trim() ? null : `Se guardará como ${c}`;
}

/** Lectura con cf_lectura: solo las vigentes (la baja = vigente false). */
export const SQL_CIF_FILA = 'select cif, cuenta, categoria, concepto, regla, ciclo, cita, vigente '
  + 'from public.cf_cashflow_cif_fila where vigente order by cuenta, cif';
export const OBJETO_CIF_FILA = 'cf_cashflow_cif_fila';

const esTexto = (x: unknown, max: number): x is string => typeof x === 'string' && x.trim().length > 0 && x.length <= max;

/** Filas leídas → asignación. Falla cerrado: una fila no válida o un (cif, cuenta) repetido → no disponible. */
export function asignacionDesdeFilas(filas: readonly Record<string, unknown>[]): AsignacionCifFila {
  const out: FilaCifCashflow[] = [];
  const vistos = new Set<string>();
  for (const f of filas) {
    const { cif, cuenta, categoria, concepto, regla, ciclo, cita, vigente } = f;
    if (typeof cif !== 'string' || !PATRON_CIF_FILA.test(cif) || (cuenta !== 'PIO' && cuenta !== 'RITA')
      || !esTexto(categoria, 255) || !/^R[ES] /.test(categoria) || !esTexto(concepto, 255)
      || !(REGLAS_CIF_FILA as readonly unknown[]).includes(regla) || !(CICLOS_CIF_FILA as readonly unknown[]).includes(ciclo)
      || !esTexto(cita, 500) || typeof vigente !== 'boolean') {
      return { disponible: false, motivo: 'FILAS_NO_VALIDAS' };
    }
    if (!vigente) continue;
    const k = `${cif}\u0000${cuenta}`;
    if (vistos.has(k)) return { disponible: false, motivo: 'FILAS_NO_VALIDAS' };
    vistos.add(k);
    out.push({ cif, cuenta, categoria, concepto, regla: regla as ReglaCifFila, ciclo: ciclo as CicloCifFila, cita, vigente });
  }
  return out.length === 0 ? { disponible: false, motivo: 'SIN_FILAS' } : { disponible: true, filas: out };
}

/**
 * Lectura REAL dentro de la foto READ ONLY del cashflow, con un SAVEPOINT: si la tabla no existe (42P01) o la lectura
 * falla, se vuelve al savepoint (la foto sigue válida para lo demás) y la asignación queda no disponible.
 */
export async function leerAsignacionCifFila(consultar: (sql: string, params: unknown[]) => Promise<Record<string, unknown>[]>): Promise<AsignacionCifFila> {
  await consultar('savepoint cf_cif_fila', []);
  try {
    const filas = await consultar(SQL_CIF_FILA, []);
    await consultar('release savepoint cf_cif_fila', []);
    return asignacionDesdeFilas(filas);
  } catch (e) {
    await consultar('rollback to savepoint cf_cif_fila', []);
    const codigo = typeof e === 'object' && e !== null && 'code' in e ? (e as { code: unknown }).code : null;
    return { disponible: false, motivo: codigo === '42P01' ? 'TABLA_AUSENTE' : 'ERROR_LECTURA' };
  }
}

/**
 * FIXTURES: tabla de prueba, con las reglas de la lista de Pío del 16/12 (migración 51) sobre las filas del Excel de los
 * fixtures: ALLIANCE (A50004324, MANDA_FACTURA, decena) y HEFAME (F30004444, GANA_MAYOR, decena; en los fixtures su fila
 * es «RS Proveedores», en el Excel real «RS Pago mayorista»). Los demás CIF de los fixtures (COFARES A00000001,
 * Interhogar B30462451…) no tienen fila: sus vencimientos futuros van a «Facturas sin fila del cashflow» (no suman). La
 * prueba e2e h7_lab1 añade en el navegador DERMOFARM (dos filas del Excel unidas, un CIF) y una fila compartida.
 */
export const CITA_FIXTURES_CIF_FILA = 'FIXTURES: tabla de prueba (H7-LAB-1)';
export const CIF_FILA_FIXTURES: readonly FilaCifCashflow[] = [
  { cif: 'A50004324', cuenta: 'PIO', categoria: 'RS Pago mayorista', concepto: 'ALLIANCE', regla: 'MANDA_FACTURA', ciclo: 'decena', cita: CITA_FIXTURES_CIF_FILA, vigente: true },
  { cif: 'F30004444', cuenta: 'PIO', categoria: 'RS Proveedores', concepto: 'HEFAME', regla: 'GANA_MAYOR', ciclo: 'decena', cita: CITA_FIXTURES_CIF_FILA, vigente: true },
];

/** Ciclo de la tabla → ciclo del motor (H7-VENC-3). */
export function cicloMotor(c: CicloCifFila): 'DECENA' | 'QUINCENA' | 'MES' {
  return c === 'decena' ? 'DECENA' : c === 'quincena' ? 'QUINCENA' : 'MES';
}
