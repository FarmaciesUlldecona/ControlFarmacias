/**
 * TA3-4: herramientas de guardia del calendario de Trabajadores (Guardia, Apoyo sábado, Guardia otra farmacia, Festivo
 * y Goma sobre sus marcas). Módulo puro (front y pruebas): a partir de la vista de guardias del periodo y las fichas,
 * cada clic se traduce en un plan = operación de la API + pasos para volver a como estaba (deshacer) + texto + pregunta
 * de confirmación si sustituye algo de otra farmacia o da de baja un festivo. Si el clic no puede guardarse, un aviso
 * llano y ninguna operación.
 *
 * Reglas (las de TA3-REAL / migración 34, antes de escribir; el servidor y la BD las vuelven a aplicar):
 * - guardia: persona de su farmacia, de alta el sábado y el domingo de la semana; sustituye la guardia de la semana
 *   (anular + crear en REAL); conserva el apoyo si es de la misma farmacia y no es la nueva guardia.
 * - en un festivo, la herramienta Guardia pone la guardia del festivo (persona de su farmacia, de alta ese día).
 * - apoyo: en sábado, solo si la semana tiene guardia de la farmacia de la persona; distinto de la guardia; de alta.
 * - OTRA: semana o festivo de farmacia ajena, sin personas.
 * - festivo: común (farmacia null), nombre 1–60, ámbito (por defecto local); uno por día.
 *
 * Deshacer: los pasos inversos van por la clave (lunes o fecha); restaurar tras la goma crea filas nuevas (ids nuevos)
 * y los pasos anteriores de la pila siguen valiendo.
 * TA4-4 (deshacer robusto): tras guardar, cada paso inverso lleva `esperado` = id y valores de la fila que dejó el
 * plan en esa clave (inversaConRegistro); el servidor solo lo aplica si la vigente sigue siendo esa y sin cambios: si
 * no, MODIFICADO_DESPUES y el calendario lo lista como «no deshecho: modificado después». Persona por asignar en
 * PIO/RITA (semana y festivo) y estado PLANIFICADO / CONFIRMADO (lo creado a mano, CONFIRMADO).
 *
 * Solo sintaxis TypeScript borrable.
 */
import type { Trabajadora } from './contrato.ts';
import { deAltaEl, diaSemana, lunesDe, sumarDias, textoPeriodoCambio } from './eventos.ts';
import {
  AMBITO_POR_DEFECTO, NOMBRE_FESTIVO_POR_DEFECTO, TEXTO_AMBITO, TEXTO_FARMACIA_GUARDIA, TEXTO_POR_ASIGNAR, domingoDe, leerNombreFestivo, personaValida, sabadoDe,
  type AmbitoFestivoTa3, type EsperadoFestivo, type EsperadoGuardiaFestivo, type EsperadoSemana, type EstadoGuardia, type FarmaciaGuardia,
  type FestivoVista, type GuardiasDTO, type SemanaGuardiaVista,
} from './guardias.ts';

// ---------------------------------------------------------------------------
// Operaciones y planes
// ---------------------------------------------------------------------------

/** TA4-4: `estado` (por defecto CONFIRMADO) y `esperado` (deshacer por registro) en las operaciones que lo admiten. */
export type OpGuardia =
  | { k: 'semana'; lunes: string; farmacia: FarmaciaGuardia; guardia: string | null; apoyo: string | null; estado?: EstadoGuardia; esperado?: EsperadoSemana }
  | { k: 'anular_semana'; lunes: string; esperado?: EsperadoSemana }
  | { k: 'festivo'; fecha: string; nombre: string; ambito: AmbitoFestivoTa3 }
  | { k: 'anular_festivo'; fecha: string; esperado?: EsperadoFestivo }
  | { k: 'guardia_festivo'; fecha: string; farmacia: FarmaciaGuardia; persona: string | null; estado?: EstadoGuardia; esperado?: EsperadoGuardiaFestivo }
  | { k: 'anular_guardia_festivo'; fecha: string; esperado?: EsperadoGuardiaFestivo }
  /** TA4-4: cambiar el estado de la guardia de una semana o de un festivo (misma fila). */
  | { k: 'estado_semana'; lunes: string; estado: EstadoGuardia }
  | { k: 'estado_guardia_festivo'; fecha: string; estado: EstadoGuardia };

export interface PlanGuardia {
  /**
   * TA4: operaciones que van antes de `op`, en orden (crear el festivo del día, o anularlo y volver a crearlo con otro
   * nombre). Si `op` falla después de ellas, se ejecuta `inversa` para no dejar nada a medias.
   */
  previas?: OpGuardia[];
  op: OpGuardia;
  /** Pasos, en orden, para volver a como estaba (pila de deshacer). */
  inversa: OpGuardia[];
  /** Qué se ha hecho («Guardia PIO: Clara Roig Pujol, 4–10 ene 2027»). */
  texto: string;
  /** Pregunta antes de guardar (null: sin confirmación). */
  confirmar: string | null;
}
export type ResultadoPlan = PlanGuardia | { aviso: string };
export const esAviso = (r: ResultadoPlan): r is { aviso: string } => 'aviso' in r;

