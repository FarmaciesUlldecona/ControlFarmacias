"""hefame-local 1.3.0 registrado en sombra, como suavinex-local 1.1.0 (FACTURAS-0, orden de Pio del 2026-11-28): el
registro lo elige por contenido, el puente de sombra lo compara sin errores y sin aplicar la salida local, y no tiene
autoridad productiva (ni local ni en el compositor automatico). El maestro de emisores lo marca SOMBRA."""
from __future__ import annotations

import dataclasses
from pathlib import Path

from src.facturas.certificacion.maestro_emisores import SOMBRA, emisor
from src.facturas.motor_local.adaptadores.hefame import AdaptadorHefame
from src.facturas.motor_local.adaptadores.registro import REGISTRO_ADAPTADORES_LOCALES, entrada_por_adapter_id
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.motor_local.catalogo import ProveedorLocal
from src.facturas.motor_local.configuracion import ConfiguracionShadow
from src.facturas.motor_local.shadow import ejecutar_shadow_local_sobre_resultado
from src.facturas.runtime_supabase.compositor_automatico import autoridad_automatica_habilitada

PDF_HEFAME = Path(__file__).resolve().parents[3] / "pruebas/facturas/documentos/2o_gold_standard/HEFAME VTO 5.8.26 PIO.pdf"


class _Destino:
    def __init__(self):
        self.eventos = []

    def registrar(self, evento):
        self.eventos.append(evento)


def test_registrado_en_sombra_sin_autoridad():
    assert (AdaptadorHefame.id, AdaptadorHefame.version) == ("hefame-local", "1.3.0")
    entrada = entrada_por_adapter_id("hefame-local")
    assert entrada is not None and entrada.clase is AdaptadorHefame and entrada.shadow_habilitable
    assert [e.adapter_id for e in REGISTRO_ADAPTADORES_LOCALES if e.proveedor is ProveedorLocal.HEFAME] == \
        ["hefame-local"]
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())
    assert not autoridad_automatica_habilitada("hefame-local", "1.3.0")
    assert (emisor("F30004444").lector, emisor("F30004444").version, emisor("F30004444").estado) == \
        ("hefame-local", "1.3.0", SOMBRA)


def test_el_puente_de_sombra_compara_hefame_sin_errores_y_sin_aplicar_la_salida_local():
    destino = _Destino()
    configuracion = dataclasses.replace(ConfiguracionShadow.desde_entorno(), habilitado=True)
    oficial = object()
    devuelto = ejecutar_shadow_local_sobre_resultado(oficial, PDF_HEFAME, configuracion=configuracion,
                                                     observabilidad=destino)
    assert devuelto is oficial
    [evento] = destino.eventos
    assert evento["tipo"] == "SHADOW_LOCAL_RESULTADO", evento.get("excepcion")
    assert (evento["adaptador"], evento["version_adaptador"]) == ("hefame-local", "1.3.0")
    assert evento["salida_local_aplicada"] is False
    contrato = evento["contrato_bridge"]
    assert (contrato["estado_shadow"], contrato["estado_autoridad"]) == ("SHADOW_HABILITADO", "AUTORIDAD_PRODUCTIVA_OFF")
    assert evento["comparacion"]["albaranes_local"] > 0
