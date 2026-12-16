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

/** Formato de CIF, NIF o NIE (el CHECK de la migración 51). */
export const PATRON_CIF_FILA = /^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$/;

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
