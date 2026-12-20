// H7-LAB-2 (antes de la migración 52): estado PENDIENTE_REGLA_CONCILIACION, etiqueta «Sin regla de conciliación» (gris).
// Laboratorios sin regla de conciliación todavía: fuera de los pendientes, de la bandeja, de sus tramos, de «Necesita tu
// atención» (solo conciliación) y del denominador de las coberturas, igual que NO_REQUIERE_CONCILIACION; visibles en
// Facturas, Vencimientos y Pagos, con su opción en los filtros. Cuando haya regla pasarán a PENDIENTE_CONCILIAR.
// Variante dto/h7_lab2.json (juego base + F12); el juego base no cambia.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  ESTADOS_CONCILIACION, ESTADO_PENDIENTE_REGLA_CONCILIACION, construirAtencion, fueraDeConciliacion, noRequiereConciliacion, sinReglaConciliacion,
  type ConciliacionBandejaDTO, type FacturaBandeja, type FacturaDetalleDTO, type FacturasDTO, type InicioDTO, type VencimientosDTO,
} from '../contrato.ts';
import { OPCIONES_CONCILIACION, etiquetaConciliacion } from '../detalle.ts';
import {
  ENLACE_SIN_REGLA_CONCILIACION, bandejaAlbaranes, cabeceraAlbaranes, coberturaProveedores, excluidasConciliacion, marcaAlbaranes, notaBandejaSinRegla, resumenDoble,
} from '../conciliacion.ts';
import { cumpleEstadoFactura, PESTANAS_VENCIMIENTOS } from '../pagos/lista.ts';
import { DIR_DTO } from '../adaptador_fixtures.ts';
import { CONFIG_CASHFLOW, calcularCashflow, type VencimientoCashflow } from '../cashflow/cashflow.ts';
import { diagnosticoCashflow, diagnosticoVencimientosCashflow } from '../cashflow/lectura_real.ts';
import { leerSemillaCashflow, vencimientosCashflow } from '../cashflow/rutas.ts';
import { CIF_FILA_FIXTURES } from '../cashflow/cif_fila.ts';
import { construirPantalla, crearAlmacenPagos } from '../pagos/pagos.ts';
import { leerSemillaPagos } from '../pagos/rutas.ts';

const dto = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const F12 = 'f0000000-0000-4000-8000-000000000012';
const SR = 'PENDIENTE_REGLA_CONCILIACION';

