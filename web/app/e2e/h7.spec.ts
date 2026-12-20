// H7: pantalla Cashflow (solo FIXTURES; REAL simulado con 503). Vistas decenas / mes y PIO / RITA / consolidado,
// desglose de la fuente, avisos y móvil 390 sin desbordar. H7-REAL-9: sin selector «Media / Excel».
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');

async function sinDesbordar(page: Page, ancho: number) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(ancho);
}
const celda = (page: Page, clave: string) => page.locator(`[data-cf-celda="${clave}"]`);
const saldo = (page: Page, columna: string) => page.locator(`[data-cf-saldo="${columna}"] .cf-num`);
/** H7-NAV-1: primera columna a la vista dentro del marco de la tabla (a la derecha de la columna fija), por su clave. */
const primeraVisible = (page: Page) => page.locator('.cf-tabla-marco').evaluate((el) => {
  const izq = el.getBoundingClientRect().left + (el.querySelector('thead .cf-esquina')?.getBoundingClientRect().width ?? 0);
  return [...el.querySelectorAll('thead th[data-cf-columna]')].find((th) => th.getBoundingClientRect().left >= izq - 2)?.getAttribute('data-cf-columna') ?? null;
});

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });
  test.beforeEach(async ({ page }) => {
    await entrar(page, '/cashflow');
    await page.evaluate(() => { try { localStorage.removeItem('cf.cashflow.eleccion.v1'); } catch { /* nada */ } });
    await page.reload();
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  });

  test('decenas, consolidado: cabecera, 3 pasadas + 9 próximas, avisos naranja, rojo y gris, gráfico con la línea en 0', async ({ page }) => {
    await expect(page.locator('[data-cf-cuenta="CONSOLIDADO"]')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('[data-cf-escala="decenas"]')).toHaveAttribute('aria-pressed', 'true');
    const cols = page.locator('[data-cf-columna]');
    // H7-REAL-11: todo el horizonte (12 meses tras la última decena real, 01–10/11/2026).
    // H7-NAV-1: y antes, hasta 12 meses atrás (desde 01–10/11/2025: 34 decenas más); al abrir, la de siempre a la vista.
    await expect(cols).toHaveCount(39 + 34);
    await expect(cols.first()).toHaveAttribute('data-cf-columna', '2025-11-01');
    await expect.poll(() => primeraVisible(page)).toBe('2026-10-11');
    await expect(cols.last()).toHaveAttribute('data-cf-columna', '2027-11-01');
    await expect(page.locator('[data-cf-columna="2026-11-01"]')).toHaveAttribute('data-cf-tipo', 'real');
    await expect(page.locator('[data-cf-columna="2026-11-11"]')).toHaveAttribute('data-cf-tipo', 'previsto');
    // Cabecera: saldo actual por cuenta, próximo aviso y última importación.
    await expect(page.locator('[data-cf-saldo-actual="PIO"] .cf-ficha-cifra')).toHaveText('25.000,00 €');
    await expect(page.locator('[data-cf-saldo-actual="RITA"] .cf-ficha-cifra')).toHaveText('2.000,00 €');
    await expect(page.locator('[data-cf-saldo-actual="CONSOLIDADO"] .cf-ficha-cifra')).toHaveText('27.000,00 €');
    await expect(page.locator('[data-cf-proximo-aviso]')).toHaveAttribute('data-cf-proximo-aviso', 'naranja');
    await expect(page.locator('[data-cf-proximo-aviso]')).toContainText('11–20 dic 2026');
    await expect(page.locator('[data-cf-importacion]')).toContainText('hace 6 días');
    // Avisos grises arriba: solo la importación (ninguno por traspasos no compensados: H7-REAL-2). H7-REAL-11: el concepto
    // terminado va en «Avisos de saldo», en su bloque plegado.
    await expect(page.locator('[data-cf-aviso="gris"]')).toHaveCount(1);
    await expect(page.locator('[data-cf-aviso="gris"]')).toHaveText('La importación vigente del Excel tiene 6 días.');
    await expect(page.locator('#cf-avisos [data-cf-terminados]')).toHaveAttribute('data-cf-terminados', '1');
    const naranja = page.locator('[data-cf-aviso="naranja"]');
    await expect(naranja).toHaveCount(1);
    await expect(naranja).toContainText('RITA en negativo');
    await expect(naranja).toContainText('PIO la cubre');
    await expect(naranja).toContainText('Devolución prevista: 21–31 dic 2026');
    const rojo = page.locator('[data-cf-aviso="rojo"]');
    await expect(rojo).toHaveCount(1);
    await expect(rojo).toContainText('Consolidado en negativo (11–20 ene 2027)');
    // Gráfico: tres series, marcas de los avisos y línea en 0.
    const g = page.locator('[data-cf-grafico]');
    await expect(g.locator('[data-cf-serie]')).toHaveCount(3);
    await expect(g.locator('[data-cf-marca="naranja"][data-columna="2026-12-11"]')).toHaveCount(1);
    await expect(g.locator('[data-cf-marca="rojo"][data-columna="2027-01-11"]')).toHaveCount(1);
    await expect(g.locator('.cf-cero')).toHaveCount(1);
    // Consolidado: traspasos neutros; los no compensados, una sola línea plegada de las decenas visibles; saldo negativo en rojo.
    await expect(page.locator('[data-cf-traspasos-neutros]')).toBeVisible();
    const nc = page.locator('[data-cf-traspasos-no-compensados]');
    await expect(nc).toHaveCount(1);
    await expect(nc.locator('summary')).toHaveText('1 decena con traspasos no compensados');
    await expect(nc.locator('li')).toBeHidden();
    await nc.locator('summary').click();
    await expect(nc.locator('li')).toHaveCount(1);
    await expect(nc.locator('li')).toContainText('21–31 oct 2026');
    await expect(nc.locator('li')).toContainText('−16.000,00 €');
    await nc.locator('summary').click();
    await expect(page.locator('[data-cf-saldo="2027-01-11"]')).toHaveClass(/negativo/);
    // Pasar el ratón por una decena: tooltip con los tres saldos.
    await g.locator('.cf-zona-foco').nth(9).hover();
    await expect(page.locator('[data-cf-tooltip]')).toContainText('11–20 ene 2027');
    await expect(page.locator('[data-cf-tooltip]')).toContainText('Consolidado en negativo');
    await page.mouse.move(0, 0);
    await sinDesbordar(page, 1440);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_decenas_consolidado.png'), fullPage: true });
  });

  test('mes: 3 pasados + 9 próximos; RITA con su paga de diciembre; tabla plegable a concepto', async ({ page }) => {
    await page.locator('[data-cf-escala="mes"]').click();
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await expect(page).toHaveURL(/escala=mes/);
    await expect(page).toHaveURL(/cuenta=RITA/);
    const cols = page.locator('[data-cf-columna]');
    // H7-REAL-11: de 08/2026 al mes del final del horizonte (11/2027); H7-NAV-1: y antes, desde 11/2025 (9 meses más).
    await expect(cols).toHaveCount(16 + 9);
    await expect(cols.first()).toHaveAttribute('data-cf-columna', '2025-11');
    await expect.poll(() => primeraVisible(page)).toBe('2026-08');
    await expect(page.locator('[data-cf-columna="2026-11"]')).toHaveAttribute('data-cf-tipo', 'mixto');
    await expect(page.locator('[data-cf-columna="2026-12"]')).toHaveAttribute('data-cf-tipo', 'previsto');
    // RITA nunca tiene vencimientos del sistema.
    await expect(page.locator('[data-cf-fuente="vencimientos"]')).toHaveCount(0);
    await expect(page.locator('[data-cf-concepto]')).toHaveCount(0);
    await page.locator('[data-cf-plegar="RS Personal"]').click();
    await expect(page.locator('[data-cf-plegar="RS Personal"]')).toHaveAttribute('aria-expanded', 'true');
    // H7-REAL-10: paga esporádica (dos en 12 meses): Excel de diciembre (7.000, 2.ª decena) frente al año anterior (7.000 en
    // la 3.ª): solo el Excel (antes, Excel + 1.166,67 de media: doble cómputo).
    await expect(celda(page, 'RS Personal|Paga extra|2026-12').locator('.cf-num')).toHaveText('−7.000');
    await expect(page.locator('[data-cf-tabla="RITA"] [data-cf-seccion="traspasos"]')).toBeVisible();
    await sinDesbordar(page, 1440);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_mes_rita.png'), fullPage: true });
    // Consolidado por meses (captura del informe).
    await page.locator('[data-cf-cuenta="CONSOLIDADO"]').click();
    await expect(page.locator('[data-cf-tabla="CONSOLIDADO"]')).toBeVisible();
    // Traspasos no compensados de las columnas visibles (agosto, septiembre y octubre).
    await expect(page.locator('[data-cf-traspasos-no-compensados] summary')).toHaveText('3 decenas con traspasos no compensados');
    // En «Mes» las marcas van al saldo de la peor decena (enero cierra en positivo, pero el 11–20 falta saldo).
    await expect(page.locator('[data-cf-marca="rojo"][data-columna="2027-01"]')).toHaveAttribute('data-decena', '2027-01-11');
    await expect(page.locator('[data-cf-marca="naranja"][data-columna="2026-12"]')).toHaveAttribute('data-decena', '2026-12-11');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_mes_consolidado.png'), fullPage: true });
  });

  test('desglose: vencimientos con enlace a la factura y aviso «factura ≠ Excel»; la media, por mes', async ({ page }) => {
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await page.locator('[data-cf-plegar="RS Proveedores"]').click();
    // H7-VENC-3 (corrección): ALLIANCE y COFARES de PIO en «RS Pago mayorista», como en el Excel real.
    await page.locator('[data-cf-plegar="RS Pago mayorista"]').click();
    // H7-VENC-2: manda la factura (472,22) sobre el Excel (520), con aviso. Por mes, lo conocido de noviembre (472,22) frente
    // a la media del mes (12.000): gana la media y la diferencia (11.527,78) va a 21–30/11.
    const alliance = celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-11');
    await expect(alliance).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(alliance.locator('[data-cf-marca-media]')).toHaveCount(0);
    await expect(alliance.locator('[data-cf-diferencia]')).toBeVisible();
    await expect(alliance.locator('[data-cf-diferencia]')).toHaveAttribute('title', /^Factura ≠ Excel: factura 472,22\s€, Excel 520,00\s€ \(diferencia 47,78\s€\)\. Cuenta la factura\.$/);
    await expect(alliance.locator('.cf-num')).toHaveText('−472');
    await expect(alliance.locator('[data-cf-alt]')).toHaveCount(0);
    await expect(celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-21').locator('.cf-num')).toHaveText('−11.528');
    await expect(celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-21').locator('[data-cf-marca-media]')).toBeVisible();
    await alliance.locator('button').click();
    const d = page.locator('[data-cf-desglose]');
    await expect(d).toBeVisible();
    await expect(d.locator('[data-cf-desglose-fuente="VENCIMIENTOS"]')).toBeVisible();
    await expect(d.locator('[data-cf-mes="media"]')).toHaveText('Noviembre de 2026: conocido (Excel, apunte o vencimientos) 472,22 € frente a la media del mes 12.000,00 € → gana la media: lo conocido en sus decenas y la diferencia 11.527,78 € en 21–30 nov 2026.');
    await expect(d.locator('[data-cf-factura-manda]')).toHaveText('Cuenta la factura: 472,22 €. Excel de esta decena: 520,00 € (no suma).');
    await expect(d.locator('[data-cf-comparacion="diferencia"]')).toHaveText('Factura ≠ Excel: factura 472,22 €, Excel 520,00 € (diferencia 47,78 €). Cuenta la factura.');
    await expect(d.locator('[data-cf-venc="90000000-0000-4000-8000-000000000002"]')).toContainText('472,22');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_desglose_vencimientos.png') });
    // Enlace a la factura.
    await d.locator('[data-cf-venc="90000000-0000-4000-8000-000000000002"] a').click();
    await expect(page).toHaveURL('/facturas/f0000000-0000-4000-8000-000000000002');
    await page.goBack();
    await expect(page).toHaveURL(/\/cashflow/);
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await expect(d).toHaveCount(0); // seguir el enlace cierra el desglose
    // Por concepto, cada uno con su cifra: 11–20/11 = «RS Pago mayorista» ALLIANCE 472,22 (factura) + COFARES 4.479,17;
    // «RS Proveedores» HEFAME 3.500 + LOGISTA 800. H7-REAL-10: DERMOFARMACIA y KENVUE (esporádicos: solo marzo) ya no
    // llevan 1/12 cada mes.
    await page.keyboard.press('Escape');
    const may = celda(page, 'RS Pago mayorista|*|2026-11-11');
    await expect(may.locator('.cf-num')).toHaveText('−4.951');
    await may.locator('button').click();
    await expect(d.locator('[data-cf-parte="vencimientos"]')).toHaveText('Vencimientos (ALLIANCE)');
    await expect(d.locator('[data-cf-parte="media-resto"]')).toHaveCount(0);
    await expect(d.locator('[data-cf-desglose-fuente="MEDIA"] .cf-desglose-cifra')).toHaveText(['−4.479,17 €']);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_desglose_vencimientos_resto.png') });
    await page.keyboard.press('Escape');
    await expect(celda(page, 'RS Proveedores|*|2026-11-11').locator('.cf-num')).toHaveText('−4.300');
    await expect(celda(page, 'RS Pago mayorista|*|2026-11-21').locator('[data-cf-marca-media]')).toBeVisible();
    // Media de TPV por posición de decena (H7-REAL-8: 12 meses, de 11–20/11/2025 a 11–20/10/2026), con su marca «m».
    const tpv = celda(page, 'RE Cobro TPV|*|2026-11-11');
    await expect(tpv).toHaveAttribute('data-cf-fuente', 'media');
    await expect(tpv.locator('[data-cf-marca-media]')).toHaveText('m');
    await expect(tpv.locator('[data-cf-alt]')).toHaveCount(0); // nada anotado en el Excel
    await tpv.locator('button').click();
    await expect(d.locator('[data-cf-media-ventana]')).toHaveText('Media de 12 meses (misma decena)');
    await expect(d.locator('[data-cf-regla="posicion"]')).toContainText('Media del concepto en la 2.ª decena del mes en los últimos 12 meses reales');
    await expect(d.locator('[data-cf-media] li')).toHaveCount(13);
    await expect(d.locator('[data-cf-media] li').first()).toContainText('11–20 nov 2025');
    await expect(d.locator('.cf-media-total')).toContainText('10.000,00 €');
    await expect(d.locator('[data-cf-no-suma]')).toHaveCount(0);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_desglose_media.png') });
    await page.keyboard.press('Escape');
    await expect(d).toHaveCount(0);
    // H7-REAL-10: TPV de Navidad: Excel 12.500 (21–31/12, sin marca «m») frente a la media del mes (30.000): gana la media;
    // la diferencia (17.500) en 1–10/12 (con «m»); 11–20/12, sin cifra (sin doble cómputo).
    await expect(celda(page, 'RE Cobro TPV|*|2026-12-21')).toHaveAttribute('data-cf-fuente', 'excel');
    await expect(celda(page, 'RE Cobro TPV|*|2026-12-21').locator('[data-cf-marca-media]')).toHaveCount(0);
    await page.locator('[data-cf-plegar="RE Cobro TPV"]').click();
    await expect(celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-01').locator('.cf-num')).toHaveText('17.500');
    await expect(celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-01').locator('[data-cf-marca-media]')).toBeVisible();
    await expect(celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-11')).toHaveAttribute('data-cf-tipo', 'vacia');
    await celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-21').locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await celda(page, 'RE Cobro TPV|TPV CaixaBank|2026-12-21').locator('button').click();
    await expect(d.locator('[data-cf-mes="media"]')).toHaveText('Diciembre de 2026: conocido (Excel, apunte o vencimientos) 12.500,00 € frente a la media del mes 30.000,00 € → gana la media: lo conocido en sus decenas y la diferencia 17.500,00 € en 1–10 dic 2026.');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_excel_frente_media_mes.png') });
    await page.keyboard.press('Escape');
    // «RS Modelo 303» de enero de 2027: el mismo mes del año anterior (marca «año»).
    await expect(celda(page, 'RS Modelo 303|*|2027-01-11').locator('[data-cf-marca-anio]')).toHaveText('año');
    await expect(celda(page, 'RS Modelo 303|*|2027-01-11').locator('[data-cf-marca-media]')).toHaveCount(0);
    await celda(page, 'RS Modelo 303|*|2027-01-11').locator('button').click();
    await expect(d.locator('[data-cf-regla="anio_anterior"]')).toBeVisible();
    await expect(d.locator('[data-cf-motivo="modelo"]')).toBeVisible();
    await expect(d.locator('[data-cf-media] li').first()).toContainText('11–20 ene 2026');
    await expect(d.locator('.cf-media-total')).toContainText('−8.500,00 €');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_desglose_modelo.png') });
    await page.keyboard.press('Escape');
  });

  test('H7-REAL-2: vista RITA con su efectivo (COBRO EFECTIU): real y previsto por media (captura)', async ({ page }) => {
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await expect(page.locator('[data-cf-tabla="RITA"]')).toBeVisible();
    await expect(page.locator('[data-cf-categoria="RE Cobro efectivo"]')).toBeVisible();
    await page.locator('[data-cf-plegar="RE Cobro efectivo"]').click();
    await expect(page.locator('[data-cf-concepto="COBRO EFECTIU"]')).toBeVisible();
    await expect(celda(page, 'RE Cobro efectivo|COBRO EFECTIU|2026-11-01')).toHaveAttribute('data-cf-tipo', 'real');
    await expect(celda(page, 'RE Cobro efectivo|COBRO EFECTIU|2026-11-11')).toContainText('1.200');
    await expect(celda(page, 'RE Cobro efectivo|*|2026-11-11').locator('[data-cf-marca-media]')).toBeVisible();
    await expect(page.locator('[data-cf-tabla="RITA"] [data-cf-traspasos-no-compensados]')).toHaveCount(0);
    await sinDesbordar(page, 1440);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_decenas_rita.png'), fullPage: true });
  });

  test('H7-REAL-9: sin selector «Media / Excel» (la regla aplica siempre); RITA: HEFAME anotado (Excel > media) y COFARES con su media en la misma decena', async ({ page }) => {
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await expect(saldo(page, '2026-11-11')).toHaveText('27.849'); // H7-VENC-2: factura ALLIANCE 472,22 en lugar del Excel 520
    await expect(page.locator('[data-cf-eleccion]')).toHaveCount(0);
    // Una elección antigua guardada en el navegador ya no cambia nada.
    await page.evaluate(() => { try { localStorage.setItem('cf.cashflow.eleccion.v1', JSON.stringify({ 'RE Cobro TPV': 'excel' })); } catch { /* nada */ } });
    await page.reload();
    await expect(saldo(page, '2026-11-11')).toHaveText('27.849'); // H7-VENC-2: factura ALLIANCE 472,22 en lugar del Excel 520
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await page.locator('[data-cf-plegar="RS Proveedores"]').click();
    // H7-REAL-10: HEFAME de diciembre: Excel 9.800 frente a la media del mes (6.000): el Excel; nada de media en 11–31/12.
    const hef = celda(page, 'RS Proveedores|HEFAME|2026-12-01');
    await expect(hef).toHaveAttribute('data-cf-fuente', 'excel');
    await expect(hef.locator('.cf-num')).toHaveText('−9.800');
    await expect(celda(page, 'RS Proveedores|HEFAME|2026-12-11')).toHaveAttribute('data-cf-tipo', 'vacia');
    // H7-REAL-12: COFARES de RITA, reclasificado a «RS Pago mayorista» (su media en la misma decena).
    await page.locator('[data-cf-plegar="RS Pago mayorista"]').click();
    const cof = celda(page, 'RS Pago mayorista|COFARES|2026-12-01');
    await expect(cof).toHaveAttribute('data-cf-fuente', 'media');
    await expect(cof).toContainText('−3.000');
    await expect(celda(page, 'RS Proveedores|*|2026-12-01')).toContainText('−9.800');
    await expect(celda(page, 'RS Pago mayorista|*|2026-12-01')).toContainText('−3.000');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_rita_excel_y_media.png') });
  });

  test('H7-REAL-10: conceptos esporádicos por el año anterior (marca «año» y popup) y concepto terminado (sin media; aviso gris)', async ({ page }) => {
    await page.locator('[data-cf-escala="mes"]').click();
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await expect(page.locator('[data-cf-leyenda-anio]')).toHaveText('año');
    await page.locator('[data-cf-plegar="RS Gastos generales"]').click();
    // Reparación de la cámara (un solo pago, 21–31/03/2026): marzo de 2027, el año anterior; ningún otro mes.
    const rep = celda(page, 'RS Gastos generales|Reparación cámara frigorífica|2027-03');
    await expect(rep.locator('.cf-num')).toHaveText('−6.000');
    await expect(rep.locator('[data-cf-marca-anio]')).toHaveAttribute('title', /^Año anterior: 21–31 mar 2026, −6\.000,00\s€$/);
    await expect(rep.locator('[data-cf-marca-media]')).toHaveCount(0);
    await expect(celda(page, 'RS Gastos generales|Reparación cámara frigorífica|2027-02')).toHaveAttribute('data-cf-tipo', 'vacia');
    // Terminado: sin cifra a futuro; en su bloque. H7-NAV-1 (Pío, 19/12/2026: visibilidad por todas las columnas): su real
    // de los meses pasados está en la tabla, así que la fila se muestra, con el futuro vacío.
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-concepto="Mantenimiento antiguo"]')).toHaveCount(1);
    await expect(celda(page, 'RS Gastos generales|Mantenimiento antiguo|2026-07')).toHaveAttribute('data-cf-tipo', 'real');
    await expect(celda(page, 'RS Gastos generales|Mantenimiento antiguo|2026-12')).toHaveAttribute('data-cf-tipo', 'vacia');
    await expect(page.locator('[data-cf-terminado="PIO|Mantenimiento antiguo"]')).toContainText('último movimiento 20/07/2026');
    await rep.locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await rep.locator('button').click();
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-motivo="esporadico"]')).toHaveText('Año anterior: concepto esporádico (movimiento en 1 mes de los últimos 12): la misma decena del mismo mes del año anterior, no la media.');
    await expect(d.locator('[data-cf-media] li').first()).toContainText('21–31 mar 2026');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_esporadico_anio_anterior.png') });
    await page.keyboard.press('Escape');
    // Paga extra de RITA (esporádica): Excel en la 2.ª decena frente al año anterior en la 3.ª: «cuenta lo conocido».
    await page.locator('[data-cf-escala="decenas"]').click();
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await page.locator('[data-cf-plegar="RS Personal"]').click();
    const pg = celda(page, 'RS Personal|Paga extra|2026-12-11');
    await expect(celda(page, 'RS Personal|Paga extra|2026-12-21')).toHaveAttribute('data-cf-tipo', 'vacia');
    await pg.locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await pg.locator('button').click();
    await expect(d.locator('[data-cf-mes="conocido"]')).toHaveText('Diciembre de 2026: conocido (Excel, apunte o vencimientos) 7.000,00 € frente al año anterior del mes 7.000,00 € → cuenta lo conocido; sin año anterior este mes.');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_paga_extra_sin_doble_computo.png') });
  });

  test('H7-REAL: saldo final con su desglose: E7 (banco − fórmulas, informativa) en PIO 21–31/10 y cuadre de control', async ({ page }) => {
    await page.locator('[data-cf-cuenta="PIO"]').click();
    const oct = page.locator('[data-cf-saldo="2026-10-21"]');
    await expect(oct.locator('[data-cf-dif-banco]')).toContainText('dif. banco');
    await expect(oct.locator('[data-cf-dif-banco]')).toContainText('35,20');
    await expect(page.locator('[data-cf-dif-banco]')).toHaveCount(1);
    await expect(page.locator('[data-cf-no-cuadra]')).toHaveCount(0);
    await page.locator('button:has([data-cf-saldo="2026-10-21"])').click();
    const d = page.locator('[data-cf-desglose="saldo"]');
    await expect(d).toBeVisible();
    await expect(d.locator('[data-cf-e7]')).toContainText('Diferencia banco − fórmulas');
    await expect(d.locator('[data-cf-e7]')).toContainText('35,20');
    await expect(d.locator('[data-cf-cuadre="cuadra"]')).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_desglose_saldo_e7.png') });
    await page.keyboard.press('Escape');
    await expect(d).toHaveCount(0);
    // Consolidado: el desglose del saldo trae las dos cuentas.
    await page.locator('[data-cf-cuenta="CONSOLIDADO"]').click();
    await page.locator('button:has([data-cf-saldo="2026-11-01"])').click();
    await expect(page.locator('[data-cf-desglose-saldo]')).toHaveCount(2);
    await expect(page.locator('[data-cf-desglose-saldo="RITA|2026-11-01"]')).toBeVisible();
  });

  test('H7-REAL-4/10: traspasos externos en el consolidado (sin media: el apunte o el Excel) y marca en el desglose; indicador de variación mensual y «Operativo (solo farmacia)» junto al gráfico', async ({ page }) => {
    // Indicador de control (consolidado): real de los últimos 12 meses frente a la prevista; H7-REAL-10: y lo que genera la
    // farmacia sola (sin no relacionadas ni traspasos).
    const ind = page.locator('[data-cf-indicador]');
    // H7-REAL-11: en tabla (filas Consolidado y Operativo; columnas Real y Previsto).
    await expect(ind.locator('caption')).toHaveText('Variación media mensual');
    await expect(ind.locator('[data-cf-indicador-fila="consolidado"] th')).toHaveText('Consolidado');
    await expect(ind.locator('[data-cf-variacion="real"] strong')).toHaveText(/€\/mes$/);
    await expect(ind.locator('[data-cf-variacion="prevista"] strong')).toHaveText(/€\/mes$/);
    await expect(ind.locator('[data-cf-operativo-titulo]')).toHaveText('Operativo (solo farmacia)');
    await expect(ind.locator('[data-cf-operativo="real"] strong')).toHaveText(/^\+[\d.]+,\d{2}\s€\/mes$/);
    await expect(ind.locator('[data-cf-operativo="prevista"] strong')).toHaveText(/^\+[\d.]+,\d{2}\s€\/mes$/);
    await ind.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await ind.screenshot({ path: join(CAPTURAS, 'pc1440_indicador_operativo.png') });
    // Consolidado: sección de traspasos externos (los internos siguen neutros).
    const t = page.locator('[data-cf-tabla="CONSOLIDADO"]');
    await expect(t.locator('[data-cf-seccion="traspasos_externos"]')).toBeVisible();
    await expect(t.locator('[data-cf-total="traspasos_externos"]')).toBeVisible();
    await expect(t.locator('[data-cf-traspasos-neutros]')).toBeVisible();
    await t.locator('[data-cf-plegar="RS Traspasos (externo)"]').click();
    await expect(t.locator('[data-cf-concepto="TRASPASO A FONDOS/VALORS"]')).toBeVisible();
    await expect(t.locator('[data-cf-concepto="La Caixa Rita"]')).toHaveCount(0);
    // H7-REAL-10: sin media: 1–10/12 vacío; 1–10/02/2027, el apunte de la semilla (2.000, manda sobre el Excel de 2.500).
    // H7-REAL-11: en el consolidado, cada concepto con su cuenta («· PIO»).
    await expect(celda(page, 'RS Traspasos (externo)|TRASPASO A FONDOS/VALORS · PIO|2026-12-01')).toHaveCount(0);
    const c = celda(page, 'RS Traspasos (externo)|TRASPASO A FONDOS/VALORS · PIO|2027-02-01');
    await expect(c.locator('.cf-num')).toHaveText('−2.000');
    await expect(c.locator('[data-cf-marca-media]')).toHaveCount(0);
    await c.locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await c.locator('button').click();
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-traspaso-externo]')).toContainText('Traspaso externo');
    await page.keyboard.press('Escape');
    // PIO: los internos en su sección (sin media); los externos, aparte.
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-seccion="traspasos"]')).toBeVisible();
    await expect(page.locator('[data-cf-tabla="PIO"] [data-cf-seccion="traspasos_externos"]')).toBeVisible();
    await expect(page.locator('[data-cf-eleccion]')).toHaveCount(0); // H7-REAL-9: sin selector «Media / Excel»
  });

  test('«Fuera de la previsión»: SL contada como cuenta fuera de la pantalla', async ({ page }) => {
    const f = page.locator('[data-cf-fuera]');
    await f.locator('summary').click();
    await expect(f.locator('[data-cf-fuera-item="cuentas-fuera"]')).toContainText('SL');
    await expect(f.locator('[data-cf-fuera-item="cuentas-fuera"]')).toContainText('sin filas en la importación vigente');
  });

  test('avisos y gráfico (captura)', async ({ page }) => {
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#cf-avisos').screenshot({ path: join(CAPTURAS, 'pc1440_avisos.png') });
    await page.locator('[data-cf-grafico]').screenshot({ path: join(CAPTURAS, 'pc1440_grafico.png') });
  });
});

