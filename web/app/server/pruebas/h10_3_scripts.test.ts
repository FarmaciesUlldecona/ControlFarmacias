// H10-3: comprobaciones estáticas de los scripts de arranque y parada del modo internet (no se ejecutan aquí;
// H10-3b: la ejecución real, en modo prueba y en otro puerto, se hace a mano con powershell.exe 5.1).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const ruta = (f: string) => fileURLToPath(new URL(`../../scripts/${f}`, import.meta.url));
const leer = (f: string) => readFileSync(ruta(f), 'utf8');
const ARRANQUE = leer('arranque_internet.ps1');
const PARAR = leer('parar_internet.ps1');
/** Código sin comentarios de línea (#…). */
const codigo = (s: string) => s.split(/\r?\n/).filter((l) => !/^\s*#/.test(l)).join('\n');

test('solo ASCII (Windows PowerShell 5.1 lee como ANSI los ficheros sin BOM)', () => {
  for (const [n, s] of [['arranque', ARRANQUE], ['parar', PARAR]]) assert.match(s, /^[\x09\x0a\x0d\x20-\x7e]*$/, n);
});

test('H10-3b: ninguna variable se llama como un parámetro (PowerShell no distingue mayúsculas) ni como una automática', () => {
  // «$null = …» es la forma de descartar un valor: permitida.
  const AUTOMATICAS = ['pid', 'host', 'input', 'args', 'error', 'home', 'matches', 'this', 'true', 'false', 'psitem', '_'];
  for (const [n, s] of [['arranque', ARRANQUE], ['parar', PARAR]]) {
    const bloque = s.slice(s.indexOf('param('), s.indexOf('\n)', s.indexOf('param(')));
    const parametros = [...bloque.matchAll(/\]\$(\w+)/g)].map((m) => m[1].toLowerCase());
    assert.ok(parametros.includes('puerto'), n);
    const cuerpo = codigo(s.slice(s.indexOf('\n)', s.indexOf('param('))));
    const asignadas = [...cuerpo.matchAll(/\$(\w+)\s*(?:\+)?=(?!=)/g), ...cuerpo.matchAll(/foreach\s*\(\s*\$(\w+)\s+in/gi)].map((m) => m[1].toLowerCase());
    for (const v of asignadas) {
      assert.ok(!parametros.includes(v), `${n}: $${v} es también un parámetro`);
      assert.ok(!AUTOMATICAS.includes(v), `${n}: $${v} es una variable automática`);
    }
  }
});

test('nunca .env*, nunca 0.0.0.0, nunca la salida de npm en el registro', () => {
  for (const s of [ARRANQUE, PARAR]) {
    assert.doesNotMatch(codigo(s), /\.env/i);
    assert.doesNotMatch(s, /0\.0\.0\.0/);
    assert.doesNotMatch(s, /GoogleDrive/i);
  }
  assert.doesNotMatch(codigo(ARRANQUE), /RedirectStandard|Start-Transcript|\*>|2>&1|Tee-Object/);
});

test('arranque: puerto 4747, fichero de parada, start:internet en web\\app, 30 s, 5 por hora, registro con rotación', () => {
  assert.match(ARRANQUE, /\[int\]\$Puerto = 4747/);
  assert.match(ARRANQUE, /\[string\]\$CarpetaLog = 'C:\\ControlFarmacias\\logs_web'/);
  assert.match(ARRANQUE, /\[string\]\$ComandoPrueba = ''/);
  assert.match(ARRANQUE, /'arranque_internet\.log'/);
  assert.match(ARRANQUE, /'PARAR_INTERNET'/);
  assert.match(ARRANQUE, /\[int\]\$EsperaSegundos = 30/);
  assert.match(ARRANQUE, /\[int\]\$MaxRelanzamientosHora = 5/);
  assert.match(ARRANQUE, /\$argumentos = @\('run', 'start:internet'\)/);
  assert.match(ARRANQUE, /-WorkingDirectory \$rutaApp/);
  assert.match(ARRANQUE, /\$rutaApp = Split-Path -Parent \$PSScriptRoot/);
  assert.match(ARRANQUE, /Get-NetTCPConnection -State Listen -LocalPort \$Puerto/);
  assert.match(ARRANQUE, /-gt 1MB/);
  assert.match(ARRANQUE, /\$rutaRegistro \+ '\.old'/);
  // Sin -ComandoPrueba, npm; el comando de prueba solo si se da.
  assert.match(ARRANQUE, /if \(\$ComandoPrueba -ne ''\)/);
  // Orden del bucle: parada, puerto y límite antes de lanzar.
  const bucle = ARRANQUE.slice(ARRANQUE.indexOf('while ($true)'));
  assert.ok(bucle.indexOf('$rutaParada') < bucle.indexOf('Start-Process'));
  assert.ok(bucle.indexOf('Get-EstadoPuerto') < bucle.indexOf('Start-Process'));
  assert.ok(bucle.indexOf('MaxRelanzamientosHora') < bucle.indexOf('Start-Process'));
  // Solo 'libre' deja arrancar (falla cerrado ante cualquier otro valor).
  assert.match(bucle, /if \(\$estadoPuerto -ne 'libre'\)/);
  // El registro: fecha, hora, evento y código, nada más.
  assert.match(ARRANQUE, /'\{0\} \{1\} codigo=\{2\}' -f \(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'\), \$Evento, \$Resultado/);
});

test('parar: fichero de parada, solo el node de 127.0.0.1:<puerto> y su árbol; -Reanudar', () => {
  assert.match(PARAR, /\[switch\]\$Reanudar/);
  assert.match(PARAR, /\[int\]\$Puerto = 4747/);
  assert.match(PARAR, /\[string\]\$CarpetaLog = 'C:\\ControlFarmacias\\logs_web'/);
  assert.match(PARAR, /Get-NetTCPConnection -State Listen -LocalAddress '127\.0\.0\.1' -LocalPort \$Puerto/);
  assert.match(PARAR, /\$proceso\.ProcessName -ne 'node'/);
  assert.match(PARAR, /taskkill\.exe \/PID \$idProceso \/T \/F/);
  assert.doesNotMatch(codigo(PARAR), /Stop-Process|taskkill(\.exe)? \/IM|Get-Process -Name/i);
  // El fichero de parada se crea antes de parar node.
  assert.ok(PARAR.indexOf('New-Item -ItemType File -Path $rutaParada') < PARAR.indexOf('taskkill.exe'));
  const reanudar = PARAR.slice(PARAR.indexOf('if ($Reanudar)'), PARAR.indexOf('# 1. Fichero de parada'));
  assert.match(reanudar, /Remove-Item -LiteralPath \$rutaParada/);
  assert.match(reanudar, /arranque_internet\.ps1/);
  assert.doesNotMatch(reanudar, /taskkill/);
  // En modo prueba nunca lanza la tarea programada (que es la del 4747).
  assert.match(reanudar, /if \(\$esNormal\) \{ \$tarea = Get-ScheduledTask/);
});

test('tarea: UTF-16 LE con BOM, al iniciar Windows, contraseña guardada, privilegios normales, sin límite', () => {
  const bruto = readFileSync(ruta('tarea_internet.xml'));
  assert.deepEqual([bruto[0], bruto[1]], [0xff, 0xfe], 'BOM UTF-16 LE');
  const TAREA = bruto.subarray(2).toString('utf16le');
  assert.match(TAREA, /^<\?xml version="1\.0" encoding="UTF-16"\?>/);
  assert.match(TAREA, /<BootTrigger>/);
  assert.match(TAREA, /<UserId>MOSTRADOR\\Usuari<\/UserId>/);
  assert.match(TAREA, /<LogonType>Password<\/LogonType>/);
  assert.match(TAREA, /<RunLevel>LeastPrivilege<\/RunLevel>/);
  assert.match(TAREA, /<ExecutionTimeLimit>PT0S<\/ExecutionTimeLimit>/);
  assert.match(TAREA, /<MultipleInstancesPolicy>IgnoreNew<\/MultipleInstancesPolicy>/);
  assert.match(TAREA, /<Arguments>[^\r\n<]*-File "C:\\ControlFarmacias\\Programa_web\\web\\app\\scripts\\arranque_internet\.ps1"<\/Arguments>/);
});
