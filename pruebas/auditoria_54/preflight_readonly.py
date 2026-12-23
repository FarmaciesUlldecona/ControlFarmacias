"""Migracion 54 (CIF normalizado al grabar; APROBADA POR PIO el 2026-12-18): preflight ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion como en los de referencia: la da la puerta del 2AT, sin credenciales en este
codigo y sin leer ningun .env; sin Farmatic):
  python -B pruebas/auditoria_54/preflight_readonly.py precondiciones <salida.json>

Patron de pruebas/auditoria_m51_cif_fila/preflight_readonly.py (puerta del 2AT: project ref demostrado, sesion
READ_ONLY REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio). Comprueba:
- cadena: la 51 (cf_cashflow_cif_fila) y el CHECK antiguo de la 35 y de la 40 ('^[A-Z0-9]{5,20}$');
- la 54 ausente: funciones, trigger y CHECK nuevos inexistentes;
- recuentos (orden de Pio del 18/12): filas con prefijo ES en facturas.proveedor_cif, proveedores_forma_pago.cif y
  cf_cashflow_conceptos.proveedor_cif; facturas cuyo CIF cambiaria al normalizarlo; filas de las dos tablas de la web
  fuera del formato nuevo. Cualquiera distinto de 0 falla cerrado (la 54 no cambia datos);
- puerta del 2AT: estado de la operacion (flags, locks, claims, normalizando, workers) y tareas programadas. Con los
  flags encendidos y todo lo demas en orden: OK_SALVO_FLAGS;
- evidencia para el postcheck: sha256 del fichero de la 54, pg_default_acl y la huella del esquema public sin los
  objetos de la 54.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))

from auditoria_readonly import (  # noqa: E402
    _ejecutar_lectura, _escribir, _operacion, _puertas_operacion, _puertas_tareas, _salida_fuera_del_repo, _tareas,
)


def _cargar_sql():
    spec = importlib.util.spec_from_file_location("sql_54_preflight", Path(__file__).with_name("sql_54.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar_sql()
MIGRACION = ROOT / "sql/migrations/54_cf_normalizar_cif.sql"


def _en(nombres) -> str:
    return "(" + ", ".join(f"'{n}'" for n in nombres) + ")"


# Privilegios por defecto (la 54 no los toca).
SQL_DEFAULT_ACL = (
    "select coalesce(jsonb_agg(jsonb_build_array(d.defaclrole::regrole::text, "
    "coalesce(d.defaclnamespace::regnamespace::text, ''), d.defaclobjtype::text, d.defaclacl::text) "
    "order by 1, 2, 3), '[]'::jsonb)::text from pg_default_acl d")

# Huella del esquema public sin los objetos de la 54 (sus funciones, su trigger y los CHECK antiguos y nuevos de las
# dos tablas de la web): md5 por componente (para ver cual cambia) y total.
SQL_HUELLA = (
    "with c as (select jsonb_build_object("
    "'columnas', (select md5(coalesce(string_agg(table_name || '.' || column_name || ':' || data_type || ':' || "
    "  is_nullable || ':' || coalesce(column_default, ''), '|' order by table_name, ordinal_position), '')) "
    "  from information_schema.columns where table_schema = 'public'),"
    "'relaciones', (select md5(coalesce(string_agg(c.relname || ':' || c.relkind::text || ':' || "
    "  c.relrowsecurity || ':' || coalesce(c.relacl::text, '') || ':' || pg_get_userbyid(c.relowner), '|' order by c.relname), '')) "
    "  from pg_class c where c.relnamespace = 'public'::regnamespace),"
    "'restricciones', (select md5(coalesce(string_agg(conrelid::regclass::text || '.' || conname || ':' || "
    "  pg_get_constraintdef(oid), '|' order by conrelid::regclass::text, conname), '')) from pg_constraint "
    "  where connamespace = 'public'::regnamespace and conname not in " + _en(S.RESTRICCIONES) + "),"
    "'politicas', (select md5(coalesce(string_agg(tablename || '.' || policyname || ':' || cmd || ':' || "
    "  roles::text || ':' || coalesce(qual, '') || ':' || coalesce(with_check, ''), '|' order by tablename, policyname), "
    "  '')) from pg_policies where schemaname = 'public'),"
    "'triggers', (select md5(coalesce(string_agg(tgrelid::regclass::text || '.' || tgname || ':' || "
    "  pg_get_triggerdef(oid), '|' order by tgrelid::regclass::text, tgname), '')) from pg_trigger "
    "  where not tgisinternal and tgname <> '" + S.TRIGGER + "' and tgrelid in "
    "  (select oid from pg_class where relnamespace = 'public'::regnamespace)),"
    "'funciones', (select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(pg_get_functiondef(p.oid)) "
    "  || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner), '|' "
    "  order by p.oid::regprocedure::text), '')) from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.prokind in ('f', 'p') and p.proname not in " + _en(S.FUNCIONES) + ")"
    ") as h) "
    "select (h || jsonb_build_object('total', md5(h::text)))::text from c")


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige el despliegue (con core.autocrlf, la copia de trabajo
    puede tener CRLF y el sha de los bytes no coincidiria con el del commit)."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def flags_encendidos(op: dict) -> bool:
    """normalizacion_automatica, conciliacion_automatica o luna_habilitada encendido."""
    return any(v is True for v in op["flags"][:3])


def _sql_precondiciones() -> str:
    antiguas = ", ".join(
        f"'{antigua}', (select pg_get_constraintdef(oid) from pg_constraint "
        f"  where conrelid = to_regclass('public.{t}') and conname = '{antigua}')"
        for t, _, antigua, _ in S.TABLAS_WEB)
    return (
        "select jsonb_build_object("
        "'m51_tabla', to_regclass('public.cf_cashflow_cif_fila') is not null,"
        "'m35_tabla', to_regclass('public.proveedores_forma_pago') is not null,"
        "'m40_tabla', to_regclass('public.cf_cashflow_conceptos') is not null,"
        f"'check_antiguos', jsonb_build_object({antiguas}),"
        "'m54_funciones', array[" + ", ".join(f"to_regprocedure('public.{f}') is not null" for f in S.FIRMAS) + "],"
        f"'m54_trigger', (select count(*) from pg_trigger where tgname = '{S.TRIGGER}' and not tgisinternal),"
        "'m54_check_nuevos', (select count(*) from pg_constraint where connamespace = 'public'::regnamespace "
        f"  and conname in {_en(t[3] for t in S.TABLAS_WEB)}),"
        "'cf_lectura', exists (select 1 from pg_roles where rolname = 'cf_lectura')"
        ")::text"
    )


def precondiciones(salida: Path) -> int:
    sha = sha256_migracion()
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)
    sql = _sql_precondiciones()
    sql_conteos = S.conteos_sql()

    def leer(lector) -> dict:
        out = {"precondiciones": lector.json(sql), "conteos": lector.json(sql_conteos),
               "default_acl": lector.json(SQL_DEFAULT_ACL), "huella_esquema": lector.json(SQL_HUELLA)}
        out["operacion"] = _operacion(lector)
        return out

    _, datos = _ejecutar_lectura(leer)
    p, n = datos["precondiciones"], datos["conteos"]
    fallos: list[str] = []
    if not p["m51_tabla"]:
        fallos.append("MIGRACION_51_AUSENTE")
    if not (p["m35_tabla"] and p["m40_tabla"]):
        fallos.append("MIGRACIONES_35_O_40_AUSENTES")
    for t, c, antigua, _ in S.TABLAS_WEB:
        if p["check_antiguos"].get(antigua) != S.restriccion_def(c, S.PATRON_ANTIGUO):
            fallos.append(f"CHECK_ANTIGUO_DISTINTO:{t}")
    if any(p["m54_funciones"]):
        fallos.append("MIGRACION_54_YA_PRESENTE:funciones")
    if p["m54_trigger"] or p["m54_check_nuevos"]:
        fallos.append("MIGRACION_54_YA_PRESENTE:trigger_o_check")
    if not p["cf_lectura"]:
        fallos.append("ROL_NO_EXISTE:cf_lectura")
    fallos += [f"{k.upper()}:{n[k]}" for k in S.CONTEOS_A_CERO if n.get(k) != 0]
    # Puerta del 2AT: los flags se informan aparte (OK_SALVO_FLAGS); el resto de la operacion y las tareas, fallos.
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    encendidos = flags_encendidos(op)
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "OK_SALVO_FLAGS" if encendidos else "PRECONDICIONES_OK")
    datos.update({
        "sql": sql, "sql_conteos": sql_conteos, "sql_default_acl": SQL_DEFAULT_ACL, "sql_huella": SQL_HUELLA,
        "migracion": str(MIGRACION.relative_to(ROOT)), "migracion_sha256": sha,
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(),
        "flags": op["flags"], "flags_encendidos": encendidos,
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only", "precondiciones",
                                                "conteos", "migracion_sha256", "flags", "flags_encendidos", "fallos",
                                                "veredicto")}, ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
