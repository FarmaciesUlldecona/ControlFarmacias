/**
 * H5-8: nombre comercial de proveedor (uso R9 de solo lectura, autorizado por Pío). Solo presenta: nunca cambia
 * grupos, CIF ni identidades. Sin inventar: cada equivalencia sale de src/ (fichero:línea); lo que no está aquí se
 * muestra con el literal del PDF.
 *
 * Nombre = valor de ProveedorLocal (src/facturas/motor_local/catalogo.py:6-22) con "_" → " ".
 *  1. Por CIF normalizado (normalizarCif), solo los CIF que el adaptador del proveedor exige o lee como suyos.
 *  2. Por el literal, solo con las equivalencias de identidad del motor (canonicalizarProveedor, conciliacion.py:34-51,
 *     124-141) y el literal fijo que escribe el adaptador COFARES (cofares.py:211, sin CIF).
 * Si CIF y literal dan nombres distintos: null (falla cerrado; se muestra el literal).
 * H8-5: excepción a «sale de src/»: HPLUS CONSUMO → HEFAME, con fuente «decisión de Pío, 22/11/2026».
 * H7-REAL-7: JNTL CONSUMER… / JHONSON & JHONSON → KENVUE, con fuente «decisión de Pío, 25/11/2026».
 * H7-LAB-1b: el CIF se compara con normalizarCifComparable (cif_fila.ts, módulo sin imports: no crea ciclos).
 */
import { normalizarCifComparable } from './cashflow/cif_fila.ts';

/**
 * Identidad del proveedor como la canonicaliza el motor (conciliacion.py:124-141): mayúsculas sin acentos, solo
 * A-Z/0-9, sin sufijos societarios; alias autorizados de Alliance (conciliacion.py:34-43) y de Hefame mercancía
 * (conciliacion.py:47-51). Sin imports (evita el ciclo contrato.ts ↔ detalle.ts); detalle.ts la reexporta.
 */
const ALIAS_ALLIANCE = ['SAFA', '1SAFA', 'ALLIANCE', 'ALLIANCEHEALTHCARE', 'ALLIANCEHEALTHCAREESPANA', 'CENCORA', '6PLATAFECO360AH'];
const ALIAS_HEFAME = ['3HEFAME', 'HEFAME', 'HDADFMCTCAMEDITSCL'];
export function canonicalizarProveedor(v: string | null): string | null {
  if (v === null) return null;
  const tokens = v.normalize('NFKD').replace(/\p{M}/gu, '').toUpperCase().match(/[A-Z0-9]+/g) ?? [];
  while (tokens.length && ['SA', 'SAU', 'SL', 'SLU', 'SRL'].includes(tokens[tokens.length - 1])) tokens.pop();
  for (const suf of [['S', 'A', 'U'], ['S', 'L', 'U'], ['S', 'A'], ['S', 'L']]) {
    if (tokens.slice(-suf.length).join(' ') === suf.join(' ')) { tokens.splice(-suf.length); break; }
  }
  const n = tokens.join('') || null;
  if (n !== null && ALIAS_ALLIANCE.includes(n)) return 'ALLIANCEHEALTHCARECENCORA';
  if (n !== null && ALIAS_HEFAME.includes(n)) return 'HEFAMEMERCANCIA';
  return n;
}

/**
 * CIF comparable: la normalización única de cashflow/cif_fila.ts (H7-LAB-1b, chat de facturas 17/12/2026): mayúsculas,
 * solo A-Z/0-9 y sin el prefijo «ES» si lo que queda es un NIF/NIE/CIF español válido; vacío → null.
 */
function cifComparable(v: string | null): string | null {
  return normalizarCifComparable(v);
}

export interface EquivalenciaComercial {
  nombre: string;
  fuente: string;
  /** H7-REAL-13: equivalencia por literal que en una factura solo aplica con este CIF (normalizado). */
  solo_con_cif?: string;
}