export interface ContextoGuardias {
  semana(lunes: string): SemanaGuardiaVista | undefined;
  festivo(fecha: string): FestivoVista | undefined;
  ficha(id: string): Trabajadora | undefined;
}
export function contextoGuardias(dto: GuardiasDTO | null, fichas: readonly Trabajadora[]): ContextoGuardias {
  const semanas = new Map((dto?.semanas ?? []).map((s) => [s.lunes, s]));
  const festivos = new Map((dto?.festivos ?? []).map((f) => [f.fecha, f]));
  const porId = new Map(fichas.map((t) => [t.id, t]));
  return { semana: (l) => semanas.get(l), festivo: (f) => festivos.get(f), ficha: (id) => porId.get(id) };
}

/** Petición HTTP de una operación (rutas de TA3, TA3-4 y TA4-4). */
export function peticionGuardia(op: OpGuardia): { metodo: 'PUT' | 'POST'; ruta: string; cuerpo: object } {
  const extra = (o: { estado?: EstadoGuardia; esperado?: object }) => ({ ...(o.estado ? { estado: o.estado } : {}), ...(o.esperado ? { esperado: o.esperado } : {}) });
  const anular = (esperado?: object) => ({ confirmar: true, ...(esperado ? { esperado } : {}) });
  switch (op.k) {
    case 'semana': return {
      metodo: 'PUT', ruta: `/api/rrhh/guardias/${op.lunes}`,
      cuerpo: op.farmacia === 'OTRA' ? { farmacia: 'OTRA', ...extra(op) }
        : { farmacia: op.farmacia, persona_guardia_id: op.guardia, persona_apoyo_sabado_id: op.apoyo, ...extra(op) },
    };
    case 'anular_semana': return { metodo: 'PUT', ruta: `/api/rrhh/guardias/${op.lunes}/anular`, cuerpo: anular(op.esperado) };
    case 'festivo': return { metodo: 'POST', ruta: '/api/rrhh/festivos', cuerpo: { fecha: op.fecha, nombre: op.nombre, ambito: op.ambito } };
    case 'anular_festivo': return { metodo: 'PUT', ruta: `/api/rrhh/festivos/${op.fecha}/anular`, cuerpo: anular(op.esperado) };
    case 'guardia_festivo': return {
      metodo: 'PUT', ruta: `/api/rrhh/festivos/${op.fecha}/guardia`,
      cuerpo: op.farmacia === 'OTRA' ? { farmacia: 'OTRA', ...extra(op) } : { farmacia: op.farmacia, persona_id: op.persona, ...extra(op) },
    };
    case 'anular_guardia_festivo': return { metodo: 'PUT', ruta: `/api/rrhh/festivos/${op.fecha}/guardia/anular`, cuerpo: anular(op.esperado) };
    case 'estado_semana': return { metodo: 'PUT', ruta: `/api/rrhh/guardias/${op.lunes}/estado`, cuerpo: { estado: op.estado } };
    case 'estado_guardia_festivo': return { metodo: 'PUT', ruta: `/api/rrhh/festivos/${op.fecha}/guardia/estado`, cuerpo: { estado: op.estado } };
  }
}

// ---------------------------------------------------------------------------
// TA4-4: deshacer por registro y descripción de lo hecho
// ---------------------------------------------------------------------------

/** Respuesta de la API a una operación: la semana o el festivo como quedan (null si no aplica). */
export type RespuestaOp = SemanaGuardiaVista | FestivoVista | null;
const esperadoSemana = (s: SemanaGuardiaVista): EsperadoSemana | null => (s.id === null || s.farmacia === null || s.estado === null ? null
  : { id: s.id, farmacia: s.farmacia, persona_guardia_id: s.guardia?.id ?? null, persona_apoyo_sabado_id: s.apoyo?.id ?? null, estado: s.estado });
const esperadoGf = (g: NonNullable<FestivoVista['guardia']>): EsperadoGuardiaFestivo => ({ id: g.id, farmacia: g.farmacia, persona_id: g.persona?.id ?? null, estado: g.estado });

/**
 * Pasos inversos con su precondición (deshacer por registro): a partir de las operaciones hechas y de lo que devolvió
 * la API, el primer paso inverso de cada clave lleva `esperado` = la fila que dejó el plan (id y valores). Un festivo
 * se anula solo si su guardia es la esperada (o ya no tiene, si un paso anterior la anuló), porque la BD la anula con él.
 */
