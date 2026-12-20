/**
 * H7-NAV-1 (Pío, 18/12/2026): meses y decenas pasados, solo lectura. Hasta MESES_ATRAS_NAVEGACION meses antes del actual.
 *
 * Previsión de una columna pasada: RECONSTRUIDA (decisión de Pío, 18/12/2026). El Excel vigente ya trae lo real en las
 * decenas pasadas, no lo que preveía entonces: su previsión no está disponible. Lo demás se calcula hoy con las mismas
 * reglas del motor, como si la columna fuera futura:
 *   - corte = primera decena de la columna: los saldos de banco desde ella no cuentan (la última decena real pasa a ser
 *     la anterior al corte) y las filas del Excel desde ella se quitan (son lo real, no la previsión);
 *   - lo que queda: apuntes manuales de esas decenas, vencimientos con fecha en ellas y la estimación (media por posición
 *     o año anterior), calculada solo con lo real anterior al corte.
 * No cambia el cálculo principal: es otra llamada a calcularCashflow con otros datos de entrada; el resultado solo se usa
 * para mostrar la previsión junto a lo real.
 */
import {
  calcularCashflow, decenaDe, decenasDelMes, finDecena, moverDecena, sumarMeses, VISTAS_CUENTA, type Columna, type ResultadoCashflow,
  type ResultadoVista, type VistaCuenta,
} from './cashflow.ts';

export const MESES_ATRAS_NAVEGACION = 12;
/** Texto del Excel previsto en una columna pasada. */
export const TEXTO_EXCEL_NO_DISPONIBLE = 'Excel previsto: no disponible (el Excel importado ya trae lo real de esa decena)';
export const TEXTO_PREVISION_RECONSTRUIDA = 'Previsión reconstruida hoy con las reglas del motor: apuntes manuales, vencimientos y media o año anterior con lo real anterior a la columna';

export type Entrada = Parameters<typeof calcularCashflow>[0];

/**
 * Previsión reconstruida de un corte, recortada a lo que usa la tabla: por vista, sus líneas con solo las celdas de las
 * decenas del corte hasta fin de su mes (la columna de la decena y la del mes que empieza en ella) y esas decenas. Las
 * cifras son las del resultado entero (mismo objeto de celda); solo se quita lo que la tabla no mira.
 */
export type VistaPrevision = Pick<ResultadoVista, 'lineas' | 'decenas'>;
export interface PrevisionCorte { corte: string; vistas: Partial<Record<VistaCuenta, VistaPrevision>> }

/** Decenas que cubre la previsión de un corte: desde él hasta el final de su mes. */
export function decenasDeCorte(corte: string): string[] {
  return decenasDelMes(corte.slice(0, 7)).filter((d) => d >= corte);
}

/** Resultado entero → solo lo de las decenas del corte (ver PrevisionCorte). */
export function recortar(r: ResultadoCashflow, corte: string): PrevisionCorte {
  const ds = decenasDeCorte(corte);
  const vistas: PrevisionCorte['vistas'] = {};
  for (const x of VISTAS_CUENTA) {
    const v = r.vistas[x];
    if (v === undefined) continue;
    const lineas = v.lineas.flatMap((l) => {
      const celdas = Object.fromEntries(ds.filter((d) => l.celdas[d] !== undefined).map((d) => [d, l.celdas[d]]));
      return Object.keys(celdas).length === 0 ? [] : [{ ...l, celdas }];
    });
    vistas[x] = { lineas, decenas: Object.fromEntries(ds.filter((d) => v.decenas[d] !== undefined).map((d) => [d, v.decenas[d]])) };
  }
  return { corte, vistas };
}

/** Previsión reconstruida de un corte (una llamada entera al motor), ya recortada. */
export function previsionCorte(e: Entrada, corte: string): PrevisionCorte {
  return recortar(calcularCashflow(datosCorte(e, corte)), corte);
}

