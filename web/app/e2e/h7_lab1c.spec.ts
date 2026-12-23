// H7-LAB-1c: el CIF que guarda la web, normalizado (sin ES ni signos) y con el formato del CHECK de la migración 54.
// Solo FIXTURES (almacén en memoria). En «Añadir apunte» → concepto nuevo: debajo del CIF, «Se guardará como …» antes
// de guardar; un CIF que no cumple el formato no se envía (mensaje claro en el campo).
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { MENSAJE_CIF_NO_VALIDO } from '../server/cashflow/cif_fila.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');

async function conceptoNuevo(page: Page, nombre: string) {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  await page.locator('[data-ap-seccion]').scrollIntoViewIfNeeded();
  await page.locator('[data-ap-anadir]').click();
  const f = page.locator('[data-ap-form="nuevo"]');
  await expect(f).toBeVisible();
  await f.locator('[data-ap-campo="cuenta"]').selectOption('PIO');
  await f.locator('[data-ap-campo="categoria"]').selectOption('RS Gastos generales');
  await f.locator('[data-ap-campo="concepto"]').selectOption('__nuevo__');
  await f.locator('[data-ap-campo="concepto_nuevo"]').fill(nombre);
  return f;
}

// «Apuntes manuales» plegada por defecto (H7-REAL-12): se abre como si ya se hubiera desplegado antes.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('cf.cashflow.apuntes_abierta.v1', '1'));
});

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('«Se guardará como …» con ES y signos; nada si ya está normalizado; se guarda', async ({ page }) => {
    const f = await conceptoNuevo(page, 'Laboratorio CIF ES (e2e)');
    const cif = f.locator('[data-ap-campo="proveedor_cif"]');
    const aviso = f.locator('[data-ap-cif-normalizado]');
    await cif.fill('es a-50004324');
    await expect(aviso).toHaveText('Se guardará como A50004324');
    await cif.fill('A50004324');
    await expect(aviso).toHaveCount(0);
    await cif.fill('ES B-12.345.674');
    await expect(aviso).toHaveText('Se guardará como B12345674');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_lab1c_cif_normalizado.png') });
    await f.locator('[data-ap-campo="importe"]').fill('45');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-02-19');
    await f.locator('[data-ap-guardar]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte manual guardado.');
  });

  test('CIF sin el formato de la 54: no se envía; mensaje claro en el campo y sin «Se guardará como»', async ({ page }) => {
    const f = await conceptoNuevo(page, 'Laboratorio CIF malo (e2e)');
    await f.locator('[data-ap-campo="proveedor_cif"]').fill('Z99999999');
    await expect(f.locator('[data-ap-cif-normalizado]')).toHaveCount(0);
    await f.locator('[data-ap-campo="importe"]').fill('45');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-02-19');
    let enviado = false;
    page.on('request', (r) => { if (r.method() === 'POST' && r.url().includes('/api/cashflow/apuntes')) enviado = true; });
    await f.locator('[data-ap-guardar]').click();
    await expect(f.locator('[data-ap-error-campo="proveedor_cif"]')).toHaveText(MENSAJE_CIF_NO_VALIDO);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_lab1c_cif_no_valido.png') });
    expect(enviado).toBe(false);
  });

  test('CIF con el formato de la 54 pero el dígito de control mal (B12345678): no se envía; mismo mensaje', async ({ page }) => {
    const f = await conceptoNuevo(page, 'Laboratorio CIF control (e2e)');
    await f.locator('[data-ap-campo="proveedor_cif"]').fill('es b-12345678');
    await expect(f.locator('[data-ap-cif-normalizado]')).toHaveCount(0);
    await f.locator('[data-ap-campo="importe"]').fill('45');
    await f.locator('[data-ap-campo="fecha"]').fill('2027-02-19');
    let enviado = false;
    page.on('request', (r) => { if (r.method() === 'POST' && r.url().includes('/api/cashflow/apuntes')) enviado = true; });
    await f.locator('[data-ap-guardar]').click();
    await expect(f.locator('[data-ap-error-campo="proveedor_cif"]')).toHaveText(MENSAJE_CIF_NO_VALIDO);
    expect(enviado).toBe(false);
  });
});
