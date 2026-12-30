// M56B (migraciones 56B y 57, contrato de VERDE docs/web/CONTRATO_ABONOS_56B_57.md): abonos de Dermofarm aplicados a su
// cargo del día. Decisiones de Pío (28/12/2026): 1) neto negativo fuera del saldo hasta revisarlo, aviso naranja;
// 2) totales en neto con línea aparte de abonos; 3) avisos de reasignación en Vencimientos e Inicio hasta que vence el
// cargo afectado, sin «visto»; 4) abonos sin cargo en gris (cf_abonos_aplicacion_pendiente). Excepción: solo la función
// public.cf_abonos_aplicacion(). Neto negativo: cargo y abonos del día fuera. Variante dto/m56_abonos.json (ficticia).
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  CONSULTAS, CONSULTAS_BANCO_F2, CONSULTAS_POR_BLOQUE, FUNCIONES_BD_PERMITIDAS, OBJETOS_PERMITIDOS, aAbonoMotor, aAvisoAbono, avisoAbonoVisible,
  construir, idFilaAbono, type Fila, type Filas, type InicioDTO, type VencimientosDTO,
} from '../contrato.ts';
import { DIR_DTO } from '../adaptador_fixtures.ts';
import { construirPantalla, crearAlmacenPagos, prepararMarcas, textoEstadoPago, totalGeneral, type FilaVencimientoPago } from '../pagos/pagos.ts';
import { resumenPeriodo, textoSinTotal } from '../pagos/calendario.ts';
import { leerSemillaPagos } from '../pagos/rutas.ts';
import { CONFIG_CASHFLOW, calcularCashflow, type VencimientoCashflow } from '../cashflow/cashflow.ts';
import { diagnosticoVencimientosCashflow } from '../cashflow/lectura_real.ts';
import { leerSemillaCashflow, vencimientoCashflow, vencimientosCashflow } from '../cashflow/rutas.ts';
import { CIF_FILA_FIXTURES } from '../cashflow/cif_fila.ts';

const dto = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const M56 = dto<{ inicio: InicioDTO; vencimientos: VencimientosDTO }>('m56_abonos.json');
const BASE = dto<VencimientosDTO>('vencimientos.json');
const HOY = leerSemillaPagos().hoy;
const DF1 = 'f0000000-0000-4000-8000-000000000015';
const DF3 = 'f0000000-0000-4000-8000-000000000017';
const A1 = 'f0000000-0000-4000-8000-000000000018';
const A2 = 'f0000000-0000-4000-8000-000000000019';
const pantalla = (d: VencimientosDTO) => construirPantalla(d, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: HOY, modo: 'FIXTURES' });

// Filas de las consultas de la variante (las que entrega el generador a construir.vencimientos).
const fila = (r: Fila) => r;
const destino = (...xs: [string, string][]) => xs.map(([factura_id, numero]) => ({ factura_id, numero }));

