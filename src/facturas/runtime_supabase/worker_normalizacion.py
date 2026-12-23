from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Mapping
from src.facturas.completitud_documental import validar_documento_antes_de_persistir

from .clasificacion_fallos import NO_SOPORTADO, clasificar_fallo
from .extraccion_productiva import OrquestadorExtraccionProductiva
from .modelos import DocumentoTrabajo
from .repositorios import RepositorioNormalizacion


MaterializadorPdf = Callable[[DocumentoTrabajo], Path]
EnsambladorDocumento = Callable[[DocumentoTrabajo, object], dict]


def resolver_lector(lectores: Mapping[str, Mapping[str, Any]], layout: str | None) -> dict:
    """Lector que se guarda con un fallo (migracion 37) cuando puede haber varios proveedores con autoridad.

    - layout con autoridad: su propio lector;
    - un solo lector con autoridad: ese, como hasta ahora (aunque el layout sea otro o no se haya reconocido);
    - varios y el layout no es de ninguno (o no se reconocio): sin adaptador ni version y con la lista de los
      autorizados; nunca se atribuye el fallo a un lector que no lo leyo.
    """
    if not lectores:
        raise ValueError("SIN_LECTORES_AUTORIZADOS")
    if layout is not None and layout in lectores:
        return dict(lectores[layout])
    if len(lectores) == 1:
        [unico] = lectores.values()
        return dict(unico)
    return {"adaptador": None, "version_adaptador": None,
            "autorizados": sorted(f"{l['adaptador']} {l['version_adaptador']}" for l in lectores.values())}