// H7-REAL-5: la tabla se desplaza dentro de su marco: cabecera fija arriba y primera columna fija a la izquierda.
test.describe('Cabecera y primera columna fijas (1440 × 900)', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  for (const escala of ['decenas', 'mes'] as const) {
    test(`${escala}: tras desplazar la tabla en vertical la cabecera sigue a la vista; en horizontal, la primera columna (PIO, RITA y Consolidado)`, async ({ page }) => {
      test.slow(); // H7-VENC-3: 3 vistas con todo desplegado; con carga pasaba de 30 s.
      await entrar(page, '/cashflow');
      await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
      await page.locator(`[data-cf-escala="${escala}"]`).click();
      await expect(page.locator(`[data-cf-escala="${escala}"]`)).toHaveAttribute('aria-pressed', 'true');
      // H7-NAV-1: la primera a la vista al abrir (antes hay 12 meses pasados).
      const primera = escala === 'mes' ? '2026-08' : '2026-10-11';
      await expect.poll(() => primeraVisible(page)).toBe(primera);
      for (const vista of ['PIO', 'RITA', 'CONSOLIDADO'] as const) {
        await page.locator(`[data-cf-cuenta="${vista}"]`).click();
        const marco = page.locator('.cf-tabla-marco');
        await expect(page.locator(`[data-cf-tabla="${vista}"]`)).toBeVisible({ timeout: 15000 });
        // Desplegar todas las categorías: la tabla pasa de la altura del marco.
        const plegadas = page.locator('[data-cf-plegar][aria-expanded="false"]');
        for (let n = await plegadas.count(); n > 0; n = await plegadas.count()) await plegadas.first().click();
        // La página lleva el marco arriba de la ventana: cabe entero (altura ligada a la ventana).
        await marco.evaluate((el) => el.scrollIntoView({ block: 'start' }));
        const m = (await marco.boundingBox())!;
        expect(m.y).toBeGreaterThanOrEqual(-1);
        expect(m.y + m.height).toBeLessThanOrEqual(901);
        // Vertical.
        await marco.evaluate((el) => { el.scrollTop = 600; });
        expect(await marco.evaluate((el) => el.scrollTop)).toBeGreaterThan(0);
        const cab = (await page.locator(`[data-cf-columna="${primera}"]`).boundingBox())!;
        expect(cab.y).toBeGreaterThanOrEqual(m.y - 1);
        expect(cab.y + cab.height).toBeLessThanOrEqual(m.y + m.height);
        expect(cab.y - m.y).toBeLessThan(4); // pegada arriba del marco
        const esquina = (await page.locator('.cf-esquina').boundingBox())!;
        expect(Math.abs(esquina.y - m.y)).toBeLessThan(4);
        // La cabecera queda por encima de las filas (la esquina recibe el punto de su centro).
        expect(await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('thead'), [cab.x + cab.width / 2, cab.y + cab.height / 2])).toBe(true);
        if (vista === 'CONSOLIDADO') {
          await page.evaluate(() => document.fonts.ready);
          await page.screenshot({ path: join(CAPTURAS, `pc1440x900_tabla_fija_${escala}.png`) });
        }
        // Horizontal (H7-REAL-6: con la letra mayor ya se desplaza también a 1440 px; aquí, a 1000 px).
        await page.setViewportSize({ width: 1000, height: 900 });
        await marco.evaluate((el) => el.scrollIntoView({ block: 'start' }));
        const m2 = (await marco.boundingBox())!;
        await marco.evaluate((el) => { el.scrollLeft = 400; el.scrollTop = 300; });
        expect(await marco.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0);
        // En el borde izquierdo del marco, a media altura, sigue la primera columna (nombre de categoría o concepto).
        const izq = await page.evaluate(([x, y]) => {
          const th = document.elementFromPoint(x, y)?.closest('tbody th');
          const b = th?.getBoundingClientRect();
          return b ? { x: b.x, ancho: b.width } : null;
        }, [m2.x + 20, m2.y + m2.height / 2]);
        expect(izq).not.toBeNull();
        expect(Math.abs((izq as { x: number }).x - m2.x)).toBeLessThan(4);
        // Y la cabecera también (la esquina, encima de las dos).
        expect(await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('.cf-esquina'), [m2.x + 20, m2.y + 10])).toBe(true);
        if (vista === 'CONSOLIDADO') {
          await page.evaluate(() => document.fonts.ready);
          await page.screenshot({ path: join(CAPTURAS, `pc1000x900_tabla_fija_horizontal_${escala}.png`) });
        }
        await page.setViewportSize({ width: 1440, height: 900 });
        // El desglose de una cifra sigue abriéndose con la tabla desplazada.
        await marco.evaluate((el) => { el.scrollTop = 0; el.scrollLeft = 0; });
        const cifraBtn = page.locator('[data-cf-celda$="|*|' + (escala === 'mes' ? '2026-12' : '2026-12-01') + '"] button').first();
        await cifraBtn.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
        await cifraBtn.click();
        await expect(page.locator('[data-cf-desglose]')).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(page.locator('[data-cf-desglose]')).toHaveCount(0);
      }
    });
  }
});

