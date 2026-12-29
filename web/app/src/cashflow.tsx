/**
 * H7: pantalla Cashflow. Decenas (3 pasadas y 9 próximas) o meses (3 y 9); PIO, RITA o consolidado. H7-AP1: apuntes
 * manuales de la migración 40 (cashflow_apuntes.tsx): desde la celda futura de un concepto, «Añadir apunte» y la sección
 * «Apuntes manuales»; marca «a» en la celda.
 * El cálculo es el de server/cashflow/cashflow.ts: el front lo repite al cambiar «Media / Excel» (elección guardada solo
 * en este navegador). H7-REAL: importación vigente de las tablas cf_cashflow_*; sin vigente, «Todavía no hay datos
 * importados». El saldo final se abre en su desglose: banco frente a fórmulas (E7, informativa) y cuadre de control.
 */
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import type { Importe } from '../server/contrato.ts';
import { DICCIONARIO_ESTADOS } from '../server/pagos/pagos.ts';
import {
  CUENTAS_CASHFLOW, ESTADO_REVISION_PROVISIONAL, ESTADO_VALIDADA_PIO, TEXTO_FUENTE, textoOrigenVencimiento, TEXTO_POSIBLE_DUPLICADO, TEXTO_SIN_DATOS, TOLERANCIA_CUADRE_POR_IMPORTE, VISTAS_CUENTA,
  avisosColumna, calcularCashflow, celdaColumna, columnasVista, finDecena, porCategoria, resumenColumna, saldoColumna, tipoColumna, totalCategoria,
  traspasosNoCompensados, variacionMensual, variacionOperativa, TEXTO_SIN_PREVISION, type TramoOperativo, type TramoVariacion,
  type AvisoCashflow, type AvisoFactura, type CashflowDTO, type Celda, type CeldaColumna, type Columna, type Escala, type EstadoImportacion,
  type Linea, type ResultadoCashflow, type ResultadoVista, type ResumenFacturas, type TipoColumna, type VencimientoCashflow, type VistaCuenta,
} from '../server/cashflow/cashflow.ts';
import {
  MOTIVO_AMBIGUO, MOTIVO_SIN_FILA, NOTA_ABONOS_PENDIENTES, NOTA_AMBIGUOS, NOTA_SIN_FILA, TEXTO_ABONOS_PENDIENTES, TEXTO_AMBIGUOS,
  TEXTO_SIN_FILA, textoAvisoExclusion, totalVencimientos,
} from '../server/cashflow/cif_fila.ts';
import { candidatosSustitucion, entradaMotor, conceptoEnPlantilla, limiteFuturo, plantillaCuenta, primerDiaFuturo } from '../server/cashflow/apuntes.ts';
import { useApiRecargable } from './api.ts';
import { euros, fechaCorta, fechaHora, plural } from './formato.ts';
import { Cabecera, MOVIL, useMedia } from './ui.tsx';
import { guardarPlegado, leerPlegado, resumenAvisosSaldo, type TipoAvisoSaldo } from './avisos_saldo.ts';
import {
  TEXTO_EXCEL_NO_DISPONIBLE, TEXTO_PREVISION_RECONSTRUIDA, columnaPasada, columnasConPasado, cortesPasados, previsionCorte,
  type Entrada, type PrevisionCorte,
} from '../server/cashflow/pasado.ts';
import type { PeticionPasado, RespuestaPasado } from './pasado.worker.ts';
import { Dialogo, FormularioApunte, SeccionApuntes, Sugerencia, contextoDe, type CeldaFija } from './cashflow_apuntes.tsx';

// ---------------------------------------------------------------------------
// Formato
// ---------------------------------------------------------------------------

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const ENTERO = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0, useGrouping: 'always' });
const menos = (s: string) => s.replace('-', '−');
/** Cifra de tabla: euros sin decimales (el desglose da el importe exacto). */
export function cifra(v: Importe): string {
  return v === null ? '—' : menos(ENTERO.format(Math.round(v) === 0 ? 0 : v));
}
export function eurosExactos(v: Importe): string {
  return v === null ? 'importe pendiente' : menos(euros(v) ?? '');
}
export function textoDecena(d: string): string {
  return `${Number(d.slice(8))}–${Number(finDecena(d).slice(8))} ${MESES[Number(d.slice(5, 7)) - 1]}`;
}
export const textoDecenaLargo = (d: string) => `${textoDecena(d)} ${d.slice(0, 4)}`;
const textoMes = (ym: string) => `${MESES[Number(ym.slice(5, 7)) - 1]} ${ym.slice(0, 4)}`;
const textoColumna = (c: Columna) => (c.escala === 'decenas' ? textoDecena(c.clave) : textoMes(c.clave));
const textoColumnaLargo = (c: Columna) => (c.escala === 'decenas' ? textoDecenaLargo(c.clave) : textoMes(c.clave));
const NOMBRE_VISTA: Record<VistaCuenta, string> = { PIO: 'PIO', RITA: 'RITA', CONSOLIDADO: 'Consolidado' };
const TEXTO_TIPO: Record<TipoColumna, string> = { real: 'Real', previsto: 'Previsto', mixto: 'Real + previsto' };
/** H7-VENC-2: previsión base que no sustituye un abono solo (sigue contando ella). */
const absoluto = (v: Importe): Importe => (v === null ? null : Math.abs(v));
// Conceptos fuera de la lista blanca de «manda la factura» (CITA_MANDA_FACTURA): regla anterior, gana el mayor.
const TEXTO_FRENTE: Partial<Record<string, string>> = { EXCEL: 'a Excel', MEDIA: 'a la media', MANUAL: 'al apunte manual' };
const TEXTO_CUENTA: Partial<Record<string, string>> = { EXCEL: 'lo anotado en el Excel', MEDIA: 'la media del concepto', MANUAL: 'el apunte manual' };
const TEXTO_OTRA: Record<'MANUAL' | 'EXCEL' | 'MEDIA', string> = { EXCEL: 'Excel', MEDIA: 'media del concepto', MANUAL: 'apunte manual' };
/** Gana el mayor: vencimientos con el signo de la línea (la cifra si ganaron; si no, «la otra» de la comparación). */
const vencConSigno = (c: Celda): Importe => (c.fuente === 'VENCIMIENTOS' ? c.importe : c.comparada?.fuente === 'VENCIMIENTOS' ? c.comparada.importe : null);
/**
 * Importe provisional (factura en revisión de Pío) en una celda donde cuenta la factura: lista blanca (manda) o, fuera
 * de ella, si ganan los vencimientos.
 */
function esProvisional(p: Celda): boolean {
  if (p.factura?.motivo === 'FACTURA' || p.factura?.motivo === 'PARCIAL') return p.factura.provisional;
  return p.factura === null && p.fuente === 'VENCIMIENTOS' && (p.vencimientos?.incluidos.some((x) => x.estado_revision === ESTADO_REVISION_PROVISIONAL) ?? false);
}
/** Gana el mayor (fuera de la lista blanca): Excel y vencimientos distintos en la decena. null = nada que avisar. */
function textoMayor(x: Celda): string | null {
  if (x.factura !== null || x.vencimientos === null || !x.diferencia) return null;
  const v = vencConSigno(x);
  const dif = v === null || x.excel === null ? null : Math.round(Math.abs(Math.abs(v) - Math.abs(x.excel)) * 100) / 100;
  return `Excel ${eurosExactos(absoluto(x.excel))} · facturas recibidas (vencimientos) ${eurosExactos(absoluto(v))} · diferencia ${eurosExactos(dif)} · se cuenta la mayor`;
}
/**
 * H7-VENC-2: texto de la factura de una celda que no coincide con el Excel (importe o fecha) o del Excel que absorbe la
 * factura de la decena contigua. null = nada que avisar.
 */
export function textoFactura(x: Celda): string | null {
  const f = x.factura;
  if (f === null) return textoMayor(x);
  if (f.motivo === 'ABSORBIDA' && f.absorbida_por !== null) {
    return `Este Excel es la factura de ${textoDecenaLargo(f.absorbida_por)}${f.fecha ? ` (vencimiento ${fechaCorta(f.fecha)})` : ''}: no suma.`;
  }
  if (f.motivo !== 'FACTURA') return null;
  const t: string[] = [];
  if (f.aviso_importe) t.push(`Factura ≠ Excel: factura ${eurosExactos(absoluto(x.importe))}, Excel ${eurosExactos(absoluto(f.excel))} (diferencia ${eurosExactos(absoluto(f.diferencia))}). Cuenta la factura.`);
  if (f.aviso_fecha && f.excel_decena !== null && f.fecha !== null) {
    t.push(`Factura con vencimiento ${fechaCorta(f.fecha)}; el Excel la anota en ${textoDecenaLargo(f.excel_decena)}. Cuenta la factura en ${textoDecena(x.decena)}; ese Excel no suma.`);
  }
  return t.length > 0 ? t.join('\n') : null;
}
/**
 * H7-VENC-3 (corrección 2): popup de la marca «p» (decena parcial): «Facturado hasta hoy: X (N facturas). Esperado
 * (Excel|media): Y. Falta por facturar aprox.: Y−X.» null = la celda no es parcial.
 */
export function textoParcial(x: Celda): string | null {
  const p = x.factura?.motivo === 'PARCIAL' ? x.factura.parcial : undefined;
  if (p === undefined) return null;
  const esperado = p.esperado_fuente === 'EXCEL' ? 'Excel' : p.esperado_fuente === 'MEDIA' ? 'media' : 'sin estimación';
  return `Facturado hasta hoy: ${eurosExactos(absoluto(p.facturado))} (${plural(p.facturas, 'factura', 'facturas')}). `
    + `Esperado (${esperado}): ${eurosExactos(absoluto(p.esperado))}. Falta por facturar aprox.: ${eurosExactos(absoluto(p.pendiente))}.`;
}
/** H7-VENC-3 (corrección 2): leyenda de la marca «p». */
export const TEXTO_PARCIAL = 'parcial: faltan facturas por llegar';
/** H7-VENC-2: línea del bloque «Facturas que no coinciden con el Excel». */
function textoAvisoFactura(a: AvisoFactura): string {
  const donde = `${a.concepto} · ${textoDecenaLargo(a.decena)}`;
  if (a.tipo === 'NEGATIVO') return `${donde}: importe negativo ${eurosExactos(a.factura)}: revisar (no suma)`;
  if (a.tipo === 'FECHA') return `${donde}: factura con vencimiento ${a.fecha ? fechaCorta(a.fecha) : 'sin fecha'}; el Excel la anota en ${a.excel_decena ? textoDecenaLargo(a.excel_decena) : 'otra decena'} (no suma)`;
  return `${donde}: factura ${eurosExactos(absoluto(a.factura))} frente a Excel ${eurosExactos(absoluto(a.excel))} (diferencia ${eurosExactos(absoluto(a.diferencia))})${a.provisional ? ' · importe provisional' : ''}`;
}
const TEXTO_ORIGEN: Record<string, string> = { NOCHE: 'importación nocturna', MANUAL: 'importación manual' };

// H7-REAL-9: el selector «Media / Excel» por categoría se ha retirado (la regla «gana el mayor entre Excel y media»
// aplica siempre); la elección que guardaba este navegador (cf.cashflow.eleccion.v1) ya no se lee.

// ---------------------------------------------------------------------------
// Cabecera de datos y avisos
// ---------------------------------------------------------------------------

function textoAviso(a: AvisoCashflow, imp?: EstadoImportacion): ReactNode {
  const periodo = a.decena === null ? '' : a.hasta && a.hasta !== a.decena ? `del ${textoDecenaLargo(a.decena)} al ${textoDecenaLargo(a.hasta)}` : textoDecenaLargo(a.decena);
  if (a.codigo === 'CUENTA_CUBIERTA') {
    return (
      <>
        <strong>{a.cuenta} en negativo</strong> ({periodo}). {a.cubre} la cubre con <strong className="cf-num">{eurosExactos(a.importe)}</strong>.{' '}
        Devolución prevista: {a.devolucion ? <strong>{textoDecenaLargo(a.devolucion)}</strong> : 'no dentro del horizonte'}.
      </>
    );
  }
  if (a.codigo === 'CONSOLIDADO_NEGATIVO') {
    const peor = a.decenas.find((x) => x.importe === a.importe)?.decena ?? a.decena;
    return (
      <>
        <strong>Consolidado en negativo</strong> ({periodo}). Faltan <strong className="cf-num">{eurosExactos(a.importe)}</strong>
        {a.decenas.length > 1 && peor ? <> en el peor momento ({textoDecenaLargo(peor)})</> : null}.
      </>
    );
  }
  if (a.codigo === 'IMPORTACION_FALLIDA' && imp?.ultima) {
    return (
      <>
        La última importación del Excel falló ({fechaHora(imp.ultima.importado_at)}): <code className="codigo" data-cf-detalle-error>{imp.ultima.detalle_error ?? 'sin detalle'}</code>.{' '}
        {imp.vigente ? <>Se siguen mostrando los datos de la vigente, del {fechaHora(imp.vigente.importado_at)}.</> : 'No hay ninguna importación vigente.'}
      </>
    );
  }
  if (a.codigo === 'IMPORTACION_NO_CUADRA') {
    const MAX = 4;
    const lista = a.decenas.slice(0, MAX).map((x) => textoDecenaLargo(x.decena)).join(', ');
    return (
      <>
        Datos de la importación no cuadran en <strong>{a.cuenta}</strong>, {lista}
        {a.decenas.length > MAX ? ` y ${plural(a.decenas.length - MAX, 'decena más', 'decenas más')}` : ''}: saldo inicial + entradas − salidas no da el
        saldo de las fórmulas. La web no lo corrige; pulsa el saldo final de la decena para ver las cifras.
      </>
    );
  }
  return a.decena ? <>{a.texto} ({textoDecenaLargo(a.decena)})</> : a.texto;
}

/** H7-REAL-11: «Sigue activo»: recurrente con cuenta, categoría, concepto y la media mensual de cuando estaba activo. */
export interface RecurrenteSugerido { cuenta: 'PIO' | 'RITA'; categoria: string; concepto: string; importe: number }

/**
 * H7-UI-1: «Falta saldo» (rojo) y «Cuenta cubierta» (naranja), plegados por defecto en una línea de resumen por tipo;
 * al pulsarla, la lista completa de siempre. Sin avisos de un tipo, no sale su línea. Solo presentación.
 */
