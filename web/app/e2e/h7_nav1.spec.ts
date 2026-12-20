// H7-NAV-1 (Pío, 18/12/2026): Cashflow, meses y decenas pasados (solo lectura). Con «◀ Anterior», hasta 12 meses atrás;
// en una columna pasada, lo real y, debajo, la previsión reconstruida (decisión de Pío, 18/12: sin Excel previsto, que no
// está disponible; apuntes, vencimientos y media o año anterior) con su marca y la diferencia. Solo FIXTURES.
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { TEXTO_EXCEL_NO_DISPONIBLE } from '../server/cashflow/pasado.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const celda = (page: Page, clave: string) => page.locator(`[data-cf-celda="${clave}"]`);
/** Primera columna visible a la derecha de la primera columna fija. */
const primeraVisible = (page: Page) => page.locator('.cf-tabla-marco').evaluate((el) => {
  const izq = el.getBoundingClientRect().left + (el.querySelector('thead .cf-esquina')?.getBoundingClientRect().width ?? 0);
  return [...el.querySelectorAll('thead th[data-cf-columna]')].find((th) => th.getBoundingClientRect().left >= izq - 2)?.getAttribute('data-cf-columna') ?? null;
});

async function abrir(page: Page, escala?: 'mes') {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  if (escala) await page.locator('[data-cf-escala="mes"]').click();
  await page.locator('[data-cf-cuenta="PIO"]').click();
  await expect(page.locator('[data-cf-tabla="PIO"]')).toBeVisible({ timeout: 15000 });
  // La previsión de las columnas pasadas se calcula poco a poco: esperar a que esté toda.
  await expect(page.locator('[data-cf-pasado-listo]')).toHaveAttribute('data-cf-pasado-listo', 'si', { timeout: 30000 });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('decenas: ir atrás hasta 12 meses, real y previsión con diferencia, solo lectura, volver a Hoy', async ({ page }) => {
    await abrir(page);
    const cols = page.locator('[data-cf-columna]');
    await expect(cols.first()).toHaveAttribute('data-cf-columna', '2025-11-01');
    expect(await primeraVisible(page)).toBe('2026-10-11');
    // ◀ Anterior: de 3 en 3 hacia atrás, hasta la primera (01–10/11/2025); ahí se queda.
    await page.locator('[data-cf-navegar="anterior"]').click();
    expect(await primeraVisible(page)).toBe('2026-09-11');
    for (let i = 0; i < 14; i++) await page.locator('[data-cf-navegar="anterior"]').click();
    expect(await primeraVisible(page)).toBe('2025-11-01');
    await expect(page.locator('[data-cf-columna="2025-11-01"]')).toHaveAttribute('data-cf-tipo', 'real');

    // Volver a octubre de 2026 y abrir la categoría de cobros con TPV.
    await page.locator('[data-cf-navegar="hoy"]').click();
    expect(await primeraVisible(page)).toBe('2026-10-11');
    await page.locator('[data-cf-plegar="RE Cobro TPV"]').click();
    // 11–20/10/2026: real 9.900; previsión reconstruida 10.000 por media («m»); diferencia −100 (real − previsto).
    const tpv = celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-10-11');
    await expect(tpv.locator('.cf-linea1 .cf-num')).toHaveText('9.900');
    await expect(tpv.locator('[data-cf-prevision]')).toHaveAttribute('data-cf-prevision', '10000');
    await expect(tpv.locator('[data-cf-prevision] .cf-prev-cifra')).toHaveText('m10.000');
    await expect(tpv.locator('[data-cf-prevision-marca]')).toHaveText('m');
    await expect(tpv.locator('[data-cf-prevision-dif]')).toHaveText('dif. −100');
    await expect(tpv.locator('[data-cf-prevision-dif]')).toHaveClass(/distinta/);
    // También en el total de la categoría; en las columnas futuras, nada de previsión pasada.
    await expect(celda(page, 'RE Cobro TPV|*|2026-10-11').locator('[data-cf-prevision]')).toHaveCount(1);
    await expect(celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-11-21').locator('[data-cf-prevision]')).toHaveCount(0);
    // Nada se sale de su celda (columna de 96 px).
    expect(await page.locator('.cf-prev').evaluateAll((els) => els.filter((e) => e.scrollWidth > e.clientWidth + 1).length)).toBe(0);
    // Solo lectura: ninguna celda vacía para anotar un apunte en una columna pasada.
    await expect(page.locator('[data-cf-tipo="vacia"][data-cf-celda$="|2026-10-11"]')).toHaveCount(0);
    await page.locator('.cf-tabla-marco').evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await page.evaluate(() => document.fonts.ready);
    await page.locator('section[aria-labelledby="t-cf-tabla"]').screenshot({ path: join(CAPTURAS, 'pc1440_nav_decenas_pasadas.png') });

    // Al pulsar la cifra: el desglose de siempre (real) y la previsión reconstruida, sin apunte ni edición.
    await tpv.locator('button').click();
    const d = page.locator('[data-cf-desglose]');
    await expect(d).toBeVisible();
    await expect(d.locator('[data-cf-desglose-fuente="REAL"]').first()).toBeVisible();
    const p = d.locator('[data-cf-desglose-prevision="si"]');
    await expect(p).toBeVisible();
    await expect(p.locator('[data-cf-excel-no-disponible]')).toHaveText(`${TEXTO_EXCEL_NO_DISPONIBLE}.`);
    await expect(p.locator('[data-cf-desglose-prevision-dif]')).toHaveText('Real 9.900,00 € · previsto 10.000,00 € · diferencia (real − previsto) −100,00 €.');
    await expect(p.locator('[data-cf-desglose-fuente="MEDIA"]')).toBeVisible();
    await expect(d.locator('[data-ap-panel]')).toHaveCount(0);
    await expect(d.locator('input, select, textarea')).toHaveCount(0);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_nav_desglose_pasado.png') });
    await page.keyboard.press('Escape');
    await expect(d).toHaveCount(0);

    // Una columna futura sigue con su apunte manual (no cambia).
    await celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-01').locator('button').click();
    await expect(page.locator('[data-cf-desglose] [data-ap-panel]')).toBeVisible();
    await expect(page.locator('[data-cf-desglose] [data-cf-desglose-prevision]')).toHaveCount(0);
    await page.keyboard.press('Escape');
  });

  test('mes: hasta 11/2025; mes pasado con real y previsión; Hoy vuelve a 08/2026', async ({ page }) => {
    await abrir(page, 'mes');
    await expect(page.locator('[data-cf-columna]').first()).toHaveAttribute('data-cf-columna', '2025-11');
    expect(await primeraVisible(page)).toBe('2026-08');
    for (let i = 0; i < 4; i++) await page.locator('[data-cf-navegar="anterior"]').click();
    expect(await primeraVisible(page)).toBe('2025-11');
    await page.locator('[data-cf-plegar="RE Cobro TPV"]').click();
    const c = celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-06');
    await c.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await expect(c.locator('[data-cf-prevision]')).toHaveCount(1);
    await expect(c.locator('[data-cf-prevision-dif]')).toHaveText(/^dif\. (−?[\d.]+|0)$/);
    await page.evaluate(() => document.fonts.ready);
    await page.locator('section[aria-labelledby="t-cf-tabla"]').screenshot({ path: join(CAPTURAS, 'pc1440_nav_mes_pasado.png') });
    await page.locator('[data-cf-navegar="hoy"]').click();
    expect(await primeraVisible(page)).toBe('2026-08');
  });
});
