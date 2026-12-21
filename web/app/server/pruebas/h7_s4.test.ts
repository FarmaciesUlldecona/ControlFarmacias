// H7-S4 (después de H7-LAB-2): las liquidaciones de intereses de capital de Fedefarma (servicio S4) no pasan por el
// banco: Fedefarma las deja en el capital social, no son caja. Criterio (VERDE, 21/12/2026, igual que el F1): marca S4 en
// facturas.datos_extraidos #> '{servicio,conceptos}' (lista con el literal exacto S4_INTERESES_CAPITAL_SOCIAL) Y CIF
// F08173395 en facturas.proveedor_cif normalizado; si falta una de las dos, factura normal. A nivel de factura.
//  1) No suman ni restan en el cashflow (previsión ni decenas reales sin pagar).
//  2) En Vencimientos se ven, con la etiqueta gris «No pasa por banco».
//  3) Fuera de «vencidos sin pagar» y de cualquier aviso (también con importe negativo o positivo).
// Variante dto/h7_s4.json (juego base + F13 S4 de Fedefarma −98,76 € y F14 S4 con otro CIF); el juego base no cambia.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  CIF_FEDEFARMA_S4, CONCEPTO_SERVICIO_S4, CONSULTAS, SQL_SERVICIO_S4, TEXTO_FUERA_DEL_BANCO, aVencimiento, esFueraDelBanco,
  type VencimientoListado, type VencimientosDTO,
} from '../contrato.ts';
import { DIR_DTO } from '../adaptador_fixtures.ts';
import {
  BLOQUE_DE_ESTADO, DICCIONARIO_ESTADOS, construirPantalla, crearAlmacenPagos, filasPagos, prepararMarcas, totalGeneral,
  type FilaVencimientoPago, type MarcaPago,
} from '../pagos/pagos.ts';
import { peorEstado, resumenPeriodo, resumir, textoSinTotal, COLOR_DIA } from '../pagos/calendario.ts';
import { leerSemillaPagos } from '../pagos/rutas.ts';
import { CONFIG_CASHFLOW, calcularCashflow, decenaDe, moverDecena, type VencimientoCashflow } from '../cashflow/cashflow.ts';
import { diagnosticoCashflow, diagnosticoVencimientosCashflow } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';
import { leerSemillaCashflow, vencimientoCashflow, vencimientosCashflow } from '../cashflow/rutas.ts';
import { CIF_FILA_FIXTURES } from '../cashflow/cif_fila.ts';

const dto = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const HOY = '2026-11-16';
const F13 = 'f0000000-0000-4000-8000-000000000013';
const F14 = 'f0000000-0000-4000-8000-000000000014';
const V18 = '90000000-0000-4000-8000-000000000018';
const V19 = '90000000-0000-4000-8000-000000000019';

