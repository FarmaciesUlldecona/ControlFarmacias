// H7-REAL-11 (prueba REAL de Marc, 27/11/2026): horizonte completo en Decenas (y Mes) con ◀ Anterior / Hoy / Siguiente ▶,
// apuntes en una decena lejana y en una celda de Mes, posibles conceptos terminados en un bloque plegado («Sigue
// activo»), indicador en tabla, concepto dado de baja (INTELIA), filas vacías ocultas, cuenta en el consolidado,
// equivalencias de «misma cuenta», popup de «posible duplicado o diferencia» y ninguna celda que desborde. Solo FIXTURES;
// las equivalencias, con la respuesta de FIXTURES modificada en el navegador (nunca datos reales).
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const celda = (page: Page, clave: string) => page.locator(`[data-cf-celda="${clave}"]`);
async function abrir(page: Page, cuenta?: 'PIO' | 'RITA', escala?: 'mes') {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  if (escala) await page.locator('[data-cf-escala="mes"]').click();
  if (cuenta) {
    await page.locator(`[data-cf-cuenta="${cuenta}"]`).click();
    // H7-VENC-3: esperar a que se pinte la tabla de la cuenta (con carga, más de 5 s).
    await expect(page.locator(`[data-cf-tabla="${cuenta}"]`)).toBeVisible({ timeout: 15000 });
  }
}
async function desplegarTodo(page: Page) {
  const plegadas = page.locator('[data-cf-plegar][aria-expanded="false"]');
  for (let n = await plegadas.count(); n > 0; n = await plegadas.count()) await plegadas.first().click();
}
async function desplegar(page: Page, categoria: string) {
  const b = page.locator(`[data-cf-plegar="${categoria}"]`);
  if ((await b.getAttribute('aria-expanded')) === 'false') await b.click();
}
async function pulsar(page: Page, clave: string) {
  const b = celda(page, clave).locator('button');
  await b.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
  await b.click();
  await expect(page.locator('[data-cf-desglose]')).toBeVisible();
}
/** Primera columna visible a la derecha de la primera columna fija (H7-NAV-1: por su clave; antes hay 12 meses pasados). */
const primeraVisible = (page: Page) => page.locator('.cf-tabla-marco').evaluate((el) => {
  const izq = el.getBoundingClientRect().left + (el.querySelector('thead .cf-esquina')?.getBoundingClientRect().width ?? 0);
  return [...el.querySelectorAll('thead th[data-cf-columna]')].find((th) => th.getBoundingClientRect().left >= izq - 2)?.getAttribute('data-cf-columna') ?? null;
});
/** Anular un apunte suelto de la sección por su nota (deja el almacén como estaba). */
async function anularSuelto(page: Page, nota: string) {
  const fila = page.locator('[data-ap-seccion] [data-ap-suelto]', { hasText: nota });
  await fila.locator('[data-ap-anular]').click();
  await fila.locator('[data-ap-motivo]').fill('Fin de la prueba');
  await fila.locator('[data-ap-confirmar-anular]').click();
  await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte anulado.');
}

