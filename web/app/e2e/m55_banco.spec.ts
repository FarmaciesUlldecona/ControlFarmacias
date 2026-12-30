// M55-web: banco F2 en Vencimientos (contrato de VERDE docs/web/CONTRATO_BANCO_55.md; decisiones de Pío del 29 y
// 30/12/2026):
//  1) avisos «marca manual vs banco»: MARCA_SIN_PAGO_BANCO, FECHA_PAGO_DISTINTA y MARCA_BANCO_A_REVISAR; ninguno con
//     PENDIENTE, AMBIGUO, REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO, FUERA_DEL_EXTRACTO ni sin fila;
//  2) PAGADO_BANCO no se ofrece para marcar («Pagado según banco»); manda el banco; PAGADO_BANCO_A_REVISAR nunca es pagado
//     (naranja); el neto del recibo, tal cual;
//  3) cashflow: en las pruebas unitarias (m55_banco.test.ts);
//  4) bandeja = cf_banco_excepciones entera, sin ocultar nada por antigüedad; aparte, en gris, los movimientos sin casar que
//     no piden mirada.
// «sin datos del banco todavía» (gris) con las vistas sin crear (42P01) o vacías: Vencimientos sigue igual.
// Solo FIXTURES: variante ficticia dto/m55_banco.json (BANCO DEMO (FICTICIO), BD-FIC-0001…0014, AB10…AB12) servida en el
// navegador. Nunca datos reales.
import { expect, test, type Page } from './csp.ts';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { DIR_DTO } from '../server/adaptador_fixtures.ts';
import { TEXTO_BANCO_NO_DESPLEGADO, idFilaAbono, type VencimientosDTO } from '../server/contrato.ts';
import { TEXTO_AVISO_BANCO, TEXTO_MOTIVO_BANCO, TEXTO_NO_MARCABLE, TEXTO_TIPO_EXCEPCION_BANCO, construirPantalla, crearAlmacenPagos, type MarcaPago } from '../server/pagos/pagos.ts';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'm55');
const leer = <T>(f: string): T => JSON.parse(readFileSync(join(DIR_DTO, f), 'utf8')) as T;
const variante = leer<{ hoy: string; marcas: MarcaPago[]; vencimientos: VencimientosDTO; no_desplegado: VencimientosDTO; vacias: VencimientosDTO }>('m55_banco.json');
const pantallaDe = (d: VencimientosDTO) =>
  construirPantalla(d, crearAlmacenPagos({ hoy: variante.hoy, formas: [], marcas: variante.marcas }).fuente(), { hoy: variante.hoy, modo: 'FIXTURES' });

const V = (n: number) => `90000000-0000-4000-8000-0000000000${String(n).padStart(2, '0')}`;
const V1 = V(23); // PAGADO_BANCO, paso 2 (recibo con V14)
const V2 = V(24); // PAGADO_BANCO, marca manual del 03/11 (cargo del 04/11): FECHA_PAGO_DISTINTA
const V3 = V(25); // PAGADO_BANCO_A_REVISAR con marca: MARCA_BANCO_A_REVISAR
const V4 = V(26); // PENDIENTE
const V5 = V(27); // VENCIDO_SIN_CARGO con marca: MARCA_SIN_PAGO_BANCO
const V6 = V(28); // AMBIGUO con marca: sin aviso
const V7 = V(29); // REVISAR_TRANSFERENCIA
const V8 = V(30); // FUERA_DEL_BANCO con marca: sin aviso
const C10 = V(32); // PAGADO_BANCO, paso NETO (con AB10 FIJADA)
const C11 = V(33); // NETO_NEGATIVO con marca: sin aviso
const V12 = V(34); // PAGADO_BANCO, ABONO_NO_DESCONTADO
const V13 = V(35); // sin fila del banco, con marca: sin aviso
const AB10 = idFilaAbono('f0000000-0000-4000-8000-000000000033'); // FIJADA, a su cargo PAGADO_BANCO