describe('M56B: consultas y lista cerrada', () => {
  test('solo cf_lectura lee: 3 vistas + la función cf_abonos_aplicacion(), declaradas y en la lista cerrada', () => {
    for (const o of ['cf_vencimientos_con_abonos', 'cf_abonos_aplicacion_pendiente', 'cf_abonos_avisos', 'cf_abonos_aplicacion']) assert.ok(OBJETOS_PERMITIDOS.includes(o as never), o);
    // H10-4a (decisión de Pío, diseño B del 23/12): lista cerrada de 3 funciones de BD.
    assert.deepEqual([...FUNCIONES_BD_PERMITIDAS], ['cf_abonos_aplicacion', 'cf_cashflow_ocurrencias', 'cf_cashflow_fechas_recurrente']);
    assert.match(CONSULTAS.abonos_aplicacion.sql, /from public\.cf_abonos_aplicacion\(\) a/);
    for (const n of ['vencimientos_con_abonos', 'abonos_aplicacion', 'abonos_pendientes', 'abonos_avisos'] as const) {
      assert.match(CONSULTAS[n].sql, /\$1/);
      assert.match(CONSULTAS[n].sql, /cross join hab/);
    }
    // Ninguna otra consulta llama a una función de BD.
    for (const [n, c] of Object.entries(CONSULTAS)) {
      for (const m of c.sql.matchAll(/public\.(cf_[a-z_]+)\s*\(/g)) assert.equal(m[1], 'cf_abonos_aplicacion', n);
    }
  });

  test('bloques: Vencimientos lee la vista con abonos; Facturas, Conciliación y el detalle siguen con facturas_vencimientos', () => {
    // M55-web: más las cuatro del banco F2.
    assert.deepEqual(CONSULTAS_POR_BLOQUE.vencimientos, ['vencimientos_con_abonos', 'abonos_aplicacion', 'abonos_pendientes', 'abonos_avisos', ...CONSULTAS_BANCO_F2]);
    assert.ok(CONSULTAS_POR_BLOQUE.inicio.includes('abonos_avisos') && CONSULTAS_POR_BLOQUE.inicio.includes('vencimientos'));
    for (const b of ['facturas', 'conciliacionBandeja'] as const) assert.ok(!CONSULTAS_POR_BLOQUE[b].includes('vencimientos_con_abonos'), b);
  });
});

describe('M56B: contrato (construir.vencimientos)', () => {
  test('juego base sin abonos: neto = bruto, sin avisos ni campos nuevos (variante al día: fixtures:check)', () => {
    assert.ok(!BASE.vencimientos.some((v) => 'origen' in v || 'cargo_con_abonos' in v || 'abono_neto_negativo' in v));
    assert.equal('abonos_dermofarm' in BASE, false);
  });

  test('fila de abono: id sintético, sin orden, sentido ABONO negativo, el día del cargo; cargo con el neto del motor', () => {
    const a1 = M56.vencimientos.vencimientos.find((v) => v.factura_id === A1);
    assert.ok(a1);
    assert.deepEqual([a1.vencimiento_id, a1.orden, a1.sentido, a1.importe, a1.fecha_vencimiento, a1.origen],
      [idFilaAbono(A1), null, 'ABONO', -120, '2026-12-10', 'APLICACION_ABONO']);
    assert.equal(a1.abono_aplicado?.estado, 'CALCULADA');
    const c1 = M56.vencimientos.vencimientos.find((v) => v.factura_id === DF1);
    assert.deepEqual(c1?.cargo_con_abonos, { estado: 'CALCULADA', neto_cargo: 380, abonos: 1,
      facturas_destino: destino([DF1, 'DF-FIC-0001'], ['f0000000-0000-4000-8000-000000000016', 'DF-FIC-0002']) });
    // El abono no se cuenta dos veces: una sola fila por abono que resta; los que no restan no tienen fila.
    assert.equal(M56.vencimientos.vencimientos.filter((v) => v.origen === 'APLICACION_ABONO').length, 2);
  });

  test('neto negativo: el cargo y su abono marcados (cargo y abonos del día)', () => {
    const neg = M56.vencimientos.vencimientos.filter((v) => v.abono_neto_negativo === true);
    assert.deepEqual(neg.map((v) => v.factura_id).sort(), [DF3, A2].sort());
    assert.equal(neg.find((v) => v.factura_id === DF3)?.cargo_con_abonos?.neto_cargo, -50);
  });

  test('no restan: REVISION y SIN_FACTURA_PENDIENTE aparte (nunca pagos ni restas)', () => {
    const nr = M56.vencimientos.abonos_dermofarm?.no_restan ?? [];
    assert.deepEqual(nr.map((x) => [x.estado, x.importe_abono, x.fecha_aplicacion]), [['REVISION', -40, '2026-12-20'], ['SIN_FACTURA_PENDIENTE', -25, null]]);
  });

  // Falla cerrado. M55-web: sin las vistas del banco F2 (no desplegado), como el juego base.
  const g = generarFilas();
  const cv = (f: Filas) => construir.vencimientos(f, '2026-11-02T08:00:00+00:00', CONSULTAS_BANCO_F2);
  test('falla cerrado: estado u origen desconocido, abono sin fila en el motor, incoherencias, sin cargo', () => {
    const casos: [string, Filas][] = [
      ['origen', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r) => (r.origen === 'APLICACION_ABONO' ? { ...r, origen: 'OTRO' } : r)) }],
      ['estado vista', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r) => (r.origen === 'APLICACION_ABONO' ? { ...r, estado_aplicacion: 'REVISION' } : r)) }],
      ['estado motor', { ...g, abonos_aplicacion: g.abonos_aplicacion.map((r) => ({ ...r, estado: 'NUEVO' })) }],
      ['estado en VENCIMIENTO', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r, i) => (i === 0 ? { ...r, estado_aplicacion: 'CALCULADA' } : r)) }],
      ['sin motor', { ...g, abonos_aplicacion: g.abonos_aplicacion.filter((r) => r.abono_factura_id !== A1) }],
      ['fecha distinta', { ...g, abonos_aplicacion: g.abonos_aplicacion.map((r) => (r.abono_factura_id === A1 ? { ...r, fecha_aplicacion: '2026-12-11' } : r)) }],
      ['pendientes', { ...g, abonos_pendientes: [] }],
      ['importe positivo', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r) => (r.factura_id === A1 ? { ...r, importe: 120 } : r)) }],
      ['sin cargo', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.filter((r) => r.factura_id !== DF1 && r.factura_id !== 'f0000000-0000-4000-8000-000000000016') }],
      ['destino no válido', { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r) => (r.factura_id === A1 ? { ...r, facturas_destino: [{ numero: 'x' }] } : r)) }],
      ['neto en REVISION', { ...g, abonos_aplicacion: g.abonos_aplicacion.map((r) => (r.estado === 'REVISION' ? { ...r, neto_cargo: 1 } : r)) }],
    ];
    for (const [n, f] of casos) assert.throws(() => cv(f), Error, n);
    // Sin cambios: construye.
    assert.doesNotThrow(() => cv(g));
  });

  test('facturas_destino como texto jsonb (pg) o lista; FIJADA aceptada (reservada para la 55)', () => {
    const t = { ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map((r) => (r.facturas_destino ? { ...r, facturas_destino: JSON.stringify(r.facturas_destino) } : r)) };
    assert.deepEqual(cv(t).vencimientos, cv(g).vencimientos);
    const fij = (r: Fila) => (r.factura_id === A1 || r.abono_factura_id === A1 ? { ...r, ...(r.origen ? { estado_aplicacion: 'FIJADA' } : { estado: 'FIJADA' }) } : r);
    const d = cv({ ...g, vencimientos_con_abonos: g.vencimientos_con_abonos.map(fij), abonos_aplicacion: g.abonos_aplicacion.map(fij) });
    assert.equal(d.vencimientos.find((v) => v.factura_id === DF1)?.cargo_con_abonos?.estado, 'FIJADA');
  });
});

