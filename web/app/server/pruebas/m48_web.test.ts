// M48-WEB (migración 48): facturas que no requieren conciliación (servicios de Fedefarma: Movistar, cuota cooperativa…).
// Regla única: estado NO_REQUIERE_CONCILIACION o requiere_conciliacion_albaranes = false. Fuera de la bandeja de
// Conciliación, de sus tramos, de «Necesita tu atención» (solo conciliación) y del denominador de las coberturas;
// visibles en Facturas, Vencimientos y Pagos. Sin cambios en Cashflow; check:real cuenta sus vencimientos futuros.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  ESTADOS_CONCILIACION, ESTADO_NO_REQUIERE_CONCILIACION, construirAtencion, noRequiereConciliacion,
  type ConciliacionBandejaDTO, type FacturaBandeja, type FacturasDTO, type InicioDTO, type VencimientosDTO,
} from '../contrato.ts';
import { OPCIONES_CONCILIACION, etiquetaConciliacion } from '../detalle.ts';
import {
  ENLACE_NO_REQUIERE_CONCILIACION, bandejaAlbaranes, cabeceraAlbaranes, coberturaProveedores, notaBandejaNoRequiere, notaSinConciliacion, resumenDoble,
} from '../conciliacion.ts';
import { DIR_DTO } from '../adaptador_fixtures.ts';
import { CONFIG_CASHFLOW, calcularCashflow, finDecena, type ImporteCashflow, type SaldoCashflow, type VencimientoCashflow } from '../cashflow/cashflow.ts';
import { diagnosticoCashflow, diagnosticoVencimientosCashflow } from '../cashflow/lectura_real.ts';
import { validarDiagnostico } from '../adaptador_real.ts';

const dto = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const F09 = 'f0000000-0000-4000-8000-000000000009';

describe('M48-WEB: regla única y etiqueta', () => {
  test('no requiere = estado NO_REQUIERE_CONCILIACION o requiere_conciliacion_albaranes = false', () => {
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', requiere_conciliacion_albaranes: false }), true);
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION' }), true);
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: 'PENDIENTE_CONCILIAR', requiere_conciliacion_albaranes: false }), true);
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: 'PENDIENTE_CONCILIAR', requiere_conciliacion_albaranes: true }), false);
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: 'CONCILIADA', requiere_conciliacion_albaranes: null }), false);
  });

  test('estado en la lista cerrada; etiqueta «No requiere conciliación» gris; opción del filtro «Conciliación»', () => {
    assert.ok((ESTADOS_CONCILIACION as readonly string[]).includes(ESTADO_NO_REQUIERE_CONCILIACION));
    assert.deepEqual(etiquetaConciliacion('NO_REQUIERE_CONCILIACION'), { texto: 'No requiere conciliación', color: 'gris' });
    assert.ok(OPCIONES_CONCILIACION.includes('NO_REQUIERE_CONCILIACION'));
  });

  test('nota gris de excluidas: singular, plural y nada con 0', () => {
    assert.equal(notaSinConciliacion(1), '1 factura sin conciliación, excluida');
    assert.equal(notaSinConciliacion(18), '18 facturas sin conciliación, excluidas');
    assert.equal(notaSinConciliacion(0), null);
  });

  test('corrección: nota de la cabecera de la bandeja con enlace al filtro de Facturas', () => {
    assert.equal(notaBandejaNoRequiere(1), '1 factura no requiere conciliación y no está en la bandeja');
    assert.equal(notaBandejaNoRequiere(18), '18 facturas no requieren conciliación y no están en la bandeja');
    assert.equal(notaBandejaNoRequiere(0), null);
    assert.equal(decodeURIComponent(ENLACE_NO_REQUIERE_CONCILIACION), '/facturas?estado=conc:NO_REQUIERE_CONCILIACION');
  });
});