// H7-REAL-6: números más grandes. Tamaños calculados por el navegador (no reglas CSS): las variables de estilos_cashflow.css.
test.describe('Letra de Cashflow (1440 × 900)', () => {
  test.use({ viewport: { width: 1440, height: 900 } });
  type Estilo = { tam: number; peso: number; tabular: boolean; alin: string };
  const estilo = (page: Page, sel: string) => page.locator(sel).first().evaluate((el): Estilo => {
    const s = getComputedStyle(el);
    return { tam: parseFloat(s.fontSize), peso: Number(s.fontWeight), tabular: s.fontVariantNumeric.includes('tabular-nums'), alin: s.textAlign };
  });

  for (const escala of ['decenas', 'mes'] as const) {
    test(`${escala}: tamaños de tabla, gráfico, indicador y avisos en PIO, RITA y Consolidado; a 1440 px, scroll horizontal con la primera columna fija`, async ({ page }) => {
      test.slow(); // H7-VENC-3: 3 vistas con todo desplegado; con carga pasaba de 30 s.
      await entrar(page, '/cashflow');
      await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
      await page.locator(`[data-cf-escala="${escala}"]`).click();
      await expect(page.locator(`[data-cf-escala="${escala}"]`)).toHaveAttribute('aria-pressed', 'true');
      for (const vista of ['PIO', 'RITA', 'CONSOLIDADO'] as const) {
        await page.locator(`[data-cf-cuenta="${vista}"]`).click();
        const t = page.locator(`[data-cf-tabla="${vista}"]`);
        await expect(t).toBeVisible({ timeout: 15000 });
        const plegadas = page.locator('[data-cf-plegar][aria-expanded="false"]');
        for (let n = await plegadas.count(); n > 0; n = await plegadas.count()) await plegadas.first().click();
        // Cifras y nombres de concepto: 15 px; cifras tabulares, a la derecha.
        const cifra = await estilo(page, `[data-cf-tabla="${vista}"] .cf-concepto .cf-c .cf-num`);
        expect(cifra.tam).toBe(15);
        expect(cifra.tabular).toBe(true);
        expect(await estilo(page, `[data-cf-tabla="${vista}"] .cf-concepto .cf-c`).then((e) => e.alin)).toBe('right');
        expect((await estilo(page, `[data-cf-tabla="${vista}"] .cf-concepto-nombre`)).tam).toBe(15);
        expect((await estilo(page, `[data-cf-tabla="${vista}"] .cf-categoria .cf-num`)).tam).toBe(15);
        // Totales 16 px en negrita; saldo final 18 px en negrita.
        for (const tot of ['entradas', 'salidas', 'farmacia']) {
          const e = await estilo(page, `[data-cf-tabla="${vista}"] [data-cf-total="${tot}"] td .cf-num`);
          expect(e.tam).toBe(16);
          expect(e.peso).toBeGreaterThanOrEqual(700);
          expect(e.alin).toBe('right');
          expect((await estilo(page, `[data-cf-tabla="${vista}"] [data-cf-total="${tot}"] th`)).tam).toBe(16);
        }
        if (await t.locator('[data-cf-total="no_relacionadas"]').count()) expect((await estilo(page, `[data-cf-tabla="${vista}"] [data-cf-total="no_relacionadas"] td .cf-num`)).tam).toBe(16);
        if (await t.locator('[data-cf-total="traspasos_externos"]').count()) expect((await estilo(page, `[data-cf-tabla="${vista}"] [data-cf-total="traspasos_externos"] td .cf-num`)).tam).toBe(16);
        const s = await estilo(page, `[data-cf-tabla="${vista}"] [data-cf-saldo] .cf-num`);
        expect(s.tam).toBe(18);
        expect(s.peso).toBeGreaterThanOrEqual(700);
        expect(s.tabular).toBe(true);
        // Cabecera: decena o mes 15 px; año y Real/Previsto 13 px.
        expect((await estilo(page, `[data-cf-tabla="${vista}"] .cf-col-texto`)).tam).toBe(15);
        expect((await estilo(page, `[data-cf-tabla="${vista}"] .cf-col-anio`)).tam).toBe(13);
        expect((await estilo(page, `[data-cf-tabla="${vista}"] .cf-col-tipo`)).tam).toBe(13);
        // Secundarios: nunca por debajo de 12 px.
        for (const sel of ['.cf-sub', '.cf-marca-media', '.cf-marca-anio', '.cf-dif', '.cf-eleccion button', '.cf-esquina', '.cf-seccion th']) {
          const n = await t.locator(sel).count();
          for (let i = 0; i < n; i++) expect(await t.locator(sel).nth(i).evaluate((el) => parseFloat(getComputedStyle(el).fontSize))).toBeGreaterThanOrEqual(12);
        }
        // Gráfico: 14 px en pantalla (el dibujo va a 1 unidad = 1 px), leyenda 14 px.
        const g = page.locator('[data-cf-grafico]');
        const escalaSvg = await g.locator('svg').evaluate((el) => (el as SVGSVGElement).getBoundingClientRect().width / (el as SVGSVGElement).viewBox.baseVal.width);
        expect(Math.abs(escalaSvg - 1)).toBeLessThan(0.02);
        expect((await estilo(page, '[data-cf-grafico] .cf-eje')).tam).toBe(14);
        expect((await estilo(page, '[data-cf-grafico] .cf-leyenda')).tam).toBe(14);
        if (await g.locator('.cf-etiqueta').count()) expect((await estilo(page, '[data-cf-grafico] .cf-etiqueta')).tam).toBe(14);
        // Indicador 16 px, cifras en negrita; avisos de saldo 15 px.
        expect((await estilo(page, '[data-cf-indicador]')).tam).toBe(16);
        expect((await estilo(page, '[data-cf-indicador] strong')).peso).toBeGreaterThanOrEqual(700);
        expect((await estilo(page, '#cf-avisos .cf-aviso')).tam).toBe(15);
        // A 1440 px la tabla ya no cabe a lo ancho: se desplaza dentro de su marco, nunca la página.
        await sinDesbordar(page, 1440);
        const marco = page.locator('.cf-tabla-marco');
        const anchos = await marco.evaluate((el) => ({ total: el.scrollWidth, visible: el.clientWidth }));
        expect(anchos.total).toBeGreaterThan(anchos.visible);
        await marco.evaluate((el) => el.scrollIntoView({ block: 'start' }));
        await marco.evaluate((el) => { el.scrollLeft = el.scrollWidth; el.scrollTop = 0; });
        const m = (await marco.boundingBox())!;
        // A la altura de una fila de categoría (no de una de sección, que ocupa todo el ancho).
        const fila = (await page.locator(`[data-cf-tabla="${vista}"] .cf-categoria th`).nth(1).boundingBox())!;
        const izq = await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.closest('tbody th')?.getBoundingClientRect().x ?? null, [m.x + 20, fila.y + fila.height / 2]);
        expect(izq).not.toBeNull();
        expect(Math.abs((izq as number) - m.x)).toBeLessThan(4);
        // El desglose sigue abriéndose.
        const btn = page.locator(`[data-cf-tabla="${vista}"] [data-cf-celda$="|*|${escala === 'mes' ? '2026-12' : '2026-12-01'}"] button`).first();
        await btn.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
        await btn.click();
        await expect(page.locator('[data-cf-desglose]')).toBeVisible();
        await page.keyboard.press('Escape');
        await marco.evaluate((el) => { el.scrollLeft = 0; el.scrollTop = 0; });
      }
      // Capturas (consolidado): tabla a 1440 × 900 y, en decenas, gráfico con indicador y tabla a 1000 × 900 desplazada.
      const marco = page.locator('.cf-tabla-marco');
      await marco.evaluate((el) => el.scrollIntoView({ block: 'start' }));
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: join(CAPTURAS, `pc1440x900_letra_tabla_${escala}.png`) });
      if (escala === 'decenas') {
        await page.mouse.move(0, 0);
        await page.locator('section[aria-labelledby="t-cf-grafico"]').scrollIntoViewIfNeeded();
        await page.mouse.move(0, 0);
        await page.locator('section[aria-labelledby="t-cf-grafico"]').screenshot({ path: join(CAPTURAS, 'pc1440x900_letra_grafico_indicador.png') });
        await page.setViewportSize({ width: 1000, height: 900 });
        await marco.evaluate((el) => el.scrollIntoView({ block: 'start' }));
        await marco.evaluate((el) => { el.scrollLeft = 500; el.scrollTop = 200; });
        expect(await marco.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0);
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({ path: join(CAPTURAS, 'pc1000x900_letra_tabla_horizontal.png') });
      }
    });
  }
});

