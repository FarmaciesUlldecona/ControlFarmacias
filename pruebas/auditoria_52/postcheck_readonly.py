"""Migracion 52 (promocion de lecturas IA confirmadas por Pio): postcheck ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo; sin Farmatic):
  python -B pruebas/auditoria_52/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de esta misma ventana (fuera del repositorio).

Patron de pruebas/auditoria_54/postcheck_readonly.py (puerta del 2AT: sesion READ_ONLY REPEATABLE READ, solo
SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC). Comprueba (``POSTCHECK_OK`` o
``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 52 = el del preflight;
- funciones: las siete presentes, del mismo propietario, solo la RPC con security definer, y sin EXECUTE para PUBLIC
  ni para anon, authenticated, cf_lectura, cf_lector_ia ni cf_cashflow_web;
- CHECK de estados con PENDIENTE_REGLA_CONCILIACION y el reintento manual que la rechaza;
- los espejos en sus ejemplos (sql_52.CASOS);
- recuentos identicos a los del preflight (la 52 no cambia datos) y ninguna factura en el estado nuevo;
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


pre = _cargar("preflight_m52", "preflight_readonly.py")
S = pre.S


def _sql() -> str:
    funciones = ", ".join(
        f"'{f}', (select jsonb_build_object('definer', p.prosecdef, 'propietario', pg_get_userbyid(p.proowner), "
        f"  'publico', exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"    where a.grantee = 0), "
        f"  'execute', (select coalesce(jsonb_object_agg(r, has_function_privilege(r, p.oid, 'EXECUTE')), '{{}}'::jsonb) "
        f"    from unnest(array[{', '.join(repr(r) for r in S.SIN_EXECUTE)}]::text[]) r "
        f"    where exists (select 1 from pg_roles where rolname = r))) "
        f"  from pg_proc p where p.oid = to_regprocedure('public.{f}'))"
        for f in S.FIRMAS)
    return (
        "select jsonb_build_object("
        f"'funciones', jsonb_build_object({funciones}),"
        f"'check_estados', (select pg_get_constraintdef(oid) from pg_constraint "
        f"  where conrelid = 'public.facturas'::regclass and conname = '{S.RESTRICCION}'),"
        f"'reintento_con_marca_52', coalesce((select prosrc like '%{S.MARCA_REINTENTO}%' from pg_proc "
        f"  where oid = to_regprocedure('public.{S.REINTENTO}(uuid,text)')), false)"
        ")::text")


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()
    sql = _sql()
    existe = f"select (to_regprocedure('public.{S.FIRMAS[-1]}') is not null and " \
             f"to_regprocedure('public.cf_ia_sentido(jsonb)') is not null)::text"

    def leer(lector) -> dict:
        return {"estado": lector.json(sql), "conteos": lector.json(S.CONTEOS),
                "casos": lector.json(f"select ({S.casos_sql()})::text") if lector.json(existe) else False,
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
    propietarios = set()
    for firma, f in e["funciones"].items():
        if f is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        propietarios.add(f["propietario"])
        if f["definer"] != firma.startswith(S.RPC):
            problemas.append(f"SECURITY_DEFINER_INESPERADO:{firma}")
        if f["publico"] or any(f["execute"].values()):
            problemas.append(f"EXECUTE_NO_PERMITIDO:{firma}")
    if len(propietarios) > 1:
        problemas.append("FUNCIONES_CON_VARIOS_PROPIETARIOS")
    if e["check_estados"] != S.restriccion_def(S.ESTADOS_52):
        problemas.append("CHECK_DE_ESTADOS_DISTINTO")
    if not e["reintento_con_marca_52"]:
        problemas.append("REINTENTO_SIN_LA_52")
    if datos["casos"] is not True:
        problemas.append("ESPEJOS_DISTINTOS_EN_SUS_EJEMPLOS")
    n_pre = previo.get("conteos") or {}
    for k in sorted(set(n) | set(n_pre)):
        if n.get(k) != n_pre.get(k):
            problemas.append(f"RECUENTO_DISTINTO_DEL_PREFLIGHT:{k}:{n_pre.get(k)}->{n.get(k)}")
    if n.get("en_estado_52"):
        problemas.append(f"FACTURAS_EN_ESTADO_52:{n.get('en_estado_52')}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "conteos": n, "conteos_preflight": n_pre, "estado": e, "casos": datos["casos"],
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
