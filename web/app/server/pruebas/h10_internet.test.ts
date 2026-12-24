// H10-1: modo internet (Cloudflare Tunnel + Access). Servidor FIXTURES por inyección con la opción internet: claves RSA
// generadas aquí (sin red), JWT firmados en el test. Comprueba Host (421), JWT (ausente, caducado, firma mala, aud o
// emisor malos, algoritmo), falla cerrada sin variables, cookie, inactividad, bloqueo por IP, cabeceras, /salud,
// registros y que el modo local sigue como antes. Uso: npm run test:unit
import assert from 'node:assert/strict';
import { generateKeyPairSync, createHmac, sign, type KeyObject } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { after, describe, test } from 'node:test';
import { BLOQUEO_INTERNET_MS, CLAVE_FIXTURES, INACTIVIDAD_INTERNET_MS, MAX_FALLOS, USUARIO, cookieSesion, crearAcceso, crearHash, leerHash } from '../acceso.ts';
import { HOST, PUERTO_FIJO, RUTA_SALUD, crearServidor, leerInternet } from '../index.ts';
import {
  CABECERAS_SEGURIDAD, CSP_WEB, DOMINIO_INTERNET, configuracionAccess, crearVerificadorAccess, ipCliente, lineaRegistro,
  prepararInternet, type ConfigAccess, type JsonWebKey,
} from '../internet.ts';

const AUD = 'a'.repeat(64);
const ENV = { CF_ACCESS_TEAM: 'equipo-prueba', CF_ACCESS_AUD: AUD };
const ACCESS = (() => { const c = configuracionAccess(ENV); if (!c.ok) throw new Error(c.codigo); return c.config; })();
const par = () => generateKeyPairSync('rsa', { modulusLength: 2048 });
const BUENA = par();
const OTRA = par();
const KID = 'kid-1';
const jwk = (k: KeyObject, kid: string): JsonWebKey => ({ ...(k.export({ format: 'jwk' }) as JsonWebKey), kid, alg: 'RS256', use: 'sig' });
const T0 = 1_900_000_000_000;

function jwt(opciones: { privada?: KeyObject; kid?: string; alg?: string; carga?: Record<string, unknown>; hmac?: string } = {}): string {
  const cab = Buffer.from(JSON.stringify({ alg: opciones.alg ?? 'RS256', kid: opciones.kid ?? KID, typ: 'JWT' })).toString('base64url');
  const carga = Buffer.from(JSON.stringify({
    aud: [AUD], iss: ACCESS.emisor, exp: T0 / 1000 + 3600, iat: T0 / 1000 - 10, nbf: T0 / 1000 - 10, email: 'x@ejemplo.test', ...opciones.carga,
  })).toString('base64url');
  const datos = Buffer.from(`${cab}.${carga}`);
  const firma = opciones.hmac !== undefined ? createHmac('sha256', opciones.hmac).update(datos).digest() : sign('RSA-SHA256', datos, opciones.privada ?? BUENA.privateKey);
  return `${cab}.${carga}.${firma.toString('base64url')}`;
}