test.describe('Móvil 390', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  test('sin desbordar la página: la tabla se desplaza dentro de su marco', async ({ page }) => {
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await sinDesbordar(page, 390);
    const marco = await page.locator('.cf-tabla-marco').boundingBox();
    expect(marco && marco.x >= 0 && marco.x + marco.width <= 390).toBe(true);
    const g = await page.locator('[data-cf-grafico] svg').boundingBox();
    expect(g && g.x >= 0 && g.x + g.width <= 390).toBe(true);
    await page.locator('[data-cf-escala="mes"]').click();
    await sinDesbordar(page, 390);
    await page.locator('[data-cf-escala="decenas"]').click();
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'movil390_cashflow.png'), fullPage: true });
    // Desglose en móvil: ocupa el ancho sin desbordar.
    await page.locator('[data-cf-saldo-actual]').first().scrollIntoViewIfNeeded();
    await page.locator('[data-cf-celda^="RS Proveedores|*|2026-11-11"] button').click();
    await expect(page.locator('[data-cf-desglose]')).toBeVisible();
    await sinDesbordar(page, 390);
    await page.screenshot({ path: join(CAPTURAS, 'movil390_desglose.png') });
  });
});

// H7-REAL: la respuesta de FIXTURES (forma del contrato final) modificada en el navegador como la daría REAL. Nunca datos reales.
type Dto = { modo: string; importaciones: Record<string, unknown>[]; importes: unknown[]; saldos: Record<string, unknown>[] };
const ERROR_POSTERIOR = {
  importacion_id: 'c7000000-0000-4000-8000-000000000003', archivo_nombre: 'Cashflow 2026.xlsx', origen: 'NOCHE', estado: 'ERROR',
  detalle_error: 'HOJA_NO_ENCONTRADA:RITA', filas: null, importado_at: '2026-11-16T02:00:00.000Z', vigente: false,
};
async function simularReal(page: Page, cambiar: (j: Dto) => void) {
  await page.route('**/api/cashflow', async (r) => {
    const res = await r.fetch();
    const j = (await res.json()) as Dto;
    j.modo = 'REAL';
    cambiar(j);
    await r.fulfill({ response: res, json: j });
  });
}