describe('M56B: avisos de reasignación', () => {
  test('visibles hasta que vence el cargo afectado (el más tardío de antes y después); sin «visto»', () => {
    const a = aAvisoAbono(fila({ historial_id: 1, abono_factura_id: A1, created_at: null, mensaje: 'm',
      estado_anterior: { estado: 'CALCULADA', fecha_aplicacion: '2026-12-20', facturas_destino: [] },
      estado_nuevo: JSON.stringify({ estado: 'REVISION', fecha_aplicacion: '2026-12-10', facturas_destino: [] }) }));
    assert.equal(a.visible_hasta, '2026-12-20');
    assert.equal(avisoAbonoVisible(a, '2026-12-20'), true);
    assert.equal(avisoAbonoVisible(a, '2026-12-21'), false);
    assert.throws(() => aAvisoAbono(fila({ historial_id: 1, abono_factura_id: A1, mensaje: 'm', estado_anterior: { estado: 'X' }, estado_nuevo: {} })));
  });

  test('Inicio: solo los visibles (uno); Vencimientos: los visibles con la fecha de la pantalla', () => {
    assert.deepEqual(M56.inicio.avisos_abonos?.map((a) => a.historial_id), [9002]);
    assert.equal(M56.inicio.avisos_abonos?.[0].mensaje.includes('DF-FIC-0001 + DF-FIC-0002'), true);
    const p = pantalla(M56.vencimientos);
    assert.deepEqual(p.abonos_dermofarm?.avisos.map((a) => a.historial_id), [9002]);
    assert.equal('abonos_dermofarm' in pantalla(BASE), false);
  });

  test('motor: los que no restan no llevan neto; los que restan, cargo', () => {
    assert.throws(() => aAbonoMotor(fila({ abono_factura_id: A1, importe_abono: -1, estado: 'CALCULADA', fecha_aplicacion: null, facturas_destino: [] })));
    assert.throws(() => aAbonoMotor(fila({ abono_factura_id: A1, importe_abono: -1, estado: 'SIN_FACTURA_PENDIENTE', fecha_aplicacion: '2026-12-01', facturas_destino: [] })));
    assert.equal(aAbonoMotor(fila({ abono_factura_id: A1, importe_abono: -1, estado: 'SIN_FACTURA_PENDIENTE', fecha_aplicacion: null, facturas_destino: [], neto_cargo: null })).estado, 'SIN_FACTURA_PENDIENTE');
  });
});

