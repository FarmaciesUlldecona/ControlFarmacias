"""medicion_m0.py (pruebas/auditoria_52, M0 de la 52) en PostgreSQL 17 local (DECISION DE PIO, 2026-12-19: contra
produccion solo scripts commiteados y revisados, tambien los de solo lectura).

Las lecturas van por la puerta del 2AT de verdad (``_Lector``, READ_ONLY REPEATABLE READ) contra una base de la
plantilla 54 (con la 49 y la 51 y su carga inicial). Se comprueba cada motivo, la relectura (SI que hay que
reconfirmar), la marca vigente (la ultima), la decision de destinatario del staging, que la salida no puede caer en el
repo y que el informe no lleva nombres de fichero. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import hashlib
import json
import uuid

import pytest

from pg17_local import ROOT, _lit
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_noche import _cargar, lectura_pg17  # noqa: F401 (fixture)

pytestmark = pytest.mark.pg17_local

DERMOFARM = "A08283624"
SIN_FILA = "A81948077"  # CIF valido sin fila en la carga inicial de la 51
NOMBRE_PERSONAL = "NOMBRE APELLIDO PRIVADO"
VALIDADORES_OK = {"CAMPOS": "OK", "EMISOR_CIF": "OK", "DESTINATARIO": "OK", "TRAMO": "OK", "RE_CORRESPONDE": "OK",
                  "SUMA_TRAMOS": "OK", "VENCIMIENTOS": "OK", "TEXTO": "OK", "DUDAS_LECTURA": "OK"}


def _sha(semilla: str) -> str:
    return hashlib.sha256(semilla.encode()).hexdigest()


def _factura_ia(numero, cif=DERMOFARM, fecha="15/10/2026", total="121.00", literal="Factura",
                vencimientos=(("15/11/2026", "121.00"),), **validadores):
    return {"emisor_nombre": "LABORATORIO ENSAYO", "emisor_cif": cif, "numero": numero, "fecha": fecha,
            "tipo_documento_literal": literal, "total_factura": total, "total_a_pagar": total,
            "vencimientos": [{"fecha": f, "importe": i} for f, i in vencimientos],
            "validacion": {"validadores": VALIDADORES_OK | validadores, "causas": [], "resultado": "AUTO_OK"}}


def _lectura(pg, sha, factura, leido_at="2026-12-20 09:00:00+00", resultado="AUTO_OK"):
    pg.sql("insert into public.cf_lecturas_ia (farmacia, pdf_sha256, numero_factura, leido_at, lectura, orquestador, "
           f"prompt, validadores, resultado) values ('PIO', {_lit(sha)}, {_lit(factura['numero'])}, "
           f"timestamptz {_lit(leido_at)}, {_lit(json.dumps(factura))}::jsonb, '0.10.0', 'v4', '2.7.0', "
           f"{_lit(resultado)})")


def _marca(pg, sha, numero, valor="SI", leido_at="2026-12-20 09:00:00+00", minuto=0):
    motivo = "null" if valor == "SI" else "'no cuadra'"
    pg.sql("insert into public.cf_lecturas_ia_confirmaciones (lectura_id, lectura_sha256, valor, motivo, actor, "
           f"origen, confirmado_at, registrado_at) select id, lectura_sha256, '{valor}', {motivo}, 'Pio', 'EXCEL', "
           f"now() - interval '1 hour', now() + interval '{minuto} minute' from public.cf_lecturas_ia "
           f"where pdf_sha256 = {_lit(sha)} and numero_factura = {_lit(numero)} "
           f"and leido_at = timestamptz {_lit(leido_at)}")


def _documento(pg, sha, estado="PROVEEDOR_NO_SOPORTADO"):
    doc = str(uuid.uuid4())
    ruta = f"PIO/DESEMBRE 26/1A DESENA/{NOMBRE_PERSONAL}.pdf"
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},'PIO',{_lit(NOMBRE_PERSONAL + '.pdf')},{_lit(ruta)},{_lit(sha)},"
           f"{_lit(estado)})")
    return doc


def _factura_bd(pg, cif, numero):
    doc, fid = _documento(pg, _sha("bd" + numero), "NORMALIZADA"), str(uuid.uuid4())
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": "PIO", "numero_factura": numero, "fecha_factura": "2026-10-15",
        "importe_total": "121.00", "proveedor_cif": cif, "proveedor_literal": "LABORATORIO ENSAYO",
        "categoria": "MERCANCIA", "tipo_documento": "FACTURA", "estado_normalizacion": "NORMALIZADA",
        "estado_conciliacion_cf": "PENDIENTE_CONCILIAR", "requiere_conciliacion_albaranes": "true",
        "proyeccion_clave": "clave-m0-" + fid, "datos_extraidos": "{}", "provenance": "{}",
    }
    pg.sql(f"insert into public.facturas({','.join(columnas)}) values ({','.join(_lit(x) for x in columnas.values())})")


def _medir(tmp_path, staging=None):
    modulo = _cargar("medicion_m0", ROOT / "pruebas/auditoria_52/medicion_m0.py")
    codigo = modulo.medir_y_escribir(tmp_path / "salida", staging)
    md = (tmp_path / "salida" / "m0_52.md").read_text(encoding="utf-8")
    texto = (tmp_path / "salida" / "m0_52.json").read_text(encoding="utf-8")
    return codigo, md, json.loads(texto), texto


def _por_numero(m):
    return {c["numero"]: c for c in m["candidatas"]}


def test_m0_mide_cada_motivo(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    casos = {
        "DF-OK-2": _factura_ia("DF-OK-2", fecha="20/10/2026"),
        "DF-OK-1": _factura_ia("DF-OK-1", cif="ES-A08.283.624", fecha="01/10/2026"),  # CIF normalizado
        "SIN-FILA": _factura_ia("SIN-FILA", cif=SIN_FILA),
        "INVALIDO": _factura_ia("INVALIDO", cif="A00000001"),
        "PERSONA": _factura_ia("PERSONA", cif="PERSONA_FISICA"),
        "DESCUADRE": _factura_ia("DESCUADRE", SUMA_TRAMOS="DESCUADRE"),
        "SIN-RE": _factura_ia("SIN-RE", RE_CORRESPONDE=None),  # validador ausente: falla cerrado
        "SIN-TIPO": _factura_ia("SIN-TIPO", literal="Factura de abono"),
        "SIN-VENC": _factura_ia("SIN-VENC", vencimientos=(("15/11/2026", None),)),
        "OTRA": _factura_ia("OTRA", DESTINATARIO="OTRA_FARMACIA"),
        "REPETIDA": _factura_ia("REPETIDA"),
        "NORMALIZADO": _factura_ia("NORMALIZADO"),
        "SIN-DOC": _factura_ia("SIN-DOC"),
        "EN-REVISION": _factura_ia("EN-REVISION"),  # 1.1.0: con el SI de Pio, pero la lectura no es AUTO_OK
    }
    for numero, f in casos.items():
        sha = _sha(numero)
        _lectura(pg, sha, f, resultado="REVISION" if numero == "EN-REVISION" else "AUTO_OK")
        _marca(pg, sha, numero)
        if numero == "NORMALIZADO":
            _documento(pg, sha, "NORMALIZADA")
        elif numero != "SIN-DOC":
            _documento(pg, sha, "REVISION" if numero == "DF-OK-2" else "PROVEEDOR_NO_SOPORTADO")
    _factura_bd(pg, "esa08283624", "REPETIDA")  # el trigger de la 54 lo guarda normalizado
    # Un PDF con dos facturas y un vencimiento comun; las dos con SI.
    comun = [_factura_ia(n, total="50.00", vencimientos=(("15/11/2026", "100.00"),),
                         VENCIMIENTOS="OK_VENCIMIENTO_COMUN") for n in ("COMUN-1", "COMUN-2")]
    for f in comun:
        _lectura(pg, _sha("comun"), f)
        _marca(pg, _sha("comun"), f["numero"])
    _documento(pg, _sha("comun"))
    codigo, md, m, _ = _medir(tmp_path)
    assert codigo == 0 and m["transaction_read_only"] == "on"
    p = _por_numero(m)
    assert p["DF-OK-1"]["motivos"] == [] and p["DF-OK-2"]["motivos"] == []
    assert p["DF-OK-1"]["cif"] == DERMOFARM and p["DF-OK-1"]["fila"] == "DERMOFARM"
    assert p["DF-OK-1"]["tipo"] == "FACTURA" and p["DF-OK-1"]["vencimientos"] == [["2026-11-15", "121.00", "LEÍDO"]]
    esperado = {"SIN-FILA": ["SIN_FILA_CASHFLOW"], "INVALIDO": ["CIF_INVALIDO"], "PERSONA": ["CIF_PERSONA_FISICA"],
                "DESCUADRE": ["CUADRE_FISCAL"], "SIN-RE": ["CUADRE_FISCAL"], "SIN-TIPO": ["TIPO_NO_DETERMINABLE"],
                "SIN-VENC": ["SIN_VENCIMIENTO_COMPLETO"], "OTRA": ["DESTINATARIO_OTRA_FARMACIA"],
                "REPETIDA": ["YA_EXISTE"], "NORMALIZADO": ["DOCUMENTO_EN_NORMALIZADA"], "SIN-DOC": ["SIN_DOCUMENTO"],
                "COMUN-1": ["VENCIMIENTO_COMUN"], "COMUN-2": ["VENCIMIENTO_COMUN"], "EN-REVISION": ["NO_AUTO_OK"]}
    assert {k: p[k]["motivos"] for k in esperado} == esperado
    assert (m["confirmadas_si"], m["pasan"], m["dermofarm_pasan"]) == (16, 2, 2)
    # Propuesta de Dermofarm: las mas antiguas primero.
    assert [c["numero"] for c in m["dermofarm_propuesta"]] == ["DF-OK-1", "DF-OK-2"]
    assert md.splitlines()[0] == "M0: 2 de 16 pasan"
    assert p["PERSONA"]["proveedor"] == "PERSONA_FISICA" and p["PERSONA"]["cif"] is None


def test_pdf_a_medias_relectura_y_marca_vigente(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    # PDF con dos facturas: solo una con SI.
    medias = _sha("medias")
    for n in ("MEDIAS-1", "MEDIAS-2"):
        _lectura(pg, medias, _factura_ia(n))
    _marca(pg, medias, "MEDIAS-1")
    _documento(pg, medias)
    # Relectura: el SI de la lectura antigua no vale; la vigente esta sin marca.
    releido = _sha("releido")
    _lectura(pg, releido, _factura_ia("RELEIDA"), leido_at="2026-12-19 09:00:00+00")
    _marca(pg, releido, "RELEIDA", leido_at="2026-12-19 09:00:00+00")
    _lectura(pg, releido, _factura_ia("RELEIDA", total="121.01"), leido_at="2026-12-20 09:00:00+00")
    _documento(pg, releido)
    # SI y despues NO: la vigente es la ultima (NO).
    cambia = _sha("cambia")
    _lectura(pg, cambia, _factura_ia("CAMBIA"))
    _marca(pg, cambia, "CAMBIA", "SI")
    _marca(pg, cambia, "CAMBIA", "NO", minuto=1)
    _documento(pg, cambia)
    _, _, m, _ = _medir(tmp_path)
    assert _por_numero(m)["MEDIAS-1"]["motivos"] == ["PDF_A_MEDIAS"]
    assert set(_por_numero(m)) == {"MEDIAS-1"}
    assert m["reconfirmar"] == 1
    assert m["marcas_vigentes"] == {"SI": 1, "SIN_MARCA": 2, "NO": 1}
    assert (m["lecturas"], m["vigentes"], m["pdfs"]) == (5, 4, 3)


def test_decision_de_destinatario_del_staging(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    shas = {}
    for n, destinatario in (("DECIDIDA-PIO", "AUSENTE"), ("POR-CUENTA", "OK"), ("SIN-DECISION", "AUSENTE")):
        shas[n] = _sha(n)
        _lectura(pg, shas[n], _factura_ia(n, DESTINATARIO=destinatario))
        _marca(pg, shas[n], n)
        _documento(pg, shas[n])
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "destinatario_pio.json").write_text(json.dumps({
        shas["DECIDIDA-PIO"]: {"decision": "PIO", "fecha": "2026-12-18"},
        shas["POR-CUENTA"]: {"decision": "PIO_POR_CUENTA_DE_RITA", "fecha": "2026-12-18"}}), encoding="utf-8")
    _, md, m, _ = _medir(tmp_path, staging)
    p = _por_numero(m)
    assert p["DECIDIDA-PIO"]["motivos"] == []
    assert p["POR-CUENTA"]["motivos"] == ["DESTINATARIO_PIO_POR_CUENTA_DE_RITA"]
    assert p["SIN-DECISION"]["motivos"] == ["DESTINATARIO_AUSENTE"]
    assert m["con_destinatarios_del_staging"] is True and "staging: sí" in md


def test_el_informe_no_lleva_nombres_de_fichero(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    sha = _sha("privado")
    _lectura(pg, sha, _factura_ia("PRIV-1"))
    _marca(pg, sha, "PRIV-1")
    _documento(pg, sha)
    _, md, m, texto = _medir(tmp_path)
    assert m["pasan"] == 1
    assert NOMBRE_PERSONAL not in md and NOMBRE_PERSONAL not in texto
    assert sha not in md and sha not in texto and sha[:12] in md


def test_la_salida_no_puede_ir_al_repositorio(lectura_pg17):
    lectura_pg17("54")
    modulo = _cargar("medicion_m0", ROOT / "pruebas/auditoria_52/medicion_m0.py")
    with pytest.raises(SystemExit, match="SALIDA_DENTRO_DEL_REPOSITORIO"):
        modulo.medir_y_escribir(ROOT / "informes_m0")
    assert not (ROOT / "informes_m0").exists()
