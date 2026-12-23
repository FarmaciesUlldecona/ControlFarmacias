"""Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura): postcheck ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo; sin Farmatic):
  python -B pruebas/auditoria_56/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de esta misma ventana (fuera del repositorio).

Patron de pruebas/auditoria_52/postcheck_readonly.py (puerta del 2AT: sesion READ_ONLY REPEATABLE READ, solo
SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC). Comprueba (``POSTCHECK_OK`` o
``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 56 = el del preflight;
- funciones: las cinco presentes, del mismo propietario, todas security definer y sin EXECUTE para nadie mas (ni
  PUBLIC, ni anon, authenticated, cf_lector_ia, cf_lectura ni cf_cashflow_web; DECISION DE PIO, 2026-12-23, M1 opcion
  A: ningun lector, sin excepcion a la regla del 2BN);
- tabla de estado con RLS y vistas con security_invoker, todas sin privilegios para nadie mas que su propietario; los
  dos triggers presentes;
- aplicacion vacia (ningun abono de la 56 todavia), recuentos identicos a los del preflight y ningun abono promovido;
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


pre = _cargar("preflight_m56", "preflight_readonly.py")
S = pre.S


def _roles(nombres) -> str:
    return f"array[{', '.join(repr(r) for r in nombres)}]::text[]"


def _sql() -> str:
    funciones = ", ".join(
        f"'{f}', (select jsonb_build_object('definer', p.prosecdef, 'propietario', pg_get_userbyid(p.proowner), "
        f"  'publico', exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"    where a.grantee = 0), "
        f"  'execute', (select coalesce(jsonb_object_agg(r, has_function_privilege(r, p.oid, 'EXECUTE')), '{{}}'::jsonb) "
        f"    from unnest({_roles(S.SIN_PRIVILEGIOS)}) r where exists (select 1 from pg_roles where rolname = r)), "
        f"  'otros', exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"    where a.grantee <> p.proowner and a.grantee <> 0)) "
        f"  from pg_proc p where p.oid = to_regprocedure('public.{f}'))"
        for f in S.FIRMAS)
    relaciones = ", ".join(
        f"'{r}', (select jsonb_build_object('propietario', pg_get_userbyid(c.relowner), 'rls', c.relrowsecurity, "
        f"  'opciones', coalesce(array_to_string(c.reloptions, ','), ''), "
        f"  'publico', exists (select 1 from aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
        f"    where a.grantee = 0), "
        f"  'privilegios', (select coalesce(jsonb_object_agg(pg_get_userbyid(a.grantee), a.privs), '{{}}'::jsonb) "
        f"    from (select a.grantee, jsonb_agg(a.privilege_type order by a.privilege_type) as privs "
        f"            from aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
        f"           where a.grantee <> c.relowner and a.grantee <> 0 group by a.grantee) a)) "
        f"  from pg_class c where c.oid = to_regclass('public.{r}'))"
        for r in (S.TABLA,) + S.VISTAS)
    return (f"select jsonb_build_object('funciones', jsonb_build_object({funciones}), "
            f"'relaciones', jsonb_build_object({relaciones}), "
            f"'triggers', (select count(*) from pg_trigger where tgname in {S.en(S.TRIGGERS)}))::text")


def problemas_estado(e: dict) -> list[str]:
    """Todo solo para su propietario (DECISION DE PIO, 2026-12-23, M1 opcion A): ningun EXECUTE ni privilegio para
    nadie mas, tampoco para cf_lectura ni cf_cashflow_web."""
    problemas: list[str] = []
    propietarios = set()
    for firma, f in e["funciones"].items():
        if f is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        propietarios.add(f["propietario"])
        if not f["definer"]:
            problemas.append(f"SIN_SECURITY_DEFINER:{firma}")
        if f["publico"] or f["otros"] or any(f["execute"].values()):
            problemas.append(f"EXECUTE_NO_PERMITIDO:{firma}")
    for nombre, r in e["relaciones"].items():
        if r is None:
            problemas.append(f"RELACION_AUSENTE:{nombre}")
            continue
        propietarios.add(r["propietario"])
        if r["publico"] or r["privilegios"]:
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
        elif nombre == S.TABLA and not r["rls"]:
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
        elif nombre != S.TABLA and r["opciones"] != "security_invoker=true":
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
    if len(propietarios) > 1:
        problemas.append("OBJETOS_CON_VARIOS_PROPIETARIOS")
    if e["triggers"] != len(S.TRIGGERS):
        problemas.append(f"TRIGGERS_AUSENTES:{e['triggers']}")
    return problemas


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()
    sql = _sql()
    existe = f"select (to_regprocedure('public.{S.FIRMAS[0]}') is not null and to_regclass('public.{S.TABLA}') " \
             "is not null)::text"

    def leer(lector) -> dict:
        return {"estado": lector.json(sql), "conteos": lector.json(S.CONTEOS),
                "aplicacion_vacia": lector.json(f"select {S.APLICACION_VACIA}::text") if lector.json(existe) else False,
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
    problemas += problemas_estado(e)
    if datos["aplicacion_vacia"] is not True:
        problemas.append("APLICACION_DE_ABONOS_NO_VACIA")
    n_pre = previo.get("conteos") or {}
    for k in sorted(set(n) | set(n_pre)):
        if n.get(k) != n_pre.get(k):
            problemas.append(f"RECUENTO_DISTINTO_DEL_PREFLIGHT:{k}:{n_pre.get(k)}->{n.get(k)}")
    if n.get("promovidas_56"):
        problemas.append(f"ABONOS_PROMOVIDOS_POR_LA_56:{n.get('promovidas_56')}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "conteos": n, "conteos_preflight": n_pre, "estado": e, "aplicacion_vacia": datos["aplicacion_vacia"],
        "default_acl": datos["default_acl"], "huella_esquema": datos["huella_esquema"], "sql": sql,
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
