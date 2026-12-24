/**
 * Servidor local de la web ControlFarmacias fase 1. Solo lectura y solo 127.0.0.1.
 *
 *   CF_MODO=FIXTURES (por defecto) | REAL, o --modo=...   — REAL solo lo ejecuta Pío (npm run dev:real
 *   o iniciar_web.cmd).
 *   Puerto fijo 4747. CF_PUERTO solo se admite en FIXTURES (Playwright); en REAL, si no es 4747, no arranca.
 *
 * Acceso con contraseña (H4b, server/acceso.ts): sin sesión, cualquier ruta devuelve la pantalla de acceso
 * (HTML autónomo) y cualquier /api/* devuelve 401. Solo POST /api/login y /api/logout admiten POST, salvo la
 * escritura del módulo Trabajadores (TA1: POST/PUT en /api/rrhh/trabajadoras…, con sesión y Origin) y, H6, las marcas
 * de pago y la forma de pago por proveedor (/api/pagos/…, mismas condiciones; en REAL, con la credencial de pagos).
 *
 * Sirve la API /api/* y, si existe, el front compilado (dist/).
 *
 * H10-1, modo internet (npm run start:internet = vite build + node, sin servidor de desarrollo ni recarga en caliente;
 * solo REAL): sigue escuchando en 127.0.0.1:4747 y añade la segunda capa tras Cloudflare Tunnel + Access
 * (server/internet.ts): Host permitido (421), JWT de Access en toda petición (403), cookie Secure, 30 min de
 * inactividad, bloqueo de 15 min por IP real y registro de método, ruta, estado y tiempo. GET /salud: «ok» sin sesión.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parseEnv } from 'node:util';
import Fastify, { type FastifyReply, type FastifyRequest } from 'fastify';
import fastifyStatic from '@fastify/static';
import { FARMACIA, UUID_RE, type Contrato } from './contrato.ts';
import { crearAdaptadorFixtures } from './adaptador_fixtures.ts';
import {
  BLOQUEO_INTERNET_MS, CLAVE_FIXTURES, CSP_ACCESO, INACTIVIDAD_INTERNET_MS, USUARIO, cookieBorrada, cookieSesion, crearAcceso,
  crearHash, destinoSeguro, leerHash, paginaAcceso, tokenDeCookie, verificarClave, type Acceso, type AvisoAcceso, type FuentesAcceso,
} from './acceso.ts';
import {
  CABECERAS_SEGURIDAD, CABECERA_IP, CABECERA_JWT, HOSTS_INTERNET, crearVerificadorAccess, hostDe, ipCliente, lineaRegistro,
  origenPermitido, prepararInternet, type ConfigAccess, type OpcionesVerificador,
} from './internet.ts';
import { esEscrituraRrhh, registrarRrhh } from './rrhh/rutas.ts';
import { AUTOR_HISTORIAL } from './rrhh/contrato.ts';
import type { AdaptadorRrhh } from './rrhh/adaptador_fixtures.ts';
import { esEscrituraPagos, registrarPagos } from './pagos/rutas.ts';
import type { AlmacenPagosAsync } from './pagos/almacen.ts';
import type { LectorPagos } from './pagos/adaptador_real.ts';
import { esEscrituraCashflow, registrarCashflow } from './cashflow/rutas.ts';
import type { DatosCashflow } from './cashflow/cashflow.ts';
import type { PrevisionesCashflow } from './cashflow/apuntes.ts';
import type { AlmacenCashflowAsync } from './cashflow/almacen.ts';
import type { AsignacionCifFila } from './cashflow/cif_fila.ts';

/** Siempre 127.0.0.1, también en modo internet (H10-1: el túnel entra desde dentro del PC). Nunca 0.0.0.0. */
export const HOST = '127.0.0.1';
export const PUERTO_FIJO = 4747;
const MODOS = ['FIXTURES', 'REAL'] as const;
type Modo = (typeof MODOS)[number];
const POST_PERMITIDOS = new Set(['/api/login', '/api/logout']);
export const RUTA_SALUD = '/salud';

/**
 * Modo: argumento --modo=REAL|FIXTURES (lo usa `npm run dev:real`, portable a cmd de Windows) o CF_MODO.
 * Si ambos están y no coinciden, no arranca (falla cerrado).
 */