// H7-REAL-7: equivalencias de concepto. Los alias de los fixtures están en 03/2026 (fuera de las columnas): aquí la
// respuesta de FIXTURES se modifica en el navegador para ponerlos en una decena visible (11–20/10/2026), con un cobro
// que compensa el cuadre. Nunca datos reales.
test.describe('Equivalencias de concepto (1440 × 900)', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('JNTL CONSUMER… + JHONSON & JHONSON en la misma decena: una fila KENVUE con la suma; el popup dice qué incluye', async ({ page }) => {
    await page.route('**/api/cashflow', async (r) => {
      const res = await r.fetch();
      const j = (await res.json()) as { importes: Record<string, unknown>[] };
      const base = j.importes.find((f) => f.cuenta === 'PIO' && f.decena_inicio === '2026-10-11') as Record<string, unknown>;
      const mas = (id: string, categoria: string, concepto: string, importe: number) => ({ ...base, id, categoria, concepto, importe });
      j.importes.push(mas('e2e-1', 'RS Proveedores', 'JNTL CONSUMER (ORALDINE) S.L.', 300), mas('e2e-2', 'RS Proveedores', 'JHONSON & JHONSON', 200),
        mas('e2e-3', 'RE Otros cobros', 'Compensación de la prueba', 500));
      await r.fulfill({ response: res, json: j });
    });
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await page.locator('[data-cf-cuenta="PIO"]').click();
    const t = page.locator('[data-cf-tabla="PIO"]');
    await t.locator('[data-cf-plegar="RS Proveedores"]').click();
    await expect(t.locator('[data-cf-concepto="KENVUE"]')).toHaveCount(1);
    await expect(t.locator('[data-cf-concepto^="JNTL"], [data-cf-concepto^="JHONSON"]')).toHaveCount(0);
    const c = celda(page, 'RS Proveedores|KENVUE|2026-10-11');
    await expect(c).toContainText('−500');
    await c.locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await c.locator('button').click();
    const inc = page.locator('[data-cf-desglose] [data-cf-incluye]');
    await expect(inc).toHaveText('Incluye: JHONSON & JHONSON, JNTL CONSUMER (ORALDINE) S.L. (mismo proveedor en el Excel con otro nombre).');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_kenvue_incluye.png') });
  });
});

