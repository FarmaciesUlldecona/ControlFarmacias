// H7-REAL-13 (decisiones de Pío, 14/12/2026): A) Cashflow: «PAGOS MEJORAR FARMA» sin previsión (pagos esporádicos al
// contado): lo real pasado se ve, la fila sigue y el desglose de una celda futura lo explica. B) Nombre comercial por
// CIF: Interhogar (CIF B30462451, PDF «HEFAME») se ve «ARTICULOS DE CONSUMO INTERHOGAR», nunca HEFAME. C) Excepción de
// presentación de COFARES 5460017198: CIF A80904576 «derivado, no impreso» y, en vez del aviso naranja «sentido no
// documentado», la etiqueta gris «Tipo no impreso…»; el sentido sigue la regla general (corrección S7: no documentado,
// no suma; nunca la columna tipo_documento). Solo FIXTURES: A con la respuesta de
// FIXTURES modificada en el navegador; B y C con la variante dto/h7_real13.json (nunca datos reales).
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { TEXTO_SIN_PREVISION, type CashflowDTO } from '../server/cashflow/cashflow.ts';
import { DIR_DTO } from '../server/adaptador_fixtures.ts';
import type { FacturaDetalleDTO, FacturasDTO, VencimientosDTO } from '../server/contrato.ts';
import { construirPantalla, crearAlmacenPagos } from '../server/pagos/pagos.ts';
import { leerSemillaPagos } from '../server/pagos/rutas.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const F10 = 'f0000000-0000-4000-8000-000000000010';
const F11 = 'f0000000-0000-4000-8000-000000000011';
const V15 = '90000000-0000-4000-8000-000000000015';
const V16 = '90000000-0000-4000-8000-000000000016';
const IH = 'ARTICULOS DE CONSUMO INTERHOGAR';
const ETIQUETA = 'Tipo no impreso (migración 47, Pío 10/12); no suma en cashflow';
const variante = JSON.parse(readFileSync(join(DIR_DTO, 'h7_real13.json'), 'utf8')) as {
  facturas: FacturasDTO; vencimientos: VencimientosDTO; detalles: Record<string, FacturaDetalleDTO>;
};

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}
/** B y C: Facturas, detalle y Vencimientos con la variante (juego base + F10 y F11). */
async function conVariante(page: Page) {
  await page.route('**/api/facturas', (r) => r.fulfill({ json: variante.facturas }));
  await page.route('**/api/facturas/*', (r) => {
    const id = new URL(r.request().url()).pathname.split('/').pop() as string;
    return variante.detalles[id] ? r.fulfill({ json: variante.detalles[id] }) : r.fallback();
  });
  const pantalla = construirPantalla(variante.vencimientos, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: '2026-11-16', modo: 'FIXTURES' });
  await page.route('**/api/pagos/vencimientos', (r) => r.fulfill({ json: pantalla }));
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('A: «PAGOS MEJORAR FARMA» sin previsión: real pasado visible, ninguna cifra futura, fila visible; el desglose futuro lo explica y ofrece el apunte', async ({ page }) => {
    let futura = '';
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      const vig = dto.importaciones.find((i) => i.vigente)?.importacion_id as string;
      const ultima = dto.saldos.filter((s) => s.cuenta === 'PIO' && s.saldo_bancos !== null).map((s) => s.decena_inicio).sort().pop() as string;
      const [y, m] = ultima.slice(0, 7).split('-').map(Number);
      const mes = (k: number) => new Date(Date.UTC(y, m - 1 - k, 1)).toISOString().slice(0, 7);
      const fin = (d: string) => `${d.slice(0, 8)}10`;
      dto.importes = [...dto.importes, ...[0, 1, 2, 3, 4, 5].map((k) => ({
        id: `e2e-r13-${k}`, importacion_id: vig, cuenta: 'PIO', farmacia: 'PIO', decena_inicio: `${mes(k)}-01`, decena_fin: fin(`${mes(k)}-01`),
        categoria: 'RS Proveedores', concepto: 'PAGOS MEJORAR FARMA', importe: 300,
      }))];
      // Primera decena futura de PIO (la siguiente a la última con saldo de banco).
      const d = new Date(`${ultima}T00:00:00Z`);
      futura = ultima.endsWith('-21') ? new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1)).toISOString().slice(0, 10)
        : `${ultima.slice(0, 8)}${ultima.endsWith('-01') ? '11' : '21'}`;
      await route.fulfill({ response: r, json: dto });
    });
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await expect(page.locator('[data-cf-tabla="PIO"]')).toBeVisible({ timeout: 15000 });
    const plegar = page.locator('[data-cf-plegar="RS Proveedores"]');
    if ((await plegar.getAttribute('aria-expanded')) === 'false') await plegar.click();
    const fila = page.locator('tr[data-cf-concepto="PAGOS MEJORAR FARMA"]');
    await expect(fila).toHaveAttribute('data-cf-sin-prevision', 'si');
    await expect(fila.locator('.cf-concepto-nombre')).toHaveAttribute('title', new RegExp(TEXTO_SIN_PREVISION));
    // Lo real pasado se ve (alguna celda con −300); ninguna cifra en la decena futura.
    await expect(fila.locator('.cf-num', { hasText: '−300' }).first()).toBeVisible();
    const celda = page.locator(`[data-cf-celda="RS Proveedores|PAGOS MEJORAR FARMA|${futura}"]`);
    await expect(celda.locator('.cf-num')).toHaveCount(0);
    await fila.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_real13_sin_prevision_fila.png');
    // Desglose de la celda futura: el aviso y el panel del apunte manual.
    const b = celda.locator('button');
    await b.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await b.click();
    const des = page.locator('[data-cf-desglose]');
    await expect(des).toBeVisible();
    await expect(des.locator('[data-cf-sin-prevision-nota]')).toContainText(TEXTO_SIN_PREVISION);
    await expect(des.locator('[data-cf-sin-prevision-nota]')).toContainText('Pío 14/12: pagos esporádicos al contado, sin mensualidades');
    await expect(des.locator('[data-ap-panel]')).toBeVisible();
    await capturar(page, 'pc1440_real13_sin_prevision_desglose.png');
  });

  test('B y C: Facturas: Interhogar con su nombre por CIF (nunca HEFAME); COFARES 5460017198 con etiqueta gris «Tipo no impreso…» y CIF derivado', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/facturas');
    await expect(page.locator('[data-contrato-ok="facturas"]')).toBeVisible();
    const ih = page.locator(`tr[data-factura="${F10}"]`);
    await expect(ih.locator('[data-proveedor-principal]')).toHaveAttribute('data-proveedor-principal', IH);
    await expect(ih.locator('[data-razon-social]')).toHaveText('HEFAME');
    const cof = page.locator(`tr[data-factura="${F11}"]`);
    await expect(cof.locator('[data-insignia="sentido-no-documentado"]')).toHaveCount(0);
    await expect(cof.locator('[data-insignia="tipo-no-impreso"]')).toHaveText(ETIQUETA);
    await expect(cof.locator('[data-insignia="tipo-no-impreso"]')).toHaveClass(/\bn\b/);
    await expect(cof.locator('[data-cif-derivado]')).toHaveText('CIF A80904576 · derivado, no impreso');
    await expect(cof.locator('[data-cif-derivado]')).toHaveAttribute('title', 'migración 47, decisión de Pío 10/12');
    await ih.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_real13_facturas.png');
  });

  test('B: detalle de Interhogar: «ARTICULOS DE CONSUMO INTERHOGAR», CIF B30462451, razón social del PDF debajo', async ({ page }) => {
    await conVariante(page);
    await entrar(page, `/facturas/${F10}`);
    await expect(page.getByRole('heading', { name: '1132029554' })).toBeVisible();
    const cab = page.locator('.cabecera-factura');
    await expect(cab.locator('[data-proveedor-principal]')).toHaveAttribute('data-proveedor-principal', IH);
    await expect(cab.locator('[data-cif]')).toHaveText(' · CIF B30462451');
    // El nombre del PDF solo como razón social secundaria, nunca como nombre comercial.
    await expect(cab.locator('[data-razon-social]')).toHaveText('HEFAME');
    await expect(cab.locator('[data-proveedor-principal="HEFAME"]')).toHaveCount(0);
    await capturar(page, 'pc1440_real13_detalle_interhogar.png');
  });

  test('C: detalle de COFARES 5460017198: CIF A80904576 «derivado, no impreso»; aviso gris «Tipo no impreso…» (sentido no documentado)', async ({ page }) => {
    await conVariante(page);
    await entrar(page, `/facturas/${F11}`);
    await expect(page.getByRole('heading', { name: '5460017198' })).toBeVisible();
    const cab = page.locator('.cabecera-factura');
    await expect(cab.locator('[data-cif-derivado="A80904576"]')).toContainText('CIF A80904576');
    await expect(cab.locator('[data-cif-derivado] .insignia')).toHaveText('derivado, no impreso');
    await expect(cab).not.toContainText('sin CIF');
    // Ni el aviso naranja de sentido: en su lugar, el gris informativo.
    await expect(page.locator('[data-aviso-detalle="sentido"]')).toHaveCount(0);
    const gris = page.locator('[data-aviso-detalle="sentido-tipo-no-impreso"]');
    await expect(gris).toContainText(ETIQUETA);
    await expect(gris).toHaveClass(/\bav-n\b/);
    // El vencimiento sigue con sentido no documentado, presentado con la etiqueta.
    const venc = page.locator('[data-vencimiento] [data-sentido="NO_DOCUMENTADO"]');
    await expect(venc).toHaveText(ETIQUETA);
    await capturar(page, 'pc1440_real13_detalle_cofares.png');
  });

  test('B y C: Vencimientos: V15 de Interhogar con su nombre; V16 de COFARES no documentado con etiqueta gris y CIF derivado (la forma de pago no cambia)', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    await expect(page.locator(`tr[data-vencimiento="${V15}"] [data-proveedor-principal]`)).toHaveAttribute('data-proveedor-principal', IH);
    const v16 = page.locator(`tr[data-vencimiento="${V16}"]`);
    await expect(v16.locator('[data-sentido]')).toHaveAttribute('data-sentido', 'NO_DOCUMENTADO');
    await expect(v16.locator('[data-tipo-no-impreso]')).toHaveText(ETIQUETA);
    await expect(v16.locator('[data-tipo-no-impreso]')).toHaveClass(/\binsignia n\b/);
    await expect(v16.locator('[data-cif-derivado]')).toHaveText('CIF A80904576 · derivado, no impreso');
    await expect(v16.locator('[data-forma]')).toHaveAttribute('data-forma', 'SIN_DETERMINAR');
    await v16.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_real13_vencimientos.png');
  });
});
