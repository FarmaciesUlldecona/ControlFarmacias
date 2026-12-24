// H10-1b: detector de violaciones de CSP en TODAS las pruebas de Playwright (servidor de producción: build servido por
// node, nunca el de desarrollo). Cada spec importa `test` y `expect` de aquí en lugar de '@playwright/test'.
// Recoge el evento securitypolicyviolation de cada documento y los mensajes de consola de CSP; si salta alguno, la
// prueba falla al terminar. Nunca relaja la CSP.
import { test as base, expect } from '@playwright/test';

export * from '@playwright/test';

/** Mensajes de consola de Chromium ante una violación de CSP. */
export const PATRON_CONSOLA_CSP = /Content Security Policy|Content-Security-Policy|Refused to (load|apply|execute|connect|frame|create)/i;

export const test = base.extend<{ detectorCsp: string[] }>({
  detectorCsp: [async ({ context }, use) => {
    const violaciones: string[] = [];
    await context.exposeBinding('__cfViolacionCsp', (_origen, texto: string) => { violaciones.push(String(texto)); });
    await context.addInitScript(() => {
      document.addEventListener('securitypolicyviolation', (e) => {
        const w = window as unknown as { __cfViolacionCsp?: (t: string) => void };
        w.__cfViolacionCsp?.(`evento: ${e.effectiveDirective} bloqueado=${e.blockedURI} en ${e.sourceFile}:${e.lineNumber}`);
      }, true);
    });
    context.on('console', (m) => { if (PATRON_CONSOLA_CSP.test(m.text())) violaciones.push(`consola: ${m.text()}`); });
    await use(violaciones);
    // Margen para eventos en vuelo antes de cerrar.
    for (const p of context.pages()) { if (!p.isClosed()) await p.waitForTimeout(50).catch(() => {}); }
    expect(violaciones, 'violaciones de CSP').toEqual([]);
  }, { auto: true }],
});

export { expect };
