"""Escritura del banco F2 (migracion 55, D55-1): una llamada a ``cf_banco_registrar_ejecucion(jsonb)`` con el rol
``cf_banco``, que solo tiene EXECUTE de esa RPC (security definer, solo insercion, detras del flag banco_f2_escritura).

- La URL llega solo en ``CONTROLFARMACIAS_BANCO_F2_DB_URL``, que pone ``ejecutar_banco_f1.ps1`` para su proceso tras
  descifrar ``C:\\ControlFarmacias\\credenciales\\banco_f2_db_url.dpapi`` (lo crea Pio; nunca en claro en un fichero ni
  como variable de usuario o de sistema). Sin la variable, el F1 no escribe (sombra, sin ATENCION). No se imprime.
- Destino demostrado antes de conectar: el proyecto de produccion con el usuario cf_banco (directo) o
  cf_banco.<ref> (pooler); si no, DESTINO_O_ROL_NO_DEMOSTRADO sin conectar.
- Comprueba ``current_user`` = cf_banco, una sola sentencia (la RPC) y commit; cualquier error, rollback. La RPC falla
  cerrada y no escribe nada ante cualquier incoherencia; con el flag apagado responde FLAG_APAGADO.
- Del error solo sale el codigo de la RPC (``[A-Z0-9_:]``, p. ej. ``MOVIMIENTO_CIF_NO_COINCIDE:<clase>``) o el
  SQLSTATE: nunca el texto del driver, que podria repetir la URL o datos.

``python -m src.banco.escritura_bd --probar`` (para ``pruebas/banco/crear_conexion_banco_f2.ps1``, antes de guardar el
fichero DPAPI; orden de Pio del 2026-12-31): conecta con la variable, en una transaccion de SOLO LECTURA comprueba
``current_user`` = cf_banco y que tiene EXECUTE de la RPC (la 55 aplicada), y cierra con rollback. No llama a la RPC
ni escribe nada.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
PROJECT_REF = "vklaiuytvegkelgyspxc"
ROL = "cf_banco"
VARIABLE_DSN = "CONTROLFARMACIAS_BANCO_F2_DB_URL"
APLICACION = "cf_banco_f2_escritura"
SQL_CONTROL = "select current_user::text"
SQL_RPC = "select public.cf_banco_registrar_ejecucion(%s::jsonb)"
CODIGO = re.compile(r"^[A-Z0-9_:]{1,120}$")
FLAG_APAGADO = "FLAG_APAGADO"


class EscrituraError(RuntimeError):
    """El mensaje es un codigo sin datos ni contrasena."""


def configurada(entorno: Mapping[str, str] = os.environ) -> bool:
    return bool(entorno.get(VARIABLE_DSN))


def destino_demostrado(dsn: str) -> None:
    u = urlparse(dsn or "")
    usuario, host = unquote(u.username or ""), u.hostname or ""
    directo = host == f"db.{PROJECT_REF}.supabase.co" and usuario == ROL
    pooler = host.endswith(".pooler.supabase.com") and usuario == f"{ROL}.{PROJECT_REF}"
    if not (directo or pooler):
        raise EscrituraError("DESTINO_O_ROL_NO_DEMOSTRADO")


def codigo_de_error(exc: Exception) -> str:
    """El mensaje de la RPC si es un codigo; si no, el SQLSTATE o la clase de la excepcion."""
    diag = getattr(exc, "diag", None)
    primario = (getattr(diag, "message_primary", None) or "").strip()
    if CODIGO.match(primario):
        return primario
    estado = getattr(exc, "pgcode", None)
    return f"SQLSTATE_{estado}" if estado and re.fullmatch(r"[0-9A-Z]{5}", estado) else type(exc).__name__


def registrar(conn, payload: dict) -> dict:
    """Llama a la RPC por ``conn`` (ya abierta) y la cierra siempre. Devuelve el resumen de la RPC."""
    try:
        conn.set_session(autocommit=False)
        with conn.cursor() as cur:
            cur.execute(SQL_CONTROL)
            if cur.fetchone()[0] != ROL:
                raise EscrituraError("USUARIO_NO_ES_CF_BANCO")
            cur.execute(SQL_RPC, (json.dumps(payload, ensure_ascii=False),))
            resumen = cur.fetchone()[0]
        conn.commit()
    except EscrituraError:
        conn.rollback()
        raise
    except Exception as exc:
        try:
            conn.rollback()
        finally:
            raise EscrituraError(codigo_de_error(exc)) from None
    finally:
        conn.close()
    if not isinstance(resumen, dict):
        resumen = json.loads(resumen)
    return resumen


def _conectar_real(dsn: str):
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    return psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name=APLICACION)


def _abrir(entorno: Mapping[str, str], conectar: Callable[[str], Any]):
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        raise EscrituraError("CONEXION_NO_CONFIGURADA")
    destino_demostrado(dsn)
    try:
        return conectar(dsn)
    except Exception as exc:
        raise EscrituraError("CONEXION_FALLIDA:" + codigo_de_error(exc)) from None


def desde_entorno(payload: dict, entorno: Mapping[str, str] = os.environ,
                  conectar: Callable[[str], Any] = _conectar_real) -> dict:
    return registrar(_abrir(entorno, conectar), payload)


SQL_PUEDE_EJECUTAR = ("select has_function_privilege(current_user, "
                      "'public.cf_banco_registrar_ejecucion(jsonb)', 'execute')")


def probar(conn) -> dict:
    """Solo lectura: rol cf_banco y EXECUTE de la RPC (sin llamarla); rollback y cierre siempre."""
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor() as cur:
            cur.execute(SQL_CONTROL)
            if cur.fetchone()[0] != ROL:
                raise EscrituraError("USUARIO_NO_ES_CF_BANCO")
            cur.execute(SQL_PUEDE_EJECUTAR)
            if cur.fetchone()[0] is not True:
                raise EscrituraError("SIN_EXECUTE_DE_LA_RPC")
    except EscrituraError:
        raise
    except Exception as exc:
        raise EscrituraError(codigo_de_error(exc)) from None
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()
    return {"rol": ROL, "rpc": True}


def main(argv: list[str] | None = None, entorno: Mapping[str, str] = os.environ,
         conectar: Callable[[str], Any] = _conectar_real) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["--probar"]:
        print(__doc__)
        return 2
    try:
        resumen = probar(_abrir(entorno, conectar))
    except EscrituraError as exc:
        print(json.dumps({"estado": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"estado": "OK", **resumen}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
