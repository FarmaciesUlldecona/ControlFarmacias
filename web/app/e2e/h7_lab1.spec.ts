// H7-LAB-1 (decisión 5 de Pío, 14/12/2026, y añadido del 16/12): fila del Cashflow por CIF. Solo FIXTURES, con la
// respuesta de /api/cashflow modificada en el navegador (nunca datos reales): DERMOFARM («DERMOFARM (CUMLAUDE)» y
// «DERMOFARM (SENSILIS)» unidas en una fila, un CIF, GANA_MAYOR): la suma de sus vencimientos frente a la media de la
// fila; el origen y la marca de cada vencimiento; bloques grises «Abonos pendientes de aplicar» y «Facturas sin fila del
// cashflow»; y, con la tabla no disponible, el aviso gris y la regla vigente.
import { expect, test, type Page } from '@playwright/test';
import { join } from 'node:path';
import { CITA_DERMOFARM, ORIGEN_VENCIMIENTO, ORIGEN_VENCIMIENTO_VALIDADO, type CashflowDTO, type VencimientoCashflow } from '../server/cashflow/cashflow.ts';
import { TEXTO_ABONOS_PENDIENTES, TEXTO_CIF_FILA_NO_DISPONIBLE, TEXTO_SIN_FILA } from '../server/cashflow/cif_fila.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'h7');
const DER = 'A08283624';
const SIN_FILA = 'B11111113';
const CAT = 'RS Proveedores';

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}

/** Primera decena futura que empieza el día 11 (la 2.ª del mes) tras la última con saldo de banco de PIO. */
function futura11(dto: CashflowDTO): { ultima: string; d: string } {
  const ultima = dto.saldos.filter((s) => s.cuenta === 'PIO' && s.saldo_bancos !== null).map((s) => s.decena_inicio).sort().pop() as string;
  const [y, m] = ultima.slice(0, 7).split('-').map(Number);
  const d = ultima.endsWith('-01') ? `${ultima.slice(0, 8)}11` : `${new Date(Date.UTC(y, m, 1)).toISOString().slice(0, 7)}-11`;
  return { ultima, d };
}

/** DERMOFARM en el Excel (dos filas: 300 + 200 en cada 2.ª decena real) y en la tabla; vencimientos de prueba. */
function conDermofarm(dto: CashflowDTO): { d: string; ids: Record<string, string> } {
  const vig = dto.importaciones.find((i) => i.vigente)?.importacion_id as string;
  const { ultima, d } = futura11(dto);
  const reales = [...new Set(dto.importes.filter((f) => f.cuenta === 'PIO' && f.decena_inicio <= ultima && f.decena_inicio.endsWith('-11')).map((f) => f.decena_inicio))];
  dto.importes = [...dto.importes, ...reales.flatMap((r, i) => ([['DERMOFARM (CUMLAUDE)', 300], ['DERMOFARM (SENSILIS)', 200]] as const).map(([c, imp]) => ({
    id: `e2e-lab1-${i}-${imp}`, importacion_id: vig, cuenta: 'PIO', farmacia: 'PIO', decena_inicio: r, decena_fin: `${r.slice(0, 8)}20`, categoria: CAT, concepto: c, importe: imp,
  })))];
  if (dto.cif_fila?.disponible !== true) throw new Error('FIXTURES sin tabla de prueba');
  dto.cif_fila = { disponible: true, filas: [...dto.cif_fila.filas, { cif: DER, cuenta: 'PIO', categoria: CAT, concepto: 'DERMOFARM', regla: 'GANA_MAYOR', ciclo: 'mes', cita: CITA_DERMOFARM, vigente: true }] };
  const plantilla = dto.vencimientos[0];
  const v = (id: string, o: Partial<VencimientoCashflow>): VencimientoCashflow => ({
    ...plantilla, vencimiento_id: `e2e-lab1-${id}`, factura_id: plantilla.factura_id, numero_factura: `LAB1-${id}`, proveedor_cif: DER, proveedor_comercial: null,
    proveedor_nombre: 'Dermofarm', fecha_vencimiento: `${d.slice(0, 8)}15`, fecha_factura: null, importe: 100, sentido: 'CARGO', estado_pago: 'PENDIENTE',
    fecha_pago: null, cargo_negativo: false, estado_revision: null, marca_vencimiento: null, ...o,
  });
  const nuevos = [
    v('a', { importe: 300, estado_revision: 'VALIDADA_PIO', marca_vencimiento: 'DERIVADO:PLAZO' }),
    v('b', { importe: 100 }),
    v('abono', { importe: 40, sentido: 'ABONO' }),
    v('sinfila', { proveedor_cif: SIN_FILA, proveedor_nombre: 'Laboratorio sin fila', importe: 75 }),
  ];
  dto.vencimientos = [...dto.vencimientos, ...nuevos];
  return { d, ids: Object.fromEntries(nuevos.map((x) => [x.numero_factura as string, x.vencimiento_id])) };
}

