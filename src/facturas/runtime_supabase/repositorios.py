from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Mapping, Protocol
from src.facturas.completitud_documental import validar_documento_antes_de_persistir

from .clasificacion_fallos import clasificar_fallo, clasificar_fallo_conciliacion
from .multifactura import reconstruir_resultado_json, tiene_referencias
from .modelos import (
    DetalleConciliacion,
    conservar_id_proveedor,
    ConfiguracionRuntime,
    DocumentoTrabajo,
    FacturaTrabajo,
    IncidenciaRuntime,
    ResultadoConciliacion,
    ResultadoExtraccionProductiva,
)
from .conciliacion import (
    AjusteDocumentalTrabajo,
    AlbaranDocumentalTrabajo,
    CandidatoAlbaranSupabase,
    FORMATO_COFARES_HABILITADO,
    MovimientoDocumentalTrabajo,
    VENTANA_FECHA_DIAS,
    aplicar_r22,
    buscar_albaranes_factura,
    construir_detalles_movimientos_documentales,
    detalles_desde_busqueda,
    valores_por_linea,
)

PAGINA_LECTURA = 1000


class ContratoMinimoNoDeterminable(RuntimeError):
    """Con el contrato minimo BLOQUEANTE configurado, su modo no se pudo leer o no coincide (migracion 42, decision de
    Pio del 2026-11-28): la noche para; nunca se sigue con el contrato apagado en silencio."""


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def leer_paginado(consulta, pagina: int = PAGINA_LECTURA) -> list[dict[str, Any]]:
    """2BA: lee todas las filas de una consulta PostgREST ordenada, por paginas con ``range``.

    Se detiene solo cuando una pagina llega vacia y avanza por las filas recibidas: si el
    servidor corta por debajo de ``pagina`` (``max-rows``), el corte no se confunde con el
    final de los datos.
    """
    filas: list[dict[str, Any]] = []
    desde = 0
    while True:
        lote = consulta().range(desde, desde + pagina - 1).execute().data or []
        if not lote:
            return filas
        filas.extend(lote)
        desde += len(lote)


class RepositorioNormalizacion(Protocol):
    def reclamar_documento(self, worker_id: str) -> DocumentoTrabajo | None: ...

    def reclamar_documento_manual_one_shot(
        self,
        worker_id: str,
    ) -> DocumentoTrabajo | None: ...

    def persistir_normalizacion(
        self,
        documento: DocumentoTrabajo,
        resultado: ResultadoExtraccionProductiva,
        resultado_hash: str,
        worker_id: str,
        disparador: str,
        idempotency_key: str,
    ) -> None: ...

    def fallar_ejecucion(
        self,
        documento: DocumentoTrabajo,
        codigo: str,
        detalle: str,
        worker_id: str,
        disparador: str,
        idempotency_key: str,
        *,
        lector: Mapping[str, Any] | None = None,
    ) -> None: ...


class RepositorioConciliacion(Protocol):
    def reclamar_factura(self, worker_id: str) -> FacturaTrabajo | None: ...

    def reclamar_factura_manual_one_shot(self, worker_id: str) -> FacturaTrabajo | None: ...

    def reclamar_factura_apartando(self, worker_id: str, apartadas: tuple[str, ...]) -> FacturaTrabajo | None: ...

    def construir_detalles(
        self,
        factura: FacturaTrabajo,
    ) -> tuple[DetalleConciliacion, ...]: ...

    def guardar_conciliacion(
        self,
        factura: FacturaTrabajo,
        worker_id: str,
        resultado: ResultadoConciliacion,
        *,
        disparador: str = "AUTOMATICO",
    ) -> str: ...

    def fallar_conciliacion(
        self,
        factura: FacturaTrabajo,
        codigo: str,
        detalle: str,
        worker_id: str,
        disparador: str = "AUTOMATICO",
    ) -> None: ...


