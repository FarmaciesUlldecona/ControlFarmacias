"""Migracion 54 (CIF normalizado al grabar; APROBADA POR PIO el 2026-12-18): postcheck ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion como en los de referencia: la da la puerta del 2AT, sin credenciales en este
codigo y sin leer ningun .env; sin Farmatic):
  python -B pruebas/auditoria_54/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de esta misma ventana (fuera del repositorio).

Patron de pruebas/auditoria_m51_cif_fila/postcheck_readonly.py (puerta del 2AT: sesion READ_ONLY REPEATABLE READ,
solo SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC). Comprueba (``POSTCHECK_OK`` o
``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 54 = el del preflight;
- funciones: las tres presentes, sin security definer, cf_nif_espanol_valido y cf_normalizar_cif inmutables, y sin
  EXECUTE para PUBLIC, anon ni authenticated;
- trigger de facturas: uno, activo, BEFORE INSERT OR UPDATE OF proveedor_cif;
- CHECK: el nuevo en proveedores_forma_pago.cif y cf_cashflow_conceptos.proveedor_cif, con el patron de la 51, y
  ninguno de los antiguos;
- la regla de la web en sus ejemplos (sql_54.CASOS) con la funcion aplicada;
- recuentos: los mismos del preflight (ninguna fila con ES ni fuera de formato; ninguna factura cambiaria) y el mismo
  numero de filas en las tres tablas (la 54 no cambia datos);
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


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


pre = _cargar("preflight_m54", "preflight_readonly.py")
S = pre.S
PUBLICOS = ("anon", "authenticated")


def _sql() -> str:
    funciones = ", ".join(
        f"'{f}', (select jsonb_build_object('definer', p.prosecdef, 'volatil', p.provolatile, "
        f"  'publico', exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"    where a.grantee = 0), "
        f"  'execute', (select jsonb_object_agg(r, case when exists (select 1 from pg_roles where rolname = r) "
        f"    then has_function_privilege(r, p.oid, 'EXECUTE') else null end) "
        f"    from unnest(array[{', '.join(repr(r) for r in PUBLICOS)}]::text[]) r)) "
        f"  from pg_proc p where p.oid = to_regprocedure('public.{f}'))"
        for f in S.FIRMAS)
    check = ", ".join(
        f"'{t}', (select coalesce(jsonb_object_agg(conname, pg_get_constraintdef(oid)), '{{}}'::jsonb) "
        f"  from pg_constraint where conrelid = to_regclass('public.{t}') and conname in ('{antigua}', '{nueva}'))"
        for t, _, antigua, nueva in S.TABLAS_WEB)
    return (
        "select jsonb_build_object("
        f"'funciones', jsonb_build_object({funciones}),"
        # pg_get_triggerdef cualifica la funcion solo si public no esta en el search_path de la sesion.
        f"'triggers', (select coalesce(jsonb_agg(jsonb_build_array(tgenabled::text, replace(pg_get_triggerdef(oid), "
        f"  'EXECUTE FUNCTION public.', 'EXECUTE FUNCTION '))), '[]'::jsonb) "
        f"  from pg_trigger where tgrelid = 'public.facturas'::regclass and tgname = '{S.TRIGGER}'),"
        f"'check', jsonb_build_object({check})"
        ")::text"
    )


def _sql_casos() -> str:
    return f"select (to_regprocedure('public.cf_normalizar_cif(text)') is not null and {S.casos_sql()})::text"


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()
    sql = _sql()
    sql_conteos = S.conteos_sql()
    existe = "select (to_regprocedure('public.cf_normalizar_cif(text)') is not null)::text"

    def leer(lector) -> dict:
        return {"estado": lector.json(sql), "conteos": lector.json(sql_conteos),
                "casos": lector.json(_sql_casos()) if lector.json(existe) else False,
                "default_acl": lector.json(pre.SQL_DEFAULT_ACL), "huella_esquema": lector.json(pre.SQL_HUELLA)}

    _, datos = _ejecutar_lectura(leer)
    e, n = datos["estado"], datos["conteos"]
    problemas: list[str] = []
    if previo.get("migracion_sha256") != sha:
        problemas.append("SHA256_MIGRACION_DISTINTO_DEL_PREFLIGHT")
    if datos["default_acl"] != previo.get("default_acl"):
        problemas.append("PG_DEFAULT_ACL_DISTINTO_DEL_PREFLIGHT")
    huella_pre = previo.get("huella_esquema") or {}
    distintas = sorted(k for k in datos["huella_esquema"] if datos["huella_esquema"][k] != huella_pre.get(k))
    if distintas:
        problemas.append(f"HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:{','.join(distintas)}")
    for firma, f in e["funciones"].items():
        if f is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        if f["definer"]:
            problemas.append(f"FUNCION_SECURITY_DEFINER:{firma}")
        if firma != "cf_facturas_normalizar_proveedor_cif()" and f["volatil"] != "i":
            problemas.append(f"FUNCION_NO_INMUTABLE:{firma}")
        if f["publico"] or any(v for v in f["execute"].values() if v is not None):
            problemas.append(f"EXECUTE_NO_PERMITIDO:{firma}")
    trigger_def = (f"CREATE TRIGGER {S.TRIGGER} BEFORE INSERT OR UPDATE OF proveedor_cif ON public.facturas "
                   "FOR EACH ROW EXECUTE FUNCTION cf_facturas_normalizar_proveedor_cif()")
    if e["triggers"] != [["O", trigger_def]]:
        problemas.append("TRIGGER_DE_FACTURAS_DISTINTO")
    for t, c, _, nueva in S.TABLAS_WEB:
        if e["check"][t] != {nueva: S.restriccion_def(c, S.PATRON_CIF)}:
            problemas.append(f"CHECK_DISTINTO:{t}")
    if datos["casos"] is not True:
        problemas.append("REGLA_DISTINTA_DE_LA_WEB")
    n_pre = previo.get("conteos") or {}
    problemas += [f"{k.upper()}:{n.get(k)}" for k in S.CONTEOS_A_CERO if n.get(k) != 0]
    for k in ("facturas", "facturas_con_cif") + tuple(x for t, *_ in S.TABLAS_WEB for x in (t, f"{t}_con_cif")):
        if n.get(k) != n_pre.get(k):
            problemas.append(f"RECUENTO_DISTINTO_DEL_PREFLIGHT:{k}:{n_pre.get(k)}->{n.get(k)}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "conteos": n, "conteos_preflight": n_pre, "estado": e, "casos": datos["casos"],
        "default_acl": datos["default_acl"], "huella_esquema": datos["huella_esquema"],
        "sql": sql, "sql_conteos": sql_conteos,
    }
    sha_salida = _escribir(salida, resultado)
    print(json.dumps({k: resultado[k] for k in ("veredicto", "problemas", "project_ref", "capturado_utc",
                                                 "transaction_read_only", "migracion_sha256", "conteos")},
                     ensure_ascii=False, indent=1, default=str))
    print("sha256:", sha_salida)
    return 0 if not problemas else 3


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "postcheck":
        sys.exit(postcheck(Path(sys.argv[2]), _salida_fuera_del_repo(sys.argv[3])))
    raise SystemExit(__doc__)
