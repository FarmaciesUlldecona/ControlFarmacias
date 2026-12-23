"""Barrera de datos personales, commit 2 (DECISIÓN DE PIO, 2026-12-16): ``.claude/hooks/barrera_texto_pdf.py`` y su
enganche al final de ``barreras_agentes.decidir``. Las tres vías (shell, escritura, lectura) y --tb corta en pytest."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
HOOKS = RAIZ / ".claude" / "hooks"
RUTA_POLITICA = RAIZ / ".claude" / "agentes" / "politica.json"
PY = "./.venv/Scripts/python.exe"


def _cargar(nombre):
    anterior = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        if str(HOOKS) not in sys.path:
            sys.path.insert(0, str(HOOKS))
        spec = importlib.util.spec_from_file_location(nombre, HOOKS / f"{nombre}.py")
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
    finally:
        sys.dont_write_bytecode = anterior
    return modulo


barrera = _cargar("barrera_texto_pdf")
barreras = _cargar("barreras_agentes")
TEXTO, TB = barrera.MOTIVO_TEXTO, barrera.MOTIVO_TB


def _hook(tool_name, tool_input, agente=None):
    """La decisión completa de barreras_agentes (sesión principal o subagente), con el proyecto real."""
    entrada = {"tool_name": tool_name, "tool_input": tool_input, "cwd": str(RAIZ)}
    if agente is not None:
        entrada["agent_type"] = agente
    return barreras.decidir(entrada, json.loads(RUTA_POLITICA.read_text(encoding="utf-8")))


@pytest.mark.parametrize("agente", [None, "general-purpose", "Explore"])
@pytest.mark.parametrize("herramienta, entrada, motivo", [
    ("Bash", {"command": 'pdftotext "C:/GoogleDrive/FACTURES PIO/x.pdf" -'}, "texto_pdf_en_claro"),
    ("Read", {"file_path": r"C:\GoogleDrive\FACTURES PIO\x.pdf"}, "texto_pdf_en_claro"),
    ("PowerShell", {"command": f"{PY} -m pytest tests/ -q"}, "pytest_sin_tb_corta"),
    ("Bash", {"command": "cat ~/AppData/Local/ControlFarmacias/clave_inspeccion_pdf.bin"}, "clave_hash_pdf"),
])
def test_enganchada_al_final_de_decidir(herramienta, entrada, motivo, agente):
    decision = _hook(herramienta, entrada, agente)
    assert (decision.codigo, decision.motivo) == (2, motivo)


def test_enganche_permite_lo_normal():
    assert _hook("PowerShell", {"command": f"{PY} -m pytest tests/ -q --tb=line"}).codigo == 0
    assert _hook("Read", {"file_path": str(RAIZ / "src" / "privacidad" / "inspeccion_pdf.py")}).codigo == 0


class _Rota:
    @staticmethod
    def decidir(*a, **k):
        raise RuntimeError("fallo")


@pytest.mark.parametrize("modulo", [_Rota, None], ids=["error_al_decidir", "error_al_importar"])
def test_un_error_de_la_barrera_bloquea_salvo_para_corregirla(monkeypatch, modulo):
    # None en sys.modules: el import falla (ImportError), como con un error de sintaxis en el fichero.
    monkeypatch.setitem(sys.modules, "barrera_texto_pdf", modulo)
    decision = _hook("Bash", {"command": "git status"})
    assert (decision.codigo, decision.motivo) == (2, "error_barrera_texto_pdf")
    # Las demás barreras siguen funcionando con la nuestra rota.
    assert _hook("Read", {"file_path": str(RAIZ / ".env")}).motivo == "env"
    # La barrera rota no impide arreglarla.
    arreglo = {"file_path": str(HOOKS / "barrera_texto_pdf.py"), "old_string": "a", "new_string": "b"}
    assert _hook("Edit", arreglo).codigo == 0


@pytest.fixture
def proyecto(tmp_path):
    """Proyecto falso con un test que usa el espejo, otro que no y un módulo que extrae y muestra."""
    raiz = tmp_path / "Programa"
    (raiz / "tests").mkdir(parents=True)
    (raiz / "tests" / "test_con_espejo.py").write_text("from espejo_local import pdf_por_sha\n", encoding="utf-8")
    (raiz / "tests" / "test_sintetico.py").write_text("def test_a():\n    assert 1\n", encoding="utf-8")
    (raiz / "src" / "x").mkdir(parents=True)
    (raiz / "src" / "x" / "volcar.py").write_text(
        "from src.facturas.motor_local.backend.pdfium import BackendPdfium\n"
        "print(BackendPdfium().cargar_pdf('a.pdf').paginas[0].texto)\n", encoding="utf-8")
    (raiz / "src" / "privacidad").mkdir(parents=True)
    (raiz / "src" / "privacidad" / "inspeccion_pdf.py").write_text(
        "print(cargar_pdf)  # el modulo aprobado\n", encoding="utf-8")
    return raiz


def _shell(comando, proyecto, cwd=None):
    return barrera.decidir("Bash", {"command": comando}, str(cwd or proyecto), str(proyecto))


def _motivo(resultado):
    return None if resultado is None else resultado[0]


# 1. Shell


@pytest.mark.parametrize("comando", [
    f'{PY} -B -c "import pypdfium2 as p; d=p.PdfDocument(\'x.pdf\'); print(d[0].get_textpage().get_text_range())"',
    "python - <<EOF\nfrom src.facturas.motor_local.backend.pdfium import BackendPdfium\n"
    "print(BackendPdfium().cargar_pdf('a.pdf').paginas[0].texto)\nEOF",
    "@'\nimport fitz\nfor p in fitz.open('a.pdf'): print(p.get_text())\n'@ | python -",
    f"{PY} -c \"import pdfplumber; print(pdfplumber.open('a.pdf').pages[0].extract_text())\"",
    f'{PY} -c "print(open(\'a.pdf\').read()); x = 1; cargar_pdf',  # comillas sin cerrar: falla cerrado
    'pdftotext "C:/GoogleDrive/FACTURES PIO/x.pdf" -',
    '& "C:\\Program Files\\poppler\\bin\\pdftotext.exe" a.pdf salida.txt',
    "strings factura.pdf",
    "qpdf --qdf a.pdf b.pdf",
    "ls x; pdfinfo a.pdf",
    'cat "C:/GoogleDrive/FACTURES PIO/x.pdf"',
    "Get-Content C:\\x\\factura.pdf -TotalCount 40",
    "Select-String -Path C:\\x\\*.pdf -Pattern IBAN",
    "type C:\\scratch\\texto_dermofarm.txt",
    "head -50 volcado_pdf_hefame.txt",
])
def test_shell_bloqueado(proyecto, comando):
    assert _motivo(_shell(comando, proyecto)) == TEXTO


@pytest.mark.parametrize("comando", [
    f'{PY} -B -m src.privacidad.inspeccion_pdf --sha 0108b6ae --patron "SSS|CUM" --prefijos 3',
    "git log -S cargar_pdf --oneline",
    "ls C:/GoogleDrive/*.pdf",
    "Get-ChildItem C:\\GoogleDrive -Filter *.pdf | Measure-Object",
    "Get-FileHash C:\\x\\a.pdf -Algorithm SHA256",
    "grep -c PASS informe.json",
    f"{PY} -B pruebas/auditoria_m51_cif_fila/preflight_readonly.py precondiciones C:/x/p.json",
    "Add-Type -AssemblyName System.Drawing",
    "git status --short",
])
def test_shell_permitido(proyecto, comando):
    assert _shell(comando, proyecto) is None


def test_script_por_ruta_que_extrae_y_muestra(proyecto, tmp_path):
    script = tmp_path / "scratch" / "lineas.py"
    script.parent.mkdir()
    script.write_text("import pypdfium2 as p\nd = p.PdfDocument('a.pdf')\n"
                      "print(d[0].get_textpage().get_text_range())\n", encoding="utf-8")
    assert _motivo(_shell(f"{PY} -B {script}", proyecto)) == TEXTO
    assert _motivo(_shell(f'python "{script}" --x 1', proyecto)) == TEXTO
    # Sin salida por consola (escribe agregados a un fichero) o sin extracción: se permite.
    script.write_text("import pypdfium2 as p\nn = len(p.PdfDocument('a.pdf'))\nopen('n.json','w').write(str(n))\n",
                      encoding="utf-8")
    assert _shell(f"{PY} -B {script}", proyecto) is None
    script.write_text("print('hola')\n", encoding="utf-8")
    assert _shell(f"{PY} -B {script}", proyecto) is None


def test_modulo_que_extrae_y_muestra(proyecto):
    assert _motivo(_shell(f"{PY} -B -m src.x.volcar", proyecto)) == TEXTO
    # El módulo aprobado no se bloquea aunque nombre las funciones.
    assert _shell(f"{PY} -B -m src.privacidad.inspeccion_pdf --ruta a.pdf", proyecto) is None
    assert _shell(f"{PY} -B src/privacidad/inspeccion_pdf.py --ruta a.pdf", proyecto) is None


# pytest y --tb


@pytest.mark.parametrize("comando", [
    f"{PY} -m pytest tests/ -q",
    f"{PY} -m pytest tests/ -q --tb=long",
    f"{PY} -m pytest tests/ -q --tb=short -p no:cacheprovider",
    f'{PY} -m pytest tests/ -m "not pg17_local" -q 2>&1 | Select-Object -Last 3',
    f"{PY} -m pytest tests/test_con_espejo.py -q",
    f"{PY} -m pytest tests/test_con_espejo.py::test_a -k cargar_pdf",
    f"{PY} -m pytest -q",
    "pytest",
])
def test_pytest_sobre_pdf_del_drive_sin_tb_corta(proyecto, comando):
    assert _motivo(_shell(comando, proyecto)) == TB


@pytest.mark.parametrize("comando", [
    f"{PY} -m pytest tests/ -q --tb=line",
    f"{PY} -m pytest tests/ -q --tb=no",
    f"{PY} -m pytest tests/ -q --tb line --basetemp=C:/x",
    f'{PY} -m pytest tests/ -m "not pg17_local" -q --tb=line -p no:cacheprovider --basetemp C:/x 2>&1 | '
    f"Select-Object -Last 3",
    f"{PY} -m pytest tests/test_sintetico.py -q",
    f"{PY} -m pytest tests/test_sintetico.py::test_a -k cargar_pdf --basetemp C:/x",
    f"{PY} -m pytest tests/no_existe.py -q",  # no existe: pytest no lee nada
])
def test_pytest_permitido(proyecto, comando):
    assert _shell(comando, proyecto) is None


# 2. Escritura


def test_escritura_de_script_fuera_del_repositorio(proyecto, tmp_path):
    fuera = str(tmp_path / "scratch" / "lineas.py")
    dentro = str(proyecto / "src" / "nuevo.py")
    con_ambas = "import pypdfium2\nprint(pypdfium2.PdfDocument('a.pdf')[0].get_textpage().get_text_range())\n"
    assert _motivo(barrera.decidir("Write", {"file_path": fuera, "content": con_ambas}, str(proyecto),
                                   str(proyecto))) == TEXTO
    assert _motivo(barrera.decidir("Write", {"file_path": fuera.replace(".py", ".ps1"), "content": con_ambas},
                                   str(proyecto), str(proyecto))) == TEXTO
    # Sin salida, en el repositorio o en un documento: se permite.
    assert barrera.decidir("Write", {"file_path": fuera, "content": "x = cargar_pdf('a')\n"}, str(proyecto),
                           str(proyecto)) is None
    assert barrera.decidir("Write", {"file_path": dentro, "content": con_ambas}, str(proyecto), str(proyecto)) is None
    assert barrera.decidir("Write", {"file_path": fuera.replace(".py", ".md"), "content": con_ambas},
                           str(proyecto), str(proyecto)) is None


def test_edit_que_anade_la_salida_a_un_script_que_extrae(proyecto, tmp_path):
    script = tmp_path / "scratch" / "lineas.py"
    script.parent.mkdir()
    script.write_text("import pypdfium2\nt = pypdfium2.PdfDocument('a.pdf')[0].get_textpage().get_text_range()\n",
                      encoding="utf-8")
    entrada = {"file_path": str(script), "old_string": "t = ", "new_string": "print(t)"}
    assert _motivo(barrera.decidir("Edit", entrada, str(proyecto), str(proyecto))) == TEXTO
    entrada["new_string"] = "n = len(t)"
    assert barrera.decidir("Edit", entrada, str(proyecto), str(proyecto)) is None


# 3. Lectura


@pytest.mark.parametrize("ruta", [
    r"C:\GoogleDrive\FACTURES PIO\DESEMBRE 26\1A DESENA\x.pdf",
    r"C:\GoogleDrive\FACTURES PIO\x.PDF",
    r"C:\GoogleDrive\notas.txt",
    r"C:\ControlFarmacias\bancos_congelados\0108b6ae.pdf",
])
def test_read_de_pdf_del_drive(proyecto, ruta):
    assert _motivo(barrera.decidir("Read", {"file_path": ruta}, str(proyecto), str(proyecto))) == TEXTO


def test_read_de_volcados(proyecto, tmp_path):
    def leer(ruta):
        return _motivo(barrera.decidir("Read", {"file_path": str(ruta)}, str(proyecto), str(proyecto)))

    assert leer(tmp_path / "scratch" / "texto_dermofarm.txt") == TEXTO
    assert leer(tmp_path / "scratch" / "volcado_PDF.txt") == TEXTO
    assert leer(tmp_path / "scratch" / "notas.txt") is None
    assert leer(proyecto / "tests" / "datos" / "texto_esperado.txt") is None  # en el repositorio
    assert leer(tmp_path / "otros" / "manual.pdf") is None  # fuera del Drive y de la copia congelada
    assert leer(proyecto / "src" / "x" / "volcar.py") is None


@pytest.mark.parametrize("entrada", [
    {"pattern": "IBAN", "path": r"C:\GoogleDrive\FACTURES PIO"},
    {"pattern": "IBAN", "path": "C:\\"},
    {"pattern": "IBAN", "path": r"C:\ControlFarmacias\bancos_congelados"},
    {"pattern": "IBAN", "glob": "*.pdf"},
    {"pattern": "IBAN", "type": "pdf"},
])
def test_grep_sobre_pdf(proyecto, entrada):
    assert _motivo(barrera.decidir("Grep", entrada, str(proyecto), str(proyecto))) == TEXTO


@pytest.mark.parametrize("herramienta, entrada", [
    ("Read", {"file_path": r"C:\Users\Usuari\AppData\Local\ControlFarmacias\clave_inspeccion_pdf.bin"}),
    ("Bash", {"command": "xxd ~/AppData/Local/ControlFarmacias/Clave_Inspeccion_PDF.bin"}),
    ("PowerShell", {"command": "Get-Content $env:LOCALAPPDATA\\ControlFarmacias\\clave_inspeccion_pdf.bin"}),
    ("Grep", {"pattern": "x", "path": r"C:\Users\Usuari\AppData\Local\ControlFarmacias\clave_inspeccion_pdf.bin"}),
    ("Glob", {"pattern": "**/clave_inspeccion_pdf*"}),
])
def test_clave_de_los_hashes_bloqueada(proyecto, herramienta, entrada):
    assert _motivo(barrera.decidir(herramienta, entrada, str(proyecto), str(proyecto))) == barrera.MOTIVO_CLAVE


def test_grep_normal_permitido(proyecto):
    assert barrera.decidir("Grep", {"pattern": "cargar_pdf", "glob": "*.py"}, str(proyecto), str(proyecto)) is None
    assert barrera.decidir("Glob", {"pattern": "**/*.pdf", "path": r"C:\GoogleDrive"}, str(proyecto),
                           str(proyecto)) is None
