// H7-UI-1 (Pío, 18/12/2026): avisos de saldo «Falta saldo» (rojo) y «Cuenta cubierta» (naranja) plegados por defecto,
// una línea de resumen por tipo (tramos y peor/mayor importe con su decena). Al pulsar, la lista de siempre; al volver
// a pulsar, se pliega. Se recuerda por navegador. «Próximo aviso» y los avisos de vencimientos de la cabecera no cambian.
// Solo FIXTURES.
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { CLAVE_PLEGADO } from '../src/avisos_saldo.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');

async function abrir(page: Page) {
  await entrar(page, '/cashflow');
  await page.evaluate((k) => { try { localStorage.removeItem(k); } catch { /* nada */ } }, CLAVE_PLEGADO);
  await page.reload();
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('plegados por defecto con resumen; desplegar y plegar; se recuerda al recargar', async ({ page }) => {
    await abrir(page);
    const rojo = page.locator('#cf-avisos [data-cf-avisos-grupo="rojo"]');
    const naranja = page.locator('#cf-avisos [data-cf-avisos-grupo="naranja"]');
    // Plegados: solo la línea de resumen; la lista no se ve.
    await expect(rojo).not.toHaveAttribute('open', /.*/);
    await expect(naranja).not.toHaveAttribute('open', /.*/);
    await expect(rojo.locator('[data-cf-aviso="rojo"]')).toBeHidden();
    await expect(naranja.locator('[data-cf-aviso="naranja"]')).toBeHidden();
    // Resumen: número de tramos y peor (rojo, en negativo) o mayor (naranja) importe con su decena.
    await expect(rojo).toHaveAttribute('data-tramos', '1');
    await expect(naranja).toHaveAttribute('data-tramos', '1');
    const resRojo = rojo.locator('[data-cf-avisos-resumen]');
    const resNaranja = naranja.locator('[data-cf-avisos-resumen]');
    // El € va tras un espacio duro (formato es-ES).
    await expect(resRojo).toHaveText(/^▸Falta saldo: 1 tramo · peor −2\.237,51\s€ \(11–20 ene 2027\)$/);
    await expect(resNaranja).toHaveText(/^▸Cuenta cubierta: 1 tramo · mayor [\d.]+,\d\d\s€ \(\d+–\d+ [a-z]{3} \d{4}\)$/);
    await expect(resRojo).toContainText('(11–20 ene 2027)');
    await expect(resNaranja).toContainText('(11–20 dic 2026)');
    // Colores: rojo y naranja.
    const color = (l: typeof resRojo) => l.evaluate((el) => getComputedStyle(el).color);
    expect(await color(resRojo)).not.toBe(await color(resNaranja));
    // «Próximo aviso» igual que antes.
    await expect(page.locator('[data-cf-proximo-aviso]')).toHaveAttribute('data-cf-proximo-aviso', 'naranja');
    await expect(page.locator('[data-cf-proximo-aviso]')).toContainText('11–20 dic 2026');
    await page.locator('#cf-avisos').scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#cf-avisos').screenshot({ path: join(CAPTURAS, 'pc1440_ui1_plegado.png') });

    // Desplegar el rojo: la lista completa de siempre; el importe del resumen es el del aviso.
    await resRojo.click();
    await expect(rojo).toHaveAttribute('open', '');
    await expect(resRojo).toHaveText(/^▾Falta saldo/);
    const avisoRojo = rojo.locator('[data-cf-aviso="rojo"]');
    await expect(avisoRojo).toBeVisible();
    await expect(avisoRojo).toContainText('Consolidado en negativo (11–20 ene 2027)');
    const faltan = (await avisoRojo.locator('.cf-num').first().textContent())!.trim();
    await expect(resRojo).toContainText(`peor −${faltan}`);
    await expect(naranja.locator('[data-cf-aviso="naranja"]')).toBeHidden(); // cada tipo por su cuenta
    await resNaranja.click();
    const avisoNaranja = naranja.locator('[data-cf-aviso="naranja"]');
    await expect(avisoNaranja).toBeVisible();
    await expect(avisoNaranja).toContainText('RITA en negativo');
    const cubierto = (await avisoNaranja.locator('.cf-num').first().textContent())!.trim();
    await expect(resNaranja).toContainText(`mayor ${cubierto}`);
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#cf-avisos').screenshot({ path: join(CAPTURAS, 'pc1440_ui1_desplegado.png') });

    // Recordado al recargar.
    await page.reload();
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await expect(rojo).toHaveAttribute('open', '');
    await expect(naranja).toHaveAttribute('open', '');

    // Plegar de nuevo.
    await resRojo.click();
    await expect(rojo).not.toHaveAttribute('open', /.*/);
    await expect(avisoRojo).toBeHidden();
    await expect(resRojo).toHaveText(/^▸Falta saldo/);
    await resNaranja.click();
    await expect(avisoNaranja).toBeHidden();
    await page.reload();
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await expect(rojo).not.toHaveAttribute('open', /.*/);
    await expect(naranja).not.toHaveAttribute('open', /.*/);
  });

  test('localStorage que falla: plegado y sin errores', async ({ page }) => {
    await page.addInitScript(() => {
      Object.defineProperty(window, 'localStorage', { get() { throw new Error('bloqueado'); } });
    });
    const errores: string[] = [];
    page.on('pageerror', (e) => errores.push(e.message));
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    const rojo = page.locator('#cf-avisos [data-cf-avisos-grupo="rojo"]');
    await expect(rojo).not.toHaveAttribute('open', /.*/);
    await rojo.locator('[data-cf-avisos-resumen]').click();
    await expect(rojo.locator('[data-cf-aviso="rojo"]')).toBeVisible();
    expect(errores).toEqual([]);
  });
});
