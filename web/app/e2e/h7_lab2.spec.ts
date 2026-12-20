// H7-LAB-2 (antes de la migración 52): estado PENDIENTE_REGLA_CONCILIACION, etiqueta «Sin regla de conciliación» (gris).
// Laboratorios sin regla de conciliación todavía: fuera de los pendientes, de la bandeja de Conciliación, de sus tramos y
// coberturas y de «Necesita tu atención»; visibles en Facturas (con su opción del filtro), en el detalle y en Vencimientos
// (pagos). Solo FIXTURES: variante dto/h7_lab2.json (juego base + F12, LABORATORIO DEMO, 1.234,56 €) servida en el
// navegador; nunca datos reales.
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { DIR_DTO } from '../server/adaptador_fixtures.ts';
import type { ConciliacionBandejaDTO, FacturaDetalleDTO, FacturasDTO, InicioDTO, VencimientosDTO } from '../server/contrato.ts';
import { construirPantalla, crearAlmacenPagos } from '../server/pagos/pagos.ts';
import { leerSemillaPagos } from '../server/pagos/rutas.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const F12 = 'f0000000-0000-4000-8000-000000000012';
const V17 = '90000000-0000-4000-8000-000000000017';
const ETIQUETA = 'Sin regla de conciliación';
const FILTRO = 'conc:PENDIENTE_REGLA_CONCILIACION';
const variante = JSON.parse(readFileSync(join(DIR_DTO, 'h7_lab2.json'), 'utf8')) as {
  inicio: InicioDTO; facturas: FacturasDTO; conciliacion: ConciliacionBandejaDTO; vencimientos: VencimientosDTO; detalles: Record<string, FacturaDetalleDTO>;
};

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}
/** Inicio, Facturas, detalle de F12, Conciliación y Vencimientos con la variante. */
async function conVariante(page: Page) {
  await page.route('**/api/inicio', (r) => r.fulfill({ json: variante.inicio }));
  await page.route('**/api/facturas', (r) => r.fulfill({ json: variante.facturas }));
  await page.route('**/api/facturas/*', (r) => {
    const id = new URL(r.request().url()).pathname.split('/').pop() as string;
    return variante.detalles[id] ? r.fulfill({ json: variante.detalles[id] }) : r.fallback();
  });
  await page.route('**/api/conciliacion', (r) => r.fulfill({ json: variante.conciliacion }));
  const pantalla = construirPantalla(variante.vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: '2026-11-16', modo: 'FIXTURES' });
  await page.route('**/api/pagos/vencimientos', (r) => r.fulfill({ json: pantalla }));
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('Facturas: F12 en «Todas» con la insignia gris «Sin regla de conciliación»; fuera de «Pendientes de conciliar»; la opción del filtro la deja sola', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/facturas');
    await expect(page.locator('[data-contrato-ok="facturas"]')).toBeVisible();
    const fila = page.locator(`tr[data-factura="${F12}"]`);
    await expect(fila).toBeVisible();
    const ins = fila.locator('[data-conciliacion="PENDIENTE_REGLA_CONCILIACION"]');
    await expect(ins).toHaveText(ETIQUETA);
    await expect(ins).toHaveClass(/insignia n/);
    await page.locator('[data-pestana="pendientes"]').click();
    await expect(page.locator('tr[data-factura]').first()).toBeVisible();
    await expect(page.locator(`tr[data-factura="${F12}"]`)).toHaveCount(0);
    await page.locator('[data-pestana="todas"]').click();
    const estado = page.locator('select[name="estado"]');
    await expect(estado.locator(`optgroup[label="Conciliación"] option[value="${FILTRO}"]`)).toHaveText(ETIQUETA);
    await estado.selectOption(FILTRO);
    await expect(page.locator('tr[data-factura]')).toHaveCount(1);
    await expect(fila).toBeVisible();
    await capturar(page, 'pc1440_lab2_facturas_filtro.png');
  });

  test('Detalle de F12: insignia gris en la cabecera y en Conciliación; texto «todavía no hay regla»', async ({ page }) => {
    await conVariante(page);
    await entrar(page, `/facturas/${F12}`);
    await expect(page.getByRole('heading', { name: 'LAB-26/0042' })).toBeVisible();
    await expect(page.locator('.cabecera-factura')).toContainText(ETIQUETA);
    await expect(page.locator('[data-sin-regla-conciliacion]')).toHaveText(ETIQUETA);
    await expect(page.locator('[data-texto-conciliacion]')).toHaveText(
      'Todavía no hay regla de conciliación para este proveedor; la factura no cuenta como pendiente. Pasará a «Pendiente de conciliar» cuando la haya.');
    await capturar(page, 'pc1440_lab2_detalle.png');
  });

  test('Conciliación: F12 fuera de la doble comprobación, la bandeja y la cobertura por proveedor; nota gris con enlace al filtro', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/conciliacion');
    await expect(page.locator('[data-contrato-ok="conciliacionBandeja"]')).toBeVisible();
    await expect(page.locator(`[data-factura="${F12}"]`)).toHaveCount(0);
    // Excluidas: F09 (no requiere) + F12 (sin regla).
    await expect(page.locator('[data-sin-importe-doble] [data-sin-conciliacion="2"]')).toHaveText('2 facturas sin conciliación, excluidas');
    await page.locator('[data-pestana="albaranes"]').click();
    await expect(page.locator('section[aria-labelledby="t-cob-prov"] [data-sin-conciliacion="2"]')).toHaveText('2 facturas sin conciliación, excluidas');
    await expect(page.locator(`[data-bandeja-factura="${F12}"]`)).toHaveCount(0);
    await expect(page.locator('section[aria-labelledby="t-bandeja"]')).not.toContainText('LAB-26/0042');
    const nota = page.locator('section[aria-labelledby="t-bandeja"] .bloque-cabecera a[data-bandeja-sin-regla="1"]');
    await expect(nota).toHaveText('1 factura sin regla de conciliación y no está en la bandeja');
    await expect(nota).toHaveClass(/insignia n/);
    await expect(nota).toHaveAttribute('href', '/facturas?estado=conc%3APENDIENTE_REGLA_CONCILIACION');
    // La de M48 sigue igual (1).
    await expect(page.locator('section[aria-labelledby="t-bandeja"] .bloque-cabecera a[data-bandeja-no-requiere="1"]')).toBeVisible();
    await page.locator('section[aria-labelledby="t-bandeja"]').screenshot({ path: join(CAPTURAS, 'pc1440_lab2_bandeja_nota.png') });
    await nota.click();
    await expect(page).toHaveURL(/\/facturas\?estado=conc%3APENDIENTE_REGLA_CONCILIACION$/);
    await expect(page.locator('tr[data-factura]')).toHaveCount(1);
    await expect(page.locator(`tr[data-factura="${F12}"]`)).toBeVisible();
  });

  test('Inicio: «Pendientes de conciliar» no la cuenta; cobertura con la nota gris (2 excluidas); sin casos de F12 en «Necesita tu atención»', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/');
    await expect(page.locator('[data-contrato-ok="inicio"]')).toBeVisible();
    await expect(page.locator('[data-contador="pendientes-conciliar"]')).toHaveText(String(variante.inicio.conciliacion.PENDIENTE_CONCILIAR));
    await expect(page.locator('[data-contador="no-requieren-conciliacion"]')).toHaveText('1');
    await expect(page.locator('.cobertura [data-sin-conciliacion="2"]')).toHaveText('2 facturas sin conciliación, excluidas');
    await expect(page.locator(`#atencion a[href="/facturas/${F12}"]`)).toHaveCount(0);
  });

  test('Vencimientos (pagos): V17 visible (1.234,56 €); fuera de «Pendientes de conciliar»; el filtro «Estado de la factura» → Sin regla de conciliación', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const fila = page.locator(`tr[data-vencimiento="${V17}"]`);
    await expect(fila).toBeVisible();
    await expect(fila).toContainText('1.234,56');
    const sel = page.locator('select[name="factura"]');
    await expect(sel.locator(`option[value="${FILTRO}"]`)).toHaveText(ETIQUETA);
    await sel.selectOption(FILTRO);
    await expect(page.locator('tr[data-vencimiento]')).toHaveCount(1);
    await expect(fila).toBeVisible();
    await fila.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_lab2_vencimientos_filtro.png');
    await sel.selectOption('');
    await page.locator('[data-pestana="pendientes"]').click();
    await expect(page.locator('tr[data-vencimiento]').first()).toBeVisible();
    await expect(page.locator(`tr[data-vencimiento="${V17}"]`)).toHaveCount(0);
  });
});
