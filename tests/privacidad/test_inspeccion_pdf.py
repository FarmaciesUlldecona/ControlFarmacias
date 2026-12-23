"""Barrera de datos personales, commit 1 (decision de Pio del 2026-12-16): el modulo de inspeccion de PDF solo devuelve
agregados. Los PDF son sinteticos, con datos personales FICTICIOS: ninguna salida puede contenerlos."""
from __future__ import annotations

import hashlib
import json

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.privacidad import inspeccion_pdf as ip

# Datos personales ficticios (formatos validos, personas inexistentes).
NOMBRE = "ZACARIAS FICTICIO PEREZ"
NIF = "12345678Z"
IBAN = "ES91 2100 0418 4502 0005 1332"
CORREO = "prueba.ficticia@ejemplo.test"
TELEFONO = "612 345 678"
CALLE = "CALLE INVENTADA 99"
SECRETOS = (NOMBRE, "ZACARIAS", "FICTICIO", NIF, IBAN, IBAN.replace(" ", ""), CORREO, TELEFONO, CALLE, "INVENTADA")

# (y en puntos PDF desde abajo, texto). Pagina A4: 842 de alto. Cabecera = y > 673; pie = y < 126.
LINEAS = [
    (800, f"CLIENTE {NOMBRE}"),
    (780, f"NIF {NIF}"),
    (760, CALLE),
    (740, f"TEL {TELEFONO} {CORREO}"),
    (600, "SSS CREMA HIDRATANTE 50ML 12,40"),
    (580, "SSS GEL LIMPIADOR 200ML 9,10"),
    (560, "CUM GINE INTIMO 7,80"),
    (540, "PORTES 1,00"),
    (100, f"IBAN {IBAN}"),
]


def _pdf(lineas) -> bytes:
    """PDF de una pagina con texto Helvetica en posiciones fijas (sin dependencias)."""
    def lit(t):
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    contenido = " ".join(f"BT /F1 10 Tf 1 0 0 1 50 {y} Tm ({lit(t)}) Tj ET" for y, t in lineas)
    objetos = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> "
        "/Contents 4 0 R >>",
        f"<< /Length {len(contenido)} >>\nstream\n{contenido}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    salida, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    salida += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return salida


@pytest.fixture
def pdf(tmp_path):
    ruta = tmp_path / "factura_ficticia.pdf"
    ruta.write_bytes(_pdf(LINEAS))
    return ruta


def _sin_secretos(salida) -> str:
    texto = salida if isinstance(salida, str) else json.dumps(salida, ensure_ascii=False)
    for secreto in SECRETOS:
        assert secreto not in texto, "dato personal ficticio en la salida"
    return texto