async function capturar(page: Page, nombre: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(CAPTURAS, nombre) });
}
async function conVariante(page: Page, d: VencimientosDTO = variante.vencimientos) {
  const pantalla = pantallaDe(d);
  await page.route('**/api/pagos/vencimientos', (r) => r.fulfill({ json: pantalla }));
}
const fila = (page: Page, id: string) => page.locator(`tr[data-vencimiento="${id}"]`);

test.describe('PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('movimientos del banco de PIO (del … al …); sin RITA; filtro «Pagado según banco» activo (no reservado)', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const b = page.locator('[data-banco-f2="desplegado"]');
    await expect(b).toContainText('Banco PIO');
    // 58e0fbd (Pío 30/12): desde = primer día de todo el registro de PIO, no de un extracto.
    await expect(b.locator('[data-banco-extracto]')).toHaveText(/^movimientos del banco del \S.* al \S.*$/);
    await expect(b).not.toContainText('extracto del');
    await expect(b).not.toContainText('RITA');
    await expect(page.locator('[data-filtro-estado="PAGADO_BANCO"]')).toBeVisible();
    await expect(page.locator('[data-filtro-estado="BANCO_A_REVISAR"]')).toBeVisible();
    await expect(page.locator('[data-estado-reservado="PAGADO_BANCO"]')).toHaveCount(0);
    await capturar(page, 'pc1440_m55_cabecera.png');
  });

  test('PAGADO_BANCO: «Pagado según banco» en verde, cargo y recibo del banco (neto tal cual), no se marca', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const f = fila(page, V1);
    await expect(f.locator('[data-estado-pago="PAGADO_BANCO"]')).toHaveText('Pagado según banco');
    await expect(f.locator('[data-estado-pago="PAGADO_BANCO"]')).toHaveClass(/insignia g/);
    await expect(f.locator('[data-banco-cargo]')).toContainText('cargo del banco: ');
    await expect(f.locator('[data-banco-cargo]')).toContainText('200,00');
    await expect(f.locator('[data-banco-recibo="2+0"]')).toContainText('recibo de 2 vencimientos');
    await expect(f.locator('[data-no-marcable="PAGADO_BANCO"]')).toHaveText(TEXTO_NO_MARCABLE.PAGADO_BANCO);
    // Paso NETO: recibo de 1 vencimiento y 1 abono; el abono FIJADA, compensado con su cargo, no se marca.
    await expect(fila(page, C10).locator('[data-banco-recibo="1+1"]')).toContainText('1 abono');
    const ab = fila(page, AB10);
    await expect(ab).toBeVisible();
    await expect(ab.locator('[data-estado-pago="PAGADO_BANCO"]')).toBeVisible();
    await expect(ab.locator('[data-anular-marca]')).toHaveCount(0);
    // El banco cobró la factura entera: el abono no descontado, en naranja.
    await expect(fila(page, V12).locator('[data-banco-motivo="ABONO_NO_DESCONTADO"]')).toHaveText(TEXTO_MOTIVO_BANCO.ABONO_NO_DESCONTADO);
  });

  test('manda el banco: marca manual con otra fecha queda como histórico, con aviso naranja FECHA_PAGO_DISTINTA', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const f = fila(page, V2);
    await expect(f.locator('[data-estado-pago="PAGADO_BANCO"]')).toBeVisible();
    await expect(f.locator('[data-marca]')).toContainText('marca manual (histórico): ');
    await expect(f.locator('[data-aviso-banco="FECHA_PAGO_DISTINTA"]')).toHaveText(TEXTO_AVISO_BANCO.FECHA_PAGO_DISTINTA);
    await f.evaluate((el) => el.scrollIntoView({ block: 'center' }));
    await capturar(page, 'pc1440_m55_pagado_banco.png');
  });

  test('PAGADO_BANCO_A_REVISAR: naranja «banco: a revisar», lo de cuando casó y lo de hoy; nunca pagado; aviso de su marca', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const f = fila(page, V3);
    const e = f.locator('[data-estado-pago="BANCO_A_REVISAR"]');
    await expect(e).toHaveText('banco: a revisar');
    await expect(e).toHaveClass(/insignia o/);
    const nota = f.locator('[data-banco-a-revisar="FECHA_O_IMPORTE_CAMBIADO"]');
    await expect(nota).toContainText('Al casar: ');
    await expect(nota).toContainText('hoy: ');
    await expect(nota).toContainText('No cuenta como pagado.');
    await expect(f.locator('[data-aviso-banco="MARCA_BANCO_A_REVISAR"]')).toHaveText(TEXTO_AVISO_BANCO.MARCA_BANCO_A_REVISAR);
    await expect(f).not.toContainText('Pagado según banco');
  });

  test('avisos de marca manual: 3; ninguno con PENDIENTE, AMBIGUO, REVISAR_TRANSFERENCIA, FUERA_DEL_BANCO, NETO_NEGATIVO ni sin fila', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const av = page.locator('[data-avisos-banco="3"]');
    await expect(av).toBeVisible();
    await expect(av).toHaveClass(/ve-aviso-revisar/);
    for (const a of ['MARCA_SIN_PAGO_BANCO', 'FECHA_PAGO_DISTINTA', 'MARCA_BANCO_A_REVISAR'] as const) {
      await expect(av.locator(`[data-avisos-banco-tipo="${a}"]`)).toContainText(TEXTO_AVISO_BANCO[a]);
    }
    await expect(av.getByRole('button')).toHaveCount(0);
    await expect(fila(page, V5).locator('[data-aviso-banco="MARCA_SIN_PAGO_BANCO"]')).toBeVisible();
    for (const id of [V4, V6, V7, V8, C11, V13]) await expect(fila(page, id).locator('[data-aviso-banco]')).toHaveCount(0);
    await expect(fila(page, V4).locator('[data-estado-banco="PENDIENTE"]')).toBeVisible();
    await expect(fila(page, V6).locator('[data-estado-banco="AMBIGUO"]')).toContainText('1 cargo posible'); // 58e0fbd: AMBIGUO con 1 basta
    await expect(fila(page, V7).locator('[data-estado-banco="REVISAR_TRANSFERENCIA"]')).toContainText('movimiento del');
    await expect(fila(page, V8).locator('[data-estado-pago="FUERA_DEL_BANCO"]')).toBeVisible();
    // Sin fila del banco: como hasta ahora (nada del banco en la fila).
    await expect(fila(page, V13).locator('[data-estado-banco], [data-banco-cargo]')).toHaveCount(0);
    await capturar(page, 'pc1440_m55_avisos.png');
  });

  test('bandeja del banco: las 13 excepciones (los 10 tipos, también la de abril); aparte, los 5 sin casar que no piden mirada', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const ban = page.locator('[data-bandeja-banco="13"]');
    await expect(ban).toBeVisible();
    await expect(ban).toHaveAttribute('open', '');
    for (const t of Object.keys(TEXTO_TIPO_EXCEPCION_BANCO)) {
      await expect(ban.locator(`[data-excepcion-banco="${t}"]`).first()).toBeVisible();
    }
    await expect(ban.locator('[data-excepcion-banco="VENCIDO_SIN_CARGO"] .insignia')).toHaveClass(/insignia r/);
    await expect(ban.locator('[data-excepcion-banco="FUERA_DEL_BANCO"] .insignia')).toHaveClass(/insignia n/);
    await expect(ban.locator('[data-excepcion-motivo="VENCIMIENTO_YA_NO_EXISTE"]')).toHaveText(TEXTO_MOTIVO_BANCO.VENCIMIENTO_YA_NO_EXISTE);
    await expect(ban.locator('[data-excepcion-banco="ABONO_NO_DESCONTADO"]')).toContainText('BD-FIC-AB12');
    // 58e0fbd: el ingreso que casaría con un vencimiento negativo, en naranja y con su texto.
    const ing = ban.locator('[data-excepcion-banco="INGRESO_CON_VENCIMIENTO_NEGATIVO"]');
    await expect(ing.locator('.insignia')).toHaveClass(/insignia o/);
    await expect(ing.locator('[data-excepcion-motivo="INGRESO_CON_VENCIMIENTO_NEGATIVO"]')).toHaveText(TEXTO_MOTIVO_BANCO.INGRESO_CON_VENCIMIENTO_NEGATIVO);
    await expect(ban.locator('[data-excepcion-banco]')).toHaveCount(13);
    const otros = ban.locator('[data-sin-casar-otros="5"]');
    for (const m of ['PRESTAMO_ALLIANCE', 'POR_CUENTA_DE_RITA', 'ANTERIOR_AL_CORTE', 'PROVEEDOR_SIN_VENCIMIENTOS', 'INGRESO_DE_PROVEEDOR']) {
      await expect(otros.locator(`[data-sin-casar-motivo="${m}"] .insignia`)).toHaveClass(/insignia n/);
    }
    // Los que sí piden mirada ya están en la bandeja: no se repiten.
    for (const m of ['VARIAS_SOLUCIONES', 'SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA', 'INGRESO_CON_VENCIMIENTO_NEGATIVO']) await expect(ban.locator(`[data-sin-casar-motivo="${m}"]`)).toHaveCount(0);
    await ban.evaluate((el) => el.scrollIntoView({ block: 'start' }));
    await capturar(page, 'pc1440_m55_bandeja.png');
  });

  test('vistas sin crear (42P01): «sin datos del banco todavía» en gris; sin bandeja ni avisos; PAGADO_BANCO reservado; Vencimientos sigue', async ({ page }) => {
    await conVariante(page, variante.no_desplegado);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    const b = page.locator('[data-banco-f2="no-desplegado"]');
    await expect(b).toHaveText(TEXTO_BANCO_NO_DESPLEGADO);
    await expect(b.locator('.insignia')).toHaveClass(/insignia n/);
    await expect(page.locator('[data-bandeja-banco]')).toHaveCount(0);
    await expect(page.locator('[data-avisos-banco]')).toHaveCount(0);
    await expect(page.locator('[data-estado-reservado="PAGADO_BANCO"]')).toBeVisible();
    await expect(page.locator('[data-estado-pago="PAGADO_BANCO"]')).toHaveCount(0);
    await expect(page.locator('[data-nota-banco]')).toContainText('sin datos bancarios');
    await capturar(page, 'pc1440_m55_no_desplegado.png');
  });

  test('vistas creadas y vacías (del 04/01 a la ventana): «sin datos del banco todavía», bandeja a 0 y cerrada; sin error', async ({ page }) => {
    await conVariante(page, variante.vacias);
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    await expect(page.locator('[data-banco-f2="desplegado"] [data-banco-extracto="vacio"]')).toHaveText(TEXTO_BANCO_NO_DESPLEGADO);
    const ban = page.locator('[data-bandeja-banco="0"]');
    await expect(ban).toBeVisible();
    await expect(ban).not.toHaveAttribute('open', '');
    await expect(page.locator('[data-avisos-banco]')).toHaveCount(0);
    await expect(page.locator('[data-estado-banco], [data-banco-cargo]')).toHaveCount(0);
    await capturar(page, 'pc1440_m55_vacias.png');
  });

  test('juego base: «sin datos del banco todavía», sin bandeja', async ({ page }) => {
    await entrar(page, '/vencimientos');
    await expect(page.locator('[data-contrato-ok="vencimientos"]')).toBeVisible();
    await expect(page.locator('[data-banco-f2="no-desplegado"]')).toBeVisible();
    await expect(page.locator('[data-bandeja-banco]')).toHaveCount(0);
  });
});

test.describe('Móvil 390', () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test('tarjeta «Pagado según banco» y avisos visibles en móvil', async ({ page }) => {
    await conVariante(page);
    await entrar(page, '/vencimientos');
    const t = page.locator(`li[data-vencimiento="${V2}"]`);
    await expect(t).toBeVisible();
    await expect(t.locator('[data-estado-pago="PAGADO_BANCO"]')).toBeVisible();
    await expect(t.locator('[data-aviso-banco="FECHA_PAGO_DISTINTA"]')).toBeVisible();
    await expect(page.locator('[data-avisos-banco="3"]')).toBeVisible();
    await capturar(page, 'movil390_m55_vencimientos.png');
  });
});
