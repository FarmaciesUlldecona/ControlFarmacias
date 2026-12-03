// TA3-4: herramientas de guardia del calendario de Trabajadores (Guardia, Apoyo sábado, Guardia otra farmacia, Festivo
// y Goma sobre sus marcas) y deshacer. Planes puros (reglas de TA3-REAL antes de escribir, confirmación al sustituir
// otra farmacia o dar de baja un festivo, pasos inversos por clave), marcas de la capa del calendario, rutas nuevas de
// la goma y una ida y vuelta completa por la API en FIXTURES (deshacer deja todo como estaba). Uso: npm run test:unit
import assert from 'node:assert/strict';
import { after, describe, test } from 'node:test';
import Fastify from 'fastify';
import { crearAdaptadorRrhhFixtures, type AdaptadorRrhhFixtures } from '../rrhh/adaptador_fixtures.ts';
import type { Trabajadora } from '../rrhh/contrato.ts';
import {
  candidatasFestiva, candidatasSemana, contextoGuardias, esAviso, inversaConRegistro, marcasGuardia, peticionGuardia, planApoyo, planConfirmarAnio,
  planEstadoFestivo, planEstadoSemana, planFestivo, planGomaApoyo, planGomaFestivo,
  planGomaGuardiaFestivo, planGomaSemana, planGuardia, planGuardiaFestiva, planOtra, planSemanaElegida, reanclarEsperados, restaurarFestivo, textoCreado,
  type ContextoGuardias, type OpGuardia, type PlanGuardia, type RespuestaOp, type ResultadoPlan,
} from '../rrhh/herramientas_guardia.ts';
import { NOMBRE_FESTIVO_POR_DEFECTO, textoGuardiaFestiva, type FestivoVista, type SemanaGuardiaVista } from '../rrhh/guardias.ts';
import { esEscrituraRrhh, registrarRrhh } from '../rrhh/rutas.ts';

