# Estado actual

Actualizado: 2026-12-29 (56B y 57 APLICADAS el 28/12; tanda 4 de la 52 y abonos 2700279906 y 2700282621 promovidos
el 29/12; abono de 31,50 sin promover, decisión de Pio); 2026-12-28, mediodía (detalle de conciliación albarán por albarán, READ_ONLY); 2026-12-28
(`desplegar_57` exige que despliegue `postgres`, orden de Pio; la importación admite por
su sha una lista cerrada de PDF de PIO fuera del alcance, opción 3, decisión de Pio; ventana 56B + 57 el 28/12 a las
17:00 con la opción 2); 2026-12-24 (noche 23→24 y F1 de la mañana; lector IA 0.13.0: `--sha` en todo FACTURES PIO y la IA
sin las subcarpetas excluidas de la importación; migración 57 PREPARADA, NO APLICADA, con la corrección del
recálculo de la 56B, decisión de Pio); 2026-12-23 (migración 56B PREPARADA, NO APLICADA; ventana única con la 57 y abonos que se promueven,
decisiones de Pio; lector IA 0.12.1: Excel abierto; noche 22→23 PARADA por la puerta git; F1 y pasada
IA de la mañana); 2026-12-22, noche (lector IA 0.12.0: hoja Facturas completa para Pio y `--solo-excel`; código de la 56B
aparcado fuera del repo); 2026-12-22 (noche 21→22; banco F1 1.3.0: extracto por la cuenta y huella en el solape; abono de
Dermofarm fuera de la base; lector IA 0.11.0 con lectura doble y `--sha`; decisión de los abonos de Dermofarm y del
gas de casa; migración 56 de los abonos de Dermofarm en `8272a62`, después EN REDISEÑO, NO DESPLEGAR: 56B en
diseño); 2026-12-19 (plan de la 52 y del banco F1 aprobado por Pio; banco F1 en sombra, `src/banco` 1.0.0, sin
conexión a la base); 2026-12-19 (migración 54 APLICADA, 54-D, con sus ensayos en `SUITE_HISTORICA`; noche 18→19 revisada
con `revisar_noche.py`; F0 de los extractos de PIO y RITA de 2026; prioridades de Pio: cadena hasta tesorería);
2026-12-18 (migración 54 PREPARADA SIN DESPLEGAR, con su ensayo en PG17 y preflight de ensayo
`OK_SALVO_FLAGS`); 2026-12-18 (migración 51 de la web APLICADA, 51-D, con sus ensayos en `SUITE_HISTORICA`); 2026-12-18 (migración 53 APLICADA, 53-D, con sus ensayos en `SUITE_HISTORICA`; noche 17→18 revisada; migración 54 aprobada); 2026-12-18 (migración 53 PREPARADA SIN DESPLEGAR: CIF de las 95 facturas de PIO anteriores a la 42; cashflow del 17/12 OK con el Excel recalculado); 2026-12-16 (conexión DPAPI de las pasadas del lector IA, sin crear aún el fichero; noche 15→16 revisada; R18 de 08E17941 y 2620-2980194 propuesta); 2026-12-15 (migración 50 APLICADA, contraseña y carga inicial hechas por Pio, sus ensayos en `SUITE_HISTORICA`; noche 14→15 revisada); 2026-12-14 (paso 2 del diseño B: migración 50 PREPARADA SIN DESPLEGAR y escritor del orquestador 0.9.0); 2026-12-14 (migración 49 APLICADA y sus ensayos en `SUITE_HISTORICA`; pasada IA de las 16:00); 2026-12-14 (validadores IA 2.6.0 y orquestador 0.8.0: `FECHA:FUERA_DE_RANGO`); 2026-12-14 (diseño B aprobado por Pio y migración 49 PREPARADA SIN DESPLEGAR); 2026-12-14 (ensayos de la 48 en `SUITE_HISTORICA`; noche 13→14 revisada); 2026-12-13 (migración 48 APLICADA el 2026-12-12; tandas 1 y 2 de Fedefarma hechas; noche 12→13 revisada);
2026-12-12 (noche 11→12 revisada, cashflow con el Excel corregido; `servicio_pio` 1.1.0 conectado con la
48 detectada y migración 48 entonces PREPARADA SIN DESPLEGAR); 2026-12-11 (clasificador FACTURA DE SERVICIO sin conectar, S1–S4); 2026-12-11 (Fedefarma con autoridad nocturna, N1/F2 (a)/F3/N2/N5 de Pio; preflight READ_ONLY;
corrección: las facturas de servicio no llegan al tope); 2026-12-11 (validadores IA 2.5.0: SL titular de Sant Lluc 34 por pareja; pasada de las 16:00 con la
0.7.0; NIF de RITA pendiente para cuando se active RITA); 2026-12-11 (lector IA 0.7.0 y validadores IA 2.4.0 en sombra: prefijo «ES» del NIF, titulares
declarados por pareja, decisiones de destinatario de Pio y PDF retirado fuera del Excel; `requirements.txt` con xlrd);
2026-12-11 (lector IA 0.6.0 en sombra: vencimientos leídos y derivados en el Excel, `AUTO_OK` exige
vencimiento con fecha e importe, columna «COMENTARIO DE PIO», notas al comentario, vencimiento común una vez por
documento; pasada de las 10:30 con los 26 SÍ de Pio guardados); 2026-12-10 (ventana de Fedefarma: las 5 de la primera tanda NORMALIZADA y CONCILIADA por la ruta
manual con `fedefarma-local` 1.3.2, todas las tandas `TANDA_OK`; PIO con 123 CONCILIADA y 3 PENDIENTE_CONCILIAR;
flags encendidos por Pio; `da9aa33` en origin); 2026-12-10 (Fedefarma con autoridad SOLO en la ruta manual, `fedefarma-local` 1.3.2, contrato
`BLOQUEANTE`, D-F1 id 1 y D-F2 `DERIVADO:IVA_RE`; simulación READ_ONLY: 18 de 81 conciliarían, las 5 de la tanda
aprobada entre ellas); 2026-12-10 (47-D: migración 47 desplegada en producción, APLICADA, postcheck por fila OK y flags
encendidos por Pio; reprocesado de 5460017805 lanzado por Pio; ensayos de la 47 en la histórica); 2026-12-10 (noche 9→10/12, la primera con Cofares: NOCHE_OK, 5450054862 CONCILIADA y 5460017805 a
REVISION por 0,56; `cofares-local` 2.2.2 por el signo impreso; migración 47 preparada sin desplegar; lector IA 0.5.0
con la columna «CONFIRMADO POR PIO»; regla de `C:\GoogleDrive`; decisiones de Pio); 2026-12-09 (Cofares con autoridad nocturna: la noche lee y concilia Alliance y Cofares, pieza 2
encendida y Cofares `CERTIFICADO` en el maestro 1.6.0; decisiones N1–N5 de Pio; la primera noche con Cofares es la
siguiente al push); 2026-12-08 (Cashflow: se importa el único Excel de la carpeta, se llame como se llame; comparación
READ_ONLY de vencimientos con el Excel y cruce de las 83 Alliance de Fedicom, todas en la base); 2026-12-08 (Cofares en producción por la ruta manual: tres tandas 2BJ/2BP, 21 facturas CONCILIADAS,
todas las de PIO; la copia 92a0986c de 5450053787 queda en REVISION; horas de la 46-D en hora local);
2026-12-08 (Cofares con autoridad SOLO en la ruta manual: `cofares-local` 2.2.1, contrato siempre
`BLOQUEANTE` para Cofares (D-A) y `FORMATO_COFARES` encendida; la noche sigue solo con Alliance; primera tanda de 5
aprobada por Pio, sin lanzar; lector IA 0.4.1); 2026-12-08 (lector IA 0.4.0 en sombra: B17733601 solo abonos a favor de PIO a 15–30 días desde la
factura, cargos a REVISION, y relectura de las 9 lecturas que quedaron solo por «sin vencimientos»; validadores
2.3.0); 2026-12-08 (46-D: migración 46 desplegada en producción el 2026-12-07, APLICADA, postcheck OK y flags
encendidos por Pio; noche 7→8/12 NOCHE_OK: 08014334, 08014335 y 08014332 CONCILIADAS; ensayos de la 45 y la 46 en la
histórica); 2026-12-07 (Cofares: D-A a D-F aprobadas, piezas 1 y 2 en sombra y migración 46 preparada sin
desplegar, con la opción C de 08014334; ventana propuesta para el 08/12; pasada IA de las 10:30: 8 AUTO_OK / 12
REVISION); 2026-12-07 (lector IA 0.2.0: primera tanda 12 AUTO_OK / 8 REVISION y `.bat` de la tarea, que crea
Pio); 2026-12-07 (noches 4→5, 5→6 y 6→7/12 revisadas READ_ONLY: NOCHE_OK las tres, sin documentos ni conciliaciones, 08014334 para revisar; Cashflow SIN_CAMBIOS); 2026-12-07 (`alliance-local` 1.3.5 con autoridad: `DIRECTO` en ABONOS = abono sin albarán; 183/183 en el contrato y solo cambia 08014334; propuesta, sin aplicar, para 08014334 ya persistida; 08014332 no concilia por 08D94873, 13,00 en Farmatic y 13,08 en el PDF); 2026-12-04 (noche 3→4/12, la primera con Alliance 1.3.4: FIN_LIMITE con POSTCHECK_OK, 08014334 persistida y para revisar; 272506 a 78,51 y 300967 a 48,49; Cashflow SIN_CAMBIOS; simulación de Cofares repetida: 12 de 15, 14 de 15 con FORMATO_COFARES; orquestador del lector genérico con IA en sombra, a mano); 2026-12-03 (R18 Cofares: 8 aprobaciones de identidad aplicadas, 10 revisiones resueltas, APLICACION_OK; flags encendidos por Pio); 2026-12-03 (`DERIVADO:IVA` en sombra: las 15 facturas de mercancía de Cofares aptas en PostgreSQL 17 local; condición «todos los movimientos o ninguno» aprobada por Pio); 2026-12-03 (noche 2→3/12 y Cashflow del 02/12 PARADA en la puerta git; Cashflow relanzado por Pio el 03/12, OK); 2026-12-02 (puente de Cofares en sombra: identidad declarada en el código = 185 y puente por layout en el extractor, sin autoridad; R18 READ_ONLY limpia); 2026-12-02 (regla de formato de número de Cofares en la conciliación, en sombra y sin autoridad: apagada por defecto, producción no la enciende); 2026-12-02 (alliance-local 1.3.4 con autoridad, sustituye a la 1.3.3; banco del espejo 182/183 en el contrato, 08014334 con tipo DIRECTO falla cerrado); 2026-12-02 (REGLAS: albaranes HEFAME de formulación, serie 9146, coste = PVP correcto; simulación READ_ONLY de Cofares: 3 de 15 facturas de mercancía conciliarían, 5 con el formato de número de Cofares); 2026-12-02 (cofares-local 2.2.1 sustituye a la 2.2.0 en el registro, sin autoridad: banco de Cofares 23/23 en literalidad; noche 1→2/12 NOCHE_OK, la primera con la 45); 2026-12-01 (45-D: migración 45 desplegada en producción, APLICADA, postcheck OK, c3522aac en OTRA_FARMACIA; R18 HEFAME: 9 aprobaciones de identidad aplicadas, 10 revisiones resueltas; flags encendidos por Pio; noche 30/11→1/12 NOCHE_OK, la primera con Alliance 1.3.3); 2026-11-30 (fedefarma-local 1.3.2: dirección sin repetir, literalidad 65/91); 2026-11-30 (cofares-local 2.2.1: literalidad de Cofares 23/23; DERIVADO:SUMA regla general); 2026-11-30 (literalidad: Cofares 18/23 con DERIVADO:SUMA en las bases de movimiento; causas de lo que queda); 2026-11-30 (Suavinex: 1.2.0 en el registro y modo SIN_DESGLOSE, 26/26 en el contrato); 2026-11-30 (alliance-local 1.3.4 en sombra y fuera del registro: 179/179); 2026-11-30 (suavinex-local 1.2.0 con destinatario, fuera del registro; modo del total documental de Suavinex parado: ninguno cuadra); 2026-11-30 (orden E: DERIVADO:SUMA en la literalidad 0.4.0, Sandoz ABONO y contrato 1.3.1 con NETOS estricto); 2026-11-30 (identidad económica demostrada en local con la 45: 91 lecturas de Fedefarma, 78 facturas una sola vez, 13 duplicadas); 2026-11-30 (migración 45 escrita y sin desplegar: páginas de resumen declaradas en la RPC y OTRA_FARMACIA con c3522aac; ensayada en PostgreSQL 17 local); 2026-11-30 (normalizador con las decisiones de Pio: contrato 1.3.0 con total documental por lector, literalidad 0.3.0, completitud de Suavinex y páginas de resumen declaradas; Cofares 23/23, HEFAME 17/17, Fedefarma 90/91); 2026-11-30 (normalizador genérico y contrato 1.2.0 sin autoridad: bancos con lista cerrada, testigo IA 56/56, Alliance sin cambios); 2026-11-30 (c3522aac de RITA: la web lo cuenta como PDF de PIO con defecto, no entra en el cashflow; propuesta de marcarlo OTRA_FARMACIA sin escribir); 2026-11-30 (alliance-local 1.3.3 con autoridad, sustituye a la 1.3.2; banco 172/179 en el contrato y 179/179 en literalidad); 2026-11-30 (noches 28→29 y 29→30/11 revisadas READ_ONLY: NOCHE_OK las dos; las 3 facturas del 29 en PROVEEDOR_NO_SOPORTADO; 8 cambios HEFAME en REVISION; contrato en SOMBRA sin informe todavía); 2026-11-29 (validadores IA 2.1.0: destinatario contrastado con su NIF y OK_VENCIMIENTO_COMUN; banco igual); 2026-11-29 (validadores v2 de la IA en src, puros y sin conectar: 268 AUTO_OK sobre el banco, igual que la medición; R14 en el normalizador genérico en REGLAS); 2026-11-29 (fedefarma-local 1.3.1: 25 PDF más leídos, 79 facturas distintas y 13 copias; R14 en el diseño del normalizador); 2026-11-29 (diseño del normalizador genérico y DERIVADO:LECTOR; los 25 PDF de Fedefarma no reconocidos, analizados); 2026-11-29 (fedefarma-local 1.3.0 sin autoridad: dos páginas, líneas opcionales, -NVE, serie CF y retención; 27 de los 28 PDF que caían se leen y los 30 que ya trataba salen iguales); 2026-11-29 (lector genérico con IA: decisiones de Pio N=5, K=12, horario, staging local y 44, promoción no aprobada; banco de regresión saneado; base de Fedefarma frente a Fedicom); 2026-11-29 (lector genérico con IA: medición v2 aceptada por Pio y diseño en pruebas/auditoria_generico, sin código); 2026-11-29 (la 5450053097 de Cofares es de RITA, movida en Drive; tests del espejo por sha en PIO y RITA, que fallan si falta un PDF con el espejo presente); 2026-11-29 (maestro de emisores 1.1.0: A80904576 Cofares); 2026-11-29 (contrato mínimo 1.1.0: destinatario PIO); 2026-11-29 (cofares-local 2.2.0: solo cambian los 9 PDF que la 2.1.0 no leía; 5450053097 rechazada por la barrera de farmacia); 2026-11-28 (alliance-local 1.3.3 fuera del registro, contrato 172/179; emisor por reconocimiento del lector); 2026-11-28 (identificador de emisor 1.1.0; alliance-local 1.3.3 en sombra no hecho, informado); 2026-11-28 (fallo cerrado del contrato con BLOQUEANTE configurado; listas de tipos de pedido y emisores nuevos); 2026-11-28 (42-D: migración 42 desplegada en producción, 91 facturas Alliance OTRO → FACTURA, postcheck por fila OK; flags encendidos y contrato_minimo en SOMBRA por Pio); 2026-11-28 (Paso 0b de FACTURAS-0: contrato mínimo, maestro de emisores y aviso PROVEEDOR_SIN_LECTOR implementados con la migración 42 sin desplegar y sus marcas apagadas; banco Alliance 168/179 con 11 rechazos explicados; hefame-local 1.3.0 en sombra); 2026-11-28 (suavinex-local 1.1.0 con «Su Referencia», registrado en sombra en lugar del histórico, retirado; simulaciones READ_ONLY con las reglas nuevas de Suavinex y HEFAME: 11 facturas Suavinex y 2 de 16 HEFAME conciliarían; CSV de HEFAME para revisar en Farmatic; script de FEDICOM-0 corregido; decisiones de Pio, F0-12 a F0-14; verificador 0.2.2: H1 en la lista cerrada de derivados, HEFAME 16/16 y Alliance 179/179, decisión de Pio); 2026-11-27 (Suavinex: suavinex-local 1.0.0 en local, sin registrar, banco de 26 documentos igual a la verdad conocida; verificador 0.2.1; HEFAME vía B: hefame-local 1.3.0 en local, banco de 16 facturas con cuadres OK y simulación de 0563834757; FACTURAS-0 verificador 0.2.0: anclaje a la fila, banco 179/179 OK y prueba cruzada explicada; FACTURAS-0 Paso 0a: verificador de literalidad en local, no enchufado; banco Alliance 179/179 OK; decisiones de Pio de HEFAME y del Paso 0; 42 = Paso 0 y «Actualizar ahora» = 43; FACTURAS-0: fábrica de lectores, decisiones de Pio, estados de los documentos confirmados READ_ONLY, HEFAME con 16 documentos no soportados y diseño del Paso 0 sin código; PERMISOS-1: permisos de Claude Code, histórica solo por rutas, suite en curso y hito pendiente de los scripts READ_ONLY con cf_lectura, decisiones de Pio); 2026-11-26 (41-D: migración 41 de Trabajadores desplegada en producción, APLICADA, postcheck por fila OK y flags encendidos por Pio; ensayos de la 41 en la suite histórica; TA4-2: migración 41 de Trabajadores, guardias por asignar y estado PLANIFICADO o CONFIRMADO, decisión de Pio; «Actualizar ahora» pasa a 42; esquema de Cashflow para la web completado; 40-D: migración 40 de previsión de Cashflow desplegada en producción, APLICADA, postcheck por fila OK, contraseña SCRAM de Pio, ACCESO_OK de cf_cashflow_web y flags encendidos por Pio; ensayos de la 40 en la histórica; esquema para la web; §7 de H7b aprobado por Pio; H7b: migración 40 implementada en local; noche 25→26/11 y devoluciones Alliance); 2026-11-25 (H7b corregida a petición de la web y aprobada por Pio, media de la web y mayor en valor absoluto con vencimientos; decisiones de Pio de baja prioridad: PACTO COMERCIAL = CARGO en Alliance 1.3.3 y opción C para 08006123 y 08005254; 39-D: migración 39, R21, desplegada en producción, APLICADA, postcheck por fila OK, marca `conciliacion_r21` y flags encendidos por Pio; 2BP de las 15 pendientes 15/15 CONCILIADA, 08005707 por R21; ensayos de la 39 en la histórica; noche REAL 24→25/11 NOCHE_OK sin conciliaciones: 08005707 para revisar sin gastar intento y las otras 14 detrás; R21 implementada en local como migración 39, sin desplegar, con R21-D1 revisada por Pio tras el banco; numeración 39/40/41 decidida por Pio; H7b: D5 por concepto, decisión de Pio; 2026-11-24, noche: 2BF 9–11 aplicadas, 2BP 10/10 CONCILIADA sin 08005707, R21 diseñada como migración 40; R22 acotada al mismo concepto y ABONOS CLUBS con adaptador Alliance 1.3.2, confirmadas por Pio en REGLAS_CRITICAS, solo local; R21 diseñada sin implementar; 3 aprobaciones de identidad preparadas para Pio; 2026-11-23, carga Alliance abril–mayo: corte de la importación de PDF a 2026-04-01 sin ABRIL 26\1A DESENA, solo local, y hook de identidad Farmatic sin los nombres de la importación de facturas; Cashflow: puerta de tareas por nombre, tarea verificada a mano y segunda importación 6b093e12 vigente; 2026-11-22, Cashflow: primera importación MANUAL REAL OK, vigente, postcheck solo Cashflow, prueba de acceso con datos ACCESO_OK, tarea de las 23:45 creada por Pio y verificada, esquema para la web; 38-B, primera simulación con el Excel real, SIMULADO_ERROR sin escribir nada, E2 ampliada a "=" y corrección del Excel en origen por Pio; 38-B, decisiones de Pio sobre DISENO §10: categoría nueva por todas las importaciones OK anteriores y C7 en la puerta de la noche y de los preflights; 38-B: script de importación de Cashflow implementado en local, sin ejecutar contra producción, .bat de la tarea de las 23:45 sin crear la tarea, ensayos de la 37 y la 38 en la histórica y docstring de la 2BP; H7-D: migración 38 de Cashflow desplegada en producción, APLICADA, postcheck por fila OK, prueba de acceso de cf_lectura ACCESO_OK y flags encendidos de nuevo; H7: migración 38 de Cashflow implementada en local, con desplegar_38 ensayado y prueba de acceso de cf_lectura; 2026-11-21, 37-D: migración 37 desplegada en producción, APLICADA, postcheck por fila OK y flags encendidos de nuevo; migración 37: defectos de extracción directos a REVISION, implementada en local, decisiones de Pio D1–D7; noche REAL 20→21/11, primera con el código de SUITE, NOCHE_OK, 3.ª noche REAL buena seguida; 2026-11-20, Hito SUITE: suite paralela, histórica y regla de reparación, solo tests y barrera; noche REAL 19→20/11, primera con R20, NOCHE_OK, 08013495 y 08013498 CONCILIADAS; 2026-11-19, 36-D: migración 36 desplegada en producción, APLICADA, postcheck OK y flags encendidos de nuevo; R20: migración 36 implementada en local; diseño de R20, migración 36; renumeración 36/37/38, decisión de Pio; puerta git con el main leído del remoto en la noche, 2BJ, 2BP y despliegues; primera
noche REAL 18→19/11 revisada, `FIN_LIMITE`, postcheck OK, 08013495 para revisar y decisión de Pio R20; 2026-11-18, AUTO-ON: `.bat` en REAL, flags a cargo de Pio, primera noche REAL el 18/11 con 5 + 5;
AUTO-S: noche de sombra 17→18/11, NOCHE_OK y coherente con los planes 2BJ y 2BP; 2026-11-17, D3: los 3 defectos en ERROR a REVISION, TANDA_OK, cedb06d0 intacto; H7: diseño de Cashflow
con las decisiones C1–C8; H6-D: migración 35 desplegada en producción, APLICADA, postcheck por fila OK, prueba de
acceso de cf_pagos_web ACCESO_OK; decisiones de Pio para Cashflow (H7), en REGLAS_CRITICAS; H6: migración 35 de Pagos, marcas de pago, solo local, con desplegar_35 ensayado; AUTO-S:
noche de sombra 16→17/11, primera con f64d520, NOCHE_OK y coherente con el plan 2BJ; 2026-11-16, COD-1611: tablas de Pagos fuera del veredicto de los postchecks, tarea de Alliance en la
puerta de tareas y prueba de acceso de Trabajadores al esquema de la 34, solo local; defectos directos a REVISION
a la migración 36 por requerir migración, decisión de Pio; D3: tanda_05, 10 defectos a REVISION; H6: diseño de la migración 35 aprobado;
TRAB-34-D: migración 34 desplegada en producción, APLICADA, postcheck por fila OK;
TRAB-34: migración 34 de Trabajadores, guardias y festivos de TA3, solo local;
2026-11-15, TRAB-33-D: migración 33 desplegada en producción, APLICADA, postcheck por fila OK;
R12-08012619: enriquecimiento y conciliación de 08012619 en producción, 62 de 63
facturas conciliadas; AUTO-S: primera noche de sombra efectiva 14→15/11, NOCHE_OK; 2026-11-14, TRAB-33: migración 33
de Trabajadores, solo local; AUTO-S: noche del 13/11 sin ejecutar y
corrección de la clave; ENCARGO: R10 con `ENCARGO`, adaptador Alliance 1.3.1, banco completo, R12 de 08012619
diseñado sin ejecutar, pendientes de AUTO-A y veredicto INCONCLUSO del revisor, solo local; 2026-11-13, AUTO-32-D: migración 32 desplegada en producción, APLICADA, postcheck aceptado por Pio; AUTO-COLA: tandas 2BJ 1–3 y conciliación de 08013055–58; 2026-11-12, AUTO-A: automatización Alliance solo local, compositor automático, orquestador nocturno, migración 32 y desplegar_32 ensayado; TRAB-D: migración 31 desplegada en producción, APLICADA, postcheck 2AX OK, solo PIO en facturas, albaranes y conciliación, cf_trabajadores_web sin acceso a facturas, contraseña fijada por Pio con SCRAM; prueba de acceso de Pio ACCESO_OK; TRAB: migración 31, esquema de Trabajadores, solo local; rol de escritura de la web cf_trabajadores_web; 2BP en producción: serie de conciliación cerrada, 57 de 59 facturas conciliadas; R18 del 12/11: 7 aprobaciones de identidad aplicadas, 275128 excluida y ausencia de 275125 abierta como mejora futura; 2026-11-10, 2BS: huecos en barreras_agentes, solo local; 2BR-D: migración 30 desplegada en producción, APLICADA, postcheck 2AX OK y relleno igual al previsto; 2BR-D: preflight READ_ONLY de la 30 parado en la precondición 3 y opción A de Pio, relleno de las 17 conciliaciones con la fórmula única; 2BP: serie supervisada de conciliación, solo local; decisiones de Pio sobre el 2BR; 2BR: migración 30, detalle por línea en la conciliación, solo local; 2BQ: base local de tests alineada con Supabase, 0 diferencias y 0 excepciones frente a la última captura, solo local; 2BN cerrado con ACCESO_OK; 2BN-D: migración 29 desplegada en producción al tercer intento, rol cf_lectura, excepción de Pio en el postcheck; dos intentos previos REVERTIDOS sin cambios; Hito 2BN: migración 29, rol de solo lectura, solo local; serie 2BJ completada para los
Alliance: tandas 10–18 con la 28, los 12 Alliance del plan
persistidos, parada tras la posición 166; 48 facturas pendientes de conciliar; puerta git con excepción documental, decisión de Pio; 2BO: límite de 20 s para el rol del sistema, aplicado por Pio; decisión de Pio sobre el documento 84;
noche del 4/11; 2BM-D: migración 28 desplegada en producción y noche del 3/11; 2BM: migración 28, persistencia
multifactura ligera; 2BL-D: migración 27 desplegada en producción; 2BL: migración 27, reintento tras fallo de persistencia; 2BK-D:
migración 26 desplegada, tanda 6 PARADA, serie en pausa hasta la 27; 2BK: migración 26, persistencia
multifactura indexada; serie 2BJ en producción, tandas 1–5; 2BJ: serie supervisada de normalización, solo local; 2BI-D: migración 25
desplegada; 2BI: claims huérfanos de normalización; 2BH: infraestructura de
tests; 2BG: R19 ECO360 y conciliación one-shot de
08007970; 2BE-D: migración 24 desplegada en producción y
conciliación one-shot de 08007969 con R17; antes, 2BE: R17 en local; 2BF-D: migración 23, aprobación de 279410 y conciliación de
08007972). Las secciones sin fecha propia conservan la de su hito.

## Git y respaldo

- 2026-10-19 (Hito 2BA-D): `origin/main` en `675cff323393a56d3741a24b4da78d1e27c1584d`, que incluye los
  commits del 2BA (`a91ca22`, `0a229cf`). Los commits locales del 2BA-D no tienen push: `PENDIENTE DE
  RESPALDO REMOTO`. `CONFIRMADO POR CÓDIGO` (Git local).
- Programa principal: repositorio `C:\ControlFarmacias\Programa`, rama operativa
  `main`, `HEAD` canónico
  `54dd951f6d661e9afd2206359f19517f90026a77` y `0 ahead / 0 behind` respecto de
  `origin/main`. Estado verificado con Git local de solo lectura el 2026-09-24;
  `CONFIRMADO POR CÓDIGO`.
- Estado base verificado al iniciar el Hito 0.1, antes de estos cambios
  documentales: `HEAD` y `origin/main` en
  `219cd9408b80f030efd18f99231498c5a2217f83`, `0 ahead / 0 behind`, y working
  tree limpio según Git de Windows. `CONFIRMADO POR CERTIFICACIÓN ARCHIVADA`,
  2026-09-24.
- Baseline anterior del Hito 0: `f87b32ba804aa6676fa7866b131b46e6c16540e5`.
  `HISTÓRICO`.
- Copias remotas adicionales verificadas:
  `backup/hito-0-preparacion-2026-09-24` en `e18acf0` y
  `hito-0-preparacion-2026-09-24` en `f87b32b`.
- Si otro entorno muestra cientos de `M` debidos solo a CRLF/LF y
  `git diff --ignore-cr-at-eol` no muestra diferencias reales, se clasifica como
  diferencia de entorno, no como working tree funcionalmente sucio.

## Arquitectura multirepositorio

```text
ControlFarmacias
|
+-- Programa
|   +-- repositorio principal / main
|
+-- Orquestador CLI cf
    +-- repositorio independiente / v0.2-dev
```

- Programa concentra facturas, ingesta, normalización, motor local, Supabase,
  albaranes, conciliación, workers, migraciones, tests y documentación
  funcional/técnica.
- El Orquestador CLI concentra el comando `cf`, interfaz CLI, lenguaje natural,
  supervisor, motor persistente, control de recursos, presupuesto Codex,
  clasificación `LOCAL_ONLY`/`CODEX_LIGHT`/`CODEX_STANDARD`/`CODEX_HEAVY`,
  estados operativos, recuperación read-only y ejecución local.
- Repositorio del Orquestador:
  `C:\ControlFarmacias\ControlFarmacias_Orquestador_V0_2_dev`; rama
  `v0.2-dev`; `HEAD` local conocido
  `869f1cc458444de914660e3e6b52e24ba5f10d40`; último commit `Certifica
  resultados funcionales y recuperacion read-only V0.2.12`.
- `origin/v0.2-dev` conocido:
  `fc77f62483566d496fb837db12e1fced07385408`. El local está `1 ahead / 0
  behind`. Clasificación: `DESARROLLO ACTIVO` y `PENDIENTE DE RESPALDO REMOTO`;
  no hacer `push` todavía.
- El CLI `cf` V0.2.12 no forma parte de la historia Git de `Programa/main`. Las
  historias son independientes y no existe `merge-base` entre ellas. No se debe
  interpretar la ausencia de commits del Orquestador en `main` como pérdida,
  fusionar ambas ramas ni tratar `v0.2-dev` como rama auxiliar de Programa.
- `OrquestadorExtraccionProductiva` vive dentro de Programa y no es el CLI `cf`.

Fuente: inspección Git local de solo lectura, 2026-09-24; `CONFIRMADO POR CÓDIGO`
para las referencias locales. El commit local `869f1cc` permanece `PENDIENTE DE
RESPALDO REMOTO`.

## Operación vigente

- PIO es la única farmacia autorizada. RITA está bloqueada salvo en el módulo de
  Trabajadores, el único donde está habilitada (decisión de Pio, 2026-11-12; módulo
  implementado y desplegado en producción el 2026-11-12, hito TRAB-D).
- Valores seguros por defecto: `normalizacion_automatica=false`,
  `conciliacion_automatica=false`, `luna_habilitada=false`.
- Estos valores describen el contrato y la última certificación. El estado remoto
  vivo no se presume sin preflight productivo autorizado.
- La autoridad productiva de todos los extractores locales es `false` en el
  registro global. El compositor manual del Hito 2AP concede autoridad acotada
  solo a Alliance y únicamente para `ejecutar_una_manual()`; implementado y
  certificado en local (ver `pruebas/auditoria_2ap/`) y **ejecutado una sola vez
  en producción** en el Hito 2AO rev3 (ver "Primer MANUAL_ONE_SHOT productivo").
- El shadow local está apagado por defecto y, aun habilitado para observar, conserva
  la salida oficial y no aplica la salida local.
- `MANUAL_ONE_SHOT` está limitado a un documento y no admite preselección.

## Última evidencia operativa conocida

Los valores de esta sección proceden del encargo de consolidación Hito 0.1 de
2026-09-24. Estado común: `CONFIRMADO POR CERTIFICACIÓN ARCHIVADA`; **NO REVALIDADO
EN VIVO** durante esta consolidación documental.

### Ingesta Drive

- `FACTURAS_PIO_DIR`: `C:\GoogleDrive\FACTURES PIO`.
- Última ejecución conocida: 143 PDF elegibles, 143 omitidos por índice,
  0 importados y 0 errores.
- Resultado registrado: 140 documentos PIO.

### Albaranes

- Última ejecución conocida: 37 nuevos, `IdContador` máximo 292043 y ejecución
  automática con código 0.

### Task Scheduler

- La ejecución automática de albaranes quedó reparada.
- La lectura o administración desde una sesión ordinaria puede seguir devolviendo
  `Acceso denegado`.
- No se debe afirmar su estado vivo actual sin una consulta autorizada.

### Supabase y conciliación

- `documentos_facturas` PIO: 140; `facturas`: 7;
  `normalizacion_ejecuciones`: 7; `conciliaciones`: 12; workers: 0; locks: 0.
- Flags: `normalizacion_automatica=false`, `conciliacion_automatica=false`,
  `luna_habilitada=false`, `farmacias_habilitadas=["PIO"]`.
- Conciliación: 7 facturas, 6 conciliadas y 1 pendiente. La pendiente es HEFAME
  `0563834757`. Tolerancia: `0.0500`.

### Primer MANUAL_ONE_SHOT productivo (Hito 2AO rev3)

`CONFIRMADO EN PRODUCCIÓN`, 2026-09-25, con confirmación expresa de Pio. Una
única llamada a `ejecutar_una_manual()` mediante
`construir_worker_manual_productivo` (worker `cf-2ao-manual-one-shot`),
14:54:48–14:54:56 UTC. Scripts: `pruebas/auditoria_2ao/`.

- Documento reclamado = candidato n.º 1 del ordering oficial:
  `ae53897a-355a-488f-bc3e-1783f39e0f13` (SHA `4faa899b…`), Alliance por
  contenido, 13 páginas, 5 facturas. Resultado `NORMALIZADA/COMPLETA`, claim y
  lock liberados, 1 ejecución `MANUAL_ONE_SHOT` `COMPLETADA`, sin Luna ni OCR.
- Facturas creadas (5, todas autorizadas, `NORMALIZADA`,
  `PENDIENTE_CONCILIAR`): 08007970 (2.356,64), 08007969 (12.807,17),
  08007971 (364,47), 08007973 (22,49) y 08007972 (464,76).
- Conteos tras el hito: `documentos_facturas` 143 (2 `NORMALIZADA/COMPLETA`,
  4 `NORMALIZADA/PENDIENTE`, 137 `PENDIENTE`), `facturas` 12,
  `normalizacion_ejecuciones` 8, `conciliaciones` 12 (sin cambios), workers 0,
  locks 0/0, flags sin cambios.
- Postcheck por huellas de fila sobre columnas explícitas: ninguna diferencia
  fuera del documento reclamado y sus filas nuevas; HEFAME `0563834757` intacta.
- 08007971 no tiene albaranes extraídos (incidencia no bloqueante
  `CANDIDATO_ALBARAN_NO_PROMOVIDO`); en conciliación quedaría `NO_APTA`
  (`FALTAN_ALBARANES_MERCANCIA`). No se corrige.

### Primera conciliación manual one-shot productiva (Hito 2AT rev2)

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-06, con confirmación expresa de Pio. Una
única llamada a `WorkerAutomatico.ejecutar_una_manual_conciliacion()` mediante
`construir_worker_manual_productivo` (worker `cf-2at-manual-conciliacion`,
cliente `service_role`), 07:26:30–07:26:32 UTC, desde el commit `522ad3e`.
Scripts: `pruebas/auditoria_2at/` (`auditoria_readonly.py`, solo lectura;
`ejecutar_una_vez.py`, con revalidación previa y guard de ejecución única),
ensayados completos en PostgreSQL 17 local
(`tests/facturas/runtime_supabase/test_ensayo_fase4_2at.py`). Evidencias fuera
del repositorio en `C:\ControlFarmacias\evidencias_2at\` (datos de negocio, no
versionar); nota de estado `C:\ControlFarmacias\encargos\2AT_rev2_ESTADO.txt`.

- Preflight READ_ONLY (`PREFLIGHT_OK`), snapshot por fila sobre columnas
  explícitas y revalidación del candidato (idéntico al de la víspera en id,
  huella de fila, simulación y elegibles).
- Elegibles en el ordering oficial: 08007973, 08007972 y 08007970 (Alliance,
  2026-06-30; desempate por id). No elegibles: 08007971 (`FALTAN_ALBARANES_MERCANCIA`,
  deuda 2AU), 08007969 y HEFAME 0563834757 (`TOTAL_NO_EXPLICADO`) y 6 ya
  `CONCILIADA`.
- Factura reclamada = candidato n.º 1 confirmado por Pio: 08007973
  (`2a1a378e-d277-45d6-a910-d4860f4151d8`), 22,49 EUR.
- Resultado: `CONCILIADA`, importe 22,4900, explicado 22,4900, diferencia
  0,0000, tolerancia 0,0500; conciliación `e835b2d6-9390-48a2-ab1b-a6a864a5f12f`,
  intento 1, disparador y provenance `MANUAL_ONE_SHOT`, `COMPLETADA`,
  `es_actual`; clave idempotente idéntica a la simulada antes de ejecutar.
  Intentos de conciliación 1, intentos fallidos 0, sin próximo reintento.
- Albaranes casados 1:1 (`MATCH_UNICO`, número EXACTO, proveedor Farmatic
  "1.- SAFA", id 2): 08M26924 (PDF 12,45, PUC 12,44, IdContador 280242) y
  08C23236 (PDF 10,04, PUC 10,05, IdContador 280269). Sin movimientos ni abonos.
- Postcheck por huellas (`POSTCHECK_OK`): solo cambió la fila de 08007973
  (estado, intentos, diferencia_albaranes, updated_at); filas nuevas: 1
  conciliación, 2 detalles y 2 eventos de historial (claim y persistida), todos
  de esa factura. Conciliaciones previas, albaranes, extraídos y movimientos
  intactos. Flags `f|f|f|{PIO}`, `cf_configuracion` idéntica, workers 0, locks
  0, claims 0, NORMALIZANDO 0.
- Conteos tras el hito: `facturas` 12 (7 `CONCILIADA`, 5 `PENDIENTE_CONCILIAR`),
  `conciliaciones` 13, `conciliacion_detalles` 751, `historial_facturas` 35,
  `albaranes` 3688, `documentos_facturas` 160.
- Verificación previa de las noches del 29/09 y 30/09 con la 19: códigos de
  salida 0 y sin `permission denied`/42501 en los logs; filas nuevas en
  `documentos_facturas` (1) y `albaranes` (46 y 29) coherentes con los logs. El
  historial del Programador de tareas ya no conserva esas noches.
- Diferencias admitidas por Pio entre el selector reproducido READ_ONLY y el
  núcleo de la migración 18: sin `for update of f skip locked`, sin `limit 1`,
  `p_modo_ejecucion` sustituido por parámetro `'MANUAL_ONE_SHOT'` y sin
  `into v_id` (fuera de PL/pgSQL sería DDL).
- Suites: 1576 passed sin `pg17_local`; 88 passed `pg17_local` (2026-10-05,
  mismo código).

### Serie 2BJ en producción: tandas 1–5 (2026-11-02, EN PAUSA)

`CONFIRMADO EN PRODUCCIÓN` (evidencias en `C:\ControlFarmacias\evidencias_2bj`, fuera del repo). Cada tanda,
con confirmación expresa de Pio y lanzada una sola vez.

- **Plan** (READ_ONLY, 172 documentos):
  - 12 Alliance (47 facturas);
  - 138 no soportados;
  - 21 defectos;
  - 1 sin predicción (posición 84, «SISFARMA ABONO 31.11.26.PDF», ausente del mirror).
- **Tandas 1–4:** `TANDA_OK`, postcheck 2AX por fila OK. Persistidos los Alliance de las posiciones 9
  (08008427–30) y 28 (08006568–71), `NORMALIZADA`/`COMPLETA` y frente al plan y al banco 2AZ:
  - totales, fechas, número de albaranes y vencimientos R14 iguales;
  - avisos `MONEDA_NO_DOCUMENTADA`.
- **Tanda 5: PARADA** en el Alliance de la posición 57 (08007499–502):
  - persistencia cancelada por `statement timeout` (57014, `APIError`, `TRANSITORIO`, intento 1 de 4);
  - sin escritura parcial; postcheck manual READ_ONLY OK.
  - Límite efectivo: 8 s (`authenticator`). La persistencia multifactura tarda 3,7–7,1 s
    (`pg_stat_statements`). El coste que crece es el recorrido de `facturas.datos_extraidos` completo por cada
    factura del payload.
- **Serie en pausa** hasta desplegar la 26 (Hito 2BK). Diagnóstico READ_ONLY en
  `C:\ControlFarmacias\evidencias_2bk_diag`. El Alliance de la posición 57 queda en `ERROR` (intento 1 de 4),
  reclamable de nuevo desde las 10:27 UTC.
- ~~Pendiente: que `tanda` haga también el postcheck 2AX por fila al parar~~: hecho en el 2BK.
- La 26 se desplegó en el 2BK-D; la tanda 6 paró por otro defecto (ver "Hito 2BK-D"). **Serie en PAUSA hasta
  desplegar la 27** (decisión de Pio).
- **Tanda 6** (2026-11-02, con la 26): `PARADA`. Los 7 reintentos de defectos previstos quedaron en `ERROR` (2 de
  4). El Alliance de la posición 57 falló al instante con `IDEMPOTENCIA_PAYLOAD_DISTINTO` (el fallo del timeout
  ocupaba su clave; corregido en la 27). Postcheck 2AX OK.
- **Tanda 7** (2026-11-03, con la 27): `TANDA_OK`, postcheck 2AX OK. Antes, plan revalidado READ_ONLY: los 5
  documentos importados el 2026-11-02 a las 20:00 UTC quedan al final de la cola (posiciones 124–128 de la cola,
  fuera del plan), sin alterar el orden previsto. Los 7 defectos, en `ERROR` (3 de 4). El Alliance de la
  posición 57, `NORMALIZADA/COMPLETA` con 08007499 (13.263,30), 08007500 (4.976,42), 08007501 (6,51) y 08007502
  (46,38): totales, fechas, número de albaranes (130, 94, 1, 2) y vencimientos R14 iguales al plan y al banco.
  Ejecución persistida como intento 3 con clave `…:intento:3` (la 27 en producción).
  - **Primera medición real con la 26:** 5,90 s en el servidor (`pg_stat_statements`; el índice se usó: 4
    búsquedas). En local, 0,85 s: factor ≈ 6,9 (no 3,2). Estimación `INFERIDO` para el Alliance de la posición 122
    (274 líneas): ≈ 7,4 s, cerca del límite de 8 s.
  - **Diagnóstico local** (2026-11-03, PG17 con ajustes de producción, sentencia exacta de PostgREST y payload
    real de la posición 122, 4,6 MB; evidencias en `C:\ControlFarmacias\evidencias_2bm_diag`): 1,20 s en el
    servidor. Reparto: parseo del cuerpo 0,16 s; firma SHA-256 0,11 s; bucle de validación e identidad 0,31–0,37 s
    (comprobación de hermanas recalculando la identidad 0,06 s); copias del payload hasta el núcleo 0,21 s;
    inserción de la ejecución con `resultado_json` 0,12–0,20 s; facturas y líneas 0,21–0,32 s; resto 0,05 s.
    `lz4` en las columnas jsonb grandes: −15 % (producción lo admite). `wal_compression` no influye. El
    `resultado_json` (4,6 MB) duplica el contenido de `facturas.datos_extraidos` (4,6 MB). Propuesta pendiente de
    Pio.
- **Tanda 8** (2026-11-03): `TANDA_OK`, postcheck 2AX OK; agotó las 20 ejecuciones (18 no soportados, 2
  defectos) sin llegar al Alliance de la posición 82, que queda 5.º en la cola reclamable.
- **Tanda 9** (2026-11-03): `PARADA`. Los 4 no soportados, como en el plan. El Alliance de la posición 82
  (08008834–37) superó el `statement_timeout` de 8 s (57014): `ERROR`, intento 1 de 4 (`TRANSITORIO`), sin
  escritura parcial. Postcheck 2AX OK. **Serie PARADA hasta desplegar la 28** (decisión de Pio; ver "Hito 2BM").
- **Tanda 10** (2026-11-04, con la 28): `TANDA_OK`, postcheck 2AX OK. Los 9 reintentos de defectos, como en el
  plan (R3): 7 pasan a `REVISION` (4 de 4) y 2 quedan en `ERROR` (2 de 4). El Alliance de la posición 82
  (08008834–37), `NORMALIZADA/COMPLETA` en el intento 2 (clave `…:intento:2`): totales, fechas y número de albaranes
  (129, 76, 4, 5) iguales al plan y al banco; `resultado_json` de 4,3 KB con 4 referencias (la 28 en producción).
  - **Persistencia: 5,22 s** en el servidor (`pg_stat_statements`). En local, el mismo payload con la 28: 0,44 s
    (con la 27: 1,0 s): factor ≈ 12. Estimación `INFERIDO` para la posición 122 (0,53 s en local): ≈ 6,5 s. Sin
    instrumentación que lo explique en producción (`auto_explain` desde 10 s y sin `log_analyze`; profiler de
    `plpgsql_check` apagado).
- **Límite de 20 s para el rol del sistema (Hito 2BO, aplicado por Pio en el SQL Editor):** `statement_timeout =
  20s` solo para el rol del sistema (el de la clave de servicio) y recarga de PostgREST
  (`NOTIFY pgrst, 'reload config'`, según la documentación de Supabase «Timeouts»). Comprobación de Pio: ese rol con
  `{statement_timeout=20s}`; `anon` 3 s, `authenticated` 8 s y `authenticator` 8 s sin cambios. El hook
  `barreras_agentes` bloquea cualquier comando o ruta que nombre ese rol: por la norma de parada, Claude no lo
  preparó ni lo ejecutó; lo hizo Pio.
- **Documento 84 («SISFARMA ABONO 31.11.26.PDF», ausente del mirror): DECISIÓN DE PIO (2026-11-05)**: predicción
  `NO_SOPORTADO` (no es Alliance), registrada en `plan.json` (`decisiones_pio`; copia del plan original en
  `plan_original_2026-11-02.json`). Si el resultado real no coincidía: PARADA. Resultado real en la tanda 11:
  `PROVEEDOR_NO_SOPORTADO`.
- **Tanda 11** (2026-11-05, con la 28 y el límite de 20 s): `TANDA_OK`, postcheck 2AX OK. Los 2 defectos, en
  `ERROR` (3 de 4); 8 no soportados (incluido el 84). El Alliance de la posición 90 (08009716–19),
  `NORMALIZADA/COMPLETA`: totales, fechas y número de albaranes (106, 1, 69, 3) iguales al plan y al banco; el
  SERVICIO BÁSICO (31,46) en 08009716, con vencimiento el día 6.
  - **Persistencia: 1,27 s** (primera medición con el límite de 20 s). Mucho menos que la posición 82 (5,22 s) con
    un tamaño parecido (179 frente a 214 líneas): el tiempo en producción varía mucho entre llamadas; el factor
    frente a local no es estable.
- **Tandas 12–14** (2026-11-05, encadenadas con confirmación expresa de Pio hasta el Alliance de la posición 122
  incluido; tras cada Alliance, seguir solo con `TANDA_OK`, postcheck 2AX OK, facturas idénticas al plan y al
  banco —número, fecha, total, número de albaranes— y persistencia < 10 s; tras la 122, parada siempre). Puerta
  git con la excepción documental de Pio (HEAD `90c95b0` por delante de `origin/main` `cb76fd2` solo con
  `docs/contexto/ESTADO_ACTUAL.md`). Comprobación por tanda: `tanda_NN_comprobacion.json`.

  | Tanda | Resultado | Postcheck 2AX | Ejecuciones | Alliance | Persistencia |
  |---|---|---|---|---|---|
  | 12 | `TANDA_OK` | OK | 3 (2 no soportados) | posición 93: 08010085–88 | 5,60 s |
  | 13 | `TANDA_OK` | OK | 9 (7 no soportados, 1 defecto en `ERROR` 1 de 4) | posición 102: 08010461–64 | **9,19 s** |
  | 14 | `TANDA_OK` | OK | 20 (15 no soportados, 4 defectos en `ERROR` 1 de 4) | posición 122: 08010885–88 | 6,34 s |

  Facturas idénticas al plan y al banco en los tres: 08010085 (13.122,42; 146 albaranes), 08010086 (3.842,19;
  102), 08010087 (248,71; 1), 08010088 (92,09; 5); 08010461 (11.659,74; 130), 08010462 (3.069,54; 82), 08010463
  (1.073,70; 1), 08010464 (83,00; 5); 08010885 (14.658,97; 160), 08010886 (3.651,67; 107), 08010887 (259,98; 1),
  08010888 (92,16; 6). La posición 102 (9,19 s) se habría cancelado con el límite anterior de 8 s. **Serie
  parada tras la posición 122** (decisión de Pio). Quedan 4 Alliance en el plan (posiciones 128, 146, 156 y 166).
- **Tandas 15–18** (2026-11-05, encadenadas con confirmación expresa de Pio hasta el Alliance de la posición 166
  incluido; mismas condiciones con persistencia < 15 s; misma puerta git).

  | Tanda | Resultado | Postcheck 2AX | Ejecuciones | Alliance | Persistencia |
  |---|---|---|---|---|---|
  | 15 | `TANDA_OK` | OK | 6 (5 no soportados) | posición 128: 08011303–05 | 3,23 s |
  | 16 | `TANDA_OK` | OK | 18 (14 no soportados, 3 defectos en `ERROR`) | posición 146: 08011733–36 | 6,61 s |
  | 17 | `TANDA_OK` | OK | 10 (7 no soportados, 2 defectos en `ERROR`) | posición 156: 08012197–200 | 1,60 s |
  | 18 | `TANDA_OK` | OK | 10 (9 no soportados) | posición 166: 08012619–22 | 3,63 s |

  - Facturas idénticas al plan (número, total) y a la referencia (fecha, número de albaranes): 08011303 (9.670,92;
    107 albaranes), 08011304 (4.195,24; 65), 08011305 (141,21; 5); 08011733 (13.767,39; 153), 08011734 (3.440,52;
    88), 08011735 (69,01; 1), 08011736 (70,74; 5); 08012197 (10.018,46; 100), 08012198 (2.667,39; 76), 08012199
    (242,99; 1), 08012200 (38,22; 2); 08012619 (12.867,73; 117), 08012620 (4.265,40; 78), 08012621 (421,51; 3),
    08012622 (56,50; 3).
  - **Parada tras la tanda 17 y DECISIÓN DE PIO (2026-11-05):** las posiciones 156 y 166 no están en el banco 2AZ,
    así que la fecha y el número de albaranes no tenían referencia (el plan solo guarda número y total) y la
    comprobación paró. Pio eligió recalcularlos en local con la cadena oficial en memoria sobre el PDF del mirror
    (mismo SHA que el plan; sin producción): coincidieron en la 156 y sirvieron de referencia para la 166
    (`referencia_local_156_166.json`).
- **Resumen final de la serie** (READ_ONLY, 2026-11-05 08:23 UTC, `resumen_serie_tras_166.json`): 188 documentos PIO:
  14 `NORMALIZADA/COMPLETA` (todos Alliance: los 12 del plan y los 2 normalizados antes de la serie), 4 `NORMALIZADA/PENDIENTE` (previos a la serie), 135
  `PROVEEDOR_NO_SOPORTADO`, 12 `ERROR` (defectos con intentos restantes), 7 `REVISION` (defectos 4 de 4), 16
  `PENDIENTE` (6 del plan tras la posición 166 y 10 importados después del plan). 0 NORMALIZANDO, 0 claims.
  Facturas: 59 (55 Alliance), 11 `CONCILIADA` (30.785,21) y **48 `PENDIENTE_CONCILIAR` (190.517,33)**. Todos los
  Alliance del plan, persistidos. **Serie parada tras la posición 166** (decisión de Pio).
- `PENDIENTE` (hito, con decisión de Pio): enviar la evidencia por celda en llamadas aparte (tabla de evidencias
  con `lz4`, persistencia con documento ligero), para que el coste fijo por petición (parseo del JSON, firma y
  recorridos, proporcional a los 4–5 MB del payload) no dependa del margen del límite.
- **SERVICIO BÁSICO (Pio, 2026-11-03):** el cargo de 31,46 es el cargo mensual de servicio de Alliance
  (transporte/logística) y va en la factura con vencimiento a principio de mes (día 6). Correcto en 08007499.
  El banco 2AZ no lo listaba porque solo guarda el número de movimientos comerciales, no su detalle; lo que se
  comparó eran las operaciones de las filas de albarán (los 3 abonos). Informativo.

### Noche 3→4/12, la primera con Alliance 1.3.4, y sincronización del 03/12 (READ_ONLY, 2026-12-04)

`CONFIRMADO EN PRODUCCIÓN` (lectura READ_ONLY del 2026-12-04; evidencias en `C:\ControlFarmacias\evidencias_noche_0312\`
con `SHA256SUMS.txt`; informe de la noche en `C:\ControlFarmacias\noches_auto\2026-12-03`, sha256 comprobado).

- **Noche:** REAL, `FIN_LIMITE` (22:15:04–22:16:13, límite de 5 documentos), commit `b99dcd6` (HEAD, origin local y
  remoto iguales), `POSTCHECK_OK`, sin filas ajenas. Las 4 tareas, `Ready` con último resultado 0. Flags `t|t|f|{PIO}` y
  contrato en `SOMBRA`.
  - 5 documentos de `DESEMBRE_26/1A_DESENA`: el Alliance (08014332 a 08014335, `NORMALIZADA/COMPLETA`), 3
    `PROVEEDOR_NO_SOPORTADO` y 1 defecto `EXTRACCION_LOCAL_ERROR` en `REVISION` (f857a683, sin facturas).
  - **Contrato en sombra:** 3 de 4 cumplen; **08014334** falla con `TOTAL_DOCUMENTAL_NO_EXPLICADO` (filas 657,44,
    total 551,27, diferencia 106,17).
  - **Conciliación:** 08014333 `CONCILIADA` (+0,02). **08014334, n.º 1 con `DIFERENCIA` −106,17, va a «para revisar»
    sin reclamarse ni gastar intentos**, y con ella termina la conciliación de la noche. Pendientes de Alliance:
    08014332, 08014334, 08014335, 08005254 y 08006123. **Mientras 08014334 sea la n.º 1 y simule `DIFERENCIA`, ninguna
    noche concilia las que vienen detrás.**
  - **DECISIÓN DE PIO (2026-12-04): las filas `DIRECTO` de 08014334 son abonos sin albarán, como `CARGO/ABONO
    DIRECT`.** Irá en `alliance-local` 1.3.5 el lunes 2026-12-07, no antes. Hasta entonces la 1.3.4 sigue con autoridad
    sin cambios y 08014334 sigue persistida con 1 albarán. Cómo se trata la factura ya persistida (la 1.3.5 solo afecta
    a lo que se lea después) queda para ese día.
- **08014334, distinto de lo anotado el 2026-12-02:** no va a `REVISION`; se persiste con 1 albarán de 657,44 y las
  dos filas `DIRECTO` quedan como aviso `CANDIDATO_ALBARAN_NO_PROMOVIDO` (no bloqueante), como las filas no promovidas
  de antes. Es el comportamiento del código con el contrato en `SOMBRA`.
- **Sincronización del 03/12 (21:30):** solo `ACTUALIZADO`, sin revisiones nuevas.
  - **272506** (1007865880): PUC 0,00 → **78,51** y descuento 100 → 33,06. **No es 78,52:** el PDF dice 78,52 y
    Farmatic da 78,51 (33,06 % sobre PVP 117,28). La diferencia de 0,01 queda dentro de los 0,05 por línea.
  - **300967** (7037746996): PUC y PVP 61,19 → **48,49**.
  - Nombre del proveedor «1.- SAFA» → «7.- COFARES» en los 7 contadores de la R18. Ningún albarán con id 185 conserva
    otro nombre.
  - Siguen sin resolver las revisiones 4290, 4294, 4315, 4340, 4341, 4344 y 4345.
- **Cashflow:** 23:45 `SIN_CAMBIOS` (código 0), mismo Excel (`975167e4`) que la importación `OK` vigente de las 09:10
  del 03/12.

### Simulación de conciliación de Cofares repetida (2026-12-04)

Captura READ_ONLY de `public.albaranes` y simulación local con `buscar_albaranes_factura` del repositorio (`b99dcd6`).
Evidencias en `C:\ControlFarmacias\estrategia_facturas\cofares_conciliacion_0412\` (`INFORME_SIMULACION_COFARES_0412.md`,
`SHA256SUMS.txt`). 427 albaranes de Cofares de PIO y 4894 reservas.

- **Reglas actuales:** concilian **12 de las 15** facturas de mercancía (3 el 02/12), con 376 de 380 líneas.
- **Con `FORMATO_COFARES` encendida** (la constante de la autoridad, ahora con la regla del repositorio): **14 de 15**,
  con 379 de 380 líneas.
- **La que falla en los dos casos:** 5450053282, por 1010444383 (58,27): mismo número e importe, pero 17 días después en
  Farmatic, fuera de ±15.
- 272506 casa por número exacto (78,52 frente a 78,51) y 300967 exacto (48,49).

### Lector genérico con IA: orquestador en sombra, solo a mano (2026-12-04)

- **Orden de Pio (2026-12-04):** `src/facturas/lector_ia/orquestador_staging.py` (0.1.0) con el prompt
  `prompt_v2.txt`. Reglas en REGLAS_CRITICAS («orquestador en sombra»). Sin tarea programada, sin noche y sin Supabase
  ni Farmatic.
- **Diferencias con el diseño** (`pruebas/auditoria_generico/DISENO.md`; las decide Pio):
  - el selector es local, por el recorrido del Drive de la importación, y no `documentos_facturas`;
  - la puerta «noche `EN_CURSO`» queda cubierta por la franja de 08:00 a 19:30, sin conexión;
  - solo entran los PDF que ningún lector reconoce; los que el lector reconoce y luego cae no entran todavía;
  - el CLI instalado (2.1.296) no tiene `--max-turns`: el tope es de 900 s por documento;
  - `Read` va sin reglas de permiso y en `dontAsk`, para que solo lea dentro de su directorio temporal (observación
    del revisor). Falta comprobar en la primera pasada real que así lee las páginas. Si no, el documento queda
    `PENDIENTE` sin efectos.
- **Tests:** `tests/facturas/lector_ia/test_orquestador_staging.py` simula `claude -p`, el Drive y pdfium. Cubre las
  puertas, el entorno sin secretos, el saneado (ningún NIF ni DNI en la salida), la atomicidad, `LIMITE_PLAN`, los
  límites, el Excel y que el módulo no importa nada de producción.
- **Selección en seco** sobre el Drive real (`--solo-seleccion`, 04/12, sin IA y sin escribir): la primera pasada leería
  20 PDF de diciembre y noviembre (tope de la pasada). Los PDF que el motor no carga («Texto y cajas de caracteres no
  están alineados») van a la IA con su texto por página.
- **Ninguna pasada real todavía:** la primera, con un PDF, la autoriza Pio (DISENO §11.6). *(Superado: ver la
  sección siguiente.)*

### Lector IA 0.2.0: primera tanda y tarea programada (2026-12-07)

- **Primera tanda (orden de Pio del 2026-12-07), a mano:** pasada 08:01–08:05, `FIN_LIMITE_PASADA`; 20 PDF leídos y
  28 `CON_LECTOR`. **12 AUTO_OK y 8 REVISION**. `Read` sí lee las páginas en `dontAsk` (queda comprobado). Causas de
  REVISION: `DESTINATARIO:OTRO` ×3 (Drasanvi; falla cerrado), sin vencimientos ×2 (Guimerà; abono de Ecoceutics),
  descuadre de RE o de tramos ×2 (Expacience), tramo sin % ni cuota ×1 (GEFA). Excel para Pio:
  `C:\ControlFarmacias\estrategia_facturas\ia\revision_ia.xlsx` (21 facturas, con la Dermofarm del 04/12). Ninguna
  con autoridad.
- **0.2.0 (orden de Pio del 2026-12-07):** `ejecutar_lector_ia.bat` para la tarea «ControlFarmacias - Lector IA en
  sombra» (lunes a viernes, 10:30 y 16:00, Usuari, oculta; **la crea Pio**), franja comprobada también antes de cada
  documento (`FIN_HORARIO`) y `SHA256SUMS.txt` con LF (el de la primera tanda tenía CRLF; comprobado a mano con los
  CR quitados: 25/25 OK).
- **Tests:** franja a mitad de pasada, sumas con LF y el `.bat` (lanza el módulo sin argumentos y devuelve su código).
  El test no nombra la ruta del registro del `.bat`: decisión (b) de Pio tras el bloqueo del hook de `logs/`.
- **Tarea creada por Pio (2026-12-07, `Ready`). Primera pasada programada, 10:30:** resultado de la tarea 0,
  `FIN_LIMITE_PASADA` (10:30–10:34), 20 PDF leídos y 29 `CON_LECTOR`: **8 AUTO_OK y 12 REVISION** (causas: sin
  vencimientos ×8, campos ×5, suma de tramos no evaluable ×4, destinatario de otra titular ×3, fecha no en el texto
  ×1, destinatario ausente ×1). `SHA256SUMS.txt` ya en LF: `sha256sum -c` directo, todo OK. `revision_ia.xlsx`
  actualizado. Ninguna con autoridad.

### Lector IA 0.3.0: vencimiento por plazo impreso y condiciones declaradas por Pio (2026-12-07)

- **Qué imprimen las 8 «sin vencimientos» de las 10:30 (revisado a mano):** ninguna trae fecha ni plazo. Guimerà ×2
  (escaneadas) no dicen nada del pago; las 4 «Devolució» de Ecoceutics (Hygie31) solo «Domiciliació»; el agua ×2,
  cargo en cuenta sin fecha.
- **Aprobado por Pio y hecho, en sombra (REGLAS, «vencimiento sin fechas impresas»):** prompt v3 con
  `condiciones_pago`, validadores 2.2.0 (`DERIVADO:PLAZO`; «contado» a REVISION; tabla cerrada `DECLARADO:PIO` para
  Guimerà, Hygie31 y las devoluciones de Ecoceutics) y orquestador 0.3.0 (lo guarda saneado, sin cuentas, y lo saca en
  el Excel: columnas «Condiciones de pago» y «Vencimiento derivado», con el margen del aviso). Sin autoridad.
- **Lo ya leído no cambia:** las lecturas del prompt v2 no traen `condiciones_pago` y siguen `AUSENTES`; el
  orquestador no relee lo `LEIDO`. Aplica a lo que se lea desde la pasada siguiente al commit.
- **Interpretaciones a confirmar por Pio** (*superadas el 2026-12-08: ver «Lector IA 0.4.0»*): Hygie31 «al mes siguiente, entre 15 y 30» se toma como del día 15 al 30
  del mes siguiente (como Guimerà), no como 15–30 días desde la fecha; Ecoceutics «el mismo mes, a los 10–15 días» se
  calcula como fecha + 15 sin exigir el mismo mes (en 4 de las 7 devoluciones leídas, +15 cae en el mes siguiente).
- **Tests:** `tests/facturas/certificacion/test_validadores_ia_plazo.py` y los de la 0.3.0 en
  `tests/facturas/lector_ia/test_orquestador_staging.py`. El banco saneado da el mismo resultado (268 AUTO_OK).

### Cashflow: selección del Excel por «el único de la carpeta» (2026-12-08)

- **Decisión de Pio (2026-12-08):** el nombre del Excel puede cambiar. `importar_cashflow.seleccionar_fichero` toma el
  único Excel (`.xlsm` o `.xlsx`, sin `~$`) de `C:\GoogleDrive\CASHFLOW`, se llame como se llame; las hojas PÍO, RITA y
  SL las sigue exigiendo la lectura (`HOJA_AUSENTE`). Con 0 o con 2 o más, `ERROR` sin registrar nada, con los
  códigos de siempre en `detalle_error` y un `aviso` claro (nombres de los ficheros) en el informe y en `resumen.txt`.
  La copia estable conserva la extensión del original. Regla en REGLAS_CRITICAS («Selección del fichero»).
- **Carpeta hoy (16:55):** un solo fichero, `CASHFLOW.xlsm`, modificado el 2026-12-02 12:56; por eso las noches desde
  el 03/12 dan `SIN_CAMBIOS` (la importación vigente es la del 03/12 08:10 UTC).
- **Tests:** `test_cashflow_38b.py` (selección y aviso; copia de un `.xlsx`) y `test_integracion_pg17_38b_cashflow.py`
  (aviso en el informe y en `resumen.txt`; un `.xlsx` con otro nombre se importa `OK`).
- **Comparación READ_ONLY base ↔ Excel (2026-12-08, sin tocar nada;
  `C:\ControlFarmacias\estrategia_facturas\cashflow_vencimientos_0812\`):** Cofares cuadra por decena desde julio
  salvo 1751,42 (01/08) y 35,86 (01/12) solo en el Excel y los 177,74 de 5460017198 (vencimiento sin importe); Alliance
  cuadra en las decenas futuras 11/12, 21/12, 11/01, 21/01 y 01/03, y en las demás el Excel lleva casi siempre más. Las
  83 facturas de Alliance de Fedicom (abril–10/11) están todas en la base con el mismo total y fecha
  (`C:\ControlFarmacias\fedicom_0\cruce_0812\`). Ningún concepto del cashflow tiene el CIF de Alliance ni de Cofares.
- **Propuestas para el 2026-12-09 (Pio, sin aplicar):** R14 para los 8 vencimientos sin importe (7 de Alliance y
  5460017198) y asociar los CIF de Alliance y Cofares a su concepto del cashflow.

### Lector IA 0.4.0: B17733601 solo abonos a favor de PIO y relectura de «sin vencimientos» (2026-12-08)

- **Decisiones de Pio del 2026-12-07 por la noche, hechas el 08/12 en sombra (REGLAS, «vencimiento sin fechas
  impresas»):**
  - **validadores 2.3.0:** CIF B17733601 (Ecoceutics e Hygie31, la misma empresa) **solo** para devoluciones o abonos
    a favor de PIO: COBRO entre 15 y 30 días desde la fecha de factura, aunque el total salga en positivo (fecha = +30;
    el margen del aviso, +15 a +30). Un cargo a PIO de ese CIF va a REVISION (`CARGO_SIN_REGLA_DE_PIO`) hasta que Pio
    los revise; sin literal claro, REVISION. Se quita la separación por tipo de documento. Guimerà sin cambios;
  - **orquestador 0.4.0:** relee con el prompt vigente (v3), una sola vez, las lecturas de un prompt anterior que
    quedaron en REVISION solo por `VENCIMIENTOS:AUSENTES`. La anterior queda en `lecturas_anteriores` (en las sumas,
    fuera del Excel). Si la relectura falla, el documento sigue `LEIDO` con la anterior y se reintenta en la pasada
    siguiente. Cuenta en los límites de la pasada.
- **En el staging hoy:** 61 lecturas, todas del prompt v2. Las que se releerán son 9: 7 «Devolució» de B17733601 y 2
  facturas de Guimerà. Las demás REVISION tienen otras causas y no se releen.
- **Tests:** los de B17733601 en `test_validadores_ia_plazo.py` (abonos sin separación por tipo, cargo a REVISION,
  literal no claro) y los de la relectura en `test_orquestador_staging.py` (solo las de «sin vencimientos», la anterior
  conservada, sin bucles con el prompt vigente, relectura fallida que conserva la anterior y falla cerrado).
- **Pasada de las 10:30 del 2026-12-08:** las 9 releídas; 8 pasan a AUTO_OK y 8293bdb9849d (Guimerà 1091) sigue en
  REVISION porque la relectura dejó vacío el total de la factura (`CAMPOS:FALLO`); no se relee más, lo mira Pio.
- **Orquestador 0.4.1 (Pio, 2026-12-08, `ec2ed37`):** en la relectura se escribe primero la lectura nueva entera
  (`lecturas/{sha}.nueva`, fuera del `*.json` del Excel y de las sumas) y después se mueve la anterior; un fallo en
  cualquiera de los dos pasos deja la anterior en su sitio.

### Lector IA 0.6.0: vencimientos visibles y comentarios de Pio (2026-12-11, en sombra)

- **Pasada de las 10:30 del 2026-12-11 (orquestador 0.5.0):** `PASADA_OK`; las 26 marcas SÍ que Pio puso el
  2026-12-10 se registraron (`nuevas: 26`, 0 inválidas, 0 ambiguas) en `confirmaciones_pio.json` y el Excel se
  reescribió con ellas. Contadores hacia N=5 (en sombra, sin autoridad): Dermofarm (A08283624) 11 SÍ de 11 PDF,
  Hygie31/Ecoceutics (B17733601) 9 de 9 y Pierre Fabre Ibérica (A08008724) 6 de 6; los tres alcanzan N=5. Los
  textos y notas de Pio del 2026-12-10 están en `comentarios_pio_revision_ia_2026-12-10.csv` (26 filas).
- **Orquestador 0.6.0 (DECISIONES DE PIO del 2026-12-10, punto 4, opción (b), D1–D3; reglas en REGLAS_CRITICAS,
  «N = 5»):** columna «Vencimientos (fecha · importe · procedencia)»; `AUTO_OK` sin vencimiento con fecha e importe
  → `REVISION` `VENCIMIENTO_SIN_FECHA_O_IMPORTE`; columna «COMENTARIO DE PIO» en `comentarios_pio.json`; notas y
  texto libre de «CONFIRMADO POR PIO» al comentario; `vencimientos_para_cashflow` (D1); carga única
  `sembrar_comentarios` del CSV. Ensayo READ_ONLY sobre el staging: de 128 facturas, 77 `AUTO_OK` y las 77 con
  vencimiento visible (35 leídos, 32 R14, 12 declarados por Pio), 0 pasan a `REVISION` por la comprobación nueva;
  la carga del CSV casa 26 de 26 (sin aplicar).
- **Tests:** `tests/facturas/lector_ia/test_orquestador_staging.py`.

### Lector IA 0.7.0 y validadores IA 2.4.0: destinatario decidido por Pio (2026-12-11, en sombra)

- **Decisiones de Pio (2026-12-11)** sobre las 33 facturas de la IA con destinatario `OTRO`
  (`C:\ControlFarmacias\estrategia_facturas\ia\PROPUESTA_DESTINATARIO_NIF_1112.md`, aprobada): 12 eran de PIO con el
  prefijo «ES» delante del NIF; Neovital (2), SB Farmaconsultores (3) y Sant Lluc 34 + Dictator (12, una SL que
  paga PIO; la SL titular, pendiente de que Pio la confirme) son de PIO; Fenie Energía (2) es la luz de RITA pagada
  desde PIO (`PIO_POR_CUENTA_DE_RITA`, cuenta para el saldo PIO↔RITA); Pierre Fabre SIF1510434 es de RITA, movida;
  una Neovital duplicada la borró Pio. El sistema no guarda ningún NIF de RITA (la barrera solo conoce a PIO).
- **Código:** validadores 2.4.0 (NIF normalizado, `TITULARES_DECLARADOS_PIO` por pareja con la pareja de Fenie);
  orquestador 0.7.0 (`destinatario_pio.json`, `pdf_retirado`, fuera de la hoja y de N, `--salida` exacta también en
  `sembrar_comentarios`); `requirements.txt` con `xlrd==2.0.1` (la instala Pio). Reglas en REGLAS_CRITICAS, «N = 5».
- **Staging:** `destinatario_pio.json` sembrado con 32 decisiones (29 `PIO`, 2 `PIO_POR_CUENTA_DE_RITA`, 1 `RITA`).
  Ensayo READ_ONLY: de las 31 filas decididas que quedan en la hoja, 20 pasan a `AUTO_OK` y 11 siguen en `REVISION`
  por otras causas (vencimientos, suma de tramos, campos); la Neovital borrada y la Pierre Fabre movida se marcan como
  PDF retirado en la pasada siguiente.
- **Pasada de las 16:00 (0.7.0):** 126 filas (97 `AUTO_OK`, 29 `REVISION`), 31 con la decisión de Pio en la columna
  Destinatario, 26 SÍ y 26 comentarios conservados, 2 PDF retirados fuera de la hoja y de N.
- **Validadores 2.5.0 (decisión de Pio, 2026-12-11):** Pio confirma la SL titular de Sant Lluc 34, que paga PIO;
  dada de alta por pareja (`SL_SANT_LLUC`) con Endesa, Comercializadora Regulada, Aguas de Barcelona y Dictator
  (la misma SL en los 12 PDF). Vale para las facturas nuevas; las 12 ya leídas siguen por `destinatario_pio.json`.
- **Validadores 2.6.0 y orquestador 0.8.0 (decisión de Pio, 2026-12-14):** validador `FECHA` (fecha de factura entre
  la lectura − 365 y + 7 días; vencimientos entre la fecha de factura y + 365 días; fuera, `REVISION`). Medido sobre
  las 128 facturas del staging: solo Arkopharma A2007731 (abono de 2020, `AUTO_OK` con la 2.5.0) habría ido a
  `REVISION`; TOTALCARE G/21.506 sin fecha sale `NO_APLICA` y ya estaba en `REVISION`. Las lecturas guardadas no se
  revalidan. El banco de regresión (296 lecturas, 268 `AUTO_OK`) no cambia: sin referencia el validador no aparece.
- **Saldo PIO↔RITA:** ya no se analiza (DECISIÓN DE PIO, 2026-12-19; ver «Extractos del banco: F0 de PIO y RITA»).
  Los 1.664,94 € que PIO pagó por cuenta de RITA (15/06 a 19/10) están en el extracto de PIO.
- **Pendiente para cuando se active RITA (decisión de Pio, 2026-12-11):** dar de alta el NIF de RITA en la barrera
  de farmacias. Hoy no se añade.

### Migración 51 de la web aplicada (2026-12-18)

- **51-D (2026-12-18, CONFIRMACIÓN EXPLÍCITA DE PIO; web con H7-LAB-1b, `c7d7a95`):**
  - Comprobaciones previas: cobertura de CIF `COBERTURA_OK` (los vencimientos de PIO desde hoy tienen 3 CIF, los
    3 con fila, y ninguno sin CIF) y preflight de ensayo `OK_SALVO_FLAGS`.
  - Flags apagados y la web avisada. Preflight `PRECONDICIONES_OK` (10:48 UTC).
  - Pio ejecutó `desplegar_51.py` una sola vez (`342dfa1`): `APLICADA` de 10:59:47 a 11:00:01 UTC, 7/7 y 6/6.
    Postcheck de la web `POSTCHECK_OK`, 35 vigentes de 35.
  - `check:real` de la web OK: 35 filas, 0 no localizados, 0 sin fila, 0 ambiguos, 0 abonos pendientes y 0
    conceptos sin coincidencia; 41 vencimientos futuros enlazados por CIF (113.632 €).
  - Flags encendidos y `FLAGS_OK` `t|t|f|{PIO}`.
  - Evidencias en `C:\ControlFarmacias\evidencias_51` (`NOTA_VENTANA_51_1812.md` y `SHA256SUMS.txt`).
  - Los ensayos de despliegue y rollback de la 51 pasan a `SUITE_HISTORICA`. `desplegar_51` no se repite.
- **Siguiente:** H7-LAB-1c de la web (normalización del CIF en pantalla) y después la 54 (APLICADA el 2026-12-19).

### Prioridades de Pio desde el 2026-12-19

- **DECISIÓN DE PIO (2026-12-19):** prioridad absoluta, que la cadena factura → albarán → vencimiento → banco →
  previsión funcione al milímetro. Orden de trabajo:
  1. ventana de la 54 y su 54-D (hecho el 2026-12-19);
  2. migración 52: guardar las facturas de laboratorio confirmadas de la IA, con sus vencimientos en el cashflow;
  3. banco F1 en sombra: importar cada noche el extracto de PIO y casar cada cargo con su vencimiento, marcando los
     pagos con la fecha real del banco;
  4. previsión de tesorería con el saldo real del banco como punto de partida;
  5. afinar `REVISION`: relecturas de la IA y diferencias de Fedefarma y HEFAME.
- Antes de cualquier código de la 52 y de F1, un plan sin código con lo que hace falta de Pio.

### Lector IA: validadores 2.7.0, orquestador 0.10.0 y prompt v4 (2026-12-20)

- Decisiones de Pio del 2026-12-18 (reglas en REGLAS_CRITICAS, «Desde el 2026-12-20»), en sombra y sin aflojar
  ningún validador: prompt v4 que pide el total de la factura y la RE de cada tramo; relectura, una vez, de las
  lecturas de un prompt anterior con alguna factura en REVISION (salvo RITA, APARTAR, PDF retirado o con marca o
  comentario de Pio); importe R14 con el total a pagar cuando no se lee el total de la factura; fechas con espacios
  (TOTALCARE); contador de N = 5 por CIF normalizado.
- Medido el 18/12 sobre el staging: de las 16 `CAMPOS:FALLO`, 15 sin total de la factura y 1 por la fecha de
  TOTALCARE.
- Resultado (pasadas de Pio del 20/12 a las 09:07 y 09:16, con la tarea programada): releídas las 28, 10 pasan a
  `AUTO_OK` y 18 siguen en REVISION (sobre todo `SUMA_TRAMOS:DESCUADRE` y `FORMA_DE_PAGO_SIN_FECHA`); el escritor
  registró las lecturas nuevas en la base con estado OK.

### Revisión de la mañana con el banco y medición M0 de la 52 (2026-12-20)

- `revisar_noche.py` 1.1.0 (DECISIÓN DE PIO 2026-12-20): la tarea «ControlFarmacias - Banco F1 en sombra» (07:00,
  creada por Pio) sale en la revisión de cada mañana. Su 0 es BANCO OK y su 1 es ATENCIÓN del banco (se informa, no
  es causa de la noche); otro código, sin ejecutar el día siguiente, en ejecución o no encontrada sí lo son. (Códigos
  sustituidos el 2026-12-21 por los de F1 1.2.0 y `revisar_noche.py` 1.2.0: ver más abajo.)
- `pruebas/auditoria_52/medicion_m0.py` 1.0.0, READ_ONLY por la puerta del 2AT y probado en PG17: de las lecturas IA
  confirmadas SI, cuántas pasarían hoy cada comprobación de la 52 y por qué no las demás, con la propuesta de la
  primera tanda de Dermofarm (D52-6). No promueve nada. Se ejecuta tras el commit y antes de las 20:00.
- M0 en producción (12:11): de 101 confirmadas SI, 73 pasan. No pasan 16 sin fila de cashflow (suministros y
  servicios), 12 sin tipo determinable y 2 de Fenie por cuenta de RITA; 0 ya existentes. Dermofarm: 11 pasan.
- **DECISIONES DE PIO (2026-12-20):** primera tanda, las 5 de Dermofarm más antiguas; si sale bien, en la misma
  ventana, las 5 de vencimiento futuro. Las 12 sin tipo: regla `DERIVADO:SIGNO` a proponer para una relectura o un
  commit posterior, no en la 52; la 52 solo la aplica en su versión estrecha (sin literal y con total negativo =
  ABONO; sin literal y con total positivo no se determina: ver REGLAS_CRITICAS). Las 16 sin fila quedan fuera hasta
  que Pio les asigne fila.
- Código de la 52 (APLICADA el 2026-12-21; ver abajo y REGLAS): migración y rollback, `sql_52.py`, `preflight_readonly.py`,
  `postcheck_readonly.py`, `desplegar_52.py` y `promover_ia.py` (plan READ_ONLY y aplicar por tandas), con su ensayo
  en PG17 (`test_integracion_pg17_52.py` y `test_integracion_pg17_52_despliegue.py`). Ventana el 2026-12-21, cuando
  la web haya subido H7-LAB-2. Commit `a0a0a85`, subido.
- **DECISIONES DE PIO (2026-12-20, tras `a0a0a85`):** todas las promovidas como `MERCANCIA`; solo las lecturas
  `AUTO_OK` con su SÍ (las de REVISION, aunque tengan el SÍ, no; si hace falta alguna, Pio la aprueba una a una);
  sin literal, el total negativo es ABONO marcado `DERIVADO:SIGNO`. Aplicado en la RPC, en `promover_ia.py` y en el
  M0 1.1.0 (motivo `NO_AUTO_OK`), antes de la ventana.

### Migración 52 APLICADA y dos tandas de Dermofarm (2026-12-21)

- Noche 20→21: `NOCHE OK` (0 documentos y 0 facturas: el CIF guardado por el trigger de la 54 aún no se ha visto en
  una factura nueva). Banco F1 de las 07:00: ATENCIÓN (código 1), la misma que el 20/12 con el extracto sin cambios.
- H7-LAB-2 de la web subido (`bc896bc`, `web/fase1`). M0 1.1.0 antes de la ventana: de 111 confirmadas SI, 74 pasan
  (no pasan 20 `NO_AUTO_OK`, 17 sin fila de cashflow, 12 sin tipo y 2 de Fenie por cuenta de RITA); Dermofarm 11 de 11.
- Ventana con los flags apagados y la confirmación de Pio (evidencias en `C:\ControlFarmacias\evidencias_52`, con
  `SHA256SUMS.txt`): preflight `PRECONDICIONES_OK` (11:38 UTC); `desplegar_52.py` desde `0ac9662` `APLICADA`
  (11:39:01-11:39:11 UTC) con `POSTCHECK_OK`; primera tanda (2001463344, 2001464194, 2001465165, 2001475903,
  2001495696) `PLAN_OK` y `PROMOVIDA` a las 12:01 UTC; segunda (2001509970, 2001516686, 2001527055, 2001529974,
  2001530699) `PLAN_OK` y `PROMOVIDA` a las 12:05 UTC. Resultado: 169 → 179 facturas y vencimientos, historial
  1674 → 1694, 10 facturas en `PENDIENTE_REGLA_CONCILIACION`, 97 documentos en `NORMALIZADA` (5 + 5 desde
  `PROVEEDOR_NO_SOPORTADO`). Flags encendidos por Pio: `FLAGS_OK` `t|t|f|{PIO}` con la 54 entera.
- Ensayos de despliegue de la 52 a `SUITE_HISTORICA` (52-D). Las pruebas de la RPC y de `promover_ia.py` siguen en la
  suite principal.
- **APROBADO POR PIO para el commit siguiente (2026-12-21), junto con S4 de Fedefarma:** códigos del banco F1 (0
  informe escrito, OK o ATENCIÓN; 1 excepción; 2 uso o salida en un repositorio; 3 DPAPI ilegible; 4 Python no
  arranca; 5 conexión no configurada), `revisar_noche.py` 1.2.0 (lee la primera línea del informe del banco) y un
  script READ_ONLY que compruebe factura a factura lo guardado por cada tanda. Hecho en el commit siguiente (abajo).
- `check:real` de la web tras la 52 (Pio, 2026-12-21): 0 no localizados, +2.970,29 € en futuros (5 enlazados por CIF),
  +1.078,08 € en vencidos; las 10 con «Sin regla de conciliación» e importes correctos.

### Banco F1 1.2.0, revisar_noche 1.2.0, S4 de Fedefarma y comprobación por tanda (2026-12-21)

- **Códigos (DECISIÓN DE PIO 2026-12-21):** `src/banco/f1.py` 1.2.0 sale con 0 si escribe el informe (BANCO OK o
  ATENCIÓN: lo dice su primera línea), 1 con una excepción (solo imprime su clase), 2 por uso o salida dentro de un
  repositorio y 5 sin la conexión configurada. `ejecutar_banco_f1.ps1` añade 3 (fichero DPAPI ilegible) y 4 (Python
  no arranca); nunca 0 si algo falla.
- **`revisar_noche.py` 1.2.0:** de la tarea del banco solo vale el código 0; con él lee únicamente la primera línea de
  `C:\ControlFarmacias\informes_banco\banco_<día siguiente>.md`. Sin informe (`BANCO_SIN_INFORME`), con otra primera
  línea (`BANCO_INFORME_NO_RECONOCIDO`) o con otro código (`TAREA_CON_ERROR`): ATENCIÓN de la noche. La ATENCIÓN del
  banco se muestra en el informe de la noche y no es causa.
- **S4 de Fedefarma (DECISIÓN DE PIO 2026-12-20; CF26-005132 confirmada al capital social):** F1 lee de la base si la
  factura lleva la marca de servicio de la 48 con el concepto `S4_INTERESES_CAPITAL_SOCIAL` y el CIF de Fedefarma; sus
  vencimientos quedan `FUERA_DEL_BANCO` (`S4_CAPITAL_SOCIAL`), en una lista aparte del informe y sin ATENCIÓN. Sin la
  marca, el vencimiento se busca en el banco como siempre (falla cerrado: sigue saliendo como vencido sin cargo). Que
  no reste en el cashflow es del motor de la web (autoridad del cashflow): queda en REGLAS con el mismo criterio
  para que la web lo aplique.
- **`pruebas/auditoria_52/comprobar_tanda.py` 1.0.0** (READ_ONLY por la puerta del 2AT, con la puerta git): compara,
  factura a factura, lo guardado por una tanda con su plan (total con signo, vencimientos con su origen, tipo y su
  origen, estados, documento e historial). `TANDA_OK` o `TANDA_CON_DIFERENCIAS`.
- Pruebas: `tests/banco` (códigos, S4, excepción real por el `.ps1`), PG17 de la lectura con `cf_lectura` (S4 con la
  marca real), de la noche (los 4 casos del informe del banco) y de la comprobación por tanda
  (`test_integracion_pg17_52_tanda.py`).

### Migraciones 56B y 57 APLICADAS y abonos de Dermofarm promovidos (2026-12-28 y 2026-12-29)

- **Ventana del 28/12 (Pio, 17:26–17:31 UTC, scripts de `d4344be`; evidencias en
  `C:\ControlFarmacias\evidencias_57\v2812`, con `NOTA_VENTANA_2812.md` y `SHA256SUMS`):**
  - tanda 3 de la 52 (2001498173): `PLAN_OK`, `PROMOVIDA`, `POSTCHECK_OK` y `TANDA_OK`;
  - **migración 56B APLICADA** (sha LF `1fed9069…41e5`, `PRECONDICIONES_OK`, `POSTCHECK_OK`);
  - **migración 57 APLICADA** (sha LF `5f048feb…0305`), desplegada por `postgres`, con `PRECONDICIONES_OK` y
    `POSTCHECK_OK`;
  - el plan del abono del 17/07 dio `PLAN_NO_OK: NO_PASA:2700282621:SIN_SI_VIGENTE` y no se aplicó: en el staging
    local la fila del abono no tenía el SÍ de Pio (ni marca en `confirmaciones_pio.json` ni relectura). Pio lo marcó
    esa tarde, también el del 16/04;
  - flags encendidos: `FLAGS_OK t|t|f|{PIO}`.
- **Noche 28→29:** `NOCHE OK` (commit `d594784`). Registró por su sha (`SHA_INCLUIDOS_FUERA_DE_ALCANCE`) las dos
  facturas de Dermofarm que faltaban, `FEBRER 26\2A DESENA` y `ABRIL 26\1A DESENA`, y las dejó
  `PROVEEDOR_NO_SOPORTADO`. El M0 del 29/12 (`C:\ControlFarmacias\evidencias_57\m0_2912`) da que pasan 2001447268 y
  2001460626, antes `SIN_DOCUMENTO`.
- Pasada IA de las 10:30 del 29/12: los SÍ de los dos abonos guardados (2 confirmaciones nuevas) y subidos a la base.
- **Ventana del 29/12 (Pio, 11:08–11:11 UTC, scripts de `d594784`; evidencias en
  `C:\ControlFarmacias\evidencias_57\v2912`, con `NOTA_VENTANA_2912.md` y `SHA256SUMS`):**
  - tanda 4 de la 52: 2001447268 (12/02, 224,69, vence el 07/05) y 2001460626 (31/03, 344,60, vence el 25/06):
    `PLAN_OK`, `PROMOVIDA`, `POSTCHECK_OK` y `TANDA_OK`;
  - abonos promovidos por la 56B, los dos `CALCULADA`, con la aplicación de la base igual a la del plan:
    - 2700279906 (16/04, −106,57): resta del cargo del 07/05 de 2001447268, neto 118,12;
    - 2700282621 (17/07, −109,36): resta del cargo del 05/08 de 2001475903, neto 159,60;
  - flags encendidos: `FLAGS_OK t|t|f|{PIO}`.
- El banco F1 aún no lee `cf_vencimientos_con_abonos`. Mientras no lo haga, compara los vencimientos enteros de
  2001447268 y 2001475903 con cargos que ya llevan restado el abono.
- **Abono de 31,50 (`C:\GoogleDrive\FACTURES PIO\NOVEMBRE 26\2A DESENA\DERMOFARM ABONO VTO 25.12.26 PIO.pdf`): no se
  promueve (DECISIÓN DE PIO, 2026-12-28).** El F1 del 28/12 casó el cargo de Dermofarm del 23/12 con 2001509970 por
  444,76 enteros: el abono no se descontó. Con la 56B antes de la 55 caería en una factura ya pagada. Esperado: el
  cargo del 13/01 de **1.018,40** (1.049,90 − 31,50). **Pendiente de confirmar con el extracto de enero.** Es caso de
  prueba para la 55: `ABONO_NO_DESCONTADO`, el abono pasa al siguiente cargo pendiente.
- **`FIJADA` con la 55 (condiciones aprobadas por Pio el 2026-12-28):**
  - `FIJADA` sale de `cf_abonos_aplicacion()`, con su fecha, sus facturas y su neto;
  - las tres vistas siguen leyendo solo de la función, nunca de `cf_abonos_aplicacion_estado`;
  - un test en PG17 de la 55 compara, abono a abono, la función y la vista, también con `FIJADA`.
  La web falla cerrado si no coinciden.
- Lo que lee la web: `docs/web/CONTRATO_ABONOS_56B_57.md` y `pruebas/auditoria_2bn/DISENO.md` (ampliación de la 57).

### Noche 21→22, extractos nuevos y banco F1 1.3.0 (2026-12-22)

- Noche 21→22: `NOCHE OK` (0 documentos y 0 facturas nuevas; 179 facturas de PIO). `f57cd3a` subido por Pio.
- Banco F1 de las 07:00 (1.2.0): `ATENCIÓN: FICHERO_NO_RECONOCIDO, …`. Los extractos nuevos llegaron con el nombre de
  CaixaBankNow (`Moviments_compte_<número> (n).xls`), sin PIO ni RITA. Pio los renombró y relanzó F1:
  `UNION:SOLAPE_NO_COINCIDE`. En los 69 movimientos del solape coinciden fecha, fecha valor, importe y saldo; solo
  cambia la huella del concepto en 10, todos de clase OTRO, TRASPASO o TRANSFERENCIA (el banco cambió su texto). El
  registro no cambió (saldo a 18/12).
- CF26-005132 sale `FUERA_DEL_BANCO` (`s4_capital_social: 1`): tiene la marca S4 de la 48 en producción; no hace falta
  migración (Pio).
- Dermofarm de la primera tanda: 4 de 5 casan. 2001475903 (268,96, vence el 05/08) frente al cargo del 05/08 de
  159,60: la diferencia es el abono 2700282621 (−109,36, 17/07, «DERMOFARM ABONO VTO 5.8.26 PIO.pdf»), que no está en
  la base: el lector local `dermofarm-historico-local` (sin autoridad) lo deja `CON_LECTOR` y la IA no lo lee.
- **Banco F1 1.3.0 (DECISIONES DE PIO 2026-12-22):** el extracto se reconoce por la terminación de la cuenta
  (0048 = PIO, 7723 = RITA) en el nombre o, si el nombre no nombra ninguna, en la celda de la cabecera; dos de la
  misma cuenta, fallo cerrado. En el solape, una huella distinta solo se admite si el movimiento no es de proveedor
  ni con el concepto antiguo ni con el nuevo (`SOLAPE_HUELLA_PROVEEDOR`); saldo encadenado obligatorio; el informe
  da el recuento de huellas cambiadas. Pruebas en `tests/banco/test_banco_f1.py`.
- **Hueco del lector IA (solo staging local, desde el 01/04):** 81 documentos en `CON_LECTOR` con un lector sin
  autoridad que la IA no leía: 73 facturas y 8 abonos (HEFAME 19, Suavinex 15 + 3 abonos, Ecoceutics 14, Totalcare
  7, Eports 6, Moretti 4, HPlus 3, Logista 3, Dermofarm 3 abonos, Pierre Fabre 2 abonos, gas de casa 1, L'Oréal 1).
  El tipo sale del nombre del fichero.
- **Lector IA, orquestador 0.11.0 (DECISIONES DE PIO 2026-12-22), en sombra:** solo un lector con autoridad aparta un
  documento de la IA. Los 81 vuelven a la cola (`RELECTURA_SIN_AUTORIDAD`) y la IA los lee con lectura doble contra
  el lector local: `CONSENSO` o `DISCREPANCIA` con los campos que difieren, más el contador por lector de
  coincidencias perfectas seguidas, en el Excel. `--sha` sirve para leer primero los tres abonos de Dermofarm
  (`1cae18e21037`, `1337762f4e6c` y `267de6677b56`). Con los PDF actuales, el lector local falla en 12 de los 81 y
  esos 12 saldrán como `DISCREPANCIA`. Pruebas en `tests/facturas/lector_ia/test_orquestador_staging.py`.
- **Lector IA, orquestador 0.12.0 (DECISIÓN DE PIO 2026-12-22, noche), en sombra:** Pio no veía la lectura doble
  porque estaba en la hoja Documentos, y él trabaja solo con la hoja Facturas. La hoja Facturas lleva ahora delante
  cuatro columnas: «Ruta completa del PDF», «QUÉ MIRAR», «Lectura doble» y «Campos que difieren». Primero salen las
  filas sin marcar y, de ellas, las `CONSENSO`. `--solo-excel` regenera el Excel sin la IA, con lo ya guardado.
  Rutas de los tres abonos de Dermofarm (sacadas en local por el sha):
  - `C:\GoogleDrive\FACTURES PIO\ABRIL 26\2A DESENA\DERMOFARM ABONO VTO MAYO 26.pdf` (106,57);
  - `C:\GoogleDrive\FACTURES PIO\JULIOL 26\3A DESENA\DERMOFARM ABONO VTO 5.8.26 PIO.pdf` (109,36);
  - `C:\GoogleDrive\FACTURES PIO\NOVEMBRE 26\2A DESENA\DERMOFARM ABONO VTO 25.12.26 PIO.pdf` (31,50): es el que Pio
    comprueba a mano, por la `DISCREPANCIA` del lector local.

  El código de la 56B quedó aparcado fuera del repo la noche del 22/12 y volvió al repo el 23/12 (abajo).
- **Migración 56B: PREPARADA el 2026-12-23; APLICADA el 2026-12-28 (arriba).** Abonos de Dermofarm sin vencimiento propio, con la
  aplicación calculada en cada lectura (`cf_abonos_aplicacion()`), tabla de estado, recálculo con triggers e historial
  `ABONO_REASIGNADO`, vistas y la RPC `cf_ia_promover_abono_dermofarm`; todo solo para su propietario, sin ningún
  lector (DECISIÓN DE PIO, 2026-12-23, M1 opción A). El tipo, de `datos_extraidos` (regla del 2026-11-08). Scripts de la ventana en
  `pruebas/auditoria_56` (preflight, `desplegar_56`, postcheck, `promover_abonos` 2.0.0). Ensayo en PG17:
  `test_integracion_pg17_56.py` (33) y `test_integracion_pg17_56_despliegue.py` (44). Ventana: cuando Pio la fije.
  Después, en commits aparte: lectura por `cf_lectura` (diseño B: función en `security invoker` con su RLS), F1 con
  la vista, aviso en `revisar_noche`, la web y la 55. Commit `dd45237`, subido por Pio el 23/12.
  **DECISIONES DE PIO del 23/12, tarde (detalle en REGLAS):** ventana única 56B + migración 57 (diseño B aprobado,
  `cf_abonos_avisos_lista` se borra); en la ventana solo se promueve el abono del 17/07; el del 17/11, cuando el
  extracto confirme el cargo del 23/12; el del 16/04, cuando estén guardadas las dos facturas de Dermofarm que faltan.
  Esas dos no están en las lecturas de la IA: la de febrero es anterior al corte (2026-04-01) y la de abril está en
  `ABRIL 26\1A DESENA`, subcarpeta excluida entera del recorrido (`SUBCARPETAS_EXCLUIDAS`, decisión de Pio del
  2026-11-23 por la factura de Alliance de 21-31/03). `--sha` solo elegía entre los PDF del recorrido, así que el
  23/12 tampoco las leía; desde la 0.13.0 (abajo) busca en todo FACTURES PIO.
- **Migración 57: PREPARADA el 2026-12-24 (diseño B); APLICADA el 2026-12-28 (arriba).** `cf_abonos_aplicacion()` en `security invoker`
  con el CIF ya normalizado (falla cerrada con `CIF_SIN_NORMALIZAR`), `cf_abonos_avisos` desde el historial y
  `cf_abonos_avisos_lista()` borrada; solo `cf_lectura` lee (la función y las tres vistas, con su RLS), nada para
  `cf_cashflow_web`. El ensayo en PG17 encontró que `cf_lectura` no vería los avisos: el recálculo de la 56B los
  guardaba sin `documento_id` y la RLS del historial va por el documento. **DECISIÓN DE PIO, 2026-12-24:** se corrige
  en la 56B (aún sin aplicar): el recálculo guarda el documento del abono (cambia su sha256). Scripts de la ventana en
  `pruebas/auditoria_57` (preflight, `desplegar_57`, postcheck). Ensayo en PG17: `test_integracion_pg17_57.py` (12) y
  `test_integracion_pg17_57_despliegue.py` (19), con la ventana entera 56B + 57 y el rollback exacto de la 57.
  **ORDEN DE PIO, 2026-12-24 (commit aparte, 2026-12-28):** `desplegar_57` exige que quien despliega sea `postgres`
  (`current_user`, lo primero tras conectar, antes de las precondiciones; si no, `QUIEN_DESPLIEGA_NO_ES_POSTGRES`,
  rollback y nada cambiado); el ensayo lo cambia por el rol que imita al postgres de Supabase.
  Ventana única 56B + 57: **lunes 2026-12-28 a las 17:00** (Pio), con la opción 2: tanda 3 de la 52 solo con
  2001498173, 56B y 57 y el abono del 17/07. El M0 del 28/12 (07:05, `C:\ControlFarmacias\evidencias_57\m0_2812`)
  sigue dando `SIN_DOCUMENTO` para 2001447268 y 2001460626.
- **Importación, excepción por sha (opción 3, DECISIÓN DE PIO, 2026-12-28; mismo commit que lo anterior):**
  `SHA_INCLUIDOS_FUERA_DE_ALCANCE` en `importar_facturas_drive.py`, una lista cerrada de PDF de PIO que la importación
  admite aunque estén antes del corte o en una subcarpeta excluida (detalle en REGLAS). Empieza con las dos facturas
  de Dermofarm que faltan, y en el Drive cada sha da exactamente un PDF. Tests en `tests/facturas/test_corte_abril_2026.py`.
  La primera noche tras el push las registra (`PENDIENTE`) y la noche las deja `PROVEEDOR_NO_SOPORTADO`. Después,
  tanda 4 con las dos y el abono del 16/04 (Pio).
- **Detalle de conciliación albarán por albarán (2026-12-28; aprobado por Pio el 24/12):**
  `pruebas/auditoria_conciliacion/detalle_conciliacion.py` 1.0.0, READ_ONLY (detalle en REGLAS, «Seguridad y
  operación»). Ensayo en PG17: `test_integracion_pg17_detalle_conciliacion.py` (15). Aún no se ha ejecutado contra
  producción.
- **Lector IA, orquestador 0.12.1 (orden de Pio, 2026-12-23):** la pasada de las 16:00 del 23/12 encontró el Excel
  abierto por Pio; su informe decía `REESCRITO`, pero Windows no dejó sustituirlo, quedó `revision_ia.xlsx.tmp` y la
  pasada se cayó antes de las sumas. Ahora el informe dice `NO_REESCRITO:EXCEL_ABIERTO`, no queda el `.tmp`, el
  Excel anterior sigue intacto y la pasada termina con su informe y sus sumas (también `--solo-excel`). Tests en
  `tests/facturas/lector_ia/test_orquestador_staging.py`. Los SÍ de Pio a los 3 abonos no llegaron a esa pasada
  (estaban en el Excel abierto, sin guardar); Pio lo guardó y cerró el 23/12 por la tarde.
- **Lector IA, orquestador 0.13.0 (DECISIONES DE PIO, 2026-12-23), en sombra:** `--sha` busca en todo
  `FACTURES PIO`, sin el corte y sin las subcarpetas excluidas, pero nunca un PDF de RITA. Si un prefijo no da
  exactamente un PDF, no se lee nada. El recorrido normal sigue desde el 2026-04-01, ya sin `SUBCARPETAS_EXCLUIDAS`:
  la IA lee `ABRIL 26\1A DESENA`, pero la importación de la noche la sigue excluyendo. Lo que reconoce un lector con
  autoridad (Alliance, Cofares y Fedefarma) sigue apartado (`CON_LECTOR`). El PDF retirado se mira contra todos los
  PDF de PIO de FACTURES PIO, así que una lectura hecha con `--sha` fuera del recorrido no se retira en la pasada
  siguiente. Los prefijos de las dos facturas de Dermofarm que faltan, `6c284361bddf` (FEBRER 26) y `35c0703bcaa1`
  (ABRIL 26), dan un solo PDF cada uno (comprobado en local el 24/12). Las lanza Pio, en la franja de 08:00 a
  19:30: `.venv\Scripts\python.exe -B -m src.facturas.lector_ia.orquestador_staging --sha 6c284361bddf,35c0703bcaa1`.
  Tests en `tests/facturas/lector_ia/test_orquestador_staging.py`.
- **Noche 23→24 (revisada el 24/12 con `revisar_noche.py` 1.2.0):** `ATENCIÓN: NOCHE_FIN_LIMITE; APARTADAS_NUEVAS:3`.
  Modo REAL, commit `82aa14b`. 5 documentos reclamados (el límite de la noche; no queda ninguno en la cola), 6
  facturas creadas, 4 conciliadas, 2 no soportados y 0 defectos. Las 6 facturas tienen el CIF normalizado (0 sin CIF y 0
  sin normalizar: trigger de la 54). Apartadas: `VN2605-0005112` (5,31) y `VN2605-0008346` (13,49), las de siempre, y
  la nueva `5450055051` de Cofares (diferencia 5,0481). Cashflow OK (5321). La tarea del lector IA quedó con código 1
  (la pasada de las 16:00 del 23/12 con el Excel abierto, que corrige la 0.12.1). F1 del 24/12: extracto `SIN_CAMBIOS`,
  saldo 12.421,62 € a 21/12; `ATENCIÓN` por 4 vencidos sin cargo (3 de Fedefarma y `2001475903` de Dermofarm, con su
  abono del 17/07 pendiente de la 56B) y 3 cargos de HEFAME sin vencimiento.
- **Noche 22→23 PARADA por la puerta git** (cdb3b03, commit de código, aún sin subir a las 22:15; las tareas de Alliance
  y de Cashflow, código 3). Sin documentos reclamados ni facturas; quedan para la noche 23→24 3 documentos
  `PENDIENTE` de DESEMBRE 26/3A y 2 facturas conciliables. Pio subió cdb3b03 el 23/12 por la mañana (hacia las 11:00). F1 del 23/12:
  extracto UNIDO, saldo 12.421,62 € a 21/12, 10 huellas cambiadas (ninguna de proveedor); `ATENCIÓN` por 4 vencidos sin
  cargo y 3 cargos de HEFAME sin vencimiento. Pasada IA de las 10:30 con la 0.12.0: 20 relecturas (14 `AUTO_OK`, 6
  `REVISION`; 13 `CONSENSO`, 7 `DISCREPANCIA`) y el Excel reescrito con las columnas nuevas.
- **Abonos de Dermofarm: la migración 56 de `8272a62` está EN REDISEÑO, NO DESPLEGAR (DECISIÓN DE PIO, 2026-12-22,
  noche).** Ventana del 23/12 aplazada. Esa 56 fijaba el vencimiento al promover (`DERIVADO:SIGUIENTE_FACTURA`) y
  comprobaba el «VTO» del nombre; sus scripts (`pruebas/auditoria_56`) y su ensayo en PG17 siguen en el repo, pero no
  se ejecutan contra producción. La sustituye la **56B**, con diseño sin código y decisiones D56B-1 a D56B-7 de Pio
  en `C:\ControlFarmacias\estrategia_facturas\ia_promocion\diseno_56b\DISENO_56B_APLICACION_ABONOS_DERMOFARM.md`:
  abono sin vencimiento propio y aplicación calculada en cada lectura, fijada con el banco (55). Va antes que la 55.
  El código de la 56B con su ensayo en PG17 está hecho (23/12, arriba); la web se coordina después. Ver REGLAS,
  migración 56.
- **Lectura de los tres abonos con `--sha` (Pio, 22/12 a mediodía):** los tres `LEIDO` por la IA, tipo ABONO, total
  positivo impreso, sin vencimiento ni condiciones de pago, `REVISION` solo por `VENCIMIENTOS:AUSENTES`. Lectura doble:
  `CONSENSO` en `1cae18e21037` y `1337762f4e6c` (`dermofarm-historico-local` 1.0.0); `DISCREPANCIA` en
  `267de6677b56` porque el lector local falla (`LECTOR_LOCAL:StopIteration`). Su «VTO»: uno con mes («VTO MAYO 26») y
  dos con día.
- Gas de casa: gasto de PIO hasta septiembre de 2026 (Pio). Su documento del hueco es de junio de 2026.

### Noche 18→19 (READ_ONLY, 2026-12-19)

- Primera revisión con `pruebas/auditoria_noche/revisar_noche.py` (`e4264ba`): `ATENCIÓN: DEFECTOS:1;
  APARTADAS_NUEVAS:1`. La noche, `NOCHE_OK` en modo `REAL` desde `bc6eb33`: 3 documentos reclamados, 0 facturas
  creadas, 0 conciliadas, 2 no soportados (Neovital, `JUNY 26/1A` y `SETEMBRE 26/1A`) y 1 defecto.
- El defecto es un documento nuevo de `DESEMBRE 26/2A DESENA` en `REVISION` (`DEFECTO_DOCUMENTO`,
  `DocumentoNoAptoManual`), probablemente el abono de Pierre Fabre del 18/12, sin lector local. Pio lo deja en
  `REVISION` para el punto 5 de las prioridades.
- 0 facturas en `ERROR`; PIO 145 `CONCILIADA`, 18 `NO_REQUIERE_CONCILIACION` y 6 `PENDIENTE_CONCILIAR`; cashflow de
  las 23:45 OK (5.305 importes); albaranes sin cambios; las 5 tareas en reposo con resultado 0; flags `t|t|f|{PIO}`.

### Extractos del banco: F0 de PIO y RITA (READ_ONLY, 2026-12-19)

- Ficheros de `C:\GoogleDrive\BANCO\` (CaixaBankNow, `.xls`), sin copiar ni modificar nada. Informe y resultado en
  `C:\ControlFarmacias\estrategia_facturas\banco_extracto_1112\` (`INFORME_F0_PIO_RITA_1912.md`).
- Cada fichero se distingue por la cuenta de la cabecera (0048 = PIO, 7723 = RITA); el nombre solo comprueba.
- CaixaBankNow exporta en el idioma de la sesión: el de PIO en castellano y el de RITA en catalán, con las mismas
  columnas y en el mismo orden. F1 acepta los dos juegos de nombres y nada más.
- PIO: 2.100 movimientos del 30/12/2025 al 18/12/2026, saldo encadenado sin saltos. RITA: 1.720 movimientos en el
  mismo periodo, sin saltos.
- Préstamos de Alliance (CREDIT ALLIANCE): el banco carga 4.120,24 € al mes a PIO (Excel 4.120,25) y 4.476,18 € a
  RITA (Excel 4.476,19), el de RITA desde diciembre de 2025 (ver REGLAS, Cashflow).
- Los tres pagos de PIO por cuenta de RITA (Cofares 1.176,31 y Fenie 284,06 y 204,57) están en el extracto de PIO.
- **DECISIÓN DE PIO (2026-12-19):** los traspasos PIO↔RITA no se analizan más; el extracto de RITA queda solo como
  dato. Solo se marca como traspaso el de 3.480,02 € del 05/03; los dos posibles (2.000 € el 05/10 y 3.100 € el
  22-23/06) no se marcan.

### Plan de la 52 y del banco F1; banco F1 en sombra (2026-12-19)

- **Plan aprobado por Pio** (`C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\PLAN_52_BANCO_F1.md`,
  §5): la 52 con una RPC nueva que construye la factura desde la lectura guardada, estado nuevo
  `PENDIENTE_REGLA_CONCILIACION` (fuera de la noche), todas las facturas confirmadas (también abonos y vencimientos
  pasados, con el origen de cada vencimiento); la primera tanda la decide Pio con la medición M0 (propuesta de
  Dermofarm); antes del código, pregunta a la web. **Se empieza por F1** (F1-8).
- **F1 en sombra, `src/banco` 1.0.0** (reglas en REGLAS_CRITICAS, «Banco F1 en sombra»): extracto, registro local,
  lista cerrada, emparejamiento e informe, con 35 tests sobre extractos ficticios en castellano y en catalán. Sin
  conexión a la base: los vencimientos llegan en un JSON.
- **Prueba local con el extracto real de PIO** (2.100 movimientos, 30/12/2025 a 18/12/2026) y los vencimientos de
  Alliance y Cofares de la lectura READ_ONLY del 2026-12-11: `BANCO OK`; 88 de 93 vencimientos `PAGADO_BANCO`
  (fecha del banco a 0-3 días), 5 `PENDIENTE` (vencen del 11 al 14/12), 0 ambiguos; saldo real 14.259,66 € a
  18/12. Una segunda ejecución con el mismo fichero da `SIN_CAMBIOS`.
- **F1 1.1.0 (segundo commit, orden de Pio del 2026-12-19):**
  - registro e informe solo fuera de cualquier repositorio git (`SALIDA_DENTRO_DEL_REPOSITORIO`, código 2);
  - lectura READ_ONLY de los vencimientos de PIO con `cf_lectura` (`src/banco/vencimientos_bd.py`, `f1 --base`),
    ensayada en PostgreSQL 17 con el rol de la 29: solo PIO también por la RLS, transacción de solo lectura, el rol
    no puede escribir (42501) y con otro rol falla cerrada;
  - los vencimientos de un cargo con varias sumas posibles quedan `AMBIGUO`;
  - conexión cifrada con DPAPI: `pruebas/banco/crear_conexion_banco.ps1` (la lanza Pio con la contraseña de siempre
    de `cf_lectura`) y `ejecutar_banco_f1.ps1` para la tarea de las 07:00.
  - Tests: 66 en `tests/banco` y 4 en `test_integracion_pg17_banco.py`.
- **Pendiente de Pio:** crear el fichero cifrado con `crear_conexion_banco.ps1` (tras el push) y la tarea de las
  07:00 con `ejecutar_banco_f1.ps1`; la primera ejecución real con `--base` dirá cuántos vencimientos de PIO lee.

### Migración 54 aplicada: CIF normalizado al grabar (2026-12-18 y 2026-12-19)

- **54-D (2026-12-19, CONFIRMACIÓN EXPLÍCITA DE PIO; web con H7-LAB-1c, `56a91c4`):**
  - Flags apagados por Pio y la web avisada. Preflight `PRECONDICIONES_OK` (11:13 UTC): 169 facturas, todas con
    CIF, 0 con `ES` y 0 que cambiarían; las dos tablas de la web vacías.
  - Pio ejecutó `desplegar_54.py` una sola vez (`bc6eb33`, sha LF `df894a28…1a590`): `APLICADA` de 11:18:46 a
    11:18:58 UTC, con su postcheck.
  - Flags encendidos por Pio. `flags_54_readonly.py`: `FLAGS_OK` `t|t|f|{PIO}`, 3 funciones, trigger activo y 2 CHECK
    nuevos sin los antiguos. Postcheck READ_ONLY tras los flags `POSTCHECK_OK` (11:26 UTC), con los mismos conteos
    que el preflight: no ha cambiado ningún dato.
  - Evidencias en `C:\ControlFarmacias\evidencias_54` (`VENTANA_54.md` y `SHA256SUMS`).
  - Los ensayos de despliegue, rollback, precondiciones y postcondiciones de la 54 pasan a `SUITE_HISTORICA`.
    `desplegar_54` no se repite.
- **Siguiente:** la revisión de la noche 19→20 confirma que la noche graba con el trigger de la 54 (sin
  `CIF_SIN_NORMALIZAR`).

Preparación (2026-12-18):

- La web subió H7-LAB-1c (`56a91c4`): normaliza el CIF en pantalla y rechaza lo que no cumple el patrón.
- `sql/migrations/54_cf_normalizar_cif.sql` y su rollback (preparados el 2026-12-18; aplicada el 2026-12-19):
  - funciones `cf_nif_espanol_valido` y `cf_normalizar_cif`, con la regla de la web;
  - trigger `facturas_normalizar_proveedor_cif`;
  - CHECK del patrón de la 51 en `proveedores_forma_pago.cif` y `cf_cashflow_conceptos.proveedor_cif`.
- No cambia datos. Falla cerrada si alguna factura cambiaría o alguna fila de la web no cumple.
- `pruebas/auditoria_54`: `desplegar_54.py`, `preflight_readonly.py`, `postcheck_readonly.py` y `sql_54.py`, el SQL
  común con los ejemplos de la web.
- Ensayo en PG17 (`test_integracion_pg17_54.py`):
  - la función, la expresión del preflight y la regla de la web dan lo mismo en los ejemplos de la web y en 3000
    cadenas al azar;
  - trigger, CHECK y fallo cerrado;
  - rollback exacto al esquema 51;
  - despliegue completo con postcheck, segundo intento `REVERTIDA` y rechazos.
- Preflight READ_ONLY de ensayo en producción (2026-12-18, 17:31 UTC): `OK_SALVO_FLAGS` sin fallos.
  - 169 facturas, todas con CIF; 0 que cambiarían y 0 con `ES`.
  - `proveedores_forma_pago` y `cf_cashflow_conceptos` vacías.
  - Evidencia en `C:\ControlFarmacias\evidencias_54\preflight_54_ensayo.json`.
- La ventana se adelantó al sábado 2026-12-19 por la mañana (54-D, arriba).

### Migración 53 aplicada: CIF de las facturas anteriores a la 42 (2026-12-17 y 2026-12-18)

- **53-D (2026-12-18, CONFIRMACIÓN EXPLÍCITA DE PIO):**
  - Noche 17→18 `NOCHE_OK`, sin documentos ni conciliaciones nuevas.
  - Pasada IA de las 10:30 terminada. Flags apagados y preflight `PRECONDICIONES_OK` (09:30 UTC).
  - Pio ejecutó `desplegar_53` (`e2bba36`). La primera ejecución la aplicó; el JSON de esa ejecución no se
    conserva, porque las dos repeticiones (`REVERTIDA`, precondiciones 1 y 7) escribieron en la misma ruta.
  - Postcheck `POSTCHECK_OK` (09:44 UTC): 95 eventos `PROVEEDOR_CIF_MIGRACION_53`, 0 facturas de PIO sin CIF, y
    los datos y el esquema iguales que en el preflight.
  - Flags encendidos por Pio y `FLAGS_OK` `t|t|f|{PIO}`.
  - Evidencias en `C:\ControlFarmacias\evidencias_53`, con `NOTA_DESPLIEGUE_53.md` y `SHA256SUMS.txt`.
  - Los ensayos de despliegue y rollback de la 53 pasan a `SUITE_HISTORICA`. `desplegar_53` no se repite.
- **CIF con `ES` (lectura del 2026-12-18):** ninguna factura los tiene; `proveedores_forma_pago` y
  `cf_cashflow_conceptos` están vacías. Migración 54 aprobada (ver REGLAS); orden: 51 → H7-LAB-1c → 54.

- **Por qué (2026-12-17):** la ventana de la 51 no se hizo. 25 vencimientos futuros de Alliance (≈ 77.800 €) son
  de facturas sin `proveedor_cif`, porque la persistencia no lo copiaba antes de la 42 y la 42 no rellenó las ya
  guardadas. Hay 95 facturas de PIO sin CIF, todas creadas antes del 2026-11-28: Alliance 88, Alliance/Cencora 3,
  Interhogar, HEFAME, Logista y Cofares, una cada una.
- **Migración 53 (DECISIÓN DE PIO, 2026-12-17; preparada en `e2bba36` y APLICADA el 2026-12-18, arriba; ver REGLAS,
  «la RPC de la 42»):** 94 `LITERAL`
  desde el NIF de su lectura y la 5460017198 de Cofares `DERIVADO` (A80904576). Lista cerrada generada desde la
  medición READ_ONLY (`C:\ControlFarmacias\evidencias_53\medicion_53.csv`) por
  `pruebas/auditoria_53/generar_migracion_53.py`. Ficheros: `sql/migrations/53_cf_proveedor_cif_facturas_antiguas.sql`
  y su rollback, `pruebas/auditoria_53/` (despliegue, preflight y postcheck READ_ONLY) y
  `tests/facturas/runtime_supabase/test_integracion_pg17_53.py` sobre la plantilla `50`. Los 5 CIF que graba cumplen
  el CHECK `cf_cashflow_cif_fila_cif` de la 51 y tienen fila de PIO en su carga.
- **Orden (Pio):** primero la ventana de la 53 y después la 51, con un preflight nuevo, cuando la web suba
  H7-LAB-1b. La 52 sigue reservada para la persistencia de las confirmaciones de la IA.
- **Cashflow:** la importación de las 23:45 del 2026-12-17 sale `OK` con el Excel recalculado por Pio
  (`CASHFLOW (1) (1) (1).xlsm`, 5299 importes, 539 saldos, `POSTCHECK_OK`). Es la primera buena desde la del 15/12.

### Migración 50 aplicada y noche 14→15 (2026-12-15)

- **50-D (2026-12-15, CONFIRMACIÓN EXPLÍCITA DE PIO):** con los flags apagados, `PREFLIGHT_50_OK` (16:17:01 UTC;
  el rol aún no existía), `desplegar_50` `APLICADA` una sola vez desde `0b0577c` (16:19:54–16:20:03 UTC, sha LF
  `2c3fac8b…1307`) y `POSTCHECK_50_OK` (16:20:52 UTC; datos y funciones anteriores idénticos al preflight). Después
  Pio fijó la contraseña de `cf_lector_ia` (`CONTRASENA_FIJADA`; solo salió del PC el verificador SCRAM) y lanzó la
  carga inicial por el pooler (`OK`), con los scripts de `pruebas/auditoria_50/` del commit `40d5eda` (revisados,
  con ensayo PG17). Con los flags encendidos por Pio, `FLAGS_OK` `t|t|f|{PIO}` con la 50 presente (16:49:54 UTC):
  129 lecturas (80 `AUTO_OK`, 49 `REVISION`; las de 2 PDF retirados, fuera) y 48 confirmaciones SÍ `CARGA_INICIAL`,
  idénticas a lo calculado en local (las 31 marcas de la mañana más 17 de las pasadas de las 10:30 y las 16:00).
  Evidencias en `C:\ControlFarmacias\evidencias_50\` (`VENTANA_50.md`). `desplegar_50` no se vuelve a ejecutar. Sus
  7 ensayos de despliegue y rollback de `test_integracion_pg17_50.py` pasan a `SUITE_HISTORICA`; las pruebas del rol,
  las funciones y el escritor siguen en la suite principal.
- **Conexión de las pasadas con DPAPI (2026-12-16, decisión de Pio; ver REGLAS, migración 50):**
  `ejecutar_lector_ia.ps1` (lo lanza el .bat de la tarea), `pruebas/auditoria_50/crear_conexion_lector_ia.ps1` y
  escritor 1.1.0 con `--probar`, con sus tests (`tests/facturas/lector_ia/test_conexion_dpapi_lector_ia.py`). Hasta
  que Pio cree el fichero cifrado, las pasadas siguen en `NO_CONFIGURADO`. Pendiente: los manifiestos de los bancos de
  PDF, en commit propio.
- **Noche 15→16:** `NOCHE_OK`, sin documentos ni facturas nuevas de Alliance, Cofares ni Fedefarma (1 PDF de otro
  proveedor, no soportado). 08014787 y VN2605-0007823 anotadas como `R18_PENDIENTE`; 0005112 y 0008346 siguen
  apartadas (`DIFERENCIA`). Cashflow de las 23:45 OK con el Excel corregido por Pio («CASHFLOW (1).xlsm», 5294 filas):
  HEFAME 01/09 = 313,29 e INTERHAPOTEK 01/09 = 66,79. La sincronización registró exactamente las 2 revisiones R18
  esperadas (4370: 294771, proveedor 0002 → 0001; 4371: 301172, 0143 → 0002); propuesta en
  `C:\ControlFarmacias\evidencias_r18_1612\`.
- **Noche 14→15:** `NOCHE_OK`. Alliance 08014786/88/89/90 conciliadas; 08014787 apartada (DIFERENCIA 8,45 por el
  albarán 08E17941 con proveedor 0143). Fedefarma VN2605-0009173 conciliada; 0005112, 0007823 y 0008346 siguen
  apartadas. Cofares, sin novedades. Hashes de PDF: 296 de 296 únicos.
- **R18 pendientes (Pio corrigió en Farmatic el 2026-12-15):** 08E17941 de 0143 a 0002 (Alliance 08014787) y
  2620-2980194 de SAFA a Fedefarma (VN2605-0007823). La sincronización de la noche registra los cambios de identidad
  como revisiones R18 pendientes; no se aplican solas. El 2026-12-16: comprobación de solo lectura, propuesta R18,
  aprobación de Pio y aplicación con flags apagados.

### Diseño B y migración 49 aplicada (2026-12-14)

- **Decisiones de Pio (2026-12-14):** aprobadas las 8 recomendaciones del diseño B (de lectura IA confirmada a
  factura guardada); diseño reescrito en `C:\ControlFarmacias\estrategia_facturas\ia_promocion\DISENO_PROMOCION_IA.md`
  y reglas en REGLAS_CRITICAS (lector genérico con IA).
- **Paso 1, migración 49:** `sql/migrations/49_cf_lecturas_ia.sql` y su rollback,
  `pruebas/auditoria_49/desplegar_49.py`, plantillas `49` y `49_rollback` en `pg17_local.py` y
  `tests/facturas/runtime_supabase/test_integracion_pg17_49.py` (33 en verde), en `5ea28cb`.
- **49-D (2026-12-14, CONFIRMACIÓN EXPLÍCITA DE PIO):** con los flags apagados, `PREFLIGHT_49_OK` (13:56:16 UTC),
  `desplegar_49` `APLICADA` una sola vez desde `5ea28cb` (13:57:45–13:57:54 UTC, sha LF `a9b4ccb3…10e0`),
  `POSTCHECK_49_OK` (13:58:31 UTC; tablas vacías, RLS sin políticas, solo el propietario con privilegios) y, con los
  flags encendidos por Pio, `FLAGS_OK` `t|t|f|{PIO}` con la 49 presente (13:59:56 UTC). Evidencias en
  `C:\ControlFarmacias\evidencias_49\` (`VENTANA_49.md`, `SHA256SUMS.txt`). `desplegar_49` no se vuelve a ejecutar.
  Sus 8 ensayos de despliegue y rollback de `test_integracion_pg17_49.py` pasan a `SUITE_HISTORICA`; las pruebas de
  comportamiento de las tablas siguen en la suite principal. Las tablas siguen vacías: quién escribe es el paso 2.
- **Pasada IA de las 16:00 (0.8.0 y 2.6.0):** Urgo y Beiersdorf leídos, los dos `AUTO_OK`; 5 confirmaciones nuevas.
  Hygie31 llega a K = 12 (12 SÍ, 9 meses); decisión de Pio: sin lector propio por ahora, candidata a la primera
  tanda de guardado. Arkopharma A2007731: SÍ de Pio (lectura correcta, error del laboratorio en la fecha; no es un
  `AUTO_OK` falso).
- **Paso 2, migración 50 (decisiones de Pio, 2026-12-14, tarde; APLICADA el 2026-12-15, ver 50-D):** la 50 es el rol
  `cf_lector_ia` con dos funciones de registro (solo inserción en las tablas de la 49) y la persistencia de facturas
  confirmadas pasa a la 52 (la 51 es de la web). `sql/migrations/50_cf_lector_ia_escritura.sql` y su rollback,
  `pruebas/auditoria_50/desplegar_50.py`, plantillas `50` y `50_rollback` en `pg17_local.py` y
  `tests/facturas/runtime_supabase/test_integracion_pg17_50.py` (24 en verde, con el escritor de punta a punta).
  Escritor `src/facturas/lector_ia/escritor_supabase.py` 1.0.0 y orquestador 0.9.0: sin la variable de Pio no
  conecta. Ventana, con Pio: push, flags apagados, preflight, `desplegar_50` una vez, postcheck, contraseña del rol y
  variable, carga inicial de las 31 marcas vigentes (todas SÍ), flags encendidos y comprobación.
- **Decisión 5, aceptada por la web (2026-12-14):** tabla `cf_cashflow_cif_fila` en la migración 51 de la web (la 50
  sigue siendo de Programa); laboratorios con `GANA_MAYOR`; abonos de laboratorio fuera de la previsión hasta la
  Norma 43; CIF sin fila, aparte. Sigue el bloqueo: ninguna factura de laboratorio se guarda hasta que exista la tabla
  y su CIF tenga fila. Lista CIF → fila revisada por Pio (31 CIF; Dermofarm pendiente del reparto por marca) en
  `C:\ControlFarmacias\estrategia_facturas\ia_promocion\MENSAJE_WEB_CARGA_CIF_FILA_1412.md`.
- **Contadores del lector IA (pasada del 14/12 10:30, sin PDF nuevos):** N = 5 alcanzado por Dermofarm (11), Hygie31
  (9) y Pierre Fabre (6); K = 12 por nadie; 71 `AUTO_OK` sin confirmar. Arkopharma A2007731 sale `AUTO_OK` con fecha
  27/07/2020: el PDF dice esa fecha (abono antiguo) y los validadores no comprueban el rango de fechas (propuesta a
  Pio).

### Migración 48 aplicada y tandas 1 y 2 de Fedefarma (2026-12-12 y 2026-12-13)

- **48-D (2026-12-12, CONFIRMACIÓN EXPLÍCITA DE PIO):** con los flags apagados, `PREFLIGHT_48_OK` (12:16:59 UTC),
  `desplegar_48` `APLICADA` una sola vez desde `4047528` (12:18:25–12:18:36 UTC, sha LF `eaa27791…e633`) y
  `POSTCHECK_48_OK` (12:19:01 UTC; el check de `estado_conciliacion_cf` admite `NO_REQUIERE_CONCILIACION`).
  Evidencias en `C:\ControlFarmacias\evidencias_48\` (`VENTANA_48.md`, `SHA256SUMS.txt`). `desplegar_48` no se vuelve
  a ejecutar. Sus 8 ensayos de despliegue y rollback de `test_integracion_pg17_48.py` (rollback al esquema 47 y
  cerrado con facturas de servicio, ensayo completo, SQL distinto del commit, precondiciones de solo lectura,
  `prosrc` vigente de la 47, precondición que exige la 47 y postcondiciones) pasan a `SUITE_HISTORICA`
  (`tests/facturas/runtime_supabase/conftest.py`) el 2026-12-14, en un commit de código.
- **Tanda 1 (2026-12-12, los 13 documentos sin factura de servicio; `evidencias_48\tanda1`):** 2BJ 13/13
  `NORMALIZADA`; la 04 (segundo PDF de VN2605-0006193, la factura ya existía) correcta por decisión de Pio. 2BP: 4
  `CONCILIADA` (VN2605-0002771, -0003041, -0003545 y -0004858). La noche 12→13 (flags encendidos por Pio, excepción
  suya a las 20:00) concilió las 5 siguientes (VN2605-0006193, -0007013, -0007286, -0007542 y -0008656) y apartó sin
  forzar las 3 con `DIFERENCIA` (VN2605-0005112, -0007823 y -0008346; 3 de 20 apartadas). `NOCHE_OK`
  (`C:\ControlFarmacias\evidencias_noche_1213\`).
- **Tanda 2 (2026-12-13, los 16 documentos con factura de servicio; flags apagados y reprocesado de Pio;
  `evidencias_48\tanda2`):** 2BJ 16/16 correctas por la regla ampliada de Pio (no crea las ya existentes, guarda
  exactamente las nuevas que predice el plan y postcheck OK): 23 facturas nuevas, 0 duplicadas, 18 de servicio en
  `NO_REQUIERE_CONCILIACION`. 2BP: VN2605-0003301 y -0004082 `CONCILIADA`; parada antes de VN2605-0005112
  (`DIFERENCIA`). Flags encendidos de nuevo por Pio y comprobados `t | t | f | {PIO}`.
- **Fedefarma tras las dos tandas:** los 29 PDF de la cola dan 36 facturas; 11 `CONCILIADA`, 18 de servicio sin
  conciliación, 3 con `DIFERENCIA` apartadas (para Pio), VN2605-0003544-NVE `NO_APTA`, y VN2605-0005656, -0008095 y
  -0008902 para la noche 13→14. Los 3 PDF que fallan cerrado (sin lector o `DOCUMENTO_INCOMPLETO`) no tienen
  vencimientos desde el 12/12.
- **Noche 13→14 (READ_ONLY, `C:\ControlFarmacias\evidencias_noche_1314\`):** `NOCHE_OK` con `ae8fbc4`, 0 defectos,
  0 documentos, 0 facturas creadas. Concilió (AUTOMATICO) VN2605-0005656 (0,00), -0008095 (−0,02) y -0008902 (0,01)
  y volvió a apartar las 3 con `DIFERENCIA` (5,31, 9,05 y 13,49; 3 de 20). De las 36 de las tandas, 14
  `CONCILIADA`; Fedefarma en total (con las 5 del 10/12): 19 `CONCILIADA`, 18 de servicio y 4 pendientes (las 3
  `DIFERENCIA` y la NVE `NO_APTA`). PIO: 138 `CONCILIADA`, 18
  `NO_REQUIERE_CONCILIACION` y 7 `PENDIENTE_CONCILIAR`. Alliance y Cofares sin facturas nuevas; albaranes sin
  novedades desde la sincronización del 11/12. Cashflow de las 23:45 sin importación nueva: el Excel es el mismo
  (hash `aea43a07`, vigente la del 11/12 con 5274 filas). Flags `t | t | f | {PIO}`, las 5 tareas con resultado 0.

### Noche 11→12/12 y migración 48 preparada (2026-12-12)

- **Noche 11→12 (READ_ONLY, `C:\ControlFarmacias\evidencias_noche_1112\`):** `NOCHE_OK` con `f9e5026`, sin errores
  ni noches en curso, flags `t | t | f | {PIO}`, las 5 tareas en Ready con resultado 0. Primera noche con autoridad
  nocturna de Fedefarma sin trabajo: 0 documentos (ningún PDF nuevo), 0 conciliadas, 0 apartadas (0 de 20) y cola
  vacía. Alliance y Cofares sin facturas nuevas; PIO 124 `CONCILIADA` y 3 `PENDIENTE_CONCILIAR` (08005254, 08006123 y
  0563834757, `NO_APTA`). Los 29 documentos de Fedefarma siguen en `REVISION` hasta su reprocesado.
- **Cashflow de las 23:45:** `OK`, 5.274 filas, vigente, con el Excel corregido por Pio. Las tres celdas de Alliance
  pedidas cuadran al céntimo con la base: DK41 (01–10/01/27) 35.022,98; DN41 (01–10/02/27) 40.529,37; DO41
  (11–20/02/27) 457,86.
- **Regla FACTURA DE SERVICIO conectada y migración 48 entonces PREPARADA SIN DESPLEGAR** (aplicada el 2026-12-12,
  sección de arriba; ver REGLAS_CRITICAS):
  `servicio_pio` 1.1.0 (tipo, naturaleza, incidencias, cuadre fiscal y vencimientos; `marca()`), migración 48 y su
  rollback generados por `pruebas/auditoria_48/generar_migracion_48.py`, `desplegar_48.py` y PG17
  (`test_integracion_pg17_48.py`, con el worker manual real sobre un PDF de Fedefarma del espejo y el ensayo del
  despliegue). Sobre todos los PDF de Fedefarma del Drive, la 1.1.0 da las mismas `SERVICIO` que la 1.0.0 (45 contando
  repeticiones entre PDF), S5 a `REVISION` y la mercancía y la mixta a conciliación; ninguna cae por el cuadre ni por
  los vencimientos. Sin la 48 en la BD el comportamiento es el de ayer (F2 (a) de noche, ninguna marca). Siguiente:
  push de Pio, ventana con el patrón de la 46/47 y tandas (primero los 13 documentos sin servicio, después los 16 con
  servicio). Aviso a la web del estado nuevo antes de la ventana.

### Fedefarma: autoridad nocturna (2026-12-11)

- **Decisiones de Pio (2026-12-11):** N1 la noche lee y concilia Fedefarma; F2 (a) los documentos con alguna factura
  de servicio no se persisten de noche (`FACTURA_SERVICIO_SIN_REGLA`, a `REVISION`) hasta la regla de factura de
  servicio; F3 tope de apartadas 20; N2 `NO_ALLIANCE` sin cambios; N5 tandas de reprocesado de Pio (mañana antes de
  las 20:00: primero las que concilian, después las de albarán ausente; las de servicio, con la regla).
- **Código:** `fedefarma-local` 1.3.2 en `AUTORIDAD_COMPOSITOR_AUTOMATICO` con el filtro de servicio
  (`compositor_automatico.tiene_factura_de_servicio`), Fedefarma en `PROVEEDORES_CONCILIACION_NOCTURNA`, motivo en
  la lista de defectos del documento y maestro de emisores 1.9.0 (F08173395 `CERTIFICADO`). Sin migración.
- **Preflight READ_ONLY del 2026-12-11** (`C:\ControlFarmacias\estrategia_facturas\fedefarma_nocturna_ventana_1112\`):
  flags `t | t | f | {PIO}`, sin locks ni claims, función de la 46 presente, 0 reprocesados solicitados y **cola de
  conciliación `APTA` vacía**: las 3 `PENDIENTE_CONCILIAR` (08005254, 08006123, 0563834757) son `NO_APTA` y no
  llegan a la cola ni al tope. Simulación repetida, igual que la de las 12:20. Con F2 (a), de los 29 documentos de la
  cola se persistirían 13: 8 facturas concilian, 4 se apartan (albarán ausente en Farmatic; 4 de 20) y 1 mixta queda
  `NO_APTA`; los otros 16 documentos llevan alguna factura de servicio (17 de servicio, el abono CF y 5 que
  conciliarían: VN2605-0003301, -0004082, -0005656, -0008095, -0008902) y esperan a la regla.
- **Corrección de la propuesta de las 12:20:** las facturas de servicio no se apartan cada noche (son `NO_APTA` y el
  selector solo toma `APTA`); se quedarían `PENDIENTE_CONCILIAR` sin que nadie las mire.
- **Regla FACTURA DE SERVICIO (decisiones de Pio, 2026-12-11), sin conectar:** `certificacion/servicio_pio.py` 1.0.0
  con S1–S4 de Fedefarma aprobados y S5 a `REVISION`. Sobre el banco de Fedefarma (37 facturas sin albaranes o con
  servicio): 35 `SERVICIO`, la de S5 (CF25-016015) `REVISION` y la mixta VN2605-0003544-NVE a conciliación.
  El 2026-12-12, 1.1.0 conectada con la 48 detectada y migración 48 preparada (sección de arriba).

### Fedefarma: autoridad SOLO en la ruta manual (2026-12-10)

- **Decisiones de Pio (2026-12-10):** D-F1, Fedefarma = id 1 de Farmatic declarado en el código como Cofares; D-F2,
  importe del albarán = Σ base × (1 + IVA + RE) guardado como `DERIVADO:IVA_RE`, también en los movimientos, y si no
  casa con el PUC no concilia; autoridad de `fedefarma-local` 1.3.2 solo en la ruta manual con contrato
  `BLOQUEANTE` (D-A); primera tanda de 5 aprobada (VN2605-0003814, -0004330, -0004590, -0005381, -0006736; fuera la
  VN2605-0006519, de otra titular). Detalle en REGLAS («Identidad de Fedefarma», «Autoridad de Fedefarma»).
- **Código (`da9aa33`, en origin por Pio el 2026-12-10):** `fedefarma-local` 1.3.2 sustituye a la 1.3.1 en el registro; Fedefarma en
  `AUTORIDAD_COMPOSITOR_MANUAL` y en los puentes certificado y genérico; `LECTORES_CONTRATO_BLOQUEANTE` con
  `fedefarma-local`; alias e id 1 en la conciliación; `derivado_iva_re` en el normalizador (`generico-local-3`);
  literalidad 0.8.0 con `DERIVADO:IVA_RE`; maestro de emisores 1.8.0 (F08173395 en 1.3.2, `SOMBRA`). La noche sigue
  sin Fedefarma.
- **Banco de Fedefarma del espejo:** contrato 91/91, literalidad 91/91 y 540 valores `DERIVADO:IVA_RE` verificados;
  la única factura que no deriva es VN2605-0003544-NVE (`BASE_DEL_TRAMO:IVA_10`, falla cerrado y no concilia).
- **Simulación READ_ONLY con los albaranes del 2026-12-10**
  (`C:\ControlFarmacias\estrategia_facturas\fedefarma_tanda_1012\`, con SHA256SUMS): antes, 0 candidatos por nombre y
  los importes netos sin casar con el PUC (113/113 líneas casan con IVA + RE, dentro de 0,01); con D-F1 y D-F2, 18 de
  las 81 facturas distintas conciliarían, entre ellas las 5 de la tanda (MIXTA, `PROVEEDOR_NO_SOPORTADO`, aptas en la
  emulación de `cf_evaluar_elegibilidad_conciliacion`). Los albaranes de PIO en Supabase empiezan el 2026-03-16: las
  facturas anteriores no pueden conciliar.
- **Ventana del 2026-12-10, antes de las 20:00 (OK de Pio a todas las tandas mientras dieran `TANDA_OK`;
  evidencias en `fedefarma_tanda_1012\ventana\`, con SHA256SUMS de 41 ficheros):**
  - Antes: push de `da9aa33` por Pio (origin = HEAD); flags apagados (`f | f | f | {PIO}`) y los 5 documentos
    devueltos a la cola por Pio, en cabeza; simulación repetida: las 5 conciliarían.
  - 2BJ: 5 tandas de 1, todas `TANDA_OK`; los 5 documentos `NORMALIZADA` / `COMPLETA`, sin intentos fallidos.
  - 2BP: plan READ_ONLY con las 5 elegibles (no elegibles: 08005254, 08006123 y 0563834757); una tanda de 5,
    `TANDA_OK` y `POSTCHECK_OK`: VN2605-0003814, -0004330 y -0004590 `CONCILIADA` con diferencia 0,00; VN2605-0005381
    con 0,02 y VN2605-0006736 con 0,01.
  - Comprobación final READ_ONLY: PIO con 123 facturas `CONCILIADA` y 3 `PENDIENTE_CONCILIAR` (las 3 no elegibles de
    antes); 0 `NORMALIZANDO`; en la cola solo 10b7f4b8 (Cofares 5460017805), que queda para la noche con la 2.2.2.
  - Flags encendidos por Pio; comprobado en READ_ONLY `t | t | f | {PIO}` (`flags_encendidos.json`). La noche sigue
    sin Fedefarma, ni lectura ni conciliación (REGLAS, «Autoridad de Fedefarma»).
- **Pendiente:** siguientes tandas de Fedefarma (por ejemplo VN2605-0007013, -0007542 y -0008656), solo con decisión
  de Pio y en ventana manual.

### Noche 9→10/12, cofares-local 2.2.2, migración 47 y lector IA 0.5.0 (2026-12-10)

- **Noche 9→10/12, la primera con Cofares (READ_ONLY; `C:\ControlFarmacias\evidencias_noche_0912\`):** `NOCHE_OK`,
  2 documentos reclamados (los 2 reprocesados por Pio). 5450054862 persistida y `CONCILIADA` (−0,0219).
  5460017805 (documento 10b7f4b8) a `REVISION` sin persistir: `TOTAL_DOCUMENTAL_NO_EXPLICADO`, diferencia 0,56 >
  tolerancia 0,03 (contrato 1.4.0, `cofares-local` 2.2.1). Cashflow de las 23:45: `SIN_CAMBIOS` (mismo Excel).
- **Causa de los 0,56 (READ_ONLY; `C:\ControlFarmacias\estrategia_facturas\cofares_5460017805_1012\`):** la
  rectificativa imprime «Servicio Cofares Directo» en −0,28; la 2.2.1 lo leía como `CARGO` (decisión anterior para
  ese concepto) y el contrato, en modo NETOS, lo suma con su valor absoluto: 2 × 0,28 = 0,56. Bases (4,28 + 114,72 +
  0,49 = 119,49), IVA 24,62, RE 0,09 y total 144,20 cuadran. Las otras 7 rectificativas de la serie 546 pasan.
- **`cofares-local` 2.2.2 (DECISIÓN DE PIO, `f62e863`):** un concepto que la 2.2.1 lee como `CARGO` con importe
  impreso negativo pasa a `ABONO` (D2; regla `D2_SIGNO_IMPRESO_NEGATIVO_COFARES`), sin tocar el contrato. Sustituye a
  la 2.2.1 en el registro, las dos tablas de autoridad, los pares del normalizador y el maestro 1.7.0. Repetición
  contra la 2.2.1 (`C:\ControlFarmacias\estrategia_facturas\cofares_222\`): 2856 PDF, 50 de Cofares, solo cambia
  5460017805; con la 2.2.2 su total documental cuadra (119,49 / 119,49). Después del push, Pio reprocesa 10b7f4b8 y
  la noche lo lee con la 2.2.2.
- **Migración 47 (`3b196c8`; desplegada el mismo día, ver 47-D):** R14 para los 8 vencimientos sin importe y 5460017198 como `FACTURA`
  (ver REGLAS, R14). Ensayada en PostgreSQL 17 local con la histórica; `desplegar_47.py` con 8 precondiciones, 12
  huellas de datos y 3 postcondiciones. Medida, preflight y postcheck READ_ONLY y el plan de la ventana en
  `C:\ControlFarmacias\evidencias_47\` (`VENTANA_47.md`): push, flags apagados, preflight, `desplegar_47` una vez
  (Pio), postcheck, flags encendidos. Si sale `REVERTIDA`, no se repite.
- **47-D (2026-12-10, antes de las 20:00, con la confirmación explícita de Pio):** Pio subió main (`d6e9b49`, que
  contiene `3b196c8` y `f62e863`) y apagó los flags (`f | f | f | {PIO}`); preflight READ_ONLY `PREFLIGHT_47_OK`
  (8/8, 8 vencimientos nulos); Pio lanzó `desplegar_47` una vez: `APLICADA`, sha LF `670b025b…`, precondiciones 8/8
  y postcondiciones OK; postcheck READ_ONLY por fila `POSTCHECK_47_OK`: los 8 con importe = total (08007969
  12807,17; 08007970 2356,64; 08007972 464,76; 08007973 22,49; 08009277 10111,55; 08009278 3824,59; 08009279
  141,01; 5460017198 177,74), regla R14, marca de la 47, `origen_importe` `DERIVADO:R14`, todos `CONCILIADA`;
  historial 8 + 1. Flags encendidos por Pio y comprobados READ_ONLY (`FLAGS_OK`, `t | t | f | {PIO}`). Evidencias
  con SHA256SUMS en `C:\ControlFarmacias\evidencias_47\`. `desplegar_47` no se vuelve a ejecutar. Ensayos de la 47
  en la histórica. **5460017198 se queda así (DECISIÓN DE PIO):** `FACTURA` en la columna y rectificativa en
  `datos_extraidos`; su vencimiento ya pasó y no afecta al cashflow.
- **Reprocesado de 5460017805 (2026-12-10):** Pio lanzó `cf_solicitar_reprocesado` del documento 10b7f4b8 después
  del push de la 2.2.2 y de cerrar la ventana; lo toma la noche 10→11 con `cofares-local` 2.2.2.
- **Lector IA 0.5.0 (DECISIÓN DE PIO, `d6e9b49`, en sombra):** columna «CONFIRMADO POR PIO» (SÍ / NO / vacío) en
  `revision_ia.xlsx`; la pasada siguiente la guarda en `confirmaciones_pio.json`. Un NO sale como `REVISION`
  (`RECHAZADA_POR_PIO`) y pone el contador a cero; N = 5 SÍ seguidos sobre lecturas `AUTO_OK`, de al menos 2 PDF,
  después del último NO. Si el Excel o las marcas no se pueden leer, o el Excel cambia durante la pasada, no se
  reescribe. Sin autoridad.
- **Cashflow, 2026-12-09 (READ_ONLY; `C:\ControlFarmacias\estrategia_facturas\cashflow_vencimientos_0812\0912\`,
  `PROPUESTAS_CASHFLOW_0912.md`):** la celda de Alliance del 01/12 queda explicada al céntimo: falta 08011303
  (9670,92) en el Excel; 587,05 y 3004,52 están duplicados el 11/10 y el 01/12; hay un fijo mensual de 4120,25 y 13
  importes sin factura. Propuestas: (a) R14 para los 8 → migración 47; (b) que Pio dé de alta en la web los conceptos
  de Alliance y Cofares en «RS Pago mayorista» con su CIF (sin hacer).

### Cofares: autoridad nocturna (2026-12-09)

- **Decisiones de Pio del 2026-12-09** (plan READ_ONLY en
  `C:\ControlFarmacias\estrategia_facturas\cofares_autoridad_221\PLAN_AUTORIDAD_NOCTURNA_COFARES_0912.md`):
  N1, la noche lee **y** concilia Cofares, como Alliance; N2, el motivo de los demás proveedores sigue `NO_ALLIANCE`;
  N3, pieza 2 encendida en el mismo commit; N4, el informe de la noche sin cambios (`alliance_persistidos` sigue
  siendo «documentos persistidos»); N5, las 2 Cofares que la noche 8→9 dejó en `PROVEEDOR_NO_SOPORTADO`
  (5450054862 y 5460017805) las toma la noche, con el reprocesado que lanza Pio después del commit.
- **Código (sin migración):**
  - `compositor_automatico.AUTORIDAD_COMPOSITOR_AUTOMATICO` con `ProveedorLocal.COFARES: ("cofares-local",
    "2.2.1")`; `lector_autorizado_automatico` (el de un solo lector) falla cerrado con dos, como el manual; el worker
    usa `lectores_autorizados_automatico` (pieza 1);
  - `noche_automatica.concilia_de_noche` (lista cerrada `PROVEEDORES_CONCILIACION_NOCTURNA`: Alliance y Cofares,
    con `canonicalizar_proveedor`) sustituye a `es_alliance` en `_n1_conciliacion`; R18 y `DIFERENCIA`, igual;
  - `noche_automatica.APARTAR_EN_CONCILIACION = True`: con la función de la 46 presente, la n.º 1 que no concilia
    se aparta sin reclamarla y la noche sigue (como mucho 20 apartadas);
  - maestro de emisores 1.6.0: A80904576 (Cofares) `CERTIFICADO` con `cofares-local` 2.2.1;
  - D-A sin cambios: el contrato de Cofares es siempre `BLOQUEANTE`, también de noche.
- **Tests:** `test_cofares_piezas_sombra.py`, `test_puente_cofares.py`, `test_noche_automatica.py`
  (`concilia_de_noche`), `test_defectos_37.py`, `test_emisor.py`, `test_alliance_133.py` y `test_alliance_135.py`.
- **La primera noche con Cofares es la siguiente al push de Pio** (puerta git de las 22:15).
- **PDF de Drive borrado por error (2026-12-08) y repuesto (2026-12-09):** al quitar de Drive la copia de 5450053787
  en `AGOST 26/3A` se borró «COFARES VTO 30.9.26 PIO.pdf» (sha `5d8df48b23b0…`, la rectificativa 5460017338,
  conciliada), no la copia (documento 92a0986c, «COFARES VTO 29.9.26 PIO.pdf», sha `8ee47868bf81…`, que sigue en
  Drive y en `REVISION`). La suite lo detectó (29 errores del espejo, que falla si falta un PDF). Se repuso el
  original con su sha exacto; una descarga nueva de la misma factura tenía otro sha y se descartó, y la copia del PDF
  de 5450053787 que había quedado en `AGOST 26/3A` se borró (su original sigue en `SETEMBRE 26/1A`). Pendiente
  (Pio): que esos tests no dependan de un PDF duplicado que se pueda borrar; hasta entonces la copia 92a0986c no se
  borra.

### Cofares: autoridad solo en la ruta manual (2026-12-08)

- **Orden de Pio del 2026-12-08:** commit de autoridad de Cofares 2.2.1 SOLO para la ruta manual, con D-A (contrato
  bloqueante para Cofares) y `FORMATO_COFARES` encendida; después, simulación nueva con los albaranes de hoy y ventana
  antes de las 20:00 (flags los lanza Pio). Primera tanda aprobada: 5450052733, 5450052921, 5450053095, 5450053608 y
  5450054269 (plan READ_ONLY en `C:\ControlFarmacias\estrategia_facturas\cofares_tanda_0812\`). Las 6 rectificativas,
  en la segunda tanda si la primera sale bien.
- **Código:**
  - `compositor_manual.AUTORIDAD_COMPOSITOR_MANUAL` y `LAYOUTS_CON_PUENTE_CERTIFICADO` con `cofares-local` (la 2.2.1
    del registro; el normalizador genérico fija los pares certificados). `lector_autorizado_manual` falla cerrado con
    dos lectores; el worker usa `lectores_autorizados_manual` (pieza 1);
  - `compositor_automatico.AUTORIDAD_COMPOSITOR_AUTOMATICO` sin cambios (solo Alliance 1.3.5): en la noche un Cofares
    sigue `PROVEEDOR_NO_SOPORTADO_AUTOMATICO`;
  - D-A: `contrato.LECTORES_CONTRATO_BLOQUEANTE = {"cofares-local"}` y `modo_por_lector`, usados en
    `RepositorioRuntimeSupabase._aplicar_contrato`: Cofares en `BLOQUEANTE` sin consultar el modo de la BD; Alliance y
    los demás, como estaban (hoy `SOMBRA` en la noche y sin detección en la manual);
  - `conciliacion.FORMATO_COFARES_HABILITADO = True`, pasada por `repositorios` a `buscar_albaranes_factura`; solo
    actúa con el proveedor canónico COFARES;
  - maestro de emisores sin cambios (Cofares `SOMBRA`: `CERTIFICADO` es la autoridad automática).
- **Tests:** `test_puente_cofares.py` (autoridad real solo manual; el banco de 23 autorizado, contrato `BLOQUEANTE` y
  cumplido, y hasta la RPC por la persistencia de la ruta manual; sin Cofares en la tabla, no soportado),
  `test_contrato_42_runtime.py` (D-A en todos los modos, sin consultar la detección, los demás lectores igual),
  `test_formato_cofares.py` (producción la enciende), `test_compositor_manual_2ap.py`, `test_cofares_piezas_sombra.py`,
  `test_defectos_37.py`, `test_integracion_pg17_37.py` (un PDF ilegible en la manual ya no se atribuye a Alliance: sin
  adaptador y con los dos autorizados, pieza 1) y `test_integracion_pg17_puente_cofares.py` (ya sin simular la
  autoridad; en PostgreSQL 17, 5450054110 pasa de `DIFERENCIA` 142,8781 a `CONCILIADA` −0,0419, tolerancia 0,39).
- **Commit `d50f9ba`** (suite completa 4559, histórica 182, revisor PASS), subido por Pio.
- **Simulación READ_ONLY con los albaranes del 2026-12-08** (`cofares_tanda_0812\simulacion_0812.json`, con la
  constante de producción): las 15 de mercancía `CONCILIARIA`, 380/380 líneas (117 por `FORMATO_COFARES`).
- **Tres tandas en producción el 2026-12-08 (ruta manual, D-C: 2BJ y 2BP el mismo día antes de las 20:00):** en cada
  una, Pio apagó los flags y devolvió los documentos a la cola con `cf_solicitar_reprocesado`; comprobación previa
  READ_ONLY; plan 2BJ READ_ONLY (todos persistibles y completos) y una tanda 2BJ de 1 por documento (cada persistencia
  cierra su tanda); plan 2BP READ_ONLY (todos `CONCILIADA`) y tandas 2BP de hasta 5; todas `TANDA_OK` y
  `POSTCHECK_OK`; comprobación final READ_ONLY y Pio encendió los flags (`t|t|f|{PIO}`, comprobado).
  - **Tanda 1 (aprobada por Pio esta mañana):** 5450052733, 5450052921, 5450053095, 5450053608 y 5450054269;
    diferencias de −0,05 a 0,07.
  - **Tanda 2 (los 9 que quedaban en `PROVEEDOR_NO_SOPORTADO`):** 5450053282 (con la fecha corregida por Pio, D-D),
    5450053457 (por `FORMATO_COFARES`), 5450054690 y las 6 rectificativas de condiciones comerciales `5460…` (sin
    albaranes, por la vía de servicios, diferencia 0,00).
  - **Tanda 3 (los 8 en `REVISION`; plan READ_ONLY con 2.2.1, `ventana3\plan_tanda3.json`):** los 8 persistibles y
    completos, pero 5450053787 estaba en dos PDF (`SETEMBRE 26/1A` y `AGOST 26/3A`); con el OK de Pio entraron 7 y la
    copia de `AGOST 26/3A` (documento 92a0986c) quedó fuera, en `REVISION`. Pio la borró después de Drive; marcarla
    como copia en la BD, sin borrarla, queda para más adelante. 5450052380, 5450052552, 5450053787, 5450053942,
    5450054110, 5450054436 y 5450054515, diferencias de −0,03 a 0,00.
  - **Resultado:** 21 facturas de Cofares `CONCILIADA` en el día; con 5460017198, todas las de PIO. Facturas de PIO:
    117 `CONCILIADA` y 3 `PENDIENTE_CONCILIAR` (las Alliance no aptas de siempre); cola de normalización vacía.
  - **Evidencias** (fuera del repositorio, con `SHA256SUMS.txt`):
    `C:\ControlFarmacias\estrategia_facturas\cofares_tanda_0812\` (`ventana`, `ventana2`, `ventana3`, planes,
    simulación, scripts READ_ONLY).
- **Pendiente (Pio, para el 2026-12-09):** autoridad automática de Cofares (que la noche lo lea; hecho el
  2026-12-09, ver «Cofares: autoridad nocturna») y comprobar que los vencimientos de las facturas de Cofares entran
  en el cashflow.
- **Los 8 PDF de Cofares en `REVISION` (sin tocar):** los 8 por `EXTRACCION_LOCAL_ERROR` (`DocumentoNoAptoManual`,
  `DEFECTO_DOCUMENTO`) en ejecuciones `MANUAL_ONE_SHOT` del 02/11 al 23/11 (de 1 a 4 intentos cada uno), cuando el lector
  de Cofares de entonces fallaba; hoy `cofares-local` 2.2.1 los lee completos. Detalle en
  `cofares_tanda_0812\causas_revision_0812.json`.

### Cofares: piezas en sombra y migración 46 preparada (2026-12-07)

- **Decisiones D-A a D-F aprobadas por Pio** tal como se recomendaron (REGLAS_CRITICAS, «Arranque de Cofares»). D-D
  hecha: Pio corrigió en Farmatic la fecha del albarán 1010444383.
- **Pieza 1 (varios proveedores con autoridad), en sombra:** `lectores_autorizados_automatico` / `_manual` y
  `worker_normalizacion.resolver_lector`; `lector_autorizado_*` quedan por compatibilidad y fallan cerrados con
  varios. Con la autoridad de hoy (solo Alliance), el lector guardado con cada fallo es el mismo de siempre.
- **Pieza 2 (la noche aparta sin cortar), en sombra:** `noche_automatica.APARTAR_EN_CONCILIACION = False`,
  `WorkerConciliacion.ejecutar_una(apartadas=...)` y `reclamar_factura_apartando` en el repositorio. Tests sin BD en
  `test_cofares_piezas_sombra.py`.
- **Migración 46** (`sql/migrations/46_cf_claim_apartando_y_opcion_c_08014334.sql`, sha256 LF
  `6df3564f07c1c478f2304e889693c7c6b4c844ca3d53dae8e08acce0d3a15c25`; **desplegada el 2026-12-07**, ver «46-D»).
  Exige la 45 y la 18.
  - **Parte 1:** `cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[])`, el selector de la 18 más «no
    apartada»; EXECUTE con los mismos beneficiarios que la claim AUTOMATICO de la 18 (el grant nombra el rol del
    sistema solo en la migración, con autorización expresa de Pio del 2026-12-07; `desplegar_46.py` y los tests lo
    comprueban sin nombrarlo). No redefine ninguna función existente.
  - **Parte 2, opción C de 08014334** (bae5edd5): los dos abonos de la 1.3.5 incrustados literalmente (generados con
    `estrategia_facturas\alliance_135\scripts\generar_46.py`; evidencia `movimientos_135_08014334.json`, en
    `SHA256SUMS.txt`), naturaleza `MIXTA` e historial `FACTURA_COMPLETADA_OPCION_C`. Sin la factura (bases de prueba) no
    hace nada; con ella distinta de lo medido, falla cerrada y no aplica nada (tampoco la parte 1).
  - **Efecto del trigger de la 28** (`facturas_materializar_referencia`): al cambiar `datos_extraidos`, el
    `resultado_json` de la ejecución recibe la factura tal como estaba (lectura 1.3.4, formato 27). Es el diseño de la
    28: el histórico de la ejecución no cambia de contenido. La barrera de farmacia de la conciliación lo valida igual
    (comprobado en local: el documento 1.3.4 con 08014334 completada pasa `validar_documento_antes_de_persistir`).
  - **PostgreSQL 17 local** (`test_integracion_pg17_46.py`, plantillas «46» y «46_rollback»; 29 tests): rollback
    exacto al esquema 45; el claim salta las apartadas y sin ellas da la misma que la 18; tope 20; con 08014334 sembrada
    con la lectura 1.3.4 real (espejo), la 46 la completa y **la conciliación real da `CONCILIADA` con 657,44 −
    106,18 = 551,26 frente a 551,27 (0,01)**; sin la opción C, la misma da `DIFERENCIA` 106,17; la elegibilidad de la 21
    pasa de `APTA_MERCANCIA` a `APTA_MIXTA`; 8 casos que fallan cerrados; rollback de la opción C (y falla cerrado si
    ya está conciliada); ensayo completo de `pruebas/auditoria_46/desplegar_46.py` con el rol que imita al postgres
    de Supabase, segundo intento revertido y rechazo de un SQL distinto del commit.
- **Ventana de la 46 (`PROPUESTA` para el 2026-12-08 por la mañana; Pio la adelantó al 2026-12-07, ver «46-D»):**
  1. requisito: el commit de la 46 subido por Pio (`desplegar_46.py` exige el commit en `origin/main`);
  2. preflight READ_ONLY: noche 7→8 terminada y revisada (*histórico: al adelantar Pio la ventana al 2026-12-07, antes
     de esa noche, este requisito quedó sin objeto; la noche 7→8 se revisó después, ver «46-D»*), ninguna tarea en
     ejecución, 0 claims, 08014334 como se midió (incluida la elegibilidad `APTA_MERCANCIA`) y sha256 LF de la
     migración;
  3. Pio apaga los flags de normalización y conciliación (precondición 5);
  4. con el OK de Pio: `python pruebas/auditoria_46/desplegar_46.py <commit> <sha256_lf> <salida.json>`, una vez;
     error = rollback y parada, sin reintentos;
  5. postcheck READ_ONLY: postcondiciones `APLICADA`, simulación de 08014334 `CONCILIADA` (0,01), cola de la noche;
  6. Pio vuelve a encender los flags (`t|t|f|{PIO}`); `APARTAR_EN_CONCILIACION` sigue `False`;
  7. commit «D»: ESTADO y los ensayos de la 46 en `SUITE_HISTORICA`.
  Vuelta atrás: `46_..._08014334.rollback.sql` (quita la función y deshace la opción C solo si 08014334 sigue sin
  conciliar ni reclamar). **08014332:** Pio corrigió el PUC del albarán 08D94873 a 13,08 en
  Farmatic (2026-12-07, 10:30); entra con la sincronización de la noche del 7/12. Tras la sincronización y la 46, la
  simulación READ_ONLY de la ventana dirá si 08014332 deja de dar `DIFERENCIA` (+12,99 hasta ahora); si no, la noche
  concilia 08014334 y 08014335 y para en ella mientras la pieza 2 siga apagada.

### 46-D: migración 46 desplegada en producción y noche 7→8/12 (2026-12-07 y 2026-12-08)

- **Ventana (orden de Pio del 2026-12-07, con flags apagados por Pio, antes de las 20:00; horas locales, UTC+1):**
  - preflight READ_ONLY `PREFLIGHT_46_OK` (18:39; las 8 precondiciones de `desplegar_46.py`, sha256 LF, commit
    `fe84600` en `origin/main`, 0 claims, tareas sin ejecutar, flags `f|f|f|{PIO}`);
  - `desplegar_46.py` lanzado por Pio **una vez**: **`APLICADA`** (19:12:21–19:12:45; 18:12:21–18:12:45 UTC), 8 precondiciones y las
    postcondiciones (datos sin cambios, completada, estructura, privilegios, propietario) a verdadero. **No se repite
    nunca**;
  - postcheck READ_ONLY `POSTCHECK_46_OK` (19:14): función nueva del postgres con los mismos beneficiarios de EXECUTE
    que la claim de la 18 y nada para anon ni authenticated; 08014334 `MIXTA` con 2 abonos (−106,18), historial
    `FACTURA_COMPLETADA_OPCION_C` y `APTA_MIXTA`; conteos iguales salvo historial (+1) y movimientos (+2); simulación
    de 08014334 `PERSISTIR` / `CONCILIADA` (551,27 frente a 551,26, 0,01 con tolerancia 0,05);
  - flags encendidos por Pio y comprobados READ_ONLY (19:19): `t|t|f|{PIO}`; `APARTAR_EN_CONCILIACION` sigue `False`.
- **Noche 7→8/12 (REAL, commit `fe84600`), revisada READ_ONLY el 2026-12-08:** `NOCHE_OK`, sin documentos, 0
  defectos, cola vacía al terminar. **3 conciliaciones automáticas `CONCILIADA`:** 08014334 (0,01), 08014335 (0,00) y
  08014332 (−0,09). La sincronización de las 21:30 trajo el albarán 08D94873 con PUC 13,08 (corrección de Pio en
  Farmatic). Siguen sin conciliar en Alliance solo 08005254 y 08006123 (esperan decisión de Pio). 0 facturas en
  `ERROR`. Cashflow de las 23:45: `SIN_CAMBIOS`.
- **Ensayos en la histórica:** los de la 46 y, con ellos, los de la 45, que el commit de la 45-D (solo docs) no pasó.
- **Evidencias** (fuera del repositorio, con `SHA256SUMS.txt`): `C:\ControlFarmacias\evidencias_46` (preflights,
  despliegue, postcheck, flags y sus scripts) y `C:\ControlFarmacias\evidencias_noche_0712` (revisión de la noche).

### Noches 4→5, 5→6 y 6→7/12 y Cashflow (READ_ONLY, 2026-12-07)

`CONFIRMADO EN PRODUCCIÓN` (lectura READ_ONLY del 2026-12-07; evidencias en
`C:\ControlFarmacias\evidencias_noche_0412_0612\` con `SHA256SUMS.txt`).

- **Noches:** las tres REAL, **`NOCHE_OK`**, 22:15 (hora local), commit `49ec6bc`. Límites 5 + 5 el 4 y el 5/12 y
  20 + 20 el 6/12 (por el historial de noches). 0 documentos reclamados, 0 facturas creadas y 0 conciliadas. En las
  tres, la n.º 1 de la cola de conciliación es **08014334**, que simula `DIFERENCIA` −106,17 y queda para revisar sin
  reclamarse; cola restante: 0 documentos y 3 facturas conciliables (08014334, 08014335 y 08014332).
- **Operación:** flags `t|t|f|{PIO}`, contrato en `SOMBRA`, 0 locks y 0 claims, 0 facturas en `ERROR`, ninguna noche
  `EN_CURSO`. Las 4 tareas, `Ready` con último resultado 0 (últimas ejecuciones del 06/12).
- **Albaranes:** la sincronización del 04/12 trajo hasta el contador 301318 (fecha 2026-12-04); las del 05 y el 06/12
  no trajeron albaranes nuevos ni cambios.
- **Cashflow 23:45:** `SIN_CAMBIOS` las tres noches (`CASHFLOW.xlsm`, hash 975167e4c358, el mismo que la importación
  vigente d34cd715 del 03/12); nada registrado.

### alliance-local 1.3.5 con autoridad (2026-12-07)

- **Decisión de Pio (2026-12-04, aplicada el 2026-12-07):** las filas `DIRECTO` en ABONOS son abonos sin albarán, como
  `CARGO/ABONO DIRECT`. La 1.3.5 (`src/facturas/motor_local/adaptadores/alliance_135.py`) sustituye a la 1.3.4 en el
  registro y la tupla de `compositor_automatico` pasa a `("alliance-local", "1.3.5")`, en el mismo commit; maestro de
  emisores 1.5.0 con Alliance `CERTIFICADO` 1.3.5. La primera noche con la 1.3.5 es la del commit ya subido por Pio.
- **Prueba (solo local; `C:\ControlFarmacias\estrategia_facturas\alliance_135\`):** banco del espejo de 183 facturas
  (82 documentos con salida Alliance): **contrato 183/183** (1.3.4: 182) y literalidad 183/183. Repetición contra la
  1.3.4 con `certificacion/repeticion.py`: **solo cambia 08014334**: sus dos filas `DIRECTO` (08E12691, −67,51, y
  08E12692, −38,67) pasan a `ABONO_SIN_ALBARAN` con el motivo de `CARGO/ABONO DIRECT`. Las 23 filas `DIRECTO` del
  bloque de CARGOS del espejo ya eran albarán de mercancía y no cambian. Tests: `test_alliance_135.py` y el banco de
  `test_contrato_banco_alliance.py` (registro 1.3.5 con 183; la 1.3.4, de referencia, con 182).
- **08014334 ya persistida no se relee:** la 1.3.5 solo afecta a lo que se lea desde su commit. Simulación READ_ONLY del
  2026-12-07 (`alliance_135\simulacion_0801433x_0712.json` y `detalle_08014332_0712.json`):
  - cola de la noche, en este orden: **08014334** (`DIFERENCIA` −106,17: persistida con 1 albarán de 657,44 y sin los
    dos abonos), **08014335** (`CONCILIADA`, 0,00) y **08014332** (`DIFERENCIA` +12,99);
  - **08014332:** el albarán **08D94873** (23/11) está en Farmatic (contador 299684) con PUC **13,00** y el PDF dice
    **13,08**; con 0,08 de diferencia no casa (`SIN_COINCIDENCIA`) y deja 12,99 sin explicar. Es un caso como el de
    272506: si Pio corrige el PUC en Farmatic, la sincronización lo trae.
- `PROPUESTA` (sin aplicar; decide Pio) para 08014334:
  - **recomendada: la «opción C»** que Pio ya aprobó el 2026-11-25 para 08006123 y 08005254: una migración que
    completa los movimientos de la factura persistida con la versión certificada, sin borrar nada. Para 08014334:
    añadir los dos abonos (−106,18), leídos con la 1.3.5 del mismo PDF (sha comprobado), y pedir el reintento
    (`cf_solicitar_reintento_conciliacion`). Simulado: 657,44 − 106,18 = 551,26 frente a 551,27, diferencia 0,01,
    dentro de la tolerancia (0,05 con 1 albarán). Migración en PostgreSQL 17 local, preflight y despliegue con el OK de
    Pio, antes de las 20:00. Puede llevar también 08006123 y 08005254;
  - **no sirve una 2BP** de 08014334: una `DIFERENCIA` gasta un intento y espera 1 h (después 6 h y 24 h) en
    `PENDIENTE_CONCILIAR` (D-A del 2AW, migración 18); vuelve a ser la n.º 1 y solo pasa a `REVISION_CONCILIACION` al
    4.º intento;
  - **no sirve** reprocesar el documento con `cf_solicitar_reprocesado`: las facturas ya persistidas no se reescriben;
  - **alternativa sin tocar la factura:** el claim que salta las facturas que la noche aparta (pieza en sombra de
    Cofares, migración por desplegar), si Pio decide que la noche aparte también una Alliance con `DIFERENCIA`.

### alliance-local 1.3.4 con autoridad (2026-12-02)

- **Decisión de Pio (2026-12-02):** la 1.3.4 sustituye a la 1.3.3 en el registro y la tupla de
  `compositor_automatico` pasa a `("alliance-local", "1.3.4")`, en el mismo commit; maestro de emisores 1.4.0 con
  Alliance `CERTIFICADO` 1.3.4. La primera noche con la 1.3.4 es la del commit ya subido por Pio.
- **Banco del espejo:** a las 12:41 entra un PDF de Alliance de PIO (diciembre, primera decena) con 4 facturas
  (08014332 a 08014335): 95 documentos y 183 facturas. Contrato con el registro (1.3.4): **182 de 183**; literalidad
  183/183. Rechazada: **08014334** (106,17), dos filas con tipo de pedido `DIRECTO`, fuera de las listas de la 1.3.4:
  falla cerrado en el contrato. **Corrección (2026-12-04, medido en la noche 3→4/12):** no va a `REVISION`. Con el
  contrato en `SOMBRA`, las dos filas son `CANDIDATO_ALBARAN_NO_PROMOVIDO` (aviso, no bloqueante) y la factura se
  persiste con 1 albarán (ver «Noche 3→4/12»). Con la 1.3.3: 174 de 183 (08014332 también fallaba; la 1.3.4 la
  explica con un abono sin albarán). Ninguna que cumplía con la 1.3.3 deja de cumplir. El tipo `DIRECTO` queda para
  decisión de Pio.

### Puente de Cofares, en sombra y sin autoridad (2026-12-02)

- **R18 READ_ONLY** (`C:\ControlFarmacias\estrategia_facturas\cofares_puente_0212\`, `r18_cofares_0212.json`):
  - 407 albaranes de Cofares de PIO, todos `PENDIENTE`, sin revisiones abiertas ni aprobaciones;
  - Cofares no tiene fila en `public.proveedores`;
  - la única factura persistida (`CONCILIADA`) tiene `proveedor_id` nulo y el literal «GRUPO COFARES», que no
    coincidía con el «7.- COFARES» de Farmatic, así que una factura de mercancía habría tenido 0 candidatos.
- **Identidad (decisión de Pio, opción b):** en `conciliacion.py`, «GRUPO COFARES», «7.- COFARES» y «COFARES» son el
  mismo proveedor. Una factura sin `proveedor_id` elige sus albaranes por el id 185 de Farmatic (R9: `0185 ` y `185`).
  Con `formato_cofares_habilitado`, la regla de formato se activa también con el literal de la factura.
- **P1, puente por layout en el extractor** (`compositor_manual.adaptar_por_layout`):
  - `alliance-local` sigue por el puente multifactura, sin cambios;
  - `cofares-local` (`LAYOUTS_CON_PUENTE_GENERICO`) va por `adaptar_resultado_generico` con la capa de texto PDFium
    del mismo PDF;
  - cualquier otro layout falla cerrado.

  Sin autoridad, el extractor sigue dejando Cofares en `PROVEEDOR_NO_SOPORTADO_MANUAL`. Con la autoridad simulada
  solo en el test, los 23 PDF de Cofares del banco se adaptan igual que con el normalizador directo y las 23
  facturas cumplen el contrato (`tests/facturas/runtime_supabase/test_puente_cofares.py`).
- **PostgreSQL 17 local, plantilla «45»** (`tests/facturas/runtime_supabase/test_integracion_pg17_puente_cofares.py`,
  con la autoridad simulada solo en el test):
  - **Persistencia.** Los 23 PDF dan 23 documentos `COMPLETA` y 22 facturas: 22 `PERSISTIDAS` y una copia
    `DUPLICADA` por la identidad económica. Todas con el literal «GRUPO COFARES». Hay 15 de mercancía (14 `MIXTA` y
    1 `MERCANCIA`), con 380 líneas de albarán, y 7 rectificativas de servicio sin albaranes.
  - **Bloqueo medido el 02/12, resuelto el 03/12 con `DERIVADO:IVA` (opción (i), decisión de Pio).** La elegibilidad
    de la base de datos (`cf_evaluar_elegibilidad_conciliacion`, migraciones 14 y 21) exige que, en una factura
    `MIXTA`, todos sus movimientos tengan importe, y 28 de los 36 movimientos de las `MIXTA` solo traían base. 14 de
    las 15 de mercancía quedaban `NO_APTA:TRAZABILIDAD_SERVICIO_INSUFICIENTE`.

### `DERIVADO:IVA`, opción (i) de Cofares, en sombra y sin autoridad (2026-12-03)

- **Regla de Pio:** el importe de un movimiento de servicio que solo trae base = base × (1 + IVA de su columna
  impresa), con procedencia `DERIVADO:IVA`; si la suma de los derivados no cuadra con los totales impresos, falla
  cerrado.
- **Implementación** (`normalizador_generico.derivado_iva`, normalizador `generico-local-2`, solo `cofares-local`):
  - **candidatos:** movimientos del lector de categoría `SERVICIO`, sin importe y con la base en una sola columna de
    base fiscal (SR, R, N o N sin RE);
  - **IVA de la columna:** el del único tramo impreso sin recargo cuya base es la suma de las bases de esa columna
    (no se fija por la letra de la columna);
  - **importe:** base × (1 + IVA/100), exacto, sin redondear (`facturas_movimientos.importe` es `numeric(14,4)`);
  - **cuadre:** la suma de los derivados de la columna, al céntimo, tiene que dar el total impreso del tramo; si no,
    o si el tramo no es único, no se deriva nada en la factura y queda la incidencia no bloqueante
    `DERIVADO_IVA_NO_CUADRA`;
  - **evidencia:** la base impresa (su literal en su fila), con `regla` `DERIVADO:IVA`, la columna, el tramo, el IVA
    y la base y el total del tramo. Queda en `facturas_movimientos.provenance`.
- **Condición añadida (medida; aprobada por Pio el 2026-12-03, «todos los movimientos o ninguno»):** solo se deriva
  si, con los derivados, todos los movimientos de la factura quedan con importe. Si no, la factura se queda como sin
  la regla.
  - Motivo: las 7 rectificativas de servicio tienen servicios de N sin RE que cuadran con su tramo, pero también
    condiciones comerciales sin importe.
  - Derivar solo los servicios las dejaba con unos movimientos con importe y otros sin él. La migración 21 no explica
    entonces el total por ninguna de sus dos vías, y pasaban de aptas a `NO_APTA:TOTAL_NO_EXPLICADO`.
- **Literalidad 0.7.0:** `DERIVADO:IVA` en la lista cerrada de reglas derivadas. Recalcula con la base de la fila y
  su tramo impreso (único sin recargo con esa base), y exige el cuadre al céntimo con el total del tramo.
- **Banco de certificación (23 PDF):**
  - 30 importes `DERIVADO`: las 15 lecturas `MIXTA`, con 2 servicios de la columna N cada una (base 85,39, tramo
    21 % sin RE de total 103,32);
  - ningún `DERIVADO_IVA_NO_CUADRA`;
  - literalidad OK en las 23; contrato igual (Cofares, en NETOS, usa la base).
- **PostgreSQL 17 local, plantilla «45»:**
  - las 15 de mercancía, aptas: 14 `APTA_MIXTA` y 1 `APTA_MERCANCIA`;
  - las 7 de servicios, `APTA_GASTO_SERVICIO` como antes, y concilian;
  - el worker reclama las 22.
  - **5450054110**, con albaranes sintéticos, queda en `DIFERENCIA` por 142,8781: son las dos líneas de 71,46, cuyo
    albarán de Farmatic tiene el formato de Cofares, y `FORMATO_COFARES` está apagada en la conciliación productiva.
    Sin ellas, −0,0419, dentro de la tolerancia de 0,37.
- **Pendiente para la autoridad, en un solo commit cuando Pio la dé:**
  - Cofares en `AUTORIDAD_COMPOSITOR_MANUAL`, en `LAYOUTS_CON_PUENTE_CERTIFICADO` y en la tupla automática
    (`cofares-local` 2.2.1);
  - `lector_autorizado_*` por layout;
  - maestro de emisores `CERTIFICADO`;
  - `FORMATO_COFARES` como constante encendida;
  - pruebas con PostgreSQL 17 local (persistencia y conciliación).

### Regla de formato de número de Cofares, en sombra (2026-12-02)

- **Orden de Pio (2026-12-02), en sombra y sin autoridad:** en `conciliacion.py`, la clase de número
  `FORMATO_COFARES`: número del PDF de 10 dígitos y número de Farmatic `1` + esos 10 dígitos + 1 dígito. Cuenta como
  coincidencia de número (ventana de ±15 días y PUC o PVP); el número exacto se impone y, si el importe no separa dos
  albaranes con el formato, no casa. Solo con `formato_cofares_habilitado=True` y solo si el proveedor canónico es
  `COFARES`; por defecto está apagada y `repositorios.py` no la enciende. La variante con `Q` delante no entra. R17,
  R20 y R21 no la usan.
- **Tests** (`tests/facturas/runtime_supabase/test_formato_cofares.py`): las 3 líneas del formato de la simulación
  (las dos de 71,46 del mismo día: `AMBIGUO` sin la regla, separadas con ella), apagada por defecto, el exacto se
  impone, la `Q` no casa y los demás proveedores no cambian.
- **Pendiente de Pio:** diseño del puente de Cofares a la persistencia
  (`C:\ControlFarmacias\estrategia_facturas\cofares_puente_0212\DISENO_PUENTE_COFARES.md`). Búsqueda en Farmatic de
  las 15 líneas que no casan (sesión RO, `cofares_conciliacion_0212\lineas_sin_casar_cofares_0212_farmatic.csv`): 5
  dadas de alta con el proveedor 0002 (SAFA) y no con el 185, 4 confirmadas en el 185 y 6 ausentes.

### Simulación de conciliación de Cofares y albaranes HEFAME de formulación (2026-12-02)

- **Simulación READ_ONLY** (orden de Pio; captura de `public.albaranes` a las 08:2x con `transaction_read_only = on`,
  simulación local con `buscar_albaranes_factura` productiva, R15 con las reservas de PIO, R17/R20/R21 y R11; evidencias
  en `C:\ControlFarmacias\estrategia_facturas\cofares_conciliacion_0212\`, `SHA256SUMS.txt`): de las 22 facturas
  Cofares del banco de PIO, 7 son rectificativas mensuales sin albaranes y de las **15 de mercancía conciliarían 3**
  (5450052380, 5450053787, 5450054436). Las 12 restantes fallan por una o dos líneas (15): 10 albaranes ausentes en
  Farmatic, 1 con otro número, 1 fuera de la ventana de fecha (17 días) y 3 por el **formato del número**: Farmatic
  guarda `1` + los 10 dígitos del PDF + 1 dígito (también con `Q` delante); 110 líneas con ese formato ya casan hoy, pero
  solo por PUC a ±3 días. Con ese formato como coincidencia de número conciliarían **5 de 15**. Propuesta para Pio;
  implementada en sombra el mismo día (sección anterior), sin la variante con `Q`. El importe del albarán impreso es el PUC de Farmatic.
- **REGLAS_CRITICAS (decisión de Pio):** los albaranes HEFAME de la serie 9146 son de formulación, de alta manual, con
  coste igual al PVP correcto; nunca sospechosos.

### cofares-local 2.2.1 en el registro y noche 1→2/12 (2026-12-02)

- **Noche 1→2/12, la primera con la 45:** REAL, `NOCHE_OK` (22:15:04–22:15:40), commit `02902c2` (HEAD, origin local
  y remoto iguales); 3 documentos nuevos reclamados, los 3 `PROVEEDOR_NO_SOPORTADO` (dos `PROVEEDOR_NO_RECONOCIDO` /
  `PROVEEDOR_NO_SOPORTADO_AUTOMATICO` y uno `REQUIERE_OCR_O_LUNA_NO_AUTORIZADO`), 0 defectos, 0 conciliadas,
  `POSTCHECK_OK`, cola restante 0. Informe en `C:\ControlFarmacias\noches_auto\2026-12-01`, sha256 comprobado.
- **Decisión de Pio (2026-12-02):** `cofares-local` 2.2.1 **sustituye** a la 2.2.0 en
  `registro.REGISTRO_ADAPTADORES_LOCALES` (nunca las dos) y en el maestro de emisores (1.3.0, `SOMBRA`). **Sin
  autoridad**: Cofares sigue sin autoridad productiva y la noche lo sigue dejando como no soportado.
- **Efecto medido en el banco de PIO (23 PDF):** literalidad 18 → **23 de 23**; `DERIVADO:SUMA` 85 `DERIVADO` + 5
  `NO_LITERAL` → 90 `DERIVADO`; contrato 23 de 23, igual. Ningún valor cambia (repetición contra la 2.2.0).

### R18 Cofares: ventana con los flags apagados (2026-12-03)

`CONFIRMADO EN PRODUCCIÓN`, 2026-12-03, con el visto bueno expreso de Pio. Una sola ventana con los flags apagados
(captura base a las 12:13 UTC; flags encendidos y comprobados READ_ONLY a las 17:08 UTC), fuera de 20:00–23:15.
Evidencias fuera del repositorio, con `SHA256SUMS.txt`: `C:\ControlFarmacias\evidencias_cofares_r18\` (`ventana\`).

- **Noche 2→3/12 y Cashflow del 02/12 (23:45):** `PARADA` los dos en la puerta git
  (`GIT_COMMITS_NO_DOCUMENTALES`): el push de los commits de código no había llegado al remoto (origin en `ac84420`).
  Tras el push de Pio, la puerta pasa. Pio relanzó el Cashflow el 03/12 a las 09:09: OK, `POSTCHECK_OK`, importación
  vigente (5199 importes, 539 saldos). Alliance no se relanzó de día (puerta de tareas y una noche por fecha): corre
  sola la noche del 03/12.
- **Propuesta única R18 de Cofares** (`PROPUESTA_R18_COFARES.md`): 8 contadores y 10 revisiones `CAMBIO_IDENTIDAD` de
  la sincronización del 02/12 21:30, tras los cambios de Pio en Farmatic (`revision_cofares_0212.xlsx`). Confirmado
  por Pio en Farmatic: 272506 (1007865880) es el albarán bueno; quitó el descuento y el coste queda en 78,52.
- **Preflight READ_ONLY con los flags apagados:** `f|f|f|{PIO}`; HEAD = main del remoto (`056ce8d`), árbol limpio,
  ninguna tarea en ejecución; lectura de los 8 contadores igual a la de la mañana; `CAPTURA_OK`.
- **`registrar` (Usuari):** aprobaciones 21–28, `REGISTRADA`; comparación `REGISTRO_OK` (solo esas 8, iguales a los
  borradores; todo lo demás idéntico).
- **`informe` y `aplicar` (Pio, ControlFarmaciasRO):** las 8 `APLICABLE` y `APLICADA`; comparación `APLICACION_OK`
  (solo `numero_albaran` y/o `id_proveedor` aprobados y `fecha_actualizacion` de los 8; resto de la base idéntico):

  | Contador | Aprobación | Cambio | Revisiones |
  |---|---|---|---|
  | 275949 | 21 | proveedor 0002 → 0185 | 4347 |
  | 285448 | 22 | proveedor 2 → 0185 | 4353 |
  | 285447 | 23 | proveedor 2 → 0185 | 4352 |
  | 289997 | 24 | proveedor 0002 → 0185 | 4354 |
  | 294578 | 25 | proveedor 0002 → 0185 | 4355 |
  | 276550 | 26 | Q039663/2026 → 1008916282; proveedor 2 → 0185 | 4348, 4349 |
  | 280615 | 27 | Q039966/2026 → 1010033786; proveedor 2 → 0185 | 4350, 4351 |
  | 272506 | 28 | Q039287/2026 → 1007865880 | 4346 |

- **Pendiente de la sincronización del 03/12 (21:30), corregido por Pio en Farmatic:** el importe de 272506 (78,52;
  la sincronización no lo recogía mientras la revisión de identidad estaba pendiente), el de 300967 (7037746996:
  61,19 → 48,49) y el nombre del proveedor de los que aún dicen «1.- SAFA». Después: repetir la simulación de
  conciliación de Cofares (punto 5 de Pio).

### 45-D y R18 HEFAME: ventana con los flags apagados (2026-12-01)

`CONFIRMADO EN PRODUCCIÓN`, 2026-12-01, con el visto bueno expreso de Pio. Una sola ventana con los flags apagados
(preflight con los flags ya apagados a las 17:20 UTC; flags encendidos y comprobados hacia las 17:52 UTC), fuera de
20:00–23:15. Evidencias fuera del repositorio, con `SHA256SUMS.txt`:
`C:\ControlFarmacias\evidencias_45\` y `C:\ControlFarmacias\evidencias_hefame_r18\` (`ventana\`). Sin push.

- **Noche 30/11→1/12 (READ_ONLY), la primera con Alliance 1.3.3:** NOCHE_OK. Puerta git en `29467a6`; 3 documentos
  de `NOVEMBRE_26/3A_DESENA`, los 3 `PROVEEDOR_NO_SOPORTADO`; 0 conciliadas, POSTCHECK_OK, 0 errores.
- **Flags:** Pio los apagó (`f|f|f|{PIO}`) y los volvió a encender (`t|t|f|{PIO}`, comprobado READ_ONLY).
- **Migración 45 (`desplegar_45.py`, ejecutado por Pio):**
  - preflight READ_ONLY con los flags apagados: `PREFLIGHT_45_OK` (las 8 precondiciones del script, la línea de la
    28 una sola vez en el núcleo, restricción igual a la del rollback, ningún `OTRA_FARMACIA`);
  - commit `d02b6206bc73175278805e73ab708fa54824ddff`, SHA256 LF
    `df107ddd3ba63f2b9b38441ba98e03d5b6f9b0700652f8d508ae408c642073fb`: `APLICADA`, precondiciones y
    postcondiciones a `true`;
  - postcheck READ_ONLY `POSTCHECK_45_OK`: las dos funciones (solo su propietario), el núcleo con la línea de la 45,
    la restricción con `OTRA_FARMACIA`, c3522aac (y solo él) en `OTRA_FARMACIA` con su motivo y una fila
    `DOCUMENTO_OTRA_FARMACIA`; conteos iguales salvo el historial (1080 → 1081).
- **R18 HEFAME (migración 23, `pruebas/auditoria_2bf/aplicar_aprobacion.py`):** propuesta única de 9 contadores y 10
  revisiones `CAMBIO_IDENTIDAD` (sincronizaciones del 28/11 y del 30/11), con las confirmaciones de Pio en Farmatic:
  281274 es de Alliance y 290921 lo renumeró él.
  - `registrar` (Usuari): aprobaciones 12–20, `REGISTRADA`; comparación `REGISTRO_OK` (solo esas 9, iguales a los
    borradores; todo lo demás idéntico);
  - `informe` y `aplicar` (Pio, ControlFarmaciasRO), en orden, 279648 antes que 279444 por la restricción
    `UNIQUE (farmacia, id_proveedor, numero_albaran)`: las 9 `APLICADA`; comparación `APLICACION_OK` (solo
    `numero_albaran`, `id_proveedor` en 281274 y `fecha_actualizacion` de los 9; resto de la base idéntico):

    | Contador | Cambio | Revisiones |
    |---|---|---|
    | 279648 | 4125946743 → 4125928429 | 4317 |
    | 279444 | Q039885/2026 → 4125946743 | 4316 |
    | 280133 | Q039934/2026 → 4126028343 | 4318 |
    | 280888 | Q039981/2026 → 4126193239 | 4319 |
    | 290502 | 004602001000 → 4128046020 | 4328 |
    | 292869 | 053762101000 → 4128537621 | 4329 |
    | 281274 | 08C31489 → 08C31489A; proveedor 3 → 0002 (Alliance) | 4320, 4321 |
    | 287280 | Q040439/2026 → 4127435487 | 4332 |
    | 290921 | Q040607/2026 → 4128157773 | 4333 |

- **Pendiente en Farmatic, fuera de R18** (lo recoge la sincronización si Pio lo corrige): importes de 290502,
  292869, 280888, 287280, 300633 y 290921; el número de 297813 (solo cambió su fecha) y el de 290922 (Q040608/2026);
  la fecha de 300629; filas 3, 4 y 26–33 del Excel sin respuesta. Siguen en REVISION, sin cambios, las revisiones
  antiguas de Alliance 4290, 4294 (275128 y 275125) y 4315 (299765).

### Literalidad lector por lector (2026-11-30, noche)

- **Cofares 9 → 18 de 23:** la base de cada movimiento es la suma de sus columnas de base de la fila y el lector la
  documenta con una evidencia por columna; el normalizador la declara como `DERIVADO:SUMA` (valor y literal sin
  cambios) solo si cada evidencia es un sumando, en su orden, en la misma página y la misma fila.
- **Lo que queda, sin cambiar ningún dato extraído no se puede cerrar** (pendiente de Pio):
  - Cofares (5): la fila del lector se lleva una palabra suelta de un texto vecino de otra columna; pypdf no la
    tiene en la fila. **Resuelto con `cofares-local` 2.2.1** (en el registro desde el 2026-12-02, sin autoridad): fila de la
    evidencia = su zona de la línea; repetición contra la 2.2.0 sin cambios de valor; literalidad 23/23;
  - Fedefarma, dirección del destinatario (24): el **valor** extraído repetía la dirección (la cabecera se repite en
    cada página de la factura y el lector juntaba las dos). **Resuelto con `fedefarma-local` 1.3.2** (decisión de
    Pio; fuera del registro, sin autoridad): solo la primera página; repetición contra la 1.3.1: solo cambia la
    dirección; literalidad de Fedefarma 41 → 65 de 91;
  - Fedefarma, líneas de servicio (26): descripción en dos líneas con los importes de la fila en medio; el
    verificador exige el literal entero seguido en la página: necesita una regla de literal multilínea.
    **Resuelto con la literalidad 0.5.0** (orden de Pio, 2026-12-01; sin cambiar ningún dato): un literal que no está
    seguido en la página vale si se reparte en trozos de líneas seguidas de la fila del lector y cada trozo está
    literalmente en su fila, sin reutilizar el texto de otro trozo. Fedefarma 1.3.2: **91 de 91**; con la 1.3.1 del
    registro, 67 de 91 (siguen fallando las 24 direcciones repetidas);
  - HEFAME, H1 (5): la regla H1 lee la salida propia del lector (bases S.R., RE y No por fila); el modelo
    normalizado no lleva las bases por categoría. **Resuelto con la literalidad 0.6.0** (orden de Pio, 2026-12-01;
    sin ampliar el modelo ni cambiar datos): `verificar_documento` recibe la salida propia del lector y H1 se
    recalcula sobre ella (subtotal de la página 1 con pypdf menos albaranes, abonos por devolución y APROAFA del
    lector), y ese detalle tiene que ser el de la factura verificada (albaranes con el mismo número y base,
    movimientos en el mismo orden y con la misma base); el campo tiene que ser del único movimiento normalizado del
    cargo. Sin la salida del lector o con otro detalle, falla cerrado. HEFAME: **17 de 17**.

### Suavinex: la 1.2.0 en el registro y modo SIN_DESGLOSE (contrato 1.4.0) (2026-11-30, tarde)

- Decisiones de Pio: `suavinex-local` 1.2.0 sustituye a la 1.1.0 en el registro (sin autoridad; maestro de emisores
  1.2.0) y Suavinex entra en la tabla cerrada del total documental con el modo `SIN_DESGLOSE`: el control queda
  `NO_APLICA (SIN_DESGLOSE)`, declarado y con motivo, con los apoyos de cuadre fiscal literal, literalidad y
  conciliación por referencia de pedido con un único candidato (esta última, aún sin implementar).
- Banco de PIO: Suavinex pasa de 0 a **26 de 26** en el contrato (destinatario PIO por el NIF y total documental
  NO_APLICA); literalidad 26 de 26.

### alliance-local 1.3.4 en sombra, fuera del registro: 179 de 179 (2026-11-30, tarde)

- `motor_local/adaptadores/alliance_134.py`, con las decisiones de Pio (tipos de pedido, abono y cargo sin albarán y
  desglose de un concepto del resumen; detalle en REGLAS_CRITICAS, R10). La 1.3.2 gana un punto de extensión
  (`_clasificar_fila_economica`) sin cambiar su comportamiento. La autoridad sigue en la 1.3.3.
- Banco de 179 (`tests/facturas/motor_local/test_alliance_134.py`): contrato 172 → **179**, literalidad 179, ninguna
  que cumplía deja de cumplir. La repetición contra la 1.3.3 cambia solo las 7 rechazadas y 08006123 y 08014266
  (que ya cumplían). En 08014713, 08001115 y 08006123 las filas CARGO/ABONO DIRECT son el desglose de ABONOS CLUBS.

### suavinex-local 1.2.0: destinatario con evidencia; modo del total documental PARADO (2026-11-30, tarde)

- **`suavinex-local` 1.2.0** (`motor_local/adaptadores/suavinex_120.py`; en sombra, **fuera del registro**, que sigue
  con la 1.1.0, y sin autoridad): el NIF tras «NIF/DNI:» de la línea «Cliente:» de la primera página y el nombre de la
  línea de debajo en su columna, con evidencia; falla cerrado con más de una línea así o un NIF sin forma.
- **Repetición contra la 1.1.0** (`certificacion/repeticion.py`, 19 PDF de PIO, 26 facturas): solo añade
  `cabecera/destinatario`; nada más cambia. La barrera resuelve las 26 como PIO por el NIF (y las 21 de RITA,
  `NO_DEMOSTRABLE`: el contrato de PIO las rechaza). El normalizador admite el par 1.2.0.
- **Modo del total documental: ninguno cuadra 26 de 26 → PARADO, pendiente de Pio.** Con CON_IVA y con NETOS las 26
  dan `TOTAL_DOCUMENTAL_NO_EVALUABLE`: los albaranes no llevan importe impreso (el lector solo suma sus líneas, sin
  evidencia por albarán), 5 abonos no tienen ninguna fila y, en NETOS, la cuota única de IVA + RE no demuestra que no
  haya otros (`OTROS_AUSENTES_NO_DEMOSTRADOS`). Suavinex sigue fuera de `TOTAL_DOCUMENTAL_POR_LECTOR`.

### Orden E de Pio: DERIVADO:SUMA, Sandoz ABONO y contrato 1.3.1 (2026-11-30, tarde)

- **Literalidad 0.4.0:** `DERIVADO:SUMA` en la lista cerrada de derivadas, solo si cada sumando está anclado
  literalmente en la misma fila (pypdf, banda del `bbox_fila`, y palabra entera de la fila del lector) y la suma da
  el valor. El normalizador declara la regla y los `sumandos` en la base de los albaranes con varias bases.
- **D2 de Fedefarma:** «ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ» es ABONO (`D2_CONCEPTOS`); CF25-016015 cumple.
- **Contrato 1.3.1 (mejoras del revisor):** en NETOS, una fila sin base no toma su total con IVA (NO_EVALUABLE) y
  unos otros ausentes solo cuentan como cero si base + IVA + RE = total lo demuestra (si no,
  `OTROS_AUSENTES_NO_DEMOSTRADOS`). Para eso el normalizador toma como base el importe que el lector declara neto
  (HEFAME: `TOTAL_BASES_MISMA_FILA` y el cargo H1 `BASE_NETA`) y la retención de la CF (fuera del IVA).
- **Completitud de Suavinex:** un elemento sin la forma esperada (factura, incidencia o control) la hace fallar.
- **Bancos de PIO** (Alliance sin cambios; mismos números, fechas, totales e identidades que antes):

  | Lector | Facturas | Cumplen el contrato | Literalidad OK (antes → después) |
  |---|---|---|---|
  | Cofares | 23 | 23 | 2 → **9** |
  | HEFAME | 17 | 17 | 0 → **12** |
  | Fedefarma | 91 | 90 → **91** | 17 → **41** |
  | Suavinex | 26 | 0 (sin destinatario ni tabla) | 26 → 26 |

  Las 594 bases con `DERIVADO:SUMA` (Cofares 76, HEFAME 96, Fedefarma 422) salen todas DERIVADO. Lo que queda en la
  literalidad son evidencias del lector: filas geométricas de Cofares, dirección y líneas de servicio de Fedefarma,
  H1 de HEFAME.

### Identidad económica con las copias reales de Fedefarma, demostrada en local (2026-11-30)

- **Orden de Pio:** con la migración 45 en `pg17_local`, demostrar con las 13 copias reales que la identidad
  económica de la RPC deja cada factura una sola vez.
- **Resultado** (`tests/facturas/runtime_supabase/test_integracion_pg17_identidad_fedefarma.py`, plantilla «45»):
  los 57 PDF de Fedefarma que el normalizador deja normalizar se persisten uno tras otro con la RPC productiva:
  57 documentos `COMPLETA`, **78 `PERSISTIDAS` y 13 `DUPLICADAS`**, ningún `REQUIERE_REVISION`, 78 facturas nuevas y
  ningún número repetido.
- **La 79.ª factura distinta** (VN2605-0001387-NVE, a cero) no llega a la RPC: el lector la bloquea antes
  (`DOCUMENTO_INCOMPLETO`), igual que la copia sin el detalle de abonaments.
- Es la condición para la autoridad de Fedefarma; la autoridad sigue siendo decisión de Pio y necesita la 45
  desplegada.

### Migración 45: páginas que no son factura y OTRA_FARMACIA (2026-11-30; desplegada el 2026-12-01)

- **Desplegada en producción el 2026-12-01** (ver «45-D y R18 HEFAME»).
- **Orden de Pio (30/11):** «NO se despliega hoy; mañana por la mañana, con preflight y mi visto bueno».
- **Ficheros:** `sql/migrations/45_cf_paginas_no_factura_y_otra_farmacia.sql` y su rollback,
  `pruebas/auditoria_45/desplegar_45.py` (patrón del 42; ejecutado una vez por Pio el 2026-12-01, `APLICADA`) y
  `tests/facturas/runtime_supabase/test_integracion_pg17_45_paginas_otra_farmacia.py` (plantillas «45» y
  «45_rollback» en `pg17_local`).
- **Qué hace:**
  - la RPC multifactura acepta como inventario las páginas de factura más las declaradas como RESUMEN
    (`paginas_no_factura`), con la misma regla que `preparar_documento`; una página sin declarar sigue dando
    `INVENTARIO_INCOMPLETO` y una declaración inválida, `PAGINAS_NO_FACTURA_INVALIDAS`. Sin la clave, igual que la
    42. Solo cambia una línea del núcleo de la 28, sobre la definición instalada;
  - estado `OTRA_FARMACIA` y función interna `cf_marcar_documento_otra_farmacia`; marca c3522aac con su motivo.
- **Pruebas en PostgreSQL 17 local:** la decena real de Fedefarma 72bf72129045 falla con la 42
  (`INVENTARIO_INCOMPLETO`) y persiste con la 45 (`COMPLETA`); rollback exacto al esquema 42; ensayo de
  `desplegar_45.py` con el rol que imita al postgres de Supabase, segundo intento revertido.

### Normalizador con las decisiones de Pio del 30/11: contrato 1.3.0 y literalidad 0.3.0 (2026-11-30, tarde)

- **Decisiones aplicadas** (en REGLAS_CRITICAS): total documental por lector (NETOS en Cofares, HEFAME y
  Fedefarma, frente a la suma de bases), completitud de Suavinex, `DERIVADO:LECTOR` y D1 en la literalidad 0.3.0,
  bonificación positiva por el cuadre y páginas que no son factura declaradas (`paginas_no_factura`, tipo
  RESUMEN; la RPC, en la migración 45, sin desplegar). La base de un albarán es la suma de sus bases impresas.
- **Bancos de PIO** (`test_normalizador_generico_bancos.py`; Alliance sin cambios):

  | Lector | Facturas | Cumplen el contrato | Literalidad OK |
  |---|---|---|---|
  | Cofares | 23 | **23** | 2 |
  | HEFAME | 17 | **17** | 0 |
  | Fedefarma | 91 | **90** (falta CF25-016015: una fila OTRO fuera de D2) | 17 |
  | Suavinex | 26 | **0**: el lector no extrae el destinatario y Suavinex no está en la tabla del total documental | 26 |

- **Literalidad:** los fallos que quedan son de evidencias del lector; el más frecuente, la base de los albaranes
  con varias bases, que el lector documenta con un literal compuesto («3,14+20,92») que no aparece tal cual en la
  página. `PENDIENTE`: decisión de Pio sobre ese literal compuesto.

### Normalizador genérico y contrato 1.2.0, sin autoridad (2026-11-30)

- **Orden de Pio (2026-11-30):** normalizador genérico según `pruebas/auditoria_normalizador/DISENO.md`, con
  `DERIVADO:LECTOR` (contrato 1.2.0) y `DERIVADO:R14`, para Cofares 2.2.0, HEFAME 1.3.0, Suavinex 1.1.0 y Fedefarma
  1.3.1. El de Alliance no se toca. **Sin autoridad para ningún lector nuevo y sin enchufar a la persistencia.**
- **Código:** `src/facturas/runtime_supabase/normalizador_generico.py` (`generico-local-1`), contrato 1.2.0 y
  `preparar_documento` con páginas de resumen (desde la tarde, declaradas en `paginas_no_factura`; Alliance sin
  cambios).
- **Bancos de PIO** (`tests/facturas/certificacion/test_normalizador_generico_bancos.py`; informe y salida en
  `C:\ControlFarmacias\estrategia_facturas\normalizador\`, con SHA256SUMS):
  - Cofares: 23 facturas; 1 cumple el contrato y 22 `TOTAL_DOCUMENTAL_NO_EVALUABLE` (sus movimientos no imprimen
    importe total); CIF `OK (DERIVADO:LECTOR)` y R14 en las 23;
  - HEFAME: 17 facturas, las 17 `TOTAL_DOCUMENTAL_NO_EXPLICADO` con diferencia exacta −(IVA + RE);
  - Fedefarma: 91 facturas de 57 PDF (2 PDF fallan cerrados por el lector); CF26-005132 cumple; 89 con
    diferencia exacta −(IVA + RE) y CF25-016015 no evaluable (una fila fuera de las listas de D2);
  - Suavinex: los 19 PDF `DOCUMENTO_INCOMPLETO` (la completitud de `suavinex-local` no está demostrada);
  - literalidad 0.2.2: Cofares 0/23, HEFAME 12/17 y Fedefarma 38/91, con todos los fallos explicados (CIF derivado,
    tipo por D1 y evidencias del lector);
  - testigo de la IA: 56 facturas comparables (55 de Fedefarma y 1 de Cofares), número, fecha y total iguales;
  - Alliance: el banco de 179 sigue igual (172 en el contrato y 179 en literalidad).
- **Decisiones pendientes de Pio:** control 5 con la base imponible en HEFAME y Fedefarma; importe de los
  movimientos de Cofares; completitud de Suavinex; D1 y `DERIVADO:LECTOR` en la lista cerrada de la literalidad;
  la bonificación positiva de Fedefarma, que sale CARGO por el signo.

### Documento c3522aac, de RITA, en producción como PIO (READ_ONLY, 2026-11-30)

- **Evidencia:** `C:\ControlFarmacias\carga_abril_mayo\revision_3011\documento_c3522aac.json` (READ_ONLY, con
  SHA256SUMS). Su huella (`f4a047a2a3a0…`) es la del PDF de RITA del espejo (`FACTURES RITA\JUNY 26\3A DESENA`, la
  Cofares 5450053097, movida por Pio el 29/11).
- **Estado en producción:** `farmacia` = PIO, `JULIOL_26/3A_DESENA`, `REVISION` / `DEFECTO_DOCUMENTO`
  (`DocumentoNoAptoManual`), `estado_persistencia` = `PENDIENTE`, 4 ejecuciones `MANUAL_ONE_SHOT` en ERROR (2–4/11).
  **0 facturas, 0 vencimientos, 0 incidencias**; no lo cita ninguna noche y la noche no lo toma (solo `PENDIENTE` o
  `ERROR`).
- **¿Lo cuenta la web como pendiente de PIO? Sí, como PDF de PIO con defecto**, no como pendiente de procesar
  (`Programa_web/web/app/server/contrato.ts`: los documentos se filtran por `farmacia = 'PIO'`; `REVISION` está en
  `LECTURA_CON_DEFECTO`):
  - en Inicio, en «Con defecto» (es 1 de los 35 en `REVISION`);
  - en «Necesita tu atención», como `DOCUMENTOS_DEFECTO` («El PDF necesita revisión manual»);
  - en Facturas, entre los «PDF sin factura».
- **¿Entra en el cashflow? No.** El cashflow de la web lee sus tablas `cf_cashflow_*` (Excel y apuntes) y, para la
  sustitución, solo vencimientos de facturas de PIO; este documento no tiene ninguna factura y ningún apunte lo
  referencia.
- **Propuesta para marcarlo como «documento de otra farmacia» (`PROPUESTA`, sin escribir; decide Pio):**
  - **migración nueva** (número a decidir por Pio; la 43 es «Actualizar ahora» y la 44, `cf_lecturas_ia`):
    - `estado_lectura` admite `OTRA_FARMACIA` (hoy el CHECK no lo permite; tampoco `ultima_clase_fallo`);
    - RPC `cf_marcar_documento_otra_farmacia(documento, motivo)`: solo para un documento **sin facturas** en
      `REVISION`, `PROVEEDOR_NO_SOPORTADO` o `PENDIENTE`; pone `OTRA_FARMACIA`, guarda el motivo en
      `observaciones` y un evento en `historial_facturas` con el estado anterior, el actor y el motivo;
      idempotente; **no borra nada**: la fila, sus ejecuciones y el PDF de Storage se quedan;
    - motivo propuesto para c3522aac: «Cofares 5450053097 de RITA: el PDF se movió el 29/11 a la carpeta de RITA;
      decisión de Pio»;
  - **web:** un grupo propio «De otra farmacia», fuera de «Con defecto» y de «Necesita tu atención»;
  - **noche:** sin cambios; la cola no toma ese estado;
  - **descartado:** cambiar `farmacia` a RITA (RITA sigue bloqueada fuera de Trabajadores y Cashflow, y metería el
    documento en su cola), dejar solo una nota en `observaciones` (la web lo seguiría contando) y borrar (prohibido).

### alliance-local 1.3.3 con autoridad (2026-11-30)

- **Decisión de Pio (2026-11-30), tras dos noches limpias (28 y 29/11):** la 1.3.3 **sustituye** a la 1.3.2 en
  `registro.REGISTRO_ADAPTADORES_LOCALES` (nunca las dos, para evitar `LAYOUT_AMBIGUO`) y la tupla de
  `compositor_automatico` pasa a `("alliance-local", "1.3.3")`, en el mismo commit. El maestro de emisores lleva
  Alliance como `CERTIFICADO` con la 1.3.3. La ruta manual toma la versión del registro: también la 1.3.3.
- **Prueba:** `C:\ControlFarmacias\estrategia_facturas\alliance_133\INFORME_ALLIANCE_133.md` y el banco de 179
  facturas en `test_contrato_banco_alliance.py`, ahora con el motor por defecto: **172 en el contrato y 179 en
  literalidad 0.2.2**; la 1.3.2, con lista explícita, sigue dando 168 y su lista cerrada de 11. Suites: completa,
  histórica.
- **Efecto:** solo en los documentos que se lean desde ese commit (la noche usa el commit subido por Pio). Las
  facturas ya persistidas con la 1.3.2 no se releen; 08005254, que pasa el contrato con la 1.3.3, sigue en producción
  como está (opción C).

### Noches 28→29/11 y 29→30/11 (revisión READ_ONLY, 2026-11-30)

- **Evidencias:** `C:\ControlFarmacias\carga_abril_mayo\revision_3011` (con SHA256SUMS). Informes de las noches en
  `C:\ControlFarmacias\noches_auto\2026-11-28` y `\2026-11-29`, con su sha256 comprobado e igual al de la fila.
- **Noche del 28/11:** REAL, `NOCHE_OK` (22:15:04–22:15:32), commit ae92301, 0 documentos, 0 conciliadas,
  `para_revisar` vacío, cola 0 y POSTCHECK_OK sin filas cambiadas.
- **Noche del 29/11:** REAL, `NOCHE_OK` (22:15:04–22:15:39), commit 06ea9c9, 3 documentos reclamados y los 3
  `PROVEEDOR_NO_SOPORTADO`; 0 conciliadas, `para_revisar` vacío, cola 0 y POSTCHECK_OK (solo las filas de esos 3
  documentos: 3 en `documentos_facturas`, 3 en `normalizacion_ejecuciones` y 6 en `historial_facturas`).
- **Las 3 facturas que Pio subió el 29/11** son esos 3 documentos (cruzados por sha256 con el espejo):
  - `ef16de30` = VN2605-0003814 (MAIG 26/3A) y `fb6e9a1c` = VN2605-0004590 (JUNY 26/3A): reconocidas por
    `fedefarma-local`, sin autoridad;
  - `97c8ac11` = Cofares 5460016872 (MAIG 26/3A, fichero «COFARES VTO 15.6.26»; 31/05/2026, 182,12): reconocida por
    `cofares-local`, sin autoridad;
  - las 3 quedan en `PROVEEDOR_NO_SOPORTADO`, como corresponde: solo `alliance-local` 1.3.2 tiene autoridad.
- **Contrato mínimo en SOMBRA:** todavía no hay informe. `contrato_minimo` = `SOMBRA`, pero ninguna de las dos
  noches persistió un documento Alliance, así que el contrato no se ejecutó (sin `contrato_minimo` en el informe).
- **Los 8 cambios de albarán HEFAME en REVISION** (`CAMBIO_IDENTIDAD`, sincronización del 28/11 a las 21:30; los 7
  albaranes siguen `PENDIENTE` y sin factura HEFAME que los use; **resueltos por R18 el 2026-12-01**, ver «45-D y
  R18 HEFAME»):
  - 6 renumeraciones en Farmatic al formato de HEFAME `41…`: 279444 (Q039885/2026 → 4125946743), 279648
    (4125946743 → 4125928429), 280133 (Q039934/2026 → 4126028343), 280888 (Q039981/2026 → 4126193239), 290502
    (004602001000 → 4128046020) y 292869 (053762101000 → 4128537621);
  - 281274 cambia de proveedor y de número: de HEFAME (3) a SAFA/Alliance (0002) y de 08C31489 a 08C31489A (dos
    filas de cambio). `PENDIENTE`: que Pio confirme en Farmatic si es un albarán de Alliance mal asignado;
  - antes había 14 `CAMBIO_IDENTIDAD` (28/10–11/11, sobre todo SAFA) y 1 `AUSENTE_EN_FARMATIC` (11/11).
- **Estado operativo:** sin locks, claims, NORMALIZANDO ni workers; 0 facturas y 0 documentos en ERROR; flags
  `t|t|f|{PIO}`. Facturas: 92 `CONCILIADA` y 3 `PENDIENTE_CONCILIAR` (08005254 y 08006123, opción C, y HEFAME
  0563834757). Documentos: 27 NORMALIZADA, 209 `PROVEEDOR_NO_SOPORTADO` y 35 REVISION. Albaranes nuevos desde el
  27/11: 85 (`id_contador` 300151–300445).

### FACTURAS-0: fábrica de lectores, Paso 0 diseñado (2026-11-27)

**Solo diseño y una lectura READ_ONLY autorizada por Pio.** Sin código.

- **Estrategia e inventario** (fuera del repositorio, `C:\ControlFarmacias\estrategia_facturas\`):
  - 239 documentos de PIO sin lector o en revisión, de 49 proveedores, por unos 119.000 €/año (`INFERIDO`);
  - 8 proveedores cubren el 80 % del importe y 22 el 95 %.
- **Decisiones de Pio:** en REGLAS_CRITICAS («Extractores locales» y HEFAME):
  - lectores deterministas, nunca IA por la noche;
  - Paso 0 aprobado;
  - RE «No.» de HEFAME al 5,2 %;
  - orden de lectores.
- **Lectura READ_ONLY** (`estrategia_facturas\lectura_ro\documentos.json`; `CONFIRMADO POR LECTURA`):
  - PIO: 27 `NORMALIZADA`, 204 `PROVEEDOR_NO_SOPORTADO` y 35 `REVISION`;
  - los 239 con `DocumentoNoAptoManual`;
  - 238 con PDF en el espejo.
- **HEFAME: 16 documentos `PROVEEDOR_NO_SOPORTADO`**:
  - los 13 del diseño, más 3 importados después: la del 30.09 el 18/11 y las de noviembre el 16/11 y el 24/11;
  - los 22 del inventario inicial atribuían 6 documentos por el nombre del fichero (R13).
- **Diseño del Paso 0** en `pruebas/auditoria_facturas0/DISENO.md`:
  - verificador de literalidad con `pypdf`, independiente del lector;
  - contrato mínimo y migración 42 (propuesta);
  - aviso `PROVEEDOR_SIN_LECTOR` en `para_revisar`;
  - maestro de emisores;
  - implantación en sombra con banco Alliance antes de bloquear.
- **Decisiones de Pio (2026-11-27, segunda tanda):**
  - HEFAME, página 2: 0,01 en lo recalculado y exacto en lo impreso;
  - HEFAME, conciliación: sin ceros a la izquierda, 0 a +4 días, 0,01 por fila y candidato único;
  - redondeo documental `mín(0,01 × filas; 0,50)`;
  - la 42 corrige `tipo_documento` de las facturas existentes, con aviso a la web;
  - **42 = Paso 0 y «Actualizar ahora» = 43.**
- **Paso 0a: verificador de literalidad implementado** (`src/facturas/certificacion/literalidad.py`, pypdf):
  - solo local, sin migración y no enchufado a la noche ni a la persistencia;
  - banco Alliance 1.3.2 (94 PDF, 81 con salida, 179 facturas): **179/179 `LITERALIDAD_OK`**, con 48.835 valores
    literales, 179 derivados por R14 y 0 fallos;
  - 38.700 de 38.700 mutaciones detectadas;
  - límite: el payload contra el PDF de otro documento deja pasar un 7 % de literales cortos o repetidos (falta
    anclar la fila; mejora 0.2.0 pendiente de Pio).

  Detalle en `pruebas/auditoria_facturas0/DISENO.md` §0a; evidencias en
  `C:\ControlFarmacias\estrategia_facturas\banco_literalidad\`.
- **Verificador 0.2.0, aprobado por Pio e implementado:** ancla cada literal a su fila o bloque y exige la fila
  entera del lector en su posición.
  - Banco: 179/179 OK, 0 fallos.
  - Mutaciones: 38.700/38.700 detectadas.
  - Prueba cruzada: baja del 7 % al 2,6 %. Lo que queda es todo el mismo dato impreso en la misma fila de los dos
    PDF, o la cabecera fija de porcentajes. Coincidencias reales: 0. Detalle en DISENO §0b.
- **HEFAME, vía B, primera parte** (`hefame-local` 1.3.0, solo local, sin autoridad, sin migración y sin noche;
  `pruebas/auditoria_hefame/DISENO.md` §4b):
  - el lector aplica H1–H7, el RE al 5,2 % y los controles de la página 2;
  - banco de los 16 documentos `PROVEEDOR_NO_SOPORTADO`: 16 leídos y los tres cuadres OK en todos;
  - literalidad 0.2.0: 12/16 OK. Las 4 de fin de mes fallan solo en el cargo H1, un derivado que aún no está en la
    lista del verificador;
  - simulación de 0563834757: 8 de 9 líneas casan. La 4127750839 (25,01) tiene en Farmatic el mismo número e
    importe con fecha 09.11 (+70 días) y la ventana de 0 a +4 la rechaza: NO CONCILIARÍA. Decisión de Pio.
  - evidencias en `C:\ControlFarmacias\estrategia_facturas\hefame\`, con una lectura READ_ONLY de albaranes a las
    19:27.
- **Suavinex, siguiente lector de la fábrica** (`suavinex-local` 1.0.0, solo local, sin registrar hasta la 1.1.0, sin
  autoridad, sin migración y sin noche; `pruebas/auditoria_suavinex/DISENO.md`):
  - banco del espejo por CIF: 19 PDF y 26 documentos (19 facturas y 7 abonos), con un PDF de 8 documentos y una
    factura duplicada en dos PDF;
  - verdad conocida escrita a mano: **26/26 iguales**; cuadres C1/C2/C3 26/26 (Σ líneas frente a bruto con F0-8);
  - literalidad 0.2.1: 24/26. Fallan 3 filas partidas por pdfium, explicadas;
  - **simulación de la conciliación PENDIENTE:** el encargo llegó a las 20:00, dentro de la franja sin producción;
  - **verificador 0.2.1** (OK de Pio). Bancos repetidos: Alliance 179/179, mutaciones 38.700/38.700, prueba
    cruzada igual, HEFAME 12/16 (cargo H1).
  - evidencias en `C:\ControlFarmacias\estrategia_facturas\suavinex\`.
- **Verificador 0.2.2** (decisión de Pio, 2026-11-28): H1 en la lista cerrada de reglas derivadas, recalculado con
  pypdf desde la fila «Desglose importes pedidos» de la página 1 (DISENO de FACTURAS-0 §0b).
  - HEFAME: **16/16 `LITERALIDAD_OK`** (24 valores H1 `DERIVADO`); 56/56 mutaciones del cargo detectadas.
  - Alliance 179/179, mutaciones 38.700/38.700, prueba cruzada y Suavinex (24/26): sin cambios.
- **Suavinex 1.1.0 y reglas de conciliación** (decisiones de Pio, 2026-11-28, F0-12 a F0-14; DISENO de Suavinex
  §3b y §5, DISENO de HEFAME §4.1 y §4b):
  - `suavinex-local` 1.1.0 recoge la «Su Referencia: O-…» de cada albarán y está **registrado en sombra** en lugar
    de `suavinex-historico-local`, **retirado del código** con su texto fijo de datos personales. Sin autoridad y con
    la completitud fallando cerrado;
  - banco con la 1.1.0: 26/26 iguales a la verdad; literalidad 24/26, como antes; las 22 referencias, `LITERAL`;
  - **la «Su Referencia» es el pedido de la farmacia**, no el albarán: se repite entre facturas;
  - simulación READ_ONLY (captura de las 08:47) con las reglas nuevas:
    - Suavinex: **11 facturas conciliarían** (antes 8); no conciliarían 0702629217, 0702654770 y el abono
      0722610593;
    - HEFAME, con los formatos `0…01nnn` y `/001`: 54/87 líneas casan (antes 46), **2/16 facturas conciliarían**;
  - CSV para revisar en Farmatic las 33 líneas HEFAME sin casar:
    `C:\ControlFarmacias\estrategia_facturas\hefame\revision_farmatic_hefame_2811.csv`;
  - las reglas nuevas están `NO IMPLEMENTADO` en la conciliación productiva;
  - script de FEDICOM-0 corregido (fuera del repositorio): suma los tramos del mismo tipo y omite los tipos a cero;
    con los datos ya extraídos, 7/7 facturas con los impuestos iguales (antes 2/7).
- **Regla de referencia de Suavinex confirmada por Pio (2026-11-28):** la `O-…` casa solo con importe dentro de 0,05
  y candidato único, y nunca da `DIFERENCIA`.
- **Paso 0b implementado en local, migración 42 SIN DESPLEGAR** (orden de Pio, 2026-11-28; DISENO de FACTURAS-0 §0c;
  `CONFIRMADO POR TEST`):
  - **contrato mínimo** `certificacion/contrato.py` 1.0.0, **maestro de emisores** (26 CIF; Alliance `CERTIFICADO`,
    los lectores registrados `SOMBRA`, el resto `SIN_LECTOR`) e **identificador de emisor**
    (`certificacion/emisor.py`, solo CIF de personas jurídicas);
  - **enchufe** en `persistir_documento_automatico` y en la noche, con `cf_configuracion.contrato_minimo`
    (`APAGADO`, `SOMBRA` o `BLOQUEANTE`) y `aviso_proveedor_sin_lector`. Sin la 42, o con las marcas como nacen
    (`APAGADO` y `false`), nada cambia;
  - **migración 42 + rollback + `desplegar_42.py`**, ensayados en PostgreSQL 17 con la imitación del `postgres` de
    Supabase (32 tests):
    - la RPC escribe `proveedor_cif`, `FACTURA_DUPLICADO` → `FACTURA` y `origen_importe`;
    - con `BLOQUEANTE` rechaza `CUADRE_FISCAL_FALLIDO`;
    - la 42 corrige la columna `tipo_documento` de las facturas ya persistidas, con historial;
    - el rollback vuelve al esquema 41;
  - **banco Alliance 1.3.2:** 168/179 cumplen. Las **11 rechazadas** son todas `TOTAL_DOCUMENTAL_NO_EXPLICADO` con
    causa explicada: PACTO COMERCIAL o RAPPEL MENSUAL solo en el resumen fiscal, o filas no promovidas. **08005254
    falla por el PACTO COMERCIAL.** Evidencias en `C:\ControlFarmacias\estrategia_facturas\contrato_42\`;
  - **`hefame-local` 1.3.0 registrado en sombra:** el puente lo compara sin errores y sin autoridad.
- **42-D (2026-11-28, confirmación explícita de Pio; evidencias `C:\ControlFarmacias\evidencias_42\`,
  `SHA256SUMS.txt`; `CONFIRMADO POR LECTURA`):**
  - preflight READ_ONLY `PREFLIGHT_42_OK` (7/7) y preflight del 2AT `PREFLIGHT_OK`, con los flags apagados por Pio;
  - suite histórica en verde sobre el árbol desplegado (162), exigida por la barrera;
  - `desplegar_42.py` (de83ac0, SHA LF `cd6aa7b0…`) **APLICADA** una sola vez: 7/7 y 5/5. No se vuelve a ejecutar;
  - **postcheck por fila `POSTCHECK_42_OK`:** las 91 facturas Alliance previstas (89 `CONCILIADA` y 2
    `PENDIENTE_CONCILIAR`) pasan de `OTRO` a `FACTURA`, y en ellas solo cambian `tipo_documento` y `updated_at`;
    importes, estados, conciliaciones, detalles, albaranes, vencimientos y demás tablas, idénticos por fila; 91 filas
    nuevas de historial `TIPO_DOCUMENTO_CORREGIDO_42`; marcas `APAGADO` y `false`; ACL del núcleo sin cambios;
  - la rectificativa de condiciones comerciales de Cofares sigue en `OTRO`;
  - aviso a la web entregado por Pio;
  - **Pio encendió los flags y puso `contrato_minimo = SOMBRA`** (comprobado READ_ONLY a las 14:38 UTC:
    `t|t|f|{PIO}`, `SOMBRA`, aviso `false`).
- **Fallo cerrado del contrato (decisión de Pio, 2026-11-28; `CONFIRMADO POR TEST`):** con `BLOQUEANTE` configurado
  en las puertas de la noche, una detección del modo fallida, ausente, desconocida o distinta para la noche
  (`CONTRATO_MINIMO_NO_DETERMINABLE`) antes de reclamar, o tras una persistencia que no llega a la RPC. Nunca vuelve a
  `APAGADO` en silencio.
- **Identificador de emisor 1.1.0** (orden de Pio, 2026-11-28; `listas_2811\emisor_110_sin_cif.json`): con
  separadores y más allá de la página 1. De los 150 PDF sin CIF del espejo se identifican 69 (55 Fedefarma, 8
  Beiersdorf…), todos en la página 1; **quedan 81** (HEFAME 24 y Cofares 22, entre otros), que no llevan el CIF del
  emisor en la capa de texto de ninguna página. `aviso_proveedor_sin_lector` sigue en `false`.
- **`alliance-local` 1.3.3 fuera del registro y sin autoridad (decisión de Pio, 2026-11-28; `CONFIRMADO POR TEST` y
  `CONFIRMADO POR MEDICIÓN`; evidencias en `C:\ControlFarmacias\estrategia_facturas\alliance_133\`):**
  - repetición fuera de línea 1.3.2 → 1.3.3 sobre los 94 PDF (179 facturas): 1.020 diferencias esperadas en las 6
    facturas con PACTO COMERCIAL o RAPPEL MENSUAL, y 34 más que son solo la renumeración (`orden`) de los movimientos
    posteriores en esas mismas 6;
  - contrato: 168 → **172/179** (pasan 08005254, 08016545, 08013786 y 08002532; 08001115 y 08010973 quedan por sus
    filas no promovidas, 1,82 y 478,80); literalidad 0.2.2: 179/179;
  - la tupla de autoridad sigue en 1.3.2.
- **Emisor por reconocimiento del lector** (`listas_2811\emisor_por_lector_81.json`): de los 81 sin CIF por texto,
  `cofares-local` reconoce 23 (Cofares, sin CIF en el maestro: proveedor identificado, CIF no); los 58 restantes no
  los reconoce ningún lector (HEFAME 24 con un formato que el 1.3.0 no reconoce, SISFARMA 7, CINFA 6, NEO 4, ISDIN 3
  y otros). `aviso_proveedor_sin_lector` sigue en `false`.
- **Primer intento de la 1.3.3 «en sombra» (misma tarde): parado, como ordenó Pio.** El registro elige un solo lector
  por contenido y un segundo Alliance empataría con el 1.3.2 (`LAYOUT_AMBIGUO`) también en la ruta con autoridad; de
  ahí la 1.3.3 fuera del registro y la repetición versión contra versión.
- **`cofares-local` 2.2.0, sin autoridad (decisión de Pio, 2026-11-29; `CONFIRMADO POR TEST` y `CONFIRMADO POR
  MEDICIÓN`; evidencias en `C:\ControlFarmacias\estrategia_facturas\cofares_220\`):**
  - «Resumen de Suministros» es el título de las 15 facturas de mercancía. Las 9 que la 2.1.0 no leía son el mismo
    formato sin `TOTAL DEVOLUCIONES` (y dos sin los cargos de servicio), y la 2.1.0 salía con `StopIteration`;
  - repetición 2.1.0 → 2.2.0 sobre los 23 PDF de Cofares del espejo: **solo cambian esos 9**; los otros 14, iguales
    campo a campo. Los 9 cuadran sin las líneas ausentes (`COFARES_LINEAS_AUSENTES_VALOR_CERO`) y salen completos;
  - 5450053097 es de otra cuenta de cliente: **es de RITA** (Pio, 2026-11-29; el PDF se movió ese día de
    `FACTURES PIO\JULIOL 26\3A DESENA` a la carpeta de RITA). Se lee, pero la barrera de farmacia la rechaza para
    PIO antes de persistir. En producción sigue el documento `c3522aac…` como PIO, en `REVISION` /
    `PENDIENTE` y sin factura (READ_ONLY del 29/11); la noche no lo toma (la cola solo coge `PENDIENTE` o `ERROR`)
    y el PDF está en Storage. **Qué hacer con él: decisión de Pio pendiente para el lunes; no se toca;**
  - efecto en la noche: un Cofares nuevo sin esas líneas ya no cae como `EXTRACCION_LOCAL_ERROR` (defecto, a
    `REVISION`), sino como Cofares sin autoridad (`PROVEEDOR_NO_SOPORTADO`), igual que los que ya se leían;
  - contrato y literalidad 0.2.2 **no evaluables** en Cofares: `adaptar_resultado_local` solo admite `alliance-local`
    (`ADAPTADOR_MULTIFACTURA_NO_CERTIFICADO`); hace falta un normalizador Cofares, que decide Pio.
- **Maestro de emisores 1.1.0 (orden de Pio, 2026-11-29):** `A80904576` (Cofares, `cofares-local` en SOMBRA),
  comprobado en la imagen de la página 1 de la 5450054269; `F30004444` (HEFAME) ya estaba, comprobado en la
  0563820041. Con él, los 23 PDF de Cofares de los 81 sin CIF por texto pasan a
  `IDENTIFICADO_POR_LECTOR`. El CIF de
  Cofares no está en la capa de texto: el contrato seguiría dando `CIF_EMISOR_NO_CERTIFICADO` (`SIN_CIF`).
- **Contrato mínimo 1.1.0 (orden de Pio, 2026-11-29; `CONFIRMADO POR TEST`):** sexto control
  `DESTINATARIO_NO_ES_PIO`, con la regla de la barrera de farmacia. Banco Alliance sin cambios (172/179 con la
  1.3.3, 168 con la 1.3.2: las 179 tienen PIO de destinatario); la 5450053097 de Cofares sale rechazada. En la
  noche ya filtraba la autorización de segmentos por farmacia; el contrato lo comprueba también.
- **Tests con PDF del espejo (orden de Pio, 2026-11-29; `CONFIRMADO POR TEST`):** `tests/espejo_local.py`. Se
  saltan solo si falta el espejo entero (ni `FACTURES PIO` ni `FACTURES RITA`); con el espejo presente, un PDF que
  no aparece hace FALLAR el test. La búsqueda por sha cubre `FACTURES PIO` y `FACTURES RITA` (solo lectura). En
  `test_cofares_220.py` la 5450054436 y la 5450053097 tienen preparaciones separadas. El banco Alliance del contrato
  sigue recorriendo solo `FACTURES PIO`.
- **`fedefarma-local` 1.3.0 (orden de Pio, 2026-11-29, tarde; sin autoridad; `CONFIRMADO POR TEST`; evidencias en
  `C:\ControlFarmacias\estrategia_facturas\fedefarma_130\`):**
  - arregla las 4 causas (C1 dos páginas, C2 sin abonaments, C3 `-NVE` y C4 serie CF), aplica la retención del
    capital social y da un código propio cuando falta un elemento obligatorio;
  - **repetición 1.2.0 → 1.3.0 sobre los 58 PDF:**
    - los 30 que ya trataba salen iguales;
    - de los 28 que caían, 27 se leen completos y 1 falla cerrado (VN2605-0001387-NVE, a cero);
    - el banco de las 56 lecturas de la IA coincide 56 de 56;
  - contrato y literalidad no evaluables (normalizador multifactura solo para Alliance);
  - la versión es la 1.3.0 y no la «1.1.0» que pidió Pio, porque la vigente ya era la 1.2.0.
  - **Los 25 PDF que no reconoce** (`fedefarma_130\NO_RECONOCIDOS.md`, solo análisis):
    - son 25 facturas de Fedefarma, sin extractos ni albaranes;
    - 13 son copias de facturas ya leídas en otro PDF;
    - 12 PDF traen 11 facturas nuevas: 10 se leerían si el reconocimiento admitiera decenas sin abonaments, y la
      VN2605-0006519, en castellano, es de otra titular y falla cerrada;
    - VN2605-0003814 y VN2605-0004590 no están en ningún PDF del espejo.
- **`fedefarma-local` 1.3.1 (orden de Pio, 2026-11-29, tarde; sin autoridad; `CONFIRMADO POR TEST`; evidencias en
  `C:\ControlFarmacias\estrategia_facturas\fedefarma_131\`):**
  - reconoce la decena sin abonaments y la factura suelta, y lee las variantes de servicio (sin fecha de impresión;
    en dos páginas con TOTFACT);
  - **sobre los 60 PDF:**
    - los 33 que ya se leían salen iguales;
    - 25 más se leen con todos sus controles OK, entre ellos VN2605-0003814 y VN2605-0004590;
    - la VN2605-0006519 (otra titular) y una copia incompleta fallan cerrado;
  - **92 lecturas de 79 facturas distintas, con 13 copias.** La deduplicación la hace la identidad económica de la
    RPC (confirmado por Pio). Demostrarla con las 13 copias, con el normalizador genérico, es condición para la
    autoridad.
- **Normalizador genérico y `DERIVADO:LECTOR` (orden de Pio, 2026-11-29; `PROPUESTA`, solo diseño):**
  `pruebas/auditoria_normalizador/DISENO.md`, para construirlo el lunes.
  - Lista cerrada de pares lector–versión: Cofares 2.2.0, HEFAME 1.3.0, Suavinex 1.1.0 y Fedefarma 1.3.0.
  - Misma salida que `adaptar_resultado_local`, que no se toca.
  - Contrato 1.2.0 con `DERIVADO:LECTOR`.
  - Decisiones pendientes de Pio: tipo y sentido por lector (D1–D4). Sin el sentido, el control 5 del contrato da
    `TOTAL_DOCUMENTAL_NO_EVALUABLE`.
- **Lector genérico con IA (orden de Pio, 2026-11-29; `PROPUESTA`, solo diseño):** `pruebas/auditoria_generico/DISENO.md`.
  - **Medición v2 aceptada** (`C:\ControlFarmacias\estrategia_facturas\generico\INFORME_MEDICION.md`): 268 de 296
    facturas AUTO_OK (90,5 %) y 0 AUTO_OK falsos en las 223 con verdad.
    - Alliance: 179 de 179, iguales al lector 1.3.2.
    - Fedefarma: 56 de 58.
    - HEFAME antiguo: 17 de 24, con `DERIVADO:TIPO`.
  - **Decisiones de Pio** (29/11, tarde; en REGLAS_CRITICAS):
    - N = 5 y K = 12;
    - de lunes a viernes a las 10:30 y a las 16:00, con un tope de 20 PDF o 120 páginas y `claude -p` sin API;
    - staging en local durante la sombra y migración 44 después de la 43;
    - promoción automática de las AUTO_OK no aprobada: se decide tras dos semanas de sombra con 0 falsos;
    - las facturas de otra titular fallan cerradas y van a una lista;
    - la retención de Fedefarma CF queda pendiente del concepto que diga Pio.
  - **Banco de regresión saneado:** las 296 lecturas y las 56 de Fedefarma, sin NIF ni nombres
    (`C:\ControlFarmacias\estrategia_facturas\generico\banco_regresion\`). Reproduce `validacion_v2.json` con 0
    diferencias.
  - **Base de Fedefarma frente a Fedicom:** 18 de 19 iguales en fecha, total, base total y base por tipo.
    - La CF26-005132 solo difiere en la base por tipo: Fedicom registra la retención como un tramo al −19 %.
    - 0 AUTO_OK falsos.
    - Fedicom no cuadra por dentro en 4 facturas (lista en `INFORME_MEDICION.md` §A).
  - **Validadores v2 en `src/facturas/certificacion/validadores_ia.py` 2.1.0 (orden de Pio, 29/11, noche):** funciones
    puras, sin conectar a nada. Sobre el banco saneado dan el mismo resultado que `validacion_v2.json`: 268 AUTO_OK y las
    mismas causas factura a factura (`tests/facturas/certificacion/test_validadores_ia_banco.py`, que lee el banco por
    sha256 y falla si falta). La retención de Fedefarma CF solo se aplica si la lectura la trae transcrita; la
    CF26-005132 del banco no la trae y sigue en REVISION.
    La 2.1.0 contrasta la clasificación del destinatario con su NIF (si discrepan, REVISION) y da
    `OK_VENCIMIENTO_COMUN` en lugar de `OK_R14` a los vencimientos comunes; el banco sigue en 268 y mismas causas.
  - **Sin conexión a la noche, a la persistencia ni a ninguna tarea; sin migración ni tarea programada.**
- **Listas para Pio (fuera del repositorio, `C:\ControlFarmacias\estrategia_facturas\listas_2811\`):** tipos de pedido
  Alliance no promovidos (7 tipos, 29 filas) y emisores nuevos (30 CIF fuera del maestro en 97 PDF, 35 ambiguos, 150
  sin CIF y 16 sin texto).
- **Pendientes de Pio:**
  - cuándo encender `aviso_proveedor_sin_lector` (antes, completar el maestro);
  - los dos huecos del lector Alliance que ve el contrato: PACTO COMERCIAL y RAPPEL MENSUAL del resumen sin
    movimiento, y filas con tipo de pedido no certificado. Sin decidirlos, `BLOQUEANTE` pararía esas 11 Alliance;
  - el albarán 4127750839;
  - revisar en Farmatic las 33 líneas del CSV de HEFAME.

### PERMISOS-1: permisos de Claude Code (2026-11-27)

- **Decisiones de Pio sobre `C:\ControlFarmacias\permisos_0\INFORME_PERMISOS_0.md`**, aplicadas con su OK para
  tocar `.claude/`. El detalle vigente está en REGLAS_CRITICAS, «Seguridad y operación» e «Hito SUITE».
- **`settings.json`:**
  - deny de `git push`/`reset` en todas las formas, de los cmdlets que cambian tareas programadas, de las URL de
    Supabase, de todo `logs/` y de `find -delete/-exec` y `grep` recursivo;
  - ask de `rm -rf` y `Remove-Item -Recurse`;
  - allow de lectura, git de lectura y `add`, pytest con `--basetemp` y `Edit` en el repositorio;
  - hook `Notification` (`notificar.ps1`).
- **Hooks:**
  - `barreras_agentes.py`: `barrera_permisos_1` como segunda capa de esas deny;
  - `estado_git.py`: histórica solo por rutas, sin regla semanal; `REGLAS_DE_PROCESO = {T2}`; marcas de suite en
    curso.
- **Suite en curso:** `registro_suite.py` y `tests/conftest.py` marcan la suite; `consultar_suite.py` responde
  `EN_CURSO` y el revisor (`revisor-reglas.md`) marca T2 `INCONCLUSO`.
- `*supabase.co*` se aplica como `*.supabase.co*`, con el punto de la orden de Pio. Sin él, la deny casaba con el
  módulo `src.facturas.runtime_supabase.compositor_manual`.
- **`PENDIENTE` (hito, decisión de Pio):** los scripts READ_ONLY de producción **no** se permiten por ruta exacta.
  Antes tienen que conectarse con `cf_lectura` en lugar de `postgres` + `SET TRANSACTION READ ONLY`, para poder
  permitirlos sin preguntar.
- **Incidente:** durante la edición, `barreras_agentes.py` quedó un momento sin importar (uso antes que definición),
  con todo bloqueado por fallo cerrado. Pio lo restauró con `git restore` y se rehízo con definiciones primero,
  comprobando la importación tras cada edición.

### 41-D: migración 41 de Trabajadores desplegada en producción (2026-11-26)

- **§3 de DISENO_41 aprobado entero por Pio**: sus concreciones pasan a `DECISIÓN DE PIO`. Push de Pio de 346db16 y
  flags apagados por Pio.
- **Preflight READ_ONLY** (16:04 UTC): proyecto `vklaiuytvegkelgyspxc`, `transaction_read_only = on`; puerta git
  abierta (HEAD = origin = remoto = 346db16); SHA256 LF de la 41 igual en local, en el commit y en el plan
  (`d338ce49…24b3`); 7/7 precondiciones de `desplegar_41`; 67 guardias semanales y 22 de festivo, ninguna de PIO o
  RITA sin persona; historial de Trabajadores, 10664 filas; sin claims, locks, NORMALIZANDO, workers ni noche en curso;
  huella por fila de las 42 tablas de `public`.
- **Suite histórica** sobre 346db16: 153 passed.
- **`desplegar_41` APLICADA** una sola vez (16:13 UTC, confirmación explícita de Pio): 7/7 precondiciones y 5/5
  postcondiciones. La barrera no pidió repetir ninguna suite. **No se vuelve a ejecutar.**
- **Postcheck por fila (READ_ONLY):** las 42 tablas sin una fila distinta y ninguna nueva (las dos de guardias,
  comparadas sin `estado`, también en `updated_at`); historial sin filas nuevas; las 67 + 22 guardias `CONFIRMADO`;
  `estado` `text not null default 'CONFIRMADO'` con su check; retirados `guardias_semana_guardia_obligatoria` y
  `guardias_festivo_persona_obligatoria`, presentes los de `OTRA`; triggers, políticas, RLS, propietario `postgres` y
  ACL de tabla sin cambios, sin ACL de columna; `cf_trabajadores_web` lee, inserta y actualiza `estado` y `cf_lectura`
  solo lo lee. Flags y módulos sin cambios.
- **Flags encendidos por Pio**, comprobados READ_ONLY: `t|t|f|{PIO}`.
- Ensayos y rollbacks de la 41 en `SUITE_HISTORICA`. Aviso a la web entregado a Pio en el chat: persona nula en PIO y
  RITA, columna `estado` con default `CONFIRMADO` y nombres reales de los checks retirados.
- Evidencias con SHA256SUMS en `C:\ControlFarmacias\evidencias_41` (plan, preflight, despliegue, postcheck y flags).

### TA4-2: migración 41 de Trabajadores, guardias por asignar y estado, solo local (2026-11-26)

- **Petición de la web TA4-2, DECISIÓN DE PIO del 2026-11-26.** Numeración: TA4-2 = 41 y «Actualizar ahora» = 42
  (actualizada en los diseños de «Actualizar ahora», R21 y H7b, en REGLAS_CRITICAS y aquí; la autorización A4 para
  nombrar el rol del sistema se reconfirma con Pio al implementar la 42).
- **Migración 41** (`sql/migrations/41_cf_trabajadores_guardias_estado.sql` y su rollback; exige la 40). Diseño en
  `pruebas/auditoria_trab/DISENO_41.md`.
  - `OTRA` sigue sin persona; PIO y RITA admiten la persona nula: se retiran `guardias_semana_guardia_obligatoria`
    y `guardias_festivo_persona_obligatoria` (nombres comprobados READ_ONLY en producción).
  - Columna `estado` (`PLANIFICADO` | `CONFIRMADO`, `NOT NULL`, default `CONFIRMADO`): las filas existentes quedan
    `CONFIRMADO` sin reescribirse.
  - Sin privilegios nuevos: los de tabla de la 34 cubren la columna para la web y `cf_lectura`. No nombra el rol del
    sistema.
  - Rollback al esquema 40 que falla cerrado con guardias por asignar o `PLANIFICADO`, también anuladas.
- **`pruebas/auditoria_trab/desplegar_41.py`:** 7 precondiciones y 5 postcondiciones, ensayado con la imitación del
  `postgres` de Supabase.
- **Tests:** `test_integracion_pg17_41_trabajadores.py` (28), con las plantillas «41» y «41_rollback» de
  `pg17_local`.
- **Producción, READ_ONLY** (`C:\ControlFarmacias\evidencias_41\guardias_pre_diseno.json`): 67 guardias semanales y 22
  de festivo, ninguna de PIO o RITA sin persona; flags encendidos.
- DISENO_41 §3, aprobado por Pio en el 41-D:
  - el default `CONFIRMADO` para las altas nuevas;
  - apoyo del sábado con la guardia por asignar;
  - transiciones libres entre los dos estados;
  - el rollback cuenta también las anuladas.
- Desplegada en el 41-D (arriba). Plan en `C:\ControlFarmacias\evidencias_41\PLAN_41_D.md`.
- **Esquema de Cashflow para la web** (`docs/web/ESQUEMA_CASHFLOW.md`): completado con el `EXECUTE` de
  `cf_cashflow_farmacia_habilitada` y los errores `FECHA_AUSENTE` y `MOTIVO_ANULACION_AUSENTE`.

### 40-D: migración 40 de previsión de Cashflow desplegada en producción (2026-11-26)

- **§7 de H7b aprobado entero por Pio**: sus concreciones pasan a `DECISIÓN DE PIO`. Push de Pio de 06d8d50 y flags
  apagados por Pio.
- **Preflight READ_ONLY** (10:14 UTC): proyecto `vklaiuytvegkelgyspxc`, `transaction_read_only = on`; puerta git
  abierta (HEAD = origin = remoto = 06d8d50); SHA256 LF de la 40 igual en local, en el commit y en el plan
  (`459b0c31…0b7878`); 7/7 precondiciones de `desplegar_40`; ni las funciones nuevas ni el rol existían; sin claims,
  locks, NORMALIZANDO, workers ni noche en curso; importación de Cashflow vigente OK (5152 importes); última decena con
  saldo de bancos de PIO, 11–20/11; huella por fila de las 38 tablas de `public`.
- **Suite histórica** sobre 06d8d50: 145 passed.
- **`desplegar_40` APLICADA** una sola vez (10:20 UTC, confirmación explícita de Pio): 7/7 precondiciones y 5/5
  postcondiciones. La barrera no pidió repetir ninguna suite. **No se vuelve a ejecutar.**
- **Postcheck por fila (READ_ONLY):** las 38 tablas existentes, sin una fila distinta; solo aparecen las 4 de la 40,
  vacías; 14 funciones de `postgres`, 14 políticas, 14 triggers y RLS en las 4. ACL de lo nuevo: solo
  `cf_cashflow_web` (lo previsto) y `cf_lectura` (`SELECT` de las 4 y `EXECUTE` de las dos funciones de lectura, ninguna
  security definer). La web no lee facturas, vencimientos, albaranes ni lo importado. El rol: `LOGIN`, 5 conexiones,
  60 s, sin atributos ni pertenencias; su único miembro es `postgres` por la concesión automática de PostgreSQL 16 a
  quien crea el rol, sin `INHERIT` ni `SET`. Flags y módulos sin cambios.
- **Contraseña** fijada por Pio con SCRAM, fuera del repositorio. **Prueba de acceso** en la terminal de Pio con
  «RE Cobro TPV»: `ACCESO_OK` (alta y anulación con autor e historial, deshechas; categoría inexistente
  `CATEGORIA_FUERA_DE_PLANTILLA`; sin autor `AUTOR_AUSENTE`; `DELETE`, cambio de importe, lectura de importes, saldos,
  facturas y vencimientos y escritura de importaciones, historial y la RPC de importación rechazados con `42501`). Las
  4 tablas siguen vacías; la secuencia del historial avanzó a 2.
- **Flags encendidos por Pio**, comprobados READ_ONLY: `t|t|f|{PIO}`.
- **Excepción de RITA en los apuntes de Cashflow en vigor** desde el 40-D; `farmacias_habilitadas` sigue `{PIO}`.
- Ensayos y rollbacks de la 40 en `SUITE_HISTORICA`. Esquema para la web, con el nombre del rol `cf_cashflow_web` y
  sin credenciales, en `docs/web/ESQUEMA_CASHFLOW.md`.
- Evidencias con SHA256SUMS en `C:\ControlFarmacias\evidencias_40_d` (plan, preflight, despliegue, postcheck,
  pertenencias del rol y flags).

### H7b: migración 40 de previsión de Cashflow, solo local (2026-11-26)

- **OK de Pio al diseño H7b corregido** (d1a0aae + 832970c) y orden de implementar la 40. Diseño:
  `pruebas/auditoria_h7b/DISENO.md`; las concreciones de la implementación están en su §7, como `PROPUESTA`
  (aprobadas después por Pio; ver 40-D).
- **Migración 40** (`sql/migrations/40_cf_cashflow_prevision.sql` y su rollback; exige la 39):
  - `cf_cashflow_conceptos`, `cf_cashflow_recurrentes`, `cf_cashflow_apuntes` y `cf_cashflow_apuntes_historial`;
  - triggers de alta, solo anular e historial; la función de ocurrencias;
  - el rol `cf_cashflow_web`, sin contraseña;
  - la RLS del módulo `CASHFLOW` (PIO y RITA) y `SELECT` de `cf_lectura`.

  Nombra el rol del sistema solo en la 40 y su rollback (autorización de Pio).
- **Scripts:** `pruebas/auditoria_h7b/desplegar_40.py` (7 precondiciones y 5 postcondiciones) y
  `pruebas/auditoria_h7b/probar_acceso_cf_cashflow_web.py`.
- **Tests:** `test_integracion_pg17_40_prevision.py` (64), con:
  - el rollback al esquema 39, la idempotencia y cada validación;
  - las ocurrencias, la sustitución, la RLS y los privilegios;
  - el ensayo de `desplegar_40` con la imitación del `postgres` de Supabase y el rechazo de un SQL distinto del
    commit;
  - la prueba de acceso contra PostgreSQL 17 local.

  Las plantillas «40» y «40_rollback» están en `pg17_local`.
- **Noche y series:** `TABLAS_CASHFLOW` incluye las cuatro tablas nuevas. Se informan aparte y solo se leen si
  existen.
- `PENDIENTE` (con confirmación de Pio): el 40-D (**hecho el 2026-11-26**, ver su sección).
  - Primero, push de Pio, flags apagados y preflight READ_ONLY.
  - Después, `desplegar_40` una sola vez y el postcheck por fila.
  - Por último, la contraseña SCRAM de Pio, la prueba de acceso y los flags encendidos.

  Plan: `C:\ControlFarmacias\evidencias_40_d\PLAN_40_D.md`. Tras el 40-D:
  - los ensayos de la 40 pasan a `SUITE_HISTORICA`;
  - se informa a la web del rol `cf_cashflow_web`, sin credenciales;
  - se completa `docs/web/ESQUEMA_CASHFLOW.md`.

### Noche 25→26/11 y devoluciones Alliance sin reservar (READ_ONLY, 2026-11-26)

- **Noche REAL 25→26/11 (revisión READ_ONLY, `C:\ControlFarmacias\carga_abril_mayo\revision_2611`, con
  SHA256SUMS):**
  - `NOCHE_OK`, 22:15–22:15, commit 832970c, 0 conciliadas, `para_revisar` vacío, sin motivo de parada, cola 0.
  - Alliance: 89 CONCILIADA hasta el 20/11. Pendientes, sin cambios, 08005254 y 08006123 (opción C).
  - Sincronización a las 21:30: 38 albaranes (24–25/11, `id_contador` 299810–299976), 0 cambios, 0 documentos nuevos.
  - Cashflow: no hay importación del 25/11; sigue vigente la del 24/11. Sin comprobar si el Excel no cambió.
  - Sin locks, claims, NORMALIZANDO ni ERROR. Flags `t|t|f|{PIO}`, R20 y R21 `true`.
- **Devoluciones Alliance sin reservar desde el 20/05:** informe en
  `C:\ControlFarmacias\carga_abril_mayo\devoluciones_2511`, ampliado el 26/11. Ninguna devolución Alliance negativa
  está reservada: la conciliación no enlaza los ABONOS AGRUPADOS con los albaranes internos de Farmatic.
  DECISIONES DE PIO del 2026-11-26:
  - **R006421/2026 (−530,06): explicada.** Alliance anuló la venta y no la cobró; no se espera abono.
  - **SAFA CADUCITATS (2, −87,52):** compensadas con producto; el proveedor está dado de baja.
  - **SAFA (127, −5.183,99):** cubiertas en total por los ABONOS AGRUPADOS (−5.307,35, 123 € a favor).
    `PENDIENTE`: diseñar la regla de enlace.
  - **ECO360 (34, −845,70):** `PENDIENTE`, Pio pide a Alliance el extracto de abonos. Las facturas PLATAFORMA 360 no
    traen ningún abono. Los 41 ABONOS AGRUPADOS van en las facturas NORMAL ACÚSTICO. Ninguna factura trae el texto
    ECO360. Los abonos ECOCEUTICS anulan cargos ECOCEUTICS del mismo importe.
- **Criterio H8-6, petición de la web:** las devoluciones Alliance sin reservar se identifican así:
  - albaranes de PIO con fecha ≥ 2026-05-20 e `importe_puc < 0`;
  - `proveedor` en `1.- SAFA`, `6- PLATAF. ECO360 AH` o `SAFA CADUCITATS I DEVOLUCIONS`, que equivale a
    `ltrim(btrim(id_proveedor), '0')` en 2, 154 o 143;
  - sin fila en `conciliacion_albaranes_reservados` con el mismo `albaran_farmacia` y `albaran_id_contador`;
  - son recientes las de fecha posterior a la última factura Alliance cargada.

  El patrón del número no filtra. Recuento del 26/11:

  | Tipo | N.º | PUC |
  |---|---|---|
  | SAFA | 125 | −5.101,42 |
  | SAFA recientes | 2 | −82,57 |
  | ECO360 | 34 | −845,70 |
  | SAFA CADUCITATS | 2 | −87,52 |
  | Total | 163 | −6.117,21 |

  Los 177 de la web serían los 161 negativos hasta el 20/11 más 16 de SAFA a 0,00; es una inferencia. La reserva ya
  está en la lista cerrada de `cf_lectura` (`pruebas/auditoria_2bn/DISENO.md`); comprobado en producción
  READ_ONLY. En producción, `public.albaranes` no tiene `id_proveedor_comparable` ni `numero_base`.
- **25 cargos Alliance positivos sin número en ningún PDF:** no indican que falte un PDF.
  - Las 3 facturas habituales (NORMAL ACÚSTICO, PLATAFORMA 360 y ECOCEUTICS) están cargadas en todas las decenas
    del 20/05 al 20/11.
  - No hay ningún documento sin factura que mencione Alliance.
  - De los 25:
    - 11 son internos positivos de Farmatic;
    - 4 llevan una «A» final, y el número sin la «A» está en un PDF (08006123, 08009718 y 08012619);
    - 7 tienen un formato que no es de Alliance;
    - 3 son del 20/11 y no están en las facturas de esa fecha: probablemente vayan en la del 30/11.

### 39-D: R21 desplegada en producción y 2BP de las 15 pendientes (2026-11-25)

- **Push y flags (Pio):** push de f88bec6 y flags apagados antes del preflight.
- **Preflight READ_ONLY (`C:\ControlFarmacias\evidencias_39_d`, con SHA256SUMS):** 5/5 precondiciones, puerta git
  abierta, SHA LF de la 39 en local = en el commit (`91de9ace…f5de`), flags `f|f|f|{PIO}`, sin locks ni claims,
  huella por fila de las 38 tablas de `public`.
- **Despliegue (confirmación explícita de Pio, una sola vez):** la barrera `despliegue_sin_historica` bloqueó la
  primera llamada a `desplegar_39`; Pio autorizó repetir la histórica sobre f88bec6 (139 passed) y el despliegue dio
  **APLICADA** (5 precondiciones y 3 postcondiciones). `desplegar_39` no se vuelve a ejecutar.
- **Postcheck por fila (READ_ONLY):** de las 38 tablas solo cambia `cf_configuracion`, y sin la columna nueva su huella
  es la del preflight; `cf_linea_r17_valida` con texto nuevo y la misma ACL, propietario postgres, sin SECURITY DEFINER
  ni otros beneficiarios; la RPC de persistencia sin cambios; `conciliacion_r21` booleana, NOT NULL, default `false`.
- **Marca:** Pio encendió `conciliacion_r21`; comprobado READ_ONLY (R20 y R21 `true`; el código la detecta).
- **2BP (`C:\ControlFarmacias\carga_abril_mayo\2bp_2511`, con SHA256SUMS):** plan READ_ONLY 15/15 CONCILIADA, con
  08005707 primera y una línea R21; tanda 01 (5) y tanda 02 (10) **TANDA_OK** con POSTCHECK_OK. 08005707 CONCILIADA
  con diferencia 0,02 y 3 detalles R21 (272819 exacto, 272818 interno de la misma recepción, 299725 letra final sin
  recepción y del mismo día; suma 688,13); ninguna otra factura usa R21. Diferencias de −0,03 a 0,04.
- **Postcheck final (READ_ONLY):** 92 CONCILIADA y 3 PENDIENTE_CONCILIAR no aptas (08005254 y 0563834757
  `TOTAL_NO_EXPLICADO`; 08006123 `TRAZABILIDAD_SERVICIO_INSUFICIENTE`); 0 intentos fallidos; sin locks, claims,
  NORMALIZANDO ni workers. Pio encendió los flags: `t|t|f|{PIO}`, comprobado READ_ONLY.
- **Suite:** los ensayos y rollbacks de la 39 entran en `SUITE_HISTORICA` (commit «D»).
- `PENDIENTE` (al cerrar el commit del 39-D): análisis READ_ONLY de los 1,52 de 08005254 y plan de 08006123; hechos y
  decididos (abajo). Revisión 4315, otro día.
- **08005254 (READ_ONLY, `carga_abril_mayo\diagnostico_2511`):** la extracción coincide con el PDF (134 filas de
  detalle, ninguna de más ni de menos). Los 1,52 son **PACTO COMERCIAL** (base 1,48, IVA 0,06, RE 0,01, total 1,55),
  que solo aparece en el cuadro resumen fiscal, sin fila de detalle; el resto, −0,03, es redondeo por albarán frente
  al resumen por tipo.
- **08006123 (D5):** con ABONOS CLUBS como `ABONO` la puerta MIXTA cuadra al céntimo (13.134,42). El reprocesado
  normal no lo cambia: la persistencia multifactura no vuelve a proyectar una factura ya persistida con la misma
  identidad.
- **Corrección de H7b (petición de la web, aprobada por Pio, 2026-11-25):** la media sale de la BD y del diseño (regla
  del motor de la web, `server/cashflow/cashflow.ts`); con vencimientos gana el mayor en valor absoluto entre los
  vencimientos y la previsión (apunte > Excel > media); una sustitución confirmada anula el apunte. La 40 no se
  aplica sin el OK de Pio al diseño corregido; tras desplegarla, se informa a la web del nombre del rol nuevo, sin
  credenciales (`pruebas/auditoria_h7b/DISENO.md` §0, §2.1, §6).
- `PENDIENTE` (baja prioridad; DECISIONES DE PIO del 2026-11-25, sin implementar):
  - **PACTO COMERCIAL = `CARGO`** si el importe es positivo, como literal de Alliance (adaptador 1.3.3).
  - **08006123 y 08005254: opción C**, una migración que completa los movimientos con la versión certificada del
    adaptador, sin borrar nada. Después de HEFAME y Fedicom.

### Noche 24→25/11 y R21 implementada como migración 39 (solo local, 2026-11-25)

- **Noche REAL 24→25/11 (revisión READ_ONLY, `C:\ControlFarmacias\carga_abril_mayo\noche_2511`):**
  - `NOCHE_OK`, 22:15–22:15, commit 1ff56bb, 0 conciliadas. El n.º 1 del selector, 08005707, simuló DIFERENCIA
    688,15 y quedó para revisar **sin gastar intento** (0 intentos fallidos, sin conciliación). Las otras 14 del plan
    2BP no se intentaron; quedan 15 en cola. 77 CONCILIADA y 18 PENDIENTE_CONCILIAR.
  - Sincronización de las 21:30: 6 albaranes nuevos del 24/11. Un cambio de identidad en REVISION: 299765
    Q041365/2026 → 08D96831A (revisión 4315); Pio lo deja para otro día.
  - 5 documentos nuevos (NOVEMBRE 3A DESENA), `PROVEEDOR_NO_SOPORTADO`. Cashflow: importación NOCHE OK a las 23:45
    («CASHFLOWW .xlsm», 5152 filas), vigente.
  - Sin locks, claims, NORMALIZANDO ni ERROR. Flags `t|t|f|{PIO}`.
- **R21 (migración 39, `CONFIRMADO POR TEST`, también en PostgreSQL 17 local; sin desplegar ni push):** exacto + de 1
  a 3 complementarios; marca `conciliacion_r21` a `false` por defecto. Regla en REGLAS_CRITICAS y diseño en
  `pruebas/auditoria_r21/DISENO.md` §9.10–§9.11.
  - **Banco R21-D8 (READ_ONLY, `carga_abril_mayo\r21`):** con la D1 del 24/11, 08005706 y 08012619 (CONCILIADA)
    pasaban de R17 a `AMBIGUO_R21` (interno de la recepción de A y variante del mismo día de otra recepción con el
    mismo PUC). Se paró y Pio revisó R21-D1: complementario de la misma recepción que A, o sin recepción y del mismo
    día. Con el código final solo cambia 08005707 (R21, 3 detalles).
  - **Numeración (DECISIÓN DE PIO, 2026-11-25):** R21 = 39, H7b = 40, «Actualizar ahora» = 41. La 39 exige la 38.
    **Cambiada el 2026-11-26 (DECISIÓN DE PIO):** TA4-2 de Trabajadores = 41, «Actualizar ahora» = 42.
- **H7b:** D5 decidida por Pio, prioridad por cuenta + categoría + concepto + decena (un vencimiento solo sustituye al
  apunte del mismo concepto); la media (D4) también por cuenta + categoría + concepto + decena (confirmado por Pio);
  D1–D3 y D6–D8 como se recomendaron; migración 40; implementación otro día.
- **Mejora pendiente (Pio, 2026-11-25):** el primer `revisor-reglas` del commit R21 leyó el registro de suites con
  la suite aún en curso y dio FAIL en T2 (de proceso, no de código); la repetición dio PASS, pero la barrera
  `commit_revisor_fail` siguió bloqueando por el FAIL anterior sobre la misma huella. Mejoras: (1) el revisor no debe
  leer el registro con suites en curso; (2) la barrera debe admitir un PASS posterior cuando el FAIL fue de proceso.
  Sin implementar (tocan `.claude/`; solo con orden y OK de Pio).
- `PENDIENTE` (al cerrar el commit de R21): despliegue 39-D y 2BP de las 15 pendientes, hechos el mismo día (sección
  anterior); re-normalización de 08006123 (D5 de R22); revisión 4315 (otro día).

### R22, ABONOS CLUBS (Alliance 1.3.2) y R21 diseñada (solo local, 2026-11-24)

DECISIONES DE PIO del 2026-11-24, añadidas a REGLAS_CRITICAS por confirmación expresa de Pio (1.3.2 con autoridad
en la noche, ABONOS CLUBS y R22 acotada; D1–D5, D7 y D8 como se recomendaron, D6 con mismo concepto). `CONFIRMADO
POR TEST`; sin migración, sin producción y sin push. Diseño, re-simulación y banco en `pruebas/auditoria_r21/DISENO.md`.

- **Re-simulación READ_ONLY** tras las correcciones de Pio en Farmatic y la sincronización manual:
  - ya concilian 08004390, 08005255 y 08013909;
  - 08004806 y 08007042 concilian con las 3 aprobaciones de identidad y la resincronización siguiente;
  - quedan 08005257 (cierra con R22) y 08005707. En 08005707, Pio grabó las tamsulosinas como **08L82633A**
    (299725, 05/05, 21,99, **sin recepción**; sincronización de las 13:27): 08L82633 (638,82) + Q039320/2026 (27,32)
    + 08L82633A (21,99) = 688,13 exacto, pero R17 y R20 solo emparejan 1+1 y R20 exige la misma recepción. Farmatic
    no deja modificar un albarán cerrado. Sigue en DIFERENCIA 688,15; Pio propone una aprobación manual R18 para esa
    línea, sin regla general (`PENDIENTE`).
- **R22** (`conciliacion.aplicar_r22`, aplicada por el repositorio): un cargo sin ningún albarán de su número, anulado
  por un abono del mismo documento, del **mismo concepto/laboratorio** (D6: `descripcion` de la línea = literal del
  movimiento, ECOCEUTICS en 08005257) y de importe exactamente opuesto, queda explicado con neto 0. La línea queda como
  `MOVIMIENTO_NO_FARMATIC`, sin reserva. Falla cerrado si hay más de un emparejamiento. La BD ya lo admite (14 y 30),
  ensayado en PostgreSQL 17. Re-simulación: solo cambia 08005257, que pasa a CONCILIADA con 0,00.
- **ABONOS CLUBS:** sentido `ABONO` solo con importe negativo, después de la sección y de las relaciones documentales.
  Adaptador `alliance-local` **1.3.2**; la autoridad del compositor automático pasa a 1.3.2. Banco completo de 94
  documentos: solo cambian 08006123, 08014713 y 08001115 (un movimiento cada uno).
- **R21:** diseñada y no implementada, porque no cierra ninguna factura con los datos de hoy (D2).
- **Aprobaciones de identidad** de 270348, 276996 y 267828 preparadas en `C:\ControlFarmacias\evidencias_identidad_2411`.
  Las ejecuta Pio por el camino 2BF: flags `f|f|f|{PIO}` y RO para `informe` y `aplicar`.
- **Producción, tarde del 24/11** (push de 8e63081 por Pio; flags apagados por Pio):
  - 2BF: aprobaciones 9, 10 y 11 aplicadas (270348 y 276996 a SAFA; 267828 → 08B18792A); revisiones 4304, 4305 y
    4303 resueltas. La sincronización manual de las 18:35 puso el nombre `1.- SAFA` (A5) y cambió el signo de
    267828 en Farmatic (−3,12 → 3,12).
  - 2BP (`C:\ControlFarmacias\carga_abril_mayo\2bp_2411`): plan 24 CONCILIADA y 1 DIFERENCIA (08005707). Tandas 01
    y 02 `TANDA_OK`, 10/10 CONCILIADA (08004806 con −0,07 y 08005257 con R22). Se para antes de 08005707: el
    selector la toma primero y no se puede saltar sin escribir en ella. Quedan 15 del plan para la noche.
  - Postcheck READ_ONLY: flags `f|f|f|{PIO}`, sin locks ni claims; 77 CONCILIADA y 18 PENDIENTE_CONCILIAR.
- **08005707:** R18 no permite aprobar una línea con 3 albaranes. Pio decide R21 como migración 40 (diseño en
  `pruebas/auditoria_r21/DISENO.md` §9, sin código). Con «mismo día» literal no cierra (Q039320/2026 es del 06/05):
  decisión R21-D1 pendiente.
- **Decisiones de Pio (24/11, noche):** R21-D1 aprobada (mismo día **o** misma recepción que A) y R21-D2 a D8 como
  se recomiendan; implementación y despliegue el 25/11. **Numeración pendiente:** cada migración exige la anterior
  y la 39 no existe; se recomienda R21 = 39, H7b = 40 y «Actualizar ahora» después (`pruebas/auditoria_r21/DISENO.md`
  §9.10).
- **H7b (previsión de Cashflow):** diseño rehecho sobre la petición de la web (`pruebas/auditoria_h7b/DISENO.md`),
  con las decisiones de Pio en REGLAS_CRITICAS («Cashflow (H7)», no implementadas). Decisiones H7B-D1 a D8
  pendientes. Lista cerrada de `cf_lectura` en `pruebas/auditoria_2bn/DISENO.md` con las cuatro tablas de la 38.
- `PENDIENTE`: numeración 39/40; decisiones H7B; re-normalización de 08006123 (D5).

### Carga Alliance abril–mayo: corte de la importación de PDF a 2026-04-01 (2026-11-23)

DECISIÓN DE PIO (b) del 2026-11-22, concretada el 2026-11-23. `CONFIRMADO POR TEST`; sin ejecutar todavía contra
producción.
- **Corte:** `FECHA_INICIO_IMPORTACION` baja de 2026-06-01 a **2026-04-01** (`src/facturas/importar_facturas_drive.py`).
- **Excepción:** la subcarpeta `ABRIL 26\1A DESENA` queda fuera, porque su factura de Alliance es del 21–31/03 y
  no tiene albaranes en Farmatic (`SUBCARPETAS_EXCLUIDAS`, `subcarpeta_excluida()`). La exclusión vale para el
  recorrido de PDF y para el manifiesto PIO (`manifiesto_pio.clasificar_ruta_indice`).
- **Inventario READ_ONLY (Drive y Supabase), 2026-11-23:** entrarían 53 PDF nuevos.
  - 51 son de abril y mayo. El cuarto PDF de `MAIG 26\3A DESENA` ya estaba importado (mismo hash).
  - Los otros 2 ya estaban en Drive dentro del corte anterior, en `JUNY 26\2A DESENA` y `NOVEMBRE 26\3A DESENA`.
  - Alliance por contenido (`AdaptadorAlliance.reconocer()` y CIF A50004324): 7, todos `RECONOCIDO`. Son uno por
    decena de abril 2A y 3A y de mayo 1A, 2A y 3A, más el de junio 2A y el de noviembre 3A.
  - Hay 3 PDF que no son de Alliance y cuyo texto nativo no se puede leer.
  - Evidencias en `C:\ControlFarmacias\evidencias_carga_abril_mayo\`.
- **Plan (DECISIÓN DE PIO, 2026-11-23):** tandas manuales hoy, antes de las 21:00, con los flags apagados:
  importación manual de PDF, serie 2BJ y serie 2BP. Reserva: si a las 19:30 no han terminado, se encienden los
  flags y la noche recoge el resto (20 + 20).
- **Hook de identidad Farmatic (DECISIÓN DE PIO, 2026-11-23):** `importar_facturas_drive` y
  `ejecutar_importacion_facturas` salen de sus patrones, porque no abren conexión con Farmatic ni usan sus
  credenciales. Siguen con su regla `ask`. La sincronización y los módulos de Farmatic siguen exigiendo
  `ControlFarmaciasRO`.

### H7: migración 38 de Cashflow (2026-11-22)

DECISIONES DE PIO C1–C8, E1–E7, las dos propuestas de redondeo y las respuestas del 2026-11-22. `CONFIRMADO POR
TEST` en PostgreSQL 17 local y **desplegada en producción** (H7-D, abajo). Diseño en `pruebas/auditoria_h7/DISENO.md`;
reglas en REGLAS_CRITICAS («Cashflow (H7)»).

- **Migración 38** `38_cf_cashflow.sql` (+ rollback al esquema 37, que falla cerrado con datos):
  - las tablas `cf_cashflow_cuentas` (fija: PIO, RITA y SL), `cf_cashflow_importaciones`, `cf_cashflow_importes` y
    `cf_cashflow_saldos`, todas de solo inserción;
  - la RPC `cf_cashflow_registrar_importacion`, que valida en la BD cabecera, cuentas, decenas, categorías, importes y
    saldos al céntimo, hash nuevo y el cuadre E1 (0,005 por importe redondeado, ninguno por saldo);
  - `CASHFLOW = {PIO, RITA}` en `cf_modulos_farmacias`;
  - `SELECT` de `cf_lectura` con RLS por módulo.
  Nombra el rol del sistema solo para quitarle lo nuevo y darle EXECUTE sobre la RPC (autorización C3). Ningún dato
  cambia salvo la fila `CASHFLOW`.
- **`desplegar_38.py`:** 6 precondiciones y postcondiciones fila a fila (datos, estructura y RLS, privilegios y ACL,
  RPC con los mismos beneficiarios que la firma de 8 parámetros de la 37, propietario). Ensayado con la imitación del
  `postgres` de Supabase: aplicada, segundo intento revertido y rollback con la imitación.
- **`probar_acceso_cf_lectura_cashflow.py`:** para después del despliegue; probado contra PostgreSQL 17 local.
- **Postchecks:** `TABLAS_CASHFLOW` en la noche y en las series 2BJ y 2BP, informado aparte, sin veredicto.
- **Barrera:** `despliegue_sin_historica` bloquea cualquier Bash que nombre `desplegar_<n>`, aunque no lo ejecute.
  Mejora anotada: distinguir ejecutarlo de nombrarlo (`PENDIENTE` de orden de Pio). Mientras tanto, `desplegar_38.py`
  solo con Read/Edit y, fuera de su única ejecución en el H7-D, solo lo cargan los tests.
- **H7-D (2026-11-22, `CONFIRMADO EN PRODUCCIÓN`, confirmación explícita de Pio):** evidencias en
  `C:\ControlFarmacias\evidencias_h7_d\` (`SHA256SUMS.txt`). Los scripts READ_ONLY del preflight y del postcheck
  llevan consultas propias y no importan `desplegar_38`.
  - **Preflight READ_ONLY** (10:09 UTC) con los flags apagados por Pio:
    - puerta git abierta (3e1486b en el remoto; SHA LF de la 38 `d48633aa…9883`, igual en el commit);
    - sin noche hoy ni noches en curso; 0 locks, claims y NORMALIZANDO; ningún worker;
    - precondiciones 6 de 6 y huella fila a fila de las 34 tablas base de `public`;
    - la firma de 8 parámetros de la 37 tiene un solo beneficiario de EXECUTE además del propietario.
  - **Barrera de despliegue:** el primer intento lo paró `despliegue_sin_historica` antes de conectar. Con el OK
    previo de Pio se repitió la histórica sobre 3e1486b (127 passed).
  - **`desplegar_38` una sola vez:** **APLICADA**, con las precondiciones 6 de 6 y todas las postcondiciones
    ciertas (datos sin cambios, estructura y RLS, privilegios y ACL, RPC y beneficiarios, propietario).
  - **Postcheck por fila READ_ONLY:** `POSTCHECK_OK`.
    - Ninguna tabla previa cambia salvo `cf_modulos_farmacias`: TRABAJADORES igual y `CASHFLOW = {PIO, RITA}`, con
      el check ampliado.
    - Aparecen las 4 tablas: cuentas fijas PIO/PÍO, RITA y SL, y vacías importaciones, importes y saldos.
    - Cada una tiene RLS y 1 política de `cf_lectura`; hay los dos únicos y 8 triggers de solo inserción.
    - La RPC es security definer, con `search_path` fijo y propietario postgres. Tiene el mismo beneficiario único
      que la firma de 8, cuya ACL no cambia, y nada para anon, authenticated, `cf_lectura` ni PUBLIC.
    - `cf_lectura` lee las 4 y no escribe en `public`. Secuencias y función del trigger, solo el propietario.
    - Ninguna fila con fecha en la ventana del despliegue (68 columnas de fecha).
  - **Prueba de acceso** (terminal de Pio, pooler, puerto 5432): `ACCESO_OK`.
    - Conecta como `cf_lectura`, con solo lectura por defecto.
    - Ve las cuentas PIO, RITA y SL, `CASHFLOW` PIO/RITA y facturas solo de PIO.
    - Inserción de importación, `UPDATE` de cuentas, `DELETE` de saldos y la RPC fallan con 42501.
    - Conteos 3/0/0/0.
  - **Flags encendidos de nuevo por Pio.** Comprobación READ_ONLY (10:22 UTC):
    - flags true y `conciliacion_r20` true; la 37, la R20 y la 38 detectadas; Luna false; solo PIO;
    - 0 locks, claims y NORMALIZANDO;
    - puertas de la noche REAL abiertas salvo las tareas de esta noche, aún no ejecutadas;
    - límites 20 + 20;
    - `TABLAS_CASHFLOW` fuera del snapshot del veredicto y su snapshot aparte leído sin error.
- **38-B (2026-11-22, `CONFIRMADO POR TEST` en local; primera importación REAL `CONFIRMADO EN PRODUCCIÓN`, abajo):** orden de Pio y contrato
  en `pruebas/auditoria_h7/DISENO.md` §10.
  - **`src/cashflow/importar_cashflow.py`:** C1 (único `.xlsm` que empieza por `CASHFLOW`), copia estable, C6, E1–E7,
    C5 y modos `SIMULAR` y `REAL`, orígenes `NOCHE` y `MANUAL`. La única escritura es la RPC de la 38.
  - **Tests** con Excel ficticio generado en el test (ningún dato real): `test_cashflow_38b.py` (lectura, sin BD) y
    `test_integracion_pg17_38b_cashflow.py` (contra PostgreSQL 17 local, con la RPC llamada por el rol del sistema).
  - **`ejecutar_importacion_cashflow.bat`** (`NOCHE REAL`, registro en `logs\importacion_cashflow.log`). La tarea
    «ControlFarmacias - Importar Cashflow» **no está creada**: la crea Pio con su confirmación.
  - **`SUITE_HISTORICA`:** entran los ensayos y rollbacks de la 37 y de la 38 (DECISIÓN DE PIO, 2026-11-22,
    excepción a la regla de que entran en el commit del «D»).
  - **Docstring de la serie 2BP:** Cashflow ya no figura como escrito por la web.
  - **Permisos:** regla `ask` `*importar_cashflow*` en `.claude/settings.json` (PowerShell y Bash), como
    `*guardar_albaranes*`, porque el módulo escribe en Supabase.
  - **Decisiones de Pio sobre DISENO §10 (2026-11-22, segundo commit del 38-B):** 1, 3 y 4 aprobadas. La 2 se
    aprueba con un cambio, ya implementado: categoría nueva es la que no aparece en ninguna importación `OK`
    anterior de esa cuenta. La C7 («Cashflow no en ejecución») ya está en la puerta de la noche y de los
    preflights (2AT, 2BD-D y lo que hereda, series 2BJ/2BP), con tests (`test_puerta_tareas_cashflow_c7.py`).
  - **Primera `MANUAL SIMULAR` con el Excel real (2026-11-22, sin escribir nada):** `SIMULADO_ERROR`
    `TEXTO_EN_IMPORTE:PÍO:BJ62`; evidencias en `C:\ControlFarmacias\evidencias_38b_simular\`.
    - 180 decenas por cuenta. Importes: PÍO 3205 y RITA 1918. Saldos: 180, 180 y 179 (SL, E5). Cuadre exacto en
      todas.
    - Las 12 celdas `=` que el 18/11 se tomaron por fórmulas son texto. **DECISIÓN DE PIO:** cuentan como vacías,
      con aviso (E2 ampliada, implementada con tests en el tercer commit del 38-B).
    - Un cuadre al céntimo fuera de margen (PÍO, 2025-07-11). **DECISIÓN DE PIO:** sin margen por saldo; Pio corrige
      en origen `PÍO:P226` (texto), `PÍO:D4` (saldo inicial con más de 2 decimales), `PÍO:BH222` y `RITA:BH21`
      (importes de fórmula con 3 decimales).
  - **Segunda simulación (Google Drive estaba colgado desde el 18/11; Pio lo reinició):** fichero `CASHFLOWW.xlsm`,
    hash `340e0756…`. Falla en `PÍO:P226`, con las mismas cuatro celdas a corregir.
  - **Pio corrige el Excel:** vacía `PÍO:P226`, deja `PÍO:D4` con 2 decimales y corrige `PÍO:BH222`, un importe
    tecleado. `RITA:BH21` es `=PÍO!BH222` y se corrige sola.
  - **Tercera simulación:** `SIMULADO_OK`, hash `07e43eca…bc21`. 5131 importes y 539 saldos; cuadre exacto y al
    céntimo en todas las decenas; ningún aviso de redondeo; 13 celdas `=` y 3 de solo espacios, vacías; 67
    categorías nuevas. Evidencias en `C:\ControlFarmacias\evidencias_38b_simular_3\`.
  - **Primera importación REAL (2026-11-22, 14:55–14:56 UTC, `CONFIRMADO EN PRODUCCIÓN`, confirmación explícita de
    Pio):** `MANUAL REAL --aceptar-categorias-nuevas`, una sola vez. Antes de lanzarla se comprobó que el hash del
    original era `07e43eca…bc21`. Evidencias en `C:\ControlFarmacias\evidencias_38b_real\` (`SHA256SUMS.txt`).
    - **Resultado:** `OK`. La importación `ee1228fa…` es la vigente y no hay anterior. Se guardaron 5131 importes
      (PÍO 3209, RITA 1922) y 539 saldos (180, 180 y 179), igual que en la simulación. El postcheck del importador
      dio `POSTCHECK_OK`.
    - **Postcheck READ_ONLY de las 38 tablas de `public`:** solo cambian `cf_cashflow_importaciones`, `_importes` y
      `_saldos`. Las cuentas fijas, facturas, Pagos, Trabajadores, `cf_modulos_farmacias` y la noche no cambian. Los
      flags siguen igual; 0 locks, claims y NORMALIZANDO.
    - **Prueba de acceso de `cf_lectura` con datos (terminal de Pio):** `ACCESO_OK`.
      - Conteos 3/1/5131/539.
      - Saldos de PIO, RITA y SL; importes de PIO y RITA.
      - `CASHFLOW` PIO/RITA; facturas solo de PIO.
      - Inserción, actualización, borrado y la función de importación, rechazados con 42501.
  - **Tarea «ControlFarmacias - Importar Cashflow»:** creada por Pio el 2026-11-22 y verificada en solo lectura.
    - Configuración: `Usuari` con contraseña, nivel limitado; diaria a las 23:45 (Windows la anuncia a las
      23:45:45, como a la de Alliance a las 22:15:15); límite de 30 minutos; una instancia; sin «iniciar en cuanto
      sea posible»; acción `C:\ControlFarmacias\Programa\ejecutar_importacion_cashflow.bat`.
    - **Puerta C7:** la noche y los preflights la leen y no bloquean. Los preflights paran desde 60 minutos antes de
      su próxima ejecución (22:45), como con las demás tareas.
    - **Primera ejecución (noche del 22/11, 23:45): `PARADA` por `TAREAS_NO_DETERMINABLES`**, código 3, sin
      escribir nada; la vigente sigue siendo la importación `MANUAL`. Dentro de la tarea falló la lectura de las
      tareas por el comodín `*ControlFarmacias*`; desde una sesión interactiva del mismo usuario funcionaba. La causa
      exacta no quedó registrada, porque el informe guardaba solo el código.
    - **Corrección (orden de Pio del 2026-11-23, ba8174d), `CONFIRMADO EN PRODUCCIÓN`:** el importador lee cada
      tarea por su nombre exacto, con el mismo patrón que la noche (que sí funciona dentro de su tarea). Además
      guarda en el informe el texto del error, saneado (`tareas_error`).
    - **Ejecución a mano de la tarea (Pio, 2026-11-23 11:02), `CONFIRMADO EN PRODUCCIÓN`:** LastTaskResult 0,
      informe `110244181_NOCHE_REAL`, `OK`, sin puertas fallidas ni `tareas_error`. La puerta de tareas por
      nombre funcionó dentro de la tarea.
  - **Segunda importación: `6b093e12` (NOCHE, tarea lanzada a mano, 2026-11-23), `OK` y vigente.**
    - Fichero `CASHFLOWW (2).xlsm`, hash `cbe664b1…4993`: 5138 importes (PIO 3211, RITA 1927) y 539 saldos.
      Cuadre exacto y al céntimo en todas las decenas; 0 categorías nuevas; sin avisos de redondeo.
    - Antes, la primera simulación de ese Excel dio `SIMULADO_ERROR` (`FORMULA_SIN_VALOR`, 8 celdas de RITA y 1
      de SL) sin escribir nada: el fichero no lo había guardado Excel de escritorio. Pio lo recalculó y lo guardó
      en Excel, y la nueva simulación dio `SIMULADO_OK`.
    - La importación anterior `ee1228fa` queda conservada y no vigente; sus importes y saldos tienen la misma
      huella que el 22/11.
    - Postcheck READ_ONLY: `POSTCHECK_OK` del importador. Contraste con las huellas del 22/11: fuera de Cashflow
      solo cambiaron tablas de la noche del 22/11, sin filas posteriores a la ejecución. Evidencias en
      `C:\ControlFarmacias\evidencias_cashflow_tarea_2311\`.
  - **Esquema para la web:** `docs/web/ESQUEMA_CASHFLOW.md`.
  - `PENDIENTE` (apuntado por Pio, no para hoy): aviso si el Excel no cambia en N días, por si Google Drive vuelve a
    colgarse.

### Migración 37: defectos de extracción directos a REVISION, implementada en local (2026-11-21)

DECISIONES DE PIO D1–D7, `CONFIRMADO POR TEST` en PostgreSQL 17 local y **desplegada en producción** (37-D, abajo). Diseño en
`pruebas/auditoria_37/DISENO.md`; reglas en REGLAS_CRITICAS («Persistencia y conciliación», migración 37).

- **Migración 37** `37_cf_defectos_directos_a_revision.sql` (+ rollback al esquema 36): columna
  `normalizacion_ejecuciones.lector` y firma de 8 parámetros de `cf_registrar_fallo_normalizacion` (`p_lector`): un
  `DEFECTO_DOCUMENTO` pasa a `REVISION` en el primer fallo, con `regla: DEFECTO_DIRECTO_A_REVISION` en el historial.
  La de 7 parámetros llama a la de 8 con el lector null (la usan el código anterior y la 25). Nombra el rol del
  sistema solo para el EXECUTE de la firma nueva (autorización D7). Ningún dato cambia.
- **Código:** listas A y B de defecto y lista C de almacenamiento como `TRANSITORIO` (`clasificacion_fallos.py`);
  el worker guarda el lector autorizado (`alliance-local` 1.3.1) con el layout reconocido; el 8.º parámetro, solo si
  una sesión de solo lectura detecta la 37 (`defectos_37_en_bd`), en la noche y en la serie 2BJ; sin ella, la
  llamada de siempre. La noche añade el motivo al `para_revisar`; la 2BJ predice `REVISION` al primer fallo con la 37.
- **Efecto sin la 37:** los 6 motivos de almacenamiento se registran como `TRANSITORIO` en vez de
  `DEFECTO_DOCUMENTO`. La regla de la 17 trata las dos clases igual, así que el estado y los intentos no cambian.
- **`desplegar_37.py`** ensayado con la imitación del `postgres` de Supabase: aplicada, segundo intento revertido y
  rollback con la imitación. Exige el commit ya subido y los flags apagados.
- **37-D (2026-11-21, `CONFIRMADO EN PRODUCCIÓN`, confirmación explícita de Pio):** evidencias en
  `C:\ControlFarmacias\evidencias_37_d\` (`SHA256SUMS.txt`).
  - **Preflight READ_ONLY** con los flags apagados por Pio: puerta git abierta (1289091 en el remoto; SHA LF de la
    37 `5a3f2c3d…66017e`, igual en el commit), sin noche en curso, precondiciones 5 de 5 y captura previa. La firma
    de 7 parámetros tiene un solo beneficiario de EXECUTE además del propietario (el mismo que la de 6) y nada para
    anon, authenticated ni PUBLIC.
  - **Barrera de despliegue:** el primer intento lo paró `despliegue_sin_historica`, porque la huella de la suite
    cambia con el commit. Con el OK de Pio se repitió la histórica sobre 1289091 (127 passed). Mejora anotada: huella
    por contenido del árbol (`PENDIENTE` de orden de Pio).
  - **`desplegar_37` una sola vez** (10:11:23–10:11:29 UTC): **APLICADA**; precondiciones 5 de 5 y las
    postcondiciones ciertas (datos sin cambios, columna `lector`, firma de 8 con su regla y privilegios, firma de 7
    como envoltorio).
  - **Postcheck por fila:** conteos (201 documentos, 273 ejecuciones, 754 historial, 67 facturas, 72
    conciliaciones) y huellas fila a fila idénticos, con la configuración, la ACL de la firma de 7 y la de 6 y el
    reprocesado. Ninguna fila con fecha en la ventana del despliegue (67 columnas de fecha). Solo cambian la firma
    de 8 (regla `DEFECTO_DIRECTO_A_REVISION`, security definer, propietario postgres, el mismo beneficiario que la de
    7 y nada para anon, authenticated ni PUBLIC), la de 7 (ahora envoltorio SQL con el lector null) y la columna
    `lector` (jsonb, admite null, sin valor por defecto, 0 filas con lector). `defectos_37_en_bd` = `true`.
  - **Pio volvió a encender los flags.** La comprobación READ_ONLY da flags `true`, `conciliacion_r20 = true`, la 37
    detectada, Luna `false`, solo PIO, 0 bloqueos, reclamaciones y documentos en NORMALIZANDO, límites 20 + 20 y las
    puertas de la noche REAL sin fallos, salvo las tareas de esa noche, que aún no habían corrido.
  - `PENDIENTE`: la noche 21→22/11, la primera con la 37 y con 20 + 20 (si `9c9668ae` vuelve a fallar, pasa a
    `REVISION` con 3 intentos y su lector), y el plan de reprocesado por lector (§3 del diseño).

### Noche REAL 20→21/11, primera con el código de SUITE (revisión READ_ONLY, 2026-11-21)

- `NOCHE_OK`, 21:15:04–21:15:27 UTC, commit 038d889 (igual en el remoto), límites 5 + 5, sin puertas fallidas;
  informe con SHA coincidente y `POSTCHECK_OK` sin filas ajenas (1 documento, 2 historial y 1 ejecución).
- Un solo documento reclamado: el abono de DERMOFARM `9c9668ae`, 2.º intento, otra vez `DocumentoNoAptoManual` /
  `EXTRACCION_LOCAL_ERROR`; `ERROR` con reintento a las 03:15 UTC del 21/11. Nada que conciliar (66 `CONCILIADA` y
  la de HEFAME, excluida).
- Es la 3.ª noche REAL buena seguida (18/11 `FIN_LIMITE`, 19/11 y 20/11 `NOCHE_OK`): la próxima corre con 20 + 20.
- Evidencia: `C:\ControlFarmacias\evidencias_noche_2011\` (SHA256SUMS).

### Hito SUITE: suite paralela, histórica y regla de reparación (2026-11-20)

- **Decisiones de Pio D1–D8** y medición en `pruebas/auditoria_suite/DISENO.md`; reglas en REGLAS_CRITICAS («Pruebas»).
- pytest-xdist 3.8.0 (`requirements-tests.txt`), 8 workers por defecto, reparto por familia de plantillas y un
  contenedor TCP limpio por módulo para los ensayos (D5 corregida: uno por worker rompía el ensayo de la 29).
- **Medido:** la completa nueva (`-m "not historica"`) tarda 9:09 con 8 workers (11:57 con 4), frente a 41:14 de la
  completa anterior; la rápida, 0:49.
- Suite histórica: 127 tests (ensayos de despliegue y rollbacks de 17–36), exigida por rutas tocadas, cada 7 días y
  antes de cada despliegue. Desde el 38-B (2026-11-22), 139: entran los de la 37 y la 38.
- Regla de reparación (a) y (b) en la barrera de commit y en T2. No toca producción, Supabase ni Farmatic.

### Noche REAL 19→20/11, primera con R20 (revisión READ_ONLY, 2026-11-20)

- `NOCHE_OK`, 21:15:04–21:15:51 UTC, sin puertas fallidas, informe con SHA256 coincidente y `POSTCHECK_OK` sin filas
  ajenas. 4 documentos reclamados: 3 no soportados y 1 defecto (`9c9668ae`, abono de DERMOFARM,
  `EXTRACCION_LOCAL_ERROR`, reintento programado; los defectos directos a REVISION llegan con la 37).
- **08013495 CONCILIADA (−0,09)** con las dos líneas `UNO_A_VARIOS` de R20 (08D79747 77,49 + 08D79747A 40,76) y
  **08013498 CONCILIADA (0,00)**, iguales a la simulación de 36-D. Queda 1 factura sin conciliar (HEFAME, excluida).
- Evidencia: `C:\ControlFarmacias\evidencias_noche_r20_1911\` (SHA256SUMS).

### R20: migración 36 implementada en local (2026-11-19)

DECISIÓN DE PIO, `CONFIRMADO POR TEST` en PostgreSQL 17 local y **desplegada en producción** (36-D, abajo). Diseño en
`pruebas/auditoria_r20/DISENO.md`; evidencias en `C:\ControlFarmacias\evidencias_r20\` (`SHA256SUMS.txt`).

- **Regla:** una línea casa con su albarán exacto + su variante con letra final (misma recepción, R9, solo 1+1, sin
  HEFAME ni abonos). En REGLAS_CRITICAS, «R20».
- **Migración 36** `36_cf_r20_letra_final.sql` (+ rollback al esquema 35):
  - redefine `cf_linea_r17_valida` sin regenerar la RPC, con el mismo rechazo, y comprueba en la BD la ventana de
    ±15 días;
  - añade la marca `cf_configuracion.conciliacion_r20` (a `false` apaga R20 sin rollback);
  - no nombra el rol del sistema.
- **Código:** R20 solo si la detecta una sesión de solo lectura (`information_schema` y, si existe, la columna). Sin la
  36, la noche deja la factura para revisar sin gastar intentos (probado en local).
- **`desplegar_36.py`** ensayado con la imitación del `postgres` de Supabase; exige el commit ya subido.
- **Verificación READ_ONLY con el código** sobre las 65 facturas de PIO: solo cambia 08013495 / 08D79747.
  Caso real: `CONCILIADA` −0,09.
- **36-D (2026-11-19, `CONFIRMADO EN PRODUCCIÓN`, confirmación explícita de Pio):** evidencias en
  `C:\ControlFarmacias\evidencias_36_d\` y `C:\ControlFarmacias\evidencias_36_d_on\` (`SHA256SUMS.txt`).
  - **Preflight READ_ONLY** con los flags apagados por Pio: puerta git abierta (785d70b en el remoto; SHA LF de
    la 36 `ffe4b880…`, igual en el commit), sin noche en curso, precondiciones 5 de 5 y captura previa.
  - **`desplegar_36` una sola vez** (12:10:00–12:10:03 UTC): **APLICADA**; datos sin cambios, columna marca y
    función de validación R17 + R20.
  - **Postcheck:** conteos y huellas de facturas, conciliaciones, detalles, configuración sin la marca y RPC de
    persistencia idénticos. Ninguna fila con fecha en la ventana del despliegue (67 columnas de fecha). Solo
    cambian la función de validación y `conciliacion_r20 = true`.
  - **Simulación READ_ONLY:** 08013495 `CONCILIADA` −0,09 (1 línea R20) y 08013498 `CONCILIADA` 0,00.
  - **Pio volvió a encender los flags.** La comprobación READ_ONLY da flags `true`, `conciliacion_r20 = true`
    detectada, Luna `false`, solo PIO, 0 bloqueos, reclamaciones y documentos en NORMALIZANDO, y las puertas de
    la noche REAL sin fallos, salvo las tareas de esa noche, que aún no habían corrido.
  - `PENDIENTE`: la noche 19→20/11, la primera con R20, concilia 08013495 y 08013498.

### Puerta git con el main leído del remoto (2026-11-19)

Encargo de Pio, `CONFIRMADO POR TEST` (sin ejecución productiva). Módulo común
`src/facturas/runtime_supabase/puerta_git.py` para la noche, las series 2BJ (que no tenía puerta git) y 2BP, y los
despliegues `desplegar_31` a `desplegar_35`:

- el main se lee con `git ls-remote` y no con la referencia local `origin/main`, que sin fetch podía dar un falso OK;
- falla cerrado si el remoto no se puede leer o su sha no existe en local;
- los despliegues exigen que el commit indicado esté ya en el main del remoto;
- el informe de la noche registra head, origin_local y origin_remoto.

Regla en REGLAS_CRITICAS, «Puerta git antes de una ejecución productiva». En el mismo commit, decisión de Pio: el
revisor lee con Read los ficheros de src/, sql/, tests/ y pruebas/ que cita el diff.

### Primera noche REAL 18→19/11 (revisión READ_ONLY, 2026-11-19)

Evidencias en `C:\ControlFarmacias\evidencias_noche_real_1811\` y `C:\ControlFarmacias\evidencias_08013495\`
(`SHA256SUMS.txt`).

- **Tareas** a su hora con código 0. **Informe** `FIN_LIMITE`, sin puertas fallidas, commit abf102f; SHA iguales a su
  `SHA256SUMS.txt` y a la fila `REAL`. **Postcheck por fila OK**: las 12 tablas coinciden con lo reclamado, sin filas
  ajenas; Trabajadores y Pagos sin cambios.
- **cedb06d0** `NORMALIZADA` al primer intento, con 08013495–98 y los mismos totales que el plan 2BJ; los 4 no
  soportados, como estaba previsto.
- **Conciliación:** 08013496 (diferencia 0,03) y 08013497 (0,00) `CONCILIADA`, igual que la simulación.
  **08013495 queda para revisar** (diferencia 118,16): el albarán 08D79747 (118,25) está en Farmatic partido en
  08D79747 (77,49) y 08D79747A (40,76), de la misma recepción; R17 no lo cubre. DECISIÓN DE PIO: regla R20, migración 36
  (diseño en `pruebas/auditoria_r20/DISENO.md`, 2026-11-19). 08013498 sigue sin conciliar porque la noche para en 08013495.
- Importadas el 18/11 la factura HEFAME `VTO 5.10.26` y sincronizados los albaranes HEFAME 914618399 (67,15) y
  914621188 (33,57), del 20/10.

### Hito AUTO-ON: activación de la automatización Alliance (2026-11-18)

CONFIRMACIÓN EXPLÍCITA DE PIO. Diseño en `pruebas/auditoria_auto_alliance/DISENO.md` (§4 y §8).

- **Cambio:** `ejecutar_automatizacion_alliance.bat` pasa de `SOMBRA` a `REAL`. Pio enciende en el editor SQL
  `normalizacion_automatica` y `conciliacion_automatica`, después de su push y antes de las 22:15. Luna sigue en
  `false` y las farmacias en `{PIO}`.
- **Primera noche `REAL` (18→19/11), 5 + 5:**
  - previsión del plan 2BJ: cedb06d0 (Alliance, 08013495–98, la prueba reservada por Pio) `NORMALIZADA` con sus 4
    facturas, y los 4 no soportados en `PROVEEDOR_NO_SOPORTADO`, por lo que la noche cerraría con `FIN_LIMITE`;
  - conciliación: el n.º 1 se simula antes de reclamarlo; si no es Alliance, si no simula `CONCILIADA` o si tiene una
    revisión R18 pendiente, queda para revisar.
- **Puertas, paradas, límites y vuelta atrás:** REGLAS_CRITICAS, «Automatización Alliance».
- Revisión READ_ONLY de la mañana del 19/11: hecha (sección «Primera noche REAL 18→19/11»).

### Hito AUTO-S: noche de sombra 17→18/11 (2026-11-18)

Revisión READ_ONLY (evidencias en `C:\ControlFarmacias\evidencias_noche_1711\`, `SHA256SUMS.txt`).

- **Tareas:** importación (21:00), sincronización (21:30) y automatización Alliance (22:15:15), las tres con código 0.
- **Informe:** SHA iguales a su `SHA256SUMS.txt`; `NOCHE_OK`, sin puertas fallidas, commit 45c63c6, límites 5 + 5;
  postcheck OK, con Trabajadores y Pagos aparte y sin cambios.
- **Fila `SOMBRA`** con contadores a 0 e `informe_sha256` igual al del fichero. **Solo escribió su fila:** en las 67
  columnas de fecha de `public`, en la ventana de la noche solo aparecen las marcas de esa fila. Flags apagados.
- **Coherencia con los planes READ_ONLY de la mañana:**
  - 2BJ: los 5 de la cola (cedb06d0, Alliance, y 4 no soportados) son los 5 que la noche reclamaría, en el mismo orden;
  - 2BP: ninguna factura apta;
  - el 17/11 no se importó ningún documento nuevo.

### D3: los 3 defectos en ERROR pasan a REVISION (2026-11-17)

Confirmación explícita de Pio. Evidencias en `C:\ControlFarmacias\evidencias_d3_1711\` (`SHA256SUMS.txt`).

- **Plan 2BJ READ_ONLY (19:36):** 8 en cola; los 3 primeros, los defectos de D3 (`ERROR`, 3 intentos, reclamables
  desde las 16:34). Cola reclamable real comprobada antes de la tanda: los mismos 3 en cabeza, con `max_intentos` = 4.
- **Tanda de 3, una vez (19:38):** `TANDA_OK`; los 3 `DEFECTO` → `REVISION` al 4.º intento; `POSTCHECK_OK`, sin
  cambios en Trabajadores ni en Pagos.
- **cedb06d0** (Alliance 08013495–98) sigue en `PENDIENTE` con 0 intentos, reservado para la primera noche `REAL`
  (decisión de Pio). Detrás quedan 4 `PENDIENTE` no soportados.

### Hito H6-D: migración 35 desplegada en producción (2026-11-17)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación explícita de Pio (Pio no usó la web durante el despliegue). Evidencias
en `C:\ControlFarmacias\evidencias_h6_d\` (`SHA256SUMS.txt`, 12 entradas, scripts READ_ONLY incluidos).

- **Puerta:** HEAD = `origin/main` = 9c13af2; migración con SHA LF
  `63c76c03291d3c763cf0944dbcd44f7c6530af05f081faf5424c1dd91f7271b7`; precondiciones 7 de 7; captura previa
  `CAPTURA_OK` (11:28).
- **`desplegar_35` una sola vez (11:35): APLICADA**, todas las postcondiciones ciertas, sin reintento.
- **Postcheck por fila (`POSTCHECK_OK`, sha `453104ab…`):**
  - 0 filas cambiadas en facturas (63), vencimientos (63), documentos, albaranes y conciliación;
  - huella DATOS de `desplegar_35` igual (incluida la estructura de facturas y vencimientos);
  - Trabajadores idéntico fila a fila;
  - las tres tablas de Pagos, nuevas y vacías;
  - esquema: solo los 11 objetos de la 35, ninguno quitado ni cambiado; privilegios por defecto iguales; flags
    apagados y solo PIO.
- **Rol `cf_pagos_web`:** `LOGIN` con los dos límites de 60 s. Contraseña fijada por Pio con SCRAM, fuera del
  repositorio.
- **Prueba de acceso de Pio: `ACCESO_OK`** (`pruebas/auditoria_h6/probar_acceso_cf_pagos_web.py`, contraseña solo
  desde `CF_PAGOS_PASSWORD`): lee y escribe solo en sus tablas, con historial y autor; sin autor, `DELETE` y
  cualquier lectura o escritura en facturas, vencimientos o el historial fallan. La transacción de prueba se deshace.
- La web puede dejar FIXTURES en Pagos.

### Hito H6: migración 35 de Pagos (marcas de pago), solo local (2026-11-17)

`CONFIRMADO POR TEST` (PostgreSQL 17 local). Petición de la web, excepción autorizada por Pio; D1–D9 aprobadas el
2026-11-16. Diseño en `pruebas/auditoria_h6/DISENO.md` (§9: implementación). Desplegada después en H6-D.

- **Esquema:**
  - `vencimientos_marcas_pago`: una marca vigente por vencimiento `(factura_id, vencimiento_orden)`, sin claves
    externas (D7), con fecha e importe copiados por el trigger;
  - `proveedores_forma_pago`: una forma vigente por CIF y farmacia;
  - `pagos_historial`: solo inserción, por trigger, con el autor de `cf.autor`.
- **Rol `cf_pagos_web`:** `LOGIN` sin contraseña en el repositorio (la fija Pio con SCRAM tras H6-D). `SELECT`,
  `INSERT` y `UPDATE` solo en las dos tablas, `SELECT` del historial y `EXECUTE` solo de la función de su RLS.
- **Reglas en la BD:**
  - solo anular (`SOLO_ANULAR`) y sin borrar (`BORRADO_NO_PERMITIDO`, y nadie tiene `DELETE` ni `TRUNCATE`);
  - farmacia según `cf_configuracion` (D1) y la de la factura;
  - vencimiento existente con fecha e importe;
  - fecha de pago no posterior a hoy en Madrid (D3), sea cual sea la zona de la sesión;
  - `DOMICILIADOS` (D2).
- **`cf_lectura`** lee las tres tablas con la regla de la 29, sin la función security definer: la regla del 2BN se
  mantiene (ajuste respecto al diseño, §9).
- **D7 probado:** una persistencia que borra y reinserta los vencimientos no falla por las marcas, la marca desfasada
  se detecta, y facturas y vencimientos no cambian de estructura.
- **Rollback** exacto al esquema 34; falla cerrado si hay datos (`ROLLBACK_35_PAGOS_CON_DATOS`).
- **`desplegar_35.py`** ensayado con la imitación del `postgres` de Supabase: aplicada, segundo intento revertido y
  rollback con la imitación. 50 tests de la 35.
- **AUTORIZACIÓN EXPRESA DE PIO (2026-11-16, D8):** el rol del sistema se nombra solo en la 35 y su rollback.
  Registrada en REGLAS_CRITICAS («Pagos (H6)»).
- Pendientes de este hito cerrados en H6-D (despliegue, contraseña y prueba de acceso).

### Hito AUTO-S: noche de sombra 16→17/11, primera con f64d520 (2026-11-17)

Revisión READ_ONLY (evidencias en `C:\ControlFarmacias\evidencias_noche_1611\`, `SHA256SUMS.txt`).

- **Tareas:** importación (21:00) y sincronización (21:30) con código 0; automatización Alliance 22:15:15, código 0.
  - La puerta de la noche (`TAREAS_PREVIAS`: las dos anteriores, ejecutadas hoy con código 0) pasó.
  - La puerta de los preflights y las series (`TAREAS_ESPERADAS`, con la tarea de Alliance desde COD-1611), evaluada
    con las tareas reales, encuentra las tres y no da fallos.
- **Informe** (`C:\ControlFarmacias\noches_auto\2026-11-16\`):
  - SHA de `informe.json` y `resumen.txt` iguales a su `SHA256SUMS.txt`;
  - `NOCHE_OK`, sin puertas fallidas, commit f64d520, límites 5 + 5;
  - postcheck OK (0 filas cambiadas, 0 ajenas), con Trabajadores y **pagos aparte**, sin cambios (las tablas de
    pagos aún no existen).
- **Fila `SOMBRA`** con contadores a 0 e `informe_sha256` igual al del fichero. **Solo escribió su fila:** en las 62
  columnas de fecha de `public`, entre las 21:00 y las 22:00 UTC solo aparecen las marcas de esa fila. Flags
  apagados.
- **Coherencia con el plan 2BJ READ_ONLY de las 07:39:**
  - las 5 que reclamaría la noche son los 5 `PENDIENTE` importados el 16/11, en el mismo orden;
  - el plan predice 1 Alliance (cedb06d0: 08013495–98) y 4 no soportados;
  - el plan lista además los 3 defectos en `ERROR` de D3. Lee la cola sin filtrar la espera (`SQL_COLA_TOTAL`), y la
    noche los excluye porque son reclamables desde las 16:34 del 17/11;
  - conciliación: ninguna apta.

### Hito COD-1611: postchecks con Pagos, puerta de tareas y prueba de acceso (2026-11-16)

`CONFIRMADO POR TEST`, solo local. Encargo de Pio (adelantado del 17/11). Producción no tocada.

- **`TABLAS_PAGOS`** (`noche_automatica.py`): `vencimientos_marcas_pago`, `proveedores_forma_pago` y
  `pagos_historial` (H6, `pruebas/auditoria_h6/DISENO.md` §6). Fuera del snapshot 2AX; se leen aparte
  (`snapshot_pagos`) y se informan en `postcheck["pagos"]` sin afectar al veredicto, como Trabajadores. Las series
  2BJ y 2BP las excluyen del criterio 2AX (`TABLAS_WEB`) y las informan aparte. Hasta desplegar la 35 no existe
  ninguna y no se lee nada.
- **Puerta de tareas:** `auditoria_readonly.TAREAS_ESPERADAS` exige también «ControlFarmacias - Automatizacion
  Alliance» (nombre real, sin tilde). La heredan los preflights de despliegue y las series.
- **`probar_acceso_cf_trabajadores_web.py`:** lee el esquema vigente tras la 34 (sin `guardias_farmacia`; con
  `trabajadoras_ajustes_anuales`, `guardias_semana` y `guardias_festivo`); su test usa la plantilla 34.
- **Defectos de extracción directos a REVISION: NO implementado, PARADO.** El paso a `REVISION` o a `ERROR` con
  backoff lo decide el RPC de producción `cf_registrar_fallo_normalizacion`
  (`17_cf_replay_y_fallos_no_bloqueantes.sql:516-528`); Python solo envía la clase. Requiere una migración, con
  preflight y despliegue. **DECISIÓN DE PIO (2026-11-16): migración aparte, la 36, después de la 35** (renumerada como 37 el 2026-11-19, decisión de Pio: R20 = 36). Hasta
  entonces sigue la regla D3 vigente (R3).
- **D3 (2026-11-16, confirmación de Pio):** tanda_05 de 13, `TANDA_OK` y postcheck 2AX OK; 10 defectos a
  `REVISION` (4 de 4) y 3 en `ERROR` (3 de 4, reclamables el 17/11 desde las 16:34 local). Evidencias en
  `C:\ControlFarmacias\evidencias_d3_1611` y `C:\ControlFarmacias\evidencias_auto_cola\tanda_05`.

### Hito TRAB-34-D: migración 34 desplegada en producción (2026-11-16)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación explícita de Pio (Pio no usó la web durante el despliegue). Evidencias
en `C:\ControlFarmacias\evidencias_trab_34_d\` (`SHA256SUMS.txt`, 16 entradas, scripts READ_ONLY incluidos).

- **Puerta:** árbol limpio; HEAD = `origin/main` = 39a05bb; migración idéntica en local y en origin, SHA LF
  `ecc97a4d2f83ac0ff9f0aeba47d5a21518dc181d812a27ae3731ba5ead1efaa1`; las 3 tareas con resultado 0 la noche
  anterior y fuera de su ventana.
- **Preflight READ_ONLY:** 7 precondiciones OK; captura pre `CAPTURA_OK` (marcas 28–33 presentes, ninguna de la 34;
  `guardias_farmacia` con 0 filas y 0 de historial, comprobado de nuevo; flags `f|f|f|{PIO}`; módulo Trabajadores
  `{PIO,RITA}`).
- **Despliegue** (`desplegar_34.py`, una vez, 14:09:11–14:09:15 UTC): **`APLICADA`**; 7 precondiciones y las
  postcondiciones OK (privilegios de la web, lectura y ACL, estructura y RLS, propietario).
- **Captura post y postcheck por fila** (`POSTCHECK_OK`):
  - facturas, albaranes y conciliación: 0 filas cambiadas;
  - Trabajadores, solo cambios de la 34: 12 trabajadoras, 3 filas de convenio, 110 eventos, 2 ajustes anuales,
    0 festivos y 249 filas de historial, idénticas fila a fila;
  - `guardias_farmacia` retirada; `guardias_semana` y `guardias_festivo`, nuevas y vacías;
  - esquema: 7 objetos nuevos (2 tablas y 5 funciones internas) y 1 retirado (`guardias_farmacia`);
  - `festivos` sin el check `festivos_local_con_farmacia`; la política de lectura del historial incluye `OTRA`;
  - flags y configuración sin cambios.
- **Esquema final entregado a la web** (`esquema_web_34.json`, READ_ONLY): columnas, restricciones, únicos parciales
  (`ON CONFLICT` con el predicado `WHERE NOT anulada`/`anulado`), anulación, permisos de `cf_trabajadores_web` y
  `cf_lectura` y errores esperables.
- `PENDIENTE`:
  - la web adapta su código a la 34 (`guardias_farmacia` ya no existe);
  - actualizar `probar_acceso_cf_trabajadores_web.py` en el próximo commit con código (decisión de Pio: 17/11).

### Hito TRAB-34: migración 34 de Trabajadores (TA3), solo local (2026-11-16)

`CONFIRMADO POR TEST` (PostgreSQL 17 local). **Desplegada el 2026-11-16: ver «Hito TRAB-34-D».** Petición de la
web con OK de Pio; diseño en `pruebas/auditoria_trab/DISENO_34.md`.

- **`guardias_semana`:**
  - una guardia por semana (lunes) entre las no anuladas, de PIO, RITA u `OTRA`;
  - la persona de guardia (obligatoria en PIO y RITA) y el apoyo del sábado son trabajadoras de esa farmacia, sin
    anular y de alta ese fin de semana;
  - `OTRA` va sin personas.
- **`guardias_festivo`:** solo en un festivo común vigente, una por fecha. Anular o mover el festivo anula su guardia.
- **`festivos` se reutiliza:**
  - un festivo LOCAL puede no llevar farmacia (se retira el check de la 31);
  - `ambito` toma LOCAL por defecto.
- **`guardias_farmacia` se retira.** Estaba vacía en producción (preflight READ_ONLY del 16/11: 0 filas, 0 de
  historial). La migración falla cerrado si tiene filas.
- **Reglas comunes:**
  - autor por `cf.autor`, anulación sin DELETE e historial por trigger;
  - RLS por farmacia del módulo, con las filas `OTRA` y su historial visibles para el módulo;
  - la web, `SELECT`, `INSERT` y `UPDATE`; `cf_lectura`, `SELECT`.
- **Rollback:** exacto al esquema 33; falla cerrado con guardias o con festivos LOCAL sin farmacia.
- **`desplegar_34.py`:** ensayado con la imitación del `postgres` de Supabase. 38 tests en
  `test_integracion_pg17_34_trabajadores.py`.
- **Orquestador nocturno** (`TABLAS_TRABAJADORES`): incluye las dos tablas nuevas y `trabajadoras_ajustes_anuales`,
  que faltaba desde la 33. Las escrituras de la web en ellas se informan aparte y no hacen fallar el postcheck.
- `PENDIENTE`:
  - push y TRAB-34-D: hechos el 2026-11-16;
  - actualizar `probar_acceso_cf_trabajadores_web.py`, que aún lee `guardias_farmacia`;
  - la web confirma sus criterios D3 y D4, que no afectan al esquema.

### Hito TRAB-33-D: migración 33 desplegada en producción (2026-11-15)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación explícita de Pio. Evidencias en
`C:\ControlFarmacias\evidencias_trab_33_d\` (`SHA256SUMS.txt`, scripts READ_ONLY incluidos).

- **Puerta:** árbol limpio; migración idéntica a la de 11e846f (en `origin/main`), SHA LF
  `aa209e19ac9546749181c2725608110abedc35cb74c0b7c479f8fe50d33a0d35`; fuera de la ventana de las tareas.
- **Preflight READ_ONLY:** 7 precondiciones `PRECONDICIONES_OK`; captura pre `CAPTURA_OK` (marcas 28–32 presentes,
  ninguna de la 33; 0 locks, claims y `NORMALIZANDO`; flags `f|f|f|{PIO}`; módulo Trabajadores `{PIO,RITA}`).
- **Despliegue** (`desplegar_33.py`, una vez, 13:27:37–13:27:40 UTC): **`APLICADA`**; 7 precondiciones y 6
  postcondiciones OK (datos sin cambios, privilegios de la web, lectura y ACL, estructura y RLS, vacaciones,
  propietario).
- **Captura post y postcheck por fila** (`POSTCHECK_OK`): facturas, albaranes y conciliación, 0 filas cambiadas;
  Trabajadores, solo cambios de la 33: los 95 eventos reciben `anulado` = false (sin esa columna, idénticos al pre),
  12 trabajadoras y 202 filas de historial idénticas; `convenio_anual` vacía (ningún 30 aplicado) y
  `trabajadoras_ajustes_anuales` vacía. Esquema: solo la tabla nueva (94 → 95 objetos). La vista de horas excluye los
  anulados y conserva su ACL.
- **Decisiones de Pio (2026-11-15):** la web adapta su `ON CONFLICT` justo después del despliegue (Pio no crea
  eventos mientras); las filas del convenio 2026–2028 las crea la web.
- ~~`PENDIENTE`: la puerta de tareas de los preflights no consultaba «ControlFarmacias - Automatizacion
  Alliance»~~: hecho en COD-1611 (2026-11-16).

### Hito R12-08012619: enriquecimiento y conciliación de 08012619, 62 de 63 (2026-11-15)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio y con 11e846f en `origin/main`. Dos escrituras, cada
una lanzada una sola vez y sin reintento. Diseño en `pruebas/auditoria_encargo/DISENO.md` §3; evidencias en
`C:\ControlFarmacias\evidencias_r12_08012619\` (`SHA256SUMS.txt`).

- **Preflight READ_ONLY** (`enriquecimiento_readonly.py`, 07:52 y 12:30 UTC, idénticos): `PREFLIGHT_OK`; PDF del
  espejo con el SHA registrado; extracción autorizada con la 1.3.1 e identidad económica igual; payload exacto: 1
  albarán (08D50803), 0 movimientos y 0 vencimientos; 08D50803 = contador 294483 (SAFA, 14/10, PUC 7,42), sin reserva.
- **Snapshot por fila** (2AX, el de la noche): dos capturas previas idénticas (21 tablas, 23.495 filas).
- **R12** (`enriquecer_una_vez.py`, 12:32 UTC): `RETORNO`, clave idempotente igual a la prevista, 1 albarán añadido,
  0 movimientos y 0 vencimientos. **Postcheck por fila `POSTCHECK_OK`:** solo 2 filas nuevas, ambas de 08012619
  (08D50803, `ENCARGO`, `CARGO`, 7,10/7,42, de 117 a 118 albaranes, y el evento `FACTURA_ENRIQUECIDA`); ninguna
  cambiada, borrada ni ajena; 08012620–22, configuración, operación y Trabajadores idénticos. Elegibilidad:
  `TOTAL_NO_EXPLICADO` → `APTA_MIXTA`.
- **Plan 2BP:** solo 08012619, simula `CONCILIADA` −0,01. **Tanda de 1** (12:33 UTC): `TANDA_OK`; importe 12.867,73,
  explicado 12.867,74, diferencia −0,01 (tolerancia 0,50); 117 de 118 albaranes casados 1:1, 1 línea R17 y 3
  movimientos; clave igual a la del plan; postcheck 2AX OK, Trabajadores sin cambios.
- **Estado tras la tanda** (READ_ONLY, 13:20 UTC): facturas **62 `CONCILIADA` de 63**; solo queda HEFAME 0563834757
  (`PENDIENTE_CONCILIAR`). 68 conciliaciones.
- 08016545 (segundo documento con `ENCARGO`): sigue `PENDIENTE` de decisión de Pio.

### Hito AUTO-S: primera noche de sombra efectiva (14→15/11) (2026-11-15)

Revisión READ_ONLY (evidencias en `C:\ControlFarmacias\evidencias_noche_1411\`, `SHA256SUMS.txt`).

- Tareas: importación (21:00) y sincronización (21:30) con código 0; automatización Alliance 22:15:15 → 22:15:23,
  **código 0**.
- Informe `C:\ControlFarmacias\noches_auto\2026-11-14\`: SHA de `informe.json` y `resumen.txt` iguales a su
  `SHA256SUMS.txt`; `NOCHE_OK`, sin puertas fallidas, commit 5e7493b, límites 5 + 5; postcheck OK (0 filas cambiadas,
  0 ajenas; Trabajadores sin cambios).
- Fila `SOMBRA` en `cf_noches_automaticas` con contadores a 0 e `informe_sha256` igual al del fichero. **Solo escribió
  su fila:** en las 58 columnas de fecha de `public`, entre las 21:00 y las 22:00 UTC solo aparecen marcas de esa fila.
  Flags apagados.
- **Coherencia con los planes:** las 13 que reclamaría para normalizar son exactamente los 13 defectos en `ERROR` que
  dejaron las tandas 2BJ del 13/11 (10 con 2 intentos y 3 con 1; listadas las 5 primeras por el límite); conciliación:
  ninguna apta, como tras la tanda 2BP.

### Hito TRAB-33: migración 33 de Trabajadores, solo local (2026-11-14)

`CONFIRMADO POR TEST` (PostgreSQL 17 local). **Desplegada el 2026-11-15: ver «Hito TRAB-33-D».** Petición de la
web con OK de Pio; diseño en
`pruebas/auditoria_trab/DISENO_33.md`.

- `eventos_calendario.anulado` con unicidad solo entre no anulados. **La web debe cambiar su ON CONFLICT** a
  `on conflict (trabajadora_id, fecha, franja) where not anulado do nothing` (el anterior falla con la 33).
  `v_eventos_calendario_horas` excluye los anulados (decisión de Pio: un anulado nunca suma horas).
- `convenio_anual.vacaciones_dias_naturales` (+ `vacaciones_fuente`): 30 en las filas existentes de 2026–2028.
- Tabla `trabajadoras_ajustes_anuales` (días extra de vacaciones por trabajadora y año), con RLS por farmacia,
  escritura de `cf_trabajadores_web` sin DELETE, autor e historial, y lectura de `cf_lectura`.
- Rollback exacto al esquema 32 (falla cerrado con eventos anulados duplicados) y `desplegar_33.py` ensayado con la
  imitación del `postgres` de Supabase. Despliegue hecho (TRAB-33-D, 2026-11-15). `PENDIENTE`: el cambio del
  `ON CONFLICT` de la web.
- Base local de tests (2026-11-15): la suite completa agotaba el tmpfs del contenedor PostgreSQL («No space left on
  device») al sumarse las plantillas de la 33; `pg17_nueva_base` borra ahora sus bases al terminar cada test. Suite
  completa: 2957 tests en verde.

### Hito AUTO-S: primera noche de sombra (13→14/11) sin ejecutar y corrección de la clave (2026-11-14)

Revisión READ_ONLY (evidencias en `C:\ControlFarmacias\evidencias_auto_s\`, `SHA256SUMS.txt`):

- Tarea «ControlFarmacias - Automatizacion Alliance»: 13/11 22:15:00 → 22:15:02,75, **código 1**; las dos anteriores,
  código 0. Sin informe (`C:\ControlFarmacias\noches_auto` no existe), `cf_noches_automaticas` vacía y ninguna fila de
  `public` con marca de tiempo entre 22:10 y 22:45: **la noche no escribió nada**.
- **Causa** (reproducida READ_ONLY con los pasos previos al alta de la fila): `_cliente_productivo` salía con
  `CLIENTE_NO_DEMOSTRADO` porque solo entendía claves con formato de token; las series 2BJ/2BP ya aceptaban el formato
  `sb_secret_`.
- **Corrección (DECISIÓN DE PIO, 2026-11-14), solo local:** `_es_clave_de_servicio` en `noche_automatica.py`:
  `sb_secret_` = clave de servicio; `sb_publishable_` (anon) y cualquier otro formato, rechazados. Tests con claves
  ficticias del formato real, sin leer el fichero de credenciales. Tras la corrección, los pasos previos pasan con la
  clave real (`pasos_previos_tras_correccion.json`).
- Sin noche no hubo comparación con los planes 2BJ/2BP. La primera noche de sombra efectiva será la primera con este
  commit en `origin/main`.

### Hito ENCARGO: R10 con `ENCARGO`, adaptador Alliance 1.3.1 y pendientes de AUTO-A, solo local (2026-11-14)

`CONFIRMADO POR TEST`. Sin producción. Decisiones de Pio del 2026-11-14 (R10, D1 en 1.3.1, veredicto INCONCLUSO del
revisor) y del 2026-11-13 (pendientes del §9 del diseño AUTO-ALLIANCE). Diseño y banco en
`pruebas/auditoria_encargo/DISENO.md`; evidencias en `C:\ControlFarmacias\evidencias_encargo\` (`SHA256SUMS.txt`).

- **R10:** `ENCARGO` a secas es mercancía en CARGOS. Adaptador `alliance-local` **1.3.1**; autoridad del compositor
  automático en **1.3.1** (la 1.3.0 ya no la tiene).
- **Banco Alliance completo** (91 PDF del espejo, 78 `alliance-local`): solo cambian 2 filas `ENCARGO`, nada más:
  08D50803 (08012619, 7,42) y **08E58484 (08016545, 4,29)**, esta última no prevista. Las otras 3 facturas del
  documento de 08012619, idénticas.
- **R12 de 08012619: diseñado, NO ejecutado** (solo la línea 08D50803; payload exacto exigido: 1 albarán, 0
  movimientos y 0 vencimientos). `PENDIENTE` de confirmación de Pio. 08016545: `PENDIENTE` de decisión.
  *(Ejecutado el 2026-11-15: ver «Hito R12-08012619».)*
- **Pendientes de AUTO-A, hechos:** los tres textos desfasados; postchecks con Trabajadores aparte (noche: lectura
  propia e informativa en `postcheck.trabajadores`; series 2BJ/2BP: fuera del criterio 2AX e informado); `.bat`
  con registro en `logs\automatizacion_alliance.log` y ruta completa de Python, todavía en `SOMBRA`.
- **Barrera del revisor:** veredicto `INCONCLUSO` cuando un bloqueo impide comprobar una regla; INCONCLUSO + PASS
  posterior sobre la misma huella no bloquea; un FAIL real sigue bloqueando (REGLAS_CRITICAS, «Pruebas»).
- **Efecto en la noche:** desde el push, la tarea de sombra usa la 1.3.1 y el `.bat` nuevo. Si el commit no está en
  `origin/main` a las 22:15, la puerta git para la noche (commit con código por delante de `origin/main`).

### Hito AUTO-32-D: migración 32 desplegada en producción (2026-11-13)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio; despliegue ejecutado por Claude como `Usuari`, una vez,
sin reintento. Evidencias en `C:\ControlFarmacias\evidencias_auto_32_d` (`SHA256SUMS.txt`; scripts READ_ONLY
adaptados de TRAB-D en `scripts/`).

- **Puerta:** árbol limpio, HEAD = `origin/main` = `416c7c4`; la 32 del commit `136e1db`, SHA (LF)
  `f5ab7572…df009`, igual en disco y en la versión.
- **Precondiciones** 7/7 y **captura pre** `CAPTURA_OK` (16:50 UTC): 28–31 presentes, 32 ausente, flags apagados,
  Luna apagada, solo PIO, 0 locks, claims ni `NORMALIZANDO`, tareas con código 0.
- **`desplegar_32.py 136e1db f5ab7572…`: `APLICADA`** (17:13:12–17:13:15 UTC). Postcondiciones: datos sin cambios
  dentro de la transacción, tabla, lectura y ACL, configuración global.
- **Captura post** `CAPTURA_OK`. **Privilegios** `PRIVILEGIOS_OK` (READ_ONLY, sin nombrar el rol del sistema): RLS
  activa; `cf_lectura` con `SELECT` y sin escritura, única política (`cf_noches_automaticas_lectura_select`); el único
  beneficiario además del propietario y `cf_lectura` tiene `SELECT`, `INSERT` y `UPDATE`, sin `DELETE`, `TRUNCATE`,
  `REFERENCES` ni `TRIGGER`, y no es miembro del propietario ni superusuario (no puede borrar ni vaciar la tabla);
  nada para `anon`, `authenticated` ni PUBLIC. Tabla vacía.
- **Postcheck 2AX** frente a las referencias locales 31 y 32: solo cambian la tabla y su política, iguales a la
  referencia; fuera del alcance, idéntico (privilegios por defecto, `cf_configuracion`, filas, reservas, operación,
  aprobaciones). Veredicto estricto `POSTCHECK_CON_DIFERENCIAS` por una única diferencia: `trabajadoras` 7 → 12,
  altas hechas por Pio desde la web entre la captura pre y el despliegue (16:59–17:01 UTC). **DECISIÓN DE PIO
  (2026-11-13): postcheck aceptado.**
- **Mejora aprobada por Pio** (`PENDIENTE` del próximo commit con código, con los 3 textos desfasados del revisor de
  AUTO-A): en los postchecks, las tablas de Trabajadores se informan aparte y no hacen fallar el veredicto.
- `PENDIENTE` (con confirmación de Pio): AUTO-S (tarea de las 22:15 en modo `SOMBRA`), AUTO-ON y AUTO-R.

### Hito AUTO-COLA: series 2BJ y 2BP antes de la automatización (2026-11-13)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio por tanda. Evidencias en
`C:\ControlFarmacias\evidencias_auto_cola` (`SHA256SUMS.txt`).

- **Noche del 12 al 13/11** (READ_ONLY): tareas con código 0; 16 albaranes nuevos (PIO), 0 actualizados; 0
  documentos nuevos; revisiones R18 pendientes, las mismas (275128 y 275125).
- **Plan 2BJ** (READ_ONLY, 32 documentos): 12 `ERROR` (todos defectos de extracción) y 20 `PENDIENTE` (1 Alliance,
  16 no soportados, 3 defectos); ninguno sin predicción.
- **D3 ajustada (DECISIÓN DE PIO):** la serie no resuelve un defecto, solo le consume un intento (R3); los defectos se
  agotan con tandas antes de AUTO-ON (ese día y una pequeña cada día de AUTO-S).
- **Tandas 1–3 (5, 14 y 13):** `TANDA_OK` y postcheck 2AX OK; todo como el plan. 2 defectos a `REVISION` (4 de 4),
  13 en `ERROR`; 16 `PROVEEDOR_NO_SOPORTADO`. El Alliance de la posición 19 (08013055–58), `NORMALIZADA`: números
  y totales iguales al plan, fecha y n.º de albaranes iguales a la referencia local; persistencia 6,65 s.
- **Plan 2BP:** 08013055 simulaba `DIFERENCIA` 45,02 → PARADA. Diagnóstico READ_ONLY: el albarán 08D60064 (22/10,
  45,05) no estaba en Supabase; el resto era una línea R17 (08N16348 = 08N16348 + Q041105/2026, −0,01), redondeos
  de 1 a 1 (+0,03) y el PDF (−0,05). Pio lo corrigió en Farmatic y lanzó la sincronización manual (16:59): 08D60064
  como contador 298432.
- **Nuevo plan 2BP:** las 4 `CONCILIADA` (08013055 −0,03). **Tanda de 4:** `TANDA_OK`, postcheck 2AX OK; las 4
  `CONCILIADA`, como el plan.
- Cola: ningún `PENDIENTE`; 13 defectos en `ERROR` para agotar en AUTO-S. Siguen fuera de la conciliación
  0563834757 y 08012619 (`TOTAL_NO_EXPLICADO`).

### Hito AUTO-A: automatización Alliance, solo local (2026-11-12)

`CONFIRMADO POR TEST` (PostgreSQL 17 local). Sin producción, sin flags y sin tarea programada. Diseño, decisiones de
Pio y plan de hitos en `pruebas/auditoria_auto_alliance/DISENO.md`; reglas en REGLAS_CRITICAS («Extractores locales»,
D1, y «Automatización Alliance»).

- **Compositor automático** (`runtime_supabase/compositor_automatico.py`): autoridad solo `alliance-local` 1.3.0
  (**1.3.1** desde el Hito ENCARGO, 2026-11-14) con puente certificado; otro proveedor, layout o versión → `PROVEEDOR_NO_SOPORTADO_AUTOMATICO` (clase `NO_SOPORTADO`,
  R2). Sin Luna, solo PIO, tolerancia R11 certificada.
- **Lectura READ_ONLY** (`runtime_supabase/lectura_readonly.py`): copia en `src/` del lector, el cliente sustituto y
  la simulación de conciliación del 2AT (disparador `AUTOMATICO`); las series de `pruebas/` no cambian.
- **Orquestador nocturno** (`runtime_supabase/noche_automatica.py`): modos `SOMBRA` y `REAL`; guard por fecha; puertas;
  normalización y conciliación con límites (5 + 5, 20 + 20 tras 3 noches buenas, 60 min); simulación del n.º 1 antes
  de reclamar y resultado real = simulado; R18 por factura; criterio Alliance de la conciliación (R19); snapshot y
  postcheck 2AX por fila; informe en fichero (`informe.json`, `resumen.txt`, `SHA256SUMS.txt`) y fila de resumen.
- **Migración 32** (`cf_noches_automaticas`, + rollback): una fila por noche; lectura para `cf_lectura`; el rol del
  sistema con `SELECT`, `INSERT` y `UPDATE` explícitos, sin borrado (autorización de Pio para nombrarlo solo en la 32
  y su rollback). `pruebas/auditoria_auto_alliance/desplegar_32.py`: 7 precondiciones y postcondiciones (datos,
  tabla, lectura y ACL, configuración global); ensayado con la imitación del `postgres` de Supabase, segundo intento
  revertido y rollback al esquema 31.
- **`ejecutar_automatizacion_alliance.bat`** en modo `SOMBRA` (`.venv\Scripts\python.exe`; código de salida tal cual).
  `PENDIENTE` de AUTO-S: Pio lo compara con el `.bat` de importación antes de crear la tarea.
- **Tests:** `test_noche_automatica.py` (50, sin Docker) y `test_integracion_pg17_32_auto_alliance.py` (20): la 32 y
  su despliegue; noches de punta a punta (sombra sin más escritura que su fila; Alliance normalizado y HEFAME no
  soportado sin consumir intento; 08007969 conciliada con clave idempotente igual a la simulada y disparador
  `AUTOMATICO`; la siguiente que no cuadra, sin reclamar; guard; puertas; límites; noche anterior sin cerrar; fila
  ajena → parada; fase saltada con su flag apagado). Plantillas `32` y `32_rollback` en `pg17_local`.
- **Hallazgo del ensayo:** con los privilegios por defecto de Supabase, el acceso del rol del sistema a la tabla
  dependía del rol que la crea y conservaba `DELETE` y `TRUNCATE`; resuelto con la opción A de Pio (grants explícitos).
- ~~push; AUTO-COLA; AUTO-32-D~~: hechos el 2026-11-13 (ver arriba). `PENDIENTE` (con confirmación de Pio):
  AUTO-S; AUTO-ON; AUTO-R. Credencial de la sincronización: comprobar desde una sesión de `ControlFarmaciasRO` (baja
  prioridad).

### Hito TRAB-D: migración 31 desplegada en producción (2026-11-12)

Con confirmación expresa de Pio. `CONFIRMADO EN PRODUCCIÓN`. Evidencias y scripts de lectura en
`C:\ControlFarmacias\evidencias_trab_d` (con `SHA256SUMS.txt`).

- **READ_ONLY previo** (tras el push de Pio):
  - Puerta: HEAD = `origin/main` = `28b3972`, árbol limpio; SHA LF de la 31 `ee7129ed…`.
  - Noche del 11/11 y día (desde las 17:41 UTC del 11/11): tareas con resultado 0; 22 albaranes nuevos de PIO; 7
    actualizados (los de las aprobaciones R18); 46 conciliaciones (serie 2BP); 0 documentos nuevos, 0 NORMALIZANDO,
    0 claims; revisiones pendientes 275128 y 275125. Desde el final de la serie (10:28 UTC): 0 cambios.
  - Precondiciones 7/7 (17:36 UTC). Captura pre `CAPTURA_OK`: marcas 28, 29 y 30 presentes; objetos, funciones y
    rol de la 31 ausentes; puertas de tareas y operación en verde.
- **Despliegue** (`desplegar_31.py 28b3972 ee7129ed…`, 17:37 UTC, una vez): **APLICADA**. Precondiciones 7/7 y
  postcondiciones 6/6 (datos sin cambios, rol, privilegios de la web, ACL, RLS y módulo, propietarios).
- **Captura post `CAPTURA_OK`**: objetos, funciones y rol de la 31 presentes; huella de datos idéntica a la pre.
- **Postcheck 2AX `POSTCHECK_OK`:**
  - Alcance derivado de las referencias locales 30 y 31: 48 objetos (7 tablas, vista, secuencia, 4 funciones, 17
    políticas, 17 triggers y la ACL de `public`).
  - Pre→post solo cambian esos 48, iguales a la referencia 31; en la pre, iguales a la 30.
  - Fuera del alcance, todo idéntico; ninguna fila cambiada; configuración, operación, reservas, aprobaciones y
    privilegios por defecto idénticos.
- **Aislamiento `AISLAMIENTO_OK`** (READ_ONLY):
  - `farmacias_habilitadas` = `{PIO}`; automáticos y Luna en `false`; permiso por módulo solo `TRABAJADORES =
    {PIO,RITA}`.
  - Facturas, documentos, albaranes, cambios y aprobaciones: solo PIO.
  - `cf_trabajadores_web`: ningún privilegio (tabla, columna, secuencia ni función sensible) fuera de los objetos de
    la 31; en ninguna de las 15 tablas de facturas, albaranes, conciliación y configuración; sin pertenencias ni
    atributos privilegiados; 5 conexiones, tiempos de 60 s.
- **Contraseña** de `cf_trabajadores_web` fijada por Pio fuera del repositorio, con
  `password_encryption = 'scram-sha-256'` (el pooler rechaza otro formato; regla en REGLAS_CRITICAS).
- **Prueba de acceso** (`pruebas/auditoria_trab/probar_acceso_cf_trabajadores_web.py`, patrón de la de
  `cf_lectura`; ensayada contra PostgreSQL 17 local en `test_integracion_pg17_31_trabajadores.py`): host y puerto
  del pooler como argumentos, usuario `cf_trabajadores_web.vklaiuytvegkelgyspxc`, contraseña solo desde
  `CF_TRAB_PASSWORD` (nunca argumento ni impresa). Comprueba: conecta; lee las tablas, la vista y los permisos del
  módulo; un INSERT de prueba con autor escribe su historial y se deshace (rollback, sin filas residuales; solo
  consume un valor de la secuencia del historial); sin autor falla (`AUTOR_AUSENTE`); `DELETE` y leer facturas
  fallan (42501).
- **Prueba de acceso de Pio por el pooler (2026-11-12): `ACCESO_OK`.** **TRAB-D cerrado.**

### Hito TRAB: esquema de Trabajadores (migración 31, solo local, 2026-11-12)

`CONFIRMADO POR TEST` (PostgreSQL 17 local). Commit local, sin push. Producción no tocada. Diseño con OK final de Pio
en `pruebas/auditoria_trab/DISENO.md`; reglas en REGLAS_CRITICAS («Trabajadores»).

- **Migración 31** (`31_cf_trabajadores.sql` + rollback). Solo añade objetos; facturas, albaranes y conciliación no
  cambian y `farmacias_habilitadas` sigue en `{PIO}`.
  - **Tablas:** `cf_modulos_farmacias` (TRABAJADORES = {PIO,RITA}), `trabajadoras`, `convenio_anual`,
    `eventos_calendario` (único por trabajadora, fecha y franja), `guardias_farmacia`, `festivos` y
    `trabajadores_historial`.
  - **Vista** `v_eventos_calendario_horas`, con las horas por defecto.
  - **Triggers:** farmacia del módulo, evento dentro del alta, historial con autor (`AUTOR_AUSENTE`) y solo de
    inserción.
  - **RLS:** 17 políticas.
- **Rol de escritura de la web: `cf_trabajadores_web`.**
  - Sin contraseña en el repositorio: la fija Pio al desplegar.
  - `SELECT`, `INSERT` y `UPDATE` solo en las 5 tablas de datos; `SELECT` en el historial, en los permisos y en la
    vista.
  - Sin `DELETE` ni `TRUNCATE`; nada fuera del módulo.
- **`cf_lectura`:** lee el módulo.
- **Sin privilegios sobre el módulo:** anon, authenticated, el rol del sistema y PUBLIC (autorización de Pio para
  nombrar el rol del sistema solo en la 31 y su rollback).
- **`pruebas/auditoria_trab/desplegar_31.py`:**
  - 7 precondiciones READ_ONLY y 6 postcondiciones (datos, rol, privilegios de la web, ACL, RLS y módulo,
    propietarios);
  - ensayado con la imitación del `postgres` de Supabase;
  - el segundo intento se revierte;
  - el rollback, con la imitación, devuelve el esquema 30.
- **Tests:** `test_integracion_pg17_31_trabajadores.py` (73). Plantillas `31` y `31_rollback` en `pg17_local`.
- ~~`PENDIENTE` (con confirmación de Pio): push y despliegue (hito TRAB-D: preflight READ_ONLY, `desplegar_31.py` y
  contraseña del rol fijada por Pio)~~: hecho (ver «Hito TRAB-D»).

### Hito 2BP en producción: serie de conciliación cerrada, 57 de 59 (2026-11-12)

Producción escrita solo por `serie_conciliacion.py tanda`, con confirmación expresa de Pio; el resto, READ_ONLY.
Evidencias en `C:\ControlFarmacias\evidencias_2bp` (con `SHA256SUMS.txt`).

- **Correcciones de Pio en Farmatic (10–11/11)** de los 16 albaranes de las 12 facturas con `DIFERENCIA` del primer
  plan (5 entrados, importes corregidos, proveedores cambiados a SAFA, 08D33181/82 renumerados, 08V17175A borrado).
  Las sincronizaciones posteriores dejaron 8 `CAMBIO_IDENTIDAD` en `REVISION` y la ausencia de 275125; las
  diferencias de identidad no actualizan ningún campo hasta aplicar la aprobación R18.
- **Plan repetido tras R18 y dos sincronizaciones manuales de Pio (12/11):** las 45 elegibles simulan `CONCILIADA`;
  0563834757 y 08012619 no son elegibles. 08M35430 (contador 281942) recibió el importe del PDF (132,58) en la
  segunda sincronización, tras la aplicación de su identidad.
- **Tandas:** 1 (08006570; se lanzó con tamaño 1 por error: el argumento de `tanda` es el número de facturas), y con
  el plan nuevo 4, 20, 20 y 1 (10:10–10:28 UTC). Todas `TANDA_OK` y postcheck 2AX `POSTCHECK_OK`; en las 46, resultado
  real = plan (`CONCILIADA`, misma diferencia, misma clave idempotente), 0 intentos de fallo, sin claims.
- **Recuentos:** facturas `CONCILIADA` 11 → 57 y `PENDIENTE_CONCILIAR` 48 → 2; conciliaciones 17 → 63 (`MANUAL_ONE_SHOT`
  5 → 51); albaranes, líneas extraídas, movimientos y documentos sin cambios por la serie; flags y configuración
  intactos.
- `PENDIENTE`: 0563834757 (Hefame, sin analizar) y 08012619 (7,40 sin explicar a nivel de documento; posible
  albarán 08D50803 de 7,42 sin demostrar).

### R18 del 12/11: 7 aprobaciones de identidad de Pio aplicadas (2026-11-12)

Producción escrita solo por Pio con `pruebas/auditoria_2bf/aplicar_aprobacion.py` (registrar como Usuari; informe y
aplicar como ControlFarmaciasRO); capturas y comparaciones READ_ONLY. Evidencias en
`C:\ControlFarmacias\evidencias_r18_1111` (con `SHA256SUMS.txt`).

- **Aprobadas y aplicadas (aprobaciones 2–8):** 288315 y 288644 (Hefame, número Q04…/2026 → 4127654105 y
  4127689557), 286622, 294798 y 281942 (proveedor 5091 / 0001 / 154 → 0002, SAFA), 292543 (08D33182 → 08D33181) y
  292579 (08D33182A → 08D33182; aplicada después de 292543 por la restricción `albaranes_numero_unico`).
- **Comprobaciones:** paso 0 sin cambios desde la sincronización manual y valores anteriores iguales a los de cada
  aprobación; registro `REGISTRO_OK` (solo las 7 filas nuevas) y aplicación `APLICACION_OK` (solo `numero_albaran`,
  `id_proveedor` y `fecha_actualizacion` de los 7; una aplicación por contador que resuelve su revisión; nada más).
- **275128 (08V17175A → 08V17175) excluida** por decisión de Pio: su identidad nueva la ocupa 275125, ausente en
  Farmatic. Sigue en `REVISION`; la línea 08V17175 de 08006568 casa con 275128 por la letra final.
- **Ausencia de 275125 (08V17175, 20,87) abierta** por decisión de Pio (era un duplicado erróneo). `MEJORA FUTURA`:
  un camino para cerrar ausencias aceptadas por Pio, que hoy no son aprobables («nunca se borra un albarán»), y
  liberar la identidad que ocupan.

### Hito 2BS: huecos en `barreras_agentes` (solo local, 2026-11-10)

`CONFIRMADO POR TEST`. Commit local, sin push. Origen: en la sesión WEB-COMMIT, tras dos bloqueos, el agente leyó
`logs/agentes` con Glob y buscó la clave del sistema con otro separador; se comprobó que no hubo exposición de claves.

- **`logs/agentes`** queda bloqueado para Read, Glob, Grep, Edit, Write y NotebookEdit, no solo para la shell:
  - por ruta, por texto normalizado y por la raíz de Glob o Grep;
  - con el directorio de logs configurado incluido;
  - `settings.json` deniega además `Read(/logs/agentes/**)`.
- **T2 de `revisor-reglas`:** el revisor deja de leer el registro de suites y ejecuta `tests/consultar_suite.py`.
  - Es de solo lectura, sin argumentos, y tiene un `allow` exacto en `settings.json`.
  - Responde `PASS`/`FAIL` con el resumen de la línea válida para la huella actual, usando la misma búsqueda que la
    barrera de commit.
  - La definición del revisor está actualizada.
- **Clave del sistema:** se compara el texto normalizado (minúsculas, sin separadores ni comodines) con la forma
  normalizada del rol y de `SUPABASE_KEY`. Se aplica en rutas, patrones, comandos y URL de todas las herramientas; el
  contenido que se escribe no se analiza.
- **Falso positivo:** solo el subcomando real `git [opciones globales] commit` activa la barrera de commit (también
  `commit-tree`, y los alias y `Start-Process` por fallo cerrado). `git merge --no-ff --no-commit` ya no la activa.
- **REGLAS_CRITICAS:**
  - los dos incidentes como ejemplos prohibidos (el de WEB-COMMIT y el cambio a Edit tras un bloqueo en este mismo
    hito, autorizado por Pio a posteriori);
  - la regla permanente sobre nombrar el rol del sistema (solo el hook y su test, y solo por orden expresa) y la de
    nombrar `logs/agentes` como texto en `docs/*.md`;
  - la R9 de lectura ampliada a cualquier presentación de la web (DECISIÓN DE PIO).
- **Tests** en `test_hook_barreras_agentes.py` y `test_configuracion_permisos.py`: cada hueco con todas las
  herramientas y agentes, el falso positivo, la consulta de suites (PASS, FAIL en 6 casos, la última manda, solo
  documentación, no escribe) y las reglas de `settings.json`.
- **Documentación:** `docs/modulos/barreras_agentes.md`.

### Hito 2BR-D: migración 30 desplegada en producción (2026-11-10)

Con confirmación expresa de Pio. `CONFIRMADO EN PRODUCCIÓN`. Evidencias en `C:\ControlFarmacias\evidencias_2br_d`
(con `SHA256SUMS.txt`).

- **Repetición READ_ONLY** tras el push de Pio:
  - Puerta: HEAD = `origin/main` = `26c64dc`, árbol limpio.
  - Precondiciones 9/9 a las 12:13 UTC.
  - Captura pre `CAPTURA_OK`. Con la opción A exige los 744 detalles y las 9 precondiciones en la misma
    instantánea. Conteos, resumen y huellas idénticos a los de las 07:20 UTC.
- **Despliegue** (`desplegar_30.py 26c64dc e39dd149…`, 12:22 UTC, una vez): **APLICADA**. Precondiciones 9/9 y
  postcondiciones 5/5: datos sin cambios, relleno, valores previos, privilegios y propietarios.
- **Captura post `CAPTURA_OK`:**
  - marcas 28, 29 y 30 presentes;
  - la huella del resto de cada detalle (`provenance` incluida), las facturas, las conciliaciones y las reservas,
    idénticas;
  - 954 detalles con importes (963 menos los 9 `SIN_COINCIDENCIA` sin línea del PDF).
- **Postcheck 2AX `POSTCHECK_OK`:**
  - El alcance, derivado de las referencias locales 29 y 30, son 3 objetos: `cf_detalles_por_linea`,
    `cf_persistir_conciliacion` y la tabla de valores previos.
  - Pre→post solo cambian esos 3, iguales a la referencia 30; en la pre eran iguales a la 29.
  - Fuera del alcance, todo idéntico: privilegios por defecto, configuración, operación, reservas, documentos y
    aprobaciones.
  - Solo cambian filas de `conciliacion_detalles`: 245 de 963, ninguna nueva ni borrada.
- **Relleno `RELLENO_OK`**, igual al previsto antes del despliegue:
  - 718 detalles de septiembre conservan sus valores;
  - 26 pasan a `NO_EVALUABLE`;
  - los 219 que estaban en NULL quedan rellenados;
  - valores previos guardados tal cual en la tabla de valores previos.
- Resumen por tipo tras el relleno:
  - `MOVIMIENTO_NO_FARMATIC`: `NO_EVALUABLE` 26.
  - `SIN_COINCIDENCIA`: `DIFERENCIA` 282, `NO_EVALUABLE` 9.
  - `UNO_A_UNO`: `COINCIDE` 641, `DIFERENCIA` 2, `NO_EVALUABLE` 1.
  - `UNO_A_VARIOS`: `COINCIDE` 2.
- Siguiente paso, con confirmación de Pio: plan y tandas del 2BP.

### Hito 2BR-D: preflight de la migración 30 parado en la precondición 3; opción A de Pio (2026-11-10)

Producción solo leída (READ_ONLY). Evidencias y scripts de lectura en `C:\ControlFarmacias\evidencias_2br_d`
(con `SHA256SUMS.txt`).

- Puerta: HEAD = `origin/main` = `caa00be`, árbol limpio; SHA LF de la 30 `e39dd149…6d2` (igual al del commit).
- Noche del 9/11: tareas con resultado 0; 50 albaranes nuevos de PIO; la resincronización de la ventana dejó 2
  `CAMBIO_IDENTIDAD` en `REVISION` (sin aplicar) y actualizó PUC y descuento de otros 2 (Hefame; ninguno reservado);
  0 documentos nuevos (3 en `PENDIENTE` desde el 6/11), 0 NORMALIZANDO, 0 claims, 0 ejecuciones; 17 conciliaciones,
  11 `CONCILIADA` y 48 `PENDIENTE_CONCILIAR`.
- **Precondiciones 8/9: PARADA en la 3** («importes por línea todos NULL»): 744 de los 963 detalles ya tienen
  importes. Son de las conciliaciones de septiembre (2I–2AA, persistencia anterior a la 24); las 5 de octubre (24)
  están en NULL. La base local de tests reproducía el esquema, no esos datos.
- **DECISIÓN DE PIO (opción A):** rellenar las 17 con la fórmula única; precondición 3 = exactamente los 744 detalles
  de las 12 de septiembre con su huella (`92d7aa84…38ad`, capturada READ_ONLY); valores antiguos a la tabla de valores
  previos; `provenance` intacta. La migración 30 no cambia (mismo SHA); cambia `desplegar_30.py` (precondición 3
  parametrizada y `RELLENO_PREVISTO`, la simulación de solo lectura del relleno). Con ella, precondiciones 9/9
  (READ_ONLY).
- **Relleno previsto (READ_ONLY):** de los 744, 718 conservan sus valores y 26 pasan a `NO_EVALUABLE`: 16
  movimientos, 9 `SIN_COINCIDENCIA` sin línea del PDF y la fila `UNO_A_UNO` de 08009277 (abajo). Los 219 en NULL
  reciben los de su línea.
- **Fila `UNO_A_UNO` con diferencia antigua distinta de PDF − Farmatic:** factura 08009277, conciliación `79e6b0e1`
  (intento 2, no vigente), orden 6; albarán Farmatic 08C49481 (contador 283463, PUC 414,75), ligado al movimiento del
  PDF «ABONOS AGRUPADOS 08C61795» (−414,76), sin línea de albarán del PDF; aplicado −414,75. Antes: PDF −414,76,
  Farmatic 414,75, diferencia −0,01 (= PDF − aplicado), `COINCIDE`. Después: PDF vacío, Farmatic −414,75, diferencia
  vacía, `NO_EVALUABLE` (la fórmula solo lee líneas de albarán del PDF).
- Tests (`test_integracion_pg17_2br.py`, 26): escenario como el de septiembre; la precondición 3 PARA en 8 casos;
  relleno = `RELLENO_PREVISTO` = `cf_detalles_por_linea`, valores previos exactos, `provenance` intacta y rollback
  exacto; ensayo de `desplegar_30.py` con esos datos.
- ~~`PENDIENTE` (con confirmación de Pio): push y repetir el 2BR-D (puerta, precondiciones, captura pre) y
  despliegue~~: hecho (ver «Hito 2BR-D: migración 30 desplegada en producción»).

### Hito 2BP: serie supervisada de conciliación (solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-09, commit local (sin push). Producción no tocada. Diseño en
`pruebas/auditoria_2bp/DISENO.md`.

- **`serie_conciliacion.py`**: `plan` READ_ONLY (simulación de cada factura elegible en el orden del selector, en
  cadena por las reservas R15, con resultado y diferencia previstos y clave idempotente) y `tanda` (confirmación de
  Pio por tanda; 5 y luego hasta 20; puertas git, operación, tareas y **migración 30 desplegada**; simulación inmediata
  igual al plan; **PARADA si el n.º 1 simula DIFERENCIA**, salvo decisión de Pio para esa factura y esa diferencia;
  2AX por fila tras cada ejecución y postcheck de la tanda también al parar).
- **Hallazgo:** el simulador del 2AT (`auditoria_readonly._simular`) no reconstruía las referencias de la 28 y
  simulaba `FARMACIA_DOCUMENTO_NO_DEMOSTRABLE` en todas las facturas; corregido como en el worker.
- Tests: `test_serie_conciliacion_2bp.py` (24).
- ~~`PENDIENTE` (Pio): desplegar la 30, plan READ_ONLY en producción y primera tanda~~: hecho (ver «Hito 2BP en
  producción: serie de conciliación cerrada, 57 de 59»).

### Hito 2BR: detalle por línea en la conciliación (migración 30, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-09, commit local (sin push). Producción no tocada. Diseño en
`pruebas/auditoria_2br/DISENO.md`.

- **Hallazgo de la web:** `conciliacion_detalles` guardaba `importe_documental`, `importe_farmatic` y `diferencia` en
  NULL y en cada línea el estado de la factura.
- **Migración 30** (`30_cf_detalle_por_linea.sql` + rollback, generadas por `generar_migracion_30.py` desde la 24):
  `cf_detalles_por_linea` calcula por detalle el importe del PDF, el de Farmatic, la diferencia y el estado de su
  línea (tolerancia por línea 0,05; R17 con la misma diferencia en los dos detalles; movimientos `NO_EVALUABLE`).
  `cf_persistir_conciliacion` guarda esos valores y rechaza `DETALLE_LINEA_NO_COINCIDE` si el resultado trae otros.
  Relleno determinista, una vez, de los detalles existentes (en producción, las 17 conciliaciones) con valores previos
  guardados para el rollback; el resultado de las facturas y conciliaciones no cambia.
- **Código:** `valores_por_linea` (espejo de la función) y `importe_documental` en cada detalle de albarán; el payload
  lleva los cuatro valores.
- **`desplegar_30.py`** ensayado con el rol que imita al `postgres` de Supabase (precondiciones 9, postcondiciones 5,
  segundo intento revertido, rollback con la imitación).
- **Decisiones de Pio (2026-11-09):** movimientos `NO_EVALUABLE`; cambio de clave idempotente aceptado; primero
  desplegar la 30 y después conciliar.
- `PENDIENTE` (con confirmación de Pio): push, preflight y despliegue de la 30.

### Hito 2BQ: base local de tests alineada con Supabase (2026-11-06, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), commit local (sin push). Producción no tocada (la comparación usa las
capturas READ_ONLY del intento 3 del 2BN-D, sin conectar). Evidencias en `C:\ControlFarmacias\evidencias_2bq`
(con `SHA256SUMS.txt` y el script de comparación).

- **Base (`sql/staging/00_baseline_controlfarmacias.sql`):** columna `observaciones` en la tabla antigua `facturas`
  (la 06 la conserva en `documentos_facturas`, en su posición productiva tras `requiere_revision`); índices
  `albaranes_fecha_idx` y `albaranes_proveedor_idx`; USAGE explícito sobre el esquema `public` para `anon`,
  `authenticated`, `postgres` y el rol del sistema.
- **`sql/staging/08_supabase_alineacion.sql`** (nuevo; solo base local, nunca producción), aplicado por la plantilla
  19 entre el rollback de la 19 y la 19: copia de `rls_auto_enable()` (recibe la ACL productiva de los privilegios
  por defecto de Supabase vigentes en ese punto) y la ACL productiva de `cf_historial_append_only()`,
  `cf_resultado_conciliacion()`, `cf_set_updated_at()` y `cf_solicitar_reprocesado()` (deuda 2AS).
- **Plantilla 29:** la migración se aplica con la imitación del `postgres` de Supabase (`cf_postgres_supabase`), que
  queda con ADMIN sobre `cf_lectura` (INHERIT y SET no); la referencia local del preflight 2BN-D registra esa
  pertenencia como de `postgres`.
- **Comparación estricta (sin excepciones)** de las referencias locales 28 y 29 con las capturas pre y post del
  intento 3: **0 diferencias** en 116 y 122 objetos (todos los de `public`, triggers, compresión, roles de las
  políticas, ACL de `public` y rol); alcance de la 29 idéntico sin excepciones. Las excepciones del 2BC, del 2AS y
  del 2BN-D dejan de hacer falta.
- **Exclusión explícita:** los esquemas internos de Supabase (`auth`, `storage`, `graphql`, `realtime`, `vault`,
  `pgsodium`, `pgsodium_masks`, `supabase_functions`, `net`, `cron`) quedan fuera de la comparación con la
  referencia local (ver REGLAS_CRITICAS). Tampoco se reproducen los privilegios por defecto de `supabase_admin`: el
  postcheck solo los compara antes y después.
- **Excepción expresa de Pio (una vez)** para nombrar el rol del sistema en dos ediciones de `sql/staging/` (registrada
  en REGLAS_CRITICAS).
- Tests: `test_integracion_pg17_2bq.py` (5) y ajustes en los de la 2BN y en la lista de staging.

### Hito 2BN-D: migración 29 en producción al tercer intento (2026-11-05 y 2026-11-06)

Con confirmación expresa de Pio. Evidencias en `C:\ControlFarmacias\evidencias_2bn_d` (con `SHA256SUMS.txt`).
Script READ_ONLY: `pruebas/auditoria_2bn_d/preflight_readonly.py` (patrón 2BM-D; captura además los roles de cada
política, la ACL de los esquemas y el rol, que la huella del 2AZ no recoge).

- Puerta: HEAD = `origin/main` = `623b4c2`. Precondiciones 9/9; captura pre `CAPTURA_OK` (18:26 y 18:31 UTC,
  idénticas). Alcance de la 29 derivado de las referencias locales 28/29: 46 objetos.
- `comparar_pre`: 43/46 iguales a la referencia 28. Las 3 diferencias son deuda de baseline conocida (2AS y
  excepción del 2BC): índices `albaranes_fecha_idx` y `albaranes_proveedor_idx`, columna
  `documentos_facturas.observaciones` y permisos propios de Supabase sobre el esquema `public`. **Excepción
  aprobada por Pio** para el postcheck, solo en esos 3 objetos: en las dos tablas, pre→post solo cambia la ACL (y, en
  `albaranes`, el alta de la política nueva de la 29), igual a la referencia 29, con índices y columna idénticos; en
  `public`, solo se añade `cf_lectura` con USAGE. Implementada en `comparar_despliegue` y ensayada (9 casos
  negativos).
- **Despliegue** (`desplegar_29.py 623b4c2 5f13fa02…`, 18:32 UTC, una vez): **REVERTIDA**. `permission denied to
  alter role` (*Only roles with the SUPERUSER attribute may alter roles with the SUPERUSER attribute*). Causa: en
  Supabase `postgres` no es superusuario (PostgreSQL 17.6; CREATEROLE, REPLICATION y BYPASSRLS) y la 29 repetía los
  atributos en un `ALTER ROLE … NOSUPERUSER`; los tests locales aplicaban como superusuario. Sin reintento.
- Captura post READ_ONLY: idéntica a la pre (sin rol, sin políticas nuevas, filas, operación y configuración sin
  cambios). Producción intacta.
- Noche del 4/11 (desde las 19:30 UTC hasta las 18:28 UTC del 5/11): tareas con resultado 0; 32 albaranes nuevos de
  PIO, ninguno actualizado, 0 cambios; 5 documentos nuevos en `PENDIENTE`; 0 NORMALIZANDO, 0 claims; las 86
  ejecuciones son de las tandas de la mañana del 5/11 (07:07–08:23 UTC).
- **Corrección (local, aprobada por Pio):** la 29 fija los atributos solo en `CREATE ROLE`; postcondiciones sin
  cambios. Nuevo SHA LF de la 29: `0e2525165a5400b9994fcc6efff1e0f87348372f802b4f02cef2f49dfeb7698e`. Ensayo de
  despliegue y rollback con el rol `cf_postgres_supabase`, que imita al `postgres` de Supabase (norma en
  REGLAS_CRITICAS); con la 29 antigua el ensayo se revierte igual que en producción.
- **Segundo intento (2026-11-06)**, con confirmación expresa de Pio. Evidencias en
  `C:\ControlFarmacias\evidencias_2bn_d\intento_2`. Puerta HEAD = `origin/main` = `8c6f35c`; referencias locales
  con la 29 corregida idénticas a las del primer intento (mismo alcance, 46 objetos); precondiciones 9/9; captura
  pre `CAPTURA_OK` (07:59 UTC; frente al 5/11 solo cambian las 33 altas de albaranes de la noche); `comparar_pre`
  con las 3 diferencias de la excepción y nada más. Noche del 5/11: tareas con resultado 0, 33 albaranes nuevos de
  PIO, 0 cambios, 0 documentos nuevos, 0 NORMALIZANDO, 0 claims, 0 ejecuciones.
- **Despliegue** (`desplegar_29.py 8c6f35c 0e252516…`, 08:02 UTC, una vez): **REVERTIDA** por
  `POSTCONDICIONES_NO_CUMPLIDAS` (`privilegios: false`; datos, rol y políticas en verde). Causa:
  `public.rls_auto_enable()` (función de Supabase que activa RLS en las tablas nuevas; solo en producción, deuda
  aceptada) es `SECURITY DEFINER`, devuelve `event_trigger` y la ejecuta `PUBLIC`; la postcondición la contaba como
  función privilegiada. No se puede llamar directamente (*trigger functions can only be called as triggers*,
  comprobado en local). Sin reintento. Captura post READ_ONLY idéntica a la pre: producción intacta.
- **Corrección (local, aprobada por Pio):** la postcondición de privilegios de `desplegar_29.py` excluye también
  las funciones que devuelven `event_trigger` (la 29 no cambia: SHA LF `0e252516…`). El ensayo de despliegue crea
  una copia local de `rls_auto_enable()` con los permisos de producción (`pg17_local.copia_rls_auto_enable`; la
  concesión al rol del sistema no se reproduce, no afecta a `cf_lectura`); un test comprueba que `cf_lectura` no
  puede llamarla. Con el script anterior el ensayo se revierte igual que en producción.
- **Tercer intento (2026-11-06)**, con confirmación expresa de Pio. `CONFIRMADO EN PRODUCCIÓN`. Evidencias en
  `C:\ControlFarmacias\evidencias_2bn_d\intento_3`. Puerta HEAD = `origin/main` = `e1320ee`; referencias locales
  idénticas (46 objetos); 0 cambios desde las 07:58 UTC; precondiciones 9/9; captura pre `CAPTURA_OK` (10:05 UTC,
  idéntica a la del intento 2); `comparar_pre` con las 3 diferencias de la excepción y nada más.
- **Despliegue** (`desplegar_29.py e1320ee 0e252516…`, 10:10 UTC, una vez): **APLICADA**; postcondiciones 4/4
  (datos, rol, privilegios, políticas).
- Captura post `CAPTURA_OK` (marcas 28 y 29). Rol `cf_lectura`: LOGIN, sin atributos privilegiados, 5 conexiones,
  solo lectura por defecto, miembro de ningún rol, USAGE en `public`. Postcheck 2AX: solo cambian los 46 objetos del
  alcance; fuera de alcance, filas, configuración, operación, reservas, aprobaciones y privilegios por defecto
  idénticos; excepción de los 3 objetos cumplida; 45/46 iguales a la referencia 29. **Única diferencia:**
  `rol:cf_lectura`, campo `miembros`: `postgres` con ADMIN sí, INHERIT no y SET no (concedido por `supabase_admin`).
  PostgreSQL 16+ la crea sola cuando el rol lo crea un no superusuario; la referencia local se crea como superusuario.
  No da permisos a `cf_lectura`; permite a `postgres` administrarlo (contraseña y ajustes). **Excepción aceptada
  (DECISIÓN DE PÍO):** solo ese campo y solo con esas opciones.
- **Prueba de acceso** (`pruebas/auditoria_2bn_d/probar_acceso_cf_lectura.py`, ensayada contra PostgreSQL 17 local):
  host y puerto del pooler como argumentos, usuario `cf_lectura.vklaiuytvegkelgyspxc`, contraseña solo desde
  `CF_LECTURA_PASSWORD` (nunca argumento ni impresa). Comprueba conexión TLS, conteos de facturas, conciliaciones y
  documentos, solo PIO visible, y que un INSERT y una RPC de escritura fallan (cada uno en una transacción READ WRITE
  que se deshace siempre).
- **Prueba de acceso de Pio (2026-11-06): `ACCESO_OK`.** Contraseña fijada por Pio fuera del repositorio; por el
  pooler: 59 facturas, 17 conciliaciones y 188 documentos, solo PIO visible, INSERT y RPC de escritura rechazados con
  42501. **2BN cerrado.**
- `PENDIENTE`: adaptar la web y los preflights a `cf_lectura`.
- **Hecho en el 2BQ** (antes `PENDIENTE PRIORITARIO`, Pio, 2026-11-06): alinear la base local de tests con Supabase: `rls_auto_enable()`,
  índices `albaranes_fecha_idx` y `albaranes_proveedor_idx`, columna `documentos_facturas.observaciones`, ACL del
  esquema `public` (y los privilegios por defecto de Supabase de la deuda 2AS) y la pertenencia automática del
  creador en los roles nuevos (referencias locales generadas con el rol que imita al `postgres` de Supabase). Los
  dos despliegues revertidos de la 29 y la diferencia del postcheck se debieron a diferencias entre local y Supabase.

### Hito 2BN: rol de solo lectura `cf_lectura` (migración 29, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-05, commit local (sin push). Producción no tocada. Diseño en
`pruebas/auditoria_2bn/DISENO.md`.

- **Migración 29** (`29_cf_rol_lectura.sql` + rollback): rol `cf_lectura` con LOGIN y sin atributos privilegiados,
  transacciones de solo lectura por defecto, **sin contraseña en el repositorio** (la fija Pio fuera). `SELECT`
  solo sobre una lista cerrada de 20 tablas y 4 vistas de `public` (facturas y sus hijas, documentos, historial,
  ejecuciones, conciliaciones, detalles, reservas, albaranes y sus cambios y aprobaciones, proveedores,
  configuración y las vistas de la web). Sin escritura, secuencias ni `EXECUTE`; sin acceso a esquemas de secretos.
- **RLS coherente:** las 15 políticas de lectura de `authenticated` se aplican también a `cf_lectura`; las 5 tablas
  de albaranes y reservas reciben una política equivalente (farmacias habilitadas).
- **Tests** (`test_integracion_pg17_2bn.py`, 42; 44 tras el 2BN-D): lectura de lo previsto y nada más, RLS por farmacia, escrituras y
  RPC denegadas, inicio de sesión real en solo lectura, atributos y credencial, rollback, `desplegar_29.py` ensayado.
- Desplegada en producción el 2026-11-06 y prueba de acceso de Pio `ACCESO_OK` (ver Hito 2BN-D). `PENDIENTE`:
  adaptar la web y los preflights a `cf_lectura`.

### Hito 2BM-D: migración 28 en producción (2026-11-03)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio. Evidencias en `C:\ControlFarmacias\evidencias_2bm_d`
(con `SHA256SUMS.txt`). Script READ_ONLY: `pruebas/auditoria_2bm_d/preflight_readonly.py`.

- Puerta: `origin/main` = HEAD = `85241ba`, árbol limpio.
- La huella de esquema del 2AZ no recoge triggers ni la compresión de las columnas, que la 28 cambia: el preflight
  los captura aparte (también en las referencias locales) y entran en el alcance y en el postcheck. Alcance: 15
  objetos (6 funciones, el trigger `facturas_materializar_referencia` y la compresión de 8 columnas).
- Precondiciones 9/9, captura pre `CAPTURA_OK`, `ESQUEMA_27_CONFIRMADO`.
- `desplegar_28.py` una vez (commit `85241ba`, SHA LF `34b18e04…`): `APLICADA`, datos sin cambios, objetos y
  privilegios de la 28 correctos.
- Captura post `CAPTURA_OK` (marcas de la 28 y de la 27) y postcheck 2AX `POSTCHECK_OK`: solo cambian los 15
  objetos del alcance, iguales a la referencia local 28; filas, configuración, operación, reservas y aprobaciones
  idénticas. Objetos públicos 74 → 78; triggers públicos 13 → 14.
- **Noche del 2026-11-03** (READ_ONLY, evidencias en `C:\ControlFarmacias\evidencias_noche_0311`): las dos tareas
  terminaron con resultado 0 (20:00 y 20:30 UTC). 46 albaranes nuevos de PIO (fechas 2–3/11), ninguno
  actualizado, 0 cambios de albarán, 0 documentos nuevos, 0 NORMALIZANDO, 0 claims, 0 ejecuciones de
  normalización.
- **Serie 2BJ:** reanudada con las tandas 10 y 11 (ver "Serie 2BJ en producción").
- **Noche del 2026-11-04** (READ_ONLY, evidencias en `C:\ControlFarmacias\evidencias_noche_0411`): las dos tareas
  terminaron con resultado 0. 32 albaranes nuevos de PIO (fechas 3–4/11), ninguno actualizado, 0 cambios de
  albarán, 5 documentos nuevos en `PENDIENTE` (al final de la cola, fuera del plan), 0 NORMALIZANDO, 0 claims;
  las 10 ejecuciones del periodo son las de la tanda 10.

### Hito 2BM: persistencia multifactura ligera (migración 28, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-03, commit local (sin push). Producción no tocada. Diseño,
diagnóstico y medición en `pruebas/auditoria_2bm/DISENO.md`; evidencias en `C:\ControlFarmacias\evidencias_2bm_diag`.

- **Migración 28** (`28_cf_persistencia_multifactura_ligera.sql` + rollback, generadas por
  `generar_migracion_28.py` desde la 27). Decisiones de Pio:
  - `lz4` en las columnas jsonb grandes (valores nuevos);
  - el `resultado_json` de la multifactura guarda referencias a `facturas.datos_extraidos` (completo) en lugar de
    las facturas que persiste la propia ejecución; histórico conservado con el trigger
    `facturas_materializar_referencia` (copia completa en toda ejecución del documento que la referencia, antes
    de que cambie `datos_extraidos` o se borre la fila);
  - sin copias del payload (núcleo de normalización de 9 parámetros) e identidad calculada una vez;
  - firma de la solicitud sin objeto intermedio; las repeticiones de ejecuciones con la firma de la 15–27 se
    comprueban con esa fórmula.
- **Conciliación:** la revalidación de farmacia reconstruye la lectura completa desde `datos_extraidos`
  (`reconstruir_resultado_json`; una referencia sin su fila falla cerrado).
- **Serie:** la puerta de la 27 comprueba por nombre de función (compatible con la 28).
- **Medición** (posición 122, sentencia exacta de PostgREST, ajustes de producción): 1,22 s con la 27 →
  **0,52–0,55 s** con la 28 (objetivo de Pio ≤ 0,55 s; ≈ 4 s en producción con factor ≈ 7, `INFERIDO`).
- **Tests** (`test_integracion_pg17_2bm.py`, 30): equivalencia 27 = 28 en los 9 escenarios del 2BK (lectura
  reconstruida), referencias y trazabilidad, firma nueva y antigua, histórico de relecturas, conciliación,
  rollback (esquema 27 y `resultado_json` al formato 27), privilegios, `lz4` y `desplegar_28.py` ensayado.
- `PENDIENTE` (con confirmación de Pio): preflight y despliegue de la 28 con postcheck 2AX; reintentar el
  Alliance de la posición 82 y medir el tiempo real; con ese factor, decidir la evidencia en tabla aparte antes de
  la posición 122.

### Hito 2BL-D: migración 27 en producción (2026-11-03)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio. Evidencias en `C:\ControlFarmacias\evidencias_2bl_d`
(con `SHA256SUMS.txt`). Script READ_ONLY: `pruebas/auditoria_2bl_d/preflight_readonly.py`.

- Puerta: `origin/main` = HEAD = `b7e76e1`, árbol limpio.
- Referencias locales 26/27 y alcance (4 funciones: `cf_ejecucion_persistida` nueva, los dos núcleos y el
  envoltorio de 7 parámetros). Precondiciones 9/9, captura pre `CAPTURA_OK`, `ESQUEMA_26_CONFIRMADO`.
- `desplegar_27.py` una vez (commit `6426899`, SHA LF `26eb8953…`): `APLICADA`, datos sin cambios, objetos y
  privilegios de la 27 correctos.
- Captura post `CAPTURA_OK` (marcas de la 27, incluidas las de la puerta de la serie) y postcheck 2AX
  `POSTCHECK_OK`: solo cambian los 4 objetos del alcance, iguales a la referencia local 27; filas, configuración,
  operación, reservas y aprobaciones idénticas. Objetos públicos: 73 → 74.
- **Serie 2BJ:** sigue en pausa hasta nueva confirmación de Pio. El Alliance de la posición 57 conserva 2 de 4
  intentos; con la 27, su reintento persistiría con `<clave>:intento:3`.

### Hito 2BL: un fallo registrado no bloquea el reintento (migración 27, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-02, commit local (sin push). Producción no tocada. Diseño
en `pruebas/auditoria_2bl/DISENO.md`.

- **Causa** (tanda 6): tras un fallo de persistencia, el worker registra el fallo con la clave de la persistencia
  (`worker_normalizacion.py`). En el reintento (mismo PDF, mismo hash, misma clave) la RPC tomaba esa ejecución
  en `ERROR` por una repetición: la multifactura la rechazaba con `IDEMPOTENCIA_PAYLOAD_DISTINTO` y la de un
  documento devolvía la ejecución del fallo sin persistir nada. Defecto anterior a la 26 (desde la 15/17).
- **Migración 27** (`27_cf_reintento_tras_fallo_de_persistencia.sql` + rollback, generadas por
  `generar_migracion_27.py` desde la 26). Decisión de Pio:
  - una ejecución en `ERROR` sin resultado persistido no es una repetición: intento nuevo con fila propia y clave
    derivada `<clave>:intento:<n>`;
  - ejecución persistida con la misma solicitud: replay como hoy; multifactura con otra firma: rechazo como hoy;
  - nueva función interna `cf_ejecucion_persistida` (solo propietario), usada por los dos núcleos y el envoltorio
    de 7 parámetros. Firmas, privilegios de las RPC y filas existentes sin cambios. Requiere la 26.
- **Clasificación:** `IDEMPOTENCIA_PAYLOAD_DISTINTO` pasa de `DEFECTO_DOCUMENTO` a `TRANSITORIO` (conflicto con
  una ejecución registrada, no defecto del documento).
- **Tests** (`test_integracion_pg17_2bl.py`, 24): fallo transitorio → reintento guarda, replay y payload
  distinto, en multifactura y un documento (con la 26 se reproduce el defecto); camino completo con el worker
  manual real (timeout simulado → fallo → reintento → `NORMALIZADA/COMPLETA`); equivalencia 26 = 27 sin fallo
  previo en los 9 escenarios del 2BK; generador, rollback igual a la 26, exige la 26, datos intactos, privilegios;
  `desplegar_27.py` ensayado.
- **Serie:** `serie_normalizacion.py tanda` exige las marcas de la 27 antes de cada ejecución
  (`cf_ejecucion_persistida` y los tres puntos que la usan); si faltan, `PARADA` sin ejecutar
  (`MIGRACION_27_AUSENTE`, test con las plantillas 26 y 27_rollback). Decisión de Pio.
- ~~`PENDIENTE`: preflight y despliegue de la 27 con postcheck 2AX~~: hecho en el 2BL-D. Reanudar la serie,
  con confirmación de Pio.

### Hito 2BK-D: migración 26 en producción y tanda 6 (2026-11-02)

`CONFIRMADO EN PRODUCCIÓN`, con confirmación expresa de Pio. Evidencias en `C:\ControlFarmacias\evidencias_2bk_d`
y `C:\ControlFarmacias\evidencias_2bj` (`tanda_06*`). Script READ_ONLY: `pruebas/auditoria_2bk_d/preflight_readonly.py`.

- Puerta (`origin/main` = `5a5e362`), 9 precondiciones OK, captura pre OK, esquema 25 confirmado en el alcance.
- `desplegar_26.py` una vez: `APLICADA` (SHA LF `fc882465…`). Captura post y postcheck 2AX: `POSTCHECK_OK`
  (solo los 7 objetos del alcance, iguales a la referencia local 26; filas idénticas).
- **Tanda 6 (≤ 20): PARADA.** Los 7 reintentos de defectos previstos quedaron en `ERROR` (2 de 4). El Alliance
  de la posición 57 falló al instante con `IDEMPOTENCIA_PAYLOAD_DISTINTO` (ver 2BL), clasificado
  `DEFECTO_DOCUMENTO`, 2 de 4 intentos, sin facturas. Postcheck 2AX de la tanda OK. Sin medición del tiempo de
  la 26 en producción (la RPC falló antes de la búsqueda indexada).
- Barrera de commit (decisión de Pio): un FAIL de `revisor-reglas` cuya única regla fallida es T2 no bloquea si
  hay un PASS posterior de la misma huella (ver REGLAS_CRITICAS).

### Hito 2BK: persistencia multifactura indexada (migración 26, solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-11-02, commit local (sin push). Producción, Farmatic y Task
Scheduler no tocados. Diseño, medición y decisiones en `pruebas/auditoria_2bk/DISENO.md`.

- **Causa** (medida en PG17): por cada factura del documento, la función de la 15 recorría `facturas` y
  descomprimía `datos_extraidos` de cada fila. La persistencia del documento de 274 líneas con el volumen final
  (54 facturas) tardaba 7,9 s y crecía con cada documento.
- **Migración 26** (`26_cf_persistencia_multifactura_indexada.sql` + rollback, generadas por
  `generar_migracion_26.py` desde la 15 y la 17). Decisión de Pio: índice de expresión, sin columna nueva.
  - Índice de expresión sobre la misma función de identidad del bucle.
  - `COST 10000` declarado en `cf_componentes_identidad_factura`, para que el planificador use el índice (perfil
    `auto_explain`: sin él seguía recorriendo la tabla).
  - El bucle solo visita las filas del mismo núcleo, en el orden de la lectura secuencial.
  - La ejecución se escribe una sola vez.
  - Firmas, privilegios de las RPC y filas existentes sin cambios; núcleos internos solo para el propietario.
  - Requiere la 25. Si se redefine la función de identidad, hay que hacer `REINDEX` del índice.
- **Medición en PG17** (14 Alliance, el último de 274 líneas): la peor persistencia pasa de 7,87 s a **1,07 s**
  netos (1,54 s con transporte), sin crecer con el volumen. `cf_persistir_conciliacion` con la mayor prevista
  (08009277, 167 detalles): 0,08–0,18 s. Estimación en producción `INFERIDO` (factor ≈ 3,2): unos 3,5 s en el
  peor caso, frente al límite de 8 s.
- **Tests** (`test_integracion_pg17_2bk.py`, 19):
  - equivalencia 25 = 26 con el mismo payload real en 9 escenarios (nuevo, duplicado, versión incompatible,
    replay, relectura, parcial, 6 parámetros, un documento, claim ajeno);
  - escritura única;
  - plan con el índice;
  - generador reproducible, rollback igual a la 25, exige la 25, no altera datos y privilegios;
  - `desplegar_26.py` ensayado.
- **Serie 2BJ:** `tanda` hace el postcheck 2AX por fila también al parar. Test nuevo con el caso de producción
  (RPC cancelada → PARADA con postcheck OK).
- **Norma nueva en REGLAS_CRITICAS:** ante un hook, una denegación o el clasificador, PARA e informa, nunca
  reformular.
- ~~`PENDIENTE`: preflight y despliegue de la 26~~: hecho en el 2BK-D.

### Hito 2BJ: serie supervisada de normalización (solo local)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-10-30, commit local (sin push). Producción, Farmatic y Task
Scheduler no tocados. Diseño, decisiones de Pio e implementación en `pruebas/auditoria_2bj/DISENO.md`.

- **Decisiones de Pio:**
  - tandas de 5 la primera y luego hasta 20, con corte en cada Alliance;
  - defectos previstos: consumen intentos (R3) sin parada;
  - conciliación con un n.º 1 en DIFERENCIA: PARADA y decisión de Pio;
  - ejecuta Claude con confirmación por tanda.
- **Script** `pruebas/auditoria_2bj/serie_normalizacion.py`: `plan` (READ_ONLY, con predicción por documento
  mediante la cadena oficial en memoria sobre el mirror) y `tanda` (puertas, una llamada por ejecución,
  comprobación con el plan, paradas, corte Alliance y postcheck 2AX por fila).

  Tests en `test_serie_normalizacion_2bj.py` (20).
- **Estimación** (`INFERIDO`, apartado 7 del diseño):
  - ~172 documentos en cola, ~18 tandas y ~2–2,5 h de supervisión;
  - 10 documentos Alliance con 39 facturas: 29 CONCILIADA y 10 DIFERENCIA simuladas.
- `PENDIENTE` (con confirmación de Pio):
  - `plan` sobre producción y primera tanda de 5;
  - serie de conciliación (hito posterior).

### Hito 2BI-D: migración 25 en producción

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-30, con confirmación expresa de Pio. Lecturas READ_ONLY y el despliegue
ejecutados por Claude como Usuari a petición de Pio, una vez, sin reintento. Farmatic y Task Scheduler no
tocados (tareas solo con `Get-ScheduledTaskInfo`). Evidencias en `C:\ControlFarmacias\evidencias_2bi_d\`
(`SHA256SUMS.txt`). Sin push.

- **Herramienta READ_ONLY nueva** `pruebas/auditoria_2bi_d/preflight_readonly.py`: es la del 2BE-D adaptada a
  la 25, con una puerta que para si algún documento está en `NORMALIZANDO`. Ensayada en PostgreSQL 17 local
  (`test_preflight_2bi_d.py`, 6 passed, con casos que deben parar).
- **Puerta:**
  - commit de la 25 `a045a32` y SHA (LF) `2f455612…925ec9`, iguales en disco y en la versión (comprobado
    con Python: una tubería de PowerShell 5.1 recodifica la salida de `git show` y daba otro SHA);
  - alcance 24 ↔ 25 = 3 funciones nuevas, sin eliminados.
- **Preflight** (18:23 UTC):
  - `PRECONDICIONES_OK` (9/9, `transaction_read_only: on`);
  - `CAPTURA_OK`: 0 documentos en `NORMALIZANDO`, `f|f|f|{PIO}`, 485 reservas = líneas vigentes;
  - `ESQUEMA_24_CONFIRMADO`.
- **Despliegue:** `desplegar_25.py a045a32… 2f455612…` → **APLICADA** (18:40:16–18:40:17 UTC); 9
  precondiciones en verde; postcondiciones datos sin cambios, RPC 25 y privilegios en verde.
- **Postcheck 2AX** (`despliegue_postcheck.json`): `POSTCHECK_OK`.
  - Cambian exactamente las 3 funciones del alcance, iguales a la referencia local 25.
  - Fuera de alcance, privilegios por defecto y `cf_configuracion` idénticos.
  - Huellas por fila idénticas en las 10 tablas.
  - Reservas (485), aprobaciones, aplicaciones, operación y `NORMALIZANDO` (0) sin cambios.
- Ya se puede usar `pruebas/auditoria_2bi/recuperar_huerfanos.py`: `informe` sin escritura; `recuperar`
  solo con confirmación de Pio.
- `PENDIENTE`: revisar la noche del 30/10 (tareas, albaranes, cambios y documentos).

### Hito 2BI: claims huérfanos de normalización (certificado en local; 25 desplegada en el 2BI-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-10-30, commit local (sin push). Producción, Farmatic y Task
Scheduler no tocados. Diseño, decisiones e implementación en `pruebas/auditoria_2bi/DISENO.md`.

- **Pendiente acordado con Pio (no estaba registrado aquí):** recuperar los claims huérfanos de
  normalización.
  - Si el proceso muere tras el claim (Ctrl+C, cierre, suspensión o fallo al registrar el error), el
    documento queda en `NORMALIZANDO` con el lock caducado y sin ejecución.
  - No vuelve a ser reclamable y nadie más puede registrar su fallo.
  - La única salida era `cf_solicitar_reprocesado`, que reinicia el contador de intentos (contra R3).
  - Reproducido en PostgreSQL 17 local. En producción, «NORMALIZANDO 0» en todos los preflight, el último
    el 2026-10-30 a las 09:22 UTC.
- **Resolución (local):**
  - migración 25 (RPC por documento; huérfano limpio → fallo `TRANSITORIO` `CLAIM_HUERFANO`, que cuenta como
    intento; persistencia parcial → `REVISION`; idempotente; gracia de 30 min);
  - script one-shot `pruebas/auditoria_2bi/recuperar_huerfanos.py` (`informe`/`recuperar`, guard,
    confirmación de Pio);
  - `pruebas/auditoria_2bi/desplegar_25.py`, ensayado;
  - worker de normalización con `worker_id` único por ejecución y Ctrl+C/`SystemExit` que registran el
    fallo.

  Tests `test_integracion_pg17_2bi.py` y `test_worker_normalizacion_2bi.py`.
- **Conciliación:** sin hito. Ya diagnosticada en el 2AT: el claim no cambia de estado, el lock caduca y el
  guardado es atómico desde la 18.
- ~~`PENDIENTE`: desplegar la 25~~: desplegada en el 2BI-D (2026-10-30).

### Hito 2BH: infraestructura de tests (solo local)

`CONFIRMADO POR TEST`, 2026-10-30, commit local (sin push). Producción y Farmatic no tocados. Diseño y
mediciones en `pruebas/auditoria_2bh/DISENO.md`.

- **Velocidad:** la plantilla por variante y la copia por test ya existían; el coste era un `docker exec psql`
  por sentencia (0,225 s frente a 0,003 s en sesión persistente). `pg17_local.py` usa ahora una sesión `psql`
  persistente por base que conserva la semántica de un proceso por llamada (`ON_ERROR_STOP`, `rollback` +
  `discard all`), cerrada al acabar cada test y antes de cada `createdb -T`. `pg17_local`: **35:57 → 12:21**;
  completa ~37 → ~14 min. Los ~10 min exigen paralelizar (`pytest-xdist`, dependencia nueva): `PENDIENTE` de
  decisión de Pio.
- **Resultado verificable:** pytest añade a `logs/agentes/suites.jsonl` la huella exacta del árbol probado,
  passed/failed/errors/skipped, fechas, alcance (`completa`/`rapida`/`parcial`) y `verde`
  (`tests/registro_suite.py`). La barrera de commit lo exige (`commit_sin_suite`, `commit_suite_roja`) y
  `revisor-reglas` (T2) lo lee.
- **Tests:** `tests/test_registro_suite_2bh.py` y ampliación de `tests/test_hook_barreras_agentes.py`.

### Hito 2BG: R19, ECO360 = grupo Alliance/SAFA en conciliación (solo local)

`CONFIRMADO POR TEST`, 2026-10-30, commit local (sin push). **Producción: solo lecturas READ_ONLY; Farmatic no
tocado; sin migración.** Regla R19 aprobada por Pio (en `REGLAS_CRITICAS.md`); diseño en
`pruebas/auditoria_2bg/DISENO.md`; evidencias en `C:\ControlFarmacias\evidencias_2bg\` y
`C:\ControlFarmacias\evidencias_diag_08007970\`.

- **Diagnóstico de 08007970** (READ_ONLY, 2026-10-30): DIFERENCIA 38,98 = 39,05 de 08M26912 sin casar − 0,03 de
  redondeos − 0,04 de residuo documental. 08M26912 existe (280247, mismo número, fecha y PUC) con proveedor 154
  «6- PLATAF. ECO360 AH»; la factura no tiene `proveedor_id` y el casado filtra por nombre canónico.
- **Decisión de Pio:** ECO360 es siempre compra a Alliance/SAFA; regla determinista (R19) en lugar de cambiar
  Farmatic. Ninguna otra plataforma.
- **Medición:** 70 albaranes ECO360; en el banco del 2AZ, 9 facturas cambian con 15 casados nuevos, todos por
  número exacto; 0 efectos colaterales; 0 parejas R17 mixtas.
- **Código:** `conciliacion.py` (alias por nombre y `_id_proveedor_grupo` por id, solo en
  `_filas_del_proveedor`; R17 sin cambios). Tests `test_r19_2bg.py` y `test_integracion_pg17_2bg.py`
  (08007970 real: CONCILIADA −0,07; sin R19, DIFERENCIA 38,98).
- ~~`PENDIENTE`: conciliar 08007970 en producción~~: hecho el 2026-10-30 (ver la sección siguiente).

### Conciliación manual one-shot de 08007970 con R19 (2026-10-30)

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-30, con confirmación expresa de Pio, desde el commit `667d729` (R19, sin
migración). Procedimiento del 2AT con el envoltorio del 2BD-D; ejecutado por Claude como Usuari a petición de
Pio, una vez, sin reintento; sin workers ni flags. Evidencias en `C:\ControlFarmacias\evidencias_2bg_conc\`
(`SHA256SUMS.txt`).

- **Preflight** `PREFLIGHT_OK`, snapshot y revalidación (09:22 UTC; dos simulaciones `CANDIDATO_OK`, idénticas).
  Única elegible: 08007970. Simulación CONCILIADA −0,07 con 71/71 casados; 08M26912 ↔ 280247 (ECO360, id 154,
  EXACTA, 39,05).
- **Ejecución:** 09:50:11–09:50:15 UTC, worker `cf-2at-manual-conciliacion`, cliente `service_role`, `RETORNO`;
  guard `ejecucion_unica_2at.guard`; directorio temporal borrado.
- **Resultado:** 08007970 (`a4224974-942e-4024-8f87-512cd5cb5e8e`) **`CONCILIADA`**, importe 2.356,64,
  explicado 2.356,71, diferencia −0,07, tolerancia 0,50 (R11 con 71 albaranes); conciliación
  `e0ed672c-290f-45d8-a421-6495a9b9154a`, intento 1, `MANUAL_ONE_SHOT`, `COMPLETADA`, `es_actual`; clave
  idempotente igual a la simulada.
- **Postcheck** (`conc_comparacion_stdout.txt`, `POSTCHECK_OK`): solo cambió la fila de 08007970 (estado,
  intentos, `diferencia_albaranes`, `updated_at`); filas nuevas: 1 conciliación, 71 detalles `UNO_A_UNO` y
  2 eventos (`CONCILIACION_CLAIM`, `CONCILIACION_PERSISTIDA`), todos de esa factura. Reservas **414 → 485** (71
  nuevas de esa conciliación, 280247 incluida; ninguna borrada ni alterada; = líneas vigentes). Albaranes,
  `albaranes_cambios`, extraídos, movimientos, vencimientos, documentos, aprobaciones, aplicaciones, esquema y
  `cf_configuracion` idénticos a la captura de las 06:33 UTC. Flags `f|f|f|{PIO}`; workers, locks y claims 0.
- Conteos: `facturas` 12 (11 `CONCILIADA`, 1 `PENDIENTE_CONCILIAR`: HEFAME 0563834757), `conciliaciones` 17,
  `conciliacion_detalles` 963, `historial_facturas` 44, `albaranes` 5.995, reservas 485.

### Hito 2BE-D: migración 24 en producción y conciliación de 08007969 con R17

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-29, con confirmación expresa de Pio (despliegue y conciliación, cada uno por
separado). Lecturas READ_ONLY y las dos escrituras ejecutadas por Claude como Usuari a petición de Pio, una vez
cada una, sin reintentos. Farmatic no tocado. Evidencias (fuera del repositorio, con `SHA256SUMS.txt`):
`C:\ControlFarmacias\evidencias_2be_d\`. Sin push.

- **Decisiones de Pio:** R17 cuenta como **un** albarán en R11 (confirmada la decisión de implementación del
  2BE). Aceptada como **deuda menor**: `cf_linea_r17_valida` no revalida en BD la ventana de ±15 días ni que el
  interno no sea el número de una línea de otra factura (opción 2 de R15); ambas comprobaciones solo están en
  Python.
- **Herramienta nueva** `pruebas/auditoria_2be_d/preflight_readonly.py` (patrón 2BF-D, READ_ONLY):
  precondiciones extraídas de `desplegar_24.py`, referencias locales 23/24 y alcance, capturas `pre`/`post` con
  la puerta de 08007969 y la recepción 50898, y `comparar_despliegue` con el criterio 2AX. Ensayada en
  PostgreSQL 17 local: `tests/facturas/runtime_supabase/test_preflight_2be_d.py` (9 passed), con casos que deben
  parar (privilegio de más, datos cambiados, 24 ya presente, otra recepción, tercer albarán, PUC corregido,
  factura ya conciliada).
- **Puerta:** commit de la 24 `403e6a5` y SHA (LF) `73c30f4a…4a704`; alcance 23 ↔ 24 = 2 objetos
  (`cf_linea_r17_valida`, nueva, y `cf_persistir_conciliacion`).
- **Preflight:** la primera captura `pre` (19:00 UTC) **paró** por la puerta horaria (importación a las
  20:00 UTC, a menos de 60 min). Tras las tareas de la noche (21:00 y 21:30 hora local, código 0) se repitió
  (22:11 UTC): `PRECONDICIONES_OK` (9/9, `transaction_read_only: on`), `CAPTURA_OK`, `ESQUEMA_23_CONFIRMADO`.
  La noche trajo 25 albaranes nuevos (5.995) y 0 cambios en `albaranes_cambios` (4.273).
- **Despliegue:** `desplegar_24.py 403e6a5… 73c30f4a…` → **APLICADA** (22:32:50–22:32:51 UTC), 9 precondiciones
  en verde; postcondiciones datos sin cambios, RPC R17 y privilegios en verde.
- **Postcheck 2AX** (`despliegue_postcheck.json`): `POSTCHECK_OK`; cambian exactamente los 2 objetos del
  alcance, iguales a la referencia local 24; fuera de alcance, privilegios por defecto y `cf_configuracion`
  idénticos; huellas por fila idénticas en las 10 tablas; reservas (285), aprobaciones, aplicaciones,
  operación y objetivo sin cambios.
- **Conciliación de 08007969** (procedimiento del 2AT con el envoltorio del 2BD-D):
  - preflight `PREFLIGHT_OK`, snapshot y revalidación (22:37 UTC; dos simulaciones, `CANDIDATO_OK`, idénticas
    en candidato, huella, simulación y elegibles). Elegibles: 1) 08007969, 2) 08007970;
  - ejecución: una invocación, 22:40:15–22:40:21 UTC, worker `cf-2at-manual-conciliacion`, cliente
    `service_role`, `RETORNO`; guard `ejecucion_unica_2at.guard`; directorio temporal borrado;
  - resultado: 08007969 (`9a1bf74a-0d85-4017-9e33-a8f5e0a9e36e`) **`CONCILIADA`**, importe 12.807,17,
    explicado 12.807,10, diferencia 0,07, tolerancia 0,50 (R11 con `albaranes_casados` 128 = 127 + la línea
    R17); conciliación `41b85eac-ff45-4edf-a82d-5b7c275a76df`, intento 1, `MANUAL_ONE_SHOT`, `COMPLETADA`,
    `es_actual`; clave idempotente igual a la simulada;
  - línea R17: 08C20268 (504,02 en el PDF) = 280005 (500,86, `NUMERO`, `EXACTA`) + 280004 Q039921/2026 (3,16,
    `INTERNO`), recepción 50898, dos detalles `UNO_A_VARIOS` con el mismo origen documental.
- **Postcheck de la conciliación** (`conc_comparacion_stdout.txt`, `POSTCHECK_OK`): solo cambió la fila de
  08007969 (estado, intentos, `diferencia_albaranes`, `updated_at`); filas nuevas: 1 conciliación,
  135 detalles (127 `UNO_A_UNO`, 2 `UNO_A_VARIOS`, 6 `MOVIMIENTO_NO_FARMATIC`) y 2 eventos de historial
  (`CONCILIACION_CLAIM`, `CONCILIACION_PERSISTIDA`), todos de esa factura. Reservas **285 → 414** (129 nuevas,
  todas de esa conciliación, incluidas 280004 y 280005; ninguna borrada ni alterada; = líneas vigentes).
  Albaranes, `albaranes_cambios`, extraídos, movimientos, vencimientos, documentos, aprobaciones, aplicaciones,
  esquema y `cf_configuracion` idénticos a la captura posterior al despliegue. Flags `f|f|f|{PIO}`; workers,
  locks y claims 0. (En el plan se anunció 285 → 413 por error de cálculo; lo correcto es 127 + 2 = 129.)
- Conteos tras la conciliación: `facturas` 12 (10 `CONCILIADA`, 2 `PENDIENTE_CONCILIAR`: 08007970 y HEFAME
  0563834757), `conciliaciones` 16, `conciliacion_detalles` 892, `historial_facturas` 42, `albaranes` 5.995,
  `albaranes_cambios` 4.273.
- Nota operativa: con el horario de invierno, las tareas son a las 21:00 (importación) y 21:30
  (sincronización) hora local; la puerta de 60 min impide empezar entre las 20:00 y el final de la
  sincronización. El hook de identidad Farmatic bloquea también la lectura de
  `logs\sincronizar_albaranes.log` desde Usuari (coincidencia por texto); no se esquivó.

### Hito 2BE: R17, línea = albarán de su número + 1 interno de la misma recepción (certificado en local; 24 desplegada en el 2BE-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-10-29, commit local (sin push). **Producción: solo una
lectura READ_ONLY de medición; Farmatic no tocado.** Regla R17 aprobada por Pio (en `REGLAS_CRITICAS.md`);
diseño en `pruebas/auditoria_2be/DISENO.md`; evidencias en `C:\ControlFarmacias\evidencias_2be\`
(`SHA256SUMS.txt`).

- **Medición** (`pruebas/auditoria_2be/medicion_readonly.py`):
  - volcado READ_ONLY de Supabase (Usuari, 16:45 UTC): 5.970 albaranes, 5.969 con `id_recepcion`;
  - banco Alliance del 2AZ, con las reservas vigentes;
  - **14 líneas R17, todas con una única pareja**: las 12 del 2BD, 08007969 / 08C20268 (500,86 +
    Q039921/2026 3,16, recepción 50898) y 08010085 / 08C73435 (685,43 + Q040394/2026 8,79, recepción 52272;
    **aceptada por Pio**; el banco del 2BD la daba no apta);
  - solo **08007969 cambia de resultado**: DIFERENCIA 504,09 → CONCILIADA 0,07. Otras 8 facturas, fuera de
    producción, reducen la diferencia;
  - riesgo: 0 ambiguas; 0 parejas con internos de otra recepción; 3 internos con el importe de otra línea, que
    tiene su propio albarán exacto (sin conflicto real).
- **Código:**
  - `conciliacion.py`: `id_recepcion` en el candidato; segunda pasada R17 tras el 1:1, que falla cerrado ante
    ambigüedad o conflicto; `detalles_desde_busqueda` da dos `UNO_A_VARIOS` por línea R17; R11 cuenta la línea
    como una;
  - `repositorios.py`: lee `id_recepcion`;
  - simulador 2AT: `lineas_r17`.
  - `verificar`: el código de `src` reproduce las 14 líneas y los resultados de las 47 facturas
    (`verificacion_src_2be.json`).
- **Migración 24** `24_cf_r17_recepcion.sql` (+ rollback = esquema 23 exacto), generada por
  `pruebas/auditoria_2be/generar_migracion_24.py` desde la 22:
  - `cf_persistir_conciliacion`: R11 con R17 y revalidación de cada línea `UNO_A_VARIOS` con la auxiliar
    `cf_linea_r17_valida` (solo propietario);
  - sin tablas nuevas: las reservas R15 cubren los dos albaranes;
  - privilegios del patrón 22.
  - `pruebas/auditoria_2be/desplegar_24.py` con 9 precondiciones de solo lectura; ensayo en
    `test_ensayo_completo_despliegue_24_y_segundo_intento_revierte`, que exige el commit.
- **Orden de despliegue: primero la 24 y después conciliar.** El código 2BE con la 23 no persiste una línea R17:
  la factura falla (`TOLERANCIA_REGLA_NO_COINCIDE`) y consume un intento; el simulador 2AT no lo detecta. **No
  conciliar en producción con este código antes de desplegar la 24.** Las facturas sin líneas R17 no cambian, y
  las tareas nocturnas no importan `runtime_supabase`.
- **Tests:**
  - `tests/facturas/runtime_supabase/test_r17_2be.py` (19, sin BD);
  - `tests/facturas/runtime_supabase/test_integracion_pg17_2be.py` (`pg17_local`): **08007969 real** (PDF del
    2AO + recepción 50898) CONCILIADA 0,07 con 127 + 1 casados y las dos reservas; sin recepción común,
    DIFERENCIA 504,09; sin la 24 no persiste; simulador; la BD rechaza 13 parejas falsas; privilegios; rollback;
  - plantillas `24`/`24_rollback` en `pg17_local.py`; lista de migraciones.
- **Suites (`--basetemp`, con `pg17_local`):** 2219 passed y 1 skipped antes del commit (el ensayo, que exige
  el commit). Tras el commit `403e6a5`, el ensayo y la prueba de solo lectura de sus precondiciones: 2 passed.
  Datos para el 2BE-D: commit de la 24 `403e6a552207c320fe3fb5e57abd71b100e4d9a5` y SHA-256 (LF)
  `73c30f4a510e46c36d63695abbea8ea751217d71e592c7bd37a92f5feee4a704`.
- ~~`PENDIENTE` (hito 2BE-D): desplegar la 24 y conciliar 08007969~~: hecho en el 2BE-D (2026-10-29).

### Hito 2BF-D: migración 23 en producción, aprobación de 279410 y conciliación de 08007972

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-29, con confirmación expresa de Pio. Plan y comandos:
`pruebas/auditoria_2bf_d/PLAN_2BF_D.md`. Evidencias (fuera del repositorio, con `SHA256SUMS.txt`):
`C:\ControlFarmacias\evidencias_2bf_d\`. Lecturas READ_ONLY ejecutadas por Claude como Usuari; las escrituras
las ejecutó Pio en terminal. Tareas consultadas solo con `Get-ScheduledTaskInfo`. Sin push.

- **Puerta:** primera noche de la V2 comprobada por Pio (OK); `albaranes_cambios` seguía en 4.271 filas (sin
  revisiones repetidas de 279410). HEAD `da77b40`, árbol limpio; commit de la 23 `a457093` y SHA (LF)
  `fce98379…21f4e`; alcance 22 ↔ 23 = 10 objetos (2 tablas, 1 secuencia, 6 funciones nuevas y
  `cf_resincronizar_albaran`), sin `albaranes` ni `albaranes_cambios`.
- **Preflight READ_ONLY** (08:09–08:11 UTC): 9 precondiciones en verde; captura `pre` sin fallos (22 sí, 23 no,
  `f|f|f|{PIO}`, 282 reservas = líneas vigentes); alcance igual a la referencia local 22.
- **Despliegue** (Pio, Usuari): `desplegar_23.py` → **APLICADA** (10:27:48–10:27:49 UTC); postcondiciones
  0 aprobaciones, 0 aplicaciones, historial sin cambios, RPC, resync solo pendientes y privilegios en verde.
- **Postcheck 2AX** (10:30 UTC): `POSTCHECK_OK`; cambian exactamente los 10 objetos del alcance, iguales a la
  referencia local 23; fuera de alcance idéntico; huellas por fila idénticas en todas las tablas (también
  `albaranes_cambios`); reservas, operación, configuración y permisos por defecto sin cambios.
- **Aprobación de 279410:** `informe` (Pio, RO) con las dos revisiones pendientes (621 `numero_albaran`,
  622 `id_proveedor`) iguales a lo detectado ahora; `registrar` (Pio, Usuari) → `REGISTRADA`, **aprobación 1**
  (`registrado_por` Usuari); previsión `APLICABLE`; `aplicar 1` (Pio, RO) → **APLICADA** (11:21:27 UTC),
  revisiones resueltas `[621, 622]`, literal de Farmatic `0002 `; guard `aplicar_aprobacion_1.guard`.
- **Comprobación** (`APLICACION_OK`): en 279410 solo cambian `numero_albaran` (08C16912A), `id_proveedor`
  (`0002 `) y `fecha_actualizacion`; 1 aprobación y 1 aplicación; el resto idéntico.
- **Resincronización tras aplicar** (Pio lanzó a mano la tarea «Sincronización ControlFarmacias», 12:27 hora
  local, `LastTaskResult` 0): 19 nuevos; 1 actualizado, 0 revisiones, 0 errores. Las dos únicas filas nuevas
  de `albaranes_cambios` (4272, 4273) son de 279410, `ACTUALIZADO`: `proveedor` CINFA → `1.- SAFA` e
  `id_recepcion` null → 50781. `informe` de 279410: `YA_APLICADA`, sin pendientes.
- **Simulación de 08007972:** antes de la resincronización, `DIFERENCIA` (la factura no tiene `proveedor_id`:
  el casado filtra por nombre de proveedor y 279410 seguía como CINFA); después, `CONCILIADA`.

### Conciliación manual one-shot de 08007972 (2026-10-29)

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-29, con confirmación expresa de Pio. Procedimiento del 2AT con el envoltorio
del 2BD-D (`pruebas/auditoria_2bd_d/conciliacion_2at.py`); sin workers, sin flags y sin reintentos. Evidencias
`conc_*.json` en `C:\ControlFarmacias\evidencias_2bf_d\`.

- **Preflight** `PREFLIGHT_OK` (11:44:46 UTC), snapshot por fila (`conc_snapshot_pre.json`) y revalidación
  (`CANDIDATO_OK`, 11:44:53 UTC) idéntica a la simulación anterior en candidato, huella, simulación y elegibles.
  Elegibles: 1) 08007972, 2) 08007969, 3) 08007970.
- **Ejecución** (Pio, Usuari): una invocación, 11:46:19–11:46:21 UTC, worker `cf-2at-manual-conciliacion`,
  cliente `service_role`, `RETORNO`; guard `ejecucion_unica_2at.guard`; directorio temporal borrado.
- **Resultado:** 08007972 (`7e558ccc-74ec-4764-8830-15b0de4a8d8f`) `CONCILIADA`, importe 464,76, explicado
  464,75, diferencia 0,01, tolerancia 0,05; conciliación `4e72fddf-0bad-4682-9365-534350380f75`, intento 1,
  `MANUAL_ONE_SHOT`, `COMPLETADA`, `es_actual`; clave idempotente igual a la simulada. Albaranes casados 1:1:
  08C16912 ↔ 08C16912A (279410, letra final, PUC 422,86), 08C16913 ↔ 08C16913A (279341, letra final, 28,87) y
  08M23197 ↔ 279545 (exacto, 13,02).
- **Postcheck** (`conc_postcheck.json`, `POSTCHECK_OK`): solo cambió la fila de 08007972 (estado, intentos,
  `diferencia_albaranes`, `updated_at`); filas nuevas: 1 conciliación, 3 detalles y 2 eventos de historial,
  todos de esa factura. Reservas 282 → 285 (las 3 nuevas = sus líneas, ninguna borrada). Albaranes,
  `albaranes_cambios`, aprobaciones, aplicaciones y esquema idénticos (captura `conc_captura_post.json`).
  Flags `f|f|f|{PIO}`; workers, locks y claims 0.
- Conteos tras la conciliación: `facturas` 12 (9 `CONCILIADA`, 3 `PENDIENTE_CONCILIAR`: 08007969, 08007970 y
  HEFAME 0563834757), `conciliaciones` 15, `conciliacion_detalles` 757, `historial_facturas` 40, `albaranes`
  5.970, `albaranes_cambios` 4.273.
- `PENDIENTE`: vigilar la primera noche programada con la 23 (código 0 y sin revisiones nuevas de 279410).

### Hito 2BF: resolución de revisiones de albaranes con aprobación de Pio (certificado en local; 23 desplegada en el 2BF-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local, Farmatic **simulado**), 2026-10-28, commit local (sin push).
**Producción, Farmatic y Task Scheduler no tocados.** Diseño en `pruebas/auditoria_2bf/DISENO.md`.

- **Migración 23** `23_cf_aprobaciones_albaranes.sql` (+ rollback = esquema 22 exacto; generada por
  `pruebas/auditoria_2bf/generar_migracion_23.py` desde la 22): `albaranes_aprobaciones` (quién —solo `Pio`—,
  cuándo, `IdContador`, cambio exacto, referencia, quién registra) y `albaranes_aprobaciones_aplicadas`
  (valores anteriores/nuevos, revisiones resueltas), ambas append-only con solo `SELECT` para `service_role`;
  RPC `cf_registrar_aprobacion_albaran` y `cf_aplicar_aprobacion_albaran` (SECURITY DEFINER, solo
  `service_role`); `cf_resincronizar_albaran` = 22 sin repetir una revisión idéntica **pendiente**.
  `service_role` sigue sin `UPDATE` sobre `albaranes`.
- **Reglas (encargo de Pio):** solo motivo `CAMBIO_IDENTIDAD`; se aplica solo si el cambio que Farmatic
  muestra ahora es exactamente el aprobado (equivalencia de identidad de la 22: `btrim` y R9) y está
  registrado como revisión pendiente; si no, `NO_APLICADA` sin escrituras y el albarán sigue en revisión.
  Nunca si está reservado (R15, reservas bloqueadas en modo `SHARE`) o ausente. Solo cambia los campos
  aprobados, con el literal de Farmatic; nombre de proveedor, importes y recepción los actualiza la
  siguiente resincronización. Una aprobación se aplica una vez.
- **Duplicados nocturnos:** la 22 ya no repetía una revisión idéntica (comprobado: tres noches → dos filas
  para 279410), pero lo comprobaba contra todo el historial, lo que silenciaría para siempre una revisión
  resuelta que reapareciera. La 23 lo limita a pendientes.
- **Script one-shot** `pruebas/auditoria_2bf/aplicar_aprobacion.py`: `informe` (sin escritura), `registrar`
  (`aprobacion_279410.json`) y `aplicar <id>` (una aprobación, guard propio, configuración `f|f|f|{PIO}`, sin
  reintentos).
- **Despliegue preparado (2BF, cierre previo al 2BF-D):** `pruebas/auditoria_2bf/desplegar_23.py` (patrón 22:
  SHA contra el commit, 9 precondiciones, una transacción, postcondiciones). Ensayo completo en local
  (`test_ensayo_completo_despliegue_23_y_segundo_intento_revierte`): aplica; el segundo intento falla en
  precondiciones y revierte sin cambios. Precondiciones comprobadas de solo lectura. Suite completa
  (`--basetemp`, con `pg17_local`): **2167 passed**, 0 failed, 0 skipped (2026-10-28, antes del commit).
- **Caso 279410 en local:** revisión → aprobación (52 → `0002`, 08C16912 → 08C16912A) → `APLICADA` con el
  literal `0002 `; la noche siguiente `proveedor` CINFA → `1.- SAFA` e `id_recepcion` 50781 con historial.
  Variantes que no aplican: otro número o proveedor, un solo campo, sin revisión registrada, Farmatic
  cambiado después, reservado, ausente, identidad ocupada por otro albarán.
- **Tests:** `tests/facturas/runtime_supabase/test_integracion_pg17_2bf.py` (21, `pg17_local`) y
  `tests/test_tarea_nocturna_v2_2bf.py` (3); plantillas `23`/`23_rollback` en `pg17_local.py`; lista de
  migraciones en `test_modelo_supabase_v1.py`. Suite completa (`--basetemp`, con `pg17_local`):
  **2165 passed**, 0 failed, 0 skipped (2026-10-28, antes del commit).
- **Tarea nocturna (copias del repositorio):** V2 activada por Pio; acción vigente
  `C:\Windows\System32\cmd.exe /c "set CONTROLFARMACIAS_ALBARANES_V2=1&&C:\ControlFarmacias\Programa\ejecutar_sincronizacion.bat"`
  (`CONFIRMADO POR CERTIFICACIÓN ARCHIVADA`: exportación real del 2026-10-28 20:05). Copias byte a byte de las
  exportaciones reales previa y vigente en `pruebas/auditoria_2bf/backup_tasks/`.
  `pruebas/auditoria_2ae/backup_tasks/` sigue siendo el inventario original. El código Python de la tarea no
  cambia en este hito: funciona igual con la 22 o con la 23.
- **Plan 2BF-D** por pasos e identidad (`pruebas/auditoria_2bf/DISENO.md` apartado 6; las escrituras las
  ejecuta Pio en terminal):
  - **Usuari:** preflight, despliegue y postchecks de la 23, `registrar` y simulación final. `registrar` no
    lee ni importa Farmatic (import diferido; test `test_registrar_no_carga_farmatic`), así que
    `registrado_por` es fiel.
  - **ControlFarmaciasRO:** `informe` y `aplicar`, que leen Farmatic.
- **Herramientas preparadas:** `pruebas/auditoria_2bf_d/preflight_readonly.py`, READ_ONLY, con la puerta del 2AT:
  - precondiciones de `desplegar_23.py`, referencias locales y alcance 22 ↔ 23;
  - capturas `pre`/`post`/`post_aplicar` con esquema, operación, huella por fila de las tablas e historial,
    reservas, aprobaciones, aplicaciones y 279410;
  - `comparar_despliegue` con el criterio 2AX y `comparar_aplicacion`.

  Ensayadas en PostgreSQL 17 local: 8 tests en `test_preflight_2bf_d.py`, con casos que deben fallar
  (privilegio de más, datos cambiados, 23 ya presente, otra aprobación, otro albarán, sin aplicar). Comandos
  exactos, identidad, salida esperada y fichero por paso en `pruebas/auditoria_2bf_d/PLAN_2BF_D.md`; las
  evidencias van a `C:\ControlFarmacias\evidencias_2bf_d\`. Suite completa (`--basetemp`, con `pg17_local`):
  **2175 passed**, 0 failed, 0 skipped (2026-10-28, antes del commit).

### Hito 2BD-D, tanda RO: carga histórica y resincronización V2 manual en producción

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-27/28, ejecutado por Pio en terminal como
`MOSTRADOR\ControlFarmaciasRO` (Farmatic certificado READ_ONLY). Evidencias (fuera del repositorio):
`C:\ControlFarmacias\evidencias_2bd_ro\`. Script: `pruebas/auditoria_2bd_ro/postcheck_readonly.py`
(captura y comparación READ_ONLY). Sin push.

- **Carga histórica** `[2026-04-01, 2026-06-01)`: `COMPLETADA`, 1.635 insertados, 0 errores (guard de
  ejecución única creado).
- **Resincronización V2 manual** (`CONTROLFARMACIAS_ALBARANES_V2=1` solo en esa sesión; 2026-10-28,
  ventana desde 2026-05-01): 24 nuevos; resincronización con 4.270 cambios = 4.269 actualizados (relleno de
  `id_recepcion` NULL → valor) + 1 revisión `CAMBIO_IDENTIDAD` (IdContador 279410); 0 ausentes; 0 errores.
- **Postcheck:** la primera comparación dio `POSTCHECK_REVISAR` solo por `OPERACION_DISTINTA`
  (`conteos.albaranes` 5.906 → 5.930). Corregido: `conteos.albaranes` no es operación; se compara aparte y
  solo se admite un incremento igual a los albaranes nuevos (test `test_postcheck_2bd_ro.py`). Recomparación
  sobre las mismas capturas: `POSTCHECK_OK` (reservas idénticas, 282; historial: 4.269 `ACTUALIZADO`
  `id_recepcion` + 2 filas de revisión de 279410; ninguna huella de `albaranes` cambiada fuera de
  `id_recepcion`; 0 recepciones sobrescritas; resto de la operación idéntico).
- **Informe V2 sin escritura posterior** (`informe_v2_postcheck.json`): 0 nuevos, 0 ausentes, 1 cambio
  (279410, `REVISION:CAMBIO_IDENTIDAD`), 5.093 iguales.
- **Explorador SQL** probado como `ControlFarmaciasRO` (metadatos de `AlbaranRecep`) y suites del explorador
  en verde.
- **279410 (08C16912): aprobación previa ampliada de Pio** para cuando exista el camino de resolución de
  revisiones (implementado en local en el **2BF**, migración 23 sin desplegar): `id_proveedor` 52 → `0002`
  (CINFA → SAFA) y `numero_albaran` 08C16912 → 08C16912A. **Aplicada en el 2BF-D** (2026-10-29, aprobación 1).
- **V2 en la tarea nocturna:** activada por Pio a mano el 2026-10-28 (acción en el 2BF). Primera noche
  comprobada por Pio: OK (2BF-D).

### Hito 2BD-D: migración 22 desplegada en producción (tanda Usuari; V2 APAGADA)

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-23, con confirmación expresa de Pio. Evidencias (fuera del
repositorio, con `SHA256SUMS.txt`): `C:\ControlFarmacias\evidencias_2bd-d\`. Scripts:
`pruebas/auditoria_2bd_d/` (`preflight_readonly.py`, `conciliacion_2at.py`). Sin push.

- **Puerta** (decisión de Pio): `origin/main` = `5012ee3` más los 4 commits locales del piloto de agentes
  (`0962ed7`..`8b41e45`; push el martes). Suites: 1991 passed sin `pg17_local`; 137 passed `pg17_local`
  (incluido el ensayo de `desplegar_22.py`). Autorizado por Pio que los scripts productivos lean `.env` y
  `CONTROLFARMACIAS_SUPABASE_DB_URL` por dentro, sin mostrarlos. Tareas consultadas solo con
  `Get-ScheduledTaskInfo`.
- **Preflight READ_ONLY** (13:46 UTC): las 9 precondiciones de `desplegar_22.py` en verde; marcas 19/20/21
  presentes y 22 ausente; operación a cero; 282 reservas = líneas vigentes con albarán; 0 duplicados
  `(farmacia, IdContador)`; propietarios `postgres`; tareas a más de 5 h; esquema idéntico al postcheck del
  2BA-D. Alcance de la 22 derivado de las referencias locales 21/22: 9 objetos. Backup: volcado completo de
  las 9 tablas de huella (`preflight_pre.json`).
- **Diferencia de baseline hallada:** `albaranes` tiene en producción dos índices que la referencia local no
  crea (`albaranes_fecha_idx`, `albaranes_proveedor_idx`; presentes al menos desde el 2P). **Excepción
  aprobada por Pio** para el postcheck: único cambio pre→post en `albaranes` = columna `id_recepcion` (igual
  a la referencia 22) y esos dos índices idénticos pre/post. `PENDIENTE`: alinear el baseline local.
- **Despliegue:** `desplegar_22.py 1c44d1a ff6c6747…` → **APLICADA** (13:52 UTC), una transacción, sin
  reintento; postcondiciones: historial vacío, 0 recepciones, RPC presentes, persistir rechaza ausentes.
- **Postcheck:** `POSTCHECK_OK` (solo cambian los 9 objetos del alcance, iguales a la referencia 22 con la
  excepción aprobada; fuera de alcance idénticos; huellas de las 9 tablas idénticas; operación, flags y
  reservas sin cambios). **Privilegios:** `FUNCIONAL_OK` (`albaranes_cambios` solo `SELECT` para
  `service_role`, `anon`/`authenticated` denegados, RLS y triggers append-only; las dos RPC nuevas y
  `cf_persistir_conciliacion` solo `service_role`, SECURITY DEFINER, owner `postgres`; auxiliares solo
  propietario; `service_role` sigue sin `UPDATE` en `albaranes`).
- **V2 sigue APAGADA** (`CONTROLFARMACIAS_ALBARANES_V2` no activada). Tanda RO hecha el 2026-10-27/28
  (ver "Hito 2BD-D, tanda RO").
- **Conciliación one-shot de 08007972: NO ejecutada (decisión de Pio), aplazada** (conciliada el 2026-10-29,
  ver "Conciliación manual one-shot de 08007972"). Preflight y snapshot OK;
  candidato n.º 1 = 08007972, como se esperaba. Simulación sin claim: `DIFERENCIA` (explicado 41,89 de
  464,76). 08C16913→08C16913A y 08M23197 casan 1:1; **08C16912 (422,88) no casa: en Supabase existe
  (IdContador 279410, PUC 422,86, 2026-06-22) con proveedor 52 CINFA** en Farmatic (único albarán de CINFA
  en Supabase), y la factura es SAFA (proveedor 2). Probable registro con proveedor erróneo en Farmatic
  (`INFERIDO`). `PENDIENTE`: revisión de Pio en Farmatic.
- **Hito futuro registrado (implementado en local en el 2BF): resolución de revisiones con aprobación de Pio.** La 22 trata
  un cambio de proveedor o número como cambio de identidad (`REVISION CAMBIO_IDENTIDAD`) y no actualiza el
  albarán; corregir 08C16912 en Farmatic no se propagará solo. Hace falta un camino para aplicar esas
  revisiones con aprobación explícita de Pio.

### Hito 2BD: resincronización de albaranes (certificado en local; 22 desplegada en el 2BD-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local, Farmatic **simulado**), 2026-10-22, commit local (sin push).
**Producción y Farmatic no tocados** en la implementación (las mediciones READ_ONLY previas del 2BD
están en `C:\ControlFarmacias\evidencias_2bd\`). Diseño e implementación en
`pruebas/auditoria_2bd/DISENO.md` (apartado 6).

- **Decisiones de Pio:** albarán `AUSENTE_EN_FARMATIC` → revisión y **fuera del casado**; la sincronización
  trae también la recepción (`AlbaranRecep`, proveedor **del albarán**); patrón «número exacto + `Q…` de la
  misma recepción» → hito **2BE (R17)**, no ahora (implementado en local en el 2BE, 2026-10-29); Pio revertirá 08C20268 a 500,86 en Farmatic (el test de
  modificación usa el albarán sintético `08Z90001`, 500,86 → 504,02).
- **Migración 22** `22_cf_resincronizacion_albaranes.sql` (+ rollback = esquema 21 exacto; generada por
  `pruebas/auditoria_2bd/generar_migracion_22.py` desde la 21): `albaranes.id_recepcion`; historial
  append-only `albaranes_cambios` (solo `SELECT` para `service_role`); RPC `cf_resincronizar_albaran`
  (identidad distinta → revisión; reservado R15, releído en la transacción → revisión; si no →
  actualiza + historial; idempotente) y `cf_registrar_albaran_ausente` (nunca borra);
  `cf_persistir_conciliacion` = 21 + rechazo `ALBARAN_AUSENTE_EN_FARMATIC`. `service_role` sigue sin
  `UPDATE` sobre `albaranes`.
- **Código:** lecturas de Farmatic nuevas (nuevos con recepción, rango de fechas, confirmación por
  `IdContador`; solo SELECT); núcleo `src/supabase_client/resincronizacion_albaranes.py` (ventana de 180 días
  ampliada a ±15 días de las facturas no conciliadas; `id_proveedor` normalizado R9; no importa
  `runtime_supabase`); tarea nocturna con la v2 **desactivada por defecto**
  (`CONTROLFARMACIAS_ALBARANES_V2=1` la activa: nuevos con recepción + modificados; un fallo de la
  resincronización no deshace los nuevos, código de salida 2); **modo informe sin escritura**
  (`--informe <salida.json>`, también sin la 22); la conciliación excluye los ausentes.
- **Scripts:** `pruebas/auditoria_2bd/carga_historica.py` (`[2026-04-01, 2026-06-01)`, `informe` /
  `ejecutar` con guard de ejecución única) y `desplegar_22.py` (patrón 21). **Ensayo completo en local**
  sobre el commit `1c44d1a`: primer intento aplicado (9 precondiciones; postcondiciones: historial vacío,
  ninguna recepción cargada, RPC presentes, persistir con el rechazo de ausentes; esquema igual a la
  referencia y huellas intactas); segundo intento falla en precondiciones y revierte sin cambios.
- **Suites (2BD, `--basetemp`):** 1694 passed sin `pg17_local`; `pg17_local` 136 passed y 1 skipped antes
  del commit (el ensayo); tras el commit, el ensayo y la prueba de solo lectura de sus precondiciones:
  2 passed.
- **Efecto del código ya en disco (antes de desplegar la 22):** la tarea nocturna no cambia (v2 apagada;
  sus consultas anteriores intactas). La **conciliación** (y los scripts READ_ONLY del 2AT, que ahora
  declaran `albaranes.id_recepcion` y leen `albaranes_cambios`) **exige la 22**: no conciliar en
  producción antes de desplegarla. Los scripts del 2BA-D/2BB que usan `columnas_declaradas.json` deberán
  declarar `id_recepcion` tras la 22.
- **Orden de despliegue propuesto** (todo con confirmación de Pio): informe sin escritura → migración 22
  → carga histórica (informe → ejecutar) → activar la v2 en la tarea nocturna y vigilar la primera noche
  (primera pasada: ~5.100 eventos `id_recepcion` de metadato).
- **Tests existentes actualizados por cambio de contrato:** las bases que concilian con el código pasan
  de la plantilla 21 a la 22 (2AV, 2BA) o aplican la 22 (ensayo 2AT, 2AX, 2AZ); escenarios falsos del 2BA
  con `albaranes_cambios`; recuento de consultas de Farmatic 2 → 5 (más la subconsulta de recepción,
  todas SELECT) en dos tests; lista de migraciones; columnas declaradas del 2AT con `id_recepcion`.

### Conciliación manual one-shot de 08007971 (2026-10-22)

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-22, con confirmación expresa de Pio. Procedimiento del 2AT
(`pruebas/auditoria_2at/auditoria_readonly.py` y `ejecutar_una_vez.py`); sin workers, sin flags y sin
reintentos. Evidencias en `C:\ControlFarmacias\evidencias_2bc\` (SHA en `SHA256SUMS.txt`).

- **Preflight** `PREFLIGHT_OK` (16:09 UTC) y snapshot por fila (`snapshot_pre.json`, SHA-256
  `1bb82492c72517bacae72027fe3d97fdf152cce43aa745851890ae2bb411dd33`).
- **Selector oficial** (reproducido READ_ONLY, igual al oficial; cuerpos productivos = 18 y 21): aptas
  1) 08007971, 2) 08007972, 3) 08007969, 4) 08007970 (las cuatro de 2026-06-30, desempate por id). No
  aptas: 7 ya CONCILIADA y HEFAME 0563834757 (`TOTAL_NO_EXPLICADO`).
- **Revalidación** (16:10 y 16:14 UTC, `revalidacion_b.json`): candidato, huella, simulación y elegibles
  idénticos; `CANDIDATO_OK`.
- **Ejecución:** una invocación, 16:14:24–16:14:27 UTC, worker `cf-2at-manual-conciliacion`, cliente
  `service_role`, `RETORNO`; guard de ejecución única en las evidencias (`ejecucion.json`).
- **Resultado:** 08007971 `CONCILIADA`, importe 364,47, explicado 364,48, diferencia −0,01, tolerancia
  0,05 (R11 con 3 albaranes); conciliación `fa1d6675-42f1-48fe-a7bb-d6b71a746956`, intento 1,
  `MANUAL_ONE_SHOT`, clave idempotente igual a la simulada. Albaranes casados 1:1: 08C18299 ↔
  Q039904/2026 (279694, interno, 191,84), 08M24229 ↔ 279774 (exacto, PUC 150,99) y 08M25574 ↔ 280053
  (exacto, 21,65).
- **Postcheck** (`comparacion_stdout.txt`, `POSTCHECK_OK`): solo cambió la fila de 08007971 (estado,
  intentos, `diferencia_albaranes`, `updated_at`); filas nuevas: 1 conciliación, 3 detalles y 2 eventos
  de historial, todos de esa factura. Reservas: 279 → 282 (las 3 nuevas de 08007971 = sus líneas
  vigentes; ninguna borrada). Esquema y `cf_configuracion` idénticos a los del 21/10; flags
  `f|f|f|{PIO}`; workers, locks y claims 0.
- Conteos tras la conciliación: `facturas` 12 (8 CONCILIADA, 4 PENDIENTE_CONCILIAR), `conciliaciones` 14,
  `conciliacion_detalles` 754, `historial_facturas` 38.

### Hito 2BB: diagnóstico de 08007969 y enriquecimiento de 08007971

2026-10-21. Producción: lecturas READ_ONLY y una única escritura, el enriquecimiento de 08007971. Scripts en `pruebas/auditoria_2bb/`
(`diagnostico_readonly.py`, `enriquecimiento_readonly.py`); evidencias en
`C:\ControlFarmacias\evidencias_2bb\` (SHA en `SHA256SUMS.txt`).

- **08007969: causa de la DIFERENCIA de 504,09 localizada** (`CONFIRMADO EN PRODUCCIÓN` por simulación
  READ_ONLY del worker, 2026-10-21; `diagnostico_08007969.json`):
  - 504,09 = **504,02** del albarán **08C20268** sin casar + **0,07** de residuo documental (total del PDF
    12.807,17 frente a líneas 13.020,88 − 213,78 = 12.807,10). Las otras 127 líneas casan (117 número
    exacto, 8 interno, 2 letra final; 32 con ±0,01 que se compensan, neto 0,00) y los 6 movimientos
    casan exactos. Sin filas no promovidas (solo avisos no bloqueantes de moneda y vencimiento).
  - 08C20268 (PDF página 6, `NORMAL ACUSTICO`, base 479,97, total 504,02) existe en Farmatic con el mismo
    número y fecha (IdContador 280005, SAFA, sin reserva) pero con PUC 500,86: diferencia 3,16 > tolerancia
    de importe por línea.
  - **Causa resuelta en Farmatic por Pio (2026-10-21):** al albarán le faltaba la línea VIDESIL 50000UI
    (3,03 de base); PUC en Farmatic ahora 504,02.
  - **Pendiente:** que Supabase refleje el cambio. Verificado READ_ONLY el 2026-10-21 15:55 UTC
    (`albaran_280005.json`): `Supabase.albaranes` 280005 sigue con PUC 500,86 (`fecha_actualizacion`
    2026-07-25, la de su importación). Con el PUC corregido, la diferencia prevista de 08007969 sería 0,07
    (dentro de la tolerancia R11 de 0,50), sin haberse simulado todavía.
- **Hueco detectado: la sincronización de albaranes no detecta albaranes modificados en Farmatic.**
  `CONFIRMADO POR CÓDIGO` (2026-10-21): `src/database/leer_albaranes.py:61` solo lee
  `WHERE a.IdContador > ?` desde el último `IdContador` de Supabase (`src/sincronizar_albaranes.py:55`); un
  albarán ya existente solo se registra en el log (`src/sincronizar_albaranes.py:106`) y nunca se
  actualiza. Toda corrección posterior en Farmatic (líneas añadidas, importes) queda invisible para la
  conciliación.
  - **Implementado en local en el Hito 2BD (22 NO desplegada; ver esa sección).** Diseño original:
    resincronización de albaranes modificados:
    - ventana reciente de albaranes ya sincronizados (a definir);
    - detección de cambios de importe (PUC/PVP) y de otros campos frente a Supabase;
    - historial de cada cambio (valor anterior, nuevo, fecha y origen);
    - albarán con reserva de una conciliación vigente (R15) → **revisión, no actualizar**.
    - Farmatic sigue siendo de solo lectura; el cambio afecta solo a `Supabase.albaranes`.
- **08007971: enriquecida en producción (R12).** `CONFIRMADO EN PRODUCCIÓN`, 2026-10-21, con confirmación
  expresa de Pio. Sin conciliar, sin workers y sin flags.
  - Preflight READ_ONLY `PREFLIGHT_OK` (15:04 UTC, `preflight_08007971.json`) y snapshot con huellas
    (`snapshot_pre.json`): PENDIENTE_CONCILIAR, sin claim, PDF del espejo local con el SHA registrado
    (`4faa899b…d9f1`), extracción autorizada local con identidad idéntica, payload calculado con
    `construir_enriquecimiento`; los 3 albaranes operacionales sin reserva de otra factura.
  - Repetidos a las 15:58 UTC (`preflight_08007971_b.json`, `snapshot_pre_b.json`, SHA-256
    `f1a44dce99044f41f9a55643be7163b0fa12cf3c0ebc9ef475f430694a2caea2`): idénticos, sin ningún cambio en
    las 9 tablas (`comparacion_repeticion.json`).
  - **Ejecución:** `pruebas/auditoria_2az/enriquecer_una_vez.py`, una invocación, 15:59:33–15:59:36 UTC,
    worker `cf-2az-enriquecimiento`, clave `enriquecimiento:24b94a6c…:16c8c22c…e1e4cc` (la prevista),
    `RETORNO`, sin replay; guard de ejecución única en las evidencias (`enriquecimiento.json`).
  - **Postcheck** (`comparacion_postcheck.json`, `POSTCHECK_OK`): solo cambiaron filas de 08007971:
    +3 `facturas_albaranes_extraidos` (08C18299 183,58/191,84; 08M24229 119,64/150,98; 08M25574
    20,72/21,65; DIRECTO, CARGO), el vencimiento 30-09-2026 (importe NULL → 364,47, con la provenance R14)
    y 1 evento `FACTURA_ENRIQUECIDA`. Esquema, `cf_configuracion`, operación y las 279 reservas idénticos;
    ninguna fila ajena.
  - Elegibilidad: `NO_APTA:FALTAN_ALBARANES_MERCANCIA` → `APTA:APTA_MERCANCIA` (única factura cambiada).
    En Farmatic sus albaranes son Q039904/2026 (279694, PUC 191,84), 279774 (150,99) y 280053 (21,65):
    en el test local del 2BA (`test_08007971_enriquecida_y_conciliada_con_la_21`) concilia con diferencia
    −0,01; no simulado sobre producción ni ejecutado.
  - ~~Pendiente: su conciliación~~: CONCILIADA el 2026-10-22 (ver la sección correspondiente).

### Hito 2BA-D: migración 21 desplegada en producción

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-19, con confirmación expresa de Pio. Sin conciliar, sin enriquecer,
sin workers y sin flags. Scripts READ_ONLY del hito en `pruebas/auditoria_2ba_d/preflight_readonly.py`;
evidencias en `C:\ControlFarmacias\evidencias_2ba-d\` (SHA en `SHA256SUMS.txt`).

- **Puerta:** `HEAD` = `origin/main` = `675cff3` (incluye `a91ca22` y `0a229cf`); suites 1664 passed sin
  `pg17_local` y 120 passed `pg17_local` (incluido el ensayo de `desplegar_21.py`).
- **Preflight READ_ONLY** (`preflight_pre.json`, 15:44 UTC, SHA-256
  `922660849dcd7334c9100af5193ec0e341f9c1b09186ef8f044c27e9258ab173`; es también el backup: definiciones,
  ACL, privilegios por defecto, `cf_configuracion`, elegibilidad y huellas y volcado por fila de 9 tablas
  sobre columnas declaradas antes de ejecutar): `PREFLIGHT_OK`.
  - Esquema 20: alcance igual a la referencia local 20 y esquema completo y privilegios por defecto
    idénticos al postcheck del 2AZ-D (`comparacion_pre.json`); 21 ausente; 50 objetos, todos de `postgres`.
  - Operación: flags `f|f|f|{PIO}`, tolerancia 0,05, locks/claims/NORMALIZANDO/workers 0; 12 facturas
    (7 CONCILIADA, 5 PENDIENTE_CONCILIAR), 13 conciliaciones; tareas Ready, próximas a las 19:00 y
    19:30 UTC.
  - Tareas nocturnas: `ejecutar_importacion_facturas.bat:10` (`-m src.facturas.importar_facturas_drive`)
    y `ejecutar_sincronizacion.bat:10` (`-m src.sincronizar_albaranes`); el grafo estático de imports
    transitivos de ambas no alcanza `runtime_supabase` ni usa imports dinámicos (`CONFIRMADO POR CÓDIGO`).
  - Noche del 18/10: importación código 0 (164 PDF, 0 nuevos, 0 errores); sincronización código 0
    (17 albaranes nuevos, `IdContador` máximo 295057); sin `permission denied` ni 42501 en ningún log.
  - 279 líneas vigentes con albarán y 0 albaranes duplicados entre ellas.
  - Precondiciones de `desplegar_21.py` ejecutadas antes en producción en transacción READ_ONLY: 9/9.
- **Despliegue:** `desplegar_21.py a91ca22 f0a99416…bfcaca`, 15:50:22–15:50:23 UTC, una transacción,
  9 precondiciones en verde, sin reintentos; SQL normalizado a LF idéntico al de `a91ca22` (SHA-256
  `f0a99416d2739a81a762f5b788fac402cf8277454897848346aa2e45e1bfcaca`); 279 reservas cargadas = 279
  líneas vigentes con albarán.
- **Postcheck** (`comparacion_postcheck.json`, `POSTCHECK_OK`): solo cambiaron
  `cf_persistir_conciliacion`, `cf_evaluar_elegibilidad_conciliacion` y la nueva
  `conciliacion_albaranes_reservados`, iguales a la referencia local 21; todo lo demás, privilegios por
  defecto y `cf_configuracion` idénticos; huellas de las 9 tablas idénticas; operación como antes;
  reservas = líneas vigentes con albarán (279).
- **Prueba funcional READ_ONLY** (`funcional.json`, `FUNCIONAL_OK`): `service_role` lee las reservas
  (279) y ejecuta la elegibilidad; sin INSERT/UPDATE/DELETE/TRUNCATE en la tabla; `anon` y
  `authenticated` reciben «permission denied» en la tabla y en la elegibilidad; ambas funciones
  SECURITY DEFINER, propietario `postgres`, EXECUTE solo `service_role`; tabla de `postgres` con RLS.
- **Elegibilidad cambiada por R16** (informativa): solo **08007969**
  (`9a1bf74a-0d85-4017-9e33-a8f5e0a9e36e`), de `NO_APTA:TOTAL_NO_EXPLICADO` a `APTA:APTA_MIXTA`. Es
  ahora conciliable; en el banco concilia como DIFERENCIA de 504,09 (pendiente de revisión, ver 2BA).
- **Nada se concilió ni se enriqueció.**

### Hito 2BA: exclusividad de albaranes y elegibilidad proporcional (certificado en local; 21 desplegada en el 2BA-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-10-09, commit local `a91ca22` (sin push).
**Producción no tocada:** solo lecturas READ_ONLY de medición (2026-10-08). Reglas R15, R15b, R15c, R16
y de numeración en `REGLAS_CRITICAS.md`; evidencias fuera del repositorio en
`C:\ControlFarmacias\evidencias_2ba\`.

- **Código:**
  - `conciliacion.py`: `clasificar_numero_albaran`, R15b/R15c, exacto sobre letra final,
    `buscar_albaranes_factura` (exclusividad dentro de la factura y frente a otras facturas) y
    `clase_numero` en la provenance;
  - `repositorios.py`: `leer_paginado` y contexto de exclusividad (reservas vigentes de otras facturas);
  - corrige D12 (registrado en el 2AZ) y la métrica D12 del preflight 2AZ-D (solo conciliaciones
    vigentes).
- **Migración 21** `21_cf_exclusividad_albaranes.sql` (+ rollback; generada por
  `pruebas/auditoria_2ba/generar_migracion_21.py` desde el texto exacto de la 20 y de la 14):
  - tabla `conciliacion_albaranes_reservados`, cargada desde las conciliaciones vigentes (aborta si dos
    comparten albarán);
  - R15 en `cf_persistir_conciliacion` y R16 en `cf_evaluar_elegibilidad_conciliacion`;
  - rollback igual al esquema 20 (test).
  - **Orden de despliegue:** primero la 21 y después el código. El código 2BA no concilia sobre el
    esquema 20 (falla cerrado: no existe la tabla de reservas).
  - `desplegar_21.py` (patrón 2AZ) **ensayado completo en local** sobre `a91ca22`: primer intento
    aplicado (9 precondiciones, 4 reservas cargadas, esquema igual a la referencia, huellas intactas);
    segundo intento falla en precondiciones y revierte sin cambios.
- **Scripts READ_ONLY del 2AT** (`pruebas/auditoria_2at/auditoria_readonly.py`): `_ConsultaLectura`
  pagina con `range` (falla cerrado sin `order`), lee la tabla de reservas y el preflight compara la
  elegibilidad productiva con la **21**. Desde este commit, esos scripts solo sirven con la 21
  desplegada.
- **Banco 2AY con el código 2BA** (`verificacion_src_2ba.json`): 47 facturas Alliance, 47 aptas (antes
  42), 27 conciliadas; **0 diferencias** con la medición aprobada por Pio
  (`medicion_r15b_exacta_sobre_sufijo.json`). Cambios frente al código 2AZ: 08007969, 08008834,
  08010085, 08010461 y 08010885 pasan a aptas por R16 (08008834 y 08010885 concilian); 08007970 pasa
  de CONCILIADA (−0,08) a DIFERENCIA de 38,98 y 08009716 de CONCILIADA a DIFERENCIA de 113,73 (un
  albarán sin casar en cada una; causa por línea no analizada en este hito).
- **Riesgo de las tareas nocturnas con el código 2BA en disco:** ninguno de sus puntos de entrada
  importa `runtime_supabase` (verificado en el 2BA-D, ver arriba).
- **Pendientes:**
  - ~~despliegue de la 21~~: hecho en el Hito 2BA-D (2026-10-19);
  - **08007969** (MIXTA, 12.807,17): con R16 pasa a APTA, pero en el banco concilia como DIFERENCIA de
    504,09 (127 albaranes casados, 1 sin coincidencia). Revisar antes de conciliarla. Causa localizada y
    corregida en Farmatic en el Hito 2BB (08C20268); pendiente de que Supabase refleje el cambio;
  - **duplicados en Farmatic 08C66676 / 08C66676A** (08009718, línea de 31,59): misma fecha y PUC 31,58
    (caso fijado en `test_exacto_se_impone_a_la_letra_final_08009718`). El número exacto se impone y
    deja libre el `A`; posible doble registro en Farmatic. Revisión de Pio en Farmatic (solo lectura);
  - ~~`tests/test_sql_explorer_entrada.py::test_valor_filtro_por_tuberia_sin_bom_ni_fin_de_linea`~~:
    corregido por Pio en `675cff3` (lectura de stdin por tubería como UTF-8); suite sin `pg17_local`
    en verde desde entonces (1664 passed).
- **Suites (2BA, `--basetemp`, MOSTRADOR\Usuari):**
  - 1662 passed sin `pg17_local`, 1 failed (el test anterior);
  - `pg17_local`: 119 passed y 1 skipped antes del commit (el ensayo de la 21, que exige el commit);
    tras el commit, el ensayo y la prueba de solo lectura de sus precondiciones: 2 passed.
  - Tests existentes actualizados por cambio de contrato, cada uno con su justificación:
    - 2AV, ensayo 2AT, 2AX y 2AZ concilian con la 21 aplicada; 4.2 y 4.11 siguen sobre la 18 (certifican
      la propia 18); 4.13 crea los datos de la 18 con sus RPC;
    - 08007969 APTA por R16 (4.14 y escenario del ensayo 2AT, que además la desplaza en el ordering);
    - 08D28707 casa con el interno Q040658/2026 (R15b) y 08011733 queda con diferencia 26,27;
    - sin número, ventana de ±3 días (R15c); lista de migraciones; datos de reservas en los tests de la
      21 (08007971 en estado 2AO no tiene extraídos).

### Hito 2AZ-D: migración 20 desplegada en producción

`CONFIRMADO EN PRODUCCIÓN`, 2026-10-08, con confirmación expresa de Pio.

- **Despliegue:**
  - `pruebas/auditoria_2az/desplegar_20.py 8e6bace aa8f1d55…56a1f`, aplicado de 09:07:02 a 09:07:03
    UTC;
  - SQL normalizado a LF e idéntico al del commit `8e6bace` (SHA-256
    `aa8f1d555f5b61c82c6aaa1df8468f453fca9cef741566d0de2c23baf6d56a1f`);
  - una sola transacción, con las 9 precondiciones en verde y sin reintentos.
  - Scripts READ_ONLY del hito en `pruebas/auditoria_2az_d/preflight_readonly.py`; evidencias en
    `C:\ControlFarmacias\evidencias_2az-d\`.
- **Backup y snapshot previos (READ_ONLY):**
  - `preflight_pre.json` (2026-10-07, SHA-256
    `2908b8e016cb7345cdca9662f9f71b19876f094a0759e13d2dc13d671194c8d3`);
  - base del postcheck: `preflight_predespliegue.json` (2026-10-08 07:15 UTC, SHA-256
    `da8bd03c5e8d1ed7fcc8996f5c666b394062b40d257de2489d63b208ca5ad900`), con definiciones, ACL,
    privilegios por defecto, `cf_configuracion` completa y huellas por fila de 9 tablas sobre columnas
    declaradas antes de ejecutar.
  - Antes del despliegue, los objetos del alcance eran idénticos a la referencia local 19.
- **Postcheck** (`comparacion_postcheck.json`, POSTCHECK_OK):
  - (1) solo cambiaron `cf_configuracion`, `cf_persistir_conciliacion` y la nueva
    `cf_enriquecer_factura`;
  - (2) los tres son iguales a la referencia local 20;
  - (3) todo lo demás, idéntico.
  - Privilegios por defecto sin cambios.
  - `cf_configuracion`: suelo 0,05, por_albarán 0,01, tope 0,50; el resto sin cambios.
  - Huellas de las 9 tablas idénticas.
  - Flags `f|f|f|{PIO}`; workers, locks y claims a 0.
- **Prueba funcional READ_ONLY** (`SET LOCAL ROLE`):
  - `service_role` lee la configuración con los parámetros R11;
  - `anon` recibe «permission denied» al ejecutar `cf_enriquecer_factura`;
  - ambas funciones tienen EXECUTE solo para `service_role`.
- **Nada se concilió ni se enriqueció.** 08007971 sigue pendiente de un hito posterior.
- **Auditoría READ_ONLY de las 13 conciliaciones** (informativa):
  - ningún detalle casa por PVP con número distinto, así que D11 no afecta a ninguna conciliación
    existente;
  - las conciliaciones vigentes no comparten ningún albarán (D12: 0);
  - las 7 vigentes CONCILIADA siguen CONCILIADA al simularlas con D11 y R11.
  - La métrica automática marcó 08009277 como afectada por D12, pero es un falso positivo: cuenta su
    intento previo, no vigente. **Corrección de la métrica: hito posterior.**
- **08B96275:**
  - ya está en `Supabase.albaranes`: IdContador 293646, SAFA (`id_proveedor` `0002 `), PUC 6,51,
    PVP 0,00, importado en la sincronización del 2026-10-06;
  - su fecha es **05/06/2026**, frente al 11/06 que figura en el PDF; queda dentro de la ventana de
    ±15 días.
- **Deuda conocida aceptada por Pio:** `rls_auto_enable()`.
  - Función de plataforma Supabase: *event trigger* `ensure_rls` que activa automáticamente RLS en
    tablas nuevas de `public`.
  - SECURITY DEFINER, propietario `postgres`, EXECUTE para PUBLIC, `anon` y `authenticated`.
  - Figuraba en el inventario del 2AW y quedó fuera del alcance del 2AX.
  - También hay dos índices extra en `albaranes` (por `fecha` y por `id_proveedor`): deriva del
    baseline.
- **Logs de las noches con el código `8e6bace` en disco:**
  - 06/10 y 07/10: código de salida 0;
  - sin `permission denied` ni 42501;
  - albaranes nuevos: 38 y 43.
  - Las tareas nocturnas no importan ningún módulo cambiado en el 2AZ.
- **Primera ejecución nocturna con la 20 en producción** (2026-10-08, 21:00 importación y 21:30
  sincronización): revisada por Pio el 2026-10-09, **OK** (código de salida 0, sin `permission
  denied` ni 42501, filas nuevas coherentes). Fuente: confirmación de Pio en el Hito 2BA; no
  revalidado por Claude.

### Hito 2AZ: Alliance completa, tolerancia proporcional y enriquecimiento (certificado en local; desplegado en el 2AZ-D)

`CONFIRMADO POR TEST` (PostgreSQL 17 local), 2026-10-06/07. **Producción no tocada:** solo lecturas
READ_ONLY para diagnósticos. Reglas R10–R14 y D11 en `REGLAS_CRITICAS.md`; diseño en
`pruebas/auditoria_2az/DISENO.md`; evidencias fuera del repositorio en
`C:\ControlFarmacias\evidencias_2az\`.

- **Código:**
  - adaptador Alliance 1.3.0 (R10, D8 y R14);
  - puente `multifactura-local-2`;
  - `buscar_candidato_albaran` con D11;
  - `ReglaTolerancia` (R11) en `conciliar_importes` y `WorkerConciliacion`;
  - `runtime_supabase/enriquecimiento.py` (R12) y `construir_worker_enriquecimiento_manual`.
- **Migración 20** `20_cf_alliance_tolerancia_enriquecimiento.sql` (+ rollback; generada por
  `pruebas/auditoria_2az/generar_migracion_20.py` desde el texto exacto de la 18):
  - parámetros R11 con check;
  - `cf_persistir_conciliacion` con validación y registro de R11;
  - nueva RPC `cf_enriquecer_factura` (SECURITY DEFINER, owner postgres, solo service_role).
  - Certificada en local; **desplegada en producción en el 2AZ-D (2026-10-08)**.
  - Rollback igual al esquema 19 (`pg_dump -s`).
  - Scripts ensayados completos en local: `desplegar_20.py` y `enriquecer_una_vez.py`.
- **Orden de despliegue (2AZ-D):** primero la 20 y después el código, sin conciliaciones entre medias.
- **Primer error operativo real detectado por la conciliación (08007501, Alliance, 6,51 €):**
  - el albarán 08B96275 (SAFA, 6,51 €; tipo COSTO TELEVENTA) faltaba en Farmatic por un error humano
    de entrada;
  - Pio lo registró en Farmatic el 2026-10-06 y llegará a Supabase con la sincronización nocturna;
  - el volcado READ_ONLY del 2026-10-06 18:05 UTC no lo contiene, así que el banco da 08007501 APTA
    pero no conciliada (DIFERENCIA, albarán sin casar);
  - **sin D11 el error habría quedado oculto**: la regla anterior casaba 08B96275 con 08B96475 (PUC
    2,09) por su PVP de 6,49.
  - **Pendiente para el próximo preflight con lectura de producción:** verificar READ_ONLY que
    08B96275 (o el número con que se registrara) existe en `Supabase.albaranes` con PUC 6,51 y
    proveedor SAFA. Solo informar.
- **Diagnósticos de la Fase 1** (READ_ONLY, 2026-10-06):
  - 1.1/1.2: filas COSTO TELEVENTA del corpus: 08B96275 (6,51) es mercancía; 08B79008 y 08B96274
    tienen importe 0,00 y son informativas. Ninguna está en Supabase.
  - 1.3: los 18,07 € de 08011733 se componen de 15,91 de `SERVICIO COVID19` 08D32860 (existe en
    Supabase con PUC 15,91), 2,11 de 08D28707 (ambiguo entre Q040658/2026 y 08M82343; sigue sin casar)
    y 0,05 de redondeos de 42 albaranes. Con R10 la diferencia baja a 2,16.
  - 1.4: Alliance imprime una única FECHA VENCIMIENTO por factura y ningún importe de vencimiento.
    Base de R14.
- **Banco 2AY con el código 2AZ** (comparación en `evidencias_2az\banco\comparacion_2ay_2az.json`):
  - facturas Alliance aptas: 35 → 42 (las 5 previstas por 2AU, más 08007501 y 08011733 por la R10
    ampliada);
  - conciliadas con R11: 26 de 47; 08010887 sigue CONCILIADA por el suelo.
  - **D11 cambia el emparejamiento de 11 facturas.** Antes, muchas líneas casaban por PVP con número
    distinto, casi siempre con albaranes ajenos (p. ej. 08008835 / 08C40230 ↔ 08M35806). D11 las
    elimina, y 08008835 pasa de CONCILIADA a DIFERENCIA de 18,76.
- **Defecto previo registrado (D12; corregido en el Hito 2BA con R15; 21 desplegada en el 2BA-D):** `buscar_candidato_albaran` no tiene exclusividad,
  y un mismo albarán de Farmatic puede casarse con varias líneas o facturas. D11 lo hace más visible
  (p. ej. Q039707/2026 en 08006568; 08M39484 entre 08008427 y 08008430). Hito propio.
- **Hitos futuros registrados (NO implementados):**
  - a) cierre manual de conciliación con justificación de Pio para facturas en
    `REVISION_CONCILIACION`, sin alterar albaranes ni importes, con provenance e historial;
  - b) informe periódico de «albaranes facturados no encontrados en Farmatic» por proveedor y
    periodo;
  - c) hito COFARES con la clasificación de Pio (en `REGLAS_CRITICAS.md`).
- **Suites (2AZ, `--basetemp`, MOSTRADOR\Usuari):**
  - 1612 passed sin `pg17_local` (incluye 36 tests nuevos del 2AZ);
  - banco 2AY: 13 passed;
  - `pg17_local` antes del commit: 104 passed, más el ensayo del despliegue de la 20, que exige verificar
    el SHA contra el commit y por eso se ejecuta sobre el commit del hito (resultado en el informe
    del 2AZ).
  - Tests existentes actualizados por cambio de contrato, cada uno con su justificación:
    - versión Alliance 1.3.0;
    - vencimientos con importe por R14;
    - 08007971 apta por R10;
    - lista de migraciones;
    - payloads del simulador con tolerancia R11;
    - ensayo 2AT con la 20 aplicada;
    - expectativas del parche 2AU.
- **Incidente de permisos del 2AZ interrumpido** (2026-10-06): una orden que figuraba como rechazada
  llegó a ejecutarse (cambio sin commit en `multifactura.py`; guardado y revertido). Documentado en
  `evidencias_2az\incidente_permisos.md`. Sin efecto en producción.

### Evolución histórica útil

- La certificación 2AJ del 2026-09-22 registró 141 PDF omitidos y 138 documentos
  PIO. La 2AK conservó 138 documentos, 7 facturas, 7 normalizaciones,
  12 conciliaciones, 0 workers y 0 locks. `HISTÓRICO`; fue superada por la captura
  del Hito 0.1.
- La certificación 2AH del 2026-09-22 registró 43 albaranes nuevos y máximo
  `IdContador` 291852. `HISTÓRICO`; fue superada por la evidencia indicada arriba.

## Versiones y certificación

- Migración anterior desplegada: `17_cf_replay_y_fallos_no_bloqueantes.sql`,
  reglas R1–R4 (ver `REGLAS_CRITICAS.md`). `CONFIRMADO EN PRODUCCIÓN` (Hito 2AS,
  aplicada 2026-09-25 14:08:29–14:08:30 UTC, una transacción, project ref
  `vklaiuytvegkelgyspxc`, SQL normalizado a LF con SHA-256
  `6e7e8f78bd3f45df727392e7601dff6007e19cca2384525c80330efc37698b63`, con
  confirmación expresa de Pio). Backup previo READ_ONLY fuera del repo con SHA-256
  `c91e893a01888fd6845603ae5c411b61fa28d1e609cccf92f38a02198da77cdf`.
  Parámetros R3 en `cf_configuracion`: `normalizacion_max_intentos=4`,
  `normalizacion_backoff={1 h, 6 h, 24 h}`. Postcheck: definiciones iguales a la
  referencia local 17 (LF), selector idéntico, anon/authenticated sin EXECUTE en
  las funciones de la 17 (se retiró el EXECUTE de `authenticated` sobre
  `cf_solicitar_reprocesado`), conteos, estados y huellas de facturas idénticos;
  la huella de `normalizacion_ejecuciones` solo cambia por la columna nueva
  `clase_fallo` (nula en las 7 filas). Anterior: `16_cf_worker_manual_one_shot.sql`
  (2AN, 2026-09-24).
- El Python de 2AR (envío de `p_clase_fallo`) exige la migración 17; para
  revertir, primero el código y después el rollback SQL (requiere confirmación
  de Pio).
- Migración anterior desplegada: `18_cf_conciliacion_manual_atomica.sql`
  (+ `.rollback.sql`), reglas R5–R9 y D-A/D-B (ver `REGLAS_CRITICAS.md`).
  `CONFIRMADO EN PRODUCCIÓN` (Hito 2AW, aplicada 2026-09-28
  16:09:28–16:09:29 UTC, una transacción con 8 precondiciones, project ref
  `vklaiuytvegkelgyspxc`, SQL de `e546e6b` normalizado a LF con SHA-256
  `d4832f42b756f6b89fc8fd8b2f0a4409bc4ccd044730e9cf69f90baccc44878f`, con
  confirmación expresa de Pio). Backup previo READ_ONLY fuera del repo
  (`backup_pre_2aw.json`) con SHA-256
  `a900abffd19af98c0973d647b903b4035775cb9d6e42091ee2e96df410eaca15`.
  Parámetros en `cf_configuracion`: `conciliacion_max_intentos=4`,
  `conciliacion_backoff={1 h, 6 h, 24 h}`; tolerancia sin cambios (0,05).
  Postcheck: definiciones, propiedades, checks, índices, columnas y vistas
  iguales a la referencia local 18 (LF); selector idéntico al de la 14 salvo el
  interruptor; anon/authenticated/PUBLIC sin EXECUTE en ninguna función de la 18
  (se retiró el EXECUTE de `authenticated` sobre
  `cf_solicitar_reintento_conciliacion`); núcleo sin `service_role`; huellas de
  las 12 facturas, 12 conciliaciones, 749 detalles, configuración e historial
  idénticas; flags, workers, locks y claims sin cambios. Diseño en
  `pruebas/auditoria_2av/DISENO.md`. El Python de conciliación exige la 18.
  Primera y única conciliación ejecutada con la 18: Hito 2AT rev2 (ver "Primera
  conciliación manual one-shot productiva"); sin worker automático ni cambio de flags.
- **Rollback productivo de la 18** (solo con confirmación de Pio; primero el
  código, después el SQL): el rollback versionado deja
  `cf_solicitar_reintento_conciliacion` con EXECUTE solo para `authenticated`
  (estado del esquema versionado). En producción, antes de la 18, también tenía
  `service_role` (privilegios por defecto de Supabase). Tras el rollback hay que
  ejecutar además
  `grant execute on function public.cf_solicitar_reintento_conciliacion(uuid, text) to service_role;`
  para restaurar el ACL previo, guardado en `backup_pre_2aw.json`.
- **Migración más reciente desplegada: `21_cf_exclusividad_albaranes.sql`** (+ rollback).
  `CONFIRMADO EN PRODUCCIÓN` (Hito 2BA-D, 2026-10-19 15:50:22–15:50:23 UTC):
  - SHA-256 LF `f0a99416…bfcaca` (commit `a91ca22`);
  - backup previo `preflight_pre.json` (SHA-256 `92266084…8ab173`);
  - POSTCHECK_OK y FUNCIONAL_OK.
  - Detalle en «Hito 2BA-D»; reglas en «Hito 2BA».
  - **Rollback** (solo con confirmación de Pio): primero el código y después
    `21_cf_exclusividad_albaranes.rollback.sql`, que devuelve el esquema 20 (y elimina las reservas).
- Migración anterior desplegada: `20_cf_alliance_tolerancia_enriquecimiento.sql`
  (+ rollback). `CONFIRMADO EN PRODUCCIÓN` (Hito 2AZ-D, 2026-10-08 09:07:02–09:07:03 UTC):
  - SHA-256 LF `aa8f1d55…56a1f`;
  - backup previo `preflight_predespliegue.json` (SHA-256 `da8bd03c…5ad900`);
  - POSTCHECK_OK.
  - Detalle en «Hito 2AZ-D».
  - **Rollback** (solo con confirmación de Pio): primero el código y después
    `20_cf_alliance_tolerancia_enriquecimiento.rollback.sql`, que devuelve el esquema 19.
- Migración anterior desplegada: `19_cf_privilegios_minimos.sql`
  (+ `.rollback.sql`), privilegios mínimos. `CONFIRMADO EN PRODUCCIÓN` (Hito 2AX,
  aplicada 2026-09-29 07:07:45–07:07:46 UTC, una transacción con 8
  precondiciones, project ref `vklaiuytvegkelgyspxc`, SQL de `f9ff625` en LF con
  SHA-256 `3a923261419d3a85dbe786881f428c945833f9930c188266ece8d675b4a2cd93`,
  script `pruebas/auditoria_2ax/desplegar_19.py` de `a66ff4a` ensayado completo
  en local, con confirmación expresa de Pio). Backup previo READ_ONLY fuera del
  repo (`backup_pre_2ax.json`) con SHA-256
  `8f47c66bf98ee84e4938d1b8ce87788e840fea98ebe2c40bcb1164015cba4371`; foto previa
  inmediata `inventario_predespliegue.json` (SHA-256 `4d12cd95…`). Un primer
  intento el 2026-09-28 se revirtió sin cambios (defecto del script, corregido).
  **Matriz resultante** (tablas, vistas y secuencias de `public`): PUBLIC, anon y
  authenticated sin ningún privilegio; `service_role` solo `SELECT, INSERT` en
  `documentos_facturas` y `albaranes`, y `SELECT` en `facturas`,
  `cf_configuracion`, `proveedores`, `facturas_movimientos`,
  `facturas_albaranes_extraidos` y `normalizacion_ejecuciones`; nada en el resto
  (se escribe vía RPC SECURITY DEFINER). `cf_validar_factura` y
  `cf_desvalidar_factura`: solo el propietario. RLS activado en las 16 tablas;
  políticas y storage sin cambios (bucket `facturas-pdf` privado, sin políticas
  en `storage.objects`). Privilegios por defecto de `postgres`: solo `postgres` y
  `service_role` en tablas, secuencias y funciones de `public`, y sin EXECUTE
  global a PUBLIC en funciones. Postcheck: solo cambiaron los 24 objetos del
  alcance, iguales a la referencia local 19; huellas de facturas, conciliaciones,
  `documentos_facturas` y albaranes idénticas; `service_role` lee y ejecuta
  `cf_evaluar_elegibilidad_conciliacion`; anon recibe `permission denied`.
- **Verificación de la primera ejecución nocturna con la 19** (2026-09-29, 21:00
  importación y 21:30 sincronización; revisar el 2026-09-30 por la mañana):
  1. Task Scheduler (solo lectura): "ControlFarmacias - Importar facturas" y
     "Sincronización ControlFarmacias" con Last Run Time de la noche y Last Run
     Result = 0.
  2. `logs/automatizacion_facturas.log` y `logs/automatizacion_albaranes.log`:
     la ejecución de la noche sin `permission denied`, `42501` ni errores de
     Supabase; código de salida 0.
  3. READ_ONLY en Supabase: `documentos_facturas` y `albaranes` con filas nuevas
     (`fecha_importacion` de la noche) si hubo PDF o albaranes nuevos; el
     `IdContador` máximo coherente con el log de sincronización.
  4. Si falla por privilegios: con confirmación de Pio, aplicar
     `sql/migrations/19_cf_privilegios_minimos.rollback.sql` (restaura
     exactamente la matriz y los privilegios por defecto previos) y relanzar la
     tarea afectada manualmente. No aplica el ajuste manual de la 18: el rollback
     de la 19 no toca funciones de conciliación.
- Normalizador V2 declarado por el pipeline: `2.2.0`.
- Motor documental local declarado por el servicio: `0.5.0`.
- `OrquestadorExtraccionProductiva` no declara versión propia. V0.1.3 identifica
  una validación histórica del ejecutor; V0.2.12 pertenece al CLI externo `cf`.
- Recuento estático actual: 66 archivos que contienen funciones de test y 787
  funciones `test_*`. El árbol tiene además `tests/conftest.py`, por lo que un
  conteo bruto de archivos Python da 67. `CONFIRMADO POR CÓDIGO`, 2026-09-24.
- Pytest parametriza casos: el número de funciones no equivale al número de casos
  ejecutados.
- Seguridad Farmatic: `23 passed`; finalidad: barreras de solo lectura y bypasses.
- Multifactura/RPC: `49 passed`; finalidad: firma, persistencia y workers asociados.
- Aislamiento logs/data: `3 passed`; finalidad: impedir escrituras productivas
  durante pytest.
- Suite de módulo: `216 passed`; finalidad: runtime Supabase, seguridad y
  aislamiento del módulo.
- Suite completa del Hito 0: `1058 passed`, `0 failed`, 53,54 s.
- Todos estos resultados son `CONFIRMADO POR CERTIFICACIÓN ARCHIVADA` del Hito 0,
  2026-09-24. Los focales se solapan y no se suman entre sí ni se comparan con los
  66 archivos como si fueran la misma suite.

## Producción durante el Hito 0

No se tocó Farmatic ni Supabase productivo; no se cambiaron flags, no se activaron
workers y no se modificó Task Scheduler. Estado: `CONFIRMADO POR CERTIFICACIÓN
ARCHIVADA` mediante el registro/certificación del Hito 0, 2026-09-24; no revalidado
mediante consulta remota posterior.

## Límites conocidos

- Riesgo residual aceptado por Pio (Hito 2AX, 2026-09-28): los privilegios por
  defecto de `supabase_admin` sobre `public` (ALL en tablas, secuencias y
  funciones para anon, authenticated y service_role) no se pueden alterar desde
  `postgres` (no es miembro de `supabase_admin` ni superusuario). Un objeto que
  cree `supabase_admin` en `public` nacería abierto. Hoy no hay ninguno.
  **Comprobación obligatoria en todo preflight futuro:** ningún objeto de
  `public` (tablas, vistas, secuencias, funciones) con propietario distinto de
  `postgres`; si aparece alguno → PARAR.
- Deuda del baseline (Hito 2AX, aceptada por Pio): 4 funciones fuera del alcance
  de la 19 tienen en producción privilegios explícitos que el baseline local no
  reproduce (privilegios por defecto de Supabase): `cf_historial_append_only()`,
  `cf_set_updated_at()` y `cf_resultado_conciliacion(numeric,numeric)` con
  EXECUTE explícito para PUBLIC, anon, authenticated y service_role; y
  `cf_solicitar_reprocesado(uuid,text)` con EXECUTE para service_role.
  Idénticas antes y después de la 19. Se suma a la deuda de baseline de 2AS.

- Deuda aceptada por Pio (Hito 2AS, 2026-09-25; `CONFIRMADO EN PRODUCCIÓN` por
  preflight READ_ONLY): el baseline local (`sql/staging/00`) no reproduce los
  privilegios por defecto de Supabase (`pg_default_acl` concede EXECUTE a
  `anon`, `authenticated` y `service_role` sobre funciones nuevas de `public`)
  ni la columna productiva `documentos_facturas.observaciones`. Consecuencia
  observada: `service_role` tiene EXECUTE sobre `cf_solicitar_reprocesado` en
  producción y no en local. `PENDIENTE`: alinear el baseline local con el
  esquema y privilegios de Supabase en un hito propio.
- Deuda registrada por Pio (Hito 2AS, 2026-09-25): `estado_persistencia=PENDIENTE`
  desfasado en los 4 documentos `NORMALIZADA` persistidos por la vía directa
  (`cf_persistir_normalizacion`) antes de la migración 15: Logista `0387e00a`,
  COFARES `fcbd0d02` y HEFAME `1c37b4d1`/`ee494032`. No son reclamables
  (`NORMALIZADA`). Corrección en hito propio; no se modifican ahora.
- Deuda registrada por Pio (Hito 2AO rev3, 2026-09-25; `CONFIRMADO EN
  PRODUCCIÓN`), hito propio, **no implementada**:
  - la persistencia (`cf_persistir_normalizacion`, migración 17) solo admite
    `FACTURA`, `ABONO`, `FACTURA_RECTIFICATIVA` y `OTRO`; `FACTURA_DUPLICADO` se
    guarda como `tipo_documento=OTRO` (el valor original queda en
    `datos_extraidos.tipo_documento`). Pendiente: mapear `FACTURA_DUPLICADO` →
    `FACTURA`;
  - reclasificar las facturas afectadas: Alliance 08009277/08009278/08009279 y
    08007969/08007970/08007971/08007972/08007973 (y revisar COFARES 5460017198,
    `FACTURA_RECTIFICATIVA_CONDICIONES_COMERCIALES` → `OTRO`);
  - `categoria` de 08009277 (y 08007969) es `OTRO` porque la persistencia solo
    mapea `MERCANCIA`/`SERVICIOS` y la naturaleza es `MIXTA`. La elegibilidad
    (`cf_evaluar_elegibilidad_conciliacion`) y el claim de conciliación no usan
    `tipo_documento` ni `categoria` (usan `datos_extraidos.naturaleza_principal`),
    pero la búsqueda de albaranes sí usa `categoria`:
    `runtime_supabase/repositorios.py:322-326` busca albaranes si
    `categoria = MERCANCIA` o la naturaleza es `MIXTA`, y movimientos de servicio
    si `categoria = CUOTA_SERVICIO` o `MIXTA`; en otro caso lanza
    `TIPO_DOCUMENTAL_NO_DEMOSTRADO`. Hoy no afecta porque `OTRO` solo sale de
    `MIXTA`, pero una categoría distinta de `MERCANCIA`/`CUOTA_SERVICIO` sin
    naturaleza `MIXTA` quedaría fuera de conciliación.
- Deuda para el **Hito 2AU** (diagnóstico de 08007971 en el Hito 2AO rev3,
  2026-09-25; `CONFIRMADO POR CÓDIGO` y por extracción local READ_ONLY del
  mirror). **No implementada**:
  - **Tipos de pedido Alliance no certificados.** El adaptador
    (`motor_local/adaptadores/alliance.py:21-27`,
    `TIPOS_PEDIDO_MERCANCIA_ALLIANCE`) solo certifica `NORMAL ACUSTICO`,
    `NETOS PLUS`, `PLATAFORMA 360`, `COSTO LABORAT.` y `ECOCEUTICS`; cualquier
    otro tipo se clasifica `NO_DEMOSTRABLE` y no se promueve a albarán (falla
    cerrado; el extractor lee bien número, fecha, base, total, sentido y rol).
    Alcance medido: facturas Alliance persistidas 8, afectada 1 (08007971:
    3 filas `DIRECTO`). Cola: 9 documentos Alliance reconocidos (35 facturas),
    7 documentos / 9 facturas con 14 filas no promovidas: `ENCARGO VACUNAS` 4
    (08008834, 08009716, 08010461, 08010885), `COSTO TELEVENTA` 3 (08006570,
    08007501 ×2), `DIRECTO` 2 (08006570, 08010887), `MIS RESERVAS` 2
    (08010085), `ABONO ECOCEUTICS` 2 (08006571) y `TELEVENTA 2` 1 (08006570).
    Cota inferior: de 137 documentos en cola, 71 sin layout reconocido, 16 con
    error de extracción local y 1 ausente del mirror.
    Clasificación de Pio (registrada tal cual):
    - `DIRECTO`, `ENCARGO VACUNAS`, `MIS RESERVAS`, `TELEVENTA 2`: MERCANCÍA.
      Certificables solo con albarán coincidente en `Supabase.albaranes` por
      fecha e importe.
    - `COSTO TELEVENTA`: CARGO DE SERVICIO de Alliance, NO mercancía. No se
      cruza con albaranes; es movimiento de servicio.
    - `ABONO ECOCEUTICS`: ABONO, NO cargo. Tratamiento (devolución cruzable en
      Farmatic o abono comercial sin albarán) a determinar en 2AU con evidencia.
  - **Motivo engañoso de incidencia** en `alliance.py:337-342`:
    `CANDIDATO_ALBARAN_NO_PROMOVIDO` declara
    `FALTA_EVIDENCIA_POSITIVA_DE_ROL_O_SEGMENTACION` aunque rol y segmentación
    son correctos. Sustituir por `TIPO_PEDIDO_NO_CERTIFICADO` con el tipo
    encontrado.
  - **08007971 persistida sin albaranes** (3 `DIRECTO`: 08C18299, 08M24229,
    08M25574; en conciliación quedaría `NO_APTA` `FALTAN_ALBARANES_MERCANCIA`).
    Requiere un camino de enriquecimiento, no reprocesado: la identidad
    económica bloquearía las 5 facturas del documento como duplicadas o el
    reprocesado sería un replay.
  - Evidencia de conciliación: los 3 albaranes existen en `albaranes` (SAFA,
    `PENDIENTE`); 08C18299 figura en Farmatic como `Q039904/2026` (numeración
    distinta). La sincronización no filtra por estado de facturación
    (`IdContador > último`). Simulado con `buscar_candidato_albaran`: los 3
    darían `MATCH_UNICO` (08C18299 por proveedor + fecha + importe con número
    `DIFERENTE`; los otros dos por número exacto).
  - Pendiente de verificar en 2AU: si la conciliación actual descuenta
    movimientos de servicio y abonos al calcular el importe explicado.
  - Aplazado (no necesario ahora): relación en Farmatic entre `Q039904/2026` y
    08C18299; requiere la identidad `ControlFarmaciasRO` (la sesión ordinaria
    `MOSTRADOR\Usuari` es rechazada por la barrera de solo lectura).

- Hallazgos del Hito 2AV (2026-09-25; `CONFIRMADO POR TEST` en PostgreSQL 17
  local con el PDF real del 2AO, sin producción), **no corregidos**:
  - Deuda de tolerancia (decisión de Pio D-C en 2AW: NO tocar; se trata con la
    deuda 2AU):
    08007969 (MIXTA) sale `NO_APTA` `TOTAL_NO_EXPLICADO`: albaranes extraídos
    13.020,88 + movimientos −213,78 = 12.807,10 frente a un total de 12.807,17
    (0,07 > tolerancia 0,05). Con 08007971 (sin albaranes, deuda 2AU), 2 de las
    5 facturas del 2AO no son conciliables hoy; aptas: 08007970, 08007972 y
    08007973.
  - 08007970 con albaranes operacionales sintéticos (número, fecha y PUC del
    PDF): `CONCILIADA`, explicado 2.356,68, diferencia −0,04, 71 albaranes 1:1.
    El resultado productivo dependerá de los importes reales de Farmatic.
  - Resuelto en el Hito 2AW (D-A): un resultado `DIFERENCIA` consume intento con
    backoff y al 4.º pasa a `REVISION_CONCILIACION`.

- La extracción completa no está certificada para cualquier layout posible.
- La barrera documental de identidad/farmacia no está demostrada como universal en
  todos los ensambladores históricos.
- Permanecen gaps funcionales registrados para el sentido del descuento por pronto
  pago de COFARES y la relación de abonos de DERMOFARM con la factura del mes
  siguiente.
- SAFA no tiene extractor local propio. Beiersdorf está sin extractor implementado.
  Esto no impide que SAFA, Alliance y Cencora se canonicalicen dentro del grupo
  funcional autorizado de conciliación: extracción y conciliación son niveles
  distintos.
- Conciliación bancaria, Norma 43, Telegram e interfaz web no están implementados.
