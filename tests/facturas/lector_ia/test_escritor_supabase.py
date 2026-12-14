"""Escritor del lector IA en Supabase (diseno B, paso 2; DECISIONES DE PIO del 2026-12-14), sin base de datos.

Las funciones de la 50 se simulan con un ``rpc`` en memoria; el ensayo con PostgreSQL 17 y el rol real esta en
``tests/facturas/runtime_supabase/test_integracion_pg17_50.py``. Datos inventados, sin personas."""
from __future__ import annotations

import json

import pytest

from src.facturas.lector_ia import escritor_supabase as e
from src.facturas.lector_ia import orquestador_staging as o

LEIDO = "2026-12-14T10:30:05+01:00"


def _factura(numero="T-1", resultado="AUTO_OK"):
    return {"numero": numero, "emisor_cif": "A00000000", "total_factura": "10.00",
            "validacion": {"resultado": resultado, "causas": [] if resultado == "AUTO_OK" else ["X:Y"]}}


def _lectura(salida, sha, *facturas):
    (salida / "lecturas").mkdir(parents=True, exist_ok=True)
    (salida / "lecturas" / f"{sha}.json").write_text(json.dumps({
        "sha256": sha, "ruta": "X\\a.pdf", "leido_at": LEIDO, "orquestador": "0.9.0", "prompt": "v3",
        "validadores": "2.6.0", "facturas": list(facturas)}), encoding="utf-8")


class RpcFalso:
    """Imita las dos funciones: idempotentes por clave, como en la 50."""

    def __init__(self):
        self.lecturas, self.confirmaciones, self.llamadas = {}, {}, []

    def __call__(self, sql, parametros):
        self.llamadas.append((sql, parametros))
        if sql == e.SQL_LECTURA:
            clave = parametros[:3]
            nueva = clave not in self.lecturas
            self.lecturas.setdefault(clave, (f"id-{len(self.lecturas)}", "h" * 64))
            return [(*self.lecturas[clave], nueva)]
        clave = (parametros[0], parametros[2], parametros[5])
        nueva = clave not in self.confirmaciones
        self.confirmaciones.setdefault(clave, parametros)
        return [(f"c-{len(self.confirmaciones)}", nueva)]


def test_lecturas_sin_rita_apartar_retirado_ni_numero(tmp_path):
    salida = tmp_path / "ia"
    a, b, c, d = "a" * 64, "b" * 64, "c" * 64, "d" * 64
    _lectura(salida, a, _factura("T-1"), _factura("", "REVISION"))
    _lectura(salida, b, _factura("T-2"))
    _lectura(salida, c, _factura("T-3"))
    _lectura(salida, d, _factura("T-4"))
    (salida / o.DESTINATARIOS).write_text(json.dumps({b: {"decision": "RITA", "fecha": "2026-12-11"},
                                                      c: {"decision": "APARTAR", "fecha": "2026-12-11"}}),
                                          encoding="utf-8")
    (salida / "indice.json").write_text(json.dumps({d: {"estado": "LEIDO", o.MARCA_RETIRADO: True}}),
                                        encoding="utf-8")
    filas, omitidas = e.lecturas_a_registrar(salida)
    assert [f["parametros"][1] for f in filas] == ["T-1"]
    assert omitidas == {"SIN_NUMERO": 1, "RITA": 1, "APARTAR": 1, "PDF_RETIRADO": 1}
    sha, numero, leido, lectura, *_versiones, resultado, causas = filas[0]["parametros"]
    assert (sha, leido, resultado, causas) == (a, LEIDO, "AUTO_OK", [])
    assert json.loads(lectura) == _factura("T-1")  # la factura saneada tal como esta en el staging


