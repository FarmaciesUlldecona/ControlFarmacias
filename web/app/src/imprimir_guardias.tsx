// TA4 Trabajadores: vista de impresión de las guardias de un año, en una sola hoja A4 vertical. El PDF lo genera el
// navegador (Imprimir → Guardar como PDF): sin dependencias nuevas. Respeta el filtro de farmacia del calendario
// (?farmacia=PIO|RITA; sin él, las dos).
// TA-GUARDIAS-2: diseño del calendario oficial de guardias (solo presentación: ningún dato, regla ni consulta cambia):
//  - siempre los colores oficiales (PIO naranja, RITA amarillo, OTRA verde; COLOR_GUARDIA_OFICIAL), texto del día en
//    oscuro salvo que no llegue a contraste 4,5 (textoDiaGuardia); no lee lo guardado en «Cambiar colores»;
//  - cabecera: título y, debajo, las farmacias en pastillas de su color (sin teléfonos: no hay ninguno en Configuración);
//  - cada mes en una tarjeta: nombre en mayúsculas sobre gris azulado, fila L–D en blanco y rejilla de 7 columnas con
//    líneas finas oscuras; cada casilla rellena con el color de la guardia de su semana; vacías en blanco;
//  - festivo: casilla del color de su guardia festiva, borde oscuro grueso redondeado y número en negrita (planificada:
//    trama; sin guardia: en blanco con borde grueso discontinuo);
//  - debajo de cada semana, franja fina con el color de la semana más claro y quién trabaja («PIO · G: PA · A: DA»);
//  - festivos del año en tres columnas con muestra del color; leyenda final de iniciales y confirmada / planificada.
// Legible en blanco y negro: la farmacia va también como texto.
// Solo lectura: lee /api/rrhh/guardias (las mismas tablas de la migración 34 que el calendario).
import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { esFecha, lunesDe, primeroDeMes, sumarDias, ultimoDeMes } from '../server/rrhh/eventos.ts';
import {
  COLOR_GUARDIA_OFICIAL, TEXTO_FARMACIA_GUARDIA, TEXTO_POR_ASIGNAR, textoDiaGuardia,
  type FarmaciaGuardia, type FestivoVista, type GuardiasRespuestaDTO, type PersonaGuardia, type SemanaGuardiaVista,
} from '../server/rrhh/guardias.ts';
import { useApi } from './api.ts';
import { estiloGuardia, estiloGuardiaFestiva, varsColoresGuardia, type ColoresGuardia } from './guardias.tsx';

const FARMACIAS: readonly FarmaciaGuardia[] = ['PIO', 'RITA', 'OTRA'];
const INICIALES_DIA = ['L', 'M', 'X', 'J', 'V', 'S', 'D'];
const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
/**
 * TA-GUARDIAS-2: colores de la hoja, siempre los oficiales (semanal y festiva iguales: el festivo se distingue por el
 * borde grueso). «Cambiar colores» solo afecta a las vistas Semana, Mes y Año.
 */
export const COLORES_HOJA: ColoresGuardia = { semanal: { ...COLOR_GUARDIA_OFICIAL }, festiva: { ...COLOR_GUARDIA_OFICIAL } };
const dm = (f: string) => `${Number(f.slice(8))}/${Number(f.slice(5, 7))}`;
function hoyLocal(): string {
  const d = new Date();
  return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;
}

/** Farmacia del filtro (PIO o RITA); cualquier otra cosa: las dos. */
export function filtroImpresion(v: string | null): 'PIO' | 'RITA' | null {
  return v === 'PIO' || v === 'RITA' ? v : null;
}
/** «Guardias 2027 · PIO y RITA» (según filtro). */
export function tituloImpresion(anio: string, filtro: 'PIO' | 'RITA' | null): string {
  return `Guardias ${anio} · ${filtro ?? 'PIO y RITA'}`;
}
/**
 * Línea de la lista de festivos: «6/1 Reis → Farmacia RITA (Raquel Ferrer)», «→ Otra farmacia» o «→ sin asignar».
 * TA4-4: «→ Farmacia PIO (por asignar)» y « · planificada».
 */
