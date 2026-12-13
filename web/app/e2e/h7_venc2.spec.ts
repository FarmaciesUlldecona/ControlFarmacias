// H7-VENC-2 (decisiones de Pío, 11/12/2026): manda la factura, con aviso si no coincide con el Excel. Casos de la semilla
// de FIXTURES (PIO, junio y julio de 2027): aviso de importe, sin aviso por debajo de 0,10 €, aviso de fecha con el Excel
// de la decena contigua sin sumar, solo abono, factura en revisión de Pío (importe provisional) y negativo fuera; préstamo
// de Alliance (fila propia del Excel, sin facturas); bloque plegado «Facturas que no coinciden con el Excel» y contador en
// paralelo. H7-VENC-3 (corrección 2): decena PARCIAL / CERRADA (plazos de los fixtures: ALLIANCE 30 días, COFARES 45,
// FEDEFARMA 60): 11–20/11/2026 cerrada (manda la factura, aviso); las de 2027, parciales (el mayor, marca «p», sin aviso
// ni Excel absorbido); captura pc1440_venc3_parcial.png. Solo FIXTURES; nunca datos reales.
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const celda = (page: Page, clave: string) => page.locator(`[data-cf-celda="${clave}"]`);
async function abrirPio(page: Page) {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  await page.locator('[data-cf-cuenta="PIO"]').click();
  // H7-VENC-3 (corrección): ALLIANCE, COFARES y FEDERACIÓ de PIO en «RS Pago mayorista» (como el Excel real); HEFAME y el
  // préstamo, en «RS Proveedores».
  for (const cat of ['RS Proveedores', 'RS Pago mayorista']) {
    const b = page.locator(`[data-cf-plegar="${cat}"]`);
    if ((await b.getAttribute('aria-expanded')) === 'false') await b.click();
  }
}
async function centrar(page: Page, clave: string) {
  await celda(page, clave).evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
}
async function pulsar(page: Page, clave: string) {
  await centrar(page, clave);
  await celda(page, clave).locator('button').click();
  await expect(page.locator('[data-cf-desglose]')).toBeVisible();
}
async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('decena CERRADA (ALLIANCE 11–20/11/2026, plazo 30 días): manda la factura (472,22 frente a Excel 520, aviso de 47,78 €); PARCIALES de 2027: el mayor, marca «p», sin aviso (7.000 frente a 6.950; COFARES 4.500,04)', async ({ page }) => {
    await abrirPio(page);
    const k = celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-11');
    await expect(k).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(k.locator('[data-cf-diferencia]')).toHaveAttribute('title', /^Factura ≠ Excel: factura 472,22\s€, Excel 520,00\s€ \(diferencia 47,78\s€\)\. Cuenta la factura\.$/);
    await expect(k.locator('[data-cf-marca-parcial]')).toHaveCount(0);
    await pulsar(page, 'RS Pago mayorista|ALLIANCE|2026-11-11');
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-factura-manda]')).toHaveText('Cuenta la factura: 472,22 €. Excel de esta decena: 520,00 € (no suma).');
    await expect(d.locator('[data-cf-parcial]')).toHaveCount(0);
    await capturar(page, 'pc1440_venc2_aviso_importe.png');
    await page.keyboard.press('Escape');
    const a = celda(page, 'RS Pago mayorista|ALLIANCE|2027-06-01');
    await expect(a).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(a.locator('.cf-num')).toHaveText('−7.000');
    await expect(a.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(a.locator('[data-cf-marca-parcial]')).toHaveAttribute('title', /^Facturado hasta hoy: 7\.000,00\s€ \(1 factura\)\. Esperado \(Excel\): 6\.950,00\s€\. Falta por facturar aprox\.: 0,00\s€\.$/);
    const c = celda(page, 'RS Pago mayorista|COFARES|2027-06-11');
    await expect(c.locator('.cf-num')).toHaveText('−4.500');
    await expect(c.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(c.locator('[data-cf-marca-parcial]')).toHaveCount(1);
    await pulsar(page, 'RS Pago mayorista|COFARES|2027-06-11');
    await expect(d.locator('[data-cf-parcial="factura"]')).toContainText('Cuenta lo facturado, la mayor.');
    await expect(d.locator('[data-cf-factura-manda]')).toHaveCount(0);
    await capturar(page, 'pc1440_venc2_factura_manda.png');
  });

  test('decena PARCIAL sin Excel absorbido: ALLIANCE vence el 09/07/2027 (6.000 = media: la factura, «p») y el Excel de 11–20/07 suma, sin aviso de fecha', async ({ page }) => {
    await abrirPio(page);
    const f = celda(page, 'RS Pago mayorista|ALLIANCE|2027-07-01');
    await expect(f).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(f.locator('.cf-num')).toHaveText('−6.000');
    await expect(f.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(f.locator('[data-cf-marca-parcial]')).toHaveCount(1);
    const e = celda(page, 'RS Pago mayorista|ALLIANCE|2027-07-11');
    await expect(e).toHaveAttribute('data-cf-fuente', 'excel');
    await expect(e.locator('[data-cf-diferencia]')).toHaveCount(0);
    await pulsar(page, 'RS Pago mayorista|ALLIANCE|2027-07-11');
    await expect(page.locator('[data-cf-desglose] [data-cf-factura="absorbida"]')).toHaveCount(0);
  });

  test('H7-VENC-3 (corrección 2): decena PARCIAL de ALLIANCE 11–20/06/2027: factura de 458 € frente a la media 6.000 → la media, marca «p» con «Facturado hasta hoy / Esperado / Falta por facturar»; desglose «facturado» y «estimado pendiente»; leyenda', async ({ page }) => {
    await abrirPio(page);
    await expect(page.locator('[data-cf-leyenda-parcial]')).toHaveText('p parcial: faltan facturas por llegar');
    const p = celda(page, 'RS Pago mayorista|ALLIANCE|2027-06-11');
    await expect(p).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(p.locator('.cf-num')).toHaveText('−6.000');
    await expect(p.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(p.locator('[data-cf-marca-parcial]')).toHaveText('p');
    await expect(p.locator('[data-cf-marca-parcial]')).toHaveAttribute('title',
      /^Facturado hasta hoy: 458,00\s€ \(1 factura\)\. Esperado \(media\): 6\.000,00\s€\. Falta por facturar aprox\.: 5\.542,00\s€\.$/);
    // El total de junio no cambia (regla 4): 7.000 + 6.000 + 5.000.
    await expect(celda(page, 'RS Pago mayorista|ALLIANCE|2027-06-21').locator('.cf-num')).toHaveText('−5.000');
    await pulsar(page, 'RS Pago mayorista|ALLIANCE|2027-06-11');
    const d = page.locator('[data-cf-desglose]');
    const x = d.locator('[data-cf-parcial="estimacion"]');
    await expect(x).toContainText('Decena parcial: faltan facturas por llegar (periodo de facturación completo a partir del 05/06/2027). Cuenta la estimación (media), la mayor.');
    await expect(x.locator('[data-cf-parcial-facturado]')).toHaveText(/Facturado \(1 factura\)\s*458,00\s€/);
    await expect(x.locator('[data-cf-parcial-pendiente]')).toHaveText(/Estimado pendiente\s*5\.542,00\s€/);
    await expect(x.locator('[data-cf-parcial-esperado]')).toHaveText(/Esperado \(media\)\s*6\.000,00\s€/);
    await expect(d.locator('[data-cf-comparacion]')).toHaveCount(0);
    await capturar(page, 'pc1440_venc3_parcial.png');
  });

  test('factura en revisión de Pío (HEFAME 11–20/07/2027): marca «rev», importe provisional; solo abono (COFARES 1–10/07) no sustituye el Excel', async ({ page }) => {
    await abrirPio(page);
    const h = celda(page, 'RS Proveedores|HEFAME|2027-07-11');
    await expect(h).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(h.locator('[data-cf-provisional]')).toHaveAttribute('title', 'Factura en revisión de Pío: importe provisional');
    await pulsar(page, 'RS Proveedores|HEFAME|2027-07-11');
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('p[data-cf-provisional]')).toHaveText('Factura en revisión de Pío: importe provisional.');
    await capturar(page, 'pc1440_venc2_en_revision.png');
    await page.keyboard.press('Escape');
    const c = celda(page, 'RS Pago mayorista|COFARES|2027-07-01');
    await expect(c).toHaveAttribute('data-cf-fuente', 'excel');
    await pulsar(page, 'RS Pago mayorista|COFARES|2027-07-01');
    await expect(d.locator('[data-cf-solo-abono]')).toHaveText('Solo abonos en esta decena: no sustituyen la previsión (cuenta el Excel).');
  });

  test('bloque plegado «Facturas que no coinciden con el Excel (1)» con el negativo aparte; contador en paralelo ALLIANCE 4 (umbral 3)', async ({ page }) => {
    await abrirPio(page);
    const b = page.locator('#cf-avisos [data-cf-facturas]');
    // H7-VENC-3 (corrección 2): solo la decena cerrada (ALLIANCE 11–20/11/2026); las parciales de 2027, sin aviso.
    await expect(b).toHaveAttribute('data-cf-facturas', '1');
    await expect(b.locator('summary')).toHaveText('Facturas que no coinciden con el Excel (1)');
    await expect(b.locator('li').first()).toBeHidden();
    await b.locator('summary').click();
    await expect(b.locator('[data-cf-factura-aviso="importe"]')).toHaveCount(1);
    await expect(b.locator('[data-cf-factura-aviso="fecha"]')).toHaveCount(0);
    await expect(b.locator('[data-cf-factura-aviso="importe"]').first()).toHaveText('ALLIANCE · 11–20 nov 2026: factura 472,22 € frente a Excel 520,00 € (diferencia 47,78 €)');
    await expect(b.locator('[data-cf-factura-aviso="negativo"]')).toHaveCount(1);
    await expect(b.locator('[data-cf-factura-aviso="negativo"]')).toContainText('HEFAME · 21–30 jun 2027: importe negativo');
    // Los avisos de saldo no cambian.
    await expect(page.locator('[data-cf-aviso="naranja"]')).toHaveCount(1);
    await expect(page.locator('[data-cf-aviso="rojo"]')).toHaveCount(1);
    await b.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#cf-avisos').screenshot({ path: join(CAPTURAS, 'pc1440_venc2_bloque_avisos.png') });
    const p = page.locator('#cf-avisos [data-cf-paralelo-concepto="ALLIANCE"]');
    await expect(p).toHaveText('ALLIANCE: 4 decenas seguidas sin avisos (umbral 3)');
    await expect(p).toHaveClass(/cumple/);
    await page.locator('#cf-avisos [data-cf-paralelo]').screenshot({ path: join(CAPTURAS, 'pc1440_venc2_paralelo.png') });
  });

  test('H7-VENC-3: FEDERACIÓ en la lista blanca, decenas PARCIALES (corrección 2): 21–31/08/2027, factura Fedefarma de 60 € frente al Excel 1.500 → el Excel, «p», sin aviso; 21–30/09/2027, mercancía + servicio (= Excel) completados con la media del mes', async ({ page }) => {
    await abrirPio(page);
    const f = celda(page, 'RS Pago mayorista|FEDERACIÓ|2027-08-21');
    await expect(f).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(f.locator('.cf-num')).toHaveText('−1.500');
    await expect(f.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(f.locator('[data-cf-marca-parcial]')).toHaveAttribute('title',
      /^Facturado hasta hoy: 60,00\s€ \(1 factura\)\. Esperado \(Excel\): 1\.500,00\s€\. Falta por facturar aprox\.: 1\.440,00\s€\.$/);
    await pulsar(page, 'RS Pago mayorista|FEDERACIÓ|2027-08-21');
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-parcial="estimacion"]')).toContainText('Cuenta la estimación (Excel), la mayor.');
    await expect(d.locator('[data-cf-factura-manda]')).toHaveCount(0);
    await expect(d.locator('[data-cf-venc-minimo]')).toHaveCount(0);
    await page.keyboard.press('Escape');
    // Sin aviso en el bloque «Facturas que no coinciden con el Excel».
    await expect(page.locator('#cf-avisos [data-cf-factura-aviso="importe"]', { hasText: 'FEDERACIÓ' })).toHaveCount(0);
    // Mercancía (1.200) + servicio NO_REQUIERE_CONCILIACION (85,40) = el Excel (1.285,40): lo facturado, y la media del mes
    // (1.500) añade la diferencia (214,60), un solo cómputo.
    const s = celda(page, 'RS Pago mayorista|FEDERACIÓ|2027-09-21');
    await expect(s).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(s.locator('.cf-num')).toHaveText('−1.500');
    await expect(s.locator('[data-cf-diferencia]')).toHaveCount(0);
    await expect(s.locator('[data-cf-marca-parcial]')).toHaveCount(1);
    await pulsar(page, 'RS Pago mayorista|FEDERACIÓ|2027-09-21');
    await expect(d.locator('[data-cf-parcial="factura"] [data-cf-parcial-facturado]')).toHaveText(/Facturado \(2 facturas\)\s*1\.285,40\s€/);
    await expect(d.locator('[data-cf-suma-media]')).toHaveText('Incluye la diferencia de media del mes: −214,60 €.');
  });

  test('préstamo de Alliance: fila propia del Excel (4.120,25 €/mes en la 1.ª decena), sin facturas ni vencimientos', async ({ page }) => {
    await abrirPio(page);
    const p = celda(page, 'RS Proveedores|ALLIANCE PRÉSTAMO|2027-06-01');
    await expect(p).toHaveAttribute('data-cf-fuente', 'excel');
    await expect(p.locator('.cf-num')).toHaveText('−4.120');
    await expect(p.locator('[data-cf-diferencia]')).toHaveCount(0);
    await pulsar(page, 'RS Proveedores|ALLIANCE PRÉSTAMO|2027-06-01');
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-parte="vencimientos"]')).toHaveCount(0);
    await expect(d.locator('[data-cf-desglose-fuente="EXCEL"] .cf-desglose-cifra')).toHaveText('−4.120,25 €');
  });
});
