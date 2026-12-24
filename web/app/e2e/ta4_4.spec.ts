// TA4-4: guardia por asignar (semana y festiva, PIO/RITA), estado planificado / confirmado (claro / sólido en Semana,
// Mes, Año, Por persona e impresión), «Confirmar todo el año» con vista previa, relleno por rotación en PLANIFICADO y
// «Solo semanas», y Deshacer robusto (el paso se queda si falla; vuelta atrás fallida con «Reintentar anulación»;
// registro cambiado después: no se deshace y se lista). Solo FIXTURES (playwright.config.ts lo exige); el servidor es
// común: cada prueba deja 2027 como estaba (semanas de marzo de 2027, sin guardias en los fixtures).
import { expect, test, type Page } from './csp.ts';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { entrar } from './sesion.ts';

const CAPTURAS = join(import.meta.dirname, '..', '..', 'docs', 'capturas', 'ta4');
mkdirSync(CAPTURAS, { recursive: true });
const ID = (n: number) => `e0000000-0000-4000-8000-${String(n).padStart(12, '0')}`;
const AINA = ID(1); const LAURA = ID(11); const MARTA = ID(12);

test.beforeEach(async ({ page }) => {
  await entrar(page);
  await page.evaluate(() => { try { localStorage.removeItem('cf.rrhh.calendario.colores.v1'); sessionStorage.clear(); } catch { /* nada */ } });
});

async function abrir(page: Page, consulta: string) {
  const estado = await (await page.request.get('/api/estado')).json();
  expect(estado.modo).toBe('FIXTURES');
  await page.goto(`/trabajadores/calendario${consulta}`);
  await expect(page.locator('[data-calendario]')).toBeVisible();
  await expect(page.locator('[data-cabecera-guardias], [data-vista-anio]').first()).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}
const aviso = (page: Page) => page.locator('[data-aviso-calendario]');
const herramienta = (page: Page, h: string) => page.locator(`[data-herramienta="${h}"]`).click();
const cabecera = (page: Page, fecha: string) => page.locator(`[data-columna="${fecha}"] .cal-col-boton`);
const panel = (page: Page) => page.locator('[data-dialogo-festiva]');
const banda = (page: Page, lunes: string) => page.locator(`[data-banda-semana="${lunes}"]`).first();
async function deshacer(page: Page, texto: string | RegExp) {
  await page.locator('[data-accion="deshacer"]').click();
  await expect(aviso(page)).toHaveText(typeof texto === 'string' ? `Deshecho «${texto}».` : texto);
}
/** Vista año: guardia de una semana con el selector (farmacia, guardia o por asignar, estado). */
async function semanaConSelector(page: Page, lunes: string, farmacia: 'PIO' | 'RITA', guardia: string, estado: 'PLANIFICADO' | 'CONFIRMADO') {
  await herramienta(page, 'guardia');
  await banda(page, lunes).click();
  const sel = page.locator(`[data-selector-semana="${lunes}"]`);
  await sel.locator('[data-selector-campo="farmacia"]').selectOption(farmacia);
  await sel.locator('[data-selector-campo="guardia"]').selectOption(guardia);
  await sel.locator('[data-selector-campo="estado"]').selectOption(estado);
  await sel.locator('[data-selector-guardar]').click();
}
/** Vista semana: guardia festiva de un día con el panel (crea el festivo si no lo es). */
async function festivaConPanel(page: Page, fecha: string, farmacia: 'PIO' | 'RITA', persona: string, estado: 'PLANIFICADO' | 'CONFIRMADO', nombre: string) {
  await herramienta(page, 'festiva');
  await cabecera(page, fecha).click();
  await panel(page).locator('[data-festiva-campo="farmacia"]').selectOption(farmacia);
  await panel(page).locator('[data-festiva-campo="persona"]').selectOption(persona);
  await panel(page).locator('[data-festiva-campo="estado"]').selectOption(estado);
  await panel(page).locator('[data-festiva-campo="nombre"]').fill(nombre);
  await panel(page).locator('[data-guardar-festiva]').click();
}

