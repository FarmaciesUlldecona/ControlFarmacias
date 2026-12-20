// H7-NAV-1 (rendimiento, Pío 19/12/2026): previsión reconstruida de las columnas pasadas en un hilo aparte. Cada corte es
// una llamada entera al motor (≈ 170 ms con un Excel del tamaño de REAL); aquí no bloquea la pantalla: ◀ / ▶ responden
// enseguida y la previsión llega columna a columna. Mismo cálculo que en el hilo principal (previsionCorte): ninguna
// cifra cambia. Mensajes: { entrada } (una vez) y { cortes } (los que pida la pantalla, en ese orden).
import { previsionCorte, type Entrada, type PrevisionCorte } from '../server/cashflow/pasado.ts';

export type PeticionPasado = { entrada: Entrada } | { cortes: string[] };
export type RespuestaPasado = { corte: string; prevision: PrevisionCorte } | { corte: string; error: string };

const ambito = self as unknown as { postMessage(m: RespuestaPasado): void; onmessage: ((ev: MessageEvent<PeticionPasado>) => void) | null };
let entrada: Entrada | null = null;
const cola: string[] = [];
let ocupado = false;

function siguiente(): void {
  const corte = entrada === null ? undefined : cola.shift();
  if (corte === undefined || entrada === null) { ocupado = false; return; }
  try {
    ambito.postMessage({ corte, prevision: previsionCorte(entrada, corte) });
  } catch (e) {
    ambito.postMessage({ corte, error: e instanceof Error ? e.message : String(e) });
  }
  setTimeout(siguiente, 0);
}

ambito.onmessage = (ev) => {
  const m = ev.data;
  if ('entrada' in m) entrada = m.entrada;
  else cola.push(...m.cortes);
  if (!ocupado) { ocupado = true; setTimeout(siguiente, 0); }
};
