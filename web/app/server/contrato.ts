/**
 * Contrato de datos de la web ControlFarmacias, fase 1 (H3b). Solo lectura.
 *
 * Una función y un DTO por bloque de pantalla:
 *   inicio, facturas, facturaDetalle, conciliacionBandeja, vencimientos,
 *   proveedores (+ mapa documentos proveedor×estado), configuracion.
 *   (H7: el cashflow por semanas de H3a se retira; la pantalla Cashflow lee su propio contrato, server/cashflow/.)
 * Alertas (en inicio y en la bandeja de conciliación): albarán facturado no en Farmatic,
 * posible duplicado en Farmatic y correcciones aprobadas de albaranes.
 *
 * Reglas (web/CLAUDE.md):
 *   - Solo objetos de la lista cerrada de pruebas/auditoria_2bn/DISENO.md (rol cf_lectura).
 *     Nunca v_dashboard_diario (convierte null en 0). Ninguna función de BD.
 *   - Solo PIO: todas las consultas filtran farmacia = $1 = 'PIO' y exigen que PIO esté en
 *     cf_configuracion.farmacias_habilitadas (si no, no devuelven filas: falla cerrado).
 *   - Importe ausente = null, nunca 0. Las sumas solo suman importes conocidos y cuentan aparte
 *     los desconocidos. Diferencias y tolerancia: las del motor (conciliaciones, R11); no se
 *     recalcula ningún umbral.
 *   - Tres estados separados: normalización / conciliación / revisión Pío.
 *   - Estado de pago: sin datos bancarios (fase 1).
 *   - Datos extraídos: facturas.datos_extraidos; nunca normalizacion_ejecuciones.resultado_json.
 *
 * Este módulo no conecta a nada: define consultas y construye DTO a partir de filas. El
 * adaptador REAL ejecuta las consultas; el generador de fixtures pasa filas ficticias por los
 * mismos constructores.
 *
 * Solo sintaxis TypeScript borrable (Node la ejecuta sin compilar).
 */
import { normalizarCifComparable } from './cashflow/cif_fila.ts';
import { canonicalizarProveedor, nombreComercial, nombreComercialFarmatic, nombreComercialGrupo, razonSocialSecundaria } from './proveedor_comercial.ts';

export const FARMACIA = 'PIO';

// ---------------------------------------------------------------------------
// Tipos comunes
// ---------------------------------------------------------------------------

/** Importe en euros. null = desconocido (nunca 0). */
export type Importe = number | null;
export type Color = 'verde' | 'azul' | 'naranja' | 'rojo' | 'gris';
export type Fila = Record<string, unknown>;

export interface EstadoPago {
  estado: 'SIN_DATOS_BANCARIOS';
  texto: 'sin datos bancarios';
  color: 'gris';
}
export const PAGO_SIN_DATOS: EstadoPago = { estado: 'SIN_DATOS_BANCARIOS', texto: 'sin datos bancarios', color: 'gris' };

interface Cabecera {
  farmacia: string;
  generado_at: string;
}

/** Conciliación vigente (es_actual) tal como la dejó el motor. */
export interface ConciliacionVigente {
  conciliacion_id: string;
  intento: number | null;
  disparador: string | null;
  estado: string | null;
  resultado: string | null;
  importe_factura: Importe;
  importe_explicado: Importe;
  diferencia: Importe;
  tolerancia: Importe;
  /** provenance.tolerancia_regla (R11) literal del motor. */
  tolerancia_regla: unknown;
  finalizado_at: string | null;
}

export interface FacturaResumen {
  factura_id: string;
  documento_id: string;
  archivo_nombre: string | null;
  pagina_inicio: number | null;
  pagina_fin: number | null;
  /** Columna facturas.tipo_documento (solo informativa: la persistencia la rellena por defecto). */
  tipo_documento: string | null;
  /** H4c-2: datos_extraidos #>> '{tipo_documento,valor}' literal; única fuente del sentido. */
  tipo_documento_documental: string | null;
  sentido: SentidoVencimiento;
  /** H7-REAL-13: excepción de presentación (EXCEPCIONES_PRESENTACION); null o ausente = ninguna. */
  excepcion_presentacion?: ExcepcionAplicada | null;
  categoria: string | null;
  numero_factura: string | null;
  fecha_factura: string | null;
  moneda: string | null;
  proveedor_id: string | null;
  proveedor_codigo: string | null;
  proveedor: string | null;
  proveedor_literal: string | null;
  /** facturas.proveedor_cif literal (vacía en producción; agrupación de proveedores: ver cifFactura). */
  proveedor_cif: string | null;
  /** H4c: facturas.datos_extraidos #>> '{proveedor,nif,valor}' literal (donde el motor guarda el CIF). */
  proveedor_nif_documental: string | null;
  /** facturas.id_proveedor_albaranes literal (respaldo R9 del grupo de proveedor si no hay CIF). */
  id_proveedor_albaranes: string | null;
  base_imponible_total: Importe;
  iva_total: Importe;
  recargo_equivalencia_total: Importe;
  importe_total: Importe;
  cuadre_fiscal_correcto: boolean | null;
  diferencia_cuadre: Importe;
  estado_normalizacion: string;
  estado_conciliacion_cf: string;
  estado_revision: string;
  /** Literal de BD; la UI muestra siempre `pago` (sin datos bancarios). */
  estado_pago_bd: string | null;
  requiere_conciliacion_albaranes: boolean | null;
  conciliacion_intentos: number | null;
  conciliacion_intentos_fallo: number | null;
  conciliacion_ultima_clase_fallo: string | null;
  conciliacion_proximo_at: string | null;
  conciliacion: ConciliacionVigente | null;
  uso_luna: boolean | null;
  coste_luna: Importe;
  incidencias_abiertas: number;
  incidencias_bloqueantes: number;
  updated_at: string | null;
}

export interface DocumentoPdf {
  documento_id: string;
  archivo_nombre: string | null;
  archivo_hash: string | null;
  fecha_importacion: string | null;
  estado_lectura: string;
  estado_persistencia: string | null;
  intentos_fallo_normalizacion: number | null;
  ultima_clase_fallo: string | null;
  ultimo_error_codigo: string | null;
  proximo_reintento_at: string | null;
  numero_paginas: number | null;
  cantidad_documentos_detectados: number | null;
  facturas: number;
  incidencias_documento_abiertas: number;
  /**
   * Proveedor del catálogo por sus facturas o, si no tiene, por su última ejecución de normalización
   * (normalizacion_ejecuciones.proveedor_id: único campo del esquema que identifica al proveedor de un PDF sin
   * factura; nunca el nombre de archivo, R13).
   */
  proveedor_id: string | null;
  proveedor: string | null;
  /** CIF de la primera factura del PDF que lo tenga (columna o datos_extraidos, como cifFactura). */
  proveedor_cif: string | null;
  /** id_proveedor_albaranes de la primera factura del PDF que lo tenga (respaldo R9). */
  id_proveedor_albaranes: string | null;
  proveedor_literal: string | null;
}

export interface LineaConciliacion {
  factura_id: string;
  conciliacion_id: string;
  intento: number | null;
  detalle_id: string;
  orden: number | null;
  tipo_relacion: string;
  estado_linea: string;
  estado_matching: string | null;
  coincidencia_numero: string | null;
  clase_numero: string | null;
  coincidencia_numero_literal: boolean | null;
  factura_albaran_extraido_id: string | null;
  factura_movimiento_id: string | null;
  numero_albaran_documental: string | null;
  fecha_albaran_documental: string | null;
  sentido_documental: string | null;
  importe_documental: Importe;
  albaran_farmacia: string | null;
  albaran_id_contador: number | null;
  numero_albaran_farmatic: string | null;
  fecha_albaran_farmatic: string | null;
  farmatic_id_proveedor: string | null;
  importe_puc: Importe;
  importe_pvp: Importe;
  importe_farmatic: Importe;
  importe_aplicado: Importe;
  diferencia: Importe;
  /** H5: provenance.papel_r17 (NUMERO | INTERNO) en los detalles UNO_A_VARIOS de R17. */
  papel_r17: string | null;
  /** H5: provenance.regla literal (p. ej. R17; H8: R20). */
  regla: string | null;
  /** H8: provenance.papel_r20 (NUMERO | LETRA_FINAL) en los dos detalles UNO_A_VARIOS de R20 (migración 36). */
  papel_r20: string | null;
  /** H5: albaranes.proveedor literal (para reconocer la plataforma ECO360, R19). */
  farmatic_proveedor: string | null;
  /** H5: facturas_movimientos.descripcion_literal y categoria (cargos y abonos sin albarán). */
  concepto_movimiento: string | null;
  categoria_movimiento: string | null;
  /**
   * H5-2: importes del albarán en el PDF (facturas_albaranes_extraidos). importe_total es lo que compara el motor
   * (repositorios.py:405,453) contra el PUC/PVP de Farmatic: total con IVA y RE, salvo Hefame, donde es la base neta
   * (hefame.py:155-161). importe_base: base sin IVA (multifactura.py:241). Ver baseAlbaran en server/detalle.ts.
   */
  albaran_importe_total: Importe;
  albaran_importe_base: Importe;
  /** H5-2: provenance.magnitud_usada de un movimiento (IMPORTE = con IVA; BASE = sin IVA), conciliacion.py:722. */
  magnitud_usada: string | null;
}

export interface Incidencia {
  incidencia_id: string;
  documento_id: string | null;
  factura_id: string | null;
  numero_factura: string | null;
  archivo_nombre: string | null;
  codigo: string;
  categoria: string | null;
  severidad: string | null;
  bloqueante: boolean;
  estado: string;
  mensaje_usuario: string | null;
  detalle_tecnico: unknown;
  created_at: string | null;
  resuelta_at: string | null;
  resuelta_por: string | null;
}

export interface EventoHistorial {
  evento_id: number;
  documento_id: string | null;
  factura_id: string | null;
  evento: string;
  origen: string | null;
  actor: string | null;
  estado_anterior: unknown;
  estado_nuevo: unknown;
  detalle: unknown;
  created_at: string | null;
}

/**
 * H4c-2 (regla decidida por Pío): sentido de una factura y de sus vencimientos, solo desde
 * datos_extraidos.tipo_documento.valor (nunca la columna facturas.tipo_documento, que la persistencia rellena con
 * FACTURA por defecto u OTRO, migración 28):
 *   FACTURA o FACTURA_DUPLICADO → CARGO; ABONO → ABONO;
 *   FACTURA_RECTIFICATIVA y variantes, vacío, null, OTRO o cualquier otro valor → NO_DOCUMENTADO.
 * NO_DOCUMENTADO nunca se suma como cargo ni como abono: se cuenta aparte.
 */
export type SentidoVencimiento = 'CARGO' | 'ABONO' | 'NO_DOCUMENTADO';

export interface Vencimiento {
  vencimiento_id: string;
  factura_id: string;
  numero_factura: string | null;
  tipo_documento: string | null;
  /** datos_extraidos #>> '{tipo_documento,valor}' literal. */
  tipo_documento_documental: string | null;
  sentido: SentidoVencimiento;
  /** H7-REAL-13: excepción de presentación (EXCEPCIONES_PRESENTACION); null o ausente = ninguna. */
  excepcion_presentacion?: ExcepcionAplicada | null;
  proveedor: string | null;
  orden: number | null;
  fecha_vencimiento: string | null;
  /** null = importe pendiente (R14: incidencia IMPORTE_VENCIMIENTO_NO_DOCUMENTADO; lo corrige el circuito). */
  importe: Importe;
  importe_conocido: boolean;
  literal: string | null;
  /** Total de la factura: solo referencia; nunca es el importe del vencimiento. */
  importe_factura: Importe;
  vencimientos_factura: number;
  estado_normalizacion: string;
  estado_conciliacion_cf: string;
  estado_revision: string;
  pago: EstadoPago;
  /** H7-S4: no pasa por el banco (esFueraDelBanco). Ausente = false (DTO anteriores). */
  fuera_del_banco?: boolean;
  /**
   * M56B (abonos de Dermofarm, migraciones 56B y 57): fila APLICACION_ABONO de cf_vencimientos_con_abonos (el abono
   * que resta del cargo del día). Ausente = fila VENCIMIENTO de siempre (los DTO anteriores no cambian).
   */
  origen?: 'APLICACION_ABONO';
  /** M56B: solo en las filas APLICACION_ABONO. */
  abono_aplicado?: AbonoAplicado;
  /** M56B: solo en los cargos con algún abono aplicado (mismo día y factura en facturas_destino). */
  cargo_con_abonos?: CargoConAbonos;
  /**
   * M56B (decisión de Pío, 28/12/2026): cargo del día con un abono NETO_NEGATIVO: el cargo y todos sus abonos quedan
   * fuera del saldo de Cashflow y de los totales de Vencimientos hasta revisarlo (aviso naranja). Ausente = false.
   */
  abono_neto_negativo?: boolean;
  /**
   * M55-web: estado del banco F2 del vencimiento (cf_banco_pagos_vencimiento, filas VENCIMIENTO). Ausente = sin banco F2
   * (no desplegado, DTO anteriores o fila APLICACION_ABONO, que hereda el de su cargo).
   */
  banco?: BancoVencimiento;
}

// ---------------------------------------------------------------------------
// M56B: abonos de Dermofarm (migraciones 56B y 57, en producción desde el 28/12/2026; contrato de VERDE)
// ---------------------------------------------------------------------------

/** Estados que restan (vista cf_vencimientos_con_abonos). FIJADA: sale desde la 55 (también en cf_abonos_aplicacion()). */
export const ESTADOS_ABONO_APLICADO = ['CALCULADA', 'NETO_NEGATIVO', 'FIJADA'] as const;
export type EstadoAbonoAplicado = (typeof ESTADOS_ABONO_APLICADO)[number];
/** Estados que no restan (vista cf_abonos_aplicacion_pendiente): nunca pagos ni restas. */
export const ESTADOS_ABONO_NO_RESTA = ['REVISION', 'SIN_FACTURA_PENDIENTE'] as const;
export type EstadoAbonoNoResta = (typeof ESTADOS_ABONO_NO_RESTA)[number];
export type EstadoAbono = EstadoAbonoAplicado | EstadoAbonoNoResta;
/** Orígenes de cf_vencimientos_con_abonos. Cualquier otro: falla cerrado. */
export const ORIGENES_VENCIMIENTO_ABONOS = ['VENCIMIENTO', 'APLICACION_ABONO'] as const;
/** Una factura del cargo (facturas_destino: [{factura_id, numero}], ordenado por número). */
export interface FacturaDestino { factura_id: string; numero: string | null }
/** Abono que resta de un cargo (fila APLICACION_ABONO). */
export interface AbonoAplicado {
  estado: EstadoAbonoAplicado;
  facturas_destino: FacturaDestino[];
  /** Fecha impresa del abono (cf_abonos_aplicacion()). */
  fecha_abono: string | null;
  /** neto_cargo de cf_abonos_aplicacion() tras este abono y los anteriores del día (no se recalcula en la web). */
  neto_cargo: Importe;
}
/** Cargo con abonos aplicados: neto del día del motor (el del último abono que resta, por fecha y número). */
export interface CargoConAbonos {
  estado: EstadoAbonoAplicado;
  /** neto_cargo de cf_abonos_aplicacion() del último abono aplicado al día (no se recalcula en la web). */
  neto_cargo: Importe;
  /** Abonos que restan de este cargo del día. */
  abonos: number;
  facturas_destino: FacturaDestino[];
}
/** Abono que no resta de ningún cargo (cf_abonos_aplicacion_pendiente). */
export interface AbonoNoResta {
  abono_factura_id: string;
  numero_abono: string | null;
  fecha_abono: string | null;
  /** Negativo. */
  importe_abono: Importe;
  /** REVISION: el cargo al que iría; SIN_FACTURA_PENDIENTE: null. */
  fecha_aplicacion: string | null;
  facturas_destino: FacturaDestino[];
  estado: EstadoAbonoNoResta;
}
/** Situación de un abono en un aviso (estado_anterior / estado_nuevo de cf_abonos_avisos). */
export interface SituacionAbono { estado: EstadoAbono; fecha_aplicacion: string | null; facturas_destino: FacturaDestino[] }
/** Aviso «abono reasignado» (cf_abonos_avisos). */
export interface AvisoAbono {
  historial_id: number;
  abono_factura_id: string;
  created_at: string | null;
  anterior: SituacionAbono;
  nuevo: SituacionAbono;
  /** Texto del aviso tal como lo da la vista. */
  mensaje: string;
  /**
   * Decisión de Pío (28/12/2026): visible hasta que vence el cargo afectado: la fecha más tardía de las dos situaciones
   * (null si ninguna tiene fecha: visible siempre).
   */
  visible_hasta: string | null;
}
/** Abonos de Dermofarm de la pantalla Vencimientos (los que restan van en las filas). */
export interface AbonosDermofarm {
  no_restan: AbonoNoResta[];
  avisos: AvisoAbono[];
}
/** true si el aviso se ve en la fecha `hoy` (hasta el día de vencimiento del cargo afectado, incluido). */
export function avisoAbonoVisible(a: Pick<AvisoAbono, 'visible_hasta'>, hoy: string): boolean {
  return a.visible_hasta === null || a.visible_hasta.slice(0, 10) >= hoy;
}
/**
 * M55-web (decisión de Pío, 30/12/2026): el paso de CALCULADA a FIJADA en el mismo cargo (misma fecha y facturas) no
 * sale como aviso; la base lo deja en cf_abonos_avisos (contrato de la 55, §6). La vuelta (anulación) sí sale.
 */
export function esSoloFijacion(a: Pick<AvisoAbono, 'anterior' | 'nuevo'>): boolean {
  const ids = (s: SituacionAbono) => s.facturas_destino.map((d) => d.factura_id).join(',');
  return a.anterior.estado === 'CALCULADA' && a.nuevo.estado === 'FIJADA'
    && a.anterior.fecha_aplicacion === a.nuevo.fecha_aplicacion && ids(a.anterior) === ids(a.nuevo);
}
/** Id de la fila APLICACION_ABONO (la vista no le da vencimiento_id): uno por abono. */
export const idFilaAbono = (abonoFacturaId: string) => `abono-${abonoFacturaId}`;

// ---------------------------------------------------------------------------
// M55-web: banco F2 (migración 55; contrato definitivo de VERDE docs/web/CONTRATO_BANCO_55.md, commit 284ad08, y
// decisiones de Pío del 29 y 30/12/2026; ventana el viernes 08/01/2027 a las 17:00). Solo las 5 vistas con cf_lectura
// (security_invoker); ninguna función nueva. Listas cerradas: un estado, motivo, paso o tipo desconocido falla cerrado.
// ---------------------------------------------------------------------------

/** Las 5 vistas del banco F2 para la web (contrato §1-§5). */
export const VISTAS_BANCO_F2 = ['cf_banco_pagos_vencimiento', 'cf_banco_recibos', 'cf_banco_movimientos_sin_casar',
  'cf_banco_ultimo_extracto', 'cf_banco_excepciones'] as const;
/** estado_banco de cf_banco_pagos_vencimiento (contrato §1). */
export const ESTADOS_BANCO = ['PAGADO_BANCO', 'PAGADO_BANCO_A_REVISAR', 'PENDIENTE', 'VENCIDO_SIN_CARGO', 'AMBIGUO',
  'REVISAR_TRANSFERENCIA', 'FUERA_DEL_BANCO', 'NETO_NEGATIVO', 'FUERA_DEL_EXTRACTO'] as const;
export type EstadoBancoF2 = (typeof ESTADOS_BANCO)[number];
/** motivo de cf_banco_pagos_vencimiento (contrato §1), con null. */
export const MOTIVOS_BANCO = ['ABONO_NO_DESCONTADO', 'FECHA_O_IMPORTE_CAMBIADO', 'VENCIMIENTO_YA_NO_EXISTE', 'VARIAS_SOLUCIONES',
  'POSIBLE_TRANSFERENCIA', 'S4_CAPITAL_SOCIAL', 'NETO_NEGATIVO_REVISAR'] as const;
export type MotivoBanco = (typeof MOTIVOS_BANCO)[number];
/** Pares estado_banco / motivo del contrato (§1, tabla de estados). Otro par: falla cerrado. */
export const MOTIVOS_DE_ESTADO_BANCO: Readonly<Record<EstadoBancoF2, readonly (MotivoBanco | null)[]>> = {
  PAGADO_BANCO: [null, 'ABONO_NO_DESCONTADO'],
  PAGADO_BANCO_A_REVISAR: ['FECHA_O_IMPORTE_CAMBIADO', 'VENCIMIENTO_YA_NO_EXISTE'],
  PENDIENTE: [null],
  VENCIDO_SIN_CARGO: [null],
  AMBIGUO: ['VARIAS_SOLUCIONES'],
  REVISAR_TRANSFERENCIA: ['POSIBLE_TRANSFERENCIA'],
  FUERA_DEL_BANCO: ['S4_CAPITAL_SOCIAL'],
  NETO_NEGATIVO: ['NETO_NEGATIVO_REVISAR'],
  FUERA_DEL_EXTRACTO: [null],
};
/** paso de una casación (cómo casó; contrato §1 y §2). */
export const PASOS_BANCO = ['1', '2', 'NETO', 'BRUTO_SIN_ABONO'] as const;
export type PasoBanco = (typeof PASOS_BANCO)[number];
/** tipo de una línea de cf_banco_recibos.lineas. */
export const TIPOS_LINEA_RECIBO = ['VENCIMIENTO', 'ABONO'] as const;
/** tipo de cf_banco_excepciones (contrato §5). */
export const TIPOS_EXCEPCION_BANCO = ['CARGO_SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA', 'INGRESO_CON_VENCIMIENTO_NEGATIVO', 'AMBIGUO',
  'VENCIDO_SIN_CARGO', 'REVISAR_TRANSFERENCIA', 'FUERA_DEL_BANCO', 'NETO_NEGATIVO', 'PAGADO_BANCO_A_REVISAR', 'ABONO_NO_DESCONTADO'] as const;
export type TipoExcepcionBanco = (typeof TIPOS_EXCEPCION_BANCO)[number];
/** estado de cf_banco_movimientos_sin_casar (contrato §3). */
export const ESTADOS_SIN_CASAR = ['SIN_CASAR', 'AMBIGUO'] as const;
export type EstadoSinCasar = (typeof ESTADOS_SIN_CASAR)[number];
/**
 * motivo de cf_banco_movimientos_sin_casar (contrato §3; 58e0fbd: INGRESO_CON_VENCIMIENTO_NEGATIVO). AMBIGUO solo con
 * VARIAS_SOLUCIONES; SIN_CASAR con los demás.
 */
export const MOTIVOS_SIN_CASAR = ['VARIAS_SOLUCIONES', 'SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA', 'INGRESO_CON_VENCIMIENTO_NEGATIVO',
  'PRESTAMO_ALLIANCE', 'POR_CUENTA_DE_RITA', 'ANTERIOR_AL_CORTE', 'PROVEEDOR_SIN_VENCIMIENTOS', 'INGRESO_DE_PROVEEDOR'] as const;
export type MotivoSinCasar = (typeof MOTIVOS_SIN_CASAR)[number];
/**
 * Los motivos sin casar que van a la bandeja (contrato §3, columna «bandeja»): salen en ella a través de
 * cf_banco_excepciones. Los demás no piden mirada: la web los lista aparte, en gris.
 */
export const MOTIVOS_SIN_CASAR_EN_BANDEJA: readonly MotivoSinCasar[] = ['VARIAS_SOLUCIONES', 'SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA',
  'INGRESO_CON_VENCIMIENTO_NEGATIVO'];
/** marca de cf_banco_movimientos_sin_casar (con null). */
export const MARCAS_SIN_CASAR = ['PRESTAMO_ALLIANCE', 'POR_CUENTA_DE_RITA'] as const;
/** Motivo esperado por tipo de excepción («el de la vista de origen»; contrato §5). Otro: falla cerrado. */
export const MOTIVOS_DE_EXCEPCION: Readonly<Record<TipoExcepcionBanco, readonly (string | null)[]>> = {
  CARGO_SIN_VENCIMIENTO: ['SIN_VENCIMIENTO'],
  IMPORTE_NO_CUADRA: ['IMPORTE_NO_CUADRA'],
  INGRESO_CON_VENCIMIENTO_NEGATIVO: ['INGRESO_CON_VENCIMIENTO_NEGATIVO'],
  AMBIGUO: ['VARIAS_SOLUCIONES'],
  VENCIDO_SIN_CARGO: [null],
  REVISAR_TRANSFERENCIA: ['POSIBLE_TRANSFERENCIA'],
  FUERA_DEL_BANCO: ['S4_CAPITAL_SOCIAL'],
  NETO_NEGATIVO: ['NETO_NEGATIVO_REVISAR'],
  PAGADO_BANCO_A_REVISAR: ['FECHA_O_IMPORTE_CAMBIADO', 'VENCIMIENTO_YA_NO_EXISTE'],
  ABONO_NO_DESCONTADO: ['ABONO_NO_DESCONTADO'],
};
/** Única cuenta que puede salir en las vistas del banco: la RLS oculta RITA a cf_lectura hasta que se habilite (D55-3). */
export const CUENTA_BANCO = 'PIO';
/** Contrato: vistas aún no creadas (42P01, antes del 04/01) o creadas y vacías (hasta la ventana). */
export const TEXTO_BANCO_NO_DESPLEGADO = 'sin datos del banco todavía';
/**
 * clase de un movimiento (el proveedor) y su CIF: la lista cerrada de 35 del contrato §3 (commit f07b7fd; el CHECK de
 * cf_banco_movimientos). null = clase sin CIF. Un código fuera de la lista, o un proveedor_cif que no sea el suyo:
 * falla cerrado. Nunca texto libre del banco.
 */
export const CLASES_BANCO: Readonly<Record<string, string | null>> = Object.freeze({
  ALLIANCE: 'A50004324', COFARES: 'A80904576', FEDEFARMA: 'F08173395', HEFAME: 'F30004444', INCOFAR: null,
  LOGISTA: 'A61674347', SUAVINEX: 'B03074093', DERMOFARM: 'A08283624', HYGIE31: 'B17733601', PIERRE_FABRE: 'A08008724',
  PEROXFARMA: 'A08477663', ESTEVE: 'A08037236', AREAFAR: 'B63412134', VILARDELL: 'A08652505', ALTER: 'A80932338',
  ARKOPHARMA: 'A78446325', SALVAT: 'A08095762', LOREAL: 'A28050359', ENDESA: 'A81948077', JNTL: null, HALEON: null,
  LACER: null, STADA: null, CINFA: null, URGO: null, NEOVITAL: null, REIG_JOFRE: null, NUTERGIA: null, CARBO_VITAL: null,
  ERN: null, URIACH: null, BOIRON: null, BAYER: null, FENIE: null, FARMACONSULTORES: null,
});

/** Resumen del recibo (cf_banco_recibos) de un vencimiento pagado: lo que cobró el banco y lo que paga. Sin sumar nada. */
export interface ReciboBanco {
  paso: PasoBanco;
  /** ABONO_NO_DESCONTADO con BRUTO_SIN_ABONO; si no, null. */
  motivo: 'ABONO_NO_DESCONTADO' | null;
  /** Neto cobrado (positivo) = total_vencimientos + total_abonos (lo comprueba la RPC). */
  importe_cargado: Importe;
  total_vencimientos: Importe;
  /** Negativo, o 0. */
  total_abonos: Importe;
  n_vencimientos: number;
  n_abonos: number;
}
/** Estado del banco de un vencimiento (fila de cf_banco_pagos_vencimiento por (factura_id, vencimiento_orden)). */
export interface BancoVencimiento {
  estado: EstadoBancoF2;
  motivo: MotivoBanco | null;
  /** Fecha e importe del vencimiento hoy según el banco (null solo con VENCIMIENTO_YA_NO_EXISTE). */
  fecha_vencimiento: string | null;
  importe: Importe;
  /** Solo en los dos PAGADO_*: fecha del cargo, neto del recibo (positivo; si paga varios, el total), fecha valor. */
  fecha_cargo: string | null;
  importe_cargado: Importe;
  movimiento_fecha_valor: string | null;
  paso: PasoBanco | null;
  /** Fecha e importe del vencimiento cuando casó (PAGADO_BANCO_A_REVISAR: hoy no son estos). */
  fecha_copiada: string | null;
  importe_copiado: Importe;
  /** AMBIGUO: cuántos cargos posibles (2 o más); si no, 0. */
  candidatos: number;
  /** REVISAR_TRANSFERENCIA: fecha del movimiento posible; si no, null. */
  fecha_movimiento: string | null;
  /** Los dos PAGADO_*: su recibo. */
  recibo: ReciboBanco | null;
}
/** Fila de cf_banco_excepciones (sin texto del banco). */
export interface ExcepcionBanco {
  tipo: TipoExcepcionBanco;
  fecha: string | null;
  importe: Importe;
  /** La factura del vencimiento o, en ABONO_NO_DESCONTADO, el abono; null en los de movimiento. */
  factura_id: string | null;
  vencimiento_orden: number | null;
  /** En los de movimiento: el proveedor (clase). */
  clase: string | null;
  motivo: string | null;
  /** Solo en IMPORTE_NO_CUADRA. */
  diferencia: Importe;
  /** Nº de factura (de la lista de Vencimientos); null si no hay o no está. */
  numero_factura: string | null;
}
/** Fila de cf_banco_movimientos_sin_casar. */
export interface MovimientoSinCasar {
  estado: EstadoSinCasar;
  motivo: MotivoSinCasar;
  fecha: string | null;
  fecha_valor: string | null;
  /** Negativo si es cargo, positivo si es ingreso. */
  importe: Importe;
  clase: string | null;
  marca: (typeof MARCAS_SIN_CASAR)[number] | null;
  /** Solo con IMPORTE_NO_CUADRA. */
  diferencia: Importe;
  /** AMBIGUO: cuántos grupos posibles; si no, 0. */
  candidatos: number;
}
/** Extracto más reciente de PIO (cf_banco_ultimo_extracto). */
export interface ExtractoBanco { desde: string; hasta: string }
/** Banco F2 de la pantalla Vencimientos. Ausente = DTO anteriores. */
export type BancoF2 =
  | { desplegado: false }
  | {
    desplegado: true;
    /** Extracto de PIO; null si aún no hay ninguno (vistas vacías: «sin datos del banco todavía»). */
    extracto: ExtractoBanco | null;
    excepciones: ExcepcionBanco[];
    sin_casar: MovimientoSinCasar[];
  };

export type TipoAlerta = 'ALBARAN_FACTURADO_NO_EN_FARMATIC' | 'POSIBLE_DUPLICADO_FARMATIC' | 'CORRECCION_APROBADA';

/**
 * VALIDADA: regla validada por Pío; se muestra en Inicio y en la bandeja.
 * PENDIENTE_VALIDAR: reservado para reglas futuras aún no validadas (solo bandeja). Hoy ninguna alerta lo usa:
 * el posible duplicado en Farmatic quedó validado por Pío (regla B, H3d).
 */
export type ValidacionAlerta = 'VALIDADA' | 'PENDIENTE_VALIDAR';

export interface Alerta {
  tipo: TipoAlerta;
  validacion: ValidacionAlerta;
  color: Color;
  titulo: string;
  id_contadores: number[];
  numero_albaran: string | null;
  proveedor: string | null;
  factura_id: string | null;
  numero_factura: string | null;
  fecha: string | null;
  /** Datos literales de la fila (sin recalcular nada). */
  detalle: Record<string, unknown>;
}

/** Vencimiento de Inicio: marca "posible duplicado" si la factura tiene esa incidencia o alerta (H4d). */
export interface VencimientoInicio extends Vencimiento, NombreProveedor {
  posible_duplicado: boolean;
}

/** H5-8: nombre comercial (principal; null = sin equivalencia) y razón social del PDF (secundaria). */
export interface NombreProveedor {
  proveedor_comercial: string | null;
  proveedor_razon_social: string | null;
}

/**
 * H8: días sin factura a partir de los cuales un albarán de un proveedor con lector es alerta. Único punto de
 * configuración (lo usan la pestaña «Sin factura» y el diagnóstico de check:real).
 */
export const DIAS_ALERTA_SIN_FACTURA = 30;
/**
 * H8-3: máximo de albaranes en alerta que se traen con detalle por proveedor (los más antiguos). Los recuentos e importes
 * nunca dependen de este límite: se agregan en SQL sobre todos los albaranes.
 */
export const LIMITE_DETALLE_ALERTA = 100;

/**
 * H8-3: grupos de «Sin factura», exhaustivos y excluyentes (un solo `case` en SQL, con `else`): cada albarán no reservado
 * cae en exactamente uno y la suma de todos es el total.
 *  - AUTO_*: proveedor con facturas leídas y conciliación automática: ALERTA (más de DIAS_ALERTA_SIN_FACTURA días),
 *    RECIENTE (en plazo), ANTERIOR (anterior a lo que cubren sus facturas leídas, o sin fecha) y SIN_DESDE (con
 *    conciliación automática pero sin fecha de inicio de lectura: la alerta no se puede evaluar; revisión, no alerta);
 *  - LEIDO / LEIDO_ANTERIOR: facturas leídas sin conciliación automática (desde lo que cubren / anteriores o sin fecha);
 *  - SIN_LECTOR (proveedor identificado sin facturas leídas) y SIN_PROVEEDOR (sin proveedor comparable);
 *  - AUSENTE: último evento de presencia en Farmatic AUSENTE (excluidos, solo recuento);
 *  - DEVOLUCION_BLOQUE (H8-6): devoluciones Alliance que se abonan en bloque (PROVEEDORES_ABONO_EN_BLOQUE): gris,
 *    nunca alerta, fuera de la cobertura.
 */
export const GRUPOS_SIN_FACTURA = ['AUTO_ALERTA', 'AUTO_RECIENTE', 'AUTO_ANTERIOR', 'AUTO_SIN_DESDE', 'LEIDO', 'LEIDO_ANTERIOR',
  'SIN_LECTOR', 'SIN_PROVEEDOR', 'TRASPASO', 'DEVOLUCION_BLOQUE', 'AUSENTE'] as const;
export type GrupoSinFactura = (typeof GRUPOS_SIN_FACTURA)[number];
/**
 * H8-5: grupos con detalle por albarán (desplegable de cada proveedor) y su clase de fila en la consulta. Los demás
 * (recientes, anteriores, ausentes) solo se cuentan.
 */
export const CLASE_DETALLE_SIN_FACTURA = {
  AUTO_ALERTA: 'DETALLE_ALERTA', AUTO_SIN_DESDE: 'DETALLE_SIN_DESDE', LEIDO: 'DETALLE_LEIDO', SIN_LECTOR: 'DETALLE_SIN_LECTOR',
  SIN_PROVEEDOR: 'DETALLE_SIN_PROVEEDOR', TRASPASO: 'DETALLE_TRASPASO', DEVOLUCION_BLOQUE: 'DETALLE_DEVOLUCION_BLOQUE',
} as const satisfies Partial<Record<GrupoSinFactura, string>>;
type GrupoConDetalle = keyof typeof CLASE_DETALLE_SIN_FACTURA;
const GRUPO_DE_CLASE_DETALLE = new Map(Object.entries(CLASE_DETALLE_SIN_FACTURA).map(([g, c]) => [c as string, g as GrupoConDetalle]));
/** H8-3: columna del diagnóstico sin_factura de cada grupo (check:real). */
export const COLUMNA_DIAGNOSTICO_GRUPO: Record<GrupoSinFactura, string> = {
  AUTO_ALERTA: 'con_conciliacion_alerta', AUTO_RECIENTE: 'con_conciliacion_recientes', AUTO_ANTERIOR: 'con_conciliacion_anteriores',
  AUTO_SIN_DESDE: 'con_conciliacion_sin_desde', LEIDO: 'leido_sin_conciliacion', LEIDO_ANTERIOR: 'leido_sin_conciliacion_anteriores',
  SIN_LECTOR: 'sin_lector', SIN_PROVEEDOR: 'sin_proveedor', TRASPASO: 'traspasos_entre_farmacias',
  DEVOLUCION_BLOQUE: 'devoluciones_abono_bloque', AUSENTE: 'excluidos_ausentes',
};