/** Cortes que necesitan las columnas dadas (pasadas en alguna vista), del más reciente al más antiguo, sin repetir. */
export function cortesPasados(r: ResultadoCashflow, cols: readonly Columna[]): string[] {
  const cs = new Set(cols.filter((c) => VISTAS_CUENTA.some((x) => columnaPasada(r, x, c))).map((c) => c.decenas[0]));
  return [...cs].sort().reverse();
}

/** Primera decena navegable hacia atrás: la 1.ª del mes de hace MESES_ATRAS_NAVEGACION meses. */
export function primeraDecenaNavegable(hoy: string): string {
  return `${sumarMeses(hoy.slice(0, 7), -MESES_ATRAS_NAVEGACION)}-01`;
}

/** Datos de entrada como si `corte` fuera la primera decena futura (solo para reconstruir la previsión). */
export function datosCorte<T extends Entrada>(e: T, corte: string): T {
  return {
    ...e,
    importes: e.importes.filter((f) => f.decena_inicio < corte),
    saldos: e.saldos.map((s) => (s.decena_inicio < corte ? s : { ...s, saldo_inicial: null, saldo_formulas: null, saldo_bancos: null })),
  };
}

/** Columna entera con saldo de banco (real) en la vista dada. */
export function columnaPasada(r: ResultadoCashflow, vista: keyof ResultadoCashflow['vistas'], col: Columna): boolean {
  const v = r.vistas[vista];
  return v !== undefined && col.decenas.every((d) => v.decenas[d]?.real === true);
}

export interface PrevisionPasada {
  /** Calcula (si hace falta) y devuelve la previsión reconstruida; null = la columna no es pasada en esa vista. */
  (vista: VistaCuenta, col: Columna): PrevisionCorte | null;
  /** La ya calculada, sin calcular; undefined = pasada pero aún sin calcular; null = no es pasada. */
  cacheada(vista: VistaCuenta, col: Columna): PrevisionCorte | null | undefined;
}

/**
 * Previsión reconstruida de las columnas pasadas: un cálculo por corte (primera decena de la columna), guardado en
 * memoria (una decena y el mes que empieza en ella comparten corte). Cada cálculo es una llamada entera al motor (en la
 * pantalla, en un hilo aparte: src/pasado.worker.ts).
 */
export function crearPrevisionPasada(e: Entrada, r: ResultadoCashflow): PrevisionPasada {
  const cache = new Map<string, PrevisionCorte>();
  const f = ((vista, col) => {
    if (!columnaPasada(r, vista, col)) return null;
    const corte = col.decenas[0];
    let x = cache.get(corte);
    if (x === undefined) {
      x = previsionCorte(e, corte);
      cache.set(corte, x);
    }
    return x;
  }) as PrevisionPasada;
  f.cacheada = (vista, col) => (columnaPasada(r, vista, col) ? cache.get(col.decenas[0]) : null);
  return f;
}

/** Columnas pasadas añadidas a la izquierda de las de siempre (hasta MESES_ATRAS_NAVEGACION meses), sin las anteriores a los datos. */
export function columnasConPasado(cols: readonly Columna[], hoy: string, primeraConDatos: string | null): Columna[] {
  if (cols.length === 0) return [...cols];
  const escala = cols[0].escala;
  const desde = [primeraDecenaNavegable(hoy), primeraConDatos ?? primeraDecenaNavegable(hoy)].sort().reverse()[0];
  const out: Columna[] = [];
  if (escala === 'decenas') {
    for (let d = decenaDe(desde); d < cols[0].clave; d = moverDecena(d, 1)) {
      out.push({ clave: d, escala, desde: d, hasta: finDecena(d), decenas: [d], actual: false });
    }
  } else {
    for (let ym = desde.slice(0, 7); ym < cols[0].clave; ym = sumarMeses(ym, 1)) {
      out.push({ clave: ym, escala, desde: `${ym}-01`, hasta: finDecena(`${ym}-21`), decenas: decenasDelMes(ym), actual: false });
    }
  }
  return [...out, ...cols];
}
