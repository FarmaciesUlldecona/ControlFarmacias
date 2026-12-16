// H7-REAL-13 (decisiones de Pío, 14/12/2026). A) Cashflow: conceptos SIN PREVISIÓN (pagos esporádicos al contado, sin
// mensualidades), por nombre exacto. B) Nombre comercial por CIF: con CIF de la tabla manda el CIF (nunca el nombre del
// PDF); B30462451 = ARTICULOS DE CONSUMO INTERHOGAR; HPLUS = HEFAME solo con CIF F30004444. C) Excepción de
// presentación de la factura COFARES 5460017198 (migración 47, decisión de Pío 10/12): CIF derivado y etiqueta gris
// «Tipo no impreso…»; el sentido es la regla general (corrección S7: nunca la columna tipo_documento).
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CITA_SIN_PREVISION, CONFIG_CASHFLOW, CONCEPTOS_SIN_PREVISION, TEXTO_SIN_PREVISION, calcularCashflow, finDecena, resolverSinPrevision,
  type ImporteCashflow, type SaldoCashflow, type VencimientoCashflow,
} from '../cashflow/cashflow.ts';
import { diagnosticoReglasPrevision } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';
import { nombreComercial, nombreComercialFarmatic } from '../proveedor_comercial.ts';
import {
  EXCEPCIONES_PRESENTACION, MARCA_CIF_DERIVADO, aFactura, aVencimiento, excepcionPresentacion, nombreProveedorFactura, nombreProveedorFarmatic,
  etiquetaSentidoExcepcion, type Fila,
} from '../contrato.ts';
import { avisosFactura, insigniasFactura } from '../detalle.ts';

const ETIQUETA = 'Tipo no impreso (migración 47, Pío 10/12); no suma en cashflow';

