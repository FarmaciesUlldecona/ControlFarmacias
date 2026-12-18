// H7: genera web/fixtures/cashflow/cashflow.json (datos ficticios con la forma del contrato del circuito:
// cf_cashflow_importaciones, cf_cashflow_cuentas, cf_cashflow_importes, cf_cashflow_saldos). Sin datos reales.
//
// Uso: npm run fixtures:cashflow (en web/app). check_fixtures comprueba que el fichero está al día.
//
// Casos que cubre (fecha de referencia 16/11/2026; última decena con saldo de banco: 01–10/11/2026):
//   - PIO y RITA, decenas reales desde octubre de 2025 (el año anterior de los modelos trimestrales) y previstas hasta
//     diciembre de 2027.
//   H7-REAL-2 (previsión por cuenta y categoría: vencimientos > apunte manual > Excel > media por posición de decena):
//   - El Excel futuro está poco anotado (como el de Pío): personal, alquiler del local, el robot, la campaña de HEFAME de
//     RITA, un TPV de Navidad de PIO (12.500 en 21–31/12/2026) y los traspasos con contrapartida. El resto, media de la
//     misma posición de decena en los últimos 3 meses reales. Los cobros reales varían por mes (+300, −100, −200: suman 0
//     en 3 meses seguidos), así que la media de cada posición es la cifra base: TPV PIO 11.000 / 10.000 / 9.000.
//   - SOE en la 3.ª decena: su media cae en su decena (PIO 40.000, RITA 20.000).
//   - «RS Modelo 303» y «RS Modelo 111» (trimestrales, 2.ª decena de enero, abril, julio y octubre): el mismo mes del año
//     anterior (enero de 2027 = enero de 2026: 8.500 y 1.500 en PIO).
//   - H7-REAL-4: traspasos internos (conceptos de TRASPASOS_INTERNOS: «La Caixa Rita» ↔ «DEPÓSITO CONECTADO», neutros y
//     sin media; dos sin contrapartida en la 3.ª decena de agosto a octubre de 2026, sin aviso) y externos («TRASPASO A
//     FONDOS/VALORS» en PIO, «TRASPASO A LA SL (JUBILACIO ETC)» en RITA): cuentan en el saldo y llevan media por concepto.
//   - RITA con «RE Cobro efectivo / COBRO EFECTIU» en todas las decenas reales (como su hoja del Excel).
//   - Naranja: RITA queda en negativo en 11–20/12/2026 (campaña de HEFAME y paga extra) y PIO la cubre; RITA recupera en
//     21–31/12/2026, la decena de la SOE.
//   - Rojo: el consolidado queda en negativo en 11–20/01/2027 (modelos trimestrales y el robot dispensador de PIO).
//   - Vencimiento del sistema y Excel distintos: ALLIANCE en 11–20/11/2026 (Excel 520,00 €; sistema 472,22 €, F02).
//     H7-REAL-3: «RS Proveedores» tiene vencimientos, así que va por concepto: ALLIANCE por vencimientos y el resto por la
//     media de la 2.ª decena sin ALLIANCE (COFARES 4.500 + HEFAME 3.500 + LOGISTA 800 = 8.800), sin doble cómputo.
//     H7-REAL-5: los vencimientos son un mínimo: los de ALLIANCE (472,22) son menores que su media de la 2.ª decena
//     (6.000), así que cuenta la media («Vencimientos conocidos 472,22 € (inferiores a la media)»). El caso contrario
//     (ganan los vencimientos) va en las pruebas unitarias: los fixtures de H6 no tienen otro vencimiento futuro con
//     correspondencia. Robot de 27.700 € para que los avisos sigan siendo los mismos.
//     H7-REAL-8: previsión base = Excel antes que la media; los vencimientos (472,22) se comparan con el Excel (520):
//     gana el Excel. Media de 12 meses; robot de 32.000 € para mantener el rojo de 11–20/01/2027 (2.584,99 €).
//     H7-REAL-9: previsión por concepto, el mayor entre Excel y media (ALLIANCE: su media de 6.000 > Excel 520); los
//     demás conceptos de una categoría anotada llevan su media. Robot de 23.400 € y campaña HEFAME de RITA de 9.800 €
//     para mantener la naranja de RITA (11–20/12/2026, 5.008,33 €) y un solo rojo (11–20/01/2027, 2.598,36 €).
//     H7-VENC-2 (Pío, 11/12/2026): manda la factura: ALLIANCE 11–20/11/2026 cuenta 472,22 (aviso de 47,78 frente al
//     Excel 520); la media del mes lleva la diferencia a 21–30/11. Casos nuevos en junio y julio de 2027 (FILAS_H7_VENC_2
//     y VENCIMIENTOS_CASHFLOW, solo para Cashflow) y préstamo de Alliance (fila propia, sin facturas).
//   H7-REAL-10 (sin media para lo ajeno a la farmacia, esporádicos por el año anterior, terminados, comparación por mes):
//   - «No relacionadas» (alquiler del apartamento, préstamo, retirada del titular) y traspasos externos sin media: solo
//     el Excel (FONDOS 2.500 en 1–10/02/2027) o un apunte. Sin la retirada prevista los saldos suben: reforma del
//     escaparate de RITA (8.180, 11–20/12/2026) para la naranja y robot de 40.000 para el rojo de 11–20/01/2027.
//   - Esporádicos (≤ 3 meses con movimiento en 12): pagas extra, la reparación de la cámara (6.000 en 21–31/03/2027 por
//     el año anterior), KENVUE y DERMOFARMACIA (marzo de 2027).
//   - Terminado: «Mantenimiento antiguo» (PIO, hasta 11–20/07/2026): aviso gris, sin media.
//   - Por mes: TPV de Navidad (Excel 12.500 frente a la media del mes 30.000: la diferencia, 17.500, en 1–10/12);
//     ALLIANCE de noviembre (Excel 520 frente a 12.000: 11.480 en 21–30/11); paga extra de RITA (Excel 7.000 en la 2.ª
//     decena frente al año anterior 7.000 en la 3.ª: solo el Excel); HEFAME de RITA (9.800 frente a 6.000: el Excel).
//   H7-REAL-7: dos alias de KENVUE en la misma decena real (una línea con la suma) y una obra en 12/2027, fuera del
//   horizonte de 12 meses previstos: el consolidado queda en negativo allí, pero sin aviso.
//   - Importación vigente de hace 6 días (10/11/2026).
//   - Cuenta SL: en cf_cashflow_cuentas, sin filas (como el Excel actual) y fuera de la pantalla (solo PIO y RITA).
//   H7-REAL (forma final de la migración 38): ids, importacion_id (todas de la vigente), farmacia de la cuenta y
//   saldo_inicial (saldo_inicial + ΣRE − ΣRS = saldo_formulas en todas las decenas: cuadra). E7: en PIO 21–31/10/2026 el
//   banco va 35,20 € por debajo de las fórmulas.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