export function lineaFestivo(f: FestivoVista): string {
  const g = f.guardia;
  const destino = g === null ? 'sin asignar' : g.farmacia === 'OTRA' ? 'Otra farmacia' : `Farmacia ${g.farmacia} (${g.persona ? g.persona.nombre : TEXTO_POR_ASIGNAR})`;
  return `${dm(f.fecha)} ${f.nombre} → ${destino}${g?.estado === 'PLANIFICADO' ? ' · planificada' : ''}`;
}
/** Texto de la barra semanal: «PIO · G: CR · A: MS»; «OTRA»; sin asignar «—». TA4-4: «PIO · G: por asignar». */
export function textoBarraImpresion(s: SemanaGuardiaVista): string {
  if (s.farmacia === null) return '—';
  if (s.farmacia === 'OTRA') return 'OTRA';
  return `${s.farmacia} · G: ${s.guardia?.iniciales ?? TEXTO_POR_ASIGNAR}${s.apoyo ? ` · A: ${s.apoyo.iniciales}` : ''}`;
}

export function PaginaImprimirGuardias() {
  const [params] = useSearchParams();
  const pa = params.get('anio') ?? '';
  const anio = /^\d{4}$/.test(pa) && esFecha(`${pa}-01-01`) ? pa : String(new Date().getFullYear());
  const filtro = filtroImpresion(params.get('farmacia'));
  const carga = useApi<GuardiasRespuestaDTO>(`/api/rrhh/guardias?desde=${anio}-01-01&hasta=${anio}-12-31`);
  // TA-GUARDIAS-2 (corrección Pío 22/12): siempre la paleta oficial; no lee lo guardado en «Cambiar colores».
  const colores = COLORES_HOJA;
  const titulo = tituloImpresion(anio, filtro);
  useEffect(() => { document.title = titulo; }, [titulo]);
  return (
    <div className="imp" style={varsColoresGuardia(colores, textoDiaGuardia)} data-impresion-guardias={anio} data-impresion-filtro={filtro ?? 'AMBAS'}>
      <div className="imp-barra no-imprimir">
        <button type="button" className="boton-primario" onClick={() => window.print()} data-imprimir>Imprimir / Guardar como PDF</button>
        <span className="tenue">Una hoja A4 vertical. En el diálogo de impresión, «Guardar como PDF» genera el PDF.</span>
      </div>
      {carga.estado === 'cargando' && <p className="tenue no-imprimir">Cargando guardias…</p>}
      {carga.estado === 'error' && <p className="rrhh-error no-imprimir" role="alert">No se han podido leer las guardias ({carga.mensaje}).</p>}
      {carga.estado === 'ok' && <Hoja anio={anio} filtro={filtro} datos={carga.datos} titulo={titulo} colores={colores} />}
    </div>
  );
}