describe('H7-LAB-2: regla y etiqueta', () => {
  test('sin regla = estado PENDIENTE_REGLA_CONCILIACION; si además no requiere conciliación, manda M48 (no cuenta dos veces)', () => {
    assert.equal(ESTADO_PENDIENTE_REGLA_CONCILIACION, SR);
    assert.equal(sinReglaConciliacion({ estado_conciliacion_cf: SR, requiere_conciliacion_albaranes: true }), true);
    assert.equal(sinReglaConciliacion({ estado_conciliacion_cf: SR }), true);
    assert.equal(sinReglaConciliacion({ estado_conciliacion_cf: SR, requiere_conciliacion_albaranes: false }), false);
    assert.equal(sinReglaConciliacion({ estado_conciliacion_cf: 'PENDIENTE_CONCILIAR' }), false);
    assert.equal(noRequiereConciliacion({ estado_conciliacion_cf: SR, requiere_conciliacion_albaranes: true }), false);
    for (const [f, fuera] of [
      [{ estado_conciliacion_cf: SR, requiere_conciliacion_albaranes: true }, true],
      [{ estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION' }, true],
      [{ estado_conciliacion_cf: 'PENDIENTE_CONCILIAR', requiere_conciliacion_albaranes: false }, true],
      [{ estado_conciliacion_cf: 'PENDIENTE_CONCILIAR', requiere_conciliacion_albaranes: true }, false],
      [{ estado_conciliacion_cf: 'CONCILIADA', requiere_conciliacion_albaranes: null }, false],
      [{ estado_conciliacion_cf: 'REVISION_CONCILIACION' }, false],
    ] as const) assert.equal(fueraDeConciliacion(f), fuera, JSON.stringify(f));
  });

  test('estado en la lista cerrada; etiqueta «Sin regla de conciliación» gris; opción de los filtros de Facturas y Vencimientos', () => {
    assert.ok((ESTADOS_CONCILIACION as readonly string[]).includes(SR));
    assert.deepEqual(etiquetaConciliacion(SR), { texto: 'Sin regla de conciliación', color: 'gris' });
    assert.ok(OPCIONES_CONCILIACION.includes(SR));
    // La marca de albaranes (si llegara a pintarse) usa la etiqueta, no el literal.
    assert.deepEqual((({ clave, texto, color }) => ({ clave, texto, color }))(marcaAlbaranes({ estado_conciliacion_cf: SR, conciliacion: null })),
      { clave: 'OTRO', texto: 'Sin regla de conciliación', color: 'gris' });
  });

  test('nota de la cabecera de la bandeja con enlace al filtro de Facturas; total de excluidas', () => {
    assert.equal(notaBandejaSinRegla(1), '1 factura sin regla de conciliación y no está en la bandeja');
    assert.equal(notaBandejaSinRegla(3), '3 facturas sin regla de conciliación y no están en la bandeja');
    assert.equal(notaBandejaSinRegla(0), null);
    assert.equal(decodeURIComponent(ENLACE_SIN_REGLA_CONCILIACION), '/facturas?estado=conc:PENDIENTE_REGLA_CONCILIACION');
    assert.equal(excluidasConciliacion({ NO_APLICA: 1, SIN_REGLA: 2 }), 3);
    assert.equal(excluidasConciliacion({ NO_APLICA: 1 }), 1);
  });

  test('Vencimientos (Pagos): fuera de la pestaña «Pendientes de conciliar»; el filtro «Estado de la factura» la deja sola', () => {
    const f = { estado_normalizacion: 'NORMALIZADA', estado_conciliacion_cf: SR, estado_revision: 'NO_REQUERIDA' };
    assert.equal(PESTANAS_VENCIMIENTOS.find((p) => p.clave === 'pendientes')?.cumple(f), false);
    assert.equal(PESTANAS_VENCIMIENTOS.find((p) => p.clave === 'todas')?.cumple(f), true);
    assert.equal(cumpleEstadoFactura(f, `conc:${SR}`), true);
    assert.equal(cumpleEstadoFactura({ ...f, estado_conciliacion_cf: 'PENDIENTE_CONCILIAR' }, `conc:${SR}`), false);
  });
});

describe('H7-LAB-2: variante dto/h7_lab2.json (F12, LABORATORIO DEMO, 1.234,56 €)', () => {
  const base = { inicio: dto<InicioDTO>('inicio.json'), bandeja: dto<ConciliacionBandejaDTO>('conciliacion_bandeja.json'), facturas: dto<FacturasDTO>('facturas.json') };
  const v = dto<{ inicio: InicioDTO; facturas: FacturasDTO; conciliacion: ConciliacionBandejaDTO; vencimientos: VencimientosDTO; detalles: Record<string, FacturaDetalleDTO> }>('h7_lab2.json');

  test('el juego base no la tiene y sus recuentos SIN_REGLA son 0', () => {
    assert.equal(base.facturas.facturas.some((f) => f.factura_id === F12), false);
    assert.equal(base.inicio.conciliacion.SIN_REGLA, 0);
    assert.equal(base.bandeja.resumen.SIN_REGLA, 0);
  });

  test('visible en Facturas, en su detalle y en Vencimientos (un vencimiento FACTURA futuro, CARGO)', () => {
    const f = v.facturas.facturas.find((x) => x.factura_id === F12);
    assert.ok(f);
    assert.equal(f.estado_conciliacion_cf, SR);
    assert.equal(f.requiere_conciliacion_albaranes, true);
    assert.equal(v.detalles[F12].factura.estado_conciliacion_cf, SR);
    const vs = v.vencimientos.vencimientos.filter((x) => x.factura_id === F12);
    assert.equal(vs.length, 1);
    assert.equal(vs[0].sentido, 'CARGO');
    assert.equal(vs[0].importe, 1234.56);
  });

  test('fuera de la bandeja, de los pendientes y de «Necesita tu atención»; recuento aparte (SIN_REGLA), NO_APLICA sin cambios', () => {
    assert.equal(v.conciliacion.facturas.some((f) => f.factura_id === F12), false);
    assert.equal(v.inicio.atencion.grupos.some((g) => g.casos.some((c) => c.factura_id === F12)), false);
    assert.equal(v.inicio.conciliacion.SIN_REGLA, 1);
    assert.equal(v.conciliacion.resumen.SIN_REGLA, 1);
    assert.equal(v.inicio.conciliacion.NO_APLICA, base.inicio.conciliacion.NO_APLICA);
    assert.equal(v.inicio.conciliacion.PENDIENTE_CONCILIAR, base.inicio.conciliacion.PENDIENTE_CONCILIAR);
    assert.deepEqual(cabeceraAlbaranes(v.conciliacion), cabeceraAlbaranes(base.bandeja));
    assert.deepEqual(bandejaAlbaranes(v.conciliacion.facturas), bandejaAlbaranes(base.bandeja.facturas));
  });

  test('cobertura de Inicio sin F12 en el denominador; la nota de excluidas la cuenta', () => {
    assert.equal(v.inicio.cobertura.importe_facturado_conocido, base.inicio.cobertura.importe_facturado_conocido);
    assert.equal(v.inicio.cobertura.importe_conciliado_conocido, base.inicio.cobertura.importe_conciliado_conocido);
    assert.equal(v.inicio.cobertura.facturas_sin_importe, base.inicio.cobertura.facturas_sin_importe);
    assert.equal(v.inicio.cobertura.facturas_sin_conciliacion, base.inicio.cobertura.facturas_sin_conciliacion + 1);
    assert.equal(excluidasConciliacion(v.conciliacion.resumen), excluidasConciliacion(base.bandeja.resumen) + 1);
  });

  test('defensivo: si llegara a la lista de la bandeja, no cuenta en bandeja, tramos, cabecera ni cobertura por proveedor; tampoco da casos de conciliación', () => {
    const plantilla = base.bandeja.facturas.find((f) => f.estado_conciliacion_cf === 'PENDIENTE_CONCILIAR' && f.importe_total !== null) as FacturaBandeja;
    const iny: FacturaBandeja = { ...plantilla, factura_id: F12, importe_total: 1234.56, conciliacion: null, lineas: [], proveedor_grupo: 'sin_identificar',
      estado_conciliacion_cf: SR, requiere_conciliacion_albaranes: true };
    const con = [...base.bandeja.facturas, iny];
    assert.deepEqual(bandejaAlbaranes(con), bandejaAlbaranes(base.bandeja.facturas));
    assert.deepEqual(resumenDoble(con), resumenDoble(base.bandeja.facturas));
    assert.deepEqual(cabeceraAlbaranes({ facturas: con }), cabeceraAlbaranes(base.bandeja));
    assert.deepEqual(coberturaProveedores(con, base.bandeja.sin_factura), coberturaProveedores(base.bandeja.facturas, base.bandeja.sin_factura));
    const f = v.facturas.facturas.find((x) => x.factura_id === F12) as NonNullable<FacturasDTO['facturas'][number]>;
    const conRes = { ...f, conciliacion: { ...(base.bandeja.facturas.find((x) => x.conciliacion)?.conciliacion as NonNullable<FacturaBandeja['conciliacion']>), resultado: 'DIFERENCIA', diferencia: 3 } };
    assert.equal(construirAtencion([conRes], [], [], [], []).length, 0);
  });
});

describe('H7-LAB-2: Cashflow no mira el estado de conciliación (los vencimientos sin regla cuentan como los de cualquier factura)', () => {
  // FIXTURES completos, como /api/cashflow: semilla + vencimientos de PIO (pantalla H6) + los ficticios solo de Cashflow
  // + la asignación CIF → fila de prueba.
  const semilla = leerSemillaCashflow();
  const pantalla = construirPantalla(dto<VencimientosDTO>('vencimientos.json'), crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: semilla.hoy, modo: 'FIXTURES' });
  const vs = vencimientosCashflow(pantalla, semilla);
  const datos = { ...semilla, cif_fila: { disponible: true as const, filas: [...CIF_FILA_FIXTURES] } };
  const conEstado = (e: string) => vs.map((v) => ({ ...v, estado_conciliacion_cf: e }));
  const calc = (x: VencimientoCashflow[]) => calcularCashflow({ ...datos, config: CONFIG_CASHFLOW, vencimientos: x });

  test('todos los vencimientos en PENDIENTE_REGLA_CONCILIACION: mismo resultado del motor (previsión, deuda, avisos) y mismo diagnóstico de check:real que en PENDIENTE_CONCILIAR', () => {
    const pend = conEstado('PENDIENTE_CONCILIAR');
    const sr = conEstado(SR);
    const a = calc(pend);
    const b = calc(sr);
    // El motor no lee el estado de conciliación: quitando ese campo de los vencimientos que devuelve, todo es igual.
    const sinEstado = (r: unknown) => JSON.parse(JSON.stringify(r, (k, x) => (k === 'estado_conciliacion_cf' ? undefined : x)));
    assert.deepEqual(sinEstado(b), sinEstado(a));
    const da = diagnosticoVencimientosCashflow(a, pend);
    const db = diagnosticoVencimientosCashflow(b, sr);
    assert.deepEqual(db, da);
    assert.deepEqual(diagnosticoCashflow(datos, semilla.hoy, sr), diagnosticoCashflow(datos, semilla.hoy, pend));
    // Y de verdad suman: hay vencimientos futuros incluidos en la previsión; ninguno «no localizado».
    assert.ok((db.vencimientos_futuros_incluidos as number) > 0, JSON.stringify(db));
    assert.equal(db.vencimientos_futuros_no_localizados, 0);
    assert.equal(db.vencimientos_no_requiere_conciliacion, 0);
  });

  test('un solo vencimiento incluido que pasa a sin regla sigue incluido, en la misma celda y con el mismo importe', () => {
    const r = calc(vs);
    const celda = r.vistas.PIO.lineas.flatMap((l) => Object.entries(l.celdas).map(([d, c]) => ({ l, d, c })))
      .find((x) => !x.c.real && (x.c.vencimientos?.incluidos.length ?? 0) > 0 && x.c.fuente === 'VENCIMIENTOS');
    assert.ok(celda, 'hay una celda futura que suma vencimientos');
    const id = (celda.c.vencimientos as NonNullable<typeof celda.c.vencimientos>).incluidos[0].vencimiento_id;
    const r2 = calc(vs.map((v) => (v.vencimiento_id === id ? { ...v, estado_conciliacion_cf: SR } : v)));
    const c2 = r2.vistas.PIO.lineas.find((l) => l.categoria === celda.l.categoria && l.concepto === celda.l.concepto)?.celdas[celda.d];
    assert.equal(c2?.importe, celda.c.importe);
    assert.ok(c2?.vencimientos?.incluidos.some((v) => v.vencimiento_id === id));
    assert.deepEqual(r2.vistas.PIO.decenas, r.vistas.PIO.decenas);
  });
});
