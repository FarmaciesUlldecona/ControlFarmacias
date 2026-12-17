"""Hito H7-LAB-1: preflight ESTRICTAMENTE READ_ONLY de la migracion 51 (cf_cashflow_cif_fila).

Uso (identidad Windows Usuari; conexion como en los de referencia: la da la puerta del 2AT, sin credenciales en este
codigo y sin leer ningun .env; sin Farmatic):
  python -B pruebas/auditoria_m51_cif_fila/preflight_readonly.py precondiciones <salida.json>

Patron de la puerta del 2AT (``pruebas/auditoria_2at/auditoria_readonly.py``: project ref demostrado, sesion READ_ONLY
REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio) y del preflight de la 50 del chat de
facturas (evidencias_50/scripts/preflight_50_readonly.py; no legible desde la sesion WEB: se sigue la orden de Pio del
16/12/2026). Comprueba:
- cadena: la 40 (cf_cashflow_conceptos, cf_cashflow_farmacia_habilitada(text)) y la 50
  (cf_lector_ia_registrar_lectura(...) y el rol cf_lector_ia); si falta la 50: MIGRACION_50_AUSENTE;
- la 51 ausente: tabla, funciones, triggers, politicas e indice inexistentes;
- roles existentes: cf_lectura y cf_cashflow_web (la 51 no concede nada a ningun rol del circuito: ira en la 52);
- puerta del 2AT: estado de la operacion (``_operacion``: flags, locks, claims, normalizando, workers) y tareas
  programadas (``_tareas``). Con los flags encendidos y todo lo demas en orden: OK_SALVO_FLAGS;
- carga inicial del fichero (filas entre CARGA_INICIO y CARGA_FIN): recuento y filas;
- evidencia para el postcheck: sha256 del fichero de la 51 que se va a aplicar, pg_default_acl y la huella del esquema
  public sin los objetos de la 51.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))

from auditoria_readonly import (  # noqa: E402
    _ejecutar_lectura, _escribir, _operacion, _puertas_operacion, _puertas_tareas, _salida_fuera_del_repo, _tareas,
)

MIGRACION = ROOT / "sql/migrations/51_cf_cashflow_cif_fila.sql"
TABLA = "cf_cashflow_cif_fila"
FUNCIONES = ("cf_cashflow_cif_fila_alta()", "cf_cashflow_cif_fila_solo_baja()")
ROLES = ("cf_lectura", "cf_cashflow_web", "cf_lector_ia")
FIRMA_50 = "cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text, text[])"
_FILA_CARGA = re.compile(
    r"^\s*\('([A-Z0-9]+)', '(PIO|RITA)', '((?:[^']|'')*)', '((?:[^']|'')*)', '(MANDA_FACTURA|GANA_MAYOR)', "
    r"'(decena|quincena|mes)', '((?:[^']|'')*)'\),?\s*$")

# Objetos de la 51 que la huella excluye (tabla, sus funciones, triggers, politicas, indices y restricciones).
_EXCLUIR = f"'{TABLA}%'"

# Privilegios por defecto (la 51 no los toca).
SQL_DEFAULT_ACL = (
    "select coalesce(jsonb_agg(jsonb_build_array(d.defaclrole::regrole::text, "
    "coalesce(d.defaclnamespace::regnamespace::text, ''), d.defaclobjtype::text, d.defaclacl::text) "
    "order by 1, 2, 3), '[]'::jsonb)::text from pg_default_acl d")

# Huella del esquema public sin los objetos de la 51: md5 por componente (para ver cual cambia) y total.
SQL_HUELLA = (
    "with c as (select jsonb_build_object("
    "'columnas', (select md5(coalesce(string_agg(table_name || '.' || column_name || ':' || data_type || ':' || "
    "  is_nullable || ':' || coalesce(column_default, ''), '|' order by table_name, ordinal_position), '')) "
    "  from information_schema.columns where table_schema = 'public' and table_name not like " + _EXCLUIR + "),"
    "'relaciones', (select md5(coalesce(string_agg(c.relname || ':' || c.relkind::text || ':' || "
    "  c.relrowsecurity || ':' || coalesce(c.relacl::text, '') || ':' || pg_get_userbyid(c.relowner), '|' order by c.relname), '')) "
    "  from pg_class c where c.relnamespace = 'public'::regnamespace and c.relname not like " + _EXCLUIR + "),"
    "'restricciones', (select md5(coalesce(string_agg(conrelid::regclass::text || '.' || conname || ':' || "
    "  pg_get_constraintdef(oid), '|' order by conrelid::regclass::text, conname), '')) from pg_constraint "
    "  where connamespace = 'public'::regnamespace and conname not like " + _EXCLUIR + "),"
    "'politicas', (select md5(coalesce(string_agg(tablename || '.' || policyname || ':' || cmd || ':' || "
    "  roles::text || ':' || coalesce(qual, '') || ':' || coalesce(with_check, ''), '|' order by tablename, policyname), "
    "  '')) from pg_policies where schemaname = 'public' and tablename not like " + _EXCLUIR + "),"
    "'triggers', (select md5(coalesce(string_agg(tgrelid::regclass::text || '.' || tgname || ':' || "
    "  pg_get_triggerdef(oid), '|' order by tgrelid::regclass::text, tgname), '')) from pg_trigger "
    "  where not tgisinternal and tgname not like " + _EXCLUIR + " and tgrelid in "
    "  (select oid from pg_class where relnamespace = 'public'::regnamespace)),"
    "'funciones', (select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(pg_get_functiondef(p.oid)) "
    "  || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner), '|' "
    "  order by p.oid::regprocedure::text), '')) from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.prokind in ('f', 'p') and p.proname not like " + _EXCLUIR + ")"
    ") as h) "
    "select (h || jsonb_build_object('total', md5(h::text)))::text from c")


def texto_migracion() -> str:
    return MIGRACION.read_text(encoding="utf-8")


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige desplegar_51.py (con core.autocrlf, la copia de trabajo
    puede tener CRLF y el sha de los bytes no coincidiria con el del commit)."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def carga_inicial(texto: str) -> list[tuple[str, ...]]:
    """Filas de la carga inicial del fichero (entre CARGA_INICIO y CARGA_FIN), con el '' de SQL deshecho."""
    inicio, fin = texto.find("-- CARGA_INICIO"), texto.find("-- CARGA_FIN")
    if inicio < 0 or fin < inicio:
        raise SystemExit("MARCAS_CARGA_AUSENTES")
    filas = []
    for linea in texto[inicio:fin].splitlines():
        if linea.lstrip().startswith("('"):
            m = _FILA_CARGA.match(linea)
            if m is None:
                raise SystemExit("FILA_CARGA_CON_FORMATO_NO_VALIDO")
            filas.append(tuple(g.replace("''", "'") for g in m.groups()))
    claves = [(f[0], f[1]) for f in filas]
    if len(set(claves)) != len(claves):
        raise SystemExit("CARGA_CON_CIF_REPETIDO_EN_LA_MISMA_CUENTA")
    return filas


def flags_encendidos(op: dict) -> bool:
    """normalizacion_automatica, conciliacion_automatica o luna_habilitada encendido."""
    return any(v is True for v in op["flags"][:3])


def _sql_precondiciones() -> str:
    roles_sql = ", ".join(f"'{r}'" for r in ROLES)
    funciones_sql = ", ".join(f"to_regprocedure('public.{f}') is not null" for f in FUNCIONES)
    return (
        "select jsonb_build_object("
        "'m40_conceptos', to_regclass('public.cf_cashflow_conceptos') is not null,"
        "'m40_funcion_modulo', to_regprocedure('public.cf_cashflow_farmacia_habilitada(text)') is not null,"
        f"'m50_funcion_lector_ia', to_regprocedure('public.{FIRMA_50}') is not null,"
        f"'m51_tabla', to_regclass('public.{TABLA}') is not null,"
        f"'m51_funciones', array[{funciones_sql}],"
        f"'m51_triggers', (select count(*) from pg_trigger where tgname like '{TABLA}%' and not tgisinternal),"
        f"'m51_politicas', (select count(*) from pg_policy where polname like '{TABLA}%'),"
        f"'m51_indice', to_regclass('public.{TABLA}_vigente') is not null,"
        f"'roles', (select jsonb_object_agg(r, exists(select 1 from pg_roles where rolname = r)) "
        f"  from unnest(array[{roles_sql}]::text[]) r)"
        ")::text"
    )


def precondiciones(salida: Path) -> int:
    texto = texto_migracion()
    sha = sha256_migracion()
    carga = carga_inicial(texto)
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)
    sql = _sql_precondiciones()

    def leer(lector) -> dict:
        out = {"precondiciones": lector.json(sql), "default_acl": lector.json(SQL_DEFAULT_ACL),
               "huella_esquema": lector.json(SQL_HUELLA)}
        out["operacion"] = _operacion(lector)
        return out

    _, datos = _ejecutar_lectura(leer)
    p = datos["precondiciones"]
    fallos: list[str] = []
    if not (p["m40_conceptos"] and p["m40_funcion_modulo"]):
        fallos.append("MIGRACION_40_AUSENTE")
    if not (p["m50_funcion_lector_ia"] and p["roles"].get("cf_lector_ia")):
        fallos.append("MIGRACION_50_AUSENTE")
    if p["m51_tabla"]:
        fallos.append("MIGRACION_51_YA_PRESENTE:tabla")
    if any(p["m51_funciones"]):
        fallos.append("MIGRACION_51_YA_PRESENTE:funciones")
    if p["m51_triggers"] or p["m51_politicas"] or p["m51_indice"]:
        fallos.append("MIGRACION_51_YA_PRESENTE:triggers_politicas_indice")
    fallos += [f"ROL_NO_EXISTE:{r}" for r, existe in sorted(p["roles"].items()) if not existe and r != "cf_lector_ia"]
    if not carga:
        fallos.append("CARGA_INICIAL_VACIA")
    # Puerta del 2AT: los flags se informan aparte (OK_SALVO_FLAGS); el resto de la operacion y las tareas, fallos.
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    encendidos = flags_encendidos(op)
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "OK_SALVO_FLAGS" if encendidos else "PRECONDICIONES_OK")
    datos.update({
        "sql": sql, "sql_default_acl": SQL_DEFAULT_ACL, "sql_huella": SQL_HUELLA,
        "migracion": str(MIGRACION.relative_to(ROOT)), "migracion_sha256": sha,
        "carga_inicial_filas": len(carga), "carga_inicial": [list(f) for f in carga],
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(),
        "flags": op["flags"], "flags_encendidos": encendidos,
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only", "precondiciones",
                                                "migracion_sha256", "carga_inicial_filas", "flags", "flags_encendidos",
                                                "fallos", "veredicto")}, ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
