"""READ_ONLY (2026-12-19; puerta del 2AT, ``pruebas/auditoria_2at/auditoria_readonly.py``: REPEATABLE READ de solo
lectura, solo SELECT/WITH, rollback; sin DML ni RPC; sin Farmatic): revision de una noche de la automatizacion. Base del ``revisar_noche`` del /noche aprobado por
Pio: la primera linea del informe es «NOCHE OK» o «ATENCIÓN: <causas>». Sin datos personales: proveedores (empresas),
numeros de factura, estados, recuentos e importes; de los documentos solo la carpeta (mes y decena), nunca el nombre
del fichero; nada de la configuracion en el informe.

La noche ``AAAA-MM-DD`` es la fila de ``cf_noches_automaticas`` de esa fecha (la que empieza esa noche) y la ventana
de cambios va de las 20:00 de ese dia a las 12:00 del siguiente (Europe/Madrid).

Causas de ATENCIÓN (cualquiera):
- sin fila de la noche, resultado distinto de NOCHE_OK, noches EN_CURSO, defectos de la noche;
- apartadas nuevas (``para_revisar`` con facturas que no estaban en la noche anterior);
- facturas en ERROR; facturas nuevas o cambiadas en la ventana con ``proveedor_cif`` vacio o sin normalizar (regla de
  la 54, con la expresion SQL de ``sql_54``: vale antes y despues de la 54);
- flags distintos de t|t|f|{PIO}; operacion no limpia (claims, locks, NORMALIZANDO, workers, tolerancia);
- importacion de Cashflow en la ventana en ERROR sin una OK posterior;
- tareas con ultimo resultado distinto de 0, en ejecucion o no encontradas;
- (1.1.0) la tarea del banco F1 en sombra: no encontrada, en ejecucion o sin ejecutar el dia siguiente;
- (1.2.0, DECISION DE PIO 2026-12-21; F1 1.2.0) la tarea del banco con un codigo distinto de 0 (0 = informe escrito; 1
  excepcion, 2 uso o salida, 3 DPAPI ilegible, 4 Python no arranca, 5 conexion no configurada) y, con 0, el informe
  ``banco_<dia siguiente>.md`` de ``C:\\ControlFarmacias\\informes_banco`` que falta o cuya primera linea no es ni
  «BANCO OK» ni «ATENCIÓN: …». La ATENCIÓN del banco se muestra en el informe de la noche, pero no es causa.

Informativo, nunca causa (1.3.0, DISENO_55_F2 §5.4; Pio 22/12): una linea con los avisos ABONO_REASIGNADO de
``cf_abonos_avisos`` creados en la ventana (numero del abono y mensaje).

Uso: revisar_noche.py <AAAA-MM-DD> <carpeta_salida>   (escribe noche_<fecha>.json y noche_<fecha>.md fuera del repo)
"""
from __future__ import annotations

import json
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_54"))
import auditoria_readonly as ar  # noqa: E402
import sql_54 as S  # noqa: E402

VERSION = "1.3.0"
FLAGS_NOCHE = [True, True, False, "{PIO}"]
TAREAS_NOCHE = ar.TAREAS_ESPERADAS + (ar.TAREA_CASHFLOW,)
# 1.1.0 (DECISION DE PIO 2026-12-20): la tarea del banco F1 en sombra (07:00) sale en la revision de cada manana. Sin
# ejecucion el dia siguiente a la noche: BANCO_SIN_EJECUTAR.
# 1.2.0 (DECISION DE PIO 2026-12-21): codigos de ejecutar_banco_f1.ps1 con F1 1.2.0: solo 0 (informe escrito) es bueno;
# cualquier otro es TAREA_CON_ERROR. Con 0 se lee SOLO la primera linea del informe del dia siguiente (sin datos
# personales: «BANCO OK» o «ATENCIÓN: <causas>»); sin informe, BANCO_SIN_INFORME; otra linea,
# BANCO_INFORME_NO_RECONOCIDO. La ATENCIÓN del banco se informa, no es causa de la noche.
TAREA_BANCO = "ControlFarmacias - Banco F1 en sombra"
INFORMES_BANCO = Path(r"C:\ControlFarmacias\informes_banco")
CODIGOS_BANCO = {0: "informe escrito", 1: "excepción", 2: "uso o salida en un repositorio", 3: "DPAPI ilegible",
                 4: "Python no arranca", 5: "conexión no configurada"}