describe('H7-S4: regla (marca S4 y CIF de Fedefarma, las dos)', () => {
  test('esFueraDelBanco: marca S4 + F08173395 (normalizado: con ES, signos o minúsculas); si falta una, factura normal', () => {
    assert.equal(CIF_FEDEFARMA_S4, 'F08173395');
    assert.equal(CONCEPTO_SERVICIO_S4, 'S4_INTERESES_CAPITAL_SOCIAL');
    for (const cif of ['F08173395', 'ESF08173395', 'f-08173395', ' F08.173.395 ']) assert.equal(esFueraDelBanco({ servicio_s4: true, proveedor_cif: cif }), true, cif);
    // Marca S4 con otro CIF: factura normal.
    for (const cif of ['B00000013', 'A50004324', '', null]) assert.equal(esFueraDelBanco({ servicio_s4: true, proveedor_cif: cif }), false, String(cif));
    // CIF de Fedefarma sin la marca (o con un valor que no es el booleano true): factura normal.
    for (const m of [false, null, undefined, 'true', 1, 'S4_INTERESES_CAPITAL_SOCIAL']) assert.equal(esFueraDelBanco({ servicio_s4: m, proveedor_cif: 'F08173395' }), false, String(m));
  });

  test('consulta: la marca sale de datos_extraidos #> servicio.conceptos (lista y literal exacto), nunca #>>; en la de Vencimientos y la del detalle', () => {
    assert.match(SQL_SERVICIO_S4, /jsonb_typeof\(f\.datos_extraidos #> '\{servicio,conceptos\}'\) = 'array'/);
    assert.match(SQL_SERVICIO_S4, /\(f\.datos_extraidos #> '\{servicio,conceptos\}'\) \? 'S4_INTERESES_CAPITAL_SOCIAL'/);
    assert.ok(!SQL_SERVICIO_S4.includes('#>>'));
    assert.match(SQL_SERVICIO_S4, /^coalesce\(/);
    for (const c of [CONSULTAS.vencimientos, CONSULTAS.factura_vencimientos]) {
      assert.ok(c.sql.includes(`${SQL_SERVICIO_S4} as servicio_s4`));
      // Solo lee objetos que ya estaban en la lista cerrada (facturas): ningún objeto nuevo.
      assert.deepEqual(c.objetos, ['facturas_vencimientos', 'facturas', 'proveedores', 'cf_configuracion']);
    }
  });

  test('contrato: fuera_del_banco solo si se cumple (ausente en los demás; los DTO de siempre no cambian)', () => {
    const fila = { vencimiento_id: V18, factura_id: F13, numero_factura: 'X', tipo_documento: 'ABONO', tipo_documento_documental: 'ABONO', proveedor: 'P',
      orden: 1, fecha_vencimiento: '2026-07-05', importe: '-98.76', literal: null, importe_factura: '-98.76', vencimientos_factura: 1,
      estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', estado_revision: 'NO_REQUERIDA' };
    assert.equal(aVencimiento({ ...fila, servicio_s4: true, proveedor_cif: 'F08173395' }).fuera_del_banco, true);
    assert.equal('fuera_del_banco' in aVencimiento({ ...fila, servicio_s4: true, proveedor_cif: 'B00000013' }), false);
    assert.equal('fuera_del_banco' in aVencimiento({ ...fila, servicio_s4: false, proveedor_cif: 'F08173395' }), false);
    assert.equal('fuera_del_banco' in aVencimiento({ ...fila, proveedor_cif: 'F08173395' }), false);
  });
});

describe('H7-S4: Vencimientos («No pasa por banco», gris; ni suma ni resta; fuera de vencidos sin pagar y de los avisos)', () => {
  const base = dto<VencimientosDTO>('vencimientos.json');
  const v = dto<{ vencimientos: VencimientosDTO }>('h7_s4.json').vencimientos;
  const fuente = () => crearAlmacenPagos(leerSemillaPagos()).fuente();
  const pBase = construirPantalla(base, fuente(), { hoy: HOY, modo: 'FIXTURES' });
  const pS4 = construirPantalla(v, fuente(), { hoy: HOY, modo: 'FIXTURES' });
  const s4 = v.vencimientos.find((x) => x.vencimiento_id === V18) as VencimientoListado;
  const conS4 = (cambios: Partial<VencimientoListado>[]): FilaVencimientoPago[] =>
    filasPagos(cambios.map((c, i) => ({ ...s4, vencimiento_id: `90000000-0000-4000-8000-0000000009${String(i).padStart(2, '0')}`, orden: i + 1, ...c })), new Map(), new Map(), HOY);

  test('el juego base no tiene ninguno; la variante: F13 (S4 Fedefarma, ABONO −98,76 vencido) fuera del banco y F14 (S4, otro CIF) normal', () => {
    assert.equal(base.vencimientos.some((x) => x.fuera_del_banco === true), false);
    assert.equal(pBase.filas.some((f) => f.estado_pago === 'FUERA_DEL_BANCO'), false);
    const f13 = pS4.filas.find((f) => f.vencimiento_id === V18) as FilaVencimientoPago;
    assert.deepEqual([f13.sentido, f13.importe, f13.fecha_vencimiento, f13.vencido], ['ABONO', -98.76, '2026-07-05', true]);
    assert.deepEqual([f13.estado_pago, f13.no_marcable, f13.cargo_negativo], ['FUERA_DEL_BANCO', 'FUERA_DEL_BANCO', false]);
    assert.deepEqual([DICCIONARIO_ESTADOS.FUERA_DEL_BANCO.texto, DICCIONARIO_ESTADOS.FUERA_DEL_BANCO.color], [TEXTO_FUERA_DEL_BANCO, 'gris']);
    // Marca S4 con otro CIF: una factura normal (domiciliación por defecto, aún no vencida: pendiente).
    const f14 = pS4.filas.find((f) => f.vencimiento_id === V19) as FilaVencimientoPago;
    assert.equal(f14.factura_id, F14);
    assert.equal(f14.fuera_del_banco, undefined);
    assert.deepEqual([f14.estado_pago, f14.no_marcable], ['PENDIENTE', null]);
  });

  test('con importe negativo o positivo, cargo o abono, vencido o no, con o sin marca: siempre FUERA_DEL_BANCO, sin aviso de importe negativo', () => {
    const fs = conS4([
      { importe: -98.76, sentido: 'ABONO' }, { importe: 98.76, sentido: 'ABONO' }, { importe: 120, sentido: 'CARGO' },
      { importe: -55.5, sentido: 'CARGO' }, { importe: 80, sentido: 'CARGO', fecha_vencimiento: '2027-01-05' }, { importe: null },
      { importe: 10, sentido: 'NO_DOCUMENTADO' },
    ]);
    assert.ok(fs.every((f) => f.estado_pago === 'FUERA_DEL_BANCO' && f.no_marcable === 'FUERA_DEL_BANCO' && !f.cargo_negativo), JSON.stringify(fs.map((f) => [f.estado_pago, f.cargo_negativo])));
    // Con una marca de pago (no debería haberla): sigue sin pasar por el banco, nunca «pagado».
    const m: MarcaPago = { marca_id: 'm', farmacia: 'PIO', factura_id: F13, vencimiento_orden: 1, fecha_vencimiento: '2026-07-05', importe: -98.76, fecha_pago: '2026-07-05',
      forma: 'COMPENSACION_ABONO', origen: 'MANUAL', anulada: false, creada_at: '2026-07-06T00:00:00Z', creada_por: 'Marc', anulada_at: null, anulada_por: null };
    assert.equal(filasPagos([s4], new Map(), new Map([[`${F13}#1`, m]]), HOY)[0].estado_pago, 'FUERA_DEL_BANCO');
  });

  test('totales: ni suman ni restan (negativos y positivos); solo se cuentan aparte; ningún otro recuento cambia', () => {
    const resto = conS4([]);
    const normales = pBase.filas;
    const s4s = conS4([{ importe: -98.76, sentido: 'ABONO' }, { importe: 120, sentido: 'CARGO' }, { importe: -55.5, sentido: 'CARGO' }, { importe: null }, { importe: 10, sentido: 'NO_DOCUMENTADO' }]);
    const a = totalGeneral([...normales, ...resto]);
    const b = totalGeneral([...normales, ...s4s]);
    for (const k of ['por_pagar', 'domiciliado', 'pagado', 'abonos', 'revisar', 'sin_importe', 'sentido_no_documentado', 'cargo_negativo'] as const) assert.deepEqual(b[k], a[k], k);
    assert.equal(b.vencimientos, a.vencimientos + 5);
    assert.deepEqual([a.fuera_del_banco, b.fuera_del_banco], [0, 5]);
    // Solo S4: ningún bloque suma (neto null, nunca 0 inventado).
    const solo = totalGeneral(s4s);
    assert.deepEqual([solo.por_pagar.neto, solo.abonos.neto, solo.pagado.neto, solo.sin_importe, solo.cargo_negativo, solo.fuera_del_banco], [null, null, null, 0, 0, 5]);
    assert.equal(BLOQUE_DE_ESTADO.FUERA_DEL_BANCO, 'fuera_banco');
  });

  test('variante completa: vencidos sin pagar, a revisar y totales de la pantalla iguales al juego base salvo F14 (normal, +50 por pagar)', () => {
    const cuenta = (p: typeof pBase, e: string) => p.filas.filter((f) => f.estado_pago === e).length;
    for (const e of ['VENCIDO_SIN_PAGAR', 'DOMICILIADO_PREVISTO', 'ABONO_PENDIENTE_COMPENSAR', 'A_REVISAR', 'PAGADO_MANUAL']) assert.equal(cuenta(pS4, e), cuenta(pBase, e), e);
    assert.equal(cuenta(pS4, 'PENDIENTE'), cuenta(pBase, 'PENDIENTE') + 1);
    assert.equal(cuenta(pS4, 'FUERA_DEL_BANCO'), 1);
    assert.equal(pS4.a_revisar, pBase.a_revisar);
    const [a, b] = [totalGeneral(pBase.filas), totalGeneral(pS4.filas)];
    assert.equal(Math.round(((b.por_pagar.neto ?? 0) - (a.por_pagar.neto ?? 0)) * 100), 5000);
    for (const k of ['domiciliado', 'pagado', 'abonos', 'revisar'] as const) assert.deepEqual(b[k], a[k], k);
    assert.deepEqual([b.sin_importe, b.sentido_no_documentado, b.cargo_negativo, b.fuera_del_banco], [a.sin_importe, a.sentido_no_documentado, a.cargo_negativo, 1]);
  });

  test('calendario: nunca empeora el color del periodo (neutro); el resumen cuadra y lo cuenta aparte; un día solo con S4 dice por qué no hay total', () => {
    const [x] = conS4([{ importe: -98.76, sentido: 'ABONO', fecha_vencimiento: '2026-11-20' }]);
    assert.equal(COLOR_DIA.FUERA_DEL_BANCO, 'neutro');
    assert.equal(peorEstado(['FUERA_DEL_BANCO', 'PAGADO_MANUAL']), 'PAGADO_MANUAL');
    const dia = resumir([x], '2026-11-20', 'dia');
    assert.deepEqual([dia.total.neto, dia.fuera_del_banco, dia.cargo_negativo, dia.color], [null, 1, 0, 'neutro']);
    assert.deepEqual(textoSinTotal(dia), { largo: 'no pasa por banco', corto: 'no banco' });
    const sem = pBase.filas.filter((f) => f.fecha_vencimiento?.slice(0, 10) === '2026-11-20');
    const r0 = resumenPeriodo(sem, '2026-11-16', '2026-11-22');
    const r1 = resumenPeriodo([...sem, x], '2026-11-16', '2026-11-22');
    assert.deepEqual([r1.total, r1.cuadra, r1.fuera_del_banco, r1.grupos.fuera_banco.neto, r1.grupos.fuera_banco.pagos], [r0.total, true, 1, null, 1]);
  });

  test('no se marca: «Marcar pagado» lo rechaza (NO_PASA_POR_BANCO) y no marca ninguno', () => {
    const filas = new Map(pS4.filas.filter((f) => f.clave !== null).map((f) => [f.clave as string, f]));
    const otro = pS4.filas.find((f) => f.estado_pago === 'VENCIDO_SIN_PAGAR') as FilaVencimientoPago;
    const r = prepararMarcas(filas, { vencimientos: [{ factura_id: otro.factura_id, orden: otro.orden as number }, { factura_id: F13, orden: 1 }], fecha_pago: HOY, forma: null });
    assert.deepEqual(r, { ok: false, codigo: 'NO_PASA_POR_BANCO' });
  });
});

describe('H7-S4: Cashflow (no suman ni restan; fuera de lo vencido sin pagar; clave de check:real)', () => {
  // FIXTURES completos, como /api/cashflow (igual que H7-LAB-2).
  const semilla = leerSemillaCashflow();
  const pantalla = construirPantalla(dto<VencimientosDTO>('vencimientos.json'), crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: semilla.hoy, modo: 'FIXTURES' });
  const vs = vencimientosCashflow(pantalla, semilla);
  const datos = { ...semilla, cif_fila: { disponible: true as const, filas: [...CIF_FILA_FIXTURES] } };
  const calc = (x: VencimientoCashflow[]) => calcularCashflow({ ...datos, config: CONFIG_CASHFLOW, vencimientos: x });
  const r0 = calc(vs);
  const L = r0.vistas.PIO.ultima_real as string;
  /** El resultado sin la lista de los que no pasan por el banco (para compararlo con el cálculo sin ellos). */
  const sinFuera = (r: ReturnType<typeof calc>) => JSON.parse(JSON.stringify({ ...r, fuera: { ...r.fuera, venc_fuera_del_banco: [] } }));
  const s4 = (v: VencimientoCashflow, c: Partial<VencimientoCashflow> = {}): VencimientoCashflow => ({ ...v, ...c, fuera_del_banco: true });

  test('un vencimiento incluido en la previsión que es S4 deja de sumar: el resultado es el mismo que sin él', () => {
    const celda = r0.vistas.PIO.lineas.flatMap((l) => Object.values(l.celdas)).find((c) => !c.real && (c.vencimientos?.incluidos.length ?? 0) > 0);
    assert.ok(celda, 'hay una celda futura que suma vencimientos');
    const id = (celda.vencimientos as NonNullable<typeof celda.vencimientos>).incluidos[0].vencimiento_id;
    for (const importe of [-98.76, 98.76]) {
      for (const sentido of ['ABONO', 'CARGO'] as const) {
        const con = calc(vs.map((v) => (v.vencimiento_id === id ? s4(v, { importe, sentido }) : v)));
        assert.deepEqual(sinFuera(con), sinFuera(calc(vs.filter((v) => v.vencimiento_id !== id))), `${sentido} ${importe}`);
        assert.deepEqual(con.fuera.venc_fuera_del_banco.map((v) => v.vencimiento_id), [id]);
      }
    }
  });

  test('vencido sin pagar en una decena real (abono ficticio −98,76): fuera de las decenas reales sin pagar y de los avisos', () => {
    const plantilla = vs[0];
    const pasado = (c: Partial<VencimientoCashflow>): VencimientoCashflow => ({ ...plantilla, vencimiento_id: '90000000-0000-4000-8000-000000000918', factura_id: F13,
      fecha_vencimiento: L, estado_pago: 'VENCIDO_SIN_PAGAR', fecha_pago: null, ...c });
    const normal = calc([...vs, pasado({ importe: -98.76, sentido: 'ABONO' })]);
    const conS4 = calc([...vs, s4(pasado({ importe: -98.76, sentido: 'ABONO' }))]);
    // Como factura normal contaría en lo vencido sin pagar (vencimientos_decena_real_sin_pagar); con S4, no.
    assert.equal(normal.fuera.venc_en_decenas_reales.length, r0.fuera.venc_en_decenas_reales.length + 1);
    assert.equal(conS4.fuera.venc_en_decenas_reales.length, r0.fuera.venc_en_decenas_reales.length);
    assert.deepEqual(sinFuera(conS4), sinFuera(r0));
    assert.equal(conS4.avisos.length, r0.avisos.length);
    const d0 = diagnosticoVencimientosCashflow(r0, vs);
    const dn = diagnosticoVencimientosCashflow(normal, [...vs, pasado({ importe: -98.76, sentido: 'ABONO' })]);
    const ds = diagnosticoVencimientosCashflow(conS4, [...vs, s4(pasado({ importe: -98.76, sentido: 'ABONO' }))]);
    assert.equal(dn.vencimientos_decena_real_sin_pagar, (d0.vencimientos_decena_real_sin_pagar as number) + 1);
    assert.equal(ds.vencimientos_decena_real_sin_pagar, d0.vencimientos_decena_real_sin_pagar);
    assert.deepEqual([d0.vencimientos_fuera_del_banco, ds.vencimientos_fuera_del_banco], [0, 1]);
    // El resto del diagnóstico, igual que sin él; no_localizados sigue en 0.
    assert.deepEqual({ ...ds, vencimientos_fuera_del_banco: 0 }, d0);
    assert.equal(ds.vencimientos_futuros_no_localizados, 0);
  });

  test('futuros positivos y negativos: ni previsión ni deuda futura; vencimientos_fuera_del_banco los cuenta (también los sin fecha); barrera de check:real', () => {
    const futura = moverDecena(L, 6);
    const plantilla = vs[0];
    const nuevos = [-98.76, 98.76, null].map((importe, i) => s4({ ...plantilla, vencimiento_id: `90000000-0000-4000-8000-00000000092${i}`, factura_id: F13,
      fecha_vencimiento: futura, importe, sentido: 'ABONO', estado_pago: 'PENDIENTE', fecha_pago: null }));
    const sinFecha = s4({ ...plantilla, vencimiento_id: '90000000-0000-4000-8000-000000000929', fecha_vencimiento: null });
    const todos = [...vs, ...nuevos, sinFecha];
    const r = calc(todos);
    assert.deepEqual(sinFuera(r), sinFuera(r0));
    assert.equal(r.fuera.venc_fuera_del_banco.length, 4);
    assert.equal(r.fuera.venc_sin_fecha, r0.fuera.venc_sin_fecha);
    const d = diagnosticoVencimientosCashflow(r, todos);
    assert.deepEqual({ ...d, vencimientos_fuera_del_banco: 0 }, diagnosticoVencimientosCashflow(r0, vs));
    assert.equal(d.vencimientos_fuera_del_banco, 4);
    assert.equal(decenaDe(futura) > L, true);
    const diag = validarDiagnostico(diagnosticoCashflow(datos, semilla.hoy, todos));
    assert.equal(diag.vencimientos_fuera_del_banco, 4);
    assert.equal(diag.vencimientos_futuros_no_localizados, 0);
  });

  test('de la pantalla al cashflow: F13 lleva fuera_del_banco; F14 (S4 con otro CIF) no, y cuenta como cualquier factura', () => {
    const p = construirPantalla(dto<{ vencimientos: VencimientosDTO }>('h7_s4.json').vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: semilla.hoy, modo: 'FIXTURES' });
    const v13 = vencimientoCashflow(p.filas.find((f) => f.vencimiento_id === V18) as FilaVencimientoPago);
    const v14 = vencimientoCashflow(p.filas.find((f) => f.vencimiento_id === V19) as FilaVencimientoPago);
    assert.equal(v13.fuera_del_banco, true);
    assert.equal('fuera_del_banco' in v14, false);
    const r = calc([...vs, v13, v14]);
    assert.deepEqual(r.fuera.venc_fuera_del_banco.map((v) => v.vencimiento_id), [V18]);
  });
});