def test_sincronizar_registra_lecturas_y_marcas_y_repetir_no_anade(tmp_path):
    salida = tmp_path / "ia"
    sha = "a" * 64
    _lectura(salida, sha, _factura("T-1"), _factura("T-2", "REVISION"))
    clave = o.clave_lectura(sha, "T-1", LEIDO)
    (salida / o.CONFIRMACIONES).write_text(json.dumps({
        clave: {"valor": "SI", "registrado": "2026-12-14T11:00:00+01:00"},
        o.clave_lectura("f" * 64, "T-9", LEIDO): {"valor": "SI", "registrado": "2026-12-14T11:00:00+01:00"}}),
        encoding="utf-8")
    rpc = RpcFalso()
    r = e.sincronizar(salida, rpc, "CARGA_INICIAL")
    assert (r["estado"], r["lecturas_nuevas"], r["confirmaciones_nuevas"], r["marcas_sin_lectura_registrada"]) == \
        ("OK", 2, 1, 1)
    [(sql, parametros)] = [x for x in rpc.llamadas if x[0] == e.SQL_CONFIRMACION]
    assert parametros == ("id-0", "h" * 64, "SI", None, "CARGA_INICIAL", "2026-12-14T11:00:00+01:00")
    r = e.sincronizar(salida, rpc)
    assert (r["lecturas_nuevas"], r["lecturas_existentes"], r["confirmaciones_nuevas"],
            r["confirmaciones_existentes"]) == (0, 2, 0, 1)


def test_un_no_lleva_el_comentario_de_pio_o_el_motivo_por_defecto(tmp_path):
    salida = tmp_path / "ia"
    sha = "a" * 64
    _lectura(salida, sha, _factura("T-1"), _factura("T-2"))
    k1, k2 = o.clave_lectura(sha, "T-1", LEIDO), o.clave_lectura(sha, "T-2", LEIDO)
    (salida / o.CONFIRMACIONES).write_text(json.dumps({
        k1: {"valor": "NO", "registrado": "2026-12-14T11:00:00+01:00"},
        k2: {"valor": "NO", "registrado": "2026-12-14T11:00:00+01:00"}}), encoding="utf-8")
    (salida / o.COMENTARIOS).write_text(json.dumps({k1: {"texto": "fecha mal leida",
                                                         "registrado": "2026-12-14T11:00:00+01:00"}}),
                                        encoding="utf-8")
    rpc = RpcFalso()
    assert e.sincronizar(salida, rpc)["estado"] == "OK"
    motivos = sorted(p[3] for s, p in rpc.llamadas if s == e.SQL_CONFIRMACION)
    assert motivos == [e.MOTIVO_NO_SIN_COMENTARIO, "fecha mal leida"]


def test_un_error_para_la_sincronizacion(tmp_path):
    salida = tmp_path / "ia"
    _lectura(salida, "a" * 64, _factura("T-1"), _factura("T-2"))

    def rpc(sql, parametros):
        raise RuntimeError("LECTURA_IA_DISTINTA\nCONTEXT: detalle")

    r = e.sincronizar(salida, rpc)
    assert (r["estado"], r["error"]) == ("ERROR", "RuntimeError: LECTURA_IA_DISTINTA")


def test_origen_cerrado(tmp_path):
    with pytest.raises(ValueError, match="ORIGEN_NO_PERMITIDO"):
        e.sincronizar(tmp_path, RpcFalso(), "WEB")


def test_sin_la_variable_no_conecta(tmp_path):
    assert e.escritor_produccion(tmp_path, {"PATH": "x"}) == {"version": e.VERSION, "estado": "NO_CONFIGURADO"}


def test_el_resumen_no_lleva_datos_de_la_factura(tmp_path):
    salida = tmp_path / "ia"
    _lectura(salida, "a" * 64, {**_factura("T-1"), "emisor_nombre": "NOMBRE QUE NO DEBE SALIR"})
    r = e.sincronizar(salida, RpcFalso())
    assert "NOMBRE QUE NO DEBE SALIR" not in json.dumps(r) and "T-1" not in json.dumps(r)
