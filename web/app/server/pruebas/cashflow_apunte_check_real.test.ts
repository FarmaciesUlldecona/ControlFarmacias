// Fallo en REAL (Pío, 20/12/2026): check:real calculaba sin los apuntes de la web, y el apunte no sustituía a la cifra del
// año anterior de su concepto y decena en el top, el indicador ni el saldo del diagnóstico. Arreglo: entradaMotor (la misma
// entrada del motor en la pantalla y en check:real). Caso: «RS Modelo 130», real −61.610 € el 21–30/06/2026 y apunte
// vigente −27.000 € el 25/06/2027.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  calcularCashflow, finDecena, variacionMensual,
  type DatosCashflow, type ImporteCashflow, type ResultadoCashflow, type SaldoCashflow,
} from '../cashflow/cashflow.ts';
import { entradaMotor, type ApunteCashflow, type PrevisionesCashflow } from '../cashflow/apuntes.ts';
import { diagnosticoCashflow } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';

const HOY = '2026-12-20';
const CATEGORIA = 'RS Modelo 130';
const CONCEPTO = 'Modelo 130. IRPF. Empresarios y profesionales en Estimación Directa. Pago fraccionado';
const DECENA = '2027-06-21';
let n = 0;
const fila = (d: string, importe: number): ImporteCashflow =>
  ({ id: `x${++n}`, importacion_id: 'i1', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: d, decena_fin: finDecena(d), categoria: CATEGORIA, concepto: CONCEPTO, importe });
const banco = (cuenta: string, d: string, s: number | null): SaldoCashflow =>
  ({ id: `b${++n}`, importacion_id: 'i1', cuenta, farmacia: cuenta, decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s });
const DATOS: DatosCashflow = {
  importaciones: [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-12-20T08:00:00.000Z', vigente: true }],
  cuentas: [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }],
  // Un año real (1–10/12/2025 a 11–20/12/2026); saldo de partida 20.000 € (PIO) y 0 € (RITA).
  saldos: [banco('PIO', '2025-12-01', null), banco('PIO', '2026-12-11', 20000), banco('RITA', '2026-12-11', 0)],
  importes: [fila('2026-06-21', 61610)],
  otras_cuentas: [],
};
const APUNTE: ApunteCashflow = {
  id: 'a0000000-0000-4000-8000-000000000130', cuenta: 'PIO', farmacia: 'PIO', categoria: CATEGORIA, autor: 'Marc', creado_at: '2026-12-20T09:00:00.000Z',
  anulado: false, anulado_por: null, anulado_at: null, motivo_anulacion: null, fecha: '2027-06-25', concepto: CONCEPTO, importe: 27000,
  nota: 'ESTIMACION', recurrente_id: null, fecha_ocurrencia: null, sustituido_factura_id: null, sustituido_vencimiento_orden: null,
};
const previsiones = (apuntes: ApunteCashflow[]): PrevisionesCashflow =>
  ({ conceptos: [], recurrentes: [], apuntes, ocurrencias: [], ventana: { desde: '2025-12-01', hasta: '2029-12-31' } });
const CON = { ...DATOS, previsiones: previsiones([APUNTE]) };
const SIN = { ...DATOS, previsiones: previsiones([]) };
/** Lo que calcula la pantalla (src/cashflow.tsx): calcularCashflow(entradaMotor(datos)). */
const web = (d: typeof CON): ResultadoCashflow => calcularCashflow({ ...entradaMotor(d), hoy: HOY, vencimientos: [] });
const celdas = (r: ResultadoCashflow) => {
  const l = r.vistas.PIO.lineas.find((x) => x.categoria === CATEGORIA && x.concepto === CONCEPTO);
  assert.ok(l, 'falta la línea del Modelo 130');
  return l.celdas;
};
const cent = (x: number | null) => Math.round((x ?? 0) * 100);
const top = (diag: Record<string, unknown>) => {
  const cats = diag.top_pio_2027_06_categorias as string[];
  const i = cats.indexOf('rs_modelo_130');
  assert.ok(i >= 0, 'rs_modelo_130 en el top de junio de 2027');
  return [(diag.top_pio_2027_06_fuentes as string[])[i], (diag.top_pio_2027_06_eur as number[])[i]];
};
const rojo = (r: ResultadoCashflow) => r.avisos.filter((a) => a.tipo === 'rojo').map((a) => [a.decena, a.importe]);