describe('H10-1: configuración de Access y falla cerrada', () => {
  test('nombres de las variables y formatos admitidos', () => {
    assert.deepEqual(ACCESS, {
      equipo: 'equipo-prueba', aud: AUD, emisor: 'https://equipo-prueba.cloudflareaccess.com',
      urlClaves: 'https://equipo-prueba.cloudflareaccess.com/cdn-cgi/access/certs',
    });
    for (const t of ['equipo-prueba.cloudflareaccess.com', 'https://equipo-prueba.cloudflareaccess.com/', ' Equipo-Prueba ']) {
      const c = configuracionAccess({ ...ENV, CF_ACCESS_TEAM: t });
      assert.ok(c.ok && c.config.equipo === 'equipo-prueba', t);
    }
  });
  test('sin variables o no válidas: la web no arranca en modo internet', () => {
    for (const [env, codigo] of [
      [{}, 'CF_ACCESS_TEAM_AUSENTE'], [{ CF_ACCESS_TEAM: 'equipo' }, 'CF_ACCESS_AUD_AUSENTE'], [{ CF_ACCESS_AUD: AUD }, 'CF_ACCESS_TEAM_AUSENTE'],
      [{ ...ENV, CF_ACCESS_TEAM: 'evil.com/x' }, 'CF_ACCESS_TEAM_NO_VALIDO'], [{ ...ENV, CF_ACCESS_AUD: 'corto' }, 'CF_ACCESS_AUD_NO_VALIDO'],
      [{ ...ENV, CF_ACCESS_TEAM: '' }, 'CF_ACCESS_TEAM_AUSENTE'],
    ] as const) {
      assert.deepEqual(configuracionAccess(env), { ok: false, codigo }, JSON.stringify(env));
      assert.throws(() => prepararInternet('REAL', env), new RegExp(`INTERNET_SIN_ACCESS: ${codigo}`));
    }
    // Solo en REAL (nunca FIXTURES, con su contraseña ficticia conocida, en internet).
    assert.throws(() => prepararInternet('FIXTURES', ENV), /INTERNET_SOLO_EN_REAL/);
    assert.deepEqual(prepararInternet('REAL', ENV), ACCESS);
  });
  test('escucha solo en 127.0.0.1:4747; start:internet construye una vez y sirve con node; dev:real igual', () => {
    assert.equal(HOST, '127.0.0.1');
    assert.equal(PUERTO_FIJO, 4747);
    const pkg = JSON.parse(readFileSync(join(import.meta.dirname, '..', '..', 'package.json'), 'utf8')) as { scripts: Record<string, string> };
    assert.equal(pkg.scripts['start:internet'], 'vite build && node server/index.ts --modo=REAL --internet');
    assert.equal(pkg.scripts['dev:real'], 'vite build && node server/index.ts --modo=REAL');
    assert.ok(!/0\.0\.0\.0|--watch|vite( |$)(?!build)/.test(pkg.scripts['start:internet']));
    assert.equal(leerInternet(['node', 'index.ts', '--modo=REAL', '--internet']), true);
    assert.equal(leerInternet(['node', 'index.ts', '--modo=REAL']), false);
    const fuente = readFileSync(join(import.meta.dirname, '..', 'index.ts'), 'utf8');
    assert.ok(!fuente.includes("'0.0.0.0'") && /app\.listen\(\{ host: HOST,/.test(fuente));
  });
});

describe('H10-1: verificación del JWT de Access', () => {
  let t = T0;
  let pedidas = 0;
  const v = crearVerificadorAccess(ACCESS, { ahora: () => t, obtenerClaves: async () => { pedidas++; return [jwk(BUENA.publicKey, KID)]; } });
  test('válido; ausente, formato, algoritmo, firma, kid, aud, emisor, caducado y futuro: no', async () => {
    assert.deepEqual(await v.verificar(jwt()), { ok: true });
    assert.deepEqual(await v.verificar(jwt({ carga: { aud: AUD } })), { ok: true }); // aud como texto
    for (const [token, motivo] of [
      [undefined, 'AUSENTE'], ['', 'AUSENTE'], ['a.b', 'FORMATO'], ['a.b.c', 'FORMATO'], ['x'.repeat(9000), 'FORMATO'],
      [jwt({ alg: 'none' }), 'ALGORITMO'], [jwt({ alg: 'HS256', hmac: 'secreto' }), 'ALGORITMO'],
      [jwt({ privada: OTRA.privateKey }), 'FIRMA'], [jwt({ kid: 'otro' }), 'CLAVE_DESCONOCIDA'],
      [jwt({ carga: { aud: ['b'.repeat(64)] } }), 'AUD'], [jwt({ carga: { aud: undefined } }), 'AUD'],
      [jwt({ carga: { iss: 'https://otro.cloudflareaccess.com' } }), 'EMISOR'],
      [jwt({ carga: { exp: T0 / 1000 - 60 } }), 'CADUCADO'], [jwt({ carga: { exp: undefined } }), 'CADUCADO'],
      [jwt({ carga: { nbf: T0 / 1000 + 600 } }), 'AUN_NO_VALIDO'],
    ] as const) assert.deepEqual(await v.verificar(token), { ok: false, motivo }, String(motivo));
    // Firma de otro token pegada a esta carga: no vale.
    const [c, p] = jwt({ carga: { email: 'otro@ejemplo.test' } }).split('.');
    assert.deepEqual(await v.verificar(`${c}.${p}.${jwt().split('.')[2]}`), { ok: false, motivo: 'FIRMA' });
  });
  test('claves: se piden una vez; kid desconocido, como mucho una vez por minuto', async () => {
    const antes = pedidas;
    await v.verificar(jwt({ kid: 'nuevo' }));
    assert.equal(pedidas, antes); // < 1 min desde la última
    t += 61_000;
    await v.verificar(jwt({ kid: 'nuevo' }));
    assert.equal(pedidas, antes + 1);
  });
  test('sin claves (no se pueden pedir): falla cerrada', async () => {
    const sin = crearVerificadorAccess(ACCESS, { ahora: () => T0, obtenerClaves: async () => { throw new Error('SIN_RED'); } });
    assert.deepEqual(await sin.verificar(jwt()), { ok: false, motivo: 'SIN_CLAVES' });
  });
  test('IP real: CF-Connecting-IP solo si pasó el JWT y es una IP', () => {
    assert.equal(ipCliente('203.0.113.7', true, '127.0.0.1'), '203.0.113.7');
    assert.equal(ipCliente('2001:db8::1', true, '127.0.0.1'), '2001:db8::1');
    assert.equal(ipCliente('203.0.113.7', false, '127.0.0.1'), '127.0.0.1');
    assert.equal(ipCliente('no-es-ip', true, '127.0.0.1'), '127.0.0.1');
    assert.equal(ipCliente(['203.0.113.7', '1.1.1.1'], true, '127.0.0.1'), '127.0.0.1');
  });
});

describe('H10-1: acceso en modo internet (sesión e intentos)', () => {
  test('caducidad por 30 min de inactividad; cada uso la renueva', async () => {
    let t = 0;
    const a = crearAcceso(leerHash(await crearHash('correcta-123')), () => t, { inactividadMs: INACTIVIDAD_INTERNET_MS });
    const r = await a.entrar(USUARIO, 'correcta-123');
    const tok = r.tipo === 'ok' ? r.token : null;
    t += INACTIVIDAD_INTERNET_MS - 1;
    assert.equal(a.sesionValida(tok), true);
    t += INACTIVIDAD_INTERNET_MS - 1;
    assert.equal(a.sesionValida(tok), true);
    t += INACTIVIDAD_INTERNET_MS + 1;
    assert.equal(a.sesionValida(tok), false);
    t += 1;
    assert.equal(a.sesionValida(tok), false);
  });
  test('5 fallos de una IP → 15 min bloqueada esa IP (también con la clave correcta); otra IP entra', async () => {
    let t = 0;
    const a = crearAcceso(leerHash(await crearHash('correcta-123')), () => t, { bloqueoMs: BLOQUEO_INTERNET_MS });
    for (let i = 1; i < MAX_FALLOS; i++) assert.deepEqual(await a.entrar(USUARIO, 'mala', 'A'), { tipo: 'error' });
    assert.deepEqual(await a.entrar(USUARIO, 'mala', 'A'), { tipo: 'bloqueado' });
    assert.deepEqual(await a.entrar(USUARIO, 'correcta-123', 'A'), { tipo: 'bloqueado' });
    assert.equal((await a.entrar(USUARIO, 'correcta-123', 'B')).tipo, 'ok');
    t += BLOQUEO_INTERNET_MS - 1;
    assert.equal(a.bloqueado('A'), true);
    t += 1;
    assert.equal((await a.entrar(USUARIO, 'correcta-123', 'A')).tipo, 'ok');
  });
  test('cookie del modo internet: HttpOnly, Secure, SameSite=Strict, sin caducidad (muere al cerrar el navegador)', () => {
    assert.equal(cookieSesion('tok', true), 'cf_sesion=tok; Path=/; HttpOnly; Secure; SameSite=Strict');
    assert.equal(cookieSesion('tok'), 'cf_sesion=tok; Path=/; HttpOnly; SameSite=Strict');
  });
});

describe('H10-1: servidor en modo internet (FIXTURES por inyección)', async () => {
  let t = T0;
  const app = await crearServidor('FIXTURES', { internet: { access: ACCESS, ahora: () => t, obtenerClaves: async () => [jwk(BUENA.publicKey, KID)] } });
  after(() => app.close());
  const H = (extra: Record<string, string> = {}) => ({ host: DOMINIO_INTERNET, 'cf-access-jwt-assertion': jwt({ carga: { exp: t / 1000 + 3600 } }), ...extra });
  const entrar = (clave: string, extra: Record<string, string> = {}) => app.inject({
    method: 'POST', url: '/api/login',
    headers: { ...H({ origin: `https://${DOMINIO_INTERNET}`, 'sec-fetch-site': 'same-origin', 'content-type': 'application/x-www-form-urlencoded' }), ...extra },
    payload: new URLSearchParams({ usuario: USUARIO, clave, destino: '/' }).toString(),
  });

  test('Host no permitido → 421 sin cuerpo (aunque traiga un JWT válido); el dominio, 127.0.0.1 y localhost sí', async () => {
    for (const host of ['evil.example', 'gestio.farmaciespuigsoler.org.evil.example', '192.168.1.10:4747', 'farmaciespuigsoler.org', '0.0.0.0:4747']) {
      const r = await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H({ host }) });
      assert.deepEqual([r.statusCode, r.body], [421, ''], host);
    }
    for (const host of [DOMINIO_INTERNET, 'GESTIO.farmaciespuigsoler.org', '127.0.0.1:4747', 'localhost:4747']) {
      assert.equal((await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H({ host }) })).statusCode, 200, host);
    }
  });
  test('JWT ausente, caducado, firma mala o aud mala → 403 sin cuerpo en toda ruta (también /salud y la pantalla de acceso)', async () => {
    for (const [nombre, jwtMalo] of [
      ['ausente', undefined], ['caducado', jwt({ carga: { exp: t / 1000 - 120 } })], ['firma mala', jwt({ privada: OTRA.privateKey })],
      ['aud mala', jwt({ carga: { aud: ['b'.repeat(64)] } })], ['emisor malo', jwt({ carga: { iss: 'https://otro.cloudflareaccess.com' } })],
    ] as const) {
      for (const [method, url] of [['GET', RUTA_SALUD], ['GET', '/'], ['GET', '/api/estado'], ['POST', '/api/login'], ['GET', '/assets/x.js']] as const) {
        const h: Record<string, string> = { host: DOMINIO_INTERNET };
        if (jwtMalo !== undefined) h['cf-access-jwt-assertion'] = jwtMalo;
        const r = await app.inject({ method, url, headers: h });
        assert.deepEqual([r.statusCode, r.body], [403, ''], `${nombre} ${method} ${url}`);
      }
    }
  });
  test('/salud: 200 «ok» sin sesión ni datos; el resto sin sesión, pantalla de acceso o 401', async () => {
    const r = await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H() });
    assert.deepEqual([r.statusCode, r.body, r.headers['content-type']], [200, 'ok', 'text/plain; charset=utf-8']);
    assert.equal(r.headers['set-cookie'], undefined);
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H() })).statusCode, 401);
    const p = await app.inject({ method: 'GET', url: '/', headers: H() });
    assert.equal(p.statusCode, 401);
    assert.match(p.body, /action="\/api\/login"/);
    assert.equal((await app.inject({ method: 'POST', url: RUTA_SALUD, headers: H() })).statusCode, 405);
  });
  test('cabeceras de seguridad en todas las respuestas; ninguna revela versión', async () => {
    for (const url of [RUTA_SALUD, '/', '/api/estado']) {
      const r = await app.inject({ method: 'GET', url, headers: H() });
      for (const [k, val] of Object.entries(CABECERAS_SEGURIDAD)) {
        if (k === 'content-security-policy' && url === '/') continue; // pantalla de acceso: su CSP propia, más cerrada
        assert.equal(r.headers[k], val, `${url} ${k}`);
      }
      for (const k of ['server', 'x-powered-by', 'x-aspnet-version', 'via']) assert.equal(r.headers[k], undefined, `${url} ${k}`);
    }
    assert.match(CSP_WEB, /default-src 'self'/);
    assert.doesNotMatch(CSP_WEB, /unsafe-inline|unsafe-eval|\*|https?:/);
    const r421 = await app.inject({ method: 'GET', url: '/', headers: { host: 'evil.example' } });
    assert.equal(r421.headers['x-frame-options'], 'DENY');
  });
  test('entrar (Origin https del dominio): cookie HttpOnly, Secure, SameSite=Strict, sin caducidad; Origin null rechazado', async () => {
    const r = await entrar(CLAVE_FIXTURES);
    assert.equal(r.statusCode, 303);
    assert.match(String(r.headers['set-cookie']), /^cf_sesion=[A-Za-z0-9_-]{43}; Path=\/; HttpOnly; Secure; SameSite=Strict$/);
    const cookie = String(r.headers['set-cookie']).split(';')[0];
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H({ cookie }) })).statusCode, 200);
    // Sin JWT, ni con la cookie.
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: { host: DOMINIO_INTERNET, cookie } })).statusCode, 403);
    // H10-1b: Origin null (con o sin Sec-Fetch-Site same-origin) u otro origen: no.
    assert.equal((await entrar(CLAVE_FIXTURES, { origin: 'null' })).statusCode, 403);
    assert.equal((await entrar(CLAVE_FIXTURES, { origin: 'null', 'sec-fetch-site': '' })).statusCode, 403);
    assert.equal((await entrar(CLAVE_FIXTURES, { origin: 'http://gestio.farmaciespuigsoler.org' })).statusCode, 403);
    assert.equal((await entrar(CLAVE_FIXTURES, { origin: 'https://evil.example' })).statusCode, 403);
    assert.equal((await entrar(CLAVE_FIXTURES, { origin: `https://${DOMINIO_INTERNET}` })).statusCode, 303);
    // Escritura con el origen https del dominio (Trabajadores/Pagos/Cashflow): pasa la comprobación de origen.
    const w = await app.inject({ method: 'PUT', url: '/api/pagos/formas/A50004324', headers: H({ cookie, origin: `https://${DOMINIO_INTERNET}`, 'sec-fetch-site': 'same-origin', 'content-type': 'application/json' }), payload: { forma: 'EFECTIVO' } });
    assert.equal(w.statusCode, 200, w.body);
    const w2 = await app.inject({ method: 'PUT', url: '/api/pagos/formas/A50004324', headers: H({ cookie, origin: `http://${DOMINIO_INTERNET}`, 'content-type': 'application/json' }), payload: { forma: 'TRANSFERENCIA' } });
    assert.equal(w2.statusCode, 403);
    // Salir: Origin null rechazado (la sesión sigue); con el origen del dominio, cookie borrada también con Secure.
    const sn = await app.inject({ method: 'POST', url: '/api/logout', headers: H({ cookie, origin: 'null', 'sec-fetch-site': 'same-origin' }) });
    assert.deepEqual([sn.statusCode, sn.headers['set-cookie']], [403, undefined]);
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H({ cookie }) })).statusCode, 200);
    const s = await app.inject({ method: 'POST', url: '/api/logout', headers: H({ cookie, origin: `https://${DOMINIO_INTERNET}`, 'sec-fetch-site': 'same-origin' }) });
    assert.match(String(s.headers['set-cookie']), /HttpOnly; Secure; SameSite=Strict; Max-Age=0/);
  });
  test('30 min sin actividad: la sesión caduca', async () => {
    const r = await entrar(CLAVE_FIXTURES);
    const cookie = String(r.headers['set-cookie']).split(';')[0];
    t += INACTIVIDAD_INTERNET_MS - 1000;
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H({ cookie }) })).statusCode, 200);
    t += INACTIVIDAD_INTERNET_MS + 1000;
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H({ cookie }) })).statusCode, 401);
  });
  test('5 fallos desde una IP real (CF-Connecting-IP) → 429 durante 15 min; otra IP entra', async () => {
    const A = { 'cf-connecting-ip': '203.0.113.10' };
    for (let i = 1; i < MAX_FALLOS; i++) assert.equal((await entrar('mala', A)).statusCode, 401);
    assert.equal((await entrar('mala', A)).statusCode, 429);
    assert.equal((await entrar(CLAVE_FIXTURES, A)).statusCode, 429);
    assert.equal((await entrar(CLAVE_FIXTURES, { 'cf-connecting-ip': '203.0.113.11' })).statusCode, 303);
    t += BLOQUEO_INTERNET_MS - 1000;
    assert.equal((await entrar(CLAVE_FIXTURES, A)).statusCode, 429);
    t += 2000;
    assert.equal((await entrar(CLAVE_FIXTURES, A)).statusCode, 303);
  });
  test('registros: solo método, patrón de ruta, estado y tiempo (sin cookies, tokens, CIF ni consultas)', async () => {
    const lineas: string[] = [];
    const previo = console.log;
    console.log = (...x: unknown[]) => { lineas.push(x.map(String).join(' ')); };
    let cookie = '';
    try {
      cookie = String((await entrar(CLAVE_FIXTURES)).headers['set-cookie']).split(';')[0];
      await app.inject({ method: 'GET', url: '/api/facturas/f0000000-0000-4000-8000-000000000001?q=secreto', headers: H({ cookie }) });
      await app.inject({ method: 'PUT', url: '/api/pagos/formas/es%20a-50004324', headers: H({ cookie, origin: `https://${DOMINIO_INTERNET}`, 'content-type': 'application/json' }), payload: { forma: 'TRANSFERENCIA' } });
      await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H() });
    } finally { console.log = previo; }
    assert.ok(lineas.length >= 4, JSON.stringify(lineas));
    for (const l of lineas) {
      assert.match(l, /^(GET|POST|PUT|HEAD) \S+ \d{3} \d+ms$/, l);
      for (const prohibido of [cookie.split('=')[1], 'secreto', 'f0000000', '50004324', 'eyJ', 'fixtures-ficticia']) assert.ok(!l.includes(prohibido), `${l} · ${prohibido}`);
    }
    assert.ok(lineas.some((l) => l.startsWith('GET /salud 200 ')));
    assert.ok(lineas.some((l) => l.startsWith('GET /api/facturas/:id 200 ')));
    assert.ok(lineas.some((l) => l.startsWith('PUT /api/pagos/formas/:cif ')));
    assert.equal(lineaRegistro('GET', undefined, 404, 1.4), 'GET (sin ruta) 404 1ms');
  });
});