// H7-VENC-2: la factura manda también si es mayor que el Excel. El vencimiento ALLIANCE de 11–20/11 (472,22) sube a
// 7.000 € en la respuesta de FIXTURES, modificada en el navegador. Nunca datos reales.
test.describe('Factura mayor que el Excel (1440 × 900)', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('factura (7.000) frente al Excel (520) en su decena: manda la factura con aviso; la media del mes (12.000), por mes', async ({ page }) => {
    await page.route('**/api/cashflow', async (r) => {
      const res = await r.fetch();
      const j = (await res.json()) as { vencimientos: Record<string, unknown>[] };
      for (const v of j.vencimientos) if (v.vencimiento_id === '90000000-0000-4000-8000-000000000002') v.importe = 7000;
      await r.fulfill({ response: res, json: j });
    });
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await page.locator('[data-cf-plegar="RS Pago mayorista"]').click();
    const c = celda(page, 'RS Pago mayorista|ALLIANCE|2026-11-11');
    await expect(c).toHaveAttribute('data-cf-fuente', 'vencimientos');
    await expect(c).toContainText('−7.000');
    await c.locator('button').evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await c.locator('button').click();
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-factura-manda]')).toHaveText('Cuenta la factura: 7.000,00 €. Excel de esta decena: 520,00 € (no suma).');
    await expect(d.locator('[data-cf-comparacion="diferencia"]')).toHaveText('Factura ≠ Excel: factura 7.000,00 €, Excel 520,00 € (diferencia 6.480,00 €). Cuenta la factura.');
    await expect(d.locator('[data-cf-mes="media"]')).toContainText('conocido (Excel, apunte o vencimientos) 7.000,00 € frente a la media del mes 12.000,00 €');
    await expect(d.locator('[data-cf-mes="media"]')).toContainText('la diferencia 5.000,00 € en 21–30 nov 2026');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_venc_ganan_excel.png') });
  });
});