async function abrirPio(page: Page) {
  await entrar(page, '/cashflow');
  await expect(page.locator('[data-contrato-ok="cashflow"]')).toBeVisible();
  await page.locator('[data-cf-cuenta="PIO"]').click();
  await expect(page.locator('[data-cf-tabla="PIO"]')).toBeVisible({ timeout: 15000 });
}

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('DERMOFARM: dos filas del Excel unidas (un CIF); vencimientos 300 + 100 frente a la media 500 → gana la media; origen y marca de cada vencimiento', async ({ page }) => {
    let d = '';
    let ids: Record<string, string> = {};
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      ({ d, ids } = conDermofarm(dto));
      await route.fulfill({ response: r, json: dto });
    });
    await abrirPio(page);
    const plegar = page.locator(`[data-cf-plegar="${CAT}"]`);
    if ((await plegar.getAttribute('aria-expanded')) === 'false') await plegar.click();
    await expect(page.locator('tr[data-cf-concepto="DERMOFARM"]')).toHaveCount(1);
    await expect(page.locator('tr[data-cf-concepto^="DERMOFARM ("]')).toHaveCount(0);
    const celda = page.locator(`[data-cf-celda="${CAT}|DERMOFARM|${d}"]`);
    await expect(celda).toHaveAttribute('data-cf-fuente', /media/i);
    const b = celda.locator('button');
    await b.evaluate((el) => el.scrollIntoView({ block: 'center', inline: 'center' }));
    await b.click();
    const des = page.locator('[data-cf-desglose]');
    await expect(des).toBeVisible();
    await expect(des.locator('[data-cf-incluye]')).toHaveAttribute('data-cf-incluye', /DERMOFARM \(CUMLAUDE\)\|DERMOFARM \(SENSILIS\)|DERMOFARM \(SENSILIS\)\|DERMOFARM \(CUMLAUDE\)/);
    // La suma de sus vencimientos (400) es menor que la media de la fila unida (500): cuenta la media.
    const minimo = des.locator('[data-cf-venc-minimo="media"]');
    await expect(minimo).toContainText('400,00');
    await expect(minimo).toContainText('500,00');
    // Origen de cada vencimiento y la marca (informativa).
    const va = des.locator(`[data-cf-venc="${ids['LAB1-a']}"]`);
    await expect(va.locator('[data-cf-origen]')).toContainText(ORIGEN_VENCIMIENTO_VALIDADO);
    await expect(va.locator('[data-cf-marca="DERIVADO:PLAZO"]')).toHaveText('DERIVADO:PLAZO');
    const vb = des.locator(`[data-cf-venc="${ids['LAB1-b']}"]`);
    await expect(vb.locator('[data-cf-origen="lector"]')).toHaveText(ORIGEN_VENCIMIENTO);
    await expect(vb.locator('[data-cf-marca]')).toHaveCount(0);
    // El abono y el de CIF sin fila no están en la celda.
    await expect(des.locator(`[data-cf-venc="${ids['LAB1-abono']}"]`)).toHaveCount(0);
    await expect(des.locator(`[data-cf-venc="${ids['LAB1-sinfila']}"]`)).toHaveCount(0);
    await capturar(page, 'pc1440_lab1_dermofarm_desglose.png');
  });

  test('bloques grises: «Abonos pendientes de aplicar (1)» y «Facturas sin fila del cashflow» con el vencimiento de CIF sin fila; sin aviso de tabla no disponible', async ({ page }) => {
    let ids: Record<string, string> = {};
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      ({ ids } = conDermofarm(dto));
      await route.fulfill({ response: r, json: dto });
    });
    await abrirPio(page);
    await expect(page.locator('[data-cf-aviso="gris"][data-codigo="CIF_FILA_NO_DISPONIBLE"]')).toHaveCount(0);
    const abonos = page.locator('[data-cf-abonos-pendientes]');
    await expect(abonos).toHaveAttribute('data-cf-abonos-pendientes', '1');
    await expect(abonos.locator('summary')).toContainText(TEXTO_ABONOS_PENDIENTES);
    await abonos.locator('summary').click();
    await expect(abonos.locator(`[data-cf-venc="${ids['LAB1-abono']}"]`)).toBeVisible();
    await expect(abonos.locator('summary .insignia')).toHaveText('1');
    const sinFila = page.locator('[data-cf-sin-fila]');
    await expect(sinFila.locator('summary')).toContainText(TEXTO_SIN_FILA);
    await sinFila.locator('summary').click();
    await expect(sinFila.locator(`[data-cf-venc="${ids['LAB1-sinfila']}"]`)).toBeVisible();
    await expect(sinFila.locator(`[data-cf-venc="${ids['LAB1-sinfila']}"]`)).toContainText('Laboratorio sin fila');
    // Grises (neutros): ni naranja ni rojo.
    await expect(abonos).toHaveClass(/\bcf-gris\b/);
    await expect(sinFila).toHaveClass(/\bcf-gris\b/);
    await abonos.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_lab1_bloques_grises.png');
  });

  test('tabla no disponible (aún no existe): aviso gris «asignación CIF → fila no disponible»; la regla vigente y sin bloques de la tabla', async ({ page }) => {
    await page.route('**/api/cashflow', async (route) => {
      const r = await route.fetch();
      const dto = await r.json() as CashflowDTO;
      conDermofarm(dto);
      dto.cif_fila = { disponible: false, motivo: 'TABLA_AUSENTE' };
      await route.fulfill({ response: r, json: dto });
    });
    await abrirPio(page);
    const aviso = page.locator('[data-cf-aviso="gris"][data-codigo="CIF_FILA_NO_DISPONIBLE"]');
    await expect(aviso).toHaveCount(1);
    await expect(aviso).toContainText(TEXTO_CIF_FILA_NO_DISPONIBLE);
    await expect(aviso).toContainText('la tabla aún no existe');
    await expect(page.locator('[data-cf-abonos-pendientes]')).toHaveCount(0);
    await expect(page.locator('[data-cf-sin-fila]')).toHaveCount(0);
    await aviso.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_lab1_tabla_no_disponible.png');
  });
});