describe('H10-1: el modo local sigue como antes', async () => {
  const app = await crearServidor('FIXTURES');
  after(() => app.close());
  const H = { host: '127.0.0.1:4747' };
  test('sin JWT: /salud 200 y el resto con la sesión de siempre; Host ajeno 403 HOST_NO_LOCAL', async () => {
    assert.deepEqual([(await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H })).body], ['ok']);
    assert.equal((await app.inject({ method: 'GET', url: '/api/estado', headers: H })).statusCode, 401);
    const r = await app.inject({ method: 'GET', url: RUTA_SALUD, headers: { host: DOMINIO_INTERNET } });
    assert.deepEqual([r.statusCode, r.json()], [403, { error: 'HOST_NO_LOCAL' }]);
  });
  test('entrar: cookie sin Secure (http://127.0.0.1); Origin http://host; Origin null rechazado en entrar y salir; cabeceras nuevas', async () => {
    const login = (extra: Record<string, string>) => app.inject({
      method: 'POST', url: '/api/login', headers: { ...H, 'content-type': 'application/x-www-form-urlencoded', ...extra },
      payload: new URLSearchParams({ usuario: USUARIO, clave: CLAVE_FIXTURES, destino: '/' }).toString(),
    });
    let cookie = '';
    for (const extra of [{}, { origin: 'http://127.0.0.1:4747' }, { origin: 'http://127.0.0.1:4747', 'sec-fetch-site': 'same-origin' }] as Record<string, string>[]) {
      const r = await login(extra);
      assert.equal(r.statusCode, 303, JSON.stringify(extra));
      assert.match(String(r.headers['set-cookie']), /^cf_sesion=[A-Za-z0-9_-]{43}; Path=\/; HttpOnly; SameSite=Strict$/);
      assert.equal(r.headers['referrer-policy'], 'same-origin');
      cookie = String(r.headers['set-cookie']).split(';')[0];
    }
    for (const extra of [{ origin: 'null' }, { origin: 'null', 'sec-fetch-site': 'same-origin' }] as Record<string, string>[]) {
      assert.deepEqual([(await login(extra)).statusCode], [403], JSON.stringify(extra));
      const s = await app.inject({ method: 'POST', url: '/api/logout', headers: { ...H, cookie, ...extra } });
      assert.deepEqual([s.statusCode, s.headers['set-cookie']], [403, undefined], JSON.stringify(extra));
    }
    assert.equal((await login({ origin: `https://${DOMINIO_INTERNET}` })).statusCode, 403);
    const s = await app.inject({ method: 'GET', url: RUTA_SALUD, headers: H });
    for (const [k, val] of Object.entries(CABECERAS_SEGURIDAD)) assert.equal(s.headers[k], val, k);
  });
  test('sin inactividad ni bloqueo por IP: como antes (5 fallos, 5 min, contador único)', async () => {
    let t = 0;
    const a = crearAcceso(leerHash(await crearHash('correcta-123')), () => t);
    const r = await a.entrar(USUARIO, 'correcta-123');
    t += 10 * INACTIVIDAD_INTERNET_MS;
    assert.equal(a.sesionValida(r.tipo === 'ok' ? r.token : null), true);
    // Sin origen (el servidor local nunca lo pasa): un solo contador, como antes.
    for (let i = 1; i < MAX_FALLOS; i++) assert.deepEqual(await a.entrar(USUARIO, 'mala'), { tipo: 'error' });
    assert.deepEqual(await a.entrar(USUARIO, 'mala'), { tipo: 'bloqueado' });
    assert.equal(a.bloqueado(), true);
  });
});

/** Tipo de ConfigAccess usado en las opciones (comprobación en compilación). */
export const _tipo: ConfigAccess = ACCESS;