/**
 * H8-6: devoluciones Alliance como «abono en bloque». Decisión de Pío / criterio del circuito, 26/11/2026: Alliance no
 * abona devolución a devolución, sino en bloque («ABONOS AGRUPADOS» en los movimientos de la factura), y la conciliación
 * aún no enlaza esos movimientos con los albaranes de Farmatic. No son dinero pendiente ni alerta: grupo gris aparte.
 * ÚNICO punto de configuración. Un albarán entra si cumple TODO:
 *  a) farmacia FARMACIA_ABONO_EN_BLOQUE (PIO); b) fecha >= DESDE_ABONO_EN_BLOQUE;
 *  c) id de proveedor ltrim(btrim(id_proveedor), '0') y literal exacto de albaranes.proveedor de la MISMA fila de esta
 *     tabla (si el id o el literal es de la tabla pero no casan: no se clasifica y cuenta como discrepancia; falla cerrado);
 *  d) importe_puc < 0 (los 0,00 y los null no cuentan); e) sin ninguna reserva en conciliacion_albaranes_reservados;
 *  f) el número del albarán no interviene; g) SAFA «reciente»: fecha posterior a la última factura Alliance de PIO
 *     (max(fecha_factura) con proveedor_literal ILIKE '%ALLIANCE%').
 */
export const FARMACIA_ABONO_EN_BLOQUE = 'PIO';
export const DESDE_ABONO_EN_BLOQUE = '2026-05-20';
export const PROVEEDORES_ABONO_EN_BLOQUE = [
  { id: '2', literal: '1.- SAFA', tipo: 'SAFA' },
  { id: '154', literal: '6- PLATAF. ECO360 AH', tipo: 'ECO360' },
  { id: '143', literal: 'SAFA CADUCITATS I DEVOLUCIONS', tipo: 'SAFA_CADUCITATS' },
] as const;
/** H8-6: tipos (subtotales) del grupo, en el orden de la pantalla y de check:real. SAFA_RECIENTE sale de SAFA (regla g). */
export const TIPOS_ABONO_EN_BLOQUE = ['SAFA', 'SAFA_RECIENTE', 'ECO360', 'SAFA_CADUCITATS'] as const;
export type TipoAbonoEnBloque = (typeof TIPOS_ABONO_EN_BLOQUE)[number];
/** H8-6: columna de check:real de cada tipo (DIAGNOSTICO sin_factura). */
export const COLUMNA_DIAGNOSTICO_ABONO_EN_BLOQUE: Record<TipoAbonoEnBloque, string> = {
  SAFA: 'devoluciones_bloque_safa', SAFA_RECIENTE: 'devoluciones_bloque_safa_recientes', ECO360: 'devoluciones_bloque_eco360',
  SAFA_CADUCITATS: 'devoluciones_bloque_safa_caducitats',
};
/** H8-6: notas de cada tipo (decisiones de Pío, 26/11/2026). */
export const NOTA_ABONO_EN_BLOQUE: Record<TipoAbonoEnBloque, string> = {
  SAFA: 'Cubiertas en total por ABONOS AGRUPADOS (+123,36 € a favor).',
  SAFA_RECIENTE: 'Posteriores a la última factura Alliance; pendientes de factura.',
  ECO360: 'Pendiente del extracto de abonos de Alliance.',
  SAFA_CADUCITATS: 'Compensadas con producto.',
};
for (const p of PROVEEDORES_ABONO_EN_BLOQUE) {
  if (!/^[1-9][0-9]*$/.test(p.id) || !/^[A-Z0-9 .-]+$/.test(p.literal)) throw new Error('ABONO_EN_BLOQUE_CONFIGURACION_NO_VALIDA');
}
if (!/^\d{4}-\d{2}-\d{2}$/.test(DESDE_ABONO_EN_BLOQUE) || !/^[A-Z]+$/.test(FARMACIA_ABONO_EN_BLOQUE)) throw new Error('ABONO_EN_BLOQUE_CONFIGURACION_NO_VALIDA');

/** H8-6: albarán de Farmatic tal como lo ve la regla (mismos campos que el SQL). */
export interface AlbaranAbonoEnBloque {
  farmacia: string; fecha: string | null; id_proveedor: string | null; proveedor: string | null; importe_puc: number | null;
  /** Alguna fila en conciliacion_albaranes_reservados para (farmacia, id_contador). */
  reservado: boolean;
}
/**
 * H8-6: réplica en TS de la regla del SQL (SQL_TIPO_ABONO_EN_BLOQUE / SQL_DISCREPANCIA_ABONO_EN_BLOQUE): tipo del grupo o
 * null y si es una discrepancia id/literal (no clasificada). `ultimaAlliance`: fecha de la última factura Alliance de PIO
 * (null: ninguna SAFA es «reciente»).
 */
export function clasificarAbonoEnBloque(a: AlbaranAbonoEnBloque, ultimaAlliance: string | null): { tipo: TipoAbonoEnBloque | null; discrepancia: boolean } {
  const fecha = a.fecha?.slice(0, 10) ?? null;
  const base = a.farmacia === FARMACIA_ABONO_EN_BLOQUE && fecha !== null && fecha >= DESDE_ABONO_EN_BLOQUE
    && a.importe_puc !== null && a.importe_puc < 0 && !a.reservado;
  if (!base) return { tipo: null, discrepancia: false };
  // Igual que coalesce(ltrim(btrim(id_proveedor), '0'), '') y coalesce(proveedor, '') del SQL.
  const id = (a.id_proveedor ?? '').replace(/^ +| +$/g, '').replace(/^0+/, '');
  const literal = a.proveedor ?? '';
  const fila = PROVEEDORES_ABONO_EN_BLOQUE.find((p) => p.id === id && p.literal === literal);
  if (fila === undefined) {
    const tocaTabla = PROVEEDORES_ABONO_EN_BLOQUE.some((p) => p.id === id || p.literal === literal);
    return { tipo: null, discrepancia: tocaTabla };
  }
  if (fila.tipo === 'SAFA' && ultimaAlliance !== null && fecha > ultimaAlliance.slice(0, 10)) return { tipo: 'SAFA_RECIENTE', discrepancia: false };
  return { tipo: fila.tipo, discrepancia: false };
}
const sqlTexto = (v: string) => `'${v.replace(/'/g, "''")}'`;
/** H8-6: condiciones a), b), d) y e) en SQL (alias del albarán de public.albaranes). */
function SQL_BASE_ABONO_EN_BLOQUE(a: string): string {
  return `(${a}.farmacia = ${sqlTexto(FARMACIA_ABONO_EN_BLOQUE)} and ${a}.fecha::date >= date ${sqlTexto(DESDE_ABONO_EN_BLOQUE)}
                and ${a}.importe_puc < 0
                and not exists (select 1 from public.conciliacion_albaranes_reservados rb
                                 where rb.albaran_farmacia = ${a}.farmacia and rb.albaran_id_contador = ${a}.id_contador))`;
}
/** H8-6: tipo del grupo en SQL (null si no entra). `ultima`: subconsulta con la última factura Alliance. */
const SQL_ID_ABONO_EN_BLOQUE = (a: string) => `coalesce(ltrim(btrim(${a}.id_proveedor), '0'), '')`;
const SQL_LITERAL_ABONO_EN_BLOQUE = (a: string) => `coalesce(${a}.proveedor, '')`;
function SQL_TIPO_ABONO_EN_BLOQUE(a: string, ultima: string): string {
  const id = SQL_ID_ABONO_EN_BLOQUE(a);
  const lit = SQL_LITERAL_ABONO_EN_BLOQUE(a);
  return `case when ${SQL_BASE_ABONO_EN_BLOQUE(a)} then case
${PROVEEDORES_ABONO_EN_BLOQUE.map((p) => `                  when ${id} = ${sqlTexto(p.id)} and ${lit} = ${sqlTexto(p.literal)} then ${p.tipo === 'SAFA'
    ? `(case when ${a}.fecha::date > (${ultima}) then 'SAFA_RECIENTE' else 'SAFA' end)` : sqlTexto(p.tipo)}`).join('\n')}
                end end`;
}
/** H8-6: discrepancia en SQL: cumple a), b), d), e), el id o el literal es de la tabla, pero no forman una fila. */
function SQL_DISCREPANCIA_ABONO_EN_BLOQUE(a: string): string {
  const id = SQL_ID_ABONO_EN_BLOQUE(a);
  const lit = SQL_LITERAL_ABONO_EN_BLOQUE(a);
  return `(${SQL_BASE_ABONO_EN_BLOQUE(a)}
                and (${id} in (${PROVEEDORES_ABONO_EN_BLOQUE.map((p) => sqlTexto(p.id)).join(', ')})
                     or ${lit} in (${PROVEEDORES_ABONO_EN_BLOQUE.map((p) => sqlTexto(p.literal)).join(', ')}))
                and not (${PROVEEDORES_ABONO_EN_BLOQUE.map((p) => `(${id} = ${sqlTexto(p.id)} and ${lit} = ${sqlTexto(p.literal)})`).join(' or ')}))`;
}

/**
 * H8-4: clave de un literal de proveedor de Farmatic: mayúsculas, solo A-Z/0-9 y sin el prefijo numérico de Farmatic
 * («4.- FFARMACIA RITA» → «FFARMACIARITA»). La misma expresión en SQL: SQL_CLAVE_LITERAL_FARMATIC.
 */
export function claveLiteralFarmatic(v: string | null): string | null {
  const t = (v ?? '').toUpperCase().replace(/[^A-Z0-9]/g, '').replace(/^[0-9]+/, '');
  return t === '' ? null : t;
}
function SQL_CLAVE_LITERAL_FARMATIC(col: string): string {
  return `regexp_replace(upper(regexp_replace(coalesce(${col}, ''), '[^A-Za-z0-9]', '', 'g')), '^[0-9]+', '')`;
}

/**
 * H8-4 (decisión A de Marc): traspasos entre farmacias. ÚNICO punto de configuración del proveedor de Farmatic que es
 * otra farmacia del grupo: en el Farmatic de PIO, RITA figura como «4.- FFARMACIA RITA» (literal tal cual, con la doble
 * F). Se identifica por la clave del literal (claveLiteralFarmatic). Sus albaranes van al grupo gris TRASPASO: nunca
 * alerta, fuera de «pendiente de automatizar» y de la cobertura.
 */
export const TRASPASOS_ENTRE_FARMACIAS: readonly { farmacia: string; literal_farmatic: string }[] = [
  { farmacia: 'RITA', literal_farmatic: '4.- FFARMACIA RITA' },
];
const CLAVES_TRASPASO = TRASPASOS_ENTRE_FARMACIAS.map((t) => {
  const c = claveLiteralFarmatic(t.literal_farmatic);
  if (c === null || !/^[A-Z0-9]+$/.test(c)) throw new Error('TRASPASO_CONFIGURACION_NO_VALIDA');
  return c;
});

/** H8-4: literal de Farmatic sin el prefijo numérico («1.- SAFA» → «SAFA»). */
export function literalFarmaticSinPrefijo(v: string | null): string | null {
  const t = (v ?? '').replace(/^\s*\d+\s*\.?\s*-\s*/, '').trim();
  return t === '' ? null : t;
}
/**
 * H8-4: nombre de un proveedor de Farmatic: el comercial (equivalencias de proveedor_comercial.ts por el literal:
 * «1.- SAFA» → ALLIANCE, «3.- HEFAME» → HEFAME); si no hay correspondencia, el literal sin prefijo.
 */
export function nombreProveedorFarmatic(literal: string | null): string | null {
  return nombreComercialFarmatic(literalFarmaticSinPrefijo(literal)) ?? nombreComercialFarmatic(literal) ?? literalFarmaticSinPrefijo(literal);
}

export interface AlbaranSinFactura {
  id_contador: number | null;
  numero_albaran: string | null;
  fecha: string | null;
  /** PUC de Farmatic (null = no consta, nunca 0). */
  importe: Importe;
  /** Días desde la fecha del albarán hasta hoy (H8-5: null si el albarán no tiene fecha). */
  dias: number | null;
}
export interface ResumenAlbaranes { albaranes: number; importe: Importe; sin_importe: number }
/**
 * H8-5: cada proveedor de «Sin factura» es un desplegable; su detalle son los LIMITE_DETALLE_ALERTA albaranes más
 * antiguos de su bloque (del más antiguo al más reciente, los sin fecha al final); el recuento y el importe son de
 * todos. `literal_farmatic`: el literal de Farmatic sin prefijo, solo si no coincide con el nombre mostrado (razón
 * social debajo, como en las facturas).
 */
export interface ConDetalleSinFactura { detalle: AlbaranSinFactura[]; literal_farmatic: string | null }

/**
 * Proveedor «con lector»: el mismo proveedor (id R9; ECO360 154 = Alliance 2, R19) tiene facturas leídas en el
 * sistema. Solo cuenta desde la fecha que cubren sus facturas leídas (`desde`: el albarán documental más antiguo de
 * esas facturas; si no hay, su primera factura). Lo anterior va aparte, sin alerta.
 */
export interface ProveedorConLector {
  clave: string;
  proveedor: string;
  desde: string | null;
  /**
   * Más de DIAS_ALERTA_SIN_FACTURA días sin factura: alerta naranja. Detalle de los LIMITE_DETALLE_ALERTA más antiguos
   * (del más antiguo al más reciente); el recuento y el importe son de todos (H8-3).
   */
  alertas: AlbaranSinFactura[];
  alertas_total: number;
  importe_alertas: Importe;
  alertas_sin_importe: number;
  /** Aún dentro del plazo: sin alerta. */
  recientes: ResumenAlbaranes;
  /** Anteriores a `desde` o sin fecha: sin alerta. H8-4: `desde` = su albarán reservado más antiguo. */
  anteriores: ResumenAlbaranes;
  /** H8-3/H8-4: ningún albarán reservado con fecha: no hay fecha de inicio y la alerta no se puede comprobar. */
  sin_desde: ResumenAlbaranes;
  /** H8-5: detalle de los «sin poder comprobar» (los LIMITE_DETALLE_ALERTA más antiguos). */
  detalle_sin_desde: AlbaranSinFactura[];
  /** H8-5: literal de Farmatic sin prefijo si difiere del nombre mostrado. */
  literal_farmatic: string | null;
}
/** «Pendiente de automatizar» (gris): sin facturas leídas, o proveedor que no se puede determinar con certeza. */
export interface ProveedorSinLector extends ResumenAlbaranes, ConDetalleSinFactura {
  clave: string | null;
  proveedor: string;
  /** false si el albarán no trae proveedor comparable: nunca alerta. */
  identificado: boolean;
  fecha_ultima: string | null;
}
/**
 * H8-2: proveedor con facturas leídas pero sin conciliación automática (ninguna conciliación vigente reserva albaranes
 * suyos): gris propio, nunca alerta. Cuenta desde la fecha que cubren sus facturas leídas, como los de con lector.
 */
export interface ProveedorLeidoSinConciliacion extends ResumenAlbaranes, ConDetalleSinFactura {
  clave: string;
  proveedor: string;
  desde: string | null;
  fecha_ultima: string | null;
  /** H8-3: anteriores a `desde` o sin fecha (antes no se mostraban: los grupos deben sumar el total). */
  anteriores: ResumenAlbaranes;
}
/** H8-4: traspasos entre farmacias (TRASPASOS_ENTRE_FARMACIAS): gris aparte, nunca alerta. */
export interface ProveedorTraspaso extends ResumenAlbaranes, ConDetalleSinFactura {
  clave: string | null;
  /** Farmacia del grupo que figura como proveedor en el Farmatic de PIO (p. ej. RITA). No es la farmacia de los datos. */
  farmacia_origen: string;
  proveedor: string;
  fecha_ultima: string | null;
}
/** H8-6: un tipo del grupo «Devoluciones (abono en bloque)»: subtotal, nota fija y detalle (los más antiguos). */
export interface TipoDevolucionBloque extends ResumenAlbaranes {
  tipo: TipoAbonoEnBloque;
  nota: string;
  fecha_ultima: string | null;
  detalle: AlbaranSinFactura[];
}
export interface SinFactura {
  dias_alerta: number;
  /** H8-6: devoluciones Alliance en bloque, por tipo (siempre los cuatro, en el orden de TIPOS_ABONO_EN_BLOQUE). */
  devoluciones_bloque: TipoDevolucionBloque[];
  /** H8-4: traspasos entre farmacias, fuera de «pendiente de automatizar» y de la cobertura. */
  traspasos: ProveedorTraspaso[];
  /** H8-3: máximo de albaranes con detalle por proveedor (H8-5: en cada bloque: alerta, sin poder comprobar, leído,
   *  pendiente de automatizar y traspasos). */
  limite_detalle: number;
  /** H8-3: todos los albaranes no reservados (ausentes incluidos), contados aparte en SQL. */
  total: ResumenAlbaranes;
  /** H8-3: recuento e importe por grupo; la suma de los albaranes de todos los grupos es `total.albaranes`. */
  grupos: Record<GrupoSinFactura, ResumenAlbaranes>;
  /** Con lector y con conciliación automática (H8-2): los únicos que pueden dar alerta. */
  con_lector: ProveedorConLector[];
  leido_sin_conciliacion: ProveedorLeidoSinConciliacion[];
  sin_lector: ProveedorSinLector[];
  /** H8-2: albaranes cuyo último evento de presencia en Farmatic es AUSENTE: fuera de todo, solo recuento. */
  excluidos_ausentes: ResumenAlbaranes;
  totales: {
    alertas: number; importe_alertas: Importe; alertas_sin_importe: number;
    leido_sin_conciliacion: ResumenAlbaranes; sin_lector: ResumenAlbaranes;
  };
}

/**
 * H8 (migración 36): «para revisar» de la noche automática. La factura sigue en PENDIENTE_CONCILIAR, sin incidencia ni
 * conciliación: la noche no la reclama. Se muestra en naranja, nunca en rojo ni como reclamación.
 */
export type TipoRevisarNoche = 'DIFERENCIA' | 'NO_ALLIANCE' | 'R18_PENDIENTE' | 'DEFECTO' | 'OTRO';
export const TIPOS_REVISAR_NOCHE = ['DIFERENCIA', 'NO_ALLIANCE', 'R18_PENDIENTE', 'DEFECTO', 'OTRO'] as const;

export interface ElementoRevisarNoche {
  tipo: TipoRevisarNoche;
  /** Literal del campo `tipo` (OTRO: el valor no previsto, solo si tiene forma de código; si no, null). */
  tipo_literal: string | null;
  /** Texto llano por tipo (textoRevisarNoche). */
  texto: string;
  factura_id: string | null;
  numero_factura: string | null;
  documento_id: string | null;
  archivo_nombre: string | null;
  /** Nombre comercial / razón social de la factura (como en Inicio); null si es un documento. */
  proveedor_comercial: string | null;
  proveedor_razon_social: string | null;
  /** /facturas/<id> o, para un documento, /facturas (los PDF sin factura están en esa pantalla). */
  enlace: string;
  /** Evidencia técnica literal (resultado_simulado, diferencia, fallo, r18; estado, intentos, ejecucion). */
  evidencia: Record<string, unknown>;
}

export interface RevisarNoche {
  /** Fecha (YYYY-MM-DD) de la noche más reciente; null si todavía no hay ninguna. */
  fecha: string | null;
  /**
   * false si la noche existe pero para_revisar no es una lista (null u otra cosa): falla cerrado, nunca «nada para
   * revisar»; la pantalla lo dice en naranja.
   */
  lista_valida: boolean;
  elementos: ElementoRevisarNoche[];
  por_tipo: Record<TipoRevisarNoche, number>;
}

// ---------------------------------------------------------------------------
// DTO por bloque
// ---------------------------------------------------------------------------

export interface InicioDTO extends Cabecera {
  documentos: {
    total: number;
    pendientes_procesar: number;
    /** Contador rojo "Documentos con defecto" (decisión 1A): estado_lectura ERROR + REVISION. */
    con_defecto: number;
    /** Contador gris "Sin automatizar" (decisión 1A): estado_lectura PROVEEDOR_NO_SOPORTADO. */
    sin_automatizar: number;
    por_estado: Record<string, number>;
  };
  facturas: { total: number; sin_importe: number; importe_total_conocido: Importe };
  requieren_revision: number;
  normalizacion: Record<string, number>;
  conciliacion: Record<string, number>;
  revision: Record<string, number>;
  /** M48-WEB: sin las facturas que no requieren conciliación (facturas_sin_conciliacion: cuántas se excluyen). */
  cobertura: { importe_facturado_conocido: Importe; importe_conciliado_conocido: Importe; facturas_sin_importe: number; facturas_sin_conciliacion: number };
  /** Sin INFO ni códigos solo de detalle (MONEDA_NO_DOCUMENTADA). */
  incidencias: { abiertas: number; bloqueantes: number };
  proximos_vencimientos: VencimientoInicio[];
  /** H4d: "Necesita tu atención — N tipos, M casos". */
  atencion: { tipos: number; casos: number; grupos: GrupoAtencion[] };
  alertas: Alerta[];
  luna_mes: { ejecuciones: number; coste: Importe };
  /** H8: «para revisar» de la última noche (Inicio: solo recuento y enlace a Conciliación). */
  revisar_noche: RevisarNoche;
  /**
   * M56B (decisión de Pío, 28/12/2026): avisos «abono reasignado» de Dermofarm visibles hoy (hasta que vence el cargo
   * afectado). Ausente = ninguno.
   */
  avisos_abonos?: AvisoAbono[];
  pago: EstadoPago;
}

export interface FacturaListado extends FacturaResumen {
  /** Clave del grupo de proveedor (OpcionFiltroProveedor.clave). */
  proveedor_grupo: string;
  /** H5: etiqueta del grupo de proveedor (literal más frecuente del CIF). */
  proveedor_etiqueta: string;
  /** H5-8: nombre comercial de la factura (proveedor_comercial.ts; null = sin equivalencia: se muestra el literal). */
  proveedor_comercial: string | null;
  /** H5-8: razón social del PDF (proveedor_literal; si falta, el nombre resuelto). */
  proveedor_razon_social: string | null;
  /** H5-8: CIF comparable de la factura (cifFactura), para la búsqueda. */
  proveedor_cif_comparable: string | null;
  /**
   * H5: vencimiento que se muestra en el listado: el primero con fecha >= hoy; si todos han pasado, el último
   * (vencido); si ninguno tiene fecha, el primero por orden. null si la factura no documenta vencimientos.
   */
  vencimiento_proximo: Vencimiento | null;
  /** true si vencimiento_proximo ya ha pasado (todos los vencimientos con fecha son anteriores a hoy). */
  vencimiento_vencido: boolean;
  /** Número total de vencimientos de la factura ("+N" = vencimientos_total − 1). */
  vencimientos_total: number;
  /** H5-2: importes de todos sus vencimientos (null = importe pendiente), para el filtro y la búsqueda. */
  vencimientos_importes: Importe[];
  /** Insignia "posible duplicado": incidencia POSIBLE_DUPLICADO abierta. */
  posible_duplicado: boolean;
}

export interface FacturasDTO extends Cabecera {
  /** H5: fecha de referencia ("hoy") del próximo vencimiento y de los filtros de fecha: generado_at (YYYY-MM-DD). */
  hoy: string;
  facturas: FacturaListado[];
  /** Filtro de proveedor: grupos por CIF (y "sin CIF" por id_proveedor_albaranes R9). */
  proveedores_filtro: OpcionFiltroProveedor[];
  /** PDF que no han generado ninguna factura (pendientes, error, proveedor no soportado...). */
  documentos_sin_factura: DocumentoPdf[];
  pago: EstadoPago;
}

export interface FacturaDetalleDTO extends Cabecera {
  factura: FacturaResumen;
  documento: {
    documento_id: string;
    archivo_nombre: string | null;
    archivo_ruta: string | null;
    archivo_hash: string | null;
    numero_paginas: number | null;
    estado_lectura: string | null;
    estado_persistencia: string | null;
    fecha_importacion: string | null;
  };
  proveedor: {
    /** Literales de BD (columna y datos_extraidos). */
    proveedor_cif: string | null;
    proveedor_nif_documental: string | null;
    /** CIF del grupo (cifFactura). */
    cif: string | null;
    /** H5-8: nombre comercial (null = sin equivalencia) y razón social del PDF. */
    comercial: string | null;
    razon_social: string | null;
    id_proveedor_albaranes: string | null;
    extractor_codigo: string | null;
    nivel_confianza: string | null;
  };
  normalizacion: {
    ejecucion_id: string | null;
    disparador: string | null;
    estado: string | null;
    extractor_usado: string | null;
    normalizador_version: string | null;
    uso_ocr: boolean | null;
    uso_luna: boolean | null;
    luna_modelo: string | null;
    luna_campos: string[];
    tokens_total: number | null;
    coste_luna: Importe;
    finalizado_at: string | null;
  };
  /** facturas.datos_extraidos (jsonb literal). */
  datos_extraidos: unknown;
  provenance: unknown;
  lineas: LineaConciliacion[];
  impuestos: Fila[];
  vencimientos: Vencimiento[];
  albaranes_extraidos: Fila[];
  movimientos: Fila[];
  ajustes: Fila[];
  incidencias: Incidencia[];
  historial: EventoHistorial[];
  /** H5: otras facturas del mismo PDF (multifactura). */
  otras_facturas_pdf: { factura_id: string; numero_factura: string | null; pagina_inicio: number | null; pagina_fin: number | null }[];
  /** H5: el PDF original no es legible por cf_lectura (sin USAGE en el esquema storage, DISENO 2BN §2). */
  pdf_original: typeof PDF_ORIGINAL;
  pago: EstadoPago;
}

/**
 * H5: el visor del PDF queda para una fase posterior. pruebas/auditoria_2bn/DISENO.md:31: cf_lectura no tiene USAGE en
 * el esquema `storage` (postcondición del despliegue de la migración 29), así que la web no puede leer el archivo.
 * No se piden permisos nuevos.
 */
export const PDF_ORIGINAL = { disponible: false, motivo: 'CF_LECTURA_SIN_ACCESO_A_STORAGE' } as const;

/**
 * H8: segunda comprobación de la factura, banco ↔ pago (Norma 43, futura). Hoy siempre SIN_DATOS_BANCARIOS (gris);
 * PAGADO_BANCO queda reservado en el contrato para cuando exista la conciliación bancaria.
 */
export type EstadoBancoClave = 'SIN_DATOS_BANCARIOS' | 'PAGADO_BANCO';
export interface EstadoBanco { estado: EstadoBancoClave; texto: string; color: Color; fecha_pago: string | null }
export const BANCO_SIN_DATOS: EstadoBanco = { estado: 'SIN_DATOS_BANCARIOS', texto: 'sin datos bancarios', color: 'gris', fecha_pago: null };

export interface FacturaBandeja extends FacturaResumen, NombreProveedor {
  prioridad: number;
  color: Color;
  lineas: LineaConciliacion[];
  lineas_por_estado: Record<string, number>;
  /** H8: grupo de proveedor (mismo criterio que Facturas y Proveedores) para el filtro y la bandeja por proveedor. */
  proveedor_grupo: string;
  proveedor_etiqueta: string;
  /** H8: próximo vencimiento (vencimientoProximo, como Facturas); null si la factura no documenta vencimientos. */
  vencimiento_proximo: Vencimiento | null;
  vencimiento_vencido: boolean;
  /** H8: marca 2 de la doble comprobación (banco ↔ pago). */
  banco: EstadoBanco;
}

export interface ConciliacionBandejaDTO extends Cabecera {
  /** H8: fecha de referencia (generado_at, YYYY-MM-DD) para vencimientos y antigüedad. */
  hoy: string;
  resumen: Record<string, number>;
  facturas: FacturaBandeja[];
  /** H8: opciones del filtro de proveedor (como Facturas). */
  proveedores_filtro: OpcionFiltroProveedor[];
  alertas: Alerta[];
  /** H8: albaranes de Farmatic que ninguna conciliación vigente ha reservado (pestaña «Sin factura»). */
  sin_factura: SinFactura;
  /** H8: «para revisar» de la última noche, con sus elementos y enlaces. */
  revisar_noche: RevisarNoche;
}

/**
 * H6: vencimiento de la pantalla Vencimientos: nombre comercial (como en Facturas) y CIF comparable de su factura
 * (cifFactura; null = factura sin CIF), que decide la forma de pago por proveedor.
 */
export interface VencimientoListado extends Vencimiento, NombreProveedor {
  proveedor_cif_comparable: string | null;
  /**
   * H7-VENC-3 (corrección 2): fecha de la factura (facturas.fecha_factura), solo para el plazo de pago por proveedor de
   * Cashflow (vencimiento − fecha de factura). null = sin fecha. Ausente en DTO anteriores.
   */
  fecha_factura?: string | null;
}

export interface VencimientosDTO extends Cabecera {
  vencimientos: VencimientoListado[];
  totales: {
    vencimientos: number;
    sin_importe: number;
    sin_fecha: number;
    /** Solo vencimientos con sentido CARGO / ABONO; los de sentido no documentado nunca suman. */
    importe_cargos_conocido: Importe;
    importe_abonos_conocido: Importe;
    /** Vencimientos con sentido no documentado (contados aparte, sin importe agregado). */
    sentido_no_documentado: number;
  };
  /** M56B: abonos de Dermofarm que no restan y avisos de reasignación. Ausente = ninguno (DTO anteriores). */
  abonos_dermofarm?: AbonosDermofarm;
  /** M55-web: banco F2 (desplegado o no). Ausente = DTO anteriores. */
  banco_f2?: BancoF2;
  pago: EstadoPago;
}

/**
 * Grupo de proveedor (H4b/H4c; el catálogo `proveedores` está vacío en producción y no se usa para agrupar):
 *  - con CIF: cifFactura (facturas.proveedor_cif o, si está vacía, datos_extraidos proveedor.nif.valor),
 *    normalizado como el motor (mayúsculas, solo A-Z y 0-9);
 *  - sin CIF: id_proveedor_albaranes con la equivalencia R9 del motor (idProveedorR9, la de la consulta de
 *    duplicados), marcado sin_cif;
 *  - sin CIF ni id: un único grupo "Proveedor sin identificar" (sin_cif). El nombre no agrupa: dos literales
 *    parecidos no demuestran el mismo proveedor.
 * Nunca proveedor_id.
 */
export interface GrupoProveedor {
  /** 'cif:<CIF>' | 'id:<ID_R9>' | 'sin_identificar'. */
  clave: string;
  cif: string | null;
  sin_cif: boolean;
}

/**
 * Fila del mapa de documentos (PDF × estado). Origen del proveedor:
 *  - FACTURAS: grupo de proveedor de las facturas del PDF (mismo criterio que Proveedores);
 *  - CATALOGO: PDF sin factura con normalizacion_ejecuciones.proveedor_id del catálogo (sin CIF: no se une a
 *    ningún grupo por CIF);
 *  - SIN_PROVEEDOR: PDF sin factura y sin ese campo: una sola fila, solo por estado (no se inventa proveedor).
 */
export type OrigenMapa = 'FACTURAS' | 'CATALOGO' | 'SIN_PROVEEDOR';
export interface FilaMapaDocumentos {
  clave: string;
  proveedor: string;
  /** H5-8: nombre comercial del grupo (solo origen FACTURAS; null = sin equivalencia). */
  comercial: string | null;
  sin_cif: boolean;
  origen: OrigenMapa;
  por_estado: Record<string, number>;
  total: number;
}

export interface Proveedor extends GrupoProveedor {
  /** Literal más frecuente del grupo (empate: el primero en orden alfabético). */
  etiqueta: string;
  /** H5-8: nombre comercial del grupo (el de todas sus facturas; null = sin equivalencia o distinto). */
  comercial: string | null;
  /** Resto de literales del grupo. */
  alias: string[];
  facturas: number;
  norm_revision: number;
  conc_pendiente: number;
  conc_ok: number;
  conc_revision: number;
  rev_pendiente: number;
  facturas_sin_importe: number;
  importe_total_conocido: Importe;
  ultima_fecha_factura: string | null;
}

export interface ProveedoresDTO extends Cabecera {
  proveedores: Proveedor[];
  mapa_documentos: {
    estados: string[];
    filas: FilaMapaDocumentos[];
  };
}

/** Opción del filtro de proveedor de Facturas: mismo criterio que la pantalla Proveedores. */
export interface OpcionFiltroProveedor {
  clave: string;
  etiqueta: string;
  /** H5-8: nombre comercial del grupo (null = sin equivalencia). */
  comercial: string | null;
  sin_cif: boolean;
  facturas: number;
}

export interface ConfiguracionDTO extends Cabecera {
  farmacia_activa: string;
  farmacias_habilitadas: string[];
  normalizacion_automatica: boolean | null;
  conciliacion_automatica: boolean | null;
  luna_habilitada: boolean | null;
  tolerancia_conciliacion: Importe;
  conciliacion_tolerancia_suelo: Importe;
  conciliacion_tolerancia_por_albaran: Importe;
  conciliacion_tolerancia_tope: Importe;
  normalizacion_max_intentos: number | null;
  normalizacion_backoff: string[];
  conciliacion_max_intentos: number | null;
  conciliacion_backoff: string[];
  /** H8 (migración 36): interruptor de la regla R20. null si el valor no es un sí/no reconocible (nunca se inventa). */
  conciliacion_r20: boolean | null;
  updated_at: string | null;
}

/** Interfaz que implementan los adaptadores FIXTURES y REAL. */
export interface Contrato {
  inicio(): Promise<InicioDTO>;
  facturas(): Promise<FacturasDTO>;
  /** null si la factura no existe o no es de PIO. */
  facturaDetalle(id: string): Promise<FacturaDetalleDTO | null>;
  conciliacionBandeja(): Promise<ConciliacionBandejaDTO>;
  vencimientos(): Promise<VencimientosDTO>;
  proveedores(): Promise<ProveedoresDTO>;
  configuracion(): Promise<ConfiguracionDTO>;
}

export type Bloque = keyof Contrato;
export const BLOQUES: Bloque[] = [
  'inicio', 'facturas', 'facturaDetalle', 'conciliacionBandeja',
  'vencimientos', 'proveedores', 'configuracion',
];

// ---------------------------------------------------------------------------
// Consultas (parámetros: $1 = farmacia; $2 = id de factura uuid donde aplica)
// ---------------------------------------------------------------------------

/** Lista cerrada de objetos legibles por cf_lectura (DISENO 2BN). */
export const OBJETOS_PERMITIDOS = [
  'documentos_facturas', 'facturas', 'facturas_vencimientos', 'facturas_impuestos',
  'facturas_albaranes_extraidos', 'facturas_ajustes', 'facturas_movimientos', 'facturas_incidencias',
  'historial_facturas', 'normalizacion_ejecuciones', 'conciliaciones', 'conciliacion_detalles',
  'conciliacion_albaranes_reservados', 'albaranes', 'albaranes_cambios', 'albaranes_aprobaciones',
  'albaranes_aprobaciones_aplicadas', 'proveedores', 'proveedores_alias', 'cf_configuracion',
  'v_facturas_listado', 'v_dashboard_diario', 'v_vencimientos_calendario', 'v_proveedores_estado',
  // H8 (migración 36): la noche automática y su lista «para revisar» (cf_configuracion.conciliacion_r20 es una columna
  // del objeto ya permitido cf_configuracion).
  'cf_noches_automaticas',
  // M56B (migraciones 56B y 57, contrato de VERDE): abonos de Dermofarm. Las tres vistas son security_invoker (RLS de
  // cf_lectura). cf_abonos_aplicacion(): función de BD de la lista cerrada FUNCIONES_BD_PERMITIDAS (excepción de Pío,
  // 28/12/2026: de solo lectura, security invoker, EXECUTE para cf_lectura), para el neto del cargo sin recalcularlo.
  'cf_vencimientos_con_abonos', 'cf_abonos_aplicacion_pendiente', 'cf_abonos_avisos', 'cf_abonos_aplicacion',
  // M55-web (migración 55, banco F2; contrato docs/web/CONTRATO_BANCO_55.md): las 5 vistas, security_invoker, SELECT
  // solo para cf_lectura (RLS por farmacias habilitadas). Las 8 tablas de debajo no se leen.
  'cf_banco_pagos_vencimiento', 'cf_banco_recibos', 'cf_banco_movimientos_sin_casar', 'cf_banco_ultimo_extracto',
  'cf_banco_excepciones',
] as const;
/**
 * H10-4a (decisión de Pío, diseño B del 23/12): lista cerrada de funciones de BD que puede llamar una consulta; cualquier
 * otra la veta check_fixtures. cf_abonos_aplicacion() (migración 57); cf_cashflow_ocurrencias y
 * cf_cashflow_fechas_recurrente (migración 40, EXECUTE para cf_lectura). Las de la RLS (cf_cashflow_farmacia_habilitada,
 * cf_pagos_farmacia_habilitada) no las llama la web: fuera de la lista.
 */