function Hoja({ anio, filtro, datos, titulo, colores }: {
  anio: string; filtro: 'PIO' | 'RITA' | null; datos: GuardiasRespuestaDTO; titulo: string; colores: ColoresGuardia;
}) {
  const semanas = new Map(datos.semanas.map((s) => [s.lunes, s]));
  const festivos = datos.festivos.filter((f) => f.fecha.startsWith(anio)).sort((a, b) => a.fecha.localeCompare(b.fecha));
  const porFecha = new Map(festivos.map((f) => [f.fecha, f]));
  /** Con filtro, la farmacia no filtrada va en gris neutro (con su nombre como texto). */
  const visible = (f: FarmaciaGuardia | null) => f !== null && f !== 'OTRA' && (filtro === null || f === filtro);
  const farmaciasHoja = FARMACIAS.filter((f) => f === 'OTRA' || filtro === null || f === filtro);
  // Iniciales → nombre completo de las personas que salen en la hoja.
  const personas = new Map<string, PersonaGuardia>();
  for (const s of datos.semanas) {
    if (!visible(s.farmacia)) continue;
    for (const p of [s.guardia, s.apoyo]) if (p) personas.set(p.id, p);
  }
  for (const f of festivos) if (f.guardia?.persona && visible(f.guardia.farmacia)) personas.set(f.guardia.persona.id, f.guardia.persona);
  const leyendaPersonas = [...personas.values()].sort((a, b) => a.farmacia.localeCompare(b.farmacia) || a.iniciales.localeCompare(b.iniciales));
  const muestra = (t: 'semanal' | 'festiva', f: FarmaciaGuardia) => ({ background: colores[t][f], color: textoDiaGuardia(colores[t][f]) });
  return (
    <section className="imp-hoja" aria-label={titulo} data-hoja-a4>
      <header className="imp-cabecera">
        <div className="imp-cabecera-fila">
          <h1 data-imp-titulo>{titulo}</h1>
          <span className="imp-fecha" data-imp-fecha>Impreso el {hoyLocal()}</span>
        </div>
        <div className="imp-pastillas" data-imp-leyenda="semanal" aria-label="Farmacias de guardia">
          {farmaciasHoja.map((f) => (
            <span key={f} className="imp-pastilla" style={muestra('semanal', f)} data-imp-muestra={`semanal|${f}`}>{f}</span>
          ))}
          <span className="imp-pastillas-nota">OTRA: {TEXTO_FARMACIA_GUARDIA.OTRA}</span>
        </div>
      </header>
      <div className="imp-meses" data-imp-rejilla>
        {MESES.map((nombreMes, m) => {
          const primero = `${anio}-${String(m + 1).padStart(2, '0')}-01`;
          const ultimo = ultimoDeMes(primero);
          const lunes: string[] = [];
          for (let l = lunesDe(primeroDeMes(primero)); l <= ultimo; l = sumarDias(l, 7)) lunes.push(l);
          return (
            <section key={m} className="imp-mes" data-imp-mes={primero.slice(0, 7)}>
              <h2>{nombreMes.toUpperCase()}</h2>
              <div className="imp-dsem">{INICIALES_DIA.map((d) => <span key={d}>{d}</span>)}</div>
              {lunes.map((l) => {
                const s = semanas.get(l);
                const deOtra = s?.farmacia === 'OTRA';
                const color = s && s.farmacia !== null && (deOtra || visible(s.farmacia));
                // Cada casilla del mes con el fondo de la guardia de su semana; sin guardia, en blanco; con filtro, la
                // otra farmacia en gris neutro.
                const claseSemana = !s || s.farmacia === null ? ' sin-semana' : `${color ? ' con-semana' : ' neutra'}${s.estado === 'PLANIFICADO' ? ' sem-planificado' : ''}`;
                return (
                  <div key={l} className="imp-semana">
                    <div className="imp-dias">
                      {[0, 1, 2, 3, 4, 5, 6].map((n) => {
                        const f = sumarDias(l, n);
                        if (f.slice(0, 7) !== primero.slice(0, 7)) return <span key={n} className="imp-dia fuera" />;
                        const fe = porFecha.get(f);
                        const conColor = fe?.guardia && (fe.guardia.farmacia === 'OTRA' || visible(fe.guardia.farmacia));
                        // Festivo con guardia → casilla entera del color de la guardia festiva; sin guardia → en blanco
                        // con borde grueso discontinuo; con filtro y de la otra farmacia → como la semana, con borde grueso.
                        const clases = fe
                          ? ` festivo${conColor ? ' festiva-color' : fe.guardia ? `${claseSemana} festivo-filtrado` : ' festivo-sin-guardia'}`
                          : claseSemana;
                        return (
                          <span key={n} className={`imp-dia${clases}${n >= 5 ? ' finde' : ''}${fe?.guardia?.estado === 'PLANIFICADO' ? ' planificado' : ''}`} title={fe ? lineaFestivo(fe) : undefined}
                            style={conColor && fe?.guardia ? estiloGuardiaFestiva(fe.guardia.farmacia) : color && s?.farmacia && !(fe && !fe.guardia) ? estiloGuardia(s.farmacia) : undefined}
                            data-imp-dia={f} data-imp-dia-farmacia={s?.farmacia ?? ''}
                            {...(fe ? { 'data-imp-festivo': f, 'data-imp-festiva-farmacia': fe.guardia?.farmacia ?? '' } : {})}>
                            {Number(f.slice(8))}
                          </span>
                        );
                      })}
                    </div>
                    {s && s.farmacia !== null && (
                      <div className={`imp-barra-semana${color ? '' : ' neutra'}${deOtra ? ' otra' : ''}${s.estado === 'PLANIFICADO' ? ' planificado' : ''}`}
                        style={color ? estiloGuardia(s.farmacia) : undefined}
                        data-imp-semana={l} data-imp-farmacia={s.farmacia} data-imp-estado={s.estado ?? ''}>{textoBarraImpresion(s)}</div>
                    )}
                  </div>
                );
              })}
            </section>
          );
        })}
      </div>
      <section className="imp-festivos" aria-label={`Festivos de ${anio}`}>
        <h2>Festivos {anio}</h2>
        {festivos.length === 0 ? <p className="tenue">Sin festivos dados de alta.</p> : (
          <ol data-imp-festivos>
            {/* Muestra del color de la guardia festiva de su farmacia (planificada: con trama). Sin guardia: muestra
                vacía discontinua. Con filtro, como los días: la otra farmacia sin color (su nombre sigue como texto). */}
            {festivos.map((f) => {
              const g = f.guardia;
              const resaltar = g !== null && (g.farmacia === 'OTRA' || visible(g.farmacia));
              return (
                <li key={f.fecha} data-imp-festivo-linea={f.fecha}>
                  <span className={`imp-festivo-muestra${resaltar ? ' con-color' : g ? ' neutra' : ' sin-guardia'}${g?.estado === 'PLANIFICADO' ? ' planificado' : ''}`}
                    style={resaltar && g ? estiloGuardiaFestiva(g.farmacia) : undefined}
                    data-imp-resalte={resaltar && g ? g.farmacia : ''} data-imp-estado={g?.estado ?? ''} aria-hidden="true" />
                  <span className="imp-festivo-texto">{lineaFestivo(f)}</span>
                </li>
              );
            })}
          </ol>
        )}
      </section>
      <footer className="imp-leyenda" aria-label="Leyenda">
        <div className="imp-leyenda-colores">
          {/* TA4-4: planificada con trama y borde discontinuo (legible en blanco y negro). */}
          <span className="imp-leyenda-fila" data-imp-leyenda="estado">
            <span className="imp-muestra" style={estiloGuardia('PIO')}>Confirmada</span>
            <span className="imp-muestra planificado" style={estiloGuardia('PIO')}>Planificada</span>
            <span className="tenue">· por asignar: farmacia sin persona</span>
          </span>
          <span className="imp-leyenda-fila" data-imp-leyenda="festivo">
            <span className="imp-dia festivo festiva-color imp-leyenda-festivo" style={estiloGuardiaFestiva('PIO')}>1</span>
            <span className="tenue">festivo: color de la farmacia de guardia festiva</span>
            <span className="imp-dia festivo festivo-sin-guardia imp-leyenda-festivo">1</span>
            <span className="tenue">sin asignar</span>
          </span>
          <span className="imp-leyenda-fila tenue">G: guardia · A: apoyo del sábado</span>
        </div>
        {leyendaPersonas.length > 0 && (
          <p className="imp-leyenda-personas" data-imp-personas>
            {leyendaPersonas.map((p) => <span key={p.id}><strong>{p.iniciales}</strong> {p.nombre} ({p.farmacia})</span>)}
          </p>
        )}
      </footer>
    </section>
  );
}
