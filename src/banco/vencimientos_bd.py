"""READ_ONLY: vencimientos de PIO para el banco F1 en sombra, leidos de la base con el rol ``cf_lectura`` (migracion 29:
solo SELECT, transacciones de solo lectura por defecto, RLS por farmacias habilitadas). DECISIONES DE PIO 2026-12-19:
F1-4 (conexion propia de solo lectura cifrada con DPAPI) y cf_lectura con su contrasena de siempre (la web no se toca).

- La URL llega solo en ``CONTROLFARMACIAS_BANCO_DB_URL``, que pone ``ejecutar_banco_f1.ps1`` para su proceso tras
  descifrar el fichero DPAPI (nunca en claro en un fichero ni como variable de usuario o de sistema). No se imprime.
- Destino demostrado antes de conectar: el proyecto de produccion con el usuario cf_lectura (directo) o
  cf_lectura.<ref> (pooler); si no, DESTINO_O_ROL_NO_DEMOSTRADO sin conectar.
- Una transaccion REPEATABLE READ de solo lectura; comprueba ``current_user`` = cf_lectura y
  ``transaction_read_only`` = on antes de leer; solo SELECT; rollback siempre. Ninguna RPC, ningun DML.
- (1.4.0, migracion 55) Lee ``cf_vencimientos_con_abonos`` (vencimientos con su clave (factura_id, orden) y los abonos
  de Dermofarm aplicados) y, si la 55 esta en la base, las casaciones firmes no anuladas (sus vencimientos no se vuelven
  a casar). Un estado de aplicacion desconocido lo rechaza ``src.banco.f2`` (fallo cerrado).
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

from dataclasses import dataclass

from src.banco.emparejamiento import Vencimiento
from src.banco.extracto import dinero
from src.banco.f2 import Abono, Firme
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
# 1.4.0 (migracion 55, DISENO_55_F2 §4.1): los vencimientos salen de cf_vencimientos_con_abonos (la 57 la da a
# cf_lectura): las filas VENCIMIENTO son las de facturas_vencimientos y las APLICACION_ABONO, cada abono de Dermofarm
# aplicado (CALCULADA, NETO_NEGATIVO o FIJADA) en el dia de su cargo. La clave del vencimiento es (factura_id, orden).
SQL_VENCIMIENTOS = (
    "select v.origen, v.factura_id::text, v.orden, f.numero_factura, f.proveedor_cif, v.fecha_vencimiento, v.importe, "
    "v.estado_aplicacion, v.facturas_destino, "
    "coalesce(jsonb_typeof(f.datos_extraidos #> '{servicio,conceptos}') = 'array' "
    f"and (f.datos_extraidos #> '{{servicio,conceptos}}') ? '{S4_CONCEPTO}', false) "
    "from public.cf_vencimientos_con_abonos v join public.facturas f on f.id = v.factura_id "
    "where f.farmacia = 'PIO' order by v.fecha_vencimiento nulls last, v.factura_id, v.orden")
# La 55 en la base: hasta la ventana no esta (sombra) y no hay casaciones firmes.
SQL_55_PRESENTE = "select to_regclass('public.cf_banco_casaciones') is not null"
# Casaciones firmes (no anuladas) de PIO: el cargo (clave del registro) y sus lineas VENCIMIENTO.
SQL_FIRMES = (
    "select c.id, m.fecha, m.fecha_valor, m.importe, m.saldo, c.paso, l.factura_id::text, l.vencimiento_orden "
    "from public.cf_banco_casaciones c join public.cf_banco_movimientos m on m.id = c.movimiento_id "
    "join public.cf_banco_casacion_lineas l on l.casacion_id = c.id and l.tipo = 'VENCIMIENTO' "
    "where c.cuenta = 'PIO' and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id) "
    "order by c.id, l.factura_id, l.vencimiento_orden")
ORIGENES = frozenset({"VENCIMIENTO", "APLICACION_ABONO"})


class LecturaError(RuntimeError):
    """Fallo cerrado de la lectura: el mensaje es un codigo sin datos ni contrasena."""


@dataclass(frozen=True)
class Lectura:
    """1.4.0: vencimientos de PIO (todos, con su clave), abonos aplicados, casaciones firmes y resumen."""
    vencimientos: list[Vencimiento]
    abonos: list[Abono]
    firmes: list[Firme]
    resumen: dict

    def __iter__(self):  # (vencimientos, resumen), como en 1.3.0
        return iter((self.vencimientos, self.resumen))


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


def _fecha(valor) -> date | None:
    if valor is None:
        return None
    return valor if isinstance(valor, date) else date.fromisoformat(str(valor))


def clave_vencimiento(factura_id: str, orden: int) -> str:
    return f"{factura_id}#{orden}"


def leer(conn) -> Lectura:
    """Lee por ``conn`` (ya abierta) en una sola transaccion de solo lectura y la cierra siempre.

    Vencimientos sin fecha o sin importe no se pueden casar: se cuentan aparte (``incompletos``, ATENCION en F1); la 55
    tampoco los pide en la foto. Sin numero de factura si entran (1.4.0: la foto de la 55 pide todos los que tienen
    fecha e importe) y se cuentan en ``sin_numero``. Una fila de origen o estado desconocido: fallo cerrado."""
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
            cur.execute(SQL_55_PRESENTE)
            con_55 = cur.fetchone()[0] is True
            filas_firmes = []
            if con_55:
                cur.execute(SQL_FIRMES)
                filas_firmes = cur.fetchall()
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()
    vencs, abonos, incompletos, sin_numero, sin_cif, s4 = [], [], 0, 0, 0, 0
    for origen, factura_id, orden, numero, cif, fecha, importe, estado_ap, destino, marca_s4 in filas:
        if origen not in ORIGENES:
            raise LecturaError("ORIGEN_DESCONOCIDO")
        if origen == "APLICACION_ABONO":
            if not isinstance(destino, list) or any(not isinstance(d, dict) or not d.get("factura_id") for d in destino):
                raise LecturaError("FACTURAS_DESTINO_NO_VALIDAS")
            abonos.append(Abono(str(factura_id), str(numero or ""), _fecha(fecha),
                                dinero(importe) if importe is not None else Decimal("0.00"), str(estado_ap),
                                tuple(str(d["factura_id"]) for d in destino)))
            continue
        if fecha is None or importe is None or orden is None:
            incompletos += 1
            continue
        sin_numero += not numero
        cif = normalizar_cif(cif) if cif else ""
        sin_cif += not cif
        fuera = S4_MOTIVO if marca_s4 is True and cif == CIF_FEDEFARMA else None
        s4 += fuera is not None
        vencs.append(Vencimiento(clave_vencimiento(str(factura_id), int(orden)), str(numero or ""), cif, _fecha(fecha),
                                 dinero(importe), fuera, str(factura_id), int(orden)))
    if len({v.id for v in vencs}) != len(vencs):
        raise LecturaError("VENCIMIENTO_CLAVE_REPETIDA")
    por_casacion: dict[int, list] = {}
    for cas_id, f, fv, imp, saldo, paso, factura_id, orden in filas_firmes:
        por_casacion.setdefault(int(cas_id), []).append((f, fv, imp, saldo, paso, str(factura_id), int(orden)))
    firmes = [Firme(cas_id, (_fecha(ls[0][0]).isoformat(), _fecha(ls[0][1]).isoformat(), str(dinero(ls[0][2])),
                             str(dinero(ls[0][3]))), tuple((x[5], x[6]) for x in ls), str(ls[0][4]))
              for cas_id, ls in sorted(por_casacion.items())]
    return Lectura(vencs, abonos, firmes, {
        "origen": "BASE", "rol": ROL, "leidos": len(filas), "vencimientos": len(vencs), "incompletos": incompletos,
        "sin_numero": sin_numero, "sin_cif": sin_cif, "s4_capital_social": s4, "abonos_aplicados": len(abonos),
        "migracion_55": con_55, "casaciones_firmes": len(firmes)})


def _conectar_real(dsn: str):
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    return psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name=APLICACION)


def desde_entorno(entorno: Mapping[str, str] = os.environ,
                  conectar: Callable[[str], Any] = _conectar_real) -> Lectura:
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