BANCO_OK = "BANCO OK"
BANCO_ATENCION = "ATENCIÓN: "


def ventana(fecha: date) -> tuple[str, str]:
    """Literales SQL del inicio y del fin de la ventana de la noche (hora local de Madrid)."""
    return (f"timestamptz '{fecha.isoformat()} 20:00:00 Europe/Madrid'",
            f"timestamptz '{(fecha + timedelta(days=1)).isoformat()} 12:00:00 Europe/Madrid'")


def leer(fecha: date):
    desde, hasta = ventana(fecha)
    en_ventana = lambda col: f"({col} >= {desde} and {col} < {hasta})"  # noqa: E731
    cif_normal = S.normalizar_sql("f.proveedor_cif")

    def _leer(l) -> dict:
        out = {"operacion": ar._operacion(l)}
        out["operacion"].pop("cf_configuracion", None)
        # Columnas explicitas (no la fila entera) y, de para_revisar, solo factura, numero, tipo y diferencia.
        out["noche"] = l.json(
            "select coalesce((select jsonb_build_object('fecha', n.fecha, 'modo', n.modo, 'inicio', n.inicio, "
            "'fin', n.fin, 'resultado', n.resultado, 'motivo', left(n.motivo, 300), 'commit_codigo', n.commit_codigo, "
            "'documentos_reclamados', n.documentos_reclamados, 'alliance_persistidos', n.alliance_persistidos, "
            "'facturas_creadas', n.facturas_creadas, 'no_soportados', n.no_soportados, 'defectos', n.defectos, "
            "'conciliadas', n.conciliadas, 'cola_restante', n.cola_restante, 'para_revisar', "
            "(select coalesce(jsonb_agg(jsonb_build_object('factura_id', p->'factura_id', "
            "'numero_factura', p->'numero_factura', 'tipo', p->'tipo', 'diferencia', p->'diferencia')), '[]'::jsonb) "
            "from jsonb_array_elements(n.para_revisar) p))::text "
            f"from public.cf_noches_automaticas n where n.fecha = date '{fecha.isoformat()}'), 'null')")
        # De la noche anterior solo los ids de las facturas apartadas (para ver cuales son nuevas).
        out["noche_anterior_apartadas"] = l.json(
            "select coalesce((select jsonb_agg(p->>'factura_id') from public.cf_noches_automaticas n "
            "cross join lateral jsonb_array_elements(n.para_revisar) p "
            f"where n.fecha = date '{(fecha - timedelta(days=1)).isoformat()}'), '[]'::jsonb)::text")
        out["noches_ultimas"] = [list(r) for r in l.filas(
            "select fecha::text, resultado from public.cf_noches_automaticas order by fecha desc limit 4")]
        out["noches_en_curso"] = l.valor(
            "select count(*) from public.cf_noches_automaticas where resultado = 'EN_CURSO'")
        out["conciliaciones"] = [list(r) for r in l.filas(
            "select c.disparador, f.numero_factura, f.proveedor_literal, c.resultado, c.diferencia::text "
            "from public.conciliaciones c join public.facturas f on f.id = c.factura_id "
            f"where {en_ventana('c.created_at')} order by c.created_at")]
        out["documentos"] = [list(r) for r in l.filas(
            # Carpeta sin el primer segmento (farmacia) y SIEMPRE sin el ultimo (el fichero), tenga la ruta los niveles
            # que tenga: el nombre del fichero no sale nunca.
            "select regexp_replace(regexp_replace(coalesce(d.archivo_ruta, ''), '/[^/]*$', ''), '^[^/]*/?', ''), "
            "d.estado_lectura, coalesce(d.ultima_clase_fallo, '-'), coalesce(d.ultimo_error_codigo, '-') "
            f"from public.documentos_facturas d where {en_ventana('d.fecha_importacion')} "
            f"or {en_ventana('d.fecha_actualizacion')} order by d.fecha_importacion")]
        out["facturas"] = [list(r) for r in l.filas(
            "select f.numero_factura, f.proveedor_literal, f.tipo_documento, f.estado_normalizacion, "
            "f.estado_conciliacion_cf, f.importe_total::text, "
            f"{en_ventana('f.fecha_creacion')}, "
            "regexp_replace(upper(coalesce(f.proveedor_cif, '')), '[^A-Z0-9]', '', 'g') = '', "
            f"f.proveedor_cif is distinct from {cif_normal} "
            f"from public.facturas f where {en_ventana('f.fecha_creacion')} or {en_ventana('f.updated_at')} "
            "order by f.updated_at")]
        out["facturas_error"] = l.valor(
            "select count(*) from public.facturas where estado_conciliacion_cf = 'ERROR' or estado_normalizacion = 'ERROR'")
        out["conciliacion_por_estado"] = [list(r) for r in l.filas(
            "select estado_conciliacion_cf, count(*) from public.facturas where farmacia = 'PIO' group by 1 order by 1")]
        out["documentos_por_estado"] = [list(r) for r in l.filas(
            "select estado_lectura, coalesce(ultima_clase_fallo, '-'), count(*) from public.documentos_facturas "
            "group by 1, 2 order by 1, 2")]
        out["cashflow"] = [list(r) for r in l.filas(
            "select origen, estado, filas, vigente, left(coalesce(detalle_error, ''), 120), importado_at::text "
            f"from public.cf_cashflow_importaciones where {en_ventana('importado_at')} order by importado_at")]
        out["cashflow_vigente"] = list(l.fila(
            "select count(*), max(importado_at)::text from public.cf_cashflow_importaciones where vigente"))
        out["albaranes"] = list(l.fila(
            "select count(*), max(fecha)::text, max(fecha_actualizacion)::text from public.albaranes "
            "where farmacia = 'PIO'"))
        out["cambios_albaranes"] = [list(r) for r in l.filas(
            "select accion, count(*) from public.albaranes_cambios where farmacia = 'PIO' "
            f"and {en_ventana('detectado_at')} group by 1 order by 1")]
        out["migracion_54"] = l.valor("select to_regprocedure('public.cf_normalizar_cif(text)') is not null")
        # 1.3.0 (DISENO_55_F2 §5.4; Pio 22/12): avisos ABONO_REASIGNADO nuevos en la ventana, informativos. La vista de
        # la 56/57 (con la 55, sin el paso de CALCULADA a FIJADA que no cambia nada); numero del abono y mensaje.
        out["avisos_abonos"] = ([list(r) for r in l.filas(
            "select f.numero_factura, left(coalesce(a.mensaje, ''), 200), a.created_at::text "
            "from public.cf_abonos_avisos a left join public.facturas f on f.id = a.abono_factura_id "
            f"where {en_ventana('a.created_at')} order by a.historial_id")]
            if l.valor("select to_regclass('public.cf_abonos_avisos') is not null") else None)
        return out

    return _leer