const ID = (n: number) => `e0000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const AINA = ID(1); const CLARA = ID(2); const ELENA = ID(4); const LAURA = ID(11); const MARTA = ID(12); const TITULAR_PIO = ID(21);

function nuevo(): AdaptadorRrhhFixtures {
  let n = 0;
  return crearAdaptadorRrhhFixtures({ nuevoId: () => `f4000000-0000-4000-8000-${String(++n).padStart(12, '0')}`, ahora: () => '2026-11-16T10:00:00.000Z' });
}
const fichasDe = (a: AdaptadorRrhhFixtures) => a.trabajadoras('AMBAS', false).trabajadoras;
const ctxDe = (a: AdaptadorRrhhFixtures, desde = '2026-10-01', hasta = '2027-03-31', fichas: Trabajadora[] = fichasDe(a)): ContextoGuardias =>
  contextoGuardias(a.guardiasTa3.vista(desde, hasta), fichas);
const plan = (r: ResultadoPlan): PlanGuardia => { assert.ok(!esAviso(r), JSON.stringify(r)); return r as PlanGuardia; };
const aviso = (r: ResultadoPlan): string => { assert.ok(esAviso(r), JSON.stringify(r)); return (r as { aviso: string }).aviso; };
/** TA4-4: editar y restaurar crean filas nuevas (ids nuevos): la vista se compara sin los ids de fila (sí los de persona). */
const vistaSinIds = (a: AdaptadorRrhhFixtures) => {
  const v = a.guardiasTa3.vista('2026-11-01', '2027-03-31');
  if (!v.disponible) return JSON.stringify(v);
  return JSON.stringify({
    ...v,
    semanas: v.semanas.map(({ id: _i, ...s }) => s),
    festivos: v.festivos.map(({ id: _i, guardia, ...f }) => ({ ...f, guardia: guardia && { farmacia: guardia.farmacia, persona: guardia.persona, estado: guardia.estado } })),
  });
};

describe('Guardia: clic en una persona → guardia de su farmacia toda la semana; en un festivo, guardia del festivo', () => {
  const a = nuevo();
  const ctx = ctxDe(a);
  test('semana sin asignar (4–10 ene 2027): guardia PIO de Aina, sin apoyo; deshacer = anular la semana', () => {
    const p = plan(planGuardia(ctx, AINA, '2027-01-06')); // miércoles: cuenta toda la semana
    assert.deepEqual(p.op, { k: 'semana', lunes: '2027-01-04', farmacia: 'PIO', guardia: AINA, apoyo: null });
    assert.deepEqual(p.inversa, [{ k: 'anular_semana', lunes: '2027-01-04' }]);
    assert.equal(p.confirmar, null);
    assert.equal(p.texto, 'Guardia PIO: Aina Bosch Ferrer, semana 4–10 ene 2027');
  });
  test('semana PIO (9 nov 2026: titular, apoyo Aina): sustituye la guardia y conserva el apoyo; si el apoyo pasa a guardia, sin apoyo', () => {
    const p = plan(planGuardia(ctx, CLARA, '2026-11-12'));
    assert.deepEqual(p.op, { k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: CLARA, apoyo: AINA });
    assert.deepEqual(p.inversa, [{ k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: TITULAR_PIO, apoyo: AINA, estado: 'CONFIRMADO' }]);
    assert.equal(p.confirmar, null); // misma farmacia: sin pregunta
    const q = plan(planGuardia(ctx, AINA, '2026-11-09'));
    assert.deepEqual([q.op.k === 'semana' && q.op.guardia, q.op.k === 'semana' && q.op.apoyo], [AINA, null]);
    assert.match(aviso(planGuardia(ctx, TITULAR_PIO, '2026-11-15')), /ya es la guardia de la semana 9–15 nov 2026/);
  });
  test('semana de otra farmacia (RITA u OTRA): pide confirmación y la sustituye', () => {
    const p = plan(planGuardia(ctx, AINA, '2026-12-09')); // semana del 7 dic: RITA (Marta)
    assert.equal(p.confirmar, 'La semana 7–13 dic 2026 es de RITA (Marta Vila Soler). ¿Sustituirla por la guardia de PIO (Aina Bosch Ferrer)?');
    assert.deepEqual(p.op, { k: 'semana', lunes: '2026-12-07', farmacia: 'PIO', guardia: AINA, apoyo: null }); // el apoyo de RITA no sigue
    const o = plan(planGuardia(ctx, LAURA, '2026-12-16')); // 14 dic: OTRA
    assert.match(o.confirmar ?? '', /es de OTRA \(farmacia ajena\)\. ¿Sustituirla por la guardia de RITA \(Laura Serra Coll\)\?/);
    assert.deepEqual(o.inversa, [{ k: 'semana', lunes: '2026-12-14', farmacia: 'OTRA', guardia: null, apoyo: null, estado: 'CONFIRMADO' }]);
  });
  test('persona no de alta el sábado y el domingo: aviso llano y nada que guardar', () => {
    const fichas = fichasDe(a).map((t) => (t.id === AINA ? { ...t, fecha_baja: '2027-01-08' } : t));
    const c = ctxDe(a, '2026-10-01', '2027-03-31', fichas);
    assert.equal(aviso(planGuardia(c, AINA, '2027-01-05')),
      'Aina Bosch Ferrer no está de alta el sábado y el domingo de la semana 4–10 ene 2027: no puede hacer la guardia. No se ha guardado nada.');
    assert.match(aviso(planGuardia(c, ID(999), '2027-01-05')), /ya no está activa/);
  });
  test('en un festivo (8 dic, guardia PIO de Clara): guardia del festivo; otra farmacia pide confirmación; deshacer = la de antes', () => {
    const p = plan(planGuardia(ctx, ELENA, '2026-12-08'));
    assert.deepEqual(p.op, { k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'PIO', persona: ELENA });
    assert.deepEqual(p.inversa, [{ k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'PIO', persona: CLARA, estado: 'CONFIRMADO' }]);
    assert.equal(p.confirmar, null);
    const r = plan(planGuardia(ctx, MARTA, '2026-12-08'));
    assert.match(r.confirmar ?? '', /tiene guardia de PIO \(Clara Roig Pujol\)\. ¿Sustituirla por RITA \(Marta Vila Soler\)\?/);
    assert.match(aviso(planGuardia(ctx, CLARA, '2026-12-08')), /ya está de guardia en La Inmaculada/);
  });
  test('sin datos de guardia del periodo: pide recargar (falla cerrado)', () => {
    assert.match(aviso(planGuardia(contextoGuardias(null, fichasDe(a)), AINA, '2027-01-05')), /recarga la página/);
  });
});

describe('Apoyo sábado: en un sábado de una semana con guardia de su farmacia', () => {
  const a = nuevo();
  const ctx = ctxDe(a);
  test('apoyo de Clara el 14 nov (semana PIO): conserva la guardia; deshacer = el apoyo de antes', () => {
    const p = plan(planApoyo(ctx, CLARA, '2026-11-14'));
    assert.deepEqual(p.op, { k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: TITULAR_PIO, apoyo: CLARA, estado: 'CONFIRMADO' }); // TA4-4: conserva el estado
    assert.deepEqual(p.inversa, [{ k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: TITULAR_PIO, apoyo: AINA, estado: 'CONFIRMADO' }]);
    assert.equal(p.texto, 'Apoyo sábado PIO: Clara Roig Pujol, 14 nov 2026');
  });
  test('avisos y nada guardado: no es sábado; sin guardia de su farmacia; es la guardia; ya es el apoyo', () => {
    assert.match(aviso(planApoyo(ctx, CLARA, '2026-11-13')), /El apoyo se pinta en el sábado/);
    assert.equal(aviso(planApoyo(ctx, LAURA, '2026-11-14')), 'Ese fin de semana no hay guardia de RITA: pinta antes la guardia. No se ha guardado nada.');
    assert.match(aviso(planApoyo(ctx, AINA, '2027-01-09')), /no hay guardia de PIO/); // semana sin asignar
    assert.match(aviso(planApoyo(ctx, TITULAR_PIO, '2026-11-14')), /tiene que ser otra persona/);
    assert.match(aviso(planApoyo(ctx, AINA, '2026-11-14')), /ya es el apoyo/);
    assert.match(aviso(planApoyo(ctx, AINA, '2026-12-19')), /no hay guardia de PIO/); // semana del 14 dic: OTRA
  });
});

describe('Guardia otra farmacia y Festivo (cabecera del día)', () => {
  const a = nuevo();
  const ctx = ctxDe(a);
  test('OTRA: la semana pasa a farmacia ajena (con confirmación si tenía guardia); en un festivo, su guardia', () => {
    const p = plan(planOtra(ctx, '2026-11-11'));
    assert.deepEqual(p.op, { k: 'semana', lunes: '2026-11-09', farmacia: 'OTRA', guardia: null, apoyo: null });
    assert.match(p.confirmar ?? '', /tiene guardia de PIO \(Titular de ejemplo\)\. ¿Sustituirla por OTRA \(farmacia ajena\)\?/);
    const v = plan(planOtra(ctx, '2027-01-05'));
    assert.equal(v.confirmar, null); // sin asignar
    assert.match(aviso(planOtra(ctx, '2026-12-15')), /ya es de OTRA/);
    const f = plan(planOtra(ctx, '2026-12-08'));
    assert.deepEqual(f.op, { k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'OTRA', persona: null });
    assert.match(f.confirmar ?? '', /¿Sustituirla por OTRA/);
  });
  test('Festivo: nombre 1–60 y ámbito (por defecto local); uno por día; deshacer = darlo de baja', () => {
    const p = plan(planFestivo(ctx, '2027-03-19', '  Sant   Josep '));
    assert.deepEqual(p.op, { k: 'festivo', fecha: '2027-03-19', nombre: 'Sant Josep', ambito: 'LOCAL' });
    assert.deepEqual(p.inversa, [{ k: 'anular_festivo', fecha: '2027-03-19' }]);
    assert.equal(p.texto, 'Festivo: Sant Josep (19 mar 2027, local)');
    assert.equal(plan(planFestivo(ctx, '2027-03-19', 'Sant Josep', 'AUTONOMICO')).op.k === 'festivo' && 'AUTONOMICO', 'AUTONOMICO');
    assert.match(aviso(planFestivo(ctx, '2026-12-08', 'Otra')), /Ese día ya es festivo \(La Inmaculada\)/);
    assert.match(aviso(planFestivo(ctx, '2027-03-19', '')), /Escribe el nombre del festivo/);
    assert.match(aviso(planFestivo(ctx, '2027-03-19', 'x'.repeat(61))), /Máximo 60 caracteres/);
  });
});

describe('Goma sobre las marcas', () => {
  const a = nuevo();
  const ctx = ctxDe(a, '2026-08-01');
  test('G (semana), A (apoyo), OTRA, GF (guardia de festivo) y festivo (con confirmación: arrastra su guardia)', () => {
    const s = plan(planGomaSemana(ctx, '2026-11-09'));
    const C = 'CONFIRMADO' as const;
    assert.deepEqual([s.op, s.inversa], [{ k: 'anular_semana', lunes: '2026-11-09' }, [{ k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: TITULAR_PIO, apoyo: AINA, estado: C }]]);
    const o = plan(planGomaSemana(ctx, '2026-12-14'));
    assert.deepEqual(o.inversa, [{ k: 'semana', lunes: '2026-12-14', farmacia: 'OTRA', guardia: null, apoyo: null, estado: C }]);
    assert.match(aviso(planGomaSemana(ctx, '2027-01-04')), /no tiene guardia/);
    const ap = plan(planGomaApoyo(ctx, '2026-11-09'));
    assert.deepEqual(ap.op, { k: 'semana', lunes: '2026-11-09', farmacia: 'PIO', guardia: TITULAR_PIO, apoyo: null, estado: C });
    assert.match(aviso(planGomaApoyo(ctx, '2026-12-14')), /no tiene apoyo/);
    const gf = plan(planGomaGuardiaFestivo(ctx, '2026-12-08'));
    assert.deepEqual([gf.op, gf.inversa], [{ k: 'anular_guardia_festivo', fecha: '2026-12-08' }, [{ k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'PIO', persona: CLARA, estado: C }]]);
    assert.match(aviso(planGomaGuardiaFestivo(ctx, '2026-08-31')), /no tiene guardia/); // sin asignar en la semilla
    const fe = plan(planGomaFestivo(ctx, '2026-12-08'));
    assert.equal(fe.confirmar, '¿Dar de baja el festivo «La Inmaculada» (8 dic 2026)? También se anula su guardia (PIO (Clara Roig Pujol)). No se borra: queda en el historial.');
    // Restaurar tras la goma: alta del festivo y su guardia (por fecha; ids nuevos).
    assert.deepEqual(fe.inversa, [
      { k: 'festivo', fecha: '2026-12-08', nombre: 'La Inmaculada', ambito: 'LOCAL' },
      { k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'PIO', persona: CLARA, estado: C },
    ]);
    assert.match(aviso(planGomaFestivo(ctx, '2026-12-09')), /no es festivo/);
    const sinGuardia = ctx.festivo('2026-08-31');
    assert.ok(sinGuardia);
    assert.equal(restaurarFestivo(sinGuardia).length, 1);
  });
});

describe('Año: selector de guardia y apoyo de la semana', () => {
  const a = nuevo();
  const ctx = ctxDe(a);
  test('personas de la farmacia de alta ese fin de semana; guardar con apoyo; mismas reglas', () => {
    const g = candidatasSemana(fichasDe(a), 'RITA', '2027-01-04', 'guardia');
    assert.ok(g.length > 0 && g.every((t) => t.farmacia === 'RITA'));
    assert.deepEqual(candidatasSemana(fichasDe(a), 'OTRA', '2027-01-04', 'guardia'), []);
    // TA4-4: con la farmacia del selector y el estado (lo creado a mano, CONFIRMADO).
    const p = plan(planSemanaElegida(ctx, '2027-01-04', 'RITA', LAURA, MARTA));
    assert.deepEqual(p.op, { k: 'semana', lunes: '2027-01-04', farmacia: 'RITA', guardia: LAURA, apoyo: MARTA, estado: 'CONFIRMADO' });
    assert.equal(p.texto, 'Guardia RITA: Laura Serra Coll · apoyo Marta Vila Soler, semana 4–10 ene 2027');
    assert.match(aviso(planSemanaElegida(ctx, '2027-01-04', 'RITA', LAURA, LAURA)), /otra persona/);
    assert.match(aviso(planSemanaElegida(ctx, '2027-01-04', 'RITA', LAURA, AINA)), /tiene que ser de RITA/);
    assert.match(plan(planSemanaElegida(ctx, '2026-11-09', 'RITA', LAURA, null)).confirmar ?? '', /es de PIO/);
    assert.match(aviso(planSemanaElegida(ctx, '2026-11-09', 'PIO', TITULAR_PIO, AINA)), /ya está así/);
  });
});

describe('Marcas del calendario (capa superpuesta) y peticiones', () => {
  const a = nuevo();
  test('G toda la semana (lunes a domingo), A el sábado, GF en el festivo; días OTRA', () => {
    const m = marcasGuardia(a.guardiasTa3.vista('2026-11-01', '2026-12-31'));
    for (let d = 9; d <= 15; d++) {
      const f = `2026-11-${String(d).padStart(2, '0')}`;
      assert.deepEqual([m.de(TITULAR_PIO, f)?.guardia, m.de(TITULAR_PIO, f)?.lunes], ['PIO', '2026-11-09'], f);
    }
    assert.equal(m.de(TITULAR_PIO, '2026-11-16')?.guardia ?? null, null);
    assert.equal(m.de(AINA, '2026-11-14')?.apoyo, 'PIO');
    assert.equal(m.de(AINA, '2026-11-13'), undefined);
    assert.equal(m.de(CLARA, '2026-12-08')?.festivo, 'PIO');
    assert.ok(['2026-12-14', '2026-12-17', '2026-12-20'].every((f) => m.otra.has(f)));
    assert.ok(!m.otra.has('2026-12-21'));
    assert.deepEqual(marcasGuardia(null).otra.size, 0);
  });
  test('cada operación va a una ruta de escritura admitida (PUT/POST, nunca DELETE); anular exige confirmar', () => {
    const ops: OpGuardia[] = [
      { k: 'semana', lunes: '2027-01-04', farmacia: 'PIO', guardia: AINA, apoyo: null }, { k: 'semana', lunes: '2027-01-04', farmacia: 'OTRA', guardia: null, apoyo: null },
      { k: 'anular_semana', lunes: '2027-01-04' }, { k: 'festivo', fecha: '2027-03-19', nombre: 'Sant Josep', ambito: 'LOCAL' },
      { k: 'anular_festivo', fecha: '2027-03-19' }, { k: 'guardia_festivo', fecha: '2027-03-19', farmacia: 'OTRA', persona: null },
      { k: 'anular_guardia_festivo', fecha: '2027-03-19' },
    ];
    for (const op of ops) {
      const p = peticionGuardia(op);
      assert.ok(esEscrituraRrhh(p.metodo, p.ruta), `${p.metodo} ${p.ruta}`);
      if (op.k.startsWith('anular')) assert.deepEqual(p.cuerpo, { confirmar: true });
    }
    assert.deepEqual(peticionGuardia(ops[1]).cuerpo, { farmacia: 'OTRA' });
    assert.deepEqual(peticionGuardia(ops[0]).cuerpo, { farmacia: 'PIO', persona_guardia_id: AINA, persona_apoyo_sabado_id: null });
    for (const [m, u] of [['DELETE', '/api/rrhh/guardias/2027-01-04'], ['PUT', '/api/rrhh/guardias/2027-01-05x/anular'], ['PUT', '/api/rrhh/festivos/2027-01-01/guardia/borrar']]) {
      assert.equal(esEscrituraRrhh(m, u), false, `${m} ${u}`);
    }
  });
});

describe('TA4: Guardia festiva de un día (farmacia, persona y nombre del festivo)', () => {
  const a = nuevo();
  const ctx = ctxDe(a);
  test('día sin festivo: crea el festivo (nombre escrito o «Festivo») y después la guardia; deshacer = dar de baja el festivo', () => {
    const p = plan(planGuardiaFestiva(ctx, '2027-01-06', 'RITA', MARTA, ' Reis '));
    assert.deepEqual(p.previas, [{ k: 'festivo', fecha: '2027-01-06', nombre: 'Reis', ambito: 'LOCAL' }]);
    assert.deepEqual(p.op, { k: 'guardia_festivo', fecha: '2027-01-06', farmacia: 'RITA', persona: MARTA, estado: 'CONFIRMADO' });
    assert.deepEqual(p.inversa, [{ k: 'anular_festivo', fecha: '2027-01-06' }]);
    assert.equal(p.texto, 'Guardia festiva RITA (Marta Vila Soler): Reis (6 ene 2027)');
    const sin = plan(planGuardiaFestiva(ctx, '2027-01-06', 'OTRA', AINA, ''));
    assert.deepEqual([sin.previas?.[0], sin.op], [{ k: 'festivo', fecha: '2027-01-06', nombre: NOMBRE_FESTIVO_POR_DEFECTO, ambito: 'LOCAL' },
      { k: 'guardia_festivo', fecha: '2027-01-06', farmacia: 'OTRA', persona: null, estado: 'CONFIRMADO' }]); // OTRA nunca lleva persona
  });
  test('día festivo (8 dic, PIO Clara): mismo nombre → solo la guardia (deshacer = la anterior); otro nombre → anular + crear el festivo', () => {
    const p = plan(planGuardiaFestiva(ctx, '2026-12-08', 'PIO', ELENA, 'La Inmaculada'));
    assert.equal(p.previas, undefined);
    assert.deepEqual(p.inversa, [{ k: 'guardia_festivo', fecha: '2026-12-08', farmacia: 'PIO', persona: CLARA, estado: 'CONFIRMADO' }]);
    const r = plan(planGuardiaFestiva(ctx, '2026-12-08', 'PIO', ELENA, 'Immaculada'));
    assert.deepEqual(r.previas, [{ k: 'anular_festivo', fecha: '2026-12-08' }, { k: 'festivo', fecha: '2026-12-08', nombre: 'Immaculada', ambito: ctx.festivo('2026-12-08')?.ambito }]);
    assert.deepEqual(r.inversa.slice(0, 2), [{ k: 'anular_festivo', fecha: '2026-12-08' }, { k: 'festivo', fecha: '2026-12-08', nombre: 'La Inmaculada', ambito: ctx.festivo('2026-12-08')?.ambito }]);
    assert.match(aviso(planGuardiaFestiva(ctx, '2026-12-08', 'PIO', CLARA, '')), /ya tiene esa guardia festiva/);
  });
  test('PIO/RITA sin persona = por asignar (TA4-4); avisos: persona de otra farmacia o no de alta, nombre demasiado largo', () => {
    const pa = plan(planGuardiaFestiva(ctx, '2027-01-06', 'PIO', null, ''));
    assert.deepEqual(pa.op, { k: 'guardia_festivo', fecha: '2027-01-06', farmacia: 'PIO', persona: null, estado: 'CONFIRMADO' });
    assert.equal(pa.texto, 'Guardia festiva PIO (por asignar): Festivo (6 ene 2027)');
    assert.match(aviso(planGuardiaFestiva(ctx, '2027-01-06', 'PIO', MARTA, '')), /no es de PIO/);
    assert.match(aviso(planGuardiaFestiva(ctx, '2027-01-06', 'RITA', LAURA, 'x'.repeat(61))), /Máximo 60 caracteres/);
    assert.deepEqual(candidatasFestiva(fichasDe(a), 'OTRA', '2027-01-06'), []);
    assert.ok(candidatasFestiva(fichasDe(a), 'RITA', '2027-01-06').every((t) => t.farmacia === 'RITA'));
  });
  test('popup: «6/1 Reis · Guardia festiva: RITA · Raquel»; OTRA y sin asignar', () => {
    const p = { id: 'x', nombre: 'Raquel', farmacia: 'RITA' as const, iniciales: 'R' };
    assert.equal(textoGuardiaFestiva({ fecha: '2027-01-06', nombre: 'Reis', guardia: { farmacia: 'RITA', persona: p } }), '6/1 Reis · Guardia festiva: RITA · Raquel');
    assert.equal(textoGuardiaFestiva({ fecha: '2027-01-06', nombre: 'Reis', guardia: { farmacia: 'OTRA', persona: null } }), '6/1 Reis · Guardia festiva: Otra farmacia');
    assert.equal(textoGuardiaFestiva({ fecha: '2027-12-25', nombre: 'Nadal', guardia: null }), '25/12 Nadal · Guardia festiva: sin asignar');
  });
  test('ida y vuelta por la API: crear (con festivo nuevo), editar, anular y deshacer todo deja todo como estaba', async () => {
    const b = nuevo();
    const app = Fastify();
    registrarRrhh(app, { modo: 'FIXTURES', quien: 'Marc', adaptador: b, sesionValida: () => true });
    await app.ready();
    const W = { host: '127.0.0.1:4747', origin: 'http://127.0.0.1:4747', 'content-type': 'application/json' };
    const aplicar = async (op: OpGuardia) => {
      const q = peticionGuardia(op);
      const r = await app.inject({ method: q.metodo, url: q.ruta, headers: W, payload: JSON.stringify(q.cuerpo) });
      assert.ok(r.statusCode === 200 || r.statusCode === 201, `${q.ruta}: ${r.body}`);
    };
    const vista = () => vistaSinIds(b);
    const inicio = vista();
    const pila: PlanGuardia[] = [];
    const hacer = async (r: ResultadoPlan) => { const p = plan(r); for (const op of [...(p.previas ?? []), p.op]) await aplicar(op); pila.push(p); };
    await hacer(planGuardiaFestiva(ctxDe(b), '2027-01-06', 'RITA', MARTA, 'Reis'));
    assert.deepEqual([ctxDe(b).festivo('2027-01-06')?.nombre, ctxDe(b).festivo('2027-01-06')?.guardia?.persona?.id], ['Reis', MARTA]);
    await hacer(planGuardiaFestiva(ctxDe(b), '2027-01-06', 'OTRA', null, 'Reis')); // editar: pasa a OTRA
    const gOtra = ctxDe(b).festivo('2027-01-06')?.guardia;
    assert.deepEqual([gOtra?.farmacia, gOtra?.persona, gOtra?.estado], ['OTRA', null, 'CONFIRMADO']);
    await hacer(planGomaGuardiaFestivo(ctxDe(b), '2027-01-06')); // anular (no borra)
    assert.equal(ctxDe(b).festivo('2027-01-06')?.guardia, null);
    assert.ok(b.guardiasTa3.datos().guardiasFestivo.filter((g) => g.fecha === '2027-01-06').every((g) => g.anulada));
    while (pila.length) { const p = pila.pop() as PlanGuardia; for (const op of p.inversa) await aplicar(op); }
    assert.equal(vista(), inicio);
    await app.close();
  });
});

describe('Almacén FIXTURES: anular semana y guardia de festivo', () => {
  test('anula (no borra); la semana queda sin asignar y el festivo sigue', () => {
    const a = nuevo();
    const g = a.guardiasTa3;
    const s = g.anularSemana('2026-11-09');
    assert.equal(typeof s === 'object' && s.farmacia, null);
    assert.ok(g.datos().semanas.some((x) => x.lunes === '2026-11-09' && x.anulada));
    assert.equal(g.anularSemana('2026-11-09'), 'SIN_GUARDIA');
    const f = g.anularGuardiaFestivo('2026-12-08');
    assert.deepEqual(typeof f === 'object' && [f.nombre, f.guardia], ['La Inmaculada', null]);
    assert.equal(g.anularGuardiaFestivo('2026-12-08'), 'SIN_GUARDIA');
    assert.equal(g.anularGuardiaFestivo('2026-12-09'), 'SIN_FESTIVO');
  });
});

describe('Ida y vuelta por la API (FIXTURES): cada herramienta y deshacer en orden inverso deja todo como estaba', async () => {
  const a = nuevo();
  const app = Fastify();
  registrarRrhh(app, { modo: 'FIXTURES', quien: 'Marc', adaptador: a, sesionValida: () => true });
  await app.ready();
  after(() => app.close());
  const W = { host: '127.0.0.1:4747', origin: 'http://127.0.0.1:4747', 'content-type': 'application/json' };
  const aplicar = async (op: OpGuardia) => {
    const p = peticionGuardia(op);
    const r = await app.inject({ method: p.metodo, url: p.ruta, headers: W, payload: JSON.stringify(p.cuerpo) });
    assert.ok(r.statusCode === 200 || r.statusCode === 201, `${p.ruta}: ${r.body}`);
  };
  const pila: PlanGuardia[] = [];
  const hacer = async (r: ResultadoPlan) => { const p = plan(r); await aplicar(p.op); pila.push(p); };
  const vista = () => vistaSinIds(a);

  test('guardia, apoyo, OTRA, festivo + guardia de festivo, goma de G, A, GF y festivo; deshacer todo', async () => {
    const inicio = vista();
    await hacer(planGuardia(ctxDe(a), LAURA, '2027-01-05'));
    await hacer(planApoyo(ctxDe(a), MARTA, '2027-01-09'));
    await hacer(planGuardia(ctxDe(a), CLARA, '2026-11-10')); // sustituye al titular, conserva a Aina de apoyo
    await hacer(planOtra(ctxDe(a), '2027-01-12'));
    await hacer(planFestivo(ctxDe(a), '2027-03-19', 'Sant Josep', 'AUTONOMICO'));
    await hacer(planGuardia(ctxDe(a), LAURA, '2027-03-19'));
    await hacer(planGomaApoyo(ctxDe(a), '2027-01-04'));
    await hacer(planGomaSemana(ctxDe(a), '2026-11-09'));
    await hacer(planGomaGuardiaFestivo(ctxDe(a), '2026-12-08'));
    await hacer(planGomaFestivo(ctxDe(a), '2027-03-19'));
    const c = ctxDe(a);
    assert.deepEqual([c.semana('2027-01-04')?.guardia?.id, c.semana('2027-01-04')?.apoyo, c.semana('2027-01-11')?.farmacia], [LAURA, null, 'OTRA']);
    assert.deepEqual([c.semana('2026-11-09')?.farmacia, c.festivo('2026-12-08')?.guardia, c.festivo('2027-03-19')], [null, null, undefined]);
    assert.notEqual(vista(), inicio);
    // Deshacer en orden inverso (como la pila del calendario).
    while (pila.length) { const p = pila.pop() as PlanGuardia; for (const op of p.inversa) await aplicar(op); }
    assert.equal(vista(), inicio);
    // El festivo restaurado y luego dado de baja: nada se borró (todas las filas siguen, anuladas).
    assert.ok(a.guardiasTa3.datos().festivos.filter((f) => f.fecha === '2027-03-19').every((f) => f.anulado));
  });
});

// ---------------------------------------------------------------------------
// TA4-4: guardia por asignar, estado PLANIFICADO / CONFIRMADO y deshacer por registro (migración 41)
// ---------------------------------------------------------------------------

describe('TA4-4: por asignar, estado y deshacer por registro (API FIXTURES)', async () => {
  const a = nuevo();
  const app = Fastify();
  registrarRrhh(app, { modo: 'FIXTURES', quien: 'Marc', adaptador: a, sesionValida: () => true });
  await app.ready();
  after(() => app.close());
  const W = { host: '127.0.0.1:4747', origin: 'http://127.0.0.1:4747', 'content-type': 'application/json' };
  const enviar = async (op: OpGuardia) => {
    const q = peticionGuardia(op);
    return app.inject({ method: q.metodo, url: q.ruta, headers: W, payload: JSON.stringify(q.cuerpo) });
  };
  const ok = async (op: OpGuardia): Promise<RespuestaOp> => {
    const r = await enviar(op);
    assert.ok(r.statusCode === 200 || r.statusCode === 201, `${op.k}: ${r.body}`);
    return r.json() as RespuestaOp;
  };
  const sem = (r: RespuestaOp) => r as SemanaGuardiaVista;
  const fes = (r: RespuestaOp) => r as FestivoVista;

  test('semana y guardia festiva de PIO por asignar: la farmacia sola, sin horas para nadie; marca «por asignar»', async () => {
    const s = sem(await ok({ k: 'semana', lunes: '2027-01-04', farmacia: 'PIO', guardia: null, apoyo: ELENA, estado: 'PLANIFICADO' }));
    assert.deepEqual([s.farmacia, s.guardia, s.apoyo?.id, s.estado, s.horas_guardia], ['PIO', null, ELENA, 'PLANIFICADO', 0]);
    const m = marcasGuardia(a.guardiasTa3.vista('2027-01-01', '2027-01-31'));
    assert.deepEqual(m.porAsignar.get('2027-01-06'), { farmacia: 'PIO', estado: 'PLANIFICADO', festivo: false });
    assert.equal(m.de(ELENA, '2027-01-09')?.estado, 'PLANIFICADO'); // el apoyo sí es de Elena
    await ok({ k: 'festivo', fecha: '2027-01-06', nombre: 'Reis', ambito: 'LOCAL' });
    const f = fes(await ok({ k: 'guardia_festivo', fecha: '2027-01-06', farmacia: 'PIO', persona: null }));
    assert.deepEqual([f.guardia?.farmacia, f.guardia?.persona, f.guardia?.estado], ['PIO', null, 'CONFIRMADO']); // a mano: CONFIRMADO
    assert.match(textoGuardiaFestiva(f), /PIO · persona por asignar/);
    assert.equal(marcasGuardia(a.guardiasTa3.vista('2027-01-01', '2027-01-31')).porAsignar.get('2027-01-06')?.festivo, true);
    // Sin persona no computa a nadie: Aina (guardia de PIO) no suma esa semana ni ese festivo.
    const r = a.guardiasTa3.resumenPersona(AINA, 2027);
    assert.deepEqual([r.semanas_guardia, r.festivos_guardia], [0, 0]);
  });

  test('apoyo = guardia: rechazado (400) sin guardar', async () => {
    const r = await enviar({ k: 'semana', lunes: '2027-01-11', farmacia: 'PIO', guardia: AINA, apoyo: AINA });
    assert.equal(r.statusCode, 400, r.body);
    assert.equal(ctxDe(a).semana('2027-01-11')?.farmacia, null);
  });

  test('cambio de estado en los dos sentidos: la misma fila (mismo id); avisos si ya está así', async () => {
    const antes = ctxDe(a).semana('2026-11-09');
    const p = sem(await ok(plan(planEstadoSemana(ctxDe(a), '2026-11-09', 'PLANIFICADO')).op));
    assert.deepEqual([p.id, p.estado, p.guardia?.id], [antes?.id, 'PLANIFICADO', TITULAR_PIO]);
    const c = sem(await ok(plan(planEstadoSemana(ctxDe(a), '2026-11-09', 'CONFIRMADO')).op));
    assert.deepEqual([c.id, c.estado], [antes?.id, 'CONFIRMADO']);
    assert.match(aviso(planEstadoSemana(ctxDe(a), '2026-11-09', 'CONFIRMADO')), /ya está confirmada/);
    const gAntes = ctxDe(a).festivo('2026-12-08')?.guardia;
    const pf = plan(planEstadoFestivo(ctxDe(a), '2026-12-08', 'PLANIFICADO'));
    assert.deepEqual(pf.inversa, [{ k: 'estado_guardia_festivo', fecha: '2026-12-08', estado: 'CONFIRMADO' }]);
    const f = fes(await ok(pf.op));
    assert.deepEqual([f.guardia?.id, f.guardia?.estado, f.guardia?.persona?.id], [gAntes?.id, 'PLANIFICADO', CLARA]);
    const f2 = fes(await ok(plan(planEstadoFestivo(ctxDe(a), '2026-12-08', 'CONFIRMADO')).op));
    assert.deepEqual([f2.guardia?.id, f2.guardia?.estado], [gAntes?.id, 'CONFIRMADO']);
    // En el selector, mismas personas y otro estado = solo el estado.
    assert.equal(plan(planSemanaElegida(ctxDe(a), '2026-11-09', 'PIO', TITULAR_PIO, AINA, 'PLANIFICADO')).op.k, 'estado_semana');
    assert.match(aviso(planEstadoSemana(ctxDe(a), '2027-01-18', 'CONFIRMADO')), /no tiene guardia/);
  });

  test('confirmar todo el año: vista previa con las planificadas; confirmar y deshacer', async () => {
    await ok({ k: 'estado_semana', lunes: '2026-11-16', estado: 'PLANIFICADO' });
    await ok({ k: 'estado_guardia_festivo', fecha: '2026-12-25', estado: 'PLANIFICADO' });
    const p = planConfirmarAnio(a.guardiasTa3.vista('2026-01-01', '2026-12-31'), 2026);
    assert.deepEqual([p.semanas.map((s) => s.lunes), p.festivos.map((f) => f.fecha)], [['2026-11-16'], ['2026-12-25']]);
    assert.equal(p.texto, 'Confirmadas las guardias 2026: 1 semana y 1 guardia festiva');
    for (const x of p.pasos) await ok(x.op);
    assert.equal(planConfirmarAnio(a.guardiasTa3.vista('2026-01-01', '2026-12-31'), 2026).pasos.length, 0);
    for (const x of [...p.pasos].reverse()) await ok(x.inversa);
    assert.equal(planConfirmarAnio(a.guardiasTa3.vista('2026-01-01', '2026-12-31'), 2026).pasos.length, 2);
    // La semana de 2027 por asignar (planificada) no entra en 2026.
    assert.deepEqual(planConfirmarAnio(a.guardiasTa3.vista('2027-01-01', '2027-12-31'), 2027).semanas.map((s) => s.lunes), ['2027-01-04']);
  });

  test('deshacer por registro: sin cambios se deshace; cambiado después (estado o edición) → MODIFICADO_DESPUES y no se toca', async () => {
    // a) Sin cambios: se anula la fila creada (la de su id).
    const pa = plan(planGuardia(ctxDe(a), LAURA, '2027-01-19'));
    const ra = await ok(pa.op);
    const ia = inversaConRegistro([pa.op], [ra], pa.inversa);
    assert.deepEqual(ia, [{ k: 'anular_semana', lunes: '2027-01-18',
      esperado: { id: sem(ra).id, farmacia: 'RITA', persona_guardia_id: LAURA, persona_apoyo_sabado_id: null, estado: 'CONFIRMADO' } }]);
    assert.deepEqual(peticionGuardia(ia[0]).cuerpo, { confirmar: true, esperado: ia[0].k === 'anular_semana' && ia[0].esperado });
    assert.equal(sem(await ok(ia[0])).farmacia, null);
    // b) Cambiado de estado después: no se deshace.
    const pb = plan(planGuardia(ctxDe(a), LAURA, '2027-01-26'));
    const ib = inversaConRegistro([pb.op], [await ok(pb.op)], pb.inversa);
    await ok({ k: 'estado_semana', lunes: '2027-01-25', estado: 'PLANIFICADO' });
    const rb = await enviar(ib[0]);
    assert.deepEqual([rb.statusCode, rb.json().error], [409, 'MODIFICADO_DESPUES']);
    assert.deepEqual([ctxDe(a).semana('2027-01-25')?.guardia?.id, ctxDe(a).semana('2027-01-25')?.estado], [LAURA, 'PLANIFICADO']);
    // c) Editada después (id nuevo): tampoco.
    const pc = plan(planGuardia(ctxDe(a), LAURA, '2027-02-02'));
    const ic = inversaConRegistro([pc.op], [await ok(pc.op)], pc.inversa);
    await ok(plan(planGuardia(ctxDe(a), MARTA, '2027-02-02')).op);
    assert.equal((await enviar(ic[0])).statusCode, 409);
    assert.equal(ctxDe(a).semana('2027-02-01')?.guardia?.id, MARTA);
    // Guardia festiva con festivo nuevo: el festivo se anula solo si su guardia es la creada.
    const pf = plan(planGuardiaFestiva(ctxDe(a), '2027-02-10', 'RITA', MARTA, 'Prova'));
    const ops = [...(pf.previas ?? []), pf.op];
    const resp: RespuestaOp[] = [];
    for (const op of ops) resp.push(await ok(op));
    const inf = inversaConRegistro(ops, resp, pf.inversa);
    const gf = fes(resp[1]).guardia;
    assert.deepEqual(inf, [{ k: 'anular_festivo', fecha: '2027-02-10',
      esperado: { id: fes(resp[1]).id, guardia: { id: gf?.id, farmacia: 'RITA', persona_id: MARTA, estado: 'CONFIRMADO' } } }]);
    await ok({ k: 'estado_guardia_festivo', fecha: '2027-02-10', estado: 'PLANIFICADO' });
    const rf = await enviar(inf[0]);
    assert.deepEqual([rf.statusCode, rf.json().error], [409, 'MODIFICADO_DESPUES']);
    assert.equal(ctxDe(a).festivo('2027-02-10')?.nombre, 'Prova');
  });

  test('pila con registro: crear, editar y goma (semana y festiva); deshacer todo en orden reancla los ids restaurados y deja todo como estaba', async () => {
    const inicio = vistaSinIds(a);
    const pila: OpGuardia[][] = [];
    const hacer = async (r: ResultadoPlan) => {
      const p = plan(r);
      const ops = [...(p.previas ?? []), p.op];
      const resp: RespuestaOp[] = [];
      for (const op of ops) resp.push(await ok(op));
      pila.push(inversaConRegistro(ops, resp, p.inversa));
    };
    await hacer(planGuardiaFestiva(ctxDe(a), '2027-03-01', 'PIO', AINA, 'Prova 2'));
    await hacer(planGuardiaFestiva(ctxDe(a), '2027-03-01', 'OTRA', null, 'Prova 2'));
    await hacer(planGomaGuardiaFestivo(ctxDe(a), '2027-03-01'));
    await hacer(planGuardia(ctxDe(a), LAURA, '2027-03-09'));
    await hacer(planGuardia(ctxDe(a), MARTA, '2027-03-09'));
    await hacer(planGomaSemana(ctxDe(a), '2027-03-08'));
    while (pila.length) {
      const inv = pila.pop() as OpGuardia[];
      const aplicados: { op: OpGuardia; respuesta: RespuestaOp }[] = [];
      for (const op of inv) {
        const r = await enviar(op);
        assert.ok(r.statusCode === 200 || r.statusCode === 201, `${op.k}: ${r.body}`); // nunca «modificado después»
        aplicados.push({ op, respuesta: r.json() as RespuestaOp });
      }
      for (let i = 0; i < pila.length; i++) pila[i] = reanclarEsperados(pila[i], aplicados);
    }
    assert.equal(vistaSinIds(a), inicio);
    // Valores distintos: no se reancla (seguirá saliendo «modificado después»).
    const esperado = { id: 'x', farmacia: 'PIO' as const, persona_guardia_id: AINA, persona_apoyo_sabado_id: null, estado: 'CONFIRMADO' as const };
    const otra = { lunes: '2027-03-08', domingo: '2027-03-14', id: 'y', farmacia: 'PIO' as const, guardia: null, apoyo: null, estado: 'CONFIRMADO' as const, horas_guardia: 0, horas_apoyo: 0, festivos: [] };
    const op: OpGuardia = { k: 'anular_semana', lunes: '2027-03-08', esperado };
    assert.deepEqual(reanclarEsperados([op], [{ op: { k: 'semana', lunes: '2027-03-08', farmacia: 'PIO', guardia: null, apoyo: null }, respuesta: otra }]), [op]);
    assert.deepEqual(reanclarEsperados([op], [{ op: { k: 'semana', lunes: '2027-03-08', farmacia: 'PIO', guardia: AINA, apoyo: null },
      respuesta: { ...otra, guardia: { id: AINA, nombre: 'Aina', farmacia: 'PIO', iniciales: 'AB' } } }]), [{ ...op, esperado: { ...esperado, id: 'y' } }]);
  });

  test('vuelta atrás fallida: texto de lo creado (tipo, fecha, farmacia/persona y estado)', () => {
    const c = ctxDe(a);
    assert.equal(textoCreado({ k: 'semana', lunes: '2027-01-04', farmacia: 'PIO', guardia: null, apoyo: null, estado: 'PLANIFICADO' }, c),
      'Semana 4–10 ene 2027 · PIO (por asignar) · planificada');
    assert.equal(textoCreado({ k: 'guardia_festivo', fecha: '2027-01-06', farmacia: 'RITA', persona: MARTA }, c), 'Guardia festiva 6 ene 2027 · RITA (Marta Vila Soler)');
    assert.equal(textoCreado({ k: 'festivo', fecha: '2027-01-06', nombre: 'Reis', ambito: 'LOCAL' }, c), 'Festivo 6 ene 2027 · Reis');
    assert.equal(textoCreado({ k: 'anular_semana', lunes: '2027-01-04' }, c), null);
  });
});
