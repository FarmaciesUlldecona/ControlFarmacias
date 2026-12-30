// M55-web: banco F2 (migración 55; contrato de VERDE docs/web/CONTRATO_BANCO_55.md, commits 284ad08, f07b7fd y 58e0fbd; ventana el viernes
// 08/01/2027 a las 17:00). Decisiones de Pío (29 y 30/12/2026):
// 1) aviso marca manual / banco calculado en la web: MARCA_SIN_PAGO_BANCO, FECHA_PAGO_DISTINTA y MARCA_BANCO_A_REVISAR;
//    nada con PENDIENTE, AMBIGUO, REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO, FUERA_DEL_EXTRACTO ni sin fila;
// 2) PAGADO_BANCO manda y no se ofrece marcar; PAGADO_BANCO_A_REVISAR nunca pagado;
// 3) Cashflow: PAGADO_BANCO sale de la previsión (también el abono FIJADA con él); PAGADO_BANCO_A_REVISAR se queda;
//    FUERA_DEL_BANCO no resta; 4) bandeja: cf_banco_excepciones entera, sin ocultar por antigüedad;
// 5) el paso CALCULADA → FIJADA no sale como aviso; 6) ninguna función nueva.
// Antes de la ventana: solo el SQLSTATE 42P01 (por su código, nunca por el texto) en una consulta de las 5 vistas
// cf_banco_* es «sin datos del banco todavía»; 42501 y cualquier otro error falla cerrado; vistas vacías, sin error. Variante ficticia dto/m55_banco.json. Nunca datos reales.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  CLASES_BANCO, CONSULTAS, CONSULTAS_BANCO_F2, CONSULTAS_POR_BLOQUE, ErrorBancoNoDesplegado, FUNCIONES_BD_PERMITIDAS, OBJETOS_PERMITIDOS, VISTAS_BANCO_F2,
  aBancoPagoVencimiento, aExcepcionBanco, aMovimientoSinCasar, aReciboBanco, construir, contratoDesdeConsultas, esBancoNoDesplegado,
  esSoloFijacion, type EjecutorBloque, type Fila, type Filas, type NombreConsulta, type VencimientosDTO,
} from '../contrato.ts';
import { DIR_DTO } from '../adaptador_fixtures.ts';
import { consultaBancoF2 } from '../adaptador_real.ts';
import {
  avisoBanco, construirPantalla, crearAlmacenPagos, esPagado, estadoPago, prepararMarcas, textoEstadoPago, totalGeneral,
  type FilaVencimientoPago, type MarcaPago,
} from '../pagos/pagos.ts';
import { yaEnBanco } from '../cashflow/cashflow.ts';
import { vencimientoCashflow } from '../cashflow/rutas.ts';

const dto = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const M55 = dto<{ hoy: string; marcas: MarcaPago[]; vencimientos: VencimientosDTO; no_desplegado: VencimientosDTO; vacias: VencimientosDTO }>('m55_banco.json');
const BASE = dto<VencimientosDTO>('vencimientos.json');
const FM = (n: number) => `f0000000-0000-4000-8000-0000000000${n}`;
const V = { V1: FM(22), V2: FM(23), V3: FM(24), V4: FM(25), V5: FM(26), V6: FM(27), V7: FM(28), V8: FM(29), V9: FM(30), C10: FM(31), C11: FM(32),
  AB10: FM(33), AB11: FM(34), V12: FM(35), AB12: FM(36), V13: FM(37), YA_NO: FM(38), V14: FM(39) };
const pantalla = (d: VencimientosDTO = M55.vencimientos) =>
  construirPantalla(d, crearAlmacenPagos({ hoy: M55.hoy, formas: [], marcas: M55.marcas }).fuente(), { modo: 'FIXTURES' });
const fila = (p: ReturnType<typeof pantalla>, id: string) => p.filas.find((f) => f.factura_id === id) as FilaVencimientoPago;
const errorPg = (code: string, message: string) => Object.assign(new Error(message), { code });

