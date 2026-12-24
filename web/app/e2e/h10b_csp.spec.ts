// H10-1b: recorrido de las pantallas principales con la CSP de producción (build servido por node, modo FIXTURES).
// El detector de e2e/csp.ts hace fallar la prueba ante cualquier violación (evento securitypolicyviolation o consola).
import { expect, test } from './csp.ts';
import { CSP_WEB } from '../server/internet.ts';
import { entrar } from './sesion.ts';

const PANTALLAS = [
  '/', '/facturas', '/facturas/f0000000-0000-4000-8000-000000000001', '/conciliacion', '/vencimientos', '/cashflow',
  '/proveedores', '/configuracion', '/trabajadores', '/trabajadores/calendario',
  '/trabajadores/calendario?vista=mes&fecha=2027-01-01', '/trabajadores/calendario?vista=anio&fecha=2027-01-01',
  '/trabajadores/guardias', '/no-existe',
];

test.describe('H10-1b: CSP sin violaciones en producción', () => {
  test('el servidor sirve el build (no el de desarrollo) con la CSP del propio origen', async ({ page }) => {
    const r = await page.request.get('/salud');
    expect(r.headers()['content-security-policy']).toBe(CSP_WEB);
    expect(r.headers()['referrer-policy']).toBe('same-origin');
    await entrar(page);
    const html = await (await page.request.get('/')).text();
    expect(html).toMatch(/<script type="module" crossorigin src="\/assets\/[^"]+\.js"><\/script>/);
    expect(html).not.toContain('/@vite/client');
    expect(html).not.toMatch(/<script(?![^>]*\bsrc=)[^>]*>/); // ningún script en línea
    expect(html).not.toMatch(/<style\b/); // ningún estilo en línea
  });

  test('pantallas principales, hoja anual de guardias y ficha de una trabajadora: ninguna violación', async ({ page }) => {
    await entrar(page);
    for (const ruta of PANTALLAS) {
      const r = await page.goto(ruta);
      expect(r?.headers()['content-security-policy'], ruta).toBe(CSP_WEB);
      await expect(page.locator('.app')).toBeVisible();
      await page.waitForLoadState('networkidle');
    }
    // Ficha de la primera trabajadora de la lista.
    await page.goto('/trabajadores');
    await page.waitForLoadState('networkidle');
    const enlace = page.locator('a[href^="/trabajadores/"]:not([href="/trabajadores/calendario"]):not([href="/trabajadores/guardias"])').first();
    if (await enlace.count()) {
      await enlace.click();
      await page.waitForLoadState('networkidle');
    }
    // Hoja anual (sin menú).
    const h = await page.goto('/trabajadores/guardias/imprimir?anio=2026');
    expect(h?.headers()['content-security-policy']).toBe(CSP_WEB);
    await page.waitForLoadState('networkidle');
    await expect(page.locator('.con-semana').first()).toBeVisible();
  });

  test('pantalla de acceso y salir: ninguna violación', async ({ page }) => {
    await entrar(page);
    await page.getByRole('button', { name: 'Salir' }).click();
    await expect(page.getByRole('heading', { name: 'Entrar' })).toBeVisible();
    await page.waitForLoadState('networkidle');
  });

  test('el detector funciona: una imagen de otro origen salta como violación', async ({ page, detectorCsp }) => {
    await entrar(page);
    await page.evaluate(() => {
      const i = document.createElement('img');
      i.src = 'https://ajeno.invalid/x.png';
      document.body.appendChild(i);
    });
    await expect.poll(() => detectorCsp.length).toBeGreaterThan(0);
    expect(detectorCsp.join('\n')).toMatch(/img-src|ajeno\.invalid/);
    detectorCsp.length = 0; // violación provocada por la prueba: no cuenta
    await page.waitForTimeout(200);
    detectorCsp.length = 0;
  });
});
