// H7-VENC-2 (decisiones de Pío, 04/12 y 11/12/2026): «manda la factura, con aviso si no coincide». Motor puro.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CITA_FEDERACIO, CITA_MANDA_FACTURA, CITA_SERVICIO_FEDEFARMA, CONCEPTOS_CON_CIF, CONFIG_CASHFLOW, ESTADO_NO_REQUIERE_CONCILIACION, DIAS_DECENA_CONTIGUA, ESTADO_REVISION_PROVISIONAL, TOLERANCIA_FACTURA_EXCEL, UMBRAL_PARALELO_DECENAS,
  calcularCashflow, finDecena, ordinalDecena, siguienteDecena, sumarDias,
  CICLOS_FACTURACION, CITA_CICLO_FACTURACION, DIAS_MARGEN_CIERRE, cierreDecena, decenaCerrada, medianaDias, periodoCiclo, plazoDeVencimientos,
  type ConceptoConCif, type ImporteCashflow, type ImportacionCashflow, type Linea, type ResultadoCashflow, type SaldoCashflow, type VencimientoCashflow,
} from '../cashflow/cashflow.ts';
import { crearAdaptadorFixtures } from '../adaptador_fixtures.ts';
import { construirPantalla, crearAlmacenPagos } from '../pagos/pagos.ts';
import { leerSemillaPagos } from '../pagos/rutas.ts';
import { leerSemillaCashflow, vencimientosCashflow } from '../cashflow/rutas.ts';
import { diagnosticoFacturas } from '../cashflow/lectura_real.ts';

let n = 0;
const fila = (cuenta: string, d: string, categoria: string, concepto: string, importe: number): ImporteCashflow =>
  ({ id: `m${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
const banco = (cuenta: string, d: string, s: number | null, o: Partial<SaldoCashflow> = {}): SaldoCashflow =>
  ({ id: `s${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s, ...o });
const IMP: ImportacionCashflow[] = [{
  importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 10,
  importado_at: '2026-11-15T08:00:00.000Z', vigente: true,
}];
const CUENTAS = [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }];
let nv = 0;
/**
 * H7-VENC-3 (corrección 2): por defecto, fecha de factura 90 días antes del vencimiento (plazo 90): con hoy 16/11/2026,
 * las decenas de diciembre de 2026 y de 1–20/01/2027 están CERRADAS para los tres ciclos (manda la factura). Los casos
 * de decena PARCIAL dan su propia fecha de factura (o null: sin plazo).
 */
const PLAZO_PRUEBAS = 90;
const venc = (o: Partial<VencimientoCashflow>): VencimientoCashflow => {
  const v: VencimientoCashflow = {
    vencimiento_id: `v${++nv}`, factura_id: `f${nv}`, numero_factura: `N${nv}`, proveedor_comercial: 'ALLIANCE', proveedor_nombre: 'ALLIANCE',
    fecha_vencimiento: '2026-12-15', importe: 500, sentido: 'CARGO', estado_pago: 'PENDIENTE', fecha_pago: null, cargo_negativo: false, ...o,
  };
  return { ...v, fecha_factura: 'fecha_factura' in o ? o.fecha_factura : v.fecha_vencimiento === null ? null : sumarDias(v.fecha_vencimiento, -PLAZO_PRUEBAS) };
};
/** Reales por posición de decena (1.ª, 2.ª, 3.ª) de 06/2026 a la última decena real (11–20/11/2026). */
const reales = (concepto: string, porPosicion: [number, number, number], categoria = 'RS Pago mayorista', desde = '2026-06-01', hasta = '2026-11-11') => {
  const out: ImporteCashflow[] = [];
  for (let d = desde; d <= hasta; d = siguienteDecena(d)) if (porPosicion[ordinalDecena(d) - 1] !== 0) out.push(fila('PIO', d, categoria, concepto, porPosicion[ordinalDecena(d) - 1]));
  return out;
};
const saldos = [banco('PIO', '2026-06-01', 0, { saldo_bancos: null }), banco('PIO', '2026-11-11', 10000), banco('RITA', '2026-11-11', 0)];
const base = { hoy: '2026-11-16', importaciones: IMP, cuentas: CUENTAS, saldos };
const ALLIANCE = reales('ALLIANCE', [1000, 1000, 1000]);
const calc = (importes: ImporteCashflow[], vencimientos: VencimientoCashflow[], extra: Partial<Parameters<typeof calcularCashflow>[0]> = {}) =>
  calcularCashflow({ ...base, importes, vencimientos, ...extra });
const linea = (r: ResultadoCashflow, categoria: string, concepto: string, vista: 'PIO' | 'CONSOLIDADO' = 'PIO'): Linea => {
  const l = r.vistas[vista].lineas.find((x) => x.categoria === categoria && x.concepto === concepto);
  assert.ok(l, `falta ${categoria} / ${concepto}`);
  return l;
};
const celdas = (r: ResultadoCashflow, concepto = 'ALLIANCE', categoria = 'RS Pago mayorista') => linea(r, categoria, concepto).celdas;

describe('H7-VENC-2: constantes y tabla (único punto)', () => {
  test('tolerancia 0,10 €, decena contigua ±3 días, umbral 3 decenas, provisional = PENDIENTE_REVISION_PIO; ALLIANCE, COFARES y FEDERACIÓ de PIO', () => {
    assert.deepEqual([TOLERANCIA_FACTURA_EXCEL, DIAS_DECENA_CONTIGUA, UMBRAL_PARALELO_DECENAS, ESTADO_REVISION_PROVISIONAL], [0.1, 3, 3, 'PENDIENTE_REVISION_PIO']);
    assert.deepEqual(CONCEPTOS_CON_CIF.map((e) => [e.cuenta, e.categoria, e.concepto, e.comercial, e.cif, e.cita]), [
      ['PIO', 'RS Pago mayorista', 'ALLIANCE', 'ALLIANCE', null, 'Pío 04/12 y 11/12'],
      ['PIO', 'RS Pago mayorista', 'COFARES', 'COFARES', null, 'Pío 04/12 y 11/12'],
      ['PIO', 'RS Pago mayorista', 'FEDERACIÓ', 'FEDEFARMA', null, CITA_FEDERACIO],
    ]);
    assert.ok(!('vencimientos_como_minimo' in CONFIG_CASHFLOW));
  });
});