export const RUTA_CASHFLOW = join(import.meta.dirname, '..', 'cashflow', 'cashflow.json');
export const HOY_CASHFLOW = '2026-11-16';
const INICIO = '2025-10-01';
const FIN = '2027-12-21';
export const ULTIMA_REAL = '2026-11-01';
/** Saldo de banco al cierre de la última decena real. */
export const PARTIDA = { PIO: 25000, RITA: 2000 };

const DIAS = ['01', '11', '21'];
const sumarMes = (ym, n) => { const [a, m] = ym.split('-').map(Number); return new Date(Date.UTC(a, m - 1 + n, 1)).toISOString().slice(0, 7); };
const siguiente = (d) => (d.endsWith('-21') ? `${sumarMes(d.slice(0, 7), 1)}-01` : `${d.slice(0, 8)}${DIAS[DIAS.indexOf(d.slice(8)) + 1]}`);
const fin = (d) => (d.endsWith('-01') ? `${d.slice(0, 8)}10` : d.endsWith('-11') ? `${d.slice(0, 8)}20`
  : new Date(Date.UTC(Number(d.slice(0, 4)), Number(d.slice(5, 7)), 0)).toISOString().slice(0, 10));
const ord = (d) => DIAS.indexOf(d.slice(8)) + 1;
const mm = (d) => d.slice(5, 7);
const ym = (d) => d.slice(0, 7);
const r2 = (x) => Math.round(x * 100) / 100;

const DECENAS = [];
for (let d = INICIO; d <= FIN; d = siguiente(d)) DECENAS.push(d);

/** Variación mensual de los cobros reales: suma 0 en 3 meses seguidos (la media por posición es la cifra base). */
const VAR = [300, -100, -200];
const variacion = (d) => VAR[(Number(d.slice(0, 4)) * 12 + Number(mm(d))) % 3];
const TRIMESTRE = ['01', '04', '07', '10'];
const SOE_REAL = {
  PIO: { '2025-10': 39800, '2025-11': 40200, '2025-12': 40300, '2026-01': 39600, '2026-02': 40200, '2026-03': 39900, '2026-04': 40400,
    '2026-05': 39700, '2026-06': 39500, '2026-07': 40200, '2026-08': 38900, '2026-09': 40600, '2026-10': 40500 },
  RITA: { '2025-10': 19900, '2025-11': 20200, '2025-12': 20400, '2026-01': 19700, '2026-02': 20100, '2026-03': 19800, '2026-04': 20300,
    '2026-05': 19600, '2026-06': 19600, '2026-07': 20300, '2026-08': 19800, '2026-09': 20500, '2026-10': 19700 },
};
const MODELO_303 = {
  PIO: { '2025-10': 8200, '2026-01': 8500, '2026-04': 7900, '2026-07': 9100, '2026-10': 8800 },
  RITA: { '2025-10': 2900, '2026-01': 3100, '2026-04': 2800, '2026-07': 3300, '2026-10': 3000 },
};
/** Retiradas del titular de agosto a octubre de 2026 (base de la media de la 3.ª decena); antes, las que cierran el mes. */
const RETIRADA = { PIO: { '2026-08': 3500, '2026-09': 2000, '2026-10': 3500 }, RITA: { '2026-08': 3500, '2026-09': 4500, '2026-10': 4000 } };
/** Desde este mes la retirada es la de RETIRADA; antes, la del mismo mes del ciclo (mes % 3: sep 0, oct 1, ago 2). */
const DESDE_RETIRADA_FIJA = '2026-08';
/** Conceptos de traspaso interno (TRASPASOS_INTERNOS) que cierran a 0 los meses reales hasta julio de 2026. */
const TRASPASO_AJUSTE = { PIO: 'La Caixa Rita', RITA: 'TRASPÀS A PIO DEPOSITO CON.' };
const RETIRADA_CICLO = {
  PIO: [RETIRADA.PIO['2026-09'], RETIRADA.PIO['2026-10'], RETIRADA.PIO['2026-08']],
  RITA: [RETIRADA.RITA['2026-09'], RETIRADA.RITA['2026-10'], RETIRADA.RITA['2026-08']],
};
/** Traspasos internos PIO → RITA (con contrapartida: neutros en el consolidado). Conceptos de TRASPASOS_INTERNOS. */
const TRASPASOS = { '2026-09-11': 3000, '2027-03-01': 2000 };
/**
 * Traspasos internos (conceptos de TRASPASOS_INTERNOS) sin contrapartida en la otra cuenta: 3.ª decena de agosto a
 * octubre de 2026. Neutros y sin media; salen en la línea plegada «traspasos no compensados».
 */
