"""READ_ONLY: vencimientos de PIO para el banco F1 en sombra, leidos de la base con el rol ``cf_lectura`` (migracion 29:
solo SELECT, transacciones de solo lectura por defecto, RLS por farmacias habilitadas). DECISIONES DE PIO 2026-12-19:
F1-4 (conexion propia de solo lectura cifrada con DPAPI) y cf_lectura con su contrasena de siempre (la web no se toca).

- La URL llega solo en ``CONTROLFARMACIAS_BANCO_DB_URL``, que pone ``ejecutar_banco_f1.ps1`` para su proceso tras
  descifrar el fichero DPAPI (nunca en claro en un fichero ni como variable de usuario o de sistema). No se imprime.
- Destino demostrado antes de conectar: el proyecto de produccion con el usuario cf_lectura (directo) o
  cf_lectura.<ref> (pooler); si no, DESTINO_O_ROL_NO_DEMOSTRADO sin conectar.
- Una transaccion REPEATABLE READ de solo lectura; comprueba ``current_user`` = cf_lectura y
  ``transaction_read_only`` = on antes de leer; un solo SELECT; rollback siempre. Ninguna RPC, ningun DML.
- Lee todas las facturas de PIO con vencimiento (sea cual sea su estado, D52-3); el filtro por farmacia va en la
  consulta ademas de la RLS. Vencimientos sin fecha, sin importe o sin numero de factura no se pueden casar: se cuentan
  aparte (``incompletos``) y F1 da ATENCIÓN.
- (1.2.0) Los vencimientos de una liquidacion de intereses del capital social de Fedefarma (marca de servicio de la 48
  con el concepto S4 y CIF de Fedefarma) salen con ``fuera_del_banco = S4_CAPITAL_SOCIAL`` (no pasan por el banco).
- Los errores no llevan la contrasena aunque el driver repitiera la URL.

``python -m src.banco.vencimientos_bd --probar``: conecta, comprueba rol y solo lectura, cuenta los vencimientos y
cierra (lo usa ``pruebas/banco/crear_conexion_banco.ps1`` antes de guardar el fichero). ``--puerta``: solo la puerta
git (arbol limpio y HEAD ya subido al main del remoto).
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import unquote, urlparse

from src.banco.emparejamiento import Vencimiento
# Modulos importados: src/facturas/certificacion/maestro_emisores.py (normalizar_cif) y, en _puerta_real,
# src/facturas/runtime_supabase/puerta_git.py (puerta).
from src.facturas.certificacion.maestro_emisores import normalizar_cif

ROOT = Path(__file__).resolve().parents[2]
PROJECT_REF = "vklaiuytvegkelgyspxc"
ROL = "cf_lectura"
VARIABLE_DSN = "CONTROLFARMACIAS_BANCO_DB_URL"
APLICACION = "cf_banco_f1_readonly"

SQL_CONTROL = "select current_user::text, current_setting('transaction_read_only')"
# 1.2.0 (S4 de Fedefarma, DECISION DE PIO 2026-12-20): la sexta columna dice si la factura lleva la marca de servicio
# (migracion 48, regla FACTURA DE SERVICIO) con el concepto S4 de intereses del capital social. Solo cuenta con el CIF de Fedefarma.
# La 48 valida y guarda la marca entera en datos_extraidos.servicio, con conceptos como lista de codigos por linea:
# sql/migrations/48_cf_factura_servicio_sin_conciliacion.sql (v_marca := p_factura->'servicio'; conceptos array).
S4_CONCEPTO = "S4_INTERESES_CAPITAL_SOCIAL"
CIF_FEDEFARMA = "F08173395"
S4_MOTIVO = "S4_CAPITAL_SOCIAL"
SQL_VENCIMIENTOS = (
    "select fv.id::text, f.numero_factura, f.proveedor_cif, fv.fecha_vencimiento, fv.importe, "
    "coalesce(jsonb_typeof(f.datos_extraidos #> '{servicio,conceptos}') = 'array' "
    f"and (f.datos_extraidos #> '{{servicio,conceptos}}') ? '{S4_CONCEPTO}', false) "
    "from public.facturas_vencimientos fv join public.facturas f on f.id = fv.factura_id "
    "where f.farmacia = 'PIO' order by fv.fecha_vencimiento nulls last, fv.id")


class LecturaError(RuntimeError):
    """Fallo cerrado de la lectura: el mensaje es un codigo sin datos ni contrasena."""


def destino_demostrado(dsn: str) -> None:
    u = urlparse(dsn or "")
    usuario, host = unquote(u.username or ""), u.hostname or ""
    directo = host == f"db.{PROJECT_REF}.supabase.co" and usuario == ROL
    pooler = host.endswith(".pooler.supabase.com") and usuario == f"{ROL}.{PROJECT_REF}"
    if not (directo or pooler):
        raise LecturaError("DESTINO_O_ROL_NO_DEMOSTRADO")


def error_sin_clave(exc: Exception, dsn: str) -> str:
    texto = str(exc).splitlines()[0] if str(exc) else ""
    try:
        clave = urlparse(dsn).password or ""
    except ValueError:
        clave = ""
    for secreto in sorted({clave, unquote(clave)} - {""}, key=len, reverse=True):
        texto = texto.replace(secreto, "***")
    return f"{type(exc).__name__}: {texto[:200]}"


def leer(conn) -> tuple[list[Vencimiento], dict]:
    """Lee los vencimientos de PIO por ``conn`` (ya abierta) y la cierra siempre. Devuelve (vencimientos, resumen)."""
    try:
        conn.set_session(isolation_level="REPEATABLE READ", readonly=True, autocommit=False)
        with conn.cursor() as cur:
            cur.execute(SQL_CONTROL)
            usuario, solo_lectura = cur.fetchone()
            if usuario != ROL:
                raise LecturaError("USUARIO_NO_ES_CF_LECTURA")
            if solo_lectura != "on":
                raise LecturaError("TRANSACCION_NO_ES_DE_SOLO_LECTURA")
            cur.execute(SQL_VENCIMIENTOS)
            filas = cur.fetchall()
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()
    vencs, incompletos, sin_cif, s4 = [], 0, 0, 0
    for id_, numero, cif, fecha, importe, marca_s4 in filas:
        if fecha is None or importe is None or not numero:
            incompletos += 1
            continue
        cif = normalizar_cif(cif) if cif else ""
        sin_cif += not cif
        fuera = S4_MOTIVO if marca_s4 is True and cif == CIF_FEDEFARMA else None
        s4 += fuera is not None
        vencs.append(Vencimiento(str(id_), str(numero), cif, fecha if isinstance(fecha, date) else
                                 date.fromisoformat(str(fecha)), Decimal(str(importe)).quantize(Decimal("0.01")),
                                 fuera))
    return vencs, {"origen": "BASE", "rol": ROL, "leidos": len(filas), "vencimientos": len(vencs),
                   "incompletos": incompletos, "sin_cif": sin_cif, "s4_capital_social": s4}


def _conectar_real(dsn: str):
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    return psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name=APLICACION)


def desde_entorno(entorno: Mapping[str, str] = os.environ,
                  conectar: Callable[[str], Any] = _conectar_real) -> tuple[list[Vencimiento], dict]:
    """La lectura de la tarea: sin la variable, NO_CONFIGURADO sin conectar; destino no demostrado, sin conectar."""
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        raise LecturaError("CONEXION_NO_CONFIGURADA")
    destino_demostrado(dsn)
    try:
        conn = conectar(dsn)
    except Exception as exc:
        raise LecturaError("CONEXION_FALLIDA: " + error_sin_clave(exc, dsn)) from None
    try:
        return leer(conn)
    except LecturaError:
        raise
    except Exception as exc:
        raise LecturaError("LECTURA_FALLIDA: " + error_sin_clave(exc, dsn)) from None


def _puerta_real() -> tuple[str | None, list[str]]:
    from src.facturas.runtime_supabase.puerta_git import puerta

    head, fallos, _estado = puerta(ROOT)
    return head, fallos


def main(argv: list[str] | None = None, entorno: Mapping[str, str] = os.environ,
         conectar: Callable[[str], Any] = _conectar_real,
         puerta_git: Callable[[], tuple[str | None, list[str]]] = _puerta_real) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--puerta"]:
        head, fallos = puerta_git()
        if fallos or not head:
            print("PUERTA_GIT:" + ";".join(fallos or ["SIN_HEAD"]))
            return 2
        print(f"PUERTA_GIT_OK {head}")
        return 0
    if argv != ["--probar"]:
        print(__doc__)
        return 2
    try:
        _, resumen = desde_entorno(entorno, conectar)
    except LecturaError as exc:
        print(json.dumps({"estado": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"estado": "OK", **resumen}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