export function inversaConRegistro(ops: readonly OpGuardia[], respuestas: readonly RespuestaOp[], inversa: readonly OpGuardia[]): OpGuardia[] {
  const semanas = new Map<string, SemanaGuardiaVista | null>();
  const festivos = new Map<string, FestivoVista | null>();
  ops.forEach((op, i) => {
    const r = respuestas[i] ?? null;
    if (op.k === 'semana' || op.k === 'estado_semana') semanas.set(op.lunes, r && 'lunes' in r ? r : null);
    else if (op.k === 'anular_semana') semanas.set(op.lunes, null);
    else if (op.k === 'festivo' || op.k === 'guardia_festivo' || op.k === 'estado_guardia_festivo' || op.k === 'anular_guardia_festivo') {
      festivos.set(op.fecha, r && 'nombre' in r ? r : null);
    } else if (op.k === 'anular_festivo') festivos.set(op.fecha, null);
  });
  const usadoS = new Set<string>();
  const usadoG = new Set<string>();
  const anuladaG = new Set<string>();
  const usadoF = new Set<string>();
  return inversa.map((op): OpGuardia => {
    if (op.k === 'anular_semana' || op.k === 'semana') {
      const s = usadoS.has(op.lunes) ? null : semanas.get(op.lunes) ?? null;
      usadoS.add(op.lunes);
      const e = s ? esperadoSemana(s) : null;
      return e ? { ...op, esperado: e } : op;
    }
    if (op.k === 'anular_guardia_festivo' || op.k === 'guardia_festivo') {
      const fv = usadoG.has(op.fecha) ? null : festivos.get(op.fecha) ?? null;
      usadoG.add(op.fecha);
      if (op.k === 'anular_guardia_festivo') anuladaG.add(op.fecha);
      return fv?.guardia ? { ...op, esperado: esperadoGf(fv.guardia) } : op;
    }
    if (op.k === 'anular_festivo') {
      const fv = usadoF.has(op.fecha) ? null : festivos.get(op.fecha) ?? null;
      usadoF.add(op.fecha);
      if (!fv) return op;
      if (anuladaG.has(op.fecha)) return { ...op, esperado: { id: fv.id, guardia: null } };
      if (usadoG.has(op.fecha)) return op; // su guardia la ha cambiado otro paso inverso: sin precondición sobre ella
      return { ...op, esperado: { id: fv.id, guardia: fv.guardia ? esperadoGf(fv.guardia) : null } };
    }
    return op;
  });
}

/**
 * TA4-4: deshacer un paso restaura filas con id nuevo (editar o restaurar = anular + insertar). Los pasos anteriores de
 * la pila esperan la fila que dejaron ellos: si la restaurada tiene los mismos valores (farmacia, personas y estado), su
 * precondición pasa al id nuevo. Con valores distintos (alguien la cambió) no se toca: seguirá «modificado después».
 */
export function reanclarEsperados(inversa: readonly OpGuardia[], aplicados: readonly { op: OpGuardia; respuesta: RespuestaOp }[]): OpGuardia[] {
  const semanas = new Map<string, EsperadoSemana>();
  const gfs = new Map<string, EsperadoGuardiaFestivo>();
  const festivos = new Map<string, string>();
  for (const { op, respuesta: r } of aplicados) {
    if (!r) continue;
    if ('lunes' in r) { const e = esperadoSemana(r); if (e) semanas.set(r.lunes, e); continue; }
    if (op.k === 'festivo') festivos.set(r.fecha, r.id); // festivo restaurado (id nuevo)
    if (r.guardia) gfs.set(r.fecha, esperadoGf(r.guardia));
  }
  const igualS = (a: EsperadoSemana, b: EsperadoSemana) => a.farmacia === b.farmacia && a.persona_guardia_id === b.persona_guardia_id
    && a.persona_apoyo_sabado_id === b.persona_apoyo_sabado_id && a.estado === b.estado;
  const igualG = (a: EsperadoGuardiaFestivo, b: EsperadoGuardiaFestivo) => a.farmacia === b.farmacia && a.persona_id === b.persona_id && a.estado === b.estado;
  return inversa.map((op): OpGuardia => {
    if ((op.k === 'semana' || op.k === 'anular_semana') && op.esperado) {
      const n = semanas.get(op.lunes);
      return n && igualS(n, op.esperado) ? { ...op, esperado: { ...op.esperado, id: n.id } } : op;
    }
    if ((op.k === 'guardia_festivo' || op.k === 'anular_guardia_festivo') && op.esperado) {
      const n = gfs.get(op.fecha);
      return n && igualG(n, op.esperado) ? { ...op, esperado: { ...op.esperado, id: n.id } } : op;
    }
    if (op.k === 'anular_festivo' && op.esperado) {
      const fid = festivos.get(op.fecha);
      const n = gfs.get(op.fecha);
      const g = op.esperado.guardia;
      return { ...op, esperado: { id: fid ?? op.esperado.id, guardia: g && n && igualG(n, g) ? { ...g, id: n.id } : g } };
    }
    return op;
  });
}

/** «semana 4–10 ene 2027», «guardia festiva 6 ene 2027», «festivo 6 ene 2027»: qué toca un paso. */
export function textoClaveOp(op: OpGuardia): string {
  if (op.k === 'semana' || op.k === 'anular_semana' || op.k === 'estado_semana') return `semana ${textoSemana(op.lunes)}`;
  if (op.k === 'festivo' || op.k === 'anular_festivo') return `festivo ${textoDia(op.fecha)}`;
  return `guardia festiva ${textoDia(op.fecha)}`;
}
/** TA4-4 (vuelta atrás fallida): lo que una operación ha creado («Semana 4–10 ene 2027 · PIO (Aina) · planificada»). */
export function textoCreado(op: OpGuardia, ctx: Pick<ContextoGuardias, 'ficha'>): string | null {
  const quien = (farmacia: FarmaciaGuardia, id: string | null) => (farmacia === 'OTRA' ? nombreFarmacia('OTRA')
    : `${farmacia} (${id ? ctx.ficha(id)?.nombre ?? 'persona' : TEXTO_POR_ASIGNAR})`);
  const est = (e?: EstadoGuardia) => (e === 'PLANIFICADO' ? ' · planificada' : '');
  if (op.k === 'semana') return `Semana ${textoSemana(op.lunes)} · ${quien(op.farmacia, op.guardia)}${est(op.estado)}`;
  if (op.k === 'festivo') return `Festivo ${textoDia(op.fecha)} · ${op.nombre}`;
  if (op.k === 'guardia_festivo') return `Guardia festiva ${textoDia(op.fecha)} · ${quien(op.farmacia, op.persona)}${est(op.estado)}`;
  return null;
}