const SIN_CONTRAPARTIDA = { PIO: ['DEPOSITO CONECTADO', 6000], RITA: ['TRASPÀS A PIO DEPOSITO CON.', 10000] };
/**
 * H7-REAL-4: traspasos EXTERNOS (conceptos fuera de TRASPASOS_INTERNOS): entradas o salidas reales del consolidado, con
 * media por concepto. PIO «TRASPASO A FONDOS/VALORS» 1.000 € en la 1.ª decena (anotado 2.500 € en 1–10/02/2027: manda
 * el Excel); RITA «TRASPASO A LA SL (JUBILACIO ETC)» 500 € en la 2.ª decena.
 */
const EXTERNOS = { PIO: ['TRASPASO A FONDOS/VALORS', 1, 1000], RITA: ['TRASPASO A LA SL (JUBILACIO ETC)', 2, 500] };
const conSinContrapartida = (d) => ord(d) === 3 && ym(d) >= '2026-08' && ym(d) <= '2026-10';
/** Robot dispensador de PIO (Excel, 11–20/01/2027): el rojo del consolidado. H7-REAL-10: 40.000 € (antes 23.400). */
const ROBOT = 40000;
/** H7-REAL-10: reforma del escaparate de RITA (Excel, 11–20/12/2026): la naranja de RITA. */
const REFORMA_RITA = 8180;

/** H7-VENC-2: préstamo de Alliance (4.120,25 €/mes en la 1.ª decena, hasta 01/2028). */
export const PRESTAMO_ALLIANCE = { concepto: 'ALLIANCE PRÉSTAMO', importe: 4120.25, hasta: '2028-01-01' };