test.describe('REAL simulado', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('sin importación vigente (solo una ERROR): «Todavía no hay datos importados», aviso gris con su fecha y detalle, sin cifras ni 503', async ({ page }) => {
    await simularReal(page, (j) => { j.importaciones = [ERROR_POSTERIOR]; j.importes = []; j.saldos = []; });
    await entrar(page, '/cashflow');
    const p = page.locator('[data-cf-sin-datos]');
    await expect(p).toBeVisible();
    await expect(p.getByRole('heading')).toHaveText('Todavía no hay datos importados');
    const g = page.locator('[data-cf-aviso="gris"][data-codigo="IMPORTACION_FALLIDA"]');
    await expect(g).toContainText('La última importación del Excel falló');
    await expect(g).toContainText('16/11/2026');
    await expect(g.locator('[data-cf-detalle-error]')).toHaveText('HOJA_NO_ENCONTRADA:RITA');
    await expect(g).toContainText('No hay ninguna importación vigente');
    await expect(page.locator('[data-cf-aviso="gris"]')).toHaveCount(1);
    await expect(page.locator('[data-cf-tabla]')).toHaveCount(0);
    await expect(page.locator('[data-cf-resumen]')).toHaveCount(0);
    await expect(page.locator('[data-banner-cashflow]')).toHaveCount(0);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_real_sin_datos.png') });
  });

  test('ERROR posterior a la vigente y decena que no cuadra: avisos grises; se sigue mostrando la vigente; «no cuadra» en el saldo y su desglose', async ({ page }) => {
    await simularReal(page, (j) => {
      j.importaciones = [ERROR_POSTERIOR, ...j.importaciones];
      const s = j.saldos.find((x) => x.cuenta === 'PIO' && x.decena_inicio === '2026-11-11')!;
      s.saldo_formulas = Math.round(((s.saldo_formulas as number) + 10) * 100) / 100;
    });
    await entrar(page, '/cashflow');
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    const fallida = page.locator('[data-cf-aviso="gris"][data-codigo="IMPORTACION_FALLIDA"]');
    await expect(fallida).toContainText('Se siguen mostrando los datos de la vigente');
    await expect(fallida.locator('[data-cf-detalle-error]')).toHaveText('HOJA_NO_ENCONTRADA:RITA');
    const cuadre = page.locator('[data-cf-aviso="gris"][data-codigo="IMPORTACION_NO_CUADRA"]');
    await expect(cuadre).toHaveCount(1);
    await expect(cuadre).toContainText('Datos de la importación no cuadran en PIO, 11–20 nov 2026');
    // La vigente se sigue usando: mismos saldos que en FIXTURES (no se recalcula nada).
    await expect(page.locator('[data-cf-saldo-actual="PIO"] .cf-ficha-cifra')).toHaveText('25.000,00 €');
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await expect(saldo(page, '2026-11-11')).toHaveText('27.849'); // H7-VENC-2: factura ALLIANCE 472,22 en lugar del Excel 520
    await expect(page.locator('[data-cf-saldo="2026-11-11"] [data-cf-no-cuadra]')).toHaveText('no cuadra');
    await page.locator('button:has([data-cf-saldo="2026-11-11"])').click();
    const d = page.locator('[data-cf-desglose="saldo"]');
    await expect(d.locator('[data-cf-cuadre="no-cuadra"]')).toBeVisible();
    await expect(d.locator('[data-cf-no-cuadra-detalle]')).toContainText('10,00');
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_real_no_cuadra.png') });
    await page.keyboard.press('Escape');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_real_avisos_grises.png') });
  });
});