// ---------------------------------------------------------------------------
// A) Sin previsión
// ---------------------------------------------------------------------------
describe('H7-REAL-13 A: CONCEPTOS_SIN_PREVISION', () => {
  let n = 0;
  const fila = (cuenta: string, d: string, categoria: string, concepto: string, importe: number): ImporteCashflow =>
    ({ id: `z${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
  const banco = (cuenta: string, d: string, s: number): SaldoCashflow =>
    ({ id: `b${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s });
  const meses = ['2026-06', '2026-07', '2026-08', '2026-09', '2026-10', '2026-11'];
  const base = (concepto = 'PAGOS MEJORAR FARMA', extra: ImporteCashflow[] = []) => ({
    hoy: '2026-12-08', config: CONFIG_CASHFLOW, vencimientos: [] as VencimientoCashflow[],
    importaciones: [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-12-02T08:00:00.000Z', vigente: true }],
    cuentas: [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }],
    saldos: [banco('PIO', '2026-11-21', 50000), banco('RITA', '2026-11-21', 20000)],
    importes: [...meses.map((m) => fila('PIO', `${m}-01`, 'RS Proveedores', concepto, 300)), fila('RITA', '2026-11-01', 'RS Proveedores', 'OTRO', 10), ...extra],
    otras_cuentas: [],
  }) as unknown as Parameters<typeof calcularCashflow>[0];
  const linea = (r: ReturnType<typeof calcularCashflow>, concepto = 'PAGOS MEJORAR FARMA') => r.vistas.PIO.lineas.find((l) => l.concepto === concepto);
  const futuras = (l: ReturnType<typeof linea>) => Object.values(l?.celdas ?? {}).filter((c) => !c.real);

  test('tabla: los dos nombres exactos de Pío, en PIO y RITA, con su cita; texto del desglose', () => {
    assert.deepEqual(CONCEPTOS_SIN_PREVISION.map((e) => [e.concepto, [...e.cuentas]]), [['PAGOS MEJORAR FARMA', ['PIO', 'RITA']], ['PAGOS PARA MEJORAR FARMA', ['PIO', 'RITA']]]);
    assert.ok(CONCEPTOS_SIN_PREVISION.every((e) => e.cita === CITA_SIN_PREVISION));
    assert.equal(CITA_SIN_PREVISION, 'Pío 14/12: pagos esporádicos al contado, sin mensualidades');
    assert.equal(TEXTO_SIN_PREVISION, 'Sin previsión: pagos esporádicos; anota un apunte si hay un pago previsto');
  });

  test('previsión 0 (sin media ni año anterior); lo real pasado se ve; la fila sigue (no es baja); sin la tabla, la media', () => {
    const r = calcularCashflow(base());
    const l = linea(r);
    assert.deepEqual(l?.sin_prevision, { cita: CITA_SIN_PREVISION });
    assert.equal(l?.baja, null);
    assert.equal(futuras(l).length, 0);
    assert.equal(Object.values(l?.celdas ?? {}).filter((c) => c.real && c.importe === -300).length, 6);
    const sin = linea(calcularCashflow({ ...base(), tablas: { sin_prevision: [] } }));
    assert.equal(sin?.sin_prevision, undefined);
    assert.ok(futuras(sin).some((c) => c.fuente === 'MEDIA' && (c.importe as number) < 0));
    // Ni esporádico ni terminado en los resúmenes.
    assert.ok(!r.prevision.PIO.esporadicos.some((e) => e.concepto === 'PAGOS MEJORAR FARMA'));
    assert.ok(!r.prevision.PIO.terminados.some((e) => e.concepto === 'PAGOS MEJORAR FARMA'));
  });

  test('el apunte manual futuro sí cuenta', () => {
    const r = calcularCashflow({ ...base(), apuntes_manuales: [{ cuenta: 'PIO', decena_inicio: '2027-01-11', categoria: 'RS Proveedores', concepto: 'PAGOS MEJORAR FARMA', importe: 800 }] });
    const c = linea(r)?.celdas['2027-01-11'];
    assert.equal(c?.fuente, 'MANUAL');
    assert.equal(c?.importe, -800);
  });

  test('nombre exacto con normal() (mayúsculas y espacios dobles); nunca por prefijo; RITA si existe', () => {
    assert.equal(resolverSinPrevision('PIO', [{ categoria: 'RS Proveedores', concepto: 'Pagos  mejorar farma' }]).aplicados, 1);
    const pref = resolverSinPrevision('PIO', [{ categoria: 'RS Proveedores', concepto: 'PAGOS MEJORAR FARMACIA' }]);
    assert.deepEqual([pref.aplicados, pref.sin_coincidencia, pref.ambiguos], [0, 2, 0]);
    const rita = resolverSinPrevision('RITA', [{ categoria: 'RS Proveedores', concepto: 'PAGOS PARA MEJORAR FARMA' }]);
    assert.deepEqual([rita.aplicados, rita.sin_coincidencia], [1, 1]);
    assert.equal(linea(calcularCashflow(base('PAGOS MEJORAR FARMACIA')), 'PAGOS MEJORAR FARMACIA')?.sin_prevision, undefined);
  });

  test('varias coincidencias (mismo nombre en dos categorías): no se aplica y se cuenta', () => {
    const r = calcularCashflow(base('PAGOS MEJORAR FARMA', [fila('PIO', '2026-10-11', 'RS Modelo 303', 'PAGOS MEJORAR FARMA', 50)]));
    assert.ok(r.vistas.PIO.lineas.every((l) => !l.sin_prevision));
    assert.equal(r.sin_prevision.ambiguos, 1);
    assert.equal(r.sin_prevision.aplicados.PIO, 0);
  });

  test('check:real: sin_prevision_aplicados_pio|_rita, _sin_coincidencia, _ambiguos y _eur_mes_evitado (enteros ≥ 0 que admite la barrera)', () => {
    const d = diagnosticoReglasPrevision(calcularCashflow(base()));
    assert.equal(d.sin_prevision_aplicados_pio, 1);
    assert.equal(d.sin_prevision_aplicados_rita, 0);
    assert.equal(d.sin_prevision_sin_coincidencia, 3); // PIO: «PARA»; RITA: los dos
    assert.equal(d.sin_prevision_ambiguos, 0);
    assert.ok(Number.isInteger(d.sin_prevision_eur_mes_evitado) && (d.sin_prevision_eur_mes_evitado as number) > 0);
    const v = validarDiagnostico(Object.fromEntries(Object.entries(d).filter(([k]) => k.startsWith('sin_prevision_'))));
    assert.equal(Object.keys(v).length, 5);
  });
});

// ---------------------------------------------------------------------------
// B) Nombre comercial por CIF
// ---------------------------------------------------------------------------
describe('H7-REAL-13 B: nombre comercial por CIF', () => {
  test('caso real: 1132029554, CIF B30462451, PDF «HEFAME…» → ARTICULOS DE CONSUMO INTERHOGAR, nunca HEFAME', () => {
    assert.equal(nombreComercial('B30462451', 'HEFAME'), 'ARTICULOS DE CONSUMO INTERHOGAR');
    assert.equal(nombreComercial('b-30.462.451', 'HEFAME'), 'ARTICULOS DE CONSUMO INTERHOGAR');
    const n = nombreProveedorFactura({ proveedor_cif: null, proveedor_nif_documental: 'B30462451', proveedor_literal: 'HEFAME', proveedor: 'HEFAME' });
    assert.deepEqual(n, { proveedor_comercial: 'ARTICULOS DE CONSUMO INTERHOGAR', proveedor_razon_social: 'HEFAME' });
  });

  test('CIF de la tabla manda sobre el nombre del PDF', () => {
    assert.equal(nombreComercial('F30004444', 'ALLIANCE HEALTHCARE'), 'HEFAME');
    assert.equal(nombreComercial('A50004324', 'HEFAME'), 'ALLIANCE');
  });

  test('CIF fuera de la tabla: el nombre del PDF no vale si su nombre comercial tiene CIF propio; sí si no lo tiene; sin CIF, el PDF', () => {
    assert.equal(nombreComercial('B99999999', 'HEFAME'), null);
    assert.equal(nombreComercial('B99999999', 'Alliance Healthcare España'), null);
    assert.equal(nombreComercial('B99999999', 'GRUPO COFARES'), 'COFARES');
    assert.equal(nombreComercial('B99999999', 'JNTL Consumer Health (Spain), S.L.'), 'KENVUE');
    assert.equal(nombreComercial(null, 'HEFAME'), 'HEFAME');
    assert.equal(nombreComercial(null, 'Alliance Healthcare España'), 'ALLIANCE');
  });

  test('HPLUS = HEFAME solo con CIF F30004444 en una factura; en Farmatic (sin CIF) sigue igual', () => {
    assert.equal(nombreComercial(null, 'HPLUS CONSUMO SL'), null);
    assert.equal(nombreComercial('F30004444', 'HPLUS CONSUMO SL'), 'HEFAME');
    assert.equal(nombreComercial('B30462451', 'HPLUS CONSUMO, S.L.'), 'ARTICULOS DE CONSUMO INTERHOGAR');
    assert.equal(nombreComercialFarmatic('HPLUS CONSUMO'), 'HEFAME');
    assert.equal(nombreProveedorFarmatic('12.- HPLUS CONSUMO'), 'HEFAME');
  });
});

// ---------------------------------------------------------------------------
// C) Excepción de presentación: COFARES 5460017198
// ---------------------------------------------------------------------------
describe('H7-REAL-13 C: EXCEPCIONES_PRESENTACION', () => {
  const fila = (o: Fila): Fila => ({
    factura_id: 'f1', documento_id: 'd1', vencimiento_id: 'v1', numero_factura: '5460017198', proveedor: 'COFARES', proveedor_literal: 'GRUPO COFARES',
    tipo_documento: 'FACTURA', tipo_documento_documental: null, estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'PENDIENTE_CONCILIAR',
    estado_revision: 'NO_REQUERIDA', importe: '250', orden: 1, ...o,
  });

  const EX = { motivo: 'migración 47, decisión de Pío 10/12', cif_derivado: 'A80904576', etiqueta_sentido: ETIQUETA };

  test('lista cerrada: solo COFARES 5460017198, con su motivo, el CIF derivado y la etiqueta gris (sin sentido por columna)', () => {
    assert.deepEqual(EXCEPCIONES_PRESENTACION, [{ proveedor: 'COFARES', numero_factura: '5460017198', cif_derivado: 'A80904576',
      etiqueta_sentido: ETIQUETA, motivo: 'migración 47, decisión de Pío 10/12' }]);
    assert.equal(MARCA_CIF_DERIVADO, 'derivado, no impreso');
  });

  test('corrección S7: la columna FACTURA ya no da cargo; sigue no documentada, con etiqueta gris en vez del aviso naranja', () => {
    const f = aFactura(fila({}));
    assert.equal(f.sentido, 'NO_DOCUMENTADO');
    assert.deepEqual(f.excepcion_presentacion, EX);
    const ins = insigniasFactura({ ...f, posible_duplicado: false });
    assert.deepEqual(ins, [{ clave: 'tipo-no-impreso', texto: ETIQUETA, color: 'gris' }]);
    const v = aVencimiento(fila({}));
    assert.equal(v.sentido, 'NO_DOCUMENTADO');
    assert.deepEqual(v.excepcion_presentacion, EX);
    assert.equal(etiquetaSentidoExcepcion(v.sentido, v.excepcion_presentacion), ETIQUETA);
    // El aviso del detalle: gris informativo, nunca el naranja «sentido no documentado».
    const avisos = avisosFactura({ factura: f, vencimientos: [v], movimientos: [], ajustes: [], incidencias: [], lineas: [] } as never);
    assert.ok(avisos.some((a) => a.clave === 'sentido-tipo-no-impreso' && a.color === 'gris' && a.texto === ETIQUETA));
    assert.ok(!avisos.some((a) => a.clave === 'sentido'));
  });

  test('la regla general no cambia: otro número u otro proveedor → sentido no documentado con aviso naranja', () => {
    const otraF = aFactura(fila({ numero_factura: '5460017199' }));
    assert.equal(otraF.sentido, 'NO_DOCUMENTADO');
    assert.equal(otraF.excepcion_presentacion, null);
    assert.deepEqual(insigniasFactura({ ...otraF, posible_duplicado: false }).map((i) => [i.clave, i.color]), [['sentido-no-documentado', 'naranja']]);
    assert.equal(aFactura(fila({ proveedor: 'HEFAME', proveedor_literal: 'HEFAME' })).sentido, 'NO_DOCUMENTADO');
    // Con tipo documental, manda él también en la propia factura de la excepción (y la etiqueta no aplica).
    const conTipo = aFactura(fila({ tipo_documento_documental: 'FACTURA' }));
    assert.equal(conTipo.sentido, 'CARGO');
    assert.equal(etiquetaSentidoExcepcion(conTipo.sentido, conTipo.excepcion_presentacion), null);
    assert.equal(aFactura(fila({ numero_factura: '1', tipo_documento_documental: 'ABONO' })).sentido, 'ABONO');
    assert.equal(etiquetaSentidoExcepcion('NO_DOCUMENTADO', null), null);
    assert.equal(excepcionPresentacion({ numero_factura: null, proveedor: 'COFARES' }), null);
  });
});