describe('M56B: Vencimientos (pagos y totales)', () => {
  const p = pantalla(M56.vencimientos);
  const de = (id: string) => p.filas.find((f) => f.factura_id === id) as FilaVencimientoPago;

  test('el abono aplicado no se marca; hereda el estado de su cargo', () => {
    assert.equal(de(A1).no_marcable, 'ABONO_APLICADO');
    assert.equal(de(A1).clave, null);
    assert.equal(de(A1).estado_pago, de(DF1).estado_pago);
    assert.equal(textoEstadoPago('PAGADO_MANUAL', 'ABONO', true), 'compensado con el pago del cargo');
    assert.deepEqual(prepararMarcas(new Map(p.filas.flatMap((f) => (f.clave ? [[f.clave, f] as const] : []))),
      { vencimientos: [{ factura_id: A1, orden: 1 }], fecha_pago: HOY, forma: null }), { ok: false, codigo: 'VENCIMIENTO_NO_ENCONTRADO' });
  });

  test('cargo pagado: el abono, compensado con la fecha de pago del cargo (al cashflow)', () => {
    const alm = crearAlmacenPagos(leerSemillaPagos());
    const venc = (id: string) => M56.vencimientos.vencimientos.filter((v) => v.factura_id === id);
    for (const id of [DF1, 'f0000000-0000-4000-8000-000000000016']) {
      const v = venc(id)[0];
      const r = alm.marcar([{ factura_id: id, vencimiento_orden: 1, fecha_pago: '2026-11-10', forma: 'TRANSFERENCIA', origen: 'MANUAL' }], 'prueba', () => v);
      assert.ok(Array.isArray(r), String(r));
    }
    const q = construirPantalla(M56.vencimientos, alm.fuente(), { hoy: HOY, modo: 'FIXTURES' });
    const a1 = q.filas.find((f) => f.factura_id === A1) as FilaVencimientoPago;
    assert.equal(a1.estado_pago, 'PAGADO_MANUAL');
    assert.equal(a1.fecha_pago_cargo, '2026-11-10');
    assert.equal(vencimientoCashflow(a1).fecha_pago, '2026-11-10');
  });

  test('totales en neto: el abono aplicado resta de su bloque; el neto negativo, fuera y contado', () => {
    const b = totalGeneral(pantalla(BASE).filas);
    const t = totalGeneral(p.filas);
    // +300 +200 −120 (CALCULADA); DF3 +100 y A2 −150 fuera (neto negativo).
    assert.equal(Math.round(((t.por_pagar.neto ?? 0) - (b.por_pagar.neto ?? 0)) * 100), 38000);
    assert.equal(t.abono_neto_negativo, 2);
    assert.equal(b.abono_neto_negativo, 0);
    const r = resumenPeriodo(p.filas, '2026-12-20', '2026-12-20');
    assert.deepEqual([r.total.neto, r.abono_neto_negativo, r.cuadra], [null, 2, true]);
    assert.deepEqual(textoSinTotal({ ...r, sin_importe: 0 }), { largo: 'neto negativo: revisar', corto: 'neto neg.' });
  });
});

