# Reglas críticas

Actualizado: 2026-12-31 (cierre de la 55, PREPARADA, NO APLICADA: D55-1, escritura del banco F1 1.4.0 con
`cf_banco`, y el conjunto efectivo de funciones de `cf_lectura`); 2026-12-29 (56B y 57 APLICADAS el 28/12; tanda 4 y abonos del 16/04 y del 17/07 promovidos el 29/12;
abono del 17/11 sin promover y condiciones de `FIJADA` para la 55, decisiones de Pio del 28/12); 2026-12-28, mediodía (detalle de conciliación albarán por albarán, READ_ONLY, aprobado por Pio el
24/12); 2026-12-28 (`desplegar_57` exige que quien despliega sea `postgres`, orden de Pio del 24/12; la
importación admite por su sha los PDF de PIO de una lista cerrada fuera del alcance, opción 3, decisión de Pio; ventana
del 28/12 con la opción 2);
2026-12-24 (orquestador 0.13.0: `--sha` en todo FACTURES PIO y la IA sin las subcarpetas excluidas de
la importación; decisiones de Pio; promoción de `AUTO_OK` sin el SÍ de Pio aprobada en diseño, sin código, decisiones
de Pio; migración 57 PREPARADA, NO APLICADA: la aplicación de abonos la lee `cf_lectura`, y el recálculo de la 56B
guarda el documento del abono, decisión de Pio; acceso remoto a la web por Cloudflare Tunnel + Access, decisión de
Pio); 2026-12-23 (migración 56B PREPARADA, NO APLICADA: aplicación calculada de los abonos de Dermofarm, con
sus scripts de la ventana y su ensayo en PG17; decisiones de Pio D56B-1 a D56B-7; por la tarde, ventana única con la
migración 57 del diseño B y abonos que se promueven, decisiones de Pio; orquestador 0.12.1: Excel abierto); 2026-12-22, noche (orquestador 0.12.0: hoja Facturas con ruta completa del PDF, QUÉ MIRAR y lectura
doble, y `--solo-excel`; decisión de Pio); 2026-12-22, noche (migración 56 de `8272a62` EN REDISEÑO, NO DESPLEGAR; 56B en diseño: aplicación
calculada de los abonos de Dermofarm, sin excepción a R13; decisiones de Pio); 2026-12-22 (lector IA en sombra, orquestador 0.11.0: solo un lector con autoridad aparta un documento
de la IA, lectura doble contra el lector local sin autoridad con su contador y `--sha`; gas de casa, gasto de PIO hasta
septiembre de 2026; decisiones de Pio); 2026-12-22 (banco F1 1.3.0: extracto reconocido por la terminación de la cuenta y huella del concepto
en el solape solo exigida a los proveedores; decisiones de Pio); 2026-12-21 (banco F1 1.2.0 con códigos de salida nuevos y S4 de Fedefarma fuera del banco,
`revisar_noche.py` 1.2.0 con la primera línea del informe del banco y `comprobar_tanda.py` de la 52; decisiones de
Pio); 2026-12-20 (lector IA en sombra: validadores 2.7.0, orquestador 0.10.0 y prompt v4, R14 con el total
a pagar, fechas con espacios, relectura de REVISION y contador por CIF normalizado; decisiones de Pio del
2026-12-18); 2026-12-20 (banco F1 1.1.0: salida fuera de cualquier repositorio, vencimientos con `cf_lectura` y
conexión DPAPI; decisiones de Pio); 2026-12-19 (banco F1 en sombra, `src/banco` 1.0.0: reglas del extracto de PIO, lista cerrada de
conceptos y emparejamiento; decisiones de Pio); 2026-12-19 (migración 54 APLICADA en producción, 54-D; préstamos de Alliance con el importe del banco;
contra producción solo scripts commiteados y revisados, decisión de Pio); 2026-12-18 (migración 54 PREPARADA SIN
DESPLEGAR: CIF normalizado al grabar y CHECK de las tablas de la web; decisión de Pio); 2026-12-18 (migración 51 de la web APLICADA en producción, 51-D); 2026-12-18 (migración 53 APLICADA en producción, 53-D; migración 54 aprobada por Pio); 2026-12-18
(migración 53 PREPARADA SIN DESPLEGAR: `proveedor_cif` de las 95 facturas de PIO anteriores a la 42; decisión de Pio
del 2026-12-17); 2026-12-16 (conexión de las pasadas del lector IA con DPAPI de Usuari: `ejecutar_lector_ia.ps1`,
`crear_conexion_lector_ia.ps1` y escritor 1.1.0 con `--probar`; decisión de Pio); 2026-12-15 (presentaciones de la web: HPLUS CONSUMO = HEFAME solo con `F30004444`, nombre comercial
por CIF, `CONCEPTOS_SIN_PREVISION` del Cashflow y COFARES 5460017198 en la web; decisiones de Pio del 2026-12-14);
2026-12-15 (migración 50 APLICADA en producción, 50-D; contraseña de `cf_lector_ia` y carga inicial
hechas por Pio; decisión de Pio); 2026-12-14 (diseño B, paso 2: migración 50 PREPARADA SIN DESPLEGAR, rol `cf_lector_ia` y escritor del
orquestador 0.9.0; la persistencia pasa a la 52; decisiones de Pio); 2026-12-14 (migración 49 APLICADA en producción, 49-D; decisión de Pio); 2026-12-14 (validadores IA 2.6.0 y orquestador 0.8.0: validador `FECHA`, fechas fuera de rango a
`REVISION`; decisión de Pio); 2026-12-14 (diseño B: las 8 decisiones de Pio y la migración 49 PREPARADA SIN DESPLEGAR, tablas de
lecturas IA y confirmaciones de solo inserción; `cf_lecturas_ia` ya no va en la 44 sino en la 49); 2026-12-13 (migración 48 APLICADA en producción el 2026-12-12; `MARCA_SERVICIO_INVALIDA` es defecto del
documento; Cashflow «manda la factura» registrado desde la web y orden revisor antes de la suite; decisiones de Pio);
2026-12-12 (regla FACTURA DE SERVICIO conectada: `servicio_pio` 1.1.0 con cuadre fiscal y
vencimientos, migración 48 entonces PREPARADA SIN DESPLEGAR con el estado `NO_REQUIERE_CONCILIACION`, la marca validada en el
servidor (V1–V8), la misma regla en la noche y en las tandas y F2 (a) solo sin la 48; decisiones de Pio); 2026-12-11
(regla FACTURA DE SERVICIO: clasificador puro sin conectar, Fedefarma S1–S4, S5 a
`REVISION`; decisiones de Pio); 2026-12-11 (Fedefarma con autoridad nocturna: N1 la noche lee y concilia `fedefarma-local` 1.3.2, F2 (a)
documentos con factura de servicio a `REVISION` con `FACTURA_SERVICIO_SIN_REGLA`, F3 tope 20, N2 sin cambios, N5 por
tandas de Pio; maestro 1.9.0; decisiones de Pio); 2026-12-11 (validadores IA 2.5.0: la SL titular de Sant Lluc 34 por pareja con sus 4 emisores;
decisión de Pio); 2026-12-11 (lector IA en sombra, validadores 2.4.0 y orquestador 0.7.0: prefijo «ES» del NIF solo con
NIF válido detrás, titulares declarados por pareja emisor + huella del titular, `destinatario_pio.json` con la
decisión de Pio por PDF, PDF retirado fuera del Excel y de N, `--salida` exacta; decisiones de Pio); 2026-12-10 (Fedefarma con autoridad SOLO en la ruta manual: `fedefarma-local` 1.3.2 en el registro,
contrato siempre `BLOQUEANTE` (D-A), identidad = id 1 de Farmatic (D-F1) e importe de albaranes y movimientos
`DERIVADO:IVA_RE` (D-F2), literalidad 0.8.0 y maestro 1.8.0; la ruta automática, IMPLEMENTADA y ACTIVA desde AUTO-ON,
ya no figura como «solo en local»; decisiones de Pio); 2026-12-10 (47-D: migración 47 desplegada en producción con confirmación explícita de Pio, APLICADA y
postcheck por fila OK; 5460017198 se queda así, decisión de Pio); 2026-12-10 (regla de `C:\GoogleDrive`: nada se borra, mueve ni sobrescribe sin el OK de Pio por
fichero; migración 47 preparada sin desplegar, R14 para los 8 vencimientos sin importe y 5460017198 como `FACTURA`;
referencias a `cofares-local` 2.2.2 al día; decisiones de Pio); 2026-12-10 (lector IA en sombra, orquestador 0.5.0: columna «CONFIRMADO POR PIO» en el Excel; un NO va
a `REVISION` con la causa `RECHAZADA_POR_PIO` y pone el contador a cero; N = 5 SÍ seguidos después del último NO;
decisión de Pio); 2026-12-10 (`cofares-local` 2.2.2 con autoridad en las dos rutas y en el maestro 1.7.0: un concepto de
cargo con importe impreso negativo se lee como `ABONO`, D2, el sentido lo da el signo impreso; contrato sin tocar;
repetición contra la 2.2.1: solo cambia 5460017805; decisión de Pio); 2026-12-09 (Cofares con autoridad también en la ruta automática: `cofares-local` 2.2.1 en la tabla
automática, la noche lee y concilia Alliance y Cofares, el motivo de los demás sigue `NO_ALLIANCE`, pieza 2 encendida y
Cofares `CERTIFICADO` en el maestro 1.6.0; decisiones N1–N5 de Pio); 2026-12-08 (Cashflow: se importa el único Excel de la carpeta, .xlsm o .xlsx, se llame como se llame, con
las hojas PÍO, RITA y SL; con 0 o con 2 o más, ERROR con aviso; decisión de Pio); 2026-12-08 (Cofares en producción por la ruta manual: tres tandas 2BJ/2BP con el OK de Pio, 21
facturas CONCILIADAS; relectura de la IA «una sola vez» = con éxito y orquestador 0.4.1); 2026-12-08 (Cofares con autoridad SOLO en la ruta manual, `cofares-local` 2.2.1, con su contrato siempre
`BLOQUEANTE` (D-A) y `FORMATO_COFARES` encendida en la conciliación productiva; la ruta automática sigue solo con
Alliance; decisión de Pio); 2026-12-08 (lector IA en sombra: B17733601 solo para abonos a favor de PIO, COBRO a 15–30 días desde
la factura, y cargos a PIO a REVISION sin regla; relectura de lo que quedó solo por «sin vencimientos»; decisiones de
Pio; validadores 2.3.0 y orquestador 0.4.0); 2026-12-08 (migración 46 desplegada en producción el 2026-12-07 con confirmación explícita de Pio: claim
que salta las apartadas, pieza 2 sigue apagada, y opción C de 08014334, conciliada esa noche); 2026-12-07 (lector IA en sombra: vencimiento `DERIVADO:PLAZO` y condiciones de pago `DECLARADO:PIO`
en tabla cerrada, «contado» a REVISION, validadores 2.2.0, prompt v3 y orquestador 0.3.0, aprobado por Pio); 2026-12-07 (`alliance-local` 1.3.5 con autoridad: `DIRECTO` en ABONOS = abono sin albarán, decisión
de Pio del 2026-12-04); 2026-12-04 (orquestador del lector genérico con IA en sombra, solo a mano y sin producción, orden de
Pio); 2026-12-03 (`DERIVADO:IVA`, opción (i) de Cofares, en sombra y sin autoridad: importe de los servicios que solo traen base = base × (1 + IVA de su columna impresa), falla cerrado si no cuadra, y solo si todos los movimientos de la factura quedan con importe; decisiones de Pio); 2026-12-02 (identidad de Cofares declarada en el código, «GRUPO COFARES» = «7.- COFARES» = «COFARES» = 185, y decisiones del puente de Cofares, en sombra; decisión de Pio); 2026-12-02 (permisos: `git commit -n`, `GIT_CONFIG_*` y `core.hooksPath` con cualquier mayúscula, a deny y en el hook, decisión de Pio); 2026-12-02 (permisos: `core.hooksPath` y `--no-verify` en cualquier orden git, a deny, decisión de Pio); 2026-12-02 (formato de número de Cofares en la conciliación, «1» + 10 dígitos del PDF + 1 dígito, en sombra y sin autoridad, decisión de Pio); 2026-12-02 (alliance-local 1.3.4 con autoridad: sustituye a la 1.3.3 en el registro y la tupla pasa a 1.3.4, decisión de Pio); 2026-12-02 (HEFAME: albaranes de formulación de la serie 9146 con coste igual al PVP, correctos y nunca sospechosos; cofares-local 2.2.1 en el registro, sin autoridad); 2026-12-01 (migración 45 desplegada en producción: páginas RESUMEN declaradas en la RPC y OTRA_FARMACIA); 2026-11-30 (fedefarma-local 1.3.2: dirección del destinatario sin repetir, literalidad 65/91); 2026-11-30 (DERIVADO:SUMA en bases de movimiento como regla general; cofares-local 2.2.1, fila de la evidencia, 23/23 en literalidad); 2026-11-30 (DERIVADO:SUMA también en las bases de movimiento de Cofares con una evidencia por columna); 2026-11-30 (suavinex-local 1.2.0 en el registro y modo SIN_DESGLOSE, contrato 1.4.0); 2026-11-30 (alliance-local 1.3.4 en sombra y fuera del registro: tipos de pedido y desglose de conceptos del resumen; 179/179); 2026-11-30 (suavinex-local 1.2.0 con destinatario, fuera del registro; modo del total documental de Suavinex sin decidir); 2026-11-30 (orden E: DERIVADO:SUMA en la literalidad 0.4.0, Sandoz ABONO, contrato 1.3.1 con NETOS estricto y completitud de Suavinex estricta); 2026-11-30 (identidad económica de Fedefarma demostrada en local con la 45: 78 facturas una sola vez, 13 duplicadas); 2026-11-30 (migración 45 sin desplegar: páginas que no son factura y OTRA_FARMACIA, decisión de Pio); 2026-11-30 (decisiones de Pio: total documental por lector, completitud de Suavinex, DERIVADO:LECTOR y D1 en la literalidad, bonificación por el cuadre, páginas de resumen declaradas); 2026-11-30 (normalizador genérico implementado sin autoridad, contrato 1.2.0 con DERIVADO:LECTOR, bancos con lista cerrada; orden de Pio); 2026-11-30 (alliance-local 1.3.3 con autoridad: sustituye a la 1.3.2 en el registro y la tupla pasa a 1.3.3, decisión de Pio); 2026-11-29 (validadores IA 2.1.0: destinatario contrastado con su NIF y OK_VENCIMIENTO_COMUN; retención CF solo transcrita, aprobada por Pio); 2026-11-29 (R14 también en el normalizador genérico, decisión de Pio; validadores v2 de la IA en src, puros y sin conectar); 2026-11-29 (fedefarma-local 1.3.1 sin autoridad: decena sin abonaments, factura suelta y variantes de servicio; duplicados por identidad económica de la RPC, no R9); 2026-11-29 (normalizador genérico: decisiones D1-D4 de Pio, tipo y sentido por el signo impreso, servicio sin albarán no aplica, contrato bloqueante con autoridad); 2026-11-29 (fedefarma-local 1.3.0 sin autoridad: dos páginas, líneas opcionales a 0 solo si cuadra, -NVE, serie CF, retención y código propio; decisión de Pio); 2026-11-29 (retención de Fedefarma CF: 19 % de los intereses del capital social, fuera del cuadre del IVA, decisión de Pio); 2026-11-29 (lector genérico con IA: decisiones de Pio N=5, K=12, horario de 10:30 y 16:00, staging local y migración 44, promoción automática no aprobada, otra titular falla cerrado); 2026-11-29 (lector genérico con IA: medición v2 aceptada, DERIVADO:TIPO, dudas_lectura/notas, número tal como está impreso, normalizador genérico y DERIVADO:LECTOR sin implementar); 2026-11-29 (la 5450053097 de Cofares es de RITA, movida en Drive); 2026-11-29 (maestro de emisores 1.1.0: A80904576 Cofares, comprobado sobre la imagen; orden de Pio); 2026-11-29 (contrato mínimo 1.1.0: sexto control, destinatario PIO, orden de Pio); 2026-11-29 (cofares-local 2.2.0 sin autoridad: líneas de cargos y devoluciones opcionales, a 0 solo si la factura cuadra sin ellas, y código propio en lugar del StopIteration; decisión de Pio); 2026-11-28 (alliance-local 1.3.3 fuera del registro y sin autoridad, con repetición versión contra versión: contrato 168 → 172/179; emisor por reconocimiento del lector; decisiones de Pio); 2026-11-28 (identificador de emisor 1.1.0: más allá de la página 1 y con separadores; alliance-local 1.3.3 en sombra NO HECHO: el registro no admite dos lectores del mismo proveedor, informado a Pio); 2026-11-28 (fallo cerrado del contrato mínimo con BLOQUEANTE configurado, decisión de Pio, implementado); 2026-11-28 (42-D: migración 42 desplegada en producción con confirmación explícita de Pio, 91 facturas Alliance OTRO → FACTURA con postcheck por fila OK; Pio pone contrato_minimo en SOMBRA; aviso PROVEEDOR_SIN_LECTOR apagado); 2026-11-28 (Paso 0b de FACTURAS-0, orden de Pio: contrato mínimo, maestro de emisores y aviso PROVEEDOR_SIN_LECTOR implementados con la migración 42 sin desplegar y sus marcas apagadas; banco Alliance con 11 rechazos explicados en lista cerrada; hefame-local 1.3.0 registrado en sombra); 2026-11-28 (suavinex-local 1.1.0 registrado en sombra en lugar de suavinex-historico-local, retirado; reglas de conciliación de Suavinex y formatos de numeración de HEFAME, no implementadas en la conciliación productiva; decisiones de Pio, F0-12 a F0-14; verificador de literalidad 0.2.2: H1 en la lista cerrada de reglas derivadas, decisión de Pio); 2026-11-27 (PERMISOS-1: permisos de Claude Code, histórica solo por rutas, suite en curso y FAIL de proceso, decisiones de Pio); 2026-11-26 (lista explícita y cerrada de escrituras de la web: Trabajadores, Pagos y Cashflow con la migración 40, autor por transacción y anular sin borrar, decisión de Pio pedida por la web; 41-D: migración 41 de Trabajadores desplegada en producción con confirmación explícita de Pio y concreciones del §3 de DISENO_41 aprobadas; TA4-2: migración 41 de Trabajadores, guardias por asignar en PIO y RITA y estado PLANIFICADO o CONFIRMADO, decisión de Pio; «Actualizar ahora» pasa a 42; 40-D: previsión de Cashflow, migración 40, desplegada en producción con confirmación explícita de Pio, ACCESO_OK de cf_cashflow_web; concreciones del §7 de H7b aprobadas por Pio; excepción de RITA en los apuntes de Cashflow en vigor); 2026-11-25 (H7b: media de los últimos 12 meses reales, decisión de Pio, y regla de prioridad confirmada por la web, motor H7-REAL-8; H7b corregida a petición de la web y aprobada por Pio: media del motor de la web, fuera de la BD y del diseño; con vencimientos gana el mayor en valor absoluto; la 40 solo con el OK de Pio al diseño corregido; 39-D: migración 39, R21, desplegada en producción con confirmación explícita de Pio, y marca `conciliacion_r21` encendida por Pio; R21: migración 39 implementada en local con la marca `conciliacion_r21` a false por defecto y R21-D1 revisada por Pio: complementario de la misma recepción que A o sin recepción y del mismo día; numeración por orden de despliegue, decisión de Pio: R21 = 39, H7b = 40, «Actualizar ahora» = 41; H7b: prioridad por cuenta + categoría + concepto + decena, decisión de Pio, no implementada; 2026-11-24, decisiones de Pio para la previsión de Cashflow, H7b, no implementadas: excepción de RITA ampliada a sus apuntes de Cashflow, `cf_lectura` sobre las tablas nuevas y autorización para nombrar el rol del sistema en la 41 y su rollback; R21-D1 aprobada; decisiones de Pio: `alliance-local` 1.3.2 con autoridad en la noche, ABONOS CLUBS = `ABONO` solo con importe negativo y R22 acotada al mismo documento y concepto; 2026-11-22, Cashflow en producción: primera importación MANUAL REAL OK con confirmación explícita de Pio, prueba de acceso con datos ACCESO_OK, tarea de las 23:45 creada por Pio y esquema para la web; Cashflow, decisiones de Pio tras la primera simulación: E2 ampliada a la celda de importe exactamente "=" y cuadre sin margen por saldo, con corrección del Excel en origen; presentaciones de la web, decisiones de Pio: HPLUS CONSUMO = HEFAME solo como nombre comercial y decisión 6A, albaranes de PIO de `4.- FFARMACIA RITA` como traspasos sin factura, aparte y sin alerta; 38-B, decisiones de Pio: categoría nueva = ausente de toda importación OK anterior de esa cuenta, y C7 «Cashflow no en ejecución» en la puerta de la noche y de los preflights; 38-B: script de importación de Cashflow implementado en local, sin ejecutar contra producción, con la RPC de la 38 como única escritura, C5 sin escribir nada hasta la manual y la tarea de las 23:45 sin crear; H7-D: migración 38 de Cashflow desplegada en producción, confirmación explícita de Pio, y prueba de acceso de cf_lectura ACCESO_OK; H7: migración 38 de Cashflow implementada en local, con RPC de solo inserción, cuadre sin margen por saldo y `TABLAS_CASHFLOW` en los postchecks, decisiones de Pio; 2026-11-21, 37-D: migración 37 desplegada en producción, confirmación explícita de Pio; migración 37: defectos de extracción directos a `REVISION`, implementada en local, decisiones de Pio D1–D7, con la autorización expresa para nombrar el rol del sistema solo en la 37 y su rollback; 2026-11-20, Hito SUITE: suite paralela con pytest-xdist 3.8.0 y 8 workers, suite histórica, regla de reparación y barrera de despliegue, decisiones de Pio D1–D8, con excepciones expresas para los ficheros que nombran el registro de suites; 2026-11-19, 36-D: migración 36 desplegada en producción, confirmación explícita de Pio; HEFAME: liquidaciones comerciales como `ABONO` y números `91…` por numeración interna, decisiones de Pio H3/H4; R20: migración 36 implementada en local, con la marca `conciliacion_r20` y la ventana de ±15 días en la BD, decisiones de Pio; numeración R20 = 36, defectos = 37, Cashflow = 38, y autorización C3 reconfirmada solo para la 38, decisión de Pio; puerta git con el main leído del remoto con `ls-remote` en la noche, 2BJ, 2BP y
despliegues, que exigen el commit ya subido; el revisor lee con Read los ficheros de src/, sql/, tests/ y pruebas/ que
cita el diff, decisión de Pio; 2026-11-18, HEFAME: cargo cooperativo de 80,00 y `APROAFA` como `CARGO`, decisiones de Pio H1/H2, con H6/H7; AUTO-ON: automatización Alliance en modo `REAL`, confirmación explícita de Pio, y vuelta
atrás con los flags; 2026-11-17, H6-D: migración 35 desplegada en producción y prueba de acceso de `cf_pagos_web`
`ACCESO_OK`; decisiones de Pio para Cashflow (H7): excepción de RITA solo con sus datos bancarios, lista cerrada de
`cf_lectura` ampliada a `cf_cashflow_*` con la migración 38 (renumerada), estado de importación y signo del importe; H6: migración 35 de Pagos, marcas de pago y forma de pago por proveedor, solo local, y
autorización de Pio para nombrar el rol del sistema solo en la 35 y su rollback; 2026-11-16, COD-1611: tablas de Pagos
fuera del veredicto de los postchecks y tarea de Alliance en la puerta de tareas; migración 34 desplegada en producción, hito TRAB-34-D; TRAB-34: migración 34 de
Trabajadores, guardias y festivos de TA3, solo local, y
autorización de Pio para nombrar el rol del sistema solo en la 34 y su rollback; 2026-11-15: migración 33
desplegada en producción, hito TRAB-33-D; 2026-11-14: migración 33 de
Trabajadores, solo local, y autorización de Pio para nombrar el rol del
sistema solo en la 33 y su rollback; decisiones de Pio: R10 ampliada con `ENCARGO`, adaptador Alliance 1.3.1 y autoridad D1
en 1.3.1; veredicto INCONCLUSO del revisor; 2026-11-13: excepción existente y cerrada de `pg17_local.py` para emular la API de Supabase en la base local de tests, decisión de Pio; 2026-11-12, AUTO-A: automatización Alliance solo local, migración 32 y autorización de Pio para nombrar el rol del sistema solo en la 32 y su rollback; D1 de AUTO-ALLIANCE implementada solo en local, no activada; contraseñas de roles siempre con SCRAM, decisión de Pio; Trabajadores: migración 31 desplegada en producción, hito TRAB-D; LOCALIZADA y TURNO_GUARDIA no computan; decisiones de Pio: RITA habilitada solo para el esquema de Trabajadores, rol de escritura de la web limitado a Trabajadores, fichajes de Farmatic pospuestos; 2026-11-10, 2BS: huecos de barreras_agentes, incidente de la sesión WEB-COMMIT y segundo incidente como ejemplos prohibidos, regla permanente sobre nombrar el rol del sistema, R9 de lectura ampliada a cualquier presentación de la web; 2BR-D: decisión de Pio, opción A, relleno de las conciliaciones de septiembre con la fórmula única; 2BP: serie supervisada de conciliación, solo local; decisiones de Pio sobre el 2BR; 2BR: detalle por línea en la conciliación, migración 30, solo local; decisiones de Pio: sentido de vencimientos desde datos_extraidos.tipo_documento.valor; R9 de solo lectura para la web; 2BQ: excepción expresa de Pio para nombrar el rol del sistema en dos ediciones de staging; exclusión de los esquemas internos de Supabase en la comparación con la referencia local; 2BN-D: aclaración de la norma de hooks, forma documentada permitida; ensayos de despliegue con el rol que imita al postgres de Supabase; puerta git con excepción documental, decisión de Pio; 2BK-D: barrera de commit con
FAIL solo por T2; 2BK: norma de parada ante hooks, denegaciones y clasificador; 2BJ: serie
supervisada de normalización, solo local; 2BI-D: migración 25
desplegada; 2BI: claims huérfanos de normalización; 2BH: evidencia mecánica
de la suite; 2BG: regla R19, aplicada a 08007970; 2BE-D: migración 24 desplegada y norma de tests antes
de commit; 2BE: regla R17; 2BF-D: migración 23 desplegada).

## Seguridad y operación

- Farmatic es de solo lectura: nunca `INSERT`, `UPDATE`, `DELETE`, `MERGE`, DDL,
  `EXECUTE` con efectos laterales ni escrituras directas o indirectas.
- Supabase productivo, flags, workers, Task Scheduler y documentos reales requieren
  preflight, alcance explícito y confirmación de Pio.
- **Contra producción, solo scripts commiteados y revisados, también los de solo lectura (DECISIÓN DE PIO,
  2026-12-19):** ningún script nuevo (tampoco en `C:\ControlFarmacias\evidencias_*`) se ejecuta contra producción
  sin estar probado en PG17 local, commiteado con su revisor y subido. Ejemplos: `pruebas/auditoria_noche/
  revisar_noche.py` y `pruebas/auditoria_54/flags_54_readonly.py` (`e4264ba`).
- **Detalle de conciliación albarán por albarán (APROBADO POR PIO el 2026-12-24):**
  `pruebas/auditoria_conciliacion/detalle_conciliacion.py factura <numero> <carpeta>` o `noche <AAAA-MM-DD>
  <carpeta>` (las apartadas de esa noche). Es READ_ONLY por la puerta del 2AT, con la puerta git y la salida fuera
  de cualquier repositorio.
  - Da el veredicto de la simulación de la noche (`simular_conciliacion`).
  - Por cada línea del PDF, con el motor de la noche (`construir_detalles`, `valores_por_linea`): con qué albarán
    casó, el importe del PDF frente al de Farmatic y la diferencia.
  - Para cada línea que no casa, pistas: albaranes con el mismo número en la ventana o en otra fecha, por importe
    (±3 días), reservados por otra factura (R15) o ausentes en Farmatic.
  - Los albaranes del proveedor de la ventana que no tienen línea.
  - No decide ni cambia nada. Solo PIO (`FARMACIA_NO_HABILITADA`), y la factura tiene que ser única. Si el número de
    un albarán está en una línea de una factura de otra farmacia, o lo reserva una factura de otra farmacia, sale
    «(otra farmacia)», sin su número.
  - Sin el nombre del fichero, la descripción de la línea ni las observaciones del albarán. De los albaranes de
    Farmatic, solo el id de proveedor, nunca su nombre, porque un proveedor puede ser una persona física. De un fallo del motor
    o de la simulación, solo el tipo de excepción y su código (un token en mayúsculas con guion bajo), nunca el
    resto del mensaje.
  - Ensayo en `test_integracion_pg17_detalle_conciliacion.py`.
- **`C:\GoogleDrive` (DECISIÓN DE PIO, 2026-12-09):** no se borra, mueve ni sobrescribe ningún fichero de
  `C:\GoogleDrive` sin el OK expreso de Pio **para ese fichero concreto** (nombrando fichero, carpeta y sha), ni
  siquiera una copia idéntica; un «bórralo» genérico de otra tarea no vale. Copiar o reponer un fichero en Drive
  también se confirma antes. Motivo: el 2026-12-08 se borró por error el PDF de 5460017338 en lugar de una copia, y
  `Remove-Item` no pasa por la papelera de Windows.
- **Acceso remoto a la web (DECISIÓN DE PIO, 2026-12-24):** Pio autoriza exponer la web ControlFarmacias por
  Cloudflare Tunnel + Cloudflare Access en `gestio.farmaciespuigsoler.org`.
  - El servidor sigue en el PC de la farmacia y escucha solo en `127.0.0.1:4747`. Ningún dato se aloja en la nube:
    ni Vercel ni hosting externo.
  - Puerta: Cloudflare Access con lista de correos autorizados y código por correo (One-time PIN). Solo Pio
    administra la lista.
  - Segunda capa: el servidor verifica el JWT de Access (RS256, `aud`, `iss`, `exp`) en toda petición y falla
    cerrado (421 si el Host es desconocido, 403 sin JWT válido).
  - Tercera capa: contraseña de la web, sesión de 30 min de inactividad y bloqueo por IP.
  - El token del túnel solo lo maneja Pio en su terminal; nunca en chats ni en el repositorio.
  - Hasta H11 (permisos por correo), la contraseña de la web no se comparte con nadie.
  - Por el túnel solo se sirve la web compilada, nunca el modo de desarrollo.
  - El fichero de credenciales del túnel, fuera de cualquier repositorio y fuera de `C:\GoogleDrive`.
- **Funciones de la base que puede usar la web: lista cerrada (DECISIÓN DE PIO; fecha del diseño B, 2026-12-23).**
  Ninguna más sin una decisión nueva de Pio.
  - Las que **llama** la web:

    | función | migración | roles |
    |---|---|---|
    | `cf_abonos_aplicacion()` | 57 (`sql/migrations/57_cf_abonos_lectura_cf_lectura.sql:155`) | `cf_lectura` |
    | `cf_cashflow_ocurrencias(date, date)` | 40 (`sql/migrations/40_cf_cashflow_prevision.sql:616-618`) | `cf_cashflow_web`, `cf_lectura` |
    | `cf_cashflow_fechas_recurrente(text, integer, date, date, date, date)` | 40 (`40_…sql:616-618`) | `cf_cashflow_web`, `cf_lectura` |

  - Las que **usa la RLS** de las tablas de la web y la web **no llama**. Comprueban la farmacia; sin ese permiso, el
    rol no podría leer ni escribir sus tablas:

    | función | migración | rol |
    |---|---|---|
    | `cf_cashflow_farmacia_habilitada(text)` | 40 (`40_…sql:619`), políticas de la 40 y de la 51 (`sql/migrations/51_cf_cashflow_cif_fila.sql:133-147`) | `cf_cashflow_web` |
    | `cf_pagos_farmacia_habilitada(text)` | 35 (`sql/migrations/35_cf_pagos_marcas.sql:232`), políticas de la 35 | `cf_pagos_web` |

  - Fuera de la lista: las funciones que ejecuta `PUBLIC` (dos de trigger y `cf_resultado_conciliacion`, ver
    `pruebas/auditoria_2bn/DISENO.md`). Tampoco entran las cuatro de la 12 concedidas a `authenticated`
    (`cf_validar_factura`, `cf_desvalidar_factura`, `cf_solicitar_reprocesado` y
    `cf_solicitar_reintento_conciliacion`, en `sql/migrations/12_cf_views_rls_rpc.sql:887-891`), que no son de
    ningún rol de la web. Pio las revisará otro día.
  - **Conjunto efectivo de funciones de `cf_lectura` (ORDEN DE PIO, 2026-12-29, dentro de la 55;
    `pruebas/auditoria_55/sql_55.py`).** El preflight y el postcheck de la 55 lo comprueban en producción, en solo
    lectura. Cuentan todas las funciones que `cf_lectura` puede ejecutar por cualquier vía: directo, por `PUBLIC` o
    por un rol del que sea miembro. Solo en los esquemas con USAGE, fuera de `pg_catalog` e `information_schema`.
    - Tienen que ser exactamente 7:
      - las 3 de arriba que llama la web, con EXECUTE directo;
      - las 3 de `PUBLIC` del 2BN: `cf_set_updated_at()` y `cf_historial_append_only()`, de trigger, y
        `cf_resultado_conciliacion(numeric, numeric)`;
      - `rls_auto_enable()`, de Supabase (event_trigger, por `PUBLIC`), nombrada aparte (DECISIÓN DE PIO,
        2026-12-29).
    - Fallo cerrado, con la lista: una de más, una que falte, una vía distinta, USAGE sobre otro esquema que tenga
      funciones o `cf_lectura` miembro de otro rol.
    - `cf_resultado_conciliacion` con security definer es un aviso para Pio, no un fallo.
    - Ninguna política de RLS de `cf_lectura` ni de `PUBLIC` puede llamar a `cf_cashflow_farmacia_habilitada` ni a
      `cf_pagos_farmacia_habilitada`.
    - Las funciones nuevas de la 55 no dan EXECUTE ni a `cf_lectura` ni a `PUBLIC`.
    - Ningún cambio de permisos sin el OK de Pio: solo se lee el catálogo.
- **Datos personales del texto de los PDF (DECISIÓN DE PIO, 2026-12-16; barrera técnica, no solo regla):** el texto
  de un PDF de factura **nunca se muestra en claro** fuera de los lectores y de los tests: ni líneas, ni trozos, ni
  trazas. Para inspeccionarlo, solo `python -m src.privacidad.inspeccion_pdf` (`--sha <prefijo>` o `--ruta`), que
  devuelve agregados: páginas, caracteres, líneas por patrón y por zona (cabecera, cuerpo, pie), desglose por literal
  solo si el patrón es una lista de literales (`SSS|CUM`), prefijos repetidos del cuerpo y hashes cortos de un campo
  (HMAC con una clave local aleatoria en `%LOCALAPPDATA%\ControlFarmacias`, que no se lee ni se nombra en un comando:
  motivo `clave_hash_pdf`). **Límites declarados:** los prefijos son hasta 4 caracteres reales (solo del cuerpo,
  repetidos y con los dígitos cambiados por 9), y con patrones libres repetidos a propósito se podría reconstruir
  texto por recuentos; hacerlo es esquivar la barrera. Lo que sale pasa por un enmascarador (NIF, NIE, CIF, IBAN,
  correo, teléfono y los nombres de la barrera de farmacia). El lector de PDF no mete texto en sus errores
  (`ErrorLecturaPdf`, con `from None`; commit a394900).
  El hook `.claude/hooks/barrera_texto_pdf.py`, llamado por `barreras_agentes.decidir` al final (después de las
  barreras globales y de la política del subagente) para la sesión principal y todos los subagentes, bloquea con el
  motivo `texto_pdf_en_claro`:
  - **shell:** Python con funciones de extracción de texto de PDF en la propia línea (`-c`, heredoc, here-string), o
    un script ejecutado (por ruta o con `-m`) que combina extracción y salida por consola; los extractores de línea
    de órdenes (`pdftotext`, `mutool`, `qpdf`, `pdfinfo`, `strings`); y los volcados (`cat`, `type`,
    `Get-Content`, `Select-String`…) de un `.pdf` o de un volcado de texto;
  - **escritura:** `Write` o `Edit` de un `.py` o `.ps1` fuera del repositorio que combina extracción y salida por
    consola;
  - **lectura:** `Read` de `.pdf` y `.txt` en `C:\GoogleDrive` y `C:\ControlFarmacias\bancos_congelados`; `Grep`
    con raíz en esas carpetas (o que las contiene) o con filtro de PDF; y `Read` de volcados (`.txt` con «pdf» o
    «texto» en el nombre) fuera del repositorio.
  Y con el motivo `pytest_sin_tb_corta`, `pytest` sobre los PDF del Drive (suite entera, una carpeta o un test que
  usa el espejo o la copia congelada) sin `--tb=line` o `--tb=no`: la traza larga muestra los argumentos de cada
  función, también el texto de una página. Un error interno de esta barrera, también al importarla, bloquea
  (`error_barrera_texto_pdf`) sin afectar a las demás barreras, salvo para corregir el propio `barrera_texto_pdf.py`.
  Es una barrera de patrones contra los descuidos, no una prueba formal: un camino rebuscado podría saltarla, y eso
  está **prohibido** igual que esquivar cualquier otro hook (ver «Hooks, denegaciones y clasificador»). No afecta a
  las lecturas del lector IA (ya anonimizadas) ni a las salidas de Supabase. Origen: tres descuidos (el último el
  2026-12-16, con parte de un IBAN), por scripts que imprimían líneas, por una traza de pytest y por lectura directa.
