"""Compositor productivo de la ruta AUTOMATICA (Hito AUTO-A, decision D1 de Pio, 2026-11-12).

Autoridad de extraccion SOLO para Alliance, Cofares y Fedefarma (``fedefarma-local`` 1.3.2 desde el 2026-12-11,
DECISIONES DE PIO: N1 y F2 (a), sin documentos con facturas de servicio), y SOLO en su version certificada: Cofares ``cofares-local`` 2.2.2
desde el 2026-12-10 (antes 2.2.1 desde el 2026-12-09; DECISIONES DE PIO); Alliance (``alliance-local`` 1.3.5 desde el
2026-12-07, DECISION DE PIO del 2026-12-04: DIRECTO en ABONOS = abono sin albaran, banco de 183 con 183 en el contrato y
183 en literalidad, solo cambia 08014334; antes 1.3.4 desde el 2026-12-02, DECISION DE PIO: tipos de pedido no certificados de la 1.3.3, banco de 179 con 179 en el contrato y 179 en
literalidad el 2026-11-30, y de 183 con 182 en el contrato y 183 en literalidad el 2026-12-02; antes 1.3.3 desde el 2026-11-30, DECISION DE PIO: PACTO COMERCIAL y RAPPEL MENSUAL del resumen fiscal,
banco de 179 con 172 en el contrato, ``estrategia_facturas/alliance_133/INFORME_ALLIANCE_133.md``; antes 1.3.2, con el puente
multifactura certificado; DECISION DE PIO, 2026-11-14: R10 ampliada con "ENCARGO", banco Alliance 1.3.0 frente a
1.3.1 sin otras diferencias; DECISION DE PIO, 2026-11-24: "ABONOS CLUBS" -> ABONO solo con importe negativo, 1.3.2,
banco Alliance 1.3.1 frente a 1.3.2 en ``pruebas/auditoria_r21/DISENO.md``). Reutiliza las piezas del compositor manual del 2AP (Storage privado, PDF verificado,
motor local, puente multifactura, ensamblado) y anade la comprobacion de version. Cualquier otro proveedor, layout o
version falla cerrado: el documento queda ``PROVEEDOR_NO_SOPORTADO`` (R2) o con su defecto (R3).

No crea clientes, no lee ni escribe flags, no usa Luna y no se ejecuta al importarse. Solo lo compone el orquestador
nocturno (``noche_automatica.py``); los claims ``AUTOMATICO`` siguen exigiendo los flags en la base de datos.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Mapping

from src.facturas.motor_local.catalogo import ProveedorLocal

from .compositor_manual import (
    CAMPO_DOCUMENTO,
    CAMPOS_REQUERIDOS_MANUAL,
    LAYOUTS_CON_PUENTE_CERTIFICADO,
    ExtractorDocumentalAutorizado,
    MaterializadorStoragePrivado,
    ensamblar_documento_manual,
    proveedor_por_layout,
)
from .conciliacion import ReglaTolerancia
from .extraccion_productiva import ConfiguracionExtraccionProductiva, OrquestadorExtraccionProductiva
from .modelos import ConfiguracionRuntime, ResultadoEtapa
from .repositorios import RepositorioRuntimeSupabase
from .worker_automatico import WorkerAutomatico, construir_worker_automatico
from .worker_conciliacion import construir_worker_conciliacion
from .worker_normalizacion import WorkerNormalizacion


# D1 (Pio, 2026-11-12): solo Alliance, solo su version certificada (1.3.1 desde el 2026-11-14; 1.3.2 desde el 2026-11-24;
# 1.3.3 desde el 2026-11-30, que sustituye a la 1.3.2 en el registro; 1.3.4 desde el 2026-12-02, que sustituye a la 1.3.3;
# 1.3.5 desde el 2026-12-07, que sustituye a la 1.3.4).
# Cofares nocturno (DECISION DE PIO del 2026-12-09, N1): ``cofares-local`` 2.2.1 tambien en la ruta automatica, con su
# contrato siempre BLOQUEANTE (D-A, ``contrato.LECTORES_CONTRATO_BLOQUEANTE``). 2.2.2 desde el 2026-12-10 (DECISION DE
# PIO: un concepto de cargo impreso en negativo es ABONO, D2), que sustituye a la 2.2.1.
AUTORIDAD_COMPOSITOR_AUTOMATICO: Mapping[ProveedorLocal, tuple[str, str]] = MappingProxyType({
    ProveedorLocal.ALLIANCE: ("alliance-local", "1.3.5"),
    ProveedorLocal.COFARES: ("cofares-local", "2.2.2"),
    # Fedefarma nocturno (DECISIONES DE PIO del 2026-12-11: N1 lee y concilia, F2 (a)): ``fedefarma-local`` 1.3.2,
    # contrato siempre BLOQUEANTE (D-A), y solo documentos sin facturas de servicio (``MOTIVO_SERVICIO_SIN_REGLA``).
    ProveedorLocal.FEDEFARMA: ("fedefarma-local", "1.3.2"),
})
# F2 (a) (DECISION DE PIO del 2026-12-11): de noche, un documento de Fedefarma con alguna factura de servicio (sin
# albaranes) no se persiste y va a REVISION en el primer fallo (defecto del documento, sin reintentos) hasta que haya
# una regla de factura de servicio aprobada por Pio. El documento entero, porque la persistencia es por documento.
# Con la migracion 48 detectada (regla FACTURA DE SERVICIO, servicio_pio 1.1.0) F2 (a) deja de aplicarse: decide la
# regla al persistir (``RepositorioRuntimeSupabase._marcar_servicio``); sin la 48, F2 (a) como hasta ahora.
LAYOUTS_SIN_SERVICIO_AUTOMATICO = frozenset({"fedefarma-local"})
MOTIVO_SERVICIO_SIN_REGLA = "FACTURA_SERVICIO_SIN_REGLA"


def tiene_factura_de_servicio(documento: Any) -> bool:
    """Alguna factura del documento normalizado con naturaleza SERVICIOS (sin albaranes). Sin facturas legibles,
    True: falla cerrado."""
    facturas = documento.get("facturas") if isinstance(documento, Mapping) else None
    if not isinstance(facturas, list) or not facturas:
        return True
    return any(not isinstance(f, Mapping) or f.get("naturaleza_principal") not in ("MERCANCIA", "MIXTA")
               for f in facturas)


def lectores_autorizados_automatico() -> dict[str, dict]:
    """Migracion 37 (D2), por layout: cada lector con autoridad en la ruta automatica, que se guarda con cada fallo.

    Pieza 1 de Cofares (orden de Pio del 2026-12-07): admite varios proveedores con autoridad a la vez; desde el
    2026-12-09, Alliance y Cofares."""
    return {adaptador: {"adaptador": adaptador, "version_adaptador": version}
            for adaptador, version in AUTORIDAD_COMPOSITOR_AUTOMATICO.values()}


def lector_autorizado_automatico() -> dict:
    """El lector con autoridad cuando hay uno solo (compatibilidad); con varios falla cerrado: se usa
    ``lectores_autorizados_automatico``."""
    lectores = lectores_autorizados_automatico()
    if len(lectores) != 1:
        raise ValueError("VARIOS_LECTORES_AUTORIZADOS")
    [lector] = lectores.values()
    return lector


def autoridad_automatica_habilitada(layout: str | None, version: str | None) -> bool:
    proveedor = proveedor_por_layout(layout)
    return (
        proveedor is not None
        and AUTORIDAD_COMPOSITOR_AUTOMATICO.get(proveedor) == (layout, version)
        and layout in LAYOUTS_CON_PUENTE_CERTIFICADO
    )


@dataclass(slots=True)
class ExtractorDocumentalAutorizadoAutomatico(ExtractorDocumentalAutorizado):
    """Igual que el extractor del compositor manual, mas la version certificada del adaptador."""

    codigo: str = "MOTOR_LOCAL_AUTORIZADO_AUTOMATICO"
    # Migracion 48: deteccion de solo lectura; sin ella, o si falla, F2 (a) sigue aplicandose (falla cerrado).
    servicio_48: Callable[[], bool] | None = None

    def _servicio_48_activa(self) -> bool:
        if self.servicio_48 is None:
            return False
        try:
            return self.servicio_48() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = F2 (a)
            return False

    def extraer(self, ruta_pdf: Path, campos_pendientes: frozenset[str]) -> ResultadoEtapa:
        if not CAMPOS_REQUERIDOS_MANUAL <= campos_pendientes:
            return ResultadoEtapa(provenance={"motivo": "CAMPOS_NO_SOLICITADOS"})
        try:
            local = self.crear_motor().extraer(ruta_pdf)
        except Exception as exc:
            return ResultadoEtapa(provenance={
                "motivo": "EXTRACCION_LOCAL_ERROR", "error": type(exc).__name__,
            })
        layout = local.documento.get("layout")
        version = local.documento.get("layout_version")
        if layout is not None and not autoridad_automatica_habilitada(layout, version):
            return ResultadoEtapa(provenance={
                "layout": layout, "layout_version": version, "sha256": local.documento.get("sha256"),
                "motivo": "PROVEEDOR_NO_SOPORTADO_AUTOMATICO",
            })
        # Mismo camino que el compositor manual sobre el mismo resultado local (sin volver a extraer).
        motor = _MotorFijo(local)
        resultado = ExtractorDocumentalAutorizado(crear_motor=lambda: motor).extraer(ruta_pdf, campos_pendientes)
        if layout is None:
            return resultado
        if (layout in LAYOUTS_SIN_SERVICIO_AUTOMATICO and CAMPO_DOCUMENTO in resultado.valores
                and tiene_factura_de_servicio(resultado.valores[CAMPO_DOCUMENTO])
                and not self._servicio_48_activa()):
            return ResultadoEtapa(provenance={**resultado.provenance, "layout_version": version,
                                              "motivo": MOTIVO_SERVICIO_SIN_REGLA})
        return ResultadoEtapa(valores=resultado.valores,
                              provenance={**resultado.provenance, "layout_version": version},
                              uso_ocr=resultado.uso_ocr)


@dataclass(slots=True)
class _MotorFijo:
    local: Any

    def extraer(self, _ruta: Path) -> Any:
        return self.local


def construir_worker_automatico_productivo(
    cliente: Any,
    configuracion: ConfiguracionRuntime,
    worker_id: str,
    directorio_trabajo: Path,
    r20_habilitada: Callable[[], bool] | None = None,
    defectos_37: Callable[[], bool] | None = None,
    r21_habilitada: Callable[[], bool] | None = None,
    contrato_minimo: Callable[[], str] | None = None,
    aviso_sin_lector: Callable[[], bool] | None = None,
    servicio_48: Callable[[], bool] | None = None,
) -> WorkerAutomatico:
    """Compone el worker de la ruta AUTOMATICA. Solo lo invoca el orquestador nocturno.

    Migracion 42 (FACTURAS-0): ``contrato_minimo`` (modo del contrato) y ``aviso_sin_lector`` (emisor en los fallos no
    soportados) se detectan con una sesion de solo lectura; sin deteccion, APAGADO y sin aviso, como antes de la 42.
    Migracion 48: ``servicio_48`` (regla FACTURA DE SERVICIO) igual; sin deteccion, F2 (a) y ninguna marca.
    """
    if configuracion.luna_habilitada:
        raise ValueError("LUNA_NO_AUTORIZADA_EN_COMPOSITOR_AUTOMATICO")
    if configuracion.farmacias_habilitadas != ("PIO",):
        raise ValueError("SOLO_PIO_AUTORIZADA_EN_COMPOSITOR_AUTOMATICO")
    if not worker_id.strip():
        raise ValueError("WORKER_ID_OBLIGATORIO")
    # R20 (migracion 36), migracion 37 y R21 (39): deteccion con una sesion de solo lectura; sin ella, R20 y R21
    # desactivadas y fallo con la firma de 7 parametros.
    repositorio = RepositorioRuntimeSupabase(cliente, r20_habilitada=r20_habilitada, defectos_37=defectos_37,
                                             r21_habilitada=r21_habilitada, contrato_minimo=contrato_minimo,
                                             contrato_configurado=configuracion.contrato_minimo_configurado,
                                             servicio_48=servicio_48)
    orquestador = OrquestadorExtraccionProductiva(
        extractor_especifico=ExtractorDocumentalAutorizadoAutomatico(servicio_48=servicio_48),
        extractor_generico_local=None,
        extractor_ocr_local=None,
        extractor_luna=None,
        configuracion=ConfiguracionExtraccionProductiva(luna_habilitada=False),
    )
    normalizacion = WorkerNormalizacion(
        repositorio=repositorio,
        materializar_pdf=MaterializadorStoragePrivado(cliente, Path(directorio_trabajo)),
        orquestador=orquestador,
        campos_requeridos=CAMPOS_REQUERIDOS_MANUAL,
        worker_id=worker_id,
        ensamblar_documento=ensamblar_documento_manual,
        lectores_autorizados=lectores_autorizados_automatico(),
        aviso_sin_lector=aviso_sin_lector,
    )
    conciliacion = construir_worker_conciliacion(
        repositorio,
        worker_id,
        tolerancia=configuracion.tolerancia_conciliacion,
        regla_tolerancia=ReglaTolerancia(
            suelo=configuracion.tolerancia_suelo,
            por_albaran=configuracion.tolerancia_por_albaran,
            tope=configuracion.tolerancia_tope,
        ),
    )
    return construir_worker_automatico(normalizacion, conciliacion, configuracion)