export const FUNCIONES_BD_PERMITIDAS = ['cf_abonos_aplicacion', 'cf_cashflow_ocurrencias', 'cf_cashflow_fechas_recurrente'] as const;
/** Permitidos por el rol pero vetados por la web. */
export const OBJETOS_VETADOS = ['v_dashboard_diario'] as const;

export interface Consulta {
  objetos: string[];
  /** true si usa $2 (id de factura). */
  porFactura: boolean;
  sql: string;
  /**
   * M55-web: vista del banco F2. Hasta la ventana (contrato), su único error tolerado es el SQLSTATE 42P01, por su
   * código (esBancoNoDesplegado): «sin datos del banco todavía», sin afectar al resto. 42501 y cualquier otro: falla cerrado.
   * La tolerancia se retira con el primer commit de la web después de la ventana.
   */
  bancoF2?: true;
}

/** PIO habilitada en cf_configuracion; si no, cross join vacío: ninguna fila. */
const HAB = `hab as (
    select 1 from public.cf_configuracion cfg
     where cfg.id and $1::text = any(cfg.farmacias_habilitadas)
)`;

/**
 * H4c: clave del CIF del proveedor en facturas.datos_extraidos. El motor persiste en datos_extraidos la factura
 * normalizada completa (migración 28, `v_factura` en el insert) y nunca escribe facturas.proveedor_cif; lee el CIF
 * así: migración 15 (cf_componentes_identidad_factura, `p#>>'{proveedor,nif,valor}'`), migración 20
 * (`coalesce(nullif(f.proveedor_cif, ''), f.datos_extraidos #>> '{proveedor,nif,valor}')`) y
 * src/facturas/runtime_supabase/enriquecimiento.py (`proveedor.nif` → `valor`).
 */
const SQL_NIF_DOCUMENTAL = `#>> '{proveedor,nif,valor}'`;

/** CIF comparable en SQL, igual que normalizarCif y que el motor (`regexp_replace(upper(..), '[^A-Z0-9]', '', 'g')`); vacío = null. */
function SQL_CIF_NORMALIZADO(col: string): string {
  return `nullif(regexp_replace(upper(coalesce(${col}, '')), '[^A-Z0-9]', '', 'g'), '')`;
}

/** CIF de una factura (alias `f`), igual que cifFactura y que la migración 20: columna; si vacía, datos_extraidos. */
function SQL_CIF_FACTURA(f: string): string {
  return SQL_CIF_NORMALIZADO(`coalesce(nullif(${f}.proveedor_cif, ''), ${f}.datos_extraidos ${SQL_NIF_DOCUMENTAL})`);
}

/** Literal del id de proveedor comparable (R9), en SQL plano: la función de BD no es ejecutable por cf_lectura. */
function SQL_ID_PROVEEDOR_R9(col: string): string {
  return `case
        when btrim(${col}) ~ '^[0-9]+$' then coalesce(nullif(ltrim(btrim(${col}), '0'), ''), '0')
        else nullif(btrim(${col}), '')
    end`;
}

/**
 * H8: proveedor «con lector» en SQL, igual que idProveedorLector: id R9 y la correspondencia existente ECO360 (154) =
 * Alliance (2) (R19, conciliacion.py:41-46,164-167).
 */
function SQL_ID_PROVEEDOR_LECTOR(col: string): string {
  return `(case when ${SQL_ID_PROVEEDOR_R9(col)} = '154' then '2' else ${SQL_ID_PROVEEDOR_R9(col)} end)`;
}

/**
 * H8: CTE comunes de «Sin factura» (consulta albaranes_sin_factura y diagnóstico de check:real):
 *  - lect: proveedores con facturas leídas de PIO y la fecha desde la que las cubren;
 *  - res: albaranes reservados por alguna conciliación vigente;
 *  - auto (H8-2): proveedores con conciliación automática (al menos un albarán suyo reservado por una vigente). H8-4: su
 *    fecha de inicio (`desde`) es la del albarán reservado más antiguo de ese proveedor (id Farmatic con R9, ECO360 =
 *    Alliance), porque en REAL las facturas no traen el id de Farmatic y lect quedaba vacío para SAFA, HEFAME…;
 *    «sin fecha de inicio» solo si ninguno de sus albaranes reservados tiene fecha;
 *  - TRASPASO (H8-4): el proveedor de Farmatic es otra farmacia del grupo (TRASPASOS_ENTRE_FARMACIAS);
 *  - aus (H8-2): albaranes cuyo último evento de presencia en Farmatic es AUSENTE;
 *  - ualli (H8-6): fecha de la última factura Alliance de PIO (SAFA «recientes»);
 *  - a0: albaranes de PIO no reservados (con la marca `ausente`). H8-6: `tipo_bloque` (devolución Alliance en bloque,
 *    PROVEEDORES_ABONO_EN_BLOQUE; null si no entra) y `discrepancia_bloque` (id o literal de la tabla que no casan: no se
 *    clasifica; solo se cuenta en check:real). id_proveedor_comparable = ltrim(btrim(id_proveedor), '0') se calcula aquí:
 *    no es una columna de public.albaranes;
 *  - g (H8-3): cada albarán de a0 con su grupo (GRUPOS_SIN_FACTURA) en un único `case` con `else`: exhaustivo y
 *    excluyente. lect y auto tienen una fila por idp, así que los left join no duplican albaranes.
 * H8-3, causa del fallo en REAL: el diagnóstico contaba en con_lector todo albarán de un proveedor de `auto`, pero los
 * tramos exigían `a.fecha >= l.desde` o `a.fecha < l.desde`; si el proveedor estaba en `auto` y no en `lect` (o con
 * desde null), `l.desde` era null, ninguna comparación era cierta y el albarán no entraba en ningún tramo.
 */
const CTE_SIN_FACTURA = `lect as (
    select ${SQL_ID_PROVEEDOR_LECTOR('f.id_proveedor_albaranes')} as idp,
           coalesce(min(fae.fecha_albaran)::date, min(f.fecha_factura)::date) as desde
      from public.facturas f
      cross join hab
      left join public.facturas_albaranes_extraidos fae on fae.factura_id = f.id
     where f.farmacia = $1 and ${SQL_ID_PROVEEDOR_LECTOR('f.id_proveedor_albaranes')} is not null
     group by 1
),
res as (
    select distinct r.albaran_id_contador as id_contador
      from public.conciliacion_albaranes_reservados r
      join public.conciliaciones c on c.id = r.conciliacion_id and c.es_actual
     where r.albaran_farmacia = $1
),
auto as (
    select ${SQL_ID_PROVEEDOR_LECTOR('ar.id_proveedor')} as idp, min(ar.fecha)::date as desde
      from res
      join public.albaranes ar on ar.farmacia = $1 and ar.id_contador = res.id_contador
     where ${SQL_ID_PROVEEDOR_LECTOR('ar.id_proveedor')} is not null
     group by 1
),
aus as (
    select u.id_contador
      from (select distinct on (c.id_contador) c.id_contador, c.valor_nuevo
              from public.albaranes_cambios c
             where c.farmacia = $1 and c.campo = 'presencia'
             order by c.id_contador, c.id desc) u
     where u.valor_nuevo = 'AUSENTE'
),
ualli as (
    select max(f.fecha_factura)::date as fecha
      from public.facturas f
     where f.farmacia = ${sqlTexto(FARMACIA_ABONO_EN_BLOQUE)} and f.proveedor_literal ilike '%ALLIANCE%'
),
a0 as (
    select a.id_contador, a.numero_albaran, a.proveedor, a.fecha::date as fecha, a.importe_puc,
           ${SQL_ID_PROVEEDOR_LECTOR('a.id_proveedor')} as idp,
           exists (select 1 from aus where aus.id_contador = a.id_contador) as ausente,
           (${SQL_TIPO_ABONO_EN_BLOQUE('a', 'select ualli.fecha from ualli')})::text as tipo_bloque,
           ${SQL_DISCREPANCIA_ABONO_EN_BLOQUE('a')} as discrepancia_bloque
      from public.albaranes a
      cross join hab
     where a.farmacia = $1
       and not exists (select 1 from res where res.id_contador = a.id_contador)
),
g as (
    select a0.id_contador, a0.numero_albaran, a0.proveedor, a0.fecha, a0.importe_puc, a0.idp,
           (case when u.idp is not null then u.desde else l.desde end) as desde,
           (case when not a0.ausente then a0.tipo_bloque end) as tipo_bloque,
           coalesce(a0.discrepancia_bloque, false) as discrepancia_bloque,
           case
             when a0.ausente then 'AUSENTE'
             when a0.tipo_bloque is not null then 'DEVOLUCION_BLOQUE'
             when ${CLAVES_TRASPASO.length ? `${SQL_CLAVE_LITERAL_FARMATIC('a0.proveedor')} in (${CLAVES_TRASPASO.map((c) => `'${c}'`).join(', ')})` : 'false'} then 'TRASPASO'
             when a0.idp is null then 'SIN_PROVEEDOR'
             when u.idp is not null and u.desde is null then 'AUTO_SIN_DESDE'
             when u.idp is not null and (a0.fecha is null or a0.fecha < u.desde) then 'AUTO_ANTERIOR'
             when u.idp is not null and a0.fecha < current_date - ${Number(DIAS_ALERTA_SIN_FACTURA)} then 'AUTO_ALERTA'
             when u.idp is not null then 'AUTO_RECIENTE'
             when l.idp is not null and (l.desde is null or a0.fecha is null or a0.fecha < l.desde) then 'LEIDO_ANTERIOR'
             when l.idp is not null then 'LEIDO'
             else 'SIN_LECTOR'
           end::text as grupo
      from a0
      left join lect l on l.idp = a0.idp
      left join auto u on u.idp = a0.idp
)`;

/** Tipo documental comparable en SQL (igual que tipoDocumentalComparable): mayúsculas y sin espacios en los extremos. */
function SQL_TIPO_DOCUMENTAL(f: string): string {
  return `upper(btrim(${f}.datos_extraidos #>> '{tipo_documento,valor}'))`;
}

/** Sentido en SQL, igual que sentidoDocumental (H4c-2; solo datos_extraidos, nunca la columna tipo_documento). */
/** Etiqueta fija del tipo documental en SQL, igual que categoriaTipoDocumental (solo para el diagnóstico). */
function SQL_CATEGORIA_TIPO_DOCUMENTAL(f: string): string {
  return SQL_CATEGORIA_TIPO(SQL_TIPO_DOCUMENTAL(f));
}
/** H7-VENC-1: la misma etiqueta fija sobre cualquier expresión de tipo ya comparable (p. ej. la columna tipo_documento). */
function SQL_CATEGORIA_TIPO(t: string): string {
  return `case
        when coalesce(${t}, '') = '' then 'vacio_o_null'
        when ${t} = 'FACTURA' then 'factura'
        when ${t} = 'FACTURA_DUPLICADO' then 'factura_duplicado'
        when ${t} = 'ABONO' then 'abono'
        when strpos(${t}, 'RECTIFICATIVA') > 0 then 'factura_rectificativa'
        when ${t} = 'OTRO' then 'otro'
        else 'otros_valores'
    end`;
}

function SQL_SENTIDO(f: string): string {
  return `case ${SQL_TIPO_DOCUMENTAL(f)}
        when 'FACTURA' then 'CARGO'
        when 'FACTURA_DUPLICADO' then 'CARGO'
        when 'ABONO' then 'ABONO'
        else 'NO_DOCUMENTADO'
    end`;
}

const SQL_FACTURA_COLUMNAS = `
    f.id as factura_id, f.documento_id, d.archivo_nombre, f.pagina_inicio, f.pagina_fin,
    f.tipo_documento, f.datos_extraidos #>> '{tipo_documento,valor}' as tipo_documento_documental,
    f.categoria, f.numero_factura, f.fecha_factura, f.moneda, f.proveedor_id,
    p.codigo as proveedor_codigo,
    coalesce(p.nombre, f.proveedor_literal, f.proveedor_nombre) as proveedor,
    f.proveedor_literal, f.proveedor_cif,
    f.datos_extraidos ${SQL_NIF_DOCUMENTAL} as proveedor_nif_documental,
    f.id_proveedor_albaranes,
    f.base_imponible_total, f.iva_total, f.recargo_equivalencia_total, f.importe_total,
    f.cuadre_fiscal_correcto, f.diferencia_cuadre,
    f.estado_normalizacion, f.estado_conciliacion_cf, f.estado_revision, f.estado_pago,
    f.requiere_conciliacion_albaranes, f.conciliacion_intentos, f.conciliacion_intentos_fallo,
    f.conciliacion_ultima_clase_fallo, f.conciliacion_proximo_at,
    ne.uso_luna, ne.coste_luna,
    c.id as conciliacion_id, c.intento as conciliacion_intento, c.disparador as conciliacion_disparador,
    c.estado as conciliacion_estado, c.resultado as conciliacion_resultado,
    c.importe_factura as conciliacion_importe_factura, c.importe_explicado as conciliacion_importe_explicado,
    c.diferencia as conciliacion_diferencia, c.tolerancia as conciliacion_tolerancia,
    c.provenance -> 'tolerancia_regla' as conciliacion_tolerancia_regla,
    c.finalizado_at as conciliacion_finalizada_at,
    (select count(*) from public.facturas_incidencias fi
      where fi.factura_id = f.id and fi.estado = 'ABIERTA') as incidencias_abiertas,
    (select count(*) from public.facturas_incidencias fi
      where fi.factura_id = f.id and fi.estado = 'ABIERTA' and fi.bloqueante) as incidencias_bloqueantes,
    f.updated_at`;

const SQL_FACTURA_JOINS = `
from public.facturas f
cross join hab
join public.documentos_facturas d on d.id = f.documento_id
left join public.proveedores p on p.id = f.proveedor_id
left join public.normalizacion_ejecuciones ne on ne.id = f.normalizacion_ejecucion_id
left join public.conciliaciones c on c.factura_id = f.id and c.es_actual`;

const OBJ_FACTURA = ['facturas', 'documentos_facturas', 'proveedores', 'normalizacion_ejecuciones',
  'conciliaciones', 'facturas_incidencias', 'cf_configuracion'];

function sqlLineas(porFactura: boolean): string {
  return `with ${HAB}
select
    c.factura_id, c.id as conciliacion_id, c.intento,
    cd.id as detalle_id, cd.orden, cd.tipo_relacion, cd.estado as estado_linea,
    cd.provenance ->> 'estado_matching' as estado_matching,
    cd.provenance ->> 'coincidencia_numero' as coincidencia_numero,
    cd.provenance ->> 'clase_numero' as clase_numero,
    cd.coincidencia_numero_literal,
    cd.factura_albaran_extraido_id, cd.factura_movimiento_id,
    coalesce(cd.numero_albaran_documental, fae.numero_albaran) as numero_albaran_documental,
    fae.fecha_albaran as fecha_albaran_documental,
    coalesce(fae.tipo_movimiento, fm.sentido) as sentido_documental,
    cd.importe_documental,
    cd.albaran_farmacia, cd.albaran_id_contador,
    coalesce(cd.numero_albaran_farmatic, a.numero_albaran) as numero_albaran_farmatic,
    a.fecha as fecha_albaran_farmatic, a.id_proveedor as farmatic_id_proveedor,
    a.importe_puc, a.importe_pvp,
    cd.importe_farmatic, cd.importe_aplicado, cd.diferencia,
    cd.provenance ->> 'papel_r17' as papel_r17, cd.provenance ->> 'regla' as regla,
    cd.provenance ->> 'papel_r20' as papel_r20,
    a.proveedor as farmatic_proveedor,
    fm.descripcion_literal as concepto_movimiento, fm.categoria as categoria_movimiento,
    fae.importe_total as albaran_importe_total, fae.importe_base as albaran_importe_base,
    cd.provenance ->> 'magnitud_usada' as magnitud_usada
from public.conciliacion_detalles cd
join public.conciliaciones c on c.id = cd.conciliacion_id and c.es_actual
join public.facturas f on f.id = c.factura_id
cross join hab
left join public.facturas_albaranes_extraidos fae on fae.id = cd.factura_albaran_extraido_id
left join public.facturas_movimientos fm on fm.id = cd.factura_movimiento_id
left join public.albaranes a on a.farmacia = cd.albaran_farmacia and a.id_contador = cd.albaran_id_contador
where f.farmacia = $1${porFactura ? ' and f.id = $2::uuid' : ''}
order by c.factura_id, cd.orden`;
}
const OBJ_LINEAS = ['conciliacion_detalles', 'conciliaciones', 'facturas', 'facturas_albaranes_extraidos',
  'facturas_movimientos', 'albaranes', 'cf_configuracion'];

/**
 * H7-S4 (VERDE, 21/12/2026; criterio igual que el F1 de Programa): marca de servicio S4 (liquidación de intereses de
 * capital social de Fedefarma) en facturas.datos_extraidos, clave servicio (validada por la migración 48): su campo
 * conceptos es una lista JSON con el literal exacto S4_INTERESES_CAPITAL_SOCIAL. Nunca #>> ni número, serie o importe.
 * Solo la marca: el CIF lo exige esFueraDelBanco (las dos cosas o ninguna).
 */
export const CONCEPTO_SERVICIO_S4 = 'S4_INTERESES_CAPITAL_SOCIAL';
export const SQL_SERVICIO_S4 = `coalesce(jsonb_typeof(f.datos_extraidos #> '{servicio,conceptos}') = 'array'
      and (f.datos_extraidos #> '{servicio,conceptos}') ? '${CONCEPTO_SERVICIO_S4}', false)`;
/** H7-S4: CIF de Fedefarma (facturas.proveedor_cif, normalizado desde la migración 54). */
export const CIF_FEDEFARMA_S4 = 'F08173395';
export const CITA_FUERA_DEL_BANCO = 'Pío 21/12: las liquidaciones de intereses de capital de Fedefarma se quedan en el capital social: no son caja';
export const TEXTO_FUERA_DEL_BANCO = 'No pasa por banco';
/**
 * H7-S4: vencimientos que no pasan por el banco: factura con la marca S4 (servicio_s4 === true, de SQL_SERVICIO_S4) Y
 * CIF F08173395 en facturas.proveedor_cif (normalizado). Si falta una de las dos, es una factura normal. A nivel de
 * factura: todos sus vencimientos. Cualquier sentido e importe (también negativo).
 */
export function esFueraDelBanco(f: { servicio_s4: unknown; proveedor_cif: string | null }): boolean {
  return f.servicio_s4 === true && normalizarCifComparable(f.proveedor_cif) === CIF_FEDEFARMA_S4;
}

function sqlVencimientos(porFactura: boolean): string {
  return `with ${HAB}
select
    v.id as vencimiento_id, v.factura_id, f.numero_factura, f.tipo_documento,
    f.datos_extraidos #>> '{tipo_documento,valor}' as tipo_documento_documental,
    coalesce(p.nombre, f.proveedor_literal, f.proveedor_nombre) as proveedor,
    v.orden, v.fecha_vencimiento, v.importe, v.literal, f.fecha_factura,
    f.importe_total as importe_factura,
    count(*) over (partition by v.factura_id) as vencimientos_factura,
    f.estado_normalizacion, f.estado_conciliacion_cf, f.estado_revision,
    f.proveedor_cif, f.datos_extraidos ${SQL_NIF_DOCUMENTAL} as proveedor_nif_documental, f.proveedor_literal,
    ${SQL_SERVICIO_S4} as servicio_s4
from public.facturas_vencimientos v
join public.facturas f on f.id = v.factura_id
cross join hab
left join public.proveedores p on p.id = f.proveedor_id
where f.farmacia = $1${porFactura ? ' and f.id = $2::uuid' : ''}
order by v.fecha_vencimiento nulls last, v.factura_id, v.orden`;
}
const OBJ_VENCIMIENTOS = ['facturas_vencimientos', 'facturas', 'proveedores', 'cf_configuracion'];

/**
 * M56B: vencimientos de Vencimientos y Cashflow desde cf_vencimientos_con_abonos (los de siempre, origen VENCIMIENTO,
 * más una fila negativa APLICACION_ABONO por abono de Dermofarm que resta). Las mismas columnas que sqlVencimientos más
 * origen, estado_aplicacion y facturas_destino. El literal sale de facturas_vencimientos (1:1 por vencimiento_id; la
 * fila del abono no tiene). La fila del abono lleva la factura del abono (facturas.id), no la del cargo.
 * Inicio, Facturas, Conciliación y el detalle siguen con facturas_vencimientos (vencimientos reales por factura).
 */
const SQL_VENCIMIENTOS_CON_ABONOS = `with ${HAB}
select
    v.vencimiento_id, v.factura_id, v.origen, v.estado_aplicacion, v.facturas_destino,
    f.numero_factura, f.tipo_documento,
    f.datos_extraidos #>> '{tipo_documento,valor}' as tipo_documento_documental,
    coalesce(p.nombre, f.proveedor_literal, f.proveedor_nombre) as proveedor,
    v.orden, v.fecha_vencimiento, v.importe, fv.literal, f.fecha_factura,
    f.importe_total as importe_factura,
    count(*) over (partition by v.factura_id) as vencimientos_factura,
    f.estado_normalizacion, f.estado_conciliacion_cf, f.estado_revision,
    f.proveedor_cif, f.datos_extraidos ${SQL_NIF_DOCUMENTAL} as proveedor_nif_documental, f.proveedor_literal,
    ${SQL_SERVICIO_S4} as servicio_s4
from public.cf_vencimientos_con_abonos v
join public.facturas f on f.id = v.factura_id
cross join hab
left join public.facturas_vencimientos fv on fv.id = v.vencimiento_id
left join public.proveedores p on p.id = f.proveedor_id
where f.farmacia = $1
order by v.fecha_vencimiento nulls last, v.factura_id, v.orden`;
const OBJ_VENCIMIENTOS_CON_ABONOS = ['cf_vencimientos_con_abonos', 'facturas', 'facturas_vencimientos', 'proveedores', 'cf_configuracion'];
/** M56B: todos los abonos con su estado y el neto del cargo (cf_abonos_aplicacion(), excepción de Pío del 28/12). */
const SQL_ABONOS_APLICACION = `with ${HAB}
select a.abono_factura_id, a.numero_abono, a.fecha_abono, a.importe_abono, a.fecha_aplicacion,
       a.facturas_destino, a.neto_cargo, a.estado
from public.cf_abonos_aplicacion() a
join public.facturas f on f.id = a.abono_factura_id
cross join hab
where f.farmacia = $1
order by a.fecha_abono, a.numero_abono, a.abono_factura_id`;
/** M56B: abonos que no restan (REVISION y SIN_FACTURA_PENDIENTE). */
const SQL_ABONOS_PENDIENTES = `with ${HAB}
select p.abono_factura_id, p.numero_abono, p.fecha_abono, p.importe_abono, p.fecha_aplicacion, p.facturas_destino, p.estado
from public.cf_abonos_aplicacion_pendiente p
join public.facturas f on f.id = p.abono_factura_id
cross join hab
where f.farmacia = $1
order by p.fecha_abono, p.numero_abono, p.abono_factura_id`;
/** M56B: avisos «abono reasignado» (evento ABONO_REASIGNADO del historial). */
const SQL_ABONOS_AVISOS = `with ${HAB}
select a.historial_id, a.abono_factura_id, a.created_at, a.estado_anterior, a.estado_nuevo, a.mensaje
from public.cf_abonos_avisos a
join public.facturas f on f.id = a.abono_factura_id
cross join hab
where f.farmacia = $1
order by a.historial_id`;

/**
 * M55-web: las 5 vistas del banco F2 (contrato docs/web/CONTRATO_BANCO_55.md; security_invoker; la RLS de farmacias
 * habilitadas oculta RITA a cf_lectura). Solo la cuenta PIO ($1) y con PIO habilitada (hab). Sin texto del banco; de
 * los ids, solo casacion_id (une el vencimiento con su recibo). Ningún cálculo: columnas tal cual.
 */
const SQL_BANCO_PAGOS_VENCIMIENTO = `with ${HAB}
select b.factura_id, b.vencimiento_orden, b.cuenta, b.fecha_vencimiento, b.importe, b.estado_banco, b.motivo,
       b.fecha_cargo, b.importe_cargado, b.movimiento_fecha_valor, b.casacion_id, b.paso, b.fecha_copiada,
       b.importe_copiado, b.candidatos, b.fecha_movimiento
from public.cf_banco_pagos_vencimiento b
cross join hab
where b.cuenta = $1
order by b.factura_id, b.vencimiento_orden`;
const SQL_BANCO_RECIBOS = `with ${HAB}
select r.casacion_id, r.cuenta, r.fecha_cargo, r.importe_cargado, r.paso, r.motivo, r.total_vencimientos,
       r.total_abonos, r.n_vencimientos, r.n_abonos, r.lineas, r.abonos_no_descontados
from public.cf_banco_recibos r
cross join hab
where r.cuenta = $1
order by r.casacion_id`;
const SQL_BANCO_ULTIMO_EXTRACTO = `with ${HAB}
select e.cuenta, e.desde, e.hasta
from public.cf_banco_ultimo_extracto e
cross join hab
where e.cuenta = $1`;
const SQL_BANCO_EXCEPCIONES = `with ${HAB}
select x.tipo, x.cuenta, x.fecha, x.importe, x.factura_id, x.vencimiento_orden, x.clase, x.motivo, x.diferencia
from public.cf_banco_excepciones x
cross join hab
where x.cuenta = $1
order by x.fecha nulls last, x.tipo, x.factura_id, x.vencimiento_orden`;
const SQL_BANCO_SIN_CASAR = `with ${HAB}
select m.cuenta, m.fecha, m.fecha_valor, m.importe, m.clase, m.proveedor_cif, m.marca, m.estado, m.motivo, m.diferencia, m.candidatos
from public.cf_banco_movimientos_sin_casar m
cross join hab
where m.cuenta = $1
order by m.fecha nulls last, m.estado, m.motivo`;

function sqlIncidencias(porFactura: boolean): string {
  return `with ${HAB}
select
    fi.id as incidencia_id, fi.documento_id, fi.factura_id, f.numero_factura,
    coalesce(d.archivo_nombre, df.archivo_nombre) as archivo_nombre,
    fi.codigo, fi.categoria, fi.severidad, fi.bloqueante, fi.estado,
    fi.mensaje_usuario, fi.detalle_tecnico, fi.created_at, fi.resuelta_at, fi.resuelta_por
from public.facturas_incidencias fi
cross join hab
left join public.facturas f on f.id = fi.factura_id
left join public.documentos_facturas df on df.id = f.documento_id
left join public.documentos_facturas d on d.id = fi.documento_id
where coalesce(f.farmacia, d.farmacia) = $1
${porFactura
    ? `  and (fi.factura_id = $2::uuid
       or fi.documento_id = (select f2.documento_id from public.facturas f2 where f2.id = $2::uuid))`
    : `  and fi.estado = 'ABIERTA'`}
order by fi.created_at desc, fi.id`;
}
const OBJ_INCIDENCIAS = ['facturas_incidencias', 'facturas', 'documentos_facturas', 'cf_configuracion'];

/**
 * H5-2: etiquetas fijas del diagnóstico de casado (valores de provenance que escribe el motor, conciliacion.py).
 * clase_numero: C:117,180-207 (+ DIFERENTE de comparar_numeros_albaran, C:170-177, que usa Hefame).
 * estado_matching: C:327-375, 425, 430, 558, 562, 588.
 * H5-3: un valor no previsto se lista con su recuento ('no_previsto:<VALOR>') solo si es un código
 * (PATRON_CODIGO_DIAGNOSTICO); cualquier otro valor suma en otros_no_codigo sin mostrarse. Sin valor = sin_valor.
 */
export const PATRON_CODIGO_DIAGNOSTICO = /^[A-Z0-9_]{1,40}$/;
export const ETIQUETAS_CLASE_NUMERO = ['EXACTA', 'LETRA_FINAL', 'FINAL_DOCUMENTAL', 'INTERNO', 'PROVEEDOR', 'SIN_PATRON', 'NO_DISPONIBLE', 'DIFERENTE'] as const;
// H8: MATCH_R20 (albarán partido en Farmatic, migración 36) es etiqueta fija. H7-REAL-8: MATCH_R21 también (R21, H8-5).
export const ETIQUETAS_ESTADO_MATCHING = ['MATCH_UNICO', 'EXACTO_ECONOMICO', 'MATCH_R17', 'MATCH_R20', 'MATCH_R21', 'SIN_COINCIDENCIA', 'AMBIGUO', 'AMBIGUO_R17',
  'CONFLICTO_R17', 'ALBARAN_YA_CONCILIADO', 'NUMERO_PROVEEDOR_DISTINTO', 'NUMERO_AUSENTE', 'NO_DEMOSTRABLE',
  'NUMERO_EXACTO_ECONOMIA_INCOMPATIBLE',
  // H5-5: versión anterior del motor (scripts 2T/2V, commit e18acf0; ver ESTADOS_MATCHING en detalle.ts).
  'EXACTO', 'ECONOMICO_UNICO'] as const;

/**
 * H5-4: etiqueta del diagnóstico sobre una COLUMNA DE TEXTO (`col`), nunca sobre una expresión jsonb. En H5-3 se
 * pasaba `cd.provenance ->> 'clase_numero'` y `'no_previsto:' || cd.provenance ->> '…'` se leía como
 * `('no_previsto:' || cd.provenance) ->> '…'` (|| y ->> tienen la misma precedencia, asociativa a la izquierda):
 * PostgreSQL convertía el literal a jsonb → 22P02 invalid input syntax for type json. Ahora el valor se extrae antes
 * como text (en el CTE) y aquí solo hay operaciones de texto, con el patrón filtrado antes de concatenar o agregar.
 * Mismo criterio que etiquetaDiagnostico (TypeScript).
 */
function SQL_ETIQUETA(col: string, etiquetas: readonly string[]): string {
  if (!/^[a-z_][a-z0-9_.]*$/.test(col)) throw new Error('SQL_ETIQUETA_COLUMNA_NO_VALIDA');
  return `case
        when ${col} is null or ${col} = '' then 'sin_valor'
        when ${col} in (${etiquetas.map((e) => `'${e}'`).join(', ')}) then lower(${col})
        when ${col} ~ '^[A-Z0-9_]{1,40}$' then 'no_previsto:'::text || ${col}
        else 'otros_no_codigo'
    end`;
}

/** Etiqueta de un valor, igual que SQL_ETIQUETA (para los tests y check_fixtures). */
export function etiquetaDiagnostico(v: string | null, etiquetas: readonly string[]): string {
  if (v === null || v === '') return 'sin_valor';
  if (etiquetas.includes(v)) return v.toLowerCase();
  if (PATRON_CODIGO_DIAGNOSTICO.test(v)) return `no_previsto:${v}`;
  return 'otros_no_codigo';
}