/** CIF normalizado → nombre comercial. */
export const COMERCIAL_POR_CIF: Readonly<Record<string, EquivalenciaComercial>> = {
  // grupos_funcionales.py:41-45 (NIF F30004444 + layout hefame-local → grupo HEFAME); hefame.py:91-97; catalogo.py:9
  F30004444: { nombre: 'HEFAME', fuente: 'src/facturas/grupos_funcionales.py:41' },
  // alliance.py:308 (identidad legal: "ALLIANCE HEALTHCARE" y A50004324) y :440-441 (NIF del proveedor); catalogo.py:7
  A50004324: { nombre: 'ALLIANCE', fuente: 'src/facturas/motor_local/adaptadores/alliance.py:308' },
  // fedefarma.py:37 (identidad legal: "FEDERACIO FARMACEUTICA" y F-08-173395); catalogo.py:11
  F08173395: { nombre: 'FEDEFARMA', fuente: 'src/facturas/motor_local/adaptadores/fedefarma.py:37' },
  // gold_pequenos.py:391-394, 414 (AdaptadorLogista: CIF visible ESA61674347); catalogo.py:14
  ESA61674347: { nombre: 'LOGISTA PHARMA', fuente: 'src/facturas/motor_local/adaptadores/gold_pequenos.py:414' },
  // gold_pequenos.py:335-338, 347 (AdaptadorEports: NIF etiquetado B55688410); catalogo.py:13
  B55688410: { nombre: 'EPORTS', fuente: 'src/facturas/motor_local/adaptadores/gold_pequenos.py:347' },
  // gold_pequenos.py:441-444, 449 (AdaptadorMoretti: NIF visible B01959782); catalogo.py:15
  B01959782: { nombre: 'MORETTI', fuente: 'src/facturas/motor_local/adaptadores/gold_pequenos.py:449' },
  // gold_pequenos.py:473-476, 486 (AdaptadorTotalcare: NIF B-66438722); catalogo.py:16
  B66438722: { nombre: 'TOTALCARE', fuente: 'src/facturas/motor_local/adaptadores/gold_pequenos.py:486' },
  // gold_pequenos.py:509-512, 520 (AdaptadorLoreal: NIF A28050359); catalogo.py:17
  A28050359: { nombre: 'LOREAL', fuente: 'src/facturas/motor_local/adaptadores/gold_pequenos.py:520' },
  // H7-REAL-13 (decisión de Pío, 14/12/2026): B30462451 es ARTICULOS DE CONSUMO INTERHOGAR (caso real: factura
  // 1132029554, con «HEFAME…» en el nombre del PDF). Sustituye a la presentación H8-5 de este CIF como HEFAME: la
  // presentación HPLUS = HEFAME solo aplica con CIF F30004444 (COMERCIAL_POR_LITERAL.HPLUSCONSUMO, solo_con_cif).
  B30462451: { nombre: 'ARTICULOS DE CONSUMO INTERHOGAR', fuente: 'decisión de Pío, 14/12/2026' },
};

/** Literal canonicalizado (canonicalizarProveedor) → nombre comercial. */
export const COMERCIAL_POR_LITERAL: Readonly<Record<string, EquivalenciaComercial>> = {
  // Alias autorizados de Alliance (conciliacion.py:34-43 → ALLIANCEHEALTHCARECENCORA, :137-138)
  ALLIANCEHEALTHCARECENCORA: { nombre: 'ALLIANCE', fuente: 'src/facturas/runtime_supabase/conciliacion.py:34' },
  // Alias autorizados de Hefame mercancía (conciliacion.py:47-51 → HEFAMEMERCANCIA, :139-140; incluye HDAD...)
  HEFAMEMERCANCIA: { nombre: 'HEFAME', fuente: 'src/facturas/runtime_supabase/conciliacion.py:47' },
  // Literal fijo del adaptador COFARES (cofares.py:211 "GRUPO COFARES", sin NIF; ProveedorLocal.COFARES, registro.py:53)
  GRUPOCOFARES: { nombre: 'COFARES', fuente: 'src/facturas/motor_local/adaptadores/cofares.py:211' },
  // H8-5: literal de HPLUS CONSUMO (sin sufijo societario; también en Farmatic) → HEFAME, decisión de Pío (22/11/2026).
  // No es un alias de identidad del motor (no entra en ALIAS_HEFAME ni en canonicalizarProveedor). H7-REAL-13 (decisión
  // de Pío, 14/12/2026): en una factura solo aplica con CIF F30004444; en Farmatic (sin CIF) sigue igual.
  HPLUSCONSUMO: { nombre: 'HEFAME', fuente: 'decisión de Pío, 22/11/2026', solo_con_cif: 'F30004444' },
  // H7-REAL-7: JNTL CONSUMER (ORALDI…) y JHONSON & JHONSON → KENVUE, decisión de Pío (25/11/2026), la misma que
  // CONCEPTOS_EQUIVALENTES del cashflow. Solo los literales que da la decisión (sin CIF: la web no lo tiene); el literal
  // completo de JNTL en las facturas no consta en la web: check:real cuenta los vencimientos de estos proveedores que
  // quedan sin nombre comercial (DIAGNOSTICO cashflow, kenvue_*).
  KENVUE: { nombre: 'KENVUE', fuente: 'decisión de Pío, 25/11/2026' },
  JHONSONJHONSON: { nombre: 'KENVUE', fuente: 'decisión de Pío, 25/11/2026' },
  JOHNSONJOHNSON: { nombre: 'KENVUE', fuente: 'decisión de Pío, 25/11/2026' },
};
/**
 * H7-REAL-7: literales de proveedor del grupo KENVUE (decisión de Pío, 25/11/2026) que no son una equivalencia exacta:
 * «JNTL CONSUMER …» (el nombre sigue tras CONSUMER). Por prefijo del literal canonicalizado.
 */
