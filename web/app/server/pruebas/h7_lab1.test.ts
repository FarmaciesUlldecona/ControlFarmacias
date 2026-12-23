// H7-LAB-1 (decisión 5 de Pío, 14/12/2026, y añadido del 16/12): fila del Cashflow por CIF (cf_cashflow_cif_fila,
// migración 51 preparada, no aplicada). Motor puro, lectura REAL simulada, diagnóstico de check:real y FIXTURES.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CITA_CICLO_FACTURACION, CITA_DERMOFARM, CONCEPTOS_EQUIVALENTES, ORIGEN_VENCIMIENTO, ORIGEN_VENCIMIENTO_VALIDADO,
  calcularCashflow, finDecena, ordinalDecena, siguienteDecena, sumarDias, textoOrigenVencimiento,
  type ImporteCashflow, type ImportacionCashflow, type Linea, type ResultadoCashflow, type SaldoCashflow, type VencimientoCashflow,
} from '../cashflow/cashflow.ts';
import {
  CIF_FILA_FIXTURES, MOTIVO_AMBIGUO, MOTIVO_SIN_FILA, NOTA_AMBIGUOS, NOTA_SIN_FILA, TEXTO_AMBIGUOS, textoAvisoExclusion, PATRON_CIF_FILA, SQL_CIF_FILA, TEXTO_CIF_FILA_NO_DISPONIBLE, asignacionDesdeFilas,
  leerAsignacionCifFila, nifEspanolValido, normalizarCifComparable, totalVencimientos, type AsignacionCifFila, type FilaCifCashflow,
  MENSAJE_CIF_NO_VALIDO, cifEscritoParaGuardar, cifParaGuardar, textoCifNormalizado,
} from '../cashflow/cif_fila.ts';
import { CIF_CONCEPTO, validarAlta } from '../cashflow/apuntes.ts';
import { traducirErrorCashflow } from '../cashflow/errores_bd.ts';
import { traducirErrorPagos } from '../pagos/errores_bd.ts';
import { esCifComparable, normalizarCifPago } from '../pagos/pagos.ts';
import { nombreComercial } from '../proveedor_comercial.ts';
import { DESTINOS_VENCIMIENTO_FUTURO, diagnosticoCashflow } from '../cashflow/lectura_real.ts';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { validarDiagnostico } from '../adaptador_real.ts';
import { crearAdaptadorFixtures } from '../adaptador_fixtures.ts';
import { construirPantalla, crearAlmacenPagos } from '../pagos/pagos.ts';
import { leerSemillaPagos } from '../pagos/rutas.ts';
import { leerSemillaCashflow, vencimientosCashflow } from '../cashflow/rutas.ts';

let n = 0;
const fila = (d: string, categoria: string, concepto: string, importe: number, cuenta = 'PIO'): ImporteCashflow =>
  ({ id: `m${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
const banco = (cuenta: string, d: string, s: number | null, o: Partial<SaldoCashflow> = {}): SaldoCashflow =>
  ({ id: `s${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s, ...o });
const IMP: ImportacionCashflow[] = [{
  importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 10,
  importado_at: '2026-11-15T08:00:00.000Z', vigente: true,
}];
const base = {
  hoy: '2026-11-16', importaciones: IMP, cuentas: [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }],
  saldos: [banco('PIO', '2026-06-01', 0, { saldo_bancos: null }), banco('PIO', '2026-11-11', 10000), banco('RITA', '2026-11-11', 0)],
};
/** Reales por posición de decena (1.ª, 2.ª, 3.ª) de 06/2026 a la última decena real (11–20/11/2026). */
const reales = (categoria: string, concepto: string, porPosicion: [number, number, number]) => {
  const out: ImporteCashflow[] = [];
  for (let d = '2026-06-01'; d <= '2026-11-11'; d = siguienteDecena(d)) if (porPosicion[ordinalDecena(d) - 1] !== 0) out.push(fila(d, categoria, concepto, porPosicion[ordinalDecena(d) - 1]));
  return out;
};
let nv = 0;
/** Vencimiento futuro (por defecto 15/12/2026, decena 11–20/12, CERRADA para los tres ciclos con plazo 90). */
const venc = (o: Partial<VencimientoCashflow>): VencimientoCashflow => {
  const v: VencimientoCashflow = {
    vencimiento_id: `v${++nv}`, factura_id: `f${nv}`, numero_factura: `N${nv}`, proveedor_comercial: null, proveedor_nombre: 'Proveedor',
    fecha_vencimiento: '2026-12-15', importe: 500, sentido: 'CARGO', estado_pago: 'PENDIENTE', fecha_pago: null, cargo_negativo: false, ...o,
  };
  return { ...v, fecha_factura: 'fecha_factura' in o ? o.fecha_factura : v.fecha_vencimiento === null ? null : sumarDias(v.fecha_vencimiento, -90) };
};
const filaCif = (cif: string, categoria: string, concepto: string, regla: FilaCifCashflow['regla'], ciclo: FilaCifCashflow['ciclo'] = 'mes'): FilaCifCashflow =>
  ({ cif, cuenta: 'PIO', categoria, concepto, regla, ciclo, cita: 'prueba H7-LAB-1', vigente: true });
const tabla = (...filas: FilaCifCashflow[]): AsignacionCifFila => ({ disponible: true, filas });
const calc = (importes: ImporteCashflow[], vencimientos: VencimientoCashflow[], cif_fila?: AsignacionCifFila) =>
  calcularCashflow({ ...base, importes, vencimientos, ...(cif_fila !== undefined ? { cif_fila } : {}) });
const linea = (r: ResultadoCashflow, categoria: string, concepto: string): Linea => {
  const l = r.vistas.PIO.lineas.find((x) => x.categoria === categoria && x.concepto === concepto);
  assert.ok(l, `falta ${categoria} / ${concepto}`);
  return l;
};
const D = '2026-12-11';
const PROV = 'RS Pago proveedores';
const MAY = 'RS Pago mayorista';
// CIF ficticios con formato válido (dos laboratorios en una misma fila; uno sin fila).
const LAB1 = 'B12345674';
const LAB2 = 'A87654321';
const SIN_FILA = 'B11111113';
const ALLIANCE_CIF = 'A50004324';
const ALLIANCE = reales(MAY, 'ALLIANCE', [1000, 1000, 1000]);