export const CONSULTAS = {
  documentos: {
    objetos: ['documentos_facturas', 'facturas', 'facturas_incidencias', 'normalizacion_ejecuciones', 'proveedores', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select
    d.id as documento_id, d.archivo_nombre, d.archivo_hash, d.fecha_importacion,
    d.estado_lectura, d.estado_persistencia, d.intentos_fallo_normalizacion, d.ultima_clase_fallo,
    d.ultimo_error_codigo, d.proximo_reintento_at, d.numero_paginas, d.cantidad_documentos_detectados,
    (select count(*) from public.facturas f where f.documento_id = d.id) as facturas,
    (select count(*) from public.facturas_incidencias fi
      where fi.documento_id = d.id and fi.estado = 'ABIERTA') as incidencias_documento_abiertas,
    prov.proveedor_id, p.nombre as proveedor,
    (select ${SQL_CIF_FACTURA('f')} from public.facturas f
      where f.documento_id = d.id and ${SQL_CIF_FACTURA('f')} is not null
      order by f.pagina_inicio nulls last, f.id limit 1) as proveedor_cif,
    (select f.id_proveedor_albaranes from public.facturas f
      where f.documento_id = d.id and ${SQL_ID_PROVEEDOR_R9('f.id_proveedor_albaranes')} is not null
      order by f.pagina_inicio nulls last, f.id limit 1) as id_proveedor_albaranes,
    (select coalesce(f.proveedor_literal, f.proveedor_nombre) from public.facturas f
      where f.documento_id = d.id and nullif(btrim(coalesce(f.proveedor_literal, f.proveedor_nombre)), '') is not null
      order by f.pagina_inicio nulls last, f.id limit 1) as proveedor_literal
from public.documentos_facturas d
cross join hab
left join lateral (
    select coalesce(
        (select f.proveedor_id from public.facturas f
          where f.documento_id = d.id and f.proveedor_id is not null
          order by f.pagina_inicio nulls last, f.id limit 1),
        (select ne.proveedor_id from public.normalizacion_ejecuciones ne
          where ne.documento_id = d.id and ne.proveedor_id is not null
          order by ne.created_at desc, ne.id limit 1)
    ) as proveedor_id
) prov on true
left join public.proveedores p on p.id = prov.proveedor_id
where d.farmacia = $1
order by d.fecha_importacion desc nulls last, d.id`,
  },

  facturas: {
    objetos: OBJ_FACTURA,
    porFactura: false,
    sql: `with ${HAB}
select ${SQL_FACTURA_COLUMNAS}
${SQL_FACTURA_JOINS}
where f.farmacia = $1
order by f.fecha_factura desc nulls last, f.id`,
  },

  factura_cabecera: {
    objetos: OBJ_FACTURA,
    porFactura: true,
    sql: `with ${HAB}
select ${SQL_FACTURA_COLUMNAS},
    d.archivo_ruta, d.archivo_hash, d.numero_paginas, d.estado_lectura, d.estado_persistencia,
    d.fecha_importacion,
    p.extractor_codigo as proveedor_extractor_codigo, p.nivel_confianza as proveedor_nivel_confianza,
    ne.id as normalizacion_ejecucion_id, ne.disparador as normalizacion_disparador,
    ne.estado as normalizacion_ejecucion_estado, ne.extractor_usado, ne.normalizador_version,
    ne.uso_ocr, ne.luna_modelo, ne.luna_campos, ne.tokens_total,
    ne.finalizado_at as normalizacion_finalizada_at,
    f.provenance as factura_provenance,
    f.datos_extraidos
${SQL_FACTURA_JOINS}
where f.farmacia = $1 and f.id = $2::uuid`,
  },

  factura_lineas: { objetos: OBJ_LINEAS, porFactura: true, sql: sqlLineas(true) },

  /** H5: otras facturas del mismo PDF (multifactura). */
  factura_otras_pdf: {
    objetos: ['facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB}
select f2.id as factura_id, f2.numero_factura, f2.pagina_inicio, f2.pagina_fin
from public.facturas f
join public.facturas f2 on f2.documento_id = f.documento_id and f2.id <> f.id and f2.farmacia = f.farmacia
cross join hab
where f.farmacia = $1 and f.id = $2::uuid
order by f2.pagina_inicio nulls last, f2.id`,
  },

  factura_impuestos: {
    objetos: ['facturas_impuestos', 'facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB}
select x.id, x.orden, x.concepto, x.base_imponible, x.tipo_iva, x.cuota_iva,
       x.tipo_recargo_equivalencia, x.cuota_recargo_equivalencia, x.total_tramo, x.literal
from public.facturas_impuestos x
join public.facturas f on f.id = x.factura_id
cross join hab
where f.farmacia = $1 and f.id = $2::uuid
order by x.orden, x.id`,
  },

  factura_vencimientos: { objetos: OBJ_VENCIMIENTOS, porFactura: true, sql: sqlVencimientos(true) },

  factura_albaranes_extraidos: {
    objetos: ['facturas_albaranes_extraidos', 'facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB}
select x.id, x.orden, x.numero_albaran, x.fecha_albaran, x.tipo_movimiento,
       x.importe_base, x.importe_total, x.descripcion, x.literal
from public.facturas_albaranes_extraidos x
join public.facturas f on f.id = x.factura_id
cross join hab
where f.farmacia = $1 and f.id = $2::uuid
order by x.orden, x.id`,
  },

  factura_movimientos: {
    objetos: ['facturas_movimientos', 'facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB}
select x.id, x.orden, x.categoria, x.descripcion_literal, x.sentido, x.base, x.iva,
       x.recargo_equivalencia, x.importe, x.independiente, x.conciliable_farmatic
from public.facturas_movimientos x
join public.facturas f on f.id = x.factura_id
cross join hab
where f.farmacia = $1 and f.id = $2::uuid
order by x.orden, x.id`,
  },

  factura_ajustes: {
    objetos: ['facturas_ajustes', 'facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB}
select x.id, x.orden, x.tipo_ajuste, x.descripcion, x.importe, x.incluido_en_base,
       x.incluido_en_total, x.literal
from public.facturas_ajustes x
join public.facturas f on f.id = x.factura_id
cross join hab
where f.farmacia = $1 and f.id = $2::uuid
order by x.orden, x.id`,
  },

  factura_incidencias: { objetos: OBJ_INCIDENCIAS, porFactura: true, sql: sqlIncidencias(true) },

  factura_historial: {
    objetos: ['historial_facturas', 'facturas', 'cf_configuracion'],
    porFactura: true,
    sql: `with ${HAB},
fx as (select f.id, f.documento_id from public.facturas f cross join hab where f.farmacia = $1 and f.id = $2::uuid)
select h.id as evento_id, h.documento_id, h.factura_id, h.evento, h.origen, h.actor,
       h.estado_anterior, h.estado_nuevo, h.detalle, h.created_at
from public.historial_facturas h
join fx on h.factura_id = fx.id or (h.factura_id is null and h.documento_id = fx.documento_id)
order by h.created_at, h.id`,
  },

  lineas: { objetos: OBJ_LINEAS, porFactura: false, sql: sqlLineas(false) },

  incidencias_abiertas: { objetos: OBJ_INCIDENCIAS, porFactura: false, sql: sqlIncidencias(false) },

  vencimientos: { objetos: OBJ_VENCIMIENTOS, porFactura: false, sql: sqlVencimientos(false) },

  // M56B: abonos de Dermofarm (Vencimientos y Cashflow; avisos también en Inicio).
  vencimientos_con_abonos: { objetos: OBJ_VENCIMIENTOS_CON_ABONOS, porFactura: false, sql: SQL_VENCIMIENTOS_CON_ABONOS },
  abonos_aplicacion: { objetos: ['cf_abonos_aplicacion', 'facturas', 'cf_configuracion'], porFactura: false, sql: SQL_ABONOS_APLICACION },
  abonos_pendientes: { objetos: ['cf_abonos_aplicacion_pendiente', 'facturas', 'cf_configuracion'], porFactura: false, sql: SQL_ABONOS_PENDIENTES },
  abonos_avisos: { objetos: ['cf_abonos_avisos', 'facturas', 'cf_configuracion'], porFactura: false, sql: SQL_ABONOS_AVISOS },

  // M55-web: banco F2 (Vencimientos y, a través de ella, Cashflow).
  banco_pagos_vencimiento: { objetos: ['cf_banco_pagos_vencimiento', 'cf_configuracion'], porFactura: false, sql: SQL_BANCO_PAGOS_VENCIMIENTO, bancoF2: true },
  banco_recibos: { objetos: ['cf_banco_recibos', 'cf_configuracion'], porFactura: false, sql: SQL_BANCO_RECIBOS, bancoF2: true },
  banco_ultimo_extracto: { objetos: ['cf_banco_ultimo_extracto', 'cf_configuracion'], porFactura: false, sql: SQL_BANCO_ULTIMO_EXTRACTO, bancoF2: true },
  banco_excepciones: { objetos: ['cf_banco_excepciones', 'cf_configuracion'], porFactura: false, sql: SQL_BANCO_EXCEPCIONES, bancoF2: true },
  banco_sin_casar: { objetos: ['cf_banco_movimientos_sin_casar', 'cf_configuracion'], porFactura: false, sql: SQL_BANCO_SIN_CASAR, bancoF2: true },

  proveedores: {
    objetos: ['proveedores', 'proveedores_alias', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select p.id, p.codigo, p.nombre, p.farmatic_id_proveedor, p.extractor_codigo, p.nivel_confianza, p.activo,
       coalesce((select array_agg(pa.alias order by pa.alias)
                   from public.proveedores_alias pa where pa.proveedor_id = p.id), '{}'::text[]) as alias
from public.proveedores p
cross join hab
order by p.nombre, p.id`,
  },

  configuracion: {
    objetos: ['cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select c.farmacias_habilitadas, c.normalizacion_automatica, c.conciliacion_automatica, c.luna_habilitada,
       c.tolerancia_conciliacion, c.conciliacion_tolerancia_suelo, c.conciliacion_tolerancia_por_albaran,
       c.conciliacion_tolerancia_tope, c.normalizacion_max_intentos,
       c.normalizacion_backoff::text[] as normalizacion_backoff,
       c.conciliacion_max_intentos,
       c.conciliacion_backoff::text[] as conciliacion_backoff,
       c.conciliacion_r20,
       c.updated_at
from public.cf_configuracion c
cross join hab
where c.id`,
  },

  luna_mes: {
    objetos: ['normalizacion_ejecuciones', 'documentos_facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select count(*) filter (where ne.uso_luna) as ejecuciones_luna,
       sum(ne.coste_luna) filter (where ne.uso_luna) as coste_luna
from public.normalizacion_ejecuciones ne
join public.documentos_facturas d on d.id = ne.documento_id
cross join hab
where d.farmacia = $1 and ne.created_at >= date_trunc('month', now())`,
  },

  /**
   * H8 (migración 36): la noche automática más reciente (una fila por noche, `fecha`) y su lista `para_revisar` (jsonb).
   * Los elementos se filtran a PIO en construirRevisarNoche (factura o documento de PIO); el resto no se muestra.
   */
  noche_revisar: {
    objetos: ['cf_noches_automaticas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select n.fecha::text as fecha, n.para_revisar
from public.cf_noches_automaticas n
cross join hab
order by n.fecha desc
limit 1`,
  },

  /**
   * H8, pestaña «Sin factura»: albaranes de Farmatic de PIO que ninguna conciliación vigente ha reservado.
   * H8-3: agregado en SQL; nada depende de cuántos albaranes haya:
   *  - una fila por (grupo, proveedor) con recuento, importe, sin importe, última fecha y `desde` (clase = grupo de
   *    GRUPOS_SIN_FACTURA, asignado en el `case` de g);
   *  - DETALLE_ALERTA: los LIMITE_DETALLE_ALERTA albaranes en alerta más antiguos de cada proveedor (solo detalle);
   *    H8-5: lo mismo en cada grupo de CLASE_DETALLE_SIN_FACTURA (DETALLE_SIN_DESDE, DETALLE_LEIDO, DETALLE_SIN_LECTOR,
   *    DETALLE_SIN_PROVEEDOR, DETALLE_TRASPASO), por (grupo, proveedor), los sin fecha al final;
   *  - TOTAL: recuento e importe de todos los albaranes no reservados, contado directamente sobre a0 (sin grupos), para
   *    que construirSinFactura compruebe que los grupos suman el total (falla cerrado si no).
   * Proveedor con lector: mismo id R9, ECO360 154 = Alliance 2.
   */
  albaranes_sin_factura: {
    objetos: ['albaranes', 'albaranes_cambios', 'conciliacion_albaranes_reservados', 'conciliaciones', 'facturas', 'facturas_albaranes_extraidos', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
${CTE_SIN_FACTURA}
select g.grupo as clase, g.idp, null::bigint as id_contador, null::text as numero_albaran, min(g.proveedor)::text as proveedor,
       max(g.fecha)::text as fecha, sum(g.importe_puc)::numeric as importe, count(*)::bigint as albaranes,
       count(*) filter (where g.importe_puc is null)::bigint as sin_importe, min(g.desde)::text as desde,
       g.tipo_bloque::text as tipo_bloque
  from g
 group by g.grupo, g.idp, g.tipo_bloque
union all
select (case d.grupo ${Object.entries(CLASE_DETALLE_SIN_FACTURA).map(([g, c]) => `when '${g}' then '${c}'`).join(' ')} end)::text,
       d.idp, d.id_contador::bigint, d.numero_albaran::text, d.proveedor::text, d.fecha::text,
       d.importe_puc::numeric, 1::bigint, (d.importe_puc is null)::int::bigint, d.desde::text, d.tipo_bloque::text
  from (select g.*, row_number() over (partition by g.grupo, g.idp, g.tipo_bloque order by g.fecha nulls last, g.id_contador) as orden_detalle
          from g where g.grupo in (${Object.keys(CLASE_DETALLE_SIN_FACTURA).map((g) => `'${g}'`).join(', ')})) d
 where d.orden_detalle <= ${Number(LIMITE_DETALLE_ALERTA)}
union all
select 'TOTAL', null, null, null, null, null, sum(a0.importe_puc)::numeric, count(*)::bigint,
       count(*) filter (where a0.importe_puc is null)::bigint, null, null
  from a0
order by 1, 2, 11, 6`,
  },

  alertas_albaran_no_en_farmatic: {
    objetos: ['albaranes_cambios', 'conciliacion_albaranes_reservados', 'facturas', 'proveedores', 'albaranes', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
ult as (
    select distinct on (c.id_contador)
           c.id, c.farmacia, c.id_contador, c.valor_nuevo, c.motivo, c.detectado_at, c.origen
      from public.albaranes_cambios c
      cross join hab
     where c.farmacia = $1 and c.campo = 'presencia'
     order by c.id_contador, c.id desc
)
select ult.id as cambio_id, ult.id_contador, ult.motivo, ult.detectado_at, ult.origen,
       a.numero_albaran, a.id_proveedor, a.proveedor, a.fecha, a.importe_puc,
       r.factura_id, r.conciliacion_id, f.numero_factura,
       coalesce(p.nombre, f.proveedor_literal, f.proveedor_nombre) as proveedor_factura
from ult
join public.conciliacion_albaranes_reservados r
  on r.albaran_farmacia = ult.farmacia and r.albaran_id_contador = ult.id_contador
join public.facturas f on f.id = r.factura_id and f.farmacia = $1
left join public.proveedores p on p.id = f.proveedor_id
left join public.albaranes a on a.farmacia = ult.farmacia and a.id_contador = ult.id_contador
where ult.valor_nuevo = 'AUSENTE'
order by ult.detectado_at desc, ult.id_contador`,
  },

  /**
   * Candidatos a duplicado en Farmatic (regla B validada por Pío): mismo proveedor (R9) y mismo número
   * ignorando la letra final (08C66676 = 08C66676A). La tercera condición, mismo importe, la aplica
   * construirAlertas sobre `detalle` (gruposDuplicadoFarmatic), que además revalida las otras dos.
   * Sin proveedor comparable no hay "mismo proveedor": esos albaranes no son candidatos.
   */
  alertas_duplicado_farmatic: {
    objetos: ['albaranes', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
a as (
    select a.id_contador, a.numero_albaran, a.id_proveedor, a.proveedor, a.fecha, a.importe_puc,
           ${SQL_ID_PROVEEDOR_R9('a.id_proveedor')} as id_proveedor_comparable,
           regexp_replace(upper(btrim(a.numero_albaran)), '[A-Z]$', '') as numero_base
      from public.albaranes a
      cross join hab
     where a.farmacia = $1 and nullif(btrim(a.numero_albaran), '') is not null
)
select a.id_proveedor_comparable, a.numero_base,
       count(*) as albaranes,
       max(a.fecha) as fecha_max,
       json_agg(json_build_object(
           'id_contador', a.id_contador, 'numero_albaran', a.numero_albaran,
           'id_proveedor', a.id_proveedor, 'proveedor', a.proveedor,
           'fecha', a.fecha, 'importe_puc', a.importe_puc
       ) order by a.id_contador) as detalle
from a
where a.id_proveedor_comparable is not null
group by a.id_proveedor_comparable, a.numero_base
having count(*) > 1
order by max(a.fecha) desc nulls last, a.numero_base
limit 200`,
  },

  alertas_correcciones_aprobadas: {
    objetos: ['albaranes_aprobaciones', 'albaranes_aprobaciones_aplicadas', 'albaranes', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select ap.id as aprobacion_id, ap.id_contador, ap.motivo, ap.cambio, ap.aprobado_por, ap.aprobado_at,
       ap.referencia, apl.aplicada_at, apl.valores_anteriores, apl.valores_nuevos,
       a.numero_albaran, a.proveedor, a.fecha
from public.albaranes_aprobaciones ap
cross join hab
left join public.albaranes_aprobaciones_aplicadas apl on apl.aprobacion_id = ap.id
left join public.albaranes a on a.farmacia = ap.farmacia and a.id_contador = ap.id_contador
where ap.farmacia = $1
order by ap.aprobado_at desc, ap.id desc
limit 100`,
  },
} satisfies Record<string, Consulta>;

export type NombreConsulta = keyof typeof CONSULTAS;
export type Filas = Partial<Record<NombreConsulta, Fila[]>>;

/** M55-web: consultas de las vistas del banco F2 (las de bancoF2: true), en el orden del contrato. */
export const CONSULTAS_BANCO_F2 = (Object.keys(CONSULTAS) as NombreConsulta[]).filter((n) => (CONSULTAS[n] as Consulta).bancoF2 === true);
export function esConsultaBancoF2(n: NombreConsulta): boolean {
  return (CONSULTAS[n] as Consulta).bancoF2 === true;
}
/**
 * M55-web (contrato, hasta la ventana): el único error que se tolera en una consulta del banco F2 es el 42P01 (la
 * relación no existe). Se reconoce solo por su SQLSTATE, nunca por el texto del mensaje (corrección de Pío del
 * 30/12/2026: el idioma no está garantizado). La vista afectada es la de la consulta que se acaba de lanzar (cada
 * consulta del banco lee una sola de las 5 vistas, más cf_configuracion, que existe siempre). 42501 (sin permiso) y
 * cualquier otro error: no. Se retira con el primer commit de la web tras la ventana.
 */
export function esBancoNoDesplegado(e: unknown): boolean {
  return (e as { code?: unknown } | null)?.code === '42P01';
}
/** M55-web: la consulta del banco F2 no se pudo leer porque sus vistas aún no existen (esBancoNoDesplegado). */
export class ErrorBancoNoDesplegado extends Error {
  readonly consulta: NombreConsulta;
  constructor(consulta: NombreConsulta) {
    super(`BANCO_F2_NO_DESPLEGADO: ${consulta}`);
    this.consulta = consulta;
  }
}

/**
 * H7-VENC-1: etiquetas fijas de tipo para el SQL del diagnóstico de vencimientos. Copia de CATEGORIAS_TIPO_DOCUMENTAL
 * (declarada más abajo: aquí no se puede usar al cargar el módulo); un test comprueba que son iguales.
 */
export const ETIQUETAS_TIPO_SQL = ['factura', 'factura_duplicado', 'abono', 'factura_rectificativa', 'otro', 'vacio_o_null', 'otros_valores'] as const;

/**
 * Consultas exclusivas de check:real (no forman parte de ningún bloque). Solo devuelven recuentos o,
 * en `factura_reciente`, el id que el adaptador usa internamente para probar las consultas por factura
 * (nunca se imprime).
 */
export const CONSULTAS_CHECK = {
  /** Factura PIO más reciente (mismo orden que el listado de facturas). */
  factura_reciente: {
    objetos: ['facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select f.id as factura_id
from public.facturas f
cross join hab
where f.farmacia = $1
order by f.fecha_factura desc nulls last, f.id
limit 1`,
  },
  /** Diagnóstico del bloque proveedores: solo recuentos. */
  diagnostico_proveedores: {
    objetos: ['facturas', 'proveedores', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select count(*) as facturas,
       count(*) filter (where f.proveedor_id is null) as facturas_sin_proveedor_id,
       count(distinct f.proveedor_id) as grupos_proveedor_id,
       count(distinct lower(btrim(coalesce(f.proveedor_literal, f.proveedor_nombre))))
           filter (where f.proveedor_id is null) as literales_distintos_sin_proveedor_id,
       (select count(*) from public.proveedores) as proveedores_catalogo,
       count(*) filter (where ${SQL_CIF_NORMALIZADO('f.proveedor_cif')} is not null) as facturas_cif_columna,
       count(*) filter (where ${SQL_CIF_NORMALIZADO(`f.datos_extraidos ${SQL_NIF_DOCUMENTAL}`)} is not null) as facturas_cif_datos_extraidos,
       count(distinct ${SQL_CIF_FACTURA('f')}) as cif_distintos,
       count(*) filter (where ${SQL_CIF_FACTURA('f')} is null) as facturas_sin_cif,
       count(*) filter (where ${SQL_CIF_FACTURA('f')} is null
                          and ${SQL_ID_PROVEEDOR_R9('f.id_proveedor_albaranes')} is not null) as facturas_sin_cif_con_id_r9
from public.facturas f
cross join hab
where f.farmacia = $1`,
  },
  /**
   * H4c-2: facturas por tipo documental (datos_extraidos.tipo_documento.valor) en etiquetas fijas
   * (CATEGORIAS_TIPO_DOCUMENTAL). Solo recuentos: un valor no previsto cuenta en otros_valores y nunca se muestra.
   */
  diagnostico_tipo_documento: {
    objetos: ['facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
c as (
    select ${SQL_CATEGORIA_TIPO_DOCUMENTAL('f')} as categoria
      from public.facturas f
      cross join hab
     where f.farmacia = $1
)
select count(*) as facturas,
       count(*) filter (where c.categoria = 'factura') as factura,
       count(*) filter (where c.categoria = 'factura_duplicado') as factura_duplicado,
       count(*) filter (where c.categoria = 'abono') as abono,
       count(*) filter (where c.categoria = 'factura_rectificativa') as factura_rectificativa,
       count(*) filter (where c.categoria = 'otro') as otro,
       count(*) filter (where c.categoria = 'vacio_o_null') as vacio_o_null,
       count(*) filter (where c.categoria = 'otros_valores') as otros_valores
from c`,
  },
  /**
   * H4d-3: casos de sentido por origen (solo recuentos). vencimiento_regla = vencimientos con sentido NO_DOCUMENTADO
   * (grupo 4 de Inicio); las otras dos, incidencias abiertas no INFO del motor (nivel 7 de Inicio).
   */
  diagnostico_sentido: {
    objetos: ['facturas_vencimientos', 'facturas', 'facturas_incidencias', 'documentos_facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
inc as (
    select fi.codigo
      from public.facturas_incidencias fi
      cross join hab
      left join public.facturas f on f.id = fi.factura_id
      left join public.documentos_facturas d on d.id = fi.documento_id
     where coalesce(f.farmacia, d.farmacia) = $1 and fi.estado = 'ABIERTA' and fi.severidad is distinct from 'INFO'
)
select (select count(*) from public.facturas_vencimientos v
          join public.facturas f on f.id = v.factura_id
         cross join hab
         where f.farmacia = $1 and ${SQL_SENTIDO('f')} = 'NO_DOCUMENTADO') as vencimiento_regla,
       (select count(*) from inc where inc.codigo = 'SENTIDO_NO_DOCUMENTADO') as incidencia_sentido_no_documentado,
       (select count(*) from inc where inc.codigo = 'SENTIDO_NO_ETIQUETADO_DOCUMENTALMENTE') as incidencia_sentido_no_etiquetado`,
  },
  /** H4c, diagnóstico del mapa de documentos: PDF sin factura y campo de proveedor disponible (solo recuentos). */
  diagnostico_documentos: {
    objetos: ['documentos_facturas', 'facturas', 'normalizacion_ejecuciones', 'proveedores', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
d as (
    select d.id,
           (select count(*) from public.facturas f where f.documento_id = d.id) as facturas,
           (select ne.proveedor_id from public.normalizacion_ejecuciones ne
             where ne.documento_id = d.id and ne.proveedor_id is not null
             order by ne.created_at desc, ne.id limit 1) as ne_proveedor_id
      from public.documentos_facturas d
      cross join hab
     where d.farmacia = $1
)
select count(*) as pdf,
       count(*) filter (where d.facturas = 0) as pdf_sin_factura,
       count(*) filter (where d.facturas = 0 and d.ne_proveedor_id is not null) as pdf_sin_factura_con_proveedor_id,
       count(*) filter (where d.facturas = 0
                          and exists (select 1 from public.proveedores p where p.id = d.ne_proveedor_id)) as pdf_sin_factura_con_proveedor_catalogo,
       count(*) filter (where d.facturas = 0 and d.ne_proveedor_id is null) as pdf_sin_factura_sin_proveedor
from d`,
  },
  /**
   * H4b, diagnóstico de vencimientos: solo recuentos. `nulls_por_grupo_cif` es la lista de recuentos de
   * vencimientos con importe null por grupo de CIF (de mayor a menor), sin CIF ni nombres.
   */
  diagnostico_vencimientos: {
    objetos: ['facturas_vencimientos', 'facturas', 'facturas_incidencias', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
v as (
    select v.importe, v.fecha_vencimiento, f.id as factura_id, ${SQL_CIF_FACTURA('f')} as cif,
           f.tipo_documento, nullif(btrim(f.datos_extraidos #>> '{tipo_documento,valor}'), '') as tipo_documental,
           ${SQL_SENTIDO('f')} as sentido,
           ${SQL_CATEGORIA_TIPO('upper(btrim(f.tipo_documento))')} as cat_columna,
           ${SQL_CATEGORIA_TIPO_DOCUMENTAL('f')} as cat_documental,
           exists (select 1 from public.facturas_incidencias fi
                    where fi.factura_id = f.id and fi.codigo = 'IMPORTE_VENCIMIENTO_NO_DOCUMENTADO') as con_incidencia
      from public.facturas_vencimientos v
      join public.facturas f on f.id = v.factura_id
      cross join hab
     where f.farmacia = $1
)
select count(*) as vencimientos,
       count(*) filter (where v.importe is null) as vencimientos_importe_null,
       count(*) filter (where v.importe is null and v.con_incidencia) as vencimientos_null_con_incidencia,
       count(*) filter (where v.importe is null and not v.con_incidencia) as vencimientos_null_sin_incidencia,
       count(distinct v.factura_id) filter (where v.con_incidencia) as facturas_con_incidencia,
       (select count(*) from public.facturas_incidencias fi
          join public.facturas f2 on f2.id = fi.factura_id
         where f2.farmacia = $1 and fi.codigo = 'IMPORTE_VENCIMIENTO_NO_DOCUMENTADO') as incidencias_importe_vencimiento,
       count(*) filter (where v.importe is null and v.cif is null) as vencimientos_null_sin_cif,
       count(*) filter (where v.tipo_documento is null) as vencimientos_tipo_documento_null,
       count(*) filter (where v.tipo_documental is null) as vencimientos_tipo_documental_null,
       count(*) filter (where v.tipo_documento = 'OTRO') as vencimientos_tipo_otro,
       count(*) filter (where v.sentido = 'NO_DOCUMENTADO') as vencimientos_sentido_no_documentado,
       -- H6-3: cargos con importe negativo (fuera de los totales de Vencimientos) y abonos vencidos / no vencidos / sin fecha.
       count(*) filter (where v.sentido = 'CARGO' and v.importe < 0) as vencimientos_cargo_importe_negativo,
       count(*) filter (where v.sentido = 'ABONO') as vencimientos_abono,
       count(*) filter (where v.sentido = 'ABONO' and v.fecha_vencimiento < current_date) as vencimientos_abono_vencidos,
       count(*) filter (where v.sentido = 'ABONO' and v.fecha_vencimiento >= current_date) as vencimientos_abono_no_vencidos,
       count(*) filter (where v.sentido = 'ABONO' and v.fecha_vencimiento is null) as vencimientos_abono_sin_fecha,
       -- H7-VENC-1: vencimientos futuros (fecha >= hoy) por tipo de la columna y del documento (etiquetas fijas), su
       -- sentido no documentado y los que la columna da como factura de cargo pero el documento no (solo recuentos).
       count(*) filter (where v.fecha_vencimiento >= current_date) as vencimientos_futuros,
       ${ETIQUETAS_TIPO_SQL.map((t) => `count(*) filter (where v.fecha_vencimiento >= current_date and v.cat_columna = '${t}') as vencimientos_futuros_col_${t},
       count(*) filter (where v.fecha_vencimiento >= current_date and v.cat_documental = '${t}') as vencimientos_futuros_ext_${t},`).join('\n       ')}
       count(*) filter (where v.fecha_vencimiento >= current_date and v.sentido = 'NO_DOCUMENTADO') as vencimientos_futuros_sentido_no_documentado,
       count(*) filter (where v.fecha_vencimiento >= current_date and v.cat_columna in ('factura', 'factura_duplicado')
                          and v.sentido <> 'CARGO') as vencimientos_futuros_col_cargo_doc_no_cargo,
       (select coalesce(json_agg(g.n order by g.n desc), '[]'::json)
          from (select count(*) as n from v v2 where v2.importe is null and v2.cif is not null group by v2.cif) g) as nulls_por_grupo_cif
from v`,
  },
  /**
   * H4b, par 08C66676 / 08C66676A (regla B). Las filas no salen del adaptador: resumenPar08C66676 solo
   * devuelve sí/no, recuentos y nombres de columna.
   */
  /**
   * H5-2/H5-3: líneas de conciliación vigentes por clase_numero y por estado_matching (provenance). Etiquetas fijas
   * (ETIQUETAS_*), 'sin_valor', 'no_previsto:<CÓDIGO>' (solo valores ^[A-Z0-9_]{1,40}$) u 'otros_no_codigo', y recuentos.
   */
  diagnostico_casado: {
    objetos: ['conciliacion_detalles', 'conciliaciones', 'facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
v as (
    -- Operadores jsonb solo sobre la columna jsonb provenance; el resultado (->>) ya es text.
    select (cd.provenance ->> 'clase_numero')::text as clase_raw,
           (cd.provenance ->> 'estado_matching')::text as estado_raw
      from public.conciliacion_detalles cd
      join public.conciliaciones c on c.id = cd.conciliacion_id and c.es_actual
      join public.facturas f on f.id = c.factura_id
      cross join hab
     where f.farmacia = $1
),
l as (
    select ${SQL_ETIQUETA('v.clase_raw', ETIQUETAS_CLASE_NUMERO)} as clase,
           ${SQL_ETIQUETA('v.estado_raw', ETIQUETAS_ESTADO_MATCHING)} as estado
      from v
)
select 'clase_numero' as eje, l.clase as etiqueta, count(*) as n from l group by l.clase
union all
select 'estado_matching' as eje, l.estado as etiqueta, count(*) as n from l group by l.estado`,
  },
  /**
   * H5-7: líneas de conciliación vigentes por estado de LÍNEA (conciliacion_detalles.estado, columna text que desde la
   * migración 30 es el estado de cada línea) y líneas con diferencia null. Solo recuentos; un valor no previsto suma en
   * otros_valores y nunca se muestra.
   */
  diagnostico_estado_linea: {
    objetos: ['conciliacion_detalles', 'conciliaciones', 'facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
v as (
    select cd.estado::text as estado, cd.diferencia
      from public.conciliacion_detalles cd
      join public.conciliaciones c on c.id = cd.conciliacion_id and c.es_actual
      join public.facturas f on f.id = c.factura_id
      cross join hab
     where f.farmacia = $1
)
select count(*) as lineas,
       count(*) filter (where v.estado = 'COINCIDE') as coincide,
       count(*) filter (where v.estado = 'DIFERENCIA') as diferencia,
       count(*) filter (where v.estado = 'NO_EVALUABLE') as no_evaluable,
       count(*) filter (where v.estado is null or btrim(v.estado) = '') as sin_valor,
       count(*) filter (where v.estado is not null and btrim(v.estado) <> ''
                          and v.estado not in ('COINCIDE', 'DIFERENCIA', 'NO_EVALUABLE')) as otros_valores,
       count(*) filter (where v.diferencia is null) as diferencia_null
from v`,
  },
  /**
   * H8: «para revisar» de la última noche, solo recuentos: si hay noche, si la lista no es un array, elementos totales,
   * por tipo (de PIO: factura o documento de PIO), otros tipos y fuera de PIO. Nunca fechas, ids ni valores.
   */
  diagnostico_noche: {
    objetos: ['cf_noches_automaticas', 'facturas', 'documentos_facturas', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
ult as (
    select n.para_revisar
      from public.cf_noches_automaticas n
      cross join hab
     order by n.fecha desc
     limit 1
),
e as (
    select x.value as el, (x.value ->> 'tipo')::text as tipo
      from ult
      cross join lateral jsonb_array_elements(
          case when jsonb_typeof(ult.para_revisar) = 'array' then ult.para_revisar else '[]'::jsonb end) x
),
p as (
    select e.tipo,
           (exists (select 1 from public.facturas f where f.farmacia = $1 and f.id::text = e.el ->> 'factura_id')
            or exists (select 1 from public.documentos_facturas d where d.farmacia = $1 and d.id::text = e.el ->> 'documento_id')) as pio
      from e
)
select (select count(*) from ult) as noches,
       (select count(*) from ult where coalesce(jsonb_typeof(ult.para_revisar), 'null') <> 'array') as lista_no_valida,
       count(*) as elementos,
       count(*) filter (where p.pio and p.tipo = 'DIFERENCIA') as diferencia,
       count(*) filter (where p.pio and p.tipo = 'NO_ALLIANCE') as no_alliance,
       count(*) filter (where p.pio and p.tipo = 'R18_PENDIENTE') as r18_pendiente,
       count(*) filter (where p.pio and p.tipo = 'DEFECTO') as defecto,
       count(*) filter (where p.pio and (p.tipo is null
                          or p.tipo not in ('DIFERENCIA', 'NO_ALLIANCE', 'R18_PENDIENTE', 'DEFECTO'))) as otros_tipos,
       count(*) filter (where not p.pio) as fuera_de_pio
from p`,
  },
  /**
   * H8: «Sin factura», solo recuentos. H8-3: el total se cuenta directamente sobre a0 y cada grupo de GRUPOS_SIN_FACTURA
   * sobre g (mismo `case` que la pestaña); resumenSinFactura exige que los grupos sumen el total. El plazo es
   * DIAS_ALERTA_SIN_FACTURA (entero fijo del código).
   */
  diagnostico_sin_factura: {
    objetos: ['albaranes', 'albaranes_cambios', 'conciliacion_albaranes_reservados', 'conciliaciones', 'facturas', 'facturas_albaranes_extraidos', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB},
${CTE_SIN_FACTURA}
select (select count(*) from a0) as total,
${GRUPOS_SIN_FACTURA.map((gr) => `       count(*) filter (where g.grupo = '${gr}') as ${COLUMNA_DIAGNOSTICO_GRUPO[gr]},`).join('\n')}
       count(distinct g.idp) filter (where g.grupo in (${GRUPOS_SIN_FACTURA.filter((gr) => gr.startsWith('AUTO_')).map((gr) => `'${gr}'`).join(', ')})) as proveedores_con_conciliacion,
       count(distinct g.idp) filter (where g.grupo in ('LEIDO', 'LEIDO_ANTERIOR')) as proveedores_leido_sin_conciliacion,
       count(distinct g.idp) filter (where g.grupo = 'SIN_LECTOR') as proveedores_sin_lector,
       count(distinct g.idp) filter (where g.grupo = 'AUTO_SIN_DESDE') as proveedores_con_conciliacion_sin_desde,
       count(distinct coalesce(g.idp, '')) filter (where g.grupo = 'TRASPASO') as proveedores_traspaso,
${TIPOS_ABONO_EN_BLOQUE.map((t) => `       count(*) filter (where g.grupo = 'DEVOLUCION_BLOQUE' and g.tipo_bloque = '${t}') as ${COLUMNA_DIAGNOSTICO_ABONO_EN_BLOQUE[t]},`).join('\n')}
       count(*) filter (where g.discrepancia_bloque) as devoluciones_bloque_discrepancia
from g`,
  },
  diagnostico_par_08c66676: {
    objetos: ['albaranes', 'cf_configuracion'],
    porFactura: false,
    sql: `with ${HAB}
select a.*, upper(btrim(a.numero_albaran)) as numero_par_diagnostico
from public.albaranes a
cross join hab
where a.farmacia = $1 and upper(btrim(a.numero_albaran)) in ('08C66676', '08C66676A')
order by a.id_contador`,
  },
} satisfies Record<string, Consulta>;

export type ValorDiagnostico = number | boolean | number[] | string[];

/**
 * Recuentos del diagnóstico de casado; todas las etiquetas fijas presentes (0 incluido). H5-3: los valores no previstos
 * salen como `<eje>.no_previsto.<CÓDIGO>` solo si el código cumple PATRON_CODIGO_DIAGNOSTICO (se revalida aquí aunque el
 * SQL ya lo filtra) y no es una etiqueta fija; cualquier otra etiqueta hace fallar el diagnóstico (falla cerrado).
 */
export function resumenCasado(filasDiag: Fila[]): Record<string, number> {
  const out: Record<string, number> = {};
  const ejes = { clase_numero: ETIQUETAS_CLASE_NUMERO, estado_matching: ETIQUETAS_ESTADO_MATCHING } as const;
  for (const [eje, etiquetas] of Object.entries(ejes)) {
    for (const e of [...etiquetas.map((x) => x.toLowerCase()), 'sin_valor', 'otros_no_codigo']) out[`${eje}.${e}`] = 0;
  }
  for (const r of filasDiag) {
    const eje = texto(r.eje);
    const etiqueta = texto(r.etiqueta) ?? '';
    let k = `${eje}.${etiqueta}`;
    if (etiqueta.startsWith('no_previsto:') && (eje === 'clase_numero' || eje === 'estado_matching')) {
      const codigo = etiqueta.slice('no_previsto:'.length);
      if (!PATRON_CODIGO_DIAGNOSTICO.test(codigo) || (ejes[eje] as readonly string[]).includes(codigo)) throw new Error('DIAGNOSTICO_ETIQUETA_NO_PREVISTA');
      k = `${eje}.no_previsto.${codigo}`;
      out[k] = out[k] ?? 0;
    }
    if (!Object.hasOwn(out, k)) throw new Error('DIAGNOSTICO_ETIQUETA_NO_PREVISTA');
    // H5-4: recuento obligatorio (Number(null) sería 0 y ocultaría un error).
    if (typeof r.n !== 'number' && typeof r.n !== 'string' && typeof r.n !== 'bigint') throw new Error('DIAGNOSTICO_NO_ES_RECUENTO: casado');
    if (typeof r.n === 'string' && !/^[0-9]+$/.test(r.n)) throw new Error('DIAGNOSTICO_NO_ES_RECUENTO: casado');
    const n = Number(r.n);
    if (!Number.isSafeInteger(n) || n < 0) throw new Error('DIAGNOSTICO_NO_ES_RECUENTO: casado');
    out[k] += n;
  }
  return out;
}

/** Duplicados en Farmatic: candidatos (mismo proveedor R9 + número sin letra final) y tras el filtro de importe. */
export function resumenDuplicados(filasCandidatos: Fila[]): Record<string, ValorDiagnostico> {
  let albaranes = 0;
  let grupos = 0;
  for (const r of filasCandidatos) {
    const det = (Array.isArray(r.detalle) ? (r.detalle as Fila[]) : []).map((d) => ({
      id_contador: entero(d.id_contador), numero_albaran: texto(d.numero_albaran), id_proveedor: texto(d.id_proveedor),
      proveedor: null, fecha: null, importe_puc: importe(d.importe_puc),
    }));
    albaranes += det.length;
    grupos += gruposDuplicadoFarmatic(det).length;
  }
  return {
    candidatos: filasCandidatos.length,
    albaranes_candidatos: albaranes,
    tras_filtro_importe: grupos,
    limite_200_alcanzado: filasCandidatos.length >= 200,
  };
}

/**
 * Par 08C66676 / 08C66676A. `columnasImporte`: columnas numéricas de albaranes (las da el adaptador por el tipo).
 * Solo sí/no, recuentos y nombres de columna.
 */
export function resumenPar08C66676(filasPar: Fila[], columnasImporte: string[]): Record<string, ValorDiagnostico> {
  const a = filasPar.filter((r) => r.numero_par_diagnostico === '08C66676');
  const b = filasPar.filter((r) => r.numero_par_diagnostico === '08C66676A');
  const out: Record<string, ValorDiagnostico> = {
    filas_08C66676: a.length,
    filas_08C66676A: b.length,
    existen_ambos: a.length > 0 && b.length > 0,
  };
  if (a.length !== 1 || b.length !== 1) return { ...out, comparable_uno_a_uno: false };
  const [x, y] = [a[0], b[0]];
  const prov = (v: unknown) => idProveedorR9(texto(v));
  const igual = (c: string) => {
    const [p, q] = [importe(x[c]), importe(y[c])];
    return p !== null && q !== null && p === q;
  };
  return {
    ...out,
    comparable_uno_a_uno: true,
    mismo_proveedor_r9: prov(x.id_proveedor) !== null && prov(x.id_proveedor) === prov(y.id_proveedor),
    mismo_importe_puc: igual('importe_puc'),
    otras_columnas_importe_coinciden: columnasImporte.filter((c) => c !== 'importe_puc' && igual(c)).sort(),
  };
}
export type NombreConsultaCheck = keyof typeof CONSULTAS_CHECK;

const ALERTAS: NombreConsulta[] = ['alertas_albaran_no_en_farmatic', 'alertas_duplicado_farmatic', 'alertas_correcciones_aprobadas'];

/** Consultas que necesita cada bloque. */
export const CONSULTAS_POR_BLOQUE: Record<Bloque, NombreConsulta[]> = {
  // H8: + noche_revisar (recuento y enlace de «para revisar» de la noche automática).
  // M56B: + abonos_avisos (avisos «abono reasignado» de Dermofarm).
  inicio: ['documentos', 'facturas', 'vencimientos', 'incidencias_abiertas', 'luna_mes', ...ALERTAS, 'noche_revisar', 'abonos_avisos'],
  // H5: + vencimientos (próximo y "+N") e incidencias abiertas (insignia "posible duplicado").
  facturas: ['facturas', 'documentos', 'vencimientos', 'incidencias_abiertas'],
  facturaDetalle: ['factura_cabecera', 'factura_lineas', 'factura_impuestos', 'factura_vencimientos',
    'factura_albaranes_extraidos', 'factura_movimientos', 'factura_ajustes', 'factura_incidencias', 'factura_historial',
    'factura_otras_pdf'],
  // H8: + documentos (elementos DEFECTO de la noche) y noche_revisar.
  // H8 (pantalla Conciliación): + vencimientos (próximo vencimiento, «se cobra el») y albaranes sin factura.
  conciliacionBandeja: ['facturas', 'lineas', ...ALERTAS, 'documentos', 'noche_revisar', 'vencimientos', 'albaranes_sin_factura'],
  // M56B: cf_vencimientos_con_abonos (con las filas de los abonos de Dermofarm), su neto del motor, los que no restan y
  // los avisos de reasignación.
  vencimientos: ['vencimientos_con_abonos', 'abonos_aplicacion', 'abonos_pendientes', 'abonos_avisos',
    // M55-web: banco F2.
    'banco_pagos_vencimiento', 'banco_recibos', 'banco_ultimo_extracto', 'banco_excepciones', 'banco_sin_casar'],
  // H4b: agrupación por CIF; el catálogo `proveedores` no interviene (vacío en producción).
  proveedores: ['facturas', 'documentos'],
  configuracion: ['configuracion'],
};

/** Objetos de BD que usa cada bloque (para el informe y para check_fixtures). */
export function objetosPorBloque(bloque: Bloque): string[] {
  const s = new Set<string>();
  for (const n of CONSULTAS_POR_BLOQUE[bloque]) for (const o of CONSULTAS[n].objetos) s.add(o);
  return [...s].sort();
}

// ---------------------------------------------------------------------------
// Conversión de valores (pg devuelve numeric/int8/fechas como texto en el adaptador REAL)
// ---------------------------------------------------------------------------

export function importe(v: unknown): Importe {
  if (v === null || v === undefined) return null;
  const n = typeof v === 'number' ? v : Number(v);
  if (!Number.isFinite(n)) throw new Error(`IMPORTE_NO_NUMERICO: ${String(v)}`);
  return n;
}
function entero(v: unknown): number | null {
  if (v === null || v === undefined) return null;
  const n = typeof v === 'number' ? v : Number(v);
  if (!Number.isSafeInteger(n)) throw new Error(`ENTERO_NO_VALIDO: ${String(v)}`);
  return n;
}
/** Contadores (count(*)): nunca null. */
function cuenta(v: unknown): number {
  return entero(v) ?? 0;
}
function texto(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  if (v instanceof Date) return v.toISOString();
  return String(v);
}
function textoReq(v: unknown, campo: string): string {
  const t = texto(v);
  if (t === null) throw new Error(`CAMPO_OBLIGATORIO_NULO: ${campo}`);
  return t;
}
function booleano(v: unknown): boolean | null {
  if (v === null || v === undefined) return null;
  return v === true || v === 't' || v === 'true';
}
/** H8: sí/no solo si el valor lo es sin duda (boolean o 't'/'f'/'true'/'false'); cualquier otro valor → null. */
function siNoEstricto(v: unknown): boolean | null {
  if (v === true || v === 't' || v === 'true') return true;
  if (v === false || v === 'f' || v === 'false') return false;
  return null;
}
function listaTexto(v: unknown): string[] {
  if (v === null || v === undefined) return [];
  if (Array.isArray(v)) return v.map((x) => String(x));
  throw new Error(`LISTA_NO_VALIDA: ${String(v)}`);
}

/** Suma solo importes conocidos. null si no hay ninguno; cuenta aparte los desconocidos. */
export function sumaConocida(valores: Importe[]): { suma: Importe; desconocidos: number } {
  let suma: number | null = null;
  let desconocidos = 0;
  for (const v of valores) {
    if (v === null) desconocidos += 1;
    else suma = (suma ?? 0) + v;
  }
  return { suma: suma === null ? null : Math.round(suma * 10000) / 10000, desconocidos };
}

function contar(valores: string[], claves: readonly string[]): Record<string, number> {
  const out: Record<string, number> = {};
  for (const c of claves) out[c] = 0;
  for (const v of valores) out[v] = (out[v] ?? 0) + 1;
  return out;
}

// ---------------------------------------------------------------------------
// Estados conocidos (CHECK de las migraciones 08, 15, 17 y 18)
// ---------------------------------------------------------------------------

export const ESTADOS_LECTURA = ['PENDIENTE', 'PROCESANDO', 'EXTRAIDA', 'NORMALIZANDO', 'NORMALIZADA', 'REVISION', 'ERROR', 'PROVEEDOR_NO_SOPORTADO'] as const;
export const ESTADOS_NORMALIZACION = ['PENDIENTE', 'NORMALIZANDO', 'NORMALIZADA', 'REQUIERE_REVISION'] as const;
// M48-WEB: NO_REQUIERE_CONCILIACION (migración 48, facturas de servicio: Movistar, cuota cooperativa…).
// H7-LAB-2: PENDIENTE_REGLA_CONCILIACION (migración 52, laboratorios sin regla de conciliación todavía).
export const ESTADOS_CONCILIACION = ['PENDIENTE_CONCILIAR', 'CONCILIADA', 'REVISION_CONCILIACION', 'NO_REQUIERE_CONCILIACION', 'PENDIENTE_REGLA_CONCILIACION'] as const;
export const ESTADO_NO_REQUIERE_CONCILIACION = 'NO_REQUIERE_CONCILIACION';
export const ESTADO_PENDIENTE_REGLA_CONCILIACION = 'PENDIENTE_REGLA_CONCILIACION';

/**
 * M48-WEB, regla única «no requiere conciliación»: estado NO_REQUIERE_CONCILIACION O requiere_conciliacion_albaranes
 * = false (la migración 48 deja las dos cosas a la vez; se acepta cualquiera de las dos). Estas facturas quedan fuera de
 * la bandeja de Conciliación, de sus tramos en euros, de «Necesita tu atención» y del denominador de las coberturas;
 * siguen visibles en Facturas, Vencimientos y Pagos.
 */
export function noRequiereConciliacion(f: { estado_conciliacion_cf: string | null; requiere_conciliacion_albaranes?: boolean | null }): boolean {
  return f.estado_conciliacion_cf === ESTADO_NO_REQUIERE_CONCILIACION || f.requiere_conciliacion_albaranes === false;
}

/**
 * H7-LAB-2: «sin regla de conciliación» (estado PENDIENTE_REGLA_CONCILIACION): laboratorios para los que aún no hay regla
 * de conciliación; pasarán a PENDIENTE_CONCILIAR cuando la haya. Si además no requiere conciliación, manda la regla única
 * de M48 (no se cuenta dos veces).
 */
export function sinReglaConciliacion(f: { estado_conciliacion_cf: string | null; requiere_conciliacion_albaranes?: boolean | null }): boolean {
  return f.estado_conciliacion_cf === ESTADO_PENDIENTE_REGLA_CONCILIACION && !noRequiereConciliacion(f);
}

/**
 * H7-LAB-2: fuera de la conciliación = no requiere conciliación (M48) o sin regla de conciliación. Fuera de la bandeja, de
 * sus tramos en euros, de «Necesita tu atención» (casos de conciliación), de los pendientes y del denominador de las
 * coberturas; visibles en Facturas, Vencimientos y Pagos.
 */
export function fueraDeConciliacion(f: { estado_conciliacion_cf: string | null; requiere_conciliacion_albaranes?: boolean | null }): boolean {
  return noRequiereConciliacion(f) || sinReglaConciliacion(f);
}
export const ESTADOS_REVISION = ['NO_REQUERIDA', 'PENDIENTE_REVISION_PIO', 'VALIDADA_PIO'] as const;
export const ESTADOS_LINEA = ['COINCIDE', 'DIFERENCIA', 'NO_EVALUABLE'] as const;
const LECTURA_PENDIENTE = ['PENDIENTE', 'PROCESANDO'];
const LECTURA_CON_DEFECTO = ['ERROR', 'REVISION'];
const LECTURA_SIN_AUTOMATIZAR = ['PROVEEDOR_NO_SOPORTADO'];

// ---------------------------------------------------------------------------
// Constructores fila -> DTO
// ---------------------------------------------------------------------------

function filas(f: Filas, n: NombreConsulta): Fila[] {
  const r = f[n];
  if (!r) throw new Error(`CONSULTA_SIN_FILAS_ENTREGADAS: ${n}`);
  return r;
}

export function aFactura(r: Fila): FacturaResumen {
  const conciliacionId = texto(r.conciliacion_id);
  // H7-REAL-13: excepción de presentación (solo la factura de la lista).
  const ex = excepcionPresentacion({ numero_factura: texto(r.numero_factura), proveedor: texto(r.proveedor),
    proveedor_literal: texto(r.proveedor_literal) });
  return {
    excepcion_presentacion: ex,
    factura_id: textoReq(r.factura_id, 'factura_id'),
    documento_id: textoReq(r.documento_id, 'documento_id'),
    archivo_nombre: texto(r.archivo_nombre),
    pagina_inicio: entero(r.pagina_inicio),
    pagina_fin: entero(r.pagina_fin),
    tipo_documento: texto(r.tipo_documento),
    tipo_documento_documental: texto(r.tipo_documento_documental),
    sentido: sentidoDocumental(texto(r.tipo_documento_documental)),
    categoria: texto(r.categoria),
    numero_factura: texto(r.numero_factura),
    fecha_factura: texto(r.fecha_factura),
    moneda: texto(r.moneda),
    proveedor_id: texto(r.proveedor_id),
    proveedor_codigo: texto(r.proveedor_codigo),
    proveedor: texto(r.proveedor),
    proveedor_literal: texto(r.proveedor_literal),
    proveedor_cif: texto(r.proveedor_cif),
    proveedor_nif_documental: texto(r.proveedor_nif_documental),
    id_proveedor_albaranes: texto(r.id_proveedor_albaranes),
    base_imponible_total: importe(r.base_imponible_total),
    iva_total: importe(r.iva_total),
    recargo_equivalencia_total: importe(r.recargo_equivalencia_total),
    importe_total: importe(r.importe_total),
    cuadre_fiscal_correcto: booleano(r.cuadre_fiscal_correcto),
    diferencia_cuadre: importe(r.diferencia_cuadre),
    estado_normalizacion: textoReq(r.estado_normalizacion, 'estado_normalizacion'),
    estado_conciliacion_cf: textoReq(r.estado_conciliacion_cf, 'estado_conciliacion_cf'),
    estado_revision: textoReq(r.estado_revision, 'estado_revision'),
    estado_pago_bd: texto(r.estado_pago),
    requiere_conciliacion_albaranes: booleano(r.requiere_conciliacion_albaranes),
    conciliacion_intentos: entero(r.conciliacion_intentos),
    conciliacion_intentos_fallo: entero(r.conciliacion_intentos_fallo),
    conciliacion_ultima_clase_fallo: texto(r.conciliacion_ultima_clase_fallo),
    conciliacion_proximo_at: texto(r.conciliacion_proximo_at),
    conciliacion: conciliacionId === null ? null : {
      conciliacion_id: conciliacionId,
      intento: entero(r.conciliacion_intento),
      disparador: texto(r.conciliacion_disparador),
      estado: texto(r.conciliacion_estado),
      resultado: texto(r.conciliacion_resultado),
      importe_factura: importe(r.conciliacion_importe_factura),
      importe_explicado: importe(r.conciliacion_importe_explicado),
      diferencia: importe(r.conciliacion_diferencia),
      tolerancia: importe(r.conciliacion_tolerancia),
      tolerancia_regla: r.conciliacion_tolerancia_regla ?? null,
      finalizado_at: texto(r.conciliacion_finalizada_at),
    },
    uso_luna: booleano(r.uso_luna),
    coste_luna: importe(r.coste_luna),
    incidencias_abiertas: cuenta(r.incidencias_abiertas),
    incidencias_bloqueantes: cuenta(r.incidencias_bloqueantes),
    updated_at: texto(r.updated_at),
  };
}

export function aDocumento(r: Fila): DocumentoPdf {
  return {
    documento_id: textoReq(r.documento_id, 'documento_id'),
    archivo_nombre: texto(r.archivo_nombre),
    archivo_hash: texto(r.archivo_hash),
    fecha_importacion: texto(r.fecha_importacion),
    estado_lectura: textoReq(r.estado_lectura, 'estado_lectura'),
    estado_persistencia: texto(r.estado_persistencia),
    intentos_fallo_normalizacion: entero(r.intentos_fallo_normalizacion),
    ultima_clase_fallo: texto(r.ultima_clase_fallo),
    ultimo_error_codigo: texto(r.ultimo_error_codigo),
    proximo_reintento_at: texto(r.proximo_reintento_at),
    numero_paginas: entero(r.numero_paginas),
    cantidad_documentos_detectados: entero(r.cantidad_documentos_detectados),
    facturas: cuenta(r.facturas),
    incidencias_documento_abiertas: cuenta(r.incidencias_documento_abiertas),
    proveedor_id: texto(r.proveedor_id),
    proveedor: texto(r.proveedor),
    proveedor_cif: texto(r.proveedor_cif),
    id_proveedor_albaranes: texto(r.id_proveedor_albaranes),
    proveedor_literal: texto(r.proveedor_literal),
  };
}

export function aLinea(r: Fila): LineaConciliacion {
  return {
    factura_id: textoReq(r.factura_id, 'factura_id'),
    conciliacion_id: textoReq(r.conciliacion_id, 'conciliacion_id'),
    intento: entero(r.intento),
    detalle_id: textoReq(r.detalle_id, 'detalle_id'),
    orden: entero(r.orden),
    tipo_relacion: textoReq(r.tipo_relacion, 'tipo_relacion'),
    estado_linea: textoReq(r.estado_linea, 'estado_linea'),
    estado_matching: texto(r.estado_matching),
    coincidencia_numero: texto(r.coincidencia_numero),
    clase_numero: texto(r.clase_numero),
    coincidencia_numero_literal: booleano(r.coincidencia_numero_literal),
    factura_albaran_extraido_id: texto(r.factura_albaran_extraido_id),
    factura_movimiento_id: texto(r.factura_movimiento_id),
    numero_albaran_documental: texto(r.numero_albaran_documental),
    fecha_albaran_documental: texto(r.fecha_albaran_documental),
    sentido_documental: texto(r.sentido_documental),
    importe_documental: importe(r.importe_documental),
    albaran_farmacia: texto(r.albaran_farmacia),
    albaran_id_contador: entero(r.albaran_id_contador),
    numero_albaran_farmatic: texto(r.numero_albaran_farmatic),
    fecha_albaran_farmatic: texto(r.fecha_albaran_farmatic),
    farmatic_id_proveedor: texto(r.farmatic_id_proveedor),
    importe_puc: importe(r.importe_puc),
    importe_pvp: importe(r.importe_pvp),
    importe_farmatic: importe(r.importe_farmatic),
    importe_aplicado: importe(r.importe_aplicado),
    diferencia: importe(r.diferencia),
    papel_r17: texto(r.papel_r17),
    regla: texto(r.regla),
    papel_r20: texto(r.papel_r20),
    farmatic_proveedor: texto(r.farmatic_proveedor),
    concepto_movimiento: texto(r.concepto_movimiento),
    categoria_movimiento: texto(r.categoria_movimiento),
    albaran_importe_total: importe(r.albaran_importe_total),
    albaran_importe_base: importe(r.albaran_importe_base),
    magnitud_usada: texto(r.magnitud_usada),
  };
}

export function aIncidencia(r: Fila): Incidencia {
  return {
    incidencia_id: textoReq(r.incidencia_id, 'incidencia_id'),
    documento_id: texto(r.documento_id),
    factura_id: texto(r.factura_id),
    numero_factura: texto(r.numero_factura),
    archivo_nombre: texto(r.archivo_nombre),
    codigo: textoReq(r.codigo, 'codigo'),
    categoria: texto(r.categoria),
    severidad: texto(r.severidad),
    bloqueante: booleano(r.bloqueante) ?? false,
    estado: textoReq(r.estado, 'estado'),
    mensaje_usuario: texto(r.mensaje_usuario),
    detalle_tecnico: r.detalle_tecnico ?? null,
    created_at: texto(r.created_at),
    resuelta_at: texto(r.resuelta_at),
    resuelta_por: texto(r.resuelta_por),
  };
}

export function aEvento(r: Fila): EventoHistorial {
  return {
    evento_id: entero(r.evento_id) ?? 0,
    documento_id: texto(r.documento_id),
    factura_id: texto(r.factura_id),
    evento: textoReq(r.evento, 'evento'),
    origen: texto(r.origen),
    actor: texto(r.actor),
    estado_anterior: r.estado_anterior ?? null,
    estado_nuevo: r.estado_nuevo ?? null,
    detalle: r.detalle ?? null,
    created_at: texto(r.created_at),
  };
}

/** Tipo documental comparable: mayúsculas y sin espacios en los extremos (como `upper(btrim(..))`). */
export function tipoDocumentalComparable(v: string | null): string {
  return (v ?? '').replace(/^ +| +$/g, '').toUpperCase();
}

/** Sentido (H4c-2, regla de Pío) solo desde datos_extraidos.tipo_documento.valor. Igual que SQL_SENTIDO. */
export function sentidoDocumental(tipoDocumental: string | null): SentidoVencimiento {
  const t = tipoDocumentalComparable(tipoDocumental);
  if (t === 'FACTURA' || t === 'FACTURA_DUPLICADO') return 'CARGO';
  if (t === 'ABONO') return 'ABONO';
  return 'NO_DOCUMENTADO';
}

/**
 * H7-REAL-13: excepciones de PRESENTACIÓN por factura (proveedor + número exactos). Único punto. Solo presentan: no
 * cambian sentido, cálculos, grupos, conciliación, forma de pago, recuentos de check:real ni ninguna otra factura.
 * El sentido SIEMPRE es la regla general (sentidoDocumental sobre datos_extraidos.tipo_documento.valor; nunca la
 * columna facturas.tipo_documento: REGLAS_CRITICAS, corrección S7).
 *  - cif_derivado: CIF que se muestra con la marca «derivado, no impreso» (la factura no lo imprime).
 *  - etiqueta_sentido: si el sentido sale NO_DOCUMENTADO, etiqueta gris informativa en lugar del aviso naranja
 *    «sentido no documentado». La factura sigue sin sumar en cashflow.
 * Proveedor: literal canonicalizado (canonicalizarProveedor) que contiene `proveedor` («GRUPO COFARES», «COFARES S.A.»).
 */
export interface ExcepcionPresentacion { proveedor: string; numero_factura: string; cif_derivado: string | null; etiqueta_sentido: string | null; motivo: string }
export const EXCEPCIONES_PRESENTACION: readonly ExcepcionPresentacion[] = [
  { proveedor: 'COFARES', numero_factura: '5460017198', cif_derivado: 'A80904576',
    etiqueta_sentido: 'Tipo no impreso (migración 47, Pío 10/12); no suma en cashflow', motivo: 'migración 47, decisión de Pío 10/12' },
];
export const MARCA_CIF_DERIVADO = 'derivado, no impreso';
/** Excepción aplicada a una factura o vencimiento: motivo, CIF derivado y etiqueta gris del sentido no documentado. */
export interface ExcepcionAplicada { motivo: string; cif_derivado: string | null; etiqueta_sentido: string | null }
export function excepcionPresentacion(f: { numero_factura: string | null; proveedor: string | null; proveedor_literal?: string | null },
  tabla: readonly ExcepcionPresentacion[] = EXCEPCIONES_PRESENTACION): ExcepcionAplicada | null {
  const numero = (f.numero_factura ?? '').trim();
  if (numero === '') return null;
  const literales = [f.proveedor, f.proveedor_literal ?? null].map(canonicalizarProveedor).filter((x): x is string => x !== null);
  const e = tabla.find((x) => x.numero_factura === numero && literales.some((l) => l.includes(x.proveedor)));
  if (e === undefined) return null;
  return { motivo: e.motivo, cif_derivado: e.cif_derivado, etiqueta_sentido: e.etiqueta_sentido };
}
/** Etiqueta gris que sustituye al aviso «sentido no documentado» (solo presentación; null si no aplica). */
export function etiquetaSentidoExcepcion(sentido: SentidoVencimiento, ex: ExcepcionAplicada | null | undefined): string | null {
  return sentido === 'NO_DOCUMENTADO' && ex ? ex.etiqueta_sentido : null;
}

/**
 * Etiqueta fija del tipo documental para el diagnóstico de check:real (igual que SQL_CATEGORIA_TIPO_DOCUMENTAL).
 * Rectificativa y variantes: cualquier valor que contenga RECTIFICATIVA. Nunca devuelve el valor libre.
 */
export const CATEGORIAS_TIPO_DOCUMENTAL = ['factura', 'factura_duplicado', 'abono', 'factura_rectificativa', 'otro', 'vacio_o_null', 'otros_valores'] as const;
export type CategoriaTipoDocumental = typeof CATEGORIAS_TIPO_DOCUMENTAL[number];
export function categoriaTipoDocumental(tipoDocumental: string | null): CategoriaTipoDocumental {
  const t = tipoDocumentalComparable(tipoDocumental);
  if (t === '') return 'vacio_o_null';
  if (t === 'FACTURA') return 'factura';
  if (t === 'FACTURA_DUPLICADO') return 'factura_duplicado';
  if (t === 'ABONO') return 'abono';
  if (t.includes('RECTIFICATIVA')) return 'factura_rectificativa';
  if (t === 'OTRO') return 'otro';
  return 'otros_valores';
}

export function aVencimiento(r: Fila): Vencimiento {
  const imp = importe(r.importe);
  const tipo = texto(r.tipo_documento);
  const tipoDocumental = texto(r.tipo_documento_documental);
  // H7-REAL-13: excepción de presentación (solo la factura de la lista).
  const ex = excepcionPresentacion({ numero_factura: texto(r.numero_factura), proveedor: texto(r.proveedor) });
  return {
    vencimiento_id: textoReq(r.vencimiento_id, 'vencimiento_id'),
    factura_id: textoReq(r.factura_id, 'factura_id'),
    numero_factura: texto(r.numero_factura),
    tipo_documento: tipo,
    tipo_documento_documental: tipoDocumental,
    sentido: sentidoDocumental(tipoDocumental),
    excepcion_presentacion: ex,
    proveedor: texto(r.proveedor),
    orden: entero(r.orden),
    fecha_vencimiento: texto(r.fecha_vencimiento),
    importe: imp,
    importe_conocido: imp !== null,
    literal: texto(r.literal),
    importe_factura: importe(r.importe_factura),
    vencimientos_factura: cuenta(r.vencimientos_factura),
    estado_normalizacion: textoReq(r.estado_normalizacion, 'estado_normalizacion'),
    estado_conciliacion_cf: textoReq(r.estado_conciliacion_cf, 'estado_conciliacion_cf'),
    estado_revision: textoReq(r.estado_revision, 'estado_revision'),
    pago: PAGO_SIN_DATOS,
    // H7-S4: marca S4 (columna servicio_s4 de la consulta) y CIF de Fedefarma en la columna de la factura. Solo si se
    // cumple (ausente = false: los DTO de siempre no cambian).
    ...(esFueraDelBanco({ servicio_s4: r.servicio_s4, proveedor_cif: texto(r.proveedor_cif) }) ? { fuera_del_banco: true } : {}),
  };
}

// ---------------------------------------------------------------------------
// M56B: filas de los abonos de Dermofarm. Falla cerrado: un estado, un origen o una forma fuera del contrato de VERDE
// (o una incoherencia entre la vista y cf_abonos_aplicacion()) rompe la lectura del bloque (nunca se adivina).
// ---------------------------------------------------------------------------

const fechaDia = (v: unknown): string | null => texto(v)?.slice(0, 10) ?? null;
function estadoAbono<T extends string>(v: unknown, lista: readonly T[], campo: string): T {
  const t = texto(v);
  if (t === null || !(lista as readonly string[]).includes(t)) throw new Error(`ABONO_ESTADO_DESCONOCIDO: ${campo} ${t ?? 'null'}`);
  return t as T;
}
/** facturas_destino: lista de {factura_id (uuid), numero}. Cualquier otra forma: falla cerrado. */
export function facturasDestino(v: unknown, campo: string): FacturaDestino[] {
  const x: unknown = typeof v === 'string' ? JSON.parse(v) : v;
  if (!Array.isArray(x)) throw new Error(`ABONO_FACTURAS_DESTINO_NO_VALIDAS: ${campo}`);
  return x.map((e: unknown) => {
    const o = e as { factura_id?: unknown; numero?: unknown } | null;
    if (o === null || typeof o !== 'object' || typeof o.factura_id !== 'string' || !UUID_RE.test(o.factura_id)) {
      throw new Error(`ABONO_FACTURAS_DESTINO_NO_VALIDAS: ${campo}`);
    }
    return { factura_id: o.factura_id, numero: o.numero === null || o.numero === undefined ? null : String(o.numero) };
  });
}
/** Importe de un abono: siempre negativo (contrato de VERDE); null o ≥ 0: falla cerrado. */
function importeAbono(v: unknown, campo: string): number {
  const n = importe(v);
  if (n === null || !(n < 0)) throw new Error(`ABONO_IMPORTE_NO_NEGATIVO: ${campo}`);
  return n;
}
/** Clave del cargo de un día: fecha + facturas del cargo (sin orden). */
export const claveCargoAbono = (fecha: string, destino: readonly FacturaDestino[]) =>
  `${fecha}|${destino.map((d) => d.factura_id).sort().join(',')}`;

/** Fila de cf_abonos_aplicacion(). */
export interface AbonoMotor {
  abono_factura_id: string;
  numero_abono: string | null;
  fecha_abono: string | null;
  importe_abono: number;
  fecha_aplicacion: string | null;
  facturas_destino: FacturaDestino[];
  neto_cargo: Importe;
  estado: EstadoAbono;
}
export function aAbonoMotor(r: Fila): AbonoMotor {
  const estado = estadoAbono(r.estado, [...ESTADOS_ABONO_APLICADO, ...ESTADOS_ABONO_NO_RESTA], 'cf_abonos_aplicacion.estado');
  const a: AbonoMotor = {
    abono_factura_id: textoReq(r.abono_factura_id, 'abono_factura_id'),
    numero_abono: texto(r.numero_abono),
    fecha_abono: fechaDia(r.fecha_abono),
    importe_abono: importeAbono(r.importe_abono, 'cf_abonos_aplicacion.importe_abono'),
    fecha_aplicacion: fechaDia(r.fecha_aplicacion),
    facturas_destino: facturasDestino(r.facturas_destino, 'cf_abonos_aplicacion.facturas_destino'),
    neto_cargo: importe(r.neto_cargo),
    estado,
  };
  const resta = (ESTADOS_ABONO_APLICADO as readonly string[]).includes(estado);
  // Los que restan: con su cargo (fecha y facturas) y su neto; los que no restan, sin neto (contrato de VERDE).
  if (resta && (a.fecha_aplicacion === null || a.facturas_destino.length === 0)) throw new Error(`ABONO_SIN_CARGO: ${a.abono_factura_id}`);
  if (!resta && a.neto_cargo !== null) throw new Error(`ABONO_NETO_EN_NO_RESTA: ${a.abono_factura_id}`);
  if (estado === 'SIN_FACTURA_PENDIENTE' && (a.fecha_aplicacion !== null || a.facturas_destino.length > 0)) throw new Error(`ABONO_SIN_FACTURA_CON_CARGO: ${a.abono_factura_id}`);
  return a;
}
export function aAbonoNoResta(r: Fila): AbonoNoResta {
  return {
    abono_factura_id: textoReq(r.abono_factura_id, 'abono_factura_id'),
    numero_abono: texto(r.numero_abono),
    fecha_abono: fechaDia(r.fecha_abono),
    importe_abono: importeAbono(r.importe_abono, 'cf_abonos_aplicacion_pendiente.importe_abono'),
    fecha_aplicacion: fechaDia(r.fecha_aplicacion),
    facturas_destino: facturasDestino(r.facturas_destino, 'cf_abonos_aplicacion_pendiente.facturas_destino'),
    estado: estadoAbono(r.estado, ESTADOS_ABONO_NO_RESTA, 'cf_abonos_aplicacion_pendiente.estado'),
  };
}
function situacionAbono(v: unknown, campo: string): SituacionAbono {
  const x: unknown = typeof v === 'string' ? JSON.parse(v) : v;
  if (x === null || typeof x !== 'object' || Array.isArray(x)) throw new Error(`ABONO_AVISO_NO_VALIDO: ${campo}`);
  const o = x as Record<string, unknown>;
  return {
    estado: estadoAbono(o.estado, [...ESTADOS_ABONO_APLICADO, ...ESTADOS_ABONO_NO_RESTA], `${campo}.estado`),
    fecha_aplicacion: fechaDia(o.fecha_aplicacion),
    facturas_destino: facturasDestino(o.facturas_destino ?? [], `${campo}.facturas_destino`),
  };
}
export function aAvisoAbono(r: Fila): AvisoAbono {
  const anterior = situacionAbono(r.estado_anterior, 'estado_anterior');
  const nuevo = situacionAbono(r.estado_nuevo, 'estado_nuevo');
  const fechas = [anterior.fecha_aplicacion, nuevo.fecha_aplicacion].filter((x): x is string => x !== null).sort();
  return {
    historial_id: entero(r.historial_id) ?? (() => { throw new Error('CAMPO_OBLIGATORIO_NULO: historial_id'); })(),
    abono_factura_id: textoReq(r.abono_factura_id, 'abono_factura_id'),
    created_at: texto(r.created_at),
    anterior, nuevo,
    mensaje: textoReq(r.mensaje, 'mensaje'),
    visible_hasta: fechas.length ? fechas[fechas.length - 1] : null,
  };
}

/**
 * M56B: filas de cf_vencimientos_con_abonos con lo del motor. Fila VENCIMIENTO: la de siempre (aVencimiento). Fila
 * APLICACION_ABONO: el abono (su factura), negativo, el día del cargo, sin orden (no se marca); su estado y facturas del
 * cargo de la vista; su neto de cf_abonos_aplicacion(). Cargo del día (vencimientos de las facturas del cargo, misma
 * fecha, importe > 0): cargo_con_abonos con el neto del motor del último abono del día. NETO_NEGATIVO: el cargo y sus
 * abonos, abono_neto_negativo (fuera del saldo y de los totales; decisión de Pío del 28/12/2026).
 * Coherencia (falla cerrado): cada abono que resta está en la vista y en el motor con el mismo estado y fecha, y tiene
 * cargo; los que no restan coinciden con cf_abonos_aplicacion_pendiente.
 */
export function vencimientosConAbonos(rv: readonly Fila[], motor: readonly AbonoMotor[], noRestan: readonly AbonoNoResta[],
  aListado: (r: Fila, base: Vencimiento) => VencimientoListado): VencimientoListado[] {
  const delMotor = new Map(motor.map((a, i) => [a.abono_factura_id, { a, i }]));
  const vs = rv.map((r) => {
    const origen = texto(r.origen);
    if (origen === null || !(ORIGENES_VENCIMIENTO_ABONOS as readonly string[]).includes(origen)) throw new Error(`ABONO_ORIGEN_DESCONOCIDO: ${origen ?? 'null'}`);
    if (origen === 'VENCIMIENTO') {
      if (r.estado_aplicacion !== null && r.estado_aplicacion !== undefined) throw new Error('ABONO_ESTADO_EN_VENCIMIENTO');
      return aListado(r, aVencimiento(r));
    }
    const abonoId = textoReq(r.factura_id, 'factura_id');
    const base = aVencimiento({ ...r, vencimiento_id: idFilaAbono(abonoId), orden: null });
    const estado = estadoAbono(r.estado_aplicacion, ESTADOS_ABONO_APLICADO, 'cf_vencimientos_con_abonos.estado_aplicacion');
    const destino = facturasDestino(r.facturas_destino, 'cf_vencimientos_con_abonos.facturas_destino');
    const m = delMotor.get(abonoId);
    if (base.sentido !== 'ABONO' || base.importe === null || !(base.importe < 0) || base.fecha_vencimiento === null || destino.length === 0) {
      throw new Error(`ABONO_FILA_NO_VALIDA: ${abonoId}`);
    }
    if (!m || m.a.estado !== estado || m.a.fecha_aplicacion !== base.fecha_vencimiento.slice(0, 10)
      || claveCargoAbono('', m.a.facturas_destino) !== claveCargoAbono('', destino)) throw new Error(`ABONOS_INCOHERENTES: ${abonoId}`);
    const abono: AbonoAplicado = { estado, facturas_destino: destino, fecha_abono: m.a.fecha_abono, neto_cargo: m.a.neto_cargo };
    return { ...aListado(r, base), origen: 'APLICACION_ABONO' as const, abono_aplicado: abono };
  });
  // Todos los del motor que restan tienen su fila; los que no restan coinciden con la vista de pendientes.
  const conFila = new Set(vs.filter((v) => v.origen === 'APLICACION_ABONO').map((v) => v.factura_id));
  const restan = motor.filter((a) => (ESTADOS_ABONO_APLICADO as readonly string[]).includes(a.estado));
  if (restan.length !== conFila.size || restan.some((a) => !conFila.has(a.abono_factura_id))) throw new Error('ABONOS_INCOHERENTES: motor y vista');
  const pend = new Map(noRestan.map((p) => [p.abono_factura_id, p.estado]));
  const noResta = motor.filter((a) => !(ESTADOS_ABONO_APLICADO as readonly string[]).includes(a.estado));
  if (noResta.length !== pend.size || noResta.some((a) => pend.get(a.abono_factura_id) !== a.estado)) throw new Error('ABONOS_INCOHERENTES: motor y pendientes');
  // Cargos del día.
  const grupos = new Map<string, { fecha: string; destino: FacturaDestino[]; abonos: VencimientoListado[] }>();
  for (const v of vs) {
    if (v.origen !== 'APLICACION_ABONO' || !v.abono_aplicado) continue;
    const fecha = (v.fecha_vencimiento as string).slice(0, 10);
    const k = claveCargoAbono(fecha, v.abono_aplicado.facturas_destino);
    const g = grupos.get(k) ?? { fecha, destino: v.abono_aplicado.facturas_destino, abonos: [] };
    g.abonos.push(v);
    grupos.set(k, g);
  }
  const marca = new Map<VencimientoListado, Partial<VencimientoListado>>();
  for (const g of grupos.values()) {
    const ids = new Set(g.destino.map((d) => d.factura_id));
    const cargos = vs.filter((v) => v.origen !== 'APLICACION_ABONO' && ids.has(v.factura_id) && v.fecha_vencimiento?.slice(0, 10) === g.fecha
      && v.importe !== null && v.importe > 0);
    if (cargos.length === 0) throw new Error(`ABONO_SIN_CARGO: ${g.fecha}`);
    const estados = g.abonos.map((a) => (a.abono_aplicado as AbonoAplicado).estado);
    const estado: EstadoAbonoAplicado = estados.includes('NETO_NEGATIVO') ? 'NETO_NEGATIVO' : estados.every((e) => e === 'FIJADA') ? 'FIJADA' : 'CALCULADA';
    // Neto del día: el del motor tras el último abono que resta (orden de cf_abonos_aplicacion(): fecha y número).
    const ultimo = [...g.abonos].sort((a, b) => (delMotor.get(a.factura_id)?.i ?? 0) - (delMotor.get(b.factura_id)?.i ?? 0)).at(-1) as VencimientoListado;
    const cargo: CargoConAbonos = { estado, neto_cargo: (ultimo.abono_aplicado as AbonoAplicado).neto_cargo, abonos: g.abonos.length, facturas_destino: g.destino };
    const neg = estado === 'NETO_NEGATIVO' ? { abono_neto_negativo: true } : {};
    for (const c of cargos) marca.set(c, { cargo_con_abonos: cargo, ...neg });
    for (const a of g.abonos) marca.set(a, { ...neg });
  }
  return vs.map((v) => { const x = marca.get(v); return x ? { ...v, ...x } : v; });
}

// ---------------------------------------------------------------------------
// M55-web: banco F2 (lectura de las vistas cf_banco_*; listas cerradas: un valor desconocido falla cerrado)
// ---------------------------------------------------------------------------

function enListaBanco<T extends string>(v: unknown, lista: readonly T[], campo: string): T {
  const t = texto(v);
  if (t === null || !(lista as readonly string[]).includes(t)) throw new Error(`BANCO_VALOR_DESCONOCIDO: ${campo} ${t ?? 'null'}`);
  return t as T;
}
/** Solo PIO: si una vista del banco devuelve otra cuenta (RITA), falla cerrado. */
function cuentaBancoPio(v: unknown, campo: string): void {
  if (texto(v) !== CUENTA_BANCO) throw new Error(`BANCO_CUENTA_NO_PERMITIDA: ${campo}`);
}
/** clase (el proveedor del movimiento): uno de los 35 de CLASES_BANCO, nunca texto libre del banco. null = sin clase. */
function claseBanco(v: unknown, campo: string): string | null {
  const t = texto(v);
  if (t === null) return null;
  if (!Object.hasOwn(CLASES_BANCO, t)) throw new Error(`BANCO_CODIGO_NO_VALIDO: ${campo}`);
  return t;
}
/** Valor (o null) de una lista cerrada que admite null. */
function motivoEn<T extends string>(v: unknown, permitidos: readonly (T | null)[], campo: string): T | null {
  const t = texto(v);
  if (!(permitidos as readonly (string | null)[]).includes(t)) throw new Error(`BANCO_VALOR_DESCONOCIDO: ${campo} ${t ?? 'null'}`);
  return t as T | null;
}
/** Id bigint (pg lo da como texto). */
function idBanco(v: unknown, campo: string): string {
  const t = typeof v === 'number' && Number.isSafeInteger(v) ? String(v) : texto(v);
  if (t === null || !/^[1-9][0-9]{0,18}$/.test(t)) throw new Error(`BANCO_ID_NO_VALIDO: ${campo}`);
  return t;
}
function enteroBanco(v: unknown, campo: string, min: number): number {
  const n = entero(v);
  if (n === null || n < min) throw new Error(`BANCO_ENTERO_NO_VALIDO: ${campo}`);
  return n;
}
/** Array de la vista: bigint[] (pg: lista, o literal '{1,2}') o jsonb (lista, o su texto). */
function listaBanco(v: unknown, campo: string): unknown[] {
  if (Array.isArray(v)) return v;
  if (typeof v === 'string') {
    const s = v.trim();
    if (s.startsWith('{') && s.endsWith('}')) return s.slice(1, -1).trim() === '' ? [] : s.slice(1, -1).split(',');
    const x: unknown = JSON.parse(s);
    if (Array.isArray(x)) return x;
  }
  throw new Error(`BANCO_LISTA_NO_VALIDA: ${campo}`);
}
const PAGADOS_BANCO: readonly EstadoBancoF2[] = ['PAGADO_BANCO', 'PAGADO_BANCO_A_REVISAR'];
/** Tipos de excepción de un vencimiento (factura_id y orden) y de un movimiento (clase); AMBIGUO, de uno u otro. */
const EXCEPCIONES_DE_VENCIMIENTO: readonly TipoExcepcionBanco[] = ['VENCIDO_SIN_CARGO', 'REVISAR_TRANSFERENCIA', 'FUERA_DEL_BANCO',
  'NETO_NEGATIVO', 'PAGADO_BANCO_A_REVISAR'];
const EXCEPCIONES_DE_MOVIMIENTO: readonly TipoExcepcionBanco[] = ['CARGO_SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA', 'INGRESO_CON_VENCIMIENTO_NEGATIVO'];
function ordenBanco(v: unknown, campo: string): number {
  const n = entero(v);
  if (n === null || !(n > 0)) throw new Error(`BANCO_ORDEN_NO_VALIDO: ${campo}`);
  return n;
}
function uuidBanco(v: unknown, campo: string): string {
  const t = texto(v);
  if (t === null || !UUID_RE.test(t)) throw new Error(`BANCO_ID_NO_VALIDO: ${campo}`);
  return t;
}
/** Clave (factura_id, orden) del vencimiento, la misma que facturas_vencimientos y que las marcas de pago. */
export const claveBanco = (facturaId: string, orden: number) => `${facturaId}#${orden}`;

/**
 * Fila de cf_banco_pagos_vencimiento (contrato §1). Falla cerrado si: estado o motivo fuera de su par; un PAGADO_* sin
 * cargo, neto positivo, casación o paso (o un no pagado con ellos); paso y motivo de ABONO_NO_DESCONTADO no van juntos;
 * fecha o importe del vencimiento ausentes salvo VENCIMIENTO_YA_NO_EXISTE; candidatos fuera de AMBIGUO (o menos de 2);
 * fecha del movimiento fuera de REVISAR_TRANSFERENCIA.
 */
export function aBancoPagoVencimiento(r: Fila): { clave: string; casacion_id: string | null; banco: BancoVencimiento } {
  const c = (x: string) => `cf_banco_pagos_vencimiento.${x}`;
  cuentaBancoPio(r.cuenta, c('cuenta'));
  const facturaId = uuidBanco(r.factura_id, c('factura_id'));
  const orden = ordenBanco(r.vencimiento_orden, c('vencimiento_orden'));
  const estado = enListaBanco(r.estado_banco, ESTADOS_BANCO, c('estado_banco'));
  const motivo = motivoEn(r.motivo, MOTIVOS_DE_ESTADO_BANCO[estado], c('motivo'));
  const pagado = PAGADOS_BANCO.includes(estado);
  const casacion = r.casacion_id === null || r.casacion_id === undefined ? null : idBanco(r.casacion_id, c('casacion_id'));
  const paso = motivoEn(r.paso, [null, ...PASOS_BANCO], c('paso'));
  const b: BancoVencimiento = {
    estado, motivo,
    fecha_vencimiento: fechaDia(r.fecha_vencimiento),
    importe: importe(r.importe),
    fecha_cargo: fechaDia(r.fecha_cargo),
    importe_cargado: importe(r.importe_cargado),
    movimiento_fecha_valor: fechaDia(r.movimiento_fecha_valor),
    paso,
    fecha_copiada: fechaDia(r.fecha_copiada),
    importe_copiado: importe(r.importe_copiado),
    candidatos: listaBanco(r.candidatos ?? [], c('candidatos')).length,
    fecha_movimiento: fechaDia(r.fecha_movimiento),
    recibo: null,
  };
  if (pagado) {
    if (b.fecha_cargo === null || b.importe_cargado === null || !(b.importe_cargado > 0) || casacion === null || paso === null) {
      throw new Error(`BANCO_PAGO_INCOMPLETO: ${facturaId}`);
    }
  } else if (b.fecha_cargo !== null || b.importe_cargado !== null || casacion !== null || paso !== null) {
    throw new Error(`BANCO_PAGO_FUERA_DE_ESTADO: ${facturaId} ${estado}`);
  }
  if (estado === 'PAGADO_BANCO' && (motivo === 'ABONO_NO_DESCONTADO') !== (paso === 'BRUTO_SIN_ABONO')) {
    throw new Error(`BANCO_ABONO_NO_DESCONTADO_INCOHERENTE: ${facturaId}`);
  }
  const yaNoExiste = motivo === 'VENCIMIENTO_YA_NO_EXISTE';
  if (yaNoExiste !== (b.fecha_vencimiento === null) || yaNoExiste !== (b.importe === null)) {
    throw new Error(`BANCO_VENCIMIENTO_SIN_FECHA_O_IMPORTE: ${facturaId}`);
  }
  // 58e0fbd (Pío 30/12): AMBIGUO con 1 o más cargos posibles (con uno, la duda es qué vencimientos forman ese cargo).
  if (estado === 'AMBIGUO' ? b.candidatos < 1 : b.candidatos !== 0) throw new Error(`BANCO_CANDIDATOS_NO_VALIDOS: ${facturaId}`);
  if ((estado === 'REVISAR_TRANSFERENCIA') !== (b.fecha_movimiento !== null)) throw new Error(`BANCO_FECHA_MOVIMIENTO_NO_VALIDA: ${facturaId}`);
  return { clave: claveBanco(facturaId, orden), casacion_id: casacion, banco: b };
}
/**
 * Fila de cf_banco_recibos (contrato §2): el resumen (sin sumar nada en la web), las claves de sus vencimientos y sus
 * abonos (líneas ABONO). Falla cerrado con un paso, motivo o tipo de línea desconocidos, o si no coinciden el paso, el
 * motivo, los recuentos y las líneas.
 */
export function aReciboBanco(r: Fila): { casacion_id: string; recibo: ReciboBanco; vencimientos: string[]; abonos: string[] } {
  const c = (x: string) => `cf_banco_recibos.${x}`;
  cuentaBancoPio(r.cuenta, c('cuenta'));
  const id = idBanco(r.casacion_id, c('casacion_id'));
  const paso = enListaBanco(r.paso, PASOS_BANCO, c('paso'));
  const motivo = motivoEn(r.motivo, paso === 'BRUTO_SIN_ABONO' ? ['ABONO_NO_DESCONTADO'] as const : [null], c('motivo'));
  const recibo: ReciboBanco = {
    paso, motivo,
    importe_cargado: importe(r.importe_cargado),
    total_vencimientos: importe(r.total_vencimientos),
    total_abonos: importe(r.total_abonos),
    n_vencimientos: enteroBanco(r.n_vencimientos, c('n_vencimientos'), 1),
    n_abonos: enteroBanco(r.n_abonos, c('n_abonos'), 0),
  };
  if (recibo.importe_cargado === null || !(recibo.importe_cargado > 0) || recibo.total_vencimientos === null
    || !(recibo.total_vencimientos > 0) || recibo.total_abonos === null || recibo.total_abonos > 0) {
    throw new Error(`BANCO_RECIBO_IMPORTES_NO_VALIDOS: ${id}`);
  }
  if (recibo.n_abonos > 0 && paso !== 'NETO') throw new Error(`BANCO_RECIBO_INCOHERENTE: ${id} abonos sin NETO`);
  const vencimientos: string[] = [];
  const abonos: string[] = [];
  for (const l of listaBanco(r.lineas, c('lineas'))) {
    if (l === null || typeof l !== 'object' || Array.isArray(l)) throw new Error(`BANCO_LISTA_NO_VALIDA: ${c('lineas')}`);
    const o = l as Record<string, unknown>;
    const tipo = enListaBanco(o.tipo, TIPOS_LINEA_RECIBO, c('lineas.tipo'));
    const fid = uuidBanco(o.factura_id, c('lineas.factura_id'));
    if (tipo === 'VENCIMIENTO') vencimientos.push(claveBanco(fid, ordenBanco(o.vencimiento_orden, c('lineas.vencimiento_orden'))));
    else if (o.vencimiento_orden !== null && o.vencimiento_orden !== undefined) throw new Error(`BANCO_RECIBO_INCOHERENTE: ${id} abono con orden`);
    else abonos.push(fid);
  }
  if (vencimientos.length !== recibo.n_vencimientos || abonos.length !== recibo.n_abonos
    || new Set(vencimientos).size !== vencimientos.length || new Set(abonos).size !== abonos.length) {
    throw new Error(`BANCO_RECIBO_INCOHERENTE: ${id} líneas`);
  }
  const noDescontados = listaBanco(r.abonos_no_descontados ?? [], c('abonos_no_descontados')).map((x) => uuidBanco(x, c('abonos_no_descontados')));
  if ((paso === 'BRUTO_SIN_ABONO') !== (noDescontados.length > 0)) throw new Error(`BANCO_RECIBO_INCOHERENTE: ${id} abonos no descontados`);
  return { casacion_id: id, recibo, vencimientos, abonos };
}
/**
 * Fila de cf_banco_excepciones (contrato §5): tipo y motivo de su par; forma según el tipo (de vencimiento: factura y
 * orden; de movimiento: clase; AMBIGUO: una de las dos; ABONO_NO_DESCONTADO: el abono, sin orden); diferencia solo en
 * IMPORTE_NO_CUADRA. Otra cosa: falla cerrado. Sin texto del banco.
 */
export function aExcepcionBanco(r: Fila, numeroDe: (facturaId: string) => string | null): ExcepcionBanco {
  const c = (x: string) => `cf_banco_excepciones.${x}`;
  cuentaBancoPio(r.cuenta, c('cuenta'));
  const tipo = enListaBanco(r.tipo, TIPOS_EXCEPCION_BANCO, c('tipo'));
  const motivo = motivoEn(r.motivo, MOTIVOS_DE_EXCEPCION[tipo], c('motivo'));
  const facturaId = texto(r.factura_id) === null ? null : uuidBanco(r.factura_id, c('factura_id'));
  const orden = r.vencimiento_orden === null || r.vencimiento_orden === undefined ? null : ordenBanco(r.vencimiento_orden, c('vencimiento_orden'));
  const clase = claseBanco(r.clase, c('clase'));
  const deVencimiento = facturaId !== null && orden !== null && clase === null;
  const deMovimiento = facturaId === null && orden === null && clase !== null;
  const forma = EXCEPCIONES_DE_VENCIMIENTO.includes(tipo) ? deVencimiento
    : EXCEPCIONES_DE_MOVIMIENTO.includes(tipo) ? deMovimiento
      : tipo === 'AMBIGUO' ? deVencimiento || deMovimiento
        : facturaId !== null && orden === null && clase === null; // ABONO_NO_DESCONTADO
  if (!forma) throw new Error(`BANCO_EXCEPCION_FORMA_NO_VALIDA: ${tipo}`);
  const diferencia = importe(r.diferencia);
  if ((tipo === 'IMPORTE_NO_CUADRA') !== (diferencia !== null)) throw new Error(`BANCO_DIFERENCIA_NO_VALIDA: ${tipo}`);
  const imp = importe(r.importe);
  // 58e0fbd: el de INGRESO_CON_VENCIMIENTO_NEGATIVO es un ingreso (importe positivo); otro: falla cerrado.
  if (tipo === 'INGRESO_CON_VENCIMIENTO_NEGATIVO' && !(imp !== null && imp > 0)) throw new Error(`BANCO_IMPORTE_NO_VALIDO: ${tipo}`);
  return {
    tipo, fecha: fechaDia(r.fecha), importe: imp, factura_id: facturaId, vencimiento_orden: orden, clase, motivo,
    diferencia, numero_factura: facturaId === null ? null : numeroDe(facturaId),
  };
}
/**
 * Fila de cf_banco_movimientos_sin_casar (contrato §3, 58e0fbd): AMBIGUO solo con VARIAS_SOLUCIONES (y 1 o más
 * candidatos); INGRESO_CON_VENCIMIENTO_NEGATIVO con importe positivo y 1 o más candidatos (los vencimientos negativos);
 * SIN_CASAR con los demás motivos (sin candidatos); clase obligatoria; marca de su lista; diferencia solo con
 * IMPORTE_NO_CUADRA. Otra cosa: falla cerrado.
 */
export function aMovimientoSinCasar(r: Fila): MovimientoSinCasar {
  const c = (x: string) => `cf_banco_movimientos_sin_casar.${x}`;
  cuentaBancoPio(r.cuenta, c('cuenta'));
  const estado = enListaBanco(r.estado, ESTADOS_SIN_CASAR, c('estado'));
  const motivo = enListaBanco(r.motivo, MOTIVOS_SIN_CASAR, c('motivo'));
  if ((estado === 'AMBIGUO') !== (motivo === 'VARIAS_SOLUCIONES')) throw new Error(`BANCO_VALOR_DESCONOCIDO: ${c('motivo')} ${estado}/${motivo}`);
  const clase = claseBanco(r.clase, c('clase'));
  if (clase === null) throw new Error(`BANCO_CODIGO_NO_VALIDO: ${c('clase')}`);
  // proveedor_cif siempre el de su clase (null en las clases sin CIF); otro: falla cerrado.
  if (texto(r.proveedor_cif) !== CLASES_BANCO[clase]) throw new Error(`BANCO_CIF_NO_COINCIDE: ${c('proveedor_cif')}`);
  const candidatos = listaBanco(r.candidatos ?? [], c('candidatos')).length;
  const conCandidatos = estado === 'AMBIGUO' || motivo === 'INGRESO_CON_VENCIMIENTO_NEGATIVO';
  if (conCandidatos ? candidatos < 1 : candidatos !== 0) throw new Error(`BANCO_CANDIDATOS_NO_VALIDOS: ${c('candidatos')}`);
  const diferencia = importe(r.diferencia);
  if ((motivo === 'IMPORTE_NO_CUADRA') !== (diferencia !== null)) throw new Error(`BANCO_DIFERENCIA_NO_VALIDA: ${c('diferencia')}`);
  const imp = importe(r.importe);
  if (motivo === 'INGRESO_CON_VENCIMIENTO_NEGATIVO' && !(imp !== null && imp > 0)) throw new Error(`BANCO_IMPORTE_NO_VALIDO: ${c('importe')}`);
  return {
    estado, motivo, fecha: fechaDia(r.fecha), fecha_valor: fechaDia(r.fecha_valor), importe: imp, clase,
    marca: motivoEn(r.marca, [null, ...MARCAS_SIN_CASAR], c('marca')), diferencia, candidatos,
  };
}

/**
 * M55-web: combina los vencimientos con el banco F2 (contrato docs/web/CONTRATO_BANCO_55.md).
 *  - No desplegado (42P01 en las 5 vistas): los vencimientos, sin tocar, y { desplegado: false }. Solo en algunas: falla
 *    cerrado (despliegue a medias). Vistas vacías: no es un error (extracto null: «sin datos del banco todavía»).
 *  - Cada fila VENCIMIENTO con orden lleva el estado del banco de su (factura_id, orden) si lo hay. Sin fila: el banco aún
 *    no lo ha visto; se trata como hasta ahora (contrato §1). Una fila repetida, o sin vencimiento en la lista salvo
 *    VENCIMIENTO_YA_NO_EXISTE: falla cerrado. Las APLICACION_ABONO no llevan fila: heredan el estado de su cargo (pagos.ts).
 *  - Cada PAGADO_* tiene su recibo (casacion_id) y está entre sus líneas VENCIMIENTO; cada línea VENCIMIENTO de un recibo
 *    apunta a él; los abonos FIJADA son exactamente los de las líneas ABONO. Si no: falla cerrado.
 *  - FUERA_DEL_BANCO del banco = fuera_del_banco (no suma ni resta); NETO_NEGATIVO = abono_neto_negativo (fuera de los
 *    totales y del saldo hasta revisarlo, como M56B).
 */
export function vencimientosConBanco(f: Filas, noDesplegadas: readonly NombreConsulta[], vs: readonly VencimientoListado[]):
  { vencimientos: VencimientoListado[]; banco: BancoF2 } {
  if (noDesplegadas.length > 0) {
    const todas = CONSULTAS_BANCO_F2.every((n) => noDesplegadas.includes(n)) && noDesplegadas.every((n) => esConsultaBancoF2(n));
    if (!todas) throw new Error(`BANCO_F2_DESPLEGADO_A_MEDIAS: ${[...noDesplegadas].sort().join(', ')}`);
    return { vencimientos: [...vs], banco: { desplegado: false } };
  }
  const recibos = new Map<string, ReturnType<typeof aReciboBanco>>();
  for (const r of filas(f, 'banco_recibos')) {
    const x = aReciboBanco(r);
    if (recibos.has(x.casacion_id)) throw new Error(`BANCO_RECIBO_DUPLICADO: ${x.casacion_id}`);
    recibos.set(x.casacion_id, x);
  }
  const porClave = new Map<string, ReturnType<typeof aBancoPagoVencimiento>>();
  for (const r of filas(f, 'banco_pagos_vencimiento')) {
    const x = aBancoPagoVencimiento(r);
    if (porClave.has(x.clave)) throw new Error('BANCO_VENCIMIENTO_DUPLICADO');
    if (x.casacion_id !== null) {
      const rec = recibos.get(x.casacion_id);
      if (!rec || !rec.vencimientos.includes(x.clave)) throw new Error(`BANCO_RECIBO_INCOHERENTE: ${x.casacion_id} sin su vencimiento`);
      x.banco.recibo = rec.recibo;
    }
    porClave.set(x.clave, x);
  }
  for (const rec of recibos.values()) {
    if (rec.vencimientos.some((k) => porClave.get(k)?.casacion_id !== rec.casacion_id)) {
      throw new Error(`BANCO_RECIBO_INCOHERENTE: ${rec.casacion_id} línea sin su pago`);
    }
  }
  // FIJADA (contrato §6): un abono está FIJADA si y solo si está en una línea ABONO de un recibo.
  const abonosRecibo = new Set([...recibos.values()].flatMap((x) => x.abonos));
  const fijadas = new Set(vs.filter((v) => v.origen === 'APLICACION_ABONO' && v.abono_aplicado?.estado === 'FIJADA').map((v) => v.factura_id));
  if (abonosRecibo.size !== fijadas.size || [...fijadas].some((id) => !abonosRecibo.has(id))) throw new Error('ABONOS_INCOHERENTES: FIJADA y recibos del banco');
  const usadas = new Set<string>();
  const vencimientos = vs.map((v): VencimientoListado => {
    if (v.origen === 'APLICACION_ABONO' || v.orden === null) return v;
    const clave = claveBanco(v.factura_id, v.orden);
    const banco = porClave.get(clave)?.banco;
    if (!banco) return v;
    usadas.add(clave);
    return {
      ...v, banco,
      ...(banco.estado === 'FUERA_DEL_BANCO' ? { fuera_del_banco: true } : {}),
      ...(banco.estado === 'NETO_NEGATIVO' ? { abono_neto_negativo: true } : {}),
    };
  });
  for (const [k, x] of porClave) {
    if (!usadas.has(k) && x.banco.motivo !== 'VENCIMIENTO_YA_NO_EXISTE') throw new Error('BANCO_VENCIMIENTO_NO_ENCONTRADO');
  }
  const extractos = filas(f, 'banco_ultimo_extracto');
  if (extractos.length > 1) throw new Error(`BANCO_EXTRACTO_NO_UNICO: ${extractos.length}`);
  let extracto: ExtractoBanco | null = null;
  if (extractos.length === 1) {
    cuentaBancoPio(extractos[0].cuenta, 'cf_banco_ultimo_extracto.cuenta');
    const desde = fechaDia(extractos[0].desde);
    const hasta = fechaDia(extractos[0].hasta);
    if (desde === null || hasta === null || desde > hasta) throw new Error('BANCO_EXTRACTO_SIN_FECHA');
    extracto = { desde, hasta };
  }
  const numero = new Map(vs.map((v) => [v.factura_id, v.numero_factura]));
  return {
    vencimientos,
    banco: {
      desplegado: true,
      extracto,
      excepciones: filas(f, 'banco_excepciones').map((r) => aExcepcionBanco(r, (id) => numero.get(id) ?? null)),
      sin_casar: filas(f, 'banco_sin_casar').map(aMovimientoSinCasar),
    },
  };
}

/** Filas genéricas (impuestos, albaranes extraídos, movimientos, ajustes): importes como Importe. */
function aFilaImportes(r: Fila, camposImporte: string[]): Fila {
  const out: Fila = {};
  for (const [k, v] of Object.entries(r)) out[k] = camposImporte.includes(k) ? importe(v) : (v instanceof Date ? v.toISOString() : v);
  return out;
}

/** Número de albarán sin la letra final (regla B): 08C66676A → 08C66676. Igual que el SQL del contrato. */
export function numeroAlbaranBase(n: string): string {
  return n.trim().toUpperCase().replace(/[A-Z]$/, '');
}

/** Id de proveedor comparable (R9), igual que SQL_ID_PROVEEDOR_R9. */
export function idProveedorR9(v: string | null): string | null {
  if (v === null) return null;
  const t = v.trim();
  if (/^[0-9]+$/.test(t)) return t.replace(/^0+/, '') || '0';
  return t === '' ? null : t;
}

export interface AlbaranFarmatic {
  id_contador: number | null;
  numero_albaran: string | null;
  id_proveedor: string | null;
  proveedor: string | null;
  fecha: string | null;
  importe_puc: Importe;
}

/**
 * Regla B (validada por Pío): duplicado en Farmatic = mismo proveedor (R9) + mismo número ignorando la letra
 * final + mismo importe (importe_puc). Importe desconocido (null) no cumple "mismo importe". Devuelve los
 * grupos de 2 o más albaranes que cumplen las tres condiciones.
 */
export function gruposDuplicadoFarmatic(albaranes: AlbaranFarmatic[]): AlbaranFarmatic[][] {
  const grupos = new Map<string, AlbaranFarmatic[]>();
  for (const a of albaranes) {
    const prov = idProveedorR9(a.id_proveedor);
    if (prov === null || a.numero_albaran === null || a.importe_puc === null) continue;
    const base = numeroAlbaranBase(a.numero_albaran);
    if (base === '') continue;
    const k = JSON.stringify([prov, base, a.importe_puc]);
    grupos.set(k, [...(grupos.get(k) ?? []), a]);
  }
  return [...grupos.values()].filter((g) => g.length > 1);
}

// ---------------------------------------------------------------------------
// Proveedores agrupados por CIF (H4b)
// ---------------------------------------------------------------------------

/**
 * CIF comparable como el motor: mayúsculas y solo A-Z / 0-9 (migración 15 `regexp_replace(upper(..),'[^A-Z0-9]','','g')`,
 * enriquecimiento.py `_cif`). null si vacío. Igual que SQL_CIF_NORMALIZADO.
 */
export function normalizarCif(v: string | null): string | null {
  if (v === null) return null;
  const t = v.toUpperCase().replace(/[^A-Z0-9]/g, '');
  return t === '' ? null : t;
}

/**
 * CIF de una factura como el motor (migración 20, enriquecimiento.py): facturas.proveedor_cif si no está vacía;
 * si no, datos_extraidos proveedor.nif.valor. Normalizado. Igual que SQL_CIF_FACTURA.
 */
export function cifFactura(columna: string | null, documental: string | null): string | null {
  return normalizarCif(columna !== null && columna !== '' ? columna : documental);
}

/**
 * Grupo de un proveedor a partir de su CIF (ya resuelto con cifFactura o sin normalizar) y, si no hay CIF, de
 * id_proveedor_albaranes con R9. Nunca proveedor_id ni el nombre.
 */
export function grupoProveedor(cif: string | null, idProveedor: string | null): GrupoProveedor {
  const c = normalizarCif(cif);
  if (c !== null) return { clave: `cif:${c}`, cif: c, sin_cif: false };
  const id = idProveedorR9(idProveedor);
  if (id !== null) return { clave: `id:${id}`, cif: null, sin_cif: true };
  return { clave: 'sin_identificar', cif: null, sin_cif: true };
}

/** Grupo de proveedor de una factura. */
export function grupoFactura(fa: Pick<FacturaResumen, 'proveedor_cif' | 'proveedor_nif_documental' | 'id_proveedor_albaranes'>): GrupoProveedor {
  return grupoProveedor(cifFactura(fa.proveedor_cif, fa.proveedor_nif_documental), fa.id_proveedor_albaranes);
}

const SIN_IDENTIFICAR = 'Proveedor sin identificar';
const SIN_FACTURA_SIN_PROVEEDOR = 'PDF sin factura (proveedor no identificado)';

/** Literal mostrado de una factura: el impreso; si falta, el nombre resuelto. */
function literalFactura(fa: FacturaResumen): string | null {
  const t = (fa.proveedor_literal ?? fa.proveedor)?.trim();
  return t ? t : null;
}

/**
 * H5-8: nombre comercial y razón social de una factura. Razón social = el literal impreso (si falta, el nombre
 * resuelto); nombre comercial = proveedor_comercial.ts con el CIF de la factura (cifFactura) y ese literal.
 */
export function nombreProveedorFactura(fa: Pick<FacturaResumen, 'proveedor_cif' | 'proveedor_nif_documental' | 'proveedor_literal' | 'proveedor'>): NombreProveedor {
  const razon = (fa.proveedor_literal ?? fa.proveedor)?.trim() || null;
  return { proveedor_comercial: nombreComercial(cifFactura(fa.proveedor_cif, fa.proveedor_nif_documental), razon), proveedor_razon_social: razon };
}

/** Etiqueta = literal más frecuente (empate: alfabético); resto = alias. */
export function etiquetaYAlias(literales: (string | null)[]): { etiqueta: string; alias: string[] } {
  const n = new Map<string, number>();
  for (const l of literales) if (l !== null) n.set(l, (n.get(l) ?? 0) + 1);
  const orden = [...n.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  if (orden.length === 0) return { etiqueta: SIN_IDENTIFICAR, alias: [] };
  return { etiqueta: orden[0][0], alias: orden.slice(1).map(([l]) => l).sort((a, b) => a.localeCompare(b)) };
}

interface GrupoFacturas { grupo: GrupoProveedor; etiqueta: string; comercial: string | null; alias: string[]; facturas: FacturaResumen[] }

/**
 * Agrupa facturas por CIF (o id R9 si no tienen). Orden: con CIF, luego sin CIF con id, al final sin identificar.
 * El grupo "sin identificar" mezcla proveedores distintos: su etiqueta es fija y sus literales van como alias.
 */
export function agruparFacturasPorProveedor(facturas: FacturaResumen[]): GrupoFacturas[] {
  const m = new Map<string, { grupo: GrupoProveedor; facturas: FacturaResumen[] }>();
  for (const fa of facturas) {
    const g = grupoFactura(fa);
    const e = m.get(g.clave) ?? { grupo: g, facturas: [] };
    e.facturas.push(fa);
    m.set(g.clave, e);
  }
  const rango = (g: GrupoProveedor) => (g.clave === 'sin_identificar' ? 2 : g.sin_cif ? 1 : 0);
  return [...m.values()]
    .map((e) => {
      const ea = etiquetaYAlias(e.facturas.map(literalFactura));
      // H5-8: "sin identificar" mezcla proveedores: nunca nombre comercial.
      return e.grupo.clave === 'sin_identificar'
        ? { ...e, etiqueta: SIN_IDENTIFICAR, comercial: null, alias: [...new Set(e.facturas.map(literalFactura).filter((l): l is string => l !== null))].sort((a, b) => a.localeCompare(b)) }
        : { ...e, ...ea, comercial: nombreComercialGrupo(e.facturas.map((fa) => nombreProveedorFactura(fa).proveedor_comercial)) };
    })
    .sort((a, b) => rango(a.grupo) - rango(b.grupo) || (a.comercial ?? a.etiqueta).localeCompare(b.comercial ?? b.etiqueta)
      || a.grupo.clave.localeCompare(b.grupo.clave));
}

// ---------------------------------------------------------------------------
// Incidencias en lenguaje llano (H4b)
// ---------------------------------------------------------------------------

/**
 * H4d: código de incidencia → texto llano. Significado leído en el motor (src/ y sql/migrations/; origen en cada
 * línea). La persistencia (migración 28) guarda en mensaje_usuario la `descripcion` técnica o el propio código, así
 * que nunca se muestra mensaje_usuario: un código sin entrada es TEXTO_SIN_TRADUCCION.
 */
export const TEXTO_INCIDENCIA: Readonly<Record<string, string>> = {
  // Lectura del PDF (src/facturas/motores/base.py, motor_local/servicio.py, normalizador_v2/pipeline.py)
  ARCHIVO_NO_ENCONTRADO: 'No se ha encontrado el archivo del PDF', // motores/base.py:153
  RUTA_NO_ES_ARCHIVO: 'La ruta del PDF no corresponde a un archivo', // motores/base.py:161
  FORMATO_NO_ADMITIDO: 'El archivo no tiene un formato admitido', // motores/base.py:169
  RESULTADO_INVALIDO: 'La lectura del PDF ha dado un resultado no válido', // motores/base.py:214
  ERROR_PROCESAMIENTO: 'Ha fallado el procesamiento del PDF', // motores/base.py:228
  PENDIENTE_OCR: 'El PDF es una imagen sin texto: hay que leerlo como imagen', // motor_local/servicio.py:43
  LAYOUT_NO_RECONOCIDO: 'No se reconoce el formato de esta factura', // motor_local/servicio.py:43
  LAYOUT_DESCONOCIDO: 'No se reconoce el formato de esta factura', // adaptadores/alliance.py:998, gold_pequenos.py:237
  LAYOUT_AMBIGUO: 'El formato de la factura encaja con varios proveedores y no se sabe cuál aplicar', // motor_local/servicio.py:37
  SEGUNDA_LECTURA_FALLIDA: 'No se ha podido leer el PDF; se volverá a intentar automáticamente', // normalizador_v2/pipeline.py:293
  RESUMEN_FISCAL_OCR_INCOMPLETO: 'El resumen de impuestos no se ha podido leer completo en la imagen', // adaptadores/guimera.py:150
  TOTALES_IMPUESTOS_OCR_INCOMPLETOS: 'Los totales de impuestos no se han podido leer completos en la imagen', // adaptadores/guimera.py:191
  DETALLE_OCR_PARCIAL: 'Alguna línea de la factura no se ha podido leer completa en la imagen', // adaptadores/guimera.py:323
  CAMPOS_DETALLE_NO_RECUPERADOS_OCR: 'Faltan datos de una línea que no se han podido leer en la imagen', // adaptadores/guimera.py:322
  // Datos de la factura
  VALOR_SIN_EVIDENCIA: 'Un dato de la factura no tiene respaldo legible en el documento', // normalizador_v2/normalizador_general.py:803
  CAMPOS_PENDIENTES_TRAS_EXTRACCION: 'Faltan datos de la factura después de leerla', // runtime_supabase/extraccion_productiva.py:108
  MONEDA_NO_DOCUMENTADA: 'La factura no indica la moneda', // adaptadores/alliance.py:399, cofares.py:158, fedefarma.py:267, hefame.py:377
  PROVEEDOR_NIF_NO_DOCUMENTADO: 'La factura no indica el CIF del proveedor', // adaptadores/cofares.py:156
  PROVEEDOR_DIRECCION_NO_DOCUMENTADA: 'La factura no indica la dirección del proveedor', // adaptadores/cofares.py:157
  TIPOS_FISCALES_NO_DOCUMENTADOS: 'La factura no indica los tipos de IVA', // adaptadores/hefame.py:378
  // Vencimientos
  IMPORTE_VENCIMIENTO_NO_DOCUMENTADO: 'Un vencimiento de la factura no indica su importe', // adaptadores/alliance.py:400, cofares.py:159
  IMPORTE_VENCIMIENTO_NO_VISIBLE: 'Un vencimiento no muestra su importe en el documento', // adaptadores/historicos_gold1.py:558
  VENCIMIENTO_CONTRADICTORIO_ENTRE_HOJAS: 'Un vencimiento aparece con importes distintos en distintas hojas de la factura', // adaptadores/alliance.py:397
  // Albaranes, cargos y abonos
  SENTIDO_NO_DOCUMENTADO: 'La factura no indica si un movimiento es un cargo o un abono', // normalizador_v2/validadores.py:215, alliance.py:389
  SENTIDO_NO_ETIQUETADO_DOCUMENTALMENTE: 'El documento no indica si una línea es un cargo o un abono', // adaptadores/guimera.py:219
  IMPORTE_MOVIMIENTO_NO_DOCUMENTADO: 'Un cargo o abono de la factura no indica su importe', // adaptadores/cofares.py:166
  CATEGORIA_MOVIMIENTO_NO_DECIDIDA: 'Hay un cargo o abono de la factura que no se sabe clasificar', // adaptadores/fedefarma.py:270
  CANDIDATO_ALBARAN_NO_PROMOVIDO: 'Hay filas de la factura que parecen albaranes, pero no se han podido confirmar', // adaptadores/alliance.py:372
  TIPO_PEDIDO_NO_CERTIFICADO: 'Hay filas de la factura con un tipo de pedido que el sistema no reconoce; no se han tomado como albaranes', // adaptadores/alliance.py:41
  SENTIDO_O_SIGNO_NO_COHERENTE: 'Hay filas de la factura cuyo cargo, abono o signo no cuadra; no se han tomado como albaranes', // adaptadores/alliance.py:42
  FILA_IMPORTE_CERO_INFORMATIVA: 'Hay filas con importe 0 que solo son informativas; no se han tomado como albaranes', // adaptadores/alliance.py:380
  ROL_FILA_INDETERMINADO: 'Hay una fila de la factura que no se sabe si es un albarán u otro concepto', // adaptadores/alliance.py:814
  FILAS_DUPLICADAS_EVIDENCIA_IDENTICA: 'Había albaranes repetidos idénticos en el documento; se han contado una sola vez', // motor_local/servicio.py:73
  ALBARANES_CONSUMIBLES_SOLO_REFERENCIA_DOCUMENTAL: 'Los albaranes de esta factura de consumibles solo constan como referencia y no se cuadran', // adaptadores/hplus_consumo.py:294
  COMPONENTE_DOCUMENTAL_AUSENTE: 'Falta en el documento un dato necesario para cuadrar la factura', // motor_local/conciliacion.py:56
  DIFERENCIA_CONCILIACION_NO_EXPLICADA: 'Los importes del documento no suman el total y no se explica la diferencia', // motor_local/conciliacion.py:65
  // Facturas repetidas o varias lecturas
  POSIBLE_DUPLICADO: 'Puede que esta factura esté repetida en otro PDF', // sql/migrations/13_cf_backfill_compatibilidad.sql:61
  DUPLICADO_CONFLICTIVO: 'La misma factura aparece dos veces en el PDF con datos distintos', // normalizador_v2/multifactura.py:68
  CONFLICTO_ENTRE_REPRESENTACIONES: 'Dos lecturas de la misma factura no coinciden', // normalizador_v2/consolidacion_representaciones.py:158
  EQUIVALENCIA_DOCUMENTAL_INSUFICIENTE: 'No se puede confirmar si dos lecturas son la misma factura', // normalizador_v2/consolidacion_representaciones.py:159
  REPRESENTACIONES_CONSOLIDADAS: 'Se han unido varias lecturas de la misma factura', // normalizador_v2/consolidacion_representaciones.py:174
};

/** Texto de un código sin significado claro en el motor (el código va aparte como etiqueta secundaria). */
export const TEXTO_SIN_TRADUCCION = 'Aviso técnico del motor (ver detalle)';

/** Texto llano de una incidencia. CANDIDATO_ALBARAN_NO_PROMOVIDO se precisa con su motivo (detalle_tecnico.motivo). */
export function textoIncidencia(i: Pick<Incidencia, 'codigo'> & { detalle_tecnico?: unknown }): string {
  if (i.codigo === 'CANDIDATO_ALBARAN_NO_PROMOVIDO') {
    const d = i.detalle_tecnico;
    const motivo = d && typeof d === 'object' && !Array.isArray(d) ? (d as Record<string, unknown>).motivo : null;
    if (typeof motivo === 'string' && Object.hasOwn(TEXTO_INCIDENCIA, motivo)) return TEXTO_INCIDENCIA[motivo];
  }
  return Object.hasOwn(TEXTO_INCIDENCIA, i.codigo) ? TEXTO_INCIDENCIA[i.codigo] : TEXTO_SIN_TRADUCCION;
}

/**
 * Códigos que nunca salen en Inicio ni en sus contadores; solo en el detalle de factura (H4d/H4d-2, decisión de Pío).
 * Son informativos: la persistencia los guarda como AVISO aunque el motor los emita como INFO (migración 28).
 */
export const CODIGOS_SOLO_DETALLE: readonly string[] = [
  'MONEDA_NO_DOCUMENTADA',
  'REPRESENTACIONES_CONSOLIDADAS',
  'FILAS_DUPLICADAS_EVIDENCIA_IDENTICA',
  'FILA_IMPORTE_CERO_INFORMATIVA',
  'ALBARANES_CONSUMIBLES_SOLO_REFERENCIA_DOCUMENTAL',
];

/**
 * "Necesita tu atención" y contadores de Inicio: fuera las INFO y los códigos de CODIGOS_SOLO_DETALLE (solo en el
 * detalle de factura). Severidad desconocida: sí sale.
 */
export function incidenciaEnInicio(i: Pick<Incidencia, 'severidad' | 'codigo'>): boolean {
  return i.severidad !== 'INFO' && !CODIGOS_SOLO_DETALLE.includes(i.codigo);
}

// ---------------------------------------------------------------------------
// "Necesita tu atención" agrupado (H4d)
// ---------------------------------------------------------------------------

/**
 * Orden fijo de grupos (decisión de Pío). 6 y 7: un grupo por código de incidencia. Los PDF sin automatizar
 * (PROVEEDOR_NO_SOPORTADO) no salen aquí (H4d-2): solo en el contador gris "Sin automatizar" y en el mapa de
 * Proveedores.
 */
export const CATEGORIAS_ATENCION = {
  DIFERENCIA_ALBARANES: { orden: 1, titulo: 'Diferencia con albaranes', color: 'rojo' },
  DOCUMENTOS_DEFECTO: { orden: 2, titulo: 'Documentos con defecto', color: 'rojo' },
  DUPLICADO_FARMATIC: { orden: 3, titulo: 'Duplicados en Farmatic', color: 'naranja' },
  // H4d-3: solo vencimientos con sentido NO_DOCUMENTADO (regla de Pío); las incidencias de sentido van al nivel 7.
  VENCIMIENTO_SIN_SENTIDO: { orden: 4, titulo: 'Vencimiento sin cargo/abono documentado', color: 'naranja' },
  ALBARAN_NO_EN_FARMATIC: { orden: 5, titulo: 'Albarán facturado que ya no está en Farmatic', color: 'naranja' },
  INCIDENCIA_ERROR: { orden: 6, titulo: 'Incidencia', color: 'rojo' },
  INCIDENCIA_AVISO: { orden: 7, titulo: 'Aviso', color: 'naranja' },
  CORRECCION_APROBADA: { orden: 8, titulo: 'Correcciones de albarán aprobadas', color: 'gris' },
} as const satisfies Record<string, { orden: number; titulo: string; color: Color }>;
export type CategoriaAtencion = keyof typeof CATEGORIAS_ATENCION;

/** Incidencias del motor sobre el sentido de un movimiento o línea: nivel 7, un grupo por código, nunca en rojo (H4d-3). */
export const CODIGOS_SENTIDO = ['SENTIDO_NO_DOCUMENTADO', 'SENTIDO_NO_ETIQUETADO_DOCUMENTALMENTE'];
/** Códigos que nunca van en rojo aunque la incidencia sea ERROR (aviso de duplicado y de sentido). */
const CODIGOS_NUNCA_ROJO = ['POSIBLE_DUPLICADO', ...CODIGOS_SENTIDO];
/** Texto del grupo 4 (H4d-3, decisión de Pío). */
export const TEXTO_VENCIMIENTO_SIN_SENTIDO = 'No se sabe si esta factura es un pago o un abono; no se suma en el cashflow';

export interface CasoAtencion {
  texto: string;
  /** Solo en diferencias con albaranes: diferencia tal como la dejó el motor (null = no evaluable). */
  diferencia_motor?: Importe;
  /** Solo en duplicados en Farmatic: importe (PUC) de cada albarán. */
  importe_duplicado?: Importe;
  proveedor: string | null;
  /** H5-8: solo en casos de una factura (si no, null). */
  proveedor_comercial: string | null;
  proveedor_razon_social: string | null;
  /** Número de factura, de albarán o archivo. */
  referencia: string;
  /** Código técnico (etiqueta pequeña secundaria). */
  codigo: string | null;
  fecha: string | null;
  factura_id: string | null;
  documento_id: string | null;
  /** Destino del enlace. */
  enlace: string;
}

export interface GrupoAtencion {
  clave: string;
  categoria: CategoriaAtencion;
  orden: number;
  titulo: string;
  color: Color;
  casos: CasoAtencion[];
}

/** Alertas (todas con regla validada por Pío): las mismas en Inicio y en la bandeja. */
export function construirAlertas(f: Filas): Alerta[] {
  const out: Alerta[] = [];
  for (const r of filas(f, 'alertas_albaran_no_en_farmatic')) {
    out.push({
      tipo: 'ALBARAN_FACTURADO_NO_EN_FARMATIC',
      validacion: 'VALIDADA',
      color: 'rojo',
      titulo: 'Albarán facturado que ya no está en Farmatic',
      id_contadores: [entero(r.id_contador) ?? 0],
      numero_albaran: texto(r.numero_albaran),
      proveedor: texto(r.proveedor_factura) ?? texto(r.proveedor),
      factura_id: texto(r.factura_id),
      numero_factura: texto(r.numero_factura),
      fecha: texto(r.detectado_at),
      detalle: {
        cambio_id: entero(r.cambio_id), motivo: texto(r.motivo), origen: texto(r.origen),
        conciliacion_id: texto(r.conciliacion_id), id_proveedor: texto(r.id_proveedor),
        fecha_albaran: texto(r.fecha), importe_puc: importe(r.importe_puc),
      },
    });
  }
  for (const r of filas(f, 'alertas_duplicado_farmatic')) {
    const det: AlbaranFarmatic[] = (Array.isArray(r.detalle) ? (r.detalle as Fila[]) : []).map((d) => ({
      id_contador: entero(d.id_contador), numero_albaran: texto(d.numero_albaran),
      id_proveedor: texto(d.id_proveedor), proveedor: texto(d.proveedor),
      fecha: texto(d.fecha), importe_puc: importe(d.importe_puc),
    }));
    for (const g of gruposDuplicadoFarmatic(det)) {
      const fechas = g.map((x) => x.fecha).filter((x): x is string => x !== null).sort();
      out.push({
        tipo: 'POSIBLE_DUPLICADO_FARMATIC',
        validacion: 'VALIDADA',
        color: 'naranja',
        titulo: 'Albarán duplicado en Farmatic',
        id_contadores: g.map((x) => x.id_contador ?? 0),
        numero_albaran: numeroAlbaranBase(g[0].numero_albaran as string),
        proveedor: g[0].proveedor,
        factura_id: null,
        numero_factura: null,
        fecha: fechas.length ? fechas[fechas.length - 1] : null,
        detalle: {
          regla: 'B: mismo proveedor + mismo número sin letra final + mismo importe',
          id_proveedor_comparable: idProveedorR9(g[0].id_proveedor),
          importe_puc: g[0].importe_puc,
          albaranes: g.length,
          filas: g,
        },
      });
    }
  }
  for (const r of filas(f, 'alertas_correcciones_aprobadas')) {
    const aplicada = texto(r.aplicada_at) !== null;
    out.push({
      tipo: 'CORRECCION_APROBADA',
      validacion: 'VALIDADA',
      color: aplicada ? 'verde' : 'azul',
      titulo: aplicada ? 'Corrección de albarán aprobada y aplicada' : 'Corrección de albarán aprobada, pendiente de aplicar',
      id_contadores: [entero(r.id_contador) ?? 0],
      numero_albaran: texto(r.numero_albaran),
      proveedor: texto(r.proveedor),
      factura_id: null,
      numero_factura: null,
      fecha: texto(r.aplicada_at) ?? texto(r.aprobado_at),
      detalle: {
        aprobacion_id: entero(r.aprobacion_id), motivo: texto(r.motivo), cambio: r.cambio ?? null,
        aprobado_por: texto(r.aprobado_por), aprobado_at: texto(r.aprobado_at), referencia: texto(r.referencia),
        aplicada_at: texto(r.aplicada_at), valores_anteriores: r.valores_anteriores ?? null,
        valores_nuevos: r.valores_nuevos ?? null,
      },
    });
  }
  return out;
}

const enlaceFactura = (id: string | null) => (id ? `/facturas/${id}` : '/facturas');

/**
 * H4d: "Necesita tu atención" agrupado. Una fila por tipo (categoría fija; en 6 y 7, una por código), con sus casos
 * del más reciente al más antiguo. Orden de grupos: el de CATEGORIAS_ATENCION; a igualdad (6 y 7), el grupo con el
 * caso más reciente primero.
 */
export function construirAtencion(facturas: FacturaResumen[], documentos: DocumentoPdf[], incidencias: Incidencia[], alertas: Alerta[],
  vencimientos: Vencimiento[]): GrupoAtencion[] {
  const grupos = new Map<string, GrupoAtencion>();
  const anadir = (categoria: CategoriaAtencion, caso: CasoAtencion, codigoGrupo?: string, tituloGrupo?: string, color?: Color) => {
    const clave = codigoGrupo ? `${categoria}:${codigoGrupo}` : categoria;
    const def = CATEGORIAS_ATENCION[categoria];
    const g = grupos.get(clave) ?? { clave, categoria, orden: def.orden, titulo: tituloGrupo ?? def.titulo, color: color ?? def.color, casos: [] };
    g.casos.push(caso);
    grupos.set(clave, g);
  };
  // H5-8: nombre comercial y razón social solo si el caso es de una factura.
  const nombreDe = (fa: FacturaResumen | null): NombreProveedor => (fa ? nombreProveedorFactura(fa) : { proveedor_comercial: null, proveedor_razon_social: null });
  const facturaPorId = (id: string | null) => (id ? facturas.find((x) => x.factura_id === id) ?? null : null);
  const factura = (fa: FacturaResumen, texto: string, codigo: string | null, fecha: string | null, extra: Partial<CasoAtencion> = {}): CasoAtencion => ({
    texto, proveedor: fa.proveedor, ...nombreDe(fa), referencia: fa.numero_factura ?? '(sin número)', codigo, fecha,
    factura_id: fa.factura_id, documento_id: fa.documento_id, enlace: enlaceFactura(fa.factura_id), ...extra,
  });

  for (const fa of facturas) {
    const c = fa.conciliacion;
    const fecha = c?.finalizado_at ?? fa.updated_at ?? fa.fecha_factura;
    // M48-WEB (defensivo): una factura que no requiere conciliación nunca da un caso de conciliación. La normalización
    // es otro eje y sigue saliendo. H7-LAB-2: tampoco una sin regla de conciliación.
    const aConciliar = !fueraDeConciliacion(fa);
    if (aConciliar && fa.estado_conciliacion_cf === 'REVISION_CONCILIACION') {
      anadir('DIFERENCIA_ALBARANES', factura(fa, 'Se han agotado los intentos de conciliar la factura con sus albaranes',
        c?.resultado ?? fa.estado_conciliacion_cf, fecha, { diferencia_motor: c?.diferencia ?? null }));
    } else if (aConciliar && c && c.resultado && c.resultado !== 'CONCILIADA') {
      anadir('DIFERENCIA_ALBARANES', factura(fa, c.resultado === 'NO_EVALUABLE'
        ? 'No se puede comprobar la factura contra sus albaranes' : 'La factura no cuadra con sus albaranes',
      c.resultado, fecha, { diferencia_motor: c.diferencia }));
    }
    // H4d-2: sigue en el grupo 6 pero en naranja (norma: revisión = naranja).
    if (fa.estado_normalizacion === 'REQUIERE_REVISION') {
      anadir('INCIDENCIA_ERROR', factura(fa, fa.importe_total === null ? 'Faltan datos de la factura: el total no consta en el documento'
        : 'Faltan datos de la factura', fa.estado_normalizacion, fa.updated_at ?? fa.fecha_factura), 'REQUIERE_REVISION', 'Facturas con datos por revisar', 'naranja');
    }
  }

  for (const i of incidencias.filter(incidenciaEnInicio)) {
    const fa = i.factura_id ? facturas.find((x) => x.factura_id === i.factura_id) ?? null : null;
    const doc = !fa && i.documento_id ? documentos.find((d) => d.documento_id === i.documento_id) ?? null : null;
    const caso: CasoAtencion = {
      texto: textoIncidencia(i), proveedor: fa?.proveedor ?? doc?.proveedor ?? null, ...nombreDe(fa),
      referencia: i.numero_factura ?? i.archivo_nombre ?? '', codigo: i.codigo, fecha: i.created_at,
      factura_id: i.factura_id, documento_id: i.documento_id, enlace: enlaceFactura(i.factura_id),
    };
    const titulo = Object.hasOwn(TEXTO_INCIDENCIA, i.codigo) ? TEXTO_INCIDENCIA[i.codigo] : TEXTO_SIN_TRADUCCION;
    // H4d-3: SENTIDO_NO_DOCUMENTADO y SENTIDO_NO_ETIQUETADO_DOCUMENTALMENTE, como CODIGOS_NUNCA_ROJO, van al nivel 7.
    if (i.severidad === 'AVISO' || CODIGOS_NUNCA_ROJO.includes(i.codigo)) anadir('INCIDENCIA_AVISO', caso, i.codigo, titulo);
    else anadir('INCIDENCIA_ERROR', caso, i.codigo, titulo); // ERROR o severidad desconocida: falla cerrado, en rojo.
  }

  // H4d-3, grupo 4: un caso por vencimiento con sentido NO_DOCUMENTADO (regla de Pío, solo el tipo documental).
  for (const v of vencimientos.filter((x) => x.sentido === 'NO_DOCUMENTADO')) {
    const fa = facturas.find((x) => x.factura_id === v.factura_id) ?? null;
    anadir('VENCIMIENTO_SIN_SENTIDO', {
      texto: TEXTO_VENCIMIENTO_SIN_SENTIDO, proveedor: fa?.proveedor ?? v.proveedor, ...nombreDe(fa),
      referencia: [v.numero_factura ?? '(sin número)', v.vencimientos_factura > 1 ? `vencimiento ${v.orden ?? '?'} de ${v.vencimientos_factura}` : null]
        .filter(Boolean).join(' · '),
      codigo: null, fecha: v.fecha_vencimiento, factura_id: v.factura_id, documento_id: fa?.documento_id ?? null,
      enlace: enlaceFactura(v.factura_id),
    });
  }

  for (const d of documentos) {
    const caso: CasoAtencion = {
      texto: '', proveedor: d.proveedor, ...nombreDe(null), referencia: d.archivo_nombre ?? '', codigo: d.ultimo_error_codigo ?? d.estado_lectura,
      fecha: d.fecha_importacion, factura_id: null, documento_id: d.documento_id, enlace: '/facturas',
    };
    // Los PROVEEDOR_NO_SOPORTADO no entran (H4d-2): contador "Sin automatizar" y mapa de Proveedores.
    if (LECTURA_CON_DEFECTO.includes(d.estado_lectura)) {
      anadir('DOCUMENTOS_DEFECTO', { ...caso, texto: d.estado_lectura === 'REVISION' ? 'El PDF necesita revisión manual' : 'No se ha podido leer el PDF' });
    }
  }

  for (const a of alertas) {
    const num = a.numero_albaran ?? '(sin número)';
    const base = { proveedor: a.proveedor, ...nombreDe(facturaPorId(a.factura_id)), codigo: null, fecha: a.fecha, factura_id: a.factura_id, documento_id: null,
      enlace: a.factura_id ? enlaceFactura(a.factura_id) : '/conciliacion' };
    if (a.tipo === 'POSIBLE_DUPLICADO_FARMATIC') {
      const filasDup = (a.detalle.filas as AlbaranFarmatic[] | undefined) ?? [];
      anadir('DUPLICADO_FARMATIC', { ...base, texto: `El albarán ${num} está ${a.id_contadores.length} veces en Farmatic con el mismo importe`,
        referencia: filasDup.map((f) => f.numero_albaran).filter(Boolean).join(', '), importe_duplicado: (a.detalle.importe_puc as Importe | undefined) ?? null });
    } else if (a.tipo === 'ALBARAN_FACTURADO_NO_EN_FARMATIC') {
      anadir('ALBARAN_NO_EN_FARMATIC', { ...base, texto: `El albarán ${num} está en una factura, pero ya no aparece en Farmatic`,
        referencia: a.numero_factura ?? '' });
    } else {
      anadir('CORRECCION_APROBADA', { ...base, texto: a.color === 'verde' ? `Se aplicó la corrección aprobada del albarán ${num}`
        : `La corrección aprobada del albarán ${num} está pendiente de aplicar`, referencia: num });
    }
  }

  const reciente = (x: CasoAtencion, y: CasoAtencion) =>
    (x.fecha === null ? 1 : 0) - (y.fecha === null ? 1 : 0) || (y.fecha ?? '').localeCompare(x.fecha ?? '') || x.referencia.localeCompare(y.referencia);
  const lista = [...grupos.values()];
  for (const g of lista) g.casos.sort(reciente);
  return lista.sort((a, b) => a.orden - b.orden || reciente(a.casos[0], b.casos[0]) || a.clave.localeCompare(b.clave));
}

/** Facturas con aviso de posible duplicado (incidencia POSIBLE_DUPLICADO abierta o alerta de duplicado con factura). */
export function facturasPosibleDuplicado(incidencias: Incidencia[], alertas: Alerta[]): Set<string> {
  const s = new Set<string>();
  for (const i of incidencias) if (i.codigo === 'POSIBLE_DUPLICADO' && i.estado === 'ABIERTA' && i.factura_id) s.add(i.factura_id);
  for (const a of alertas) if (a.tipo === 'POSIBLE_DUPLICADO_FARMATIC' && a.factura_id) s.add(a.factura_id);
  return s;
}

function ahora(): string {
  return new Date().toISOString();
}

// ---------------------------------------------------------------------------
// H8: «para revisar» de la noche automática (cf_noches_automaticas.para_revisar, migración 36)
// ---------------------------------------------------------------------------

/**
 * Diferencia simulada del motor (texto con 4 decimales, p. ej. "118.1600") en euros, SIN recalcular: 2 decimales, o los
 * 4 si el 3.º y el 4.º no son cero ("118.1600" → "118,16"; "0.0349" → "0,0349"; "-1234.5000" → "-1.234,50").
 * null si el valor no es un decimal legible o trae cifras no nulas más allá del 4.º decimal (se ve en la evidencia).
 */
export function formatoDiferenciaNoche(v: unknown): string | null {
  const s = typeof v === 'number' && Number.isFinite(v) ? String(v) : typeof v === 'string' ? v.trim() : null;
  if (s === null) return null;
  const m = /^(-?)(\d+)(?:\.(\d+))?$/.exec(s);
  if (!m) return null;
  const dec = (m[3] ?? '').padEnd(4, '0');
  if (/[1-9]/.test(dec.slice(4))) return null;
  const enteros = m[2].replace(/^0+(?=\d)/, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const decimales = dec.slice(2, 4) === '00' ? dec.slice(0, 2) : dec.slice(0, 4);
  return `${m[1]}${enteros},${decimales}`;
}

export const TEXTO_REVISAR_NOCHE = {
  NO_ALLIANCE: 'Proveedor aún sin conciliación automática',
  R18_PENDIENTE: 'Pendiente de la regla R18',
  OTRO: 'Elemento de la noche sin descripción (ver evidencia técnica)',
} as const;

/** Texto llano de un elemento de la noche (valor del motor tal cual; nunca se recalcula). */
export function textoRevisarNoche(tipo: TipoRevisarNoche, el: Record<string, unknown>): string {
  if (tipo === 'DIFERENCIA') {
    const v = formatoDiferenciaNoche(el.diferencia);
    return v === null ? 'Diferencia simulada (valor en la evidencia técnica)' : `Diferencia simulada de ${v} €`;
  }
  if (tipo === 'DEFECTO') {
    const n = el.intentos;
    const intentos = typeof n === 'number' ? n : typeof n === 'string' && /^\d+$/.test(n) ? Number(n) : null;
    return intentos === null || !Number.isSafeInteger(intentos) ? 'Documento con defecto'
      : `Documento con defecto tras ${intentos} ${intentos === 1 ? 'intento' : 'intentos'}`;
  }
  return TEXTO_REVISAR_NOCHE[tipo];
}

// ---------------------------------------------------------------------------
// H8: albaranes de Farmatic sin factura (pestaña «Sin factura»)
// ---------------------------------------------------------------------------

/** Proveedor con lector en TS, igual que SQL_ID_PROVEEDOR_LECTOR: id R9 y ECO360 (154) = Alliance (2). */
export function idProveedorLector(v: string | null): string | null {
  const r = idProveedorR9(v);
  return r === '154' ? '2' : r;
}

/** Días enteros entre dos fechas YYYY-MM-DD (hoy − fecha), en UTC para no depender del huso. */
export function diasEntre(fecha: string, hoy: string): number {
  return Math.round((Date.parse(`${hoy.slice(0, 10)}T00:00:00Z`) - Date.parse(`${fecha.slice(0, 10)}T00:00:00Z`)) / 86_400_000);
}

const resumenVacio = (): ResumenAlbaranes => ({ albaranes: 0, importe: null, sin_importe: 0 });
function sumarResumen(r: ResumenAlbaranes, albaranes: number, importeV: Importe, sinImporte: number): void {
  r.albaranes += albaranes;
  r.sin_importe += sinImporte;
  if (importeV !== null) r.importe = Math.round(((r.importe ?? 0) + importeV) * 10000) / 10000;
}
const porImporte = (a: Importe, b: Importe) => (a === null ? 1 : 0) - (b === null ? 1 : 0) || (b ?? 0) - (a ?? 0);

/**
 * Pestaña «Sin factura». Con lector: los albaranes de más de `dias` días son alerta (naranja), con su antigüedad e
 * importe; los recientes y los anteriores a lo que cubren las facturas leídas solo se cuentan. Sin lector (o sin
 * proveedor comparable): gris, una línea por proveedor. Importe ausente = null (se cuenta aparte), nunca 0.
 * H8-3: las filas llegan agregadas por (grupo, proveedor); el grupo lo asigna el SQL (también la alerta, con
 * current_date) y aquí solo se calcula la antigüedad del detalle para mostrarla. Falla cerrado si una clase no se
 * reconoce, si falta el TOTAL, si los grupos no suman el total o si el detalle no es el esperado.
 */
export function construirSinFactura(rows: Fila[], facts: FacturaResumen[], hoy: string, dias = DIAS_ALERTA_SIN_FACTURA): SinFactura {
  // Nombre del proveedor con lector: el comercial de sus facturas (si lo hay); si no, el literal de Farmatic.
  const nombreDe = new Map<string, string>();
  for (const fa of facts) {
    const idp = idProveedorLector(fa.id_proveedor_albaranes);
    if (idp === null || nombreDe.has(idp)) continue;
    // H8-4: solo el nombre comercial; si no lo hay, el del literal de Farmatic (nombreProveedorFarmatic).
    const nombre = nombreProveedorFactura(fa).proveedor_comercial;
    if (nombre) nombreDe.set(idp, nombre);
  }
  // H8-5: literal de Farmatic sin prefijo debajo del nombre, solo si dice otra cosa (p. ej. ALLIANCE · SAFA).
  const secundario = (nombre: string, literalFarmatic: string | null) => razonSocialSecundaria(nombre, literalFarmaticSinPrefijo(literalFarmatic));
  const con = new Map<string, ProveedorConLector>();
  const conDe = (idp: string, literal: string | null, literalFarmatic: string | null, desde: string | null): ProveedorConLector => {
    const nombre = nombreDe.get(idp) ?? literal ?? `Proveedor ${idp}`;
    const p = con.get(idp) ?? { clave: idp, proveedor: nombre, desde, alertas: [],
      alertas_total: 0, importe_alertas: null, alertas_sin_importe: 0, recientes: resumenVacio(), anteriores: resumenVacio(),
      sin_desde: resumenVacio(), detalle_sin_desde: [], literal_farmatic: secundario(nombre, literalFarmatic) };
    if (p.desde === null && desde !== null) p.desde = desde;
    con.set(idp, p);
    return p;
  };
  const leidosMap = new Map<string, ProveedorLeidoSinConciliacion>();
  const leidoDe = (idp: string, literal: string | null, literalFarmatic: string | null, desde: string | null): ProveedorLeidoSinConciliacion => {
    const nombre = nombreDe.get(idp) ?? literal ?? `Proveedor ${idp}`;
    const p = leidosMap.get(idp) ?? { clave: idp, proveedor: nombre, desde,
      albaranes: 0, importe: null, sin_importe: 0, fecha_ultima: null, anteriores: resumenVacio(), detalle: [],
      literal_farmatic: secundario(nombre, literalFarmatic) };
    if (p.desde === null && desde !== null) p.desde = desde;
    leidosMap.set(idp, p);
    return p;
  };
  // H8-5: detalle por (grupo, proveedor) y el recuento con el que debe cuadrar.
  // H8-6: + el tipo de devolución en bloque (null en los demás grupos).
  const claveDetalle = (g: GrupoConDetalle, idp: string | null, tipo: string | null = null) => `${g}|${idp ?? ''}|${tipo ?? ''}`;
  const destinoDetalle = new Map<string, { n: number; xs: AlbaranSinFactura[] }>();
  const esperarDetalle = (g: GrupoConDetalle, idp: string | null, n: number, xs: AlbaranSinFactura[], tipo: string | null = null) => {
    const k = claveDetalle(g, idp, tipo);
    const e = destinoDetalle.get(k);
    if (e === undefined) destinoDetalle.set(k, { n, xs });
    else if (e.xs !== xs) throw new Error(`SIN_FACTURA_DETALLE_NO_CUADRA: ${g}`);
    else e.n += n;
  };
  const detalle = new Map<string, AlbaranSinFactura[]>();
  const sin: ProveedorSinLector[] = [];
  const traspasos: ProveedorTraspaso[] = [];
  const bloques = new Map<TipoAbonoEnBloque, TipoDevolucionBloque>(TIPOS_ABONO_EN_BLOQUE.map((t) => [t,
    { tipo: t, nota: NOTA_ABONO_EN_BLOQUE[t], albaranes: 0, importe: null, sin_importe: 0, fecha_ultima: null, detalle: [] }]));
  const esTipoBloque = (t: string | null): t is TipoAbonoEnBloque => (TIPOS_ABONO_EN_BLOQUE as readonly string[]).includes(t ?? '');
  const grupos = Object.fromEntries(GRUPOS_SIN_FACTURA.map((g) => [g, resumenVacio()])) as Record<GrupoSinFactura, ResumenAlbaranes>;
  const esGrupo = (c: string | null): c is GrupoSinFactura => (GRUPOS_SIN_FACTURA as readonly string[]).includes(c ?? '');
  let total: ResumenAlbaranes | null = null;
  for (const r of rows) {
    const clase = texto(r.clase);
    const idp = texto(r.idp);
    const desde = texto(r.desde)?.slice(0, 10) ?? null;
    const n = cuenta(r.albaranes);
    const sinImp = cuenta(r.sin_importe);
    const imp = importe(r.importe);
    const literalFarmatic = texto(r.proveedor);
    // H8-4: nombre comercial por el literal de Farmatic, o el literal sin el prefijo numérico.
    const literal = nombreProveedorFarmatic(literalFarmatic);
    const fecha = texto(r.fecha)?.slice(0, 10) ?? null;
    // H8-6: el tipo solo existe (y es obligatorio) en las devoluciones en bloque; en cualquier otra fila, falla cerrado.
    const tipoBloque = texto(r.tipo_bloque);
    const deBloque = clase === 'DEVOLUCION_BLOQUE' || clase === CLASE_DETALLE_SIN_FACTURA.DEVOLUCION_BLOQUE;
    if (deBloque ? !esTipoBloque(tipoBloque) : tipoBloque !== null) throw new Error(`SIN_FACTURA_FILA_NO_RECONOCIDA: ${clase ?? 'null'} tipo ${tipoBloque ?? 'null'}`);
    if (clase === 'TOTAL') {
      if (total !== null) throw new Error('SIN_FACTURA_TOTAL_DUPLICADO');
      total = { albaranes: n, importe: imp, sin_importe: sinImp };
      continue;
    }
    const grupoDetalle = GRUPO_DE_CLASE_DETALLE.get(clase ?? '');
    if (grupoDetalle !== undefined) {
      // H8-5: el detalle sin proveedor solo existe en SIN_PROVEEDOR y en TRASPASO (que puede ir sin id).
      if (idp === null && grupoDetalle !== 'SIN_PROVEEDOR' && grupoDetalle !== 'TRASPASO') throw new Error(`SIN_FACTURA_FILA_NO_RECONOCIDA: ${clase} sin proveedor`);
      if (idp !== null && grupoDetalle === 'SIN_PROVEEDOR') throw new Error(`SIN_FACTURA_FILA_NO_RECONOCIDA: ${clase} con proveedor`);
      const k = claveDetalle(grupoDetalle, idp, tipoBloque);
      detalle.set(k, [...(detalle.get(k) ?? []), { id_contador: entero(r.id_contador), numero_albaran: texto(r.numero_albaran),
        fecha, importe: imp, dias: fecha === null ? null : diasEntre(fecha, hoy) }]);
      continue;
    }
    if (!esGrupo(clase)) throw new Error(`SIN_FACTURA_FILA_NO_RECONOCIDA: ${clase ?? 'null'}`);
    // SIN_PROVEEDOR va sin proveedor y AUSENTE puede ir con o sin él; el resto necesita proveedor (falla cerrado).
    // H8-4: TRASPASO se reconoce por el literal y puede ir sin id.
    if (idp === null && clase !== 'SIN_PROVEEDOR' && clase !== 'AUSENTE' && clase !== 'TRASPASO') throw new Error(`SIN_FACTURA_FILA_NO_RECONOCIDA: ${clase} sin proveedor`);
    sumarResumen(grupos[clase], n, imp, sinImp);
    switch (clase) {
      case 'AUTO_ALERTA': {
        const p = conDe(idp!, literal, literalFarmatic, desde);
        p.alertas_total += n;
        p.alertas_sin_importe += sinImp;
        if (imp !== null) p.importe_alertas = Math.round(((p.importe_alertas ?? 0) + imp) * 10000) / 10000;
        esperarDetalle('AUTO_ALERTA', idp, n, p.alertas);
        break;
      }
      case 'AUTO_RECIENTE': sumarResumen(conDe(idp!, literal, literalFarmatic, desde).recientes, n, imp, sinImp); break;
      case 'AUTO_ANTERIOR': sumarResumen(conDe(idp!, literal, literalFarmatic, desde).anteriores, n, imp, sinImp); break;
      case 'AUTO_SIN_DESDE': {
        const p = conDe(idp!, literal, literalFarmatic, desde);
        sumarResumen(p.sin_desde, n, imp, sinImp);
        esperarDetalle('AUTO_SIN_DESDE', idp, n, p.detalle_sin_desde);
        break;
      }
      case 'LEIDO': {
        const p = leidoDe(idp!, literal, literalFarmatic, desde);
        sumarResumen(p, n, imp, sinImp);
        if (fecha !== null && (p.fecha_ultima === null || fecha > p.fecha_ultima)) p.fecha_ultima = fecha;
        esperarDetalle('LEIDO', idp, n, p.detalle);
        break;
      }
      case 'LEIDO_ANTERIOR': sumarResumen(leidoDe(idp!, literal, literalFarmatic, desde).anteriores, n, imp, sinImp); break;
      case 'SIN_LECTOR':
      case 'SIN_PROVEEDOR': {
        const nombre = idp === null ? 'Proveedor sin identificar' : literal ?? `Proveedor ${idp}`;
        const s: ProveedorSinLector = { clave: idp, proveedor: nombre, identificado: idp !== null, albaranes: n, importe: imp,
          sin_importe: sinImp, fecha_ultima: fecha, detalle: [], literal_farmatic: idp === null ? null : secundario(nombre, literalFarmatic) };
        sin.push(s);
        esperarDetalle(clase, idp, n, s.detalle);
        break;
      }
      case 'TRASPASO': {
        // La farmacia sale de la misma configuración que usó el SQL; si el literal no casa, falla cerrado.
        const i = CLAVES_TRASPASO.indexOf(claveLiteralFarmatic(literalFarmatic) ?? '');
        if (i < 0) throw new Error('SIN_FACTURA_TRASPASO_NO_CONFIGURADO');
        const farmacia = TRASPASOS_ENTRE_FARMACIAS[i].farmacia;
        const nombre = literal ?? farmacia;
        const t: ProveedorTraspaso = { clave: idp, farmacia_origen: farmacia, proveedor: nombre, albaranes: n, importe: imp, sin_importe: sinImp,
          fecha_ultima: fecha, detalle: [], literal_farmatic: secundario(nombre, literalFarmatic) };
        traspasos.push(t);
        esperarDetalle('TRASPASO', idp, n, t.detalle);
        break;
      }
      case 'DEVOLUCION_BLOQUE': {
        // H8-6: gris, nunca alerta, fuera de la cobertura y de «pendiente de automatizar».
        const b = bloques.get(tipoBloque as TipoAbonoEnBloque)!;
        sumarResumen(b, n, imp, sinImp);
        if (fecha !== null && (b.fecha_ultima === null || fecha > b.fecha_ultima)) b.fecha_ultima = fecha;
        esperarDetalle('DEVOLUCION_BLOQUE', idp, n, b.detalle, tipoBloque);
        break;
      }
      case 'AUSENTE': break;
    }
  }
  // Falla cerrado: el total contado aparte en SQL tiene que ser la suma de los grupos.
  if (total === null) throw new Error('SIN_FACTURA_SIN_TOTAL');
  const suma = GRUPOS_SIN_FACTURA.reduce((a, g) => a + grupos[g].albaranes, 0);
  if (suma !== total.albaranes) throw new Error(`SIN_FACTURA_GRUPOS_NO_CUADRAN: total=${total.albaranes} suma_grupos=${suma}`);
  // Detalle (H8-3 alertas; H8-5 todos los bloques con desplegable): los LIMITE_DETALLE_ALERTA más antiguos de cada
  // (grupo, proveedor), ni más ni menos; un detalle sin su fila de grupo falla cerrado.
  for (const k of detalle.keys()) if (!destinoDetalle.has(k)) throw new Error('SIN_FACTURA_DETALLE_NO_CUADRA');
  for (const [k, { n, xs }] of destinoDetalle) {
    const ys = detalle.get(k) ?? [];
    if (ys.length !== Math.min(n, LIMITE_DETALLE_ALERTA)) throw new Error('SIN_FACTURA_DETALLE_NO_CUADRA');
    // Del más antiguo al más reciente; los sin fecha al final.
    xs.push(...[...ys].sort((a, b) => (a.dias === null ? 1 : 0) - (b.dias === null ? 1 : 0) || (b.dias ?? 0) - (a.dias ?? 0)
      || (a.numero_albaran ?? '').localeCompare(b.numero_albaran ?? '')));
  }
  const conLector = [...con.values()];
  const leidos = [...leidosMap.values()];
  conLector.sort((a, b) => porImporte(a.importe_alertas, b.importe_alertas) || b.alertas_total - a.alertas_total || a.proveedor.localeCompare(b.proveedor));
  sin.sort((a, b) => porImporte(a.importe, b.importe) || b.albaranes - a.albaranes || a.proveedor.localeCompare(b.proveedor));
  leidos.sort((a, b) => porImporte(a.importe, b.importe) || b.albaranes - a.albaranes || a.proveedor.localeCompare(b.proveedor));
  const totalSin = resumenVacio();
  sumarResumen(totalSin, grupos.SIN_LECTOR.albaranes, grupos.SIN_LECTOR.importe, grupos.SIN_LECTOR.sin_importe);
  sumarResumen(totalSin, grupos.SIN_PROVEEDOR.albaranes, grupos.SIN_PROVEEDOR.importe, grupos.SIN_PROVEEDOR.sin_importe);
  return {
    dias_alerta: dias,
    limite_detalle: LIMITE_DETALLE_ALERTA,
    total,
    grupos,
    traspasos: traspasos.sort((a, b) => porImporte(a.importe, b.importe) || a.proveedor.localeCompare(b.proveedor)),
    devoluciones_bloque: [...bloques.values()],
    con_lector: conLector,
    leido_sin_conciliacion: leidos,
    sin_lector: sin,
    excluidos_ausentes: { ...grupos.AUSENTE },
    totales: {
      alertas: grupos.AUTO_ALERTA.albaranes,
      importe_alertas: grupos.AUTO_ALERTA.importe,
      alertas_sin_importe: grupos.AUTO_ALERTA.sin_importe,
      leido_sin_conciliacion: { ...grupos.LEIDO },
      sin_lector: totalSin,
    },
  };
}

/**
 * Lista «para revisar» de la noche más reciente, filtrada a PIO: un elemento con factura_id solo si esa factura es de
 * PIO; si no tiene factura_id, con documento_id solo si el documento es de PIO; sin ninguno de los dos, fuera (no se
 * puede enlazar ni demostrar la farmacia: falla cerrado).
 */
export function construirRevisarNoche(filasNoche: Fila[], facts: FacturaResumen[], docs: DocumentoPdf[]): RevisarNoche {
  const por_tipo = Object.fromEntries(TIPOS_REVISAR_NOCHE.map((t) => [t, 0])) as Record<TipoRevisarNoche, number>;
  const fila = filasNoche[0];
  if (fila === undefined) return { fecha: null, lista_valida: true, elementos: [], por_tipo };
  const fecha = texto(fila.fecha)?.slice(0, 10) ?? null;
  let lista: unknown = fila.para_revisar;
  if (typeof lista === 'string') { try { lista = JSON.parse(lista); } catch { lista = null; } }
  if (!Array.isArray(lista)) return { fecha, lista_valida: false, elementos: [], por_tipo };
  const factDe = new Map(facts.map((f) => [f.factura_id.toLowerCase(), f]));
  const docDe = new Map(docs.map((d) => [d.documento_id.toLowerCase(), d]));
  const elementos: ElementoRevisarNoche[] = [];
  for (const x of lista) {
    if (x === null || typeof x !== 'object' || Array.isArray(x)) continue;
    const el = x as Record<string, unknown>;
    const lit = typeof el.tipo === 'string' ? el.tipo : null;
    const tipo: TipoRevisarNoche = lit !== null && (TIPOS_REVISAR_NOCHE as readonly string[]).includes(lit) && lit !== 'OTRO'
      ? lit as TipoRevisarNoche : 'OTRO';
    const fid = typeof el.factura_id === 'string' ? el.factura_id.toLowerCase() : null;
    const did = typeof el.documento_id === 'string' ? el.documento_id.toLowerCase() : null;
    const fa = fid !== null ? factDe.get(fid) : undefined;
    const doc = fid === null && did !== null ? docDe.get(did) : undefined;
    if (fa === undefined && doc === undefined) continue;
    const nombre = fa ? nombreProveedorFactura(fa) : { proveedor_comercial: null, proveedor_razon_social: null };
    elementos.push({
      tipo,
      tipo_literal: tipo === 'OTRO' ? (lit !== null && PATRON_CODIGO_DIAGNOSTICO.test(lit) ? lit : null) : lit,
      texto: textoRevisarNoche(tipo, el),
      factura_id: fa?.factura_id ?? null,
      numero_factura: fa ? (typeof el.numero_factura === 'string' ? el.numero_factura : fa.numero_factura) : null,
      documento_id: fa ? fa.documento_id : (doc as DocumentoPdf).documento_id,
      archivo_nombre: fa ? null : (doc as DocumentoPdf).archivo_nombre,
      ...nombre,
      enlace: fa ? enlaceFactura(fa.factura_id) : '/facturas',
      evidencia: Object.fromEntries(Object.entries(el).filter(([k]) => !['tipo', 'factura_id', 'documento_id', 'numero_factura'].includes(k))),
    });
    por_tipo[tipo] += 1;
  }
  const orden = (t: TipoRevisarNoche) => TIPOS_REVISAR_NOCHE.indexOf(t);
  elementos.sort((a, b) => orden(a.tipo) - orden(b.tipo)
    || (a.numero_factura ?? a.archivo_nombre ?? '').localeCompare(b.numero_factura ?? b.archivo_nombre ?? ''));
  return { fecha, lista_valida: true, elementos, por_tipo };
}

/**
 * H5: vencimiento del listado de Facturas. El primero con fecha >= hoy; si todos los fechados han pasado, el último
 * (vencido); si ninguno tiene fecha, el primero por orden. No recalcula importes: el importe null sigue null.
 */
export function vencimientoProximo(vs: Vencimiento[], hoy: string): { proximo: Vencimiento | null; vencido: boolean } {
  if (vs.length === 0) return { proximo: null, vencido: false };
  const fechados = vs.filter((v) => v.fecha_vencimiento !== null)
    .sort((a, b) => (a.fecha_vencimiento as string).localeCompare(b.fecha_vencimiento as string) || (a.orden ?? 0) - (b.orden ?? 0));
  const futuro = fechados.find((v) => (v.fecha_vencimiento as string).slice(0, 10) >= hoy);
  if (futuro) return { proximo: futuro, vencido: false };
  if (fechados.length) return { proximo: fechados[fechados.length - 1], vencido: true };
  return { proximo: [...vs].sort((a, b) => (a.orden ?? 0) - (b.orden ?? 0))[0], vencido: false };
}

export const construir = {
  inicio(f: Filas, generado_at: string = ahora()): InicioDTO {
    const docs = filas(f, 'documentos').map(aDocumento);
    const facts = filas(f, 'facturas').map(aFactura);
    const venc = filas(f, 'vencimientos').map(aVencimiento);
    // Inicio no muestra incidencias INFO ni MONEDA_NO_DOCUMENTADA (ni en el contador ni en "Necesita tu atención").
    const inc = filas(f, 'incidencias_abiertas').map(aIncidencia).filter(incidenciaEnInicio);
    const luna = filas(f, 'luna_mes')[0] ?? {};
    const total = sumaConocida(facts.map((x) => x.importe_total));
    // M48-WEB: la cobertura en euros no cuenta las facturas que no requieren conciliación (ni en el denominador).
    // H7-LAB-2: ni las que no tienen regla de conciliación (SIN_REGLA, aparte de NO_APLICA).
    const aConciliar = facts.filter((x) => !fueraDeConciliacion(x));
    const totalCobertura = sumaConocida(aConciliar.map((x) => x.importe_total));
    const conciliado = sumaConocida(aConciliar.filter((x) => x.estado_conciliacion_cf === 'CONCILIADA').map((x) => x.importe_total));
    const conciliacion = contar(facts.map((x) => x.estado_conciliacion_cf), ESTADOS_CONCILIACION);
    conciliacion.NO_APLICA = facts.filter(noRequiereConciliacion).length;
    conciliacion.SIN_REGLA = facts.filter(sinReglaConciliacion).length;
    const hoy = generado_at.slice(0, 10);
    const alertas = construirAlertas(f);
    // H8: las alertas de albaranes (duplicados, albarán no en Farmatic, correcciones) salen en Conciliación; en Inicio
    // solo su recuento con enlace (fuera de «Necesita tu atención»).
    const grupos = construirAtencion(facts, docs, inc, [], venc);
    // Posible duplicado: con todas las incidencias abiertas (también las que no salen en Inicio).
    const dup = facturasPosibleDuplicado(filas(f, 'incidencias_abiertas').map(aIncidencia), alertas);
    // M56B: avisos de reasignación de abonos de Dermofarm, visibles hasta que vence el cargo afectado (sin «visto»).
    const avisosAbonos = filas(f, 'abonos_avisos').map(aAvisoAbono).filter((a) => avisoAbonoVisible(a, hoy) && !esSoloFijacion(a));
    return {
      ...(avisosAbonos.length ? { avisos_abonos: avisosAbonos } : {}),
      farmacia: FARMACIA,
      generado_at,
      documentos: {
        total: docs.length,
        pendientes_procesar: docs.filter((d) => LECTURA_PENDIENTE.includes(d.estado_lectura)).length,
        con_defecto: docs.filter((d) => LECTURA_CON_DEFECTO.includes(d.estado_lectura)).length,
        sin_automatizar: docs.filter((d) => LECTURA_SIN_AUTOMATIZAR.includes(d.estado_lectura)).length,
        por_estado: contar(docs.map((d) => d.estado_lectura), ESTADOS_LECTURA),
      },
      facturas: { total: facts.length, sin_importe: total.desconocidos, importe_total_conocido: total.suma },
      requieren_revision: facts.filter((x) => x.estado_normalizacion === 'REQUIERE_REVISION' || x.estado_conciliacion_cf === 'REVISION_CONCILIACION').length,
      normalizacion: contar(facts.map((x) => x.estado_normalizacion), ESTADOS_NORMALIZACION),
      conciliacion,
      revision: contar(facts.map((x) => x.estado_revision), ESTADOS_REVISION),
      cobertura: {
        importe_facturado_conocido: totalCobertura.suma,
        importe_conciliado_conocido: conciliado.suma,
        facturas_sin_importe: totalCobertura.desconocidos,
        facturas_sin_conciliacion: facts.length - aConciliar.length,
      },
      incidencias: {
        abiertas: inc.length,
        bloqueantes: inc.filter((i) => i.bloqueante).length,
      },
      proximos_vencimientos: venc.filter((v) => v.fecha_vencimiento !== null && v.fecha_vencimiento >= hoy).slice(0, 5)
        .map((v) => {
          const fa = facts.find((x) => x.factura_id === v.factura_id);
          const n: NombreProveedor = fa ? nombreProveedorFactura(fa) : { proveedor_comercial: null, proveedor_razon_social: null };
          return { ...v, ...n, posible_duplicado: dup.has(v.factura_id) };
        }),
      atencion: { tipos: grupos.length, casos: grupos.reduce((a, g) => a + g.casos.length, 0), grupos },
      alertas,
      luna_mes: { ejecuciones: cuenta(luna.ejecuciones_luna), coste: importe(luna.coste_luna) },
      revisar_noche: construirRevisarNoche(filas(f, 'noche_revisar'), facts, docs),
      pago: PAGO_SIN_DATOS,
    };
  },

  facturas(f: Filas, generado_at: string = ahora()): FacturasDTO {
    const facts = filas(f, 'facturas').map(aFactura);
    const grupos = agruparFacturasPorProveedor(facts);
    const grupoDe = new Map<string, { clave: string; etiqueta: string }>();
    for (const g of grupos) for (const fa of g.facturas) grupoDe.set(fa.factura_id, { clave: g.grupo.clave, etiqueta: g.etiqueta });
    // H5-8: proveedor_etiqueta sigue siendo el literal del grupo; lo mostrado es el nombre comercial de la factura.
    const hoy = generado_at.slice(0, 10);
    const vencDe = new Map<string, Vencimiento[]>();
    for (const v of filas(f, 'vencimientos').map(aVencimiento)) vencDe.set(v.factura_id, [...(vencDe.get(v.factura_id) ?? []), v]);
    const dup = facturasPosibleDuplicado(filas(f, 'incidencias_abiertas').map(aIncidencia), []);
    return {
      farmacia: FARMACIA,
      generado_at,
      hoy,
      facturas: facts.map((fa) => {
        const g = grupoDe.get(fa.factura_id) as { clave: string; etiqueta: string };
        const vs = vencDe.get(fa.factura_id) ?? [];
        const { proximo, vencido } = vencimientoProximo(vs, hoy);
        return {
          ...fa, proveedor_grupo: g.clave, proveedor_etiqueta: g.etiqueta, ...nombreProveedorFactura(fa),
          proveedor_cif_comparable: cifFactura(fa.proveedor_cif, fa.proveedor_nif_documental),
          vencimiento_proximo: proximo, vencimiento_vencido: vencido, vencimientos_total: vs.length,
          vencimientos_importes: [...vs].sort((a, b) => (a.orden ?? 0) - (b.orden ?? 0)).map((v) => v.importe),
          posible_duplicado: dup.has(fa.factura_id),
        };
      }),
      proveedores_filtro: grupos.map((g) => ({ clave: g.grupo.clave, etiqueta: g.etiqueta, comercial: g.comercial, sin_cif: g.grupo.sin_cif, facturas: g.facturas.length })),
      documentos_sin_factura: filas(f, 'documentos').map(aDocumento).filter((d) => d.facturas === 0),
      pago: PAGO_SIN_DATOS,
    };
  },

  facturaDetalle(f: Filas, generado_at: string = ahora()): FacturaDetalleDTO | null {
    const cab = filas(f, 'factura_cabecera');
    if (cab.length === 0) return null;
    if (cab.length > 1) throw new Error('FACTURA_CABECERA_DUPLICADA');
    const r = cab[0];
    return {
      farmacia: FARMACIA,
      generado_at,
      factura: aFactura(r),
      documento: {
        documento_id: textoReq(r.documento_id, 'documento_id'),
        archivo_nombre: texto(r.archivo_nombre),
        archivo_ruta: texto(r.archivo_ruta),
        archivo_hash: texto(r.archivo_hash),
        numero_paginas: entero(r.numero_paginas),
        estado_lectura: texto(r.estado_lectura),
        estado_persistencia: texto(r.estado_persistencia),
        fecha_importacion: texto(r.fecha_importacion),
      },
      proveedor: {
        proveedor_cif: texto(r.proveedor_cif),
        proveedor_nif_documental: texto(r.proveedor_nif_documental),
        cif: cifFactura(texto(r.proveedor_cif), texto(r.proveedor_nif_documental)),
        ...(({ proveedor_comercial, proveedor_razon_social }) => ({ comercial: proveedor_comercial, razon_social: proveedor_razon_social }))(nombreProveedorFactura(aFactura(r))),
        id_proveedor_albaranes: texto(r.id_proveedor_albaranes),
        extractor_codigo: texto(r.proveedor_extractor_codigo),
        nivel_confianza: texto(r.proveedor_nivel_confianza),
      },
      normalizacion: {
        ejecucion_id: texto(r.normalizacion_ejecucion_id),
        disparador: texto(r.normalizacion_disparador),
        estado: texto(r.normalizacion_ejecucion_estado),
        extractor_usado: texto(r.extractor_usado),
        normalizador_version: texto(r.normalizador_version),
        uso_ocr: booleano(r.uso_ocr),
        uso_luna: booleano(r.uso_luna),
        luna_modelo: texto(r.luna_modelo),
        luna_campos: listaTexto(r.luna_campos),
        tokens_total: entero(r.tokens_total),
        coste_luna: importe(r.coste_luna),
        finalizado_at: texto(r.normalizacion_finalizada_at),
      },
      datos_extraidos: r.datos_extraidos ?? null,
      provenance: r.factura_provenance ?? null,
      lineas: filas(f, 'factura_lineas').map(aLinea),
      impuestos: filas(f, 'factura_impuestos').map((x) => aFilaImportes(x, ['base_imponible', 'cuota_iva', 'cuota_recargo_equivalencia', 'total_tramo', 'tipo_iva', 'tipo_recargo_equivalencia'])),
      vencimientos: filas(f, 'factura_vencimientos').map(aVencimiento),
      albaranes_extraidos: filas(f, 'factura_albaranes_extraidos').map((x) => aFilaImportes(x, ['importe_base', 'importe_total'])),
      movimientos: filas(f, 'factura_movimientos').map((x) => aFilaImportes(x, ['base', 'iva', 'recargo_equivalencia', 'importe'])),
      ajustes: filas(f, 'factura_ajustes').map((x) => aFilaImportes(x, ['importe'])),
      incidencias: filas(f, 'factura_incidencias').map(aIncidencia),
      historial: filas(f, 'factura_historial').map(aEvento),
      otras_facturas_pdf: filas(f, 'factura_otras_pdf').map((x) => ({
        factura_id: textoReq(x.factura_id, 'factura_id'), numero_factura: texto(x.numero_factura),
        pagina_inicio: entero(x.pagina_inicio), pagina_fin: entero(x.pagina_fin),
      })),
      pdf_original: PDF_ORIGINAL,
      pago: PAGO_SIN_DATOS,
    };
  },

  conciliacionBandeja(f: Filas, generado_at: string = ahora()): ConciliacionBandejaDTO {
    const todas = filas(f, 'facturas').map(aFactura);
    // M48-WEB: las facturas que no requieren conciliación no entran en la bandeja (ni en su orden, tramos ni coberturas);
    // solo cuentan en resumen.NO_APLICA (nota gris «N facturas sin conciliación, excluidas»). H7-LAB-2: igual las que no
    // tienen regla de conciliación (resumen.SIN_REGLA).
    const facts = todas.filter((x) => !fueraDeConciliacion(x));
    const lineas = filas(f, 'lineas').map(aLinea);
    const porFactura = new Map<string, LineaConciliacion[]>();
    for (const l of lineas) {
      const lista = porFactura.get(l.factura_id) ?? [];
      lista.push(l);
      porFactura.set(l.factura_id, lista);
    }
    // H8: grupo de proveedor (como Facturas), próximo vencimiento y marca de banco.
    const hoy = generado_at.slice(0, 10);
    const grupos = agruparFacturasPorProveedor(facts);
    const grupoDe = new Map<string, { clave: string; etiqueta: string }>();
    for (const g of grupos) for (const fa of g.facturas) grupoDe.set(fa.factura_id, { clave: g.grupo.clave, etiqueta: g.etiqueta });
    const vencDe = new Map<string, Vencimiento[]>();
    for (const v of filas(f, 'vencimientos').map(aVencimiento)) vencDe.set(v.factura_id, [...(vencDe.get(v.factura_id) ?? []), v]);
    const bandeja: FacturaBandeja[] = facts.map((fa) => {
      const ls = porFactura.get(fa.factura_id) ?? [];
      const res = fa.conciliacion?.resultado ?? null;
      // Prioridad de presentación (no recalcula nada): revisión > resultado no conciliado > pendiente > conciliada.
      let prioridad = 4;
      let color: Color = 'gris';
      if (fa.estado_conciliacion_cf === 'REVISION_CONCILIACION') { prioridad = 1; color = 'naranja'; }
      else if (fa.estado_conciliacion_cf === 'PENDIENTE_CONCILIAR' && res !== null && res !== 'CONCILIADA') { prioridad = 2; color = 'rojo'; }
      else if (fa.estado_conciliacion_cf === 'PENDIENTE_CONCILIAR') { prioridad = 3; color = 'azul'; }
      else if (fa.estado_conciliacion_cf === 'CONCILIADA') { prioridad = 5; color = 'verde'; }
      const g = grupoDe.get(fa.factura_id) as { clave: string; etiqueta: string };
      const { proximo, vencido } = vencimientoProximo(vencDe.get(fa.factura_id) ?? [], hoy);
      return {
        ...fa, ...nombreProveedorFactura(fa), prioridad, color, lineas: ls, lineas_por_estado: contar(ls.map((l) => l.estado_linea), ESTADOS_LINEA),
        proveedor_grupo: g.clave, proveedor_etiqueta: g.etiqueta, vencimiento_proximo: proximo, vencimiento_vencido: vencido, banco: BANCO_SIN_DATOS,
      };
    });
    bandeja.sort((a, b) => a.prioridad - b.prioridad || (b.fecha_factura ?? '').localeCompare(a.fecha_factura ?? '') || a.factura_id.localeCompare(b.factura_id));
    const resumen = contar(todas.map((x) => x.estado_conciliacion_cf), ESTADOS_CONCILIACION);
    resumen.NO_APLICA = todas.filter(noRequiereConciliacion).length;
    resumen.SIN_REGLA = todas.filter(sinReglaConciliacion).length;
    return { farmacia: FARMACIA, generado_at, hoy, resumen, facturas: bandeja,
      proveedores_filtro: grupos.map((x) => ({ clave: x.grupo.clave, etiqueta: x.etiqueta, comercial: x.comercial, sin_cif: x.grupo.sin_cif, facturas: x.facturas.length })),
      alertas: construirAlertas(f),
      sin_factura: construirSinFactura(filas(f, 'albaranes_sin_factura'), todas, hoy),
      revisar_noche: construirRevisarNoche(filas(f, 'noche_revisar'), todas, filas(f, 'documentos').map(aDocumento)) };
  },

  /**
   * M55-web: `noDesplegadas` = consultas del banco F2 que no se pudieron leer por relación inexistente (solo REAL; el
   * generador de fixtures las pasa para la variante «no desplegado»). Todas: «sin datos del banco todavía».
   */
  vencimientos(f: Filas, generado_at: string = ahora(), noDesplegadas: readonly NombreConsulta[] = []): VencimientosDTO {
    // H6: nombre comercial y CIF de la factura (columnas proveedor_cif, nif documental y literal de la consulta).
    // M56B: fuente cf_vencimientos_con_abonos (vencimientos + abonos de Dermofarm aplicados a su cargo del día).
    const aListado = (r: Fila, base: Vencimiento): VencimientoListado => {
      const fa = { proveedor_cif: texto(r.proveedor_cif), proveedor_nif_documental: texto(r.proveedor_nif_documental),
        proveedor_literal: texto(r.proveedor_literal), proveedor: base.proveedor };
      // H7-VENC-3 (corrección 2): fecha de la factura, para el plazo de pago de Cashflow.
      return { ...base, ...nombreProveedorFactura(fa), proveedor_cif_comparable: cifFactura(fa.proveedor_cif, fa.proveedor_nif_documental),
        fecha_factura: texto(r.fecha_factura) };
    };
    const noRestan = filas(f, 'abonos_pendientes').map(aAbonoNoResta);
    const conBanco = vencimientosConBanco(f, noDesplegadas,
      vencimientosConAbonos(filas(f, 'vencimientos_con_abonos'), filas(f, 'abonos_aplicacion').map(aAbonoMotor), noRestan, aListado));
    const v = conBanco.vencimientos;
    // M55-web: sin el paso CALCULADA → FIJADA (decisión de Pío, 30/12/2026).
    const avisos = filas(f, 'abonos_avisos').map(aAvisoAbono).filter((a) => !esSoloFijacion(a));
    const abonosDermofarm: AbonosDermofarm | null = noRestan.length || avisos.length ? { no_restan: noRestan, avisos } : null;
    const cargos = sumaConocida(v.filter((x) => x.sentido === 'CARGO' && x.importe !== null).map((x) => x.importe));
    const abonos = sumaConocida(v.filter((x) => x.sentido === 'ABONO' && x.importe !== null).map((x) => x.importe));
    return {
      farmacia: FARMACIA,
      generado_at,
      vencimientos: v,
      totales: {
        vencimientos: v.length,
        sin_importe: v.filter((x) => x.importe === null).length,
        sin_fecha: v.filter((x) => x.fecha_vencimiento === null).length,
        importe_cargos_conocido: cargos.suma,
        importe_abonos_conocido: abonos.suma,
        sentido_no_documentado: v.filter((x) => x.sentido === 'NO_DOCUMENTADO').length,
      },
      pago: PAGO_SIN_DATOS,
      ...(abonosDermofarm ? { abonos_dermofarm: abonosDermofarm } : {}),
      banco_f2: conBanco.banco,
    };
  },

  proveedores(f: Filas, generado_at: string = ahora()): ProveedoresDTO {
    const facts = filas(f, 'facturas').map(aFactura);
    const docs = filas(f, 'documentos').map(aDocumento);
    const grupos = agruparFacturasPorProveedor(facts);
    const proveedores: Proveedor[] = grupos.map(({ grupo, etiqueta, comercial, alias, facturas: fp }) => {
      const tot = sumaConocida(fp.map((x) => x.importe_total));
      const fechas = fp.map((x) => x.fecha_factura).filter((x): x is string => x !== null).sort();
      return {
        ...grupo,
        etiqueta,
        comercial,
        alias,
        facturas: fp.length,
        norm_revision: fp.filter((x) => x.estado_normalizacion === 'REQUIERE_REVISION').length,
        conc_pendiente: fp.filter((x) => x.estado_conciliacion_cf === 'PENDIENTE_CONCILIAR').length,
        conc_ok: fp.filter((x) => x.estado_conciliacion_cf === 'CONCILIADA').length,
        conc_revision: fp.filter((x) => x.estado_conciliacion_cf === 'REVISION_CONCILIACION').length,
        rev_pendiente: fp.filter((x) => x.estado_revision === 'PENDIENTE_REVISION_PIO').length,
        facturas_sin_importe: tot.desconocidos,
        importe_total_conocido: tot.suma,
        ultima_fecha_factura: fechas.length ? fechas[fechas.length - 1] : null,
      };
    });
    // Mapa PDF × estado (H4c). Con factura: el grupo de sus facturas (mismo criterio que la lista). Sin factura:
    // normalizacion_ejecuciones.proveedor_id del catálogo si lo hay; si no, una fila solo por estado. Nunca el
    // nombre de archivo (R13).
    const etiquetas = new Map(proveedores.map((p) => [p.clave, p.etiqueta]));
    const comerciales = new Map(proveedores.map((p) => [p.clave, p.comercial]));
    const mapa = new Map<string, FilaMapaDocumentos>();
    for (const d of docs) {
      let base: Omit<FilaMapaDocumentos, 'por_estado' | 'total'>;
      if (d.facturas > 0) {
        const g = grupoProveedor(d.proveedor_cif, d.id_proveedor_albaranes);
        base = { clave: g.clave, proveedor: etiquetas.get(g.clave) ?? SIN_IDENTIFICAR, comercial: comerciales.get(g.clave) ?? null, sin_cif: g.sin_cif, origen: 'FACTURAS' };
      } else if (d.proveedor_id !== null && d.proveedor !== null && d.proveedor.trim() !== '') {
        base = { clave: `catalogo:${d.proveedor_id}`, proveedor: d.proveedor.trim(), comercial: null, sin_cif: true, origen: 'CATALOGO' };
      } else {
        base = { clave: 'sin_factura_sin_proveedor', proveedor: SIN_FACTURA_SIN_PROVEEDOR, comercial: null, sin_cif: true, origen: 'SIN_PROVEEDOR' };
      }
      const fila = mapa.get(base.clave) ?? { ...base, por_estado: contar([], ESTADOS_LECTURA), total: 0 };
      fila.por_estado[d.estado_lectura] = (fila.por_estado[d.estado_lectura] ?? 0) + 1;
      fila.total += 1;
      mapa.set(base.clave, fila);
    }
    const estados = [...new Set([...ESTADOS_LECTURA, ...docs.map((d) => d.estado_lectura)])];
    const rango = (x: FilaMapaDocumentos) =>
      x.origen === 'SIN_PROVEEDOR' ? 4 : x.origen === 'CATALOGO' ? 3 : x.clave === 'sin_identificar' ? 2 : x.sin_cif ? 1 : 0;
    const filasMapa = [...mapa.values()].sort((a, b) => rango(a) - rango(b) || (a.comercial ?? a.proveedor).localeCompare(b.comercial ?? b.proveedor) || a.clave.localeCompare(b.clave));
    return { farmacia: FARMACIA, generado_at, proveedores, mapa_documentos: { estados, filas: filasMapa } };
  },

  configuracion(f: Filas, generado_at: string = ahora()): ConfiguracionDTO {
    const rs = filas(f, 'configuracion');
    if (rs.length !== 1) throw new Error(`CONFIGURACION_NO_UNICA_O_PIO_NO_HABILITADA: ${rs.length}`);
    const r = rs[0];
    return {
      farmacia: FARMACIA,
      generado_at,
      farmacia_activa: FARMACIA,
      farmacias_habilitadas: listaTexto(r.farmacias_habilitadas),
      normalizacion_automatica: booleano(r.normalizacion_automatica),
      conciliacion_automatica: booleano(r.conciliacion_automatica),
      luna_habilitada: booleano(r.luna_habilitada),
      tolerancia_conciliacion: importe(r.tolerancia_conciliacion),
      conciliacion_tolerancia_suelo: importe(r.conciliacion_tolerancia_suelo),
      conciliacion_tolerancia_por_albaran: importe(r.conciliacion_tolerancia_por_albaran),
      conciliacion_tolerancia_tope: importe(r.conciliacion_tolerancia_tope),
      normalizacion_max_intentos: entero(r.normalizacion_max_intentos),
      normalizacion_backoff: listaTexto(r.normalizacion_backoff),
      conciliacion_max_intentos: entero(r.conciliacion_max_intentos),
      conciliacion_backoff: listaTexto(r.conciliacion_backoff),
      conciliacion_r20: siNoEstricto(r.conciliacion_r20),
      updated_at: texto(r.updated_at),
    };
  },
};

/** Ejecutor de consultas que provee el adaptador REAL (una transacción READ ONLY por bloque). */
export type EjecutorBloque = <T>(trabajo: (consultar: (n: NombreConsulta, idFactura?: string) => Promise<Fila[]>) => Promise<T>) => Promise<T>;

/** Implementación del contrato sobre un ejecutor de consultas. */
export function contratoDesdeConsultas(enTransaccion: EjecutorBloque): Contrato {
  // M55-web: una consulta del banco F2 con relación inexistente (el adaptador la deja en ErrorBancoNoDesplegado, tras
  // volver a su SAVEPOINT) se anota en noDesplegadas; cualquier otro error sigue fallando cerrado.
  const cargarConBanco = (bloque: Bloque, idFactura?: string): Promise<{ f: Filas; noDesplegadas: NombreConsulta[] }> =>
    enTransaccion(async (consultar) => {
      const out: Filas = {};
      const noDesplegadas: NombreConsulta[] = [];
      for (const n of CONSULTAS_POR_BLOQUE[bloque]) {
        try {
          out[n] = await consultar(n, idFactura);
        } catch (e) {
          if (e instanceof ErrorBancoNoDesplegado && e.consulta === n && esConsultaBancoF2(n)) noDesplegadas.push(n);
          else throw e;
        }
      }
      return { f: out, noDesplegadas };
    });
  const cargar = async (bloque: Bloque, idFactura?: string): Promise<Filas> => {
    const { f, noDesplegadas } = await cargarConBanco(bloque, idFactura);
    if (noDesplegadas.length) throw new Error(`BANCO_F2_FUERA_DE_VENCIMIENTOS: ${noDesplegadas.join(', ')}`);
    return f;
  };
  return {
    inicio: async () => construir.inicio(await cargar('inicio')),
    facturas: async () => construir.facturas(await cargar('facturas')),
    facturaDetalle: async (id) => construir.facturaDetalle(await cargar('facturaDetalle', id)),
    conciliacionBandeja: async () => construir.conciliacionBandeja(await cargar('conciliacionBandeja')),
    vencimientos: async () => { const { f, noDesplegadas } = await cargarConBanco('vencimientos'); return construir.vencimientos(f, undefined, noDesplegadas); },
    proveedores: async () => construir.proveedores(await cargar('proveedores')),
    configuracion: async () => construir.configuracion(await cargar('configuracion')),
  };
}

export const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