def test_recuentos_por_literal_y_zona_sin_texto(pdf):
    salida = ip.inspeccionar(pdf, patrones=["SSS|CUM"])
    _sin_secretos(salida)
    assert salida["paginas"] == 1 and salida["con_posicion"] is True
    assert salida["sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()
    entrada = salida["patrones"]["SSS|CUM"]
    assert entrada == {"lineas": 3, "por_pagina": {"1": 3}, "por_zona": {"CUERPO": 3},
                       "por_literal": {"CUM": 1, "SSS": 2}}


def test_patron_general_solo_cuenta(pdf):
    salida = ip.inspeccionar(pdf, patrones=[r"[A-Z]{3,}", r"\d+,\d\d", r".*"])
    _sin_secretos(salida)
    for entrada in salida["patrones"].values():
        assert "por_literal" not in entrada
    assert salida["patrones"][r"\d+,\d\d"]["lineas"] == 4
    assert salida["patrones"][r"[A-Z]{3,}"]["por_zona"] == {"CABECERA": 4, "CUERPO": 4, "PIE": 1}


def test_prefijos_del_cuerpo_repetidos(pdf):
    salida = ip.inspeccionar(pdf, prefijos=3)
    _sin_secretos(salida)
    # Solo cuerpo y solo los repetidos: CUM y POR (una vez) no salen; la cabecera tampoco.
    assert salida["prefijos_cuerpo"] == {"SSS": 2}


def test_hash_de_un_campo_sin_verlo(pdf, tmp_path, monkeypatch):
    clave = tmp_path / "clave" / "clave.bin"
    monkeypatch.setattr(ip, "CLAVE_HASH", clave)  # nunca la clave real
    salida = ip.inspeccionar(pdf, hash_patron=r"NIF (\w+)")
    _sin_secretos(salida)
    assert len(clave.read_bytes()) == 32
    (valor, n), = salida["hashes"].items()
    assert n == 1 and valor == ip.hash_corto(NIF, clave.read_bytes())
    # Con clave: no es el sha256 sin sal (recuperable por fuerza bruta) y se mantiene entre ejecuciones.
    assert valor != hashlib.sha256(NIF.encode()).hexdigest()[:ip.LARGO_HASH]
    assert ip.inspeccionar(pdf, hash_patron=r"NIF (\w+)")["hashes"] == salida["hashes"]


def test_clave_hash_no_valida(pdf, tmp_path, monkeypatch):
    clave = tmp_path / "clave.bin"
    clave.write_bytes(b"corta")
    monkeypatch.setattr(ip, "CLAVE_HASH", clave)
    with pytest.raises(ip.ErrorInspeccion, match="^CLAVE_HASH_NO_VALIDA$"):
        ip.inspeccionar(pdf, hash_patron=r"NIF (\w+)")


@pytest.mark.parametrize("kwargs, codigo", [
    ({"hash_patron": r"NIF \w+"}, "HASH_PATRON_SIN_UN_GRUPO"),
    ({"hash_patron": r"(a)(b)"}, "HASH_PATRON_SIN_UN_GRUPO"),
    ({"hash_patron": "("}, "HASH_PATRON_NO_VALIDO"),
    ({"patrones": ["["]}, "PATRON_NO_VALIDO"),
    ({"prefijos": 5}, "PREFIJOS_FUERA_DE_RANGO"),
    ({"prefijos": -1}, "PREFIJOS_FUERA_DE_RANGO"),
])
def test_parametros_no_validos(pdf, kwargs, codigo):
    with pytest.raises(ip.ErrorInspeccion, match=f"^{codigo}$"):
        ip.inspeccionar(pdf, **kwargs)


def test_sin_cajas_alineadas_cuenta_sin_posicion(pdf, monkeypatch):
    from src.facturas.motor_local.backend import pdfium as backend

    def falla(self, ruta):
        raise backend.ErrorLecturaPdf("Texto y cajas de caracteres no estan alineados (pagina 1)")

    monkeypatch.setattr(backend.BackendPdfium, "cargar_pdf", falla)
    salida = ip.inspeccionar(pdf, patrones=["SSS|CUM"], prefijos=3)
    _sin_secretos(salida)
    assert salida["con_posicion"] is False
    assert salida["patrones"]["SSS|CUM"]["por_zona"] == {"SIN_POSICION": 3}
    assert salida["prefijos_cuerpo"] == {}  # sin posicion no hay cuerpo


def test_enmascarar():
    texto = f"{NOMBRE} {NIF} {IBAN} {CORREO} {TELEFONO} X1234567L B12345678 SSS CREMA 50ML"
    salida = ip.enmascarar(texto)
    for secreto in (NIF, IBAN, CORREO, TELEFONO, "X1234567L", "B12345678"):
        assert secreto not in salida
    assert "SSS CREMA 50ML" in salida
    for autoridad in AUTORIDADES_DOCUMENTALES_FARMACIA.values():
        assert autoridad.nif not in ip.enmascarar(f"NIF {autoridad.nif}")
        for nombre in autoridad.nombres:
            enmascarado = ip.enmascarar(nombre)
            palabras = [p for p in nombre.replace(",", " ").split() if len(p) >= 3]
            assert palabras and all(p not in enmascarado for p in palabras)


def test_localizar_congelada_y_espejo(tmp_path):
    contenido = _pdf([(600, "SSS")])
    sha = hashlib.sha256(contenido).hexdigest()
    congelados, espejo = tmp_path / "congelados", tmp_path / "espejo"
    congelados.mkdir()
    (espejo / "MES").mkdir(parents=True)
    (espejo / "MES" / "a.PDF").write_bytes(contenido)
    assert ip.localizar(sha[:10], raices=(espejo,), congelados=congelados) == espejo / "MES" / "a.PDF"
    (congelados / f"{sha}.pdf").write_bytes(contenido)
    assert ip.localizar(sha[:10].upper(), raices=(espejo,), congelados=congelados) == congelados / f"{sha}.pdf"
    # Copia congelada alterada: no se usa.
    (congelados / f"{sha}.pdf").write_bytes(contenido + b"\n")
    assert ip.localizar(sha[:10], raices=(espejo,), congelados=congelados) == espejo / "MES" / "a.PDF"


@pytest.mark.parametrize("prefijo, codigo", [("abc", "SHA_NO_VALIDO"), ("zzzzzzzz", "SHA_NO_VALIDO"),
                                             ("00000000", "PDF_NO_ENCONTRADO")])
def test_localizar_errores(tmp_path, prefijo, codigo):
    with pytest.raises(ip.ErrorInspeccion, match=f"^{codigo}$"):
        ip.localizar(prefijo, raices=(tmp_path,), congelados=tmp_path / "no")


def test_localizar_ambiguo(tmp_path, monkeypatch):
    for i in range(2):
        (tmp_path / f"{i}.pdf").write_bytes(_pdf([(600, f"SSS {i}")]))

    original = hashlib.sha256

    class Sha:
        def __init__(self, datos):
            self.datos = datos

        def hexdigest(self):
            return "abcdef01" + original(self.datos).hexdigest()[8:]

    monkeypatch.setattr(ip.hashlib, "sha256", Sha)
    with pytest.raises(ip.ErrorInspeccion, match="^SHA_AMBIGUO$"):
        ip.localizar("abcdef01", raices=(tmp_path,), congelados=tmp_path / "no")


def test_cli_ruta(pdf, capsys):
    assert ip.main(["--ruta", str(pdf), "--patron", "SSS|CUM", "--prefijos", "3"]) == 0
    salida = _sin_secretos(capsys.readouterr().out)
    assert json.loads(salida)["patrones"]["SSS|CUM"]["lineas"] == 3


def test_cli_pdf_roto_sin_texto(tmp_path, capsys):
    roto = tmp_path / "roto.pdf"
    roto.write_bytes(b"%PDF-1.4\n" + f"{NOMBRE} {NIF}".encode() + b"\nno es un pdf\n")
    assert ip.main(["--ruta", str(roto)]) == 2
    salida = _sin_secretos(capsys.readouterr().out)
    assert json.loads(salida)["error"].startswith("PDF_NO_LEGIBLE:")


def test_cli_error_interno_sin_traza(pdf, capsys, monkeypatch):
    def revienta(*a, **k):
        raise RuntimeError(f"texto con {NOMBRE}")

    monkeypatch.setattr(ip, "inspeccionar", revienta)
    assert ip.main(["--ruta", str(pdf)]) == 2
    out, err = capsys.readouterr()
    _sin_secretos(out + err)
    assert json.loads(out) == {"error": "ERROR_INTERNO:RuntimeError"}


def test_cli_ruta_inexistente(tmp_path, capsys):
    assert ip.main(["--ruta", str(tmp_path / "no.pdf")]) == 2
    assert json.loads(capsys.readouterr().out) == {"error": "PDF_NO_ENCONTRADO"}