class RepositorioRuntimeSupabase:
    """Adaptador PostgREST para uso exclusivo desde backend/service role.

    Construir el repositorio no realiza red. Cada metodo explicita las tablas o
    RPC utilizadas y no se importa desde los procesos diarios existentes.
    """

    def __init__(
        self,
        cliente: Any,
        r20_habilitada: Callable[[], bool] | None = None,
        defectos_37: Callable[[], bool] | None = None,
        r21_habilitada: Callable[[], bool] | None = None,
        contrato_minimo: Callable[[], str] | None = None,
        contrato_configurado: str | None = None,
        servicio_48: Callable[[], bool] | None = None,
    ) -> None:
        self._cliente = cliente
        # Migracion 48 (FACTURA DE SERVICIO, DECISIONES DE PIO del 2026-12-11): quien construye el repositorio detecta
        # la 48 con una sesion de solo lectura (``lectura_readonly.servicio_48_en_bd``). Sin ella, o si falla, ninguna
        # factura se marca (como antes de la 48). ``ultimo_servicio``: las facturas de servicio marcadas en la ultima
        # persistencia, para el informe de la noche; nunca se escribe en la BD.
        self._servicio_48 = servicio_48
        self.ultimo_servicio: dict | None = None
        # Fallo cerrado (decision de Pio del 2026-11-28): el modo que la noche leyo en sus puertas. Con BLOQUEANTE, la
        # deteccion nunca vuelve a APAGADO en silencio (``modo_contrato``).
        self.contrato_configurado = contrato_configurado
        self.contrato_no_determinable = False
        # Contrato minimo (FACTURAS-0, migracion 42): el modo lo detecta quien construye el repositorio con una sesion
        # de solo lectura (``lectura_readonly.modo_contrato_minimo``). Sin deteccion, o si falla, APAGADO (como antes de
        # la 42). ``ultimo_contrato``: el resultado de la ultima persistencia automatica (SOMBRA o BLOQUEANTE), para el
        # informe de la noche; nunca se escribe en la BD.
        self._contrato_minimo = contrato_minimo
        self.ultimo_contrato: dict | None = None
        # R20 (migracion 36): quien construye el repositorio con una sesion de solo lectura aporta la deteccion
        # (``lectura_readonly.r20_habilitada``: information_schema y, solo si existe, la columna). Sin ella, o si
        # falla, R20 queda desactivada (falla cerrado: la linea sigue SIN_COINCIDENCIA, como sin la 36).
        self._r20_habilitada = r20_habilitada
        # Migracion 37 (D6): la firma de 8 parametros (``p_lector``) solo si quien construye el repositorio detecta la
        # 37 con una sesion de solo lectura (``lectura_readonly.defectos_37_en_bd``). Sin ella, o si falla, la llamada
        # de 7 parametros de la 17, como antes (falla cerrado: nunca una firma que la BD quiza no tiene).
        self._defectos_37 = defectos_37
        # R21 (migracion 39): igual que R20 (``lectura_readonly.r21_habilitada``); sin deteccion, o si falla, R21
        # desactivada.
        self._r21_habilitada = r21_habilitada

    def r20_habilitada(self) -> bool:
        if self._r20_habilitada is None:
            return False
        try:
            return self._r20_habilitada() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = R20 desactivada
            return False

    def servicio_48_activa(self) -> bool:
        if self._servicio_48 is None:
            return False
        try:
            return self._servicio_48() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = sin marca (como antes de la 48)
            return False

    def r21_habilitada(self) -> bool:
        if self._r21_habilitada is None:
            return False
        try:
            return self._r21_habilitada() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = R21 desactivada
            return False

    def modo_contrato(self) -> str:
        """Modo del contrato minimo. Sin BLOQUEANTE configurado, una deteccion ausente, fallida o desconocida es
        APAGADO (como antes de la 42). Con BLOQUEANTE configurado (``contrato_configurado``, leido por la noche en su
        sesion de puertas), cualquiera de esas, o un modo detectado distinto, levanta ``ContratoMinimoNoDeterminable``
        y deja ``contrato_no_determinable`` a True: la noche para (decision de Pio del 2026-11-28)."""
        from src.facturas.certificacion.contrato import APAGADO, BLOQUEANTE, MODOS

        exigido = self.contrato_configurado == BLOQUEANTE
        motivo = None
        if self._contrato_minimo is None:
            modo, motivo = APAGADO, "SIN_DETECCION"
        else:
            try:
                modo = self._contrato_minimo()
            except Exception as exc:  # noqa: BLE001 - sin BLOQUEANTE: contrato apagado (como antes de la 42)
                modo, motivo = APAGADO, f"DETECCION_FALLIDA:{type(exc).__name__}"
            if modo not in MODOS:
                modo, motivo = APAGADO, motivo or f"MODO_DESCONOCIDO:{modo!r}"
        if exigido and (motivo is not None or modo != BLOQUEANTE):
            self.contrato_no_determinable = True
            raise ContratoMinimoNoDeterminable(
                f"CONTRATO_MINIMO_NO_DETERMINABLE: configurado BLOQUEANTE; {motivo or 'detectado ' + modo}")
        return modo

    def defectos_37(self) -> bool:
        if self._defectos_37 is None:
            return False
        try:
            return self._defectos_37() is True
        except Exception:  # noqa: BLE001 - deteccion fallida = firma de 7 parametros
            return False

    def obtener_configuracion(self) -> ConfiguracionRuntime:
        respuesta = (
            self._cliente.table("cf_configuracion")
            .select(
                "normalizacion_automatica,conciliacion_automatica,"
                "luna_habilitada,farmacias_habilitadas,tolerancia_conciliacion,"
                "conciliacion_tolerancia_suelo,conciliacion_tolerancia_por_albaran,"
                "conciliacion_tolerancia_tope"
            )
            .eq("id", True)
            .single()
            .execute()
        )
        fila = respuesta.data
        return ConfiguracionRuntime(
            normalizacion_automatica=bool(fila["normalizacion_automatica"]),
            conciliacion_automatica=bool(fila["conciliacion_automatica"]),
            luna_habilitada=bool(fila["luna_habilitada"]),
            farmacias_habilitadas=tuple(fila["farmacias_habilitadas"]),
            tolerancia_conciliacion=Decimal(str(fila["tolerancia_conciliacion"])),
            # R11 (2AZ, migracion 20): sin estas columnas falla antes de cualquier claim.
            tolerancia_suelo=Decimal(str(fila["conciliacion_tolerancia_suelo"])),
            tolerancia_por_albaran=Decimal(str(fila["conciliacion_tolerancia_por_albaran"])),
            tolerancia_tope=Decimal(str(fila["conciliacion_tolerancia_tope"])),
        )

    def crear_signed_url_pdf(
        self,
        archivo_ruta: str,
        *,
        segundos: int = 300,
    ) -> str:
        """Genera una URL temporal desde backend; el bucket permanece privado."""
        if segundos <= 0 or segundos > 3600:
            raise ValueError("La caducidad debe estar entre 1 y 3600 segundos")
        respuesta = (
            self._cliente.storage.from_("facturas-pdf")
            .create_signed_url(archivo_ruta, segundos)
        )
        url = respuesta.get("signedURL") or respuesta.get("signedUrl")
        if not url:
            raise RuntimeError("Supabase no devolvio una signed URL")
        return str(url)

    @staticmethod
    def _documento_desde_filas(filas: list[dict[str, Any]]) -> DocumentoTrabajo | None:
        if not filas:
            return None
        fila = filas[0]
        return DocumentoTrabajo(
            documento_id=str(fila["id"]),
            archivo_ruta=str(fila["archivo_ruta"]),
            archivo_nombre=str(fila["archivo_nombre"]),
            farmacia=str(fila["farmacia"]),
            reprocesado_manual=fila.get("reprocesar_solicitado_at") is not None,
        )

    def reclamar_documento(self, worker_id: str) -> DocumentoTrabajo | None:
        respuesta = self._cliente.rpc(
            "cf_reclamar_documento_normalizacion",
            {"p_worker_id": worker_id, "p_bloqueo_segundos": 300},
        ).execute()
        return self._documento_desde_filas(respuesta.data or [])

    def reclamar_documento_manual_one_shot(
        self,
        worker_id: str,
    ) -> DocumentoTrabajo | None:
        respuesta = self._cliente.rpc(
            "cf_reclamar_documento_normalizacion_manual_one_shot",
            {"p_worker_id": worker_id, "p_bloqueo_segundos": 300},
        ).execute()
        return self._documento_desde_filas(respuesta.data or [])

    def persistir_normalizacion(
        self,
        documento: DocumentoTrabajo,
        resultado: ResultadoExtraccionProductiva,
        resultado_hash: str,
        worker_id: str,
        disparador: str,
        idempotency_key: str,
    ) -> None:
        validar_documento_antes_de_persistir(documento.farmacia, resultado.documento_normalizado)
        luna = resultado.uso_luna
        payload = {
            "estado": "COMPLETADA" if resultado.completo else "INCOMPLETA",
            "resultado_hash": resultado_hash,
            "uso_ocr": any(paso.uso_ocr for paso in resultado.pasos),
            "uso_luna": luna is not None,
            "luna_modelo": luna.modelo if luna else None,
            "luna_campos": list(luna.campos) if luna else [],
            "tokens_entrada": luna.tokens_entrada if luna else None,
            "tokens_salida": luna.tokens_salida if luna else None,
            "tokens_total": luna.tokens_total if luna else None,
            "coste_luna": str(luna.coste) if luna else None,
            "pasos": [asdict(paso) for paso in resultado.pasos],
            "resultado_json": (
                dict(resultado.documento_normalizado)
                if resultado.documento_normalizado is not None
                else {
                    "valores": dict(resultado.valores),
                    "campos_pendientes": list(resultado.campos_pendientes),
                }
            ),
            "finalizado_at": _ahora_iso(),
        }
        payload["incidencias_runtime"] = [asdict(item) for item in resultado.incidencias]
        self._cliente.rpc("cf_persistir_normalizacion", {
            "p_documento_id": documento.documento_id,
            "p_worker_id": worker_id,
            "p_disparador": disparador,
            "p_idempotency_key": idempotency_key,
            "p_resultado_hash": resultado_hash,
            "p_resultado": payload,
        }).execute()

    def persistir_documento_automatico(
        self,
        documento: DocumentoTrabajo,
        resultado: ResultadoExtraccionProductiva,
        resultado_hash: str,
        worker_id: str,
        disparador: str,
        idempotency_key: str,
    ) -> None:
        """Persistencia oficial protegida por identidad económica y multifactura.

        Conserva el inventario completo y autoriza únicamente segmentos completos,
        fiscalmente identificados, normalizados y pertenecientes a PIO. La RPC
        decide atómicamente duplicados y versiones económicas incompatibles.
        """
        from .multifactura import preparar_documento
        from src.facturas.barrera_farmacia import resolver_farmacia_documental

        normalizado = resultado.documento_normalizado
        validar_documento_antes_de_persistir(documento.farmacia, normalizado)
        preparado = preparar_documento(normalizado, [])
        inventario = preparado["resultado_json"]
        segmentos = []
        for factura in inventario["facturas"]:
            farmacia = resolver_farmacia_documental(factura)
            if (
                factura.get("factura_completa_demostrada") is True
                and factura.get("estado_validacion") in {"VALIDADA", "VALIDADA_CON_INCIDENCIAS"}
                and factura.get("identidad_economica_clave")
                and farmacia.estado == "RESUELTA"
                and farmacia.farmacia_documental == documento.farmacia
            ):
                segmentos.append(factura["provenance"]["segment_id"])
        if not segmentos:
            raise ValueError("NINGUNA_FACTURA_AUTORIZABLE_AUTOMATICAMENTE")
        self._aplicar_contrato(inventario, segmentos)
        self._marcar_servicio(inventario, segmentos)
        self._cliente.rpc("cf_persistir_documento_multifactura", {
            "p_documento_id": documento.documento_id,
            "p_worker_id": worker_id,
            "p_idempotency_key": idempotency_key,
            "p_resultado_hash": resultado_hash,
            "p_resultado": inventario,
            "p_segmentos_autorizados": segmentos,
            "p_disparador": disparador,
        }).execute()

    def _marcar_servicio(self, inventario: dict, segmentos: list[str]) -> None:
        """Regla FACTURA DE SERVICIO (servicio_pio 1.1.0) con la 48 detectada, en las dos rutas (noche y tandas
        manuales; decision 6 de Pio, 2026-12-11), despues del contrato y antes de la RPC.

        Cada factura del documento se clasifica: SERVICIO -> marca ``servicio`` (solo en las autorizadas; el servidor
        la valida, V1-V8, y la guarda NO_REQUIERE_CONCILIACION); REVISION -> ``ValueError(<motivo>)`` y el documento
        entero a REVISION (defecto del documento, sin reintentos); CONCILIACION o SIN_REGLA -> nada, como hoy. Sin la
        48, nada."""
        from decimal import Decimal, InvalidOperation

        from src.facturas.certificacion import servicio_pio

        self.ultimo_servicio = None
        if not self.servicio_48_activa():
            return
        autorizados = set(segmentos)
        marcadas: list[dict] = []
        for factura in inventario["facturas"]:
            resultado, motivo, conceptos = servicio_pio.clasificar_factura(factura)
            if resultado == servicio_pio.REVISION:
                raise ValueError(motivo)
            if resultado == servicio_pio.SERVICIO and factura["provenance"]["segment_id"] in autorizados:
                factura["servicio"] = servicio_pio.marca(factura, conceptos)
                total = ((factura.get("totales") or {}).get("total") or {}).get("valor")
                marcadas.append({"numero_factura": (factura.get("numero_factura") or {}).get("valor"),
                                 "total": None if total is None else str(total), "conceptos": list(conceptos)})
        try:
            importe = str(sum((Decimal(m["total"]) for m in marcadas), Decimal("0")))
        except (InvalidOperation, TypeError):
            importe = None
        self.ultimo_servicio = {"version": servicio_pio.VERSION, "facturas": len(marcadas), "importe": importe,
                                "detalle": marcadas}

    def _aplicar_contrato(self, inventario: dict, segmentos: list[str]) -> None:
        """Contrato minimo (FACTURAS-0, migracion 42) sobre las facturas autorizadas, antes de la RPC.

        APAGADO: no se evalua. SOMBRA: se evalua y se guarda en ``ultimo_contrato`` (informe de la noche), sin bloquear
        ni cambiar el payload. BLOQUEANTE: ademas, con un fallo no se llama a la RPC y el documento pasa a REVISION
        (``<CODIGO>: ...``, clase DEFECTO_DOCUMENTO de la 37, sin reintentos). D-A (DECISION DE PIO, 2026-12-08): un
        documento de Cofares (``LECTORES_CONTRATO_BLOQUEANTE``) siempre en BLOQUEANTE, tambien en la ruta manual.
        """
        from src.facturas.certificacion.contrato import (
            APAGADO, BLOQUEANTE, VERSION, evaluar_documento, lector_del_documento, modo_por_lector, motivo_bloqueo)

        self.ultimo_contrato = None
        modo = modo_por_lector(lector_del_documento(inventario), self.modo_contrato)
        if modo == APAGADO:
            return
        informes = evaluar_documento(inventario, set(segmentos))
        self.ultimo_contrato = {"modo": modo, "version": VERSION, "cumple": all(i.cumple for i in informes),
                                "facturas": [i.to_dict() for i in informes]}
        if modo == BLOQUEANTE:
            motivo = motivo_bloqueo(informes)
            if motivo is not None:
                raise ValueError(motivo)

    def fallar_ejecucion(
        self,
        documento: DocumentoTrabajo,
        codigo: str,
        detalle: str,
        worker_id: str,
        disparador: str,
        idempotency_key: str,
        *,
        lector: Mapping[str, Any] | None = None,
    ) -> None:
        payload = {
            "p_documento_id": documento.documento_id,
            "p_worker_id": worker_id,
            "p_disparador": disparador,
            "p_idempotency_key": idempotency_key,
            "p_error_codigo": codigo,
            "p_error_detalle": detalle,
            "p_clase_fallo": clasificar_fallo(codigo, detalle),
        }
        if self.defectos_37():
            payload["p_lector"] = dict(lector) if lector is not None else None
        self._cliente.rpc("cf_registrar_fallo_normalizacion", payload).execute()

    def reclamar_factura(self, worker_id: str) -> FacturaTrabajo | None:
        return self._reclamar_factura("cf_reclamar_factura_conciliacion", worker_id)

    def reclamar_factura_manual_one_shot(self, worker_id: str) -> FacturaTrabajo | None:
        """Claim MANUAL_ONE_SHOT (R5, migracion 18): selector oficial, sin preseleccion."""
        return self._reclamar_factura("cf_reclamar_factura_conciliacion_manual_one_shot", worker_id)

    def reclamar_factura_apartando(self, worker_id: str, apartadas: tuple[str, ...]) -> FacturaTrabajo | None:
        """Claim AUTOMATICO que salta las facturas que la noche ya aparto (migracion 46; pieza 2 de Cofares, en
        sombra). Fuera de la funcion SQL tambien falla cerrado: entre 1 y 20 ids, sin repetir."""
        apartadas = tuple(str(a) for a in apartadas)
        if not apartadas or len(apartadas) > 20 or len(set(apartadas)) != len(apartadas):
            raise ValueError("APARTADAS_INVALIDAS")
        return self._reclamar_factura("cf_reclamar_factura_conciliacion_apartando", worker_id,
                                      p_apartadas=list(apartadas))

    def _reclamar_factura(self, rpc: str, worker_id: str, **extra: Any) -> FacturaTrabajo | None:
        respuesta = self._cliente.rpc(
            rpc,
            {"p_worker_id": worker_id, "p_bloqueo_segundos": 300, **extra},
        ).execute()
        filas = respuesta.data or []
        if not filas:
            return None
        fila = filas[0]
        return FacturaTrabajo(
            factura_id=str(fila["id"]),
            documento_id=str(fila["documento_id"]),
            farmacia=str(fila["farmacia"]),
            importe_total=(
                Decimal(str(fila["importe_total"]))
                if fila.get("importe_total") is not None
                else None
            ),
            proveedor_id=(str(fila["proveedor_id"]) if fila.get("proveedor_id") else None),
        )

    def construir_detalles(
        self,
        factura: FacturaTrabajo,
    ) -> tuple[DetalleConciliacion, ...]:
        """Construye matches solo desde Supabase; nunca consulta Farmatic."""
        invoice_response = (
            self._cliente.table("facturas")
            .select("proveedor_literal,proveedor_nombre,proveedor_id,categoria,iva_total,recargo_equivalencia_total,datos_extraidos")
            .eq("id", factura.factura_id)
            .single()
            .execute()
        )
        invoice_row = invoice_response.data
        provider_literal = invoice_row.get("proveedor_literal") or invoice_row.get("proveedor_nombre")
        farmatic_provider_id = None
        provider_id = invoice_row.get("proveedor_id")
        if provider_id:
            provider_response = (
                self._cliente.table("proveedores")
                .select("farmatic_id_proveedor")
                .eq("id", provider_id)
                .single()
                .execute()
            )
            farmatic_provider_id = provider_response.data.get("farmatic_id_proveedor")

        naturaleza = str((invoice_row.get("datos_extraidos") or {}).get("naturaleza_principal") or "")
        usa_mercancia = invoice_row.get("categoria") == "MERCANCIA" or naturaleza == "MIXTA"
        usa_servicios = invoice_row.get("categoria") == "CUOTA_SERVICIO" or naturaleza == "MIXTA"
        if not usa_mercancia and not usa_servicios:
            raise ValueError("TIPO_DOCUMENTAL_NO_DEMOSTRADO")

        details = []
        if usa_servicios:
            movement_response = (
                self._cliente.table("facturas_movimientos")
                .select("id,categoria,descripcion_literal,sentido,importe,base,provenance")
                .eq("factura_id", factura.factura_id)
                .order("orden")
                .execute()
            )
            movements = tuple(
                MovimientoDocumentalTrabajo(
                    id=str(row["id"]), concepto_literal=str(row["descripcion_literal"]),
                    tipo=str(row["categoria"]), sentido=str(row["sentido"]) if row.get("sentido") else None,
                    importe=Decimal(str(row["importe"])) if row.get("importe") is not None else None,
                    base=Decimal(str(row["base"])) if row.get("base") is not None else None,
                    provenance=row.get("provenance") or {},
                )
                for row in (movement_response.data or [])
            )
            ajustes = ()
            if naturaleza != "MIXTA" and movements and all(m.importe is None for m in movements):
                ajustes = tuple(
                    AjusteDocumentalTrabajo(nombre, Decimal(str(valor)), {"factura_id": factura.factura_id})
                    for nombre, valor in (
                        ("IVA_TOTAL", invoice_row.get("iva_total")),
                        ("RECARGO_EQUIVALENCIA_TOTAL", invoice_row.get("recargo_equivalencia_total")),
                    )
                    if valor is not None and Decimal(str(valor)) != 0
                )
            movement_details = construir_detalles_movimientos_documentales(movements, ajustes=ajustes)
            if movement_details is None:
                raise ValueError("TRAZABILIDAD_SERVICIO_INSUFICIENTE")
            details.extend(movement_details)

        extracted_rows = []
        if usa_mercancia:
            extracted_response = (
                self._cliente.table("facturas_albaranes_extraidos")
                .select("id,numero_albaran,fecha_albaran,importe_total,tipo_movimiento,descripcion")
                .eq("factura_id", factura.factura_id)
                .order("orden")
                .execute()
            )
            extracted_rows = extracted_response.data or []
        dates = [date.fromisoformat(row["fecha_albaran"]) for row in extracted_rows if row.get("fecha_albaran")]
        operational_rows = []
        ocupados: set[tuple[str, int]] = set()
        numeros_otras_facturas: set[str] = set()
        if dates:
            start = min(dates) - timedelta(days=VENTANA_FECHA_DIAS)
            end = max(dates) + timedelta(days=VENTANA_FECHA_DIAS)
            # 2BA: paginado; PostgREST corta cada respuesta (1.000 filas por defecto).
            operational_rows = leer_paginado(lambda: (
                self._cliente.table("albaranes")
                .select("id_contador,farmacia,id_proveedor,proveedor,numero_albaran,fecha,importe_puc,importe_pvp,estado,"
                        "id_recepcion")
                .eq("farmacia", factura.farmacia)
                .gte("fecha", start.isoformat())
                .lte("fecha", end.isoformat())
                .order("id_contador")
            ))
            ocupados, numeros_otras_facturas = self._contexto_exclusividad(factura, operational_rows)
            # 2BD (migracion 22): un albaran con revision AUSENTE_EN_FARMATIC abierta queda fuera
            # del casado. La base de datos lo vuelve a exigir al persistir.
            ausentes = self._albaranes_ausentes_en_farmatic(factura.farmacia)
            operational_rows = [row for row in operational_rows if int(row["id_contador"]) not in ausentes]
        candidates = tuple(
            CandidatoAlbaranSupabase(
                id_contador=int(row["id_contador"]),
                farmacia=str(row["farmacia"]),
                id_proveedor=conservar_id_proveedor(row["id_proveedor"]),
                proveedor=str(row["proveedor"]),
                numero_albaran=str(row["numero_albaran"]),
                fecha=date.fromisoformat(row["fecha"]),
                importe_puc=Decimal(str(row["importe_puc"])) if row.get("importe_puc") is not None else None,
                importe_pvp=Decimal(str(row["importe_pvp"])) if row.get("importe_pvp") is not None else None,
                estado=str(row["estado"]) if row.get("estado") is not None else None,
                id_recepcion=int(row["id_recepcion"]) if row.get("id_recepcion") is not None else None,
            )
            for row in operational_rows
        )
        documentaries = tuple(
            AlbaranDocumentalTrabajo(
                id=str(row["id"]),
                numero=str(row["numero_albaran"]) if row.get("numero_albaran") else None,
                fecha=date.fromisoformat(row["fecha_albaran"]) if row.get("fecha_albaran") else None,
                importe=Decimal(str(row["importe_total"])) if row.get("importe_total") is not None else None,
                sentido=str(row["tipo_movimiento"]) if row.get("tipo_movimiento") else None,
                concepto_literal=str(row["descripcion"]) if row.get("descripcion") else None,
            )
            for row in extracted_rows
        )
        # R15 (2BA): exclusividad entre facturas (reservas vigentes, numeros de otras facturas)
        # y entre lineas de la misma factura. La base de datos lo vuelve a exigir al persistir.
        matches = buscar_albaranes_factura(
            documentaries,
            candidates,
            proveedor_literal=provider_literal,
            farmatic_id_proveedor=farmatic_provider_id,
            ocupados=ocupados,
            numeros_otras_facturas=numeros_otras_facturas,
            r20_habilitada=self.r20_habilitada(),
            r21_habilitada=self.r21_habilitada(),
            # DECISION DE PIO (2026-12-08): FORMATO_COFARES encendida con la autoridad manual de Cofares; solo actua
            # si el proveedor canonico es COFARES.
            formato_cofares_habilitado=FORMATO_COFARES_HABILITADO,
        )
        # R17 (2BE, migracion 24) y R20 (migracion 36): una linea puede dar dos detalles UNO_A_VARIOS; R21 (39), de
        # dos a cuatro.
        details.extend(x for d, m in zip(documentaries, matches) for x in detalles_desde_busqueda(d, m))
        # R22 (Pio, 2026-11-24): cargo sin albaran anulado por su abono del mismo documento y concepto; falla cerrado.
        return aplicar_r22(details, documentaries, candidates)

    def _albaranes_ausentes_en_farmatic(self, farmacia: str) -> set[int]:
        """2BD: IdContador cuyo ultimo evento de presencia en ``albaranes_cambios`` es AUSENTE."""
        filas = leer_paginado(lambda: (
            self._cliente.table("albaranes_cambios")
            .select("id,id_contador,valor_nuevo")
            .eq("farmacia", farmacia)
            .eq("campo", "presencia")
            .order("id")
        ))
        ultimo: dict[int, str] = {}
        for fila in filas:
            ultimo[int(fila["id_contador"])] = fila["valor_nuevo"]
        return {contador for contador, valor in ultimo.items() if valor == "AUSENTE"}

    def _contexto_exclusividad(
        self,
        factura: FacturaTrabajo,
        operational_rows: list[dict[str, Any]],
    ) -> tuple[set[tuple[str, int]], set[str]]:
        """R15 (2BA, migracion 21): albaranes reservados por OTRAS facturas y numeros documentales ajenos."""
        ids = [int(row["id_contador"]) for row in operational_rows]
        ocupados: set[tuple[str, int]] = set()
        if ids:
            reservas = leer_paginado(lambda: (
                self._cliente.table("conciliacion_albaranes_reservados")
                .select("albaran_farmacia,albaran_id_contador,factura_id")
                .eq("albaran_farmacia", factura.farmacia)
                .gte("albaran_id_contador", min(ids))
                .lte("albaran_id_contador", max(ids))
                .order("albaran_id_contador")
            ))
            ocupados = {
                (str(r["albaran_farmacia"]), int(r["albaran_id_contador"]))
                for r in reservas if str(r["factura_id"]) != factura.factura_id
            }
        # Opcion 2 de R15: sin filtro de fecha ni de farmacia (mas numeros = mas conservador).
        lineas = leer_paginado(lambda: (
            self._cliente.table("facturas_albaranes_extraidos")
            .select("id,factura_id,numero_albaran")
            .order("id")
        ))
        numeros = {
            str(r["numero_albaran"]) for r in lineas
            if r.get("numero_albaran") and str(r["factura_id"]) != factura.factura_id
        }
        return ocupados, numeros

    def guardar_conciliacion(
        self,
        factura: FacturaTrabajo,
        worker_id: str,
        resultado: ResultadoConciliacion,
        *,
        disparador: str = "AUTOMATICO",
    ) -> str:
        """Cierre atomico (R6, migracion 18) con clave idempotente y replay seguro.

        Revalida la evidencia persistida antes de la unica escritura, que es la RPC
        transaccional ``cf_persistir_conciliacion``.
        """
        if disparador not in DISPARADORES_CONCILIACION:
            raise ValueError("disparador de conciliacion no admitido")
        # Revalidar evidencia persistida antes de la primera escritura.
        fila = (self._cliente.table("facturas")
                .select("normalizacion_ejecucion_id,farmacia")
                .eq("id", factura.factura_id).single().execute()).data
        if fila.get("farmacia") != factura.farmacia:
            raise ValueError("FARMACIA_DOCUMENTO_CONTRADICTORIA")
        ejecucion = (self._cliente.table("normalizacion_ejecuciones")
                     .select("resultado_json,documento_id")
                     .eq("id", fila.get("normalizacion_ejecucion_id"))
                     .single().execute()).data
        resultado_json = ejecucion.get("resultado_json")
        if tiene_referencias(resultado_json):
            # 28 (2BM): la barrera de farmacia revalida la lectura completa, reconstruida desde datos_extraidos.
            filas = (self._cliente.table("facturas")
                     .select("proyeccion_clave,datos_extraidos")
                     .eq("documento_id", ejecucion.get("documento_id"))
                     .execute()).data or []
            resultado_json = reconstruir_resultado_json(
                resultado_json, {f["proyeccion_clave"]: f["datos_extraidos"] for f in filas})
        validar_documento_antes_de_persistir(factura.farmacia, resultado_json)
        payload = payload_conciliacion(resultado)
        respuesta = self._cliente.rpc("cf_persistir_conciliacion", {
            "p_factura_id": factura.factura_id,
            "p_worker_id": worker_id,
            "p_disparador": disparador,
            "p_idempotency_key": clave_idempotente_conciliacion(
                factura.factura_id, disparador, payload),
            "p_resultado": payload,
        }).execute()
        return str(respuesta.data)

    def datos_para_enriquecer(self, factura_id: str) -> dict[str, Any]:
        """R12 (2AZ): lectura service_role de la factura, su documento y sus filas actuales."""
        factura = (self._cliente.table("facturas")
                   .select("id,documento_id,farmacia,numero_factura,fecha_factura,importe_total,proveedor_cif,"
                           "estado_conciliacion_cf,conciliacion_bloqueado_por,datos_extraidos")
                   .eq("id", factura_id).single().execute()).data
        documento = (self._cliente.table("documentos_facturas")
                     .select("id,farmacia,archivo_ruta,archivo_nombre,archivo_hash")
                     .eq("id", factura["documento_id"]).single().execute()).data
        albaranes = (self._cliente.table("facturas_albaranes_extraidos")
                     .select("numero_albaran").eq("factura_id", factura_id).execute()).data or []
        movimientos = (self._cliente.table("facturas_movimientos")
                       .select("descripcion_literal,sentido,importe").eq("factura_id", factura_id).execute()).data or []
        return {"factura": factura, "documento": documento, "albaranes": albaranes, "movimientos": movimientos}

    def enriquecer_factura(self, factura_id: str, worker_id: str, idempotency_key: str,
                           enriquecimiento: dict[str, Any]) -> Any:
        """R12 (2AZ, migracion 20): unica escritura, transaccional e idempotente."""
        return self._cliente.rpc("cf_enriquecer_factura", {
            "p_factura_id": factura_id,
            "p_worker_id": worker_id,
            "p_idempotency_key": idempotency_key,
            "p_enriquecimiento": enriquecimiento,
        }).execute().data

    def fallar_conciliacion(
        self,
        factura: FacturaTrabajo,
        codigo: str,
        detalle: str,
        worker_id: str,
        disparador: str = "AUTOMATICO",
    ) -> None:
        """Fallo con backoff (R7, migracion 18); sin claim del worker no cambia nada."""
        self._cliente.rpc("cf_registrar_fallo_conciliacion", {
            "p_factura_id": factura.factura_id,
            "p_worker_id": worker_id,
            "p_disparador": disparador,
            "p_error_codigo": codigo,
            "p_error_detalle": detalle,
            "p_clase_fallo": clasificar_fallo_conciliacion(codigo, detalle),
        }).execute()


