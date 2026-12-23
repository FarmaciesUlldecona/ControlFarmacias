"""Hito H7-LAB-1: postcheck ESTRICTAMENTE READ_ONLY de la migracion 51 (cf_cashflow_cif_fila).

Uso (identidad Windows Usuari; conexion como en los de referencia: la da la puerta del 2AT, sin credenciales en este
codigo y sin leer ningun .env; sin Farmatic):
  python -B pruebas/auditoria_m51_cif_fila/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de esta misma ventana (fuera del repositorio).

Patron de ``pruebas/auditoria_2bd_ro/postcheck_readonly.py`` (puerta certificada del 2AT: project ref demostrado,
sesion READ_ONLY REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC).

Comprueba (``POSTCHECK_OK`` o ``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 51 = el del preflight (se aplico el fichero comprobado);
- tabla: columnas, tipos y not null exactos; RLS activada;
- restricciones: clave primaria y los siete CHECK (cif, cuenta, categoria, concepto, regla, ciclo, cita);
- indice unico parcial (cif, cuenta) where vigente;
- triggers de alta, solo baja y sin truncate; funciones presentes;
- politicas (4): web select/insert/update (cf_cashflow_web) y lectura select (cf_lectura); ninguna de un rol del
  circuito (ira en la 52);
- permisos: cf_lectura solo SELECT; cf_cashflow_web SELECT, INSERT y UPDATE solo de vigente; nadie DELETE ni
  TRUNCATE; PUBLIC, anon y authenticated (si existen) nada;
- carga: cada fila vigente entera (cif, cuenta, categoria, concepto, regla, ciclo, cita) = el bloque
  CARGA_INICIO/CARGA_FIN del fichero, ni una mas ni una menos; ninguna fila dada de baja;
- pg_default_acl y la huella del resto del esquema public: identicos a los del preflight.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))

from auditoria_readonly import _ejecutar_lectura, _escribir, _salida_fuera_del_repo  # noqa: E402


def _cargar(nombre: str, ruta: str):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


pre = _cargar("preflight_m51", "pruebas/auditoria_m51_cif_fila/preflight_readonly.py")
TABLA = pre.TABLA

COLUMNAS = {
    "id": ["uuid", True], "cif": ["text", True], "cuenta": ["text", True], "categoria": ["text", True],
    "concepto": ["text", True], "regla": ["text", True], "ciclo": ["text", True], "cita": ["text", True],
    "vigente": ["boolean", True], "creado_en": ["timestamp with time zone", True],
}
RESTRICCIONES = sorted([f"{TABLA}_pkey"] + [f"{TABLA}_{c}" for c in
                                            ("cif", "cuenta", "categoria", "concepto", "regla", "ciclo", "cita")])
TRIGGERS = sorted([f"{TABLA}_alta", f"{TABLA}_solo_baja", f"{TABLA}_sin_truncate"])
PRIVILEGIOS = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
ROLES = ("cf_lectura", "cf_cashflow_web", "anon", "authenticated")
POLITICAS = {
    f"{TABLA}_web_select": ["r", ["cf_cashflow_web"]],
    f"{TABLA}_web_insert": ["a", ["cf_cashflow_web"]],
    f"{TABLA}_web_update": ["w", ["cf_cashflow_web"]],
    f"{TABLA}_lectura_select": ["r", ["cf_lectura"]],
}
PERMISOS = {
    "cf_lectura": {p: p == "SELECT" for p in PRIVILEGIOS},
    # UPDATE de tabla no: solo la columna vigente (se comprueba aparte).
    "cf_cashflow_web": {p: p in ("SELECT", "INSERT") for p in PRIVILEGIOS},
}


def _sql() -> str:
    roles_sql = ", ".join(f"'{r}'" for r in ROLES)
    privs_sql = ", ".join(f"'{p}'" for p in PRIVILEGIOS)
    return (
        "with t as (select to_regclass('public." + TABLA + "') as oid) "
        "select jsonb_build_object("
        "'tabla', (select oid is not null from t),"
        "'rls', (select c.relrowsecurity from pg_class c join t on c.oid = t.oid),"
        "'columnas', (select coalesce(jsonb_object_agg(a.attname, jsonb_build_array(format_type(a.atttypid, a.atttypmod), "
        "  a.attnotnull)), '{}'::jsonb) from pg_attribute a join t on a.attrelid = t.oid where a.attnum > 0 "
        "  and not a.attisdropped),"
        "'restricciones', (select coalesce(jsonb_agg(c.conname order by c.conname), '[]'::jsonb) "
        "  from pg_constraint c join t on c.conrelid = t.oid),"
        "'restricciones_def', (select coalesce(jsonb_object_agg(c.conname, pg_get_constraintdef(c.oid)), '{}'::jsonb) "
        "  from pg_constraint c join t on c.conrelid = t.oid),"
        "'indice_vigente', (select jsonb_build_object('unico', i.indisunique, 'predicado', pg_get_expr(i.indpred, i.indrelid), "
        "  'columnas', (select jsonb_agg(a.attname order by k.n) from unnest(i.indkey) with ordinality k(attnum, n) "
        "   join pg_attribute a on a.attrelid = i.indrelid and a.attnum = k.attnum)) "
        "  from pg_index i where i.indexrelid = to_regclass('public." + TABLA + "_vigente')),"
        "'triggers', (select coalesce(jsonb_agg(g.tgname order by g.tgname), '[]'::jsonb) "
        "  from pg_trigger g join t on g.tgrelid = t.oid where not g.tgisinternal),"
        "'funciones', array[" + ", ".join(f"to_regprocedure('public.{f}') is not null" for f in pre.FUNCIONES) + "],"
        "'politicas', (select coalesce(jsonb_object_agg(p.polname, jsonb_build_array(p.polcmd, "
        "  (select jsonb_agg(coalesce(r.rolname, 'public') order by coalesce(r.rolname, 'public')) "
        "   from unnest(p.polroles) o left join pg_roles r on r.oid = o))), '{}'::jsonb) "
        "  from pg_policy p join t on p.polrelid = t.oid),"
        "'permisos', (select jsonb_object_agg(r.rol, (select jsonb_object_agg(pr, "
        "  case when exists(select 1 from pg_roles where rolname = r.rol) "
        "  then has_table_privilege(r.rol, 'public." + TABLA + "', pr) else null end) "
        f"  from unnest(array[{privs_sql}]::text[]) pr)) from unnest(array[{roles_sql}]::text[]) r(rol)),"
        "'publico', (select coalesce(jsonb_agg(a.privilege_type), '[]'::jsonb) from pg_class c join t on c.oid = t.oid, "
        "  aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a where a.grantee = 0),"
        "'web_update_vigente', has_column_privilege('cf_cashflow_web', 'public." + TABLA + "', 'vigente', 'UPDATE'),"
        "'web_update_otras', (select coalesce(jsonb_agg(a.attname order by a.attname), '[]'::jsonb) "
        "  from pg_attribute a join t on a.attrelid = t.oid where a.attnum > 0 and not a.attisdropped "
        "  and a.attname <> 'vigente' and has_column_privilege('cf_cashflow_web', t.oid, a.attnum, 'UPDATE')),"
        "'vigentes', (select coalesce(jsonb_agg(jsonb_build_array(f.cif, f.cuenta, f.categoria, f.concepto, f.regla, "
        "  f.ciclo, f.cita) order by f.cuenta, f.cif), '[]'::jsonb) from public." + TABLA + " f where f.vigente),"
        "'filas_total', (select count(*) from public." + TABLA + ")"
        ")::text"
    )


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()
    carga = pre.carga_inicial(pre.texto_migracion())
    sql = _sql()
    # Sin la tabla, la consulta completa no se puede preparar: primero se comprueba que existe.
    existe = f"select (to_regclass('public.{TABLA}') is not null)::text"

    def leer(lector) -> dict:
        return {"estado": lector.json(sql) if lector.json(existe) else {"tabla": False},
                "default_acl": lector.json(pre.SQL_DEFAULT_ACL), "huella_esquema": lector.json(pre.SQL_HUELLA)}

    _, datos = _ejecutar_lectura(leer)
    e = datos["estado"]
    problemas: list[str] = []
    if previo.get("migracion_sha256") != sha:
        problemas.append("SHA256_MIGRACION_DISTINTO_DEL_PREFLIGHT")
    if datos["default_acl"] != previo.get("default_acl"):
        problemas.append("PG_DEFAULT_ACL_DISTINTO_DEL_PREFLIGHT")
    huella_pre = previo.get("huella_esquema") or {}
    distintas = sorted(k for k in datos["huella_esquema"] if datos["huella_esquema"][k] != huella_pre.get(k))
    if distintas:
        problemas.append(f"HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:{','.join(distintas)}")
    if not e["tabla"]:
        problemas.append("TABLA_AUSENTE")
    else:
        if e["rls"] is not True:
            problemas.append("RLS_NO_ACTIVADA")
        if e["columnas"] != COLUMNAS:
            problemas.append("COLUMNAS_DISTINTAS")
        if sorted(e["restricciones"]) != RESTRICCIONES:
            problemas.append("RESTRICCIONES_DISTINTAS")
        iv = e["indice_vigente"]
        if not iv or not iv["unico"] or iv["columnas"] != ["cif", "cuenta"] or "vigente" not in (iv["predicado"] or ""):
            problemas.append("INDICE_UNICO_VIGENTE_DISTINTO")
        if e["triggers"] != TRIGGERS:
            problemas.append("TRIGGERS_DISTINTOS")
        if not all(e["funciones"]):
            problemas.append("FUNCIONES_AUSENTES")
        if e["politicas"] != POLITICAS:
            problemas.append("POLITICAS_DISTINTAS")
        for r, privs in PERMISOS.items():
            if e["permisos"].get(r) != privs:
                problemas.append(f"PERMISOS_DISTINTOS:{r}")
        for r in ("anon", "authenticated"):
            reales = e["permisos"].get(r) or {}
            if any(v for v in reales.values() if v is not None):
                problemas.append(f"PERMISOS_NO_PERMITIDOS:{r}")
        if e["publico"]:
            problemas.append("PERMISOS_NO_PERMITIDOS:PUBLIC")
        if e["web_update_vigente"] is not True or e["web_update_otras"]:
            problemas.append("UPDATE_WEB_DISTINTO_DE_SOLO_VIGENTE")
        vigentes = sorted(tuple(f) for f in e["vigentes"])
        esperadas = sorted(tuple(f) for f in carga)
        if len(vigentes) != len(esperadas):
            problemas.append(f"RECUENTO_CARGA_DISTINTO:{len(vigentes)}!={len(esperadas)}")
        else:
            distintas_carga = [list(f) for f in esperadas if f not in set(vigentes)]
            if distintas_carga:
                problemas.append(f"CARGA_DISTINTA_DE_LA_LISTA:{len(distintas_carga)}")
        if e["filas_total"] != len(e["vigentes"]):
            problemas.append("FILAS_DADAS_DE_BAJA_TRAS_LA_CARGA")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "carga_inicial_filas": len(carga),
        "filas_vigentes": len(e["vigentes"]) if e["tabla"] else None,
        "filas_total": e["filas_total"] if e["tabla"] else None,
        "estado": e, "default_acl": datos["default_acl"], "huella_esquema": datos["huella_esquema"],
        "sql": sql,
    }
    sha_salida = _escribir(salida, resultado)
    print(json.dumps({k: resultado[k] for k in ("veredicto", "problemas", "project_ref", "capturado_utc",
                                                 "transaction_read_only", "migracion_sha256", "carga_inicial_filas",
                                                 "filas_vigentes", "filas_total")}, ensure_ascii=False, indent=1,
                     default=str))
    print("sha256:", sha_salida)
    return 0 if not problemas else 3


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "postcheck":
        sys.exit(postcheck(Path(sys.argv[2]), _salida_fuera_del_repo(sys.argv[3])))
    raise SystemExit(__doc__)