export const PREFIJOS_COMERCIAL: readonly { prefijo: string; equivalencia: EquivalenciaComercial }[] = [
  { prefijo: 'JNTLCONSUMER', equivalencia: { nombre: 'KENVUE', fuente: 'decisión de Pío, 25/11/2026' } },
];

/** Equivalencia por el literal (canonicalizado), sin mirar el CIF. */
function equivalenciaLiteral(literal: string | null): EquivalenciaComercial | null {
  const canon = canonicalizarProveedor(literal);
  if (canon === null) return null;
  return COMERCIAL_POR_LITERAL[canon] ?? PREFIJOS_COMERCIAL.find((p) => canon.startsWith(p.prefijo))?.equivalencia ?? null;
}

/** H7-LAB-1b: COMERCIAL_POR_CIF por su clave normalizada (ESA61674347 → A61674347, un CIF válido). */
const POR_CIF_NORMALIZADO = new Map(Object.entries(COMERCIAL_POR_CIF).map(([k, e]) => [normalizarCifComparable(k) as string, e]));

/** Nombres comerciales con CIF propio en COMERCIAL_POR_CIF. */
const COMERCIALES_CON_CIF = new Set(Object.values(COMERCIAL_POR_CIF).map((e) => e.nombre));

/**
 * Nombre comercial de una factura (o null: se muestra el literal del PDF). H7-REAL-13 (decisión de Pío, 14/12/2026):
 *  1. CIF en COMERCIAL_POR_CIF: manda el CIF, también sobre el nombre del PDF (antes, en conflicto: null).
 *  2. CIF que no está en la tabla: el nombre del PDF solo si ese nombre comercial no tiene CIF propio en la tabla
 *     (COFARES, KENVUE sí; «HEFAME» con otro CIF, no: null).
 *  3. Sin CIF: el nombre del PDF.
 * Las equivalencias con `solo_con_cif` (HPLUS CONSUMO → HEFAME) no aplican por el nombre del PDF en una factura.
 */
export function nombreComercial(cif: string | null, literal: string | null): string | null {
  const c = cifComparable(cif);
  const porCif = c === null ? null : POR_CIF_NORMALIZADO.get(c)?.nombre ?? null;
  if (porCif !== null) return porCif;
  const e = equivalenciaLiteral(literal);
  if (e === null || e.solo_con_cif !== undefined) return null;
  if (c !== null && COMERCIALES_CON_CIF.has(e.nombre)) return null;
  return e.nombre;
}

/**
 * H8-4: nombre comercial de un literal de Farmatic (los proveedores de Farmatic no traen CIF): todas las equivalencias
 * por literal, también las de `solo_con_cif` (HPLUS CONSUMO → HEFAME, decisión de Pío, 22/11/2026).
 */
export function nombreComercialFarmatic(literal: string | null): string | null {
  return equivalenciaLiteral(literal)?.nombre ?? null;
}

/** Nombre comercial de un grupo: el de todas sus facturas si coincide; si no, null. */
export function nombreComercialGrupo(nombres: (string | null)[]): string | null {
  const s = new Set(nombres);
  return s.size === 1 ? [...s][0] : null;
}

/** Minúsculas y sin acentos (misma normalización que la búsqueda del listado). */
export function plano(s: string): string {
  return s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
}

/** Razón social secundaria: solo si hay nombre comercial y el literal dice otra cosa. */
export function razonSocialSecundaria(comercial: string | null, razonSocial: string | null): string | null {
  if (comercial === null || razonSocial === null || razonSocial.trim() === '') return null;
  return plano(razonSocial) === plano(comercial) ? null : razonSocial.trim();
}