function leerModo(): Modo {
  const arg = process.argv.find((a) => a.startsWith('--modo='))?.slice('--modo='.length);
  const env = process.env.CF_MODO;
  if (arg !== undefined && env !== undefined && arg !== env) throw new Error(`CF_MODO_CONTRADICTORIO: --modo=${arg} y CF_MODO=${env}`);
  const m = arg ?? env ?? 'FIXTURES';
  if (!(MODOS as readonly string[]).includes(m)) throw new Error(`CF_MODO_NO_VALIDO: ${m}`);
  return m as Modo;
}

export function leerPuerto(modo: Modo): number {
  const v = process.env.CF_PUERTO;
  if (v === undefined || v === '') return PUERTO_FIJO;
  if (modo === 'REAL' && v !== String(PUERTO_FIJO)) throw new Error(`CF_PUERTO_NO_PERMITIDO_EN_REAL: el puerto es fijo (${PUERTO_FIJO})`);
  const n = Number(v);
  if (!Number.isInteger(n) || n <= 0 || n > 65535) throw new Error('CF_PUERTO_NO_VALIDO');
  return n;
}

async function crearContrato(modo: Modo): Promise<{
  contrato: Contrato; cerrar: () => Promise<void>; leerPagos?: LectorPagos; leerCashflow?: () => Promise<DatosCashflow & { previsiones: PrevisionesCashflow; cif_fila: AsignacionCifFila }>;
}> {
  if (modo === 'FIXTURES') return { contrato: crearAdaptadorFixtures(), cerrar: async () => {} };
  const { crearAdaptadorReal } = await import('./adaptador_real.ts');
  const real = crearAdaptadorReal();
  return { contrato: real.contrato, cerrar: real.cerrar, leerPagos: real.leerPagos, leerCashflow: real.leerCashflow };
}

/**
 * H6-REAL: marcas de pago y forma de pago por proveedor en REAL. Lectura con cf_lectura (siempre); escritura con la
 * credencial propia CF_PAGOS_USER / CF_PAGOS_PASSWORD de .env.web (rol cf_pagos_web) y pool propio de 2 conexiones. Si
 * falta o no vale, Vencimientos funciona en solo lectura con «Falta configurar la credencial de pagos».
 * FIXTURES: almacén en memoria (undefined: lo crea registrarPagos).
 */
async function crearAlmacenPagos(modo: Modo, leerPagos?: LectorPagos): Promise<AlmacenPagosAsync | undefined> {
  if (modo === 'FIXTURES') return undefined;
  if (!leerPagos) throw new Error('PAGOS_REAL_SIN_LECTURA');
  const { configuracionPagos, crearAlmacenPagosReal, crearPoolPagos } = await import('./pagos/adaptador_real.ts');
  const { leerEnvWeb } = await import('./rrhh/adaptador_real.ts');
  const c = configuracionPagos(leerEnvWeb());
  if (!c.ok) console.warn(`Pagos en solo lectura: ${c.codigo}`);
  return crearAlmacenPagosReal({ lector: leerPagos, pool: c.ok ? crearPoolPagos(c.config) : null });
}

/**
 * H7-AP1: apuntes manuales de Cashflow en REAL. Lectura con cf_lectura (con el cashflow, siempre); escritura con la
 * credencial propia CF_CASHFLOW_USER / CF_CASHFLOW_PASSWORD de .env.web (rol cf_cashflow_web) y pool propio de 2
 * conexiones. Si falta o no vale, Cashflow funciona en solo lectura con «Falta configurar la credencial de Cashflow».
 * FIXTURES: almacén en memoria (undefined: lo crea registrarCashflow).
 */
async function crearAlmacenCashflow(modo: Modo): Promise<AlmacenCashflowAsync | undefined> {
  if (modo === 'FIXTURES') return undefined;
  const { configuracionCashflow, crearAlmacenCashflowReal, crearPoolCashflow } = await import('./cashflow/adaptador_real.ts');
  const { leerEnvWeb } = await import('./rrhh/adaptador_real.ts');
  const c = configuracionCashflow(leerEnvWeb());
  if (!c.ok) console.warn(`Cashflow en solo lectura: ${c.codigo}`);
  return crearAlmacenCashflowReal({ pool: c.ok ? crearPoolCashflow(c.config) : null });
}

/**
 * Hash de acceso. FIXTURES: contraseña ficticia fija. REAL: CF_WEB_PASSWORD_HASH leído del propio .env.web
 * (no del entorno del proceso); sin hash válido no arranca, y tampoco si el hash admite la contraseña ficticia.
 */
