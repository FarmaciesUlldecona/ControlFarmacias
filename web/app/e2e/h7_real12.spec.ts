// H7-REAL-12 (decisiones de Pío, 03/12/2026): conceptos siempre visibles (RITA «Bizum», hueco en «RE Bizum (cobro)»;
// PIO «LIQUIDACIÓ COLEGI PIO» en «RE Cobro SOE», en el Excel sin cifras), casilla «Mostrar conceptos vacíos» (recordada en el navegador),
// COFARES de RITA reclasificado a «Pago mayorista» con el saldo idéntico, bajas de DERMOFARMACIA y «Sueldo titular» y
// sección «Apuntes manuales» plegada por defecto (recordada; las sugerencias siguen en el desglose de la celda). Solo
// FIXTURES; la sugerencia, con la respuesta de FIXTURES modificada en el navegador (nunca datos reales).
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { calcularCashflow, type CashflowDTO } from '../server/cashflow/cashflow.ts';
import { apuntesMotor } from '../server/cashflow/apuntes.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const celda = (page: Page, clave: string) => page.locator(`[data-cf-celda="${clave}"]`);
const fila = (page: Page, concepto: string) => page.locator(`tr[data-cf-concepto="${concepto}"]`);
const ENTERO = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0, useGrouping: 'always' });
const cifra = (v: number) => ENTERO.format(Math.round(v) === 0 ? 0 : v).replace('-', '−');
async function abrir(page: Page, cuenta?: 'PIO' | 'RITA', escala?: 'mes') {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  if (escala) await page.locator('[data-cf-escala="mes"]').click();
  if (cuenta) {
    await page.locator(`[data-cf-cuenta="${cuenta}"]`).click();
    // H7-VENC-3: esperar a que se pinte la tabla de la cuenta (con carga, más de 5 s); antes se buscaba en el consolidado.
    await expect(page.locator(`[data-cf-tabla="${cuenta}"]`)).toBeVisible({ timeout: 15000 });
  }
}
async function desplegar(page: Page, categoria: string) {
  const b = page.locator(`[data-cf-plegar="${categoria}"]`);
  if ((await b.getAttribute('aria-expanded')) === 'false') await b.click();
}
async function pulsar(page: Page, clave: string) {
  const b = celda(page, clave).locator('button');
  await b.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
  await b.click();
  await expect(page.locator('[data-cf-desglose]')).toBeVisible();
}
async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('siempre visibles: RITA «Bizum» (hueco: no está en el Excel; el apunte lo crea como concepto nuevo) y PIO «LIQUIDACIÓ COLEGI PIO» sin cifras', async ({ page }) => {
    await abrir(page, 'RITA');
    await desplegar(page, 'RE Bizum (cobro)');
    const biz = fila(page, 'Bizum');
    await expect(biz).toHaveAttribute('data-cf-siempre-visible', 'hueco');
    await expect(biz.locator('[data-cf-hueco-etiqueta]')).toHaveText(' (sin datos en el Excel)');
    // Sin ninguna cifra: todas sus celdas vacías (el total de la categoría no cambia).
    await expect(biz.locator('td:not(.vacia)')).toHaveCount(0);
    await capturar(page, 'pc1440_real12_bizum_hueco.png');
    // Celda futura: panel de apunte con «Bizum» como concepto nuevo.
    await pulsar(page, 'RE Bizum (cobro)|Bizum|2026-12-11');
    const d = page.locator('[data-cf-desglose]');
    await expect(d.locator('[data-cf-hueco-nota]')).toContainText('Bizum no está en el Excel importado: se muestra siempre (decisión de Pío, 03/12/2026)');
    const f = d.locator('[data-ap-panel] [data-ap-form="celda"]');
    await expect(f.locator('[data-ap-fijo]')).toContainText('RITA · RE Bizum (cobro) · Bizum');
    await expect(f.locator('[data-ap-fijo-nuevo]')).toHaveText(' (concepto nuevo: se crea al guardar)');
    await f.locator('[data-ap-campo="importe"]').fill('140');
    await f.locator('[data-ap-campo="fecha"]').fill('2026-12-15');
    await f.locator('[data-ap-campo="nota"]').fill('Bizum de clientes (e2e-12)');
    await capturar(page, 'pc1440_real12_bizum_apunte.png');
    await f.locator('[data-ap-guardar]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte manual guardado.');
    // Ya es un concepto (nuevo) con su apunte: sigue visible, ya no es un hueco.
    await desplegar(page, 'RE Bizum (cobro)');
    await expect(biz).toHaveAttribute('data-cf-siempre-visible', 'excel');
    await expect(celda(page, 'RE Bizum (cobro)|Bizum|2026-12-11').locator('.cf-num')).toHaveText('140');
    await expect(celda(page, 'RE Bizum (cobro)|Bizum|2026-12-11').locator('[data-cf-marca-apunte]')).toBeVisible();
    // Se anula el apunte (el concepto nuevo queda, sin cifras: sigue visible).
    await page.locator('[data-ap-plegar]').click();
    const s = page.locator('[data-ap-seccion] [data-ap-suelto]', { hasText: 'Bizum de clientes (e2e-12)' });
    await s.locator('[data-ap-anular]').click();
    await s.locator('[data-ap-motivo]').fill('Fin de la prueba');
    await s.locator('[data-ap-confirmar-anular]').click();
    await expect(page.locator('[data-ap-aviso-ok]')).toHaveText('Apunte anulado.');
    await page.locator('[data-ap-plegar]').click(); // vuelve a plegada (preferencia de este navegador)
    await desplegar(page, 'RE Bizum (cobro)');
    await expect(biz).toHaveAttribute('data-cf-siempre-visible', 'excel');
    await expect(celda(page, 'RE Bizum (cobro)|Bizum|2026-12-11')).toHaveAttribute('data-cf-tipo', 'vacia');
    // PIO: el concepto está en el Excel (un cobro de 10/2025) y no tiene cifras en el horizonte: visible igualmente.
    await page.locator('[data-cf-cuenta="PIO"]').click();
    await desplegar(page, 'RE Cobro SOE');
    const bon = fila(page, 'LIQUIDACIÓ COLEGI PIO');
    await expect(bon).toHaveAttribute('data-cf-siempre-visible', 'excel');
    await expect(bon.locator('[data-cf-hueco-etiqueta]')).toHaveCount(0);
    // H7-NAV-1: sin ninguna cifra real; en las columnas pasadas puede llevar solo su previsión reconstruida («—»).
    await expect(bon.locator('td:not(.vacia):not(.con-prev)')).toHaveCount(0);
  });

  test('«Mostrar conceptos vacíos»: desmarcada por defecto; muestra los conceptos sin cifras; recordada al recargar', async ({ page }) => {
    await abrir(page, 'RITA');
    const casilla = page.locator('[data-cf-mostrar-vacios]');
    await expect(casilla).not.toBeChecked();
    await expect(casilla.locator('xpath=..')).toHaveText('Mostrar conceptos vacíos');
    await desplegar(page, 'RE Bizum (cobro)');
    // «Cobros app mòbil» (un cobro de 10/2025, antes de los 12 meses de la tabla, H7-NAV-1) no tiene cifras en las
    // columnas: oculto. Su previsión reconstruida de las columnas pasadas no cuenta (Pío, 19/12/2026).
    await expect(fila(page, 'Cobros app mòbil')).toHaveCount(0);
    await casilla.check();
    await expect(fila(page, 'Cobros app mòbil')).toHaveCount(1);
    await expect(fila(page, 'Cobros app mòbil').locator('td:not(.vacia):not(.con-prev)')).toHaveCount(0);
    await page.locator('.cf-controles').evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await capturar(page, 'pc1440_real12_conceptos_vacios.png');
    await page.reload();
    await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
    await expect(page.locator('[data-cf-mostrar-vacios]')).toBeChecked();
    await expect(page.locator('[data-cf-tabla="RITA"]')).toBeVisible({ timeout: 15000 });
    await desplegar(page, 'RE Bizum (cobro)');
    await expect(fila(page, 'Cobros app mòbil')).toHaveCount(1);
    await page.locator('[data-cf-mostrar-vacios]').uncheck();
    await expect(fila(page, 'Cobros app mòbil')).toHaveCount(0);
    await page.reload();
    await expect(page.locator('[data-cf-mostrar-vacios]')).not.toBeChecked();
  });

  test('reclasificación: COFARES de RITA en «Pago mayorista» (real, media y desglose con la cita); saldo final idéntico a sin reclasificar', async ({ page }) => {
    await abrir(page, 'RITA');
    await expect(page.locator('[data-cf-plegar="RS Pago proveedores"]')).toHaveCount(0); // solo tenía COFARES
    await desplegar(page, 'RS Pago mayorista');
    await expect(page.locator('[data-cf-plegar="RS Pago mayorista"]')).toHaveText(/Pago mayorista/);
    const cof = fila(page, 'COFARES');
    await expect(cof).toHaveAttribute('data-cf-reclasificado', 'RS Pago proveedores');
    await expect(cof.locator('.cf-concepto-nombre')).toHaveAttribute('title', 'COFARES · Reclasificado desde «RS Pago proveedores» (decisión de Pío, 03/12/2026)');
    await expect(celda(page, 'RS Pago mayorista|COFARES|2026-11-01')).toHaveAttribute('data-cf-tipo', 'real');
    await expect(celda(page, 'RS Pago mayorista|COFARES|2026-12-01')).toHaveAttribute('data-cf-fuente', 'media');
    await expect(celda(page, 'RS Pago mayorista|COFARES|2026-12-01')).toContainText('−3.000');
    await pulsar(page, 'RS Pago mayorista|COFARES|2026-12-01');
    await expect(page.locator('[data-cf-reclasificado-nota]')).toHaveText('Reclasificado desde «RS Pago proveedores» (decisión de Pío, 03/12/2026): real, Excel, media, apuntes y vencimientos van en esta categoría; el saldo no cambia.');
    // El panel de apunte guarda con la categoría del Excel (la de la plantilla).
    await expect(page.locator('[data-ap-panel] [data-ap-fijo]')).toContainText('RITA · RS Pago proveedores · COFARES');
    await capturar(page, 'pc1440_real12_cofares_pago_mayorista.png');
    await page.keyboard.press('Escape');
    // Saldo final de RITA y del consolidado = el del mismo cálculo sin la reclasificación (con los apuntes de la semilla).
    const dto = await page.evaluate(() => fetch('/api/cashflow').then((r) => r.json())) as CashflowDTO;
    const sin = calcularCashflow({ ...dto, apuntes_manuales: apuntesMotor(dto.previsiones), conceptos_nuevos: dto.previsiones.conceptos, tablas: { reclasificaciones: [] } });
    for (const d of ['2026-11-21', '2026-12-11', '2027-01-11', '2027-03-21']) {
      await expect(page.locator(`[data-cf-saldo="${d}"] .cf-num`)).toHaveText(cifra(sin.vistas.RITA.decenas[d].saldo as number));
    }
    await page.locator('[data-cf-cuenta="CONSOLIDADO"]').click();
    for (const d of ['2026-12-11', '2027-03-21']) {
      await expect(page.locator(`[data-cf-saldo="${d}"] .cf-num`)).toHaveText(cifra(sin.vistas.CONSOLIDADO.decenas[d].saldo as number));
    }
  });

  test('bajas nuevas: «Sueldo titular» (toda la categoría; su Excel no cuenta) y DERMOFARMACIA de PIO (sin año anterior); RITA, dos nombres: no se aplica', async ({ page }) => {
    await abrir(page, 'PIO');
    await desplegar(page, 'RS Sueldo titular');
    const st = fila(page, 'Sueldo titular');
    await expect(st.locator('[data-cf-baja-etiqueta]')).toHaveText(' (baja)');
    await expect(celda(page, 'RS Sueldo titular|Sueldo titular|2026-12-21')).toHaveAttribute('data-cf-tipo', 'vacia');
    await expect(st.locator('td:not(.vacia)')).toHaveCount(0); // ninguna cifra (el Excel de diciembre y enero no cuenta)
    await pulsar(page, 'RS Sueldo titular|Sueldo titular|2026-12-21');
    const b = page.locator('[data-cf-baja]');
    await expect(b).toContainText('Dado de baja desde 01/12/2026 (decisión de Pío, 03/12/2026): sin media, Excel ni año anterior');
    await expect(b.locator('[data-cf-baja-excel]')).toHaveText('−3.000,00 €');
    await capturar(page, 'pc1440_real12_baja_sueldo_titular.png');
    await page.keyboard.press('Escape');
    // DERMOFARMACIA de PIO (un solo nombre, con DERMOPHARMACIE fusionado): marzo de 2027 sin el año anterior (antes −200).
    // H7-NAV-1 (Pío, 19/12/2026): con su real de los meses pasados en la tabla, la fila sale sin «Mostrar conceptos
    // vacíos», con su «(baja)».
    await page.locator('[data-cf-escala="mes"]').click();
    await desplegar(page, 'RS Proveedores');
    const dermo = fila(page, 'DERMOFARMACIA PERFUMERIA SL');
    await expect(dermo).toHaveCount(1);
    await page.locator('[data-cf-mostrar-vacios]').check();
    await expect(dermo.locator('[data-cf-baja-etiqueta]')).toHaveText(' (baja)');
    await expect(celda(page, 'RS Proveedores|DERMOFARMACIA PERFUMERIA SL|2027-03')).toHaveAttribute('data-cf-tipo', 'vacia');
    await expect(celda(page, 'RS Proveedores|KENVUE|2027-03').locator('.cf-num')).toHaveText('−500'); // KENVUE sigue con su año anterior
    // RITA: dos nombres DERMOFARMACIA distintos: la baja no se aplica (falla cerrado; check:real lo cuenta).
    await page.locator('[data-cf-cuenta="RITA"]').click();
    await desplegar(page, 'RS Proveedores');
    await expect(fila(page, 'DERMOFARMACIA PERFUMERIA SL').locator('[data-cf-baja-etiqueta]')).toHaveCount(0);
    await expect(fila(page, 'DERMOFARMACIA PERFUMES BCN').locator('[data-cf-baja-etiqueta]')).toHaveCount(0);
  });

  test('«Apuntes manuales»: plegada por defecto con el recuento en el título; desplegada y plegada, recordada al recargar; la sugerencia sigue en el desglose de la celda', async ({ page }) => {
    // Un apunte de PIO que coincide con la factura de ALLIANCE (±5 %, misma decena), en la respuesta de FIXTURES
    // modificada en el navegador (sin escribir nada): solo para ver la sugerencia con la sección plegada.
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      dto.previsiones.apuntes = [...dto.previsiones.apuntes.map((a) => ({ ...a, sustituido_factura_id: null, sustituido_vencimiento_orden: null })), {
        id: 'e7a00000-0000-4000-8000-0000000012e2', cuenta: 'PIO', farmacia: 'PIO', categoria: 'RS Pago mayorista', autor: 'Marc', creado_at: '2026-11-16T09:00:00.000Z',
        anulado: false, anulado_por: null, anulado_at: null, motivo_anulacion: null, fecha: '2026-11-15', concepto: 'ALLIANCE', importe: 460,
        nota: 'Pedido Alliance (e2e-12)', recurrente_id: null, fecha_ocurrencia: null, sustituido_factura_id: null, sustituido_vencimiento_orden: null,
      }];
      await route.fulfill({ response: r, json: dto });
    });
    await abrir(page, 'PIO');
    const sec = page.locator('[data-ap-seccion]');
    await expect(sec).toHaveAttribute('data-ap-seccion', 'plegada');
    await expect(sec.locator('[data-ap-plegar]')).toHaveAttribute('aria-expanded', 'false');
    const dto = await page.evaluate(() => fetch('/api/cashflow').then((r) => r.json())) as CashflowDTO;
    const n = dto.previsiones.apuntes.filter((a) => !a.anulado && a.recurrente_id === null).length + dto.previsiones.recurrentes.filter((x) => !x.anulado).length;
    await expect(sec.locator('[data-ap-titulo]')).toHaveText(`Apuntes manuales (${n})`);
    await expect(sec.locator('[data-ap-cuerpo]')).toHaveCount(0);
    await expect(sec.locator('[data-ap-sugerencia]')).toHaveCount(0);
    await expect(sec.locator('[data-ap-anadir]')).toBeVisible(); // «Añadir apunte» sigue a mano
    await sec.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await sec.screenshot({ path: join(CAPTURAS, 'pc1440_real12_apuntes_plegada.png') });
    // La sugerencia de sustitución, en el desglose de la celda (con la sección plegada).
    await desplegar(page, 'RS Pago mayorista');
    await pulsar(page, 'RS Pago mayorista|ALLIANCE|2026-11-11');
    await expect(page.locator('[data-cf-desglose] [data-ap-sugerencia]')).toContainText('Sustituir apunte por factura AL-26-100577');
    await page.keyboard.press('Escape');
    // Desplegada: el cuerpo con el filtro y las listas; recordada al recargar.
    await sec.locator('[data-ap-plegar]').click();
    await expect(sec).toHaveAttribute('data-ap-seccion', 'abierta');
    await expect(sec.locator('[data-ap-cuerpo]')).toBeVisible();
    await expect(sec.locator('[data-ap-filtro="TODAS"]')).toBeVisible();
    await expect(sec.locator('[data-ap-sugerencia]', { hasText: 'AL-26-100577' })).toBeVisible();
    await sec.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.fonts.ready);
    await sec.screenshot({ path: join(CAPTURAS, 'pc1440_real12_apuntes_desplegada.png') });
    await page.reload();
    await expect(page.locator('[data-ap-seccion]')).toHaveAttribute('data-ap-seccion', 'abierta');
    await page.locator('[data-ap-plegar]').click();
    await expect(page.locator('[data-ap-seccion]')).toHaveAttribute('data-ap-seccion', 'plegada');
    await page.reload();
    await expect(page.locator('[data-ap-seccion]')).toHaveAttribute('data-ap-seccion', 'plegada');
  });
});