// ---------------------------------------------------------------------------
// Textos
// ---------------------------------------------------------------------------

const F_DIA = new Intl.DateTimeFormat('es-ES', { timeZone: 'UTC', day: 'numeric', month: 'short', year: 'numeric' });
export const textoDia = (f: string) => F_DIA.format(new Date(`${f}T00:00:00Z`));
const textoSemana = (lunes: string) => textoPeriodoCambio(lunes, sumarDias(lunes, 6));
const nombreFarmacia = (f: FarmaciaGuardia) => TEXTO_FARMACIA_GUARDIA[f];
const describirSemana = (s: SemanaGuardiaVista) => (s.farmacia === 'OTRA' ? nombreFarmacia('OTRA')
  : `${s.farmacia} (${s.guardia ? s.guardia.nombre : TEXTO_POR_ASIGNAR})`);
const describirGuardiaFestivo = (g: NonNullable<FestivoVista['guardia']>) => (g.farmacia === 'OTRA' ? nombreFarmacia('OTRA')
  : `${g.farmacia} (${g.persona ? g.persona.nombre : TEXTO_POR_ASIGNAR})`);
const NADA = 'No se ha guardado nada.';
const RECARGA = `Faltan los datos de guardia de ese periodo: recarga la página. ${NADA}`;

// ---------------------------------------------------------------------------
// Inversas (por clave)
// ---------------------------------------------------------------------------

/** Volver a la semana como estaba: su farmacia, personas y estado (TA4-4), o sin asignar. */
export function restaurarSemana(lunes: string, s: SemanaGuardiaVista | undefined): OpGuardia[] {
  if (!s || s.farmacia === null) return [{ k: 'anular_semana', lunes }];
  return [{ k: 'semana', lunes, farmacia: s.farmacia, guardia: s.guardia?.id ?? null, apoyo: s.apoyo?.id ?? null, ...(s.estado ? { estado: s.estado } : {}) }];
}
export function restaurarGuardiaFestivo(fecha: string, f: FestivoVista): OpGuardia[] {
  if (f.guardia === null) return [{ k: 'anular_guardia_festivo', fecha }];
  return [{ k: 'guardia_festivo', fecha, farmacia: f.guardia.farmacia, persona: f.guardia.persona?.id ?? null, estado: f.guardia.estado }];
}
/** Volver a dar de alta un festivo dado de baja con la goma, con su guardia (filas nuevas, ids nuevos). */
export function restaurarFestivo(f: FestivoVista): OpGuardia[] {
  return [{ k: 'festivo', fecha: f.fecha, nombre: f.nombre, ambito: f.ambito }, ...(f.guardia ? restaurarGuardiaFestivo(f.fecha, f).filter((o) => o.k === 'guardia_festivo') : [])];
}

// ---------------------------------------------------------------------------
// Herramientas
// ---------------------------------------------------------------------------

/** Guardia: clic en una persona en un día. En un festivo, guardia del festivo; si no, de toda la semana. */
export function planGuardia(ctx: ContextoGuardias, tid: string, fecha: string): ResultadoPlan {
  const t = ctx.ficha(tid);
  if (!t) return { aviso: `Esa persona ya no está activa. ${NADA}` };
  const farmacia: FarmaciaGuardia = t.farmacia;
  const fe = ctx.festivo(fecha);
  if (fe) {
    if (!personaValida(t, farmacia, [fecha])) return { aviso: `${t.nombre} no está de alta el ${textoDia(fecha)}. ${NADA}` };
    if (fe.guardia?.farmacia === farmacia && fe.guardia.persona?.id === tid) return { aviso: `${t.nombre} ya está de guardia en ${fe.nombre}.` };
    return {
      op: { k: 'guardia_festivo', fecha, farmacia, persona: tid },
      inversa: restaurarGuardiaFestivo(fecha, fe),
      texto: `Guardia de festivo ${farmacia}: ${t.nombre}, ${fe.nombre} (${textoDia(fecha)})`,
      confirmar: fe.guardia && fe.guardia.farmacia !== farmacia
        ? `${fe.nombre} (${textoDia(fecha)}) tiene guardia de ${describirGuardiaFestivo(fe.guardia)}. ¿Sustituirla por ${farmacia} (${t.nombre})?` : null,
    };
  }
  const lunes = lunesDe(fecha);
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (!personaValida(t, farmacia, [sabadoDe(lunes), domingoDe(lunes)])) {
    return { aviso: `${t.nombre} no está de alta el sábado y el domingo de la semana ${textoSemana(lunes)}: no puede hacer la guardia. ${NADA}` };
  }
  if (s.farmacia === farmacia && s.guardia?.id === tid) return { aviso: `${t.nombre} ya es la guardia de la semana ${textoSemana(lunes)}.` };
  const apoyo = s.farmacia === farmacia && s.apoyo && s.apoyo.id !== tid ? s.apoyo.id : null;
  return {
    op: { k: 'semana', lunes, farmacia, guardia: tid, apoyo },
    inversa: restaurarSemana(lunes, s),
    texto: `Guardia ${farmacia}: ${t.nombre}, semana ${textoSemana(lunes)}`,
    confirmar: s.farmacia !== null && s.farmacia !== farmacia
      ? `La semana ${textoSemana(lunes)} es de ${describirSemana(s)}. ¿Sustituirla por la guardia de ${farmacia} (${t.nombre})?` : null,
  };
}