describe('H7-LAB-1: asignación CIF → fila (lectura)', () => {
  test('filas válidas; una no válida o un (cif, cuenta) repetido → no disponible (falla cerrado); ninguna vigente → SIN_FILAS', () => {
    const ok = filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR');
    assert.deepEqual(asignacionDesdeFilas([{ ...ok }]), { disponible: true, filas: [ok] });
    for (const malo of [{ cif: 'b12345674' }, { cif: 'X1' }, { cuenta: 'SL' }, { categoria: 'Pago proveedores' }, { regla: 'MAYOR' }, { ciclo: 'semana' }, { cita: ' ' }, { vigente: 'si' }]) {
      assert.deepEqual(asignacionDesdeFilas([{ ...ok, ...malo }]), { disponible: false, motivo: 'FILAS_NO_VALIDAS' }, JSON.stringify(malo));
    }
    assert.deepEqual(asignacionDesdeFilas([{ ...ok }, { ...ok, concepto: 'OTRA' }]), { disponible: false, motivo: 'FILAS_NO_VALIDAS' });
    assert.deepEqual(asignacionDesdeFilas([{ ...ok, vigente: false }]), { disponible: false, motivo: 'SIN_FILAS' });
    assert.deepEqual(asignacionDesdeFilas([]), { disponible: false, motivo: 'SIN_FILAS' });
    // Formato de CIF, NIF y NIE (el CHECK de la migración 51).
    for (const c of ['A50004324', 'E12943437', 'F08173395', '12345678Z', 'X1234567L']) assert.ok(PATRON_CIF_FILA.test(c), c);
  });

  test('REAL: dentro de la foto, con SAVEPOINT; tabla ausente (42P01) → TABLA_AUSENTE; otro error → ERROR_LECTURA; sin dejar la foto rota', async () => {
    const sqls: string[] = [];
    const consultar = (error: unknown, filas: Record<string, unknown>[] = []) => async (sql: string) => {
      sqls.push(sql);
      if (sql === SQL_CIF_FILA && error !== null) throw error;
      return sql === SQL_CIF_FILA ? filas : [];
    };
    assert.deepEqual(await leerAsignacionCifFila(consultar(Object.assign(new Error('no existe'), { code: '42P01' }))), { disponible: false, motivo: 'TABLA_AUSENTE' });
    assert.deepEqual(sqls, ['savepoint cf_cif_fila', SQL_CIF_FILA, 'rollback to savepoint cf_cif_fila']);
    sqls.length = 0;
    assert.deepEqual(await leerAsignacionCifFila(consultar(Object.assign(new Error('permiso'), { code: '42501' }))), { disponible: false, motivo: 'ERROR_LECTURA' });
    sqls.length = 0;
    const ok = filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR');
    assert.deepEqual(await leerAsignacionCifFila(consultar(null, [{ ...ok }])), { disponible: true, filas: [ok] });
    assert.deepEqual(sqls, ['savepoint cf_cif_fila', SQL_CIF_FILA, 'release savepoint cf_cif_fila']);
    // Solo lectura de la tabla de la 51, solo vigentes.
    assert.match(SQL_CIF_FILA, /^select .* from public\.cf_cashflow_cif_fila where vigente/);
  });
});