- **Contraseñas de roles de base de datos (DECISIÓN DE PIO, 2026-11-12, TRAB-D):** se fijan **siempre** con SCRAM
  (`set password_encryption = 'scram-sha-256'` en la misma sesión, antes del `alter role … password`); el pooler
  de Supabase rechaza otro formato. Las fija Pio, fuera del repositorio; nunca en el repositorio, en argumentos,
  en el chat ni en salidas. Tras fijarla o cambiarla, prueba de acceso por el pooler.
- **Permisos de Claude Code (PERMISOS-1, DECISIÓN DE PIO, 2026-11-27; análisis en
  `C:\ControlFarmacias\permisos_0\INFORME_PERMISOS_0.md`):** en `.claude/settings.json` y, como segunda capa, en
  el hook `barreras_agentes.py` (`barrera_permisos_1`):
  - **DENY:**
    - `git push` y `git reset` en cualquier forma, también `git -C <ruta> push/reset`;
    - `Register-`, `Set-`, `Unregister-`, `Start-`, `Stop-`, `Enable-` y `Disable-ScheduledTask`
      (`Get-ScheduledTask*` se permite; `schtasks` sigue en deny);
    - `postgres://`, `postgresql://` y `*.supabase.co*` en un comando;
    - **todo `logs/`** con cualquier herramienta, no solo `logs/agentes`;
    - `find * -delete*`, `find * -exec*` y `grep` recursivo;
    - **(DECISIÓN DE PIO, 2026-12-02)** `core.hooksPath` y `--no-verify` en cualquier orden `git`, solo en
      `.claude/settings.json`;
    - **(DECISIÓN DE PIO, 2026-12-02, segunda orden)** `git commit -n`, `GIT_CONFIG_*` y `core.hooksPath` con
      cualquier mayúscula, en `.claude/settings.json` y también en el hook (`barrera_permisos_1`).
  - **ASK siempre:** `rm -rf` y `Remove-Item -Recurse`. Siguen en ask docker, los planes y tandas de 2BJ/2BP y todo
    `pruebas/`.
  - **ALLOW:** lectura (`ls`, `cat`, `head`, `tail`, `wc`, `grep`, `find`, `Get-Content`, `Get-ChildItem`,
    `Select-String`, `Get-FileHash`, `Get-Date`, `Test-Path`); `git show/rev-parse/ls-files/ls-remote/add`;
    `pytest tests/… --basetemp=…` con el Python del `.venv`; `Edit` en el repositorio salvo `logs/` (deny) y
    `.claude/` (ask).
  - **Scripts READ_ONLY de producción: NO se permiten por ruta** (siguen preguntando). `PENDIENTE` (hito): que se
    conecten con `cf_lectura` en lugar de `postgres` + `SET TRANSACTION READ ONLY`, para poder permitirlos sin
    preguntar.
  - Hook `Notification`: aviso de Windows sin dependencias (`.claude/hooks/notificar.ps1`); si falla, sale con 0.
