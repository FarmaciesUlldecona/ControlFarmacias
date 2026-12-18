// H7-LAB-1b (revisión del 17/12/2026): huecos del diagnóstico de vencimientos. Solo FIXTURES: la respuesta de
// /api/cashflow con la variante cashflow/h7_lab1b.json añadida en el navegador (nunca datos reales): un vencimiento con
// CIF sin fila, un abono pendiente de aplicar (HEFAME, GANA_MAYOR) y un ambiguo («LOGISTA PHARMA» con dos filas).
// Bloque gris «Facturas sin fila del cashflow» con el total en euros y la nota de que NO suman. 2.ª parte: avisos de
// cabecera (uno por caso, con importe; pulsar lleva a su bloque) y bloque propio «Vencimientos ambiguos».
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { calcularCashflow, type CashflowDTO, type ImporteCashflow, type VencimientoCashflow } from '../server/cashflow/cashflow.ts';
import {
  MOTIVO_AMBIGUO, MOTIVO_SIN_FILA, NOTA_AMBIGUOS, NOTA_SIN_FILA, TEXTO_ABONOS_PENDIENTES, TEXTO_AMBIGUOS, TEXTO_SIN_FILA, totalVencimientos,
} from '../server/cashflow/cif_fila.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const VARIANTE = JSON.parse(readFileSync(join(import.meta.dirname, '..', '..', 'fixtures', 'cashflow', 'h7_lab1b.json'), 'utf8')) as
  { importes: ImporteCashflow[]; vencimientos: VencimientoCashflow[] };
const [SIN_FILA, ABONO, AMBIGUO] = VARIANTE.vencimientos.map((v) => v.vencimiento_id);

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}

/** Añade la variante a la respuesta de FIXTURES y devuelve lo que el motor deja fuera (para las cifras esperadas). */
async function conVariante(page: Page): Promise<{ esperado: () => ReturnType<typeof calcularCashflow>['fuera'] }> {
  let fuera: ReturnType<typeof calcularCashflow>['fuera'] | null = null;
  await page.route('**/api/cashflow', async (route) => {
    const r = await route.fetch();
    const dto = await r.json() as CashflowDTO;
    if (dto.cif_fila?.disponible !== true) throw new Error('FIXTURES sin tabla de prueba');
    dto.importes = [...dto.importes, ...VARIANTE.importes];
    dto.vencimientos = [...dto.vencimientos, ...VARIANTE.vencimientos];
    fuera = calcularCashflow(dto).fuera;
    await route.fulfill({ response: r, json: dto });
  });
  return { esperado: () => { if (fuera === null) throw new Error('sin respuesta'); return fuera; } };
}

