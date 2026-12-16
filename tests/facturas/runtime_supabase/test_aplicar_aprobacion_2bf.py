"""Protección de ``pruebas/auditoria_2bf/aplicar_aprobacion.py`` contra aplicar dos veces (incidente de la R18 del
2026-12-16, decisión de Pio). Sin conexión: cliente falso en memoria y Farmatic sustituido."""
from __future__ import annotations

import importlib.util
import json
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _modulo():
    spec = importlib.util.spec_from_file_location(f"aplicar_2bf_{uuid.uuid4().hex[:6]}",
                                                  ROOT / "pruebas/auditoria_2bf/aplicar_aprobacion.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class _Consulta:
    def __init__(self, filas):
        self.filas = filas

    def select(self, *_):
        return self

    def eq(self, columna, valor):
        self.filas = [f for f in self.filas if str(f.get(columna)) == str(valor)]
        return self

    def order(self, *_):
        return self

    def execute(self):
        return type("R", (), {"data": self.filas})()


class _Cliente:
    def __init__(self, aplicadas=()):
        self.tablas = {
            "cf_configuracion": [{"normalizacion_automatica": False, "conciliacion_automatica": False,
                                  "luna_habilitada": False, "farmacias_habilitadas": ["PIO"]}],
            "albaranes_aprobaciones": [{"id": 29, "farmacia": "PIO", "id_contador": 301172,
                                        "cambio": [{"campo": "id_proveedor", "anterior": "0143", "nuevo": "0002"}]}],
            "albaranes_aprobaciones_aplicadas": [{"aprobacion_id": a} for a in aplicadas],
        }
        self.rpcs = []

    def table(self, nombre):
        return _Consulta(list(self.tablas[nombre]))

    def rpc(self, nombre, params):
        self.rpcs.append(nombre)
        self.tablas["albaranes_aprobaciones_aplicadas"].append({"aprobacion_id": params["p_aprobacion_id"]})
        return type("Q", (), {"execute": lambda s: type("R", (), {"data": {"accion": "APLICADA"}})()})()


@pytest.fixture
def m(monkeypatch, tmp_path):
    modulo = _modulo()
    monkeypatch.setattr(modulo, "CARPETA_GUARDS", tmp_path / "guards")
    monkeypatch.setattr(modulo, "NOMBRE_FARMACIA", "PIO")
    monkeypatch.setattr(modulo, "_farmatic", lambda id_contador: {"id_contador": id_contador})
    monkeypatch.setattr(modulo.resync, "valores_rpc", lambda farmatic: {})
    return modulo


def _con_cliente(m, monkeypatch, cliente):
    monkeypatch.setattr(m, "obtener_cliente_supabase", lambda: cliente)
    return cliente


def test_dos_ordenes_pegadas_en_una_linea_fallan_con_uso_sin_conectar(m, tmp_path):
    pegadas = ["aplicar", "29", str(tmp_path / "aplicar_29.json.\\.venv\\Scripts\\python.exe"), "-B",
               "pruebas\\auditoria_2bf\\aplicar_aprobacion.py", "aplicar", "30", str(tmp_path / "aplicar_30.json")]
    with pytest.raises(SystemExit, match="USO"):
        m.argumentos(pegadas)
    assert list(tmp_path.iterdir()) == []


def test_salida_que_no_es_json_o_es_carpeta_no_vale(m, tmp_path):
    with pytest.raises(SystemExit, match="SALIDA_NO_VALIDA"):
        m.argumentos(["aplicar", "29", str(tmp_path / "python.exe")])
    (tmp_path / "aplicar_29.json").mkdir()
    with pytest.raises(SystemExit, match="SALIDA_NO_VALIDA"):
        m.argumentos(["aplicar", "29", str(tmp_path / "aplicar_29.json")])
    with pytest.raises(SystemExit, match="USO"):
        m.argumentos(["borrar", "29", str(tmp_path / "x.json")])


def test_repetir_con_otra_carpeta_de_salida_no_llama_otra_vez(m, monkeypatch, tmp_path):
    cliente = _con_cliente(m, monkeypatch, _Cliente())
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert m.main("aplicar", "29", tmp_path / "a" / "aplicar_29.json") == 0
    assert (tmp_path / "guards" / "PIO_aplicar_aprobacion_29.guard").exists()
    cliente.tablas["albaranes_aprobaciones_aplicadas"].clear()  # aunque la base no lo dijera, el guard fijo para
    with pytest.raises(SystemExit, match="GUARD_EXISTENTE"):
        m.main("aplicar", "29", tmp_path / "b" / "aplicar_29.json")
    assert cliente.rpcs == ["cf_aplicar_aprobacion_albaran"]
    assert json.loads((tmp_path / "b" / "aplicar_29.json").read_text(encoding="utf-8"))["resultado"] == \
        "NO_EJECUTADO_GUARD_EXISTENTE"


def test_aprobacion_ya_aplicada_en_la_base_no_se_envia(m, monkeypatch, tmp_path):
    cliente = _con_cliente(m, monkeypatch, _Cliente(aplicadas=(29,)))
    with pytest.raises(SystemExit, match="YA_APLICADA"):
        m.main("aplicar", "29", tmp_path / "aplicar_29.json")
    assert cliente.rpcs == [] and not (tmp_path / "guards").exists()
    assert json.loads((tmp_path / "aplicar_29.json").read_text(encoding="utf-8"))["resultado"] == \
        "NO_EJECUTADO_YA_APLICADA"


def test_guard_de_la_carpeta_de_salida_tambien_se_respeta(m, monkeypatch, tmp_path):
    cliente = _con_cliente(m, monkeypatch, _Cliente())
    (tmp_path / "aplicar_aprobacion_29.guard").write_text("anterior", encoding="utf-8")
    with pytest.raises(SystemExit, match="GUARD_EXISTENTE"):
        m.main("aplicar", "29", tmp_path / "aplicar_29.json")
    assert cliente.rpcs == []


def test_salida_que_no_se_puede_escribir_para_antes_de_la_rpc(m, monkeypatch, tmp_path):
    cliente = _con_cliente(m, monkeypatch, _Cliente())
    salida = tmp_path / "aplicar_29.json"
    original = Path.write_text

    def falla(self, *a, **k):
        if self == salida:
            raise PermissionError("denegado")
        return original(self, *a, **k)

    monkeypatch.setattr(Path, "write_text", falla)
    with pytest.raises(PermissionError):
        m.main("aplicar", "29", salida)
    assert cliente.rpcs == [] and not (tmp_path / "guards").exists()