def causas(d: dict, tareas: dict) -> list[str]:
    c: list[str] = []
    n = d["noche"]
    if n is None:
        c.append("SIN_FILA_DE_LA_NOCHE")
    else:
        if n.get("resultado") != "NOCHE_OK":
            c.append(f"NOCHE_{n.get('resultado')}")
        if n.get("defectos"):
            c.append(f"DEFECTOS:{n['defectos']}")
        antes = set(d["noche_anterior_apartadas"])
        nuevas = [x.get("numero_factura") for x in n.get("para_revisar") or [] if x.get("factura_id") not in antes]
        if nuevas:
            c.append(f"APARTADAS_NUEVAS:{len(nuevas)}")
    if d["noches_en_curso"]:
        c.append(f"NOCHES_EN_CURSO:{d['noches_en_curso']}")
    if d["facturas_error"]:
        c.append(f"FACTURAS_EN_ERROR:{d['facturas_error']}")
    sin_cif = sum(1 for f in d["facturas"] if f[7])
    sin_normalizar = sum(1 for f in d["facturas"] if f[8] and not f[7])
    if sin_cif:
        c.append(f"FACTURAS_SIN_CIF:{sin_cif}")
    if sin_normalizar:
        c.append(f"CIF_SIN_NORMALIZAR:{sin_normalizar}")
    op = d["operacion"]
    if op["flags"] != FLAGS_NOCHE:
        c.append(f"FLAGS:{op['flags']}")
    c += [f.split(":")[0] for f in ar._puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    estados = [r[1] for r in d["cashflow"]]
    if "ERROR" in estados and "OK" not in estados[estados.index("ERROR"):]:
        c.append("CASHFLOW_ERROR")
    if "error" in tareas:
        c.append("TAREAS_NO_DETERMINABLES")
    else:
        por_nombre = {unicodedata.normalize("NFC", t["nombre"]): t for t in tareas["tareas"]}
        for nombre in TAREAS_NOCHE:
            t = por_nombre.get(unicodedata.normalize("NFC", nombre))
            if t is None:
                c.append(f"TAREA_NO_ENCONTRADA:{nombre}")
            elif t["estado"] == "Running":
                c.append(f"TAREA_EN_EJECUCION:{nombre}")
            elif t.get("resultado") not in (0, None):
                c.append(f"TAREA_CON_ERROR:{nombre}:{t['resultado']}")
        c += causas_banco(por_nombre.get(unicodedata.normalize("NFC", TAREA_BANCO)), d.get("fecha_noche"),
                          d.get("informe_banco"))
    return c


def leer_informe_banco(fecha_noche: date, carpeta: Path = INFORMES_BANCO) -> dict:
    """SOLO la primera linea de ``banco_<dia siguiente>.md`` (el informe de las 07:00 tras la noche)."""
    nombre = f"banco_{(fecha_noche + timedelta(days=1)).isoformat()}.md"
    ruta = Path(carpeta) / nombre
    if not ruta.is_file():
        return {"informe": nombre, "existe": False, "primera_linea": None}
    with ruta.open(encoding="utf-8") as f:
        primera = f.readline().rstrip("\r\n")
    return {"informe": nombre, "existe": True, "primera_linea": primera[:300]}


def estado_informe_banco(informe: dict | None) -> str | None:
    """None si la primera linea es «BANCO OK» o «ATENCIÓN: …»; si no, la causa."""
    if not informe or not informe.get("existe"):
        return "BANCO_SIN_INFORME"
    linea = informe.get("primera_linea") or ""
    if linea == BANCO_OK or (linea.startswith(BANCO_ATENCION) and len(linea) > len(BANCO_ATENCION)):
        return None
    return "BANCO_INFORME_NO_RECONOCIDO"


def causas_banco(t: dict | None, fecha_noche: str | None, informe: dict | None = None) -> list[str]:
    """La tarea del banco: no encontrada, en ejecucion, sin ejecutar el dia siguiente a la noche (UTC: las 07:00 de
    Madrid son las 05:00 o 06:00 UTC del mismo dia), con un codigo distinto de 0 o, con 0, sin un informe del dia
    siguiente cuya primera linea sea «BANCO OK» o «ATENCIÓN: …» (1.2.0)."""
    if t is None:
        return [f"TAREA_NO_ENCONTRADA:{TAREA_BANCO}"]
    if t["estado"] == "Running":
        return [f"TAREA_EN_EJECUCION:{TAREA_BANCO}"]
    if fecha_noche and (t.get("ultima") or "")[:10] < (date.fromisoformat(fecha_noche) + timedelta(days=1)).isoformat():
        return ["BANCO_SIN_EJECUTAR"]
    if t.get("resultado") != 0:
        return [f"TAREA_CON_ERROR:{TAREA_BANCO}:{t.get('resultado')}"]
    causa = estado_informe_banco(informe)
    return [causa] if causa else []


def linea_banco(d: dict) -> str:
    por_nombre = {unicodedata.normalize("NFC", t["nombre"]): t for t in d["tareas"].get("tareas", [])}
    t = por_nombre.get(unicodedata.normalize("NFC", TAREA_BANCO))
    if t is None:
        return "- Banco F1 en sombra: tarea no encontrada."
    resultado = t.get("resultado")
    texto = f"código {resultado}" + (f" ({CODIGOS_BANCO[resultado]})" if resultado in CODIGOS_BANCO else "")
    inf = d.get("informe_banco") or {}
    if inf.get("existe"):
        texto += f"; informe {inf['informe']}: «{inf.get('primera_linea')}»"
    elif inf:
        texto += f"; sin informe {inf.get('informe')}"
    return f"- Banco F1 en sombra: {texto}; última ejecución {t.get('ultima') or '-'} (UTC)."


def informe(fecha: date, d: dict, c: list[str]) -> str:
    n = d["noche"] or {}
    lineas = ["NOCHE OK" if not c else "ATENCIÓN: " + "; ".join(c), "",
              f"# Noche {fecha.isoformat()} (revisar_noche {VERSION}, capturado {d.get('capturado_utc')})", "",
              f"- Resultado: {n.get('resultado', 'SIN FILA')}, modo {n.get('modo', '-')}, commit "
              f"{(n.get('commit_codigo') or '-')[:7]}.",
              f"- Documentos reclamados {n.get('documentos_reclamados', 0)}, facturas creadas "
              f"{n.get('facturas_creadas', 0)}, conciliadas {n.get('conciliadas', 0)}, no soportados "
              f"{n.get('no_soportados', 0)}, defectos {n.get('defectos', 0)}.",
              f"- Para revisar (apartadas): {len(n.get('para_revisar') or [])}: "
              + ", ".join(f"{x.get('numero_factura')} {x.get('tipo')} {x.get('diferencia')}"
                          for x in n.get("para_revisar") or []),
              f"- Últimas noches: {d['noches_ultimas']}.",
              f"- Flags: {d['operacion']['flags']}. Migración 54: {'sí' if d['migracion_54'] else 'no'}.",
              "", "## Facturas nuevas o cambiadas en la ventana", ""]
    lineas += [f"- {f[0]} · {f[1]} · {f[2]} · {f[3]}/{f[4]} · {f[5]} · {'nueva' if f[6] else 'cambiada'}"
               + (" · SIN CIF" if f[7] else " · CIF SIN NORMALIZAR" if f[8] else "") for f in d["facturas"]] or ["- Ninguna."]
    lineas += ["", "## Conciliaciones en la ventana", ""]
    lineas += [f"- {r[1]} · {r[2]} · {r[0]} · {r[3]} · {r[4]}" for r in d["conciliaciones"]] or ["- Ninguna."]
    lineas += ["", "## Documentos importados o cambiados en la ventana (carpeta, estado, fallo)", ""]
    lineas += [f"- {r[0]} · {r[1]} · {r[2]} · {r[3]}" for r in d["documentos"]] or ["- Ninguno."]
    lineas += ["", "## Estado general", "",
               f"- Facturas de PIO por estado de conciliación: {d['conciliacion_por_estado']}.",
               f"- Documentos por estado: {d['documentos_por_estado']}.",
               f"- Facturas en ERROR: {d['facturas_error']}.",
               f"- Cashflow en la ventana: {[r[:4] + [r[5]] for r in d['cashflow']] or 'sin importación nueva'}; "
               f"vigente desde {d['cashflow_vigente'][1]}.",
               f"- Albaranes de PIO: {d['albaranes'][0]} (último {d['albaranes'][1]}); cambios en la ventana: "
               f"{d['cambios_albaranes'] or 'ninguno'}.",
               f"- Tareas: {[(t['nombre'], t['estado'], t.get('resultado')) for t in d['tareas'].get('tareas', [])]}.",
               linea_banco(d), linea_avisos_abonos(d)]
    return "\n".join(lineas) + "\n"


def linea_avisos_abonos(d: dict) -> str:
    """1.3.0: informativa, nunca causa (Pio 22/12)."""
    avisos = d.get("avisos_abonos")
    if avisos is None:
        return "- Avisos de abonos reasignados: la vista no existe."
    if not avisos:
        return "- Avisos de abonos reasignados en la ventana: ninguno."
    return (f"- Avisos de abonos reasignados en la ventana: {len(avisos)}: "
            + "; ".join(f"{a[0] or '-'}: {a[1]}" for a in avisos) + ".")


def revisar(fecha: date, carpeta: Path, informes_banco: Path = INFORMES_BANCO) -> int:
    carpeta = ar._salida_fuera_del_repo(str(carpeta))
    carpeta.mkdir(parents=True, exist_ok=True)
    _, d = ar._ejecutar_lectura(leer(fecha))
    d["tareas"] = ar._tareas()
    d["fecha_noche"] = fecha.isoformat()
    d["informe_banco"] = leer_informe_banco(fecha, informes_banco)
    c = causas(d, d["tareas"])
    d.update({"version": VERSION, "fecha_noche": fecha.isoformat(), "causas": c,
              "veredicto": "NOCHE OK" if not c else "ATENCIÓN"})
    sha_json = ar._escribir(carpeta / f"noche_{fecha.isoformat()}.json", d)
    md = carpeta / f"noche_{fecha.isoformat()}.md"
    md.write_text(informe(fecha, d, c), encoding="utf-8")
    print(md.read_text(encoding="utf-8").splitlines()[0])
    print("json sha256", sha_json)
    return 0 if not c else 3


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("uso: revisar_noche.py <AAAA-MM-DD> <carpeta_salida>")
    sys.exit(revisar(date.fromisoformat(sys.argv[1]), Path(sys.argv[2])))