/** Apoyo sábado: clic en una persona en un sábado de una semana con guardia de su farmacia. */
export function planApoyo(ctx: ContextoGuardias, tid: string, fecha: string): ResultadoPlan {
  const t = ctx.ficha(tid);
  if (!t) return { aviso: `Esa persona ya no está activa. ${NADA}` };
  if (diaSemana(fecha) !== 5) return { aviso: `El apoyo se pinta en el sábado: haz clic en el sábado de esa persona. ${NADA}` };
  const lunes = lunesDe(fecha);
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  // TA4-4: el apoyo también vale con la guardia por asignar (la semana tiene que ser de su farmacia).
  if (s.farmacia !== t.farmacia) {
    return { aviso: `Ese fin de semana no hay guardia de ${t.farmacia}: pinta antes la guardia. ${NADA}` };
  }
  if (s.guardia?.id === tid) return { aviso: `El apoyo del sábado tiene que ser otra persona: ${t.nombre} ya es la guardia. ${NADA}` };
  if (!personaValida(t, t.farmacia, [fecha])) return { aviso: `${t.nombre} no está de alta el sábado ${textoDia(fecha)}. ${NADA}` };
  if (s.apoyo?.id === tid) return { aviso: `${t.nombre} ya es el apoyo de ese sábado.` };
  return {
    op: { k: 'semana', lunes, farmacia: s.farmacia, guardia: s.guardia?.id ?? null, apoyo: tid, ...(s.estado ? { estado: s.estado } : {}) },
    inversa: restaurarSemana(lunes, s),
    texto: `Apoyo sábado ${t.farmacia}: ${t.nombre}, ${textoDia(fecha)}`,
    confirmar: null,
  };
}

/** Guardia otra farmacia: clic en la cabecera de un día: su semana (o el festivo, si lo es) pasa a OTRA. */
export function planOtra(ctx: ContextoGuardias, fecha: string): ResultadoPlan {
  const fe = ctx.festivo(fecha);
  if (fe) {
    if (fe.guardia?.farmacia === 'OTRA') return { aviso: `${fe.nombre} ya tiene la guardia en ${nombreFarmacia('OTRA')}.` };
    return {
      op: { k: 'guardia_festivo', fecha, farmacia: 'OTRA', persona: null },
      inversa: restaurarGuardiaFestivo(fecha, fe),
      texto: `Guardia de festivo ${nombreFarmacia('OTRA')}: ${fe.nombre} (${textoDia(fecha)})`,
      confirmar: fe.guardia ? `${fe.nombre} tiene guardia de ${describirGuardiaFestivo(fe.guardia)}. ¿Sustituirla por ${nombreFarmacia('OTRA')}?` : null,
    };
  }
  const lunes = lunesDe(fecha);
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (s.farmacia === 'OTRA') return { aviso: `La semana ${textoSemana(lunes)} ya es de ${nombreFarmacia('OTRA')}.` };
  return {
    op: { k: 'semana', lunes, farmacia: 'OTRA', guardia: null, apoyo: null },
    inversa: restaurarSemana(lunes, s),
    texto: `Guardia ${nombreFarmacia('OTRA')}: semana ${textoSemana(lunes)}`,
    confirmar: s.farmacia !== null ? `La semana ${textoSemana(lunes)} tiene guardia de ${describirSemana(s)}. ¿Sustituirla por ${nombreFarmacia('OTRA')}?` : null,
  };
}

/** Festivo: alta de un festivo común en ese día (nombre 1–60, ámbito por defecto local). */
export function planFestivo(ctx: ContextoGuardias, fecha: string, nombre: string, ambito: AmbitoFestivoTa3 = AMBITO_POR_DEFECTO): ResultadoPlan {
  const fe = ctx.festivo(fecha);
  if (fe) return { aviso: `Ese día ya es festivo (${fe.nombre}). ${NADA}` };
  const n = leerNombreFestivo(nombre);
  if (!n.ok) return { aviso: `${n.error}. ${NADA}` };
  return {
    op: { k: 'festivo', fecha, nombre: n.nombre, ambito },
    inversa: [{ k: 'anular_festivo', fecha }],
    texto: `Festivo: ${n.nombre} (${textoDia(fecha)}, ${TEXTO_AMBITO[ambito].toLowerCase()})`,
    confirmar: null,
  };
}

/**
 * TA4: Guardia festiva de un día (panel: farmacia, persona si PIO/RITA, nombre del festivo opcional). Tablas de la
 * migración 34: la guardia va en guardias_festivo (fecha, farmacia, persona) y exige un festivo común ese día
 * (festivos.descripcion = nombre, obligatorio en la BD):
 *  - día sin festivo: se crea (nombre escrito o NOMBRE_FESTIVO_POR_DEFECTO; ámbito por defecto) y después la guardia;
 *    deshacer = dar de baja ese festivo (la BD anula su guardia);
 *  - día festivo: se propone su nombre; si se cambia, el festivo se anula y se vuelve a crear con el nombre nuevo (no
 *    hay edición de festivos: anular + crear) y después la guardia; deshacer lo deja como estaba;
 *  - con el mismo nombre: solo la guardia (editar = anular + crear en REAL), deshacer = la guardia anterior.
 * OTRA nunca lleva persona; PIO/RITA, una persona de esa farmacia de alta ese día.
 */