describe('M48-WEB: fixtures (F09, FEDEFARMA soporte Movistar)', () => {
  const inicio = dto<InicioDTO>('inicio.json');
  const bandeja = dto<ConciliacionBandejaDTO>('conciliacion_bandeja.json');
  const facturas = dto<FacturasDTO>('facturas.json');
  const vencimientos = dto<VencimientosDTO>('vencimientos.json');
  const f09 = facturas.facturas.find((f) => f.factura_id === F09);

  test('F09 visible en Facturas y en Vencimientos (un vencimiento FACTURA futuro, CARGO); fuera de la bandeja', () => {
    assert.ok(f09);
    assert.equal(f09.estado_conciliacion_cf, 'NO_REQUIERE_CONCILIACION');
    assert.equal(f09.requiere_conciliacion_albaranes, false);
    const v = vencimientos.vencimientos.filter((x) => x.factura_id === F09);
    assert.equal(v.length, 1);
    assert.equal(v[0].sentido, 'CARGO');
    assert.ok((v[0].fecha_vencimiento as string).slice(0, 10) > inicio.generado_at.slice(0, 10));
    assert.equal(bandeja.facturas.some((f) => f.factura_id === F09), false);
  });

  test('recuentos unificados (NO_APLICA) en Inicio y bandeja; cobertura de Inicio sin F09 en el denominador', () => {
    assert.equal(inicio.conciliacion.NO_APLICA, 1);
    assert.equal(bandeja.resumen.NO_APLICA, 1);
    assert.equal(inicio.cobertura.facturas_sin_conciliacion, 1);
    const sinF09 = facturas.facturas.filter((f) => f.factura_id !== F09 && f.importe_total !== null);
    const esperado = Math.round(sinF09.reduce((a, f) => a + (f.importe_total as number) * 10000, 0)) / 10000;
    assert.equal(inicio.cobertura.importe_facturado_conocido, esperado);
    assert.equal(cabeceraAlbaranes(bandeja).cobertura.facturado, esperado);
  });

  test('defensivo: si llegara a la lista de la bandeja, no cuenta en bandeja, tramos, cabecera ni cobertura por proveedor', () => {
    const plantilla = bandeja.facturas.find((f) => f.estado_conciliacion_cf === 'PENDIENTE_CONCILIAR' && f.importe_total !== null) as FacturaBandeja;
    const iny: FacturaBandeja = { ...plantilla, factura_id: F09, importe_total: 42.35, conciliacion: null, lineas: [], proveedor_grupo: 'id:4',
      estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION', requiere_conciliacion_albaranes: false };
    const con = [...bandeja.facturas, iny];
    assert.deepEqual(bandejaAlbaranes(con), bandejaAlbaranes(bandeja.facturas));
    assert.deepEqual(resumenDoble(con), resumenDoble(bandeja.facturas));
    assert.deepEqual(cabeceraAlbaranes({ facturas: con }), cabeceraAlbaranes(bandeja));
    assert.deepEqual(coberturaProveedores(con, bandeja.sin_factura), coberturaProveedores(bandeja.facturas, bandeja.sin_factura));
  });

  test('«Necesita tu atención»: sin casos de conciliación de F09; el de normalización sí sale (otro eje)', () => {
    assert.equal(inicio.atencion.grupos.some((g) => g.casos.some((c) => c.factura_id === F09)), false);
    const f = f09 as NonNullable<typeof f09>;
    const g = construirAtencion([{ ...f, estado_conciliacion_cf: 'REVISION_CONCILIACION', estado_normalizacion: 'REQUIERE_REVISION' }], [], [], [], []);
    assert.deepEqual(g.map((x) => x.categoria), ['INCIDENCIA_ERROR']);
    const g2 = construirAtencion([{ ...f, requiere_conciliacion_albaranes: false, estado_conciliacion_cf: 'PENDIENTE_CONCILIAR',
      conciliacion: { ...(bandeja.facturas.find((x) => x.conciliacion)?.conciliacion as NonNullable<FacturaBandeja['conciliacion']>), resultado: 'DIFERENCIA', diferencia: 3 } }],
    [], [], [], []);
    assert.equal(g2.length, 0);
  });
});

describe('M48-WEB: check:real cuenta los vencimientos futuros que no requieren conciliación', () => {
  let n = 0;
  const fila = (d: string, categoria: string, concepto: string, importe: number): ImporteCashflow =>
    ({ id: `z${++n}`, importacion_id: 'i1', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: d, decena_fin: finDecena(d), categoria, concepto, importe });
  const banco = (d: string, s: number): SaldoCashflow =>
    ({ id: `b${++n}`, importacion_id: 'i1', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: d, saldo_inicial: null, saldo_formulas: s, saldo_bancos: s });
  const DATOS = {
    importaciones: [{ importacion_id: 'i1', archivo_nombre: 'Cashflow.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null, filas: 1, importado_at: '2026-12-02T08:00:00.000Z', vigente: true }],
    cuentas: [{ codigo: 'PIO', farmacia: 'PIO' }, { codigo: 'RITA', farmacia: 'RITA' }],
    saldos: [banco('2026-11-01', 40000), banco('2026-11-11', 50000)],
    importes: [fila('2026-11-01', 'RS Proveedores', 'FEDERACIÓ', 100)],
    otras_cuentas: [],
  } as unknown as Parameters<typeof diagnosticoCashflow>[0];
  const venc = (id: string, o: Partial<VencimientoCashflow>): VencimientoCashflow => ({
    vencimiento_id: id, factura_id: `f-${id}`, numero_factura: id, proveedor_comercial: 'FEDEFARMA', proveedor_nombre: 'FEDEFARMA',
    fecha_vencimiento: '2026-12-15', importe: 42.35, estado_pago: 'PENDIENTE', fecha_pago: null, cargo_negativo: false,
    tipo_documento: 'FACTURA', tipo_documento_documental: 'FACTURA', sentido: 'CARGO', ...o,
  });
  const vs = [
    venc('s1', { estado_conciliacion_cf: ESTADO_NO_REQUIERE_CONCILIACION }), // futuro, servicio
    venc('s2', { estado_conciliacion_cf: ESTADO_NO_REQUIERE_CONCILIACION, fecha_vencimiento: '2026-11-05' }), // decena real: no es futuro
    venc('m1', { estado_conciliacion_cf: 'PENDIENTE_CONCILIAR', importe: 1200 }), // mercancía
  ];

  test('vencimientos_no_requiere_conciliacion = 1 (solo futuros), entero ≥ 0 que admite la barrera', () => {
    const d = diagnosticoVencimientosCashflow(calcularCashflow({ ...DATOS, hoy: '2026-12-08', config: CONFIG_CASHFLOW, vencimientos: vs }), vs);
    assert.equal(d.vencimientos_no_requiere_conciliacion, 1);
    assert.equal(validarDiagnostico(diagnosticoCashflow(DATOS, '2026-12-08', vs)).vencimientos_no_requiere_conciliacion, 1);
  });
});
