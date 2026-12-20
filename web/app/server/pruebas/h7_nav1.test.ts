// H7-NAV-1 (Pío, 18/12/2026): Cashflow, meses y decenas pasados (solo lectura). Columnas hasta 12 meses atrás y previsión
// RECONSTRUIDA de una columna pasada (decisión de Pío, 18/12): sin Excel previsto (no disponible); apuntes, vencimientos y
// media o año anterior con lo real anterior a la columna. El cálculo principal no cambia.
import { describe, test } from 'node:test';
import assert from 'node:assert/strict';
import {
  CONFIG_CASHFLOW, VISTAS_CUENTA, calcularCashflow, celdaColumna, columnasVista, finDecena, moverDecena, porCategoria, sumarMeses, totalCategoria,
  type Columna, type Linea, type ResultadoCashflow,
} from '../cashflow/cashflow.ts';
import {
  MESES_ATRAS_NAVEGACION, columnaPasada, columnasConPasado, cortesPasados, crearPrevisionPasada, datosCorte, previsionCorte, primeraDecenaNavegable, recortar,
} from '../cashflow/pasado.ts';
import { leerSemillaCashflow } from '../cashflow/rutas.ts';

const entrada = () => ({ ...leerSemillaCashflow(), vencimientos: [], config: CONFIG_CASHFLOW });
const primeraConDatos = (r: ResultadoCashflow) => Object.keys(r.vistas.CONSOLIDADO.decenas).sort()[0] ?? null;

describe('H7-NAV-1: columnas pasadas', () => {
  test('hasta 12 meses atrás (desde la 1.ª decena de ese mes), sin las anteriores a los datos; las de siempre, igual', () => {
    const e = entrada();
    const r = calcularCashflow(e);
    assert.equal(MESES_ATRAS_NAVEGACION, 12);
    assert.equal(primeraDecenaNavegable('2026-11-16'), '2025-11-01');
    const base = columnasVista(e.hoy, 'decenas', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real);
    const d = columnasConPasado(base, e.hoy, primeraConDatos(r));
    assert.equal(d[0].clave, '2025-11-01');
    assert.deepEqual(d.slice(d.length - base.length), base);
    assert.equal(d.length - base.length, 34); // 2025-11-01 … 2026-10-01
    assert.ok(d.every((c, i) => i === 0 || c.clave > d[i - 1].clave));
    const bm = columnasVista(e.hoy, 'mes', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real);
    const m = columnasConPasado(bm, e.hoy, primeraConDatos(r));
    assert.deepEqual(m.slice(0, 2).map((c) => [c.clave, c.desde, c.hasta, c.decenas.join(',')]),
      [['2025-11', '2025-11-01', '2025-11-30', '2025-11-01,2025-11-11,2025-11-21'], ['2025-12', '2025-12-01', '2025-12-31', '2025-12-01,2025-12-11,2025-12-21']]);
    assert.equal(m.length - bm.length, 9); // 2025-11 … 2026-07
    // Datos que empiezan después: no hay columnas vacías antes.
    assert.equal(columnasConPasado(base, e.hoy, '2026-06-11')[0].clave, '2026-06-11');
  });
});

