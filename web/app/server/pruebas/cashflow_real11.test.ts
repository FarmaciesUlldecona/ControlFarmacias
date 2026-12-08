// H7-REAL-11 (prueba REAL de Marc, 27/11/2026): horizonte completo, conceptos de baja (CONCEPTOS_DE_BAJA), avisos de
// terminado uno por cuenta y concepto (con su media mensual), consolidado con una línea por cuenta y equivalencias de
// «misma cuenta» (COBRO EFECTIU, COBRO TARJETA). Diagnóstico de check:real.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CONCEPTOS_DE_BAJA, CONCEPTOS_EQUIVALENTES, CONFIG_CASHFLOW, calcularCashflow, columnasVista, finDecena, ordinalDecena, resolverBajas, resolverEquivalencias,
  siguienteDecena, type ImporteCashflow, type ResultadoCashflow, type SaldoCashflow,
} from '../cashflow/cashflow.ts';
import { diagnosticoReglasPrevision } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';
import { leerSemillaCashflow } from '../cashflow/rutas.ts';

let n = 0;
const fila = (cuenta: string, d: string, categoria: string, concepto: string, importe: number | null): ImporteCashflow =>
  ({ id: `y${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
const banco = (cuenta: string, d: string, s: number | null, o: Partial<SaldoCashflow> = {}): SaldoCashflow =>
  ({ id: `c${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s, ...o });
const IMP = [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-11-25T08:00:00.000Z', vigente: true }];
const CUENTAS = [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }];
const SALDOS = [banco('PIO', '2025-11-01', 0, { saldo_bancos: null }), banco('PIO', '2026-11-11', 50000), banco('RITA', '2026-11-11', 1000)];
const reales = (cuenta: string, categoria: string, concepto: string, importe: number, posicion: 1 | 2 | 3, hasta = '2026-11-11') => {
  const out: ImporteCashflow[] = [];
  for (let d = '2025-11-01'; d <= hasta; d = siguienteDecena(d)) if (ordinalDecena(d) === posicion) out.push(fila(cuenta, d, categoria, concepto, importe));
  return out;
};
const calcular = (importes: ImporteCashflow[], apuntes: Parameters<typeof calcularCashflow>[0]['apuntes_manuales'] = []) =>
  calcularCashflow({ hoy: '2026-11-25', importaciones: IMP, cuentas: CUENTAS, saldos: SALDOS, config: CONFIG_CASHFLOW, vencimientos: [], importes, apuntes_manuales: apuntes });
const linea = (r: ResultadoCashflow, v: 'PIO' | 'RITA' | 'CONSOLIDADO', concepto: string, cuenta?: string) => {
  const l = r.vistas[v].lineas.find((x) => x.concepto === concepto && (cuenta === undefined || x.cuenta === cuenta));
  assert.ok(l, `${v}: falta ${concepto}`);
  return l;
};

describe('H7-REAL-11: horizonte completo', () => {
  test('Decenas y Mes llegan a los 12 meses tras la última decena real; sin ella, la ventana de siempre', () => {
    const d = columnasVista('2026-11-16', 'decenas', CONFIG_CASHFLOW, '2026-11-01');
    assert.deepEqual([d.length, d[0].clave, d[3].clave, d[3].actual, d[d.length - 1].clave], [39, '2026-10-11', '2026-11-11', true, '2027-11-01']);
    const m = columnasVista('2026-11-16', 'mes', CONFIG_CASHFLOW, '2026-11-01');
    assert.deepEqual([m.length, m[0].clave, m[m.length - 1].clave], [16, '2026-08', '2027-11']);
    assert.equal(columnasVista('2026-11-16', 'decenas').length, 12);
    // El cálculo cubre hasta fin del mes del horizonte.
    const r = calcular(reales('PIO', 'RE Cobro TPV', 'TPV', 1000, 1));
    assert.ok(r.decenas.includes('2027-11-21'));
    assert.equal(linea(r, 'PIO', 'TPV').celdas['2027-11-01'].importe, 1000);
  });
});

describe('H7-REAL-11: CONCEPTOS_DE_BAJA', () => {
  test('INTELIA (PIO y RITA, desde 01/12/2026, decisión de Pío): sin media, Excel ni año anterior desde su decena; apunte y vencimiento cuentan', () => {
    assert.deepEqual(CONCEPTOS_DE_BAJA.map((b) => [b.concepto, [...b.cuentas], b.desde, b.cita])[0], ['INTELIA', ['PIO', 'RITA'], '2026-12-01', 'decisión de Pío, 27/11/2026']);
    const importes = [...reales('PIO', 'RS Gastos generales', 'INTELIA (Mantenimiento informático)', 200, 3), fila('PIO', '2027-01-21', 'RS Gastos generales', 'INTELIA (Mantenimiento informático)', 450)];
    const r = calcular(importes, [{ cuenta: 'PIO', decena_inicio: '2027-02-21', categoria: 'RS Gastos generales', concepto: 'INTELIA (Mantenimiento informático)', importe: 90 }]);
    const l = linea(r, 'PIO', 'INTELIA (Mantenimiento informático)');
    // Antes de la baja (21–30/11/2026): su media; desde 1–10/12: nada (ni la media ni el Excel de enero).
    assert.deepEqual([l.celdas['2026-11-21'].fuente, l.celdas['2026-11-21'].importe, l.celdas['2026-12-21'], l.celdas['2027-01-21'], l.celdas['2027-03-21']], ['MEDIA', -200, undefined, undefined, undefined]);
    assert.deepEqual(l.baja, { desde: '2026-12-01', cita: 'decisión de Pío, 27/11/2026', excel_ignorado: { '2027-01-21': -450 } });
    // El apunte manual sí cuenta.
    assert.deepEqual([l.celdas['2027-02-21'].fuente, l.celdas['2027-02-21'].importe], ['MANUAL', -90]);
    // RITA sin INTELIA; H7-REAL-12: ninguna cuenta con DERMOFARMACIA ni «Sueldo titular» (2 × 2 más sin coincidencia).
    assert.deepEqual(r.bajas, { aplicados: { PIO: 1, RITA: 0 }, sin_coincidencia: 5, ambiguos: 0 });
    // Real hasta julio (sería un posible terminado): no sale como terminado.
    const t = calcular(reales('PIO', 'RS Gastos generales', 'INTELIA (Mantenimiento informático)', 200, 3, '2026-07-21'));
    assert.equal(t.avisos.filter((a) => a.codigo === 'CONCEPTO_TERMINADO').length, 0);
    assert.equal(t.prevision.PIO.terminados.length, 0);
  });
  test('prefijo con ningún concepto o con varios distintos en una cuenta: no se aplica (falla cerrado) y se cuenta', () => {
    assert.deepEqual([...resolverBajas('PIO', ['Intelia SL', 'Luz']).mapa.keys()], ['Intelia SL']);
    const amb = resolverBajas('PIO', ['INTELIA SL', 'Intelia (informática)']);
    assert.deepEqual([amb.mapa.size, amb.ambiguos, amb.sin_coincidencia], [0, 1, 2]); // H7-REAL-12: DERMOFARMACIA y «Sueldo titular», sin coincidencia
    // H7-REAL-12: INTELIA, DERMOFARMACIA y la categoría «Sueldo titular», sin coincidencia en RITA.
    assert.deepEqual([resolverBajas('RITA', ['Luz']).sin_coincidencia, resolverBajas('SL', ['INTELIA']).mapa.size], [3, 0]);
    const r = calcular([...reales('PIO', 'RS Gastos generales', 'INTELIA SL', 100, 1), ...reales('PIO', 'RS Gastos generales', 'Intelia (informática)', 50, 1)]);
    assert.equal(linea(r, 'PIO', 'INTELIA SL').celdas['2027-01-01'].importe, -100); // sin aplicar: su media
    assert.deepEqual([r.bajas.ambiguos, r.bajas.aplicados.PIO], [1, 0]);
  });
});

describe('H7-REAL-11: conceptos terminados, uno por cuenta y concepto', () => {
  test('el mismo concepto en dos categorías: un solo aviso (la del último movimiento), con cuenta y media mensual', () => {
    const r = calcular([...reales('PIO', 'RS Gastos generales', 'FARMACONSULTORES', 300, 2, '2026-06-11'), ...reales('PIO', 'RS Asesoría', 'FARMACONSULTORES', 120, 2, '2026-07-11'),
      ...reales('RITA', 'RS Gastos generales', 'FARMACONSULTORES', 60, 2, '2026-07-11')]);
    const t = r.avisos.filter((a) => a.codigo === 'CONCEPTO_TERMINADO');
    assert.deepEqual(t.map((a) => [a.cuenta, a.detalle?.categoria, a.detalle?.concepto, a.detalle?.ultimo, a.detalle?.media_mensual]),
      [['PIO', 'RS Asesoría', 'FARMACONSULTORES', '2026-07-20', 120], ['RITA', 'RS Gastos generales', 'FARMACONSULTORES', '2026-07-20', 60]]);
  });
});

describe('H7-REAL-11: consolidado con una línea por cuenta', () => {
  test('el mismo concepto en las dos cuentas: dos líneas, cada una con su cuenta; los totales no cambian', () => {
    const r = calcular([...reales('PIO', 'RS Gastos generales', 'Luz', 100, 1), ...reales('RITA', 'RS Gastos generales', 'Luz', 40, 1)]);
    const luz = r.vistas.CONSOLIDADO.lineas.filter((l) => l.concepto === 'Luz');
    assert.deepEqual(luz.map((l) => [l.cuenta, l.celdas['2026-12-01'].importe]), [['PIO', -100], ['RITA', -40]]);
    assert.equal(new Set(r.vistas.CONSOLIDADO.lineas.map((l) => l.clave)).size, r.vistas.CONSOLIDADO.lineas.length);
    assert.equal(r.vistas.CONSOLIDADO.decenas['2026-12-01'].salidas, -140);
  });
});

describe('H7-REAL-11: equivalencias de «misma cuenta» (decisión de Pío, 27/11/2026)', () => {
  test('COBRO EFECTIU → «Ingresos en metálico RITA» y COBRO TARJETA → «Cobros Tarjetas RITA» solo si los dos están en la cuenta', () => {
    const nuevas = CONCEPTOS_EQUIVALENTES.filter((e) => e.misma_cuenta);
    assert.deepEqual(nuevas.map((e) => [e.alias, e.queda]), [['COBRO EFECTIU', 'Ingresos en metálico RITA'], ['COBRO TARJETA', 'Cobros Tarjetas RITA']]);
    // Misma cuenta: se fusionan.
    const misma = calcular([...reales('RITA', 'RE Cobro efectivo', 'COBRO EFECTIU', 1200, 1), fila('RITA', '2026-10-01', 'RE Cobro efectivo', 'Ingresos en metálico RITA', 30),
      ...reales('RITA', 'RE Cobro TPV', 'COBRO TARJETA', 900, 2), fila('RITA', '2026-10-11', 'RE Cobro TPV', 'Cobros Tarjetas RITA', 10)]);
    assert.deepEqual(misma.vistas.RITA.lineas.map((l) => l.concepto).sort(), ['Cobros Tarjetas RITA', 'Ingresos en metálico RITA']);
    assert.deepEqual([linea(misma, 'RITA', 'Ingresos en metálico RITA').celdas['2026-10-01'].importe, linea(misma, 'RITA', 'Ingresos en metálico RITA').incluye], [1230, ['COBRO EFECTIU']]);
    assert.equal(misma.equivalencias.cuenta_distinta, 0);
    // Cuenta distinta (el alias en RITA, el que queda en PIO): no se fusionan y se cuentan.
    const distinta = calcular([...reales('RITA', 'RE Cobro efectivo', 'COBRO EFECTIU', 1200, 1), fila('PIO', '2026-10-01', 'RE Cobro efectivo', 'Ingresos en metálico RITA', 30)]);
    assert.ok(distinta.vistas.RITA.lineas.some((l) => l.concepto === 'COBRO EFECTIU'));
    assert.deepEqual([distinta.equivalencias.cuenta_distinta, distinta.equivalencias.filas.RITA], [1, 0]);
    // Solo el alias, en ninguna cuenta el que queda: sin fusionar y sin contar.
    const solo = resolverEquivalencias(['COBRO EFECTIU']);
    assert.deepEqual([solo.mapa.size, solo.cuenta_distinta, solo.sin_coincidencia], [0, 0, 2]); // (los 2: JNTL… y DERMOPHARMACIE…, prefijos de otras entradas)
  });
});

describe('H7-REAL-11: check:real', () => {
  test('conceptos_baja_* y equivalencias_cuenta_distinta (recuentos); fixtures: INTELIA aplicado en PIO, sin coincidencia en RITA', () => {
    const r = calcularCashflow({ ...leerSemillaCashflow(), vencimientos: [] });
    const d = validarDiagnostico(diagnosticoReglasPrevision(r));
    // H7-REAL-12: PIO también DERMOFARMACIA y «Sueldo titular» (3); RITA: INTELIA y «Sueldo titular» sin coincidencia y
    // DERMOFARMACIA ambiguo (dos nombres distintos con ese prefijo).
    assert.deepEqual([d.conceptos_baja_aplicados_pio, d.conceptos_baja_aplicados_rita, d.conceptos_baja_sin_coincidencia, d.conceptos_baja_ambiguos, d.equivalencias_cuenta_distinta],
      [3, 0, 2, 1, 0]);
    // INTELIA (fixtures): el Excel de 1–10/01/2027 no cuenta; no es un posible terminado.
    const l = linea(r, 'PIO', 'INTELIA (Mantenimiento informático)');
    assert.deepEqual([l.celdas['2027-01-01'], l.baja?.excel_ignorado], [undefined, { '2027-01-01': -250 }]);
    assert.ok(!r.avisos.some((a) => a.codigo === 'CONCEPTO_TERMINADO' && a.detalle?.concepto.startsWith('INTELIA')));
    assert.deepEqual(r.avisos.filter((a) => a.codigo === 'CONCEPTO_TERMINADO').map((a) => [a.cuenta, a.detalle?.concepto, a.detalle?.media_mensual]), [['PIO', 'Mantenimiento antiguo', 300]]);
  });
});