// [categoría, concepto, real(d) → importe | null, futuro(d) → importe | null (lo anotado en el Excel)]
const nada = () => null;
const CONCEPTOS = {
  PIO: [
    ['RE Cobro TPV', 'TPV CaixaBank', (d) => [11000, 10000, 9000][ord(d) - 1] + variacion(d), (d) => (d === '2026-12-21' ? 12500 : null)],
    ['RE Cobro efectivo', 'Ingresos de caja', (d) => 3000 + variacion(d) / 4, nada],
    ['RE Cobro SOE', 'CatSalut receptes', (d) => (ord(d) === 3 ? SOE_REAL.PIO[ym(d)] : null), nada],
    ['RE No relacionadas con la farmacia', 'Alquiler apartamento', (d) => (ord(d) === 1 ? 650 : null), nada],
    // H7-VENC-3 (corrección): como en el Excel real de PIO, los mayoristas de la lista blanca en «RS Pago mayorista».
    ['RS Pago mayorista', 'ALLIANCE', () => 6000, (d) => (d === '2026-11-11' ? 520 : null)],
    ['RS Pago mayorista', 'COFARES', () => 4500, nada],
    ['RS Proveedores', 'HEFAME', () => 3500, nada],
    ['RS Pago mayorista', 'FEDERACIÓ', (d) => (ord(d) === 3 ? 1500 : null), nada],
    ['RS Proveedores', 'LOGISTA', (d) => (ord(d) === 2 ? 800 : null), nada],
    // H7-VENC-2: préstamo de Alliance (fila propia del Excel, sin factura, hasta 01/2028). Empieza por «ALLIANCE» pero no
    // es la fila ALLIANCE: el enlace con las facturas es exacto (nunca por prefijo) y sigue la regla de siempre. Sale de
    // las nóminas (12.000 − 4.120,25): los saldos no cambian.
    ['RS Proveedores', PRESTAMO_ALLIANCE.concepto, (d) => (ord(d) === 1 ? PRESTAMO_ALLIANCE.importe : null),
      (d) => (ord(d) === 1 && d <= PRESTAMO_ALLIANCE.hasta ? PRESTAMO_ALLIANCE.importe : null)],
    ['RS Personal', 'Nóminas', (d) => (ord(d) === 1 ? r2(12000 - PRESTAMO_ALLIANCE.importe) : null), (d) => (ord(d) === 1 ? r2(12000 - PRESTAMO_ALLIANCE.importe) : null)],
    ['RS Personal', 'Seguridad Social', (d) => (ord(d) === 3 ? 4500 : null), (d) => (ord(d) === 3 ? 4500 : null)],
    ['RS Personal', 'Paga extra', (d) => (ord(d) === 3 && ['06', '12'].includes(mm(d)) ? 12000 : null), (d) => (ord(d) === 3 && ['06', '12'].includes(mm(d)) ? 12000 : null)],
    ['RS Gastos generales', 'Alquiler local', (d) => (ord(d) === 1 ? 2500 : null), (d) => (ord(d) === 1 ? 2500 : null)],
    ['RS Gastos generales', 'Suministros', (d) => (ord(d) === 2 ? 900 : null), nada],
    ['RS Modelo 303', 'IVA trimestral', (d) => (ord(d) === 2 ? MODELO_303.PIO[ym(d)] ?? null : null), nada],
    ['RS Modelo 111', 'Retenciones IRPF', (d) => (ord(d) === 2 && TRIMESTRE.includes(mm(d)) ? 1500 : null), nada],
    ['RS Inversiones', 'Robot dispensador', nada, (d) => (d === '2027-01-11' ? ROBOT : null)],
    // H7-REAL-10: concepto frecuente (300 € en la 2.ª decena hasta julio de 2026) sin movimiento en los últimos 3 meses:
    // posible concepto terminado (sin media; aviso gris). Meses que la retirada deja a 0: los saldos reales no cambian.
    ['RS Gastos generales', 'Mantenimiento antiguo', (d) => (ord(d) === 2 && ym(d) <= '2026-07' ? 300 : null), nada],
    // H7-REAL-11: concepto dado de baja (CONCEPTOS_DE_BAJA: INTELIA desde 01/12/2026): real hasta julio de 2026 (sería un
    // posible terminado: no sale en ese bloque) y 250 € anotados en el Excel en 1–10/01/2027 (no cuentan).
    ['RS Gastos generales', 'INTELIA (Mantenimiento informático)', (d) => (ord(d) === 1 && ym(d) <= '2026-07' ? 250 : null), (d) => (d === '2027-01-01' ? 250 : null)],
    ['RS No relacionadas con la farmacia', 'Préstamo vivienda', (d) => (ord(d) === 1 ? 1200 : null), nada],
    ['RS Traspasos', 'La Caixa Rita', (d) => TRASPASOS[d] ?? null, (d) => TRASPASOS[d] ?? null],
    ['RS Traspasos', SIN_CONTRAPARTIDA.PIO[0], (d) => (conSinContrapartida(d) ? SIN_CONTRAPARTIDA.PIO[1] : null), nada],
    ['RS Traspasos', EXTERNOS.PIO[0], (d) => (ord(d) === EXTERNOS.PIO[1] ? EXTERNOS.PIO[2] : null), (d) => (d === '2027-02-01' ? 2500 : null)],
  ],
  RITA: [
    ['RE Cobro TPV', 'TPV Sabadell', (d) => [5500, 5000, 4500][ord(d) - 1] + variacion(d) / 2, nada],
    // Como la hoja RITA del Excel: «RE Cobro efectivo / COBRO EFECTIU» en todas las decenas.
    ['RE Cobro efectivo', 'COBRO EFECTIU', (d) => 1200 + variacion(d) / 10, nada],
    ['RE Cobro SOE', 'CatSalut receptes', (d) => (ord(d) === 3 ? SOE_REAL.RITA[ym(d)] : null), nada],
    ['RE Traspasos', 'DEPÓSITO CONECTADO', (d) => TRASPASOS[d] ?? null, (d) => TRASPASOS[d] ?? null],
    // H7-REAL-12: COFARES de RITA en «RS Pago proveedores» (como su hoja del Excel): RECLASIFICACION_CONCEPTOS lo muestra
    // en «RS Pago mayorista» (categoría que el Excel de RITA no tiene: se crea); el saldo no cambia.
    ['RS Pago proveedores', 'COFARES', () => 3000, nada],
    ['RS Proveedores', 'HEFAME', () => 2000, (d) => (d === '2026-12-01' ? 9800 : null)],
    ['RS Personal', 'Nóminas', (d) => (ord(d) === 1 ? 6000 : null), (d) => (ord(d) === 1 ? 6000 : null)],
    ['RS Personal', 'Seguridad Social', (d) => (ord(d) === 3 ? 2200 : null), (d) => (ord(d) === 3 ? 2200 : null)],
    // Real: tras la SOE; previsto: en la 2.ª decena de junio y diciembre.
    ['RS Personal', 'Paga extra', (d) => (ord(d) === 3 && ['06', '12'].includes(mm(d)) ? 7000 : null), (d) => (ord(d) === 2 && ['06', '12'].includes(mm(d)) ? 7000 : null)],
    ['RS Gastos generales', 'Alquiler local', (d) => (ord(d) === 1 ? 1500 : null), (d) => (ord(d) === 1 ? 1500 : null)],
    ['RS Gastos generales', 'Suministros', (d) => (ord(d) === 2 ? 500 : null), nada],
    // H7-REAL-10: anotado en el Excel (sin historia): mantiene la naranja de RITA en 11–20/12/2026 sin media de las
    // «no relacionadas» (la retirada del titular ya no se prevé).
    ['RS Gastos generales', 'Reforma escaparate', nada, (d) => (d === '2026-12-11' ? REFORMA_RITA : null)],
    ['RS Modelo 303', 'IVA trimestral', (d) => (ord(d) === 2 ? MODELO_303.RITA[ym(d)] ?? null : null), nada],
    ['RS Traspasos', SIN_CONTRAPARTIDA.RITA[0], (d) => (conSinContrapartida(d) ? SIN_CONTRAPARTIDA.RITA[1] : null), nada],
    ['RS Traspasos', EXTERNOS.RITA[0], (d) => (ord(d) === EXTERNOS.RITA[1] ? EXTERNOS.RITA[2] : null), nada],
  ],
};
const CATEGORIA_RETIRADA = 'RS No relacionadas con la farmacia';
const CONCEPTO_RETIRADA = 'Retirada titular';

/**
 * H7-2: filas con importe negativo (el signo de la celda se respeta): un abono dentro de un proveedor (RS negativo:
 * reduce las salidas; decena real fuera de la base de la media) y una regularización de cobros (RE negativo: reduce las
 * entradas; anotada a futuro). Se suman a las de su concepto.
 */