export function planGuardiaFestiva(ctx: ContextoGuardias, fecha: string, farmacia: FarmaciaGuardia, persona: string | null, nombre: string,
  estado: EstadoGuardia = 'CONFIRMADO'): ResultadoPlan {
  let quien: string = nombreFarmacia('OTRA');
  let pid: string | null = null;
  if (farmacia !== 'OTRA') {
    // TA4-4: sin persona = por asignar.
    if (!persona) quien = `${farmacia} (${TEXTO_POR_ASIGNAR})`;
    else {
      const t = ctx.ficha(persona);
      if (!personaValida(t, farmacia, [fecha])) return { aviso: `${t?.nombre ?? 'Esa persona'} no es de ${farmacia} o no está de alta el ${textoDia(fecha)}. ${NADA}` };
      pid = persona;
      quien = `${farmacia} (${(t as Trabajadora).nombre})`;
    }
  }
  const escrito = nombre.trim() === '' ? null : leerNombreFestivo(nombre);
  if (escrito && !escrito.ok) return { aviso: `${escrito.error}. ${NADA}` };
  const pedido = escrito && escrito.ok ? escrito.nombre : null;
  const op: OpGuardia = { k: 'guardia_festivo', fecha, farmacia, persona: pid, estado };
  const fe = ctx.festivo(fecha);
  if (!fe) {
    const n = pedido ?? NOMBRE_FESTIVO_POR_DEFECTO;
    return {
      previas: [{ k: 'festivo', fecha, nombre: n, ambito: AMBITO_POR_DEFECTO }], op,
      inversa: [{ k: 'anular_festivo', fecha }],
      texto: `Guardia festiva ${quien}: ${n} (${textoDia(fecha)})`, confirmar: null,
    };
  }
  if (pedido !== null && pedido !== fe.nombre) {
    return {
      previas: [{ k: 'anular_festivo', fecha }, { k: 'festivo', fecha, nombre: pedido, ambito: fe.ambito }], op,
      inversa: [{ k: 'anular_festivo', fecha }, ...restaurarFestivo(fe)],
      texto: `Guardia festiva ${quien}: ${pedido} (antes «${fe.nombre}», ${textoDia(fecha)})`, confirmar: null,
    };
  }
  if (fe.guardia?.farmacia === farmacia && (fe.guardia.persona?.id ?? null) === pid) {
    // TA4-4: misma farmacia y persona: solo el estado (la misma fila), si cambia.
    if (fe.guardia.estado === estado) return { aviso: `${fe.nombre} ya tiene esa guardia festiva.` };
    return planEstadoFestivo(ctx, fecha, estado);
  }
  return {
    op, inversa: restaurarGuardiaFestivo(fecha, fe),
    texto: `Guardia festiva ${quien}: ${fe.nombre} (${textoDia(fecha)})`, confirmar: null,
  };
}

/** TA4: personas de una farmacia que pueden hacer la guardia festiva de un día (de alta ese día). */
export function candidatasFestiva(fichas: readonly Trabajadora[], farmacia: FarmaciaGuardia, fecha: string): Trabajadora[] {
  return farmacia === 'OTRA' ? [] : fichas.filter((t) => t.farmacia === farmacia && deAltaEl(t, fecha));
}

// --- Goma (sobre la marca) -----------------------------------------------------------------------------------------

export function planGomaSemana(ctx: ContextoGuardias, lunes: string): ResultadoPlan {
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (s.farmacia === null) return { aviso: `La semana ${textoSemana(lunes)} no tiene guardia.` };
  return {
    op: { k: 'anular_semana', lunes },
    inversa: restaurarSemana(lunes, s),
    texto: `Quitada la guardia ${describirSemana(s)} de la semana ${textoSemana(lunes)}`,
    confirmar: null,
  };
}
export function planGomaApoyo(ctx: ContextoGuardias, lunes: string): ResultadoPlan {
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (s.farmacia === null || s.farmacia === 'OTRA' || s.apoyo === null) return { aviso: 'Ese sábado no tiene apoyo.' };
  return {
    op: { k: 'semana', lunes, farmacia: s.farmacia, guardia: s.guardia?.id ?? null, apoyo: null, ...(s.estado ? { estado: s.estado } : {}) },
    inversa: restaurarSemana(lunes, s),
    texto: `Quitado el apoyo del sábado (${s.apoyo.nombre}), ${textoDia(sabadoDe(lunes))}`,
    confirmar: null,
  };
}
export function planGomaFestivo(ctx: ContextoGuardias, fecha: string): ResultadoPlan {
  const fe = ctx.festivo(fecha);
  if (!fe) return { aviso: 'Ese día no es festivo.' };
  return {
    op: { k: 'anular_festivo', fecha },
    inversa: restaurarFestivo(fe),
    texto: `Festivo dado de baja: ${fe.nombre} (${textoDia(fecha)})${fe.guardia ? ', con su guardia' : ''}`,
    confirmar: `¿Dar de baja el festivo «${fe.nombre}» (${textoDia(fecha)})?${fe.guardia ? ` También se anula su guardia (${describirGuardiaFestivo(fe.guardia)}).` : ''} No se borra: queda en el historial.`,
  };
}
export function planGomaGuardiaFestivo(ctx: ContextoGuardias, fecha: string): ResultadoPlan {
  const fe = ctx.festivo(fecha);
  if (!fe) return { aviso: 'Ese día no es festivo.' };
  if (fe.guardia === null) return { aviso: `${fe.nombre} no tiene guardia.` };
  return {
    op: { k: 'anular_guardia_festivo', fecha },
    inversa: restaurarGuardiaFestivo(fecha, fe),
    texto: `Quitada la guardia de ${fe.nombre} (${describirGuardiaFestivo(fe.guardia)})`,
    confirmar: null,
  };
}