describe('M55-web: consultas y lista cerrada', () => {
  test('las cinco vistas del banco en la lista cerrada, solo en Vencimientos; ninguna función nueva', () => {
    assert.deepEqual(CONSULTAS_BANCO_F2, ['banco_pagos_vencimiento', 'banco_recibos', 'banco_ultimo_extracto', 'banco_excepciones', 'banco_sin_casar']);
    assert.deepEqual([...VISTAS_BANCO_F2].sort(), CONSULTAS_BANCO_F2.map((n) => CONSULTAS[n].objetos[0]).sort());
    for (const o of VISTAS_BANCO_F2) assert.ok(OBJETOS_PERMITIDOS.includes(o as never), o);
    assert.deepEqual([...FUNCIONES_BD_PERMITIDAS], ['cf_abonos_aplicacion', 'cf_cashflow_ocurrencias', 'cf_cashflow_fechas_recurrente']);
    for (const n of CONSULTAS_BANCO_F2) {
      const sql = CONSULTAS[n].sql;
      assert.match(sql, /cross join hab/, n);
      assert.match(sql, /\.cuenta = \$1/, n); // solo PIO
      assert.doesNotMatch(sql, /public\.cf_[a-z_]+\s*\(/, n); // sin funciones
      assert.doesNotMatch(sql, /movimiento_id|concepto|texto|ultimo_saldo/, n); // sin texto del banco ni lo que no se usa
      // proveedor_cif solo en sin casar: se lee para comprobar que es el de su clase (contrato §3, f07b7fd).
      assert.equal(/proveedor_cif/.test(sql), n === 'banco_sin_casar', n);
    }
    assert.equal(Object.keys(CLASES_BANCO).length, 35);
    assert.equal(Object.values(CLASES_BANCO).filter((x) => x !== null).length, 18);
    assert.ok(Object.isFrozen(CLASES_BANCO));
    for (const [b, ns] of Object.entries(CONSULTAS_POR_BLOQUE)) {
      if (b !== 'vencimientos') assert.ok(!ns.some((n) => (CONSULTAS_BANCO_F2 as readonly string[]).includes(n)), b);
    }
  });
});

describe('M55-web: antes de la ventana (solo el SQLSTATE 42P01 en las consultas de las 5 vistas)', () => {
  test('esBancoNoDesplegado: solo el SQLSTATE 42P01, sea cual sea el texto (idioma); nada más', () => {
    assert.equal(esBancoNoDesplegado(errorPg('42P01', 'relation "public.cf_banco_excepciones" does not exist')), true);
    assert.equal(esBancoNoDesplegado(errorPg('42P01', 'no existe la relación «cf_banco_recibos»')), true); // otro idioma
    assert.equal(esBancoNoDesplegado(errorPg('42P01', '')), true);
    assert.equal(esBancoNoDesplegado(errorPg('42501', 'permission denied for view cf_banco_excepciones')), false);
    assert.equal(esBancoNoDesplegado(errorPg('42703', 'column b.motivo does not exist')), false);
    assert.equal(esBancoNoDesplegado(errorPg('42P1', 'x')), false);
    assert.equal(esBancoNoDesplegado(new Error('relation "public.cf_banco_excepciones" does not exist')), false); // sin código
    assert.equal(esBancoNoDesplegado(null), false);
  });

  test('REAL: SAVEPOINT; 42P01 → ROLLBACK TO SAVEPOINT y ErrorBancoNoDesplegado de la consulta lanzada; 42501 o consulta ajena se propaga; OK → RELEASE', async () => {
    const cliente = (fallo?: Error) => {
      const ordenes: string[] = [];
      return { ordenes, query: async (sql: string) => { ordenes.push(sql.startsWith('with') ? 'CONSULTA' : sql); if (sql.startsWith('with') && fallo) throw fallo; return { rows: [] as Fila[] }; } };
    };
    const sql = CONSULTAS.banco_excepciones.sql;
    const c1 = cliente(errorPg('42P01', 'relation "public.cf_banco_excepciones" does not exist'));
    await assert.rejects(consultaBancoF2(c1, 'banco_excepciones', sql, ['PIO']), (e) => e instanceof ErrorBancoNoDesplegado && e.consulta === 'banco_excepciones');
    assert.deepEqual(c1.ordenes, ['savepoint banco_f2', 'CONSULTA', 'rollback to savepoint banco_f2']);
    const c2 = cliente(errorPg('42501', 'permission denied for view cf_banco_excepciones'));
    await assert.rejects(consultaBancoF2(c2, 'banco_excepciones', sql, ['PIO']), (e) => !(e instanceof ErrorBancoNoDesplegado) && (e as { code?: string }).code === '42501');
    // La vista afectada es la de la consulta lanzada (no se lee del mensaje, aunque diga otra cosa).
    const c5 = cliente(errorPg('42P01', 'no existe la relación «cf_banco_recibos»'));
    await assert.rejects(consultaBancoF2(c5, 'banco_recibos', CONSULTAS.banco_recibos.sql, ['PIO']), (e) => e instanceof ErrorBancoNoDesplegado && e.consulta === 'banco_recibos');
    // Una consulta que no es del banco: el 42P01 se propaga (falla cerrado).
    const c4 = cliente(errorPg('42P01', 'relation "public.facturas" does not exist'));
    await assert.rejects(consultaBancoF2(c4, 'facturas' as NombreConsulta, 'with x', ['PIO']), (e) => !(e instanceof ErrorBancoNoDesplegado));
    const c3 = cliente();
    assert.deepEqual(await consultaBancoF2(c3, 'banco_excepciones', sql, ['PIO']), []);
    assert.deepEqual(c3.ordenes, ['savepoint banco_f2', 'CONSULTA', 'release savepoint banco_f2']);
  });

  /** Ejecutor de prueba: filas de la variante; las del banco fallan según `fallo`. */
  const ejecutor = (f: Filas, fallo: (n: NombreConsulta) => Error | null): EjecutorBloque => (trabajo) => trabajo(async (n) => {
    if ((CONSULTAS_BANCO_F2 as readonly string[]).includes(n)) {
      const e = fallo(n);
      if (e) throw esBancoNoDesplegado(e) ? new ErrorBancoNoDesplegado(n) : e;
    }
    return f[n] ?? [];
  });
  // PIO sin vencimientos (lo que importa aquí es el banco).
  const vacias = (): Filas => ({ vencimientos_con_abonos: [], abonos_aplicacion: [], abonos_pendientes: [], abonos_avisos: [],
    banco_pagos_vencimiento: [], banco_recibos: [], banco_ultimo_extracto: [], banco_excepciones: [], banco_sin_casar: [] });

  test('las cinco sin crear: Vencimientos funciona, «sin datos del banco todavía» (no desplegado)', async () => {
    const c = contratoDesdeConsultas(ejecutor(vacias(), (n) => errorPg('42P01', `relation "public.${CONSULTAS[n].objetos[0]}" does not exist`)));
    assert.deepEqual((await c.vencimientos()).banco_f2, { desplegado: false });
  });
  test('a medias (una sí, otra no), 42501 o cualquier otro error: falla cerrado', async () => {
    const aMedias = contratoDesdeConsultas(ejecutor(vacias(), (n) => (n === 'banco_recibos' ? errorPg('42P01', 'relation "public.cf_banco_recibos" does not exist') : null)));
    await assert.rejects(aMedias.vencimientos(), /BANCO_F2_DESPLEGADO_A_MEDIAS/);
    const permiso = contratoDesdeConsultas(ejecutor(vacias(), () => errorPg('42501', 'permission denied for view cf_banco_excepciones')));
    await assert.rejects(permiso.vencimientos(), (e) => (e as { code?: string }).code === '42501');
    const otro = contratoDesdeConsultas(ejecutor(vacias(), () => errorPg('42703', 'column b.paso does not exist')));
    await assert.rejects(otro.vencimientos(), (e) => (e as { code?: string }).code === '42703');
  });
  test('creadas y vacías (del 04/01 a la ventana): sin error; extracto null («sin datos del banco todavía»), bandeja vacía', async () => {
    const d = await contratoDesdeConsultas(ejecutor(vacias(), () => null)).vencimientos();
    assert.deepEqual(d.banco_f2, { desplegado: true, extracto: null, excepciones: [], sin_casar: [] });
    assert.deepEqual(M55.vacias.banco_f2, { desplegado: true, extracto: null, excepciones: [], sin_casar: [] });
    assert.ok(!M55.vacias.vencimientos.some((v) => 'banco' in v));
  });
  test('juego base y variante «no desplegado»: sin banco en ninguna fila; FIJADA se acepta igual', () => {
    assert.deepEqual(BASE.banco_f2, { desplegado: false });
    assert.deepEqual(M55.no_desplegado.banco_f2, { desplegado: false });
    assert.ok(!M55.no_desplegado.vencimientos.some((v) => 'banco' in v));
    assert.ok(M55.no_desplegado.vencimientos.some((v) => v.abono_aplicado?.estado === 'FIJADA'));
    assert.ok(!pantalla(M55.no_desplegado).filas.some((f) => f.estado_pago === 'PAGADO_BANCO' || f.estado_pago === 'BANCO_A_REVISAR'));
  });
});

describe('M55-web: listas cerradas, coherencia y RITA (falla cerrado)', () => {
  const pago = { factura_id: V.V2, vencimiento_orden: 1, cuenta: 'PIO', fecha_vencimiento: '2026-11-03', importe: '120.00', estado_banco: 'PAGADO_BANCO',
    motivo: null, fecha_cargo: '2026-11-04', importe_cargado: '120.00', movimiento_fecha_valor: '2026-11-05', casacion_id: '5502', paso: '1',
    fecha_copiada: '2026-11-03', importe_copiado: '120.00', candidatos: '{}', fecha_movimiento: null };
  const sinPago = { ...pago, estado_banco: 'PENDIENTE', fecha_cargo: null, importe_cargado: null, movimiento_fecha_valor: null, casacion_id: null, paso: null };
  test('cf_banco_pagos_vencimiento: estado, motivo y paso de sus listas y pares; PAGADO_* completo; los demás sin cargo', () => {
    const b = aBancoPagoVencimiento(pago);
    assert.deepEqual([b.banco.importe_cargado, b.casacion_id, b.banco.paso, b.banco.candidatos], [120, '5502', '1', 0]);
    assert.equal(aBancoPagoVencimiento({ ...pago, casacion_id: 5502 }).casacion_id, '5502');
    assert.equal(aBancoPagoVencimiento({ ...sinPago, estado_banco: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: ['1', '2'] }).banco.candidatos, 2);
    // 58e0fbd: AMBIGUO con 1 candidato basta (la duda es qué vencimientos forman ese cargo).
    assert.equal(aBancoPagoVencimiento({ ...sinPago, estado_banco: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: '{9101}' }).banco.candidatos, 1);
    assert.equal(aBancoPagoVencimiento({ ...pago, motivo: 'ABONO_NO_DESCONTADO', paso: 'BRUTO_SIN_ABONO' }).banco.motivo, 'ABONO_NO_DESCONTADO');
    assert.equal(aBancoPagoVencimiento({ ...pago, estado_banco: 'PAGADO_BANCO_A_REVISAR', motivo: 'VENCIMIENTO_YA_NO_EXISTE', fecha_vencimiento: null, importe: null }).banco.fecha_vencimiento, null);
    for (const [n, r] of [
      ['estado', { ...pago, estado_banco: 'PAGADO' }], ['estado null', { ...pago, estado_banco: null }],
      ['RITA', { ...pago, cuenta: 'RITA' }], ['motivo desconocido', { ...pago, motivo: 'OTRO' }],
      ['motivo de otro estado', { ...pago, motivo: 'VARIAS_SOLUCIONES' }], ['AMBIGUO sin motivo', { ...sinPago, estado_banco: 'AMBIGUO', candidatos: ['1', '2'] }],
      ['paso desconocido', { ...pago, paso: '3' }], ['pagado sin paso', { ...pago, paso: null }], ['pagado sin casación', { ...pago, casacion_id: null }],
      ['pagado sin fecha de cargo', { ...pago, fecha_cargo: null }], ['neto negativo', { ...pago, importe_cargado: '-120' }], ['neto 0', { ...pago, importe_cargado: '0' }],
      ['pendiente con cargo', { ...sinPago, fecha_cargo: '2026-11-04' }], ['pendiente con casación', { ...sinPago, casacion_id: '1' }],
      ['bruto sin su motivo', { ...pago, paso: 'BRUTO_SIN_ABONO' }], ['motivo sin bruto', { ...pago, motivo: 'ABONO_NO_DESCONTADO' }],
      ['sin importe', { ...pago, importe: null }], ['ya no existe con fecha', { ...pago, estado_banco: 'PAGADO_BANCO_A_REVISAR', motivo: 'VENCIMIENTO_YA_NO_EXISTE' }],
      ['AMBIGUO sin candidatos', { ...sinPago, estado_banco: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: '{}' }],
      ['candidatos fuera de AMBIGUO', { ...pago, candidatos: ['1', '2'] }],
      ['transferencia sin fecha', { ...sinPago, estado_banco: 'REVISAR_TRANSFERENCIA', motivo: 'POSIBLE_TRANSFERENCIA' }],
      ['orden', { ...pago, vencimiento_orden: 0 }], ['factura', { ...pago, factura_id: 'x' }], ['casación', { ...pago, casacion_id: 'x1' }],
    ] as const) assert.throws(() => aBancoPagoVencimiento(r), Error, n);
  });
  const rec = { casacion_id: '5510', cuenta: 'PIO', fecha_cargo: '2026-11-11', importe_cargado: '300.00', paso: 'NETO', motivo: null,
    total_vencimientos: '400.00', total_abonos: '-100.00', n_vencimientos: 1, n_abonos: 1, abonos_no_descontados: '{}',
    lineas: JSON.stringify([{ tipo: 'VENCIMIENTO', factura_id: V.C10, numero_factura: 'BD-FIC-0010', vencimiento_orden: 1, fecha_copiada: '2026-11-11', importe_copiado: 400 },
      { tipo: 'ABONO', factura_id: V.AB10, numero_factura: 'BD-FIC-AB10', vencimiento_orden: null, fecha_copiada: '2026-11-01', importe_copiado: -100 }]) };
  test('cf_banco_recibos: paso y motivo, recuentos y líneas; sin recalcular importes', () => {
    const r = aReciboBanco(rec);
    assert.deepEqual([r.casacion_id, r.recibo.importe_cargado, r.recibo.total_abonos, r.abonos], ['5510', 300, -100, [V.AB10]]);
    assert.deepEqual(r.vencimientos, [`${V.C10}#1`]);
    const bruto = { ...rec, paso: 'BRUTO_SIN_ABONO', motivo: 'ABONO_NO_DESCONTADO', total_abonos: '0', n_abonos: 0, importe_cargado: '400',
      lineas: [JSON.parse(rec.lineas)[0]], abonos_no_descontados: [V.AB12] };
    assert.equal(aReciboBanco(bruto).recibo.motivo, 'ABONO_NO_DESCONTADO');
    for (const [n, r2] of [
      ['paso', { ...rec, paso: 'X' }], ['RITA', { ...rec, cuenta: 'RITA' }], ['motivo con NETO', { ...rec, motivo: 'ABONO_NO_DESCONTADO' }],
      ['bruto sin motivo', { ...bruto, motivo: null }], ['bruto sin abono no descontado', { ...bruto, abonos_no_descontados: [] }],
      ['no descontado sin bruto', { ...rec, abonos_no_descontados: [V.AB12] }], ['abonos sin NETO', { ...rec, paso: '1' }],
      ['recuento', { ...rec, n_vencimientos: 2 }], ['tipo de línea', { ...rec, lineas: [{ ...JSON.parse(rec.lineas)[0], tipo: 'OTRO' }] }],
      ['abono con orden', { ...rec, lineas: [JSON.parse(rec.lineas)[0], { ...JSON.parse(rec.lineas)[1], vencimiento_orden: 1 }] }],
      ['neto no positivo', { ...rec, importe_cargado: '0' }], ['abonos positivos', { ...rec, total_abonos: '5' }],
    ] as const) assert.throws(() => aReciboBanco(r2), Error, n);
  });
  test('cf_banco_excepciones: tipo y motivo de su par; forma por tipo; diferencia solo en IMPORTE_NO_CUADRA; solo PIO', () => {
    const x = { tipo: 'AMBIGUO', cuenta: 'PIO', fecha: '2026-11-08', importe: '160', factura_id: V.V6, vencimiento_orden: 1, clase: null, motivo: 'VARIAS_SOLUCIONES', diferencia: null };
    assert.equal(aExcepcionBanco(x, () => 'BD-FIC-0006').numero_factura, 'BD-FIC-0006');
    assert.equal(aExcepcionBanco({ ...x, factura_id: null, vencimiento_orden: null, clase: 'HEFAME' }, () => null).clase, 'HEFAME');
    const ab = { ...x, tipo: 'ABONO_NO_DESCONTADO', factura_id: V.AB12, vencimiento_orden: null, motivo: 'ABONO_NO_DESCONTADO', importe: '-45' };
    assert.equal(aExcepcionBanco(ab, () => 'BD-FIC-AB12').vencimiento_orden, null);
    const nc = { ...x, tipo: 'IMPORTE_NO_CUADRA', factura_id: null, vencimiento_orden: null, clase: 'ALLIANCE', motivo: 'IMPORTE_NO_CUADRA', diferencia: '2.5' };
    assert.equal(aExcepcionBanco(nc, () => null).diferencia, 2.5);
    // 58e0fbd: tipo de movimiento, importe positivo (un ingreso), sin diferencia.
    const ing = { ...nc, tipo: 'INGRESO_CON_VENCIMIENTO_NEGATIVO', motivo: 'INGRESO_CON_VENCIMIENTO_NEGATIVO', clase: 'DERMOFARM', importe: '45', diferencia: null };
    assert.equal(aExcepcionBanco(ing, () => null).importe, 45);
    for (const [n, r] of [
      ['ingreso con importe negativo', { ...ing, importe: '-45' }], ['ingreso sin importe', { ...ing, importe: null }],
      ['ingreso con importe 0', { ...ing, importe: '0' }], ['ingreso con otro motivo', { ...ing, motivo: 'INGRESO_DE_PROVEEDOR' }],
      ['ingreso de vencimiento', { ...ing, factura_id: V.AB12, vencimiento_orden: 1, clase: null }], ['ingreso con diferencia', { ...ing, diferencia: '1' }],
    ] as const) assert.throws(() => aExcepcionBanco(r, () => null), Error, n);
    for (const [n, r] of [
      ['tipo', { ...x, tipo: 'OTRO' }], ['RITA', { ...x, cuenta: 'RITA' }], ['motivo', { ...x, motivo: 'VARIOS_CARGOS' }],
      ['factura sin orden', { ...x, vencimiento_orden: null }], ['vencimiento y clase', { ...x, clase: 'HEFAME' }],
      ['clase con texto', { ...x, factura_id: null, vencimiento_orden: null, clase: 'recibo de x' }],
      ['clase fuera de la lista', { ...x, factura_id: null, vencimiento_orden: null, clase: 'NUEVO_LAB' }],
      ['de movimiento con factura', { ...nc, factura_id: V.V6, vencimiento_orden: 1, clase: null }],
      ['de vencimiento sin factura', { ...x, tipo: 'VENCIDO_SIN_CARGO', motivo: null, factura_id: null, vencimiento_orden: null, clase: 'HEFAME' }],
      ['abono con orden', { ...ab, vencimiento_orden: 1 }], ['no cuadra sin diferencia', { ...nc, diferencia: null }],
      ['diferencia fuera', { ...x, diferencia: '1' }],
    ] as const) assert.throws(() => aExcepcionBanco(r, () => null), Error, n);
  });
  test('cf_banco_movimientos_sin_casar: estado y motivo de su par; clase; marca; candidatos; diferencia; solo PIO', () => {
    const m = { cuenta: 'PIO', fecha: '2026-11-05', fecha_valor: '2026-11-05', importe: '-75.5', clase: 'COFARES', proveedor_cif: 'A80904576',
      marca: null, estado: 'SIN_CASAR', motivo: 'SIN_VENCIMIENTO', diferencia: null, candidatos: [] };
    assert.equal(aMovimientoSinCasar(m).importe, -75.5);
    assert.equal(aMovimientoSinCasar({ ...m, clase: 'CINFA', proveedor_cif: null }).clase, 'CINFA'); // clase sin CIF
    assert.equal(aMovimientoSinCasar({ ...m, clase: 'FARMACONSULTORES', proveedor_cif: null }).clase, 'FARMACONSULTORES');
    for (const [n, r] of [
      ['clase fuera de la lista', { ...m, clase: 'NUEVO_LAB', proveedor_cif: null }], ['clase en minúsculas', { ...m, clase: 'cofares' }],
      ['CIF de otra clase', { ...m, proveedor_cif: 'A50004324' }], ['CIF ausente con clase que lo tiene', { ...m, proveedor_cif: null }],
      ['CIF en clase sin CIF', { ...m, clase: 'CINFA', proveedor_cif: 'A80904576' }], ['CIF sin normalizar', { ...m, proveedor_cif: 'a80904576' }],
      ['herencia del objeto', { ...m, clase: 'toString' }],
    ] as const) assert.throws(() => aMovimientoSinCasar(r), /^Error: BANCO_(CODIGO_NO_VALIDO|CIF_NO_COINCIDE)/, n);
    assert.equal(aMovimientoSinCasar({ ...m, estado: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: JSON.stringify([{}, {}]) }).candidatos, 2);
    assert.equal(aMovimientoSinCasar({ ...m, motivo: 'INGRESO_DE_PROVEEDOR', importe: '18' }).motivo, 'INGRESO_DE_PROVEEDOR');
    // 58e0fbd: AMBIGUO con 1 candidato; INGRESO_CON_VENCIMIENTO_NEGATIVO: SIN_CASAR, ingreso, 1 o más candidatos.
    assert.equal(aMovimientoSinCasar({ ...m, estado: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES', candidatos: [{}] }).candidatos, 1);
    const ing = { ...m, clase: 'DERMOFARM', proveedor_cif: 'A08283624', importe: '45', motivo: 'INGRESO_CON_VENCIMIENTO_NEGATIVO',
      candidatos: JSON.stringify([{ factura_id: V.AB12, vencimiento_orden: 1 }]) };
    assert.equal(aMovimientoSinCasar(ing).candidatos, 1);
    assert.equal(aMovimientoSinCasar({ ...ing, candidatos: [{}, {}] }).candidatos, 2);
    for (const [n, r] of [
      ['ingreso sin candidatos', { ...ing, candidatos: [] }], ['ingreso con importe negativo', { ...ing, importe: '-45' }],
      ['ingreso con importe 0', { ...ing, importe: '0' }], ['ingreso sin importe', { ...ing, importe: null }],
      ['ingreso como AMBIGUO', { ...ing, estado: 'AMBIGUO' }], ['AMBIGUO sin candidatos', { ...m, estado: 'AMBIGUO', motivo: 'VARIAS_SOLUCIONES' }],
    ] as const) assert.throws(() => aMovimientoSinCasar(r), Error, n);
    for (const [n, r] of [
      ['estado', { ...m, estado: 'CASADO' }], ['motivo', { ...m, motivo: 'OTRO' }], ['RITA', { ...m, cuenta: 'RITA' }],
      ['AMBIGUO con otro motivo', { ...m, estado: 'AMBIGUO', candidatos: [{}, {}] }], ['VARIAS sin AMBIGUO', { ...m, motivo: 'VARIAS_SOLUCIONES' }],
      ['sin clase', { ...m, clase: null }], ['marca', { ...m, marca: 'OTRA' }], ['candidatos sin AMBIGUO', { ...m, candidatos: [{}] }],
      ['no cuadra sin diferencia', { ...m, motivo: 'IMPORTE_NO_CUADRA' }], ['diferencia fuera', { ...m, diferencia: '1' }],
    ] as const) assert.throws(() => aMovimientoSinCasar(r), Error, n);
  });

  const v = (factura_id: string, numero: string) => ({ vencimiento_id: '90000000-0000-4000-8000-000000000024', factura_id, origen: 'VENCIMIENTO', estado_aplicacion: null,
    facturas_destino: null, numero_factura: numero, tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA', proveedor: 'BANCO DEMO (FICTICIO)', orden: 1,
    fecha_vencimiento: '2026-11-03', importe: 120, literal: null, importe_factura: 120, vencimientos_factura: 1, estado_normalizacion: 'NORMALIZADA',
    estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA', proveedor_cif: 'B00000055', proveedor_nif_documental: null,
    proveedor_literal: 'BANCO DEMO (FICTICIO)', fecha_factura: '2026-10-01' });
  const rec2 = { ...rec, casacion_id: '5502', paso: '1', importe_cargado: '120', total_vencimientos: '120', total_abonos: '0', n_abonos: 0,
    lineas: [{ tipo: 'VENCIMIENTO', factura_id: V.V2, vencimiento_orden: 1 }] };
  const f = (o: Partial<Record<NombreConsulta, Fila[]>>): Filas => ({ vencimientos_con_abonos: [v(V.V2, 'BD-FIC-0002')], abonos_aplicacion: [], abonos_pendientes: [],
    abonos_avisos: [], banco_pagos_vencimiento: [pago], banco_recibos: [rec2], banco_ultimo_extracto: [{ cuenta: 'PIO', desde: '2025-12-30', hasta: '2026-11-13' }],
    banco_excepciones: [], banco_sin_casar: [], ...o });
  const c = (x: Filas) => construir.vencimientos(x, '2026-11-02T08:00:00+00:00');
  test('sin fila: el banco aún no lo ha visto (sin banco, no es error); repetida o sin vencimiento → falla cerrado (salvo ya no existe)', () => {
    const d = c(f({}));
    assert.equal(d.vencimientos[0].banco?.estado, 'PAGADO_BANCO');
    assert.deepEqual(d.vencimientos[0].banco?.recibo, { paso: '1', motivo: null, importe_cargado: 120, total_vencimientos: 120, total_abonos: 0, n_vencimientos: 1, n_abonos: 0 });
    assert.deepEqual((d.banco_f2 as { extracto: unknown }).extracto, { desde: '2025-12-30', hasta: '2026-11-13' });
    assert.ok(!('banco' in c(f({ banco_pagos_vencimiento: [], banco_recibos: [] })).vencimientos[0])); // sin fila
    assert.throws(() => c(f({ banco_pagos_vencimiento: [pago, pago] })), /BANCO_VENCIMIENTO_DUPLICADO/);
    assert.throws(() => c(f({ banco_pagos_vencimiento: [pago, { ...sinPago, factura_id: V.V1 }] })), /BANCO_VENCIMIENTO_NO_ENCONTRADO/);
    const yaNo = { ...pago, factura_id: V.YA_NO, estado_banco: 'PAGADO_BANCO_A_REVISAR', motivo: 'VENCIMIENTO_YA_NO_EXISTE', fecha_vencimiento: null, importe: null, casacion_id: '5520' };
    const recYaNo = { ...rec2, casacion_id: '5520', lineas: [{ tipo: 'VENCIMIENTO', factura_id: V.YA_NO, vencimiento_orden: 1 }] };
    assert.equal(c(f({ banco_pagos_vencimiento: [pago, yaNo], banco_recibos: [rec2, recYaNo] })).vencimientos.length, 1);
  });
  test('recibos: cada PAGADO_* con su recibo y cada línea con su pago; FIJADA = líneas ABONO; extracto único y de PIO', () => {
    assert.throws(() => c(f({ banco_recibos: [] })), /BANCO_RECIBO_INCOHERENTE/); // pagado sin recibo
    assert.throws(() => c(f({ banco_recibos: [{ ...rec2, lineas: [{ tipo: 'VENCIMIENTO', factura_id: V.V1, vencimiento_orden: 1 }] }] })), /BANCO_RECIBO_INCOHERENTE/);
    assert.throws(() => c(f({ banco_recibos: [rec2, { ...rec2, casacion_id: '9', lineas: [{ tipo: 'VENCIMIENTO', factura_id: V.V1, vencimiento_orden: 1 }] }] })), /BANCO_RECIBO_INCOHERENTE/);
    assert.throws(() => c(f({ banco_recibos: [rec2, rec2] })), /BANCO_RECIBO_DUPLICADO/);
    assert.throws(() => c(f({ banco_recibos: [{ ...rec2, n_abonos: 1, paso: 'NETO', total_abonos: '-1', lineas: [...rec2.lineas, { tipo: 'ABONO', factura_id: V.AB10, vencimiento_orden: null }] }] })),
      /ABONOS_INCOHERENTES: FIJADA y recibos/); // abono en un recibo que no está FIJADA
    assert.throws(() => c(f({ banco_ultimo_extracto: [{ cuenta: 'PIO', desde: '2025-12-30', hasta: '2026-11-13' }, { cuenta: 'PIO', desde: '2025-12-30', hasta: '2026-11-12' }] })), /BANCO_EXTRACTO_NO_UNICO/);
    assert.throws(() => c(f({ banco_ultimo_extracto: [{ cuenta: 'RITA', desde: '2025-12-30', hasta: '2026-11-13' }] })), /BANCO_CUENTA_NO_PERMITIDA/);
    assert.throws(() => c(f({ banco_ultimo_extracto: [{ cuenta: 'PIO', desde: null, hasta: '2026-11-13' }] })), /BANCO_EXTRACTO_SIN_FECHA/);
  });
});

describe('M55-web: Vencimientos (manda el banco)', () => {
  const p = pantalla();
  test('PAGADO_BANCO: «Pagado según banco», verde, no se ofrece marcar (tampoco con marca manual, que queda como histórico)', () => {
    const v1 = fila(p, V.V1);
    assert.deepEqual([v1.estado_pago, v1.no_marcable, textoEstadoPago(v1.estado_pago, v1.sentido)], ['PAGADO_BANCO', 'PAGADO_BANCO', 'Pagado según banco']);
    // Paso 2: el neto es el del recibo entero (V1 + V14), tal cual; la web no lo reparte.
    assert.deepEqual([v1.banco?.importe_cargado, v1.banco?.recibo?.n_vencimientos, fila(p, V.V14).banco?.importe_cargado], [200, 2, 200]);
    const v2 = fila(p, V.V2);
    assert.equal(v2.estado_pago, 'PAGADO_BANCO');
    assert.ok(v2.marca !== null);
    const porClave = new Map(p.filas.flatMap((f) => (f.clave ? [[f.clave, f] as const] : [])));
    assert.deepEqual(prepararMarcas(porClave, { vencimientos: [{ factura_id: V.V1, orden: 1 }], fecha_pago: M55.hoy, forma: null }), { ok: false, codigo: 'PAGADO_BANCO' });
    assert.equal(estadoPago('2026-11-02', 'TRANSFERENCIA', true, M55.hoy, 'CARGO', false, false, 'PAGADO_BANCO'), 'PAGADO_BANCO');
    // ABONO_NO_DESCONTADO: pagado según banco (la factura entera).
    assert.deepEqual([fila(p, V.V12).estado_pago, fila(p, V.V12).banco?.motivo], ['PAGADO_BANCO', 'ABONO_NO_DESCONTADO']);
  });
  test('PAGADO_BANCO_A_REVISAR: naranja, nunca pagado (tampoco con marca); en «a revisar» de los totales', () => {
    const v3 = fila(p, V.V3);
    assert.equal(v3.estado_pago, 'BANCO_A_REVISAR');
    assert.ok(v3.marca !== null);
    assert.equal(estadoPago('2026-11-06', 'TRANSFERENCIA', true, M55.hoy, 'CARGO', false, false, 'PAGADO_BANCO_A_REVISAR'), 'BANCO_A_REVISAR');
    const t = totalGeneral([v3]);
    assert.deepEqual([t.pagado.vencimientos, t.revisar.vencimientos, t.revisar.neto], [0, 1, 135]);
  });
  test('avisos: los tres; ninguno con PENDIENTE, AMBIGUO, REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO, FUERA_DEL_EXTRACTO o sin fila', () => {
    assert.equal(fila(p, V.V2).aviso_banco, 'FECHA_PAGO_DISTINTA');
    assert.equal(fila(p, V.V3).aviso_banco, 'MARCA_BANCO_A_REVISAR');
    assert.equal(fila(p, V.V5).aviso_banco, 'MARCA_SIN_PAGO_BANCO');
    for (const id of [V.V6, V.V8, V.C11, V.V13]) assert.equal(fila(p, id).aviso_banco, undefined, id); // con marca
    assert.deepEqual(p.filas.filter((f) => f.aviso_banco).map((f) => f.numero_factura).sort(), ['BD-FIC-0002', 'BD-FIC-0003', 'BD-FIC-0005']);
    const m = { fecha_pago: '2026-11-03' };
    for (const e of ['PENDIENTE', 'AMBIGUO', 'REVISAR_TRANSFERENCIA', 'FUERA_DEL_BANCO', 'NETO_NEGATIVO', 'FUERA_DEL_EXTRACTO'] as const) {
      assert.equal(avisoBanco(m, { estado: e, fecha_cargo: null }), null, e);
    }
    assert.equal(avisoBanco(m, undefined), null); // sin fila
    assert.equal(avisoBanco(m, { estado: 'PAGADO_BANCO', fecha_cargo: '2026-11-03' }), null); // misma fecha
    assert.equal(avisoBanco(null, { estado: 'PAGADO_BANCO_A_REVISAR', fecha_cargo: '2026-11-09' }), null); // sin marca
  });
  test('los demás estados del banco no cambian el estado de pago; FUERA_DEL_BANCO del banco = «No pasa por banco»; sin fila, como hasta ahora', () => {
    assert.equal(fila(p, V.V4).estado_pago, 'PENDIENTE');
    assert.equal(fila(p, V.V7).estado_pago, 'DOMICILIADO_PREVISTO'); // CIF sin forma configurada: domiciliación
    assert.equal(fila(p, V.V9).estado_pago, 'PENDIENTE');
    assert.equal(fila(p, V.V8).estado_pago, 'FUERA_DEL_BANCO');
    assert.equal(fila(p, V.V8).no_marcable, 'FUERA_DEL_BANCO');
    assert.deepEqual([fila(p, V.V13).estado_pago, fila(p, V.V13).banco], ['PAGADO_MANUAL', undefined]);
    assert.ok(!p.filas.some((f) => f.factura_id === V.YA_NO)); // ya no existe: solo en la bandeja
  });
  test('FIJADA sigue a su cargo pagado según banco; el abono no descontado (CALCULADA) sigue a su cargo pendiente; NETO_NEGATIVO fuera', () => {
    const ab = fila(p, V.AB10);
    assert.deepEqual([ab.abono_aplicado?.estado, ab.estado_pago, ab.fecha_pago_cargo, ab.no_marcable], ['FIJADA', 'PAGADO_BANCO', '2026-11-11', 'ABONO_APLICADO']);
    assert.equal(textoEstadoPago(ab.estado_pago, ab.sentido, true), 'compensado con el pago del cargo');
    assert.equal(fila(p, V.C10).cargo_con_abonos?.estado, 'FIJADA');
    const ab12 = fila(p, V.AB12);
    assert.deepEqual([ab12.abono_aplicado?.estado, ab12.estado_pago, esPagado(ab12.estado_pago)], ['CALCULADA', fila(p, V.V4).estado_pago, false]);
    assert.ok(fila(p, V.C11).abono_neto_negativo && fila(p, V.AB11).abono_neto_negativo);
    assert.equal(totalGeneral([fila(p, V.C11), fila(p, V.AB11)]).abono_neto_negativo, 2);
  });
  test('el paso CALCULADA → FIJADA no sale como aviso; la vuelta y los cambios de cargo, sí', () => {
    assert.equal(M55.vencimientos.abonos_dermofarm, undefined);
    const s = (estado: 'CALCULADA' | 'FIJADA', fecha: string, ids: string[]) => ({ estado, fecha_aplicacion: fecha, facturas_destino: ids.map((factura_id) => ({ factura_id, numero: null })) });
    assert.equal(esSoloFijacion({ anterior: s('CALCULADA', '2026-11-11', [V.C10]), nuevo: s('FIJADA', '2026-11-11', [V.C10]) }), true);
    assert.equal(esSoloFijacion({ anterior: s('FIJADA', '2026-11-11', [V.C10]), nuevo: s('CALCULADA', '2026-11-11', [V.C10]) }), false); // anulación
    assert.equal(esSoloFijacion({ anterior: s('CALCULADA', '2026-11-10', [V.C10]), nuevo: s('FIJADA', '2026-11-11', [V.C10]) }), false); // otra fecha
    assert.equal(esSoloFijacion({ anterior: s('CALCULADA', '2026-11-11', [V.V4]), nuevo: s('FIJADA', '2026-11-11', [V.C10]) }), false); // otro cargo
  });
  test('pantalla: extracto de PIO; la bandeja entera (también lo de abril y lo que ya no existe); sin casar aparte; RITA no aparece', () => {
    const b = p.banco_f2;
    assert.ok(b && b.desplegado);
    if (!b?.desplegado) return;
    assert.deepEqual(b.extracto, { desde: '2025-12-30', hasta: '2026-11-13' });
    assert.equal(b.excepciones.length, 13);
    assert.equal(b.excepciones.find((x) => x.tipo === 'INGRESO_CON_VENCIMIENTO_NEGATIVO')?.importe, 45);
    assert.ok(b.excepciones.some((x) => x.fecha === '2026-04-02'));
    assert.ok(b.excepciones.some((x) => x.motivo === 'VENCIMIENTO_YA_NO_EXISTE'));
    assert.equal(b.excepciones.find((x) => x.tipo === 'ABONO_NO_DESCONTADO')?.numero_factura, 'BD-FIC-AB12');
    assert.equal(b.excepciones.find((x) => x.tipo === 'AMBIGUO' && x.factura_id)?.numero_factura, 'BD-FIC-0006');
    assert.equal(b.sin_casar.length, 10);
    assert.equal(b.sin_casar.find((x) => x.motivo === 'INGRESO_CON_VENCIMIENTO_NEGATIVO')?.candidatos, 1);
    assert.doesNotMatch(JSON.stringify(b).replace(/POR_CUENTA_DE_RITA/g, ''), /RITA/);
  });
});

describe('M55-web: Cashflow', () => {
  const p = pantalla();
  test('lo PAGADO_BANCO sale de la previsión (ya en el banco, con su fecha de cargo); A_REVISAR se queda, aunque tenga marca', () => {
    const v1 = vencimientoCashflow(fila(p, V.V1));
    assert.deepEqual([v1.pagado_banco, v1.fecha_pago], [true, '2026-11-02']);
    assert.equal(yaEnBanco(v1, null), true); // también sin decenas reales
    assert.equal(yaEnBanco(v1, '2026-10-31'), true); // y con el cargo después de lo real
    const v3 = vencimientoCashflow(fila(p, V.V3));
    assert.deepEqual([v3.pagado_banco, v3.fecha_pago, yaEnBanco(v3, '2026-12-31')], [undefined, null, false]);
    // V2: manda la fecha del cargo del banco sobre la de la marca.
    assert.equal(vencimientoCashflow(fila(p, V.V2)).fecha_pago, '2026-11-04');
  });
  test('el abono FIJADA con su cargo pagado según banco sale con él; el no descontado sigue en la previsión con su cargo pendiente', () => {
    const ab10 = vencimientoCashflow(fila(p, V.AB10));
    assert.deepEqual([ab10.pagado_banco, yaEnBanco(ab10, null)], [true, true]);
    const ab12 = vencimientoCashflow(fila(p, V.AB12));
    assert.deepEqual([ab12.pagado_banco, ab12.fecha_pago, yaEnBanco(ab12, '2026-12-31')], [undefined, null, false]);
  });
  test('FUERA_DEL_BANCO del banco no resta (fuera del cálculo); NETO_NEGATIVO, fuera hasta revisarlo', () => {
    assert.equal(vencimientoCashflow(fila(p, V.V8)).fuera_del_banco, true);
    assert.equal(vencimientoCashflow(fila(p, V.C11)).abono_neto_negativo, true);
  });
});