export const FILAS_NEGATIVAS = [
  { cuenta: 'PIO', decena_inicio: '2026-07-11', categoria: 'RS Pago mayorista', concepto: 'COFARES', importe: -250 },
  { cuenta: 'RITA', decena_inicio: '2026-11-21', categoria: 'RE Otros cobros', concepto: 'Regularización mutua', importe: -120 },
];
/**
 * H7-REAL-7: equivalencias de concepto (CONCEPTOS_EQUIVALENTES, decisión de Pío 25/11/2026). Dos alias de KENVUE en la
 * misma decena real de PIO (11–20/03/2026, fuera de la base de la media y en un mes que la retirada deja a 0: no cambia
 * ningún saldo ni ninguna previsión a la vista): una sola línea «KENVUE» con la suma (300 + 200 = 500).
 */
export const FILAS_EQUIVALENTES = [
  { cuenta: 'PIO', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'JNTL CONSUMER (ORALDINE) S.L.', importe: 300 },
  { cuenta: 'PIO', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'JHONSON & JHONSON', importe: 200 },
];
/**
 * H7-REAL-8 (en meses reales que la retirada deja a 0: los saldos reales a la vista no cambian):
 *  - PAGO_HACE_8_MESES: «RS Gastos generales / Reparación cámara frigorífica» 6.000 € en PIO 21–31/03/2026: entra en la
 *    media de 12 meses de la 3.ª decena (500 €), no en la de 3;
 *  - FILAS_PREFIJO: par por prefijo en PIO («DERMOPHARMACIE I PERF…» → «DERMOFARMACIA PERFUM…», el nombre completo del
 *    Excel): una línea «DERMOFARMACIA PERFUMERIA SL» con 120 + 80; en RITA el prefijo del nombre que queda coincide con
 *    dos nombres distintos: ambiguo, no se fusiona (tres líneas).
 */
export const PAGO_HACE_8_MESES = { cuenta: 'PIO', decena_inicio: '2026-03-21', categoria: 'RS Gastos generales', concepto: 'Reparación cámara frigorífica', importe: 6000 };
export const FILAS_PREFIJO = [
  { cuenta: 'PIO', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'DERMOPHARMACIE I PERFUMERIA', importe: 120 },
  { cuenta: 'PIO', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'DERMOFARMACIA PERFUMERIA SL', importe: 80 },
  { cuenta: 'RITA', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'DERMOPHARMACIE I PERFUMERIA', importe: 60 },
  { cuenta: 'RITA', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'DERMOFARMACIA PERFUMERIA SL', importe: 40 },
  { cuenta: 'RITA', decena_inicio: '2026-03-11', categoria: 'RS Proveedores', concepto: 'DERMOFARMACIA PERFUMES BCN', importe: 30 },
];
/**
 * H7-REAL-7: aviso fuera del horizonte. Obra anotada en el Excel de PIO en 11–20/12/2027, más allá de los 12 meses
 * previstos (hasta 01–10/11/2027): el consolidado queda en negativo, pero no sale ningún aviso (como el indicador).
 */
export const FUERA_HORIZONTE = { cuenta: 'PIO', decena_inicio: '2027-12-11', categoria: 'RS Inversiones', concepto: 'Reforma local', importe: 400000 };
/**
 * H7-REAL-12 (decisiones de Pío, 03/12/2026), sin cambiar ningún saldo a la vista:
 *  - CONCEPTOS_SIEMPRE_VISIBLES: PIO «LIQUIDACIÓ COLEGI PIO» en «RE Cobro SOE» (nombre real del Excel, check:real del
 *    08/12/2026; existe: un solo cobro real en 11–20/10/2025, fuera
 *    de toda media y del año anterior: sin cifras en el horizonte) y RITA «RE Bizum (cobro)» con otro concepto («Cobros
 *    app mòbil», mismo mes): la categoría existe, el concepto «Bizum» no (hueco). Meses que la retirada deja a 0.
 *  - CONCEPTOS_DE_BAJA por categoría: PIO «RS Sueldo titular» solo anotado a futuro (21–31/12/2026 y 21–31/01/2027): de
 *    baja desde 01/12/2026, no cuenta (los saldos, como sin esas filas). RITA no tiene esa categoría: sin coincidencia.
 */
export const FILAS_H7_REAL_12 = [
  { cuenta: 'PIO', decena_inicio: '2025-10-11', categoria: 'RE Cobro SOE', concepto: 'LIQUIDACIÓ COLEGI PIO', importe: 150 },
  { cuenta: 'RITA', decena_inicio: '2025-10-11', categoria: 'RE Bizum (cobro)', concepto: 'Cobros app mòbil', importe: 80 },
  { cuenta: 'PIO', decena_inicio: '2026-12-21', categoria: 'RS Sueldo titular', concepto: 'Sueldo titular', importe: 3000 },
  { cuenta: 'PIO', decena_inicio: '2027-01-21', categoria: 'RS Sueldo titular', concepto: 'Sueldo titular', importe: 3000 },
];

