/**
 * H10-1: modo internet (Cloudflare Tunnel + Access, dominio gestio.farmaciespuigsoler.org). Solo presentación del
 * servidor: no cambia ningún dato ni consulta.
 *
 *  - El servidor sigue escuchando solo en 127.0.0.1:4747: el túnel (cloudflared) entra desde dentro del PC.
 *  - Host permitido: el dominio, 127.0.0.1 y localhost; cualquier otro → 421 sin cuerpo.
 *  - Segunda capa tras Cloudflare Access: toda petición exige Cf-Access-Jwt-Assertion con un JWT RS256 firmado con
 *    las claves públicas del equipo de Access (https://<equipo>.cloudflareaccess.com/cdn-cgi/access/certs), con el
 *    aud de la aplicación, el emisor del equipo y sin caducar. Si falta o no vale → 403 sin cuerpo.
 *  - Variables en .env.web (las pone Pío; la web nunca las escribe): CF_ACCESS_TEAM (nombre del equipo, lo que va
 *    antes de .cloudflareaccess.com) y CF_ACCESS_AUD (Application Audience (AUD) Tag de la aplicación). Si faltan o no
 *    valen, la web no arranca en modo internet (falla cerrada).
 *  - IP real: CF-Connecting-IP, solo si la petición pasó el JWT (si no, nunca se lee).
 *
 * Sin dependencias: la firma se comprueba con node:crypto. Solo sintaxis TypeScript borrable.
 */
import { createPublicKey, verify, type JsonWebKeyInput, type KeyObject } from 'node:crypto';

/** JWK pública (RSA) con su identificador. */
export type JsonWebKey = JsonWebKeyInput['key'] & { kid?: string };
import { isIP } from 'node:net';

export const DOMINIO_INTERNET = 'gestio.farmaciespuigsoler.org';
export const HOSTS_INTERNET: ReadonlySet<string> = new Set([DOMINIO_INTERNET, '127.0.0.1', 'localhost']);
export const CABECERA_JWT = 'cf-access-jwt-assertion';
export const CABECERA_IP = 'cf-connecting-ip';
export const VARIABLES_ACCESS = ['CF_ACCESS_TEAM', 'CF_ACCESS_AUD'] as const;
/** Margen de reloj entre Cloudflare y el PC al comprobar exp/nbf/iat (segundos). */
export const MARGEN_RELOJ_S = 30;
/** Pedir de nuevo las claves si llega un kid desconocido, como mucho una vez por minuto; y en cualquier caso cada hora. */
const REFRESCO_MIN_MS = 60 * 1000;
const REFRESCO_MAX_MS = 60 * 60 * 1000;
const LARGO_MAX_JWT = 8192;

export interface ConfigAccess {
  equipo: string;
  aud: string;
  /** https://<equipo>.cloudflareaccess.com */
  emisor: string;
  /** https://<equipo>.cloudflareaccess.com/cdn-cgi/access/certs */
  urlClaves: string;
}
export type ResultadoConfigAccess = { ok: true; config: ConfigAccess } | { ok: false; codigo: string };

/**
 * Configuración de Access a partir de .env.web. Equipo: nombre (p. ej. «farmacies») o el dominio completo
 * («farmacies.cloudflareaccess.com», con o sin https://). AUD: el tag de la aplicación (hexadecimal, 32–128).
 */