/**
 * Vista año: farmacia, guardia (TA4-4: o por asignar), apoyo y estado de una semana elegidos en el selector. Con la
 * misma farmacia y personas, solo cambia el estado (la misma fila).
 */
export function planSemanaElegida(ctx: ContextoGuardias, lunes: string, farmacia: 'PIO' | 'RITA', guardia: string | null, apoyo: string | null,
  estado: EstadoGuardia = 'CONFIRMADO'): ResultadoPlan {
  const t = guardia === null ? null : ctx.ficha(guardia);
  if (guardia !== null && !t) return { aviso: `Esa persona ya no está activa. ${NADA}` };
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (apoyo !== null && apoyo === guardia) return { aviso: `El apoyo del sábado tiene que ser otra persona. ${NADA}` };
  if (t && !personaValida(t, farmacia, [sabadoDe(lunes), domingoDe(lunes)])) {
    return { aviso: `${t.nombre} no está de alta el sábado y el domingo de la semana ${textoSemana(lunes)}. ${NADA}` };
  }
  const a = apoyo === null ? undefined : ctx.ficha(apoyo);
  if (apoyo !== null && !personaValida(a, farmacia, [sabadoDe(lunes)])) return { aviso: `El apoyo tiene que ser de ${farmacia} y estar de alta ese sábado. ${NADA}` };
  if (s.farmacia === farmacia && (s.guardia?.id ?? null) === guardia && (s.apoyo?.id ?? null) === apoyo) {
    if (s.estado === estado) return { aviso: 'Esa semana ya está así.' };
    return planEstadoSemana(ctx, lunes, estado);
  }
  const nombre = t ? t.nombre : TEXTO_POR_ASIGNAR;
  return {
    op: { k: 'semana', lunes, farmacia, guardia, apoyo, estado },
    inversa: restaurarSemana(lunes, s),
    texto: `Guardia ${farmacia}: ${nombre}${a ? ` · apoyo ${a.nombre}` : ''}, semana ${textoSemana(lunes)}${estado === 'PLANIFICADO' ? ' (planificada)' : ''}`,
    confirmar: s.farmacia !== null && s.farmacia !== farmacia
      ? `La semana ${textoSemana(lunes)} es de ${describirSemana(s)}. ¿Sustituirla por la guardia de ${farmacia} (${nombre})?` : null,
  };
}

// --- TA4-4: estado planificado / confirmado -----------------------------------------------------------------------

/** Cambia el estado de la guardia de una semana (Confirmar semana, o volver a planificada). */
export function planEstadoSemana(ctx: ContextoGuardias, lunes: string, estado: EstadoGuardia): ResultadoPlan {
  const s = ctx.semana(lunes);
  if (!s) return { aviso: RECARGA };
  if (s.farmacia === null || s.estado === null) return { aviso: `La semana ${textoSemana(lunes)} no tiene guardia.` };
  if (s.estado === estado) return { aviso: `La guardia de la semana ${textoSemana(lunes)} ya está ${estado === 'CONFIRMADO' ? 'confirmada' : 'planificada'}.` };
  return {
    op: { k: 'estado_semana', lunes, estado },
    inversa: [{ k: 'estado_semana', lunes, estado: s.estado }],
    texto: `${estado === 'CONFIRMADO' ? 'Confirmada' : 'Vuelta a planificada'} la guardia ${describirSemana(s)} de la semana ${textoSemana(lunes)}`,
    confirmar: null,
  };
}
/** Cambia el estado de la guardia de un festivo (Confirmar festivo, o volver a planificada). */
export function planEstadoFestivo(ctx: ContextoGuardias, fecha: string, estado: EstadoGuardia): ResultadoPlan {
  const fe = ctx.festivo(fecha);
  if (!fe) return { aviso: 'Ese día no es festivo.' };
  if (fe.guardia === null) return { aviso: `${fe.nombre} no tiene guardia.` };
  if (fe.guardia.estado === estado) return { aviso: `La guardia de ${fe.nombre} ya está ${estado === 'CONFIRMADO' ? 'confirmada' : 'planificada'}.` };
  return {
    op: { k: 'estado_guardia_festivo', fecha, estado },
    inversa: [{ k: 'estado_guardia_festivo', fecha, estado: fe.guardia.estado }],
    texto: `${estado === 'CONFIRMADO' ? 'Confirmada' : 'Vuelta a planificada'} la guardia de ${fe.nombre} (${describirGuardiaFestivo(fe.guardia)})`,
    confirmar: null,
  };
}
/** «Confirmar todo el año»: las guardias planificadas (semanas por su lunes y festivos del año), con vista previa. */
export interface PlanConfirmarAnio {
  anio: number;
  semanas: SemanaGuardiaVista[];
  festivos: FestivoVista[];
  pasos: { op: OpGuardia; inversa: OpGuardia }[];
  texto: string;
}
export function planConfirmarAnio(dto: GuardiasDTO, anio: number): PlanConfirmarAnio {
  const semanas = dto.semanas.filter((s) => s.lunes.startsWith(`${anio}-`) && s.estado === 'PLANIFICADO');
  const festivos = dto.festivos.filter((f) => f.fecha.startsWith(`${anio}-`) && f.guardia?.estado === 'PLANIFICADO');
  const pasos = [
    ...semanas.map((s) => ({ op: { k: 'estado_semana', lunes: s.lunes, estado: 'CONFIRMADO' } as OpGuardia, inversa: { k: 'estado_semana', lunes: s.lunes, estado: 'PLANIFICADO' } as OpGuardia })),
    ...festivos.map((f) => ({ op: { k: 'estado_guardia_festivo', fecha: f.fecha, estado: 'CONFIRMADO' } as OpGuardia, inversa: { k: 'estado_guardia_festivo', fecha: f.fecha, estado: 'PLANIFICADO' } as OpGuardia })),
  ];
  const n = (k: number, uno: string, varios: string) => `${k} ${k === 1 ? uno : varios}`;
  return { anio, semanas, festivos, pasos, texto: `Confirmadas las guardias ${anio}: ${n(semanas.length, 'semana', 'semanas')} y ${n(festivos.length, 'guardia festiva', 'guardias festivas')}` };
}