describe('H7-NAV-1: previsión reconstruida', () => {
  test('datosCorte: sin filas del Excel ni saldos de banco desde el corte; no toca la entrada', () => {
    const e = entrada();
    const antes = JSON.stringify(e);
    const x = datosCorte(e, '2026-10-11');
    assert.equal(JSON.stringify(e), antes);
    assert.ok(x.importes.length > 0 && x.importes.every((f) => f.decena_inicio < '2026-10-11'));
    assert.ok(x.saldos.filter((s) => s.decena_inicio >= '2026-10-11').every((s) => s.saldo_bancos === null && s.saldo_formulas === null));
    assert.deepEqual(x.saldos.filter((s) => s.decena_inicio < '2026-10-11'), e.saldos.filter((s) => s.decena_inicio < '2026-10-11'));
  });

  test('columna pasada: lo real (REAL) y, al lado, la previsión (sin Excel) con otra cifra; futura: null', () => {
    const e = entrada();
    const r = calcularCashflow(e);
    const prev = crearPrevisionPasada(e, r);
    const col: Columna = { clave: '2026-10-11', escala: 'decenas', desde: '2026-10-11', hasta: '2026-10-20', decenas: ['2026-10-11'], actual: false };
    assert.ok(columnaPasada(r, 'PIO', col));
    const p = prev('PIO', col);
    assert.ok(p);
    assert.equal(calcularCashflow(datosCorte(e, '2026-10-11')).vistas.PIO.ultima_real, '2026-10-01');
    assert.equal(prev.cacheada('RITA', col), p, 'mismo corte para todas las vistas');
    const otra: Columna = { ...col, clave: '2026-09-11', desde: '2026-09-11', hasta: '2026-09-20', decenas: ['2026-09-11'] };
    assert.equal(prev.cacheada('PIO', otra), undefined, 'pasada, aún sin calcular');
    assert.equal(prev('PIO', col), p, 'un cálculo por corte');
    const v = r.vistas.PIO;
    const pv = p.vistas.PIO;
    assert.ok(pv);
    const pares = v.lineas.map((l) => {
      const pl = pv.lineas.find((x) => x.clave === l.clave);
      return { l, real: celdaColumna(l, col, v), previsto: pl ? celdaColumna(pl, col, pv) : null };
    }).filter((x) => x.real !== null && x.previsto !== null);
    assert.ok(pares.length > 5);
    for (const x of pares) {
      assert.deepEqual(x.real!.fuentes, ['REAL']);
      assert.ok(!x.previsto!.fuentes.includes('REAL') && !x.previsto!.fuentes.includes('EXCEL'), `${x.l.concepto}: ${x.previsto!.fuentes.join(',')}`);
    }
    // Fixture: real y previsión distintos en esa decena (la media no da lo real).
    const distintos = pares.filter((x) => x.real!.importe !== x.previsto!.importe);
    assert.ok(distintos.length > 0);
    console.log(`H7-NAV-1: PIO 11–20 oct 2026, real ≠ previsto: ${distintos.map((x) => `${x.l.concepto} ${x.real!.importe} / ${x.previsto!.importe} (${x.previsto!.fuentes.join('+')})`).join('; ')}`);
    // Columna futura o actual: sin previsión pasada.
    const futura = columnasVista(e.hoy, 'decenas', CONFIG_CASHFLOW, v.ultima_real).find((c) => c.actual)!;
    assert.equal(prev('PIO', futura), null);
    assert.equal(prev.cacheada('PIO', futura), null);
  });

  test('recortada (la que viaja desde el hilo aparte): mismas celdas y totales que el resultado entero, en decenas y en mes', () => {
    const e = entrada();
    const r = calcularCashflow(e);
    const pc = primeraConDatos(r);
    const cd = columnasConPasado(columnasVista(e.hoy, 'decenas', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real), e.hoy, pc);
    const cm = columnasConPasado(columnasVista(e.hoy, 'mes', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real), e.hoy, pc);
    const cortes = cortesPasados(r, cd);
    assert.equal(cortes.length, 34 + 3); // las 34 añadidas y las 3 pasadas de siempre
    assert.deepEqual(cortes, [...cortes].sort().reverse(), 'de la más reciente a la más antigua');
    assert.ok(cortesPasados(r, cm).every((c) => cortes.includes(c)), 'los del mes son decenas iniciales');
    let celdas = 0;
    for (const corte of cortes) {
      const entero = calcularCashflow(datosCorte(e, corte));
      const rec = recortar(entero, corte);
      assert.deepEqual(rec, previsionCorte(e, corte));
      for (const col of [...cd, ...cm].filter((c) => c.decenas[0] === corte)) {
        for (const x of VISTAS_CUENTA) {
          const v = entero.vistas[x];
          const pv = rec.vistas[x];
          assert.ok(pv);
          for (const l of v.lineas) {
            const pl: Linea | undefined = pv.lineas.find((y) => y.clave === l.clave && y.cuenta === l.cuenta);
            const a = celdaColumna(l, col, v);
            assert.deepEqual(pl ? celdaColumna(pl, col, pv) : null, a, `${corte} ${col.clave} ${x} ${l.clave}`);
            if (a !== null) celdas += 1;
          }
          for (const g of porCategoria(v.lineas)) {
            const pg: ReturnType<typeof porCategoria>[number] | undefined = porCategoria(pv.lineas).find((y) => y.categoria === g.categoria && y.clase === g.clase);
            assert.deepEqual(pg ? totalCategoria(pg.lineas, col, pv) : null, totalCategoria(g.lineas, col, v), `${corte} ${col.clave} ${x} ${g.categoria}`);
          }
        }
      }
    }
    assert.ok(celdas > 1000, `celdas comparadas ${celdas}`);
  });

  test('el cálculo principal no cambia (mismo resultado antes y después de reconstruir todas las columnas pasadas)', () => {
    const e = entrada();
    const r = calcularCashflow(e);
    const antes = JSON.stringify(r);
    const prev = crearPrevisionPasada(e, r);
    const cols = columnasConPasado(columnasVista(e.hoy, 'decenas', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real), e.hoy, primeraConDatos(r));
    const t0 = performance.now();
    const n = cols.filter((c) => prev('CONSOLIDADO', c) !== null).length;
    const ms = performance.now() - t0;
    assert.ok(n >= 30, `columnas pasadas ${n}`);
    assert.equal(JSON.stringify(r), antes);
    assert.equal(JSON.stringify(calcularCashflow(entrada())), antes);
    console.log(`H7-NAV-1: ${n} columnas pasadas reconstruidas en ${Math.round(ms)} ms`);
  });
});