export function configuracionAccess(env: Readonly<Record<string, string | undefined>>): ResultadoConfigAccess {
  const equipo0 = (env.CF_ACCESS_TEAM ?? '').trim().toLowerCase().replace(/^https:\/\//, '').replace(/\/+$/, '').replace(/\.cloudflareaccess\.com$/, '');
  const aud = (env.CF_ACCESS_AUD ?? '').trim().toLowerCase();
  if (equipo0 === '') return { ok: false, codigo: 'CF_ACCESS_TEAM_AUSENTE' };
  if (!/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(equipo0)) return { ok: false, codigo: 'CF_ACCESS_TEAM_NO_VALIDO' };
  if (aud === '') return { ok: false, codigo: 'CF_ACCESS_AUD_AUSENTE' };
  if (!/^[0-9a-f]{32,128}$/.test(aud)) return { ok: false, codigo: 'CF_ACCESS_AUD_NO_VALIDO' };
  const emisor = `https://${equipo0}.cloudflareaccess.com`;
  return { ok: true, config: { equipo: equipo0, aud, emisor, urlClaves: `${emisor}/cdn-cgi/access/certs` } };
}

/** Falla cerrada al arrancar: modo internet solo con REAL y con la configuración de Access válida. */
export function prepararInternet(modo: string, env: Readonly<Record<string, string | undefined>>): ConfigAccess {
  if (modo !== 'REAL') throw new Error('INTERNET_SOLO_EN_REAL');
  const c = configuracionAccess(env);
  if (!c.ok) throw new Error(`INTERNET_SIN_ACCESS: ${c.codigo}`);
  return c.config;
}

export type MotivoJwt = 'AUSENTE' | 'FORMATO' | 'ALGORITMO' | 'SIN_CLAVES' | 'CLAVE_DESCONOCIDA' | 'FIRMA' | 'AUD' | 'EMISOR' | 'CADUCADO' | 'AUN_NO_VALIDO';
export type ResultadoJwt = { ok: true } | { ok: false; motivo: MotivoJwt };

export interface VerificadorAccess {
  verificar(token: string | undefined): Promise<ResultadoJwt>;
}
export interface OpcionesVerificador {
  /** Claves públicas (JWK) del equipo. Por defecto, se piden a urlClaves. Inyectable en pruebas. */
  obtenerClaves?: () => Promise<readonly JsonWebKey[]>;
  /** ms */
  ahora?: () => number;
}

/** Claves de https://<equipo>.cloudflareaccess.com/cdn-cgi/access/certs ({ keys: JWK[] }). */
export async function pedirClavesAccess(url: string): Promise<JsonWebKey[]> {
  const r = await fetch(url, { signal: AbortSignal.timeout(5000), redirect: 'error' });
  if (!r.ok) throw new Error(`CLAVES_ACCESS_HTTP_${r.status}`);
  const j = (await r.json()) as { keys?: unknown };
  if (!Array.isArray(j.keys)) throw new Error('CLAVES_ACCESS_SIN_KEYS');
  return j.keys as JsonWebKey[];
}

const B64URL = /^[A-Za-z0-9_-]+$/;
function json(parte: string): Record<string, unknown> | null {
  try {
    const v: unknown = JSON.parse(Buffer.from(parte, 'base64url').toString('utf8'));
    return v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : null;
  } catch { return null; }
}
const numero = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);

