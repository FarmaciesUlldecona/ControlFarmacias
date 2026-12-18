/**
 * H7-UI-1: resumen de los avisos de saldo plegados («Falta saldo» y «Cuenta cubierta»). Solo presentación: toma las
 * cifras tal como las da el motor (server/cashflow/cashflow.ts, avisosSaldo) y no recalcula nada.
 *   rojo:    tramos = episodios; peor = el mayor importe que falta de todos y la decena en que se da.
 *   naranja: tramos = episodios; mayor = el mayor importe cubierto de todos y la decena en que se da.
 * Empate: la decena más temprana (los avisos llegan ordenados por decena).
 */
import type { AvisoCashflow } from '../server/cashflow/cashflow.ts';

export type TipoAvisoSaldo = 'rojo' | 'naranja';
export interface ResumenAvisosSaldo { tramos: number; importe: number | null; decena: string | null }

export function resumenAvisosSaldo(avisos: readonly AvisoCashflow[], tipo: TipoAvisoSaldo): ResumenAvisosSaldo | null {
  const xs = avisos.filter((a) => a.tipo === tipo);
  if (xs.length === 0) return null;
  let importe: number | null = null;
  let decena: string | null = null;
  for (const a of xs) {
    // Por decena si el motor da el detalle; si no, el importe del episodio en su primera decena.
    const puntos = a.decenas.length > 0 ? a.decenas : a.importe === null ? [] : [{ decena: a.decena ?? '', importe: a.importe }];
    for (const p of puntos) {
      if (importe === null || p.importe > importe) { importe = p.importe; decena = p.decena || null; }
    }
  }
  return { tramos: xs.length, importe, decena };
}

/** Plegado o desplegado, recordado en este navegador. Si no se puede leer o escribir: plegado. */
export const CLAVE_PLEGADO = 'cf.cashflow.avisos_saldo.abiertos.v1';
export type EstadoPlegado = Record<TipoAvisoSaldo, boolean>;
export const PLEGADO: EstadoPlegado = { rojo: false, naranja: false };

export function leerPlegado(): EstadoPlegado {
  try {
    const crudo = globalThis.localStorage?.getItem(CLAVE_PLEGADO);
    if (!crudo) return { ...PLEGADO };
    const v = JSON.parse(crudo) as Partial<Record<string, unknown>>;
    return { rojo: v.rojo === true, naranja: v.naranja === true };
  } catch {
    return { ...PLEGADO };
  }
}

export function guardarPlegado(e: EstadoPlegado): void {
  try {
    globalThis.localStorage?.setItem(CLAVE_PLEGADO, JSON.stringify(e));
  } catch {
    // Sin almacenamiento: se queda plegado la próxima vez.
  }
}