describe('H7-LAB-1: tabla no disponible → regla vigente con aviso gris', () => {
  test('tabla ausente: las mismas cifras que sin tabla, aviso gris «asignación CIF → fila no disponible»; ningún vencimiento fuera por ello', () => {
    const vs = [venc({ proveedor_comercial: 'ALLIANCE', proveedor_cif: ALLIANCE_CIF, importe: 1200 }), venc({ proveedor_cif: SIN_FILA, proveedor_comercial: 'HEFAME', importe: 70 })];
    const imp = [...ALLIANCE, ...reales('RS Proveedores', 'HEFAME', [100, 100, 100])];
    const hoy = calc(imp, vs);
    for (const motivo of ['TABLA_AUSENTE', 'ERROR_LECTURA', 'FILAS_NO_VALIDAS', 'SIN_FILAS'] as const) {
      const r = calc(imp, vs, { disponible: false, motivo });
      assert.deepEqual(r.vistas.PIO.decenas, hoy.vistas.PIO.decenas, motivo);
      assert.deepEqual(linea(r, MAY, 'ALLIANCE').celdas, linea(hoy, MAY, 'ALLIANCE').celdas, motivo);
      const grises = r.avisos.filter((a) => a.codigo === 'CIF_FILA_NO_DISPONIBLE');
      assert.equal(grises.length, 1, motivo);
      assert.equal(grises[0].tipo, 'gris');
      assert.ok(grises[0].texto.includes(TEXTO_CIF_FILA_NO_DISPONIBLE));
      assert.deepEqual([r.fuera.venc_sin_fila.length, r.fuera.venc_abonos_pendientes.length, r.facturas.cif_fila.disponible], [0, 0, false], motivo);
    }
    // Disponible pero sin filas de PIO: tampoco se usa (no deja fuera los vencimientos mientras la carga esté vacía).
    const rita = calc(imp, vs, tabla({ ...filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'), cuenta: 'RITA' }));
    assert.deepEqual(rita.vistas.PIO.decenas, hoy.vistas.PIO.decenas);
    assert.equal(rita.avisos.filter((a) => a.codigo === 'CIF_FILA_NO_DISPONIBLE').length, 1);
    // Sin asignación (pruebas puras, check_fixtures): ni aviso.
    assert.equal(hoy.avisos.filter((a) => a.codigo === 'CIF_FILA_NO_DISPONIBLE').length, 0);
  });
});

describe('H7-LAB-1: reglas por fila', () => {
  test('MANDA_FACTURA (ALLIANCE, decena): igual que hoy', () => {
    const vs = [venc({ proveedor_comercial: 'ALLIANCE', proveedor_cif: ALLIANCE_CIF, importe: 1200 }),
      venc({ proveedor_comercial: 'ALLIANCE', proveedor_cif: ALLIANCE_CIF, importe: 300, fecha_vencimiento: '2027-01-05' })];
    const imp = [...ALLIANCE, fila(D, MAY, 'ALLIANCE', 1000)];
    const hoy = calc(imp, vs);
    const r = calc(imp, vs, tabla(filaCif(ALLIANCE_CIF, MAY, 'ALLIANCE', 'MANDA_FACTURA', 'decena')));
    assert.deepEqual(linea(r, MAY, 'ALLIANCE').celdas, linea(hoy, MAY, 'ALLIANCE').celdas);
    assert.deepEqual(r.vistas.PIO.decenas, hoy.vistas.PIO.decenas);
    assert.deepEqual(r.facturas.avisos, hoy.facturas.avisos);
    assert.deepEqual([linea(r, MAY, 'ALLIANCE').celdas[D].fuente, linea(r, MAY, 'ALLIANCE').celdas[D].importe, linea(r, MAY, 'ALLIANCE').celdas[D].factura?.motivo], ['VENCIMIENTOS', -1200, 'FACTURA']);
    assert.deepEqual(r.facturas.cif_fila, { disponible: true, filas: 1, manda_factura: 1, gana_mayor: 0, concepto_sin_coincidencia: 0, concepto_ambiguo: 0 });
    assert.equal(r.avisos.filter((a) => a.codigo === 'CIF_FILA_NO_DISPONIBLE').length, 0);
  });

  test('GANA_MAYOR, fila compartida por dos CIF: la suma de sus vencimientos frente a la media; cuenta el mayor en valor absoluto', () => {
    const imp = reales(PROV, 'LABX', [0, 800, 0]);
    const t = tabla(filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'), filaCif(LAB2, PROV, 'LABX', 'GANA_MAYOR'));
    // 300 + 200 = 500 < media 800: gana la media; los vencimientos se ven como «comparada».
    const menor = calc(imp, [venc({ proveedor_cif: LAB1, importe: 300 }), venc({ proveedor_cif: LAB2, importe: 200 })], t);
    const cm = linea(menor, PROV, 'LABX').celdas[D];
    assert.deepEqual([cm.fuente, cm.importe, cm.comparada, cm.vencimientos?.incluidos.length], ['MEDIA', -800, { fuente: 'VENCIMIENTOS', importe: -500 }, 2]);
    // 600 + 400 = 1.000 > media 800: gana la suma de las facturas, con la media como «comparada».
    const mayor = calc(imp, [venc({ proveedor_cif: LAB1, importe: 600 }), venc({ proveedor_cif: LAB2, importe: 400 })], t);
    const cM = linea(mayor, PROV, 'LABX').celdas[D];
    assert.deepEqual([cM.fuente, cM.importe, cM.comparada], ['VENCIMIENTOS', -1000, { fuente: 'MEDIA', importe: -800 }]);
    // Con Excel en la decena: frente al Excel (el mayor).
    const conExcel = calc([...imp, fila(D, PROV, 'LABX', 900)], [venc({ proveedor_cif: LAB1, importe: 600 })], t);
    const cE = linea(conExcel, PROV, 'LABX').celdas[D];
    assert.deepEqual([cE.fuente, cE.importe, cE.comparada], ['EXCEL', -900, { fuente: 'VENCIMIENTOS', importe: -600 }]);
    assert.deepEqual([mayor.facturas.cif_fila.gana_mayor, mayor.facturas.cif_fila.manda_factura], [2, 0]);
  });

  test('abono de un laboratorio (GANA_MAYOR): ni suma ni resta; bloque «Abonos pendientes de aplicar»', () => {
    const imp = reales(PROV, 'LABX', [0, 800, 0]);
    const t = tabla(filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'));
    const cargo = venc({ proveedor_cif: LAB1, importe: 1000 });
    const sin = calc(imp, [cargo], t);
    const abono = venc({ proveedor_cif: LAB1, importe: 400, sentido: 'ABONO' });
    const con = calc(imp, [cargo, abono], t);
    assert.deepEqual(linea(con, PROV, 'LABX').celdas[D].importe, -1000);
    assert.deepEqual(con.vistas.PIO.decenas, sin.vistas.PIO.decenas);
    assert.deepEqual(con.fuera.venc_abonos_pendientes.map((v) => v.vencimiento_id), [abono.vencimiento_id]);
    // Sin tabla (regla vigente): el abono no va a ese bloque.
    assert.equal(calc(imp, [cargo, abono]).fuera.venc_abonos_pendientes.length, 0);
  });

  test('vencimiento con CIF sin fila: no suma; bloque «Facturas sin fila del cashflow». Sin CIF: la regla vigente (nombre comercial)', () => {
    const imp = [...ALLIANCE, ...reales(PROV, 'LABX', [0, 800, 0])];
    const t = tabla(filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'));
    const huerfano = venc({ proveedor_cif: SIN_FILA, proveedor_comercial: 'ALLIANCE', importe: 5000 });
    const sin = calc(imp, [], t);
    const con = calc(imp, [huerfano], t);
    assert.deepEqual(con.vistas.PIO.decenas, sin.vistas.PIO.decenas);
    assert.deepEqual(con.fuera.venc_sin_fila.map((v) => v.vencimiento_id), [huerfano.vencimiento_id]);
    // Sin CIF: por su nombre comercial (ALLIANCE, lista blanca en código): manda la factura.
    const porNombre = calc(imp, [venc({ proveedor_comercial: 'ALLIANCE', importe: 1500 })], t);
    assert.deepEqual([linea(porNombre, MAY, 'ALLIANCE').celdas[D].importe, porNombre.fuera.venc_sin_fila.length], [-1500, 0]);
  });

  test('HEFAME (GANA_MAYOR, decena): el mayor entre factura y Excel de la decena; sus abonos aparte; el negativo sigue fuera con aviso', () => {
    const HEF = 'F30004444';
    const imp = [...reales(MAY, 'HEFAME', [3500, 3500, 3500]), fila(D, MAY, 'HEFAME', 3500)];
    const t = tabla(filaCif(HEF, MAY, 'HEFAME', 'GANA_MAYOR', 'decena'));
    const menor = calc(imp, [venc({ proveedor_cif: HEF, proveedor_comercial: 'HEFAME', importe: 3000 })], t);
    const c1 = linea(menor, MAY, 'HEFAME').celdas[D];
    assert.deepEqual([c1.fuente, c1.importe, c1.comparada], ['EXCEL', -3500, { fuente: 'VENCIMIENTOS', importe: -3000 }]);
    const mayor = calc(imp, [venc({ proveedor_cif: HEF, proveedor_comercial: 'HEFAME', importe: 4000 }),
      venc({ proveedor_cif: HEF, proveedor_comercial: 'HEFAME', importe: 250, sentido: 'ABONO' }),
      venc({ proveedor_cif: HEF, proveedor_comercial: 'HEFAME', importe: -60, cargo_negativo: true, fecha_vencimiento: '2027-01-05' })], t);
    const c2 = linea(mayor, MAY, 'HEFAME').celdas[D];
    assert.deepEqual([c2.fuente, c2.importe, c2.comparada], ['VENCIMIENTOS', -4000, { fuente: 'EXCEL', importe: -3500 }]);
    assert.equal(mayor.fuera.venc_abonos_pendientes.length, 1);
    assert.deepEqual(mayor.facturas.avisos.map((a) => [a.tipo, a.concepto]), [['NEGATIVO', 'HEFAME']]);
    assert.equal(mayor.facturas.cif_fila.concepto_sin_coincidencia, 0);
  });

  test('DERMOFARM: «DERMOFARM (CUMLAUDE)» y «DERMOFARM (SENSILIS)» en una sola fila (un CIF), con su cita', () => {
    assert.deepEqual(CONCEPTOS_EQUIVALENTES.filter((e) => e.queda === 'DERMOFARM').map((e) => [e.alias, e.cita]),
      [['DERMOFARM (CUMLAUDE)', CITA_DERMOFARM], ['DERMOFARM (SENSILIS)', CITA_DERMOFARM]]);
    assert.equal(CITA_DERMOFARM, 'Pío 16/12: mismo CIF A08283624, dos marcas');
    const DER = 'A08283624';
    const imp = [...reales(PROV, 'DERMOFARM (CUMLAUDE)', [0, 300, 0]), ...reales(PROV, 'DERMOFARM (SENSILIS)', [0, 200, 0])];
    const t = tabla(filaCif(DER, PROV, 'DERMOFARM', 'GANA_MAYOR'));
    const r = calc(imp, [venc({ proveedor_cif: DER, importe: 700 })], t);
    const l = linea(r, PROV, 'DERMOFARM');
    assert.deepEqual([...l.incluye].sort(), ['DERMOFARM (CUMLAUDE)', 'DERMOFARM (SENSILIS)']);
    assert.ok(!r.vistas.PIO.lineas.some((x) => x.concepto.startsWith('DERMOFARM (')));
    // Real de la 2.ª decena: 300 + 200 en una línea; media 500; factura 700 → gana la factura.
    assert.equal(l.celdas['2026-11-11'].importe, -500);
    assert.deepEqual([l.celdas[D].fuente, l.celdas[D].importe, l.celdas[D].comparada], ['VENCIMIENTOS', -700, { fuente: 'MEDIA', importe: -500 }]);
    assert.equal(r.facturas.cif_fila.concepto_sin_coincidencia, 0);
    // También en RITA (cada cuenta donde estén, como KENVUE).
    const rita = calc([...imp, fila('2026-11-11', PROV, 'DERMOFARM (SENSILIS)', 10, 'RITA')], []);
    assert.ok(rita.vistas.RITA.lineas.some((x) => x.concepto === 'DERMOFARM'));
  });

  test('concepto de la fila por CONCEPTOS_EQUIVALENTES (PEROXIDOS → PEROXFARMA); sin coincidencia y ambiguo se cuentan', () => {
    const imp = [...reales(PROV, 'PEROXIDOS', [0, 100, 0]), ...reales(PROV, 'PEROXFARMA', [0, 50, 0])];
    const r = calc(imp, [venc({ proveedor_cif: 'A08477663', importe: 400 })], tabla(filaCif('A08477663', PROV, 'PEROXIDOS', 'GANA_MAYOR'), filaCif(LAB1, PROV, 'NO ESTA EN EL EXCEL', 'GANA_MAYOR')));
    assert.deepEqual([linea(r, PROV, 'PEROXFARMA').celdas[D].fuente, linea(r, PROV, 'PEROXFARMA').celdas[D].importe], ['VENCIMIENTOS', -400]);
    assert.deepEqual([r.facturas.cif_fila.concepto_sin_coincidencia, r.facturas.cif_fila.concepto_ambiguo], [1, 0]);
  });
});

describe('H7-LAB-1: textos, check:real y FIXTURES', () => {
  test('ciclo con su cita; origen del vencimiento', () => {
    assert.equal(CITA_CICLO_FACTURACION, 'ciclo de facturación (REGLAS_CRITICAS ae8fbc4)');
    assert.equal(textoOrigenVencimiento({ estado_revision: 'VALIDADA_PIO' }), ORIGEN_VENCIMIENTO_VALIDADO);
    assert.equal(ORIGEN_VENCIMIENTO_VALIDADO, 'Origen: lector IA, confirmada por Pío');
    assert.equal(textoOrigenVencimiento({ estado_revision: 'PENDIENTE_REVISION_PIO' }), ORIGEN_VENCIMIENTO);
    assert.equal(textoOrigenVencimiento({}), ORIGEN_VENCIMIENTO);
  });

  test('check:real: claves cif_fila_*, venc_sin_fila, venc_abonos_pendientes_aplicar y listas de conceptos de PIO (sin importes)', () => {
    const imp = [...ALLIANCE, ...reales(PROV, 'LABX', [0, 800, 0]), ...reales('RS Gastos recurrentes', 'Agua 1', [0, 0, 40]), fila('2026-11-11', PROV, 'OTRO', 5, 'RITA')];
    const t = tabla(filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'), filaCif(ALLIANCE_CIF, MAY, 'ALLIANCE', 'MANDA_FACTURA', 'decena'), filaCif(LAB2, PROV, 'NO ESTA', 'GANA_MAYOR'));
    const vs = [venc({ proveedor_cif: LAB1, importe: 100, sentido: 'ABONO' }), venc({ proveedor_cif: SIN_FILA, importe: 9 })];
    const diag = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: t }, base.hoy, vs));
    assert.deepEqual([diag.cif_fila_disponible, diag.cif_fila_filas, diag.cif_fila_manda_factura, diag.cif_fila_gana_mayor, diag.cif_fila_concepto_sin_coincidencia,
      diag.cif_fila_concepto_ambiguo, diag.venc_sin_fila, diag.venc_abonos_pendientes_aplicar], [true, 3, 1, 2, 1, 0, 1, 1]);
    // H7-LAB-1b: euros que no suman (neto de los conocidos) y destinos del diagnóstico de vencimientos.
    assert.deepEqual([diag.venc_sin_fila_eur_disponible, diag.venc_sin_fila_eur, diag.venc_sin_fila_negativa, diag.venc_sin_fila_sin_importe,
      diag.venc_abonos_pendientes_aplicar_eur, diag.venc_abonos_pendientes_aplicar_negativa], [true, 9, false, 0, 100, true]);
    assert.deepEqual([diag.vencimientos_futuros_excluidos_sin_fila, diag.vencimientos_futuros_excluidos_abono_pendiente, diag.vencimientos_futuros_no_localizados], [1, 1, 0]);
    assert.deepEqual(diag.conceptos_pio_pago_proveedores, ['labx']);
    assert.deepEqual(diag.conceptos_pio_pago_mayorista, ['alliance']);
    assert.deepEqual(diag.conceptos_pio_gastos_recurrentes, ['agua_1']);
    const ausente = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: { disponible: false, motivo: 'TABLA_AUSENTE' } }, base.hoy, vs));
    assert.deepEqual([ausente.cif_fila_disponible, ausente.cif_fila_filas, ausente.venc_sin_fila, ausente.venc_abonos_pendientes_aplicar], [false, 0, 0, 0]);
  });

  test('check:real cif_fila_concepto_sin_coincidencia: las uniones (DERMOFARM = CUMLAUDE + SENSILIS, KENVUE) y los alias (PEROXIDOS → PEROXFARMA) cuentan como coincidencia', () => {
    const imp = [
      ...reales(PROV, 'DERMOFARM (CUMLAUDE)', [0, 300, 0]), ...reales(PROV, 'DERMOFARM (SENSILIS)', [0, 200, 0]),
      ...reales(PROV, 'JNTL CONSUMER (ORALDINE)', [0, 90, 0]), ...reales(PROV, 'JHONSON & JHONSON', [0, 10, 0]),
      ...reales(PROV, 'PEROXIDOS', [0, 100, 0]), ...reales(PROV, 'PEROXFARMA', [0, 50, 0]),
    ];
    const t = tabla(filaCif('A08283624', PROV, 'DERMOFARM', 'GANA_MAYOR'), filaCif('B09900341', PROV, 'KENVUE', 'GANA_MAYOR'),
      filaCif('A08477663', PROV, 'PEROXIDOS', 'GANA_MAYOR'));
    const diag = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: t }, base.hoy, []));
    assert.deepEqual([diag.cif_fila_filas, diag.cif_fila_concepto_sin_coincidencia, diag.cif_fila_concepto_ambiguo], [3, 0, 0]);
    // Solo una de las dos marcas en el Excel: también coincide (la unión es por alias).
    const una = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: reales(PROV, 'DERMOFARM (SENSILIS)', [0, 200, 0]),
      cif_fila: tabla(filaCif('A08283624', PROV, 'DERMOFARM', 'GANA_MAYOR')) }, base.hoy, []));
    assert.equal(una.cif_fila_concepto_sin_coincidencia, 0);
    // Sin ninguna fila de Dermofarm en el Excel: no coincide.
    const ninguna = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: ALLIANCE,
      cif_fila: tabla(filaCif('A08283624', PROV, 'DERMOFARM', 'GANA_MAYOR')) }, base.hoy, []));
    assert.equal(ninguna.cif_fila_concepto_sin_coincidencia, 1);
  });

  test('FIXTURES: tabla de prueba (ALLIANCE MANDA_FACTURA y HEFAME GANA_MAYOR, decena) válida y en uso; ALLIANCE igual que hoy', async () => {
    assert.deepEqual(asignacionDesdeFilas(CIF_FILA_FIXTURES.map((f) => ({ ...f }))), { disponible: true, filas: [...CIF_FILA_FIXTURES] });
    assert.deepEqual(CIF_FILA_FIXTURES.map((f) => [f.cif, f.categoria, f.concepto, f.regla, f.ciclo]),
      [['A50004324', MAY, 'ALLIANCE', 'MANDA_FACTURA', 'decena'], ['F30004444', 'RS Proveedores', 'HEFAME', 'GANA_MAYOR', 'decena']]);
    const semilla = leerSemillaCashflow();
    const almacen = crearAlmacenPagos(leerSemillaPagos());
    const p = construirPantalla(await crearAdaptadorFixtures().vencimientos(), almacen.fuente(), { hoy: almacen.hoy, modo: 'FIXTURES' });
    const dto = { ...semilla, vencimientos: vencimientosCashflow(p, semilla) };
    const hoy = calcularCashflow(dto);
    const r = calcularCashflow({ ...dto, cif_fila: { disponible: true, filas: [...CIF_FILA_FIXTURES] } });
    assert.deepEqual(r.facturas.cif_fila, { disponible: true, filas: 2, manda_factura: 1, gana_mayor: 1, concepto_sin_coincidencia: 0, concepto_ambiguo: 0 });
    assert.equal(r.avisos.filter((a) => a.codigo === 'CIF_FILA_NO_DISPONIBLE').length, 0);
    assert.deepEqual(linea(r, MAY, 'ALLIANCE').celdas, linea(hoy, MAY, 'ALLIANCE').celdas);
    // Con CIF y sin fila (COFARES A00000001, Interhogar…): antes «sin concepto», ahora «sin fila»; ni antes ni ahora suman.
    assert.ok(r.fuera.venc_sin_fila.length > 0);
    assert.ok(r.fuera.venc_sin_fila.every((v) => hoy.fuera.venc_sin_concepto.some((x) => x.vencimiento_id === v.vencimiento_id)
      || hoy.fuera.venc_ambiguos.some((x) => x.vencimiento_id === v.vencimiento_id)), 'solo los que antes tampoco sumaban');
  });
});

