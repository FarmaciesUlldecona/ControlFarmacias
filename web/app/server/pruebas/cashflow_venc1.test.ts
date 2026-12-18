// H7-VENC-1 (circuito, 08/12/2026; decisión de Pío: diagnóstico antes de cambiar el origen del tipo). El sentido de los
// vencimientos sigue saliendo de datos_extraidos (regla H4c-2), igual en Cashflow y en Vencimientos; check:real cuenta los
// vencimientos futuros por destino en Cashflow y por tipo de la columna facturas.tipo_documento y del documento.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { CATEGORIAS_TIPO_DOCUMENTAL, CONSULTAS_CHECK, ETIQUETAS_TIPO_SQL, aVencimiento, sentidoDocumental } from '../contrato.ts';
import { CONFIG_CASHFLOW, calcularCashflow, finDecena, type ImporteCashflow, type SaldoCashflow, type VencimientoCashflow } from '../cashflow/cashflow.ts';
import { DESTINOS_VENCIMIENTO_FUTURO, diagnosticoCashflow, diagnosticoVencimientosCashflow } from '../cashflow/lectura_real.ts';
import { ErrorRecuentosIncoherentes, comprobarVencimientosFuturos, validarDiagnostico } from '../adaptador_real.ts';

let n = 0;
const fila = (d: string, categoria: string, concepto: string, importe: number): ImporteCashflow =>
  ({ id: `z${++n}`, importacion_id: 'i1', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
const banco = (d: string, s: number): SaldoCashflow =>
  ({ id: `b${++n}`, importacion_id: 'i1', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s });
const DATOS = {
  importaciones: [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-12-02T08:00:00.000Z', vigente: true }],
  cuentas: [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }],
  saldos: [banco('2026-11-01', 40000), banco('2026-11-11', 50000)],
  importes: [fila('2026-11-01', 'RS Proveedores', 'ALLIANCE', 100), fila('2026-11-01', 'RS Proveedores', 'HEFAME', 100)],
  otras_cuentas: [],
} as unknown as Parameters<typeof diagnosticoCashflow>[0];
const HOY = '2026-12-08';

/** Vencimiento como lo da la pantalla Vencimientos: el sentido, por la regla H4c-2 (solo el tipo del documento). */
const venc = (id: string, o: Partial<VencimientoCashflow> & { tipo_documento?: string | null; tipo_documento_documental?: string | null }): VencimientoCashflow => {
  const documental = o.tipo_documento_documental === undefined ? 'FACTURA' : o.tipo_documento_documental;
  return {
    vencimiento_id: id, factura_id: `f-${id}`, numero_factura: id, proveedor_comercial: 'ALLIANCE', proveedor_nombre: 'ALLIANCE',
    fecha_vencimiento: '2026-12-15', importe: 100, estado_pago: 'PENDIENTE', fecha_pago: null, cargo_negativo: false,
    tipo_documento: 'FACTURA', sentido: sentidoDocumental(documental), ...o, tipo_documento_documental: documental,
  };
};

describe('H7-VENC-1: origen del tipo (sin cambio: regla H4c-2)', () => {
  test('el sentido sale de datos_extraidos: columna FACTURA + documento FACTURA_DUPLICADO → cargo; columna null + documento FACTURA → cargo; documento null → no documentado', () => {
    const base = { vencimiento_id: 'v', factura_id: 'f', estado_normalizacion: 'OK', estado_conciliacion_cf: 'OK', estado_revision: 'PENDIENTE', importe: '10.00' };
    assert.equal(aVencimiento({ ...base, tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA_DUPLICADO' }).sentido, 'CARGO');
    assert.equal(aVencimiento({ ...base, tipo_documento: null, tipo_documento_documental: 'FACTURA' }).sentido, 'CARGO');
    assert.equal(aVencimiento({ ...base, tipo_documento: 'FACTURA', tipo_documento_documental: null }).sentido, 'NO_DOCUMENTADO');
    assert.equal(aVencimiento({ ...base, tipo_documento: 'FACTURA', tipo_documento_documental: 'ABONO' }).sentido, 'ABONO');
    assert.deepEqual(['FACTURA', 'FACTURA_DUPLICADO', 'ABONO', 'FACTURA_RECTIFICATIVA', 'OTRO', null, ' factura_duplicado '].map(sentidoDocumental),
      ['CARGO', 'CARGO', 'ABONO', 'NO_DOCUMENTADO', 'NO_DOCUMENTADO', 'NO_DOCUMENTADO', 'CARGO']);
  });
});

describe('H7-VENC-1: diagnóstico de check:real (cashflow)', () => {
  // Última decena real de PIO: 11–20/11/2026; futuras desde el 21/11.
  const vs = [
    venc('v1', { tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA_DUPLICADO' }), // entra
    venc('v2', { fecha_vencimiento: '2026-12-25', importe: 200, tipo_documento: null }), // columna null, documento FACTURA: entra
    venc('v3', { fecha_vencimiento: '2027-01-05', importe: 300, tipo_documento_documental: null }), // documento null: no suma, por tipo
    venc('v4', { proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', fecha_vencimiento: '2027-01-15', importe: 50, tipo_documento: 'ABONO', tipo_documento_documental: 'ABONO' }),
    venc('v5', { proveedor_comercial: null, proveedor_nombre: 'X', fecha_vencimiento: '2027-01-15' }), // sin concepto
    venc('v6', { fecha_vencimiento: '2026-11-05' }), // decena real: no es futuro
    venc('v7', { fecha_vencimiento: null }), // sin fecha
    venc('v8', { importe: -10, cargo_negativo: true }), // cargo negativo (misma decena que v1)
    venc('v9', { importe: 40, tipo_documento_documental: 'OTRO' }), // no documentado con importe (misma decena que v1)
  ];
  const r = calcularCashflow({ ...DATOS, hoy: HOY, config: CONFIG_CASHFLOW, vencimientos: vs });
  const d = diagnosticoVencimientosCashflow(r, vs);

  test('destinos exhaustivos y excluyentes; incluidos con su neto; por tipo de la columna y del documento', () => {
    assert.deepEqual([d.vencimientos_futuros_disponible, d.vencimientos_futuros, d.vencimientos_sin_fecha], [true, 7, 1]);
    const destinos = DESTINOS_VENCIMIENTO_FUTURO.map((x) => d[x === 'incluidos' ? 'vencimientos_futuros_incluidos' : x === 'excluidos_por_tipo' ? 'vencimientos_excluidos_por_tipo' : `vencimientos_futuros_${x}`]);
    // H7-VENC-2: HEFAME está fuera de la lista blanca de «manda la factura»: con la regla de siempre (gana el mayor), su
    // abono (v4) es un incluido (solo la lista blanca separa los «solo abono»).
    // H7-LAB-1b: sin asignación CIF → fila, «sin fila» y «abono pendiente» a 0 (antes de no_localizados).
    assert.deepEqual(destinos, [3, 2, 1, 0, 1, 0, 0, 0, 0, 0]);
    assert.equal((destinos as number[]).reduce((a, x) => a + x, 0), d.vencimientos_futuros);
    // Neto de los incluidos: 100 + 200 − 50.
    assert.deepEqual([d.vencimientos_futuros_incluidos_eur, d.vencimientos_futuros_incluidos_negativa, d.vencimientos_futuros_incluidos_importe_null], [250, false, 0]);
    assert.deepEqual([d.vencimientos_futuros_incluidos_col_factura, d.vencimientos_futuros_incluidos_col_factura_eur], [1, 100]);
    assert.deepEqual([d.vencimientos_futuros_incluidos_col_vacio_o_null, d.vencimientos_futuros_incluidos_col_vacio_o_null_eur], [1, 200]);
    assert.deepEqual([d.vencimientos_futuros_incluidos_col_abono, d.vencimientos_futuros_incluidos_col_abono_eur, d.vencimientos_futuros_incluidos_col_abono_negativa], [1, 50, true]);
    // Excluidos por tipo: la columna dice FACTURA en los dos; el documento, null y OTRO. Importe literal 300 + 40.
    assert.deepEqual([d.vencimientos_excluidos_por_tipo_col_factura, d.vencimientos_excluidos_por_tipo_ext_vacio_o_null, d.vencimientos_excluidos_por_tipo_ext_otro], [2, 1, 1]);
    assert.deepEqual([d.vencimientos_excluidos_por_tipo_eur, d.vencimientos_excluidos_por_tipo_negativa], [340, false]);
  });

  test('por mayorista (nombre comercial): ALLIANCE y HEFAME', () => {
    assert.deepEqual([d.vencimientos_futuros_alliance_incluidos, d.vencimientos_futuros_alliance_incluidos_eur, d.vencimientos_futuros_alliance_excluidos_por_tipo,
      d.vencimientos_futuros_alliance_excluidos_otros], [2, 300, 2, 1]);
    // HEFAME (fuera de la lista blanca, regla de siempre): su abono es un incluido, con neto negativo.
    assert.deepEqual([d.vencimientos_futuros_hefame_incluidos, d.vencimientos_futuros_hefame_incluidos_eur, d.vencimientos_futuros_hefame_incluidos_negativa], [1, 50, true]);
  });

  test('ya en el banco (marca de pago dentro de lo real) y lectura sin los tipos («no_leido»)', () => {
    const pagado = [venc('p1', { estado_pago: 'PAGADO_MANUAL', fecha_pago: '2026-11-15' }), venc('p2', { fecha_vencimiento: '2026-12-25' })];
    delete (pagado[1] as Partial<VencimientoCashflow>).tipo_documento;
    const x = diagnosticoVencimientosCashflow(calcularCashflow({ ...DATOS, hoy: HOY, config: CONFIG_CASHFLOW, vencimientos: pagado }), pagado);
    assert.deepEqual([x.vencimientos_futuros, x.vencimientos_futuros_excluidos_ya_en_banco, x.vencimientos_futuros_incluidos, x.vencimientos_futuros_incluidos_col_no_leido,
      x.vencimientos_futuros_no_localizados], [2, 1, 1, 1, 0]);
  });

  test('dentro de DIAGNOSTICO cashflow, con valores que admite la barrera; sin decena real: no disponible', () => {
    const todo = validarDiagnostico(diagnosticoCashflow(DATOS, HOY, vs));
    assert.equal(todo.vencimientos_futuros_incluidos, 3);
    const sinReal = diagnosticoVencimientosCashflow(calcularCashflow({ ...DATOS, saldos: [], hoy: HOY, config: CONFIG_CASHFLOW, vencimientos: vs }), vs);
    assert.deepEqual([sinReal.vencimientos_futuros_disponible, sinReal.vencimientos_futuros, sinReal.vencimientos_futuros_incluidos], [false, 0, 0]);
  });
});

describe('H7-VENC-1: diagnóstico de check:real (vencimientos, SQL)', () => {
  test('etiquetas del SQL = CATEGORIAS_TIPO_DOCUMENTAL; columnas por tipo de la columna y del documento', () => {
    assert.deepEqual([...ETIQUETAS_TIPO_SQL], [...CATEGORIAS_TIPO_DOCUMENTAL]);
    const sql = CONSULTAS_CHECK.diagnostico_vencimientos.sql;
    for (const t of CATEGORIAS_TIPO_DOCUMENTAL) {
      assert.ok(sql.includes(`as vencimientos_futuros_col_${t},`) && sql.includes(`as vencimientos_futuros_ext_${t},`), t);
    }
    for (const c of ['vencimientos_futuros', 'vencimientos_futuros_sentido_no_documentado', 'vencimientos_futuros_col_cargo_doc_no_cargo']) assert.ok(sql.includes(`as ${c}`), c);
    assert.match(sql, /upper\(btrim\(f\.tipo_documento\)\)/);
  });

  test('los tipos tienen que repartir el total de futuros; si no, falla cerrado con los recuentos', () => {
    const cero = Object.fromEntries(CATEGORIAS_TIPO_DOCUMENTAL.flatMap((t) => [[`vencimientos_futuros_col_${t}`, 0], [`vencimientos_futuros_ext_${t}`, 0]]));
    const ok = { ...cero, vencimientos_futuros: 31, vencimientos_futuros_col_factura: 31, vencimientos_futuros_ext_factura_duplicado: 31 };
    assert.equal(comprobarVencimientosFuturos(ok), ok);
    assert.throws(() => comprobarVencimientosFuturos({ ...ok, vencimientos_futuros_ext_factura_duplicado: 30 }),
      (e: unknown) => e instanceof ErrorRecuentosIncoherentes && e.recuentos.diferencia === 1 && e.recuentos.suma_futuros_ext === 30);
  });
});