describe('M56B: Cashflow', () => {
  const semilla = leerSemillaCashflow();
  const datos = { ...semilla, cif_fila: { disponible: true as const, filas: [...CIF_FILA_FIXTURES] } };
  const calc = (x: VencimientoCashflow[]) => calcularCashflow({ ...datos, config: CONFIG_CASHFLOW, vencimientos: x });

  test('neto negativo: cargo y abono fuera del cálculo (como sin ellos), en su bloque y en check:real solo su recuento', () => {
    const vs = vencimientosCashflow(construirPantalla(M56.vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: semilla.hoy, modo: 'FIXTURES' }), semilla);
    const neg = vs.filter((v) => v.abono_neto_negativo === true);
    assert.equal(neg.length, 2);
    const con = calc(vs);
    const sin = calc(vs.filter((v) => v.abono_neto_negativo !== true));
    assert.deepEqual(con.fuera.venc_abono_neto_negativo?.map((v) => v.factura_id).sort(), neg.map((v) => v.factura_id).sort());
    const limpio = (r: ReturnType<typeof calc>) => JSON.parse(JSON.stringify({ ...r, fuera: { ...r.fuera, venc_abono_neto_negativo: undefined } }));
    assert.deepEqual(limpio(con), limpio(sin));
    const d = diagnosticoVencimientosCashflow(con, vs);
    assert.equal(d.vencimientos_abono_neto_negativo, 2);
    assert.deepEqual({ ...d, vencimientos_abono_neto_negativo: undefined }, { ...diagnosticoVencimientosCashflow(sin, vs.filter((v) => v.abono_neto_negativo !== true)), vencimientos_abono_neto_negativo: undefined });
    assert.equal('venc_abono_neto_negativo' in calc(vs.filter((v) => v.abono_neto_negativo !== true)).fuera, false);
  });

  test('abono aplicado: marca abono_aplicado al cashflow (no es «abono pendiente» de GANA_MAYOR)', () => {
    const vs = vencimientosCashflow(construirPantalla(M56.vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: semilla.hoy, modo: 'FIXTURES' }), semilla);
    const a1 = vs.find((v) => v.factura_id === A1);
    assert.equal(a1?.abono_aplicado, true);
    assert.equal(calc(vs).fuera.venc_abonos_pendientes.some((v) => v.factura_id === A1), false);
  });
});

/** Filas de las consultas de la variante, reconstruidas a partir del DTO base y de la variante (sin leer el generador). */
function generarFilas(): Filas & Record<'vencimientos_con_abonos' | 'abonos_aplicacion' | 'abonos_pendientes' | 'abonos_avisos', Fila[]> {
  const fuera = new Set(['f0000000-0000-4000-8000-000000000018', 'f0000000-0000-4000-8000-000000000019']);
  const base = (v: VencimientosDTO['vencimientos'][number]): Fila => ({ ...v, proveedor_cif: v.proveedor_cif_comparable, proveedor_nif_documental: null,
    proveedor_literal: v.proveedor, origen: v.origen ?? 'VENCIMIENTO', estado_aplicacion: v.abono_aplicado?.estado ?? null,
    facturas_destino: v.abono_aplicado?.facturas_destino ?? null });
  const motor = [
    { abono_factura_id: A1, numero_abono: 'DF-FIC-AB01', fecha_abono: '2026-12-01', importe_abono: -120, fecha_aplicacion: '2026-12-10',
      facturas_destino: destino([DF1, 'DF-FIC-0001'], ['f0000000-0000-4000-8000-000000000016', 'DF-FIC-0002']), neto_cargo: 380, estado: 'CALCULADA' },
    { abono_factura_id: A2, numero_abono: 'DF-FIC-AB02', fecha_abono: '2026-12-15', importe_abono: -150, fecha_aplicacion: '2026-12-20',
      facturas_destino: destino([DF3, 'DF-FIC-0003']), neto_cargo: -50, estado: 'NETO_NEGATIVO' },
    { abono_factura_id: 'f0000000-0000-4000-8000-000000000020', numero_abono: 'DF-FIC-AB03', fecha_abono: '2026-12-16', importe_abono: -40,
      fecha_aplicacion: '2026-12-20', facturas_destino: destino([DF3, 'DF-FIC-0003']), neto_cargo: null, estado: 'REVISION' },
  ];
  const vs = M56.vencimientos.vencimientos.map((v) => (v.origen === 'APLICACION_ABONO' ? { ...base(v), vencimiento_id: null, orden: 1 } : base(v)));
  assert.ok(vs.filter((r) => r.origen === 'APLICACION_ABONO').every((r) => fuera.has(r.factura_id as string)));
  return {
    vencimientos_con_abonos: vs, abonos_aplicacion: motor,
    abonos_pendientes: [{ ...motor[2], neto_cargo: undefined }].map(({ neto_cargo, ...p }) => p), // eslint-disable-line @typescript-eslint/no-unused-vars
    abonos_avisos: [],
  };
}