describe('H7-LAB-1b: huecos del diagnóstico de vencimientos (revisión del 17/12)', () => {
  test('totalVencimientos: neto = cargos − abonos de los conocidos; importe null o sentido no documentado aparte; ninguno conocido → null (nunca 0)', () => {
    const t = totalVencimientos([{ importe: 150, sentido: 'CARGO' }, { importe: -45.3, sentido: 'ABONO' }, { importe: 10, sentido: 'ABONO' },
      { importe: null, sentido: 'CARGO' }, { importe: 375.15, sentido: 'NO_DOCUMENTADO' }]);
    assert.deepEqual(t, { neto: 94.7, conocidos: 3, desconocidos: 2 });
    assert.deepEqual(totalVencimientos([{ importe: null, sentido: 'CARGO' }]), { neto: null, conocidos: 0, desconocidos: 1 });
    assert.deepEqual(totalVencimientos([]), { neto: null, conocidos: 0, desconocidos: 0 });
    assert.match(NOTA_SIN_FILA, /NO suman en la previsión/);
    assert.equal(MOTIVO_AMBIGUO, 'el nombre coincide con varias filas');
    // 2.ª parte: avisos de cabecera en singular y plural.
    assert.equal(textoAvisoExclusion(1, '88,15 €', MOTIVO_AMBIGUO), '1 vencimiento (88,15 €) no suma: el nombre coincide con varias filas');
    assert.equal(textoAvisoExclusion(5, '317,10 €', MOTIVO_SIN_FILA), '5 vencimientos (317,10 €) no suman: su CIF no tiene fila');
    assert.match(NOTA_AMBIGUOS, /NO suman en la previsión/);
    assert.equal(TEXTO_AMBIGUOS, 'Vencimientos ambiguos');
  });

  test('CIF normalizado (chat de facturas, 17/12): mayúsculas, sin separadores y sin «ES» solo ante un NIF/NIE/CIF válido', () => {
    // Con y sin ES, con espacios y guiones, en minúsculas.
    for (const v of ['ESA61674347', 'ES A-61674347', 'es a-61.674.347', 'A61674347', 'a 61674347', ' ES-A61674347 ']) assert.equal(normalizarCifComparable(v), 'A61674347', v);
    assert.equal(normalizarCifComparable('ES F-30004444'), 'F30004444');
    // «ES» + algo que no es un NIF válido: no se quita.
    for (const v of ['ESX', 'ES12345', 'ESZZ1234567', 'ESPANA2026']) assert.equal(normalizarCifComparable(v), v.toUpperCase(), v);
    // Dígito de control incorrecto: no se quita (A61674347 → A61674348).
    assert.equal(normalizarCifComparable('ESA61674348'), 'ESA61674348');
    assert.equal(nifEspanolValido('A61674348'), false);
    // NIE (X/Y/Z) y DNI.
    for (const nie of ['X1234567L', 'Y1234567X', 'Z1234567R']) {
      assert.ok(nifEspanolValido(nie), nie);
      assert.equal(normalizarCifComparable(`ES ${nie.toLowerCase()}`), nie);
    }
    assert.equal(normalizarCifComparable('ESX1234567A'), 'ESX1234567A');
    assert.equal(normalizarCifComparable('ES12345678Z'), '12345678Z');
    assert.equal(normalizarCifComparable('ES12345678A'), 'ES12345678A');
    // CIF con control en letra (S: solo letra) y vacío.
    assert.ok(nifEspanolValido('Q2826000H'));
    assert.equal(nifEspanolValido('Q28260008'), false);
    assert.deepEqual([normalizarCifComparable(''), normalizarCifComparable(' - '), normalizarCifComparable(null)], [null, null, null]);
    // Los CIF de las tablas y de los fixtures son válidos (sin ellos, el «ES» no se quitaría).
    for (const c of ['A50004324', 'F30004444', 'F08173395', 'A61674347', 'A08283624']) assert.ok(nifEspanolValido(c), c);
  });

  test('CIF normalizado en uso: enlace a la fila (cashflow), nombre comercial (HPLUS = HEFAME con «ES F30004444»; LOGISTA sin ES) y check:real', () => {
    const imp = [...reales(MAY, 'HEFAME', [3500, 3500, 3500])];
    const t = tabla(filaCif('F30004444', MAY, 'HEFAME', 'GANA_MAYOR', 'decena'));
    const r = calc(imp, [venc({ proveedor_cif: 'es f-30004444', importe: 5000 })], t);
    const c = linea(r, MAY, 'HEFAME').celdas[D];
    assert.deepEqual([c.fuente, c.importe, r.fuera.venc_sin_fila.length], ['VENCIMIENTOS', -5000, 0]);
    // «ES» + NIF no válido: no se quita → sin fila (no suma).
    const malo = calc(imp, [venc({ proveedor_cif: 'ESF30004445', importe: 5000 })], t);
    assert.deepEqual([linea(malo, MAY, 'HEFAME').celdas[D].fuente, malo.fuera.venc_sin_fila.length], ['MEDIA', 1]);
    // check:real (sale del motor): sin «sin fila» con el CIF con ES.
    const diag = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: t }, base.hoy, [venc({ proveedor_cif: 'ES F30004444', importe: 5000 })]));
    assert.deepEqual([diag.venc_sin_fila, diag.vencimientos_futuros_excluidos_sin_fila, diag.vencimientos_futuros_no_localizados], [0, 0, 0]);
    // Nombre comercial por CIF.
    assert.equal(nombreComercial('ES F30004444', 'HPLUS CONSUMO SL'), 'HEFAME');
    assert.equal(nombreComercial('ESF30004445', 'HPLUS CONSUMO SL'), null);
    assert.equal(nombreComercial('A61674347', null), 'LOGISTA PHARMA');
    assert.equal(nombreComercial('ESA61674347', null), 'LOGISTA PHARMA');
    assert.equal(nombreComercial('es b-30462451', 'HEFAME'), 'ARTICULOS DE CONSUMO INTERHOGAR');
  });

  test('destinos: «sin fila» y «abono pendiente» en el diagnóstico (no_localizados 0); ambiguo en su destino; sin ninguno conocido, _eur_disponible false', () => {
    assert.ok(DESTINOS_VENCIMIENTO_FUTURO.includes('excluidos_sin_fila') && DESTINOS_VENCIMIENTO_FUTURO.includes('excluidos_abono_pendiente'));
    const imp = [...reales(PROV, 'LABX', [0, 800, 0]), ...reales('RS Proveedores', 'LOGISTA', [0, 800, 0]), ...reales(MAY, 'LOGISTA', [0, 100, 0])];
    const t = tabla(filaCif(LAB1, PROV, 'LABX', 'GANA_MAYOR'));
    const vs = [venc({ proveedor_cif: SIN_FILA, importe: null }), venc({ proveedor_cif: LAB1, importe: 40, sentido: 'ABONO' }),
      venc({ proveedor_comercial: 'LOGISTA PHARMA', importe: 88.15 })];
    const diag = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: t }, base.hoy, vs));
    assert.deepEqual([diag.vencimientos_futuros_excluidos_sin_fila, diag.vencimientos_futuros_excluidos_abono_pendiente,
      diag.vencimientos_futuros_excluidos_concepto_ambiguo, diag.vencimientos_futuros_no_localizados], [1, 1, 1, 0]);
    assert.deepEqual([diag.venc_sin_fila_eur_disponible, diag.venc_sin_fila_eur, diag.venc_sin_fila_sin_importe], [false, undefined, 1]);
    assert.deepEqual([diag.venc_abonos_pendientes_aplicar_eur_disponible, diag.venc_abonos_pendientes_aplicar_eur], [true, 40]);
    // 2.ª parte: euros de los ambiguos (totalVencimientos).
    assert.deepEqual([diag.venc_ambiguos_eur_disponible, diag.venc_ambiguos_eur, diag.venc_ambiguos_negativa, diag.venc_ambiguos_sin_importe], [true, 88, false, 0]);
    // Cierre: «decena real, sin pagar» (recuento y euros; el de importe null aparte); el pagado en decena real, sin clave.
    const enReal = [venc({ fecha_vencimiento: '2026-11-05', importe: 60 }), venc({ fecha_vencimiento: '2026-11-12', importe: null }),
      venc({ fecha_vencimiento: '2026-11-06', importe: 70, estado_pago: 'PAGADO_BANCO', fecha_pago: '2026-11-06' })];
    const dr = validarDiagnostico(diagnosticoCashflow({ ...base, otras_cuentas: [], importes: imp, cif_fila: t }, base.hoy, enReal));
    assert.deepEqual([dr.vencimientos_decena_real_sin_pagar, dr.vencimientos_decena_real_sin_pagar_eur_disponible, dr.vencimientos_decena_real_sin_pagar_eur,
      dr.vencimientos_decena_real_sin_pagar_negativa, dr.vencimientos_decena_real_sin_pagar_sin_importe], [2, true, 60, false, 1]);
    assert.equal(diag.vencimientos_decena_real_sin_pagar, 0);
    assert.equal(diag.vencimientos_decena_real_sin_pagar_eur, undefined);
    // Ninguna cifra cambia: la previsión con y sin los tres vencimientos es la misma.
    const con = calcularCashflow({ ...base, importes: imp, vencimientos: vs, cif_fila: t });
    const sin = calcularCashflow({ ...base, importes: imp, vencimientos: [], cif_fila: t });
    assert.deepEqual(con.vistas, sin.vistas);
    assert.equal(con.fuera.venc_ambiguos.length, 1);
  });

  test('FIXTURES: variante cashflow/h7_lab1b.json (sin fila, abono pendiente, ambiguo): cada uno en su destino; no_localizados 0; el indicador no cambia', async () => {
    const V = JSON.parse(readFileSync(join(import.meta.dirname, '..', '..', '..', 'fixtures', 'cashflow', 'h7_lab1b.json'), 'utf8')) as
      { importes: ImporteCashflow[]; vencimientos: VencimientoCashflow[] };
    const semilla = leerSemillaCashflow();
    const almacen = crearAlmacenPagos(leerSemillaPagos());
    const p = construirPantalla(await crearAdaptadorFixtures().vencimientos(), almacen.fuente(), { hoy: almacen.hoy, modo: 'FIXTURES' });
    const dto = { ...semilla, vencimientos: vencimientosCashflow(p, semilla), cif_fila: { disponible: true as const, filas: [...CIF_FILA_FIXTURES] } };
    const sinV = { ...dto, importes: [...dto.importes, ...V.importes] };
    // Los tres que no suman (el 4.º, con «ES F-30004444», suma: test de normalización del CIF).
    const conV = { ...sinV, vencimientos: [...dto.vencimientos, ...V.vencimientos.slice(0, 3)] };
    const d = (x: typeof dto) => validarDiagnostico(diagnosticoCashflow(x, x.hoy, x.vencimientos));
    const [dBase, dCon] = [d(dto), d(conV)];
    assert.deepEqual([dBase.vencimientos_futuros_no_localizados, dCon.vencimientos_futuros_no_localizados], [0, 0]);
    assert.deepEqual([dCon.vencimientos_futuros_excluidos_abono_pendiente, dCon.vencimientos_futuros_excluidos_concepto_ambiguo,
      (dCon.vencimientos_futuros_excluidos_sin_fila as number) - (dBase.vencimientos_futuros_excluidos_sin_fila as number)], [1, 1, 1]);
    assert.equal(dCon.indicador_despues_prevista_eur_mes, dBase.indicador_despues_prevista_eur_mes);
    assert.deepEqual(calcularCashflow(conV).vistas, calcularCashflow(sinV).vistas);
  });
});