describe('H7-VENC-2: manda la factura', () => {
  test('frente al Excel de su decena: cuenta la factura; aviso solo si |factura − Excel| ≥ 0,10 €', () => {
    const conExcel = (factura: number) => calc([...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 500)], [venc({ importe: factura })]);
    const r9 = conExcel(500.09);
    const c9 = celdas(r9)['2026-12-11'];
    assert.deepEqual([c9.fuente, c9.importe, c9.excel, c9.diferencia, c9.factura?.aviso_importe, c9.comparada], ['VENCIMIENTOS', -500.09, -500, false, false, { fuente: 'EXCEL', importe: -500 }]);
    assert.equal(r9.facturas.avisos.length, 0);
    const r10 = conExcel(500.1);
    const c10 = celdas(r10)['2026-12-11'];
    assert.deepEqual([c10.importe, c10.diferencia, c10.factura?.aviso_importe, c10.factura?.diferencia], [-500.1, true, true, -0.1]);
    assert.deepEqual(r10.facturas.avisos.map((a) => [a.tipo, a.decena, a.factura, a.excel, a.diferencia, a.comercial, a.concepto]),
      [['IMPORTE', '2026-12-11', -500.1, -500, -0.1, 'ALLIANCE', 'ALLIANCE']]);
    // Mayor o menor que el Excel: siempre la factura (antes, el mayor).
    assert.equal(celdas(conExcel(7000))['2026-12-11'].importe, -7000);
    assert.equal(celdas(conExcel(70))['2026-12-11'].importe, -70);
  });

  test('factura en revisión de Pío: entra con su importe, marcada como provisional', () => {
    const r = calc(ALLIANCE, [venc({ estado_revision: ESTADO_REVISION_PROVISIONAL, importe: 1200 })]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.factura?.provisional, r.facturas.decenas.provisional], ['VENCIMIENTOS', -1200, true, 1]);
    const v = calc(ALLIANCE, [venc({ estado_revision: 'VALIDADA_PIO', importe: 1200 })]);
    assert.equal(celdas(v)['2026-12-11'].factura?.provisional, false);
  });

  test('apunte manual y factura en la misma decena: el apunte no suma (queda a la vista)', () => {
    const r = calc(ALLIANCE, [venc({})], { apuntes_manuales: [{ cuenta: 'PIO', decena_inicio: '2026-12-11', categoria: 'RS Pago mayorista', concepto: 'ALLIANCE', importe: 900 }] });
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.comparada, c.factura?.apunte_no_suma, r.facturas.decenas.apunte_no_suma], ['VENCIMIENTOS', -500, { fuente: 'MANUAL', importe: -900 }, -900, 1]);
    assert.equal(r.vistas.PIO.decenas['2026-12-11'].salidas, -500);
  });

  test('Excel vacío en la decena (y en las contiguas): sin aviso', () => {
    const r = calc(ALLIANCE, [venc({})]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.diferencia, c.factura?.excel, c.factura?.excel_decena, r.facturas.avisos.length], ['VENCIMIENTOS', -500, false, null, null, 0]);
  });

  test('la media no suma en una decena con factura (regla 4: la diferencia del mes solo va a decenas sin factura)', () => {
    // Las tres decenas de diciembre con factura (1.500 frente a la media del mes, 3.000): solo las facturas.
    const r = calc(ALLIANCE, ['2026-12-05', '2026-12-15', '2026-12-25'].map((f) => venc({ fecha_vencimiento: f })));
    const c = celdas(r);
    assert.deepEqual(['2026-12-01', '2026-12-11', '2026-12-21'].map((d) => [c[d].fuente, c[d].importe, c[d].suma_media]),
      [['VENCIMIENTOS', -500, null], ['VENCIMIENTOS', -500, null], ['VENCIMIENTOS', -500, null]]);
    assert.equal(c['2026-12-11'].mes?.gana, 'CONOCIDO');
    // Con una decena sin factura, la diferencia (2.500) va a ella.
    const r1 = calc(ALLIANCE, [venc({ fecha_vencimiento: '2026-12-15' })]);
    assert.deepEqual([celdas(r1)['2026-12-01'].importe, celdas(r1)['2026-12-11'].importe, celdas(r1)['2026-12-21']], [-2500, -500, undefined]);
  });

  test('decena con solo abonos: no sustituye (sigue el Excel) y se ve en la celda; con un cargo, el neto', () => {
    const excel = [...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 800)];
    const r = calc(excel, [venc({ sentido: 'ABONO', importe: 100 })]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.factura?.motivo, c.vencimientos?.neto, r.fuera.venc_solo_abono.length, r.facturas.decenas.solo_abono], ['EXCEL', -800, 'SOLO_ABONO', -100, 1, 1]);
    const conCargo = calc(excel, [venc({ sentido: 'ABONO', importe: 100 }), venc({ importe: 900 })]);
    assert.deepEqual([celdas(conCargo)['2026-12-11'].fuente, celdas(conCargo)['2026-12-11'].importe, celdas(conCargo)['2026-12-11'].diferencia], ['VENCIMIENTOS', -800, false]);
  });

  test('importe negativo (HEFAME): fuera, con aviso NEGATIVO; manda lo de siempre', () => {
    const r = calc([...reales('HEFAME', [300, 300, 300]), fila('PIO', '2026-12-11', 'RS Pago mayorista', 'HEFAME', 300)],
      [venc({ proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', importe: -200, cargo_negativo: true })]);
    const c = celdas(r, 'HEFAME')['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.factura], ['EXCEL', -300, null]);
    assert.deepEqual(r.facturas.avisos.map((a) => [a.tipo, a.comercial, a.decena, a.factura]), [['NEGATIVO', 'HEFAME', '2026-12-11', -200]]);
    assert.equal(r.fuera.venc_no_suman.length, 1);
  });
});

describe('H7-VENC-2: decena contigua (±3 días del borde, un solo cómputo)', () => {
  test('vencimiento el 09/12 y Excel en 11–20/12: aviso de fecha; ese Excel no suma', () => {
    const r = calc([...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 1000)], [venc({ fecha_vencimiento: '2026-12-09', importe: 1000 })]);
    const c = celdas(r);
    assert.deepEqual([c['2026-12-01'].fuente, c['2026-12-01'].importe, c['2026-12-01'].factura?.aviso_fecha, c['2026-12-01'].factura?.aviso_importe,
      c['2026-12-01'].factura?.excel_decena, c['2026-12-01'].factura?.fecha, c['2026-12-01'].diferencia],
    ['VENCIMIENTOS', -1000, true, false, '2026-12-11', '2026-12-09', true]);
    assert.deepEqual([c['2026-12-11'].fuente, c['2026-12-11'].en_saldo, c['2026-12-11'].factura?.motivo, c['2026-12-11'].factura?.absorbida_por], ['EXCEL', false, 'ABSORBIDA', '2026-12-01']);
    // Un solo cómputo: el mes suma la media (3.000): factura 1.000 + la diferencia (2.000) en 21–31/12.
    const d = r.vistas.PIO.decenas;
    assert.deepEqual([d['2026-12-01'].salidas, d['2026-12-11'].salidas, d['2026-12-21'].salidas], [-1000, null, -2000]);
    assert.deepEqual(r.facturas.avisos.map((a) => [a.tipo, a.decena, a.excel_decena, a.fecha]), [['FECHA', '2026-12-01', '2026-12-11', '2026-12-09']]);
    assert.equal(r.facturas.decenas.absorbida, 1);
  });

  test('hacia atrás (12/12 con Excel en 1–10/12) y con aviso de importe si además no coincide', () => {
    const r = calc([...ALLIANCE, fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE', 1000)], [venc({ fecha_vencimiento: '2026-12-12', importe: 1050 })]);
    const c = celdas(r);
    assert.deepEqual([c['2026-12-11'].importe, c['2026-12-11'].factura?.aviso_fecha, c['2026-12-11'].factura?.diferencia, c['2026-12-01'].en_saldo], [-1050, true, -50, false]);
    assert.deepEqual(r.facturas.avisos.map((a) => a.tipo).sort(), ['FECHA', 'IMPORTE']);
  });

  test('a más de 3 días del borde (07/12): no se emparejan; cada uno cuenta en su decena', () => {
    const r = calc([...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 1000)], [venc({ fecha_vencimiento: '2026-12-07', importe: 1000 })]);
    const c = celdas(r);
    assert.deepEqual([c['2026-12-01'].importe, c['2026-12-01'].diferencia, c['2026-12-11'].fuente, c['2026-12-11'].en_saldo, r.facturas.avisos.length], [-1000, false, 'EXCEL', true, 0]);
  });

  test('la contigua con factura propia no se absorbe', () => {
    const r = calc([...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 1000)],
      [venc({ fecha_vencimiento: '2026-12-09', importe: 1000 }), venc({ fecha_vencimiento: '2026-12-15', importe: 1000 })]);
    const c = celdas(r);
    assert.deepEqual([c['2026-12-01'].factura?.aviso_fecha, c['2026-12-11'].fuente, c['2026-12-11'].en_saldo], [false, 'VENCIMIENTOS', true]);
  });
});

describe('H7-VENC-2: enlace concepto ↔ factura (CIF; si no, nombre comercial exacto)', () => {
  const tabla = (o: Partial<ConceptoConCif> = {}): ConceptoConCif[] => [{ cuenta: 'PIO', categoria: 'RS Pago mayorista', concepto: 'ALLIANCE', comercial: 'ALLIANCE', cif: null, cita: 'prueba', ...o }];
  test('por CIF, aunque el nombre comercial sea otro', () => {
    const r = calc(ALLIANCE, [venc({ proveedor_cif: 'b12345678', proveedor_comercial: 'OTRO' })], { tablas: { conceptos_cif: tabla({ cif: 'B-12345678' }) } });
    assert.deepEqual([celdas(r)['2026-12-11'].fuente, r.facturas.enlace.por_cif, r.facturas.enlace.por_nombre], ['VENCIMIENTOS', 1, 0]);
  });
  test('H7-VENC-3 (red de seguridad): ALLIANCE, COFARES o FEDERACIÓ sin fila en el Excel: como en d7b4611, la línea se crea en «RS Proveedores» y entran con «gana el mayor» (nunca «sin concepto»)', () => {
    const r = calc(reales('Otro', [100, 100, 100]), [venc({}), venc({ proveedor_comercial: 'COFARES', proveedor_nombre: 'COFARES' })]);
    assert.deepEqual([celdas(r, 'ALLIANCE', 'RS Proveedores')['2026-12-11'].fuente, celdas(r, 'COFARES', 'RS Proveedores')['2026-12-11'].fuente], ['VENCIMIENTOS', 'VENCIMIENTOS']);
    assert.deepEqual([r.fuera.venc_sin_concepto.length, r.facturas.enlace.sin_concepto, r.facturas.conceptos_cif, r.facturas.regla, r.facturas.avisos.length],
      [0, 0, { aplicados: 0, sin_coincidencia: 3, ambiguos: 0, vuelta_regla_anterior: 2 }, { manda_factura: 0, gana_mayor: 2 }, 0]);
  });
  test('H7-VENC-3 (red de seguridad): fila de lista blanca inexistente (ALLIANCE en «RS Proveedores», no en «RS Pago mayorista»): los vencimientos de Alliance entran por la regla anterior, no a «sin concepto»', () => {
    const imp = [...reales('ALLIANCE', [1000, 1000, 1000], 'RS Proveedores'), fila('PIO', '2026-12-11', 'RS Proveedores', 'ALLIANCE', 1000)];
    const vs = [venc({ importe: 500 }), venc({ fecha_vencimiento: '2026-12-25', importe: 1800 })];
    const r = calc(imp, vs);
    const c = celdas(r, 'ALLIANCE', 'RS Proveedores');
    // 11–20/12: Excel 1.000 frente a 500 → gana el mayor (el Excel), los 500 como «comparada»; 21–31/12: 1.800 > media.
    assert.deepEqual([c['2026-12-11'].fuente, c['2026-12-11'].importe, c['2026-12-11'].factura, c['2026-12-11'].comparada], ['EXCEL', -1000, null, { fuente: 'VENCIMIENTOS', importe: -500 }]);
    assert.deepEqual([c['2026-12-21'].fuente, c['2026-12-21'].importe, c['2026-12-21'].factura], ['VENCIMIENTOS', -1800, null]);
    assert.deepEqual([r.fuera.venc_sin_concepto.length, r.facturas.conceptos_cif.sin_coincidencia, r.facturas.conceptos_cif.vuelta_regla_anterior, r.facturas.regla, r.facturas.avisos.length],
      [0, 3, 2, { manda_factura: 0, gana_mayor: 2 }, 0]);
    // Igual que la regla anterior (MAYOR) en esas celdas.
    const m = celdas(calc(imp, vs, { regla_vencimientos: 'MAYOR' }), 'ALLIANCE', 'RS Proveedores');
    for (const d of ['2026-12-11', '2026-12-21']) assert.deepEqual([c[d].fuente, c[d].importe], [m[d].fuente, m[d].importe]);
    const diag = diagnosticoFacturas(r, r);
    assert.deepEqual([diag.conceptos_cif_vuelta_regla_anterior, diag.venc_enlace_sin_concepto], [2, 0]);
  });
  test('exacto, nunca por prefijo: «ALLIANCE SL» no es ALLIANCE (H7-VENC-3: la factura va a la línea ALLIANCE de d7b4611, no a «ALLIANCE SL»)', () => {
    const r = calc(reales('ALLIANCE SL', [1000, 1000, 1000]), [venc({})]);
    assert.deepEqual([celdas(r, 'ALLIANCE SL')['2026-12-11'].fuente, celdas(r, 'ALLIANCE', 'RS Proveedores')['2026-12-11'].fuente, r.facturas.enlace.sin_concepto],
      ['MEDIA', 'VENCIMIENTOS', 0]);
  });
  test('sin mayúsculas, acentos ni espacios dobles; dos líneas que coinciden → ambiguo, no se aplica la lista blanca (H7-VENC-3: regla anterior)', () => {
    const r = calc([...reales('alliance', [1000, 1000, 1000])], [venc({})]);
    assert.equal(celdas(r, 'alliance')['2026-12-11'].fuente, 'VENCIMIENTOS');
    const amb = calc([...ALLIANCE, ...reales('Alliance', [10, 10, 10])], [venc({})]);
    // Red de seguridad: como en d7b4611, la primera línea de su nombre comercial, con «gana el mayor» (1.000 > 500).
    assert.deepEqual([amb.facturas.conceptos_cif.ambiguos, amb.facturas.conceptos_cif.vuelta_regla_anterior, amb.fuera.venc_ambiguos.length, amb.facturas.enlace.ambiguos, amb.facturas.regla],
      [1, 1, 0, 0, { manda_factura: 0, gana_mayor: 1 }]);
  });
  test('proveedor fuera de la tabla (HEFAME): la única línea de su nombre comercial; con dos (otra categoría), ambiguo', () => {
    const una = calc(reales('HEFAME', [300, 300, 300]), [venc({ proveedor_comercial: 'HEFAME' })]);
    assert.equal(celdas(una, 'HEFAME')['2026-12-11'].fuente, 'VENCIMIENTOS');
    const dos = calc([...reales('HEFAME', [300, 300, 300]), ...reales('HEFAME', [10, 10, 10], 'RS Gastos generales')], [venc({ proveedor_comercial: 'HEFAME' })]);
    assert.deepEqual([dos.fuera.venc_ambiguos.length, celdas(dos, 'HEFAME')['2026-12-11'].fuente], [1, 'MEDIA']);
  });
  test('H7-VENC-3: FEDEFARMA ya está en la tabla: enlaza con la fila exacta FEDERACIÓ de «RS Pago mayorista» (una línea FEDEFARMA aparte no la hace ambigua)', () => {
    const dos = calc([...reales('FEDERACIÓ', [300, 300, 300]), ...reales('FEDEFARMA', [10, 10, 10])], [venc({ proveedor_comercial: 'FEDEFARMA' })]);
    assert.deepEqual([dos.fuera.venc_ambiguos.length, celdas(dos, 'FEDERACIÓ')['2026-12-11'].fuente, celdas(dos, 'FEDEFARMA')['2026-12-11'].fuente, dos.facturas.enlace.por_nombre],
      [0, 'VENCIMIENTOS', 'MEDIA', 1]);
    // Sin la fila FEDERACIÓ en esa categoría: red de seguridad, la línea de su nombre comercial (otra categoría), con
    // «gana el mayor» (nunca «sin concepto»).
    const sin = calc(reales('FEDERACIÓ', [300, 300, 300], 'RS Gastos generales'), [venc({ proveedor_comercial: 'FEDEFARMA' })]);
    assert.deepEqual([sin.fuera.venc_sin_concepto.length, sin.facturas.conceptos_cif.sin_coincidencia, sin.facturas.conceptos_cif.vuelta_regla_anterior, celdas(sin, 'FEDERACIÓ', 'RS Gastos generales')['2026-12-11'].fuente],
      [0, 3, 1, 'VENCIMIENTOS']);
  });
});

describe('H7-VENC-2: préstamo de Alliance (fila propia del Excel, sin factura): los vencimientos nunca lo sustituyen', () => {
  const prestamo = [
    ...reales('ALLIANCE PRÉSTAMO', [4120.25, 0, 0]), fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE PRÉSTAMO', 4120.25),
    ...reales('ALLIANCE', [4120.25, 0, 0], 'RS Préstamos'), fila('PIO', '2026-12-01', 'RS Préstamos', 'ALLIANCE', 4120.25),
  ];
  test('misma decena que una factura de ALLIANCE: la factura va a la fila ALLIANCE de «RS Proveedores»; el préstamo, con su regla de siempre', () => {
    const r = calc([...ALLIANCE, ...prestamo], [venc({ fecha_vencimiento: '2026-12-05', importe: 7000 })]);
    const a = celdas(r)['2026-12-01'];
    assert.deepEqual([a.fuente, a.importe], ['VENCIMIENTOS', -7000]);
    for (const [cat, con] of [['RS Pago mayorista', 'ALLIANCE PRÉSTAMO'], ['RS Préstamos', 'ALLIANCE']]) {
      const p = celdas(r, con, cat);
      assert.deepEqual([p['2026-12-01'].fuente, p['2026-12-01'].importe, p['2026-12-01'].factura, p['2026-12-01'].vencimientos], ['EXCEL', -4120.25, null, null], `${cat} / ${con}`);
      // Sin Excel: la media de su posición (4.120,25 en la 1.ª decena), como siempre.
      assert.deepEqual([p['2027-01-01'].fuente, p['2027-01-01'].importe], ['MEDIA', -4120.25], `${cat} / ${con}`);
      assert.ok(Object.values(p).every((c) => c.factura === null && c.vencimientos === null), `${cat} / ${con}`);
    }
    assert.deepEqual([r.facturas.enlace.por_nombre, r.facturas.enlace.ambiguos, r.facturas.conceptos_cif.aplicados], [1, 0, 1]);
  });
  test('sin la tabla, «ALLIANCE» en dos categorías es ambiguo: falla cerrado (ninguna línea recibe la factura)', () => {
    const r = calc([...ALLIANCE, ...prestamo], [venc({ fecha_vencimiento: '2026-12-05', importe: 7000 })], { tablas: { conceptos_cif: [] } });
    assert.deepEqual([r.fuera.venc_ambiguos.length, celdas(r, 'ALLIANCE', 'RS Préstamos')['2026-12-01'].importe], [1, -4120.25]);
  });
});

describe('H7-VENC-2: contador en paralelo (decenas reales; solo informativo)', () => {
  const pagadoEl = (f: string, importe = 1000) => venc({ fecha_vencimiento: f, importe, estado_pago: 'PAGADO_BANCO', fecha_pago: f });
  test('decenas seguidas sin avisos desde la última real; con aviso, solo factura y solo Excel', () => {
    const r = calc(ALLIANCE, [pagadoEl('2026-11-15'), pagadoEl('2026-11-05'), pagadoEl('2026-10-25'), pagadoEl('2026-10-15', 1100)]);
    const p = r.facturas.paralelo.find((x) => x.comercial === 'ALLIANCE');
    // 17 decenas reales con Excel (06/2026 a 11–20/11/2026): 3 OK seguidas, 1 con aviso, 13 solo Excel. COFARES: sin fila.
    assert.deepEqual(p && [p.seguidas, p.umbral, p.ok, p.con_aviso, p.solo_factura, p.solo_excel], [3, 3, 3, 1, 0, 13]);
    assert.ok(!r.facturas.paralelo.some((x) => x.comercial === 'COFARES'));
  });
  test('factura sola y Excel solo en la decena contigua (a 3 días o menos): un aviso de fecha', () => {
    const r = calc([fila('PIO', '2026-06-01', 'RS Pago mayorista', 'ALLIANCE', 1000), fila('PIO', '2026-11-11', 'RS Pago mayorista', 'ALLIANCE', 1000)], [pagadoEl('2026-11-09')]);
    const p = r.facturas.paralelo.find((x) => x.comercial === 'ALLIANCE');
    assert.deepEqual(p && [p.seguidas, p.ok, p.con_aviso, p.solo_factura, p.solo_excel], [0, 0, 1, 0, 1]);
  });
});

describe('H7-VENC-2: regla anterior (MAYOR) solo para check:real', () => {
  test('Excel 1.000 y factura 500: antes ganaba el Excel; ahora manda la factura', () => {
    const imp = [...ALLIANCE, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 1000)];
    const antes = celdas(calc(imp, [venc({})], { regla_vencimientos: 'MAYOR' }))['2026-12-11'];
    const ahora = celdas(calc(imp, [venc({})]))['2026-12-11'];
    assert.deepEqual([antes.fuente, antes.importe, antes.factura, ahora.fuente, ahora.importe], ['EXCEL', -1000, null, 'VENCIMIENTOS', -500]);
  });
});

describe('H7-VENC-3 (corrección 2): decena PARCIAL / CERRADA por proveedor de la lista blanca', () => {
  const A4000 = reales('ALLIANCE', [4000, 4000, 4000]);
  /** Factura de ALLIANCE con plazo de 30 días (fecha de factura = vencimiento − 30). */
  const a30 = (fecha: string, importe: number) => venc({ fecha_vencimiento: fecha, fecha_factura: sumarDias(fecha, -30), importe });
  test('constantes: ciclos (Alliance decena, Cofares quincena, Fedefarma mes; ciclo de facturación, H7-LAB-1) y margen de 5 días', () => {
    const cita = 'ciclo de facturación (REGLAS_CRITICAS ae8fbc4)';
    assert.deepEqual(CICLOS_FACTURACION.map((c) => [c.comercial, c.ciclo, c.cita]), [['ALLIANCE', 'DECENA', cita], ['COFARES', 'QUINCENA', cita], ['FEDEFARMA', 'MES', cita]]);
    assert.equal(CITA_CICLO_FACTURACION, cita);
    assert.equal(DIAS_MARGEN_CIERRE, 5);
  });
  test('plazo: mediana (días) de vencimiento − fecha de factura, una por factura (su primer vencimiento), solo cargos con las dos fechas', () => {
    const vs = [
      venc({ factura_id: 'a', fecha_vencimiento: '2026-12-21', fecha_factura: '2026-12-01' }), // 20
      venc({ factura_id: 'a', fecha_vencimiento: '2027-01-21', fecha_factura: '2026-12-01' }), // misma factura: cuenta el primero
      venc({ factura_id: 'b', fecha_vencimiento: '2026-12-31', fecha_factura: '2026-12-01' }), // 30
      venc({ factura_id: 'c', fecha_vencimiento: '2027-01-10', fecha_factura: '2026-12-01' }), // 40
      venc({ factura_id: 'd', fecha_vencimiento: '2026-12-31', fecha_factura: '2026-10-01', sentido: 'ABONO' }), // abono: fuera
      venc({ factura_id: 'e', fecha_vencimiento: '2026-12-31', fecha_factura: null }), // sin fecha: fuera
    ];
    assert.deepEqual(plazoDeVencimientos(vs), { plazo: 30, facturas_base: 3 });
    assert.deepEqual(plazoDeVencimientos(vs.slice(0, 3)), { plazo: 25, facturas_base: 2 }); // (20 + 30) / 2
    assert.deepEqual(plazoDeVencimientos([]), { plazo: null, facturas_base: 0 });
    assert.equal(medianaDias([20, 31]), 25);
  });
  test('cierre: fin del último periodo de facturación (fin de decena − plazo, ampliado al ciclo) + 5 días; sin plazo o sin ciclo, nunca', () => {
    assert.deepEqual(periodoCiclo('2026-11-16', 'QUINCENA'), { inicio: '2026-11-16', fin: '2026-11-30' });
    assert.deepEqual(periodoCiclo('2026-11-16', 'DECENA'), { inicio: '2026-11-11', fin: '2026-11-20' });
    assert.deepEqual(periodoCiclo('2026-02-03', 'MES'), { inicio: '2026-02-01', fin: '2026-02-28' });
    // 11–20/12/2026 con plazo 30: facturas del 11 al 20/11 → decena 11–20/11 (cerrada desde el 25/11), quincena y mes 30/11 (05/12).
    assert.deepEqual(cierreDecena('2026-12-11', 30, 'DECENA'), { fin_periodo: '2026-11-20', cerrada_desde: '2026-11-25' });
    assert.deepEqual(cierreDecena('2026-12-11', 30, 'QUINCENA'), { fin_periodo: '2026-11-30', cerrada_desde: '2026-12-05' });
    assert.deepEqual(cierreDecena('2026-12-11', 30, 'MES'), { fin_periodo: '2026-11-30', cerrada_desde: '2026-12-05' });
    assert.deepEqual([decenaCerrada('2026-12-11', '2026-11-24', 30, 'DECENA'), decenaCerrada('2026-12-11', '2026-11-25', 30, 'DECENA')], [false, true]);
    assert.deepEqual([decenaCerrada('2026-12-11', '2027-12-31', null, 'DECENA'), decenaCerrada('2026-12-11', '2027-12-31', 30, null), cierreDecena('2026-12-11', null, 'MES')], [false, false, null]);
  });
  test('parcial sin Excel: factura 458 frente a la media 4.000 → 4.000, marca «p» (PARCIAL), sin aviso', () => {
    const r = calc(A4000, [a30('2026-12-15', 458)]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.en_saldo, c.diferencia, c.factura?.motivo, c.factura?.aviso_importe], ['VENCIMIENTOS', -4000, true, false, 'PARCIAL', false]);
    assert.deepEqual(c.factura?.parcial, { facturado: -458, facturas: 1, esperado: -4000, esperado_fuente: 'MEDIA', pendiente: -3542, gana: 'ESTIMACION', plazo: 30, ciclo: 'DECENA', cerrada_desde: '2026-11-25' });
    assert.deepEqual([r.facturas.avisos.length, r.facturas.parcial, r.facturas.plazos.find((p) => p.comercial === 'ALLIANCE')],
      [0, { decenas_parciales: 1, decenas_cerradas: 0, gana_estimacion: 1, gana_factura: 0 }, { comercial: 'ALLIANCE', ciclo: 'DECENA', plazo: 30, facturas_base: 1 }]);
    // La media no se suma dos veces en esa decena: el mes suma la media (12.000).
    const ds = r.vistas.PIO.decenas;
    assert.equal(['2026-12-01', '2026-12-11', '2026-12-21'].reduce((s, d) => s + (ds[d].salidas ?? 0), 0), -12000);
    const diag = diagnosticoFacturas(r, r);
    assert.deepEqual([diag.venc_decenas_parciales, diag.venc_decenas_cerradas, diag.venc_parcial_gana_estimacion, diag.venc_parcial_gana_factura, diag.plazo_mediana_alliance, diag.facturas_base_alliance],
      [1, 0, 1, 0, 30, 1]);
  });
  test('parcial con Excel: factura 458 frente al Excel 4.000 → 4.000, sin aviso de importe', () => {
    const r = calc([...A4000, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 4000)], [a30('2026-12-15', 458)]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.fuente, c.importe, c.diferencia, c.factura?.motivo, c.factura?.aviso_importe, c.factura?.excel, c.factura?.parcial?.esperado_fuente, c.factura?.parcial?.pendiente],
      ['VENCIMIENTOS', -4000, false, 'PARCIAL', false, -4000, 'EXCEL', -3542]);
    assert.equal(r.facturas.avisos.length, 0);
  });
  test('parcial con factura mayor: 6.000 frente al Excel 4.000 → 6.000 (gana la factura; falta por facturar 0)', () => {
    const r = calc([...A4000, fila('PIO', '2026-12-11', 'RS Pago mayorista', 'ALLIANCE', 4000)], [a30('2026-12-15', 6000)]);
    const c = celdas(r)['2026-12-11'];
    assert.deepEqual([c.importe, c.factura?.motivo, c.factura?.parcial?.gana, c.factura?.parcial?.pendiente, c.diferencia, r.facturas.avisos.length], [-6000, 'PARCIAL', 'FACTURA', 0, false, 0]);
    assert.deepEqual(r.facturas.parcial, { decenas_parciales: 1, decenas_cerradas: 0, gana_estimacion: 0, gana_factura: 1 });
  });
  test('cerrada con Excel: manda la factura (458), con aviso de importe frente al Excel 4.000; sin Excel, la factura sin aviso', () => {
    // 1–10/12/2026 con plazo 30: facturas de 1–10/11, cerrada desde el 15/11 (hoy 16/11).
    const r = calc([...A4000, fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE', 4000)], [a30('2026-12-05', 458)]);
    const c = celdas(r)['2026-12-01'];
    assert.deepEqual([c.fuente, c.importe, c.factura?.motivo, c.factura?.aviso_importe, c.factura?.diferencia, c.factura?.parcial], ['VENCIMIENTOS', -458, 'FACTURA', true, 3542, undefined]);
    assert.deepEqual([r.facturas.avisos.map((a) => a.tipo), r.facturas.parcial], [['IMPORTE'], { decenas_parciales: 0, decenas_cerradas: 1, gana_estimacion: 0, gana_factura: 0 }]);
    const sin = calc(A4000, [a30('2026-12-05', 458)]);
    assert.deepEqual([celdas(sin)['2026-12-01'].importe, celdas(sin)['2026-12-01'].factura?.motivo, sin.facturas.avisos.length], [-458, 'FACTURA', 0]);
  });
  test('sin plazo calculable (facturas sin fecha): nunca cerrada → parcial (el mayor), aunque la decena ya lo estaría', () => {
    const r = calc([...A4000, fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE', 4000)], [venc({ fecha_vencimiento: '2026-12-05', fecha_factura: null, importe: 458 })]);
    const c = celdas(r)['2026-12-01'];
    assert.deepEqual([c.importe, c.factura?.motivo, c.factura?.parcial?.plazo, c.factura?.parcial?.cerrada_desde, r.facturas.avisos.length], [-4000, 'PARCIAL', null, null, 0]);
    assert.deepEqual(r.facturas.plazos.find((p) => p.comercial === 'ALLIANCE'), { comercial: 'ALLIANCE', ciclo: 'DECENA', plazo: null, facturas_base: 0 });
    const diag = diagnosticoFacturas(r, r);
    assert.deepEqual([diag.plazo_disponible_alliance, 'plazo_mediana_alliance' in diag, diag.facturas_base_alliance], [false, false, 0]);
  });
  test('fuera de la lista blanca (HEFAME) no cambia: gana el mayor, sin parcial ni cerrada', () => {
    const r = calc(reales('HEFAME', [4000, 4000, 4000]), [venc({ proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', importe: 458, fecha_factura: null })]);
    const c = celdas(r, 'HEFAME')['2026-12-11'];
    assert.deepEqual([c.factura, r.facturas.parcial.decenas_parciales, r.facturas.regla.gana_mayor], [null, 0, 1]);
  });
});

describe('H7-VENC-2: lista blanca de «manda la factura» («Pío 11/12: solo filas de facturas con autoridad nocturna»)', () => {
  const FEDERACIO = reales('FEDERACIÓ', [0, 0, 1500]);
  const fedefarma = (importe: number) => venc({ proveedor_comercial: 'FEDEFARMA', proveedor_nombre: 'FEDEFARMA', fecha_vencimiento: '2026-12-25', importe });
  test('cita y lista cerrada: solo las filas de CONCEPTOS_CON_CIF (ALLIANCE, COFARES y, con H7-VENC-3, FEDERACIÓ)', () => {
    assert.equal(CITA_MANDA_FACTURA, 'Pío 11/12: solo filas de facturas con autoridad nocturna');
    assert.equal(CITA_FEDERACIO, 'Pío 11/12: fila solo facturas, sin préstamos; Fedefarma con autoridad nocturna desde la noche 11→12/12 (fedefarma-local 1.3.2); condiciones confirmadas 13/12');
    assert.equal(CITA_SERVICIO_FEDEFARMA, 'Marc 13/12: en el Excel van dentro de la fila FEDERACIÓ');
    assert.equal(ESTADO_NO_REQUIERE_CONCILIACION, 'NO_REQUIERE_CONCILIACION');
    assert.deepEqual(CONCEPTOS_CON_CIF.map((e) => e.concepto), ['ALLIANCE', 'COFARES', 'FEDERACIÓ']);
  });
  test('H7-VENC-3: factura Fedefarma 60 € frente al Excel FEDERACIÓ 1.500 en la misma decena: manda la factura (60), con aviso de importe', () => {
    const r = calc([...FEDERACIO, fila('PIO', '2026-12-21', 'RS Pago mayorista', 'FEDERACIÓ', 1500)], [fedefarma(60)]);
    const c = celdas(r, 'FEDERACIÓ')['2026-12-21'];
    assert.deepEqual([c.fuente, c.importe, c.excel, c.factura?.motivo, c.factura?.aviso_importe, c.factura?.diferencia, c.comparada, c.vencimientos?.comercial],
      ['VENCIMIENTOS', -60, -1500, 'FACTURA', true, 1440, { fuente: 'EXCEL', importe: -1500 }, 'FEDEFARMA']);
    assert.deepEqual(r.facturas.avisos.map((a) => [a.tipo, a.concepto, a.comercial, a.decena]), [['IMPORTE', 'FEDERACIÓ', 'FEDEFARMA', '2026-12-21']]);
    assert.deepEqual([r.facturas.decenas.factura, r.facturas.regla], [1, { manda_factura: 1, gana_mayor: 0 }]);
    assert.equal(r.vistas.PIO.decenas['2026-12-21'].salidas, -60);
    // Con la regla anterior (check:real), gana el mayor: el Excel.
    const m = celdas(calc([...FEDERACIO, fila('PIO', '2026-12-21', 'RS Pago mayorista', 'FEDERACIÓ', 1500)], [fedefarma(60)], { regla_vencimientos: 'MAYOR' }), 'FEDERACIÓ')['2026-12-21'];
    assert.deepEqual([m.fuente, m.importe, m.factura], ['EXCEL', -1500, null]);
  });
  test('H7-VENC-3: mercancía Fedefarma + factura de servicio NO_REQUIERE_CONCILIACION en la misma decena: cuenta la suma en FEDERACIÓ, un solo cómputo; check:real la cuenta', () => {
    const imp = [...FEDERACIO, fila('PIO', '2026-12-21', 'RS Pago mayorista', 'FEDERACIÓ', 1285.4)];
    const vs = [fedefarma(1200), { ...fedefarma(85.4), estado_conciliacion_cf: ESTADO_NO_REQUIERE_CONCILIACION }];
    const r = calc(imp, vs);
    const c = celdas(r, 'FEDERACIÓ')['2026-12-21'];
    assert.deepEqual([c.fuente, c.importe, c.en_saldo, c.factura?.motivo, c.factura?.aviso_importe, c.vencimientos?.incluidos.length, c.vencimientos?.neto],
      ['VENCIMIENTOS', -1285.4, true, 'FACTURA', false, 2, 1285.4]);
    assert.deepEqual([r.facturas.avisos.length, r.facturas.regla], [0, { manda_factura: 1, gana_mayor: 0 }]);
    // Un solo cómputo: ni el Excel ni la media de FEDERACIÓ suman en esa decena.
    assert.equal(r.vistas.PIO.decenas['2026-12-21'].salidas, -1285.4);
    const d = diagnosticoFacturas(r, calc(imp, vs, { regla_vencimientos: 'MAYOR' }));
    assert.deepEqual([d.vencimientos_servicio_fedefarma, d.vencimientos_servicio_fedefarma_eur, d.venc_regla_manda_factura, d.venc_regla_gana_mayor], [1, 85, 1, 0]);
    // Solo el servicio, sin mercancía: también es factura de FEDERACIÓ.
    const s = celdas(calc([...FEDERACIO], [{ ...fedefarma(85.4), estado_conciliacion_cf: ESTADO_NO_REQUIERE_CONCILIACION }]), 'FEDERACIÓ')['2026-12-21'];
    assert.deepEqual([s.fuente, s.importe, s.factura?.motivo], ['VENCIMIENTOS', -85.4, 'FACTURA']);
  });
  test('fuera de la lista blanca (HEFAME), la regla anterior: factura 60 € frente a Excel 1.500 → gana el mayor (1.500), sin aviso de factura', () => {
    const r = calc([...reales('HEFAME', [0, 0, 1500]), fila('PIO', '2026-12-21', 'RS Pago mayorista', 'HEFAME', 1500)],
      [venc({ proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', fecha_vencimiento: '2026-12-25', importe: 60 })]);
    const c = celdas(r, 'HEFAME')['2026-12-21'];
    assert.deepEqual([c.fuente, c.importe, c.factura, c.diferencia, c.comparada], ['EXCEL', -1500, null, true, { fuente: 'VENCIMIENTOS', importe: -60 }]);
    assert.deepEqual([r.facturas.avisos.length, r.facturas.regla], [0, { manda_factura: 0, gana_mayor: 1 }]);
    const d = diagnosticoFacturas(r, r);
    assert.deepEqual([d.vencimientos_servicio_fedefarma, d.vencimientos_servicio_fedefarma_eur], [0, 0]);
  });
  test('ALLIANCE sigue con «manda la factura» (60 € frente a Excel 1.500: la factura, con aviso); el préstamo de Alliance, intacto', () => {
    const r = calc([...ALLIANCE, fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE', 1500),
      ...reales('ALLIANCE PRÉSTAMO', [4120.25, 0, 0]), fila('PIO', '2026-12-01', 'RS Pago mayorista', 'ALLIANCE PRÉSTAMO', 4120.25)],
    [venc({ fecha_vencimiento: '2026-12-05', importe: 60 })]);
    const a = celdas(r)['2026-12-01'];
    assert.deepEqual([a.fuente, a.importe, a.factura?.motivo, a.factura?.aviso_importe, r.facturas.regla], ['VENCIMIENTOS', -60, 'FACTURA', true, { manda_factura: 1, gana_mayor: 0 }]);
    const p = celdas(r, 'ALLIANCE PRÉSTAMO');
    assert.deepEqual([p['2026-12-01'].fuente, p['2026-12-01'].importe], ['EXCEL', -4120.25]);
    assert.ok(Object.values(p).every((c) => c.factura === null && c.vencimientos === null));
  });
});

describe('H7-VENC-2: fixtures (cashflow.json, PIO en junio y julio de 2027)', () => {
  const datos = async () => {
    const semilla = leerSemillaCashflow();
    const almacen = crearAlmacenPagos(leerSemillaPagos());
    const p = construirPantalla(await crearAdaptadorFixtures().vencimientos(), almacen.fuente(), { hoy: almacen.hoy, modo: 'FIXTURES' });
    return calcularCashflow({ ...semilla, vencimientos: vencimientosCashflow(p, semilla) });
  };
  test('H7-VENC-3 (corrección 2): 2027 en decenas PARCIALES (el mayor, sin aviso de importe ni Excel absorbido); 11–20/11/2026 CERRADA (manda la factura, aviso); solo abono, provisional y negativo', async () => {
    const r = await datos();
    const a = celdas(r);
    const c = celdas(r, 'COFARES');
    const h = celdas(r, 'HEFAME', 'RS Proveedores');
    // Cerrada (plazo de ALLIANCE 30 días): manda la factura de H6 (472,22) frente al Excel (520), con aviso.
    assert.deepEqual([a['2026-11-11'].importe, a['2026-11-11'].factura?.motivo, a['2026-11-11'].factura?.diferencia], [-472.22, 'FACTURA', 47.78]);
    // Parciales: factura 7.000 frente al Excel 6.950 → la factura (el mayor), sin aviso; COFARES 4.500,04 frente a 4.500.
    assert.deepEqual([a['2027-06-01'].importe, a['2027-06-01'].factura?.motivo, a['2027-06-01'].factura?.parcial?.gana, a['2027-06-01'].diferencia, a['2027-06-01'].excel],
      [-7000, 'PARCIAL', 'FACTURA', false, -6950]);
    assert.deepEqual([c['2027-06-11'].importe, c['2027-06-11'].factura?.motivo, c['2027-06-11'].diferencia, c['2027-06-11'].excel], [-4500.04, 'PARCIAL', false, -4500]);
    // 1–10/07/2027 (factura 6.000 = media 6.000: la factura); el Excel de 11–20/07 ya no se absorbe (decena parcial).
    assert.deepEqual([a['2027-07-01'].importe, a['2027-07-01'].factura?.motivo, a['2027-07-01'].factura?.aviso_fecha, a['2027-07-11'].fuente, a['2027-07-11'].en_saldo, a['2027-07-11'].factura],
      [-6000, 'PARCIAL', false, 'EXCEL', true, null]);
    // ALLIANCE_PARCIAL: 458 frente a la media 6.000 → la media, marca «p», falta por facturar 5.542.
    const p = a['2027-06-11'];
    assert.deepEqual([p.fuente, p.importe, p.diferencia, p.factura?.motivo, p.factura?.parcial],
      ['VENCIMIENTOS', -6000, false, 'PARCIAL', { facturado: -458, facturas: 1, esperado: -6000, esperado_fuente: 'MEDIA', pendiente: -5542, gana: 'ESTIMACION', plazo: 30, ciclo: 'DECENA', cerrada_desde: '2027-06-05' }]);
    assert.deepEqual([c['2027-07-01'].fuente, c['2027-07-01'].importe, c['2027-07-01'].factura?.motivo], ['EXCEL', -4500, 'SOLO_ABONO']);
    // HEFAME, fuera de la lista blanca: gana el mayor (sin Excel: la factura, en revisión de Pío).
    assert.deepEqual([h['2027-07-11'].fuente, h['2027-07-11'].importe, h['2027-07-11'].factura, h['2027-07-11'].vencimientos?.incluidos[0].estado_revision],
      ['VENCIMIENTOS', -3500, null, ESTADO_REVISION_PROVISIONAL]);
    assert.deepEqual(r.facturas.avisos.map((x) => [x.tipo, x.concepto, x.decena]), [['IMPORTE', 'ALLIANCE', '2026-11-11'], ['NEGATIVO', 'HEFAME', '2027-06-21']]);
    // Plazos de los fixtures (PLAZOS_FIXTURE) y recuentos.
    assert.deepEqual(r.facturas.plazos, [
      { comercial: 'ALLIANCE', ciclo: 'DECENA', plazo: 30, facturas_base: 7 },
      { comercial: 'COFARES', ciclo: 'QUINCENA', plazo: 45, facturas_base: 1 },
      { comercial: 'FEDEFARMA', ciclo: 'MES', plazo: 60, facturas_base: 3 },
    ]);
    assert.deepEqual(r.facturas.parcial, { decenas_parciales: 6, decenas_cerradas: 1, gana_estimacion: 2, gana_factura: 4 });
    // Total de cada mes = media del mes: ningún aviso de saldo nuevo (una naranja y un rojo, como antes).
    assert.deepEqual(r.avisos.filter((x) => x.tipo !== 'gris').map((x) => [x.codigo, x.decena]), [['CUENTA_CUBIERTA', '2026-12-11'], ['CONSOLIDADO_NEGATIVO', '2027-01-11']]);
  });
  test('préstamo de Alliance: su fila nunca recibe facturas; contador en paralelo de ALLIANCE: 4 decenas seguidas (umbral 3)', async () => {
    const r = await datos();
    const p = celdas(r, 'ALLIANCE PRÉSTAMO', 'RS Proveedores');
    assert.ok(Object.values(p).every((c) => c.factura === null && c.vencimientos === null));
    assert.deepEqual([p['2026-12-01'].fuente, p['2026-12-01'].importe, p['2027-06-01'].importe], ['EXCEL', -4120.25, -4120.25]);
    const al = r.facturas.paralelo.find((x) => x.comercial === 'ALLIANCE');
    const co = r.facturas.paralelo.find((x) => x.comercial === 'COFARES');
    assert.deepEqual([al?.seguidas, al?.umbral, co?.seguidas], [4, 3, 0]);
  });
  test('H7-VENC-3: FEDERACIÓ 21–31/08/2027 (decena PARCIAL, H7-VENC-3 corrección 2): factura Fedefarma de 60 € frente al Excel 1.500 → el Excel, sin aviso; 21–31/09/2027: mercancía + servicio, una sola cifra', async () => {
    const r = await datos();
    const L = celdas(r, 'FEDERACIÓ');
    const f = L['2027-08-21'];
    assert.deepEqual([f.fuente, f.importe, f.factura?.motivo, f.factura?.aviso_importe, f.factura?.parcial?.esperado_fuente, f.factura?.parcial?.pendiente, f.comparada],
      ['VENCIMIENTOS', -1500, 'PARCIAL', false, 'EXCEL', -1440, { fuente: 'EXCEL', importe: -1500 }]);
    // 21–31/09/2027 (parcial): mercancía + servicio (1.285,40) = Excel; como una decena con solo Excel, la media del mes
    // (1.500) la completa con la diferencia (214,60), un solo cómputo.
    const s = L['2027-09-21'];
    assert.deepEqual([s.fuente, s.importe, s.suma_media, s.factura?.aviso_importe, s.factura?.parcial?.facturado, s.vencimientos?.incluidos.map((v) => v.estado_conciliacion_cf)],
      ['VENCIMIENTOS', -1500, -214.6, false, -1285.4, ['PENDIENTE_CONCILIAR', ESTADO_NO_REQUIERE_CONCILIACION]]);
    assert.deepEqual(r.facturas.regla, { manda_factura: 7, gana_mayor: 1 });
    const d = diagnosticoFacturas(r, r);
    assert.deepEqual([d.vencimientos_servicio_fedefarma, d.vencimientos_servicio_fedefarma_eur], [1, 85]);
  });
});
