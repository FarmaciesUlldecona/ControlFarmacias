// M48-WEB (migración 48): facturas que no requieren conciliación (servicios de Fedefarma). Regla única: estado
// NO_REQUIERE_CONCILIACION o requiere_conciliacion_albaranes = false. Fixture F09: FEDEFARMA, soporte Movistar
// (FD-SRV-26/0912, 42,35 €), un vencimiento FACTURA el 28/12/2026. Fuera de la bandeja de Conciliación, sus tramos y
// coberturas (nota gris «1 factura sin conciliación, excluida») y de «Necesita tu atención»; visible en Facturas, en el
// detalle (insignia gris) y en Vencimientos (pagos). Contador gris en Inicio. Solo FIXTURES; nunca datos reales.
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'm48');
const F09 = 'f0000000-0000-4000-8000-000000000009';
const V14 = '90000000-0000-4000-8000-000000000014';
const NOTA = '1 factura sin conciliación, excluida';

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre), fullPage: true });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('Inicio: contador gris «No requieren conciliación» (1) con enlace al filtro; cobertura con la nota gris; sin casos de F09 en «Necesita tu atención»', async ({ page }) => {
    await entrar(page, '/');
    await expect(page.locator('[data-contrato-ok="inicio"]')).toBeVisible();
    const c = page.locator('.contador', { has: page.locator('[data-contador="no-requieren-conciliacion"]') });
    await expect(c).toHaveClass(/c-gris/);
    await expect(c.locator('[data-contador]')).toHaveText('1');
    await expect(c).toContainText('No requieren conciliación');
    await expect(page.locator('.cobertura [data-sin-conciliacion="1"]')).toHaveText(NOTA);
    await expect(page.locator(`#atencion a[href="/facturas/${F09}"]`)).toHaveCount(0);
    await capturar(page, 'pc1440_inicio.png');
    await c.click();
    await expect(page).toHaveURL(/\/facturas\?estado=conc%3ANO_REQUIERE_CONCILIACION$/);
    await expect(page.locator('tr[data-factura]')).toHaveCount(1);
    await expect(page.locator(`tr[data-factura="${F09}"]`)).toBeVisible();
  });

  test('Facturas: F09 en «Todas» con la insignia gris; la opción del filtro «Conciliación» la deja sola', async ({ page }) => {
    await entrar(page, '/facturas');
    await expect(page.locator('[data-contrato-ok="facturas"]')).toBeVisible();
    const fila = page.locator(`tr[data-factura="${F09}"]`);
    await expect(fila).toBeVisible();
    const ins = fila.locator('[data-conciliacion="NO_REQUIERE_CONCILIACION"]');
    await expect(ins).toHaveText('No requiere conciliación');
    await expect(ins).toHaveClass(/insignia n/);
    const estado = page.locator('select[name="estado"]');
    await expect(estado.locator('optgroup[label="Conciliación"] option[value="conc:NO_REQUIERE_CONCILIACION"]')).toHaveText('No requiere conciliación');
    await estado.selectOption('conc:NO_REQUIERE_CONCILIACION');
    await expect(page.locator('tr[data-factura]')).toHaveCount(1);
    await capturar(page, 'pc1440_facturas_filtro.png');
  });

  test('Detalle de F09: insignia gris en la cabecera y en Conciliación; «no necesita conciliarse con albaranes»', async ({ page }) => {
    await entrar(page, `/facturas/${F09}`);
    await expect(page.getByRole('heading', { name: 'FD-SRV-26/0912' })).toBeVisible();
    await expect(page.locator('.cabecera-factura')).toContainText('No requiere conciliación');
    await expect(page.locator('[data-no-requiere-conciliacion]')).toHaveText('No requiere conciliación');
    await expect(page.locator('[data-texto-conciliacion]')).toHaveText('Esta factura no necesita conciliarse con albaranes.');
    // Corrección: «Reintentar conciliación» desactivado con «No requiere conciliación» (el circuito lo rechaza desde la 48).
    const reintentar = page.locator('.cf-botones button', { hasText: 'Reintentar conciliación' });
    await expect(reintentar).toBeDisabled();
    await expect(reintentar).toHaveAttribute('data-reintentar-conciliacion', 'no-requiere');
    await expect(reintentar).toHaveAttribute('title', 'No requiere conciliación');
    await expect(reintentar).toHaveAccessibleName('Reintentar conciliación: no requiere conciliación');
    // Los demás botones, sin cambios.
    for (const b of ['Validar factura', 'Deshacer validación', 'Reprocesar factura']) {
      await expect(page.locator('.cf-botones button', { hasText: b })).toHaveAttribute('title', 'Disponible en fase 2');
    }
    await capturar(page, 'pc1440_detalle_f09.png');
  });

  test('Detalle de una factura que sí requiere conciliación (F03): «Reintentar conciliación» sigue como en fase 2', async ({ page }) => {
    await entrar(page, '/facturas/f0000000-0000-4000-8000-000000000003');
    const reintentar = page.locator('.cf-botones button', { hasText: 'Reintentar conciliación' });
    await expect(reintentar).toBeDisabled();
    await expect(reintentar).toHaveAttribute('data-reintentar-conciliacion', 'fase2');
    await expect(reintentar).toHaveAttribute('title', 'Disponible en fase 2');
  });

  test('Conciliación: F09 fuera de la doble comprobación, de la bandeja y de la cobertura por proveedor; nota gris en tramos y coberturas', async ({ page }) => {
    await entrar(page, '/conciliacion');
    await expect(page.locator('[data-contrato-ok="conciliacionBandeja"]')).toBeVisible();
    await expect(page.locator(`[data-factura="${F09}"]`)).toHaveCount(0);
    await expect(page.locator('[data-sin-importe-doble] [data-sin-conciliacion="1"]')).toHaveText(NOTA);
    await page.locator('[data-pestana="albaranes"]').click();
    await expect(page.locator('[data-cifra="cobertura"] [data-sin-conciliacion="1"]')).toHaveText(NOTA);
    await expect(page.locator('section[aria-labelledby="t-cob-prov"] [data-sin-conciliacion="1"]')).toHaveText(NOTA);
    await expect(page.locator(`[data-bandeja-factura="${F09}"]`)).toHaveCount(0);
    await expect(page.locator('section[aria-labelledby="t-bandeja"]')).not.toContainText('FD-SRV-26/0912');
    // Corrección: nota gris en la cabecera de la bandeja, con enlace al filtro de Facturas.
    const notaBandeja = page.locator('section[aria-labelledby="t-bandeja"] .bloque-cabecera a[data-bandeja-no-requiere="1"]');
    await expect(notaBandeja).toHaveText('1 factura no requiere conciliación y no está en la bandeja');
    await expect(notaBandeja).toHaveClass(/insignia n/);
    await expect(notaBandeja).toHaveAttribute('href', '/facturas?estado=conc%3ANO_REQUIERE_CONCILIACION');
    await capturar(page, 'pc1440_conciliacion_albaranes.png');
    await page.locator('section[aria-labelledby="t-bandeja"]').screenshot({ path: join(CAPTURAS, 'pc1440_bandeja_nota.png') });
    await notaBandeja.click();
    await expect(page).toHaveURL(/\/facturas\?estado=conc%3ANO_REQUIERE_CONCILIACION$/);
    await expect(page.locator('tr[data-factura]')).toHaveCount(1);
    await expect(page.locator(`tr[data-factura="${F09}"]`)).toBeVisible();
  });

  test('Vencimientos (pagos): V14 visible (FEDEFARMA, 42,35 €, pendiente) y con el filtro «Estado de la factura» → No requiere conciliación', async ({ page }) => {
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const fila = page.locator(`tr[data-vencimiento="${V14}"]`);
    await expect(fila).toBeVisible();
    await expect(fila).toContainText('42,35');
    await page.locator('select[name="factura"]').selectOption('conc:NO_REQUIERE_CONCILIACION');
    await expect(page.locator('tr[data-vencimiento]')).toHaveCount(1);
    await expect(fila).toBeVisible();
    await capturar(page, 'pc1440_vencimientos_filtro.png');
  });
});