describe('H7-LAB-1c: CIF que guarda la web (formato del CHECK de la 54)', () => {
  // El texto del CHECK de la 54 (Programa, 18/12/2026), tal cual: el de la web tiene que ser el mismo.
  const CHECK_54 = '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$';
  test('el patrón de la web es el del CHECK de la 54 (y el de la 51)', () => {
    assert.equal(PATRON_CIF_FILA.source, CHECK_54);
    assert.equal(CIF_CONCEPTO, PATRON_CIF_FILA);
  });
  test('cifParaGuardar: normaliza (ES, signos, minúsculas) y exige el formato; si no, null', () => {
    for (const [v, esperado] of [
      ['A50004324', 'A50004324'], ['es a-50004324', 'A50004324'], ['ESA50004324', 'A50004324'], ['B 12.345.678', 'B12345678'],
      ['12345678z', '12345678Z'], ['x1234567l', 'X1234567L'], ['ES-Q2826000H', 'Q2826000H'], ['K1234567S', 'K1234567S'],
      // Formato de la 54 sin exigir el dígito de control (como la BD; forma de pago de un proveedor de las facturas).
      ['A61674348', 'A61674348'],
      // No cumplen el formato: ni la BD los aceptaría.
      ['Z99999999', null], ['ESA61674348', null], ['I1234567A', null], ['A1234567K', null], ['1234567Z', null], ['B-1', null],
      ['', null], ['   ', null], [null, null],
    ] as const) assert.equal(cifParaGuardar(v), esperado, String(v));
  });
  test('cifEscritoParaGuardar (CIF tecleado): además, el dígito o la letra de control; si no, null', () => {
    for (const [v, esperado] of [
      ['A50004324', 'A50004324'], ['es a-50004324', 'A50004324'], ['B 12.345.674', 'B12345674'], ['12345678z', '12345678Z'],
      ['x1234567l', 'X1234567L'], ['ES-Q2826000H', 'Q2826000H'], ['K1234567L', 'K1234567L'], ['F30004444', 'F30004444'],
      // Formato de la 54 con el control mal: la BD los aceptaría; la web no los guarda.
      ['A61674348', null], ['B12345678', null], ['12345678A', null], ['X1234567A', null], ['K1234567S', null], ['Q28260008', null],
      ['A00000001', null],
      // Sin el formato, tampoco.
      ['Z99999999', null], ['ESA61674348', null], ['B-1', null], ['', null], [null, null],
    ] as const) assert.equal(cifEscritoParaGuardar(v), esperado, String(v));
    // Todo lo que admite cumple también cifParaGuardar (y por tanto el CHECK de la 54).
    for (const v of ['B12345674', 'X1234567L', 'Q2826000H']) assert.equal(cifParaGuardar(v), cifEscritoParaGuardar(v));
    // El ejemplo del mensaje es válido.
    assert.ok(MENSAJE_CIF_NO_VALIDO.includes('B12345674') && nifEspanolValido('B12345674'));
  });
  test('en pantalla: cómo se guardará; nada que avisar si ya está normalizado o no vale', () => {
    assert.equal(textoCifNormalizado('es a-50004324'), 'Se guardará como A50004324');
    assert.equal(textoCifNormalizado('A50004324'), null);
    assert.equal(textoCifNormalizado(' A50004324 '), null);
    assert.equal(textoCifNormalizado('Z99999999'), null);
    assert.equal(textoCifNormalizado(''), null);
  });
  test('apuntes: el concepto nuevo guarda el CIF normalizado; no válido → mensaje claro', () => {
    const base = { tipo: 'SUELTO', cuenta: 'PIO', categoria: 'RS Gastos generales', concepto: null, importe: 100, nota: null, fecha: '2026-12-20' };
    const ok = validarAlta({ ...base, concepto_nuevo: { nombre: 'Lab', proveedor_cif: 'ES A-50004324' } });
    assert.ok(ok.ok && ok.datos.concepto_nuevo?.proveedor_cif === 'A50004324', JSON.stringify(ok));
    const sin = validarAlta({ ...base, concepto_nuevo: { nombre: 'Lab', proveedor_cif: null } });
    assert.ok(sin.ok && sin.datos.concepto_nuevo?.proveedor_cif === null);
    const malo = validarAlta({ ...base, concepto_nuevo: { nombre: 'Lab', proveedor_cif: 'Z99999999' } });
    assert.ok(!malo.ok && malo.errores.proveedor_cif === MENSAJE_CIF_NO_VALIDO);
  });
  test('pagos: esCifComparable y normalizarCifPago con el formato de la 54', () => {
    assert.deepEqual([esCifComparable('A50004324'), esCifComparable('ESA50004324'), esCifComparable('Z99999999'), esCifComparable(1)], [true, false, false, false]);
    assert.deepEqual([normalizarCifPago('es a-50004324'), normalizarCifPago('Z99999999')], ['A50004324', null]);
  });
  test('la BD rechaza el CIF (23514 del CHECK, 35/40 o 54) → CIF_NO_VALIDO con el mensaje claro; otro 23514 → REGLA_TABLA', () => {
    const pg = (constraint?: string, message = 'check') => Object.assign(new Error(message), { code: '23514', ...(constraint ? { constraint } : {}) });
    for (const c of ['proveedores_forma_pago_cif_check', 'proveedores_forma_pago_cif']) {
      const t = traducirErrorPagos(pg(c));
      assert.deepEqual([t.codigo, t.http, t.mensaje.startsWith(MENSAJE_CIF_NO_VALIDO)], ['CIF_NO_VALIDO', 400, true], c);
    }
    for (const c of ['cf_cashflow_conceptos_proveedor_cif_check', 'cf_cashflow_conceptos_proveedor_cif']) {
      const t = traducirErrorCashflow(pg(c));
      assert.deepEqual([t.codigo, t.http, t.mensaje.startsWith(MENSAJE_CIF_NO_VALIDO)], ['CIF_NO_VALIDO', 400, true], c);
    }
    assert.equal(traducirErrorCashflow(pg(undefined, 'new row for relation "cf_cashflow_conceptos" violates check constraint "cf_cashflow_conceptos_proveedor_cif"')).codigo, 'CIF_NO_VALIDO');
    assert.equal(traducirErrorPagos(pg('vencimientos_marcas_pago_forma_check')).codigo, 'REGLA_TABLA');
    assert.equal(traducirErrorCashflow(pg()).codigo, 'REGLA_TABLA');
  });
});