/** Personas que pueden hacer la guardia (sábado y domingo) o el apoyo (sábado) de una semana, de una farmacia. */
export function candidatasSemana(fichas: readonly Trabajadora[], farmacia: FarmaciaGuardia, lunes: string, papel: 'guardia' | 'apoyo'): Trabajadora[] {
  const fechas = papel === 'guardia' ? [sabadoDe(lunes), domingoDe(lunes)] : [sabadoDe(lunes)];
  return farmacia === 'OTRA' ? [] : fichas.filter((t) => t.farmacia === farmacia && fechas.every((f) => deAltaEl(t, f)));
}

// ---------------------------------------------------------------------------
// Marcas del calendario (capa superpuesta a jornada y ausencias)
// ---------------------------------------------------------------------------

export interface MarcaGuardia {
  /** Farmacia de la guardia semanal de la persona (toda la semana, lunes a domingo). */
  guardia: FarmaciaGuardia | null;
  lunes: string | null;
  /** Apoyo del sábado (solo el sábado): farmacia de la semana. */
  apoyo: FarmaciaGuardia | null;
  /** Guardia de festivo de la persona ese día. */
  festivo: FarmaciaGuardia | null;
  /** TA4-4: estado de la guardia semanal (también del apoyo) y de la festiva (claro = planificada). */
  estado: EstadoGuardia | null;
  estadoFestivo: EstadoGuardia | null;
}
/** TA4-4: guardia de un día sin persona (por asignar): se pinta la farmacia sola en la cabecera del día. */
export interface PorAsignar { farmacia: FarmaciaGuardia; estado: EstadoGuardia | null; festivo: boolean }
const claveMarca = (tid: string, fecha: string) => `${tid}|${fecha}`;

/** Marcas por persona y día: G (semana), A (sábado), GF (festivo); OTRA y TA4-4 «por asignar» por día. */
export function marcasGuardia(dto: GuardiasDTO | null): {
  de: (tid: string, fecha: string) => MarcaGuardia | undefined; otra: Set<string>; porAsignar: Map<string, PorAsignar>;
} {
  const m = new Map<string, MarcaGuardia>();
  const otra = new Set<string>();
  const porAsignar = new Map<string, PorAsignar>();
  const poner = (tid: string, fecha: string, x: Partial<MarcaGuardia>) => {
    const k = claveMarca(tid, fecha);
    m.set(k, { ...(m.get(k) ?? { guardia: null, lunes: null, apoyo: null, festivo: null, estado: null, estadoFestivo: null }), ...x });
  };
  for (const s of dto?.semanas ?? []) {
    const dias = [0, 1, 2, 3, 4, 5, 6].map((n) => sumarDias(s.lunes, n));
    if (s.farmacia === 'OTRA') for (const f of dias) otra.add(f);
    if (s.farmacia && s.farmacia !== 'OTRA' && s.guardia) for (const f of dias) poner(s.guardia.id, f, { guardia: s.farmacia, lunes: s.lunes, estado: s.estado });
    if (s.farmacia && s.farmacia !== 'OTRA' && !s.guardia) for (const f of dias) porAsignar.set(f, { farmacia: s.farmacia, estado: s.estado, festivo: false });
    if (s.apoyo && s.farmacia) poner(s.apoyo.id, sabadoDe(s.lunes), { apoyo: s.farmacia, estado: s.estado });
  }
  for (const f of dto?.festivos ?? []) {
    if (f.guardia?.persona) poner(f.guardia.persona.id, f.fecha, { festivo: f.guardia.farmacia, estadoFestivo: f.guardia.estado });
    else if (f.guardia && f.guardia.farmacia !== 'OTRA') porAsignar.set(f.fecha, { farmacia: f.guardia.farmacia, estado: f.guardia.estado, festivo: true });
  }
  return { de: (tid, fecha) => m.get(claveMarca(tid, fecha)), otra, porAsignar };
}