/**
 * H7-VENC-2 (decisiones de Pío, 04/12 y 11/12/2026: «manda la factura, con aviso si no coincide»). Excel de PIO en
 * junio y julio de 2027 (PIO con saldo holgado: ningún aviso de saldo nuevo; en cada mes gana la media del mes, así que
 * el total del mes y el saldo a fin de mes no cambian):
 *  - COFARES 11–20/06/2027: Excel 4.500, factura 4.500,04 (diferencia 0,04 €: sin aviso);
 *  - ALLIANCE 1–10/06/2027: Excel 6.950, factura 7.000 (aviso de importe: 50,00 €);
 *  - ALLIANCE 11–20/07/2027: Excel 6.000; factura de 6.000 con vencimiento el 09/07/2027 (a 2 días del borde): aviso de
 *    fecha y ese Excel no suma;
 *  - COFARES 1–10/07/2027: Excel 4.500 y solo un abono de 300 (05/07/2027): no sustituye.
 *  - H7-VENC-3: FEDERACIÓ en la lista blanca (CITA_FEDERACIO). 21–31/08/2027: Excel 1.500 y una factura de Fedefarma
 *    de 60 €: manda la factura (cuenta 60), con aviso de importe (1.440,00 €); el saldo de PIO sube 1.440 desde esa
 *    decena (sigue holgado).
 *  - H7-VENC-3: FEDERACIÓ 21–31/09/2027: factura de mercancía de Fedefarma (1.200) y factura de servicio
 *    NO_REQUIERE_CONCILIACION (85,40, cuota cooperativa) con Excel 1.285,40: cuenta la suma de las dos, un solo cómputo
 *    (el Excel coincide: sin aviso; ni el Excel ni la media suman).
 */
export const FEDERACIO_MANDA = { decena: '2027-08-21', excel: 1500, factura: 60, vencimiento: '2027-08-25' };
export const FEDERACIO_SERVICIO = { decena: '2027-09-21', excel: 1285.4, mercancia: 1200, servicio: 85.4, vencimiento: '2027-09-25' };
export const FILAS_H7_VENC_2 = [
  { cuenta: 'PIO', decena_inicio: '2027-06-11', categoria: 'RS Pago mayorista', concepto: 'COFARES', importe: 4500 },
  { cuenta: 'PIO', decena_inicio: '2027-06-01', categoria: 'RS Pago mayorista', concepto: 'ALLIANCE', importe: 6950 },
  { cuenta: 'PIO', decena_inicio: '2027-07-11', categoria: 'RS Pago mayorista', concepto: 'ALLIANCE', importe: 6000 },
  { cuenta: 'PIO', decena_inicio: '2027-07-01', categoria: 'RS Pago mayorista', concepto: 'COFARES', importe: 4500 },
  { cuenta: 'PIO', decena_inicio: FEDERACIO_MANDA.decena, categoria: 'RS Pago mayorista', concepto: 'FEDERACIÓ', importe: FEDERACIO_MANDA.excel },
  { cuenta: 'PIO', decena_inicio: FEDERACIO_SERVICIO.decena, categoria: 'RS Pago mayorista', concepto: 'FEDERACIÓ', importe: FEDERACIO_SERVICIO.excel },
];
/**
 * H7-VENC-2: vencimientos ficticios solo de Cashflow (forma VencimientoCashflow; la pantalla H6 no cambia). Futuros: los
 * de FILAS_H7_VENC_2, una factura de HEFAME en revisión de Pío (11–20/07/2027, importe provisional, sin Excel: sin aviso)
 * y un importe negativo de HEFAME (25/06/2027: fuera, con aviso). Reales (pagados): ALLIANCE en las 4 últimas decenas
 * reales, igual que su Excel (6.000; en 1–10/11/2026, 5.695,26 + los dos de H6 de 152,37): contador en paralelo de 4
 * decenas seguidas sin avisos (umbral 3).
 */
/**
 * H7-VENC-3 (corrección 2): plazo de pago ficticio por proveedor (fecha de factura = vencimiento − plazo): la mediana sale
 * igual (ALLIANCE 30 días, COFARES 45, FEDEFARMA 60). Con hoy 16/11/2026: ALLIANCE (decena) y COFARES (quincena)
 * cerradas hasta 1–10/12/2026 y FEDEFARMA (mes) hasta 11–20/12/2026; todas las de 2027, PARCIALES. Los de la
 * pantalla H6 no traen fecha de factura (no entran en la base). HEFAME (fuera de la lista blanca): sin fecha.
 */