async function crearGestorAcceso(modo: Modo, internet: boolean, ahora?: () => number): Promise<Acceso> {
  // H10-1: en modo internet, bloqueo de 15 min (por IP) y caducidad por 30 min de inactividad.
  const opciones = internet ? { bloqueoMs: BLOQUEO_INTERNET_MS, inactividadMs: INACTIVIDAD_INTERNET_MS } : {};
  if (modo === 'FIXTURES') return crearAcceso(leerHash(await crearHash(CLAVE_FIXTURES)), ahora, opciones);
  const { RUTA_ENV_WEB } = await import('./adaptador_real.ts');
  if (!existsSync(RUTA_ENV_WEB)) throw new Error('ENV_WEB_AUSENTE');
  const hash = leerHash(parseEnv(readFileSync(RUTA_ENV_WEB, 'utf8')).CF_WEB_PASSWORD_HASH);
  if (await verificarClave(CLAVE_FIXTURES, hash)) throw new Error('HASH_ACCESO_ES_EL_DE_FIXTURES');
  return crearAcceso(hash, ahora, opciones);
}

/**
 * H10-1: modo internet. `access`: equipo y AUD de Cloudflare Access (prepararInternet, de .env.web). En pruebas se
 * inyectan las claves públicas y el reloj. Sin `internet`, el servidor local de siempre.
 */
export interface OpcionesServidor {
  internet?: { access: ConfigAccess; obtenerClaves?: OpcionesVerificador['obtenerClaves']; ahora?: () => number };
}

/** Figtree empaquetada por Vite (dist/assets): única cosa pública además del formulario. */
function fuentesAcceso(dist: string): { fuentes: FuentesAcceso; publicas: Set<string> } {
  const fuentes: FuentesAcceso = {};
  const publicas = new Set<string>();
  const dir = join(dist, 'assets');
  if (!existsSync(dir)) return { fuentes, publicas };
  for (const f of readdirSync(dir)) {
    const m = /^figtree-latin-(400|600|800)-normal-[A-Za-z0-9_-]+\.woff2$/.exec(f);
    if (!m) continue;
    const ruta = `/assets/${f}`;
    fuentes[Number(m[1]) as 400 | 600 | 800] = ruta;
    publicas.add(ruta);
  }
  return { fuentes, publicas };
}

function ruta(req: FastifyRequest): string {
  return req.url.split('?')[0];
}

/**
 * TA-REAL: módulo Trabajadores en REAL. Credencial propia (CF_TRAB_USER / CF_TRAB_PASSWORD de .env.web, rol
 * cf_trabajadores_web) y pool propio de 2 conexiones. Si falta o no vale, el resto de la web arranca igual y el módulo
 * muestra el motivo («Falta configurar la credencial de Trabajadores»). FIXTURES: datos de ejemplo en memoria.
 */
async function crearRrhh(modo: Modo): Promise<{ adaptador?: AdaptadorRrhh; sinConexion?: { codigo: string; mensaje: string } }> {
  if (modo === 'FIXTURES') return {};
  const { configuracionRrhh, crearAdaptadorRrhhReal, crearPoolRrhh, leerEnvWeb } = await import('./rrhh/adaptador_real.ts');
  const c = configuracionRrhh(leerEnvWeb());
  if (!c.ok) {
    console.warn(`Trabajadores sin conexión: ${c.codigo}`);
    return { sinConexion: { codigo: c.codigo, mensaje: c.mensaje } };
  }
  return { adaptador: crearAdaptadorRrhhReal({ pool: crearPoolRrhh(c.config) }) };
}

/** Módulos que pueden escribir, en el orden en que salen en el pie del lateral. */
export type ModuloEscritura = 'Trabajadores' | 'Pagos' | 'Cashflow';

/**
 * H6-REAL-2: módulos con escritura activa en REAL, para el rótulo del lateral. Cada uno aparece solo si su credencial
 * está configurada (Trabajadores: adaptador creado; Pagos y, H7-AP1, Cashflow: almacén sin `sinEscritura`). FIXTURES:
 * lista vacía (el pie de FIXTURES no cambia). Nunca nombres de usuario ni datos de conexión.
 */
export function modulosEscritura(
  modo: Modo,
  r: { trabajadores: boolean; pagos: Pick<AlmacenPagosAsync, 'sinEscritura'> | undefined; cashflow?: Pick<AlmacenCashflowAsync, 'sinEscritura'> | undefined },
): ModuloEscritura[] {
  if (modo !== 'REAL') return [];
  const m: ModuloEscritura[] = [];
  if (r.trabajadores) m.push('Trabajadores');
  if (r.pagos !== undefined && r.pagos.sinEscritura === null) m.push('Pagos');
  if (r.cashflow !== undefined && r.cashflow.sinEscritura === null) m.push('Cashflow');
  return m;
}