export function crearVerificadorAccess(config: ConfigAccess, opciones: OpcionesVerificador = {}): VerificadorAccess {
  const ahora = opciones.ahora ?? Date.now;
  const obtener = opciones.obtenerClaves ?? (() => pedirClavesAccess(config.urlClaves));
  let claves = new Map<string, KeyObject>();
  let pedidasAt = -Infinity;
  let enCurso: Promise<void> | null = null;
  const refrescar = async (forzar: boolean) => {
    if (enCurso !== null) { await enCurso; return; }
    const t = ahora();
    if (!forzar && t - pedidasAt < REFRESCO_MAX_MS && claves.size > 0) return;
    if (t - pedidasAt < REFRESCO_MIN_MS) return;
    enCurso ??= (async () => {
      pedidasAt = ahora();
      try {
        const m = new Map<string, KeyObject>();
        for (const k of await obtener()) {
          if (k.kty !== 'RSA' || typeof k.kid !== 'string' || (k.use !== undefined && k.use !== 'sig')) continue;
          try { m.set(k.kid, createPublicKey({ key: k, format: 'jwk' })); } catch { /* clave no válida: se ignora */ }
        }
        if (m.size > 0) claves = m;
      } catch (e) {
        // Sin claves: todas las peticiones 403 hasta que se puedan pedir (falla cerrada). Sin datos en el registro.
        console.warn(`Claves de Access no disponibles: ${(e instanceof Error ? e.message : String(e)).split('\n')[0]}`);
      } finally { enCurso = null; }
    })();
    await enCurso;
  };
  return {
    async verificar(token) {
      if (token === undefined || token === '') return { ok: false, motivo: 'AUSENTE' };
      if (token.length > LARGO_MAX_JWT) return { ok: false, motivo: 'FORMATO' };
      const partes = token.split('.');
      if (partes.length !== 3 || !partes.every((p) => B64URL.test(p))) return { ok: false, motivo: 'FORMATO' };
      const cab = json(partes[0]);
      const carga = json(partes[1]);
      if (cab === null || carga === null) return { ok: false, motivo: 'FORMATO' };
      // Solo RS256 (nunca «none» ni HMAC con la clave pública).
      if (cab.alg !== 'RS256' || typeof cab.kid !== 'string') return { ok: false, motivo: 'ALGORITMO' };
      await refrescar(false);
      if (!claves.has(cab.kid)) await refrescar(true);
      if (claves.size === 0) return { ok: false, motivo: 'SIN_CLAVES' };
      const clave = claves.get(cab.kid);
      if (clave === undefined) return { ok: false, motivo: 'CLAVE_DESCONOCIDA' };
      const firmaOk = verify('RSA-SHA256', Buffer.from(`${partes[0]}.${partes[1]}`), clave, Buffer.from(partes[2], 'base64url'));
      if (!firmaOk) return { ok: false, motivo: 'FIRMA' };
      const auds = Array.isArray(carga.aud) ? carga.aud : [carga.aud];
      if (!auds.some((a) => typeof a === 'string' && a.toLowerCase() === config.aud)) return { ok: false, motivo: 'AUD' };
      if (carga.iss !== config.emisor) return { ok: false, motivo: 'EMISOR' };
      const s = ahora() / 1000;
      if (!numero(carga.exp) || carga.exp <= s - MARGEN_RELOJ_S) return { ok: false, motivo: 'CADUCADO' };
      if ((carga.nbf !== undefined && (!numero(carga.nbf) || carga.nbf > s + MARGEN_RELOJ_S))
        || (carga.iat !== undefined && (!numero(carga.iat) || carga.iat > s + MARGEN_RELOJ_S))) return { ok: false, motivo: 'AUN_NO_VALIDO' };
      return { ok: true };
    },
  };
}

/** Host sin puerto, en minúsculas. */
export function hostDe(cabecera: string | undefined): string {
  return (cabecera ?? '').trim().toLowerCase().replace(/:\d+$/, '');
}

/** IP real de Cloudflare (CF-Connecting-IP) si la petición pasó el JWT; si no o no es una IP, la del socket. */
export function ipCliente(cabecera: string | string[] | undefined, pasoJwt: boolean, ipSocket: string): string {
  if (!pasoJwt || typeof cabecera !== 'string') return ipSocket;
  const v = cabecera.trim();
  return isIP(v) !== 0 ? v : ipSocket;
}

/** Origin aceptado en las escrituras: el dominio por HTTPS (a través del túnel); en local, http://host como antes. */
export function origenPermitido(host: string | undefined, internet: boolean): string {
  return internet && hostDe(host) === DOMINIO_INTERNET ? `https://${DOMINIO_INTERNET}` : `http://${host ?? ''}`;
}

/**
 * Cabeceras de seguridad de la web (las dos modalidades). CSP: solo el propio origen (el front compilado no tiene
 * scripts ni estilos en línea; React pone los estilos por CSSOM, que la CSP no bloquea; el hilo de Cashflow es un
 * fichero de /assets). La pantalla de acceso mantiene su propia CSP (CSP_ACCESO, más cerrada).
 */
export const CSP_WEB = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
  + "connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'";
export const PERMISSIONS_POLICY = 'camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=(), '
  + 'hid=(), midi=(), display-capture=(), fullscreen=(self)';
export const CABECERAS_SEGURIDAD: Readonly<Record<string, string>> = {
  'content-security-policy': CSP_WEB,
  'x-frame-options': 'DENY',
  'x-content-type-options': 'nosniff',
  // H10-1b: same-origin (no sale a terceros; con no-referrer el navegador enviaba «Origin: null» en los formularios).
  'referrer-policy': 'same-origin',
  'permissions-policy': PERMISSIONS_POLICY,
};

/** Línea de registro: solo método, ruta (el patrón, nunca valores), estado y tiempo. */
export function lineaRegistro(metodo: string, patron: string | undefined, estado: number, ms: number): string {
  return `${metodo} ${patron ?? '(sin ruta)'} ${estado} ${Math.round(ms)}ms`;
}
