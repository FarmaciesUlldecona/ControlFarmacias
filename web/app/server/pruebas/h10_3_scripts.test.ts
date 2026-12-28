// H10-3: comprobaciones estáticas de los scripts de arranque y parada del modo internet (no se ejecutan aquí).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const leer = (f: string) => readFileSync(fileURLToPath(new URL(`../../scripts/${f}`, import.meta.url)), 'utf8');
const ARRANQUE = leer('arranque_internet.ps1');
const PARAR = leer('parar_internet.ps1');
const TAREA = leer('tarea_internet.xml');
/** Código sin comentarios de línea (#…). */
const codigo = (s: string) => s.split(/\r?\n/).filter((l) => !/^\s*#/.test(l)).join('\n');

test('solo ASCII (Windows PowerShell 5.1 lee como ANSI los ficheros sin BOM)', () => {
  for (const [n, s] of [['arranque', ARRANQUE], ['parar', PARAR], ['tarea', TAREA]]) assert.match(s, /^[\x09\x0a\x0d\x20-\x7e]*$/, n);
});

test('nunca .env*, nunca 0.0.0.0, nunca la salida de npm en el registro', () => {
  for (const s of [ARRANQUE, PARAR, TAREA]) {
    assert.doesNotMatch(codigo(s), /\.env/i);
    assert.doesNotMatch(s, /0\.0\.0\.0/);
    assert.doesNotMatch(s, /GoogleDrive/i);
  }
  assert.doesNotMatch(codigo(ARRANQUE), /RedirectStandard|Start-Transcript|\*>|2>&1|Tee-Object/);
});

test('arranque: puerto 4747, fichero de parada, start:internet en web\\app, 30 s, 5 por hora, registro con rotación', () => {
  assert.match(ARRANQUE, /\[int\]\$Puerto = 4747/);
  assert.match(ARRANQUE, /\$DirRegistro = 'C:\\ControlFarmacias\\logs_web'/);
  assert.match(ARRANQUE, /'arranque_internet\.log'/);
  assert.match(ARRANQUE, /'PARAR_INTERNET'/);
  assert.match(ARRANQUE, /\$EsperaSegundos = 30/);
  assert.match(ARRANQUE, /\$MaxRelanzamientosHora = 5/);
  assert.match(ARRANQUE, /-ArgumentList 'run', 'start:internet' -WorkingDirectory \$DirApp/);
  assert.match(ARRANQUE, /\$DirApp = Split-Path -Parent \$PSScriptRoot/);
  assert.match(ARRANQUE, /Get-NetTCPConnection -State Listen -LocalPort \$Puerto/);
  assert.match(ARRANQUE, /-gt 1MB/);
  assert.match(ARRANQUE, /\$Registro \+ '\.old'/);
  // Orden del bucle: parada y puerto antes de lanzar.
  const bucle = ARRANQUE.slice(ARRANQUE.indexOf('while ($true)'));
  assert.ok(bucle.indexOf('$FicheroParada') < bucle.indexOf('Start-Process'));
  assert.ok(bucle.indexOf('Test-PuertoOcupado') < bucle.indexOf('Start-Process'));
  assert.ok(bucle.indexOf('MaxRelanzamientosHora') < bucle.indexOf('Start-Process'));
  // El registro: fecha, hora, evento y código, nada más.
  assert.match(ARRANQUE, /'\{0\} \{1\} codigo=\{2\}' -f \(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'\), \$Evento, \$Codigo/);
});

test('parar: fichero de parada, solo el node de 127.0.0.1:<puerto> y su árbol; -Reanudar', () => {
  assert.match(PARAR, /\[switch\]\$Reanudar/);
  assert.match(PARAR, /\[int\]\$Puerto = 4747/);
  assert.match(PARAR, /Get-NetTCPConnection -State Listen -LocalAddress '127\.0\.0\.1' -LocalPort \$Puerto/);
  assert.match(PARAR, /\$proceso\.ProcessName -ne 'node'/);
  assert.match(PARAR, /taskkill\.exe \/PID \$idProceso \/T \/F/);
  assert.doesNotMatch(codigo(PARAR), /Stop-Process|taskkill(\.exe)? \/IM|Get-Process -Name/i);
  assert.doesNotMatch(codigo(PARAR), /\$pid\b/i); // $PID es la variable automática de PowerShell
  // El fichero de parada se crea antes de parar node.
  assert.ok(PARAR.indexOf("New-Item -ItemType File -Path $FicheroParada") < PARAR.indexOf('taskkill.exe'));
  const reanudar = PARAR.slice(PARAR.indexOf('if ($Reanudar)'), PARAR.indexOf('# 1. Fichero de parada'));
  assert.match(reanudar, /Remove-Item -LiteralPath \$FicheroParada/);
  assert.match(reanudar, /arranque_internet\.ps1/);
  assert.doesNotMatch(reanudar, /taskkill/);
});

test('tarea: al iniciar Windows, con contraseña guardada, privilegios normales, sin límite, una instancia', () => {
  assert.match(TAREA, /<BootTrigger>/);
  assert.match(TAREA, /<UserId>MOSTRADOR\\Usuari<\/UserId>/);
  assert.match(TAREA, /<LogonType>Password<\/LogonType>/);
  assert.match(TAREA, /<RunLevel>LeastPrivilege<\/RunLevel>/);
  assert.match(TAREA, /<ExecutionTimeLimit>PT0S<\/ExecutionTimeLimit>/);
  assert.match(TAREA, /<MultipleInstancesPolicy>IgnoreNew<\/MultipleInstancesPolicy>/);
  assert.match(TAREA, /-File "C:\\ControlFarmacias\\Programa_web\\web\\app\\scripts\\arranque_internet\.ps1"/);
});