describe('check:real con los apuntes de la web (entradaMotor): el apunte sustituye al año anterior', () => {
  const rCon = web(CON);
  const rSin = web(SIN);
  const dCon = validarDiagnostico(diagnosticoCashflow(CON, HOY));
  const dSin = validarDiagnostico(diagnosticoCashflow(SIN, HOY));

  test('celda: manda el apunte (−27.000), sin año anterior en junio de 2027; sin apunte, el año anterior (−61.610)', () => {
    const c = celdas(rCon)[DECENA];
    assert.deepEqual([c.fuente, c.importe, c.en_saldo, c.suma_media], ['MANUAL', -27000, true, null]);
    assert.ok(Object.values(celdas(rCon)).filter((x) => x.decena.startsWith('2027-06')).every((x) => x.fuente === 'MANUAL'));
    const s = celdas(rSin)[DECENA];
    assert.deepEqual([s.fuente, s.importe, s.media?.regla], ['MEDIA', -61610, 'ANIO_ANTERIOR']);
  });

  test('top del diagnóstico: manual 27.000 (antes del arreglo, como sin apunte: anio_anterior 61.610)', () => {
    assert.deepEqual(top(dCon), ['manual', 27000]);
    assert.deepEqual(top(dSin), ['anio_anterior', 61610]);
  });

  test('saldo: +34.610 € desde la decena del apunte (PIO y consolidado); antes, igual', () => {
    for (const v of ['PIO', 'CONSOLIDADO'] as const) {
      for (const d of rCon.decenas) {
        if (rCon.vistas[v].decenas[d].real) continue;
        const dif = cent(rCon.vistas[v].decenas[d].saldo) - cent(rSin.vistas[v].decenas[d].saldo);
        assert.equal(dif, d >= DECENA ? 3461000 : 0, `${v} ${d}`);
      }
    }
  });

  test('avisos «Falta saldo»: lo que falta baja 34.610 € (41.610 → 7.000)', () => {
    assert.deepEqual(rojo(rSin), [[DECENA, 41610]]);
    assert.deepEqual(rojo(rCon), [[DECENA, 7000]]);
  });

  test('indicador de check:real = cabecera de la web (variación prevista del consolidado), con y sin apunte', () => {
    for (const [diag, r] of [[dCon, rCon], [dSin, rSin]] as const) {
      const p = variacionMensual(r.vistas.CONSOLIDADO, r.decenas).prevista;
      assert.ok(p !== null);
      assert.deepEqual([diag.indicador_despues_prevista_eur_mes, diag.indicador_despues_prevista_negativa], [Math.round(Math.abs(p.por_mes)), p.por_mes < 0]);
    }
    assert.notEqual(dCon.indicador_despues_prevista_eur_mes, dSin.indicador_despues_prevista_eur_mes);
  });

  test('las demás llamadas del diagnóstico (regla anterior y media de 3 meses) también llevan el apunte', () => {
    // Con un solo concepto «RS Modelo …» (año anterior, sin media), la regla anterior y la media de 3 meses dan lo mismo
    // que la nueva: si alguna llamada no llevara el apunte, su indicador sería el de sin apunte.
    for (const k of ['indicador_antes_prevista_eur_mes', 'indicador_media3_prevista_eur_mes']) {
      assert.equal(dCon[k], dCon.indicador_despues_prevista_eur_mes, k);
      assert.equal(dSin[k], dSin.indicador_despues_prevista_eur_mes, k);
    }
  });

  test('impuestos: cifras «RS Modelo …» por mes con su fuente; sin duplicado; renta prevista frente a real', () => {
    assert.deepEqual([dCon.impuestos_pio_2027_06_categorias, dCon.impuestos_pio_2027_06_fuentes, dCon.impuestos_pio_2027_06_eur], [['rs_modelo_130'], ['manual'], [27000]]);
    assert.deepEqual([dSin.impuestos_pio_2027_06_categorias, dSin.impuestos_pio_2027_06_fuentes, dSin.impuestos_pio_2027_06_eur], [['rs_modelo_130'], ['anio_anterior'], [61610]]);
    assert.equal(dCon.impuestos_pio_2027_05_categorias, undefined, 'solo los meses con alguna cifra');
    assert.deepEqual([dCon.impuestos_duplicado, dSin.impuestos_duplicado], [0, 0]);
    assert.deepEqual([dCon.renta_prevista_12m_eur, dCon.renta_real_12m_eur], [27000, 61610]);
    assert.deepEqual([dSin.renta_prevista_12m_eur, dSin.renta_real_12m_eur], [61610, 61610]);
  });

  test('impuestos_duplicado: apunte en el 130 y año anterior en el 100 el mismo mes → 1', () => {
    const fila100: ImporteCashflow = { ...fila('2026-06-21', 5000), categoria: 'RS Modelo 100', concepto: 'IRPF renta' };
    const dup = validarDiagnostico(diagnosticoCashflow({ ...CON, importes: [...DATOS.importes, fila100] }, HOY));
    assert.deepEqual([dup.impuestos_pio_2027_06_categorias, dup.impuestos_pio_2027_06_fuentes, dup.impuestos_pio_2027_06_eur],
      [['rs_modelo_100', 'rs_modelo_130'], ['anio_anterior', 'manual'], [5000, 27000]]);
    assert.equal(dup.impuestos_duplicado, 1);
    assert.deepEqual([dup.renta_prevista_12m_eur, dup.renta_real_12m_eur], [32000, 66610]);
    // El apunte pasa al 100 (y el 130 del año anterior se queda): también es un duplicado.
    const al100 = validarDiagnostico(diagnosticoCashflow({ ...SIN, previsiones: previsiones([{ ...APUNTE, categoria: 'RS Modelo 100', concepto: 'IRPF renta' }]) }, HOY));
    assert.equal(al100.impuestos_duplicado, 1);
  });

  test('entradaMotor: apuntes vigentes (no los anulados) y conceptos nuevos; no cambia los datos', () => {
    const e = entradaMotor({ ...DATOS, previsiones: previsiones([APUNTE, { ...APUNTE, id: 'otro', anulado: true }]) });
    assert.deepEqual(e.apuntes_manuales.map((a) => [a.decena_inicio, a.importe]), [[DECENA, 27000]]);
    assert.deepEqual(e.conceptos_nuevos, []);
    assert.equal(e.importes, DATOS.importes);
  });
});
