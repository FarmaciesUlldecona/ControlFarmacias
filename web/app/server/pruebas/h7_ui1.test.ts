// H7-UI-1 (Pío, 18/12/2026): avisos de saldo plegados. Resumen por tipo (tramos y peor/mayor importe con su decena) y
// plegado recordado en el navegador, que falla a plegado. Solo presentación: las cifras son las del motor.
import { afterEach, describe, test } from 'node:test';
import assert from 'node:assert/strict';
import type { AvisoCashflow } from '../cashflow/cashflow.ts';
import { CLAVE_PLEGADO, guardarPlegado, leerPlegado, resumenAvisosSaldo } from '../../src/avisos_saldo.ts';

function aviso(tipo: AvisoCashflow['tipo'], decenas: { decena: string; importe: number }[]): AvisoCashflow {
  return {
    tipo, codigo: tipo === 'rojo' ? 'CONSOLIDADO_NEGATIVO' : tipo === 'naranja' ? 'CUENTA_CUBIERTA' : 'IMPORTACION_ANTIGUA', texto: '',
    decena: decenas[0]?.decena ?? null, hasta: decenas[decenas.length - 1]?.decena ?? null, cuenta: null, cubre: null,
    importe: decenas.length ? Math.max(...decenas.map((d) => d.importe)) : null, devolucion: null, decenas, incompleto: false,
  };
}

describe('H7-UI-1 resumen de avisos de saldo', () => {
  const avisos = [
    aviso('naranja', [{ decena: '2027-08-01', importe: 22312.51 }, { decena: '2027-08-11', importe: 100 }]),
    aviso('rojo', [{ decena: '2027-09-01', importe: 1000 }]),
    aviso('naranja', [{ decena: '2027-10-01', importe: 5000 }]),
    aviso('rojo', [{ decena: '2027-11-11', importe: 20000 }, { decena: '2027-11-21', importe: 75664.6 }]),
    aviso('rojo', [{ decena: '2027-12-01', importe: 75664.6 }]),
    aviso('gris', []),
  ];

  test('rojo: número de tramos y peor importe con su decena (empate: la más temprana)', () => {
    assert.deepEqual(resumenAvisosSaldo(avisos, 'rojo'), { tramos: 3, importe: 75664.6, decena: '2027-11-21' });
  });

  test('naranja: número de tramos y mayor importe con su decena', () => {
    assert.deepEqual(resumenAvisosSaldo(avisos, 'naranja'), { tramos: 2, importe: 22312.51, decena: '2027-08-01' });
  });

  test('sin avisos de un tipo: null (no sale la línea)', () => {
    assert.equal(resumenAvisosSaldo(avisos.filter((a) => a.tipo !== 'rojo'), 'rojo'), null);
    assert.equal(resumenAvisosSaldo([], 'naranja'), null);
  });

  test('sin detalle por decena: el importe del episodio en su primera decena; importe ausente sigue null', () => {
    const a = { ...aviso('rojo', []), decena: '2027-01-11', importe: 300 };
    assert.deepEqual(resumenAvisosSaldo([a], 'rojo'), { tramos: 1, importe: 300, decena: '2027-01-11' });
    const b = { ...aviso('rojo', []), decena: '2027-01-11', importe: null };
    assert.deepEqual(resumenAvisosSaldo([b], 'rojo'), { tramos: 1, importe: null, decena: null });
  });
});

describe('H7-UI-1 plegado recordado', () => {
  const g = globalThis as { localStorage?: unknown };
  const previo = g.localStorage;
  afterEach(() => { g.localStorage = previo; });

  test('sin localStorage: plegado', () => {
    g.localStorage = undefined;
    assert.deepEqual(leerPlegado(), { rojo: false, naranja: false });
    assert.doesNotThrow(() => guardarPlegado({ rojo: true, naranja: false }));
  });

  test('localStorage que lanza o con basura: plegado, sin romper', () => {
    g.localStorage = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    assert.deepEqual(leerPlegado(), { rojo: false, naranja: false });
    assert.doesNotThrow(() => guardarPlegado({ rojo: true, naranja: true }));
    g.localStorage = { getItem: () => '{no json', setItem: () => undefined };
    assert.deepEqual(leerPlegado(), { rojo: false, naranja: false });
    g.localStorage = { getItem: () => '{"rojo":"si","naranja":1}', setItem: () => undefined };
    assert.deepEqual(leerPlegado(), { rojo: false, naranja: false });
  });

  test('guarda y lee por tipo', () => {
    const m = new Map<string, string>();
    g.localStorage = { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => { m.set(k, v); } };
    guardarPlegado({ rojo: true, naranja: false });
    assert.equal(m.get(CLAVE_PLEGADO), '{"rojo":true,"naranja":false}');
    assert.deepEqual(leerPlegado(), { rojo: true, naranja: false });
  });
});
