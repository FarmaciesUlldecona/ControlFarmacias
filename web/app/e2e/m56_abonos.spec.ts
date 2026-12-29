// M56B: abonos de Dermofarm aplicados a su cargo del día (migraciones 56B y 57; contrato de VERDE
// docs/web/CONTRATO_ABONOS_56B_57.md). Decisiones de Pío (28/12/2026):
//  1) neto negativo fuera del saldo hasta revisarlo, con aviso naranja (cargo y abonos del día);
//  2) totales de Vencimientos en neto, con línea aparte de abonos (bruto, abonos y neto a la vista);
//  3) avisos de reasignación en Vencimientos e Inicio, visibles hasta que vence el cargo afectado, sin «marcar visto»;
//  4) abonos sin cargo en gris (cf_abonos_aplicacion_pendiente); REVISION en naranja. Ninguno resta.
// Un abono aplicado no se marca: se compensa con su cargo. Cashflow (neto negativo fuera, GANA_MAYOR) en las pruebas
// unitarias (m56_abonos.test.ts). Solo FIXTURES: variante ficticia dto/m56_abonos.json servida en el navegador
// (DERMOFARM (FICTICIO): cargo del 10/12 de 300 + 200 con A1 −120 CALCULADA, neto 380; cargo del 20/12 de 100 con A2
// −150 NETO_NEGATIVO, neto −50; A3 −40 REVISION; A4 −25 SIN_FACTURA_PENDIENTE). Nunca datos reales.
import { expect, test, type Page } from './csp.ts';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { DIR_DTO } from '../server/adaptador_fixtures.ts';
import { idFilaAbono, type InicioDTO, type VencimientosDTO } from '../server/contrato.ts';
import { construirPantalla, crearAlmacenPagos, totalGeneral } from '../server/pagos/pagos.ts';
import { leerSemillaPagos } from '../server/pagos/rutas.ts';
import { euros } from '../src/formato.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'm56');
const HOY = '2026-11-16';
const leer = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const variante = leer<{ inicio: InicioDTO; vencimientos: VencimientosDTO }>('m56_abonos.json');
const base = leer<VencimientosDTO>('vencimientos.json');
const pantallaDe = (d: VencimientosDTO) => construirPantalla(d, crearAlmacenPagos(leerSemillaPagos()).fuente(), { hoy: HOY, modo: 'FIXTURES' });