function GrupoAvisosSaldo({ tipo, avisos }: { tipo: TipoAvisoSaldo; avisos: AvisoCashflow[] }) {
  const [abierto, setAbierto] = useState(() => leerPlegado()[tipo]);
  const r = resumenAvisosSaldo(avisos, tipo);
  if (r === null) return null;
  const rojo = tipo === 'rojo';
  const cifraResumen = r.importe === null ? 'importe pendiente' : eurosExactos(rojo ? -r.importe : r.importe);
  return (
    <details className={`cf-avisos-grupo ${tipo}`} data-cf-avisos-grupo={tipo} data-tramos={r.tramos} open={abierto}
      onToggle={(e) => {
        const v = e.currentTarget.open;
        if (v === abierto) return;
        setAbierto(v);
        guardarPlegado({ ...leerPlegado(), [tipo]: v });
      }}>
      <summary data-cf-avisos-resumen={tipo}>
        <span className="cf-avisos-grupo-flecha" aria-hidden="true">{abierto ? '▾' : '▸'}</span>
        <span className="cf-aviso-etiqueta">{rojo ? 'Falta saldo' : 'Cuenta cubierta'}:</span>{' '}
        <span>{plural(r.tramos, 'tramo', 'tramos')} · {rojo ? 'peor' : 'mayor'} <strong className="cf-num">{cifraResumen}</strong>
          {r.decena ? ` (${textoDecenaLargo(r.decena)})` : ''}</span>
      </summary>
      <ul>
        {avisos.map((a, i) => (
          <li key={i} className={`cf-aviso ${a.tipo}`} data-cf-aviso={a.tipo} data-decena={a.decena ?? ''}>
            <span className="cf-aviso-icono" aria-hidden="true">{a.tipo === 'rojo' ? '■' : '▲'}</span>
            <span className="cf-aviso-etiqueta">{a.tipo === 'rojo' ? 'Falta saldo' : 'Cuenta cubierta'}</span>
            <span className="cf-aviso-texto">{textoAviso(a)}{a.incompleto && <span className="tenue"> Con importes pendientes: puede ser peor.</span>}</span>
          </li>
        ))}
      </ul>
    </details>
  );
}