DISPARADORES_CONCILIACION = frozenset({"AUTOMATICO", "MANUAL_ONE_SHOT"})


def payload_conciliacion(resultado: ResultadoConciliacion) -> dict[str, Any]:
    """Resultado serializable para ``cf_persistir_conciliacion`` (importes como texto).

    2BR (migracion 30): cada detalle lleva su importe del PDF, su importe de Farmatic, su diferencia y su estado
    POR LINEA (``valores_por_linea``); la BD los recalcula y rechaza el resultado si no coinciden. El resultado de
    la factura no cambia.
    """
    lineas = valores_por_linea(resultado.detalles)

    def texto(valor: Decimal | None) -> str | None:
        return None if valor is None else str(valor)

    payload = {
        "importe_factura": str(resultado.importe_factura),
        "importe_explicado": str(resultado.importe_explicado),
        "diferencia": str(resultado.diferencia),
        "tolerancia": str(resultado.tolerancia),
        "resultado": resultado.resultado,
        "detalles": [
            {
                "orden": orden,
                "factura_albaran_extraido_id": detalle.factura_albaran_extraido_id,
                "factura_movimiento_id": detalle.factura_movimiento_id,
                "albaran_farmacia": detalle.albaran_farmacia,
                "albaran_id_contador": detalle.albaran_id_contador,
                "coincidencia_numero_literal": detalle.coincidencia_numero_literal,
                "tipo_relacion": detalle.tipo_relacion.value,
                "importe_aplicado": str(detalle.importe_aplicado),
                "importe_documental": texto(linea.importe_documental),
                "importe_farmatic": texto(linea.importe_farmatic),
                "diferencia": texto(linea.diferencia),
                "estado": linea.estado,
                "provenance": dict(detalle.provenance),
            }
            for orden, (detalle, linea) in enumerate(zip(resultado.detalles, lineas), start=1)
        ],
    }
    if resultado.regla_tolerancia is not None:
        # R11 (2AZ): la BD recalcula y valida la tolerancia; se registra en provenance.
        payload["tolerancia_regla"] = dict(resultado.regla_tolerancia)
    return json.loads(json.dumps(payload, ensure_ascii=False, default=str))


def clave_idempotente_conciliacion(factura_id: str, disparador: str, payload: dict[str, Any]) -> str:
    """Misma evidencia -> misma clave (replay); evidencia distinta -> intento nuevo."""
    canonico = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return f"conciliacion:{factura_id}:{disparador}:{hashlib.sha256(canonico.encode()).hexdigest()}"