@dataclass(slots=True)
class WorkerNormalizacion:
    repositorio: RepositorioNormalizacion
    materializar_pdf: MaterializadorPdf
    orquestador: OrquestadorExtraccionProductiva
    campos_requeridos: frozenset[str]
    worker_id: str
    ensamblar_documento: EnsambladorDocumento | None = None
    # Migracion 37 (D2/D6): lector autorizado del compositor (``adaptador`` y ``version_adaptador``). En cada fallo se
    # guarda con el ``layout`` reconocido (null si el fallo es anterior a reconocerlo). Sin el, el fallo va sin lector.
    lector_autorizado: Mapping[str, Any] | None = None
    # Aviso PROVEEDOR_SIN_LECTOR (FACTURAS-0, migracion 42): solo si la deteccion (sesion de solo lectura) da la marca
    # ``aviso_proveedor_sin_lector`` a true. Entonces, en cada fallo NO_SOPORTADO, el lector guardado (37) lleva ademas
    # el ``emisor`` identificado en la pagina 1 (``certificacion/emisor.py``: CIF de persona juridica o null). Sin
    # deteccion, o si falla, nada cambia.
    aviso_sin_lector: Callable[[], bool] | None = None
    # Pieza 1 de Cofares (orden de Pio del 2026-12-07, EN SOMBRA): los lectores con autoridad por layout, para que
    # puedan convivir varios proveedores. Si se da, sustituye a ``lector_autorizado`` (ver ``resolver_lector``).
    lectores_autorizados: Mapping[str, Mapping[str, Any]] | None = None

    def _lector(self, resultado) -> dict | None:
        layouts = [paso.provenance.get("layout") for paso in getattr(resultado, "pasos", ())
                   if paso.provenance.get("layout")]
        layout = layouts[-1] if layouts else None
        if self.lectores_autorizados is not None:
            return {**resolver_lector(self.lectores_autorizados, layout), "layout": layout}
        if self.lector_autorizado is None:
            return None
        return {**self.lector_autorizado, "layout": layout}

    def _aviso_habilitado(self) -> bool:
        if self.aviso_sin_lector is None:
            return False
        try:
            return self.aviso_sin_lector() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = sin aviso
            return False

    def _emisor(self, ruta) -> dict:
        # Por texto y, si no da un CIF, por reconocimiento del lector registrado (orden de Pio del 2026-11-28).
        from src.facturas.certificacion.emisor_por_lector import identificar

        try:
            return identificar(ruta)
        except Exception as exc:  # noqa: BLE001 - el aviso solo informa: nunca cambia el fallo
            return {"estado": "NO_DISPONIBLE", "cif": None, "error": type(exc).__name__}

    def _fallar(self, documento, codigo, detalle, worker_id, disparador, idempotency_key, resultado,
                ruta=None) -> None:
        lector = self._lector(resultado)
        if (lector is not None and ruta is not None and self._aviso_habilitado()
                and clasificar_fallo(codigo, detalle) == NO_SOPORTADO):
            lector = {**lector, "emisor": self._emisor(ruta)}
        # Sin lector, la misma llamada de siempre (los repositorios anteriores a la 37 no conocen ``lector``).
        extra = {"lector": lector} if lector is not None else {}
        self.repositorio.fallar_ejecucion(documento, codigo, detalle, worker_id, disparador, idempotency_key, **extra)

    def _worker_de_ejecucion(self) -> str:
        """2BI: id unico por ejecucion (base + sufijo). Un claim solo lo puede cerrar la ejecucion que lo
        tomo; otra ejecucion con la misma base ya no persiste sobre un claim ajeno o recuperado."""
        return f"{self.worker_id}#{uuid.uuid4().hex[:12]}"

    def ejecutar_una(self) -> bool:
        """Ruta automatica/reprocesado; conserva el claim historico."""
        worker_id = self._worker_de_ejecucion()
        documento = self.repositorio.reclamar_documento(worker_id)
        if documento is None:
            return False
        disparador = "REPROCESADO" if documento.reprocesado_manual else "AUTOMATICO"
        return self._procesar_documento(documento, disparador, worker_id)

    def ejecutar_una_manual_one_shot(self) -> bool:
        """Autoriza un unico claim manual sin preseleccion ni cambio de flags."""
        worker_id = self._worker_de_ejecucion()
        documento = self.repositorio.reclamar_documento_manual_one_shot(worker_id)
        if documento is None:
            return False
        return self._procesar_documento(documento, "MANUAL_ONE_SHOT", worker_id)

    def _procesar_documento(
        self,
        documento: DocumentoTrabajo,
        disparador: str,
        worker_id: str,
    ) -> bool:
        idempotency_key = f"normalizacion:{documento.documento_id}:{disparador}:fallo"
        resultado = None
        ruta = None
        try:
            ruta = self.materializar_pdf(documento)
            resultado = self.orquestador.extraer(ruta, self.campos_requeridos)
            if self.ensamblar_documento is not None:
                resultado = replace(
                    resultado,
                    documento_normalizado=self.ensamblar_documento(documento, resultado),
                )
            validar_documento_antes_de_persistir(documento.farmacia, resultado.documento_normalizado)
            contenido_canonico = (
                resultado.documento_normalizado
                if resultado.documento_normalizado is not None
                else {
                    "valores": dict(resultado.valores),
                    "pendientes": resultado.campos_pendientes,
                }
            )
            serializado = json.dumps(
                contenido_canonico,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                default=str,
            ).encode("utf-8")
            resultado_hash = hashlib.sha256(serializado).hexdigest()
            idempotency_key = (
                f"normalizacion:{documento.documento_id}:{disparador}:{resultado_hash}"
            )
            persistir = getattr(
                self.repositorio,
                "persistir_documento_automatico",
                self.repositorio.persistir_normalizacion,
            )
            persistir(
                documento,
                resultado,
                resultado_hash,
                worker_id,
                disparador,
                idempotency_key,
            )
            return True
        except Exception as exc:
            self._fallar(documento, type(exc).__name__, str(exc), worker_id, disparador, idempotency_key, resultado,
                         ruta)
            return False
        except (KeyboardInterrupt, SystemExit) as exc:
            # 2BI: Ctrl+C o salida forzada tras el claim. Se registra el fallo (cuenta como intento, R3)
            # para no dejar un claim huerfano y se relanza; si el registro tambien falla, el claim queda
            # para la recuperacion (migracion 25), y la interrupcion original no se pierde.
            try:
                self._fallar(documento, type(exc).__name__, str(exc) or type(exc).__name__, worker_id, disparador,
                             idempotency_key, resultado)
            except Exception:
                pass
            raise


def construir_worker_productivo(*args, **kwargs) -> WorkerNormalizacion:
    """Punto de composicion futuro; nunca activa Luna ni ejecuta al importarse."""
    return WorkerNormalizacion(*args, **kwargs)