const A1 = 'f0000000-0000-4000-8000-000000000018';
const A2 = 'f0000000-0000-4000-8000-000000000019';
const V_DF1 = '90000000-0000-4000-8000-000000000020';
const V_DF3 = '90000000-0000-4000-8000-000000000022';

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}
async function conVariante(page: Page) {
  const pantalla = pantallaDe(variante.vencimientos);
  await page.route('**/api/pagos/vencimientos', (r) => r.fulfill({ json: pantalla }));
  await page.route('**/api/inicio', (r) => r.fulfill({ json: variante.inicio }));
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('abono aplicado: fila propia negativa, insignia azul «calculado», al cargo DF-FIC-0001 + DF-FIC-0002; no se marca', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const fila = page.locator(`tr[data-vencimiento="${idFilaAbono(A1)}"]`);
    await expect(fila).toBeVisible();
    await expect(fila).toContainText('-120,00');
    await expect(fila.locator('[data-abono-aplicado="CALCULADA"]')).toHaveText('abono aplicado (calculado)');
    await expect(fila.locator('[data-abono-aplicado="CALCULADA"]')).toHaveClass(/insignia b/);
    await expect(fila.locator('[data-abono-destino]')).toContainText('DF-FIC-0001 + DF-FIC-0002');
    await expect(fila.locator('[data-no-marcable="ABONO_APLICADO"]')).toHaveText('abono aplicado a su cargo del día: se compensa al marcar el cargo');
    await expect(fila.locator('[data-anular-marca]')).toHaveCount(0);
    // El cargo: «neto del día tras 1 abono: 380,00 €» (del motor; nunca recalculado).
    const cargo = page.locator(`tr[data-vencimiento="${V_DF1}"]`);
    await expect(cargo.locator('[data-cargo-con-abonos="CALCULADA"]')).toHaveText('neto del día tras 1 abono: 380,00 €');
    await fila.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_m56_abono_aplicado.png');
  });

  test('neto negativo: cargo y abono del 20/12 en naranja «revisar», fuera de los totales', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const abono = page.locator(`tr[data-vencimiento="${idFilaAbono(A2)}"]`);
    const cargo = page.locator(`tr[data-vencimiento="${V_DF3}"]`);
    await expect(abono.locator('[data-abono-aplicado="NETO_NEGATIVO"]')).toHaveText('neto negativo: revisar');
    await expect(abono.locator('[data-abono-aplicado="NETO_NEGATIVO"]')).toHaveClass(/insignia o/);
    await expect(abono.locator('[data-abono-neto-negativo]')).toBeVisible();
    await expect(cargo.locator('[data-cargo-con-abonos="NETO_NEGATIVO"]')).toHaveText('neto del día tras 1 abono: -50,00 €');
    await expect(cargo.locator('[data-abono-neto-negativo]')).toBeVisible();
    await expect(page.locator('[data-total-general] [data-notas-total]')).toContainText('2 con neto negativo tras abonos: revisar (no suman)');
  });

  test('totales en neto: falta por pagar = juego base + 380,00 (300 + 200 − 120); línea aparte de abonos de Dermofarm', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const general = page.locator('[data-total-general]');
    const b = totalGeneral(pantallaDe(base).filas);
    const esperado = Math.round(((b.por_pagar.neto ?? 0) + 380) * 100) / 100;
    await expect(general.locator('[data-total="por_pagar"] .ve-cifra-n')).toHaveText(euros(esperado) as string);
    // Bajo el neto, cargos − abonos (bruto y abonos a la vista).
    await expect(general.locator('[data-total="por_pagar"] .ve-cifra-nota')).toContainText('abonos');
    const linea = general.locator('[data-total-abonos-dermofarm="1"]');
    await expect(linea).toContainText('Abonos de Dermofarm aplicados: 1 abono (-120,00 €)');
    await expect(linea).toContainText('bruto');
    await expect(linea).toContainText('neto');
    await general.screenshot({ path: join(CAPTURAS, 'pc1440_m56_totales.png') });
  });

  test('abonos que no restan: REVISION en naranja y SIN_FACTURA_PENDIENTE en gris, fuera de la lista y de los totales', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const s = page.locator('[data-abonos-no-restan="2"]');
    await expect(s).toBeVisible();
    await expect(s.getByRole('heading', { name: 'Abonos de Dermofarm que no restan' })).toBeVisible();
    await expect(s.locator('[data-abono-no-resta="REVISION"] .insignia')).toHaveClass(/insignia o/);
    await expect(s.locator('[data-abono-no-resta="REVISION"]')).toContainText('DF-FIC-AB03');
    await expect(s.locator('[data-abono-no-resta="REVISION"]')).toContainText('cargo previsto: ');
    await expect(s.locator('[data-abono-no-resta="SIN_FACTURA_PENDIENTE"] .insignia')).toHaveClass(/insignia n/);
    await expect(s.locator('[data-abono-no-resta="SIN_FACTURA_PENDIENTE"]')).toContainText('DF-FIC-AB04');
    // Ninguno de los dos tiene fila en la lista (no son vencimientos ni restas).
    for (const id of ['f0000000-0000-4000-8000-000000000020', 'f0000000-0000-4000-8000-000000000021']) {
      await expect(page.locator(`tr[data-vencimiento="${idFilaAbono(id)}"]`)).toHaveCount(0);
    }
    await s.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_m56_no_restan.png');
  });

  test('avisos de reasignación: en Vencimientos solo el visible (el caducado no), naranja, sin botón de «visto»', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const av = page.locator('[data-avisos-abonos="1"]');
    await expect(av).toBeVisible();
    await expect(av).toHaveClass(/ve-aviso-revisar/);
    await expect(av.locator('[data-aviso-abono="9002"]')).toContainText('DF-FIC-0001 + DF-FIC-0002');
    await expect(av.locator('[data-aviso-abono="9001"]')).toHaveCount(0);
    await expect(av.getByRole('button')).toHaveCount(0);
    await capturar(page, 'pc1440_m56_avisos_vencimientos.png');
  });

  test('Inicio: bloque naranja «Abonos de Dermofarm» con enlace a Vencimientos', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/');
    const b = page.locator('[data-avisos-abonos-inicio="1"]');
    await expect(b).toBeVisible();
    await expect(b).toHaveClass(/borde-naranja/);
    await expect(b).toContainText('1 abono ha cambiado de cargo');
    await expect(b.getByRole('button')).toHaveCount(0);
    await b.getByRole('link', { name: 'Ver en Vencimientos' }).click();
    await expect(page).toHaveURL(/\/vencimientos$/);
    await expect(page.locator('[data-avisos-abonos="1"]')).toBeVisible();
  });

  test('juego base (sin abonos): ni avisos, ni sección de abonos, ni línea de abonos de Dermofarm', async ({ page }) => {
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    await expect(page.locator('[data-avisos-abonos]')).toHaveCount(0);
    await expect(page.locator('[data-abonos-no-restan]')).toHaveCount(0);
    await expect(page.locator('[data-total-abonos-dermofarm]')).toHaveCount(0);
    // Ya con sesión: sin volver a entrar.
    await page.goto('/');
    await expect(page.locator('[data-contrato-ok="inicio"]')).toBeVisible();
    await expect(page.locator('[data-avisos-abonos-inicio]')).toHaveCount(0);
  });
});

test.describe('Móvil 390', () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test('tarjeta del abono aplicado y avisos visibles en móvil', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const t = page.locator(`li[data-vencimiento="${idFilaAbono(A1)}"]`);
    await expect(t).toBeVisible();
    await expect(t.locator('[data-abono-aplicado="CALCULADA"]')).toBeVisible();
    await expect(page.locator('[data-avisos-abonos="1"]')).toBeVisible();
    await capturar(page, 'movil390_m56_vencimientos.png');
  });
});