function ListaAvisos({ avisos, facturas, escritura, onRecurrente }: {
  avisos: AvisoCashflow[]; facturas: ResumenFacturas; escritura: boolean; onRecurrente: (x: RecurrenteSugerido) => void;
}) {
  const saldo = avisos.filter((a) => a.tipo !== 'gris');
  // H7-VENC-2: facturas que no coinciden con el Excel (importe o fecha) y negativos fuera: bloque propio, plegado, naranja.
  const noCoinciden = facturas.avisos.filter((a) => a.tipo !== 'NEGATIVO');
  const negativos = facturas.avisos.filter((a) => a.tipo === 'NEGATIVO');
  // H7-REAL-11: posibles conceptos terminados, fuera de la cabecera: un bloque propio, plegado (uno por cuenta y concepto).
  const terminados = avisos.filter((a) => a.codigo === 'CONCEPTO_TERMINADO' && a.detalle && (a.cuenta === 'PIO' || a.cuenta === 'RITA'));
  return (
    <section className="tarjeta cf-avisos" aria-labelledby="t-cf-avisos" id="cf-avisos">
      <h2 id="t-cf-avisos">Avisos de saldo <span className="tenue">(mínimo 0 €)</span></h2>
      {saldo.length === 0 ? <p className="tenue">Ningún saldo previsto queda por debajo del mínimo.</p> : (
        <>
          <GrupoAvisosSaldo tipo="rojo" avisos={saldo.filter((a) => a.tipo === 'rojo')} />
          <GrupoAvisosSaldo tipo="naranja" avisos={saldo.filter((a) => a.tipo === 'naranja')} />
        </>
      )}
      {terminados.length > 0 && (
        <details className="cf-terminados" data-cf-terminados={terminados.length}>
          <summary>Posibles conceptos terminados ({terminados.length})</summary>
          <p className="tenue">Conceptos con movimiento casi todos los meses que llevan 3 meses sin ninguno: ya no se prevén por media.</p>
          <ul>
            {terminados.map((a) => {
              const x = a.detalle as NonNullable<AvisoCashflow['detalle']>;
              return (
                <li key={`${a.cuenta}|${x.concepto}`} data-cf-terminado={`${a.cuenta}|${x.concepto}`}>
                  <span className="cf-terminado-cuenta">{a.cuenta}</span>
                  <span>{x.categoria}</span>
                  <strong>{x.concepto}</strong>
                  <span className="tenue">último movimiento {fechaCorta(x.ultimo)}</span>
                  <button type="button" className="cf-enlace" data-cf-sigue-activo disabled={!escritura}
                    onClick={() => onRecurrente({ cuenta: a.cuenta as 'PIO' | 'RITA', categoria: x.categoria, concepto: x.concepto, importe: x.media_mensual })}>
                    Sigue activo: añadir apunte recurrente
                  </button>
                </li>
              );
            })}
          </ul>
        </details>
      )}
      {facturas.avisos.length > 0 && (
        <details className="cf-facturas" data-cf-facturas={noCoinciden.length}>
          <summary>Facturas que no coinciden con el Excel ({noCoinciden.length})</summary>
          <p className="tenue">Manda la factura: el Excel de esa decena no suma. Aviso si difieren 0,10 € o más, o si el Excel la anota en la decena contigua.</p>
          {noCoinciden.length > 0 && (
            <ul>
              {noCoinciden.map((a) => (
                <li key={`${a.tipo}|${a.cuenta}|${a.concepto}|${a.decena}`} data-cf-factura-aviso={a.tipo.toLowerCase()} data-decena={a.decena}>{textoAvisoFactura(a)}</li>
              ))}
            </ul>
          )}
          {negativos.length > 0 && (
            <>
              <p className="cf-facturas-sub">Importes negativos fuera de la previsión ({negativos.length})</p>
              <ul>
                {negativos.map((a) => (
                  <li key={`${a.cuenta}|${a.concepto}|${a.decena}`} data-cf-factura-aviso="negativo" data-decena={a.decena}>{textoAvisoFactura(a)}</li>
                ))}
              </ul>
            </>
          )}
        </details>
      )}
      {/* H7-VENC-2 (regla 3): contador en paralelo, solo informativo. */}
      {facturas.paralelo.length > 0 && (
        <ul className="cf-paralelo" data-cf-paralelo>
          {facturas.paralelo.map((p) => (
            <li key={`${p.cuenta}|${p.comercial}`} data-cf-paralelo-concepto={p.comercial} className={p.seguidas >= p.umbral ? 'cumple' : undefined}
              title={`Decenas reales: ${p.ok} sin avisos, ${p.con_aviso} con aviso, ${p.solo_factura} solo factura, ${p.solo_excel} solo Excel`}>
              {p.comercial}: {plural(p.seguidas, 'decena seguida', 'decenas seguidas')} sin avisos (umbral {p.umbral})
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Resumen({ r, d }: { r: ResultadoCashflow; d: CashflowDTO }) {
  const proximo = r.avisos.find((a) => a.tipo !== 'gris') ?? null;
  const imp = r.importacion;
  const antigua = r.avisos.some((a) => a.codigo === 'IMPORTACION_ANTIGUA' || a.codigo === 'IMPORTACION_FALLIDA' || a.codigo === 'SIN_IMPORTACION_VIGENTE');
  return (
    <div className="cf-resumen" data-cf-resumen>
      {VISTAS_CUENTA.map((v) => {
        const x = r.vistas[v];
        return (
          <div key={v} className={`cf-ficha${v === 'CONSOLIDADO' ? ' consolidado' : ''}`} data-cf-saldo-actual={v}>
            <span className="cf-ficha-titulo"><span className={`cf-muestra s-${v.toLowerCase()}`} aria-hidden="true" />Saldo {NOMBRE_VISTA[v]}</span>
            <span className="cf-ficha-cifra cf-num">{x ? eurosExactos(x.saldo_partida) : '—'}</span>
            <span className="cf-ficha-nota">{x?.ultima_real ? `Banco al ${fechaCorta(finDecena(x.ultima_real))}` : 'Sin saldo de banco'}</span>
          </div>
        );
      })}
      <a href="#cf-avisos" className={`cf-ficha aviso ${proximo?.tipo ?? 'ok'}`} data-cf-proximo-aviso={proximo?.tipo ?? 'ninguno'}>
        <span className="cf-ficha-titulo">Próximo aviso</span>
        {proximo ? (
          <>
            <span className="cf-ficha-cifra">{proximo.decena ? textoDecenaLargo(proximo.decena) : '—'}</span>
            <span className="cf-ficha-nota">{proximo.codigo === 'CONSOLIDADO_NEGATIVO' ? `Faltan ${eurosExactos(proximo.importe)}` : `${proximo.cuenta} cubierta por ${proximo.cubre}`}</span>
          </>
        ) : (
          <><span className="cf-ficha-cifra">Ninguno</span><span className="cf-ficha-nota">en el horizonte</span></>
        )}
      </a>
      <div className={`cf-ficha${antigua ? ' gris' : ''}`} data-cf-importacion>
        <span className="cf-ficha-titulo">Última importación</span>
        <span className="cf-ficha-cifra">{imp.vigente ? fechaHora(imp.vigente.importado_at) : 'Ninguna vigente'}</span>
        <span className="cf-ficha-nota">{imp.vigente
          ? `${imp.vigente.archivo_nombre} · ${TEXTO_ORIGEN[imp.vigente.origen] ?? imp.vigente.origen} · hace ${plural(imp.dias ?? 0, 'día', 'días')}`
          : `Referencia ${fechaCorta(d.hoy)}`}</span>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Gráfico de saldo previsto
// ---------------------------------------------------------------------------

const SERIES: { vista: VistaCuenta; clase: string }[] = [
  { vista: 'PIO', clase: 's-pio' }, { vista: 'RITA', clase: 's-rita' }, { vista: 'CONSOLIDADO', clase: 's-consolidado' },
];
function pasoBonito(rango: number): number {
  const bruto = rango / 4;
  const p = 10 ** Math.floor(Math.log10(bruto || 1));
  const n = bruto / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}

function Grafico({ r, cols, vista, movil }: { r: ResultadoCashflow; cols: Columna[]; vista: VistaCuenta; movil: boolean }) {
  const [foco, setFoco] = useState<number | null>(null);
  // H7-REAL-6: el ancho del dibujo es el ancho real del lienzo (1 unidad = 1 px), para que el texto del gráfico salga al
  // tamaño de --cf-tam-grafico sin encogerse ni crecer con la escala del SVG.
  const lienzo = useRef<HTMLDivElement | null>(null);
  const [medido, setMedido] = useState<number | null>(null);
  useEffect(() => {
    const el = lienzo.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const medir = () => { const w = Math.round(el.clientWidth); if (w > 0) setMedido(w); };
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  const W = Math.max(medido ?? (movil ? 340 : 1000), movil ? 300 : 600);
  const H = movil ? 280 : 310;
  const M = { l: movil ? 64 : 92, r: movil ? 10 : 118, t: 22, b: 44 };
  const series = SERIES.filter((s) => r.vistas[s.vista]);
  const puntos = series.map((s) => cols.map((c) => saldoColumna(r.vistas[s.vista], c).saldo));
  // Marcas de aviso: en el saldo de la peor decena de la columna (en «Mes», el cierre del mes puede ser positivo).
  const marcas = cols.flatMap((c, i) => avisosColumna(r.avisos, c).flatMap((a) => {
    const peor = a.decenas.filter((x) => c.decenas.includes(x.decena)).sort((p, q) => q.importe - p.importe)[0];
    const v = a.tipo === 'rojo' ? r.vistas.CONSOLIDADO : r.vistas[a.cuenta as VistaCuenta];
    const s = peor ? v?.decenas[peor.decena]?.saldo ?? null : null;
    return s === null ? [] : [{ i, a, s, decena: peor.decena }];
  }));
  const valores = [...puntos.flat(), ...marcas.map((m) => m.s)].filter((v): v is number => v !== null);
  if (valores.length === 0) return <p className="tenue">Sin saldos que dibujar.</p>;
  const paso = pasoBonito(Math.max(...valores, 0) - Math.min(...valores, 0));
  const lo = Math.floor(Math.min(...valores, 0) / paso) * paso;
  const hi = Math.ceil(Math.max(...valores, 0) / paso) * paso;
  const ancho = (W - M.l - M.r) / cols.length;
  const x = (i: number) => M.l + (i + 0.5) * ancho;
  const y = (v: number) => M.t + ((hi - v) / (hi - lo || 1)) * (H - M.t - M.b);
  const ticks: number[] = [];
  for (let t = lo; t <= hi + paso / 2; t += paso) ticks.push(t);
  const tipos = cols.map((c) => tipoColumna(r.vistas.CONSOLIDADO, c));
  const ultimoReal = tipos.lastIndexOf('real');
  // Tramo: real (continuo) hasta la última columna real; previsto (discontinuo) desde ella.
  const tramo = (vals: Importe[], desde: number, hasta: number) => {
    let dd = '';
    let abierto = false;
    for (let i = Math.max(desde, 0); i <= hasta; i++) {
      const v = vals[i];
      if (v === null) { abierto = false; continue; }
      dd += `${abierto ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
      abierto = true;
    }
    return dd;
  };
  // Etiquetas directas al final de cada línea, sin solaparse (en móvil, solo la leyenda).
  const finales = movil ? [] : series.map((s, k) => {
    const vals = puntos[k];
    const j = vals.map((v, i) => (v === null ? -1 : i)).filter((i) => i >= 0).pop();
    return { s, yv: j === undefined ? null : y(vals[j] as number) };
  }).filter((e) => e.yv !== null).sort((a, b) => (a.yv as number) - (b.yv as number));
  for (let k = 1; k < finales.length; k++) if ((finales[k].yv as number) - (finales[k - 1].yv as number) < 18) finales[k].yv = (finales[k - 1].yv as number) + 18;
  const f = foco === null ? null : cols[foco];
  return (
    <div className="cf-grafico" data-cf-grafico>
      <div className="cf-leyenda" aria-hidden="true">
        {series.map((s) => <span key={s.vista} className={`cf-leyenda-serie${s.vista === vista ? ' activa' : ''}`}><span className={`cf-linea-muestra ${s.clase}`} />{NOMBRE_VISTA[s.vista]}</span>)}
        <span className="cf-leyenda-serie"><span className="cf-linea-muestra discontinua" />Previsto</span>
        <span className="cf-leyenda-serie"><span className="cf-marca-muestra naranja">▲</span>Cuenta cubierta</span>
        <span className="cf-leyenda-serie"><span className="cf-marca-muestra rojo">■</span>Consolidado en negativo</span>
      </div>
      <div className="cf-grafico-lienzo" ref={lienzo}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Saldo previsto por cuenta y consolidado; la tabla de abajo tiene las cifras" onMouseLeave={() => setFoco(null)}>
          {ultimoReal >= 0 && <rect className="cf-zona-real" x={M.l} y={M.t} width={(ultimoReal + 1) * ancho} height={H - M.t - M.b} />}
          {ultimoReal >= 0 && <text className="cf-zona-texto" x={M.l + 6} y={M.t + 15}>Real</text>}
          {ultimoReal < cols.length - 1 && <text className="cf-zona-texto" x={M.l + (ultimoReal + 1) * ancho + 6} y={M.t + 15}>Previsto</text>}
          {ticks.map((t) => (
            <g key={t}>
              <line className={t === 0 ? 'cf-cero' : 'cf-reja'} x1={M.l} x2={W - M.r} y1={y(t)} y2={y(t)} />
              <text className="cf-eje" x={M.l - 8} y={y(t) + 5} textAnchor="end">{t === 0 ? '0 €' : cifra(t)}</text>
            </g>
          ))}
          {/* H7-REAL-11: con todo el horizonte en Decenas, solo la 1.ª decena de cada mes lleva su etiqueta (y la de hoy). */}
          {cols.map((c, i) => ((movil ? i % 3 !== 0 : cols.length > 16 && c.escala === 'decenas' && !c.clave.endsWith('-01') && !c.actual) ? null : (
            // H7-REAL-6: a 14 px, «21–31 oct» no cabe en su columna: dos líneas (días y mes, o mes y año).
            <text key={c.clave} className={`cf-eje${c.actual ? ' actual' : ''}`} x={x(i)} y={H - M.b + 18} textAnchor="middle">
              {textoColumna(c).split(' ').map((p, k) => <tspan key={k} x={x(i)} dy={k === 0 ? 0 : 16}>{p}</tspan>)}
            </text>
          )))}
          {series.map((s, k) => (
            <g key={s.vista} className={`cf-serie ${s.clase}${s.vista === vista ? ' activa' : ''}`} data-cf-serie={s.vista}>
              <path d={tramo(puntos[k], 0, ultimoReal)} />
              <path className="previsto" d={tramo(puntos[k], ultimoReal, cols.length - 1)} />
            </g>
          ))}
          {marcas.map(({ i, a, s, decena }, n) => (a.tipo === 'rojo'
            ? <rect key={n} className="cf-marca rojo" x={x(i) - 6} y={y(s) - 6} width={12} height={12} data-cf-marca="rojo" data-columna={cols[i].clave} data-decena={decena} />
            : <path key={n} className="cf-marca naranja" d={`M${x(i)},${y(s) - 8}L${x(i) + 7},${y(s) + 5}L${x(i) - 7},${y(s) + 5}Z`} data-cf-marca="naranja" data-columna={cols[i].clave} data-decena={decena} />))}
          {finales.map((e) => <text key={e.s.vista} className={`cf-etiqueta ${e.s.clase}`} x={W - M.r + 8} y={(e.yv as number) + 5}>{NOMBRE_VISTA[e.s.vista]}</text>)}
          {foco !== null && <line className="cf-guia" x1={x(foco)} x2={x(foco)} y1={M.t} y2={H - M.b} />}
          {cols.map((c, i) => (
            <rect key={c.clave} className="cf-zona-foco" x={M.l + i * ancho} y={M.t} width={ancho} height={H - M.t - M.b} onMouseEnter={() => setFoco(i)} />
          ))}
        </svg>
        {f && foco !== null && (
          <div className={`cf-tooltip${foco > cols.length / 2 ? ' izquierda' : ''}`} style={{ left: `${(x(foco) / W) * 100}%` }} role="status" data-cf-tooltip>
            <strong>{textoColumnaLargo(f)}</strong> <span className="tenue">{TEXTO_TIPO[tipos[foco]]}</span>
            {series.map((s, k) => (
              <span key={s.vista} className="cf-tooltip-fila"><span className={`cf-muestra ${s.clase}`} />{NOMBRE_VISTA[s.vista]}<span className="cf-num">{eurosExactos(puntos[k][foco])}</span></span>
            ))}
            {avisosColumna(r.avisos, f).map((a, n) => <span key={n} className={`cf-tooltip-aviso ${a.tipo}`}>{a.tipo === 'rojo' ? 'Consolidado en negativo' : `${a.cuenta} cubierta por ${a.cubre}`}</span>)}
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * H7-REAL-4: indicador de control junto al gráfico: variación media mensual del consolidado, real (últimos 12 meses)
 * frente a prevista (12 siguientes). Si se parecen poco, la previsión merece revisión.
 */
function IndicadorVariacion({ r }: { r: ResultadoCashflow }) {
  const x = variacionMensual(r.vistas.CONSOLIDADO, r.decenas);
  // H7-REAL-10: lo que genera la farmacia sola (sin no relacionadas ni traspasos), junto al consolidado.
  const op = variacionOperativa(r.vistas.CONSOLIDADO, r.decenas);
  const conSigno = (t: { por_mes: number } | null) => (t === null ? '—' : `${t.por_mes > 0 ? '+' : ''}${eurosExactos(t.por_mes)}/mes`);
  const meses = (t: TramoVariacion | TramoOperativo | null) => (t === null ? 'sin datos' : `${String(t.meses).replace('.', ',')} meses, ${textoDecenaLargo(t.desde)} → ${textoDecenaLargo(t.hasta)}`);
  // H7-REAL-11: tabla pequeña (filas Consolidado y Operativo; columnas Real y Previsto) y la nota debajo.
  const op_ = (t: TramoOperativo | null) => `${meses(t)}: cash flow generado farmacia, sin no relacionadas ni traspasos`;
  return (
    <div className="cf-indicador" data-cf-indicador>
      <table className="cf-indicador-tabla">
        <caption className="cf-indicador-titulo">Variación media mensual</caption>
        <thead>
          <tr><th scope="col"><span className="visualmente-oculto">Saldo</span></th><th scope="col">Real <span className="tenue">(últimos 12 meses)</span></th><th scope="col">Previsto <span className="tenue">(próximos 12 meses)</span></th></tr>
        </thead>
        <tbody>
          <tr data-cf-indicador-fila="consolidado">
            <th scope="row">Consolidado</th>
            <td data-cf-variacion="real" data-etiqueta="Real:" title={meses(x.real)}><strong className="cf-num">{conSigno(x.real)}</strong></td>
            <td data-cf-variacion="prevista" data-etiqueta="Previsto:" title={meses(x.prevista)}><strong className="cf-num">{conSigno(x.prevista)}</strong></td>
          </tr>
          <tr data-cf-indicador-fila="operativo">
            <th scope="row" data-cf-operativo-titulo>Operativo (solo farmacia)</th>
            <td data-cf-operativo="real" data-etiqueta="Real:" title={op_(op.real)}><strong className="cf-num">{conSigno(op.real)}</strong></td>
            <td data-cf-operativo="prevista" data-etiqueta="Previsto:" title={op_(op.prevista)}><strong className="cf-num">{conSigno(op.prevista)}</strong></td>
          </tr>
        </tbody>
      </table>
      <p className="tenue cf-indicador-nota">Si lo previsto se aleja mucho de lo real, revisa la previsión. «Operativo»: lo que genera la farmacia sola, sin no relacionadas ni traspasos.</p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Tabla
// ---------------------------------------------------------------------------

interface Abrir {
  titulo: string; col: Columna; celda: CeldaColumna | null; externo?: boolean; incluye?: string[];
  /** H7-NAV-1: columna pasada: previsión reconstruida (undefined = no aplica; null = no había previsión). */
  prevision?: CeldaColumna | null;
  /** H7-AP1: celda de un concepto en la vista de una cuenta: desde ella se anota un apunte manual. */
  linea?: {
    cuenta: VistaCuenta; categoria: string; concepto: string; incluye: string[]; baja?: Linea['baja'];
    /** H7-REAL-13: concepto sin previsión (CONCEPTOS_SIN_PREVISION). */
    sin_prevision?: Linea['sin_prevision'];
    /** H7-REAL-12: reclasificada (el apunte se guarda con la categoría del Excel) y siempre visible (hueco: concepto nuevo). */
    reclasificada?: Linea['reclasificada']; siempre_visible?: Linea['siempre_visible'];
  };
}
/** H7-REAL-11: «Dado de baja desde dd/mm/aaaa». */
const textoBaja = (b: NonNullable<Linea['baja']>) => `Dado de baja desde ${fechaCorta(b.desde)}`;
/** H7-REAL-12: «Reclasificado desde «RS Pago proveedores» (decisión de Pío, 03/12/2026)». */
const textoReclasificada = (x: NonNullable<Linea['reclasificada']>) => `Reclasificado desde «${x.de}» (${x.cita})`;
/** H7-REAL-12: «Mostrar conceptos vacíos»: elección guardada solo en este navegador. */
const CLAVE_VACIOS = 'cf.cashflow.vacios.v1';
function leerBooleano(clave: string): boolean {
  try { return localStorage.getItem(clave) === '1'; } catch { return false; }
}
function guardarBooleano(clave: string, v: boolean): void {
  try { localStorage.setItem(clave, v ? '1' : '0'); } catch { /* sin almacenamiento: solo en esta página */ }
}

/** H7-AP1: popup de la marca «a»: «Apunte manual: nota · Marc · fecha». */
function textoApuntes(cs: readonly Celda[]): string {
  const xs = cs.flatMap((x) => x.apuntes.map((a) => ({ a, cuenta: x.fuente === 'MANUAL', manda: x.factura?.motivo === 'FACTURA' || x.factura?.motivo === 'PARCIAL' })));
  const lineas = xs.map(({ a }) => `Apunte manual: ${a.nota ?? 'sin nota'} · ${a.autor} · ${fechaCorta(a.fecha)}`);
  // H7-VENC-2: con factura de la lista blanca en la decena, el apunte no suma; fuera de ella, ganan los vencimientos si son mayores.
  const nota = xs.some((x) => !x.cuenta && x.manda) ? '\n(no suma: manda la factura)'
    : xs.some((x) => !x.cuenta) ? '\n(ganan los vencimientos, mayores que el apunte)' : '';
  return `${lineas.join('\n')}${nota}`;
}

/** H7-REAL-10: popup de la marca «año»: la decena del año anterior que se usa y su importe. */
function textoAnio(cs: readonly Celda[]): string {
  return cs.filter((x) => x.media?.regla === 'ANIO_ANTERIOR').flatMap((x) => (x.media as NonNullable<Celda['media']>).base)
    .map((b) => `${textoDecenaLargo(b.clave)}, ${eurosExactos(b.importe)}`).join('; ');
}

/** H7-NAV-1: marca de la fuente de la previsión reconstruida (la que manda: apunte, vencimientos, año anterior o media). */
export function marcaPrevision(p: CeldaColumna): { texto: string; clase: string; titulo: string } | null {
  const cs = p.celdas.flatMap((x) => (x.partes.length ? x.partes : [x])).filter((x) => x.en_saldo);
  if (cs.some((x) => x.fuente === 'MANUAL')) return { texto: 'a', clase: 'cf-marca-apunte', titulo: TEXTO_FUENTE.MANUAL };
  if (cs.some((x) => x.fuente === 'VENCIMIENTOS')) return { texto: 'v', clase: 'cf-marca-venc', titulo: TEXTO_FUENTE.VENCIMIENTOS };
  const estim = cs.filter((x) => x.fuente === 'MEDIA' || x.suma_media !== null);
  if (estim.some((x) => x.media?.regla === 'ANIO_ANTERIOR')) return { texto: 'año', clase: 'cf-marca-anio', titulo: 'Año anterior' };
  if (estim.length > 0) return { texto: 'm', clase: 'cf-marca-media', titulo: 'Media calculada' };
  return null;
}
/** H7-NAV-1: real − previsto (con signo); null si falta alguno de los dos. */
export function diferenciaPrevision(real: Importe, previsto: Importe): Importe {
  return real === null || previsto === null ? null : Math.round((real - previsto) * 100) / 100;
}

/** H7-NAV-1: debajo de lo real de una columna pasada: la previsión reconstruida, su marca y la diferencia. */
function LineaPrevision({ real, p }: { real: Importe | undefined; p: CeldaColumna }) {
  const m = marcaPrevision(p);
  const dif = real === undefined ? null : diferenciaPrevision(real, p.importe);
  return (
    <span className="cf-prev" data-cf-prevision={p.importe ?? 'pendiente'} title={`Previsión reconstruida: ${eurosExactos(p.importe)}${m ? ` (${m.titulo})` : ''}`}>
      {/* En 96 px no cabe «prev.»: la marca de la fuente delante de la cifra; la línea discontinua la separa de lo real. */}
      <span className="cf-prev-cifra" aria-label={`previsto ${eurosExactos(p.importe)}`}>
        {m && <span className={`${m.clase} estatico`} title={m.titulo} data-cf-prevision-marca={m.texto}>{m.texto}</span>}
        <span className="cf-num">{p.importe === null ? 'pend.' : cifra(p.importe)}</span></span>
      {real !== undefined && (
        <span className={`cf-prev-dif${dif !== null && Math.round(dif) !== 0 ? ' distinta' : ''}`} data-cf-prevision-dif={dif ?? ''}>dif. {dif === null ? '—' : cifra(dif)}</span>
      )}
    </span>
  );
}

function CeldaTabla({ c, col, titulo, onAbrir, clave, linea, previsto = false, prev }: {
  c: CeldaColumna | null; col: Columna; titulo: string; onAbrir: (a: Abrir) => void; clave: string; linea?: Abrir['linea']; previsto?: boolean;
  /** H7-NAV-1: previsión reconstruida de una columna pasada (undefined = no aplica; null = no había previsión). */
  prev?: CeldaColumna | null;
}) {
  if (c === null && prev) {
    // H7-NAV-1: sin real en la columna pasada, pero con previsión: se ve (y se abre, solo lectura).
    return (
      <td className={`cf-c real con-prev${col.actual ? ' actual' : ''}`} data-cf-celda={clave} data-cf-tipo="real" data-cf-fuente="real">
        <button type="button" className="cf-cbtn" onClick={() => onAbrir({ titulo, col, celda: null, linea, prevision: prev })}
          title={`${titulo} · ${textoColumnaLargo(col)}: sin movimientos reales; previsto ${eurosExactos(prev.importe)} (ver de dónde sale)`}>
          <span className="cf-linea1"><span className="cf-num">—</span></span>
          <LineaPrevision real={undefined} p={prev} />
        </button>
      </td>
    );
  }
  if (c === null) {
    // H7-AP1: una celda vacía de un concepto, en una columna con decenas futuras, también se abre para anotar un apunte.
    if (!linea || linea.cuenta === 'CONSOLIDADO' || !previsto) return <td className={`cf-c vacia ${col.actual ? 'actual' : ''}`} />;
    return (
      <td className={`cf-c vacia ${col.actual ? 'actual' : ''}`} data-cf-celda={clave} data-cf-tipo="vacia">
        <button type="button" className="cf-cbtn cf-cbtn-vacio" onClick={() => onAbrir({ titulo, col, celda: null, linea })}
          aria-label={`${titulo} · ${textoColumnaLargo(col)}: sin movimientos`} title={`${titulo} · ${textoColumnaLargo(col)}: sin movimientos (anotar un apunte manual)`} />

      </td>
    );
  }
  const apuntes = c.celdas.flatMap((x) => x.apuntes);
  const usaMedia = c.fuentes.includes('MEDIA') && c.celdas.some((x) => x.fuente === 'MEDIA' && x.en_saldo);
  // H7-REAL-10: estimación que suma en la celda: media por posición («m») o año anterior («año»).
  const estimadas = c.celdas.filter((x) => !x.real && x.en_saldo && x.suma_media !== null);
  const conMedia = estimadas.some((x) => x.media?.regla !== 'ANIO_ANTERIOR');
  const conAnio = estimadas.some((x) => x.media?.regla === 'ANIO_ANTERIOR');
  const fuente = c.tipo === 'real' ? 'real' : c.fuentes.includes('VENCIMIENTOS') ? 'vencimientos' : c.fuentes.includes('MANUAL') ? 'manual' : usaMedia ? 'media' : 'excel';
  // H7-REAL-11: una sola marca (la de la fuente que manda: apunte, año anterior o media); las demás, en el popup. Las
  // marcas van en su propia línea, debajo de la cifra: nunca la tapan. La comparación del mes, solo en el desglose.
  const manda = c.fuentes.includes('MANUAL') && apuntes.length > 0 ? 'apunte' : conAnio ? 'anio' : conMedia ? 'media' : apuntes.length > 0 ? 'apunte' : null;
  const otras = [conMedia && manda !== 'media' ? 'incluye media calculada' : null, conAnio && manda !== 'anio' ? `incluye año anterior: ${textoAnio(estimadas)}` : null]
    .filter((x): x is string => x !== null);
  // H7-VENC-2: «!» naranja si la factura no coincide con el Excel (o es el Excel que absorbe la de la decena contigua).
  const dif = textoDiferencia(c.celdas);
  const provisional = c.celdas.some((x) => (x.partes.length ? x.partes : [x]).some(esProvisional));
  // H7-VENC-3 (corrección 2): «p» naranja claro si alguna decena de la celda es parcial (faltan facturas por llegar).
  const parciales = c.celdas.flatMap((x) => (x.partes.length ? x.partes : [x])).map(textoParcial).filter((x): x is string => x !== null);
  const parcial = parciales.length > 0 ? parciales.join('\n') : null;
  return (
    <td className={`cf-c ${c.tipo} f-${fuente}${col.actual ? ' actual' : ''}`} data-cf-celda={clave} data-cf-tipo={c.tipo} data-cf-fuente={fuente}>
      <button type="button" className="cf-cbtn" onClick={() => onAbrir({ titulo, col, celda: c, linea, prevision: prev })}
        title={`${titulo} · ${textoColumnaLargo(col)}: ${eurosExactos(c.importe)}${conMedia ? ' (incluye media calculada)' : ''}${conAnio ? ` (incluye año anterior: ${textoAnio(estimadas)})` : ''}${apuntes.length ? `\n${textoApuntes(c.celdas)}` : ''}${dif ? `\n${dif}` : ''}${parcial ? `\n${parcial}` : ''}${provisional ? `\n${TEXTO_PROVISIONAL}` : ''} (ver de dónde sale)`}>
        <span className="cf-linea1">
          <span className="cf-num">{c.importe === null && c.desconocidos > 0 ? 'pend.' : cifra(c.importe)}</span>
        </span>
        {(dif !== null || manda !== null || provisional || parcial !== null) && (
          <span className="cf-marcas" data-cf-marcas>
            {dif !== null && <span className="cf-dif" title={dif} aria-label={TEXTO_POSIBLE_DUPLICADO} data-cf-diferencia>!</span>}
            {parcial !== null && <span className="cf-marca-parcial" title={parcial} aria-label={TEXTO_PARCIAL} data-cf-marca-parcial={parciales.length}>p</span>}
            {provisional && <span className="cf-marca-rev" title={TEXTO_PROVISIONAL} aria-label="importe provisional" data-cf-provisional>rev</span>}
            {manda === 'apunte' && <span className="cf-marca-apunte" title={[textoApuntes(c.celdas), ...otras].join('\n')} aria-label="apunte manual" data-cf-marca-apunte={apuntes.length}>a</span>}
            {manda === 'anio' && <span className="cf-marca-anio" title={[`Año anterior: ${textoAnio(estimadas)}`, ...otras].join('\n')} aria-label="año anterior" data-cf-marca-anio>año</span>}
            {manda === 'media' && <span className="cf-marca-media" title={['Media calculada', ...otras].join('\n')} aria-label="media" data-cf-marca-media>m</span>}
          </span>
        )}
        {c.desconocidos > 0 && <span className="cf-sub aviso">+{c.desconocidos} sin importe</span>}
        {prev && <LineaPrevision real={c.importe} p={prev} />}
      </button>
    </td>
  );
}

/** H7-VENC-2: explicación de la marca «!»: la factura y el Excel no coinciden; cuenta la factura. */
export const AYUDA_DIFERENCIA = 'Factura (vencimientos del sistema) y Excel distintos: importe con 0,10 € o más de diferencia, o el Excel la anota en la decena contigua. ALLIANCE, COFARES y FEDERACIÓ: cuenta la factura (decena cerrada; en una decena parcial, «p», la mayor y sin aviso); los demás conceptos: se cuenta la mayor.';
/** H7-VENC-2: marca «rev». */
export const TEXTO_PROVISIONAL = 'Factura en revisión de Pío: importe provisional';
/** Textos de las facturas que no coinciden con el Excel en las celdas (y sus partes); null = ninguna. */
function textoDiferencia(cs: readonly Celda[]): string | null {
  const t = cs.flatMap((x) => (x.partes.length ? x.partes : [x])).map(textoFactura).filter((x): x is string => x !== null);
  return t.length > 0 ? t.join('\n') : null;
}

function FilaTotal({ etiqueta, v, cols, valor, clase = '', datos }: { etiqueta: ReactNode; v: ResultadoVista; cols: Columna[]; valor: (c: Columna) => ReactNode; clase?: string; datos?: string }) {
  return (
    <tr className={`cf-total ${clase}`} data-cf-total={datos}>
      <th scope="row">{etiqueta}</th>
      {cols.map((c) => <td key={c.clave} className={`cf-c ${tipoColumna(v, c)}${c.actual ? ' actual' : ''}`}>{valor(c)}</td>)}
    </tr>
  );
}

function Tabla({ r, v, cols, extra = 0, onAbrir, onAbrirSaldo, marcoRef, mostrarVacios, prevision = () => null }: {
  r: ResultadoCashflow; v: ResultadoVista; cols: Columna[]; onAbrir: (a: Abrir) => void; onAbrirSaldo: (c: Columna) => void;
  marcoRef: RefObject<HTMLDivElement | null>; mostrarVacios: boolean;
  /** H7-NAV-1: columnas pasadas añadidas a la izquierda (no cuentan para los traspasos no compensados). */
  extra?: number;
  /** H7-NAV-1: previsión reconstruida de una columna pasada (null = no es pasada; undefined = aún calculándose). */
  prevision?: (c: Columna) => PrevisionCorte | null | undefined;
}) {
  const [abiertas, setAbiertas] = useState<Set<string>>(new Set());
  const grupos = porCategoria(v.lineas);
  // H7-NAV-1: celda prevista de una línea o de una categoría en una columna pasada: undefined = no es pasada (o aún se
  // está calculando); null = pasada sin ninguna previsión.
  const vistaPrev = (c: Columna) => prevision(c)?.vistas[v.vista];
  const prevLinea = (l: Linea, c: Columna): CeldaColumna | null | undefined => {
    const pv = vistaPrev(c);
    if (!pv) return undefined;
    const pl = pv.lineas.find((x) => x.clave === l.clave && x.cuenta === l.cuenta);
    return pl ? celdaColumna(pl, c, pv) : null;
  };
  const prevCategoria = (g: (typeof grupos)[number], c: Columna): CeldaColumna | null | undefined => {
    const pv = vistaPrev(c);
    if (!pv) return undefined;
    const pg = porCategoria(pv.lineas).find((x) => x.categoria === g.categoria && x.clase === g.clase);
    return pg ? totalCategoria(pg.lineas, c, pv) : null;
  };
  const alternar = (c: string) => setAbiertas((s) => { const n = new Set(s); if (n.has(c)) n.delete(c); else n.add(c); return n; });
  const consolidado = v.vista === 'CONSOLIDADO';

  // H7-REAL-11: los conceptos sin ninguna cifra en las columnas visibles no se muestran (el total no cambia); un concepto
  // dado de baja con Excel que ya no cuenta en ellas, sí (para verlo). H7-REAL-12: los conceptos siempre visibles, y todos
  // con «Mostrar conceptos vacíos».
  // H7-REAL-13: un concepto sin previsión no es una baja: su fila sigue (para anotar un apunte si hay un pago previsto).
  const visible = (l: Linea) => mostrarVacios || l.siempre_visible !== null || (l.sin_prevision ?? null) !== null
    || cols.some((c) => celdaColumna(l, c, v) !== null || (l.baja !== null && c.decenas.some((d) => d in (l.baja as NonNullable<Linea['baja']>).excel_ignorado)));
  const bloque = (gs0: typeof grupos) => gs0.map((g0) => ({ ...g0, lineas: g0.lineas.filter(visible) })).filter((g) => g.lineas.length > 0).map((g) => {
    // H7-REAL-4: una categoría de traspasos puede salir dos veces (internos y externos): clave propia.
    const externo = g.clase === 'TRASPASO_EXTERNO';
    const k = externo ? `${g.categoria} (externo)` : g.categoria;
    const abierta = abiertas.has(k);
    const abrir = (a: Abrir) => onAbrir({ ...a, externo });
    // H7-REAL-11: en el consolidado, cada concepto con su cuenta.
    const nombre = (l: Linea) => (consolidado ? `${l.concepto} · ${l.cuenta}` : l.concepto);
    return [
      <tr key={k} className="cf-categoria" data-cf-categoria={k}>
        <th scope="row">
          <span className="cf-cat-cabeza">
            <button type="button" className="cf-plegar" aria-expanded={abierta} onClick={() => alternar(k)} data-cf-plegar={k}>
              <span className="cf-chevron" aria-hidden="true">{abierta ? '▾' : '▸'}</span>
              {/* Fuera de la farmacia la sección ya da el nombre: Entradas / Salidas. */}
              {g.clase === 'FARMACIA' ? g.categoria.replace(/^R[ES]\s+/, '') : g.sentido === 'ENTRADA' ? 'Entradas' : 'Salidas'}
            </button>
          </span>
        </th>
        {cols.map((c) => <CeldaTabla key={c.clave} c={totalCategoria(g.lineas, c, v)} col={c} titulo={g.categoria} onAbrir={abrir} clave={`${k}|*|${c.clave}`} prev={prevCategoria(g, c)} />)}
      </tr>,
      ...(abierta ? g.lineas.map((l) => (
        <tr key={l.clave} className={`cf-concepto${l.media ? ' media' : ''}${l.siempre_visible?.hueco ? ' hueco' : ''}`} data-cf-concepto={l.concepto} data-cf-cuenta-linea={l.cuenta}
          data-cf-siempre-visible={l.siempre_visible ? (l.siempre_visible.hueco ? 'hueco' : 'excel') : undefined} data-cf-reclasificado={l.reclasificada ? l.reclasificada.de : undefined}
          data-cf-sin-prevision={l.sin_prevision ? 'si' : undefined}>
          <th scope="row">
            <span className="cf-concepto-nombre" title={`${nombre(l)}${l.incluye.length ? ` (incluye: ${l.incluye.join(', ')})` : ''}${l.baja ? ` · ${textoBaja(l.baja)}` : ''}${l.sin_prevision ? ` · ${TEXTO_SIN_PREVISION}` : ''}${l.reclasificada ? ` · ${textoReclasificada(l.reclasificada)}` : ''}${l.siempre_visible?.hueco ? ' · no está en el Excel: el apunte lo crea como concepto nuevo' : ''}`}>
              {l.concepto}{consolidado && <span className="cf-concepto-cuenta" data-cf-cuenta-etiqueta> · {l.cuenta}</span>}
              {l.baja && <span className="cf-concepto-baja" data-cf-baja-etiqueta> (baja)</span>}
              {l.siempre_visible?.hueco && <span className="cf-concepto-baja" data-cf-hueco-etiqueta> (sin datos en el Excel)</span>}
            </span>
          </th>
          {cols.map((c) => <CeldaTabla key={c.clave} c={celdaColumna(l, c, v)} col={c} titulo={`${nombre(l)} (${g.categoria})`} onAbrir={(a) => abrir({ ...a, incluye: l.incluye })} clave={`${k}|${nombre(l)}|${c.clave}`}
            linea={{ cuenta: v.vista, categoria: l.categoria, concepto: l.concepto, incluye: l.incluye, baja: l.baja, sin_prevision: l.sin_prevision, reclasificada: l.reclasificada, siempre_visible: l.siempre_visible }} previsto={tipoColumna(v, c) !== 'real'} prev={prevLinea(l, c)} />)}
        </tr>
      )) : []),
    ];
  });
  const seccion = (titulo: string, clave: string) => (
    // H7-REAL-11: con todo el horizonte la tabla es muy ancha: el título va en la primera columna (fija) y el resto vacío.
    <tr className="cf-seccion" data-cf-seccion={clave}><th scope="rowgroup">{titulo}</th><td colSpan={cols.length} /></tr>
  );
  const entradas = grupos.filter((g) => g.clase === 'FARMACIA' && g.sentido === 'ENTRADA');
  const salidas = grupos.filter((g) => g.clase === 'FARMACIA' && g.sentido === 'SALIDA');
  const noRel = grupos.filter((g) => g.clase === 'NO_RELACIONADA');
  const trasp = grupos.filter((g) => g.clase === 'TRASPASO');
  const traspExt = grupos.filter((g) => g.clase === 'TRASPASO_EXTERNO');
  // H7-NAV-1: de las columnas de siempre (no de las pasadas añadidas).
  const sinCompensar = consolidado ? traspasosNoCompensados(v, cols.slice(extra)) : [];
  const total = (campo: Parameters<typeof resumenColumna>[2]) => (c: Columna) => <span className="cf-num">{cifra(resumenColumna(v, c, campo))}</span>;

  return (
    <div className="cf-tabla-marco" tabIndex={0} aria-label="Tabla de cashflow (desplazable)" ref={marcoRef}>
      {/* H7-REAL-11: todo el horizonte: ancho fijo por columna (la tabla se desplaza dentro de su marco). */}
      <table className="cf-tabla" data-cf-tabla={v.vista} style={{ width: `calc(var(--cf-ancho-concepto) + ${cols.length} * var(--cf-ancho-col))` }}>
        <caption className="visualmente-oculto">Cashflow de {NOMBRE_VISTA[v.vista]} por {cols[0]?.escala === 'mes' ? 'mes' : 'decena'}, en euros</caption>
        <thead>
          <tr>
            <th scope="col" className="cf-esquina">€ <span className="tenue">(sin decimales)</span></th>
            {cols.map((c) => {
              const t = tipoColumna(v, c);
              return (
                <th key={c.clave} scope="col" className={`cf-col ${t}${c.actual ? ' actual' : ''}`} data-cf-columna={c.clave} data-cf-tipo={t}>
                  <span className="cf-col-texto">{textoColumna(c)}</span>
                  <span className="cf-col-anio">{c.clave.slice(0, 4)}{c.actual ? ' · hoy' : ''}</span>
                  <span className={`cf-col-tipo ${t}`}>{TEXTO_TIPO[t]}</span>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {seccion('Entradas', 'entradas')}
          {bloque(entradas)}
          <FilaTotal etiqueta="Total entradas" v={v} cols={cols} valor={total('entradas')} datos="entradas" />
          {seccion('Salidas', 'salidas')}
          {bloque(salidas)}
          <FilaTotal etiqueta="Total salidas" v={v} cols={cols} valor={total('salidas')} datos="salidas" />
          <FilaTotal etiqueta="Cash flow generado farmacia" v={v} cols={cols} valor={total('farmacia')} clase="generado" datos="farmacia" />
          {noRel.length > 0 && seccion('No relacionadas con la farmacia (cuentan en el saldo)', 'no_relacionadas')}
          {bloque(noRel)}
          {noRel.length > 0 && <FilaTotal etiqueta="Total no relacionadas" v={v} cols={cols} valor={total('no_relacionadas')} datos="no_relacionadas" />}
          {/* H7-REAL-4: traspasos externos (SL, fondos, valores…): entran o salen de verdad; también en el consolidado. */}
          {traspExt.length > 0 && seccion('Traspasos externos: SL, fondos, valores… (cuentan en el saldo)', 'traspasos_externos')}
          {bloque(traspExt)}
          {traspExt.length > 0 && <FilaTotal etiqueta="Total traspasos externos" v={v} cols={cols} valor={total('traspasos_externos')} datos="traspasos_externos" />}
          {!consolidado && trasp.length > 0 && seccion('Traspasos entre cuentas propias (PIO ↔ RITA)', 'traspasos')}
          {!consolidado && bloque(trasp)}
          {consolidado && (
            <tr className="cf-neutro" data-cf-traspasos-neutros>
              <th scope="row">Traspasos entre cuentas propias</th>
              <td colSpan={cols.length} className="tenue">
                Neutros en el consolidado: salen de una cuenta y entran en la otra.
                {/* H7-REAL-2: los que no se compensan (a la SL, fondos…) no son aviso: una sola línea plegada, de las decenas visibles. */}
                {sinCompensar.length > 0 && (
                  <details className="cf-traspasos-nc" data-cf-traspasos-no-compensados={sinCompensar.length}>
                    <summary>{plural(sinCompensar.length, 'decena con traspasos no compensados', 'decenas con traspasos no compensados')}</summary>
                    <ul>
                      {sinCompensar.map((x) => <li key={x.decena}><span>{textoDecenaLargo(x.decena)}</span><span className="cf-num">{eurosExactos(x.importe)}</span></li>)}
                    </ul>
                  </details>
                )}
              </td>
            </tr>
          )}
          <FilaTotal etiqueta="Saldo final" v={v} cols={cols} clase="saldo" datos="saldo" valor={(c) => {
            const s = saldoColumna(v, c);
            const negativo = s.saldo !== null && s.saldo < 0;
            const avisos = avisosColumna(r.avisos, c).filter((a) => (consolidado ? a.tipo === 'rojo' : a.cuenta === v.vista && a.tipo === 'naranja'));
            return (
              <button type="button" className="cf-cbtn cf-saldo-btn" onClick={() => onAbrirSaldo(c)}
                title={`Saldo ${textoColumnaLargo(c)}: ${eurosExactos(s.saldo)} (ver banco, fórmulas y cuadre)`}>
                <span className={`cf-saldo${negativo ? ' negativo' : ''}${avisos.length ? ` ${avisos.some((a) => a.tipo === 'rojo') ? 'rojo' : 'naranja'}` : ''}`} data-cf-saldo={c.clave}>
                  <span className="cf-num">{cifra(s.saldo)}</span>
                  {s.incompleto && <span className="cf-sub aviso" title="Hay importes pendientes: el saldo no los incluye">incompleto</span>}
                  {/* E7: diferencia informativa entre el banco y las fórmulas del Excel (nunca error). */}
                  {s.diferencia_banco !== null && <span className="cf-sub" data-cf-dif-banco>dif. banco {eurosExactos(s.diferencia_banco)}</span>}
                  {s.no_cuadra && <span className="cf-sub gris" data-cf-no-cuadra>no cuadra</span>}
                </span>
              </button>
            );
          }} />
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Desglose de una celda
// ---------------------------------------------------------------------------

function ListaVenc({ vs, titulo, motivo }: { vs: VencimientoCashflow[]; titulo?: string; motivo?: string }) {
  if (vs.length === 0) return null;
  return (
    <>
      {titulo !== undefined && <h4>{titulo}</h4>}
      <ul className="cf-venc">
        {vs.map((x) => (
          <li key={x.vencimiento_id} data-cf-venc={x.vencimiento_id}>
            <Link to={`/facturas/${x.factura_id}`}>{x.numero_factura ?? 'Factura sin número'}</Link>
            <span>{x.proveedor_nombre}</span>
            <span className="tenue">vto. {fechaCorta(x.fecha_vencimiento)} · {DICCIONARIO_ESTADOS[x.estado_pago].texto}{x.fecha_pago ? ` el ${fechaCorta(x.fecha_pago)}` : ''}</span>
            <span className="cf-num">{eurosExactos(x.importe)}</span>
            {motivo !== undefined && <span className="tenue" data-cf-motivo>Motivo: {motivo}</span>}
            {/* H7-LAB-1: origen del vencimiento y, si la hay, su marca (informativa: no cambia el cálculo). */}
            <span className="tenue cf-venc-origen" data-cf-origen={x.estado_revision === ESTADO_VALIDADA_PIO ? 'validada' : 'lector'}>
              {textoOrigenVencimiento(x)}
              {x.marca_vencimiento ? <> · <span className="insignia n" data-cf-marca={x.marca_vencimiento}>{x.marca_vencimiento}</span></> : null}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}

const MESES_LARGOS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const textoMesLargo = (ym: string) => {
  const m = MESES_LARGOS[Number(ym.slice(5, 7)) - 1];
  return `${m[0].toUpperCase()}${m.slice(1)} de ${ym.slice(0, 4)}`;
};

/**
 * H7-REAL-10 (regla 4): lo conocido del mes (apunte, Excel o vencimientos) frente a la estimación del mes (media o año
 * anterior): gana el mayor en valor absoluto; si gana la estimación, la diferencia va a su decena habitual.
 */
function DetalleMes({ m }: { m: NonNullable<Celda['mes']> }) {
  const estim = m.regla === 'ANIO_ANTERIOR' ? 'el año anterior' : 'la media';
  return (
    <p className={`cf-nota${m.gana === 'MEDIA' ? '' : ' tenue'}`} data-cf-mes={m.gana === 'MEDIA' ? 'media' : 'conocido'}>
      {textoMesLargo(m.mes)}: conocido (Excel, apunte o vencimientos) <strong className="cf-num">{eurosExactos(Math.abs(m.conocido))}</strong>{' '}
      frente {m.regla === 'ANIO_ANTERIOR' ? 'al año anterior' : 'a la media'} del mes <strong className="cf-num">{eurosExactos(Math.abs(m.media))}</strong>
      {m.gana === 'MEDIA' && m.diferencia !== null && m.decena_diferencia !== null
        ? <> → gana {estim}: lo conocido en sus decenas y la diferencia <strong className="cf-num">{eurosExactos(Math.abs(m.diferencia))}</strong> en {textoDecenaLargo(m.decena_diferencia)}.</>
        : m.apunte
          ? <> → manda el apunte manual: sin {m.regla === 'ANIO_ANTERIOR' ? 'año anterior' : 'media'} este mes.</>
          : <> → cuenta lo conocido; sin {m.regla === 'ANIO_ANTERIOR' ? 'año anterior' : 'media'} este mes.</>}
    </p>
  );
}

function DesgloseCelda({ c, d, mostrarMes = true }: { c: Celda; d: CashflowDTO; mostrarMes?: boolean }) {
  return (
    <section className="cf-desglose-celda" data-cf-desglose-fuente={c.fuente}>
      <h3>
        {c.cuenta} · {textoDecenaLargo(c.decena)} · <span className={`cf-fuente f-${c.fuente.toLowerCase()}`}>{TEXTO_FUENTE[c.fuente]}</span>
        <span className="cf-num cf-desglose-cifra">{eurosExactos(c.importe)}</span>
      </h3>
      {/* H7-REAL-10: comparación por mes (una vez por concepto y mes en el desglose). */}
      {c.mes && mostrarMes && <DetalleMes m={c.mes} />}
      {c.suma_media !== null && c.fuente !== 'MEDIA' && (
        <p className="cf-nota" data-cf-suma-media>Incluye la diferencia de {c.media?.regla === 'ANIO_ANTERIOR' ? 'año anterior' : 'media'} del mes: <strong className="cf-num">{eurosExactos(c.suma_media)}</strong>.</p>
      )}
      {/* H7-AP1: el apunte manual manda sobre el Excel y la media; con vencimientos, gana el mayor en valor absoluto. */}
      {c.apuntes.length > 0 && (
        <>
          <p className={c.fuente === 'MANUAL' ? 'cf-nota azul' : 'cf-nota'} data-cf-apunte-manda={c.fuente === 'MANUAL' ? 'si' : 'no'}>
            {c.fuente === 'MANUAL'
              ? <>El apunte manual manda en esta decena{c.excel_filas > 0 ? <> sobre lo anotado en el Excel ({eurosExactos(c.excel)}), que no suma</> : null}.
                {c.media ? ' La media del concepto se compara con el mes entero.' : null}</>
              : c.factura?.motivo === 'FACTURA'
                ? <>Hay un apunte manual en esta decena, pero manda la factura: el apunte no suma.</>
                : c.factura?.motivo === 'PARCIAL'
                  ? <>Hay un apunte manual en esta decena, pero cuenta el mayor entre lo facturado y la estimación (decena parcial): el apunte no suma.</>
                : <>Hay un apunte manual en esta decena, pero los vencimientos son mayores: cuentan ellos.</>}
          </p>
          <ul className="cf-venc" data-cf-apuntes>
            {c.apuntes.map((a) => (
              <li key={`${a.tipo}|${a.id}|${a.fecha}`} data-cf-apunte={a.id}>
                <span>Apunte manual: {a.nota ?? 'sin nota'} · {a.autor} · {fechaCorta(a.fecha)}</span>
                <span className="tenue">{a.tipo === 'OCURRENCIA' ? 'ocurrencia de un recurrente' : 'apunte suelto'} · creado el {fechaCorta(a.creado_at)}</span>
                <span className="cf-num">{eurosExactos((c.importe ?? c.comparada?.importe ?? 0) < 0 ? -a.importe : a.importe)}</span>
              </li>
            ))}
          </ul>
        </>
      )}
      {c.factura?.motivo === 'ABSORBIDA' && <p className="cf-nota naranja" data-cf-factura="absorbida">{textoFactura(c)}</p>}
      {c.fuente === 'REAL' && <p>Anotado en el Excel en una decena que ya tiene saldo de banco{c.excel_filas > 1 ? ` (${c.excel_filas} filas)` : ''}.</p>}
      {c.fuente === 'EXCEL' && (
        <p>Anotado en las decenas futuras del Excel{c.excel_filas > 1 ? ` (${c.excel_filas} filas)` : ''}
          {d.importaciones.find((i) => i.vigente) ? <>, importación del {fechaHora(d.importaciones.find((i) => i.vigente)!.importado_at)}</> : null}.</p>
      )}
      {c.vencimientos && (
        <>
          <h4 data-cf-parte="vencimientos">Vencimientos ({c.vencimientos.comercial})</h4>
          {/* H7-VENC-2: manda la factura (decisión de Pío, 11/12/2026); el Excel de la decena (o de la contigua) no suma y,
              si no coincide, se avisa en naranja. */}
          {c.factura?.motivo === 'FACTURA' && (
            <p className="cf-nota" data-cf-factura-manda>
              Cuenta la factura: <strong className="cf-num">{eurosExactos(absoluto(c.importe))}</strong>.{' '}
              {c.factura.excel_decena !== null
                ? <>Excel {c.factura.excel_decena === c.decena ? 'de esta decena' : `de ${textoDecenaLargo(c.factura.excel_decena)}`}: <strong className="cf-num">{eurosExactos(absoluto(c.factura.excel))}</strong> (no suma).</>
                : 'Sin Excel en esta decena.'}
            </p>
          )}
          {/* H7-VENC-3 (corrección 2): decena parcial: faltan facturas por llegar; cuenta el mayor entre lo facturado y la
              estimación (Excel o media), sin aviso de importe. */}
          {c.factura?.motivo === 'PARCIAL' && c.factura.parcial && (
            <div className="cf-nota cf-parcial" data-cf-parcial={c.factura.parcial.gana.toLowerCase()}>
              <p>
                <span className="cf-marca-parcial estatico">p</span> Decena parcial: faltan facturas por llegar
                {c.factura.parcial.cerrada_desde ? ` (periodo de facturación completo a partir del ${fechaCorta(c.factura.parcial.cerrada_desde)})` : ' (sin plazo de pago calculable)'}.
                Cuenta {c.factura.parcial.gana === 'ESTIMACION' ? `la estimación (${c.factura.parcial.esperado_fuente === 'EXCEL' ? 'Excel' : 'media'})` : 'lo facturado'}, la mayor.
              </p>
              <ul className="cf-venc">
                <li data-cf-parcial-facturado><span>Facturado ({plural(c.factura.parcial.facturas, 'factura', 'facturas')})</span><span className="cf-num">{eurosExactos(absoluto(c.factura.parcial.facturado))}</span></li>
                <li data-cf-parcial-pendiente><span>Estimado pendiente</span><span className="cf-num">{eurosExactos(absoluto(c.factura.parcial.pendiente))}</span></li>
                <li data-cf-parcial-esperado className="tenue">
                  <span>Esperado ({c.factura.parcial.esperado_fuente === 'EXCEL' ? 'Excel' : c.factura.parcial.esperado_fuente === 'MEDIA' ? 'media' : 'sin estimación'})</span>
                  <span className="cf-num">{eurosExactos(absoluto(c.factura.parcial.esperado))}</span>
                </li>
              </ul>
            </div>
          )}
          {c.factura?.motivo === 'SOLO_ABONO' && (
            <p className="cf-nota" data-cf-solo-abono>Solo abonos en esta decena: no sustituyen la previsión (cuenta {c.fuente === 'MANUAL' ? 'el apunte manual' : c.fuente === 'MEDIA' ? 'la media' : 'el Excel'}).</p>
          )}
          {esProvisional(c) && (
            <p className="cf-nota naranja" data-cf-provisional>{TEXTO_PROVISIONAL}.</p>
          )}
          {/* Fuera de la lista blanca (CITA_MANDA_FACTURA): regla anterior, gana el mayor en valor absoluto. */}
          {c.factura === null && c.fuente !== 'VENCIMIENTOS' && c.comparada?.fuente === 'VENCIMIENTOS' && (
            <p className="cf-nota" data-cf-venc-minimo={c.fuente.toLowerCase()}>
              Vencimientos conocidos <strong className="cf-num">{eurosExactos(Math.abs(c.comparada.importe))}</strong> (inferiores {TEXTO_FRENTE[c.fuente] ?? 'a la previsión'}):
              solo existen para las facturas ya recibidas, así que cuenta {TEXTO_CUENTA[c.fuente] ?? 'la previsión'}, <strong className="cf-num">{eurosExactos(absoluto(c.importe))}</strong>.
            </p>
          )}
          {c.factura === null && c.fuente === 'VENCIMIENTOS' && c.comparada && c.comparada.fuente !== 'VENCIMIENTOS' && (
            <p className="cf-nota" data-cf-venc-ganan={c.comparada.fuente.toLowerCase()}>
              Ganan los vencimientos: {TEXTO_OTRA[c.comparada.fuente]} <strong className="cf-num">{eurosExactos(Math.abs(c.comparada.importe))}</strong> (inferior a los vencimientos).
            </p>
          )}
          <p>Vencimientos de <strong>{c.vencimientos.comercial}</strong> en el sistema para esta decena{c.factura === null
            ? ': se comparan con la previsión del concepto (apunte, Excel o media, la primera que haya) y cuenta la mayor.' : '.'}
            {' '}Neto (cargos − abonos): <strong className="cf-num">{eurosExactos(c.vencimientos.neto)}</strong>.</p>
          {c.factura === null && (
            <p className={c.diferencia ? 'cf-nota naranja' : 'tenue'} data-cf-comparacion={c.diferencia ? 'diferencia' : 'igual'}>
              Excel: {c.excel_filas > 0 ? eurosExactos(c.excel) : 'sin anotar'}.
              {c.diferencia ? <> <strong>Posible duplicado o diferencia</strong>{vencConSigno(c) !== null && c.excel !== null ? `: ${eurosExactos(Math.round(((vencConSigno(c) as number) - c.excel) * 100) / 100)} entre los dos` : ''}.</> : c.excel_filas > 0 ? ' Coinciden.' : ''}
            </p>
          )}
          {c.factura?.motivo === 'FACTURA' && (
            <p className={c.diferencia ? 'cf-nota naranja' : 'tenue'} data-cf-comparacion={c.diferencia ? 'diferencia' : 'igual'}>
              {c.diferencia ? textoFactura(c) : c.factura.excel_decena !== null ? 'Factura y Excel coinciden.' : 'Sin Excel con el que comparar.'}
            </p>
          )}
          <ListaVenc vs={c.vencimientos.incluidos} titulo="Suman" />
          {c.vencimientos.sin_importe > 0 && <p className="cf-nota">{plural(c.vencimientos.sin_importe, 'vencimiento sin importe', 'vencimientos sin importe')}: no suman (importe pendiente).</p>}
          <ListaVenc vs={c.vencimientos.ya_en_banco} titulo="Ya pagados antes del último saldo de banco (no suman)" />
          <ListaVenc vs={c.vencimientos.no_documentado} titulo="Sentido no documentado (no suman)" />
          <ListaVenc vs={c.vencimientos.cargo_negativo} titulo="Importe negativo: revisar (no suman)" />
        </>
      )}
      {c.media && c.apuntes.length === 0 && (
        <>
          {c.media.excluidos.length > 0 && (
            <>
              <h4 data-cf-parte="media-resto">Media del resto</h4>
              <p data-cf-excluidos>Sin {c.media.excluidos.join(', ')}: esta decena ya los prevé (vencimientos o Excel), así que no entran en la media.</p>
            </>
          )}
          {c.media.regla === 'ANIO_ANTERIOR'
            ? (c.media.motivo === 'ESPORADICO'
              ? <p data-cf-regla="anio_anterior" data-cf-motivo="esporadico">Año anterior: concepto esporádico (movimiento en {plural(c.media.meses_con_movimiento, 'mes', 'meses')} de los últimos 12): la misma decena del mismo mes del año anterior, no la media.</p>
              : <p data-cf-regla="anio_anterior" data-cf-motivo="modelo">Año anterior: impuesto trimestral («RS Modelo …»): la misma decena del mismo mes del año anterior, no la media.</p>)
            : (
              <>
                {/* H7-REAL-8: ventana de la media (decisión de Pío, 25/11/2026). */}
                <p className="cf-media-ventana" data-cf-media-ventana={c.media.base.length}>
                  <strong>Media de {c.media.base.length} {c.media.base.length === 1 ? 'mes' : 'meses'} (misma decena)</strong>
                </p>
                <p data-cf-regla="posicion">Media del concepto en la {c.media.posicion}.ª decena del mes en {c.media.base.length === 1 ? 'el último mes real' : `los últimos ${c.media.base.length} meses reales`}:</p>
              </>
            )}
          <ul className="cf-media" data-cf-media>
            {c.media.base.map((b) => <li key={b.clave}><span>{textoDecenaLargo(b.clave)}</span><span className="cf-num">{eurosExactos(b.importe)}</span></li>)}
            <li className="cf-media-total">
              <span>{c.media.regla === 'ANIO_ANTERIOR' ? 'Año anterior' : `Media (suma ÷ ${c.media.base.length})`}</span>
              <span className="cf-num">{eurosExactos(c.media.media)}</span>
            </li>
          </ul>
          {c.media.sin_importe > 0 && <p className="cf-nota">{plural(c.media.sin_importe, 'fila sin importe', 'filas sin importe')} en esas decenas: no suman en la media.</p>}
        </>
      )}
      {c.desconocidos > 0 && !c.vencimientos && <p className="cf-nota">{plural(c.desconocidos, 'fila sin importe', 'filas sin importe')}: no suman.</p>}
    </section>
  );
}

/**
 * H7-AP1: panel «Apunte manual» de la celda de un concepto (vista PIO o RITA) en una columna con decenas futuras: fecha
 * dentro de la columna y después del último saldo de banco. El concepto tiene que estar en la plantilla del Excel o
 * entre los conceptos nuevos (si la línea suma conceptos equivalentes, el primero que esté).
 */
function PanelApunte({ abrir, d, onCambio }: { abrir: Abrir; d: CashflowDTO; onCambio: (texto: string) => void }) {
  const l = abrir.linea;
  if (!l || l.cuenta === 'CONSOLIDADO') return null;
  const limite = limiteFuturo(d, l.cuenta);
  const desde = limite === null ? null : [primerDiaFuturo(limite), abrir.col.desde].sort()[1];
  if (desde === null || desde > abrir.col.hasta) return null; // columna ya real: lo real es el Excel
  const pl = plantillaCuenta(d, d.previsiones, l.cuenta);
  // H7-REAL-12: una línea reclasificada guarda el apunte con la categoría del Excel (la de la plantilla).
  const categoria = l.reclasificada?.de ?? l.categoria;
  const concepto = [l.concepto, ...l.incluye].map((x) => conceptoEnPlantilla(pl, categoria, x)).find((x) => x !== null) ?? null;
  // H7-REAL-12: hueco de un concepto siempre visible que no está en el Excel: el apunte lo crea como concepto nuevo.
  const hueco = concepto === null && l.siempre_visible?.hueco === true && pl.some((c) => c.categoria === categoria);
  const texto = abrir.col.escala === 'decenas' ? `la decena ${textoDecenaLargo(abrir.col.clave)}` : `el mes ${textoColumnaLargo(abrir.col)}`;
  const fija: CeldaFija | null = concepto !== null ? { cuenta: l.cuenta, categoria, concepto, desde, hasta: abrir.col.hasta, texto }
    : hueco ? { cuenta: l.cuenta, categoria, concepto: l.concepto, desde, hasta: abrir.col.hasta, texto, nuevo: true } : null;
  return (
    <section className="cf-desglose-celda ap-panel" data-ap-panel>
      <h3>Apunte manual <span className="tenue">· manda sobre el Excel y la media de este concepto</span></h3>
      {fija === null
        ? <p className="cf-nota" data-ap-panel-sin-plantilla>Este concepto no está en la plantilla del Excel vigente: usa «Añadir apunte» con un concepto nuevo.</p>
        : <FormularioApunte d={d} fija={fija} onHecho={onCambio} />}
    </section>
  );
}

/** H7-NAV-1: previsión reconstruida de una columna pasada en el desglose: total, diferencia con lo real y de dónde sale. */
/** H7-NAV-1: previsiones pasadas de una lectura (por corte) y quién las calcula. */
interface EstadoPasado {
  entrada: Entrada;
  mapa: Map<string, PrevisionCorte>;
  pedir(cortes: readonly string[]): void;
  /** H7-NAV-1 (20/12): los de las columnas a la vista y las de al lado, antes que los demás. */
  priorizar(cortes: readonly string[]): void;
  cerrar(): void;
}
function crearEstadoPasado(entrada: Entrada, alLlegar: () => void): EstadoPasado {
  const mapa = new Map<string, PrevisionCorte>();
  const pedidos = new Set<string>();
  let cerrado = false;
  let hilo: Worker | null = null;
  // Respaldo: en este hilo, un corte por turno (los pedidos aún sin respuesta).
  const cola: string[] = [];
  let turno = 0;
  const enEste = () => {
    turno = 0;
    const c = cola.shift();
    if (cerrado || c === undefined) return;
    if (!mapa.has(c)) { mapa.set(c, previsionCorte(entrada, c)); alLlegar(); }
    turno = window.setTimeout(enEste, 0);
  };
  const aEste = (cs: readonly string[]) => {
    cola.push(...cs.filter((c) => !mapa.has(c)));
    if (turno === 0) turno = window.setTimeout(enEste, 0);
  };
  const sinHilo = () => {
    hilo?.terminate();
    hilo = null;
    aEste([...pedidos].sort().reverse());
  };
  try {
    hilo = new Worker(new URL('./pasado.worker.ts', import.meta.url), { type: 'module' });
    hilo.onmessage = (ev: MessageEvent<RespuestaPasado>) => {
      if (cerrado) return;
      const m = ev.data;
      if ('prevision' in m) { mapa.set(m.corte, m.prevision); alLlegar(); } else aEste([m.corte]); // error: aquí, igual que antes
    };
    hilo.onerror = (ev) => { ev.preventDefault(); if (!cerrado) sinHilo(); };
    hilo.postMessage({ entrada } satisfies PeticionPasado);
  } catch {
    hilo?.terminate();
    hilo = null;
  }
  return {
    entrada, mapa,
    pedir(cortes) {
      const nuevos = cortes.filter((c) => !pedidos.has(c));
      if (cerrado || nuevos.length === 0) return;
      for (const c of nuevos) pedidos.add(c);
      if (hilo !== null) hilo.postMessage({ cortes: nuevos } satisfies PeticionPasado);
      else aEste(nuevos);
    },
    priorizar(cortes) {
      const p = cortes.filter((c) => pedidos.has(c) && !mapa.has(c));
      if (cerrado || p.length === 0) return;
      if (hilo !== null) { hilo.postMessage({ prioridad: p } satisfies PeticionPasado); return; }
      const resto = cola.filter((c) => !p.includes(c));
      cola.length = 0;
      cola.push(...p, ...resto);
    },
    cerrar() { cerrado = true; hilo?.terminate(); hilo = null; window.clearTimeout(turno); },
  };
}

function DesglosePrevision({ abrir, d }: { abrir: Abrir; d: CashflowDTO }) {
  const p = abrir.prevision ?? null;
  const real = abrir.celda?.importe ?? null;
  const dif = p === null || abrir.celda === null ? null : diferenciaPrevision(real, p.importe);
  const celdas = (p?.celdas ?? []).flatMap((c) => (c.partes.length ? c.partes : [c]));
  return (
    <section className="cf-desglose-celda cf-desglose-prevision" data-cf-desglose-prevision={p === null ? 'ninguna' : 'si'}>
      <h3>
        Previsión reconstruida <span className="insignia n">Solo lectura</span>
        <span className="cf-num cf-desglose-cifra">{p === null ? 'sin previsión' : eurosExactos(p.importe)}</span>
      </h3>
      <p className="tenue">{TEXTO_PREVISION_RECONSTRUIDA}.</p>
      <p className="tenue" data-cf-excel-no-disponible>{TEXTO_EXCEL_NO_DISPONIBLE}.</p>
      {p !== null && (
        <p className="cf-nota" data-cf-desglose-prevision-dif={dif ?? ''}>
          Real {abrir.celda === null ? 'sin movimientos' : <strong className="cf-num">{eurosExactos(real)}</strong>} · previsto <strong className="cf-num">{eurosExactos(p.importe)}</strong>
          {abrir.celda !== null && <> · diferencia (real − previsto) <strong className="cf-num">{dif === null ? '—' : eurosExactos(dif)}</strong></>}.
        </p>
      )}
      {p === null && <p className="cf-nota" data-cf-sin-prevision-pasada>Para esta columna no había ninguna previsión (ni apunte, ni vencimientos, ni media o año anterior).</p>}
      {celdas.map((c, i) => <DesgloseCelda key={i} c={c} d={d} mostrarMes={c.mes === null || celdas.findIndex((x) => x.mes === c.mes) === i} />)}
    </section>
  );
}

function Desglose({ abrir, d, onCerrar, onCambio }: { abrir: Abrir; d: CashflowDTO; onCerrar: () => void; onCambio: (texto: string) => void }) {
  const celdas = (abrir.celda?.celdas ?? []).flatMap((c) => (c.partes.length ? c.partes : [c]));
  // H7-AP1: facturas que pueden sustituir a un apunte de esta celda.
  const ids = new Set(celdas.flatMap((c) => c.apuntes.map((a) => `${a.tipo}|${a.id}|${a.fecha}`)));
  const sugerencias = ids.size === 0 ? [] : candidatosSustitucion(contextoDe(d), d.vencimientos)
    .filter((c) => ids.has(c.tipo === 'SUELTO' ? `SUELTO|${c.apunte_id}|${c.fecha}` : `OCURRENCIA|${c.recurrente_id}|${c.fecha}`));
  const subtitulo = abrir.celda === null ? `${textoColumnaLargo(abrir.col)} · sin movimientos`
    : `${textoColumnaLargo(abrir.col)} · ${TEXTO_TIPO[abrir.celda.tipo]} · total ${eurosExactos(abrir.celda.importe)}`;
  return (
    <Dialogo titulo={abrir.titulo} subtitulo={subtitulo} onCerrar={onCerrar}>
      {abrir.externo && (
        <p className="cf-nota naranja" data-cf-traspaso-externo>
          <strong>Traspaso externo</strong> (SL, fondos, valores…): no es entre PIO y RITA, así que es una entrada o salida real y cuenta en el saldo de la cuenta y en el consolidado.
        </p>
      )}
      {/* H7-REAL-7: cifra que suma conceptos del Excel equivalentes (decisión de Pío, 25/11/2026). */}
      {abrir.incluye && abrir.incluye.length > 0 && (
        <p className="cf-nota" data-cf-incluye={abrir.incluye.join('|')}>
          Incluye: {abrir.incluye.join(', ')} (mismo proveedor en el Excel con otro nombre).
        </p>
      )}
      {/* H7-REAL-12: concepto reclasificado (RECLASIFICACION_CONCEPTOS) y hueco de un concepto siempre visible. */}
      {abrir.linea?.reclasificada && (
        <p className="cf-nota" data-cf-reclasificado-nota>
          <strong>{textoReclasificada(abrir.linea.reclasificada)}</strong>: real, Excel, media, apuntes y vencimientos van en esta categoría; el saldo no cambia.
        </p>
      )}
      {abrir.linea?.siempre_visible?.hueco && (
        <p className="cf-nota" data-cf-hueco-nota>
          <strong>{abrir.linea.concepto}</strong> no está en el Excel importado: se muestra siempre ({abrir.linea.siempre_visible.cita}) para anotar apuntes; el primer apunte lo crea como concepto nuevo.
        </p>
      )}
      {/* H7-REAL-13: concepto sin previsión (CONCEPTOS_SIN_PREVISION), en el desglose de una columna con decenas futuras. */}
      {abrir.linea?.sin_prevision && (abrir.celda === null || abrir.celda.tipo !== 'real') && (
        <p className="cf-nota" data-cf-sin-prevision-nota title={abrir.linea.sin_prevision.cita}>
          <strong>{TEXTO_SIN_PREVISION}</strong> ({abrir.linea.sin_prevision.cita}).
        </p>
      )}
      {/* H7-REAL-11: concepto dado de baja (CONCEPTOS_DE_BAJA). */}
      {abrir.linea?.baja && (() => {
        const b = abrir.linea.baja;
        const ignorado = abrir.col.decenas.flatMap((x) => (x in b.excel_ignorado ? [b.excel_ignorado[x]] : []));
        return (
          <p className="cf-nota" data-cf-baja>
            <strong>{textoBaja(b)}</strong> ({b.cita}): sin media, Excel ni año anterior; los apuntes manuales y los vencimientos del sistema sí cuentan.
            {ignorado.length > 0 && <> Anotado en el Excel que no cuenta: <strong className="cf-num" data-cf-baja-excel>{eurosExactos(ignorado.reduce((a, x) => Math.round((a + x) * 100) / 100, 0))}</strong>.</>}
          </p>
        );
      })()}
      {celdas.map((c, i) => (
        <DesgloseCelda key={i} c={c} d={d}
          mostrarMes={c.mes === null || celdas.findIndex((x) => x.mes === c.mes) === i} />
      ))}
      {/* H7-NAV-1: columna pasada: previsión reconstruida, solo lectura (decisión de Pío, 18/12/2026). */}
      {abrir.prevision !== undefined && <DesglosePrevision abrir={abrir} d={d} />}
      {sugerencias.length > 0 && (
        <section className="cf-desglose-celda" data-ap-sugerencias-celda={sugerencias.length}>
          <h3>Factura que coincide con el apunte</h3>
          <ul className="ap-lista">{sugerencias.map((c) => <Sugerencia key={c.clave} c={c} d={d} onHecho={onCambio} />)}</ul>
        </section>
      )}
      <PanelApunte abrir={abrir} d={d} onCambio={onCambio} />
    </Dialogo>
  );
}

/** H7-REAL: saldo de una decena de una cuenta: banco frente a fórmulas (E7) y cuadre de control de la importación. */
function DesgloseSaldoDecena({ v, d }: { v: ResultadoVista; d: string }) {
  const x = v.decenas[d];
  if (!x) return null;
  const q = x.cuadre;
  const fila = (etiqueta: ReactNode, valor: ReactNode, clase = '') => <li className={clase}><span>{etiqueta}</span><span className="cf-num">{valor}</span></li>;
  return (
    <section className="cf-desglose-celda" data-cf-desglose-saldo={`${v.vista}|${d}`}>
      <h3>
        {v.vista} · {textoDecenaLargo(d)} · <span className="cf-fuente">{x.real ? 'Real' : 'Previsto'}</span>
        <span className="cf-num cf-desglose-cifra">{eurosExactos(x.saldo)}</span>
      </h3>
      <p className="tenue">{x.real ? 'Saldo real: el del banco.' : 'Saldo previsto: el anterior más entradas menos salidas de la previsión.'}</p>
      <ul className="cf-media">
        {fila('Saldo del banco', x.saldo_bancos === null ? 'aún no cuadrada con el banco' : eurosExactos(x.saldo_bancos))}
        {fila('Saldo según las fórmulas del Excel', eurosExactos(x.saldo_formulas))}
      </ul>
      {x.diferencia_banco !== null && (
        <p className="cf-nota" data-cf-e7>
          Diferencia banco − fórmulas: <strong className="cf-num">{eurosExactos(x.diferencia_banco)}</strong>. Es informativa: el saldo real es el del banco.
        </p>
      )}
      <h4>Cuadre de la importación</h4>
      {q === null ? <p className="tenue" data-cf-cuadre="sin-datos">Sin datos para comprobarlo (falta el saldo inicial, el de las fórmulas o algún importe).</p> : (
        <>
          <ul className="cf-media" data-cf-cuadre={q.cuadra ? 'cuadra' : 'no-cuadra'}>
            {fila('Saldo inicial', eurosExactos(q.saldo_inicial))}
            {fila('+ Entradas (RE)', eurosExactos(q.entradas))}
            {fila('− Salidas (RS)', eurosExactos(q.salidas))}
            {fila('= Resultado', eurosExactos(q.esperado), 'cf-media-total')}
            {fila('Saldo de las fórmulas', eurosExactos(q.saldo_formulas))}
          </ul>
          {q.cuadra
            ? <p className="tenue">Cuadra ({plural(q.filas, 'importe', 'importes')}; tolerancia {String(TOLERANCIA_CUADRE_POR_IMPORTE).replace('.', ',')} € por importe).</p>
            : <p className="cf-nota" data-cf-no-cuadra-detalle>Datos de la importación no cuadran: diferencia de <strong className="cf-num">{eurosExactos(q.diferencia)}</strong>. La web no lo corrige.</p>}
        </>
      )}
    </section>
  );
}

function DesgloseSaldo({ r, vista, col, onCerrar }: { r: ResultadoCashflow; vista: VistaCuenta; col: Columna; onCerrar: () => void }) {
  const cuentas = vista === 'CONSOLIDADO' ? CUENTAS_CASHFLOW.filter((c) => r.vistas[c]) : [vista];
  const s = saldoColumna(r.vistas[vista], col);
  return (
    <Dialogo titulo={`Saldo final ${NOMBRE_VISTA[vista]}`} subtitulo={`${textoColumnaLargo(col)} · ${TEXTO_TIPO[tipoColumna(r.vistas[vista], col)]} · ${eurosExactos(s.saldo)}`}
      onCerrar={onCerrar} datos="saldo">
      {cuentas.flatMap((c) => col.decenas.map((d) => <DesgloseSaldoDecena key={`${c}|${d}`} v={r.vistas[c]} d={d} />))}
    </Dialogo>
  );
}

// ---------------------------------------------------------------------------
// Lo que queda fuera
// ---------------------------------------------------------------------------

function Fuera({ r }: { r: ResultadoCashflow }) {
  const f = r.fuera;
  const filas: [string, number, string][] = [
    ['cuentas-fuera', f.cuentas_fuera.length, `${f.cuentas_fuera.length === 1 ? 'cuenta' : 'cuentas'} fuera de la pantalla: ${f.cuentas_fuera.join(', ')}`
      + (f.filas_otras_cuentas > 0 ? ` (${plural(f.filas_otras_cuentas, 'fila', 'filas')} en la importación vigente, no se suman)` : ' (sin filas en la importación vigente)')],
    // H7-LAB-1b (2.ª parte): singular y plural según el número; los ambiguos van a su bloque propio («Vencimientos ambiguos»).
    ['sin-concepto', f.venc_sin_concepto.length, `${pl(f.venc_sin_concepto.length, 'vencimiento', 'vencimientos')} de PIO sin concepto en el Excel (su proveedor no tiene correspondencia por nombre comercial)`],
    ['no-suman', f.venc_no_suman.length, `${pl(f.venc_no_suman.length, 'vencimiento con concepto que no suma', 'vencimientos con concepto que no suman')} (ya pagados, sentido no documentado o importe negativo): cuenta el Excel`],
    ['decenas-reales', f.venc_en_decenas_reales.length, `${pl(f.venc_en_decenas_reales.length, 'vencimiento', 'vencimientos')} sin pagar con fecha en decenas ya reales (lo real es el Excel)`],
    ['sin-fecha', f.venc_sin_fecha, `${pl(f.venc_sin_fecha, 'vencimiento', 'vencimientos')} sin fecha`],
    ['otra-importacion', f.filas_otra_importacion, pl(f.filas_otra_importacion, 'fila de una importación que no es la vigente (no se usa)', 'filas de una importación que no es la vigente (no se usan)')],
    ['no-reconocidas', f.filas_no_reconocidas, `${pl(f.filas_no_reconocidas, 'fila', 'filas')} con categoría sin RE/RS${f.categorias_no_reconocidas.length ? `: ${f.categorias_no_reconocidas.join(', ')}` : ''}`],
    ['decena-no-valida', f.filas_decena_no_valida, `${pl(f.filas_decena_no_valida, 'fila', 'filas')} con una decena no válida`],
  ];
  const visibles = filas.filter(([, n]) => n > 0);
  const proveedores = [...new Set(f.venc_sin_concepto.map((v) => v.proveedor_nombre))].sort();
  return (
    <details className="tarjeta cf-fuera" data-cf-fuera>
      <summary>Fuera de la previsión <span className="insignia n">{visibles.reduce((a, [, n]) => a + n, 0)}</span></summary>
      {visibles.length === 0 ? <p className="tenue">Nada queda fuera.</p> : (
        <ul>
          {visibles.map(([k, n, t]) => <li key={k} data-cf-fuera-item={k}><strong className="cf-num">{n}</strong> {t}</li>)}
        </ul>
      )}
      {proveedores.length > 0 && <p className="tenue">Proveedores sin correspondencia: {proveedores.join(', ')}.</p>}
    </details>
  );
}
/** Singular o plural según n (sin el número). */
const pl = (n: number, uno: string, varios: string) => (n === 1 ? uno : varios);

/**
 * H7-LAB-1b (2.ª parte): avisos de cabecera, uno por caso con N > 0 y su importe; pulsar abre su bloque y lleva a él.
 */
function AvisosExclusion({ r }: { r: ResultadoCashflow }) {
  const casos: [string, VencimientoCashflow[], string][] = [
    ['sin-fila', r.fuera.venc_sin_fila, MOTIVO_SIN_FILA],
    ['ambiguos', r.fuera.venc_ambiguos, MOTIVO_AMBIGUO],
    // M56B: cargo y abonos de Dermofarm con neto negativo: fuera del saldo hasta revisarlo.
    ['neto-negativo', r.fuera.venc_abono_neto_negativo ?? [], MOTIVO_NETO_NEGATIVO],
  ];
  const ir = (k: string) => {
    const el = document.querySelector<HTMLDetailsElement>(`details[data-cf-${k}]`);
    if (!el) return;
    el.open = true;
    el.scrollIntoView({ block: 'start', behavior: 'smooth' });
  };
  return (
    <>
      {casos.filter(([, vs]) => vs.length > 0).map(([k, vs, motivo]) => (
        <button key={k} type="button" className="cf-aviso-exclusion" data-cf-aviso-exclusion={k} onClick={() => ir(k)}>
          {textoAvisoExclusion(vs.length, eurosExactos(totalVencimientos(vs).neto), motivo)}
          <span className="cf-aviso-exclusion-ir">Ver</span>
        </button>
      ))}
    </>
  );
}

/**
 * H7-LAB-1: bloques grises de la asignación CIF → fila. «Facturas sin fila del cashflow»: vencimientos con CIF sin fila
 * vigente (no suman). «Abonos pendientes de aplicar»: abonos de los CIF con regla GANA_MAYOR (ni suman ni restan).
 * H7-LAB-1b: «Vencimientos ambiguos» (nombre comercial con varias filas del Excel: no suman), con su motivo.
 */
/**
 * H7-LAB-1b: total en euros de un bloque gris (neto = cargos − abonos de los conocidos; totalVencimientos). Sin ninguno
 * conocido: «importe pendiente» (nunca 0); los de importe o sentido desconocido se cuentan aparte.
 */
function TotalGris({ vs }: { vs: VencimientoCashflow[] }) {
  const t = totalVencimientos(vs);
  return (
    <span className="cf-num" data-cf-total-eur={t.neto ?? 'null'} data-cf-total-desconocidos={t.desconocidos}>
      {eurosExactos(t.neto)}
      {t.desconocidos > 0 && <span className="tenue"> · {plural(t.desconocidos, 'sin importe o sentido', 'sin importe o sentido')}</span>}
    </span>
  );
}

function BloquesCifFila({ r }: { r: ResultadoCashflow }) {
  const bloques: [string, string, VencimientoCashflow[], string, string | undefined][] = [
    ['sin-fila', TEXTO_SIN_FILA, r.fuera.venc_sin_fila, NOTA_SIN_FILA, undefined],
    ['ambiguos', TEXTO_AMBIGUOS, r.fuera.venc_ambiguos, NOTA_AMBIGUOS, MOTIVO_AMBIGUO],
    ['abonos-pendientes', TEXTO_ABONOS_PENDIENTES, r.fuera.venc_abonos_pendientes, NOTA_ABONOS_PENDIENTES, undefined],
  ];
  return (
    <>
      {bloques.filter(([, , vs]) => vs.length > 0).map(([k, titulo, vs, nota, motivo]) => (
        <details key={k} className="tarjeta cf-fuera cf-gris" {...{ [`data-cf-${k}`]: vs.length }}>
          <summary>{titulo} <span className="insignia n">{vs.length}</span> <TotalGris vs={vs} /></summary>
          <p className="tenue">{nota}</p>
          <ListaVenc vs={vs} motivo={motivo} />
        </details>
      ))}
      {(r.fuera.venc_abono_neto_negativo?.length ?? 0) > 0 && (
        <details className="tarjeta cf-fuera cf-naranja" data-cf-neto-negativo={r.fuera.venc_abono_neto_negativo?.length}>
          <summary>{TEXTO_NETO_NEGATIVO} <span className="insignia o">{r.fuera.venc_abono_neto_negativo?.length}</span> <TotalGris vs={r.fuera.venc_abono_neto_negativo ?? []} /></summary>
          <p>{NOTA_NETO_NEGATIVO}</p>
          <ListaVenc vs={r.fuera.venc_abono_neto_negativo ?? []} motivo={MOTIVO_NETO_NEGATIVO} />
        </details>
      )}
    </>
  );
}

/** M56B: textos del bloque de neto negativo (abonos de Dermofarm). */
const MOTIVO_NETO_NEGATIVO = 'neto negativo tras los abonos de Dermofarm: revisar';
const TEXTO_NETO_NEGATIVO = 'Dermofarm: cargo con neto negativo tras abonos';
const NOTA_NETO_NEGATIVO = 'El cargo del día y sus abonos quedan fuera del saldo hasta revisarlo (decisión de Pío).';

// ---------------------------------------------------------------------------
// Página
// ---------------------------------------------------------------------------

export function PaginaCashflow() {
  const { carga, recargando, recargar } = useApiRecargable<CashflowDTO>('/api/cashflow');
  const [params, setParams] = useSearchParams();
  const movil = useMedia(MOVIL);
  const escala: Escala = params.get('escala') === 'mes' ? 'mes' : 'decenas';
  const p = params.get('cuenta');
  const vista: VistaCuenta = p === 'PIO' || p === 'RITA' ? p : 'CONSOLIDADO';
  const [abrir, setAbrir] = useState<Abrir | null>(null);
  const [abrirSaldo, setAbrirSaldo] = useState<Columna | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const cerrar = useCallback(() => setAbrir(null), []);
  const cerrarSaldo = useCallback(() => setAbrirSaldo(null), []);
  // H7-AP1: tras guardar o anular un apunte: se cierra el desglose, se relee y el aviso queda en «Apuntes manuales».
  const cambio = useCallback((texto: string) => { setAbrir(null); setAviso(texto); recargar(); }, [recargar]);
  const d = carga.estado === 'ok' ? carga.datos : null;
  // H7-AP1: los apuntes manuales (sueltos y ocurrencias) entran en el motor: mandan sobre el Excel y la media.
  // H7-REAL-12: con los conceptos nuevos (un concepto siempre visible creado desde su hueco sigue visible sin cifras).
  // La misma entrada que check:real (entradaMotor).
  const entrada = useMemo(() => (d ? entradaMotor(d) : null), [d]);
  const r = useMemo(() => (entrada ? calcularCashflow(entrada) : null), [entrada]);
  // H7-NAV-1: previsión reconstruida de las columnas pasadas (otro cálculo por columna; el principal no cambia), en un hilo
  // aparte (src/pasado.worker.ts) para no bloquear la pantalla; se rehace con cada lectura (importación o apunte nuevo).
  const pasado = useRef<EstadoPasado | null>(null);
  const [listasPasado, setListasPasado] = useState(0);
  // H7-REAL-12: «Mostrar conceptos vacíos» (desmarcada por defecto; recordada en este navegador).
  const [mostrarVacios, setMostrarVacios] = useState<boolean>(() => leerBooleano(CLAVE_VACIOS));
  const cambiarVacios = (v: boolean) => { setMostrarVacios(v); guardarBooleano(CLAVE_VACIOS, v); };
  // H7-REAL-11: todo el horizonte de previsión (12 meses tras la última decena real), en Decenas y en Mes.
  const ultimaReal = r?.vistas.CONSOLIDADO?.ultima_real ?? null;
  const cols = useMemo(() => (d ? columnasVista(d.hoy, escala, d.config, ultimaReal) : []), [d, escala, ultimaReal]);
  // H7-NAV-1: la tabla llega hasta 12 meses atrás (el gráfico, como siempre); al abrir, la misma posición que antes.
  const primeraConDatos = r ? Object.keys(r.vistas.CONSOLIDADO?.decenas ?? {}).sort()[0] ?? null : null;
  const colsTabla = useMemo(() => (d ? columnasConPasado(cols, d.hoy, primeraConDatos) : []), [d, cols, primeraConDatos]);
  const extraPasado = colsTabla.length - cols.length;
  // H7-NAV-1: un hilo por lectura; los cortes se piden de la columna más reciente a la más antigua y cada respuesta vuelve
  // a pintar la tabla. Sin hilo (o si falla), el mismo cálculo en este, un corte por turno.
  useEffect(() => {
    if (!entrada) return undefined;
    // Repintado agrupado: como mucho uno cada 150 ms mientras llegan cortes.
    let t = 0;
    const repintar = () => { if (t === 0) t = window.setTimeout(() => { t = 0; setListasPasado((n) => n + 1); }, 150); };
    const st = crearEstadoPasado(entrada, repintar);
    pasado.current = st;
    setListasPasado((n) => n + 1);
    return () => { st.cerrar(); window.clearTimeout(t); if (pasado.current === st) pasado.current = null; };
  }, [entrada]);
  const cortes = useMemo(() => (r ? cortesPasados(r, colsTabla) : []), [r, colsTabla]);
  useEffect(() => {
    const st = pasado.current;
    if (st && st.entrada === entrada) st.pedir(cortes);
  }, [cortes, entrada, listasPasado]);
  const previsionDe = (x: VistaCuenta, c: Columna): PrevisionCorte | null | undefined =>
    (r === null || !columnaPasada(r, x, c) ? null : pasado.current?.mapa.get(c.decenas[0]));
  // H7-REAL-11: navegación de la tabla: al abrir, la columna de hoy tras las 3 anteriores; ◀ / ▶ de 3 en 3 columnas.
  const marco = useRef<HTMLDivElement | null>(null);
  const [recurrente, setRecurrente] = useState<RecurrenteSugerido | null>(null);
  const columnasMarco = () => {
    const el = marco.current;
    if (!el) return null;
    const ths = [...el.querySelectorAll<HTMLElement>('thead th[data-cf-columna]')];
    const esquina = el.querySelector<HTMLElement>('thead .cf-esquina')?.getBoundingClientRect().width ?? 0;
    const izq = el.getBoundingClientRect().left + esquina;
    return { el, ths, izq };
  };
  const irA = useCallback((i: number) => {
    const m = columnasMarco();
    if (!m || m.ths.length === 0) return;
    const th = m.ths[Math.max(0, Math.min(i, m.ths.length - 1))];
    m.el.scrollLeft = Math.max(0, m.el.scrollLeft + th.getBoundingClientRect().left - m.izq);
  }, []);
  const primeraVisible = () => {
    const m = columnasMarco();
    if (!m) return 0;
    const i = m.ths.findIndex((th) => th.getBoundingClientRect().left >= m.izq - 2);
    return i < 0 ? m.ths.length - 1 : i;
  };
  const indiceHoy = Math.max(0, colsTabla.findIndex((c) => c.actual) - 3);
  const listo = d !== null && r !== null;
  useLayoutEffect(() => { if (listo) irA(indiceHoy); }, [listo, escala, vista, indiceHoy, irA]);
  // H7-NAV-1: ancla = la primera columna a la vista. Cada tanda de previsión pasada puede ensanchar columnas anteriores;
  // tras pintarla, la tabla vuelve al ancla (la vista no salta mientras se calcula).
  const ancla = useRef<string | null>(null);
  const colsRef = useRef(colsTabla);
  colsRef.current = colsTabla;
  useEffect(() => {
    const el = marco.current;
    if (!listo || !el) return undefined;
    const alDesplazar = () => {
      const m = columnasMarco();
      if (!m || m.ths.length === 0) return;
      const i0 = primeraVisible();
      ancla.current = m.ths[i0].dataset.cfColumna ?? null;
      // H7-NAV-1 (20/12): primero la previsión de las columnas a la vista y de las 3 de la izquierda (el paso siguiente).
      const der = m.el.getBoundingClientRect().right;
      let i1 = i0;
      while (i1 + 1 < m.ths.length && m.ths[i1 + 1].getBoundingClientRect().left < der) i1 += 1;
      const claves = [...m.ths.slice(i0, i1 + 1), ...m.ths.slice(Math.max(0, i0 - 3), i0).reverse()].map((th) => th.dataset.cfColumna);
      const porClave = new Map(colsRef.current.map((c) => [c.clave, c.decenas[0]]));
      pasado.current?.priorizar(claves.flatMap((k) => (k !== undefined && porClave.has(k) ? [porClave.get(k) as string] : [])));
    };
    alDesplazar();
    el.addEventListener('scroll', alDesplazar, { passive: true });
    return () => el.removeEventListener('scroll', alDesplazar);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [listo, escala, vista]);
  useLayoutEffect(() => {
    const m = columnasMarco();
    if (!m || ancla.current === null) return;
    const th = m.ths.find((x) => x.dataset.cfColumna === ancla.current);
    if (!th) return;
    const delta = th.getBoundingClientRect().left - m.izq;
    if (Math.abs(delta) > 1) m.el.scrollLeft = Math.max(0, m.el.scrollLeft + delta);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [listasPasado]);
  const cambiar = (k: string, valor: string | null) => {
    // H7-VENC-3: la dirección actual, no la del último pintado: dos cambios seguidos (escala y cuenta) antes de repintar
    // perdían el primero (la causa de los fallos intermitentes de Playwright).
    const n = new URLSearchParams(window.location.search);
    if (valor === null) n.delete(k); else n.set(k, valor);
    setParams(n, { replace: true });
  };
  const v = r?.vistas[vista] ?? null;
  // Sin importación vigente: ninguna cifra («Todavía no hay datos importados»); sí el aviso de una ERROR.
  const sinDatos = r !== null && r.importacion.vigente === null;
  // H7-REAL-11: los posibles conceptos terminados no van arriba: en «Avisos de saldo», en su bloque plegado.
  const grises = r?.avisos.filter((a) => a.tipo === 'gris' && a.codigo !== 'CONCEPTO_TERMINADO' && !(sinDatos && a.codigo === 'SIN_IMPORTACION_VIGENTE')) ?? [];
  const avisosGrises = grises.map((a, i) => (
    <p key={i} className="cf-aviso-gris" role="status" data-cf-aviso="gris" data-codigo={a.codigo}>{textoAviso(a, r?.importacion)}</p>
  ));

  return (
    <>
      <Cabecera titulo="Cashflow" subtitulo={d ? `Saldo real y previsto de PIO y RITA · referencia: ${fechaCorta(d.hoy)}` : 'Saldo real y previsto de PIO y RITA'}>
        <button type="button" className="boton-secundario" onClick={recargar} disabled={recargando}>Actualizar</button>
      </Cabecera>

      {carga.estado === 'cargando' && <p className="tenue">Leyendo el cashflow…</p>}
      {d && sinDatos && (
        <div className="cashflow" data-contrato-ok="cashflow">
          {avisosGrises}
          <section className="tarjeta cf-pendiente" data-cf-sin-datos>
            <span className="insignia n">Solo lectura</span>
            <h2>{TEXTO_SIN_DATOS}</h2>
            <p>Esta pantalla muestra el Excel de cashflow que importa el circuito (por la noche o a mano). Cuando haya una importación correcta, aparecerán aquí los saldos reales y la previsión.</p>
          </section>
        </div>
      )}
      {carga.estado === 'error' && (
        <section className="tarjeta bloque error" role="alert">
          <h2>No se ha podido leer el cashflow</h2>
          <p>La API local respondió <code className="codigo">{carga.mensaje}</code>. Pulsa Actualizar para volver a intentarlo.</p>
        </section>
      )}

      {d && r && v && !sinDatos && (
        <div className="cashflow" data-contrato-ok="cashflow" aria-busy={recargando}>
          {d.modo === 'FIXTURES' && (
            <p className="rrhh-banner" data-banner-cashflow="fixtures"><span className="rrhh-banner-marca">Ejemplo</span>Datos ficticios con la forma del Excel importado: PIO y RITA, 2026 y 2027.</p>
          )}
          {avisosGrises}
          <AvisosExclusion r={r} />

          <Resumen r={r} d={d} />

          <div className="cf-controles">
            <div className="cf-segmento" role="group" aria-label="Escala">
              {(['decenas', 'mes'] as const).map((e) => (
                <button key={e} type="button" aria-pressed={escala === e} data-cf-escala={e} onClick={() => cambiar('escala', e === 'decenas' ? null : e)}>
                  {e === 'decenas' ? 'Decenas' : 'Mes'}
                </button>
              ))}
            </div>
            <div className="cf-segmento" role="group" aria-label="Cuenta">
              {VISTAS_CUENTA.filter((x) => r.vistas[x]).map((x) => (
                <button key={x} type="button" aria-pressed={vista === x} data-cf-cuenta={x} onClick={() => cambiar('cuenta', x === 'CONSOLIDADO' ? null : x)}>
                  {NOMBRE_VISTA[x]}
                </button>
              ))}
            </div>
            <span className="cf-leyenda-fuentes tenue">
              <span className="cf-fuente-m f-vencimientos" /> vencimientos del sistema
              <span className="cf-fuente-m f-manual" /> <span className="cf-marca-apunte estatico" data-cf-leyenda-apunte>a</span> apunte manual
              <span className="cf-fuente-m f-media" /> <span className="cf-marca-media estatico">m</span> media
              {' '}<span className="cf-marca-anio estatico" data-cf-leyenda-anio>año</span> año anterior
              <span className="cf-fuente-m f-excel" /> Excel
              <span className="cf-leyenda-dif" title={AYUDA_DIFERENCIA} data-cf-leyenda-dif><span className="cf-dif estatico">!</span> {TEXTO_POSIBLE_DUPLICADO}</span>
              {' '}<span data-cf-leyenda-parcial><span className="cf-marca-parcial estatico">p</span> {TEXTO_PARCIAL}</span>
            </span>
            <label className="cf-casilla" title="Muestra también los conceptos sin ninguna cifra en las columnas visibles">
              <input type="checkbox" checked={mostrarVacios} onChange={(e) => cambiarVacios(e.target.checked)} data-cf-mostrar-vacios />
              Mostrar conceptos vacíos
            </label>
          </div>

          <section className="tarjeta cf-bloque" aria-labelledby="t-cf-grafico">
            <h2 id="t-cf-grafico">Saldo {escala === 'mes' ? 'a fin de mes' : 'al cierre de cada decena'}</h2>
            <Grafico r={r} cols={cols} vista={vista} movil={movil} />
            <IndicadorVariacion r={r} />
          </section>

          <ListaAvisos avisos={r.avisos} facturas={r.facturas} escritura={d.escritura_cashflow.habilitada} onRecurrente={setRecurrente} />

          <section className="tarjeta cf-bloque" aria-labelledby="t-cf-tabla" data-cf-pasado-tandas={listasPasado}
            data-cf-pasado-listo={colsTabla.every((c) => previsionDe(vista, c) !== undefined) ? 'si' : 'no'}>
            <div className="cf-tabla-cabeza">
              <h2 id="t-cf-tabla">{NOMBRE_VISTA[vista]}: real frente a previsto</h2>
              <div className="cf-navegar" role="group" aria-label="Desplazar la tabla">
                <button type="button" className="boton-secundario" data-cf-navegar="anterior" onClick={() => irA(primeraVisible() - 3)}>◀ Anterior</button>
                <button type="button" className="boton-secundario" data-cf-navegar="hoy" onClick={() => irA(indiceHoy)}>Hoy</button>
                <button type="button" className="boton-secundario" data-cf-navegar="siguiente" onClick={() => irA(primeraVisible() + 3)}>Siguiente ▶</button>
              </div>
            </div>
            <p className="tenue cf-ayuda">Pulsa una cifra para ver de dónde sale. Cada categoría se despliega por concepto; en PIO o RITA, la celda futura de un concepto permite anotar un apunte manual.
              {' '}Con «◀ Anterior», hasta 12 meses atrás (solo lectura): lo real y, debajo de la línea discontinua, la previsión reconstruida con su marca
              {' '}(<span className="cf-marca-apunte estatico">a</span> apunte, <span className="cf-marca-venc">v</span> vencimientos, <span className="cf-marca-media estatico">m</span> media, <span className="cf-marca-anio estatico">año</span> año anterior)
              {' '}y la diferencia real − previsto.</p>
            <Tabla v={v} cols={colsTabla} extra={extraPasado} onAbrir={setAbrir} onAbrirSaldo={setAbrirSaldo} r={r} marcoRef={marco} mostrarVacios={mostrarVacios}
              prevision={(c) => previsionDe(vista, c)} />
          </section>

          <SeccionApuntes d={d} aviso={aviso} onCambio={cambio} />
          <Fuera r={r} />
          <BloquesCifFila r={r} />
          {abrir && <Desglose abrir={abrir} d={d} onCerrar={cerrar} onCambio={cambio} />}
          {abrirSaldo && <DesgloseSaldo r={r} vista={vista} col={abrirSaldo} onCerrar={cerrarSaldo} />}
          {/* H7-REAL-11: «Sigue activo»: recurrente con los datos del concepto y su media mensual (editable). */}
          {recurrente && (() => {
            // H7-REAL-12: en una línea reclasificada, el recurrente se guarda con la categoría del Excel.
            const lr = r.vistas[recurrente.cuenta]?.lineas.find((l) => l.categoria === recurrente.categoria && l.concepto === recurrente.concepto);
            const categoria = lr?.reclasificada?.de ?? recurrente.categoria;
            return (
              <Dialogo titulo="Añadir apunte recurrente" subtitulo={`${recurrente.cuenta} · ${recurrente.categoria} · ${recurrente.concepto}`} onCerrar={() => setRecurrente(null)} datos="recurrente">
                <FormularioApunte d={d} preset={{ ...recurrente, categoria, concepto: conceptoEnPlantilla(plantillaCuenta(d, d.previsiones, recurrente.cuenta), categoria, recurrente.concepto) ?? recurrente.concepto }}
                  onHecho={(t) => { setRecurrente(null); cambio(t); }} onCancelar={() => setRecurrente(null)} />
              </Dialogo>
            );
          })()}
        </div>
      )}
    </>
  );
}