async function abrirPio(page: Page) {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  await page.locator('[data-cf-cuenta="PIO"]').click();
  await expect(page.locator('[data-cf-tabla="PIO"]')).toBeVisible({ timeout: 15000 });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('bloque gris «Facturas sin fila del cashflow»: número y total en euros en el título; la nota dice que NO suman; cada vencimiento con su importe', async ({ page }) => {
    const v = await conVariante(page);
    await abrirPio(page);
    const fuera = v.esperado();
    const t = totalVencimientos(fuera.venc_sin_fila);
    expect(t.neto).not.toBeNull();
    const sinFila = page.locator('[data-cf-sin-fila]');
    await expect(sinFila).toHaveAttribute('data-cf-sin-fila', String(fuera.venc_sin_fila.length));
    const titulo = sinFila.locator('summary');
    await expect(titulo).toContainText(TEXTO_SIN_FILA);
    await expect(titulo.locator('.insignia')).toHaveText(String(fuera.venc_sin_fila.length));
    const total = titulo.locator('[data-cf-total-eur]');
    await expect(total).toHaveAttribute('data-cf-total-eur', String(t.neto));
    await expect(total).toContainText((t.neto as number).toFixed(2).replace('.', ','));
    await expect(total).toHaveAttribute('data-cf-total-desconocidos', String(t.desconocidos));
    await titulo.click();
    await expect(sinFila).toContainText(NOTA_SIN_FILA);
    await expect(sinFila).toContainText('NO suman en la previsión');
    const item = sinFila.locator(`[data-cf-venc="${SIN_FILA}"]`);
    await expect(item).toBeVisible();
    await expect(item).toContainText('LABORATORIO FICTICIO SIN FILA');
    await expect(item.locator('.cf-num')).toContainText('212,40');
    await expect(sinFila.locator('[data-cf-venc]')).toHaveCount(fuera.venc_sin_fila.length);
    // El abono pendiente, en su bloque, con su total (−35,40: resta).
    const abonos = page.locator('[data-cf-abonos-pendientes]');
    await expect(abonos.locator('summary')).toContainText(TEXTO_ABONOS_PENDIENTES);
    await expect(abonos.locator('summary [data-cf-total-eur]')).toHaveAttribute('data-cf-total-eur', '-35.4');
    await abonos.locator('summary').click();
    await expect(abonos.locator(`[data-cf-venc="${ABONO}"]`)).toBeVisible();
    await expect(sinFila).toHaveClass(/\bcf-gris\b/);
    await sinFila.evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await capturar(page, 'pc1440_lab1b_bloque_sin_fila.png');
  });

  test('bloque «Vencimientos ambiguos»: número y total en el título; uno por uno con número, proveedor, vencimiento, importe y motivo; ya no en «Fuera de la previsión»', async ({ page }) => {
    const v = await conVariante(page);
    await abrirPio(page);
    expect(v.esperado().venc_ambiguos.map((x) => x.vencimiento_id)).toEqual([AMBIGUO]);
    const bloque = page.locator('details[data-cf-ambiguos]');
    await expect(bloque).toHaveAttribute('data-cf-ambiguos', '1');
    await expect(bloque).toHaveClass(/\bcf-gris\b/);
    const titulo = bloque.locator('summary');
    await expect(titulo).toContainText(TEXTO_AMBIGUOS);
    await expect(titulo.locator('.insignia')).toHaveText('1');
    await expect(titulo.locator('[data-cf-total-eur]')).toHaveAttribute('data-cf-total-eur', '88.15');
    await expect(titulo.locator('[data-cf-total-eur]')).toHaveText('88,15 €');
    await titulo.click();
    await expect(bloque).toContainText(NOTA_AMBIGUOS);
    const item = bloque.locator(`[data-cf-venc="${AMBIGUO}"]`);
    await expect(item).toBeVisible();
    await expect(item).toContainText('CF-103');
    await expect(item).toContainText('LOGISTA PHARMA');
    await expect(item).toContainText('vto. 15/12/2026');
    await expect(item.locator('.cf-num')).toContainText('88,15');
    await expect(item.locator('[data-cf-motivo]')).toHaveText(`Motivo: ${MOTIVO_AMBIGUO}`);
    // «Fuera de la previsión» ya no los lista; singular y plural en sus líneas.
    const fuera = page.locator('[data-cf-fuera]');
    await fuera.locator('summary').click();
    await expect(fuera.locator('[data-cf-fuera-item="ambiguos"]')).toHaveCount(0);
    await expect(fuera.locator(`[data-cf-venc="${AMBIGUO}"]`)).toHaveCount(0);
    await expect(fuera.locator('[data-cf-fuera-item="no-suman"]')).toContainText(/^1 vencimiento con concepto que no suma \(/);
    await expect(fuera.locator('[data-cf-fuera-item="sin-concepto"]')).toContainText(/^\d+ vencimientos de PIO sin concepto/);
    await bloque.evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await capturar(page, 'pc1440_lab1b_bloque_ambiguos.png');
  });

  test('avisos de cabecera: uno por caso con número e importe; pulsar abre su bloque y lleva a él', async ({ page }) => {
    const v = await conVariante(page);
    await abrirPio(page);
    const fuera = v.esperado();
    const sf = page.locator('[data-cf-aviso-exclusion="sin-fila"]');
    const am = page.locator('[data-cf-aviso-exclusion="ambiguos"]');
    const neto = (totalVencimientos(fuera.venc_sin_fila).neto as number).toFixed(2).replace('.', ',');
    await expect(sf).toContainText(`${fuera.venc_sin_fila.length} vencimientos (${neto} €) no suman: ${MOTIVO_SIN_FILA}`);
    await expect(am).toContainText(`1 vencimiento (88,15 €) no suma: ${MOTIVO_AMBIGUO}`);
    await expect(page.locator('[data-cf-aviso-exclusion]')).toHaveCount(2);
    await sf.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_lab1b_avisos_cabecera.png');
    // Pulsar: el bloque se abre y queda a la vista.
    await expect(page.locator('details[data-cf-ambiguos]')).not.toHaveAttribute('open', '');
    await am.click();
    await expect(page.locator('details[data-cf-ambiguos]')).toHaveAttribute('open', '');
    await expect(page.locator(`details[data-cf-ambiguos] [data-cf-venc="${AMBIGUO}"]`)).toBeInViewport();
    await sf.click();
    await expect(page.locator('details[data-cf-sin-fila]')).toHaveAttribute('open', '');
    await expect(page.locator(`details[data-cf-sin-fila] [data-cf-venc="${SIN_FILA}"]`)).toBeInViewport();
  });

  test('sin vencimientos de esos casos: ningún aviso de cabecera (N = 0)', async ({ page }) => {
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      dto.cif_fila = { disponible: false, motivo: 'TABLA_AUSENTE' };
      await route.fulfill({ response: r, json: dto });
    });
    await abrirPio(page);
    // Tabla no disponible y juego base: ni sin fila ni ambiguos.
    await expect(page.locator('[data-cf-aviso="gris"][data-codigo="CIF_FILA_NO_DISPONIBLE"]')).toHaveCount(1);
    await expect(page.locator('[data-cf-aviso-exclusion]')).toHaveCount(0);
    await expect(page.locator('details[data-cf-sin-fila], details[data-cf-ambiguos]')).toHaveCount(0);
  });
});