// H7-REAL-12: «Apuntes manuales» está plegada por defecto (h7_real12.spec.ts); aquí, desplegada (preferencia guardada).
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('cf.cashflow.apuntes_abierta.v1', '1'));
});

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('Decenas: todo el horizonte (hasta 01–10/11/2027); al abrir, hoy tras las 3 anteriores; ◀ Anterior / Hoy / Siguiente ▶ de 3 en 3; apunte en una decena lejana', async ({ page }) => {
    await abrir(page, 'PIO');
    const cols = page.locator('[data-cf-columna]');
    await expect(cols.last()).toHaveAttribute('data-cf-columna', '2027-11-01');
    expect(await primeraVisible(page)).toBe('2026-10-11'); // 11–20/10, 21–31/10, 1–10/11 y hoy (11–20/11)
    await page.locator('[data-cf-navegar="siguiente"]').click();
    expect(await primeraVisible(page)).toBe('2026-11-11');
    await page.locator('[data-cf-navegar="siguiente"]').click();
    expect(await primeraVisible(page)).toBe('2026-12-11');
    await page.locator('[data-cf-navegar="anterior"]').click();
    expect(await primeraVisible(page)).toBe('2026-11-11');
    await page.locator('[data-cf-navegar="hoy"]').click();
    expect(await primeraVisible(page)).toBe('2026-10-11');
    // Hasta el final: la última decena del horizonte se puede ver.
    for (let i = 0; i < 14; i++) await page.locator('[data-cf-navegar="siguiente"]').click();
    await expect(cols.last()).toBeInViewport();
    await page.evaluate(() => document.fonts.ready);
    await page.locator('section[aria-labelledby="t-cf-tabla"]').screenshot({ path: join(CAPTURAS, 'pc1440_decenas_horizonte_final.png') });
    // Apunte en una decena lejana (11–20/06/2027).
    await desplegar(page, 'RS Gastos generales');
    const clave = 'RS Gastos generales|Alquiler local|2027-06-11';
    await expect(celda(page, clave)).toHaveAttribute('data-cf-tipo', 'vacia');
    await pulsar(page, clave);
    const f = page.locator('[data-ap-panel] [data-ap-form="celda"]');
    await expect(f.locator('[data-ap-campo="fecha"]')).toHaveAttribute('min', '2027-06-11');
    await expect(f.locator('[data-ap-campo="fecha"]')).toHaveAttribute('max', '2027-06-20');
    await f.locator('[data-ap-campo="importe"]').fill('320');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-06-15');
    await f.locator('[data-ap-campo="nota"]').fill('Toldo nuevo (e2e-11)');
    await f.locator('[data-ap-guardar]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte manual guardado.');
    await expect(celda(page, clave).locator('.cf-num')).toHaveText('−320');
    await expect(celda(page, clave).locator('[data-cf-marca-apunte]')).toBeVisible();
    await anularSuelto(page, 'Toldo nuevo (e2e-11)');
  });

  test('Mes: la celda futura permite anotar un apunte con fecha dentro del mes', async ({ page }) => {
    await abrir(page, 'PIO', 'mes');
    await expect(page.locator('[data-cf-columna]').last()).toHaveAttribute('data-cf-columna', '2027-11');
    await desplegar(page, 'RS Gastos generales');
    const clave = 'RS Gastos generales|Alquiler local|2027-08';
    await pulsar(page, clave);
    const f = page.locator('[data-ap-panel] [data-ap-form="celda"]');
    await expect(f.locator('[data-ap-fijo]')).toContainText('el mes ago 2027');
    await expect(f.locator('[data-ap-campo="fecha"]')).toHaveAttribute('min', '2027-08-01');
    await expect(f.locator('[data-ap-campo="fecha"]')).toHaveAttribute('max', '2027-08-31');
    await f.locator('[data-ap-campo="importe"]').fill('90');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-08-20');
    await f.locator('[data-ap-campo="nota"]').fill('Revisión del rótulo (e2e-11)');
    await f.locator('[data-ap-guardar]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte manual guardado.');
    await expect(celda(page, clave).locator('[data-cf-marca-apunte]')).toHaveAttribute('title', /Revisión del rótulo \(e2e-11\) · Marc · 20\/08\/2027/);
    await anularSuelto(page, 'Revisión del rótulo (e2e-11)');
  });

  test('posibles conceptos terminados: en «Avisos de saldo», plegado, uno por cuenta y concepto (INTELIA, dado de baja, no); «Sigue activo» abre el recurrente con sus datos', async ({ page }) => {
    await abrir(page);
    // Arriba solo el gris de la importación.
    await expect(page.locator('[data-cf-aviso="gris"][data-codigo="CONCEPTO_TERMINADO"]')).toHaveCount(0);
    const b = page.locator('#cf-avisos [data-cf-terminados]');
    await expect(b.locator('summary')).toHaveText('Posibles conceptos terminados (1)');
    await expect(b).not.toHaveAttribute('open', '');
    await expect(b.locator('[data-cf-terminado]')).toBeHidden();
    await b.locator('summary').click();
    const li = b.locator('[data-cf-terminado]');
    await expect(li).toHaveCount(1);
    await expect(li).toHaveAttribute('data-cf-terminado', 'PIO|Mantenimiento antiguo');
    await expect(li).toContainText('PIO');
    await expect(li).toContainText('RS Gastos generales');
    await expect(li).toContainText('Mantenimiento antiguo');
    await expect(li).toContainText('último movimiento 20/07/2026');
    await expect(b).not.toContainText('INTELIA');
    await b.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#cf-avisos').screenshot({ path: join(CAPTURAS, 'pc1440_conceptos_terminados.png') });
    await li.locator('[data-cf-sigue-activo]').click();
    const dlg = page.locator('[data-cf-desglose="recurrente"]');
    await expect(dlg).toBeVisible();
    const f = dlg.locator('[data-ap-form="nuevo"]');
    await expect(f.locator('[data-ap-tipo="RECURRENTE"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(f.locator('[data-ap-campo="cuenta"]')).toHaveValue('PIO');
    await expect(f.locator('[data-ap-campo="categoria"]')).toHaveValue('RS Gastos generales');
    await expect(f.locator('[data-ap-campo="concepto"]')).toHaveValue('Mantenimiento antiguo');
    await expect(f.locator('[data-ap-campo="importe"]')).toHaveValue('300');
    await f.locator('[data-ap-campo="importe"]').fill('310'); // editable
    await expect(f.locator('[data-ap-campo="importe"]')).toHaveValue('310');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_sigue_activo_recurrente.png') });
    await page.keyboard.press('Escape');
  });

  test('concepto dado de baja (INTELIA desde 01/12/2026): sin previsión (su Excel de enero no cuenta), «(baja)» y popup; un apunte manual sí cuenta', async ({ page }) => {
    await abrir(page, 'PIO');
    await desplegar(page, 'RS Gastos generales');
    const fila = page.locator('[data-cf-tabla="PIO"] [data-cf-concepto="INTELIA (Mantenimiento informático)"]');
    await expect(fila).toBeVisible();
    await expect(fila.locator('[data-cf-baja-etiqueta]')).toHaveText('(baja)');
    const clave = 'RS Gastos generales|INTELIA (Mantenimiento informático)|2027-01-01';
    await expect(celda(page, clave)).toHaveAttribute('data-cf-tipo', 'vacia');
    await pulsar(page, clave);
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-baja]')).toContainText('Dado de baja desde 01/12/2026');
    await expect(d.locator('[data-cf-baja]')).toContainText('decisión de Pío, 27/11/2026');
    await expect(d.locator('[data-cf-baja-excel]')).toHaveText('−250,00 €');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_concepto_baja.png') });
    const f = page.locator('[data-ap-panel] [data-ap-form="celda"]');
    await f.locator('[data-ap-campo="importe"]').fill('120');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-01-05');
    await f.locator('[data-ap-campo="nota"]').fill('Última cuota INTELIA (e2e-11)');
    await f.locator('[data-ap-guardar]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte manual guardado.');
    await expect(celda(page, clave)).toHaveAttribute('data-cf-fuente', 'manual');
    await expect(celda(page, clave).locator('.cf-num')).toHaveText('−120');
    await anularSuelto(page, 'Última cuota INTELIA (e2e-11)');
  });

  test('filas: sin cifras a la vista, ocultas; en el consolidado, cada concepto con su cuenta (dos filas si está en las dos)', async ({ page }) => {
    await abrir(page, 'PIO');
    await desplegar(page, 'RS Gastos generales');
    // H7-NAV-1 (Pío, 19/12/2026): la visibilidad mira todas las columnas, también los 12 meses pasados: «Mantenimiento
    // antiguo» (real hasta 07/2026) se muestra.
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-concepto="Mantenimiento antiguo"]')).toHaveCount(1);
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-concepto="Reparación cámara frigorífica"]')).toBeVisible(); // marzo de 2027
    // Sin ninguna cifra en las columnas (RITA «Cobros app mòbil»: un cobro de 10/2025, antes de los 12 meses): oculta. Su
    // previsión reconstruida de 10/2026 (año anterior) no cuenta para mostrarla.
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await expect(page.locator('[data-cf-tabla="RITA"]')).toBeVisible({ timeout: 15000 });
    await desplegar(page, 'RE Bizum (cobro)');
    await expect(page.locator('[data-cf-tabla="RITA"] [data-cf-concepto="Cobros app mòbil"]')).toHaveCount(0);
    await page.locator('[data-cf-cuenta="CONSOLIDADO"]').click();
    const t = page.locator('[data-cf-tabla="CONSOLIDADO"]');
    await desplegar(page, 'RS Gastos generales');
    const alquiler = t.locator('[data-cf-concepto="Alquiler local"]');
    await expect(alquiler).toHaveCount(2);
    await expect(alquiler.locator('[data-cf-cuenta-etiqueta]')).toHaveText([' · PIO', ' · RITA']);
    await expect(celda(page, 'RS Gastos generales|Alquiler local · PIO|2026-12-01').locator('.cf-num')).toHaveText('−2.500');
    await expect(celda(page, 'RS Gastos generales|Alquiler local · RITA|2026-12-01').locator('.cf-num')).toHaveText('−1.500');
    await expect(celda(page, 'RS Gastos generales|*|2026-12-01')).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await t.locator('[data-cf-categoria="RS Gastos generales"]').scrollIntoViewIfNeeded();
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_consolidado_por_cuenta.png') });
  });

  test('«posible duplicado o diferencia»: popup con factura, Excel y diferencia (H7-VENC-2: cuenta la factura); la leyenda lo explica', async ({ page }) => {
    await abrir(page, 'PIO');
    await expect(page.locator('[data-cf-leyenda-dif]')).toHaveAttribute('title', 'Factura (vencimientos del sistema) y Excel distintos: importe con 0,10 € o más de diferencia, o el Excel la anota en la decena contigua. ALLIANCE, COFARES y FEDERACIÓ: cuenta la factura (decena cerrada; en una decena parcial, «p», la mayor y sin aviso); los demás conceptos: se cuenta la mayor.');
    await desplegar(page, 'RS Pago mayorista');
    const m = celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-11').locator('[data-cf-diferencia]');
    await expect(m).toHaveAttribute('title', /^Factura ≠ Excel: factura 472,22\s€, Excel 520,00\s€ \(diferencia 47,78\s€\)\. Cuenta la factura\.$/);
    await m.hover();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_popup_posible_duplicado.png') });
  });
});

