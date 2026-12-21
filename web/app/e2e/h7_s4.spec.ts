// H7-S4: liquidaciones de intereses de capital de Fedefarma (marca de servicio S4 + CIF F08173395): no pasan por el
// banco (se quedan en el capital social). En Vencimientos se ven con la etiqueta gris «No pasa por banco»; ni suman ni
// restan en los totales (también con importe negativo), fuera de «Vencido sin pagar», de los avisos y del marcado. Una
// factura con la marca S4 y otro CIF es una factura normal. Solo FIXTURES: variante dto/h7_s4.json (juego base + F13,
// ABONO −98,76 € vencido el 05/07/2026, y F14, S4 con otro CIF, 50,00 € el 04/12/2026) servida en el navegador; nunca
// datos reales.
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { DIR_DTO } from '../server/adaptador_fixtures.ts';
import type { VencimientosDTO } from '../server/contrato.ts';
import { construirPantalla, crearAlmacenPagos } from '../server/pagos/pagos.ts';
import { leerSemillaPagos } from '../server/pagos/rutas.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const V18 = '90000000-0000-4000-8000-000000000018';
const V19 = '90000000-0000-4000-8000-000000000019';
const variante = JSON.parse(readFileSync(join(DIR_DTO, 'h7_s4.json'), 'utf8')) as { vencimientos: VencimientosDTO };

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}
async function conVariante(page: Page) {
  const pantalla = construirPantalla(variante.vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: '2026-11-16', modo: 'FIXTURES' });
  await page.route('**/api/pagos/vencimientos', (r) => r.fulfill({ json: pantalla }));
}
const contador = (page: Page, e: string) => page.locator(`[data-filtro-estado="${e}"] .ve-estado-n`);

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('Vencimientos: F13 (S4, −98,76) con la etiqueta gris «No pasa por banco», sin aviso de importe ni marcado; F14 (otro CIF) normal', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const fila = page.locator(`tr[data-vencimiento="${V18}"]`);
    await expect(fila).toBeVisible();
    await expect(fila).toContainText('-98,76');
    const ins = fila.locator('[data-estado-pago="FUERA_DEL_BANCO"]');
    await expect(ins).toHaveText('No pasa por banco');
    await expect(ins).toHaveClass(/insignia n/);
    await expect(fila.locator('[data-no-marcable="FUERA_DEL_BANCO"]')).toHaveText('no pasa por el banco: no se marca');
    await expect(fila.locator('[data-cargo-negativo]')).toHaveCount(0);
    await expect(fila.locator('[data-anular-marca]')).toHaveCount(0);
    // Marca S4 con otro CIF: factura normal (pendiente, domiciliación por defecto).
    await expect(page.locator(`tr[data-vencimiento="${V19}"] [data-estado-pago="PENDIENTE"]`)).toBeVisible();
    // Botón de estado gris con su recuento; «Vencido sin pagar» no cambia (3, como el juego base).
    await expect(contador(page, 'FUERA_DEL_BANCO')).toHaveText('1');
    await expect(page.locator('[data-filtro-estado="FUERA_DEL_BANCO"]')).toHaveClass(/c-gris/);
    await expect(contador(page, 'VENCIDO_SIN_PAGAR')).toHaveText('3');
    await fila.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_s4_vencimientos_fila.png');
  });

  test('Totales: el −98,76 ni suma ni resta (abonos por compensar −20,00 como el juego base); F14 sí suma (falta por pagar 774,01 + 50 = 824,01); nota «1 no pasa por banco»', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const general = page.locator('[data-total-general]');
    await expect(general.locator('[data-total="por_pagar"] .ve-cifra-n')).toHaveText('824,01 €');
    await expect(general.locator('[data-total="domiciliado"] .ve-cifra-n')).toHaveText('550,00 €');
    await expect(general.locator('[data-total="abonos"] .ve-cifra-n')).toHaveText('-20,00 €');
    await expect(general.locator('[data-notas-total]')).toContainText('2 importes pendientes · 3 de sentido no documentado · 1 cargo con importe negativo · 1 no pasa por banco (no suman)');
    // Filtro por el estado: solo F13, y ningún bloque suma (—, nunca 0).
    await page.locator('[data-filtro-estado="FUERA_DEL_BANCO"]').click();
    await expect(page.locator('tr[data-vencimiento]')).toHaveCount(1);
    await expect(page.locator(`tr[data-vencimiento="${V18}"]`)).toBeVisible();
    await expect(general.locator('[data-total="por_pagar"] .ve-cifra-n')).toHaveText('—');
    await expect(general.locator('[data-total="abonos"]')).toHaveCount(0);
    await expect(general.locator('[data-notas-total]')).toHaveText('1 no pasa por banco (no suman)');
    await general.screenshot({ path: join(CAPTURAS, 'pc1440_s4_totales_filtro.png') });
  });

  test('«Marcar pagado» no lo marca: aviso «no pasa por el banco» al seleccionarlo', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const fila = page.locator(`tr[data-vencimiento="${V18}"]`);
    await fila.locator('input[type="checkbox"]').check();
    await expect(page.getByText('no pasa por el banco: no se marca').or(page.getByText('no pasan por el banco: no se marcan')).first()).toBeVisible();
  });
});
