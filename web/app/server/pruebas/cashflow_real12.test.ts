// H7-REAL-12 (decisiones de Pío, 03/12/2026): conceptos siempre visibles (CONCEPTOS_SIEMPRE_VISIBLES), reclasificación
// de COFARES de RITA a «Pago mayorista» (RECLASIFICACION_CONCEPTOS) y bajas nuevas (DERMOFARMACIA por prefijo y la
// categoría «Sueldo titular»). Diagnóstico de check:real.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CONCEPTOS_DE_BAJA, CONCEPTOS_SIEMPRE_VISIBLES, CONFIG_CASHFLOW, RECLASIFICACION_CONCEPTOS, calcularCashflow, finDecena, ordinalDecena, resolverBajas,
  resolverReclasificaciones, resolverSiempreVisibles, siguienteDecena, type ImporteCashflow, type ResultadoCashflow, type SaldoCashflow,
} from '../cashflow/cashflow.ts';
import { diagnosticoCashflow, diagnosticoReglasPrevision } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';
import { leerSemillaCashflow } from '../cashflow/rutas.ts';

let n = 0;
const fila = (cuenta: string, d: string, categoria: string, concepto: string, importe: number | null): ImporteCashflow =>
  ({ id: `z${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
const banco = (cuenta: string, d: string, s: number | null, o: Partial<SaldoCashflow> = {}): SaldoCashflow =>
  ({ id: `b${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s, ...o });
const IMP = [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-12-02T08:00:00.000Z', vigente: true }];
const CUENTAS = [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }];
const SALDOS = [banco('PIO', '2025-11-01', 0, { saldo_bancos: null }), banco('PIO', '2026-11-11', 50000), banco('RITA', '2026-11-11', 1000)];
const reales = (cuenta: string, categoria: string, concepto: string, importe: number, posicion: 1 | 2 | 3, hasta = '2026-11-11') => {
  const out: ImporteCashflow[] = [];
  for (let d = '2025-11-01'; d <= hasta; d = siguienteDecena(d)) if (ordinalDecena(d) === posicion) out.push(fila(cuenta, d, categoria, concepto, importe));
  return out;
};
type Entrada = Parameters<typeof calcularCashflow>[0];
const calcular = (importes: ImporteCashflow[], o: Partial<Entrada> = {}) =>
  calcularCashflow({ hoy: '2026-12-03', importaciones: IMP, cuentas: CUENTAS, saldos: SALDOS, config: CONFIG_CASHFLOW, vencimientos: [], importes, ...o });
const linea = (r: ResultadoCashflow, v: 'PIO' | 'RITA' | 'CONSOLIDADO', concepto: string) => {
  const l = r.vistas[v].lineas.find((x) => x.concepto === concepto);
  assert.ok(l, `${v}: falta ${concepto}`);
  return l;
};
const saldos = (r: ResultadoCashflow) => Object.fromEntries((['PIO', 'RITA', 'CONSOLIDADO'] as const).flatMap((v) => r.decenas.map((d) => [`${v}|${d}`, r.vistas[v].decenas[d].saldo])));
const CITA = 'decisión de Pío, 03/12/2026';

describe('H7-REAL-12: tablas (único punto)', () => {
  test('conceptos siempre visibles, reclasificación de COFARES de RITA y bajas nuevas, con su cita', () => {
    assert.deepEqual(CONCEPTOS_SIEMPRE_VISIBLES.map((x) => [x.cuenta, x.categoria ?? null, x.concepto, x.cita]),
      [['RITA', 'Bizum (cobro)', 'Bizum', CITA], ['PIO', 'Cobro SOE', 'LIQUIDACIÓ COLEGI PIO', CITA]]);
    assert.deepEqual(RECLASIFICACION_CONCEPTOS.map((x) => [x.cuenta, x.concepto, x.de, x.a, x.mayorista, x.cita]),
      [['RITA', 'COFARES', 'Pago proveedores', 'Pago mayorista', 'COFARES', CITA]]);
    assert.deepEqual(CONCEPTOS_DE_BAJA.slice(1).map((b) => [b.concepto ?? null, b.categoria ?? null, [...b.cuentas], b.desde, b.cita]),
      [['DERMOFARMACIA', null, ['PIO', 'RITA'], '2026-12-01', CITA], [null, 'Sueldo titular', ['PIO', 'RITA'], '2026-12-01', CITA]]);
  });
});

describe('H7-REAL-12: conceptos siempre visibles', () => {
  test('existe sin cifras en el horizonte: su línea sale (vacía) y el saldo no cambia', () => {
    const importes = [...reales('PIO', 'RE Cobro TPV', 'TPV', 1000, 1), ...reales('PIO', 'RE Cobro SOE', 'CatSalut receptes', 20000, 3),
      fila('PIO', '2025-11-11', 'RE Cobro SOE', 'LIQUIDACIÓ COLEGI PIO', 150)];
    const r = calcular(importes);
    const l = linea(r, 'PIO', 'LIQUIDACIÓ COLEGI PIO');
    assert.deepEqual([l.categoria, l.siempre_visible], ['RE Cobro SOE', { cita: CITA, hueco: false }]);
    assert.deepEqual(Object.keys(l.celdas).filter((d) => d > '2026-11-11'), []); // sin cifras previstas (esporádico sin año anterior)
    assert.deepEqual(r.siempre_visibles.PIO.map((x) => [x.estado, x.categoria, x.concepto]), [['EXISTE', 'RE Cobro SOE', 'LIQUIDACIÓ COLEGI PIO']]);
    assert.deepEqual(saldos(r), saldos(calcular(importes, { tablas: { siempre_visibles: [] } })));
    // Sin mayúsculas, acentos (Ó = O) ni espacios repetidos: «Liquidacio  colegi pio» también es el concepto.
    const sinAcento = calcular([...reales('PIO', 'RE Cobro SOE', 'CatSalut receptes', 20000, 3), fila('PIO', '2025-11-11', 'RE Cobro SOE', 'Liquidacio  colegi pio', 150)]);
    assert.deepEqual(sinAcento.siempre_visibles.PIO.map((x) => [x.estado, x.concepto]), [['EXISTE', 'Liquidacio  colegi pio']]);
    // En otra categoría no cuenta: «RE Cobro SOE» existe sin el concepto → hueco (no se inventa en otra categoría).
    const otra = calcular([...reales('PIO', 'RE Cobro SOE', 'CatSalut receptes', 20000, 3), fila('PIO', '2025-11-11', 'RE Otros ingresos', 'LIQUIDACIÓ COLEGI PIO', 150)]);
    assert.equal(otra.siempre_visibles.PIO[0].estado, 'HUECO');
    assert.deepEqual(otra.vistas.PIO.lineas.filter((x) => x.siempre_visible).map((x) => [x.categoria, x.concepto, x.siempre_visible?.hueco]),
      [['RE Cobro SOE', 'LIQUIDACIÓ COLEGI PIO', true]]);
    // Fallo cerrado: sin «RE Cobro SOE» en el Excel, nada (se cuenta); dos conceptos con el prefijo, ambiguo.
    const sinCat = calcular([...reales('PIO', 'RE Cobro TPV', 'TPV', 1000, 1)]);
    assert.deepEqual([sinCat.siempre_visibles.PIO[0].estado, sinCat.vistas.PIO.lineas.some((x) => x.siempre_visible)], ['SIN_CATEGORIA', false]);
    const amb = calcular([fila('PIO', '2025-11-11', 'RE Cobro SOE', 'LIQUIDACIÓ COLEGI PIO', 150), fila('PIO', '2025-12-11', 'RE Cobro SOE', 'LIQUIDACIO COLEGI PIO 2025', 90)]);
    assert.deepEqual([amb.siempre_visibles.PIO[0].estado, amb.vistas.PIO.lineas.filter((x) => x.siempre_visible).length], ['AMBIGUO', 0]);
    // Ningún resto de la entrada anterior («BONIFICACIO COLEGI», inexistente en el Excel real).
    assert.ok(!CONCEPTOS_SIEMPRE_VISIBLES.some((x) => /BONIFICACI/i.test(x.concepto)));
  });
  test('no está en el Excel: con su categoría, hueco con el nombre de la tabla; sin categoría o con varias coincidencias, nada (se cuenta)', () => {
    const hueco = calcular([...reales('RITA', 'RE Bizum (cobro)', 'Cobros app', 80, 2)]);
    const l = linea(hueco, 'RITA', 'Bizum');
    assert.deepEqual([l.categoria, l.sentido, l.clase, l.siempre_visible, Object.keys(l.celdas).length], ['RE Bizum (cobro)', 'ENTRADA', 'FARMACIA', { cita: CITA, hueco: true }, 0]);
    assert.equal(hueco.siempre_visibles.RITA[0].estado, 'HUECO');
    // En el consolidado, también (con su cuenta).
    assert.ok(hueco.vistas.CONSOLIDADO.lineas.some((x) => x.concepto === 'Bizum' && x.cuenta === 'RITA' && x.siempre_visible?.hueco));
    // Sin la categoría en el Excel de RITA (aunque esté en PIO): no se inventa.
    const sin = calcular([...reales('PIO', 'RE Bizum (cobro)', 'Cobros app', 80, 2)]);
    assert.ok(!sin.vistas.RITA.lineas.some((x) => x.concepto === 'Bizum'));
    assert.deepEqual([sin.siempre_visibles.RITA[0].estado, sin.siempre_visibles.PIO[0].estado], ['SIN_CATEGORIA', 'SIN_CATEGORIA']);
    // Dos conceptos con el prefijo «Bizum» en la categoría: ambiguo, ninguno se marca.
    const amb = calcular([...reales('RITA', 'RE Bizum (cobro)', 'BIZUM', 80, 2), ...reales('RITA', 'RE Bizum (cobro)', 'Bizum devolucions', 10, 3)]);
    assert.deepEqual([amb.siempre_visibles.RITA[0].estado, amb.vistas.RITA.lineas.filter((x) => x.siempre_visible).length], ['AMBIGUO', 0]);
    // Un concepto con el prefijo en otra categoría no cuenta (Bizum va en «Bizum (cobro)»).
    const otra = calcular([...reales('RITA', 'RE Bizum (cobro)', 'Cobros app', 80, 2), ...reales('RITA', 'RS Comisiones', 'Bizum comissió', 1, 2)]);
    assert.equal(otra.siempre_visibles.RITA[0].estado, 'HUECO');
  });
  test('el concepto nuevo creado desde el hueco (migración 40) pasa a «existe», aunque no tenga cifras', () => {
    const importes = [...reales('RITA', 'RE Bizum (cobro)', 'Cobros app', 80, 2)];
    const r = calcular(importes, { conceptos_nuevos: [{ cuenta: 'RITA', categoria: 'RE Bizum (cobro)', nombre: 'Bizum', anulado: false }] });
    assert.deepEqual([r.siempre_visibles.RITA[0].estado, linea(r, 'RITA', 'Bizum').siempre_visible], ['EXISTE', { cita: CITA, hueco: false }]);
    const anulado = calcular(importes, { conceptos_nuevos: [{ cuenta: 'RITA', categoria: 'RE Bizum (cobro)', nombre: 'Bizum', anulado: true }] });
    assert.equal(anulado.siempre_visibles.RITA[0].estado, 'HUECO');
  });
  test('resolverSiempreVisibles: sin mayúsculas, acentos ni espacios dobles; la categoría con o sin «RE »', () => {
    const t = [{ cuenta: 'PIO' as const, concepto: 'liquidacio  colegi pio', categoria: 'cobro soe', cita: 'x' }];
    assert.equal(resolverSiempreVisibles('PIO', [{ categoria: 'RE Cobro SOE', concepto: 'LIQUIDACIÓ COLEGI  PIO' }], [], t)[0].estado, 'EXISTE');
    assert.equal(resolverSiempreVisibles('RITA', [{ categoria: 'RE Cobro SOE', concepto: 'LIQUIDACIÓ COLEGI PIO' }], [], t).length, 0);
  });
});

describe('H7-REAL-12: reclasificación de COFARES de RITA a «Pago mayorista»', () => {
  const base = () => [
    ...reales('RITA', 'RS Pago proveedores', 'COFARES SOC. COOP.', 3000, 1), ...reales('RITA', 'RS Pago proveedores', 'HEFAME', 2000, 2),
    fila('RITA', '2027-01-01', 'RS Pago proveedores', 'COFARES SOC. COOP.', 4500), ...reales('RITA', 'RE Cobro TPV', 'TPV', 9000, 3),
    ...reales('PIO', 'RS Pago proveedores', 'COFARES', 1000, 1),
  ];
  test('real, Excel y media en la nueva categoría (se crea con el prefijo de la de origen); PIO no cambia; saldo idéntico', () => {
    const importes = base();
    const r = calcular(importes);
    const l = linea(r, 'RITA', 'COFARES SOC. COOP.');
    assert.deepEqual([l.categoria, l.sentido, l.clase, l.reclasificada], ['RS Pago mayorista', 'SALIDA', 'FARMACIA', { de: 'RS Pago proveedores', cita: CITA, mayorista: 'COFARES' }]);
    assert.deepEqual([l.celdas['2026-11-01'].fuente, l.celdas['2026-11-01'].importe, l.celdas['2026-12-01'].fuente, l.celdas['2026-12-01'].importe, l.celdas['2027-01-01'].fuente, l.celdas['2027-01-01'].importe],
      ['REAL', -3000, 'MEDIA', -3000, 'EXCEL', -4500]);
    assert.ok(!r.vistas.RITA.lineas.some((x) => x.categoria === 'RS Pago proveedores' && x.concepto.startsWith('COFARES')));
    assert.ok(r.vistas.RITA.lineas.some((x) => x.categoria === 'RS Pago proveedores' && x.concepto === 'HEFAME'));
    assert.equal(linea(r, 'PIO', 'COFARES').categoria, 'RS Pago proveedores');
    assert.deepEqual(r.reclasificaciones, { aplicadas: { PIO: 0, RITA: 1 }, filas: { PIO: 0, RITA: 14 }, sin_coincidencia: 0, ambiguas: 0 }); // 13 reales + 1 Excel
    const sin = calcular(importes, { tablas: { reclasificaciones: [] } });
    assert.deepEqual(saldos(r), saldos(sin));
    assert.deepEqual(r.vistas.RITA.decenas['2027-01-01'].salidas, sin.vistas.RITA.decenas['2027-01-01'].salidas);
    // La media es la misma (mismas filas, otra categoría).
    assert.deepEqual(l.celdas['2026-12-01'].media?.media, sin.vistas.RITA.lineas.find((x) => x.concepto === 'COFARES SOC. COOP.')?.celdas['2026-12-01'].media?.media);
  });
  test('los apuntes manuales (guardados con la categoría del Excel) van a la línea reclasificada; saldo idéntico', () => {
    const importes = base();
    const apuntes = [{ cuenta: 'RITA', decena_inicio: '2027-02-01', categoria: 'RS Pago proveedores', concepto: 'COFARES SOC. COOP.', importe: 3600 }];
    const r = calcular(importes, { apuntes_manuales: apuntes });
    const l = linea(r, 'RITA', 'COFARES SOC. COOP.');
    assert.deepEqual([l.categoria, l.celdas['2027-02-01'].fuente, l.celdas['2027-02-01'].importe], ['RS Pago mayorista', 'MANUAL', -3600]);
    assert.equal(r.vistas.RITA.lineas.filter((x) => x.concepto === 'COFARES SOC. COOP.').length, 1);
    assert.deepEqual(saldos(r), saldos(calcular(importes, { apuntes_manuales: apuntes, tablas: { reclasificaciones: [] } })));
  });
  test('la categoría de destino, si existe en el Excel, con su texto; sin categoría de origen, sin concepto o con varios, no se aplica y se cuenta', () => {
    const existe = calcular([...base(), ...reales('RITA', 'RS PAGO MAYORISTA', 'HEFAME BIS', 10, 3)]);
    assert.equal(linea(existe, 'RITA', 'COFARES SOC. COOP.').categoria, 'RS PAGO MAYORISTA');
    const sinOrigen = calcular([...reales('RITA', 'RS Proveedores', 'COFARES', 3000, 1)]);
    assert.deepEqual([linea(sinOrigen, 'RITA', 'COFARES').categoria, sinOrigen.reclasificaciones.sin_coincidencia, sinOrigen.reclasificaciones.aplicadas.RITA], ['RS Proveedores', 1, 0]);
    const varios = calcular([...reales('RITA', 'RS Pago proveedores', 'COFARES', 3000, 1), ...reales('RITA', 'RS Pago proveedores', 'COFARES MADRID', 10, 2)]);
    assert.deepEqual([linea(varios, 'RITA', 'COFARES').categoria, varios.reclasificaciones.ambiguas], ['RS Pago proveedores', 1]);
    // Destino con otro sentido (una entrada): no se aplica (el saldo cambiaría).
    const sentido = resolverReclasificaciones('RITA', [{ categoria: 'RS Pago proveedores', concepto: 'COFARES' }, { categoria: 'RE Pago mayorista', concepto: 'X' }]);
    assert.deepEqual([sentido.mapa.size, sentido.sin_coincidencia], [0, 1]);
  });
  test('fixtures: COFARES de RITA en «RS Pago mayorista»; saldos idénticos a sin reclasificar', () => {
    const semilla = { ...leerSemillaCashflow(), vencimientos: [] };
    const r = calcularCashflow(semilla);
    const l = r.vistas.RITA.lineas.find((x) => x.concepto === 'COFARES');
    assert.deepEqual([l?.categoria, l?.reclasificada?.de], ['RS Pago mayorista', 'RS Pago proveedores']);
    assert.deepEqual(saldos(r), saldos(calcularCashflow({ ...semilla, tablas: { reclasificaciones: [] } })));
  });
});

describe('H7-REAL-12: bajas nuevas (desde 01/12/2026)', () => {
  test('DERMOFARMACIA por prefijo, también tras la equivalencia DERMOPHARMACIE: sin media, Excel ni año anterior; el apunte cuenta', () => {
    const importes = [
      ...reales('PIO', 'RS Proveedores', 'DERMOFARMACIA PARFUMS SL', 200, 2), fila('PIO', '2026-03-11', 'RS Proveedores', 'DERMOPHARMACIE I PERFUMERIA', 50),
      fila('PIO', '2027-01-11', 'RS Proveedores', 'DERMOFARMACIA PARFUMS SL', 700),
    ];
    const r = calcular(importes, { apuntes_manuales: [{ cuenta: 'PIO', decena_inicio: '2027-02-11', categoria: 'RS Proveedores', concepto: 'DERMOFARMACIA PARFUMS SL', importe: 90 }] });
    const l = linea(r, 'PIO', 'DERMOFARMACIA PARFUMS SL');
    assert.deepEqual([l.baja?.desde, l.baja?.cita, l.baja?.excel_ignorado], ['2026-12-01', CITA, { '2027-01-11': -700 }]);
    assert.deepEqual([l.celdas['2026-11-21'], l.celdas['2026-12-11'], l.celdas['2027-01-11'], l.celdas['2027-02-11'].fuente, l.celdas['2027-02-11'].importe], [undefined, undefined, undefined, 'MANUAL', -90]);
    // Sin la baja, su media de la 2.ª decena (no hay otro DERMO*: la equivalencia ya está fusionada).
    const sinBaja = calcular(importes, { tablas: { bajas: [] } });
    assert.equal(sinBaja.vistas.PIO.lineas.find((x) => x.concepto === 'DERMOFARMACIA PARFUMS SL')?.celdas['2026-12-11'].fuente, 'MEDIA');
    // Dos nombres distintos con el prefijo en una cuenta: no se aplica (falla cerrado) y se cuenta.
    const amb = resolverBajas('RITA', ['DERMOFARMACIA PARFUMS', 'DERMOFARMACIA PERFUMS BCN']);
    assert.deepEqual([amb.mapa.size, amb.ambiguos], [0, 1]);
  });
  test('«Sueldo titular»: toda la categoría (cualquier concepto), con o sin «RS »; el apunte cuenta; sin la categoría, se cuenta', () => {
    const importes = [...reales('PIO', 'RS Sueldo titular', 'Nómina Pío', 3000, 1), ...reales('PIO', 'RS Sueldo titular', 'Autònoms', 300, 3), fila('PIO', '2026-12-21', 'RS Sueldo titular', 'Autònoms', 320)];
    const r = calcular(importes, { apuntes_manuales: [{ cuenta: 'PIO', decena_inicio: '2027-01-01', categoria: 'RS Sueldo titular', concepto: 'Nómina Pío', importe: 3100 }] });
    const nom = linea(r, 'PIO', 'Nómina Pío');
    const aut = linea(r, 'PIO', 'Autònoms');
    assert.deepEqual([nom.baja?.cita, aut.baja?.cita, aut.baja?.excel_ignorado], [CITA, CITA, { '2026-12-21': -320 }]);
    // Antes de la baja (21–30/11) su media; desde 1–10/12 nada salvo el apunte.
    assert.deepEqual([aut.celdas['2026-11-21'].fuente, aut.celdas['2026-12-21'], nom.celdas['2026-12-01'], nom.celdas['2027-01-01'].fuente, nom.celdas['2027-01-01'].importe],
      ['MEDIA', undefined, undefined, 'MANUAL', -3100]);
    assert.deepEqual(r.bajas.aplicados, { PIO: 1, RITA: 0 }); // INTELIA y DERMOFARMACIA: no están; RITA: nada
    const b = resolverBajas('PIO', [], CONCEPTOS_DE_BAJA, ['Sueldo titular', 'RS Sueldo Titular']);
    assert.deepEqual([b.categorias.size, b.ambiguos], [0, 1]); // dos categorías con ese nombre: no se aplica
  });
  test('fixtures: DERMOFARMACIA de PIO (fusionada) y «Sueldo titular» de PIO de baja; RITA ambiguo y sin la categoría; el Excel de baja no cuenta', () => {
    const semilla = { ...leerSemillaCashflow(), vencimientos: [] };
    const r = calcularCashflow(semilla);
    const dermo = linea(r, 'PIO', 'DERMOFARMACIA PERFUMERIA SL');
    assert.deepEqual([dermo.baja?.cita, dermo.celdas['2027-03-11']], [CITA, undefined]); // antes: el año anterior (−200)
    const st = linea(r, 'PIO', 'Sueldo titular');
    assert.deepEqual([st.categoria, st.baja?.excel_ignorado, st.celdas['2026-12-21'], st.celdas['2027-01-21']], ['RS Sueldo titular', { '2026-12-21': -3000, '2027-01-21': -3000 }, undefined, undefined]);
    assert.ok(r.vistas.RITA.lineas.filter((x) => x.concepto.startsWith('DERMO')).every((x) => x.baja === null));
    assert.deepEqual(r.bajas, { aplicados: { PIO: 3, RITA: 0 }, sin_coincidencia: 2, ambiguos: 1 });
    // Los saldos con las bajas nuevas = sin las filas del Excel de «Sueldo titular» y sin la previsión de DERMOFARMACIA de PIO.
    const sinNuevas = calcularCashflow({ ...semilla, tablas: { bajas: CONCEPTOS_DE_BAJA.slice(0, 1) } });
    const mas = (d: string, x: number) => Math.round(((sinNuevas.vistas.PIO.decenas[d].saldo as number) + x) * 100) / 100;
    assert.equal(r.vistas.PIO.decenas['2027-01-21'].saldo, mas('2027-01-21', 6000));
    assert.equal(r.vistas.PIO.decenas['2027-03-21'].saldo, mas('2027-03-21', 6200));
  });
});

describe('H7-REAL-12: check:real', () => {
  test('reclasificaciones_* y siempre_visibles_* (recuentos); fixtures: COFARES de RITA reclasificado, LIQUIDACIÓ COLEGI PIO existe y Bizum es un hueco', () => {
    const r = calcularCashflow({ ...leerSemillaCashflow(), vencimientos: [] });
    const d = validarDiagnostico(diagnosticoReglasPrevision(r));
    assert.deepEqual([d.reclasificaciones_aplicadas, d.reclasificaciones_sin_coincidencia, d.reclasificaciones_ambiguas, d.reclasificaciones_filas_pio, d.reclasificaciones_filas_rita], [1, 0, 0, 0, 40]);
    assert.deepEqual([d.siempre_visibles_pio_existen, d.siempre_visibles_pio_hueco, d.siempre_visibles_rita_existen, d.siempre_visibles_rita_hueco, d.siempre_visibles_pio_sin_categoria, d.siempre_visibles_rita_ambiguos],
      [1, 0, 0, 1, 0, 0]);
    assert.ok(!JSON.stringify(d).includes('Bizum') && !/LIQUIDACI|COLEGI/i.test(JSON.stringify(d)));
  });
  test('mayoristas: COFARES de RITA reclasificado entra aunque el texto del Excel no sea exactamente «COFARES»', () => {
    const importes = [...reales('RITA', 'RS Pago proveedores', 'COFARES SOC. COOP.', 3000, 1), fila('RITA', '2026-12-01', 'RS Pago proveedores', 'COFARES SOC. COOP.', 2000)];
    const datos = { importaciones: IMP, cuentas: CUENTAS, importes, saldos: SALDOS, otras_cuentas: [] };
    const diag = validarDiagnostico(diagnosticoCashflow(datos, '2026-12-03'));
    assert.deepEqual([diag.excel_gana_media_cofares_rita, diag.media_gana_excel_cofares_rita], [0, 1]);
    // Sin reclasificar (otra categoría de origen), no estaría: el texto no es un nombre de CORRESPONDENCIAS_PROVEEDOR.
    const otra = validarDiagnostico(diagnosticoCashflow({ ...datos, importes: importes.map((f) => ({ ...f, categoria: 'RS Proveedores' })) }, '2026-12-03'));
    assert.ok(!('media_gana_excel_cofares_rita' in otra));
  });
});