// Equivalencias de «misma cuenta» (decisión de Pío, 27/11/2026). En los fixtures no están los dos nombres: aquí se ponen
// en una decena real visible (11–20/10/2026) modificando la respuesta en el navegador, con un pago que compensa el cuadre.
test.describe('Equivalencias COBRO EFECTIU y COBRO TARJETA (1440 × 900)', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('misma cuenta: una fila «Ingresos en metálico RITA» con la suma; cuentas distintas (COBRO TARJETA en RITA, «Cobros Tarjetas RITA» en PIO): no se fusionan', async ({ page }) => {
    await page.route('**/api/cashflow', async (r) => {
      const res = await r.fetch();
      const j = (await res.json()) as { importes: Record<string, unknown>[] };
      const base = (cuenta: string) => j.importes.find((f) => f.cuenta === cuenta && f.decena_inicio === '2026-10-11') as Record<string, unknown>;
      const mas = (cuenta: string, id: string, categoria: string, concepto: string, importe: number) => ({ ...base(cuenta), id, categoria, concepto, importe });
      j.importes.push(
        mas('RITA', 'e2e-11-1', 'RE Cobro efectivo', 'Ingresos en metálico RITA', 30), mas('RITA', 'e2e-11-2', 'RS Gastos generales', 'Compensación de la prueba', 30),
        mas('RITA', 'e2e-11-3', 'RE Cobro TPV', 'COBRO TARJETA', 40), mas('RITA', 'e2e-11-4', 'RS Gastos generales', 'Compensación de la prueba', 40),
        mas('PIO', 'e2e-11-5', 'RE Cobro TPV', 'Cobros Tarjetas RITA', 15), mas('PIO', 'e2e-11-6', 'RS Gastos generales', 'Compensación de la prueba', 15),
      );
      await r.fulfill({ response: res, json: j });
    });
    await abrir(page, 'RITA');
    const t = page.locator('[data-cf-tabla="RITA"]');
    await desplegar(page, 'RE Cobro efectivo');
    await expect(t.locator('[data-cf-concepto="Ingresos en metálico RITA"]')).toHaveCount(1);
    await expect(t.locator('[data-cf-concepto="COBRO EFECTIU"]')).toHaveCount(0);
    await expect(celda(page, 'RE Cobro efectivo|Ingresos en metálico RITA|2026-10-11').locator('.cf-num')).toHaveText(/^1\.2\d\d$/);
    await pulsar(page, 'RE Cobro efectivo|Ingresos en metálico RITA|2026-10-11');
    await expect(page.locator('[data-cf-desglose] [data-cf-incluye]')).toContainText('COBRO EFECTIU');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_equivalencia_misma_cuenta.png') });
    await page.keyboard.press('Escape');
    await desplegar(page, 'RE Cobro TPV');
    await expect(t.locator('[data-cf-concepto="COBRO TARJETA"]')).toHaveCount(1);
    await expect(t.locator('[data-cf-concepto="Cobros Tarjetas RITA"]')).toHaveCount(0);
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await desplegar(page, 'RE Cobro TPV');
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-concepto="Cobros Tarjetas RITA"]')).toHaveCount(1);
  });
});