export const PLAZOS_FIXTURE = { ALLIANCE: 30, COFARES: 45, FEDEFARMA: 60 };
const menosDias = (f, n) => new Date(Date.parse(`${f}T00:00:00Z`) - n * 86400000).toISOString().slice(0, 10);
const vencimientoCf = (n, comercial, fecha, importe, extra = {}) => ({
  vencimiento_id: `c7f10000-0000-4000-8000-${String(n).padStart(12, '0')}`, factura_id: `c7f20000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  vencimiento_orden: 1, proveedor_cif: null, numero_factura: `CF-${String(n).padStart(3, '0')}`, proveedor_comercial: comercial, proveedor_nombre: comercial,
  fecha_vencimiento: fecha, importe, sentido: 'CARGO', estado_revision: 'NO_REQUERIDA', estado_pago: 'PENDIENTE', fecha_pago: null, cargo_negativo: false,
  fecha_factura: PLAZOS_FIXTURE[comercial] === undefined ? null : menosDias(fecha, PLAZOS_FIXTURE[comercial]), ...extra,
});
/**
 * H7-VENC-3 (corrección 2): decena PARCIAL de ALLIANCE (11–20/06/2027, sin Excel): una factura suelta de 458 € frente a
 * su media de la 2.ª decena (6.000): cuenta la media (marca «p»; falta por facturar aprox. 5.542). El total de junio no
 * cambia (regla 4: la diferencia del mes va a 21–30/06).
 */
export const ALLIANCE_PARCIAL = { decena: '2027-06-11', vencimiento: '2027-06-15', factura: 458, media: 6000 };
const pagado = (fecha) => ({ estado_pago: 'PAGADO_BANCO', fecha_pago: fecha });
export const VENCIMIENTOS_CASHFLOW = [
  vencimientoCf(1, 'ALLIANCE', '2027-06-05', 7000),
  vencimientoCf(2, 'COFARES', '2027-06-15', 4500.04),
  vencimientoCf(3, 'ALLIANCE', '2027-07-09', 6000),
  vencimientoCf(4, 'HEFAME', '2027-07-15', 3500, { estado_revision: 'PENDIENTE_REVISION_PIO' }),
  vencimientoCf(5, 'COFARES', '2027-07-05', 300, { sentido: 'ABONO' }),
  vencimientoCf(6, 'HEFAME', '2027-06-25', -200, { cargo_negativo: true }),
  vencimientoCf(7, 'ALLIANCE', '2026-10-05', 6000, pagado('2026-10-05')),
  vencimientoCf(8, 'ALLIANCE', '2026-10-15', 6000, pagado('2026-10-15')),
  vencimientoCf(9, 'ALLIANCE', '2026-10-25', 6000, pagado('2026-10-25')),
  vencimientoCf(10, 'ALLIANCE', '2026-11-05', 5695.26, pagado('2026-11-05')),
  vencimientoCf(11, 'FEDEFARMA', FEDERACIO_MANDA.vencimiento, FEDERACIO_MANDA.factura),
  // H7-VENC-3: mercancía y servicio (NO_REQUIERE_CONCILIACION) de Fedefarma en la misma decena de FEDERACIÓ.
  vencimientoCf(12, 'FEDEFARMA', FEDERACIO_SERVICIO.vencimiento, FEDERACIO_SERVICIO.mercancia, { estado_conciliacion_cf: 'PENDIENTE_CONCILIAR' }),
  vencimientoCf(13, 'FEDEFARMA', FEDERACIO_SERVICIO.vencimiento, FEDERACIO_SERVICIO.servicio, { estado_conciliacion_cf: 'NO_REQUIERE_CONCILIACION' }),
  vencimientoCf(14, 'ALLIANCE', ALLIANCE_PARCIAL.vencimiento, ALLIANCE_PARCIAL.factura),
];

/**
 * H7-LAB-1b (revisión del 17/12/2026): variante aparte (cashflow/h7_lab1b.json), sin tocar el juego base. Con la tabla de
 * prueba CIF_FILA_FIXTURES (ALLIANCE y HEFAME), tres vencimientos futuros que no suman, uno por destino:
 *  - sin fila: CIF ficticio B11111113 sin fila en la asignación (212,40 €, 15/12/2026);
 *  - abono pendiente de aplicar: abono de HEFAME (F30004444, fila GANA_MAYOR) de 35,40 € (15/12/2026);
 *  - ambiguo: «LOGISTA PHARMA» sin CIF, con dos filas en el Excel de PIO (88,15 €, 15/12/2026). La segunda fila
 *    («RS Pago mayorista / LOGISTA», 800 € en 11–20/10/2025) es real y anterior a la ventana de 12 meses: sin media ni año
 *    anterior en el horizonte.
 * Los tres no cambian ninguna cifra: la previsión de la variante con y sin ellos es la misma (check_fixtures).
 * Añadido del chat de facturas (17/12/2026), normalización del CIF: un cuarto vencimiento de HEFAME con el CIF escrito
 * «ES F-30004444» (prefijo de país, espacio y guion) de 5.000 € (15/12/2026): cae en la fila de F30004444 (GANA_MAYOR,
 * decena) y SUMA: 5.000 frente a la media de 3.500 de la decena 11–20/12/2026 → cuenta la factura.
 */
const vencimientoLab1b = (n, extra) => ({ ...vencimientoCf(n, null, '2026-12-15', 0), fecha_factura: null, ...extra });
export const H7_LAB1B = {
  importes: [{ id: 'h7lab1b-1', importacion_id: 'c7000000-0000-4000-8000-000000000002', cuenta: 'PIO', farmacia: 'PIO', decena_inicio: '2025-10-11',
    decena_fin: '2025-10-20', categoria: 'RS Pago mayorista', concepto: 'LOGISTA', importe: 800 }],
  vencimientos: [
    vencimientoLab1b(101, { proveedor_cif: 'B11111113', proveedor_nombre: 'LABORATORIO FICTICIO SIN FILA', importe: 212.4 }),
    vencimientoLab1b(102, { proveedor_cif: 'F30004444', proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', importe: 35.4, sentido: 'ABONO',
      estado_pago: 'ABONO_PENDIENTE_COMPENSAR' }),
    vencimientoLab1b(103, { proveedor_comercial: 'LOGISTA PHARMA', proveedor_nombre: 'LOGISTA PHARMA', importe: 88.15 }),
    vencimientoLab1b(104, { proveedor_cif: 'ES F-30004444', proveedor_comercial: 'HEFAME', proveedor_nombre: 'HEFAME', importe: 5000 }),
  ],
};
export const RUTA_H7_LAB1B = join(import.meta.dirname, '..', 'cashflow', 'h7_lab1b.json');

const signo = (categoria) => (categoria.startsWith('RE ') ? 1 : -1);

/** Importación vigente de la semilla (todas las filas son suyas). */
export const IMPORTACION_VIGENTE = 'c7000000-0000-4000-8000-000000000002';
/** E7: diferencia banco − fórmulas en PIO 21–31/10/2026. */
export const DIFERENCIA_E7 = { cuenta: 'PIO', decena_inicio: '2026-10-21', importe: -35.2 };

export function generarCashflow() {
  const importes = [];
  const saldos = [];
  for (const cuenta of ['PIO', 'RITA']) {
    const mov = new Map();
    const delMes = new Map();
    const fila = (d, categoria, concepto, importe) => {
      importes.push({
        id: `m${String(importes.length + 1).padStart(5, '0')}`, importacion_id: IMPORTACION_VIGENTE, cuenta, farmacia: cuenta,
        decena_inicio: d, decena_fin: fin(d), categoria, concepto, importe,
      });
      mov.set(d, r2((mov.get(d) ?? 0) + signo(categoria) * importe));
      delMes.set(ym(d), r2((delMes.get(ym(d)) ?? 0) + signo(categoria) * importe));
    };
    for (const d of DECENAS) {
      const real = d <= ULTIMA_REAL;
      for (const [categoria, concepto, fReal, fFuturo] of CONCEPTOS[cuenta]) {
        const v = (real ? fReal : fFuturo)(d);
        if (v === null || v === undefined) continue;
        fila(d, categoria, concepto, r2(v));
      }
      for (const f of [...FILAS_NEGATIVAS, ...FILAS_EQUIVALENTES, FUERA_HORIZONTE, PAGO_HACE_8_MESES, ...FILAS_PREFIJO, ...FILAS_H7_REAL_12, ...FILAS_H7_VENC_2].filter((x) => x.cuenta === cuenta && x.decena_inicio === d)) fila(d, f.categoria, f.concepto, f.importe);
      // Retirada del titular (real, 3.ª decena). H7-REAL-8 (media de 12 meses): en todos los meses reales, el ciclo de
      // agosto–octubre de 2026 (suma lo mismo en 3 y en 12 meses, como los cobros); antes de H7-REAL-8, la que dejaba
      // el mes a 0 hasta julio de 2026.
      if (real && ord(d) === 3) {
        const fija = ym(d) >= DESDE_RETIRADA_FIJA;
        const v = fija ? RETIRADA[cuenta][ym(d)] : RETIRADA_CICLO[cuenta][Number(mm(d)) % 3];
        if (v > 0) fila(d, CATEGORIA_RETIRADA, CONCEPTO_RETIRADA, v);
        // Hasta julio de 2026 el resto del mes sale por un traspaso interno (neutro, sin media): el mes cierra con el
        // mismo saldo, como antes, sin que entre en la media de las «no relacionadas».
        const resto = r2(delMes.get(ym(d)) ?? 0);
        if (!fija && resto > 0) fila(d, 'RS Traspasos', TRASPASO_AJUSTE[cuenta], resto);
      }
    }
    // Saldo inicial para que el cierre de la última decena real sea PARTIDA.
    const realesNeto = DECENAS.filter((d) => d <= ULTIMA_REAL).reduce((a, d) => a + (mov.get(d) ?? 0), 0);
    let s = r2(PARTIDA[cuenta] - realesNeto);
    for (const d of DECENAS) {
      const inicial = s;
      s = r2(s + (mov.get(d) ?? 0));
      const real = d <= ULTIMA_REAL;
      // Fórmulas = saldo_inicial + ΣRE − ΣRS (cuadra); banco = fórmulas, salvo la diferencia E7.
      const e7 = cuenta === DIFERENCIA_E7.cuenta && d === DIFERENCIA_E7.decena_inicio ? DIFERENCIA_E7.importe : 0;
      saldos.push({
        id: `s${String(saldos.length + 1).padStart(4, '0')}`, importacion_id: IMPORTACION_VIGENTE, cuenta, farmacia: cuenta, decena_inicio: d,
        saldo_inicial: inicial, saldo_formulas: s, saldo_bancos: real ? r2(s + e7) : null,
      });
    }
  }
  return {
    hoy: HOY_CASHFLOW,
    importaciones: [
      { importacion_id: IMPORTACION_VIGENTE, archivo_nombre: 'Cashflow 2026.xlsx', origen: 'NOCHE', estado: 'OK', detalle_error: null,
        filas: importes.length + saldos.length, importado_at: '2026-11-10T07:45:00.000Z', vigente: true },
    ],
    cuentas: [
      { codigo: 'PIO', farmacia: 'PIO' },
      { codigo: 'RITA', farmacia: 'RITA' },
      { codigo: 'SL', farmacia: null },
    ],
    importes,
    saldos,
    // SL: sin filas en el Excel actual (la lectura REAL solo devolvería recuentos).
    otras_cuentas: [],
    // H7-VENC-2: solo FIXTURES (rutas.ts los añade a los de la pantalla H6).
    vencimientos_cashflow: VENCIMIENTOS_CASHFLOW,
  };
}

/** Una fila por línea (diff legible). */
export function serializarCashflow(c) {
  const lista = (xs) => (xs.length === 0 ? '[]' : `[\n${xs.map((x) => `    ${JSON.stringify(x)}`).join(',\n')}\n  ]`);
  return `{\n  "hoy": ${JSON.stringify(c.hoy)},\n  "importaciones": ${lista(c.importaciones)},\n  "cuentas": ${lista(c.cuentas)},\n`
    + `  "importes": ${lista(c.importes)},\n  "saldos": ${lista(c.saldos)},\n  "otras_cuentas": ${lista(c.otras_cuentas)},\n`
    + `  "vencimientos_cashflow": ${lista(c.vencimientos_cashflow)}\n}\n`;
}

if (import.meta.main) {
  mkdirSync(join(import.meta.dirname, '..', 'cashflow'), { recursive: true });
  writeFileSync(RUTA_CASHFLOW, serializarCashflow(generarCashflow()), 'utf8');
  console.log('escrito cashflow/cashflow.json');
  writeFileSync(RUTA_H7_LAB1B, `${JSON.stringify(H7_LAB1B, null, 2)}\n`, 'utf8');
  console.log('escrito cashflow/h7_lab1b.json');
}