export async function crearServidor(modo: Modo, opciones: OpcionesServidor = {}) {
  const internet = opciones.internet !== undefined;
  const verificador = opciones.internet === undefined ? null
    : crearVerificadorAccess(opciones.internet.access, { obtenerClaves: opciones.internet.obtenerClaves, ahora: opciones.internet.ahora });
  const { contrato, cerrar, leerPagos, leerCashflow } = await crearContrato(modo);
  const rrhh = await crearRrhh(modo);
  const almacenPagos = await crearAlmacenPagos(modo, leerPagos);
  const almacenCashflow = await crearAlmacenCashflow(modo);
  const acceso = await crearGestorAcceso(modo, internet, opciones.internet?.ahora);
  const dist = join(import.meta.dirname, '..', 'dist');
  const { fuentes, publicas } = fuentesAcceso(dist);
  /** H10-1: peticiones que pasaron el JWT de Access (solo entonces se lee CF-Connecting-IP). */
  const conJwt = new WeakSet<FastifyRequest>();

  // H10-1: sin registro de peticiones de Fastify (llevaría URL con valores); el propio, en modo internet, solo con
  // método, patrón de ruta, estado y tiempo.
  // Nivel warn: los registros de petición de Fastify (nivel info, con URL y cabeceras) no se emiten; en modo internet,
  // solo la línea de lineaRegistro (H10-1).
  const app = Fastify({ logger: { level: 'warn' }, bodyLimit: 4096 });
  app.addHook('onClose', async () => { await cerrar(); await rrhh.adaptador?.cerrar?.(); await almacenPagos?.cerrar?.(); await almacenCashflow?.cerrar?.(); });

  const enviarAcceso = (reply: FastifyReply, codigo: number, aviso: AvisoAcceso, destino: string) =>
    reply.code(codigo)
      .header('content-security-policy', CSP_ACCESO)
      .header('cache-control', 'no-store')
      .type('text/html; charset=utf-8')
      .send(paginaAcceso({ aviso, destino, modo, fuentes }));

  // Cabeceras de seguridad comunes (H10-1: CSP del propio origen, X-Frame-Options, nosniff, Referrer-Policy
  // same-origin (H10-1b) y Permissions-Policy mínima). Fastify no envía cabeceras de versión. La pantalla de acceso sustituye
  // la CSP por la suya (CSP_ACCESO).
  app.addHook('onRequest', async (_req, reply) => {
    for (const [k, v] of Object.entries(CABECERAS_SEGURIDAD)) reply.header(k, v);
  });
  // Solo peticiones dirigidas a la máquina local (defensa frente a DNS rebinding). H10-1, modo internet: además el
  // dominio; cualquier otro Host → 421 sin cuerpo.
  app.addHook('onRequest', async (req, reply) => {
    const host = hostDe(req.headers.host);
    if (internet) { if (!HOSTS_INTERNET.has(host)) return reply.code(421).send(); return; }
    if (host !== '127.0.0.1' && host !== 'localhost') return reply.code(403).send({ error: 'HOST_NO_LOCAL' });
  });
  // H10-1, modo internet: segunda capa tras Cloudflare Access. Toda petición (también /salud y la pantalla de acceso)
  // exige un JWT de Access válido; si falta o no vale → 403 sin cuerpo.
  if (verificador !== null) {
    app.addHook('onRequest', async (req, reply) => {
      const v = req.headers[CABECERA_JWT];
      const r = await verificador.verificar(typeof v === 'string' ? v : undefined);
      if (!r.ok) return reply.code(403).header('cache-control', 'no-store').send();
      conJwt.add(req);
    });
    app.addHook('onResponse', async (req, reply) => {
      console.log(lineaRegistro(req.method, req.routeOptions?.url, reply.statusCode, reply.elapsedTime));
    });
  }
  // Solo lectura: GET/HEAD; POST únicamente en /api/login y /api/logout, y solo desde el mismo origen.
  // TA1/TA2: única excepción, la escritura del módulo Trabajadores (esEscrituraRrhh: POST/PUT en /api/rrhh/trabajadoras…
  // y, TA2, POST /api/rrhh/eventos y /api/rrhh/eventos/deshacer),
  // con sesión, Origin obligatorio y JSON (server/rrhh/rutas.ts).
  // H6 (excepción autorizada por Marc): marcas de pago y forma de pago por proveedor (esEscrituraPagos, /api/pagos/…;
  // H6-REAL: en REAL, con cf_pagos_web; sin su credencial, 503). Nunca facturas, vencimientos ni conciliación.
  // H7-AP1: apuntes manuales de Cashflow (esEscrituraCashflow, /api/cashflow/…; en REAL, con cf_cashflow_web; sin su
  // credencial, 503). Nunca lo importado del Excel.
  app.addHook('onRequest', async (req, reply) => {
    if (req.method === 'GET' || req.method === 'HEAD') return;
    const escrituraRrhh = esEscrituraRrhh(req.method, ruta(req)) || esEscrituraPagos(req.method, ruta(req)) || esEscrituraCashflow(req.method, ruta(req));
    if (!escrituraRrhh && (req.method !== 'POST' || !POST_PERMITIDOS.has(ruta(req)))) return reply.code(405).send({ error: 'SOLO_LECTURA' });
    const origen = req.headers.origin;
    const sitio = req.headers['sec-fetch-site'];
    // H10-1b: origen exacto en todos los formularios (también entrar y salir); «Origin: null» se rechaza siempre.
    if (origen !== undefined && origen !== origenPermitido(req.headers.host, internet)) return reply.code(403).send({ error: 'ORIGEN_NO_PERMITIDO' });
    if (sitio !== undefined && sitio !== 'same-origin' && sitio !== 'none') return reply.code(403).send({ error: 'ORIGEN_NO_PERMITIDO' });
  });
  // Sesión obligatoria salvo login, logout, /salud (H10-1) y las fuentes de la pantalla de acceso.
  app.addHook('onRequest', async (req, reply) => {
    const r = ruta(req);
    if (req.method === 'POST' && POST_PERMITIDOS.has(r)) return; // login/logout; la escritura RRHH sí exige sesión
    if ((req.method === 'GET' || req.method === 'HEAD') && r === RUTA_SALUD) return;
    if (publicas.has(r)) return;
    if (acceso.sesionValida(tokenDeCookie(req.headers.cookie))) return;
    if (r.startsWith('/api/') || r.startsWith('/assets/')) {
      return reply.code(401).header('cache-control', 'no-store').send({ error: 'NO_AUTENTICADO' });
    }
    return enviarAcceso(reply, 401, null, destinoSeguro(r));
  });

  app.addContentTypeParser('application/x-www-form-urlencoded', { parseAs: 'string' }, (_req, cuerpo, hecho) => {
    hecho(null, Object.fromEntries(new URLSearchParams(cuerpo as string)));
  });

  app.post<{ Body: Record<string, string> | undefined }>('/api/login', async (req, reply) => {
    const b = req.body && typeof req.body === 'object' ? req.body : {};
    const destino = destinoSeguro(b.destino);
    // H10-1: en modo internet, los fallos se cuentan por IP real de Cloudflare (solo si pasó el JWT); en local, como antes.
    const origen = internet ? ipCliente(req.headers[CABECERA_IP], conJwt.has(req), req.ip) : undefined;
    const r = await acceso.entrar(typeof b.usuario === 'string' ? b.usuario : '', typeof b.clave === 'string' ? b.clave : '', origen);
    if (r.tipo === 'ok') return reply.code(303).header('set-cookie', cookieSesion(r.token, internet)).header('cache-control', 'no-store').redirect(destino, 303);
    return enviarAcceso(reply, r.tipo === 'bloqueado' ? 429 : 401, r.tipo, destino);
  });
  app.post('/api/logout', async (req, reply) => {
    acceso.salir(tokenDeCookie(req.headers.cookie));
    return reply.header('set-cookie', cookieBorrada(internet)).header('cache-control', 'no-store').redirect('/', 303);
  });
  // H10-1: comprobación del túnel: «ok», sin datos y sin sesión (en modo internet, con el JWT de Access).
  app.get(RUTA_SALUD, async (_req, reply) => reply.header('cache-control', 'no-store').type('text/plain; charset=utf-8').send('ok'));

  // H6-REAL-2: `escritura` = módulos con credencial de escritura configurada (solo REAL; en FIXTURES, []).
  const escritura = modulosEscritura(modo, { trabajadores: rrhh.adaptador !== undefined, pagos: almacenPagos, cashflow: almacenCashflow });
  app.get('/api/estado', async () => ({ modo, farmacia: FARMACIA, solo_lectura: true, usuario: USUARIO, escritura }));
  app.get('/api/inicio', () => contrato.inicio());
  app.get('/api/facturas', () => contrato.facturas());
  app.get<{ Params: { id: string } }>('/api/facturas/:id', async (req, reply) => {
    if (!UUID_RE.test(req.params.id)) return reply.code(400).send({ error: 'ID_NO_VALIDO' });
    const dto = await contrato.facturaDetalle(req.params.id.toLowerCase());
    if (dto === null) return reply.code(404).send({ error: 'FACTURA_NO_ENCONTRADA' });
    return dto;
  });
  app.get('/api/conciliacion', () => contrato.conciliacionBandeja());
  app.get('/api/vencimientos', () => contrato.vencimientos());
  app.get('/api/proveedores', () => contrato.proveedores());
  app.get('/api/configuracion', () => contrato.configuracion());
  // TA1: módulo Trabajadores (FIXTURES: datos de ejemplo en memoria; TA-REAL: tablas reales con cf_trabajadores_web).
  // TA1-2 (decisión de Pío): autor del historial "Marc" (en REAL, cf.autor de cada transacción).
  registrarRrhh(app, { modo, quien: AUTOR_HISTORIAL, ...rrhh, sesionValida: (req) => acceso.sesionValida(tokenDeCookie(req.headers.cookie)) });
  // H6: pantalla Vencimientos (FIXTURES: marcas y formas en memoria; H6-REAL: tablas de la migración 35, lectura con
  // cf_lectura y escritura con cf_pagos_web; sin credencial de pagos, solo lectura).
  const pagos = registrarPagos(app, {
    modo, contrato, quien: AUTOR_HISTORIAL, almacen: almacenPagos, sesionValida: (req) => acceso.sesionValida(tokenDeCookie(req.headers.cookie)),
  });
  // H7: Cashflow (sustituye al cashflow por semanas de H3a). FIXTURES: datos ficticios con la forma del contrato +
  // vencimientos de H6. H7-REAL: tablas cf_cashflow_* (migración 38) con cf_lectura, importación vigente. H7-AP1: apuntes
  // manuales (migración 40): lectura con cf_lectura; escritura con cf_cashflow_web (FIXTURES: en memoria), autor «Marc».
  registrarCashflow(app, {
    modo, pantallaPagos: pagos.pantalla, leerReal: leerCashflow, quien: AUTOR_HISTORIAL, almacen: almacenCashflow,
    sesionValida: (req) => acceso.sesionValida(tokenDeCookie(req.headers.cookie)),
  });

  // Errores: mensaje genérico al cliente; nunca filas ni datos de conexión.
  app.setErrorHandler((err, _req, reply) => {
    app.log.error({ msg: (err instanceof Error ? err.message : String(err)).split('\n')[0] });
    const codigo = (err as { statusCode?: number }).statusCode;
    if (codigo !== undefined && codigo >= 400 && codigo < 500) return reply.code(codigo).send({ error: 'PETICION_NO_VALIDA' });
    reply.code(500).send({ error: 'ERROR_INTERNO' });
  });

  if (existsSync(dist)) {
    await app.register(fastifyStatic, { root: dist, wildcard: false });
    app.setNotFoundHandler((req, reply) => {
      if (req.url.startsWith('/api/')) return reply.code(404).send({ error: 'NO_ENCONTRADO' });
      return reply.sendFile('index.html');
    });
  }
  return app;
}

/** H10-1: modo internet con --internet (npm run start:internet). */
export function leerInternet(argv: readonly string[] = process.argv): boolean {
  return argv.includes('--internet');
}

if (import.meta.main) {
  const modo = leerModo();
  const puerto = leerPuerto(modo);
  // H10-1: modo internet solo en REAL y con CF_ACCESS_TEAM y CF_ACCESS_AUD válidos en .env.web; si no, no arranca.
  let opciones: OpcionesServidor = {};
  if (leerInternet()) {
    const { leerEnvWeb } = await import('./rrhh/adaptador_real.ts');
    opciones = { internet: { access: prepararInternet(modo, leerEnvWeb()) } };
  }
  const app = await crearServidor(modo, opciones);
  await app.listen({ host: HOST, port: puerto });
  console.log(`ControlFarmacias web · modo ${modo}${opciones.internet ? ' · internet (Cloudflare Access)' : ''} · http://${HOST}:${puerto}`);
}