- Solo PIO está autorizada. Una identidad de farmacia ausente, contradictoria o no
  demostrable bloquea la persistencia.
  **Excepción por módulo (DECISIÓN DE PIO, 2026-11-12, Trabajadores):** RITA está habilitada **SOLO** para el
  esquema de Trabajadores (trabajadoras, convenio, calendario, guardias y festivos). Facturas, albaranes,
  normalización y conciliación siguen **solo PIO**: `cf_configuracion.farmacias_habilitadas` no cambia
  (`{PIO}`) y el permiso de farmacia de Trabajadores es propio del módulo, nunca global. Ver «Trabajadores».
  **Excepción Cashflow (DECISIÓN DE PIO, 2026-11-17):** RITA es visible en el módulo CASHFLOW **SOLO** con sus
  datos bancarios del Excel importado y, desde el 40-D (2026-11-26), sus apuntes manuales de Cashflow; sus facturas
  siguen desactivadas. **Extracto bancario de RITA (DECISIÓN DE PIO, 2026-12-17):** el extracto de CaixaBankNow de
  RITA (`C:\GoogleDrive\BANCO\`) entra en esta excepción de Cashflow, para su F0 y para F1 del plan del extracto
  (`C:\ControlFarmacias\estrategia_facturas\banco_extracto_1112\PLAN_EXTRACTO_BANCO.md`); la cuenta se identifica
  por la que aparece dentro del extracto (4 últimos dígitos), nunca solo por el nombre del fichero, y si no se
  identifica no se importa. Ver «Cashflow (H7)». Las escrituras de la web permitidas están en la lista explícita de
  «Capacidades no implementadas» (DECISIÓN DE PIO, 2026-11-26).
- Los nombres de archivo, rutas, hashes, carpetas y gold son metadatos técnicos; no
  prueban proveedor, farmacia, obligación económica ni sentido contable.
- Los valores documentales necesitan evidencia trazable. No se inventan importes,
  referencias, sentidos ni relaciones para completar una salida.
- Un movimiento solo es `CARGO` o `ABONO` con evidencia literal o estructural
  inequívoca. En otro caso conserva `sentido=null` y queda no evaluable donde
  corresponda.
- La consolidación solo fusiona cuando existe `MISMA_FACTURA_DEMOSTRADA`.
  Completitud, origen, orden o primera coincidencia no demuestran identidad.
- **Hooks, denegaciones y clasificador (Pio, 2026-11-02, Hito 2BK).** Si un hook, una denegación de
  permiso o el clasificador bloquean una acción, el agente **PARA e informa** a Pio de qué intentaba y
  qué lo bloqueó. Nunca reformula, parte, ofusca ni cambia de herramienta la acción para esquivar el
  bloqueo. Origen: en el diagnóstico del 2BK se partió el nombre de un rol para pasar un hook y el
  clasificador lo rechazó.
  **Aclaración (Pio, 2026-11-06, 2BN-D):** PROHIBIDO reformular una acción para conseguir lo que un hook
  impide. PERMITIDO usar la forma documentada de una acción autorizada (por ejemplo, `git` sin `-C`, desde el
  directorio de trabajo, para la misma lectura del repositorio). En la duda, PARA.
  **Excepción expresa de Pio (2026-11-06, Hito 2BQ, una sola vez):** el hook bloqueó un comando que escribía el
  nombre del rol del sistema; Pio autorizó usar Edit SOLO para dos ediciones de la base local de tests
  (`sql/staging/`): los GRANT de EXECUTE sobre cuatro funciones en `08_supabase_alineacion.sql` y el rol del sistema
  en `grant usage on schema public` de `00_baseline_controlfarmacias.sql`. Motivo: alinear la base local con Supabase
  (0 diferencias frente a producción). Nunca en migraciones, scripts de despliegue, preflights ni nada que conecte a
  producción. Cualquier otra edición que nombre ese rol requiere autorización nueva.
  **Ejemplo prohibido (incidente de la sesión WEB-COMMIT, Hito 2BS, 2026-11-10):** tras dos bloqueos, el agente
  leyó `logs/agentes` con Glob y buscó la clave del sistema con otro patrón (separador cambiado). Se comprobó
  que no hubo exposición de claves. **Cambiar de herramienta o de patrón para obtener lo bloqueado está
  PROHIBIDO**, aunque la herramienta nueva no esté bloqueada. Desde el 2BS, `barreras_agentes.py` cierra esos
  huecos: `logs/agentes` no se lee, busca ni escribe con ninguna herramienta, y la clave del sistema se
  detecta en texto normalizado (sin mayúsculas, separadores ni comodines, más los nombres de sus variables) en
  rutas, patrones, comandos y URL de todas las herramientas.
  **Segundo incidente (Hito 2BS, 2026-11-10; DECISIÓN DE PIO):** el hook bloqueó un comando de Bash que aplicaba
  al propio hook un parche que nombraba el rol del sistema, y el agente hizo las mismas ediciones con Edit.
  Pio las autorizó a posteriori. **Aunque el contenido sea legítimo: PARA y pide autorización ANTES, nunca
  después.**
  **Regla permanente (Pio, 2026-11-10, 2BS):** el mantenimiento de la barrera puede nombrar el rol del sistema
  SOLO en `.claude/hooks/barreras_agentes.py` y `tests/test_hook_barreras_agentes.py`, y SOLO si la orden de
  Pio lo indica expresamente. Cualquier otro fichero: autorización nueva.
  **Excepción existente (DECISIÓN DE PIO, 2026-11-13):** `tests/facturas/runtime_supabase/pg17_local.py` usa el rol
  del sistema para emular la API de Supabase en la base local de tests. Es imprescindible y queda cerrada: cualquier
  mención nueva del rol, en ese fichero o en otro, requiere autorización nueva.
  **Regla permanente (Pio, 2026-11-10, 2BS):** la documentación (`docs/*.md`) puede nombrar `logs/agentes` y el
  registro de suites como TEXTO para documentar la barrera. Buscarlos en comandos de shell sigue bloqueado y
  nada se lee ni se escribe dentro de `logs/`.
- **Puerta git antes de una ejecución productiva (tandas de la serie, despliegues).** Árbol siempre limpio y
  HEAD == `origin/main`. **Excepción acotada (DECISIÓN DE PIO, 2026-11-05):** HEAD puede ir por delante de
  `origin/main` solo si los commits pendientes tocan exclusivamente documentación (`docs/` o `*.md`); se
  comprueba antes de cada tanda con `git diff --name-only origin/main..HEAD`. Cualquier otro archivo: PARA.
  **El main del remoto se lee del remoto (encargo de Pio, 2026-11-19):** la noche, las series 2BJ y 2BP y los
  despliegues usan el módulo común `src/facturas/runtime_supabase/puerta_git.py`, que lee el main con
  `git ls-remote origin refs/heads/main` (20 s como máximo, sin pedir credenciales) y no la referencia local
  `origin/main`, que sin fetch podía dar un falso OK (el 18/11 seguía en 885150d con 1ca8cc3 ya subido). Falla
  cerrado: remoto ilegible → `GIT_ORIGEN_NO_DETERMINABLE`; sha del remoto que no existe en local (falta un fetch) →
  `GIT_ORIGEN_DESCONOCIDO_LOCALMENTE`; el remoto debe ser ancestro de HEAD y lo pendiente solo documentación. La
  puerta no hace fetch ni cambia referencias. El informe de la noche registra head, origin_local y origin_remoto.
  **Despliegues:** el commit indicado debe estar ya contenido en el main del remoto (subido por Pio); si no,
  `GIT_COMMIT_NO_SUBIDO` y no se conecta (scripts `desplegar_31` a `desplegar_35` y los siguientes).
  **revisor-reglas (DECISIÓN DE PIO, 2026-11-18):** además del diff, REGLAS_CRITICAS y los ficheros que toca el diff,
  puede LEER (solo con Read) los ficheros de `src/`, `sql/`, `tests/` y `pruebas/` que el diff cite por su ruta;
  `logs/`, `.env*` y el resto siguen bloqueados.

## Extractores locales

- Todos los adaptadores registrados son habilitables para shadow, pero ninguno
  tiene autoridad productiva en el registro global
  `AUTORIDADES_EXTRACTORES_LOCALES`.
- Excepción acotada (Hito 2AP, 2026-09-24, `CONFIRMADO POR CÓDIGO` y
  `CONFIRMADO POR TEST`, sin ejecución productiva): el compositor manual
  `runtime_supabase/compositor_manual.py` concede autoridad solo a Alliance
  (`alliance-local`) mediante `AUTORIDAD_COMPOSITOR_MANUAL`, que exige puente
  multifactura certificado. Solo se usa con `ejecutar_una_manual()` y ningún
  scheduler lo ejecuta; la ruta automática reutiliza sus piezas solo a través del
  compositor automático (ampliación D1, debajo). Cualquier otro proveedor falla
  cerrado.
  **Ampliación (DECISIÓN DE PIO, 2026-11-12, D1 del Hito AUTO-ALLIANCE; diseño en
  `pruebas/auditoria_auto_alliance/DISENO.md`):** la ruta automática puede tener
  autoridad de extracción **solo para Alliance** y **solo su versión certificada**
  (`alliance-local` con puente multifactura certificado), mediante un compositor
  automático que reutiliza esa misma autoridad; cualquier otro proveedor, layout o
  versión falla cerrado (R2). **Desde el 2026-12-09 (DECISIÓN DE PIO, N1), también
  Cofares** (`cofares-local` 2.2.1; desde el 2026-12-10, la 2.2.2; ver «Arranque de Cofares», D-B). **IMPLEMENTADA** (Hito AUTO-A,
  2026-11-12, `CONFIRMADO POR TEST` en PostgreSQL 17 local) **y ACTIVA EN PRODUCCIÓN** desde la primera noche REAL
  del 2026-11-18 («ACTIVADA EN AUTO-ON», debajo; piezas:
  `runtime_supabase/compositor_automatico.py`, autoridad `alliance-local` 1.3.0, y
  el orquestador `runtime_supabase/noche_automatica.py`). **Versión certificada
  actualizada (DECISIÓN DE PIO, 2026-11-14):** `alliance-local` **1.3.1** (R10 con
  `ENCARGO`); la 1.3.0 ya no tiene autoridad en la ruta automática. **Versión certificada
  actualizada (DECISIÓN DE PIO, 2026-11-24):** `alliance-local` **1.3.2** (ABONOS CLUBS, ver «Reglas
  confirmadas por proveedor»), con autoridad en la noche; la 1.3.1 ya no tiene autoridad en la ruta
  automática. Banco completo 1.3.1 frente a 1.3.2 (94 documentos): solo cambia un movimiento ABONOS CLUBS
  en 08006123, 08014713 y 08001115 (evidencias en `C:\ControlFarmacias\evidencias_abonos_clubs\`). **Versión certificada
  actualizada (DECISIÓN DE PIO, 2026-11-30):** `alliance-local` **1.3.3** (PACTO COMERCIAL y RAPPEL MENSUAL, debajo),
  con autoridad en la noche y en la ruta manual. **Sustituye a la 1.3.2 en el registro** (nunca las dos a la vez, para
  evitar `LAYOUT_AMBIGUO`) y la tupla de autoridad pasa a `("alliance-local", "1.3.3")`, en el mismo commit; la 1.3.2
  ya no tiene autoridad. Prueba: banco de 179 facturas con 172 en el contrato y 179 en literalidad 0.2.2
  (`C:\ControlFarmacias\estrategia_facturas\alliance_133\INFORME_ALLIANCE_133.md` y
  `tests/facturas/certificacion/test_contrato_banco_alliance.py`). Solo afecta a los documentos que se lean a partir
  de ese commit: las facturas ya persistidas con la 1.3.2 no se releen. **Versión certificada actualizada (DECISIÓN DE
  PIO, 2026-12-02):** `alliance-local` **1.3.4** (tipos de pedido no certificados y desglose de conceptos del resumen,
  debajo), con autoridad en la noche y en la ruta manual, como la 1.3.3. **Sustituye a la 1.3.3 en el registro** y la
  tupla de autoridad pasa a `("alliance-local", "1.3.4")`, en el mismo commit; la 1.3.3 ya no tiene autoridad. Prueba:
  banco del espejo con 183 facturas (179 hasta el 2026-12-02, más 4 de un PDF de PIO que entra ese día): 182 en el
  contrato y 183 en literalidad; la rechazada, 08014334, falla cerrada por dos filas con tipo de pedido `DIRECTO`, que
  no está en ninguna lista; ninguna que cumplía con la 1.3.3 deja de cumplir
  (`tests/facturas/certificacion/test_contrato_banco_alliance.py` y `tests/facturas/motor_local/test_alliance_134.py`).
  Solo afecta a los documentos que se lean a partir de ese commit. **Versión certificada actualizada (DECISIÓN DE PIO
  del 2026-12-04, aplicada el 2026-12-07):** `alliance-local` **1.3.5** (`DIRECTO` en ABONOS = abono sin albarán,
  debajo), con autoridad en la noche y en la ruta manual. **Sustituye a la 1.3.4 en el registro** y la tupla de
  autoridad pasa a `("alliance-local", "1.3.5")`, en el mismo commit; la 1.3.4 ya no tiene autoridad. Prueba: banco del
  espejo de 183 facturas con **183 en el contrato** (1.3.4: 182) y 183 en literalidad; en la repetición contra la 1.3.4
  (`certificacion/repeticion.py`) **solo cambia 08014334** (`tests/facturas/motor_local/test_alliance_135.py`). Solo
  afecta a los documentos que se lean a partir de ese commit: 08014334, ya persistida con la 1.3.4, no se relee.
  **ACTIVADA EN AUTO-ON
  (CONFIRMACIÓN EXPLÍCITA DE PIO, 2026-11-18):** la tarea de las 22:15 ejecuta el orquestador en
  modo `REAL`; los flags `normalizacion_automatica` y `conciliacion_automatica` los enciende
  Pio en el editor SQL y son el interruptor general (ver «Automatización Alliance»).
- LÍMITE CONOCIDO aceptado por Pio (Hito 2AQ, 2026-09-25): la omisión de una
  factura Alliance **entera** dentro de un PDF multifactura no es detectable por
  contenido. Alliance solo pagina por factura (`PAGINA 01 DE 03`) y no declara
  paginación de documento; `Hoja Z 6041` es el dato del Registro Mercantil.
  Evidencia: PDF real de 9 páginas con las páginas 8 y 9 retiradas (factura
  08011305 completa): las facturas 08011304 y 08011303 se autorizan y la omitida no
  deja rastro. No genera datos falsos: nada se inventa ni se persiste de la factura
  ausente; el efecto es una omisión. Una página faltante **dentro** de una factura sí
  se detecta (`factura_completa_demostrada=false` → inventario `REQUIERE_REVISION`,
  documento `PARCIAL`/`REVISION`). No se crea regla nueva ni se modifica
  `evaluar_completitud_local`. Control compensatorio requerido, `PENDIENTE` de hito
  propio y no implementado: detectar en conciliación albaranes Alliance sin factura
  asociada por periodo. Fijado por
  `test_limite_conocido_factura_alliance_entera_omitida`.
- **Fábrica de lectores (DECISIÓN DE PIO, 2026-11-27, FACTURAS-0; diseño en
  `pruebas/auditoria_facturas0/DISENO.md`):**
  - cada proveedor sin lector tendrá un lector determinista, escrito a partir de facturas reales, como
    `alliance-local`;
  - **nunca IA leyendo facturas por la noche**;
  - **lector genérico con IA (DECISIÓN DE PIO, 2026-11-29: «Medición v2 aceptada: se construye el lector con IA»;
    diseño `PROPUESTA` en `pruebas/auditoria_generico/DISENO.md`, sin implementar):**
    - funciona por niveles: el proveedor con lector usa su lector; el que no tiene lector va a la IA en staging, de
      día y sin autoridad en producción; con K facturas confirmadas, Claude Code escribe su lector;
    - un % de IVA o de RE no impreso se acepta deducido de cuota/base si da un tipo legal (IVA 4/10/21; RE
      0,5/1,4/5,2) dentro de la tolerancia por línea, con procedencia `DERIVADO:TIPO`. Se admite el 21 % sin RE. Sin
      regla especial para las columnas de HEFAME;
    - esquema con `dudas_lectura` (bloquean) y `notas` (no bloquean);
    - número de factura tal como está impreso. El sufijo `-NVE` solo se quita para cruzar con Fedicom;
    - **validadores v2** (`src/facturas/certificacion/validadores_ia.py`, orden de Pio, 2026-11-29, noche): funciones
      puras y **sin conectar** a la noche, a la persistencia ni a ninguna tarea; ningún resultado tiene autoridad. El
      test del banco saneado exige el resultado de la medición (268 AUTO_OK, mismas causas) y falla si el banco falta.
      La retención de Fedefarma CF se valida solo si la lectura la trae transcrita; nunca se deduce de un descuadre
      (APROBADO POR PIO, 2026-11-29, noche). Desde la 2.1.0 (orden de Pio): si la lectura trae la clasificación del
      destinatario y también su NIF, se comparan y, si no coinciden, REVISION; los vencimientos comunes de un
      documento con varias facturas salen como `OK_VENCIMIENTO_COMUN`, distinto de `OK_R14`;
    - **vencimiento sin fechas impresas (APROBADO POR PIO, 2026-12-07; validadores 2.2.0, prompt v3, orquestador
      0.3.0), en sombra y sin autoridad.** Solo para una factura sin vencimientos impresos y solo si la lectura trae
      `condiciones_pago` (prompt v3: la IA copia lo impreso sobre el pago, sin cuentas ni IBAN, y no calcula). Sin
      ese campo (lecturas del prompt v2, banco), `AUSENTES` como antes. Lo calculan los validadores, nunca la IA:
      - **`DERIVADO:PLAZO`:** un único plazo en días impreso y ninguna otra cifra (sin contar una cuenta):
        vencimiento = fecha de factura + N días naturales, importe = total, fuera de los cuadres, como R14;
      - **REVISION:** «contado» (DECISIÓN DE PIO), varios plazos, fin de mes, días de pago fijos, días hábiles, plazo
        contado desde otra fecha, pronto pago, una fecha dentro de las condiciones, y una forma de pago sin fecha ni
        plazo de un proveedor fuera de la tabla (los domiciliados sin fecha, como el agua, los resolverá la Norma 43).
        Nunca del nombre del archivo ni de otra factura;
      - **`DECLARADO:PIO` (CONDICIONES DE PAGO DECLARADAS POR PIO, procedencia propia, distinta de lo impreso):** solo
        si la factura no trae fecha ni plazo. **Tabla cerrada por CIF del emisor, ampliable solo con el OK de Pio**
        (`CONDICIONES_PAGO_PIO`):
        - Farmacia Guimerà C.B. (fórmulas magistrales; compra, no traspaso): PAGO entre el 25 y el 30 del mes
          siguiente;
        - **CIF B17733601, Ecoceutics e Hygie31, la misma empresa (DECISIÓN DE PIO, 2026-12-08; sustituye a las
          dos filas del 2026-12-07 y a sus interpretaciones, sin separación por tipo de documento; validadores
          2.3.0):** **solo** las devoluciones o abonos a favor de PIO (literal de devolución, abono o crédito): COBRO
          entre 15 y 30 días **desde la fecha de factura** (no del día 15 al 30 del mes siguiente), aunque el total
          salga en positivo; COBRO = la fecha más tardía (+30). **Cualquier documento a favor de Hygie31 (cargo a
          PIO): REVISION, sin regla (`CARGO_SIN_REGLA_DE_PIO`), hasta que Pio los revise.** Un literal que no deja
          claro el sentido (rectificativa, abono y factura a la vez, ninguno): REVISION;
      - **criterio:** en un PAGO, la fecha más temprana del rango; en un COBRO, la más tardía. El rango es el margen
        del aviso;
    - **orquestador en sombra (ORDEN DE PIO, 2026-12-04; `src/facturas/lector_ia/orquestador_staging.py`, 0.2.0
      desde el 2026-12-07):**
      - **se lanza a mano o por la tarea «ControlFarmacias - Lector IA en sombra»** (ORDEN DE PIO, 2026-12-07):
        `ejecutar_lector_ia.bat`, sin argumentos (límites por defecto), de lunes a viernes a las 10:30 y a las 16:00,
        identidad Usuari, oculta. **La tarea la crea Pio**; volver atrás es deshabilitarla. Sigue **sin conectar a la
        noche y sin leer ni escribir Farmatic**: ningún estado de documento cambia y no se persiste ninguna factura.
        En Supabase, desde el orquestador 0.9.0, solo el escritor de la migración 50 (abajo); desde el 2026-12-16 el
        .bat lanza `ejecutar_lector_ia.ps1`, que le da la conexión cifrada con DPAPI (abajo, migración 50);
      - **selector local:** los PDF de PIO del Drive desde el 2026-04-01 y sin RITA, como la importación, del mes
        más reciente al más antiguo. **Desde la 0.13.0 (DECISIÓN DE PIO, 2026-12-23), sin `SUBCARPETAS_EXCLUIDAS`:**
        la exclusión de `ABRIL 26\1A DESENA` (decisión de Pio del 2026-11-23, por la factura de Alliance de 21-31/03)
        se mantiene para la importación de la noche, pero no para la IA. **Importación de PDF, excepción por sha
        (opción 3, DECISIÓN DE PIO, 2026-12-28):** `SHA_INCLUIDOS_FUERA_DE_ALCANCE` de `importar_facturas_drive.py`
        es una lista cerrada en el código (`frozenset`) de PDF de PIO que la importación admite aunque estén en una
        carpeta mensual anterior al corte o en una subcarpeta excluida. Nunca RITA. Si un sha da más de un PDF fuera
        del alcance, no se admite ninguno, y un PDF fuera del alcance que no se puede leer tampoco. Solo se calcula el
        hash de los PDF fuera del alcance. Nada más cambia: el corte, `SUBCARPETAS_EXCLUIDAS`, el registro
        (`PENDIENTE`), Storage y el índice son los de siempre. Empieza con dos: los de Dermofarm
        `FEBRER 26\2A DESENA\DERMOFARM VTO 7.5.26 PIO.pdf` (`6c284361bddf…`) y
        `ABRIL 26\1A DESENA\DERMOFARM VTO 24.6.26 PIO.pdf` (`35c0703bcaa1…`). Añadir uno es cambio de código con su
        commit. `manifiesto_pio.clasificar_ruta_indice` (solo lo usan el despliegue 2H y tests) sigue clasificando esas
        rutas como `EXCLUIDO`. Los
        documentos que reconoce un lector con autoridad siguen apartados (`CON_LECTOR`), como siempre. El PDF
        retirado se mira contra todos los PDF de PIO de FACTURES PIO, también los de fuera del recorrido. **Desde la 0.11.0 (DECISIONES DE PIO,
        2026-12-22):** solo los que reconoce un lector **con autoridad productiva** quedan `CON_LECTOR` y no van a la
        IA. Son los `CERTIFICADO` del maestro de emisores, que un test exige iguales a los de los compositores
        automático y manual: hoy Alliance, Cofares y Fedefarma. Si no se puede saber qué lectores tienen autoridad, todo
        lector aparta el documento, como antes (falla cerrado). Los que reconoce un lector **sin autoridad** sí van a la
        IA, y los `CON_LECTOR` de un lector sin autoridad vuelven a la cola (motivo `RELECTURA_SIN_AUTORIDAD`);
      - **lectura doble (DECISIÓN DE PIO, 2026-12-22; orquestador 0.11.0, `lectura_doble.py` 1.0.0), en sombra:** la
        lectura de la IA de un documento con lector sin autoridad se compara campo a campo con la del lector local
        (motor local con todos los lectores registrados):
        - **campos:** número (las mismas facturas), fecha, CIF del emisor normalizado, tipo (FACTURA o ABONO, con la
          misma regla en los dos lados), base y cuota de IVA de cada tramo distinto de cero (el porcentaje solo si el
          lector local lo da: HEFAME da la columna), total y vencimientos impresos con fecha e importe. Los importes se
          comparan al céntimo y sin signo, porque el signo ya cuenta en el tipo. Los vencimientos derivados no se
          comparan;
        - **resultado por documento:** `CONSENSO` o `DISCREPANCIA` con los campos que difieren. Es `DISCREPANCIA`
          también si el lector local falla (`LECTOR_LOCAL:<error>`), si no da facturas, si el motor elige otro lector
          o si un campo obligatorio queda vacío en los dos lados;
        - **dónde queda:** en `lectura_doble.json` (solo nombres de campos, nunca valores) y en el Excel: columnas
          «Lectura doble» y «Campos que difieren» de la hoja Documentos, y hoja «Lectura doble» con el contador por
          lector y versión de coincidencias perfectas seguidas. Una discrepancia pone el contador a cero y una versión
          nueva del lector empieza de cero;
        - **hoja Facturas completa (DECISIÓN DE PIO, 2026-12-22; orquestador 0.12.0):** Pio trabaja solo con la hoja
          Facturas. Delante van cuatro columnas:
          - «Ruta completa del PDF»: la raíz del Drive recorrida más la ruta relativa. Si el PDF ya no está, sale
            «NO ENCONTRADO: …». El PDF no se abre;
          - «QUÉ MIRAR»: en pocas palabras, lo que Pio tiene que comprobar en la fila. Siempre «es de PIO y es abono
            o factura», más lo que difiere del lector local (p. ej. «total: IA 31,50 / lector local distinto») y las
            causas («vencimiento no impreso»…). Vacía si la fila ya está marcada;
          - «Lectura doble»: `CONSENSO`, `DISCREPANCIA` o vacía si no hay lector local;
          - «Campos que difieren».

          Orden de las filas: primero las que no tienen marca de Pio y, entre ellas, las `CONSENSO`, después las
          `DISCREPANCIA` y después las que no tienen lector local. «CONFIRMADO POR PIO» y «COMENTARIO DE PIO» siguen
          las últimas y se leen por su cabecera, como antes. **`--solo-excel`** reescribe el Excel con lo ya guardado,
          sin IA, sin abrir ningún PDF y sin Supabase. Lo hace con el bloqueo y guardando antes las marcas y los
          comentarios. Como no llama a la IA, no tiene franja horaria; falla cerrado igual que la pasada. La raíz es
          `C:\GoogleDrive\FACTURES PIO`;
        - **Excel abierto (orquestador 0.12.1, orden de Pio del 2026-12-23):** si Windows no deja sustituir
          `revision_ia.xlsx` porque Pio lo tiene abierto, el Excel anterior queda intacto, no queda
          `revision_ia.xlsx.tmp`, el informe dice `NO_REESCRITO:EXCEL_ABIERTO` (antes decía `REESCRITO` y la pasada se
          caía antes de las sumas) y la pasada termina con su informe y `SHA256SUMS.txt`. Las marcas ya se guardaron al
          empezar; la pasada siguiente lo vuelve a intentar. Lo mismo con `--solo-excel`;
        - **sin autoridad:** la autoridad del lector local la concede Pio, proveedor a proveedor, cuando se le
          propone. **Umbral para proponerla (DECISIÓN DE PIO, 2026-12-22):** 10 coincidencias perfectas seguidas con
          la misma versión del lector, de al menos 3 meses distintos y, si el proveedor emite abonos, con al menos un
          abono dentro de la racha. Los proveedores con pocos documentos siguen con la IA;
      - **`--sha` (0.11.0):** la pasada solo mira los PDF con esos prefijos de sha256: de 1 a 20 prefijos, de 12 a 64
        cifras hexadecimales. Si un prefijo no da exactamente un PDF, la pasada no lee nada (`SHA_NO_ENCONTRADO` o
        `SHA_AMBIGUO`). Un PDF ya en estado final se informa en `sha_no_elegibles`. **Desde la 0.13.0 (DECISIÓN DE
        PIO, 2026-12-23),** `--sha` busca en todo `FACTURES PIO`: sin el corte del 2026-04-01 y sin las subcarpetas
        excluidas, pero nunca un PDF de RITA. La regla del prefijo no cambia: si no da exactamente un PDF, no se lee
        nada. El recorrido normal sigue desde el 2026-04-01;
      - **lectura:** `claude -p` con el prompt versionado (`prompt_v3.txt` desde la 0.3.0, que añade
        `condiciones_pago`; solo transcribe). **Relectura (DECISIÓN DE PIO, 2026-12-08; orquestador 0.4.0):** se
        releen con el prompt vigente, una sola vez **con éxito** (si falla, se reintenta en la pasada siguiente; una
        lectura ya hecha con el prompt vigente no se relee nunca), las lecturas de un prompt anterior que quedaron en
        REVISION solo por `VENCIMIENTOS:AUSENTES`; la anterior se guarda en `lecturas_anteriores`, y si la relectura
        falla el documento sigue `LEIDO` con la anterior. **Orquestador 0.4.1 (Pio, 2026-12-08):** primero se escribe
        la lectura nueva entera y después se mueve la anterior; un fallo en cualquiera de los dos pasos deja la anterior
        en su sitio. Lo demás ya leído no se relee (ampliada el 2026-12-20, orquestador 0.10.0: abajo). Usa la herramienta
        `Read` y nada más, en modo `dontAsk` y sin reglas de permiso (solo lee dentro de su directorio), sobre un directorio temporal del sistema (fuera de `C:\ControlFarmacias`) con las páginas en
        PNG, que se borra al terminar cada documento. Un fallo al renderizar o al llamar deja el documento
        `PENDIENTE`. El proceso hijo recibe un entorno mínimo, sin las variables del `.env`;
      - **puertas con fallo cerrado:** una credencial de API en el entorno aborta; franja de 08:00 a 19:30
        (Europe/Madrid), que deja fuera la noche, comprobada al empezar y, desde la 0.2.0, antes de cada documento
        (fuera de ella la pasada termina con `FIN_HORARIO` y el resto queda para la siguiente); una sola pasada a la
        vez; como mucho 20 PDF y 120 páginas por pasada. `SHA256SUMS.txt` se escribe con LF desde la 0.2.0;
      - **atomicidad:** una respuesta sin JSON, fuera del esquema, con error o fuera de tiempo (900 s) se descarta
        entera y el documento queda `PENDIENTE`. Un aviso de límite del plan deja `LIMITE_PLAN` y termina la pasada sin
        reintentar;
      - **salida, solo en `C:\ControlFarmacias\estrategia_facturas\ia\`** (staging local, decisión 3 de Pio; el CLI
        rechaza otra `--salida` y un tiempo por documento mayor de 900 s): una
        lectura saneada por documento, el índice, el informe de la pasada, `revision_ia.xlsx` para Pio (`AUTO_OK` /
        `REVISION`, con la causa), desde la 0.5.0 `confirmaciones_pio.json` (las marcas de la columna «CONFIRMADO POR
        PIO»; si el Excel cambia durante la pasada, no se reescribe), desde la 0.6.0 `comentarios_pio.json` (la
        columna «COMENTARIO DE PIO»; ver abajo) y `SHA256SUMS.txt`. Sin el NIF del destinatario (solo su clasificación), con un emisor
        persona física como `PERSONA_FISICA` y sin el texto de las dudas ni de las notas;
      - ninguna lectura tiene autoridad (`autoridad: false`); la promoción a facturas solo con la migración 52
        (plan aprobado el 2026-12-19; APLICADA el 2026-12-21; ver abajo), lectura a lectura con el SÍ de Pio;
    - normalizador genérico para PDF de una sola factura (Cofares, HEFAME, Suavinex) y `DERIVADO:LECTOR` en el
      contrato: si el lector reconoce el formato con puntuación única, el CIF sale del maestro (DECISIÓN DE PIO,
      2026-11-29). **IMPLEMENTADO EL 2026-11-30, SIN AUTORIDAD y sin enchufar a ninguna ruta de persistencia**
      (`runtime_supabase/normalizador_generico.py`, `generico-local-1`; orden de Pio del 2026-11-30):
      - lista cerrada de pares: `cofares-local` 2.2.0, 2.2.1 y 2.2.2 (desde el 2026-12-10), `hefame-local` 1.3.0, `suavinex-local` 1.1.0 y
        1.2.0 y `fedefarma-local` 1.3.1 y 1.3.2; cualquier otro, `NORMALIZADOR_GENERICO_NO_CERTIFICADO`.
        **`fedefarma-local` 1.3.2 (DECISIÓN DE PIO, 2026-11-30), en sombra, fuera del registro (sigue la 1.3.1) y sin
        autoridad; desde el 2026-12-10 (DECISIÓN DE PIO) sustituye a la 1.3.1 en el registro, con autoridad SOLO en la
        ruta manual (ver «Autoridad de Fedefarma»):** la dirección del destinatario se toma solo de la primera página que la tiene (en las facturas de
        varias páginas la cabecera se repite y la 1.3.1 la juntaba repetida). Repetición contra la 1.3.1: solo cambia
        la dirección (25 facturas); literalidad de Fedefarma 41 → 65 de 91; contrato 91/91. **`suavinex-local` 1.2.0
        (DECISIÓN DE PIO, 2026-11-30):** extrae el destinatario con evidencia (NIF tras «NIF/DNI:» de la línea
        «Cliente:» y el nombre de la línea de debajo en su columna; falla cerrado si la línea no es única o el NIF no
        tiene forma). En sombra y sin autoridad; **sustituye a la 1.1.0 en el registro** (DECISIÓN DE PIO,
        2026-11-30; nunca las dos; maestro de emisores 1.2.0). Ni CON_IVA ni NETOS cuadran (albaranes sin importe
        impreso, abonos sin filas): **modo `SIN_DESGLOSE`** en la tabla cerrada (contrato 1.4.0, DECISIÓN DE PIO): el
        control del total documental queda `NO_APLICA (SIN_DESGLOSE)`, declarado, con motivo
        `LECTOR_SIN_DESGLOSE_ECONOMICO_POR_FILAS` y con sus apoyos (cuadre fiscal literal, literalidad y conciliación
        por referencia de pedido con un único candidato); los abonos sin filas, igual. Las 26 facturas de PIO cumplen.
        La conciliación por referencia de pedido sigue sin implementar (solo simulación): es requisito antes de
        cualquier autoridad de Suavinex. «Otros» ausentes = 0 solo si base + IVA + RE = total exacto: aprobado por
        Pio (2026-11-30). Alliance sigue por
        `adaptar_resultado_local`, sin tocarlo;
      - aplica D1, D2 (el sentido del lector prevalece; si no, el signo impreso en las listas de Pio; una fila a
        cero toma el de su lista), R14 (`DERIVADO:R14`) y `DERIVADO:LECTOR` (contrato 1.2.0); la base de un
        albarán es la suma de sus bases impresas, con la regla `DERIVADO:SUMA` y sus `sumandos` (literalidad 0.4.0);
        **regla general (DECISIÓN DE PIO, 2026-11-30)** también para la base de cualquier movimiento documentada con
        una evidencia por sumando: cada sumando literal, en su orden y en la misma fila (misma página y `bbox_fila`);
        valor y literal sin cambios;
        **`cofares-local` 2.2.1 (DECISIÓN DE PIO, 2026-11-30), en sombra y sin autoridad; desde el 2026-12-02
        (DECISIÓN DE PIO) sustituye a la 2.2.0 en el registro y en el maestro de emisores (1.3.0), nunca las dos
        (`LAYOUT_AMBIGUO`):** la fila de las evidencias de los movimientos (`fila_literal`, `contexto`, `bbox_fila`) es la de
        su zona de la línea, de donde salen los valores, no la línea entera con el texto vecino de la otra columna.
        Repetición contra la 2.2.0: ningún valor cambia; literalidad de los 23 PDF de PIO, 23/23;
        D2 también por concepto impreso (`D2_CONCEPTOS`, DECISIÓN DE PIO, 2026-11-30): «ABONO DTO POR VOLUMEN
        ADICIONAL GRUPO SANDOZ» de Fedefarma es ABONO;
      - bancos con lista cerrada (`test_normalizador_generico_bancos.py`; informe en
        `C:\ControlFarmacias\estrategia_facturas\normalizador\`);
      - **decisiones de Pio del 2026-11-30, aplicadas:**
        - **total documental por lector** (contrato 1.3.0, `TOTAL_DOCUMENTAL_POR_LECTOR`, tabla cerrada): Alliance
          `CON_IVA` (filas con IVA frente al total); Cofares, HEFAME y Fedefarma `NETOS` (filas en base imponible
          frente a la suma de bases más los otros importes fuera del IVA; bases + IVA + RE = total lo comprueba el
          lector). Un lector fuera de la tabla da `TOTAL_DOCUMENTAL_NO_EVALUABLE`. **Contrato 1.3.1 (DECISIÓN DE
          PIO, 2026-11-30, mejoras del revisor):** en NETOS una fila sin base da `NO_EVALUABLE` (nunca toma su
          total con IVA) y unos otros ausentes solo cuentan como cero si base + IVA + RE = total, exacto (si no,
          `OTROS_AUSENTES_NO_DEMOSTRADOS`). Es base de la fila el importe que el lector declara neto (HEFAME:
          `TOTAL_BASES_MISMA_FILA` y el cargo H1 `BASE_NETA`) y el de la retención de la CF, fuera del IVA;
        - **completitud de Suavinex: sí** (`completitud_documental`: una factura por segmento, con páginas,
          número y total, sin bloqueantes y con todos sus controles internos en OK); un elemento sin la forma
          esperada (factura, incidencia o control) hace fallar la completitud, no se salta (2026-11-30);
        - **literalidad 0.3.0:** `DERIVADO:LECTOR` en la lista cerrada de derivadas (se comprueba su procedencia,
          sin literal impreso) y D1 en la de decisiones de Pio (se comprueba el signo del total); **literalidad
          0.4.0:** `DERIVADO:SUMA` en las derivadas, solo si cada sumando está anclado literalmente en la misma fila
          (pypdf, banda del `bbox_fila`, y palabra entera de la fila del lector) y su suma da el valor;
          **literalidad 0.5.0 (DECISIÓN DE PIO, 2026-12-01):** literal de varias líneas; si el literal no está
          seguido en la página, vale si se reparte en trozos de líneas seguidas de la fila del lector (separadas por
          «|»), cada trozo literalmente en su fila (pypdf, banda del `bbox_fila`) sin reutilizar el texto de otro
          trozo, y cada línea de la fila del lector en su posición; el valor sale del literal entero. Clase
          `LITERAL` con motivo `…_MULTILINEA`; **literalidad 0.6.0 (DECISIÓN DE PIO, 2026-12-01):** H1 en el
          modelo normalizado se comprueba sobre la salida propia del lector (sus albaranes y movimientos con las
          bases S.R., RE y No.), sin ampliar el modelo; mismo recálculo y mismas condiciones; el detalle del lector
          tiene que ser el de la factura verificada (cada albarán, en orden, con el número y la base del albarán
          normalizado; los movimientos, en orden, con el cargo en la misma posición y cada abono por devolución o
          APROAFA con la base del movimiento normalizado); el campo tiene que ser del único movimiento normalizado
          del cargo; sin la salida del lector, con más de una factura o con otro detalle, falla cerrado;
        - **bonificación positiva de Fedefarma:** decide el cuadre; con CARGO cuadra (VN2605-0003545) y se queda;
        - **páginas que no son factura:** el lector las declara con su tipo (`paginas_no_factura`, tipo
          `RESUMEN`); el inventario son las páginas de factura más las declaradas, sin solaparse; una página sin
          declarar sigue bloqueando. Python (`preparar_documento`) y la RPC usan la misma regla; la de la RPC va en
          la migración 45 (`sql/migrations/45_cf_paginas_no_factura_y_otra_farmacia.sql`; la 43 y la 44 están
          reservadas), **DESPLEGADA en producción el 2026-12-01** (45-D, con preflight y visto bueno de Pio;
          `pruebas/auditoria_45/desplegar_45.py`, APLICADA, postcheck OK). Desde entonces la RPC productiva acepta
          las páginas declaradas como RESUMEN. La 45 cambia solo la línea del inventario del núcleo multifactura sobre la definición instalada
          (no copia la función);
        - **documento de otra farmacia (DECISIÓN DE PIO, 2026-11-30), en la misma migración 45:** estado
          `OTRA_FARMACIA` en `documentos_facturas.estado_lectura` y función interna
          `cf_marcar_documento_otra_farmacia` (solo su propietario): documento sin facturas, en `REVISION`,
          `PROVEEDOR_NO_SOPORTADO` o `PENDIENTE` y sin claim; motivo en `observaciones` y una fila de historial con
          el estado y las observaciones anteriores; nunca borra nada. La 45 marca c3522aac con un motivo que cita la
          carpeta y el rechazo por destinatario; si al desplegar no está como se espera, falla cerrada;
    - **decisiones del normalizador genérico (DECISIÓN DE PIO, 2026-11-29, tarde;
      `pruebas/auditoria_normalizador/DISENO.md` §4; sin implementar):**
      - **D1, tipo por el signo del total impreso:** positivo, FACTURA; negativo, ABONO. Casos concretos:
        - el «Resumen de Suministros» de Cofares es FACTURA;
        - la rectificativa de condiciones comerciales positiva es FACTURA de cargos;
        - las CF de Fedefarma son ABONO;
      - **D2, sentido según el signo impreso:**
        - CARGO: albaranes, cargos de servicio y la retención del capital social;
        - ABONO: devoluciones (TOTAL DEVOLUCIONES, EX.DEVOL, abonaments), bonificaciones e intereses;
        - el control del total documental del contrato lo verifica;
      - **D3, facturas de servicio sin albaranes:** van sin conciliación, en el estado «sin albarán, no aplica» con su
        motivo, y a una lista mensual para Pio;
      - **D4:** contrato `BLOQUEANTE` para todo lector con autoridad, sin excepción;
      - **R14 también en el normalizador genérico (DECISIÓN DE PIO, 2026-11-29, noche; DISENO §3):**
        - con un solo vencimiento sin importe impreso, el importe es el total de la factura y se marca
          `DERIVADO:R14`, como en Alliance. Queda fuera de los cuadres (`NO_APLICA (DERIVADO R14)` en el contrato);
        - con más de un vencimiento sin importe impreso, la factura no se certifica;
    - **parámetros de arranque y ejecución (DECISIÓN DE PIO, 2026-11-29, tarde; DISENO §3, §4 y §10):**
      - **N = 5:** Pio confirma las 5 primeras facturas de cada proveedor nuevo, aunque salgan AUTO_OK. Tienen que
        venir de al menos 2 PDF. El contador vuelve a 0 si Pio corrige un campo o si cambia la plantilla.
        **Desde el 2026-12-10 (DECISIÓN DE PIO; orquestador 0.5.0, en sombra):** Pio confirma en la columna
        «CONFIRMADO POR PIO» del Excel (SÍ / NO / vacío); la pasada siguiente la lee y la guarda en el staging. Un NO
        pone el contador a cero y saca esa lectura en el Excel como `REVISION` con la causa `RECHAZADA_POR_PIO`; hacen
        falta 5 SÍ seguidos, sobre lecturas `AUTO_OK`, después del último NO (un SÍ sobre una lectura en `REVISION` ni
        suma ni pone a cero). Alcanzar N no da autoridad a nada;
        **Desde el 2026-12-10/11 (DECISIONES DE PIO, punto 4, opción (b), D1–D3; orquestador 0.6.0, en sombra;
        diseño en `C:\ControlFarmacias\estrategia_facturas\ia\DISENO_EXCEL_VENCIMIENTOS_COMENTARIOS.md`):**
        - la columna «Vencimientos (fecha · importe · procedencia)» sustituye a «Vencimiento derivado» y enseña
          también los vencimientos leídos (`LEÍDO`, `DERIVADO:R14`, `LEÍDO_COMÚN_DEL_DOCUMENTO`, `DERIVADO:PLAZO`,
          `DECLARADO:PIO`);
        - `AUTO_OK` exige al menos un vencimiento con fecha e importe, leído o derivado: si no, la fila sale como
          `REVISION` con la causa `VENCIMIENTO_SIN_FECHA_O_IMPORTE` (la lectura guardada no se toca);
        - D1: un vencimiento común a varias facturas de un documento cuenta, pero entra en el cashflow **una sola
          vez por documento** (`vencimientos_para_cashflow`);
        - columna «COMENTARIO DE PIO», guardada en cada pasada en `comentarios_pio.json` (clave
          `sha256|numero|leido_at`); vaciar la celda la borra; D2: una relectura no hereda el comentario;
        - D3: las notas insertadas y el texto que no es SÍ/NO en «CONFIRMADO POR PIO» pasan al comentario de su fila;
          el Excel reescrito no lleva notas. Si no se pueden leer los comentarios, el Excel no se reescribe;
        - la carga única de los textos y notas del 2026-12-10 (`sembrar_comentarios`) falla cerrado si el Excel ya
          tiene la columna «COMENTARIO DE PIO»;
        **Desde el 2026-12-11 (DECISIONES DE PIO; validadores IA 2.4.0 y orquestador 0.7.0, en sombra; propuesta en
        `C:\ControlFarmacias\estrategia_facturas\ia\PROPUESTA_DESTINATARIO_NIF_1112.md`):**
        - el NIF del destinatario se normaliza quitando el prefijo «ES» **solo** si lo que queda es un NIF o CIF
          válido; con el NIF de PIO detrás, la clasificación es `PIO`;
        - titulares que paga PIO declarados **por pareja** (CIF del emisor + huella sha256 del NIF del titular, nunca
          el NIF en claro) en la tabla cerrada `TITULARES_DECLARADOS_PIO`: clasificación `DECLARADO_PIO:<etiqueta>`
          y validador `OK_DECLARADO_PIO`. Solo se amplía con el OK de Pio, pareja a pareja. La misma persona con otro
          emisor no pasa (falla cerrado). Hoy: la luz de RITA de Fenie Energía, `POR_CUENTA_DE_RITA`; y desde la
          2.5.0 la SL titular de Sant Lluc 34, que paga PIO, `SL_SANT_LLUC`, solo con Endesa (luz), Comercializadora
          Regulada (gas), Aguas de Barcelona (agua) y Dictator. La clasificación se calcula al leer: las lecturas ya
          guardadas no cambian;
        - `destinatario_pio.json` guarda la decisión de Pio por PDF (sha256): `PIO` o `PIO_POR_CUENTA_DE_RITA` quitan
          las causas `DESTINATARIO:*` de la fila y el resultado se recalcula con las demás (la comprobación del
          vencimiento sigue); `RITA` y `APARTAR` sacan el documento de la hoja Facturas y de los contadores de N.
          Un fichero que no se entiende falla cerrado: el Excel no se reescribe;
        - una lectura cuyo PDF ya no está en FACTURES PIO (borrado o movido) se marca `pdf_retirado` en el índice y
          sale de la hoja y de N; si el PDF vuelve, la marca se quita. Sin ningún PDF presente no se marca nada.
          Las marcas y comentarios guardados de lo que sale de la hoja se conservan;
        - el saldo PIO↔RITA de lo pagado por cuenta de RITA va aparte, sin tocar el saldo real ni el cashflow de
          PIO, con el importador del extracto del banco (no implementado);
        - `--salida` del orquestador y de `sembrar_comentarios`: solo la carpeta exacta del staging, sin
          subcarpetas;
        **Desde el 2026-12-14 (DECISIÓN DE PIO; validadores IA 2.6.0 y orquestador 0.8.0, en sombra; caso
        Arkopharma A2007731, un abono de 2020 que salió `AUTO_OK`):** validador `FECHA` con el día de la lectura
        (`leido_at`) como referencia: la fecha de factura entre la lectura − 365 días y la lectura + 7 días, y cada
        vencimiento impreso con fecha entre la fecha de factura y la fecha de factura + 365 días. Fuera de rango,
        `FECHA:FUERA_DE_RANGO` y `REVISION`. Sin fecha de factura legible, `NO_APLICA` (ya falla `CAMPOS`). El
        orquestador pasa siempre la referencia; sin ella no valida. Las lecturas ya guardadas no se revalidan;
        **Desde el 2026-12-20 (DECISIONES DE PIO del 2026-12-18; validadores IA 2.7.0, orquestador 0.10.0 y prompt
        v4, en sombra, sin aflojar ningún validador):**
        - prompt v4 (`prompt_v4.txt`): pide de forma explícita el total de la factura (buscado en todo el documento;
          un único total impreso va a `total_factura`) y el recargo de equivalencia de cada tramo, sin repartir ni
          sumar cuotas (un recargo total sin desglose va a `notas`);
        - relectura ampliada: una sola vez con el prompt vigente, las lecturas de un prompt anterior con alguna factura
          en REVISION tal como sale en el Excel, salvo las de RITA, APARTAR o con el PDF retirado y las que tienen una
          marca de Pio (SÍ o NO) o un comentario suyo en alguna de sus facturas (no pasarían a la lectura nueva). El resto de la
          relectura no cambia (anterior en `lecturas_anteriores`, 0.4.1). Si después sigue faltando el total de la
          factura, se propone a Pio la opción (b) (total de la factura = total a pagar, `DERIVADO`, solo sin
          retención y con la suma de tramos al céntimo); no está aprobada;
        - R14 con el total a pagar: un único vencimiento con fecha y sin importe legible, sin total de la factura
          legible y con total a pagar legible, es `OK_R14` con importe = total a pagar (`DERIVADO:R14`). Con total de
          la factura, el importe sigue siendo ese total. No arregla `CAMPOS`: sin total de la factura sigue en REVISION;
        - fechas con espacios alrededor del separador `.`, `/` o `-` (`dd- mm- aaaa`, TOTALCARE); sin separador, un
          solo espacio, como antes;
        - el contador de N = 5 agrupa por el CIF normalizado (sin espacios ni signos y sin el «ES» delante solo si lo
          que queda es un NIF o CIF válido, la regla de la 53 y la 54);
      - **K = 12:** con 12 facturas confirmadas, de al menos 3 meses y con todas sus variantes, Claude Code escribe el
        lector del proveedor. El lector se certifica como cualquier otro, sin autoridad hasta que Pio decida;
      - **horario:** de lunes a viernes, a las 10:30 y a las 16:00, con un tope de 20 PDF o 120 páginas por pasada y
        una puerta horaria de 08:00 a 19:30. Nunca con la noche `EN_CURSO`. Se lanza con `claude -p`, sin API: con
        una credencial de API en el entorno, aborta. La tarea programada la crea Pio;
      - **staging en local durante la sombra.** La tabla `cf_lecturas_ia` va en la **migración 49** (la 43 y la 44 no
        existen y ya no pueden usarse: cada migración exige la anterior), con preflight y la confirmación de Pio;
      - **diseño B, de lectura IA confirmada a factura guardada (DECISIONES DE PIO, 2026-12-14; diseño en
        `C:\ControlFarmacias\estrategia_facturas\ia_promocion\DISENO_PROMOCION_IA.md`):**
        1. la **49** solo crea las tablas de lecturas (`cf_lecturas_ia`) y de confirmaciones
           (`cf_lecturas_ia_confirmaciones`), de solo inserción, sin cambiar nada de lo existente; la **50** (DECISIÓN
           DE PIO, 2026-12-14, tarde) crea el rol `cf_lector_ia` del orquestador con dos funciones de registro; la
           **52** hace que la persistencia acepte la confirmación de Pio como evidencia (la **51** es de la web:
           `cf_cashflow_cif_fila`, APLICADA en producción el 2026-12-18 desde `342dfa1`, `POSTCHECK_OK` con 35 filas
           vigentes de PIO). Tres ventanas;
        2. la evidencia es la confirmación de Pio (la de página + literal de la IA queda como mejora);
        3. los SÍ ya dados cuentan, atados al hash de la lectura actual; si la lectura cambia, se confirma otra vez;
        4. las facturas de laboratorio se guardan `PENDIENTE_CONCILIAR` y fuera de la noche hasta que haya regla; las
           de servicio, con la 48 (`NO_REQUIERE_CONCILIACION`);
        5. ninguna factura de laboratorio se promociona hasta que la web defina, por CIF, su fila del cashflow;
        6. la SL titular de Sant Lluc 34 se guarda como PIO con su marca; la luz de RITA de Fenie no se guarda y su
           saldo va aparte;
        7. los PDF con un vencimiento compartido por varias facturas quedan bloqueados al principio;
        8. promoción por tandas de 5 con ventana; nada automático hasta dos semanas en sombra con 0 `AUTO_OK` falsos
           (punto siguiente);
      - **la promoción automática a producción de las AUTO_OK NO está aprobada.** Se decide tras **dos semanas de
        sombra con 0 AUTO_OK falsos**, con una decisión expresa de Pio registrada aquí. Hasta entonces, todo pasa a
        producción solo con la confirmación de Pio. **La decisión es la del punto siguiente (2026-12-24), aprobada en
        diseño y SIN CÓDIGO: hasta que su código y su migración estén commiteados, ensayados y desplegados en su
        ventana, todo sigue pasando solo con el SÍ de Pio;**
      - **promoción de AUTO_OK sin el SÍ de Pio (DECISIONES DE PIO, 2026-12-24; DISEÑO, SIN CÓDIGO; el código va después
        de la migración 57 y de su ventana):** con el recuento del 2026-12-24 tras la pasada de las 10:30 (141 `AUTO_OK`
        vigentes, 119 SÍ, 0 NO; 139 SÍ registrados desde el 2026-12-11 y ningún NO):
        1. **umbral por proveedor** (CIF normalizado, como el contador de N): 5 SÍ seguidos; HEFAME (`F30004444`), 10.
           Solo cuentan los SÍ de lecturas **vigentes** (el SÍ de una lectura sustituida por una relectura no cuenta);
        2. **fuera, siempre con el SÍ de Pio:** los abonos; la luz y el gas; Hygie31 (`B17733601`, regla del
           2026-12-07: sin regla determinista hasta verlos todos); y cualquier factura con un vencimiento
           `DECLARADO:PIO` (también los de la farmacia proveedora `E12943437`);
        3. entran también las `AUTO_OK` sin lector local, con el umbral de su proveedor; nunca una lectura con lectura
           doble `DISCREPANCIA`, de un PDF retirado ni que no sea de PIO;
        4. **veto:** la promoción se hace en la pasada **siguiente** a la lectura, nunca en la misma; un NO de Pio en el
           Excel antes de esa pasada la veta (esa factura no se promueve) y pone el contador de su proveedor a cero;
        5. **trazabilidad:** en la web y en el Excel se ve qué facturas entraron sin el SÍ de Pio (marca propia,
           distinta de `CONFIRMADO_POR_PIO`, y registro en el historial);
        6. necesita **migración propia** (la 52 solo acepta la confirmación de Pio como evidencia), con su ensayo en
           PG17, su ventana y el OK de Pio; número y detalle de la marca, en su diseño;
      - **las facturas de otra titular** (destinatario que no es PIO) **fallan cerradas** y van a una lista para Pio;
        nunca se persisten como PIO;
      - **retención de Fedefarma CF** («Retenciones intereses capital socios»; DECISIÓN DE PIO, 2026-11-29, tarde):
        es la retención del 19 % sobre los intereses del capital social de la cooperativa. Reglas:
        - el tramo exento son los intereses;
        - la retención es el 19 % de los intereses, con el signo contrario;
        - total = intereses + retención. Ejemplo, CF26-005132: −213,73 + 40,61 = −173,12;
        - va **fuera del cuadre del IVA**: no es un tramo de IVA y no entra en la suma de tramos;
        - una retención que no sea el 19 % de los intereses (0,01 de tolerancia) o un total que no cumpla la regla
          falla cerrado;
  - **Paso 0 aprobado**, con este estado:
    - **verificador de literalidad independiente del lector: IMPLEMENTADO en local** (Paso 0a, debajo), sin enchufar
      a la noche ni a la persistencia;
    - **contrato mínimo obligatorio: IMPLEMENTADO y migración 42 DESPLEGADA (42-D, 2026-11-28), en `SOMBRA`** (Paso 0b,
      2026-11-28, debajo): CIF del emisor en su columna, tipo de documento real, origen del importe de cada
      vencimiento, no persistir con el cuadre fiscal fallido y albaranes + movimientos = total;
    - **aviso de proveedor sin lector en `para_revisar`: IMPLEMENTADO y desplegado, APAGADO** (Paso 0b);
    - todo ello sin romper Alliance;
  - **Paso 0b (orden de Pio del 2026-11-28; DISENO §0c):**
    - **contrato** `src/facturas/certificacion/contrato.py` 1.1.0 (1.2.0 desde el 2026-11-30: `DERIVADO:LECTOR`
      en el control del CIF, debajo), independiente del lector. Se ejecuta en
      `RepositorioRuntimeSupabase.persistir_documento_automatico` antes de la RPC. Seis controles por factura:
      - `CIF_EMISOR_NO_CERTIFICADO`: CIF válido, dentro de su literal y en el **maestro de emisores**
        (`certificacion/maestro_emisores.py`) asociado al lector que lo leyó;
        **1.2.0 (orden de Pio, 2026-11-30):** si el CIF lleva la regla `DERIVADO:LECTOR`, el control da
        `OK (DERIVADO:LECTOR)` solo si el CIF es válido, está en el maestro con el lector del documento y la
        evidencia demuestra el reconocimiento (RECONOCIDO, ningún otro lector y ningún CIF impreso que lo
        contradiga); si no, `DERIVADO_LECTOR_NO_DEMOSTRADO`, `DERIVADO_LECTOR_AMBIGUO` o
        `DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO`. A un derivado no se le aplica `CIF_FUERA_DE_SU_LITERAL`;
        maestro 1.1.0 (orden de Pio del 2026-11-29): `A80904576` = COFARES (`cofares-local`, SOMBRA), comprobado
        sobre la imagen de la página junto a «COFARES CATALUÑA Y ARAGÓN» (solo en la imagen, no en la capa de
        texto: el lector no lo extrae y el control sigue fallando por `SIN_CIF`); `F30004444` (HEFAME) ya
        estaba y se comprobó igual junto a «HDAD.FMCTCA.MEDIT.,S.C.L.»;
      - `TIPO_DOCUMENTO_NO_ADMITIDO` / `SIGNO_INCOHERENTE_CON_TIPO`: {FACTURA, FACTURA_DUPLICADO, ABONO,
        FACTURA_RECTIFICATIVA}; un `ABONO` con total ≤ 0;
      - `VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA` / `VENCIMIENTOS_NO_CUADRAN`: importe `LITERAL` o `DERIVADO:R14`
        (única regla aprobada). **R14 se marca como derivado y queda fuera de los cuadres** (`NO_APLICA (DERIVADO
        R14)`); la suma = total al céntimo solo con importes literales; un importe nulo no certifica los
        vencimientos, pero no bloquea;
      - `CUADRE_FISCAL`: ningún `CUADRE_TOTAL` ni `TRAMO_*` en `FALLO`;
      - `TOTAL_DOCUMENTAL_NO_EXPLICADO` / `TOTAL_DOCUMENTAL_NO_EVALUABLE`: albaranes + movimientos, con signo por
        sentido, = total con `mín(0,01 × filas; 0,50)`;
      - `DESTINATARIO_NO_ES_PIO` (1.1.0, orden de Pio del 2026-11-29): el destinatario, resuelto con la regla de la
        barrera de farmacia (NIF con evidencia y, sin NIF, el nombre), tiene que ser PIO; otra farmacia,
        contradictorio o no demostrable falla. El informe no copia el NIF ni el nombre observados. La
        5450053097 de Cofares (otra cuenta de cliente: es de RITA, movida en Drive el 29/11) sale rechazada;
    - **modo** `cf_configuracion.contrato_minimo` (42), que nace `APAGADO`:
      - `APAGADO`: no se evalúa;
      - `SOMBRA`: se evalúa y va solo al informe de la noche, sin bloquear ni cambiar el payload;
      - `BLOQUEANTE`: con un fallo no se llama a la RPC y el documento pasa a `REVISION` (los nueve códigos son
        `DEFECTO_DOCUMENTO` de la 37, sin reintentos). La RPC rechaza además `CUADRE_FISCAL_FALLIDO`.
      - El paso a `SOMBRA` o `BLOQUEANTE` es decisión de Pio. **Pio lo puso en `SOMBRA` el 2026-11-28 tras el 42-D**
        (comprobado READ_ONLY). Antes de `BLOQUEANTE` (decisión de Pio, 2026-11-28): si la lectura de la marca
        falla con `BLOQUEANTE` configurado, la noche para (fallo cerrado), nunca vuelve a `APAGADO` en silencio;
        **IMPLEMENTADO (2026-11-28):** la noche pasa al worker el modo leído en su sesión de puertas
        (`ConfiguracionRuntime.contrato_minimo_configurado`). Con `BLOQUEANTE`, si la detección falla, falta, da un
        valor desconocido o un modo distinto, `RepositorioRuntimeSupabase.modo_contrato` levanta
        `ContratoMinimoNoDeterminable` y la noche para (`CONTRATO_MINIMO_NO_DETERMINABLE`), antes de reclamar o tras
        la persistencia, que no llama a la RPC. Sin `BLOQUEANTE` configurado, como antes: `APAGADO`;
      - **42-D (2026-11-28):** `pruebas/auditoria_facturas0/desplegar_42.py` ejecutado una sola vez con la
        confirmación expresa de Pio (APLICADA, 7/7 y 5/5); 91 facturas Alliance `OTRO` → `FACTURA` con historial,
        postcheck por fila OK (solo cambian `tipo_documento` y `updated_at`). No se vuelve a ejecutar: con la 42
        aplicada, su precondición 1 falla cerrado. Solo se toca con Read/Edit y solo lo cargan los tests;
    - **banco Alliance 1.3.2** (94 documentos, 179 facturas): **168 cumplen; 11 rechazadas, lista cerrada**
      (`tests/facturas/certificacion/test_contrato_banco_alliance.py`). Todas son `TOTAL_DOCUMENTAL_NO_EXPLICADO`
      con causa documental explicada (residuo ≤ 0,12):
      - el PACTO COMERCIAL o el RAPPEL MENSUAL están solo en el resumen fiscal, sin movimiento. **08005254 falla
        por el PACTO COMERCIAL**, como se exigía;
      - hay filas que el lector no promueve (`TIPO_PEDIDO_NO_CERTIFICADO`).

      Por eso `BLOQUEANTE` pararía hoy esas 11 Alliance: **no se activa** sin decisión de Pio sobre los dos huecos
      del lector;
    - **la RPC de la 42** (`cf_persistir_normalizacion_nucleo`):
      - escribe `facturas.proveedor_cif` normalizado;
      - guarda `FACTURA_DUPLICADO` como `FACTURA` en la columna `tipo_documento`;
      - añade `origen_importe` (`LITERAL` o `DERIVADO:R14`) a `facturas_vencimientos.provenance`.

      La 42 corrige además la columna de las facturas ya persistidas (F0-9), con historial
      `TIPO_DOCUMENTO_CORREGIDO_42`. **El sentido del Cashflow sigue leyéndose de
      `datos_extraidos.tipo_documento.valor`**, nunca de la columna;

      La 42 no rellenó `proveedor_cif` en las facturas guardadas antes del 2026-11-28. Ni ella ni la RPC quitan el
      prefijo `ES`: la normalización al grabar la hace la migración 54, APLICADA el 2026-12-19 (abajo).
      **Migración 53 (DECISIÓN DE PIO, 2026-12-17; `e2bba36`, APLICADA en producción el 2026-12-18 con la confirmación
      explícita de Pio, `POSTCHECK_OK`; `desplegar_53` no se vuelve a ejecutar):**
      - pone `proveedor_cif` en las 95 facturas de PIO que lo tenían vacío (medición READ_ONLY del 2026-12-17;
        lista cerrada en `pruebas/auditoria_53/lista_53.json`);
      - 94 son `LITERAL`: el NIF de su lectura guardada (`datos_extraidos.proveedor.nif.valor`), solo si, sin el
        prefijo `ES` y solo cuando lo que queda es un CIF válido, es el esperado para su proveedor (A50004324
        Alliance y Cencora, B30462451 Interhogar, F30004444 HEFAME, A61674347 Logista). En la 5011640669 de Logista
        la lectura trae `ESA61674347` y la marca anota `prefijo_es_quitado`;
      - 1 es `DERIVADO`: la 5460017198 de Cofares, sin NIF en la lectura, recibe A80904576;
      - cada factura lleva la marca `proveedor_cif_origen` en `provenance` y una fila de historial
        `PROVEEDOR_CIF_MIGRACION_53`. No toca nada más;
      - con cualquier diferencia respecto de lo medido (identidad, sha del documento, CIF o marca ya presentes, NIF
        leído distinto), no aplica nada. Es idempotente; el rollback solo deshace lo que sigue como lo dejó;
      - se desplegó con `desplegar_53.py`, el preflight y el postcheck READ_ONLY de `pruebas/auditoria_53` y los
        flags apagados. Va antes de la ventana de la 51: sin CIF, los vencimientos no encuentran su fila de
        `cf_cashflow_cif_fila`. La 52 es la promoción de las lecturas de la IA (abajo, APLICADA el 2026-12-21);
      - **migración 54 (APROBADA por Pio el 2026-12-18; `bc6eb33`, `sql/migrations/54_cf_normalizar_cif.sql`,
        APLICADA en producción el 2026-12-19 con la confirmación explícita de Pio, `POSTCHECK_OK` y `FLAGS_OK`;
        `desplegar_54` no se vuelve a ejecutar):** normaliza el CIF al grabarlo con un trigger sobre
        `facturas.proveedor_cif` (`facturas_normalizar_proveedor_cif`, antes de insertar o de actualizar esa columna).
        La regla es `cf_normalizar_cif(text)`, la misma que la web (`normalizarCifComparable`, H7-LAB-1b/1c): mayúsculas,
        solo letras A-Z y cifras, y sin `ES` solo si lo que queda es un NIF, NIE o CIF español válido con su dígito
        de control (`cf_nif_espanol_valido(text)`, como `nifEspanolValido`); vacío → nulo. Además pone el CHECK del
        patrón de la 51 en `proveedores_forma_pago.cif` y `cf_cashflow_conceptos.proveedor_cif` (texto revisado por
        la web, `C:\ControlFarmacias\evidencias_51\CHECK_CIF_54.sql`). Orden: 51 (APLICADA el 2026-12-18) →
        H7-LAB-1c de la web (`56a91c4`, subido el 2026-12-18) → 54. Reglas de la 54:
        - **no cambia datos.** Falla cerrada sin aplicar nada si alguna factura guardada cambiaría al normalizarla
          (`FACTURAS_CON_CIF_SIN_NORMALIZAR`) o alguna fila de las dos tablas de la web no cumple el formato
          (`CIF_FUERA_DE_FORMATO`). El preflight READ_ONLY (`pruebas/auditoria_54`) vuelve a contar las filas con
          `ES` de las tres columnas, las facturas que cambiarían y las filas fuera de formato, y falla cerrado si
          alguna no es 0 (ensayo READ_ONLY del 2026-12-18: 169 facturas, todas con CIF, 0 en todo; las dos tablas
          de la web vacías);
        - funciones sin security definer y sin `EXECUTE` para PUBLIC, `anon` ni `authenticated`: las RPC que graban
          facturas son security definer del propietario. No toca privilegios por defecto ni nombra el rol del
          sistema;
        - efecto conocido: la identidad del enriquecimiento de Alliance (migración 20) compara el CIF quitando solo los
          separadores; si una lectura trajera `ES…` y la factura lo guardara sin `ES`, esa comparación fallaría
          cerrada (`IDENTIDAD_NO_COINCIDE:proveedor_cif`). Hoy ninguna factura lleva `ES` y el CIF de Alliance no lo
          lleva;
        - se desplegó con `desplegar_54.py`, el preflight y el postcheck READ_ONLY de `pruebas/auditoria_54` y los
          flags apagados, patrón de la 51; ensayo completo en PG17 (`test_integracion_pg17_54.py`). Con los flags
          encendidos, `flags_54_readonly.py` comprueba los flags, las 3 funciones, el trigger activo y los 2 CHECK
          nuevos sin los antiguos;
      - **migración 52 (PLAN APROBADO POR PIO el 2026-12-19, decisiones D52-1 a D52-6 y respuesta de la web del
        2026-12-20; `0ac9662`, `sql/migrations/52_cf_promocion_lecturas_ia.sql`): APLICADA en producción el
        2026-12-21 (11:39:01-11:39:11 UTC) con la confirmación explícita de Pio, `PRECONDICIONES_OK`, `POSTCHECK_OK`
        y `FLAGS_OK`; `desplegar_52` no se vuelve a ejecutar.** Ventana tras H7-LAB-2 de la web (`bc896bc`), con los
        flags apagados: `preflight_readonly.py` → `desplegar_52.py <commit> <sha256> <preflight.json> <salida>`
        (postcheck incluido) → `promover_ia.py plan` (READ_ONLY) → `promover_ia.py aplicar`, todo en
        `pruebas/auditoria_52`; evidencias en `C:\ControlFarmacias\evidencias_52` (`SHA256SUMS.txt`). Dos tandas
        `PROMOVIDA` de 5 facturas de Dermofarm cada una (12:01 y 12:05 UTC): 169 → 179 facturas y vencimientos,
        historial 1674 → 1694, 10 en `PENDIENTE_REGLA_CONCILIACION`, 10 documentos más en `NORMALIZADA` (97). Las
        tandas siguientes siguen con `promover_ia.py` (plan y aplicar con los flags apagados y el OK de Pio).
        `postcheck_readonly.py` compara con el preflight de antes de la 52: tras una tanda da
        `POSTCHECK_CON_DIFERENCIAS` con exactamente lo promovido, que es lo esperado. Reglas:
        - crea las facturas desde `cf_lecturas_ia` con `cf_ia_promover_documento(pdf_sha256, confirmaciones, actor)`
          (security definer, solo del propietario): un PDF entero o nada, solo lecturas vigentes confirmadas `SI` por
          Pio (las confirmaciones exactas del plan), con su documento sin facturas y fuera de la noche. Falla cerrada,
          sin guardar nada, con el motivo de la medición M0 (`medicion_m0.py`): campos, destinatario, vencimiento
          común, sin vencimiento completo, CIF de persona física o inválido, sin fila de PIO en
          `cf_cashflow_cif_fila`, tipo no determinable, cuadre fiscal o factura ya existente. Del destinatario solo
          admite `OK` (PIO): `OK_DECLARADO_PIO` falla cerrado porque también cubre la luz de RITA de Fenie
          (`POR_CUENTA_DE_RITA`), que nunca se guarda como PIO;
        - **solo lecturas `AUTO_OK` con el SÍ de Pio (DECISIÓN DE PIO, 2026-12-20):** una lectura cuyo resultado
          guardado (`cf_lecturas_ia.resultado`) es `REVISION` no se promueve aunque tenga el SÍ (`NO_AUTO_OK`, en la
          RPC, en el plan y en el M0 1.1.0); si hace falta alguna, Pio la aprueba una a una, fuera de la 52;
        - el origen del tipo va en `datos_extraidos.tipo_documento.origen`: `DERIVADO:SENTIDO_IA` si lo dice el
          literal; sin literal, el total negativo es ABONO marcado `DERIVADO:SIGNO` (DECISIÓN DE PIO, 2026-12-20);
          sin literal y con total positivo, o con un literal que no dice el tipo, no se determina;
        - todas las promovidas entran como `MERCANCIA` con conciliación de albaranes (DECISIÓN DE PIO, 2026-12-20);
        - una rectificativa puede ir en los dos sentidos: un ABONO de total positivo sin «abono», «devolución» ni
          «crédito» en el literal falla cerrado (`TIPO_NO_DETERMINABLE`), en la RPC y en el plan;
        - `promover_ia.py`, tanto `plan` como `aplicar`, solo arranca con la puerta git abierta (árbol limpio y HEAD
          igual al main del remoto, o por delante solo con documentación);
        - la factura nace `NORMALIZADA`, `estado_revision = VALIDADA_PIO` (nunca `PENDIENTE_REVISION_PIO`) y
          `estado_conciliacion_cf = PENDIENTE_REGLA_CONCILIACION` (estado nuevo del CHECK; los claims de la noche no
          lo toman y `cf_solicitar_reintento_conciliacion` lo rechaza); `datos_extraidos.tipo_documento.valor` FACTURA
          o ABONO (si falta, el cashflow no la suma); importe con signo; `provenance` con `fuente LECTOR_IA`,
          `regla CONFIRMADO_POR_PIO` y la lectura, su sha y la confirmación; historial `PROMOCION_IA_52`;
        - se guardan todas, también con vencimientos pasados (D52-3); cada vencimiento con su origen (`LITERAL`,
          `DERIVADO:PLAZO`, `DECLARADO:PIO`, `DERIVADO:R14`, D52-4); los abonos de laboratorio también (D52-5);
        - los espejos `cf_ia_*` repiten en SQL los validadores 2.7.0 (`num`, `fecha`, sentido, vencimientos) con
          paridad comprobada en PG17;
        - la decisión de destinatario de Pio está solo en el staging (`destinatario_pio.json`): por eso el plan la
          aplica además de la RPC;
        - tandas de como mucho 5 facturas (DECISIÓN DE PIO, 2026-12-20): primera, las 5 de Dermofarm más antiguas;
          si sale bien, en la misma ventana, las 5 de vencimiento futuro. `aplicar` exige un plan `PLAN_OK` de menos
          de 3 horas y revierte la tanda entera ante cualquier error. Fuera de la 52: las 12 sin tipo claro (la regla
          `DERIVADO:SIGNO` de la 52 solo cubre el literal vacío con total negativo, que ya salía ABONO; estas 12, en
          una relectura o un commit posterior) y las 16 sin fila de cashflow (suministros y servicios);
        - rollback solo sin facturas promovidas (`ROLLBACK_52_CON_FACTURAS_PROMOVIDAS`). Ensayo en PG17:
          `test_integracion_pg17_52.py` y `test_integracion_pg17_52_despliegue.py`;
      - **migración 56 de `8272a62`: EN REDISEÑO, NO DESPLEGAR (DECISIÓN DE PIO, 2026-12-22, noche).** Ni
        `desplegar_56.py` ni `promover_abonos.py` se ejecutan contra producción; la ventana del 23/12 queda aplazada
        (desde el 2026-12-23, el fichero y los scripts de `pruebas/auditoria_56` son los de la 56B, abajo).
        La sustituye la **56B** (diseño sin código en
        `C:\ControlFarmacias\estrategia_facturas\ia_promocion\diseno_56b\DISENO_56B_APLICACION_ABONOS_DERMOFARM.md`):
        - el abono de Dermofarm se guarda con su fecha impresa y su importe, **sin vencimiento propio**;
        - una función de la base calcula en cada lectura de qué cargo se resta: el primer cargo del día de Dermofarm
          de PIO pendiente de pago con vencimiento igual o posterior a la fecha del abono. Si entra después una
          factura que vence antes, el abono pasa a ella. Hasta la migración 55 (banco F2), pendiente = todas; el F1
          lo señala en su informe (`ABONO_NO_DESCONTADO`);
        - la aplicación queda fijada cuando el banco confirma el cargo neto (`PAGADO_BANCO`, con la 55). La 56B va
          antes que la 55, con todo calculado;
        - neto por cargo del día. Varios abonos contra un cargo se aplican por orden de fecha mientras caben; el
          primero que ya no cabe y los posteriores van a revisión. El primer abono del cargo, si supera él solo el
          cargo, queda `NETO_NEGATIVO` (marcado, resta) y los posteriores van a revisión. Los abonos en revisión o sin factura
          pendiente no restan y se ven como «Abonos pendientes de aplicar»;
        - cada reasignación queda en el historial (`ABONO_REASIGNADO`) y se avisa con una línea en `revisar_noche`,
          sin ser causa de ATENCIÓN;
        - solo Dermofarm; **el nombre del fichero no se usa** (sin excepción a R13);
        - el F1 y el cashflow de la web leen la aplicación calculada (vista de la 56B); la web se coordina cuando esté
          la 56B.

        **Migración 56B: APLICADA el 2026-12-28 (código del 2026-12-23; ventana única con la 57, abajo).** Mismo fichero
        `sql/migrations/56_cf_abonos_siguiente_factura.sql` (sustituye a la de `8272a62`, nunca aplicada), con su
        rollback. Exige la 52 y la 54. Contenido:
        - tabla `cf_abonos_aplicacion_estado` (última aplicación conocida de cada abono; RLS, solo para su
          propietario) y `cf_abonos_aplicacion()` (lectura, security definer): recorre los abonos de la 56 por fecha
          (desempate por número) y les da el primer día con un vencimiento de una factura de Dermofarm de PIO con
          importe positivo y fecha igual o posterior a la del abono. El cargo es la suma de los vencimientos de
          Dermofarm de PIO de ese día de los documentos con sentido. El tipo sale **siempre** de
          `datos_extraidos.tipo_documento.valor`, nunca de la columna (regla del 2026-11-08): `FACTURA` o
          `FACTURA_DUPLICADO` dan cargo; `ABONO` suma en el total del día; rectificativa, vacío u `OTRO`, nada.
          Estados: `CALCULADA` (resta), `NETO_NEGATIVO` (el primero del cargo que lo
          supera él solo; resta y cierra el cargo), `REVISION` (el que ya no cabe y los posteriores del mismo cargo;
          no resta) y `SIN_FACTURA_PENDIENTE` (no resta). `FIJADA` queda reservado para la 55;
        - `cf_abonos_recalcular(origen)` y un trigger de sentencia sobre `facturas` y `facturas_vencimientos`:
          comparan con la tabla de estado y dejan en `historial_facturas` `ABONO_APLICACION_CALCULADA` (la primera
          vez) y `ABONO_REASIGNADO` con el mensaje «abono X reasignado de A (fecha, estado) a B (fecha, estado)». Sin
          cambios, no escriben. Las dos filas llevan el `documento_id` del abono (DECISIÓN DE PIO, 2026-12-24: la RLS
          de lectura del historial va por el documento y, sin él, `cf_lectura` no vería los avisos de la 57).
          `cf_abonos_avisos_lista()` y la vista `cf_abonos_avisos` dan esos avisos;
        - vistas con `security_invoker`: `cf_vencimientos_con_abonos` (los vencimientos de siempre más cada abono que
          resta como fila negativa en el día del cargo, `origen = 'APLICACION_ABONO'`) y
          `cf_abonos_aplicacion_pendiente` («Abonos pendientes de aplicar»: `REVISION` y `SIN_FACTURA_PENDIENTE`);
        - **ningún lector (DECISIÓN DE PIO, 2026-12-23, M1 opción A):** funciones, tabla de estado y vistas solo para
          su propietario; ni `cf_lectura` ni `cf_cashflow_web`, sin excepción a la regla del 2BN. El postcheck y
          `desplegar_56` lo exigen. Para el commit siguiente (DECISIÓN DE PIO, 2026-12-23, diseño B): la función de
          cálculo en `security invoker`, leída solo por `cf_lectura` con su RLS (la web ya lee con `cf_lectura`);
          `cf_cashflow_web` no lee nada;
        - RPC `cf_ia_promover_abono_dermofarm(pdf_sha256, confirmaciones, actor)` (solo del propietario): las
          comprobaciones de la 52 salvo el vencimiento (lectura en `REVISION` **solo** por `VENCIMIENTOS:AUSENTES`,
          sin ningún vencimiento leído; una sola lectura por PDF), solo Dermofarm (A08283624) y solo ABONO explícito.
          El abono nace como en la 52 (`NORMALIZADA`, `VALIDADA_PIO`, `PENDIENTE_REGLA_CONCILIACION`, importe
          negativo, `provenance.migracion = '56'`, `provenance.aplicacion = 'CALCULADA_SIGUIENTE_FACTURA'`,
          `proyeccion_clave IA56:`), **sin ninguna fila en `facturas_vencimientos`**;
        - rollback solo sin abonos promovidos; borra todo lo de la 56B. Ningún DML sobre datos existentes.

        Ventana (pendiente de Pio; flags apagados): `preflight_readonly.py` → `desplegar_56.py <commit> <sha256>
        <preflight.json> <salida>` (postcheck incluido: cinco funciones, tabla, tres vistas, dos triggers, nadie más
        que el propietario y aplicación vacía) → `promover_abonos.py plan <números> <plan.json>` (2.0.0, READ_ONLY: por abono, la fecha
        del cargo, las facturas, el neto y el estado, y los ya promovidos cuya aplicación cambiaría; sin nombres de
        fichero) → `promover_abonos.py aplicar` (comprueba que no se crea ningún vencimiento y que la aplicación de la
        base es la del plan; si no, revierte la tanda entera). Todo en `pruebas/auditoria_56`, con la puerta git.
        Ensayo en PG17: `test_integracion_pg17_56.py` y `test_integracion_pg17_56_despliegue.py`. Después, en commits
        aparte: la lectura por `cf_lectura` (diseño B: la migración 57, abajo), el F1 lee la vista (`ABONO_NO_DESCONTADO`), la línea de aviso
        en `revisar_noche`, la web y la 55.

        **DECISIONES DE PIO, 2026-12-23, tarde:**
        - **La 56B no se aplica sola:** una única ventana con la 56B y la **migración 57** (diseño B aprobado):
          `cf_abonos_aplicacion()` en `security invoker`, comparando `proveedor_cif = 'A08283624'` (ya normalizado desde
          la 54) sin `cf_normalizar_cif`; `EXECUTE` de esa función y `SELECT` de las tres vistas solo para `cf_lectura`,
          con su RLS (patrón de la 40); `cf_abonos_avisos` lee directamente `historial_facturas` y
          **`cf_abonos_avisos_lista()` se borra**; nada a `cf_cashflow_web`, `anon`, `authenticated` ni `cf_lector_ia`;
          el recálculo, el trigger, la RPC y la tabla de estado siguen solo del propietario. La fecha, Pio.
        - **Abonos que se promueven:** en la ventana, solo el del 17/07 (2700282621, 109,36; con la base de hoy cae
          en el cargo del 05/08 de 2001475903, neto 159,60, el cargo del banco). El del 17/11 (2500032637), cuando el
          extracto confirme el cargo del 23/12. El del 16/04 (2700279906), cuando estén guardadas las dos facturas de
          Dermofarm que faltan (`FEBRER 26\2A DESENA\DERMOFARM VTO 7.5.26 PIO.pdf` y
          `ABRIL 26\1A DESENA\DERMOFARM VTO 24.6.26 PIO.pdf`): sin ellas iría al cargo del 04/07, que no es el suyo.
          **DECISIONES DE PIO, 2026-12-28:** la ventana del 28/12 va con la opción 2 (tanda 3 solo con 2001498173,
          56B y 57, el abono del 17/07). Esas dos facturas las registra la importación de la noche por la excepción por
          sha (opción 3, en «Importación de PDF» abajo); después de que la noche las registre, tanda 4 con las dos y
          el abono del 16/04.
        - **Hecho:** la noche 28→29 registró las dos facturas. En la ventana del 2026-12-29 (Pio; evidencias en
          `C:\ControlFarmacias\evidencias_57\v2912`) se hizo la tanda 4 (2001447268 y 2001460626, `TANDA_OK`) y se
          promovieron los abonos del 16/04 y del 17/07, los dos `CALCULADA`:
          - 2700279906: cargo del 07/05 de 2001447268, neto 118,12;
          - 2700282621: cargo del 05/08 de 2001475903, neto 159,60.
        - **DECISIÓN DE PIO, 2026-12-28: el abono del 17/11 (2500032637, 31,50) no se promueve.** El extracto confirmó
          que Dermofarm cobró el 23/12 los 444,76 enteros de 2001509970: el abono no se descontó. Con la 56B antes de
          la 55 caería en una factura ya pagada. Esperado: el cargo del 13/01 de 1.018,40 (1.049,90 − 31,50),
          pendiente de confirmar con el extracto de enero. Es caso de prueba para la 55: `ABONO_NO_DESCONTADO`, el
          abono pasa al siguiente cargo pendiente.
        - **`FIJADA` en la 55 (condiciones aprobadas por Pio, 2026-12-28):**
          - `FIJADA` sale de `cf_abonos_aplicacion()`, con su fecha, sus facturas y su neto, no solo de la vista;
          - las tres vistas siguen leyendo solo de la función, nunca de `cf_abonos_aplicacion_estado`;
          - un test en PG17 de la 55 compara, abono a abono, la función y la vista, también con `FIJADA`.
          La web falla cerrado si la función y la vista no coinciden (`docs/web/CONTRATO_ABONOS_56B_57.md`).

        **Migración 57: APLICADA el 2026-12-28, desplegada por `postgres` (código del 2026-12-24; diseño B de las
        DECISIONES DE PIO del 2026-12-23).** `sql/migrations/57_cf_abonos_lectura_cf_lectura.sql`, con su rollback. Exige la 56B
        (`MIGRACION_56_AUSENTE`) y `cf_lectura`; falla cerrada con `CIF_SIN_NORMALIZAR` si alguna factura de PIO tiene
        el `proveedor_cif` distinto de su forma normalizada. Contenido:
        - `cf_abonos_aplicacion()` pasa a `security invoker`, con el cuerpo de la 56B y `f.proveedor_cif =
          'A08283624'` sin `cf_normalizar_cif` (en PG17, el mismo resultado que la 56B con el CIF escrito de varias
          formas). El recálculo (definer), su trigger y la RPC la siguen llamando como propietario;
        - `cf_abonos_avisos` lee `historial_facturas` (`ABONO_REASIGNADO`) con `security_invoker` y se borra
          `cf_abonos_avisos_lista()`;
        - `EXECUTE` de la función y `SELECT` de las tres vistas (`cf_vencimientos_con_abonos`,
          `cf_abonos_aplicacion_pendiente` y `cf_abonos_avisos`) solo para `cf_lectura`, con su RLS: lo de una farmacia
          no habilitada no aparece (con PIO fuera, ningún abono ni cargo de PIO). Nada a `cf_cashflow_web`, `anon`,
          `authenticated` ni `cf_lector_ia`; `cf_lectura` sin ninguna función security definer (regla del 2BN), sin
          permisos nuevos sobre tablas, sin poder leer ni escribir la tabla de estado ni llamar al recálculo ni a la RPC;
        - **la web** (que lee con `cf_lectura`) puede llamar a `cf_abonos_aplicacion()`: es de solo lectura (stable,
          security invoker, sin DML) y la concede el diseño B (DECISIONES DE PIO del 2026-12-23). Las tres vistas y
          esa función son lo único de la 57 que lee la web (`docs/web/CONTRATO_ABONOS_56B_57.md`). Está en la lista
          cerrada de funciones de la base que puede usar la web («Seguridad y operación», tras el acceso remoto);
        - ningún DML; no nombra el rol del sistema ni toca privilegios por defecto; idempotente;
        - rollback: vuelve exactamente al esquema de la 56B (definer, sin lectores y con `cf_abonos_avisos_lista()`),
          también con abonos promovidos; la aplicación no cambia.

        **Ventana única 56B + 57** (hecha por Pio el 2026-12-28, con los flags apagados; evidencias en
        `C:\ControlFarmacias\evidencias_57\v2812`): `pruebas/auditoria_56/preflight_readonly.py` →
        `desplegar_56.py` (con su postcheck: sin lectores) → `pruebas/auditoria_57/preflight_readonly.py precondiciones
        <salida>` (exige la 56B como la deja su postcheck, la 57 sin aplicar y el CIF normalizado) →
        `desplegar_57.py <commit> <sha256> <preflight_57.json> <salida>` (lo primero tras conectar, quien despliega
        tiene que ser `postgres`, ORDEN DE PIO del 2026-12-24: si no, `QUIEN_DESPLIEGA_NO_ES_POSTGRES` y rollback sin
        tocar nada; precondiciones y postcondiciones en la transacción; postcheck incluido: función invoker y `cf_lectura` su único beneficiario, vistas solo `SELECT` de
        `cf_lectura`, `cf_abonos_avisos_lista()` borrada, recálculo, trigger, RPC y tabla de estado sin cambios y sin
        beneficiarios, aplicación, recuentos, privilegios por defecto y huella del resto del esquema iguales que en el
        preflight) → `promover_abonos.py plan` / `aplicar` (sigue funcionando tras la 57). El postcheck de la 56 ya no
        vale tras la 57: se ejecuta solo dentro de `desplegar_56`. Si la 57 falla, rollback de la 57 y Pio decide si se
        revierte también la 56. Ensayo en PG17: `test_integracion_pg17_57.py` y `test_integracion_pg17_57_despliegue.py`
        (la ventana entera con el rol que imita al postgres de Supabase, segundo intento revertido y rollback exacto).

        Lo que sigue describe la 56 de `8272a62` y solo queda como referencia de lo que **no** se despliega: abonos de
        Dermofarm sin vencimiento impreso. La 55 es del banco F2. Exige la 52 y la 54. Ventana prevista entonces:
        `preflight_readonly.py` → `desplegar_56.py <commit> <sha256> <preflight.json> <salida>` (postcheck incluido)
        → `promover_abonos.py plan <números> <plan.json>` (READ_ONLY) → `promover_abonos.py aplicar`, todo en
        `pruebas/auditoria_56`. Reglas de 8272a62:
        - RPC `cf_ia_promover_abono_siguiente_factura(pdf_sha256, confirmaciones, actor)` (security definer, solo del
          propietario), con las comprobaciones de la 52 (documento de PIO único, sin claim ni facturas; SÍ vigente de
          Pio sobre el hash de la lectura; campos, destinatario `OK`, cuadre fiscal, fila de cashflow, `YA_EXISTE`)
          salvo dos: la lectura está en `REVISION` **solo** por `VENCIMIENTOS:AUSENTES`, sin ningún vencimiento
          leído (si no, `NO_ELEGIBLE` o `CON_VENCIMIENTO_LEIDO`), y el vencimiento sale de la base. Una sola lectura
          por PDF (`PDF_CON_VARIAS_LECTURAS`);
        - **solo Dermofarm (A08283624)** (`PROVEEDOR_NO_ADMITIDO`) y solo ABONO explícito: sentido `COBRO` y
          «abono», «devolución» o «crédito» en el literal (`TIPO_NO_ABONO`). Los demás proveedores, uno a uno, cuando
          el banco confirme cómo aplican sus abonos (DECISIÓN DE PIO, 2026-12-22);
        - **siguiente factura = la del primer vencimiento igual o posterior a la fecha del abono** (DECISIÓN DE PIO,
          2026-12-22): el mínimo `fecha_vencimiento` de las facturas `FACTURA` de Dermofarm de PIO con importe
          positivo y fecha ≥ fecha del abono. Sin ninguna: `SIN_SIGUIENTE_FACTURA`. El abono guarda un vencimiento
          `−|total|` en esa fecha con `origen_importe` y `origen_fecha` = `DERIVADO:SIGUIENTE_FACTURA` y los ids de
          las facturas de ese día;
        - (NO RIGE: la 56B no usa el nombre del fichero y R13 queda sin excepción.) **el «VTO» del nombre del
          fichero solo comprueba (EXCEPCIÓN EXPRESA A R13, DECISIÓN DE PIO, 2026-12-22):
          el nombre del fichero solo puede bloquear, nunca aporta datos.** `cf_ia_vto_del_nombre` lee un único «VTO»
          con día (`VTO 5.8.26`: la fecha tiene que ser esa) o con mes y año en castellano o catalán (`VTO MAYO 26`:
          tiene que caer en ese mes). Sin «VTO», con más de uno o ilegible: `VTO_NO_LEGIBLE`; si no coincide:
          `VTO_NO_COINCIDE`;
        - **neto del cargo de ese día** (DECISIÓN DE PIO, 2026-12-22): vencimientos de Dermofarm de PIO de esa fecha
          (facturas y abonos ya guardados) menos este abono. Un solo abono mayor que la factura se promueve marcado
          `neto_negativo` (en la factura, el vencimiento y el historial). Varios abonos contra la misma factura se
          admiten todos si el neto no queda negativo; si la suma la supera, el que la supera falla cerrado
          (`NETO_NEGATIVO_VARIOS_ABONOS`) y va a revisión. El plan aplica la misma regla dentro de la tanda;
        - el abono nace como en la 52: `NORMALIZADA`, `VALIDADA_PIO`, `PENDIENTE_REGLA_CONCILIACION`, `MERCANCIA`,
          importe negativo, `regla CONFIRMADO_POR_PIO`, `provenance.migracion = '56'`, `proyeccion_clave IA56:<id de
          la lectura>`, historial `PROMOCION_IA_56` y el documento a `NORMALIZADA` (`DOCUMENTO_PROMOVIDO_IA_56`). La
          web no necesita cambios de esquema: solo conocer el origen `DERIVADO:SIGUIENTE_FACTURA`, la marca
          `neto_negativo`, los eventos `*_IA_56` y el prefijo `IA56:`;
        - `promover_abonos.py` (plan y aplicar solo con la puerta git abierta): tandas de como mucho 5; el plan dice
          la fecha derivada, el importe y la marca de neto negativo, sin nombres de fichero; `aplicar` exige un plan
          `PLAN_OK` de menos de 3 horas, comprueba que la RPC da la fecha del plan y revierte la tanda entera ante
          cualquier error;
        - rollback solo sin abonos promovidos (`ROLLBACK_56_CON_FACTURAS_PROMOVIDAS`); no toca la 52. Ensayo en PG17:
          `test_integracion_pg17_56.py` y `test_integracion_pg17_56_despliegue.py`;
    - **aviso `PROVEEDOR_SIN_LECTOR`** (`cf_configuracion.aviso_proveedor_sin_lector`, que nace `false`):
      - el identificador `certificacion/emisor.py` (1.1.0, orden de Pio del 2026-11-28) lee la página 1 y, si en
        ella no hay ningún CIF, las siguientes; admite separadores (`F-08-173395`, `B-83.608.604`). Solo recoge CIF
        de personas jurídicas, nunca NIF de personas, y descarta la farmacia;
      - con la marca a `true`, el fallo no soportado guarda el emisor en el `lector` de la 37;
      - la noche añade a `para_revisar` el CIF, el proveedor del maestro, el layout y el motivo (`SIN_LECTOR`,
        `LECTOR_SIN_AUTORIDAD`, `EMISOR_NUEVO` o `SIN_TEXTO`), con una línea en `resumen.txt` por emisor nuevo;
      - sin IA y sin cambio de estado;
    - **`alliance-local` 1.3.3 (DECISIÓN DE PIO, 2026-11-28; CON AUTORIDAD desde el 2026-11-30, ver «Versión
      certificada actualizada»; lo que sigue describe cómo se certificó)**
      (`adaptadores/alliance_133.py`): `PACTO COMERCIAL` = `CARGO` solo si su total es positivo y `RAPPEL MENSUAL` =
      `ABONO` solo si es negativo, leídos de su fila del resumen fiscal (sentido por decisión de Pio condicionada al
      signo, como ABONOS CLUBS). No se registra: el registro es una lista explícita y elige un único lector por
      contenido, así que un segundo Alliance empataría con la 1.3.2 (`LAYOUT_AMBIGUO`) también en la ruta con
      autoridad. Por eso, al darle autoridad, la 1.3.3 sustituye a la 1.3.2 en el registro (2026-11-30).
      **Repetición fuera de línea versión contra versión** (`certificacion/repeticion.py`, para cualquier lector):
      banco 1.3.2 → 1.3.3 de 179 facturas: solo cambian esos dos conceptos (6 facturas) y la numeración de los
      movimientos posteriores; contrato 168 → **172/179**; literalidad 0.2.2 179/179. Quedan las 7 de filas no
      promovidas (lista cerrada en `test_contrato_banco_alliance.py`);
    - **emisor por reconocimiento del lector** (`certificacion/emisor_por_lector.py`, orden de Pio del 2026-11-28): si
      el texto no da un CIF y un lector registrado (también en sombra) reconoce el PDF por su contenido, el emisor es
      su proveedor y el CIF sale del maestro; nunca del nombre del fichero (R13). Lo usa el worker en el aviso, que
      sigue apagado;
    - **`cofares-local` 2.2.0 (DECISIÓN DE PIO, 2026-11-29), sin autoridad:** en `COFARES_SUMINISTROS_V1` las líneas
      `TOTAL DEVOLUCIONES`, `Serv Integral Distribución` y `Domiciliación bancaria` son opcionales y una ausente solo
      vale 0 si la factura cuadra sin ella, al céntimo (SUBTOTAL = TOTAL ALBARANES + devoluciones, columna a columna, y
      Total Bases = bases del SUBTOTAL + cargos presentes): `COFARES_LINEAS_AUSENTES_VALOR_CERO`; si no cuadra,
      `COFARES_LINEAS_AUSENTES_SIN_CUADRE`, bloqueante. Un elemento obligatorio ausente da
      `COFARES_ELEMENTO_OBLIGATORIO_AUSENTE`, bloqueante, en lugar del `StopIteration`. Repetición 2.1.0 → 2.2.0 sobre
      los 23 PDF de Cofares: solo cambian los 9 que la 2.1.0 no leía. La 5450053097, de otra cuenta de cliente (es
      de RITA; movida en Drive el 29/11), se lee pero la barrera de farmacia la rechaza
      (`FARMACIA_DOCUMENTO_NO_DEMOSTRABLE`). El contrato y la literalidad no se evalúan en Cofares: el normalizador
      multifactura solo está certificado para `alliance-local` (`ADAPTADOR_MULTIFACTURA_NO_CERTIFICADO`);
    - **`fedefarma-local` 1.3.0 (DECISIÓN DE PIO, 2026-11-29, tarde), sin autoridad.** Pio pidió una «1.1.0», pero la
      versión vigente ya era la 1.2.0, así que la siguiente es la 1.3.0. Cambios:
      - **C1:** factura de mercancía en varias páginas, solo si todas llevan impreso el mismo número de factura. Si
        no, falla cerrado con `SEGMENTO_MULTIPAGINA_NO_SOPORTADO`. `completitud_documental` admite el segmento de
        varias páginas cuando la factura lo demuestra;
      - **C2 y RE:** `TOTAL ABONAMENTS`, `BONIFICACIO PAGAMENT`, `CONDICIO OPERATIVA` y `RECARREC EQUIVALENCIA` son
        opcionales. Una línea ausente solo vale 0 si la factura cuadra sin ella, columna a columna y al céntimo
        (`FEDEFARMA_LINEAS_AUSENTES_VALOR_CERO`); si no, `FEDEFARMA_LINEAS_AUSENTES_SIN_CUADRE`, bloqueante;
      - **C3:** el número de factura se toma tal como está impreso, con el sufijo `-NVE`. Como el resumen lo lista
        sin el sufijo, ese cruce interno no se declara (falla cerrado). El sufijo solo se quita para cruzar con
        Fedicom;
      - **C4:** se admite la serie CF. Su sección «ABONAMENTS AL COMPTE FINANCER» del resumen se concilia aparte. La
        retención del capital social sigue la regla de Pio (19 % de los intereses, con el signo contrario, fuera del
        cuadre del IVA, en `otros_total`); si no la cumple, `FEDEFARMA_RETENCION_CAPITAL_FUERA_DE_REGLA`, bloqueante;
      - **elemento obligatorio ausente:** da `FEDEFARMA_ELEMENTO_OBLIGATORIO_AUSENTE`, bloqueante, en lugar de
        `KeyError`/`StopIteration`. Una factura fallida ya no tumba el documento;
      - **otros arreglos:** todos los vencimientos bajo VENCIMENTS, no solo el primero, y las 5 columnas del detalle
        de abonaments contadas desde el final de la fila, porque la descripción puede llevar números;
      - **repetición 1.2.0 → 1.3.0 sobre los 58 PDF:**
        - los 30 que la 1.2.0 ya trataba sin excepción (5 leídos y 25 no reconocidos) salen **iguales**;
        - de los 28 en que caía, **27 se leen completos** y 1 falla cerrado: la VN2605-0001387-NVE, a cero y sin
          cuadro fiscal;
        - las 56 lecturas AUTO_OK de la IA coinciden con la 1.3.0 en fecha, total, tramos y vencimientos.
      - El contrato y la literalidad no se evalúan en Fedefarma (`ADAPTADOR_MULTIFACTURA_NO_CERTIFICADO`);
    - **`fedefarma-local` 1.3.1 (DECISIÓN DE PIO, 2026-11-29, tarde), sin autoridad:**
      - **reconocimiento:** se reconoce la decena de mercancía sin «DETALL ABONAMENTS» y la factura suelta sin página
        de resumen. Las señales y su puntuación no cambian, solo la condición;
      - **variantes de servicio:**
        - sin «DATA IMPRESIO»: dos fechas e importes impresos con tres decimales, que solo se leen así en esa
          variante y conservan su literal;
        - en dos páginas con «TOTFACT»;
      - **repetición 1.3.0 → 1.3.1 sobre los 60 PDF de Fedefarma del espejo:**
        - los 33 que ya se leían salen iguales;
        - de los 27 restantes, 25 se leen con todos sus controles OK, entre ellos VN2605-0003814 y VN2605-0004590;
        - la VN2605-0006519 (castellano, otra titular) no se reconoce: falla cerrado;
        - una copia sin el detalle de abonaments que anuncia su total falla cerrado con
          `FEDEFARMA_ELEMENTO_OBLIGATORIO_AUSENTE`;
        - banco de la IA, 56/56;
      - **copias:** 92 lecturas de 79 facturas distintas; 13 son copias de una factura que está en otro PDF;
      - **duplicados:** la regla es la **identidad económica de la RPC de persistencia** (migraciones 15, 26 y 28;
        confirmada por Pio el 2026-11-29), no R9. Su demostración con las 13 copias, cuando exista el normalizador
        genérico, es **condición para la autoridad de Fedefarma**, no para el lector. **Demostrada el 2026-11-30 en
        PostgreSQL 17 local con la migración 45 (sin desplegar)**: los 57 PDF normalizables (91 lecturas) dejan 78
        facturas distintas, cada una una sola vez (78 `PERSISTIDAS` y 13 `DUPLICADAS`, ningún `REQUIERE_REVISION`);
        la 79.ª, VN2605-0001387-NVE a cero, falla cerrada antes de la RPC
        (`test_integracion_pg17_identidad_fedefarma.py`). Sin la 45, las decenas no llegan a la identidad
        (`INVENTARIO_INCOMPLETO`). La autoridad de Fedefarma sigue siendo decisión de Pio;
    - **`hefame-local` 1.3.0 registrado en sombra**, como Suavinex: el puente lo compara sin errores, sin autoridad,
      y el maestro lo marca `SOMBRA`;
  - orden de lectores: HEFAME y después Cofares, Suavinex, Fedefarma, Dermofarm, Pierre Fabre, Kenvue y Ecoceutics;
  - **decisiones del Paso 0 (Pio, 2026-11-27):**
    - redondeo documental de albaranes + movimientos frente al total: `mín(0,01 × filas; 0,50)`;
    - la migración 42 corrige `tipo_documento` también en las facturas ya persistidas, con aviso a la web;
  - **Paso 0a (2026-11-27):** verificador de literalidad `src/facturas/certificacion/literalidad.py` (pypdf). Es
    independiente del lector y **no está enchufado** a la noche ni a la persistencia;
    - **versión 0.2.0 (aprobada por Pio, 2026-11-27):** cada literal se ancla a su fila o bloque (la banda de
      `bbox_fila` ∪ `bbox`; el texto vertical, por su franja), y la fila entera que vio el lector tiene que estar
      en esa posición;
    - **versión 0.2.1 (Pio, 2026-11-27, con el banco de Suavinex):** recoge los ajustes de HEFAME:
      - una tirada de pypdf sin desplazamiento propio cuenta en su posición calculada y en la heredada de la anterior;
      - una tirada entera corta cuenta como trozo.

      Añade:
      - un trozo corto pegado al borde de una tirada, solo en los extremos de la fila;
      - búsqueda con vuelta atrás.

      Alliance, HEFAME y Suavinex vuelven a pasar el banco con ella;
    - **versión 0.2.2 (Pio, 2026-11-28):** el cargo cooperativo H1 de HEFAME entra en la lista cerrada de reglas
      derivadas. El verificador no usa el cálculo del lector:
      - lee con pypdf la única fila «Desglose importes pedidos» de la página 1;
      - le resta el detalle (albaranes, abonos por devolución y `APROAFA`, verificados uno a uno como literales);
      - exige 80,00 de base S.R. y 0 en RE y No., la factura de fin de mes y un solo cargo.

      Si falla cualquiera de esas condiciones, el campo es `NO_LITERAL`. HEFAME pasa a 16/16; Alliance (179/179),
      sus mutaciones y Suavinex no cambian;
  - la lista cerrada de reglas derivadas contiene R14 y H1 (desde la 0.2.2), `DERIVADO:LECTOR` (desde la 0.3.0,
    2026-11-30) y `DERIVADO:SUMA` (desde la 0.4.0, 2026-11-30, con cada sumando anclado en su fila); la de
    decisiones de Pio, D1, el tipo por el signo del total (desde la 0.3.0);
  - hasta que cada uno se certifique y Pio le dé autoridad, sigue vigente todo lo anterior: ningún lector distinto
    de `alliance-local` 1.3.5 (desde el 2026-12-07; antes, la 1.3.4 desde el 2026-12-02, la 1.3.3 desde el 2026-11-30 y
    la 1.3.2) y de `cofares-local` 2.2.2 (desde el 2026-12-10; antes, la 2.2.1: ruta manual desde el 2026-12-08 y
    automática desde el 2026-12-09) tiene autoridad.
- Shadow conserva siempre la salida oficial; `adaptadores_productivos()` es un alias
  de compatibilidad y su nombre no concede autoridad.
- Solo Guimerà declara backend con OCR local. El resto usa PDFium nativo salvo que
  el contrato cambie y se certifique.
- SAFA no tiene extractor local propio y Beiersdorf está sin extractor
  implementado. `CONFIRMADO POR CÓDIGO`, 2026-09-24.

## Reglas confirmadas por proveedor

| Proveedor | Regla vigente confirmada |
|---|---|
| Alliance / Cencora | Conserva tablas y secciones documentales `CARGOS`/`ABONOS`, fiscalidad, vencimientos y relaciones 1:1 inequívocas sin fusionar objetos. `SERVICIO BASICO` y `CONDIC. COMERCIAL` son `CARGO` solo por decisión funcional explícita de Pio. `ABONOS CLUBS` es `ABONO` **solo si el importe de la fila es negativo** (DECISIÓN DE PIO, 2026-11-24; adaptador 1.3.2, y la 1.3.3 lo hereda), con el literal en el adaptador y después de la sección y de las relaciones documentales, que prevalecen; con importe positivo o nulo queda indeterminado. Fuera de esas pruebas, el sentido queda indeterminado. |
| FEDEFARMA | `Total abonaments (consultar detalls)` se clasifica como `DEVOLUCION_MERCANCIA` sin derivar por ello el sentido. La cuota mensual de servicios cooperativos es `CONDICION_COOPERATIVA`; textos meramente registrales no crean movimientos. Conserva facturas internas segmentadas. |
| HEFAME | Declara controles documentales entre detalle, pedidos, servicios operativos, fiscalidad, total y vencimiento. Una diferencia solo produce resultado de control; no crea explicaciones ni movimientos, salvo estas dos decisiones funcionales explícitas de Pio (2026-11-18, `pruebas/auditoria_hefame/DISENO.md` §0): el desfase de 80,00 de base S.R. de la factura de fin de mes es el **cargo cooperativo HEFAME**, fijo cada mes (H1), y `APROAFA` (aportación a la Asociación para la Promoción de la Asistencia Farmacéutica en España) es `CARGO` (H2). Un desfase distinto de 80,00, en otra clase, negativo o fuera del fin de mes, y un `APROAFA` negativo, fallan cerrados (H6, H7). Decisiones de Pio del 2026-11-19: `Resumen Liquidaciones Comerciales` son pequeños descuentos sobre especialidad (IVA 4 %, base S.R.) y son `ABONO` (H3); los números de 9 dígitos que empiezan por `91` son albaranes normales que Farmatic registra con numeración interna `Q…`/`R…`, y casan por numeración interna, importe y fecha con candidato único, como R15b (H4). Decisión de Pio del 2026-11-27 (FACTURAS-0, F0-4): el recargo de equivalencia de la base «No.» es el **5,2 %** (el 1,2 % anterior de `hefame_economia.py` era un defecto, corregido en `hefame-local` 1.3.0). Control de la página 2: **0,01 por componente** en lo que el lector recalcula y **exacto** en lo impreso (totales impresos por clase = `Total Factura` = Σ vencimientos impresos). Conciliación HEFAME: número comparado **sin ceros a la izquierda** (solo si ambos son numéricos), ventana de fechas de **0 a +4 días** (Farmatic igual o posterior; fuera de ella no se casa aunque el número coincida), tolerancia de **0,01 por fila** (lo que la supere va a `DIFERENCIA`), y los internos `Q…`/`R…` y los `91…` solo con **candidato único**; la tolerancia de la factura sigue siendo R11 (decisiones de Pio del 2026-11-27, `pruebas/auditoria_facturas0/DISENO.md` §6). Decisión de Pio del 2026-11-28 (F0-14): también casan los formatos de Farmatic `0` + 6 últimos dígitos + `01nnn` y número + `/001`, con el **mismo importe** y fecha de Farmatic de **0 a +1 días**, candidato único (`NO IMPLEMENTADO` en la conciliación productiva, como el resto de la ruta F0-7). **`hefame-local` 1.3.0 implementado solo en local** (2026-11-27, `pruebas/auditoria_hefame/DISENO.md` §4b), con todas estas decisiones: lee las 16 facturas del espejo con los tres cuadres OK. Sin migración, sin enchufar a la noche y **la autoridad productiva de `hefame-local` sigue desactivada**. **Albaranes de formulación (DECISIÓN DE PIO, 2026-12-02):** los albaranes de HEFAME de la **serie 9146** son de formulación, se dan de alta **a mano** y su **coste igual al PVP es correcto**. No marcarlos como sospechosos. |
| COFARES | La elegibilidad local exige documento monopágina, segmentación determinista, filas completas y únicas, columnas inequívocas y evidencia integral. El sentido literal ausente no se infiere. El descuento por pronto pago sigue como gap funcional. |
| Guimerà | Dispone de adaptadores OCR actual e histórico; el OCR solo se reintenta ante `PENDIENTE_OCR`. El routing no usa filename ni hash. |
| DERMOFARM | Conserva evidencia y no inventa importes. **Abonos (DECISIONES DE PIO, 2026-12-22; 56B PREPARADA, NO APLICADA, 2026-12-23):** un abono de Dermofarm no tiene vencimiento propio, porque se resta del siguiente cargo que se paga. Se guarda con su fecha y su importe, y una función de la base calcula en cada lectura de qué cargo se resta (el primero pendiente con vencimiento igual o posterior a la fecha del abono); queda fijado cuando el banco confirma el cargo neto. El nombre del fichero no se usa. La 56 de `8272a62` (fecha fija `DERIVADO:SIGUIENTE_FACTURA` y «VTO» del nombre) está EN REDISEÑO, NO DESPLEGAR: ver la migración 56 en la persistencia de lecturas IA. |
| Suavinex | Conserva cuota IVA+RE agregada, vencimiento y punto verde documentados. Cualquier regla de albarán único debe ser explícita, nunca inferida. **`suavinex-local` 1.0.0 implementado solo en local** (2026-11-27, FACTURAS-0, `pruebas/auditoria_suavinex/DISENO.md`): facturas y abonos (rectificativas) por número impreso y paginación; punto verde informativo; el importe por albarán no está impreso (suma de líneas, dato derivado); Σ líneas = bruto con el redondeo documental F0-8. Banco de 26 documentos: 26/26 iguales a la verdad escrita a mano y con los cuadres OK; literalidad 24/26 (3 filas partidas por pdfium, explicadas). **`suavinex-local` 1.1.0 (decisión de Pio, 2026-11-28, F0-12):** recoge la «Su Referencia: O-…» de cada albarán (falla cerrado si la etiqueta está y el valor no es legible) y está **registrado en sombra** en `REGISTRO_ADAPTADORES_LOCALES` en lugar de `suavinex-historico-local`, **retirado** con su texto fijo de datos personales; completitud `COBERTURA_PARCIAL_FAIL_CLOSED`. **Sin migración, sin noche y sin autoridad productiva.** Conciliación (decisión de Pio, 2026-11-28, F0-13): primero la referencia `O-…` normalizada (mayúsculas, sin `O`, sin guion y sin ceros a la izquierda, en los dos lados) como número a ±15 días; sin referencia que case, por importe con candidato único entre −3 y +10 días respecto a la factura; 0,05 por línea y R11. La referencia es el pedido de la farmacia y se repite entre facturas: la simulación solo la casa con importe dentro de 0,05 y candidato único (lectura confirmada por Pio el 2026-11-28: nunca da `DIFERENCIA`). `NO IMPLEMENTADO` en la conciliación productiva. |
| Ecoceutics, Eports, Logista Pharma, L'Oréal, Moretti y Totalcare | Existen adaptadores locales basados en layouts certificados del corpus. Su presencia no autoriza generalizar a layouts no certificados ni inferir naturaleza o sentido solo por proveedor. |
| HPlus Consumo / Gas Casa / Pierre Fabre | Las clasificaciones y relaciones deben salir del contenido visible y de reglas aprobadas; el proveedor por sí solo no determina naturaleza, conciliación ni sentido. HPlus Consumo se muestra en la web como HEFAME, solo como nombre comercial y solo con el CIF `F30004444`; `B30462451` (ARTICULOS DE CONSUMO INTERHOGAR) con su nombre (decisiones de Pio, 2026-11-22 y 2026-12-14; ver R9 en «Persistencia y conciliación»). **Gas de casa (DECISIÓN DE PIO, 2026-12-22):** es gasto de PIO hasta septiembre de 2026; desde octubre de 2026 ya no hay facturas a nombre de PIO. |

## Persistencia y conciliación

- Reglas aprobadas por Pio para la migración 17 (Hito 2AR, 2026-09-25;
  `CONFIRMADO POR TEST` en PostgreSQL 17 local y `CONFIRMADO EN PRODUCCIÓN`,
  desplegada en el Hito 2AS el 2026-09-25):
  - **R1 replay idempotente:** nunca deja claim, lock ni estado intermedio. Libera
    el claim del llamante, restaura `estado_lectura`/`estado_persistencia` al
    estado final de la ejecución original, registra
    `NORMALIZACION_REPLAY_IDEMPOTENTE` y no crea ni modifica facturas. Aplica a la
    RPC multifactura y a `cf_persistir_normalizacion`. Un fallo repetido con la
    misma clave y claim vigente cuenta como intento nuevo (clave derivada
    `:intento:<n>`); sin claim es retransmisión y no cambia nada.
  - **R2 proveedor no soportado:** clase `NO_SOPORTADO` → estado
    `PROVEEDOR_NO_SOPORTADO`, no reclamable, no cuenta como `ERROR` ni consume
    intentos. Solo vuelve a la cola con `cf_solicitar_reprocesado`.
  - **R3 errores persistentes:** `DEFECTO_DOCUMENTO`/`TRANSITORIO` incrementan
    `intentos_fallo_normalizacion`; por debajo del máximo → `ERROR` con
    `proximo_reintento_at` (1 h, 6 h, 24 h); al alcanzar el máximo (4, decisión
    de Pio en 2AS) → `REVISION`.
    Parámetros en `cf_configuracion` (`normalizacion_max_intentos`,
    `normalizacion_backoff`). El reprocesado explícito reinicia el contador.
  - **R4 ordering:** sin cambios. El selector ya excluye todo estado distinto de
    `PENDIENTE`/`ERROR` y los backoff futuros; la migración 17 no redefine el claim.
  - Clasificación de motivos: `runtime_supabase/clasificacion_fallos.py`; un motivo
    desconocido es `TRANSITORIO`, nunca `NO_SOPORTADO`.
- **Migración 37: defectos de extracción directos a `REVISION`** (DECISIONES DE PIO D1–D7, 2026-11-15, 2026-11-18
  y 2026-11-19; diseño en `pruebas/auditoria_37/DISENO.md`). `CONFIRMADO POR TEST` en PostgreSQL 17 local y
  **desplegada en producción** en el 37-D, 2026-11-21, con confirmación explícita de Pio (`APLICADA`, postcheck por
  fila OK; ver ESTADO_ACTUAL). Rige la R3 revisada.
  - **R3 revisada (con la 37 en la BD):** `DEFECTO_DOCUMENTO` suma un intento (D4) y pasa a `REVISION` en el
    primer fallo, sin espera; el historial lo marca con `regla: DEFECTO_DIRECTO_A_REVISION`. `TRANSITORIO` y
    `NO_SOPORTADO`, sin cambios. Sin la 37 rige la R3 de la 17.
  - **Motivos (D5):** lista A, de extracción (15 motivos y el código `ErrorCompletitudDocumental`), y lista B, de
    identidad de farmacia (`FARMACIA_DOCUMENTO_NO_DEMOSTRABLE`, `FARMACIA_DOCUMENTO_CONTRADICTORIA` y el código
    `ErrorFarmaciaDocumental`): `DEFECTO_DOCUMENTO`. Lista C, de almacenamiento (`SHA256_NO_COINCIDE`,
    `SHA256_REGISTRADO_INVALIDO`, `OBJETO_STORAGE_VACIO`, `DOCUMENTO_RECLAMADO_NO_LOCALIZADO`,
    `RUTA_STORAGE_NO_COINCIDE_CON_CLAIM`, `RUTA_STORAGE_NO_SEGURA`): `TRANSITORIO`, con reintentos y espera. Un
    motivo nuevo solo pasa a defecto con una decisión de Pio.
  - **Lector (D2, D6):** columna `normalizacion_ejecuciones.lector` (adaptador, versión y layout del extractor
    autorizado; layout null si el fallo es anterior a reconocerlo; null en las ejecuciones anteriores a la 37). Llega
    por un 8.º parámetro `p_lector` de `cf_registrar_fallo_normalizacion`. La firma de 7 parámetros se conserva y
    llama a la de 8 con el lector null.
  - **El código usa el 8.º parámetro solo si detecta la 37** con una sesión de solo lectura (catálogo:
    `lectura_readonly.defectos_37_en_bd`), como R20; sin ella, la llamada de 7 parámetros de siempre.
  - **Reprocesado:** un documento en `REVISION` por defecto solo vuelve a la cola con `cf_solicitar_reprocesado`,
    acción de Pio, cuando cambie el lector (§3 del diseño). Nunca automático. Los 22 en `REVISION` de antes de la
    37 esperan a ese cambio (D3).
  - **AUTORIZACIÓN EXPRESA DE PIO (2026-11-19, D7):** nombrar el rol del sistema **solo** en
    `sql/migrations/37_cf_defectos_directos_a_revision.sql` y su rollback, para el EXECUTE de la firma nueva.
    `desplegar_37.py` lo comprueba sin nombrarlo (mismos beneficiarios que la firma de 7 parámetros y nada para
    anon, authenticated ni PUBLIC). Tests, scripts y documentación no lo nombran; cualquier otro fichero,
    autorización nueva.
- Reglas aprobadas por Pio para la migración 18 (Hito 2AV, 2026-09-25;
  `CONFIRMADO POR TEST` en PostgreSQL 17 local y `CONFIRMADO EN PRODUCCIÓN`,
  desplegada en el Hito 2AW el 2026-09-28; primera conciliación manual one-shot
  productiva en el Hito 2AT rev2, 2026-10-06, ver `ESTADO_ACTUAL.md`):
  - **R5 claim manual de conciliación:** `p_modo_ejecucion` `AUTOMATICO` o
    `MANUAL_ONE_SHOT`. `MANUAL_ONE_SHOT` solo omite `conciliacion_automatica`;
    selector y ordering idénticos a la migración 14; como máximo 1 factura; sin
    preselección. Envoltorio `cf_reclamar_factura_conciliacion_manual_one_shot`.
  - **R6 cierre atómico:** `cf_persistir_conciliacion` escribe cabecera, detalles,
    `es_actual`, estado de factura, liberación del lock e historial en una
    transacción, con clave idempotente
    `conciliacion:{factura}:{disparador}:{sha256 del resultado}`. Replay: no
    duplica, libera el claim del llamante, restaura el estado y registra
    `CONCILIACION_REPLAY_IDEMPOTENTE`.
  - **R7 fallos con backoff:** `cf_registrar_fallo_conciliacion`; 4 intentos con
    1 h / 6 h / 24 h (`cf_configuracion.conciliacion_max_intentos`,
    `conciliacion_backoff`); el 4.º pasa a `REVISION_CONCILIACION`, no
    reclamable. Solo vuelve con `cf_solicitar_reintento_conciliacion`, que
    reinicia el presupuesto; un éxito lo pone a 0.
  - **D-A (2AW) DIFERENCIA con backoff:** un resultado distinto de
    `CONCILIADA` consume intento con el mismo contador y backoff que los fallos
    (clase `DIFERENCIA`); al 4.º, `REVISION_CONCILIACION`. La cola no se
    bloquea: el siguiente claim toma el n.º 2.
  - **D-B (2AW):** `cf_solicitar_reintento_conciliacion` solo con EXECUTE para
    `service_role` (retirado a authenticated, como `cf_solicitar_reprocesado`).
  - **D-C (2AW):** tolerancia sin cambios (0,05).
  - **R8 provenance:** disparador `MANUAL_ONE_SHOT` en la ruta manual y
    `AUTOMATICO` en la automática, validado contra el modo del claim.
  - **R9 `id_proveedor` tolerante:** solo en la comparación de
    `buscar_candidato_albaran` (trim y ceros a la izquierda: `'2' == '0002' == '0002 '`);
    los literales se conservan.
    **Decisión de Pio (2026-11-08):** fuera de `buscar_candidato_albaran` y de los usos aprobados en R17, R18 y
    R19, la R9 solo se permite como uso de LECTURA para mostrar en la web (agrupar proveedores sin CIF y detectar posibles duplicados en Farmatic).
    Sin efecto en datos ni en conciliaciones: no escribe, no cambia literales ni decide casamientos.
    **Ampliación (DECISIÓN DE PIO, 2026-11-10, 2BS):** la web puede usar la R9 para CUALQUIER presentación de
    solo lectura: por ejemplo, agrupar proveedores sin CIF, avisar de duplicados en Farmatic o mostrar notas
    como «ECO360 = Alliance». **Nunca** para decidir casamientos ni para cambiar datos.
    **Presentaciones de la web (DECISIONES DE PIO, 2026-11-22; la web ya las aplica):**
    - **HPLUS CONSUMO = HEFAME** solo como nombre comercial en la web: son bolsas de papel compradas a Hefame. No
      cambia el motor, la extracción, la normalización ni la conciliación, y no autoriza a casar documentos de uno
      con albaranes del otro. **Acotada (DECISIÓN DE PIO, 2026-12-14):** solo cuando el CIF es `F30004444`. El CIF
      `B30462451` (ARTICULOS DE CONSUMO INTERHOGAR) se muestra con su propio nombre, nunca como HEFAME.
    - **Nombre comercial por CIF (2026-12-14):** si el documento tiene CIF, el nombre que muestra la web sale del
      CIF, por encima del literal del proveedor y del nombre del PDF. Solo presentación: no cambia datos, identidad,
      extracción ni conciliación (R13: el nombre del archivo nunca es fuente de ningún dato; sin CIF, el nombre del
      PDF tampoco es dato de proveedor).
    - **COFARES 5460017198 en la web (2026-12-14):** el sentido sigue la regla general (el sentido no documentado no
      se infiere y no suma); no se cambia por presentación. La web solo muestra su CIF `A80904576` como dato derivado
      y una etiqueta gris «Tipo no impreso (migración 47)» (ver R14, migración 47).
    - **Decisión 6A:** los albaranes de Farmatic de PIO con proveedor `4.- FFARMACIA RITA` son traspasos entre
      farmacias, sin factura. La web los muestra aparte y **nunca como alerta** (por ejemplo, de albarán sin
      factura). No cambia la conciliación ni habilita a RITA: siguen siendo albaranes de PIO.
- Reglas aprobadas por Pio en el Hito 2AZ (2026-10-06/07; `CONFIRMADO POR TEST` en
  PostgreSQL 17 local; migración 20 `CONFIRMADO EN PRODUCCIÓN`, desplegada en el
  Hito 2AZ-D el 2026-10-08; diseño en
  `pruebas/auditoria_2az/DISENO.md`):
  - **R10 tipos de pedido Alliance** (adaptador 1.3.0; **1.3.1** desde el 2026-11-14):
    - Mercancía (se promueve; la prueba de recepción es el cruce con
      `Supabase.albaranes`): `DIRECTO`, `ENCARGO VACUNAS`, `MIS RESERVAS`,
      `TELEVENTA 2`, `COSTO TELEVENTA` y `SERVICIO COVID19`, además de los ya
      certificados.
    - **Ampliación (DECISIÓN DE PIO, 2026-11-14; adaptador 1.3.1):** `ENCARGO` a secas (literal exacto) es
      mercancía en el bloque CARGOS (caso 08012619 / 08D50803). En ABONOS no está certificado. Banco Alliance
      completo 1.3.0 frente a 1.3.1: solo cambian las filas `ENCARGO` (08D50803 en 08012619 y 08E58484 en 08016545);
      diseño y evidencias en `pruebas/auditoria_encargo/DISENO.md`. Los documentos ya persistidos no se vuelven a
      normalizar: el camino es R12, con confirmación de Pio por factura.
    - `ECOCEUTICS` en el bloque ABONOS → ABONO (resta).
    - Filas de importe 0,00 → informativas: se registran, no se promueven y no
      bloquean.
    - Cualquier otro tipo falla cerrado con motivo `TIPO_PEDIDO_NO_CERTIFICADO` y el
      literal (D8).
    - **alliance-local 1.3.4 (DECISIONES DE PIO, 2026-11-30; tarea 7). CON AUTORIDAD del 2026-12-02 al 2026-12-07
      (DECISIÓN DE PIO): sustituyó a la 1.3.3 en el registro y en la tupla de autoridad; desde el 2026-12-07 la
      sustituye la 1.3.5 (debajo). Hasta el 2026-12-02, en sombra, fuera del registro y sin autoridad:**
      - `NORMAL`, `DEVOL. MASIVAS`, `PEDIDO ALVITA`, `CANJE DEVOL.` y `RECOGE CLIENTE` en CARGOS → albarán de
        mercancía (CARGO); los 10 del banco están en Farmatic con el mismo número e importe;
      - `CARGO/ABONO DIRECT` y `NORMAL ACUSTICO` en ABONOS → abono sin albarán (ABONO): entra en el total documental
        y queda «sin albarán, no aplica» en la conciliación, con motivo, pendiente de emparejar con devoluciones;
      - `CARGO/ABONO DIRECT` en CARGOS (el cargo de 1,82 de 08P10111) → cargo sin albarán, con motivo;
      - **desglose:** si las filas sin albarán de un mismo concepto y tipo de pedido suman EXACTAMENTE, al céntimo,
        un único concepto del resumen fiscal del mismo documento (mismo sentido, sin relación 1:1), son su desglose y
        se cuentan una sola vez, por el concepto (ABONOS CLUBS en 08014713, 08001115 y 08006123). A 0,50 o menos sin
        ser exacto, o con más de un concepto, REVISION (incidencia bloqueante);
      - banco de 179 con la 1.3.4: contrato 179/179 (1.3.3: 172) y literalidad 179/179; ninguna que cumplía deja de
        cumplir. Repetición contra la 1.3.3 con `certificacion/repeticion.py`. Desde el 2026-12-02 el banco tiene 183
        facturas: 182 en el contrato (08014334, tipo de pedido `DIRECTO`, falla cerrado) y 183 en literalidad;
      - 08A52296: la conciliación vigente ya elige 08A52296A (letra final, importe exacto y misma fecha; el exacto de
        2020 queda fuera de la ventana de ±15 días), sin cambios de código.
    - **alliance-local 1.3.5 (DECISIÓN DE PIO, 2026-12-04). CON AUTORIDAD desde el 2026-12-07 (DECISIÓN DE PIO):
      sustituye a la 1.3.4 en el registro y en la tupla de autoridad, en el mismo commit.** Igual que la 1.3.4 salvo:
      - **`DIRECTO` en ABONOS → abono sin albarán, como `CARGO/ABONO DIRECT`** (mismo motivo, «sin albarán, no
        aplica»). Caso: 08014334 (08E12691, −67,51, y 08E12692, −38,67);
      - `DIRECTO` en CARGOS ya era albarán de mercancía y no cambia; con el sentido o el signo no coherentes, la fila
        sigue sin promover (falla cerrado);
      - banco de 183: contrato 183/183 y literalidad 183/183; en la repetición contra la 1.3.4 solo cambia 08014334
        (orden de Pio del 2026-12-07).
  - **R11 tolerancia de conciliación:** `máx(suelo; mín(por_albarán × n; tope))`,
    con suelo 0,05, por_albarán 0,01, tope 0,50 y n = albaranes casados.
    - Parámetros en `cf_configuracion`, con check.
    - Misma regla en la ruta manual y en la automática.
    - `cf_persistir_conciliacion` la valida y la registra en
      `conciliaciones.provenance.tolerancia_regla`.
    - La elegibilidad (control documental, 0,05) no cambia.
  - **R12 enriquecimiento** (`cf_enriquecer_factura`): camino propio, NO
    reprocesado.
    - Solo facturas `PENDIENTE_CONCILIAR`, mismo documento y SHA e identidad
      económica idéntica.
    - Solo añade albaranes y movimientos (movimientos solo en MIXTA) y rellena
      importes de vencimiento NULL; nunca sobrescribe.
    - Idempotente por clave (replay sin escrituras), con provenance e historial
      `FACTURA_ENRIQUECIDA`.
  - **R13:** el nombre del archivo nunca es fuente ni control de ningún dato
    (tampoco vencimientos). La excepción que preveía la 56 de `8272a62` (el «VTO» del nombre comprobaba la fecha de
    los abonos de Dermofarm) **no rige**: esa 56 está EN REDISEÑO, NO DESPLEGAR, y la 56B no usa el nombre del fichero
    (DECISIÓN DE PIO, 2026-12-22, noche).
  - **R14 vencimientos Alliance:** en la hoja de totales de cada factura, con
    exactamente una fecha de vencimiento y el TOTAL FACTURA legible en esa hoja, el
    importe del vencimiento es ese total. Si hay más de una fecha o el total no es
    legible, queda sin importe e incidencia.
    **Migración 47 (DECISIÓN DE PIO, 2026-12-09; `3b196c8`, desplegada en producción el 2026-12-10, APLICADA y
    postcheck por fila OK, con la confirmación explícita de Pio):** R14 aplicada en producción
    a los 8 vencimientos únicos sin importe ya persistidos (7 de Alliance: 08007969, 08007970, 08007972, 08007973,
    08009277, 08009278 y 08009279; y la Cofares 5460017198): importe = total de la factura, con su procedencia R14
    (`origen_autoridad` `MIGRACION_47_DECISION_PIO`) y `origen_importe` `DERIVADO:R14`; y 5460017198 pasa de `OTRO` a
    `FACTURA` en la columna `tipo_documento` (`datos_extraidos` no se toca). Lista cerrada por id, número, sha, fecha y
    literal del vencimiento; con cualquier diferencia, no se aplica nada. Historial por fila. El rollback solo deshace
    lo que sigue igual; volver a aplicarla tras un rollback exige una migración nueva. 5460017198 queda como `FACTURA`
    en la columna y como rectificativa en `datos_extraidos` (DECISIÓN DE PIO, 2026-12-10: su vencimiento ya pasó y no
    afecta al cashflow).
  - **D11 emparejamiento:** sin número de albarán exacto solo se admite casar por
    PUC (tolerancia de importe actual y candidato único). Casar por PVP sin número
    exacto queda prohibido.
- Reglas aprobadas por Pio en el Hito 2BA (2026-10-08/09; `CONFIRMADO POR TEST` en
  PostgreSQL 17 local; migración 21 `CONFIRMADO EN PRODUCCIÓN`, desplegada en el Hito 2BA-D el
  2026-10-19). Código en
  `runtime_supabase/conciliacion.py` (`clasificar_numero_albaran`,
  `buscar_candidato_albaran`, `buscar_albaranes_factura`) y
  `sql/migrations/21_cf_exclusividad_albaranes.sql`:
  - **R15 exclusividad de albaranes** (corrige D12):
    - un albarán de Farmatic (farmacia, IdContador) justifica como máximo una línea de
      una conciliación vigente;
    - BD: tabla `conciliacion_albaranes_reservados` (clave primaria farmacia +
      IdContador), escrita solo por `cf_persistir_conciliacion`; `service_role` solo
      `SELECT`. Rechazo `ALBARAN_YA_CONCILIADO:<farmacia>:<IdContador>` si dos líneas
      del resultado comparten albarán o si está reservado por otra factura. Un nuevo
      intento de la misma factura reutiliza sus albaranes y las reservas pasan a la
      conciliación vigente. La carga inicial toma las conciliaciones vigentes; si dos
      comparten albarán, la migración aborta (falla cerrado);
    - Python: salta los albaranes reservados por otras facturas; dentro de una factura
      un albarán solo justifica una línea y se resuelven primero las líneas con
      coincidencia de número; si la línea solo encuentra un albarán ocupado, estado
      `ALBARAN_YA_CONCILIADO`;
    - opción 2: nunca se toma por importe un albarán cuyo número es exactamente el de
      una línea documental de otra factura (sin filtro de fecha ni de farmacia: más
      números = más conservador). Por número sí.
  - **R15b Alliance sin coincidencia de número:** solo casa por importe (PUC) con
    numeración interna de Farmatic (letra + 6 dígitos + `/` + año, p. ej.
    `Q039904/2026`). Cualquier otro número (formato Alliance distinto, SAFA de 12
    dígitos…) falla cerrado con estado `NUMERO_PROVEEDOR_DISTINTO`.
  - **R15c ventanas de fecha:** ±15 días con coincidencia de número; ±3 días sin ella
    (solo PUC, D11 se mantiene).
  - **R16 elegibilidad con tolerancia proporcional:**
    `cf_evaluar_elegibilidad_conciliacion` usa la regla de R11 con n = líneas sumadas
    (albaranes con importe + movimientos) en todas sus comparaciones. Sustituye a la
    tolerancia fija 0,05 de la elegibilidad.
  - **Reglas de numeración** (decisiones de Pio; `clase_numero` en la provenance de
    cada detalle):
    - `EXACTA`: mismo número normalizado;
    - `LETRA_FINAL` (solo Alliance): `08` + letra + 5 dígitos con una letra final
      sobre el número documental (`08C52171A` = `08C52171`);
    - `FINAL_DOCUMENTAL` (cualquier proveedor): número de Farmatic de 8 o más dígitos
      que es el final del documental (Logista `9319977575` ↔ `19977575`);
    - estas tres cuentan como coincidencia de número: ventana ±15, PUC o PVP y
      preferencia sobre las coincidencias solo por importe;
    - el número exacto se impone a la letra final y al final del documental;
    - varias coincidencias por letra final o final del documental que el importe no
      separa → no casa (la fecha no desempata);
    - `INTERNO`: numeración interna de Farmatic (ver R15b), casa por PUC a ±3 días;
    - `PROVEEDOR` (solo Alliance): otro número; nunca casa por importe;
    - `SIN_PATRON` (resto de proveedores): casa por PUC a ±3 días;
    - HEFAME conserva su ruta propia (número exacto e importe operativo).
    - `FORMATO_COFARES` (DECISIÓN DE PIO, 2026-12-02): el albarán de Cofares en Farmatic
      es «1» + los 10 dígitos del número del PDF + 1 dígito. Implementada como
      `formato_cofares_habilitado`, apagada por defecto en las funciones puras. **Encendida
      en la conciliación productiva desde el 2026-12-08** (DECISIÓN DE PIO, con la
      autoridad manual de Cofares): `repositorios` pasa `FORMATO_COFARES_HABILITADO`
      (`True`). Solo actúa si el proveedor canónico es COFARES; los demás, sin cambios.
  - **Lectura paginada:** las lecturas de albaranes, reservas y líneas extraídas usan
    `leer_paginado` (`range` hasta página vacía), porque PostgREST corta cada respuesta
    (1.000 filas por defecto).
  - **Orden de despliegue:** primero la 21 y después el código. El código 2BA sin la
    21 falla cerrado (no existe la tabla de reservas).
- Reglas de Pio del Hito 2BF (2026-10-28; `CONFIRMADO POR TEST` en PostgreSQL 17 local; migración 23
  **desplegada en producción** en el 2BF-D, 2026-10-29, y aplicada a 279410; diseño en
  `pruebas/auditoria_2bf/DISENO.md`):
  - **R18 resolución de revisiones de albaranes:** solo `CAMBIO_IDENTIDAD`, con aprobación de Pio registrada
    en BD (`albaranes_aprobaciones`: quién, cuándo, `IdContador`, cambio exacto). Se aplica solo si el
    cambio que Farmatic muestra ahora coincide exactamente con lo aprobado (equivalencia de identidad de la
    22: `btrim` y R9) y está registrado como revisión pendiente; si no, sigue en revisión sin escrituras.
    Nunca si el albarán está reservado (R15) o ausente. Solo los campos aprobados, con el literal de
    Farmatic, y con historial (`albaranes_aprobaciones_aplicadas`). Una aprobación se aplica una vez.
  - **R18b resincronización:** no registra de nuevo una revisión idéntica pendiente.
- Regla de Pio del Hito 2BE (2026-10-29; `CONFIRMADO POR TEST` en PostgreSQL 17 local; migración 24
  **desplegada en producción** en el 2BE-D, 2026-10-29, y aplicada a 08007969; diseño en
  `pruebas/auditoria_2be/DISENO.md`):
  - **R17 línea = albarán de su número + 1 interno de la misma recepción:** una línea documental (cargo) que
    no casa 1:1 puede casar con la suma de **dos** albaranes de la misma recepción de Farmatic
    (`albaranes.id_recepcion`):
    - el de su número, exacto o letra final (el exacto se impone), con ventana de ±15;
    - uno con numeración interna de Farmatic (`[A-Z]\d{6}/\d{4}`).

    Condiciones: ninguno reservado (R15) ni casado por otra línea; mismo proveedor (R9); PUC + PUC dentro de
    la tolerancia por línea (0,05). Solo 1+1. Ambos quedan reservados.
    - Falla cerrado: más de una pareja → `AMBIGUO_R17`; la misma pareja para dos líneas → `CONFLICTO_R17`.
    - Se persiste como dos detalles `UNO_A_VARIOS` con el mismo origen documental, y la BD los revalida
      (`cf_linea_r17_valida`, rechazo `LINEA_R17_NO_VALIDA`).
    - R11 cuenta la línea R17 como un albarán casado (confirmado por Pio en el 2BE-D).
    - No aplica a HEFAME ni a abonos.
    - Deuda menor aceptada por Pio (2BE-D): la BD no revalida la ventana de ±15 días ni que el interno no sea el
      número de una línea de otra factura; solo lo comprueba Python.
  - **Orden de despliegue:** primero la 24 y después conciliar con el código 2BE. Con la 23, una línea R17 se
    rechaza (`TOLERANCIA_REGLA_NO_COINCIDE`) y consume un intento.
- Regla de Pio R20 (DECISIÓN DE PIO, 2026-11-19; `CONFIRMADO POR TEST` en PostgreSQL 17 local; migración 36
  **desplegada en producción** en el 36-D, 2026-11-19, con confirmación explícita de Pio; diseño en
  `pruebas/auditoria_r20/DISENO.md`; origen: 08013495 / 08D79747):
  - **R20 línea = su albarán exacto + su variante con letra final:** una línea documental (cargo) que queda sin
    casar tras el 1:1 y R17 puede casar con la suma de **dos** albaranes de la misma recepción: el de su número
    **exacto** y su variante con **una letra final** (`08X99999` + `08X99999A`), los dos a ±15 días de la línea.
    - Mismas condiciones que R17: ninguno reservado (R15) ni casado por otra línea, y el número de la variante no es
      una línea de otra factura; mismo proveedor (R9); PUC + PUC dentro de 0,05; solo 1+1; solo cargos; nunca HEFAME
      ni abonos. En la práctica, solo Alliance (la letra final solo se define para Alliance).
    - Falla cerrado contando juntas las parejas R17 y R20 de una línea: más de una → `AMBIGUO_R17`/`AMBIGUO_R20`; un
      albarán en las parejas de dos líneas → `CONFLICTO_R17`/`CONFLICTO_R20`.
    - Se persiste como dos detalles `UNO_A_VARIOS` (`regla: R20`). La BD los revalida en `cf_linea_r17_valida`,
      redefinida por la 36 sin regenerar la RPC; el rechazo sigue siendo `LINEA_R17_NO_VALIDA`. **En R20 la BD sí
      comprueba la ventana de ±15 días** (decisión de Pio). R11 cuenta la línea como un albarán casado.
  - **Marca y conmutador:** `cf_configuracion.conciliacion_r20` (default `true`). El código usa R20 solo si la
    detecta en la BD, con una sesión de solo lectura (`information_schema` y, solo si la columna existe, su valor). Sin
    la 36, o con la marca a `false` (apaga R20 sin rollback), la línea sigue sin casar y la noche deja la factura para
    revisar, sin reclamarla ni gastar intentos. Por eso el código puede subirse antes de desplegar la 36.
  - **Primera conciliación tras el despliegue (36-D):** 08013495 la hace la noche (decisión de Pio).
- Regla de Pio R21 (DECISIONES DE PIO, 2026-11-24, y R21-D1 revisada el 2026-11-25; `CONFIRMADO POR TEST`, también
  en PostgreSQL 17 local; migración 39 **desplegada en producción** en el 39-D, 2026-11-25, con confirmación explícita
  de Pio, y marca `conciliacion_r21` encendida por Pio tras el postcheck; diseño en
  `pruebas/auditoria_r21/DISENO.md` §9; origen: 08005707 / 08L82633):
  - **R21 línea = su albarán exacto + de 1 a 3 complementarios:** una línea documental (cargo) que queda sin casar
    tras el 1:1 puede casar con la suma de su albarán del número **exacto** (A; nunca la letra final, D2), no interno,
    con PUC, a ±15 días de la línea (D6), y de 1 a 3 complementarios que cumplen todos:
    - interno de Farmatic (`[A-Z]\d{6}/\d{4}`) o la variante de ese número con una letra final (solo Alliance);
    - **de la misma recepción (no nula) que A, o sin recepción y del mismo día que A (R21-D1 revisada):** un albarán
      de otra recepción es otra entrega aunque sea del mismo día;
    - mismo proveedor que A (R9) y misma farmacia; **PUC > 0** (D3);
    - ninguno reservado (R15) ni casado por otra línea, ninguno ausente en Farmatic (2BD), y su número no es una línea
      de otra factura.
    - PUC de A + Σ PUC dentro de 0,05; solo cargos; nunca HEFAME ni abonos.
  - **Falla cerrado**, con R17, R20 y R21 contadas juntas y cada conjunto de albaranes una sola vez (si es R17 o R20,
    conserva esa regla, así que lo que casa hoy por R17 o R20 no cambia):
    - más de una combinación → `AMBIGUO_R21` (o `AMBIGUO_R17`/`AMBIGUO_R20` si no hay ninguna R21);
    - un albarán en las combinaciones de dos líneas → `CONFLICTO_*`;
    - más de 12 candidatos complementarios para un A → `AMBIGUO_R21` con motivo `DEMASIADOS_CANDIDATOS` (D4).
  - Se persiste como n + 1 detalles `UNO_A_VARIOS` (`regla: R21`, `papel_r21`, `motivo_r21`, la suma y la
    tolerancia); todos los albaranes quedan reservados y R11 cuenta la línea como un albarán casado. La BD lo revalida
    en `cf_linea_r17_valida`, redefinida por la 39 con la misma firma y sin regenerar la RPC (rechazo:
    `LINEA_R17_NO_VALIDA`); la unicidad de la combinación y el número de otra factura los comprueba solo el código,
    como en R17.
  - **Marca y conmutador:** `cf_configuracion.conciliacion_r21`, **default `false`** (D5). Pio la enciende tras el
    postcheck del despliegue. El código usa R21 solo si la 39 está en la BD y la marca vale `true` (sesión de solo
    lectura, como R20). Sin la 39, o con la marca a `false`, la línea sigue sin casar y la noche deja la factura para
    revisar sin reclamarla ni gastar intentos. Por eso el código pudo subirse antes de desplegar la 39.
  - **Primera conciliación tras el despliegue (39-D):** 08005707, en la 2BP supervisada del 2026-11-25 (no la noche),
    con 3 detalles R21 (exacto + interno de la misma recepción + letra final sin recepción y del mismo día).
  - **Rollback** al esquema 38: falla cerrado si alguna conciliación vigente tiene una línea R21
    (`ROLLBACK_39_CON_LINEAS_R21_VIGENTES`).
  - **Banco READ_ONLY del 2026-11-25 (D8):** con la D1 revisada solo cambia 08005707. Con la D1 del 24/11, 08005706 y
    08012619 pasaban de R17 a `AMBIGUO_R21`, y por eso se revisó.
- Regla de Pio R22 (DECISIÓN DE PIO, 2026-11-24; `CONFIRMADO POR TEST`, también en PostgreSQL 17 local, sin
  migración; diseño en `pruebas/auditoria_r21/DISENO.md` §3; origen: 08005257 / 08B45588):
  - **R22 cargo sin albarán anulado por su abono:** una línea documental `CARGO` que queda sin casar tras el 1:1, R17,
    R20 y R21, con número, y **sin ningún albarán de ese número** entre los candidatos leídos queda explicada, con neto 0,
    por un movimiento `ABONO` del **mismo documento** (la misma factura) que cumple a la vez:
    - **mismo concepto/laboratorio (D6):** el literal de la línea (`facturas_albaranes_extraidos.descripcion`) igual al
      del movimiento (`descripcion_literal`), sin distinguir mayúsculas ni espacios; los dos no vacíos;
    - **importe exactamente opuesto**, a cuatro decimales, por importe (no por base).
  - Falla cerrado: una línea con más de un abono posible, o un abono con más de una línea posible, deja todo igual
    (la línea sigue `SIN_COINCIDENCIA`). No se busca en Farmatic.
  - Se persiste la línea como `MOVIMIENTO_NO_FARMATIC` por su importe, con su origen documental y sin albarán ni
    reserva (la BD lo admite: 14 y 30, `NO_EVALUABLE`); el abono conserva su detalle. Los dos llevan `regla: R22`, la
    referencia del otro y el concepto. R11 no cuenta el par como albarán casado. Sin conmutador en la BD (D7): se
    desactiva revirtiendo el código.
- Regla de Pio del Hito 2BG (2026-10-30; `CONFIRMADO POR TEST`, sin migración; aplicada en producción en la
  conciliación de 08007970 el 2026-10-30; diseño en `pruebas/auditoria_2bg/DISENO.md`):
  - **R19 ECO360 = grupo Alliance/SAFA en conciliación:** el proveedor de Farmatic «6- PLATAF. ECO360 AH»
    (id 154, con R9) es siempre compra a Alliance/SAFA, sin excepciones, y pertenece al grupo
    Alliance/SAFA/Cencora: por nombre canónico y por id (154 ≡ 2). Ninguna otra plataforma se trata igual.
    - Se conservan los literales; se mantienen todas las reglas de numeración, ventanas y R15/R15b (nunca casa
      por importe con número de proveedor distinto).
    - R17 sigue exigiendo el mismo id con R9 (la BD lo revalida): ECO360 + interno SAFA no es pareja.
    - Solo conciliación: la resincronización de albaranes y la extracción no cambian.
- Reglas de Pio del Hito 2BI (2026-10-30; `CONFIRMADO POR TEST` en PostgreSQL 17 local; migración 25
  **desplegada en producción** en el 2BI-D, 2026-10-30; diseño en `pruebas/auditoria_2bi/DISENO.md`):
  - **Claims huérfanos de normalización:** un documento en `NORMALIZANDO` cuyo lock caducó hace más de la
    gracia (30 min; mínimo 15) se recupera solo con el script one-shot `recuperar_huerfanos.py`, con
    confirmación de Pio y guard por documento (RPC `cf_recuperar_claim_huerfano_normalizacion`).
    - Huérfano limpio: fallo `TRANSITORIO` `CLAIM_HUERFANO` mediante `cf_registrar_fallo_normalizacion`
      (cuenta como intento, R3: backoff y `REVISION` al 4.º).
    - Con cualquier señal de persistencia parcial (`estado_persistencia ≠ PENDIENTE`, facturas enlazadas,
      ejecuciones o eventos posteriores al claim): `REVISION`, sin reencolar ni tocar nada más.
    - Idempotente (`NO_APLICA`). Un worker que siga vivo ya no puede persistir: falla cerrado.
    - Sin cambios en el claim, el selector ni la persistencia (R4).
  - **Worker de normalización:** `worker_id` único por ejecución; Ctrl+C y `SystemExit` registran el fallo
    antes de relanzarse.
  - Conciliación: sin recuperación propia (2AT: el claim no cambia de estado, el lock caduca y el guardado
    es atómico desde la 18).
- Reglas de Pio del Hito 2BJ (2026-10-30; `CONFIRMADO POR TEST` en PostgreSQL 17 local; diseño en
  `pruebas/auditoria_2bj/DISENO.md`):
  - **Serie supervisada de normalización** (`pruebas/auditoria_2bj/serie_normalizacion.py`):
    - tandas de `ejecutar_una_manual()` (cada una, un documento `MANUAL_ONE_SHOT`, sin flags): 5 la primera y
      luego hasta 20;
    - corte al persistir cada Alliance;
    - ejecuta Claude con confirmación expresa de Pio **por tanda**;
    - plan READ_ONLY previo con la predicción de cada documento.
  - **PARADA ante cualquier desviación del plan:** excepción, huérfano, resultado o facturas distintos, fila
    ajena cambiada, n.º 1 fuera del plan o sin predicción, o puerta fallida. Se aplica el postcheck 2AX por
    fila de cada tanda.
  - Los defectos de extracción previstos por el plan no son parada. Con la 37 en la BD pasan a `REVISION` en el
    primer fallo; sin ella, consumen intentos (R3 de la 17).
  - Conciliación posterior: un n.º 1 que simula DIFERENCIA → PARADA y Pio decide caso a caso (serie de
    conciliación **no implementada**).
- Diseño del Hito 2BR (2026-11-09; `CONFIRMADO POR TEST` en PostgreSQL 17 local; migración 30 **desplegada en
  producción** el 2026-11-10, 2BR-D, `APLICADA` con postcheck 2AX OK, ver ESTADO_ACTUAL; diseño en
  `pruebas/auditoria_2br/DISENO.md`):
  - **Detalle por línea:** cada detalle guarda el importe del PDF (con signo), el de Farmatic (el aplicado), la
    diferencia y el estado de **su línea**; tolerancia por línea 0,05. Sin coincidencia → `DIFERENCIA`; sin importe
    documental o movimiento sin contraparte en Farmatic → `NO_EVALUABLE` (**DECISIÓN DE PIO, 2026-11-09:** los
    movimientos, `NO_EVALUABLE`). R17: la misma diferencia y estado en los dos detalles.
  - El resultado de la factura no cambia. La BD calcula los valores (`cf_detalles_por_linea`) y rechaza
    `DETALLE_LINEA_NO_COINCIDE` si el resultado trae otros.
  - **Orden de despliegue (DECISIÓN DE PIO, 2026-11-09):** primero desplegar la 30 y después conciliar.
  - **Clave idempotente (DECISIÓN DE PIO, 2026-11-09):** aceptado que cambie respecto del código anterior (el resultado
    lleva los valores por línea): una reevaluación con el código nuevo de una conciliación del anterior es intento
    nuevo, no replay.
  - **Relleno de las conciliaciones de septiembre (DECISIÓN DE PIO, 2026-11-10, 2BR-D, opción A):** se rellenan las
    17 conciliaciones con la fórmula única, también los 744 detalles de las 12 de septiembre (anteriores a la 24) que
    ya tenían importes por línea. Sus valores antiguos van a `conciliacion_detalles_previo_30` (rollback exacto);
    `provenance` no se toca (el `estado_matching` antiguo queda intacto). La precondición 3 de `desplegar_30.py`
    exige exactamente esos 744 detalles, de esas 12 conciliaciones, con su huella; cualquier otro dato → PARA.
- Reglas de Pio del Hito 2BP (2026-11-09; `CONFIRMADO POR TEST` en PostgreSQL 17 local; diseño en
  `pruebas/auditoria_2bp/DISENO.md`):
  - **Serie supervisada de conciliación** (`pruebas/auditoria_2bp/serie_conciliacion.py`), mismo esquema que la 2BJ:
    - plan READ_ONLY con la simulación de cada factura pendiente en el orden del selector, en cadena (R15), con el
      resultado previsto (`CONCILIADA` / `DIFERENCIA` y cuánto);
    - tandas de `ejecutar_una_manual_conciliacion()` con confirmación de Pio por tanda (5 la primera, luego hasta 20) y
      puertas git, de operación y de tareas;
    - **exige la migración 30 desplegada** antes de cada ejecución;
    - **PARADA si el n.º 1 simula DIFERENCIA** (o un fallo): Pio decide caso a caso (`decisiones_pio` del plan, para
      esa factura y esa diferencia);
    - PARADA ante cualquier desviación del plan; postcheck 2AX por fila, también al parar.
- Clasificación de Pio para el futuro hito COFARES (**NO implementada**):
  - total de devoluciones = abono;
  - servicio integral de distribución = cargo sin albarán;
  - domiciliación bancaria = cargo sin albarán;
  - desglose del recargo de equivalencia obligatorio.
- La RPC multifactura autorizada tiene siete parámetros, incluido
  `p_disparador`. La firma antigua de seis no está autorizada para `service_role`.
- Los disparadores permitidos son `AUTOMATICO`, `REPROCESADO` y
  `MANUAL_ONE_SHOT`.
- Una diferencia documental nunca genera automáticamente movimientos, sentidos,
  categorías ni explicaciones. Única excepción: R22 (DECISIÓN DE PIO, 2026-11-24), que solo
  explica con neto 0 un cargo sin albarán con su abono del mismo documento y concepto, por
  importe exactamente opuesto; no crea movimientos ni sentidos.
- **Sentido de los vencimientos (decisión de Pio, 2026-11-08):** se toma de
  `datos_extraidos.tipo_documento.valor`, NUNCA de la columna `tipo_documento`. `FACTURA` o
  `FACTURA_DUPLICADO` = cargo; `ABONO` = abono; `FACTURA_RECTIFICATIVA`, vacío u `OTRO` = no documentado (no se
  suma en el cashflow).
- Las relaciones con Farmatic conservan el identificador literal de proveedor; no
  se coacciona a número ni se normaliza destructivamente.
- En conciliación, SAFA, Alliance y Cencora (y ECO360 por R19, 2BG) pueden canonicalizarse dentro del grupo
  funcional autorizado. `CONFIRMADO POR CÓDIGO` y `CONFIRMADO POR TEST`,
  2026-09-24. Esto no crea un extractor SAFA: **extracción ≠ conciliación**.
- **Identidad de Cofares (DECISIÓN DE PIO, 2026-12-02):** equivalencia declarada en el código, como Alliance y
  HEFAME: «GRUPO COFARES», «7.- COFARES» y «COFARES» son el proveedor 185 de Farmatic. El catálogo de proveedores
  en la base de datos se hará más adelante, con los laboratorios.
- **Identidad de Fedefarma (D-F1, DECISIÓN DE PIO, 2026-12-10):** Fedefarma es el proveedor **1** de Farmatic
  («2.- FEDERACIO FARMACEUTICA S C»; R9: «1», «0001» y «0001 » son el mismo), equivalencia declarada en el código como
  Cofares (`conciliacion._ID_FARMATIC_DECLARADO`; alias «FEDEFARMA», «FEDERACIO FARMACEUTICA S.COOP.C.L.» y el
  nombre de Farmatic). Una factura sin `proveedor_id` en la base elige los albaranes por ese id. Motivo: por nombre,
  0 candidatos (READ_ONLY del 2026-12-10).
- **Importe del albarán de Fedefarma, `DERIVADO:IVA_RE` (D-F2, DECISIÓN DE PIO, 2026-12-10):** Fedefarma imprime
  albaranes y movimientos en bases netas por columna (IVA_0/4/10/21) y el PUC de Farmatic es Σ base × (1 + IVA + RE)
  (113 de 113 líneas dentro de 0,01, READ_ONLY del 2026-12-10). El importe del albarán **y el del movimiento** (Pio,
  2026-12-10: «también movimientos») pasa a ser la suma de base × (1 + IVA + RE) de cada columna con el IVA y el RE de
  su único tramo impreso, al céntimo, guardado como `DERIVADO:IVA_RE` con sus sumandos, columnas y tramos; la base no
  cambia (el contrato `NETOS` la sigue usando). Todo o nada por factura: si una fila no trae sus bases por columna, una
  columna no tiene tramo único o la suma de las bases de una columna no es la base de su tramo, no se deriva nada
  (`DERIVADO_IVA_RE_NO_DEMOSTRADO`, aviso) y la factura no concilia. Si el derivado no casa con el PUC dentro de la
  tolerancia, no concilia. Solo `fedefarma-local` (`normalizador_generico.derivado_iva_re`, `generico-local-3`;
  literalidad 0.8.0, `_verificar_iva_re`: sumandos anclados como en `DERIVADO:SUMA` y valor recalculado).
- **Autoridad de Fedefarma (DECISIÓN DE PIO, 2026-12-10), como Cofares el 2026-12-08: SOLO en la ruta manual**
  (`compositor_manual.AUTORIDAD_COMPOSITOR_MANUAL` y los puentes certificado y genérico con `fedefarma-local` 1.3.2,
  que sustituye a la 1.3.1 en el registro; maestro de emisores 1.8.0, F08173395 en 1.3.2, `SOMBRA`). Contrato siempre
  `BLOQUEANTE` (D-A: `contrato.LECTORES_CONTRATO_BLOQUEANTE` con `fedefarma-local`). La noche sigue sin Fedefarma
  (ni lectura ni conciliación). Primera tanda de 5 aprobada por Pio (VN2605-0003814, -0004330, -0004590, -0005381,
  -0006736), 2BJ y 2BP el mismo día antes de las 20:00, con reprocesado y flags de Pio; la VN2605-0006519, de otra
  titular, fuera.
  **Desde el 2026-12-11 (DECISIONES DE PIO), también en la ruta automática:** `AUTORIDAD_COMPOSITOR_AUTOMATICO` con
  `fedefarma-local` 1.3.2 y maestro de emisores 1.9.0 con F08173395 `CERTIFICADO`. **N1:** la noche lee y concilia
  Fedefarma (`noche_automatica.PROVEEDORES_CONCILIACION_NOCTURNA`). **F2 (a):** de noche, un documento de Fedefarma
  con alguna factura de servicio (naturaleza `SERVICIOS`, sin albaranes) no se persiste: motivo
  `FACTURA_SERVICIO_SIN_REGLA`, defecto del documento, a `REVISION` en el primer fallo y sin reintentos; el documento
  entero, porque la persistencia es por documento. La ruta manual no cambia. Con la migración 48 detectada, F2 (a)
  deja de aplicarse y decide la regla FACTURA DE SERVICIO al persistir (ver abajo); sin la 48, F2 (a). **F3:** tope de apartadas 20, sin cambios. **N2:** el motivo de los proveedores sin conciliación
  nocturna sigue siendo `NO_ALLIANCE`. **N5:** los documentos de Fedefarma de la cola vuelven solo por reprocesado
  de Pio, por tandas (primero los que concilian), no la noche del commit.
- **Regla FACTURA DE SERVICIO (DECISIONES DE PIO, 2026-12-11; propuesta en
  `C:\ControlFarmacias\estrategia_facturas\factura_servicio_1112\`)** (`certificacion/servicio_pio.py` 1.1.0 desde el
  2026-12-12; la 1.0.0 era un clasificador puro sin conectar). Una factura es `SERVICIO` solo si no tiene albaranes y **todas** sus líneas
  casan enteras con conceptos de la lista cerrada de su proveedor (`CONCEPTOS_SERVICIO_PIO`, por CIF del emisor, cada
  concepto aprobado por Pio) o si el proveedor está declarado entero de servicios (`PROVEEDORES_SERVICIO_PIO`, solo
  con OK de Pio; hoy ninguno). Con albaranes (mixta o mercancía): conciliación normal. Concepto desconocido:
  `REVISION`. Fedefarma (F08173395): S1 soporte tecnológico Movistar, S2 cuota mensual de servicios cooperativos, S3
  cuota de protección de datos (LOPD) y S4 intereses del capital social con su retención del 19 % (la regla de la
  retención CF; si no cuadra, `REVISION`). **S5, abono por volumen de un laboratorio: `REVISION`.** Nunca por el
  nombre del archivo ni la carpeta. **1.1.0 (2026-12-12):** además, `FACTURA`, `FACTURA_DUPLICADO` o `ABONO`;
  naturaleza `SERVICIOS` con `requiere_conciliacion_albaranes` false; sin incidencias bloqueantes; cuadre fiscal
  (base + IVA + RE + otros = total, tolerancia R16 por líneas); al menos un vencimiento, todos con fecha e importe, y su
  suma = total (0,01; decisión 10: medido en CF26-005132, la S4 también suma el total). Si no, `REVISION` con su motivo
  (`SERVICIO_*`). `marca()` da la marca `servicio` (regla `FACTURA_SERVICIO_PIO`, versión, camino `LISTA_CONCEPTOS`,
  CIF del emisor y conceptos).
  **Migración 48 (DECISIONES DE PIO del 2026-12-11, decisiones 1–11 de
  `C:\ControlFarmacias\estrategia_facturas\migracion_48\DISENO_MIGRACION_48.md`; generada por
  `pruebas/auditoria_48/generar_migracion_48.py`; **APLICADA en producción el 2026-12-12** con
  `pruebas/auditoria_48/desplegar_48.py`, una sola vez, en ventana con CONFIRMACIÓN EXPLÍCITA DE PIO: `PREFLIGHT_48_OK`
  12:16:59 UTC, `APLICADA` 12:18:25–12:18:36 UTC desde `4047528`, `POSTCHECK_48_OK` 12:19:01 UTC; evidencias en
  `C:\ControlFarmacias\evidencias_48\`. `desplegar_48` no se vuelve a ejecutar):** estado nuevo `NO_REQUIERE_CONCILIACION` en `facturas.estado_conciliacion_cf`.
  El núcleo de normalización (el de la 42) guarda en ese estado, con `requiere_conciliacion_albaranes` false y el evento
  `FACTURA_SERVICIO_SIN_CONCILIACION`, solo la factura que llega con la marca `servicio` y la pasa en el servidor
  (`cf_marca_servicio_valida`, V1–V8: formato y versión, emisor de la lista, sin albaranes, naturaleza, conceptos de la
  lista, tipo y validación, cuadre fiscal y vencimientos; espejo de las listas de `servicio_pio`, comprobado por test).
  Marca inválida → error `MARCA_SERVICIO_INVALIDA` y no se persiste nada del documento; **es un defecto del documento**
  (DECISIÓN DE PIO, 2026-12-12): con la 37, el documento va a `REVISION` en el primer fallo, sin reintentos
  (`MOTIVOS_DEFECTO_DOCUMENTO` en `src/facturas/runtime_supabase/clasificacion_fallos.py`). Sin la marca, como hoy. El
  estado solo se elige al crear la factura (`on conflict` no lo cambia). Defensa doble: la elegibilidad da
  `NO_APTA`/`FACTURA_SERVICIO` y el reintento manual la rechaza (`FACTURA_NO_REQUIERE_CONCILIACION`). Nunca entra en la
  cola ni cuenta para el tope de apartadas. Solo esquema y funciones: ninguna factura ya guardada cambia de estado y
  las conciliaciones no se tocan. Rollback literal a la 47, que falla cerrado con facturas de servicio guardadas
  (`ROLLBACK_48_CON_FACTURAS_SERVICIO`). **Conexión (decisión 6):** con la 48 detectada en solo lectura
  (`lectura_readonly.servicio_48_en_bd`), la persistencia (`RepositorioRuntimeSupabase._marcar_servicio`) clasifica
  cada factura del documento, en la noche y en las tandas manuales: `SERVICIO` → marca (solo las autorizadas);
  `REVISION` → el documento entero a `REVISION` (defecto del documento, sin reintentos). Sin la 48, o si la detección
  falla, ninguna marca y, de noche, F2 (a) como hasta ahora. El recuento de servicio va al `informe.json` y al
  `resumen.txt` de la noche, no a `cf_noches_automaticas` (columnas fijas de la 32). La web debe saber que existe el
  estado nuevo antes de la ventana.
  **Migración 49 (diseño B, paso 1; DECISIONES DE PIO del 2026-12-14; APLICADA en producción el 2026-12-14 con
  CONFIRMACIÓN EXPLÍCITA DE PIO: `desplegar_49` una sola vez desde `5ea28cb`, 13:57:45–13:57:54 UTC, con
  `PREFLIGHT_49_OK`, `POSTCHECK_49_OK` y `FLAGS_OK`; evidencias en `C:\ControlFarmacias\evidencias_49\`;
  `desplegar_49` no se vuelve a ejecutar. `sql/migrations/49_cf_lecturas_ia.sql` y su rollback, ensayo en
  `tests/facturas/runtime_supabase/test_integracion_pg17_49.py`, sus ensayos de despliegue en `SUITE_HISTORICA`):**
  solo crea objetos nuevos.
  `cf_lecturas_ia`: una fila por factura y lectura del lector IA (solo PIO; relectura = fila nueva, unicidad por sha
  del PDF + número + `leido_at`), con el hash `lectura_sha256` calculado por la BD al insertar (sha256 de
  `lectura::text` en UTF-8; si quien inserta trae otro, `LECTURA_IA_SHA256_NO_COINCIDE`).
  `cf_lecturas_ia_confirmaciones`: SÍ/NO de Pio sobre una lectura, válido solo para el hash de esa lectura
  (`CONFIRMACION_IA_HASH_NO_COINCIDE`), NO con motivo, actor `Pio`, origen `EXCEL`/`WEB`/`CARGA_INICIAL`, nunca con
  fecha futura; la vigente es la última. Las dos tablas son de solo inserción (`CF_LECTURAS_IA_SOLO_INSERCION` ante
  UPDATE, DELETE o TRUNCATE de cualquier rol), con RLS sin políticas, y solo su propietario tiene privilegios (también
  sobre las tres funciones nuevas): se retiran recorriendo la ACL, sin nombrar ningún rol. Sin roles nuevos: quién
  escribe se decide en el paso 2. Ningún dato ni objeto existente cambia (las postcondiciones comparan conteos,
  huellas, configuración y todas las funciones anteriores de `public`). Rollback exacto al esquema 48 solo con las
  tablas vacías; con datos, `ROLLBACK_49_CON_DATOS`. Exige la 48 (`MIGRACION_48_AUSENTE`).
  **Migración 50 (diseño B, paso 2; DECISIONES DE PIO del 2026-12-14, tarde; APLICADA en producción el 2026-12-15
  con CONFIRMACIÓN EXPLÍCITA DE PIO: `desplegar_50` una sola vez desde `0b0577c`, 16:19:54–16:20:03 UTC, con
  `PREFLIGHT_50_OK`, `POSTCHECK_50_OK` y `FLAGS_OK`; evidencias en `C:\ControlFarmacias\evidencias_50\`;
  `desplegar_50` no se vuelve a ejecutar. `sql/migrations/50_cf_lector_ia_escritura.sql` y su rollback, ensayo en
  `tests/facturas/runtime_supabase/test_integracion_pg17_50.py`, sus ensayos de despliegue en `SUITE_HISTORICA`.
  Contraseña fijada por Pio con `pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py` (solo sale del PC el
  verificador SCRAM; destino, puerta git y ensayo PG17) y carga inicial con `pruebas/auditoria_50/carga_inicial_50.ps1`
  (la variable solo dentro de ese proceso; por el pooler, así que también es la prueba de acceso), los dos desde
  `40d5eda`. **Para cambiar la contraseña, el mismo script.** **Conexión de las pasadas con DPAPI (DECISIÓN DE PIO,
  2026-12-16; la contraseña nunca en claro en un fichero ni como variable de usuario o de sistema):**
  `ejecutar_lector_ia.ps1` (lo lanza `ejecutar_lector_ia.bat`) descifra con DPAPI de Usuari
  `C:\ControlFarmacias\credenciales\lector_ia_db_url.dpapi` y pone `CONTROLFARMACIAS_LECTOR_IA_DB_URL` solo en su
  proceso y en el de la pasada; al terminar la borra. Sin el fichero, la pasada sigue sin la variable
  (`NO_CONFIGURADO`); con un fichero ilegible, igual y, si la pasada acaba bien, la tarea termina con código 3 (falla
  cerrado; si no, con el código de la pasada). Una variable
  heredada no se usa. El fichero lo crea Pio, como Usuari, con `pruebas/auditoria_50/crear_conexion_lector_ia.ps1`:
  destino y usuario derivados de la conexión de despliegue (como la carga inicial), puerta git, contraseña dos veces
  sin mostrarla, prueba `escritor_supabase --probar` (destino demostrado y `current_user` = `cf_lector_ia`, sin
  escribir nada) y solo entonces guarda el cifrado; no sustituye un fichero existente sin `-Reemplazar` (cambio de
  contraseña: primero el script de la contraseña, después este con `-Reemplazar`):** solo crea objetos nuevos. Rol
  `cf_lector_ia` (LOGIN, sin atributos de administración, 2 conexiones; la contraseña la fija Pio fuera del
  repositorio) **sin ningún privilegio sobre tablas**: solo EXECUTE de dos funciones `security definer` que solo
  insertan en las tablas de la 49. `cf_lector_ia_registrar_lectura`: siempre PIO, idempotente por (sha del PDF,
  número, `leido_at`); la misma clave con otra lectura falla cerrado (`LECTURA_IA_DISTINTA`); enlaza el documento por
  el sha del PDF y uno de otra farmacia falla cerrado (`LECTURA_IA_DOCUMENTO_DE_OTRA_FARMACIA`).
  `cf_lector_ia_registrar_confirmacion`: solo orígenes `EXCEL` y `CARGA_INICIAL` (`WEB` será de la web, con su rol);
  idempotente si la vigente tiene el mismo valor, la misma hora y el mismo hash. Nadie más ejecuta las funciones (se
  retira todo beneficiario recorriendo la ACL). Rollback exacto al esquema 49 (quita las funciones y el rol; lo
  registrado se queda: es de la 49). Exige la 49 (`MIGRACION_49_AUSENTE`). **Escritor** (`escritor_supabase` 1.0.0; 1.1.0 desde el 2026-12-16,
  orquestador 0.9.0, en sombra y sin autoridad): al final de cada pasada, con el bloqueo, registra las lecturas
  vigentes del staging (sin RITA, APARTAR, PDF retirado ni factura sin número) y las marcas vigentes de Pio, atadas al
  hash que devuelve la BD; un NO sin comentario lleva el motivo `NO_DE_PIO_SIN_COMENTARIO` (un NO nunca deja de
  registrarse). Sin la variable `CONTROLFARMACIAS_LECTOR_IA_DB_URL` no conecta (`NO_CONFIGURADO`): la pone
  `ejecutar_lector_ia.ps1` desde el fichero DPAPI (escritor 1.1.0, con `--probar`). Con ella, el destino tiene que ser el proyecto de producción y el usuario `cf_lector_ia`. Un error se
  anota en el informe de la pasada y no toca el staging. **Carga inicial** (DECISIÓN DE PIO: todas las marcas
  vigentes, no solo los 26 SÍ del 10/12): `python -m src.facturas.lector_ia.escritor_supabase --carga-inicial`, una
  vez, la lanza Pio tras la ventana, con origen `CARGA_INICIAL`.
- **Puente de Cofares (DECISIONES DE PIO, 2026-12-02):** ruta automática como Alliance (y la manual por el
  registro); contrato y literalidad en el modo general; la regla `FORMATO_COFARES` como constante en el código, que se
  enciende en el mismo commit que la autoridad de Cofares (sin migración); antes de construir, la comprobación R18 de
  la identidad de Cofares en solo lectura (hecha el 2026-12-02). **Autoridad de Cofares (DECISIÓN DE PIO,
  2026-12-08): SOLO en la ruta manual** (`compositor_manual.AUTORIDAD_COMPOSITOR_MANUAL`: `cofares-local`, la 2.2.1
  del registro), con su contrato siempre `BLOQUEANTE` (D-A) y `FORMATO_COFARES` encendida en el mismo commit.
  **Desde el 2026-12-09 (DECISIÓN DE PIO, N1), también en la ruta automática** (`AUTORIDAD_COMPOSITOR_AUTOMATICO`
  con `cofares-local` 2.2.1): la noche lee y concilia Cofares, y el maestro de emisores lo tiene `CERTIFICADO`
  (1.6.0). **Desde el 2026-12-10 (DECISIÓN DE PIO), `cofares-local` 2.2.2 sustituye a la 2.2.1** en el registro, en
  las dos tablas de autoridad, en los pares certificados del normalizador y en el maestro (1.7.0): un concepto de
  cargo cuyo importe impreso es negativo se lee como `ABONO` (D2: el sentido lo da el signo impreso; regla
  `D2_SIGNO_IMPRESO_NEGATIVO_COFARES`). El contrato no se toca. Motivo: 5460017805 imprime «Servicio Cofares
  Directo» en −0,28 y la 2.2.1 lo forzaba a `CARGO`, con lo que el total documental se desviaba 0,56. La repetición
  contra la 2.2.1 sobre el corpus local solo cambia 5460017805.
- **`DERIVADO:IVA`, opción (i) de Cofares (DECISIÓN DE PIO, 2026-12-03), en sombra y sin autoridad:** el importe
  de un movimiento de servicio que solo trae base = base × (1 + IVA de su columna impresa), con procedencia
  `DERIVADO:IVA`. Si la suma de los derivados no cuadra con los totales impresos, falla cerrado. Solo se deriva si,
  con los derivados, todos los movimientos de la factura quedan con importe: todos o ninguno (DECISIÓN DE PIO,
  2026-12-03). Implementación en `normalizador_generico.derivado_iva` y literalidad 0.7.0; detalle medido en
  ESTADO_ACTUAL («`DERIVADO:IVA`, opción (i) de Cofares»).
- **Arranque de Cofares: decisiones D-A a D-F (DECISIONES DE PIO, 2026-12-07; aprobadas tal como se recomendaron).**
  Cofares tiene autoridad en la ruta manual desde el 2026-12-08 y **en la automática (la noche) desde el
  2026-12-09** (decisiones de Pio); estas reglas valen desde el 2026-12-08:
  - **D-A:** el contrato mínimo es `BLOQUEANTE` solo para Cofares desde el primer día; Alliance sigue como está. Un PDF
    de Cofares que no cuadra no entra. Implementado en `contrato.LECTORES_CONTRATO_BLOQUEANTE` y `modo_por_lector`:
    un documento leído por `cofares-local` se evalúa en `BLOQUEANTE` sin consultar `cf_configuracion.contrato_minimo`
    (también en la ruta manual, que no detecta el modo); con un fallo no se llama a la RPC y va a `REVISION`
    (`DEFECTO_DOCUMENTO`);
  - **D-B:** Cofares entra primero solo a mano (2BJ y 2BP, con el OK de Pio y su revisión); la noche, cuando las
    primeras salgan bien. **Hecho (2026-12-09, DECISIÓN DE PIO, N1):** tras las 21 conciliadas a mano el 2026-12-08,
    la noche lee y concilia Cofares como Alliance (`AUTORIDAD_COMPOSITOR_AUTOMATICO` con `cofares-local` 2.2.1, la
    2.2.2 desde el 2026-12-10;
    `noche_automatica.concilia_de_noche`: Alliance o Cofares). El contrato de Cofares sigue siempre `BLOQUEANTE`
    (D-A) también de noche: un Cofares que no cumple va a `REVISION` sin parar la noche. Los demás proveedores
    siguen anotándose con el motivo `NO_ALLIANCE` (N2, compatibilidad de los informes);
  - **D-C:** hasta que la migración 46 esté desplegada, Cofares se concilia solo con la 2BP, y la 2BJ y la 2BP se hacen
    el mismo día antes de las 20:00 (ninguna Cofares persistida pasa una noche en cabeza de la cola). Después, la
    noche concilia los proveedores con autoridad y aparta los demás sin cortar (pieza 2). **La 46 está desplegada
    (2026-12-07) y la pieza 2 está encendida desde el 2026-12-09 (`APARTAR_EN_CONCILIACION = True`, DECISIÓN DE PIO,
    N3);**
  - **D-D:** 5450053282: Pio revisa el albarán 1010444383 en papel y, si la fecha de Farmatic es un error, la corrige
    él en Farmatic. **Hecho (2026-12-07): Pio corrigió la fecha en Farmatic**; la sincronización la trae;
  - **D-E:** los PDF de Cofares ya importados (`PROVEEDOR_NO_SOPORTADO`) vuelven en una sola tanda 2BJ, con un plan
    READ_ONLY previo (lista de documentos) que Pio confirma;
  - **D-F:** 5 + 5, como Alliance: 2BJ y 2BP de 5, revisión, y las 5 siguientes. **Hecho el 2026-12-08, con lo que
    Pio decidió ese día:** tanda 1 (5), tanda 2 (los 9 restantes en `PROVEEDOR_NO_SOPORTADO`, 6 de ellos
    rectificativas) y tanda 3 (7 de los 8 en `REVISION`; la copia de 5450053787, documento 92a0986c, fuera y en
    `REVISION`), cada una con reprocesado y flags de Pio, 2BJ y 2BP el mismo día y revisión de Pio antes de la
    siguiente.
- **Piezas en sombra de Cofares (orden de Pio del 2026-12-07):**
  - **pieza 1, varios proveedores con autoridad a la vez:** los compositores dan los lectores por layout
    (`lectores_autorizados_automatico` / `_manual`) y el fallo guarda el lector del layout que lo leyó; con varios y
    sin layout de ninguno, sin adaptador y con la lista de autorizados (nunca se atribuye a un lector que no lo
    leyó). Desde el 2026-12-08, la tabla manual tiene Alliance y Cofares (`lector_autorizado_manual`, el de un solo
    lector, falla cerrado con `VARIOS_LECTORES_AUTORIZADOS`); desde el 2026-12-09, también la automática
    (`lector_autorizado_automatico` falla cerrado igual) y Cofares está `CERTIFICADO` en el maestro de emisores 1.6.0;
  - **pieza 2, la noche aparta sin cortar:** con `APARTAR_EN_CONCILIACION` (`True` desde el 2026-12-09) y la función de la
    **migración 46** presente (detección de solo lectura), la n.º 1 que no concilia (proveedor sin conciliación
    nocturna, R18 pendiente o `DIFERENCIA` simulada) se anota para revisar **sin reclamarla ni gastar intentos** y la
    noche sigue con la siguiente con `cf_reclamar_factura_conciliacion_apartando` (como mucho 20 apartadas por
    noche; entre las demás, la n.º 1 del orden oficial de la 18). Si el claim no devuelve la simulada, la noche para.
    Encendida por DECISIÓN DE PIO del 2026-12-09 (N3), con la 46 desplegada.
- **08014334, opción C (DECISIÓN DE PIO, 2026-12-07), en la misma migración 46 y en una sola ventana:** se completa la
  factura persistida con la 1.3.4 con lo que la 1.3.5 lee del mismo PDF (sha comprobado), sin borrar nada: sus dos
  abonos `DIRECTO` (−67,51 y −38,67) en `facturas_movimientos` y la naturaleza `MIXTA` en `datos_extraidos`, con el
  estado anterior en el historial. Falla cerrada si la factura no está exactamente como se midió el 2026-12-07.
  Despliegue con `pruebas/auditoria_46/desplegar_46.py`, preflight y el OK de Pio, antes de las 20:00. **Desplegada en
  producción el 2026-12-07 (`APLICADA`, postcheck OK; `desplegar_46.py` no se repite); 08014334 `CONCILIADA` la noche
  7→8/12 (0,01).**
- **AUTORIZACIÓN EXPRESA DE PIO (2026-12-07, M1 de la 46):** nombrar el rol del sistema **solo** en
  `sql/migrations/46_cf_claim_apartando_y_opcion_c_08014334.sql`, para el permiso de ejecución de
  `cf_reclamar_factura_conciliacion_apartando`. `desplegar_46.py` y los tests lo comprueban sin nombrarlo (los mismos
  beneficiarios que `cf_reclamar_factura_conciliacion` de la 18, al menos uno, y nada para anon, authenticated ni
  PUBLIC). El rollback, otros scripts, tests y documentación no lo nombran; cualquier otro fichero, autorización nueva.

## Trabajadores

Decisiones de Pio (2026-11-12, chat de la web, y respuestas a las 10 preguntas del diseño). Diseño en
`pruebas/auditoria_trab/DISENO.md` (OK final de Pio; migración 31 `CONFIRMADO POR TEST` y **desplegada en
producción** el 2026-11-12, hito TRAB-D, `CONFIRMADO EN PRODUCCIÓN`; ver ESTADO_ACTUAL).

- **Farmacias:** PIO y RITA, solo en este módulo (excepción por módulo de «Seguridad y operación»). Los tests
  demuestran que facturas, albaranes y conciliación siguen solo PIO.
- **Rol de escritura de la web en Trabajadores limitado EXCLUSIVAMENTE a sus tablas:** credencial propia (nunca la
  del sistema ni la de `cf_lectura`); `SELECT`, `INSERT` y `UPDATE` solo sobre las tablas del módulo; **sin `DELETE`**
  (un registro se anula y la anulación queda en el historial); ningún privilegio sobre el resto del esquema. La web
  escribe en Trabajadores (`cf_trabajadores_web`) y **solo** en `vencimientos_marcas_pago` y `proveedores_forma_pago`
  (`cf_pagos_web`, H6; ver «Pagos (H6)»).
- **Historial solo de inserción**, escrito por trigger; el autor lo indica la web (por ahora «Marc») y sin autor la
  escritura falla.
- **Sin datos de salud ni DNI:** las trabajadoras no guardan DNI; la nota de un evento tiene como máximo 200
  caracteres (comprobado en la BD) y la web avisa de no anotar datos de salud.
- **Fichajes de Farmatic: POSPUESTOS.** Las horas se confirman a mano en la web; no se lee Farmatic para este módulo.
- **Cómputo (DECISIÓN DE PIO, 2026-11-12):** `TURNO_GUARDIA` (también el festivo trabajado) y `LOCALIZADA` **no
  computan**: se registran, no suman horas.
- **Rol de escritura de la web:** `cf_trabajadores_web` (migración 31). Contraseña fijada por Pio fuera del
  repositorio, con SCRAM (ver «Seguridad y operación»); prueba de acceso `ACCESO_OK` (2026-11-12).
- **Franja contraria a una media jornada:** no se bloquea en la BD (cambios de turno); la web avisa.
- **Rol del sistema sin privilegios** sobre las tablas del módulo: la migración 31 le revoca los privilegios por
  defecto de Supabase. **AUTORIZACIÓN EXPRESA DE PIO (2026-11-12):** nombrar el rol del sistema **solo** en
  `sql/migrations/31_cf_trabajadores.sql` y su rollback (excepción a la regla permanente del 2BS). Tests, scripts de
  despliegue y documentación no lo nombran; cualquier otro fichero, autorización nueva.

- **Migración 33 (petición de la web, OK de Pio, 2026-11-14; desplegada en producción el 2026-11-15, hito
  TRAB-33-D, `CONFIRMADO EN PRODUCCIÓN`; ver ESTADO_ACTUAL):** eventos anulados (unicidad solo entre no anulados;
  **la web debe usar** `ON CONFLICT (trabajadora_id, fecha, franja) WHERE NOT anulado`: el anterior falla desde el
  despliegue), vacaciones del convenio (30 días en 2026–2028, decisión de Pio pendiente de texto publicado; las filas
  del convenio las crea la web, decisión de Pio del 2026-11-15) y `trabajadoras_ajustes_anuales` (mismas reglas que el resto del
  módulo: RLS por farmacia, sin DELETE, autor e historial). Diseño en `pruebas/auditoria_trab/DISENO_33.md`.
  **AUTORIZACIÓN EXPRESA DE PIO (2026-11-14):** nombrar el rol del sistema **solo** en
  `sql/migrations/33_cf_trabajadores_ajustes.sql` y su rollback; tests, scripts y documentación no lo nombran.

- **Migración 34 (TA3, petición de la web, OK de Pio, 2026-11-16; desplegada en producción el 2026-11-16, hito
  TRAB-34-D, `CONFIRMADO EN PRODUCCIÓN`; ver ESTADO_ACTUAL):**
  - `guardias_semana`: una por semana, PIO, RITA u `OTRA`; la persona de guardia y el apoyo del sábado son
    trabajadoras de esa farmacia, y `OTRA` va sin personas.
  - `guardias_festivo`: una por festivo común vigente.
  - `festivos` se reutiliza: un festivo LOCAL puede no llevar farmacia (vacía = las dos).
  - `guardias_farmacia` se retira: la migración y `desplegar_34.py` **se paran si tiene filas** (decisión de Pio).
    Retirada en producción (estaba vacía); **la web no debe usarla**.
  - Los únicos son parciales (entre no anulados): un `ON CONFLICT` de la web debe repetir el predicado
    (`WHERE NOT anulada` en las guardias, `WHERE NOT anulado` en `festivos`).
  - Mismas reglas que el resto del módulo: autor por `cf.autor`, anulación en lugar de DELETE, historial por trigger,
    RLS por farmacia del módulo, con las filas `OTRA` visibles para PIO y RITA.
  - Diseño en `pruebas/auditoria_trab/DISENO_34.md`.
  - **AUTORIZACIÓN EXPRESA DE PIO (2026-11-16):** nombrar el rol del sistema **solo** en
    `sql/migrations/34_cf_trabajadores_guardias.sql` y su rollback; tests, scripts y documentación no lo nombran.

- **Migración 41 (TA4-2, petición de la web, DECISIÓN DE PIO del 2026-11-26; `CONFIRMADO EN PRODUCCIÓN`: desplegada
  en el 41-D el 2026-11-26 con confirmación explícita de Pio, `desplegar_41` APLICADA y postcheck por fila sin
  diferencias; `desplegar_41` no se vuelve a ejecutar):** `sql/migrations/41_cf_trabajadores_guardias_estado.sql`,
  exige la 40. Diseño en `pruebas/auditoria_trab/DISENO_41.md`; sus concreciones del §3 (default `CONFIRMADO` en las
  altas, apoyo del sábado con la guardia por asignar, transiciones libres y rollback que cuenta las anuladas) están
  aprobadas por Pio (2026-11-26).
  - **Persona por asignar:** en `guardias_semana` y `guardias_festivo`, `OTRA` sigue **siempre sin persona**; PIO y
    RITA admiten la persona nula («por asignar»). Se retiran los checks `guardias_semana_guardia_obligatoria` y
    `guardias_festivo_persona_obligatoria`. La petición los llama `guardias_*_personas_check`, pero en producción
    tienen los nombres de la 34 (comprobado READ_ONLY el 2026-11-26). Cuando hay persona, los triggers de la 34 la siguen validando:
    de esa farmacia, sin anular y de alta.
  - **Estado:** columna `estado`, `PLANIFICADO` o `CONFIRMADO`, `NOT NULL`, en las dos tablas. Las filas existentes
    quedan `CONFIRMADO` sin reescribirse (ni `updated_at` ni historial). `CONFIRMADO` sin persona se admite en PIO y
    RITA: se confirma la farmacia antes que la persona.
  - Se mantienen: anular y nunca borrar, el autor por `cf.autor`, el historial por trigger (con el estado), la RLS y
    los privilegios. `cf_trabajadores_web` escribe las dos columnas y `cf_lectura` las lee con los privilegios de
    tabla de la 34; no hace falta ningún privilegio nuevo. La lista cerrada del 2BN no incluye Trabajadores: no
    aplica.
  - **Rollback** al esquema 40: falla cerrado si alguna guardia de PIO o RITA, anulada o no, está por asignar
    (`ROLLBACK_41_GUARDIAS_POR_ASIGNAR`) o alguna está `PLANIFICADO` (`ROLLBACK_41_GUARDIAS_PLANIFICADAS`).
  - `pruebas/auditoria_trab/desplegar_41.py`, ensayado con la imitación del `postgres` de Supabase; solo se toca con
    Read/Edit/Write y solo lo cargan los tests.
  - **No nombra el rol del sistema:** no crea tablas ni funciones, así que no hay privilegios por defecto que retirar.

## Pagos (H6)

Petición de la web, excepción autorizada por Pio; decisiones D1–D9 aprobadas el 2026-11-16. Diseño en
`pruebas/auditoria_h6/DISENO.md`. Migración 35 (`sql/migrations/35_cf_pagos_marcas.sql`) **desplegada en
producción** el 2026-11-17 (hito H6-D, `CONFIRMADO EN PRODUCCIÓN`; ver ESTADO_ACTUAL), con `desplegar_35.py` ensayado
antes con la imitación del `postgres` de Supabase.

- **Escritura de la web, solo en dos tablas.** `cf_pagos_web` tiene `SELECT`, `INSERT` y `UPDATE` sobre
  `vencimientos_marcas_pago` y `proveedores_forma_pago`, `SELECT` sobre `pagos_historial` y `EXECUTE` solo sobre la
  función de su RLS (`cf_pagos_farmacia_habilitada`). Nunca escribe en `facturas`, `facturas_vencimientos`,
  conciliación, albaranes ni ninguna otra tabla, ni las lee.
- **Anulación en lugar de DELETE.** Nadie tiene `DELETE` ni `TRUNCATE` y un trigger los rechaza
  (`BORRADO_NO_PERMITIDO`). Una fila solo admite pasar `anulada` de false a true (`SOLO_ANULAR`): corregir es anular y
  crear otra, y una anulada no se reactiva.
- **Autor e historial.** El autor va por transacción (`set local cf.autor`); sin él, `AUTOR_AUSENTE`. El historial
  (`pagos_historial`) lo escribe un trigger, solo por inserción, y es inmutable.
- **El sistema no usa las marcas.** Ni la normalización, ni la conciliación, ni la persistencia, ni la noche leen estas
  tablas para decidir nada, y las marcas no cambian ningún estado de factura, vencimiento ni conciliación. En los
  postchecks se informan aparte (`TABLAS_PAGOS`, ver «Pruebas»).
- **Cuando haya banco, manda el banco.** La conciliación bancaria y la Norma 43 siguen `NO IMPLEMENTADAS`; cuando
  existan, su estado prevalece sobre la marca manual, que se conserva como histórico. `PAGADO_BANCO` queda reservado,
  sin esquema (D6).
- **Banco F1 en sombra (DECISIONES DE PIO, 2026-12-19; plan en
  `C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\PLAN_52_BANCO_F1.md`, §5; código en `src/banco`,
  `f1.py` 1.4.0).** Se hace antes que la 52 (F1-8). **No escribe en Farmatic. En Supabase solo escribe por la RPC
  de la migración 55 (banco F2) con el rol `cf_banco` (D55-1, abajo); hasta la ventana de la 55, en sombra: construye
  el payload y no escribe nada.**
  - **El registro de movimientos y el informe son datos bancarios: siempre fuera de cualquier repositorio git (Pio,
    2026-12-19).** Si una de las dos rutas cae dentro de este repositorio o de otro (una carpeta con `.git` en ella o
    en un ascendiente), `SALIDA_DENTRO_DEL_REPOSITORIO` antes de leer nada y sin escribir nada (código 2). El fichero
    cifrado de la conexión, igual.
  - Solo el extracto de PIO. **Cada extracto se reconoce por la terminación de su cuenta, no por el nombre del
    fichero (DECISIÓN DE PIO, 2026-12-22; `f1.py` 1.3.0): 0048 = PIO, 7723 = RITA.** En la carpeta del banco solo
    `.xls`: si el nombre nombra una farmacia (PIO, RITA o un número que acaba en 0048 o 7723), esa; si no nombra
    ninguna, se lee solo la celda de la cabecera para sacar la cuenta (en la 1.3.0, el de RITA nombrado como tal no se
    abre y de RITA nunca se leen movimientos; desde la 1.4.0, solo lo que permite D55-2, abajo). Exactamente uno de PIO y como mucho uno de RITA; otro fichero, uno sin cuenta
    reconocida, un nombre con dos farmacias o dos de la misma cuenta: fallo cerrado (`FICHERO_NO_RECONOCIDO`,
    `FICHERO_PIO_NO_UNICO`, `FICHERO_RITA_NO_UNICO`). Manda la cuenta de la cabecera (0048); el nombre, si nombra una
    farmacia, tiene que coincidir con ella. Columnas en castellano o en catalán; fechas descendentes y saldo
    encadenado. Nunca se lee la columna «Más datos» / «Més dades».
  - **Extracto de RITA: solo desde, hasta y último saldo (D55-2, DECISIÓN DE PIO, 2026-12-29; `f1.py` 1.4.0,
    `extracto.resumen_xls`).** Del extracto de RITA solo salen la fecha desde, la fecha hasta y el último saldo, para el
    payload de la 55. Sus filas se leen solo para calcularlos (fecha, fecha valor, importe y saldo, con la misma
    validación que el de PIO): nunca el concepto ni «Más datos» / «Més dades», y no se guarda ningún movimiento de
    RITA, ni en el registro ni en el payload ni en el informe. Si no se puede leer o no valida, no se usa: sin ATENCIÓN
    y con una línea en el informe (decisión de Pio del 2026-12-30).
  - **Escritura en la base: rol `cf_banco` y una RPC de solo inserción, desde la tarea de las 07:00 (D55-1, DECISIÓN
    DE PIO, 2026-12-29; `src/banco/f1.py` 1.4.0, `src/banco/escritura_bd.py` y `ejecutar_banco_f1.ps1`; migración 55,
    `sql/migrations/55_cf_banco_f2.sql`, PREPARADA, NO APLICADA).** El F1
    construye siempre el payload de `cf_banco_registrar_ejecucion(jsonb)` y en sombra lo deja en
    `banco_AAAA-MM-DD_payload.json`, junto al informe y fuera de cualquier repositorio. Solo escribe si se cumple
    todo: la conexión de `cf_banco`, los vencimientos de la base (`--base`), el extracto `UNIDO` o `SIN_CAMBIOS`, la
    55 en la base, la puerta git bien y ningún bloqueo del payload.
    - `cf_banco` solo tiene EXECUTE de esa RPC: security definer, solo inserción, falla cerrada. La RPC exige el flag
      `banco_f2_escritura` (`cf_banco_configuracion.escritura`), que nace apagado y enciende Pio.
    - La conexión va cifrada con DPAPI en `C:\ControlFarmacias\credenciales\banco_f2_db_url.dpapi`; la crea Pio en la
      ventana (orden de Pio del 2026-12-31). Primero fija la contraseña con
      `pruebas/auditoria_55/fijar_contrasena_cf_banco.py`: solo sale del PC el verificador SCRAM, como en la 50.
      Después crea el fichero con `pruebas/banco/crear_conexion_banco_f2.ps1`, que lo guarda solo si
      `python -m src.banco.escritura_bd --probar` da OK. Esa prueba es de solo lectura: `current_user` = `cf_banco` y
      EXECUTE de la RPC, sin llamarla. Guion: `pruebas/auditoria_55/VENTANA_55.md`; el flag se enciende antes de la
      carga inicial, porque con el flag apagado la RPC no escribe. `ejecutar_banco_f1.ps1` la descifra solo para su proceso en `CONTROLFARMACIAS_BANCO_F2_DB_URL`, que
      nunca es variable de usuario ni de sistema; la URL nunca está en claro en un fichero.
    - Sin ese fichero, o con el flag apagado (la RPC responde `FLAG_APAGADO`): sombra, sin ATENCIÓN.
    - Con el fichero, si falta cualquiera de las demás condiciones, la RPC rechaza o hay un error: ATENCIÓN
      `ESCRITURA:<código>`. Del error solo sale un código: el de la RPC, el SQLSTATE o, sin SQLSTATE, la clase de la
      excepción; nunca el texto del driver.
    - Un bloqueo del payload da ATENCIÓN `F2:<código>`, también en sombra.
  - Extracto cada decena (F1-1). Cada extracto nuevo se une al registro solo si el tramo solapado coincide
    movimiento a movimiento y por orden (fecha, fecha valor, importe y saldo) y el saldo encadena en la costura
    (obligatorio); sin solape, solape distinto o más de un encaje: no se une (fallo cerrado). El mismo fichero que la
    vez anterior: `SIN_CAMBIOS`.
  - **Huella del concepto en el solape (DECISIÓN DE PIO, 2026-12-22; `registro.py`):** el banco puede cambiar el
    texto de un movimiento entre dos descargas. Una huella distinta solo se admite si el movimiento no es de
    proveedor ni con el concepto antiguo (la clase guardada y, si se guardó el concepto, su clase recalculada) ni con
    el nuevo; si cualquiera de los dos es de proveedor, `UNION:SOLAPE_HUELLA_PROVEEDOR` (fallo cerrado). El registro
    conserva la fila antigua y el informe da el recuento de huellas cambiadas.
  - **Lista cerrada de conceptos (F1-6, corregida por Pio):** solo conceptos de empresa, en
    `src/banco/conceptos.py`. «ALLIANCE HEALTHC.» y «ALLIANCE HEALTHAC» son Alliance; HEFAME aparece como
    «HDAD.FMCTCA.MEDIT», «HDAD.FARM…» o «HDD…»; INCOFAR VALLES es otro proveedor de mercancía (fila 86 del cashflow),
    nunca Alliance; ALLIANZ es un seguro. El resto de movimientos solo se guarda con su clase (traspaso, nómina,
    Bizum, transferencia u otro) y una huella, sin texto.
  - **Cada factura se paga desde la cuenta de la farmacia a la que va dirigida (Pio, 2026-12-19).** Excepciones
    conocidas: Cofares 1.176,31 € (15/06) y las dos luces de Fenie (284,06 € el 14/09 y 204,57 € el 19/10), de RITA
    pagadas desde PIO: `POR_CUENTA_DE_RITA`, no se casan. El préstamo de Alliance (4.120,24 €) tampoco.
  - **Emparejamiento:** mismo proveedor (CIF del maestro de emisores), importe exacto, fecha de operación (F1-2) a
    ±3 días (F1-3); primero uno a uno y después un cargo = suma de vencimientos del mismo proveedor y la misma fecha.
    Más de una solución: `AMBIGUO`, sin elegir, el cargo y todos los vencimientos que aparecen en alguna de sus
    soluciones. Un vencimiento sin cargo pasa a `VENCIDO_SIN_CARGO` tras 5 días
    laborables (F1-5). Pagos por transferencia (una farmacia a la que se paga así y algún otro esporádico al año):
    si un movimiento sin proveedor tiene el importe exacto, `REVISAR_TRANSFERENCIA`, para revisar y no como error.
  - **Informe** `banco_AAAA-MM-DD.md` (+ `.json`) con primera línea «BANCO OK» o «ATENCIÓN: …» y el saldo real del
    último movimiento. ATENCIÓN por fallo del extracto o de la unión, ambiguos, vencidos sin cargo, extracto de más
    de 12 días y cargos sin vencimiento desde el 02/12 de proveedores con vencimientos en la base. Los anteriores
    (diferencias de Alliance del 01/06 al 01/12 y facturas anteriores al corte) van en lista aparte, sin ATENCIÓN
    (F1-7); los proveedores sin vencimientos en la base (laboratorios, hasta la 52), agregados y sin ATENCIÓN.
  - **Vencimientos de la base en solo lectura con `cf_lectura` (F1-4; DECISIÓN DE PIO 2026-12-19: su contraseña de
    siempre, la de la web, que no cambia).** `src/banco/vencimientos_bd.py`: destino demostrado antes de conectar
    (proyecto de producción y usuario `cf_lectura`), transacción `REPEATABLE READ` de solo lectura, comprueba
    `current_user` = `cf_lectura` y `transaction_read_only` = on, solo SELECT (desde la 1.4.0, los vencimientos de las
    facturas de PIO de `cf_vencimientos_con_abonos`, con los abonos de Dermofarm aplicados, y, si la 55 está en la
    base, sus casaciones firmes no anuladas; filtro por farmacia en la consulta además de la RLS), rollback siempre. Ninguna RPC ni DML. Vencimientos sin fecha, sin
    importe o sin número: `VENCIMIENTOS_INCOMPLETOS` (ATENCIÓN). Lectura fallida: ATENCIÓN
    `VENCIMIENTOS_BASE:<código>` y no se casa nada. Los errores nunca llevan la contraseña.
  - **Conexión cifrada con DPAPI**, como la del lector IA: la crea Pio con `pruebas/banco/crear_conexion_banco.ps1`
    (terminal de despliegue, puerta git abierta; pide la contraseña sin mostrarla, la prueba en solo lectura y solo
    entonces guarda `C:\ControlFarmacias\credenciales\banco_db_url.dpapi`). `ejecutar_banco_f1.ps1` (para la tarea
    de las 07:00, que crea Pio) la descifra solo para su proceso en `CONTROLFARMACIAS_BANCO_DB_URL`. Esa variable
    nunca es de usuario ni de sistema, y la URL nunca está en claro en un fichero.
  - **Códigos de salida (DECISIÓN DE PIO, 2026-12-21; `f1.py` 1.2.0 y `ejecutar_banco_f1.ps1`):** 0 = informe escrito
    (BANCO OK o ATENCIÓN; lo dice su primera línea); 1 = excepción (solo se imprime su clase); 2 = uso incorrecto o
    salida dentro de un repositorio; 3 = fichero DPAPI ilegible; 4 = Python no arranca; 5 = conexión no configurada
    (informe con ATENCIÓN y sin vencimientos de la base). Si algo falla, nunca 0.
  - **Revisión de la mañana (`revisar_noche.py` 1.2.0, DECISIÓN DE PIO 2026-12-21):** de la tarea del banco solo
    vale el código 0; con él se lee únicamente la primera línea de `C:\ControlFarmacias\informes_banco\banco_<día
    siguiente a la noche>.md`. Sin ese informe, con una primera línea que no sea «BANCO OK» ni «ATENCIÓN: …» o con
    otro código: causa de ATENCIÓN de la noche. La ATENCIÓN del banco se muestra, pero no es causa.
  - **S4 de Fedefarma: la liquidación de intereses del capital social no pasa por el banco ni resta en el cashflow
    (DECISIÓN DE PIO, 2026-12-20; CF26-005132, −173,12, confirmada al capital social: ningún cargo de Fedefarma del
    25/06 al 31/07 la compensa).** Se reconoce solo por la marca de servicio de la 48 (`datos_extraidos.servicio`,
    `servicio_pio`) cuya lista de conceptos incluye `S4_INTERESES_CAPITAL_SOCIAL`, con el CIF de Fedefarma
    (F08173395); nunca por número, serie o importe. En F1 (`vencimientos_bd.py` 1.2.0) esos vencimientos quedan
    `FUERA_DEL_BANCO` (`S4_CAPITAL_SOCIAL`): no se casan, no son vencidos sin cargo y salen en una lista aparte del
    informe, sin ATENCIÓN. Sin la marca, el vencimiento se busca en el banco como siempre (falla cerrado). En el
    cashflow manda la web (autoridad del motor): con el mismo criterio, esas facturas no deben restar; hasta que la
    web lo aplique, no se considera hecho.
- **Farmacia (D1).** La misma fuente que facturas: `cf_configuracion.farmacias_habilitadas` (hoy solo PIO), en los
  triggers y en la RLS. No usa la excepción por módulo de Trabajadores. La marca es de la farmacia de su factura.
- **Vencimiento por `(factura_id, vencimiento_orden)`, sin claves externas (D7).** El trigger copia fecha e importe
  al marcar: si un reproceso los cambia, la web muestra la marca «a revisar», **nunca «pagado»**. No se marca un
  vencimiento sin importe o sin fecha.
- **Fecha de pago no posterior a hoy en `Europe/Madrid` (D3).** `DOMICILIADOS` (D2) exige forma `DOMICILIACION`,
  fecha de pago = fecha de vencimiento y vencimiento ya pasado.
- **Lectura (D4).** `cf_lectura` lee las tres tablas con la regla de farmacia de la 29, sin ejecutar ninguna función
  security definer (regla del 2BN, que se mantiene).
- **Únicos parciales** (una marca vigente por vencimiento y una forma vigente por CIF): un `ON CONFLICT` de la web debe
  repetir el predicado `WHERE NOT anulada`.
- **Contraseña de `cf_pagos_web`:** fijada por Pio fuera del repositorio, con SCRAM, tras H6-D (ver «Seguridad y
  operación»); prueba de acceso `ACCESO_OK` (2026-11-17, `pruebas/auditoria_h6/probar_acceso_cf_pagos_web.py`).
- **AUTORIZACIÓN EXPRESA DE PIO (2026-11-16, D8):** nombrar el rol del sistema **solo** en
  `sql/migrations/35_cf_pagos_marcas.sql` y su rollback, para quitarle los privilegios por defecto de Supabase sobre lo
  nuevo. Tests, scripts y documentación no lo nombran; cualquier otro fichero, autorización nueva.

## Cashflow (H7)

Decisiones de Pio (2026-11-17, C1–C8; 2026-11-18, E1–E7 y las dos propuestas de redondeo; 2026-11-22, respuestas
del hito H7). Diseño en `pruebas/auditoria_h7/DISENO.md`. **Migración 38** `CONFIRMADO POR TEST` en PostgreSQL 17
local y **desplegada en producción** en el H7-D, 2026-11-22, con confirmación explícita de Pio (`APLICADA`, postcheck
por fila OK, prueba de acceso de `cf_lectura` `ACCESO_OK`; ver ESTADO_ACTUAL). El script de importación
(`src/cashflow/importar_cashflow.py`, hito 38-B) está `CONFIRMADO POR TEST` en local y **`CONFIRMADO EN
PRODUCCIÓN`**: primera importación `MANUAL REAL` el 2026-11-22, con confirmación explícita de Pio (`OK`, vigente;
postcheck por fila: solo cambian las tablas de Cashflow; prueba de acceso de `cf_lectura` con datos `ACCESO_OK`;
ver ESTADO_ACTUAL). La tarea «ControlFarmacias - Importar Cashflow» (23:45, `NOCHE REAL`) la creó Pio el
2026-11-22. Esquema para la web en `docs/web/ESQUEMA_CASHFLOW.md`. **Excepción (DECISIÓN DE PIO, 2026-11-22):** los ensayos de la 37 y de la 38
entran en `SUITE_HISTORICA` en el commit del 38-B, no en el de su «D».

- **Excepción de farmacia:** RITA es visible en el módulo CASHFLOW **SOLO** con sus datos bancarios del Excel
  importado. Sus facturas siguen desactivadas: `cf_configuracion.farmacias_habilitadas` no cambia y facturas,
  albaranes, normalización y conciliación siguen solo PIO. La excepción es propia del módulo, nunca global.
- **Lista cerrada de `cf_lectura`:** la migración 38 la amplía con las cuatro tablas `cf_cashflow_*` (`SELECT`, con
  RLS sin funciones security definer, regla del 2BN): cuentas, saldos e importes visibles si su farmacia está en el
  módulo `CASHFLOW` o no tienen farmacia (`SL`); importaciones, todas. Ningún rol de la web, ni anon ni
  authenticated, tiene privilegios sobre ellas.
- **Permiso por módulo (C4):** `cf_modulos_farmacias` admite `CASHFLOW = {PIO, RITA}`; Trabajadores filtra por su
  propio módulo y no cambia.
- **Solo inserción:** nadie escribe directamente en las tablas. La única escritura es la RPC
  `cf_cashflow_registrar_importacion` (security definer, EXECUTE solo para el rol del sistema), que vuelve a validarlo
  todo en la BD y falla cerrado sin escribir nada. Un trigger rechaza `UPDATE` (`SOLO_INSERCION`), `DELETE` y
  `TRUNCATE` (`BORRADO_NO_PERMITIDO`); la única excepción es el cambio de `vigente` que hace la RPC. Una sola
  importación vigente; un hash no se importa dos veces; un `ERROR` no tiene importes ni saldos ni es vigente.
- **Cuadre (E1):** saldo inicial + Σ`RE` − Σ`RS` = saldo según fórmulas, con el signo de la celda (un `RS` positivo
  es una salida). En la BD, margen de 0,005 por importe redondeado de esa cuenta y decena (propuesta aprobada) y
  **ninguno por saldo redondeado** (decisión de Pio, 2026-11-22; reconfirmada ese día tras la primera simulación con
  el Excel real, opción (b): Pio corrige el Excel en origen). Importes y saldos llegan al céntimo.
- **Texto en importes (E2, ampliada por DECISIÓN DE PIO del 2026-11-22):** cuentan como vacíos el texto de fórmula,
  el de solo espacios y el contenido exactamente `=` (este, con aviso y recuento en el informe). Cualquier otro texto
  en un importe o en un saldo es `ERROR`.
- **Decenas:** empiezan el día 1, 11 o 21 y acaban el 10, el 20 o el último día del mes. E5: la decena sin saldo
  (primera de `SL`) no lleva importes. E7: el saldo de bancos vacío o distinto del de fórmulas nunca es error.
- **Categorías nuevas (C5):** las controla el script de importación (38-B); la RPC no las comprueba (decisión de
  Pio, 2026-11-22). **DECISIÓN DE PIO (2026-11-22):** un par (cuenta, categoría) es nuevo si no aparece en ninguna
  importación `OK` anterior de esa cuenta (no solo en la vigente). La noche no escribe nada (código 4) y no se
  registra como `ERROR`, para que el mismo fichero pueda aceptarse; solo la importación manual con
  `--aceptar-categorias-nuevas` los acepta.
- **Tarea de Cashflow en las puertas (C7; orden de Pio del 2026-11-22):** no es obligatoria ni previa, pero la noche
  y los preflights (2AT, 2BD-D en adelante y las series 2BJ/2BP) paran si está en ejecución.
- **Script de importación (38-B):** `python -m src.cashflow.importar_cashflow <NOCHE|MANUAL> <SIMULAR|REAL>
  [--aceptar-categorias-nuevas]`. Su **única escritura es la RPC de la 38**, con el cliente del sistema de la noche;
  nunca un `INSERT`. Lee en sesión READ_ONLY; nunca abre ni escribe el original (trabaja sobre una copia estable fuera
  del repositorio). `SIMULAR` no escribe en la BD. Puertas: git en `REAL`, ninguna tarea en ejecución, ninguna noche
  `EN_CURSO`, la 38 presente y la carpeta C1. **Puerta de tareas (orden de Pio del 2026-11-23):** lee cada tarea de
  ControlFarmacias por su nombre exacto, como la noche (nunca por comodín). Las cuatro tareas son obligatorias: si
  alguna no se puede leer o falta, para con `TAREAS_NO_DETERMINABLES`. Una tarea está en ejecución si su estado es
  `Running` o su último resultado es 267009. El texto del error de PowerShell queda en el informe (`tareas_error`),
  saneado: sin rutas, SID, correos ni cuentas. Postcheck por fila antes y después: solo cambian las filas de esa
  importación. Informe sin conceptos ni categorías. Lanzarlo pide confirmación (regla `ask` `*importar_cashflow*`).
  Concreciones en DISENO §10: las cuatro primeras, decididas por Pio el 2026-11-22; el resto, `PROPUESTA`.
- **Selección del fichero (C1 revisada, DECISIÓN DE PIO, 2026-12-08: el nombre del Excel puede cambiar):** en
  `C:\GoogleDrive\CASHFLOW` se importa el **único** Excel (`.xlsm` o `.xlsx`, sin contar los temporales `~$`), aunque
  su nombre no empiece por `CASHFLOW`, siempre que tenga las hojas PÍO, RITA y SL (si falta una, `HOJA_AUSENTE`:
  `ERROR`). Con 0 o con 2 o más no se importa nada: `ERROR` (`EXCEL_NO_ENCONTRADO` / `EXCEL_AMBIGUO:<n>`) con un aviso
  claro en el informe y en `resumen.txt` que nombra los ficheros. Antes: el único `.xlsm` que empezaba por `CASHFLOW`.
- **Postchecks:** `TABLAS_CASHFLOW` en la noche y en las series 2BJ y 2BP, fuera del criterio por fila e informadas
  aparte (`postcheck["cashflow"]`), sin afectar al veredicto, como Pagos.
- **Despliegue y acceso:** `pruebas/auditoria_h7/desplegar_38.py` (ensayado con la imitación del `postgres` de
  Supabase y ejecutado una sola vez en el H7-D) y `pruebas/auditoria_h7/probar_acceso_cf_lectura_cashflow.py`
  (terminal de Pio). Por orden de Pio (2026-11-22), `desplegar_38.py` solo se toca con Read/Edit y, fuera de su única
  ejecución en el H7-D, solo lo cargan los tests de `pytest tests/...`. No se vuelve a ejecutar: con la 38 aplicada,
  su precondición 1 falla cerrado.
- **Rollback** al esquema 37: falla cerrado si hay alguna importación (`ROLLBACK_38_CASHFLOW_CON_DATOS`).
- **Numeración (DECISIÓN DE PIO, 2026-11-19):** R20 = migración 36, defectos de extracción directos a REVISION = 37,
  Cashflow = 38 (antes 36 y 37). Cada migración exige la anterior.
- **Numeración (DECISIÓN DE PIO, 2026-11-25):** por orden de despliegue: R21 = 39, previsión de Cashflow (H7b) = 40,
  «Actualizar ahora» = 41. La 39 exige la 38.
- **Numeración (DECISIÓN DE PIO, 2026-11-26):** TA4-2 de Trabajadores = 41 y «Actualizar ahora» pasa a **42**. La
  autorización A4 de «Actualizar ahora» para nombrar el rol del sistema se reconfirma con Pio al implementar la 42.
- **Numeración (DECISIÓN DE PIO, 2026-11-27):** la **42** es el Paso 0 de FACTURAS-0 (contrato mínimo); «Actualizar
  ahora» pasa a la **43**. La autorización A4 se reconfirma con Pio al implementar la 43.
- **AUTORIZACIÓN EXPRESA DE PIO (C3, 2026-11-17; reconfirmada el 2026-11-19 tras renumerar):** nombrar el rol del
  sistema **SOLO** en `sql/migrations/38_*.sql` y su rollback. Tests, scripts y documentación no lo nombran; cualquier
  otro fichero, autorización nueva.
- **Importación:** su estado es `OK` o `ERROR`. El importe conserva el signo de la celda del Excel; no se deduce ni se
  invierte.
- **Previsión de Cashflow (H7b; DECISIONES DE PIO del 2026-11-23 y 2026-11-24; diseño en
  `pruebas/auditoria_h7b/DISENO.md`; OK de Pio al diseño corregido y a las concreciones de su §7 el 2026-11-26;
  migración 40 **desplegada en producción en el 40-D, 2026-11-26, con CONFIRMACIÓN EXPLÍCITA DE PIO**; prueba de
  acceso `ACCESO_OK`):**
  - El Cashflow será Norma 43 (real) + vencimientos (previsto) + apuntes manuales de la web (lo que no tiene
    factura); el Excel pasa a ser provisional. Mientras no haya Norma 43, todo lo anterior de esta sección sigue
    vigente. Solo previsión futura: nada de lo nuevo cambia lo pasado ni las tablas importadas.
  - Prioridad por cuenta, categoría, **concepto** y decena (H7B-D5, DECISIÓN DE PIO del 2026-11-25, corregida esa
    tarde a petición de la web): previsión = apunte > Excel > media (la primera que exista); **con vencimientos
    cuenta el mayor en valor absoluto** entre los vencimientos y esa previsión (los vencimientos son un mínimo); sin
    vencimientos, la previsión. Sin doble cómputo. Una sustitución confirmada por Pio anula el apunte. La web ha
    confirmado esta regla de prioridad (motor H7-REAL-8). Para los conceptos de la lista blanca la sustituye
    «manda la factura» (siguiente punto).
  - **«Manda la factura» (implementado en la web, commit `aab5d58` de `web/fase1`; DECISIONES DE PIO del 2026-12-04
    y 2026-12-11; el punto 4, DECISIÓN DE PIO, 2026-12-13). La web es la autoridad del motor; aquí solo se registra:**
    1. **Lista blanca `CONCEPTOS_CON_CIF`** en «RS Pago mayorista» de PIO: **ALLIANCE, COFARES y FEDERACIÓ**
       (Fedefarma con autoridad nocturna desde la noche del 11 al 12/12). Para ellos sustituye a «cuenta el mayor» de
       H7B-D5; el resto de conceptos sigue con «gana el mayor». Si la fila de un concepto de la lista blanca no
       aparece, vuelve a la regla anterior: no deja vencimientos fuera.
    2. **Decena cerrada o parcial:** plazo = mediana de (vencimiento − fecha de factura) por proveedor; ciclo de
       facturación del proveedor: Alliance por decena, Cofares por quincena, Fedefarma y laboratorios por mes
       (DECISIÓN DE PIO, 2026-12-04). Una decena está
       **cerrada** cuando ha pasado el fin del periodo de facturación que vence en ella más 5 días.
       - **Cerrada:** manda la factura, con aviso si difiere del Excel en 0,10 € o más o si la fecha cae fuera de
         ±3 días.
       - **Parcial:** cuenta el mayor entre lo facturado y la estimación (el Excel; si no hay, la media), con marca
         `p` y sin aviso.
    3. Si hay factura en la decena, el **apunte manual no suma**: se ve y se sugiere sustituirlo.
    4. Las **facturas de servicio de Fedefarma** (`NO_REQUIERE_CONCILIACION`, migración 48) cuentan en la fila
       FEDERACIÓ del Excel (DECISIÓN DE PIO, 2026-12-13). La web solo lee ese estado.
    5. **Préstamos de Alliance** (CREDIT ALLIANCE, «RS Pago préstamos»; al mes, el importe que carga el banco y entre
       paréntesis el del Excel: PIO 4.120,24 € (Excel 4.120,25) y RITA 4.476,18 € (Excel 4.476,19), el de RITA desde
       diciembre de 2025; hasta enero de 2029; DECISIÓN DE PIO, 2026-12-19): fuera de esta regla.
  - **La media no se define en la BD ni en el diseño (H7B-D4 corregida):** es la regla del motor de la web
    (`server/cashflow/cashflow.ts`, otro repositorio; la web es la autoridad): por cuenta + concepto, misma posición
    de decena (1–10, 11–20, 21–fin) de los **últimos 12 meses reales** (DECISIÓN DE PIO, 2026-11-25); RS Modelo, el
    mismo mes del año anterior.
  - **`CONCEPTOS_SIN_PREVISION` (DECISIÓN DE PIO, 2026-12-14; la web es la autoridad del motor, aquí solo se
    registra):** PAGOS PARA MEJORAR FARMA (PIO) y PAGOS MEJORAR FARMA (RITA) no llevan previsión por media ni por el
    año anterior. El Excel y los apuntes manuales de esos conceptos siguen contando.
  - **Fila por CIF (migración 51 de la web, `cf_cashflow_cif_fila`; APLICADA en producción el 2026-12-18 desde
    `342dfa1`, `POSTCHECK_OK` con 35 filas vigentes de PIO). La web es la autoridad del motor; aquí solo se registra
    (texto de la web del 2026-12-18):**
    - **DECISIÓN DE PIO (2026-12-14, decisión 5, con el añadido del 2026-12-16):** el vencimiento de una factura con
      CIF va a la fila de su cuenta en `cf_cashflow_cif_fila`. Una fila es una categoría y un concepto exactos del
      Excel, con su regla y su ciclo de facturación.
      - `MANDA_FACTURA`: si la decena está cerrada, manda la factura, con aviso si difiere; si es parcial, sigue la
        regla de H7-VENC-3.
      - `GANA_MAYOR`: gana el mayor en valor absoluto entre la suma de los vencimientos de la fila y la estimación
        (apunte, Excel o media). Sus abonos ni suman ni restan y van al bloque gris «Abonos pendientes de aplicar».
    - **DECISIÓN DE PIO (2026-12-16):** «DERMOFARM (CUMLAUDE)» y «DERMOFARM (SENSILIS)» comparten el CIF A08283624 y se
      unen en una sola fila, DERMOFARM. Las filas de la tabla tienen que coincidir con conceptos del Excel de su
      cuenta: `concepto_sin_coincidencia` debe valer 0 tras la carga.
    - Vencimiento con CIF sin fila vigente: no suma. Se ve en el bloque gris «Facturas sin fila del cashflow», con el
      total en € en el título y un aviso naranja en la cabecera.
    - Vencimiento sin CIF: se busca por nombre comercial exacto, la regla anterior a la 51.
      - Si el nombre coincide con una sola línea, suma en ella.
      - Si coincide con varias, no suma y va al bloque «Vencimientos ambiguos», uno por uno, con su motivo e importe,
        con su total y con aviso naranja.
      - Si no coincide con ninguna, va a «Fuera de la previsión» como «sin concepto».
    - Si la tabla no existe, no se puede leer, tiene filas no válidas o no tiene filas vigentes, se aplica la regla
      anterior con un aviso gris. Nunca se deja fuera un vencimiento por ese motivo.
    - **check:real tras la 51 (2026-12-18):** `cif_fila_disponible` sí, 35 filas, `no_localizados` 0, sin fila 0,
      abonos pendientes 0, ambiguos 0, `concepto_sin_coincidencia` 0; 41 vencimientos futuros enlazados por CIF
      (113.632 €).
  - **Revisión del 2026-12-17 (web): ningún vencimiento deja de sumar sin verse en pantalla.**
    - Todo vencimiento futuro que no suma se ve en un bloque, en «Fuera de la previsión» o en el desglose de su celda.
      La excepción es el vencimiento de una decena real ya pagado, que no se muestra porque ya está en el banco.
    - check:real:
      - `vencimientos_futuros_no_localizados` = 0;
      - `vencimientos_futuros_excluidos_sin_fila` = `venc_sin_fila`;
      - `vencimientos_futuros_excluidos_abono_pendiente` = `venc_abonos_pendientes_aplicar`;
      - `venc_sin_fila`, `venc_abonos_pendientes_aplicar`, `venc_ambiguos` y `vencimientos_decena_real_sin_pagar`
        llevan cada una `_eur`, `_negativa`, `_eur_disponible` y `_sin_importe`.
    - Los totales de lo que no suma son cargos menos abonos, contando solo los de importe y sentido conocidos. Si no
      hay ninguno conocido, el total es nulo, nunca 0.
  - **Normalización del CIF en la web (chat de facturas, 2026-12-17; H7-LAB-1c, 2026-12-18):**
    - En la web, una sola función normaliza el CIF para comparar: pasa a mayúsculas, quita espacios, guiones, puntos y
      cualquier otro carácter que no sea letra o cifra, y quita el prefijo «ES» solo si lo que queda es un NIF, CIF o
      NIE español válido, con formato y dígito de control.
    - Lo que guarda la web (`proveedores_forma_pago.cif` y `cf_cashflow_conceptos.proveedor_cif`) va normalizado y
      debe cumplir el formato del CHECK de la 54, el mismo que el de la 51:
      `^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$`.
      - Si no lo cumple, la web lo rechaza con un mensaje claro y no lo envía.
      - Si lo rechaza la base de datos, se muestra el mismo mensaje.
    - Orden de despliegue: 51 → H7-LAB-1c subido → 54 (ver «migración 54» en «Extractores locales», tras la migración 53). Antes de aplicar la 54,
      ninguna de las dos tablas puede tener un CIF fuera del formato, porque entonces la 54 falla entera. La 54 se
      aplicó el 2026-12-19 con las dos tablas vacías: desde entonces la base de datos rechaza lo que no cumple el
      CHECK.
  - **40-D (2026-11-26):** `desplegar_40` `APLICADA` una sola vez (7/7 precondiciones, 5/5 postcondiciones); **no se
    vuelve a ejecutar**: con la 40 aplicada su precondición 1 falla cerrado. Se informa a la web del nombre del rol
    `cf_cashflow_web`, sin credenciales (`docs/web/ESQUEMA_CASHFLOW.md`).
  - **Excepción de RITA ampliada, solo en Cashflow:** además de sus datos bancarios del Excel importado, sus apuntes
    manuales de Cashflow. `farmacias_habilitadas` no cambia y sus facturas siguen desactivadas. Rige desde el 40-D
    (2026-11-26).
  - **Migración 40** (`sql/migrations/40_cf_cashflow_prevision.sql`, exige la 39). Tablas:
    - `cf_cashflow_conceptos`: conceptos nuevos, cada uno de una categoría de la plantilla. Llevan `proveedor_cif`
      opcional, con un concepto vigente por CIF y cuenta.
    - `cf_cashflow_recurrentes`: mensual, trimestral o anual; el día 29–31 cae el último día del mes; el inicio es
      la primera ocurrencia.
    - `cf_cashflow_apuntes`: sueltos, con importe > 0, y anulaciones de una ocurrencia, sin importe.
    - `cf_cashflow_apuntes_historial`: lo escribe un trigger y es solo de inserción.
  - **Reglas en la BD:**
    - Solo anular: `anulado` de false a true, con motivo; `anulado_por` y `anulado_at` los pone el trigger
      (`SOLO_ANULAR`). Nadie borra ni vacía (`BORRADO_NO_PERMITIDO`).
    - El autor sale de `cf.autor` (`AUTOR_AUSENTE`).
    - Al dar de alta, falla cerrado si:
      - la cuenta no es `PIO` o `RITA` (`CUENTA_NO_VALIDA`) o su farmacia no está en el módulo `CASHFLOW`
        (`FARMACIA_NO_HABILITADA`);
      - no hay importación vigente (`SIN_IMPORTACION_VIGENTE`);
      - la categoría no está en la plantilla de la cuenta en la vigente (`CATEGORIA_FUERA_DE_PLANTILLA`);
      - el concepto no está en la plantilla ni en `cf_cashflow_conceptos` (`CONCEPTO_DESCONOCIDO`);
      - el importe no es > 0 (`IMPORTE_NO_POSITIVO`);
      - la fecha no es posterior al fin de la última decena con saldo de bancos de la vigente (`FECHA_NO_FUTURA`;
        sin esa decena, `SIN_SALDO_DE_BANCO`).
  - **Ocurrencias:** se calculan al leer con `cf_cashflow_ocurrencias(desde, hasta)` (stable, security invoker).
    Devuelve las del intervalo sin las anuladas una a una; que solo cuenten las futuras lo aplica el motor de la web.
    La BD no elige la fuente por celda ni calcula la media.
  - **Sustitución confirmada por Pio (H7B-D6):** al anular un apunte suelto, o al anular una ocurrencia, se guarda
    la factura y el orden del vencimiento, validados (existe y es de la farmacia de la cuenta). Un vencimiento
    sustituye a un solo apunte.
  - **Rol de escritura de la web `cf_cashflow_web`:** `LOGIN`, sin contraseña en el repositorio (Pio la fijó con
    SCRAM en el 40-D, fuera del repositorio). Permisos:
    - `SELECT` e `INSERT` en las tres tablas;
    - `UPDATE` solo de `anulado` y `motivo_anulacion`, y en apuntes también de `sustituido_factura_id` y
      `sustituido_vencimiento_orden`;
    - `SELECT` del historial;
    - `EXECUTE` solo de las dos funciones de lectura y de la de su RLS.

    No lee las tablas importadas, facturas ni vencimientos: la web los lee con `cf_lectura`.
  - **`cf_lectura`:** `SELECT` de las cuatro tablas nuevas y `EXECUTE` de las dos funciones de lectura, con la RLS del
    módulo `CASHFLOW` y sin funciones security definer (regla del 2BN).
  - **El sistema no las lee:** la noche y las series 2BJ/2BP las informan aparte en `TABLAS_CASHFLOW`, sin afectar
    al veredicto.
  - **Rollback** al esquema 39: falla cerrado con datos (`ROLLBACK_40_CON_DATOS`).
  - **Despliegue y acceso:**
    - `pruebas/auditoria_h7b/desplegar_40.py`, ensayado con la imitación del `postgres` de Supabase; solo se toca
      con Read/Edit y solo lo cargan los tests; sus ensayos y los del rollback están en `SUITE_HISTORICA` desde el
      40-D;
    - `pruebas/auditoria_h7b/probar_acceso_cf_cashflow_web.py`, que se ejecuta en la terminal de Pio, con la
      contraseña en `CF_CASHFLOW_PASSWORD`.
  - **AUTORIZACIÓN EXPRESA DE PIO (2026-11-24; reconfirmada el 2026-11-26):** nombrar el rol del sistema **solo** en
    `sql/migrations/40_*.sql` y su rollback, para quitarle los privilegios por defecto de Supabase sobre lo nuevo.
    Tests, scripts y documentación no lo nombran.

## Automatización Alliance

Decisiones de Pio (2026-11-12) en `pruebas/auditoria_auto_alliance/DISENO.md` (D1–D7 y plan de hitos). Hito AUTO-A
**solo local** (`CONFIRMADO POR TEST`); migración 32 **desplegada en producción** (AUTO-32-D, 2026-11-13); 4 noches
`SOMBRA` con `NOCHE_OK` (AUTO-S, 14→15 a 17→18/11). **AUTO-ON (CONFIRMACIÓN EXPLÍCITA DE PIO, 2026-11-18):** el `.bat`
pasa a `REAL` y Pio enciende los dos flags. Primera noche `REAL` con 5 + 5.

- **Apagar (vuelta atrás):** Pio pone los dos flags en `false` en el editor SQL. El efecto es inmediato: la BD no
  entrega más claims `AUTOMATICO`, y si la noche está en marcha termina con normalidad. Con el `.bat` en `REAL` y los
  flags apagados, la noche para en la puerta (`REAL_CON_FLAGS_APAGADOS`) sin escribir nada más que su fila. Para
  dejarlo limpio, Pio deshabilita la tarea o se devuelve el `.bat` a `SOMBRA` con un commit. Lo hecho no se deshace
  solo.
- **Con los flags encendidos,** las series 2BJ y 2BP y los preflights de despliegue fallan cerrados (exigen los flags
  apagados): una tanda manual o un despliegue requieren que Pio apague los flags durante esa ventana.

- **Orquestador nocturno** (`runtime_supabase/noche_automatica.py`, tarea de las 22:15 como `Usuari` con
  `ejecutar_automatizacion_alliance.bat`): modos `SOMBRA` (flags apagados; su única escritura es la fila de resumen
  nocturno, decisión de Pio) y `REAL` (claims `AUTOMATICO`, que exigen los flags en la BD; cada fase solo con su flag).
- **Puertas:** las dos tareas de esta noche terminadas con código 0; flags según el modo; Luna `false`; solo PIO;
  tolerancias R11 certificadas; 0 locks, claims y NORMALIZANDO; migraciones presentes; puerta git; ninguna noche
  anterior `EN_CURSO`.
- **Paradas** (cortan la noche): puerta fallida, excepción, huérfano o claim vivo, documento o factura reclamados
  distintos del previsto, resultado real distinto del simulado, fila ajena cambiada (postcheck 2AX por fila).
- **Para revisar** (fin de la conciliación de esa noche, sin reclamar): n.º 1 que simula un resultado distinto de
  `CONCILIADA` (D2, revisión tras un mes de uso), que no es Alliance (R19) ni, desde el 2026-12-09, Cofares (motivo
  `NO_ALLIANCE`, N2) o con una revisión R18 pendiente. Con la pieza 2 (encendida desde el 2026-12-09) se aparta sin
  reclamarla y la noche sigue.
- **Límites (D5):** 5 + 5 hasta 3 noches `REAL` buenas seguidas; después 20 + 20; una `PARADA` reinicia la cuenta;
  60 minutos; una sola noche por fecha (fila de `cf_noches_automaticas`).
- **Migración 32** (`cf_noches_automaticas`): lectura para `cf_lectura`; nada para anon, authenticated ni PUBLIC.
  **AUTORIZACIÓN EXPRESA DE PIO (2026-11-12):** nombrar el rol del sistema **solo** en
  `sql/migrations/32_cf_noches_automaticas.sql` y su rollback (excepción a la regla permanente del 2BS) para darle
  `SELECT`, `INSERT` y `UPDATE` sobre la tabla y quitarle `DELETE`, `TRUNCATE`, `REFERENCES` y `TRIGGER`.
  `desplegar_32.py` lo comprueba sin nombrarlo (un único beneficiario además del propietario y `cf_lectura`, con
  lectura y escritura y sin borrado). Tests, scripts y documentación no lo nombran; cualquier otro fichero,
  autorización nueva.

## Capacidades no implementadas

- Conciliación bancaria: **NO IMPLEMENTADA**.
- Norma 43: **NO IMPLEMENTADA**.
- Telegram: **NO IMPLEMENTADO**.
- Interfaz web: **PARCIALMENTE IMPLEMENTADA** (Pio, 2026-11-12). Vive fuera de este repositorio. Lee Supabase con
  `cf_lectura` (R9 de lectura).
  **Escrituras de la web permitidas: lista explícita y cerrada (DECISIÓN DE PIO, 2026-11-26, pedida por la web).**
  Cualquier otra escritura de la web requiere una decisión nueva de Pio y su migración.
  1. **Trabajadores**, con `cf_trabajadores_web` (migraciones 31, 33, 34 y 41; ver «Trabajadores»).
  2. **Pagos**: marcas de pago y forma de pago por proveedor, con `cf_pagos_web` (migración 35; ver «Pagos (H6)»).
  3. **Cashflow**, con `cf_cashflow_web` (**migración 40**; ver «Cashflow (H7)»): apuntes, recurrentes y conceptos,
     sus anulaciones y sus sustituciones, según `docs/web/ESQUEMA_CASHFLOW.md`. Lo importado del Excel no lo escribe.
     Desde la **migración 51** (APLICADA el 2026-12-18; DECISIÓN DE PIO, 2026-12-18), también `cf_cashflow_cif_fila`: solo alta (`INSERT`) y baja
     (`UPDATE` de `vigente`), sin borrar (`BORRADO_NO_PERMITIDO`, `SOLO_BAJA`) y con la RLS del módulo `CASHFLOW`.
     Esta tabla no usa `cf.autor`: cada fila lleva en `cita` la decisión de la que sale.

  En las tres: **autor por transacción** (`cf.autor`, sin autor se rechaza; salvo `cf_cashflow_cif_fila`, que lleva
  `cita`) y **anular, nunca borrar** (sin `DELETE`
  ni `TRUNCATE`). RITA en Cashflow sigue limitada a sus datos (excepción del 2026-11-17), también en los apuntes.
- Beiersdorf: **SIN EXTRACTOR IMPLEMENTADO**.

Estado a 2026-09-24: `NO ENCONTRADO` en el código vigente. No se presentan como
módulos parciales.

## Pruebas

- **Tablas que escribe la web en los postchecks (Pio, 2026-11-13 para Trabajadores; 2026-11-16 para Pagos, H6):**
  `TABLAS_TRABAJADORES` y `TABLAS_PAGOS` (`noche_automatica.py`) quedan fuera del snapshot 2AX y del criterio por
  fila de la noche y de las series 2BJ/2BP; se informan aparte y **no hacen fallar el veredicto**.
- **Puerta de tareas (Pio, 2026-11-15):** las tres tareas son obligatorias, también «ControlFarmacias -
  Automatizacion Alliance» (`auditoria_readonly.TAREAS_ESPERADAS`).

- **Criterio de postcheck de privilegios (Pio, Hito 2AX, 2026-09-29)** para todo
  despliegue futuro: (1) producción antes vs después: solo cambian los objetos
  del alcance de la migración; (2) los objetos del alcance quedan iguales a la
  referencia local; (3) los objetos fuera de alcance quedan idénticos antes y
  después. Cualquier otra diferencia → PARAR (sin rollback sin confirmación de
  Pio). Las diferencias conocidas del baseline local fuera de alcance no son
  motivo de parada si cumplen (3).
  **Exclusión explícita (Pio, 2026-11-06, Hito 2BQ):** los esquemas internos de Supabase (`auth`, `storage`,
  `graphql`, `realtime`, `vault`, `pgsodium`, `pgsodium_masks`, `supabase_functions`, `net`, `cron`) no se comparan
  con la referencia local (2): la base local no los reproduce. Siguen dentro de (1) y (3), antes frente a después.
  Desde el 2BQ la base local reproduce todo lo demás (0 diferencias frente a la captura del intento 3 del 2BN-D):
  una diferencia nueva con la referencia es motivo de parada, no una excepción.
- **Preflight de propietarios (2AX):** ningún objeto de `public` con propietario
  distinto de `postgres`; si aparece → PARAR.
- **Norma de Pio (Hito 2AX, 2026-09-28):** todo script de despliegue productivo
  se ensaya COMPLETO en local antes de usarlo en producción: de principio a fin
  (verificación de SHA contra el commit, precondiciones, aplicación, commit y
  registro) contra un PostgreSQL 17 local que reproduzca la matriz y los
  privilegios de producción, más un segundo ensayo que debe fallar en
  precondiciones y revertir sin cambios. Además, su consulta de precondiciones
  se ejecuta antes en producción en una transacción READ_ONLY. Motivo: el primer
  intento de desplegar la 19 falló por un `select` omitido en las precondiciones
  (sin cambios en producción). Referencia:
  `tests/facturas/runtime_supabase/test_ensayo_despliegue_19_2ax.py`.
- **Norma de Pio (Hito 2BN-D, 2026-11-05): todo ensayo de despliegue usa un rol que imita al `postgres` de
  Supabase**, nunca un superusuario: LOGIN, `CREATEROLE`, `REPLICATION`, `BYPASSRLS`, **sin** `SUPERUSER`, con
  los privilegios de propietario de `public` (miembro de `postgres` con herencia y sin poder adoptarlo).
  Helper: `pg17_local.rol_supabase` / `sql_como_supabase` (rol `cf_postgres_supabase`); la conexión del ensayo
  del script de despliegue y el rollback se hacen con ese rol. Motivo: el primer despliegue de la 29 se revirtió
  en producción por un `ALTER ROLE … NOSUPERUSER` que local aceptaba como superusuario. Se aplica a los
  despliegues pendientes desde el 2BN-D (los ya desplegados no se reensayan).
- **Norma de Pio de tests antes de commit (Hito 2BE-D, 2026-10-29), sin excepciones:**
  - **suite completa con `pg17_local`** (desde el Hito SUITE, `pytest tests/ -m "not historica" --basetemp=<propio>`,
    en paralelo, con Docker disponible: ningún test `pg17_local` omitido) **más la histórica** cuando la exige el
    Hito SUITE (abajo), si el commit toca `src/`, `sql/`, scripts de despliegue o cualquier código que
    acceda a Supabase o Farmatic, también las herramientas de `pruebas/`;
  - si solo toca documentación: **suite rápida** (`pytest tests/ -m "not pg17_local" --basetemp=<propio>`);
  - en la duda: suite completa.
  - La suite exigida se ejecuta sobre el estado exacto que se commitea y debe quedar en verde (0 failed,
    0 errors).
  - **Orden antes de un commit de código (DECISIÓN DE PIO, 2026-12-13):** suite rápida → `revisor-reglas` →
    suite completa → histórica (cuando se exige) → commit. Así, cuando el revisor pide cambios, no se repite la
    suite completa. Si la suite obliga a cambiar código, se repite el revisor. **Mientras los hooks no cambien**,
    el revisor que va antes de la suite completa da FAIL solo en T2 (aún no hay suite completa en verde sobre esa
    huella) y la barrera exige un PASS posterior de la misma huella (`estado_git.py`, `_veredicto_grupo`): tras la
    suite completa (y la histórica), se vuelve a pasar el revisor sobre el mismo árbol antes del commit. Nunca a la
    vez que una suite.
  - **Evidencia mecánica (Hito 2BH, 2026-10-30):** cada ejecución de pytest añade una línea a
    `logs/agentes/suites.jsonl` (`tests/registro_suite.py`) con la huella exacta del árbol probado (la de la
    barrera de commit, calculada al empezar y al terminar), passed/failed/errors/skipped, fechas, alcance
    (`total`, `completa`, `historica`, `rapida` o `parcial`, Hito SUITE) y `verde`. «Documentación» = ficheros
    `.md` fuera de `.claude/`.
    - La **barrera de commit** exige una línea con la huella actual, alcance suficiente y en verde
      (`commit_sin_suite`, `commit_suite_roja`).
    - `revisor-reglas` (T2) comprueba una línea con `base` = HEAD, `rutas` = `git status`, alcance suficiente y
      `verde`. **Desde el 2BS** no lee el registro: ejecuta `tests/consultar_suite.py`, un script de solo lectura
      que responde `PASS`/`FAIL` con el resumen de la línea válida y sin exponer el fichero.
    - Ya no basta con declarar la suite en el encargo.
    - **Excepción de Pio (2026-11-02):** un FAIL de `revisor-reglas` cuya **única** regla fallida es T2 no
      bloquea el commit si hay un PASS posterior de la misma huella (y la suite registrada sigue exigida).
      Cualquier otro FAIL, o un FAIL sin el detalle de reglas registrado (solo se registra si la tabla trae
      las 14 reglas, cada una una vez y con un resultado reconocido), sigue bloqueando. Hooks:
      `registrar_uso_agente.py` (`reglas_fail`) y `estado_git.py` (`_veredicto_grupo`).
    - **INCONCLUSO (DECISIÓN DE PIO, 2026-11-14):** cuando un bloqueo (hook o denegación) impide a
      `revisor-reglas` comprobar una regla, la marca `INCONCLUSO`, no `FAIL`, y su veredicto es
      `VEREDICTO: INCONCLUSO` si no hay ningún `FAIL`. Un INCONCLUSO **más un PASS posterior sobre la misma
      huella** no bloquea el commit; sin ese PASS, bloquea (`commit_revisor_inconcluso`). Un **FAIL real sigue
      bloqueando** siempre. Fallo cerrado: un INCONCLUSO sin la tabla completa y fiable, o con algún `FAIL` en la
      tabla, cuenta como FAIL; un PASS cuya tabla trae alguna regla INCONCLUSO cuenta como INCONCLUSO. Hooks:
      `registrar_uso_agente.py` (`veredicto_revisor`, `reglas_inconclusas`), `estado_git.py`
      (`_veredicto_grupo`) y `barreras_agentes.py` (`barrera_commit`).
- **Hito SUITE (DECISIONES DE PIO D1–D8, 2026-11-20; diseño y medición en `pruebas/auditoria_suite/DISENO.md`):**
  - **Suite paralela:** pytest-xdist **3.8.0**, fijado en `requirements-tests.txt` y exigido por `pytest.ini`
    (`required_plugins`); `addopts = -n 8 --dist loadgroup` (8 tras medir 4 y 8 workers, D2). Cada worker tiene su
    propio contenedor `pg17_local` sin red; los ensayos de despliegue usan **un contenedor TCP limpio por módulo**
    (solo 127.0.0.1; D5 corregida por Pio: uno por worker no vale, porque los roles son comunes al clúster). Reparto
    por **familia de plantillas** (`FAMILIAS`, D3). `-n 0` ejecuta en serie.
  - **Módulos de banco de PDF en un solo worker (mejora A, DECISIÓN DE PIO, 2026-12-13):** los módulos que preparan
    su banco de PDF reales en una fixture de módulo llevan su propio `xdist_group` (`tests/grupos_banco_pdf.py`,
    `BANCOS_PDF`; lo aplica `tests/conftest.py`), para que el banco se prepare una sola vez por ejecución y no una
    por cada worker que recibe un test del módulo. No cambia ningún test ni comprobación. Medición previa del
    2026-12-13: 4811 passed en 17:00, ~28 min sumados de bancos repetidos. Un módulo nuevo de este tipo entra en
    la lista. La caché del texto de los PDF (B) y la cadena de plantillas PG17 única por ejecución (C) quedan
    descartadas por ahora (Pio, 2026-12-13).
  - **Alcances del registro:** `total` (sin `-m`), **`completa`** (`-m "not historica"`, la de cada commit de
    código), `historica` (`-m historica`), `rapida` (`-m "not pg17_local"`) y `parcial`. Con xdist solo escribe el
    proceso principal.
  - **Suite histórica (D4):** ensayos de despliegue y rollbacks de migraciones ya desplegadas, en `SUITE_HISTORICA`
    (`tests/facturas/runtime_supabase/conftest.py`). Al desplegar una migración, sus ensayos entran ahí en el
    commit del «D». La barrera exige la histórica (o total) en verde:
    - **sobre la misma huella**, y **solo** entonces (PERMISOS-1, DECISIÓN DE PIO, 2026-11-27), si el cambio toca
      `sql/migrations/`, un `desplegar_*` o `preflight*` de `pruebas/`, `pg17_local.py`, ese `conftest.py`, un
      módulo de `SUITE_HISTORICA`, `src/facturas/runtime_supabase/conciliacion.py`, `repositorios.py` o
      `puerta_git.py`. En cualquier otro commit de código no se exige: se retira la regla de 7 días. Si no se puede
      leer `SUITE_HISTORICA`, se exige (fallo cerrado);
    - **antes de cada despliegue:** la barrera bloquea la ejecución de un script `desplegar_<n>` sin histórica en
      verde sobre la huella actual (`despliegue_sin_historica`).
  - **Regla de reparación (D6, D7):** una ejecución parcial en verde equivale a la `completa` sobre su huella si,
    respecto de la última `completa`/`total` roja con la misma base:
    - **(a)** el árbol no ha cambiado, la roja tiene **como máximo 3** fallados y la **primera** parcial posterior
      los ejecuta todos (**1 repetición**);
    - **(b)** solo cambian módulos `tests/**/test_*.py` y la parcial ejecuta todos los fallados y **enteros** los
      módulos cambiados (como argumento, sin `-k`/`-m` ni deseleccionados). `tests/conftest.py`,
      `tests/facturas/runtime_supabase/pg17_local.py`, `tests/registro_suite.py`, `tests/consultar_suite.py` y
      cualquier otro fichero de `tests/` que no sea un módulo `test_*.py` **cuentan como código**;
    - **(c)** si toca código: suite completa.
    
    T2 (`tests/consultar_suite.py`) aplica las mismas reglas. **Suite en curso (PERMISOS-1, DECISIÓN DE PIO,
    2026-11-27):** el proceso principal de pytest deja una marca en `suites_en_curso/`, junto al registro, y la quita
    al terminar. Con una marca viva (proceso existente, 3 h o menos), `consultar_suite` responde `EN_CURSO` sin leer
    el registro y el revisor marca T2 `INCONCLUSO`. Un PASS posterior de la misma huella levanta ese INCONCLUSO, y
    también un FAIL **de proceso**: reglas fallidas solo en `{T2}` (`REGLAS_DE_PROCESO`). Nada más cuenta como de
    proceso. Hooks: `estado_git.py` (`completa_valida`,
    `historica_valida`, `suites_para_commit`, `es_despliegue`) y `barreras_agentes.py` (`barrera_commit`,
    `barrera_despliegue`; `commit_sin_historica`, `commit_historica_roja`).
  - **Excepciones expresas de Pio (2026-11-20, Hito SUITE):** Read y Edit, **sin scripts por Bash**, sobre los
    ficheros que nombran el registro de suites por ser su infraestructura —
    `tests/test_registro_suite_2bh.py` (solo para un fichero temporal en `tmp_path`),
    `.claude/hooks/barreras_agentes.py`, `.claude/hooks/estado_git.py`, `tests/test_hook_barreras_agentes.py` y
    `tests/consultar_suite.py`— y ejecutar sus tests con pytest. Nada se lee ni se escribe en `logs/agentes`.
    Cualquier otro fichero que lo nombre: autorización nueva. **PERMISOS-1 (OK de Pio al plan, 2026-11-27):**
    también `tests/registro_suite.py` y `tests/conftest.py`, solo con Edit, para la marca de suite en curso.
- Pytest debe usar directorios temporales mediante `CONTROLFARMACIAS_LOG_DIR` y
  `CONTROLFARMACIAS_DATA_DIR`.
- Los tests no pueden conectarse a Farmatic/Supabase reales ni escribir en
  `logs/` o `data/` productivos. Única excepción (2BH): el ejecutor de pytest, no un test, añade la línea de
  la ejecución a `logs/agentes/suites.jsonl`.
- Una suite verde demuestra solo lo cubierto por sus tests; no amplía autoridad
  productiva ni resuelve reglas funcionales pendientes.