describe('H7-NAV-1 (rendimiento, 20/12): mismas cifras, menos tiempo', () => {
  // El cálculo anterior (un Date por llamada), como referencia.
  const sumarMesesAntes = (ym: string, n: number) => { const [a, m] = ym.split('-').map(Number); return new Date(Date.UTC(a, m - 1 + n, 1)).toISOString().slice(0, 7); };
  const finDeMesAntes = (ym: string) => { const [a, m] = ym.split('-').map(Number); return new Date(Date.UTC(a, m, 0)).toISOString().slice(0, 10); };

  test('sumarMeses y fin de mes (finDecena de la 3.ª decena): idénticos al cálculo con Date, 1990–2100 y ±40 meses', () => {
    let n = 0;
    for (let a = 1990; a <= 2100; a++) {
      for (let m = 1; m <= 12; m++) {
        const ym = `${a}-${String(m).padStart(2, '0')}`;
        assert.equal(finDecena(`${ym}-21`), finDeMesAntes(ym), ym);
        for (let k = -40; k <= 40; k++) { assert.equal(sumarMeses(ym, k), sumarMesesAntes(ym, k), `${ym} ${k}`); n += 1; }
      }
    }
    assert.ok(n > 100000);
    for (const [ym, k] of [['1000-01', -1], ['9999-12', 1], ['2026-13', 0], ['2026-00', 1], ['0050-06', 2]] as const) assert.equal(sumarMeses(ym, k), sumarMesesAntes(ym, k), `${ym} ${k}`);
    assert.equal(moverDecena('2024-02-21', 1), '2024-03-01');
    assert.equal(finDecena('2024-02-21'), '2024-02-29');
    assert.equal(finDecena('2100-02-21'), '2100-02-28');
  });

  test('tamaño REAL (FIXTURES × 4 conceptos): previsión de un corte y cálculo principal (tiempos en la consola)', () => {
    const s = entrada();
    const importes = Array.from({ length: 4 }, (_, i) => s.importes.map((f) => ({ ...f, id: `${f.id}-${i}`, concepto: i === 0 ? f.concepto : `${f.concepto ?? 'x'} ${i}` }))).flat();
    const e = { ...s, importes };
    const r = calcularCashflow(e);
    const t0 = performance.now();
    calcularCashflow(e);
    const t1 = performance.now();
    const cortes = cortesPasados(r, columnasConPasado(columnasVista(e.hoy, 'decenas', CONFIG_CASHFLOW, r.vistas.CONSOLIDADO.ultima_real), e.hoy, primeraConDatos(r)));
    for (const c of cortes.slice(0, 3)) assert.ok(previsionCorte(e, c).vistas.PIO);
    const t2 = performance.now();
    console.log(`H7-NAV-1 tamaño REAL (${importes.length} filas): principal ${Math.round(t1 - t0)} ms; un paso (3 cortes) ${Math.round(t2 - t1)} ms`);
  });
});