for (const ancho of [1440, 1000]) {
  test.describe(`Indicador y celdas a ${ancho} px`, () => {
    test.use({ viewport: { width: ancho, height: 900 } });

    test(`indicador en tabla (Consolidado y Operativo × Real y Previsto) sin saltos de línea; ninguna celda desborda (Decenas y Mes); marcas sin tapar la cifra`, async ({ page }) => {
      test.slow(); // H7-VENC-3: recorre 2 escalas × 3 vistas con todo desplegado; con carga pasaba de 30 s.
      await abrir(page);
      const ind = page.locator('[data-cf-indicador]');
      await expect(ind.locator('tbody tr')).toHaveCount(2);
      await expect(ind.locator('tbody th')).toHaveText(['Consolidado', 'Operativo (solo farmacia)']);
      for (const fila of ['consolidado', 'operativo']) {
        const cajas = await ind.locator(`[data-cf-indicador-fila="${fila}"] > *`).evaluateAll((els) => els.map((e) => { const b = e.getBoundingClientRect(); return { y: b.y, h: b.height }; }));
        // Una sola línea por celda y todas a la misma altura.
        expect(new Set(cajas.map((c) => Math.round(c.y))).size).toBe(1);
        for (const c of cajas) expect(c.h).toBeLessThan(40);
      }
      await ind.scrollIntoViewIfNeeded();
      await page.evaluate(() => document.fonts.ready);
      await ind.screenshot({ path: join(CAPTURAS, `pc${ancho}_indicador_tabla.png`) });
      for (const escala of ['decenas', 'mes'] as const) {
        await page.locator(`[data-cf-escala="${escala}"]`).click();
        for (const vista of ['PIO', 'RITA', 'CONSOLIDADO'] as const) {
          await page.locator(`[data-cf-cuenta="${vista}"]`).click();
          // H7-VENC-3: con carga, la tabla de la cuenta tarda más de 5 s en pintarse (todas las categorías desplegadas).
          await expect(page.locator(`[data-cf-tabla="${vista}"]`)).toBeVisible({ timeout: 15000 });
          await desplegarTodo(page);
          const malos = await page.locator(`[data-cf-tabla="${vista}"]`).evaluate((tabla) => {
            const out: string[] = [];
            for (const td of tabla.querySelectorAll('td.cf-c')) {
              const b = td.getBoundingClientRect();
              for (const el of td.querySelectorAll('*')) {
                const e = el.getBoundingClientRect();
                if (e.width === 0 && e.height === 0) continue;
                if (e.left < b.left - 1 || e.right > b.right + 1) out.push(`${td.getAttribute('data-cf-celda') ?? 'total'}: ${el.className}`);
              }
              // Marcas y cifra nunca se solapan.
              const num = td.querySelector('.cf-num')?.getBoundingClientRect();
              for (const m of td.querySelectorAll('[data-cf-marcas] > span')) {
                const r = m.getBoundingClientRect();
                if (num && r.left < num.right && r.right > num.left && r.top < num.bottom && r.bottom > num.top) out.push(`${td.getAttribute('data-cf-celda')}: marca sobre la cifra`);
              }
            }
            return out;
          });
          expect(malos, `${escala} ${vista}`).toEqual([]);
        }
      }
      // Celda con dos fuentes estimadas (media de PIO y año anterior… en el consolidado): una sola marca y la cifra entera.
      await page.locator('[data-cf-escala="decenas"]').click();
      await page.locator('[data-cf-cuenta="CONSOLIDADO"]').click();
      await expect(page.locator('[data-cf-tabla="CONSOLIDADO"]')).toBeVisible();
      const soe = celda(page, 'RE Cobro SOE|*|2026-12-21');
      await expect(soe.locator('[data-cf-marcas] > span')).toHaveCount(1);
      await soe.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
      await page.evaluate(() => document.fonts.ready);
      await page.locator('.cf-tabla-marco').screenshot({ path: join(CAPTURAS, `pc${ancho}_celda_dos_fuentes.png`) });
    });
  });
}

test.describe('Móvil 390', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  test('indicador en bloque, sin desbordar la página; botones de la tabla', async ({ page }) => {
    await abrir(page);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    const ind = page.locator('[data-cf-indicador]');
    const b = await ind.boundingBox();
    expect(b && b.x >= 0 && b.x + b.width <= 390).toBe(true);
    await expect(page.locator('[data-cf-navegar]')).toHaveCount(3);
    await ind.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await ind.screenshot({ path: join(CAPTURAS, 'movil390_indicador_tabla.png') });
  });
});