test.describe('TA4-4 PC 1440', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('Por asignar (semana y festiva de PIO) y planificada: Año, Semana, Mes e impresión (trama y borde discontinuo); deshacer', async ({ page }) => {
    await abrir(page, '?vista=anio&fecha=2027-01-01');
    await expect(banda(page, '2027-03-01')).toHaveAttribute('data-banda-farmacia', '');
    // Semana: la persona es opcional («Por asignar», la primera opción).
    await herramienta(page, 'guardia');
    await banda(page, '2027-03-01').click();
    await expect(page.locator('[data-selector-semana="2027-03-01"] [data-selector-campo="guardia"] option').first()).toHaveText('Por asignar');
    await page.getByRole('button', { name: 'Cancelar' }).click();
    await semanaConSelector(page, '2027-03-01', 'PIO', '', 'PLANIFICADO');
    await expect(aviso(page)).toHaveText('Guardia PIO: por asignar, semana 1–7 mar 2027 (planificada).');
    await expect(banda(page, '2027-03-01')).toHaveAttribute('data-banda-farmacia', 'PIO');
    await expect(banda(page, '2027-03-01')).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await expect(banda(page, '2027-03-01')).toHaveClass(/planificado/);
    await expect(banda(page, '2027-03-01')).toContainText('G: ?');

    // Guardia festiva de PIO por asignar el miércoles 3 (festivo nuevo), planificada.
    await page.goto('/trabajadores/calendario?fecha=2027-03-01');
    await festivaConPanel(page, '2027-03-03', 'PIO', '', 'PLANIFICADO', 'Prova TA4-4');
    await expect(aviso(page)).toHaveText('Guardia festiva PIO (por asignar): Prova TA4-4 (3 mar 2027).');
    // Semana: la farmacia sola («PIO ?»), textos con «por asignar» y «planificada», botones de estado.
    await expect(page.locator('[data-cabecera-semana="2027-03-01"] [data-texto-guardia]')).toHaveText('Guardia: por asignar · Apoyo sábado: — (planificada)');
    await expect(page.locator('[data-estado-boton="semana|2027-03-01"]')).toHaveText('Confirmar semana');
    await expect(page.locator('[data-cabecera-festivo="2027-03-03"]')).toContainText('guardia PIO · persona por asignar (planificada)');
    await expect(page.locator('[data-estado-boton="festivo|2027-03-03"]')).toHaveText('Confirmar festivo');
    await expect(page.locator('[data-marca-por-asignar]').first()).toHaveText('PIO ?');
    await expect(page.locator('[data-marca-por-asignar]').first()).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    const mf = page.locator('[data-marca-festiva="2027-03-03"]').first();
    await expect(mf).toHaveText('PIO');
    await expect(mf).toHaveAttribute('title', '3/3 Prova TA4-4 · Guardia festiva: PIO · persona por asignar (planificada)');
    await expect(mf).toHaveClass(/planificado/);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_semana_por_asignar.png'), fullPage: true });
    // Sin persona no computa a nadie: ninguna fila lleva «G» ni «GF» esa semana.
    await expect(page.locator('[data-marca-g^="e0000000"], [data-marca-gf^="e0000000"]')).toHaveCount(0);
    // Mes.
    await page.goto('/trabajadores/calendario?vista=mes&fecha=2027-03-01');
    await expect(page.locator('[data-marca-festiva="2027-03-03"]').first()).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    // Año.
    await page.goto('/trabajadores/calendario?vista=anio&fecha=2027-01-01');
    await expect(page.locator('[data-dia="2027-03-03"] [data-marca-festiva]')).toHaveClass(/planificado/);
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_anio_por_asignar_planificado.png'), fullPage: true });

    // Impresión: «→ Farmacia PIO (por asignar) · planificada»; barra «PIO · G: por asignar» con trama y borde discontinuo.
    await page.goto('/trabajadores/guardias/imprimir?anio=2027');
    await expect(page.locator('[data-hoja-a4]')).toBeVisible();
    await expect(page.locator('[data-imp-festivo-linea="2027-03-03"]')).toHaveText('3/3 Prova TA4-4 → Farmacia PIO (por asignar) · planificada');
    const barra = page.locator('[data-imp-semana="2027-03-01"]').first();
    await expect(barra).toHaveText('PIO · G: por asignar');
    await expect(barra).toHaveAttribute('data-imp-estado', 'PLANIFICADO');
    const estilo = await barra.evaluate((el) => { const s = getComputedStyle(el); return { imagen: s.backgroundImage, borde: s.outlineStyle }; });
    expect(estilo.imagen).toMatch(/repeating-linear-gradient/);
    expect(estilo.borde).toBe('dashed');
    await expect(page.locator('[data-imp-festivo="2027-03-03"]')).toHaveClass(/planificado/);
    await page.evaluate(() => document.fonts.ready);
    await page.locator('[data-hoja-a4]').screenshot({ path: join(CAPTURAS, 'impresion_ta4_4_planificado_por_asignar.png') });
    await page.emulateMedia({ media: 'print' });
    // H10-1b: gris por CSSOM (la opción «style» de screenshot inserta un <style> en línea, que la CSP bloquea).
    await page.evaluate(() => { document.documentElement.style.filter = 'grayscale(1)'; });
    await page.locator('[data-hoja-a4]').screenshot({ path: join(CAPTURAS, 'impresion_ta4_4_planificado_byn.png') });
    await page.evaluate(() => { document.documentElement.style.filter = ''; });
    await page.emulateMedia({ media: 'screen' });

    // Deshacer todo.
    await page.goto('/trabajadores/calendario?vista=anio&fecha=2027-01-01');
    await deshacer(page, 'Guardia festiva PIO (por asignar): Prova TA4-4 (3 mar 2027)');
    await deshacer(page, 'Guardia PIO: por asignar, semana 1–7 mar 2027 (planificada)');
    await expect(banda(page, '2027-03-01')).toHaveAttribute('data-banda-farmacia', '');
    await expect(page.locator('[data-dia="2027-03-03"] [data-marca-festiva]')).toHaveCount(0);
  });

  test('Estado en los dos sentidos (Semana y Por persona); «Confirmar todo el año» con vista previa; deshacer todo', async ({ page }) => {
    await abrir(page, '?vista=anio&fecha=2027-01-01');
    await semanaConSelector(page, '2027-03-08', 'PIO', AINA, 'PLANIFICADO');
    await expect(aviso(page)).toHaveText('Guardia PIO: Aina Bosch Ferrer, semana 8–14 mar 2027 (planificada).');
    await page.goto('/trabajadores/calendario?fecha=2027-03-08');
    await festivaConPanel(page, '2027-03-10', 'RITA', MARTA, 'PLANIFICADO', 'Prova estat');
    await expect(aviso(page)).toHaveText('Guardia festiva RITA (Marta Vila Soler): Prova estat (10 mar 2027).');
    const g = page.locator(`[data-marca-g="${AINA}|2027-03-08"]`);
    await expect(g).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await expect(g).toHaveClass(/planificado/);
    // Planificada → confirmada → planificada (la misma fila), desde la cabecera de la semana.
    await page.locator('[data-estado-boton="semana|2027-03-08"]').click();
    await expect(aviso(page)).toHaveText('Confirmada la guardia PIO (Aina Bosch Ferrer) de la semana 8–14 mar 2027.');
    await expect(g).toHaveAttribute('data-estado-guardia', 'CONFIRMADO');
    await expect(g).not.toHaveClass(/planificado/);
    await expect(page.locator('[data-estado-boton="semana|2027-03-08"]')).toHaveText('Volver a planificada');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_semana_confirmada.png'), fullPage: true });
    await page.locator('[data-estado-boton="semana|2027-03-08"]').click();
    await expect(aviso(page)).toHaveText('Vuelta a planificada la guardia PIO (Aina Bosch Ferrer) de la semana 8–14 mar 2027.');
    await expect(g).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    // Festivo: confirmar y volver.
    await page.locator('[data-estado-boton="festivo|2027-03-10"]').click();
    await expect(aviso(page)).toHaveText('Confirmada la guardia de Prova estat (RITA (Marta Vila Soler)).');
    await expect(page.locator('[data-marca-festiva="2027-03-10"]').first()).toHaveAttribute('data-estado-guardia', 'CONFIRMADO');
    await page.locator('[data-estado-boton="festivo|2027-03-10"]').click();
    await expect(aviso(page)).toHaveText('Vuelta a planificada la guardia de Prova estat (RITA (Marta Vila Soler)).');
    // Por persona: la marca de Aina en tono claro.
    await page.goto(`/trabajadores/calendario?vista=persona&fecha=2027-03-01&persona=${AINA}`);
    await expect(page.locator(`[data-marca-g^="${AINA}|2027-03-"]`).first()).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await expect(page.locator(`[data-marca-g^="${AINA}|2027-03-"]`).first()).toHaveClass(/planificado/);

    // Confirmar todo el año: vista previa con lo planificado de 2027; Confirmar; deshacer de una vez.
    await page.goto('/trabajadores/calendario?vista=anio&fecha=2027-01-01');
    await page.locator('[data-accion="confirmar-guardias-anio"]').click();
    const previa = page.locator('[data-confirmar-guardias-anio="2027"]');
    await expect(previa).toContainText('Confirmar todas las guardias planificadas de 2027: 1 semana y 1 guardia festiva pasan a confirmadas');
    await expect(previa.locator('[data-confirmar-semana]')).toHaveText(['8/3PIOG: Aina Bosch Ferrer']);
    await expect(previa.locator('[data-confirmar-festiva]')).toHaveText(['10/3 Prova estat · Guardia festiva: RITA · Marta Vila Soler (planificada)']);
    await previa.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_confirmar_anio_previa.png') });
    await page.locator('[data-confirmar-guardias-si]').click();
    await expect(aviso(page)).toHaveText('Confirmadas las guardias 2027: 1 semana y 1 guardia festiva.');
    await expect(banda(page, '2027-03-08')).toHaveAttribute('data-estado-guardia', 'CONFIRMADO');
    await expect(page.locator('[data-dia="2027-03-10"] [data-marca-festiva]')).toHaveAttribute('data-estado-guardia', 'CONFIRMADO');
    await expect(page.locator('[data-accion="confirmar-guardias-anio"]')).toBeDisabled();
    await deshacer(page, 'Confirmadas las guardias 2027: 1 semana y 1 guardia festiva');
    await expect(banda(page, '2027-03-08')).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');

    // Deshacer el resto en orden (los ids restaurados no cuentan como «modificado después»).
    await deshacer(page, 'Vuelta a planificada la guardia de Prova estat (RITA (Marta Vila Soler))');
    await deshacer(page, 'Confirmada la guardia de Prova estat (RITA (Marta Vila Soler))');
    await deshacer(page, 'Vuelta a planificada la guardia PIO (Aina Bosch Ferrer) de la semana 8–14 mar 2027');
    await deshacer(page, 'Confirmada la guardia PIO (Aina Bosch Ferrer) de la semana 8–14 mar 2027');
    await deshacer(page, 'Guardia festiva RITA (Marta Vila Soler): Prova estat (10 mar 2027)');
    await deshacer(page, 'Guardia PIO: Aina Bosch Ferrer, semana 8–14 mar 2027 (planificada)');
    await expect(banda(page, '2027-03-08')).toHaveAttribute('data-banda-farmacia', '');
    await expect(page.locator('[data-dia="2027-03-10"] [data-marca-festiva]')).toHaveCount(0);
  });

  test('Relleno por rotación: crea PLANIFICADO; «Solo semanas» sin festivos ni guardias festivas; deshacer', async ({ page }) => {
    await abrir(page, '?vista=anio&fecha=2027-01-01');
    await page.locator('[data-accion="rellenar-anio"]').click();
    await page.locator('[data-relleno-incluir="jornada"]').uncheck();
    await expect(page.locator('[data-relleno-festiva]').first()).toBeVisible();
    await page.locator('[data-relleno-incluir="solo-semanas"]').check();
    await expect(page.locator('[data-relleno-semana]')).toHaveCount(52);
    await expect(page.locator('[data-relleno-festiva], [data-relleno-festivo]')).toHaveCount(0);
    await expect(page.locator('[data-relleno-resumen]')).toHaveText(/^Guardias 2027 por rotación \(solo semanas\): 52 semanas\./);
    await page.locator('[data-confirmar-anio]').screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_relleno_solo_semanas.png') });
    await page.locator('[data-confirmar-anio-si]').click();
    await expect(aviso(page)).toHaveText(/^Guardias 2027 por rotación \(solo semanas\): 52 semanas\.$/);
    for (const [l, f] of [['2027-01-04', 'OTRA'], ['2027-01-11', 'PIO'], ['2027-01-18', 'RITA']]) {
      await expect(banda(page, l)).toHaveAttribute('data-banda-farmacia', f);
      await expect(banda(page, l)).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    }
    await expect(banda(page, '2027-01-11')).toHaveClass(/planificado/);
    await expect(page.locator('[data-dia="2027-01-01"] [data-marca-festiva]')).toHaveCount(0); // sin guardias festivas
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_anio_relleno_planificado.png'), fullPage: true });
    await expect(page.locator('[data-accion="confirmar-guardias-anio"]')).toBeEnabled(); // hay planificadas
    await deshacer(page, /^Deshecho «Guardias 2027 por rotación \(solo semanas\): 52 semanas»\.$/);
    await expect(banda(page, '2027-01-11')).toHaveAttribute('data-banda-farmacia', '');

    // Completo (semanas, festivos y guardias festivas): también PLANIFICADO.
    await page.locator('[data-accion="rellenar-anio"]').click();
    await page.locator('[data-relleno-incluir="jornada"]').uncheck();
    await expect(page.locator('[data-relleno-incluir="solo-semanas"]')).toBeChecked(); // la elección se conserva en la página
    await page.locator('[data-relleno-incluir="solo-semanas"]').uncheck();
    await expect(page.locator('[data-relleno-festiva]').first()).toBeVisible();
    await page.locator('[data-confirmar-anio-si]').click();
    await expect(aviso(page)).toHaveText(/^Guardias 2027 por rotación: 52 semanas, 12 festivos y \d+ guardias festivas\./);
    await expect(page.locator('[data-dia="2027-01-01"] [data-marca-festiva]')).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await expect(banda(page, '2027-01-11')).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await deshacer(page, /^Deshecho «Guardias 2027 por rotación: 52 semanas/);
    await expect(banda(page, '2027-01-11')).toHaveAttribute('data-banda-farmacia', '');
    await expect(page.locator('[data-dia="2027-01-01"] [data-marca-festiva]')).toHaveCount(0);
  });

  test('Deshacer robusto: (a) si falla, el paso se queda y se reintenta; (b) vuelta atrás fallida con «Reintentar anulación»; (c) cambiado después: no se deshace y se lista', async ({ page }) => {
    const fallo = { status: 503, json: { error: 'SIN_CONEXION', mensaje: 'Sin conexión con la base de datos. No se ha guardado nada.' } };

    // (a) El deshacer falla (sin conexión): el paso sigue en Deshacer; al reintentar, se deshace.
    await abrir(page, '?vista=anio&fecha=2027-01-01');
    await semanaConSelector(page, '2027-03-15', 'RITA', LAURA, 'CONFIRMADO');
    await expect(aviso(page)).toHaveText('Guardia RITA: Laura Serra Coll, semana 15–21 mar 2027.');
    await page.route('**/api/rrhh/guardias/2027-03-15/anular', (r) => r.fulfill(fallo));
    await page.locator('[data-accion="deshacer"]').click();
    await expect(aviso(page)).toHaveText(/^No se ha podido deshacer «Guardia RITA: Laura Serra Coll, semana 15–21 mar 2027»: .* Sigue en Deshacer: puedes volver a intentarlo\.$/);
    await expect(banda(page, '2027-03-15')).toHaveAttribute('data-banda-farmacia', 'RITA');
    await expect(page.locator('[data-deshacer-que]')).toHaveText('Guardia RITA: Laura Serra Coll, semana 15–21 mar 2027');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_deshacer_falla_se_queda.png'), fullPage: true });
    await page.unroute('**/api/rrhh/guardias/2027-03-15/anular');
    await deshacer(page, 'Guardia RITA: Laura Serra Coll, semana 15–21 mar 2027');
    await expect(banda(page, '2027-03-15')).toHaveAttribute('data-banda-farmacia', '');

    // (b) Guardia festiva con festivo nuevo: la guardia falla y la vuelta atrás (dar de baja el festivo) también.
    await page.goto('/trabajadores/calendario?fecha=2027-03-15');
    await page.route('**/api/rrhh/festivos/2027-03-17/guardia', (r) => r.fulfill(fallo));
    await page.route('**/api/rrhh/festivos/2027-03-17/anular', (r) => r.fulfill(fallo));
    await festivaConPanel(page, '2027-03-17', 'PIO', AINA, 'CONFIRMADO', 'Prova fallo');
    const pend = page.locator('[data-pendiente-anulacion]');
    await expect(pend).toHaveAttribute('data-pendiente-anulacion', '1');
    await expect(pend).toContainText('«Guardia festiva PIO (Aina Bosch Ferrer): Prova fallo (17 mar 2027)» ha fallado');
    await expect(pend).toContainText('la vuelta atrás no ha terminado');
    await expect(pend.locator('[data-pendiente-creado] li')).toHaveText(['Festivo 17 mar 2027 · Prova fallo']);
    await expect(page.locator('[data-columna="2027-03-17"][data-festivo-columna="Prova fallo"]')).toHaveCount(1);
    await pend.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_reintentar_anulacion.png') });
    // Reintentar con el error aún: sigue pendiente; sin el error: anulado.
    await page.locator('[data-reintentar-anulacion]').click();
    await expect(pend).toContainText('Reintento:');
    await page.unroute('**/api/rrhh/festivos/2027-03-17/guardia');
    await page.unroute('**/api/rrhh/festivos/2027-03-17/anular');
    await page.locator('[data-reintentar-anulacion]').click();
    await expect(aviso(page)).toHaveText('Anulado lo que había quedado de «Guardia festiva PIO (Aina Bosch Ferrer): Prova fallo (17 mar 2027)».');
    await expect(pend).toHaveCount(0);
    await expect(page.locator('[data-columna="2027-03-17"][data-festivo-columna]')).toHaveCount(0);
    await expect(page.locator('[data-accion="deshacer"]')).not.toContainText('Prova fallo'); // nada apilado

    // (c) Registro cambiado después (otro cambio fuera de esta pila): no se deshace y se lista.
    await page.goto('/trabajadores/calendario?vista=anio&fecha=2027-01-01');
    await semanaConSelector(page, '2027-03-22', 'PIO', AINA, 'CONFIRMADO');
    await expect(aviso(page)).toHaveText('Guardia PIO: Aina Bosch Ferrer, semana 22–28 mar 2027.');
    const r = await page.evaluate(async () => (await fetch('/api/rrhh/guardias/2027-03-22/estado', {
      method: 'PUT', credentials: 'same-origin', headers: { accept: 'application/json', 'content-type': 'application/json' }, body: JSON.stringify({ estado: 'PLANIFICADO' }),
    })).status);
    expect(r).toBe(200);
    await page.locator('[data-accion="deshacer"]').click();
    await expect(aviso(page)).toHaveText('Deshecho «Guardia PIO: Aina Bosch Ferrer, semana 22–28 mar 2027». No deshecho (modificado después): semana 22–28 mar 2027.');
    await expect(banda(page, '2027-03-22')).toHaveAttribute('data-banda-farmacia', 'PIO');
    await expect(banda(page, '2027-03-22')).toHaveAttribute('data-estado-guardia', 'PLANIFICADO');
    await page.screenshot({ path: join(CAPTURAS, 'pc1440_ta4_4_no_deshecho_modificado.png'), fullPage: true });
    // Limpieza: goma sobre la banda y deshacer ya no la restaura (se deja sin guardia).
    await herramienta(page, 'goma');
    await banda(page, '2027-03-22').click();
    await expect(banda(page, '2027-03-22')).toHaveAttribute('data-banda-farmacia', '');
  });
});
