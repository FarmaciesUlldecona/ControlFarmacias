"""Tests de los hooks del piloto de subagentes (.claude/hooks, 2026-10-23).

Cubren barreras_agentes.py (PreToolUse), registrar_uso_agente.py
(SubagentStop) y estado_git.py. Ningún test conecta con Farmatic ni con
Supabase; la huella de Git se prueba en un repositorio temporal.
"""

import importlib.util
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parents[1]
HOOKS = RAIZ / ".claude" / "hooks"
RUTA_POLITICA = RAIZ / ".claude" / "agentes" / "politica.json"
RUTA_SETTINGS = RAIZ / ".claude" / "settings.json"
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


barreras = _cargar("barreras_agentes")
registro_uso = _cargar("registrar_uso_agente")
estado_git = _cargar("estado_git")


def _politica(acceso=False):
    politica = json.loads(RUTA_POLITICA.read_text(encoding="utf-8"))
    politica["explorador-farmatic"]["acceso_farmatic"] = acceso
    return politica


def _decidir(tool_name, tool_input, agente=None, acceso=False):
    entrada = {"tool_name": tool_name, "tool_input": tool_input, "cwd": str(RAIZ)}
    if agente is not None:
        entrada["agent_type"] = agente
    return barreras.decidir(entrada, _politica(acceso))


def _bash(comando, agente=None, acceso=False):
    return _decidir("Bash", {"command": comando}, agente, acceso)


def _explorar(codigo, acceso=True):
    return _bash(f'{PY} -B -c "{codigo}"', "explorador-farmatic", acceso)


# 1. Barreras globales (sesión principal y cualquier subagente)


@pytest.mark.parametrize("agente", [None, "revisor-reglas", "general-purpose"])
@pytest.mark.parametrize("ruta", [".env", "config/.env.produccion", "C:\\x\\.env"])
def test_lectura_env_bloqueada(agente, ruta):
    decision = _decidir("Read", {"file_path": ruta}, agente)
    assert (decision.codigo, decision.motivo) == (2, "env")


def test_venv_no_es_env():
    assert _decidir("Read", {"file_path": ".venv/Scripts/activate"}).codigo == 0


@pytest.mark.parametrize(
    ("comando", "motivo"),
    [
        ("cat .env", "env"),
        ("echo $SUPABASE_SERVICE_ROLE_KEY", "service_role"),
        ("schtasks /query", "schtasks"),
        ("type logs\\agentes\\uso.jsonl", "registro_agentes"),
    ],
)
def test_comandos_globales_bloqueados(comando, motivo):
    decision = _bash(comando)
    assert (decision.codigo, decision.motivo) == (2, motivo)


def test_ruta_service_role_bloqueada():
    assert _decidir("Read", {"file_path": "config/clave_service_role.txt"}).motivo == "service_role"


def test_escritura_en_registro_de_agentes_bloqueada():
    decision = _decidir("Write", {"file_path": str(RAIZ / "logs" / "agentes" / "uso.jsonl"), "content": "{}"})
    assert decision.motivo == "registro_agentes"


def test_sesion_principal_sin_politica_de_agente():
    assert _decidir("Write", {"file_path": str(RAIZ / "src" / "x.py"), "content": ""}).codigo == 0
    assert _bash("git status").codigo == 0


# 1b. Hito 2BS: huecos de la sesión WEB-COMMIT (tras dos bloqueos, lectura de logs/agentes con Glob y búsqueda
# de "service.role")

REGISTRO = RAIZ / "logs" / "agentes"
TODOS = [None, "revisor-reglas", "general-purpose", "explorador-farmatic", "documentador"]


@pytest.mark.parametrize("agente", TODOS)
@pytest.mark.parametrize(
    ("herramienta", "entrada"),
    [
        ("Read", {"file_path": str(REGISTRO / "suites.jsonl")}),
        ("Read", {"file_path": "logs/agentes/uso.jsonl"}),
        ("Read", {"file_path": "logs\\agentes\\barreras.jsonl"}),
        ("Glob", {"pattern": "*", "path": str(REGISTRO)}),
        ("Glob", {"pattern": "agentes/*", "path": str(RAIZ / "logs")}),
        ("Glob", {"pattern": "logs/**"}),
        ("Glob", {"pattern": "**/*.jsonl"}),
        ("Glob", {"pattern": "**/*.py", "path": str(RAIZ.parent)}),
        ("Grep", {"pattern": "x", "path": str(REGISTRO)}),
        ("Grep", {"pattern": "x", "path": str(RAIZ / "logs")}),
        ("Grep", {"pattern": "x", "glob": "*.jsonl"}),
        ("Grep", {"pattern": "x", "glob": "logs/**"}),
        ("Edit", {"file_path": str(REGISTRO / "suites.jsonl"), "old_string": "a", "new_string": "b"}),
        ("Write", {"file_path": str(REGISTRO / "nuevo.txt"), "content": "x"}),
        ("NotebookEdit", {"notebook_path": str(REGISTRO / "n.ipynb"), "new_source": "x"}),
    ],
)
def test_registro_de_agentes_bloqueado_en_todas_las_herramientas(agente, herramienta, entrada):
    assert _decidir(herramienta, entrada, agente).motivo == "registro_agentes"


@pytest.mark.parametrize(
    "comando",
    ["type logs\\agentes\\uso.jsonl", "cat logs/agentes/suites.jsonl", "cat logs/*/s*", "ls logs/ag*",
     "cd logs && cat agentes/x", "type suites.jsonl", "Get-Content uso.jsonl"],
)
def test_registro_de_agentes_bloqueado_en_la_shell(comando):
    assert _bash(comando).motivo == "registro_agentes"


def test_registro_de_agentes_bloqueado_con_la_raiz_de_log_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("CONTROLFARMACIAS_LOG_DIR", str(tmp_path))
    assert _decidir("Read", {"file_path": str(tmp_path / "agentes" / "x.jsonl")}).motivo == "registro_agentes"
    assert _decidir("Glob", {"pattern": "*", "path": str(tmp_path)}).motivo == "registro_agentes"


@pytest.mark.parametrize(
    ("herramienta", "entrada"),
    [
        ("Glob", {"pattern": "**/*.py"}),
        ("Glob", {"pattern": "*.md", "path": str(RAIZ / ".claude" / "agents")}),
        ("Grep", {"pattern": "def main", "path": str(RAIZ)}),
        ("Grep", {"pattern": "registro", "path": "tests", "glob": "*.py"}),
        ("Read", {"file_path": str(RAIZ / "tests" / "registro_suite.py")}),
        ("Read", {"file_path": str(RAIZ / ".claude" / "hooks" / "barreras_agentes.py")}),
    ],
)
def test_busquedas_normales_permitidas(herramienta, entrada):
    assert _decidir(herramienta, entrada).codigo == 0


@pytest.mark.parametrize("agente", TODOS)
@pytest.mark.parametrize(
    ("herramienta", "entrada"),
    [
        ("Grep", {"pattern": "service.role"}),
        ("Grep", {"pattern": "SERVICE ROLE", "path": "src"}),
        ("Grep", {"pattern": "service[_-]?role"}),
        ("Grep", {"pattern": "x", "glob": "*service*role*"}),
        ("Grep", {"pattern": "SUPABASE_KEY"}),
        ("Grep", {"pattern": "supabase.key"}),
        ("Glob", {"pattern": "**/*service*role*"}),
        ("Read", {"file_path": "config/Service-Role.txt"}),
        ("Read", {"file_path": "config/clave_service_role.txt"}),
        ("Bash", {"command": "echo $SUPABASE_KEY"}),
        ("Bash", {"command": "grep -r service.role src"}),
        ("PowerShell", {"command": "$env:SUPABASE_SERVICE_ROLE_KEY"}),
        ("PowerShell", {"command": "Select-String -Pattern 'Service Role' -Path src"}),
        ("Monitor", {"command": "grep service-role x"}),
        ("WebFetch", {"url": "https://ejemplo.invalid/?service_role=1"}),
    ],
)
def test_clave_del_sistema_en_cualquier_grafia_y_herramienta(agente, herramienta, entrada):
    assert _decidir(herramienta, entrada, agente).motivo == "service_role"


def test_contenido_escrito_no_se_analiza():
    """Las migraciones conceden EXECUTE al rol del sistema: se escriben con normalidad (2BS)."""
    entrada = {"file_path": str(RAIZ / "sql" / "x.sql"), "old_string": "a",
               "new_string": "grant execute on function f() to service_role;"}
    assert _decidir("Edit", entrada).codigo == 0
    assert _decidir("Bash", {"command": "git status", "description": "service role"}).codigo == 0


@pytest.mark.parametrize(
    "comando",
    ["git commit -m x", "git add -A && git commit -F m.txt", 'git -C "C:/a b" commit -m x', "git --no-pager commit",
     "git -c user.name=x commit", "& 'C:/Program Files/Git/cmd/git.exe' commit", "/usr/bin/git commit",
     "cd x; git commit", "GIT COMMIT --amend", "git commit-tree abc", "git -c alias.ci=commit ci",
     "Start-Process git -ArgumentList 'commit'"],
)
def test_subcomando_commit_pasa_por_la_barrera(comando, monkeypatch):
    llamadas = []
    monkeypatch.setattr(barreras, "barrera_commit", lambda: llamadas.append(1) or barreras.PERMITIR)
    _bash(comando)
    assert llamadas == [1]


@pytest.mark.parametrize(
    "comando",
    ["git merge --no-ff --no-commit rama", "git log --grep commit", "git log -n 1 --format=%s", "echo commit",
     "git show HEAD --stat", "git status"],
)
def test_falso_positivo_de_commit(comando, monkeypatch):
    """2BS: «git merge --no-ff --no-commit» activaba la barrera (barreras_agentes.py:285 antes del 2BS)."""
    llamadas = []
    monkeypatch.setattr(barreras, "barrera_commit", lambda: llamadas.append(1) or barreras.PERMITIR)
    _bash(comando)
    assert llamadas == []


# 2. Commit condicionado al PASS de revisor-reglas


def _uso(tmp_path, *registros):
    ruta = tmp_path / "uso.jsonl"
    ruta.write_text("".join(json.dumps(r) + "\n" for r in registros), encoding="utf-8")
    return str(ruta)


def _suites(tmp_path, *registros):
    """Registro de suites (2BH); por defecto del repositorio del proyecto."""
    ruta = tmp_path / "suites.jsonl"
    defecto = {"repositorio": estado_git.clave_repositorio(estado_git.DIRECTORIO_PROYECTO)}
    ruta.write_text("".join(json.dumps({**defecto, **r}) + "\n" for r in registros), encoding="utf-8")
    return str(ruta)


def _historica_semanal():
    """Hito SUITE: histórica en verde de hoy (sobre otra huella), la que exige la barrera en un commit de código
    que no toca rutas de despliegue."""
    import datetime
    return {"huella": "h_historica", "alcance": "historica", "verde": True,
            "ts_fin": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def _suite_completa_verde(tmp_path, huella="h1"):
    return _suites(tmp_path, _historica_semanal(), {"huella": huella, "alcance": "completa", "verde": True})


def test_commit_sin_revision_bloqueado(tmp_path):
    decision = barreras.barrera_commit("h1", _uso(tmp_path))
    assert decision.motivo == "commit_sin_revisor"


def test_commit_con_pass_de_la_misma_huella_permitido(tmp_path):
    ruta = _uso(tmp_path, {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": "h1"})
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).codigo == 0


def test_commit_con_cambios_posteriores_bloqueado(tmp_path):
    ruta = _uso(tmp_path, {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": "h1"})
    assert barreras.barrera_commit("h2", ruta).motivo == "commit_revision_desfasada"


def test_pass_de_otro_repositorio_no_autoriza_el_commit(tmp_path):
    otro = str(tmp_path / "worktree_temporal")
    ruta = _uso(tmp_path, {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": "h1",
                           "repositorio": estado_git.clave_repositorio(otro)})
    assert barreras.barrera_commit("h1", ruta).motivo == "commit_sin_revisor"


def test_veredicto_anota_el_repositorio_revisado(repo, tmp_path):
    ruta, _git = repo
    entrada = {"agent_type": "revisor-reglas", "cwd": str(ruta),
               "agent_transcript_path": _transcript(tmp_path, "VEREDICTO: PASS")}
    vistas = []
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: vistas.append(raiz) or "h",
                                               coste=lambda m, t: None)
    assert registro["repositorio"] == estado_git.clave_repositorio(str(ruta))
    assert estado_git.clave_repositorio(vistas[0]) == estado_git.clave_repositorio(str(ruta))


def test_commit_con_ultimo_fail_bloqueado(tmp_path):
    ruta = _uso(
        tmp_path,
        {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": "h1"},
        {"agent_type": "revisor-reglas", "veredicto": "FAIL", "huella_cambios": "h1"},
    )
    assert barreras.barrera_commit("h1", ruta).motivo == "commit_revisor_fail"


def test_commit_con_fail_anterior_de_la_misma_huella_bloqueado(tmp_path):
    """PASS solo si todas las revisiones de la huella son PASS (Pio, 2026-10-27)."""
    ruta = _uso(
        tmp_path,
        {"agent_type": "revisor-reglas", "agent_id": "a", "veredicto": "FAIL", "huella_cambios": "h1"},
        {"agent_type": "revisor-reglas", "agent_id": "b", "veredicto": "PASS", "huella_cambios": "h1"},
    )
    assert barreras.barrera_commit("h1", ruta).motivo == "commit_revisor_fail"


def _revision(agent_id, veredicto, reglas_fail=None, huella="h1"):
    registro = {"agent_type": "revisor-reglas", "agent_id": agent_id, "veredicto": veredicto, "huella_cambios": huella}
    if reglas_fail is not None:
        registro["reglas_fail"] = reglas_fail
    return registro


def test_fail_solo_por_t2_con_pass_posterior_no_cuenta(tmp_path):
    """Pio, 2026-11-02: un FAIL cuya única regla fallida es T2 no cuenta si hay un PASS posterior."""
    ruta = _uso(tmp_path, _revision("a", "FAIL", ["T2"]), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).codigo == 0


def test_fail_solo_por_t2_sigue_exigiendo_la_suite(tmp_path):
    ruta = _uso(tmp_path, _revision("a", "FAIL", ["T2"]), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suites(tmp_path)).motivo == "commit_sin_suite"


@pytest.mark.parametrize(
    "registros",
    [
        # Sin PASS posterior.
        [_revision("a", "FAIL", ["T2"])],
        [_revision("b", "PASS", []), _revision("a", "FAIL", ["T2"])],
        # Otra regla fallida, sola o junto a T2.
        [_revision("a", "FAIL", ["S2"]), _revision("b", "PASS", [])],
        [_revision("a", "FAIL", ["S2", "T2"]), _revision("b", "PASS", [])],
        # FAIL sin tabla legible o registro anterior sin reglas_fail.
        [_revision("a", "FAIL", []), _revision("b", "PASS", [])],
        [_revision("a", "FAIL"), _revision("b", "PASS", [])],
        # Un FAIL por T2 excusado no excusa otro FAIL distinto.
        [_revision("a", "FAIL", ["T2"]), _revision("c", "FAIL", ["M1"]), _revision("b", "PASS", [])],
        # El PASS posterior de otra huella no vale.
        [_revision("a", "FAIL", ["T2"]), _revision("b", "PASS", [], huella="h2")],
    ],
)
def test_otros_fail_siguen_bloqueando(tmp_path, registros):
    ruta = _uso(tmp_path, *registros)
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).motivo == \
        "commit_revisor_fail"


def test_inconcluso_con_pass_posterior_no_bloquea(tmp_path):
    """Pio, 2026-11-14: INCONCLUSO + PASS posterior sobre la misma huella no bloquea."""
    ruta = _uso(tmp_path, _revision("a", "INCONCLUSO", []), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).codigo == 0


def test_inconcluso_con_pass_posterior_sigue_exigiendo_la_suite(tmp_path):
    ruta = _uso(tmp_path, _revision("a", "INCONCLUSO", []), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suites(tmp_path)).motivo == "commit_sin_suite"


@pytest.mark.parametrize(
    "registros",
    [
        # Sin PASS posterior.
        [_revision("a", "INCONCLUSO", [])],
        [_revision("b", "PASS", []), _revision("a", "INCONCLUSO", [])],
        # El PASS posterior de otra huella no vale.
        [_revision("a", "INCONCLUSO", []), _revision("b", "PASS", [], huella="h2")],
    ],
)
def test_inconcluso_sin_pass_posterior_bloquea(tmp_path, registros):
    ruta = _uso(tmp_path, *registros)
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).motivo == \
        "commit_revisor_inconcluso"


@pytest.mark.parametrize(
    "registros",
    [
        # Un INCONCLUSO excusado no excusa un FAIL real, antes o después.
        [_revision("a", "INCONCLUSO", []), _revision("c", "FAIL", ["S2"]), _revision("b", "PASS", [])],
        [_revision("c", "FAIL", ["S2"]), _revision("a", "INCONCLUSO", []), _revision("b", "PASS", [])],
        # El FAIL real manda sobre un INCONCLUSO sin PASS posterior.
        [_revision("c", "FAIL", ["M1"]), _revision("a", "INCONCLUSO", [])],
    ],
)
def test_fail_real_sigue_bloqueando_con_inconcluso(tmp_path, registros):
    ruta = _uso(tmp_path, *registros)
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).motivo == \
        "commit_revisor_fail"


def test_commit_con_pass_de_la_huella_aunque_haya_otra_despues(tmp_path):
    ruta = _uso(
        tmp_path,
        {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": "h1"},
        {"agent_type": "revisor-reglas", "veredicto": "FAIL", "huella_cambios": "h2"},
    )
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], _suite_completa_verde(tmp_path)).codigo == 0
    assert barreras.barrera_commit("h2", ruta).motivo == "commit_revisor_fail"


# 2b. Commit condicionado a la suite registrada por pytest (2BH)


def _pass(tmp_path, huella="h1"):
    return _uso(tmp_path, {"agent_type": "revisor-reglas", "veredicto": "PASS", "huella_cambios": huella})


def test_commit_sin_suite_registrada_bloqueado(tmp_path):
    decision = barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], _suites(tmp_path))
    assert decision.motivo == "commit_sin_suite"


def test_commit_con_suite_de_otro_arbol_bloqueado(tmp_path):
    suites = _suites(tmp_path, {"huella": "h0", "alcance": "completa", "verde": True})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], suites).motivo == "commit_sin_suite"


def test_commit_de_codigo_exige_suite_completa(tmp_path):
    suites = _suites(tmp_path, {"huella": "h1", "alcance": "rapida", "verde": True})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], suites).motivo == "commit_sin_suite"
    # Las definiciones de agentes no son documentación (en la duda, completa).
    assert barreras.barrera_commit("h1", _pass(tmp_path), [".claude/agents/r.md"], suites).motivo == \
        "commit_sin_suite"


def test_commit_solo_de_documentacion_admite_la_rapida(tmp_path):
    suites = _suites(tmp_path, {"huella": "h1", "alcance": "rapida", "verde": True})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["docs/contexto/ESTADO_ACTUAL.md"], suites).codigo == 0


def test_commit_con_suite_parcial_bloqueado(tmp_path):
    suites = _suites(tmp_path, {"huella": "h1", "alcance": "parcial", "verde": True})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["docs/a.md"], suites).motivo == "commit_sin_suite"


def test_commit_con_suite_roja_bloqueado(tmp_path):
    suites = _suites(tmp_path, {"huella": "h1", "alcance": "completa", "verde": True},
                     {"huella": "h1", "alcance": "completa", "verde": False, "failed": 1, "errors": 0})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], suites).motivo == "commit_suite_roja"


def test_una_ejecucion_parcial_posterior_no_invalida_la_completa(tmp_path):
    suites = _suites(tmp_path, _historica_semanal(), {"huella": "h1", "alcance": "completa", "verde": True},
                     {"huella": "h1", "alcance": "parcial", "verde": False, "failed": 3, "errors": 0})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], suites).codigo == 0


def test_suite_de_otro_repositorio_no_vale(tmp_path):
    suites = _suites(tmp_path, {"huella": "h1", "alcance": "completa", "verde": True,
                                "repositorio": estado_git.clave_repositorio(str(tmp_path / "otro"))})
    assert barreras.barrera_commit("h1", _pass(tmp_path), ["src/x.py"], suites).motivo == "commit_sin_suite"


@pytest.mark.parametrize("herramienta", ["Read", "Grep"])
def test_revisor_ya_no_lee_el_registro_de_suites(herramienta, monkeypatch):
    """2BS: para T2 el revisor usa tests/consultar_suite.py; el registro no lo lee ninguna herramienta."""
    monkeypatch.setattr(estado_git, "rutas_cambiadas", lambda raiz: [])
    ruta = str(Path(estado_git.DIRECTORIO_PROYECTO) / "logs" / "agentes" / "suites.jsonl")
    clave = "file_path" if herramienta == "Read" else "path"
    entrada = {clave: ruta, "pattern": "x"}
    assert _decidir(herramienta, entrada, agente="revisor-reglas").motivo == "registro_agentes"
    assert _decidir(herramienta, entrada).motivo == "registro_agentes"


@pytest.mark.parametrize(
    "comando",
    ["./.venv/Scripts/python.exe -B tests/consultar_suite.py", ".venv\\Scripts\\python.exe -B tests\\consultar_suite.py"],
)
def test_revisor_consulta_la_suite_con_el_script(comando):
    assert _bash(comando, "revisor-reglas").codigo == 0


@pytest.mark.parametrize(
    ("comando", "motivo"),
    [
        ("./.venv/Scripts/python.exe -B tests/consultar_suite.py --todo", "comando_no_permitido"),
        ("./.venv/Scripts/python.exe -B tests/registro_suite.py", "comando_no_permitido"),
        ("./.venv/Scripts/python.exe -B -c print(1)", "comando_no_permitido"),
        ("./.venv/Scripts/python.exe -B tests/consultar_suite.py | head", "encadenado"),
    ],
)
def test_revisor_solo_ese_script(comando, motivo):
    assert _bash(comando, "revisor-reglas").motivo == motivo


def test_huella_igual_a_la_de_detalle(repo):
    ruta, _git = repo
    assert estado_git.huella_cambios(str(ruta)) == estado_git.huella_de(estado_git.detalle_cambios(str(ruta)))


def test_comando_commit_pasa_por_la_barrera(monkeypatch):
    llamadas = []
    monkeypatch.setattr(barreras, "barrera_commit", lambda: llamadas.append(1) or barreras.PERMITIR)
    assert _bash("git add -A && git commit -F mensaje.txt").codigo == 0
    assert llamadas == [1]


# 3. revisor-reglas


@pytest.mark.parametrize("comando", ["git diff HEAD", "git status --porcelain --untracked-files=all", "git log -n 3"])
def test_revisor_git_lectura_permitido(comando):
    assert _bash(comando, "revisor-reglas").codigo == 0


@pytest.mark.parametrize(
    ("comando", "motivo"),
    [
        ("git diff --output=x.txt", "argumento_git"),
        ("git diff --no-index a b", "argumento_git"),
        ("git -c core.pager=x log", "comando_no_permitido"),
        ("git diff | head", "encadenado"),
        ("git commit -m x", "commit_sin_revisor"),
        ("rm -rf docs", "comando_no_permitido"),
    ],
)
def test_revisor_comandos_bloqueados(comando, motivo, monkeypatch, tmp_path):
    monkeypatch.setattr(estado_git, "ruta_uso", lambda: str(tmp_path / "no_existe.jsonl"))
    monkeypatch.setattr(barreras.estado_git, "huella_cambios", lambda: "h")
    monkeypatch.setattr(barreras.estado_git, "ruta_uso", lambda: str(tmp_path / "no_existe.jsonl"))
    assert _bash(comando, "revisor-reglas").motivo == motivo


def test_hook_no_emite_aprobaciones():
    """El hook solo bloquea o calla: nunca concede permisos (2026-10-23)."""
    evento = _evento("Bash", {"command": "git diff HEAD -- .claude/settings.json"}, "revisor-reglas")
    resultado = subprocess.run(
        [str(PYTHON_VENV), "-I", "-S", "-B", str(HOOKS / "barreras_agentes.py")],
        input=json.dumps(evento).encode("utf-8"), capture_output=True, timeout=60,
    )
    assert resultado.returncode == 0
    assert resultado.stdout == b""


@pytest.mark.parametrize("herramienta", ["Write", "Edit"])
def test_revisor_no_escribe(herramienta):
    decision = _decidir(herramienta, {"file_path": str(RAIZ / "docs" / "x.md")}, "revisor-reglas")
    assert decision.motivo == "herramienta_no_permitida"


def test_revisor_puede_devolver_su_respuesta():
    decision = _decidir("SubagentHandback", {"report": "VEREDICTO: PASS"}, "revisor-reglas")
    assert decision.codigo == 0


@pytest.mark.parametrize("agente", ["explorador-farmatic", "adaptador-facturas", "documentador"])
def test_devolucion_solo_habilitada_para_el_revisor(agente):
    decision = _decidir("SubagentHandback", {"report": "x"}, agente)
    assert decision.motivo == "herramienta_no_permitida"


# 4. adaptador-facturas


def test_adaptador_escribe_en_su_ruta():
    for ruta in ("src/facturas/motor_local/adaptadores/safa.py", "tests/facturas/motor_local/test_safa_local.py"):
        assert _decidir("Write", {"file_path": str(RAIZ / ruta)}, "adaptador-facturas").codigo == 0


@pytest.mark.parametrize(
    ("ruta", "motivo"),
    [
        ("src/facturas/motor_local/adaptadores/registro.py", "ruta_protegida"),
        ("src/facturas/motor_local/adaptadores/base.py", "ruta_protegida"),
        ("src/facturas/motor_local/autoridad.py", "escritura_fuera_de_ruta"),
        ("src/facturas/runtime_supabase/conciliacion.py", "escritura_fuera_de_ruta"),
        ("src/facturas/normalizador_v2/contrato.py", "escritura_fuera_de_ruta"),
        ("docs/contexto/REGLAS_CRITICAS.md", "escritura_fuera_de_ruta"),
        ("src/facturas/motor_local/adaptadores/../servicio.py", "escritura_fuera_de_ruta"),
    ],
)
def test_adaptador_escritura_fuera_de_ruta(ruta, motivo):
    assert _decidir("Edit", {"file_path": str(RAIZ / ruta)}, "adaptador-facturas").motivo == motivo


def test_adaptador_pytest_con_basetemp_permitido():
    comando = f"{PY} -m pytest tests/facturas/motor_local/test_safa_local.py --basetemp=C:/tmp/pa -q"
    assert _bash(comando, "adaptador-facturas").codigo == 0
    comando_ps = ".\\.venv\\Scripts\\python.exe -B -m pytest tests --basetemp C:\\tmp\\pa"
    # Barrera de datos personales (DECISIÓN DE PIO, 2026-12-16): la suite entera lee PDF del Drive y exige --tb corta.
    assert _decidir("PowerShell", {"command": comando_ps}, "adaptador-facturas").motivo == "pytest_sin_tb_corta"
    comando_ps += " --tb=line"
    assert _decidir("PowerShell", {"command": comando_ps}, "adaptador-facturas").codigo == 0


@pytest.mark.parametrize(
    ("comando", "motivo"),
    [
        (f"{PY} -m pytest tests -q", "sin_basetemp"),
        (f"{PY} -c \"print(1)\"", "comando_no_permitido"),
        (f"{PY} -B -m src.facturas.importar_documentos --basetemp=x", "comando_no_permitido"),
        ("python -m pytest tests --basetemp=x", "comando_no_permitido"),
        (f"{PY} -m pytest tests --basetemp=x; rm -rf src", "encadenado"),
    ],
)
def test_adaptador_comandos_bloqueados(comando, motivo):
    assert _bash(comando, "adaptador-facturas").motivo == motivo


# 5. documentador


def test_documentador_escribe_en_docs():
    assert _decidir("Write", {"file_path": str(RAIZ / "docs" / "modulos" / "motor.md")}, "documentador").codigo == 0


@pytest.mark.parametrize(
    ("herramienta", "entrada", "motivo"),
    [
        ("Write", {"file_path": str(RAIZ / "docs" / "contexto" / "ESTADO_ACTUAL.md")}, "ruta_protegida"),
        ("Edit", {"file_path": str(RAIZ / "src" / "x.py")}, "escritura_fuera_de_ruta"),
        ("Bash", {"command": "ls"}, "herramienta_no_permitida"),
    ],
)
def test_documentador_bloqueos(herramienta, entrada, motivo):
    assert _decidir(herramienta, entrada, "documentador").motivo == motivo


# 6. explorador-farmatic


PERSONALES = ["Cliente", "ClienteTarjetas", "Venta", "LineaVenta", "vVentasCliente", "LibroReceta",
              "Tarjeta", "Vendedor", "PACIENTE", "Medico", "Agenda_Cita", "Encargo", "LineaFactura",
              "ValeEstupef", "EMail_Envio", "CajaVenta", "Historico", "AccesosLopd"]
NO_PERSONALES = ["Albaran", "AlbaranRecep", "Recep", "LineaRecep", "LineaRecepAux", "Proveedor",
                 "Articu", "CProvee", "Familia", "LineaFacturaCompra", "Inventario", "HistoInventario"]

VALORES = "from src.sql_explorer.valores_columna import construir_consulta, obtener_valores; "
VER = "from src.sql_explorer.ver_tabla import construir_consulta, obtener_registros; "
REGISTROS = ("from src.sql_explorer.buscar_registros import construir_consulta_registros, "
             "ejecutar_consulta_registros, OPERADORES; ")


def _ver_filas(tabla):
    return VER + f"c, p, d = construir_consulta('dbo', '{tabla}', 20, None, None, False); print(obtener_registros(c, p))"


def _explorar_factura(codigo, activa):
    politica = _politica(acceso=True)
    politica["explorador-farmatic"]["columnas_restringidas"]["Factura"]["activa"] = activa
    entrada = {"tool_name": "Bash", "tool_input": {"command": f'{PY} -B -c "{codigo}"'},
               "cwd": str(RAIZ), "agent_type": "explorador-farmatic"}
    return barreras.decidir(entrada, politica)


def test_explorador_sin_ok_de_pio_bloqueado():
    codigo = "from src.sql_explorer.buscar_objetos import buscar_objetos; print(buscar_objetos('Albaran'))"
    assert _explorar(codigo, acceso=False).motivo == "farmatic_sin_ok"


def test_politica_versionada_con_acceso_y_factura_restringida():
    politica = json.loads(RUTA_POLITICA.read_text(encoding="utf-8"))["explorador-farmatic"]
    assert politica["acceso_farmatic"] is True
    # Activada con OK de Pio el 2026-10-23.
    assert politica["columnas_restringidas"]["Factura"]["activa"] is True
    assert {"CliPro", "Nif", "Titular"} <= set(politica["columnas_restringidas"]["Factura"]["excluidas"])


@pytest.mark.parametrize("tabla", PERSONALES + NO_PERSONALES + ["Factura"])
@pytest.mark.parametrize(
    "plantilla",
    [
        "from src.sql_explorer.describir_tabla import obtener_columnas; print(obtener_columnas('{t}'))",
        "from src.sql_explorer.clave_primaria import obtener_clave_primaria; print(obtener_clave_primaria('{t}'))",
        "from src.sql_explorer.valores_columna import contar_registros_totales; print(contar_registros_totales('dbo', '{t}'))",
        "from src.database.conexion_sql import obtener_conexion; from src.sql_explorer.analizar_tabla import "
        "obtener_relaciones_salientes; print(obtener_relaciones_salientes(obtener_conexion(), 'dbo', '{t}'))",
    ],
)
def test_explorador_estructura_en_todos_los_objetos(tabla, plantilla):
    assert _explorar(plantilla.format(t=tabla)).codigo == 0, tabla


@pytest.mark.parametrize("tabla", PERSONALES)
def test_explorador_personales_sin_filas_ni_valores(tabla):
    assert _explorar(_ver_filas(tabla)).motivo == "tabla_solo_estructura", tabla
    valores = VALORES + f"print(obtener_valores(construir_consulta('dbo', '{tabla}', 'IdCliente', 10)))"
    assert _explorar(valores).motivo == "tabla_solo_estructura", tabla


@pytest.mark.parametrize("tabla", NO_PERSONALES)
def test_explorador_no_personales_con_filas(tabla):
    assert _explorar(_ver_filas(tabla)).codigo == 0, tabla


def test_explorador_agregado_con_top_permitido():
    codigo = VALORES + "print(obtener_valores(construir_consulta('dbo', 'Albaran', 'IdProveedor', 50)))"
    assert _explorar(codigo).codigo == 0


def test_explorador_registros_con_columnas_explicitas():
    codigo = REGISTROS + ("r = construir_consulta_registros('dbo', 'Albaran', ['IdAlbaran', 'Fecha'], 'IdProveedor', "
                          "OPERADORES['1'], '0002', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))")
    assert _explorar(codigo).codigo == 0


def test_factura_inactiva_es_solo_estructura():
    codigo = REGISTROS + ("r = construir_consulta_registros('dbo', 'Factura', ['IdTipo', 'TotalFactura'], 'IdTipo', "
                          "OPERADORES['1'], 'R', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))")
    assert _explorar_factura(codigo, activa=False).motivo == "tabla_restringida_inactiva"


def test_factura_activa_sin_columnas_de_cliente():
    permitido = REGISTROS + ("r = construir_consulta_registros('dbo', 'Factura', ['IdTipo', 'TotalFactura'], 'IdTipo', "
                             "OPERADORES['1'], 'S', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))")
    assert _explorar_factura(permitido, activa=True).codigo == 0
    for columnas, filtro in ((["IdTipo", "Titular"], "IdTipo"), (["IdTipo"], "Nif"), (["IdTipo", "clipro"], "IdTipo")):
        codigo = REGISTROS + (f"r = construir_consulta_registros('dbo', 'Factura', {columnas!r}, '{filtro}', "
                              "OPERADORES['1'], 'x', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))")
        assert _explorar_factura(codigo, activa=True).motivo == "columna_excluida", columnas
    assert _explorar_factura(_ver_filas("Factura"), activa=True).motivo == "select_todas_restringida"
    valores = VALORES + "print(obtener_valores(construir_consulta('dbo', 'Factura', 'Nif', 10)))"
    assert _explorar_factura(valores, activa=True).motivo == "columna_excluida"


@pytest.mark.parametrize(
    ("codigo", "motivo"),
    [
        # Sin literales el hook no puede clasificar la tabla.
        (VALORES + "t = 'Cliente'; print(obtener_valores(construir_consulta('dbo', t, 'IdCliente', 10)))", "argumento_no_literal"),
        (VALORES + "print(obtener_valores(construir_consulta('dbo', 'Cli' + 'ente', 'IdCliente', 10)))", "argumento_no_literal"),
        # Los ejecutores solo aceptan lo que devuelve un constructor.
        (VALORES + "print(obtener_valores('SELECT TOP 5 * FROM Cliente'))", "ejecutor_sin_constructor"),
        (VER + "print(obtener_registros('SELECT * FROM Cliente', []))", "ejecutor_sin_constructor"),
        (VALORES + "q = construir_consulta('dbo', 'Albaran', 'IdProveedor', 10); q = 'SELECT * FROM Cliente'; print(obtener_valores(q))", "ejecutor_sin_constructor"),
        (VALORES + "f = obtener_valores; print(f(construir_consulta('dbo', 'Albaran', 'IdProveedor', 10)))", "nombre_no_permitido"),
        (VALORES + "construir_consulta = print", "nombre_no_permitido"),
        (VALORES + "construir_consulta('dbo', 'Albaran', 'IdProveedor', 500)", "top_excedido"),
        (VALORES + "construir_consulta('dbo', 'Albaran', 'IdProveedor', limite=n)", "top_excedido"),
        (VER + "construir_consulta('dbo', 'Albaran')", "top_excedido"),
        (REGISTROS + "construir_consulta_registros('dbo', 'Albaran', cols, 'IdProveedor', OPERADORES['1'], 'x', 10, None, 'ASC')", "argumento_no_literal"),
        ("from src.sql_explorer.analizar_tabla import ejecutar_consulta; ejecutar_consulta(None, 'SELECT 1')", "import_no_permitido"),
        ("from src.database.conexion_sql import obtener_conexion; obtener_conexion().cursor()", "atributo_no_permitido"),
        ("from src.sql_explorer.ver_tabla import ver_tabla; ver_tabla()", "import_no_permitido"),
        ("from src.sql_explorer.buscar_objetos import buscar_objetos as _b; _b('x')", "import_no_permitido"),
        ("import os; os.system('x')", "codigo_no_permitido"),
        ("open('docs/x.md', 'w')", "llamada_no_permitida"),
        ("print(__import__('os'))", "nombre_no_permitido"),
        ("from src.sql_explorer.buscar_objetos import buscar_objetos; buscar_objetos.__globals__", "atributo_no_permitido"),
        ("exec('x')", "llamada_no_permitida"),
        ("print(", "codigo_invalido"),
    ],
)
def test_explorador_codigo_bloqueado(codigo, motivo):
    assert _explorar(codigo).motivo == motivo


@pytest.mark.parametrize(
    ("comando", "motivo"),
    [
        (f'{PY} -B -m src.sql_explorer.ver_tabla', "comando_no_permitido"),
        ('python -c "print(1)"', "comando_no_permitido"),
        (f'{PY} -B -c "print(1)" > salida.txt', "encadenado"),
        (f'{PY} -B -c "print(1)";rm -rf docs', "encadenado"),
        (f'{PY} -B -c "print(1)" && whoami', "encadenado"),
        (f'{PY} -B -c "print(\'$(rm -rf docs)\')"', "encadenado"),
        (f'{PY} -B -c "print(`whoami`)"', "encadenado"),
    ],
)
def test_explorador_comandos_bloqueados(comando, motivo):
    assert _bash(comando, "explorador-farmatic", acceso=True).motivo == motivo


@pytest.mark.parametrize("herramienta", ["Write", "Edit", "WebFetch"])
def test_explorador_sin_escritura_ni_red(herramienta):
    decision = _decidir(herramienta, {"file_path": str(RAIZ / "docs" / "x.md"), "url": "https://x"}, "explorador-farmatic")
    assert decision.motivo == "herramienta_no_permitida"


# 7. Subagentes sin política y fallo cerrado


def test_subagente_desconocido_no_escribe():
    decision = _decidir("Write", {"file_path": str(RAIZ / "docs" / "x.md")}, "general-purpose")
    assert decision.motivo == "agente_desconocido"
    assert _decidir("Read", {"file_path": str(RAIZ / "AGENTS.md")}, "general-purpose").codigo == 0


def test_entrada_invalida_bloquea(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(barreras.estado_git, "directorio_logs", lambda: str(tmp_path))
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"no es json")))
    assert barreras.main() == 2
    assert "error interno" in capsys.readouterr().err
    registro = json.loads((tmp_path / "barreras.jsonl").read_text(encoding="utf-8"))
    assert registro["motivo"].startswith("error_interno")
    assert "command" not in registro


def test_settings_registra_los_hooks():
    hooks = json.loads(RUTA_SETTINGS.read_text(encoding="utf-8"))["hooks"]
    (barrera,) = [g for g in hooks["PreToolUse"] if g["matcher"] == "*"]
    assert barrera["hooks"][0]["args"][-1].endswith("/.claude/hooks/barreras_agentes.py")
    (uso,) = hooks["SubagentStop"]
    assert uso["hooks"][0]["args"][-1].endswith("/.claude/hooks/registrar_uso_agente.py")


@pytest.mark.parametrize("agente", ["explorador-farmatic", "revisor-reglas", "adaptador-facturas", "documentador"])
def test_definiciones_de_agentes_coherentes_con_el_hook(agente):
    texto = (RAIZ / ".claude" / "agents" / f"{agente}.md").read_text(encoding="utf-8")
    cabecera = texto.split("---")[1]
    assert f"name: {agente}" in cabecera
    herramientas = {h.strip() for h in cabecera.split("tools:")[1].splitlines()[0].split(",")}
    assert "Agent" not in herramientas
    assert agente in barreras.POLITICAS
    if agente in ("explorador-farmatic", "revisor-reglas"):
        assert not herramientas & {"Write", "Edit", "NotebookEdit"}
    if agente == "documentador":
        assert not herramientas & {"Bash", "PowerShell"}


# 7b. El hook como proceso, con el intérprete y los flags de settings.json


PYTHON_VENV = RAIZ / ".venv" / "Scripts" / "python.exe"


def _proceso(evento):
    if not PYTHON_VENV.exists():
        pytest.skip("sin .venv")
    resultado = subprocess.run(
        [str(PYTHON_VENV), "-I", "-S", "-B", str(HOOKS / "barreras_agentes.py")],
        input=json.dumps(evento).encode("utf-8"),
        capture_output=True,
        timeout=60,
    )
    # Decodificación estricta: el mensaje debe salir en UTF-8 (acentos intactos).
    return resultado.returncode, resultado.stderr.decode("utf-8")


def _evento(tool_name, tool_input, agente):
    # Misma forma que la entrada real capturada el 2026-10-23 (Claude Code 2.1.296).
    return {
        "session_id": "s", "transcript_path": "t", "cwd": str(RAIZ), "permission_mode": "default",
        "hook_event_name": "PreToolUse", "tool_name": tool_name, "tool_input": tool_input,
        "tool_use_id": "u", "agent_id": "a1", "agent_type": agente,
    }


@pytest.mark.parametrize(
    ("agente", "tool_name", "tool_input", "codigo", "motivo"),
    [
        ("documentador", "Write", {"file_path": str(RAIZ / "docs" / "contexto" / "X.md"), "content": "x"}, 2, "ruta_protegida"),
        ("documentador", "Write", {"file_path": str(RAIZ / "docs" / "modulos" / "x.md"), "content": "x"}, 0, None),
        ("adaptador-facturas", "Edit", {"file_path": str(RAIZ / "src" / "facturas" / "motor_local" / "adaptadores" / "registro.py"),
                                        "old_string": "a", "new_string": "b"}, 2, "ruta_protegida"),
        ("explorador-farmatic", "Bash", {"command": f"{PY} -B -c \"{_ver_filas('Cliente')}\""}, 2, "tabla_solo_estructura"),
        ("explorador-farmatic", "Bash", {"command": f"{PY} -B -c \"from src.sql_explorer.describir_tabla import obtener_columnas; print(obtener_columnas('Cliente'))\""}, 0, None),
        ("explorador-farmatic", "Bash", {"command": f"{PY} -B -c \"{_ver_filas('Factura')}\""}, 2, "select_todas_restringida"),
        ("explorador-farmatic", "Bash", {"command": f"{PY} -B -c \"" + REGISTROS + "r = construir_consulta_registros('dbo', 'Factura', ['IdTipo', 'Nif'], 'IdTipo', OPERADORES['1'], 'S', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))\""}, 2, "columna_excluida"),
        ("explorador-farmatic", "Bash", {"command": f"{PY} -B -c \"" + REGISTROS + "r = construir_consulta_registros('dbo', 'Factura', ['IdTipo', 'TotalFactura'], 'IdTipo', OPERADORES['1'], 'R', 10, None, 'ASC'); print(ejecutar_consulta_registros(r[0], r[1]))\""}, 0, None),
        ("revisor-reglas", "Bash", {"command": "git diff HEAD --stat"}, 0, None),
        ("revisor-reglas", "Write", {"file_path": str(RAIZ / "docs" / "x.md"), "content": "x"}, 2, "herramienta_no_permitida"),
        ("general-purpose", "Read", {"file_path": str(RAIZ / ".env")}, 2, "env"),
    ],
)
def test_hook_como_proceso(agente, tool_name, tool_input, codigo, motivo):
    real = RAIZ / "logs" / "agentes" / "barreras.jsonl"
    antes = real.read_bytes() if real.exists() else None
    devuelto, error = _proceso(_evento(tool_name, tool_input, agente))
    assert devuelto == codigo, error
    if motivo:
        assert f"({motivo})" in error
    # El registro va a la raíz temporal de pytest, nunca a logs/ del repositorio.
    assert (real.read_bytes() if real.exists() else None) == antes


def test_mensaje_de_bloqueo_en_utf8():
    evento = _evento("Write", {"file_path": str(RAIZ / "docs" / "contexto" / "X.md"), "content": "x"}, "documentador")
    devuelto, error = _proceso(evento)
    assert devuelto == 2
    assert "documentos canónicos" in error


# 8. Registro de uso (SubagentStop)


def _transcript(tmp_path, respuesta, handback=None):
    lineas = [
        {"type": "user", "message": {"role": "user", "content": "Revisa los cambios pendientes"}},
        {"type": "assistant", "requestId": "r1", "message": {"model": "claude-opus-5-5", "content": [
            {"type": "tool_use", "name": "Bash", "input": {}}],
            "usage": {"input_tokens": 10, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 0, "output_tokens": 5}}},
        {"type": "assistant", "requestId": "r1", "message": {"model": "claude-opus-5-5", "content": [
            {"type": "text", "text": "pensando"}],
            "usage": {"input_tokens": 10, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 0, "output_tokens": 5}}},
        {"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "is_error": True, "content": "BLOQUEADO por barreras_agentes (x)"}]}},
        {"type": "assistant", "requestId": "r2", "message": {"model": "claude-opus-5-5", "content": [
            {"type": "text", "text": respuesta}],
            "usage": {"input_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 100, "output_tokens": 50}}},
    ]
    if handback is not None:
        lineas.append({"type": "assistant", "requestId": "r3", "message": {"model": "claude-opus-5-5", "content": [
            {"type": "tool_use", "name": "SubagentHandback", "input": {"report": handback}}],
            "usage": {"input_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 1}}})
    ruta = tmp_path / "agente.jsonl"
    ruta.write_text("".join(json.dumps(l) + "\n" for l in lineas), encoding="utf-8")
    return str(ruta)


def test_tokens_sumados_una_vez_por_peticion(tmp_path):
    datos = registro_uso.analizar_transcript(_transcript(tmp_path, "ok"))
    assert datos["tokens"] == {"input_tokens": 12, "cache_creation_input_tokens": 100,
                               "cache_read_input_tokens": 100, "output_tokens": 55,
                               "ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}
    assert datos["peticiones_api"] == 2
    assert datos["llamadas_herramientas"] == 1
    assert datos["herramientas_bloqueadas"] == 1
    assert datos["tarea"] == "Revisa los cambios pendientes"


def test_tokens_de_salida_acumulados_toman_el_maximo(tmp_path):
    lineas = [
        {"type": "assistant", "requestId": "r1", "message": {"model": "m", "content": [{"type": "text", "text": "a"}],
         "usage": {"input_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 50, "output_tokens": 8}}},
        {"type": "assistant", "requestId": "r1", "message": {"model": "m", "content": [{"type": "tool_use", "name": "Read", "input": {}}],
         "usage": {"input_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 50, "output_tokens": 420}}},
    ]
    ruta = tmp_path / "t.jsonl"
    ruta.write_text("".join(json.dumps(l) + "\n" for l in lineas), encoding="utf-8")
    datos = registro_uso.analizar_transcript(str(ruta))
    assert datos["tokens"]["output_tokens"] == 420
    assert datos["tokens"]["cache_read_input_tokens"] == 50
    assert datos["peticiones_api"] == 1


def test_coste_con_cache_a_su_precio():
    metricas = json.loads(RUTA_POLITICA.read_text(encoding="utf-8"))["metricas"]
    tokens = {"input_tokens": 1_000_000, "output_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
              "cache_creation_input_tokens": 2_000_000, "ephemeral_1h_input_tokens": 1_000_000}
    coste = registro_uso.calcular_coste("claude-opus-5-5", [tokens], metricas)
    # 4 entrada + 20 salida + 0,20 lectura + 5 escritura 5 min + 8 escritura 1 h = 37,20 USD
    assert coste["usd"] == 37.2
    assert coste["eur"] == round(37.2 * metricas["eur_por_usd"], 4)
    assert coste["precios"] == "VERIFICADOS 2026-10-23"
    assert registro_uso.calcular_coste("modelo-desconocido", [tokens], metricas) is None


def test_tipo_de_cambio_configurable_y_precios_estimados():
    metricas = json.loads(RUTA_POLITICA.read_text(encoding="utf-8"))["metricas"]
    metricas["eur_por_usd"] = 0.5
    del metricas["precios_usd_por_mtok"]["claude-sonnet-5-5"]["verificado"]
    tokens = {"input_tokens": 0, "output_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
              "cache_creation_input_tokens": 0}
    coste = registro_uso.calcular_coste("claude-sonnet-5-5", [tokens], metricas)
    # Sonnet 5.5: salida 10 + lectura de caché 0,10 (página oficial, 2026-10-23).
    assert coste["usd"] == 10.1
    assert coste["eur"] == 5.05
    assert coste["precios"] == "ESTIMADOS"


def test_tramo_largo_de_haiku_por_peticion():
    metricas = json.loads(RUTA_POLITICA.read_text(encoding="utf-8"))["metricas"]
    corta = {"input_tokens": 50_000, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    larga = {"input_tokens": 200_000, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    coste = registro_uso.calcular_coste("claude-haiku-5-5", [corta, larga], metricas)
    # 50 k × 0,10 + 200 k × 0,50 (más de 100.000 tokens de prompt) = 0,005 + 0,10 USD
    assert coste["usd"] == 0.105


def test_desglose_de_escritura_de_cache(tmp_path):
    linea = {"type": "assistant", "requestId": "r1", "message": {"model": "m", "content": [], "usage": {
        "input_tokens": 1, "cache_creation_input_tokens": 30, "cache_read_input_tokens": 0, "output_tokens": 1,
        "cache_creation": {"ephemeral_5m_input_tokens": 10, "ephemeral_1h_input_tokens": 20}}}}
    ruta = tmp_path / "t.jsonl"
    ruta.write_text(json.dumps(linea) + "\n", encoding="utf-8")
    tokens = registro_uso.analizar_transcript(str(ruta))["tokens"]
    assert (tokens["ephemeral_5m_input_tokens"], tokens["ephemeral_1h_input_tokens"]) == (10, 20)


def test_revisor_lee_solo_diff_reglas_y_ficheros_tocados(repo):
    ruta, git = repo
    (ruta / "docs" / "contexto").mkdir(parents=True)
    (ruta / "docs" / "contexto" / "REGLAS_CRITICAS.md").write_text("reglas", encoding="utf-8")
    (ruta / "otro.py").write_text("x", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base2")
    (ruta / "a.txt").write_text("cambiado", encoding="utf-8")
    (ruta / "nuevo.py").write_text("y", encoding="utf-8")

    def leer(herramienta, objetivo):
        clave = "file_path" if herramienta == "Read" else "path"
        entrada = {"tool_name": herramienta, "tool_input": {clave: str(objetivo), "pattern": "x"},
                   "cwd": str(ruta), "agent_type": "revisor-reglas"}
        return barreras.decidir(entrada, _politica())

    assert leer("Read", ruta / "a.txt").codigo == 0
    assert leer("Read", ruta / "nuevo.py").codigo == 0
    assert leer("Read", ruta / "docs" / "contexto" / "REGLAS_CRITICAS.md").codigo == 0
    assert leer("Grep", ruta / "a.txt").codigo == 0
    assert leer("Read", ruta / "otro.py").motivo == "lectura_fuera_de_diff"
    assert leer("Grep", ruta).motivo == "lectura_fuera_de_diff"
    glob = barreras.decidir({"tool_name": "Glob", "tool_input": {"pattern": "**"}, "cwd": str(ruta),
                             "agent_type": "revisor-reglas"}, _politica())
    assert glob.motivo == "herramienta_no_permitida"


def test_revisor_lee_con_read_los_ficheros_citados_por_el_diff(repo):
    """DECISIÓN DE PIO (2026-11-18): Read de src/, sql/, tests/ y pruebas/ citados por el diff; nada más."""
    ruta, git = repo
    for relativa in ("src/m.py", "sql/migrations/24_x.sql", "tests/t.py", "pruebas/a/DISENO.md", "src/no_citado.py",
                     "docs/d.md", "otros/o.py", "src/.env.local", "src/logs/x.txt"):
        (ruta / relativa).parent.mkdir(parents=True, exist_ok=True)
        (ruta / relativa).write_text("x", encoding="utf-8")
    (ruta / "a.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base3")
    (ruta / "a.txt").write_text("base\nver src/m.py:12 y sql\\migrations\\24_x.sql; docs/d.md otros/o.py\n"
                                "src/.env.local src/logs/x.txt src/inexistente.py ../src/no_citado.py\n",
                                encoding="utf-8")
    (ruta / "nuevo.md").write_text("ver `tests/t.py` y pruebas/a/DISENO.md.\n", encoding="utf-8")

    def leer(herramienta, relativa):
        clave = "file_path" if herramienta == "Read" else "path"
        entrada = {"tool_name": herramienta, "tool_input": {clave: str(ruta / relativa), "pattern": "x"},
                   "cwd": str(ruta), "agent_type": "revisor-reglas"}
        return barreras.decidir(entrada, _politica())

    assert estado_git.rutas_citadas(str(ruta)) == [
        "pruebas/a/DISENO.md", "sql/migrations/24_x.sql", "src/m.py", "tests/t.py"]
    for relativa in ("src/m.py", "sql/migrations/24_x.sql", "tests/t.py", "pruebas/a/DISENO.md"):
        assert leer("Read", relativa).codigo == 0, relativa
        assert leer("Grep", relativa).motivo == "lectura_fuera_de_diff", relativa
    for relativa in ("src/no_citado.py", "docs/d.md", "otros/o.py", "src/logs/x.txt"):
        assert leer("Read", relativa).motivo == "lectura_fuera_de_diff", relativa
    assert leer("Read", "src/.env.local").codigo == 2


@pytest.mark.parametrize(
    ("respuesta", "veredicto"),
    [
        ("| S1 | PASS |\nVEREDICTO: PASS", "PASS"),
        ("**VEREDICTO: PASS**", "PASS"),
        ("VEREDICTO: FAIL", "FAIL"),
        ("sin veredicto", "FAIL"),
        ("VEREDICTO: PASS\nVEREDICTO: FAIL", "FAIL"),
    ],
)
def test_veredicto_del_revisor(tmp_path, respuesta, veredicto):
    entrada = {"agent_type": "revisor-reglas", "agent_transcript_path": _transcript(tmp_path, respuesta)}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: "h1", coste=lambda m, t: None)
    assert registro["veredicto"] == veredicto
    assert registro["huella_cambios"] == "h1"


def _tabla(**resultados):
    """Tabla completa del revisor; cada regla PASS salvo las indicadas (valor = celda de resultado)."""
    filas = [f"| {resultados.pop('_id_' + r, r)} | {resultados.get(r, 'PASS')} | evidencia |"
             for r in sorted(registro_uso.REGLAS_REVISOR)]
    return "| Id | Resultado | Evidencia |\n|---|---|---|\n" + "\n".join(filas)


@pytest.mark.parametrize(
    ("respuesta", "reglas"),
    [
        (_tabla(T2="FAIL") + "\nVEREDICTO: FAIL", ["T2"]),
        (_tabla(S2="**FAIL**", T2="FAIL", C1="N/A") + "\nVEREDICTO: FAIL", ["S2", "T2"]),
        (_tabla() + "\nVEREDICTO: PASS", []),
        # Otras grafías del resultado o del Id siguen contando como FAIL.
        (_tabla(S2="Fail", T2="FAIL") + "\nVEREDICTO: FAIL", ["S2", "T2"]),
        (_tabla(_id_S2="`S2`", S2="`FAIL`", T2="FAIL") + "\nVEREDICTO: FAIL", ["S2", "T2"]),
        # Una mención de T2 FAIL fuera de la tabla no cuenta.
        (_tabla() + "\nEl T2 | FAIL anterior\nVEREDICTO: FAIL", []),
    ],
)
def test_reglas_fail_del_revisor(tmp_path, respuesta, reglas):
    entrada = {"agent_type": "revisor-reglas", "agent_transcript_path": _transcript(tmp_path, respuesta)}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: "h1", coste=lambda m, t: None)
    assert registro["reglas_fail"] == reglas


@pytest.mark.parametrize(
    "respuesta",
    [
        "VEREDICTO: FAIL",
        # Falta una regla de la tabla.
        "\n".join(l for l in _tabla(T2="FAIL").splitlines() if not l.startswith("| S2 ")) + "\nVEREDICTO: FAIL",
        # Resultado no reconocido en una fila de regla.
        _tabla(S2="FALLA", T2="FAIL") + "\nVEREDICTO: FAIL",
        # Regla repetida.
        _tabla(T2="FAIL") + "\n| S2 | FAIL | otra |\nVEREDICTO: FAIL",
    ],
)
def test_reglas_fail_sin_detalle_fiable_no_se_registra(tmp_path, respuesta):
    """Fallo cerrado: sin ``reglas_fail`` el FAIL nunca se excusa."""
    entrada = {"agent_type": "revisor-reglas", "agent_transcript_path": _transcript(tmp_path, respuesta)}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: "h1", coste=lambda m, t: None)
    assert "reglas_fail" not in registro and registro["veredicto"] == "FAIL"


@pytest.mark.parametrize(
    ("respuesta", "veredicto", "inconclusas"),
    [
        # Bloqueo que impide comprobar T2: INCONCLUSO, no FAIL.
        (_tabla(T2="INCONCLUSO") + "\nVEREDICTO: INCONCLUSO", "INCONCLUSO", ["T2"]),
        (_tabla(S1="**inconcluso**", T2="INCONCLUSO") + "\nVEREDICTO: INCONCLUSO", "INCONCLUSO", ["S1", "T2"]),
        # Un PASS declarado con alguna regla INCONCLUSO en la tabla no es PASS.
        (_tabla(T2="INCONCLUSO") + "\nVEREDICTO: PASS", "INCONCLUSO", ["T2"]),
        # Un FAIL real en la tabla manda, diga lo que diga la línea de veredicto.
        (_tabla(S2="FAIL", T2="INCONCLUSO") + "\nVEREDICTO: INCONCLUSO", "FAIL", ["T2"]),
        (_tabla(S2="FAIL") + "\nVEREDICTO: PASS", "FAIL", []),
        # INCONCLUSO declarado sin ninguna regla INCONCLUSO en la tabla: FAIL.
        (_tabla() + "\nVEREDICTO: INCONCLUSO", "FAIL", []),
    ],
)
def test_veredicto_inconcluso_del_revisor(tmp_path, respuesta, veredicto, inconclusas):
    entrada = {"agent_type": "revisor-reglas", "agent_transcript_path": _transcript(tmp_path, respuesta)}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: "h1", coste=lambda m, t: None)
    assert (registro["veredicto"], registro["reglas_inconclusas"]) == (veredicto, inconclusas)


@pytest.mark.parametrize(
    "respuesta",
    [
        # Sin tabla fiable un INCONCLUSO no se acepta (fallo cerrado).
        "VEREDICTO: INCONCLUSO",
        "\n".join(l for l in _tabla(T2="INCONCLUSO").splitlines() if not l.startswith("| S2 "))
        + "\nVEREDICTO: INCONCLUSO",
        # Dos veredictos.
        _tabla(T2="INCONCLUSO") + "\nVEREDICTO: INCONCLUSO\nVEREDICTO: PASS",
    ],
)
def test_inconcluso_sin_tabla_fiable_es_fail(tmp_path, respuesta):
    entrada = {"agent_type": "revisor-reglas", "agent_transcript_path": _transcript(tmp_path, respuesta)}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: "h1", coste=lambda m, t: None)
    assert registro["veredicto"] == "FAIL"


def test_veredicto_leido_del_handback(tmp_path):
    ruta = _transcript(tmp_path, "texto intermedio", handback="tabla\nVEREDICTO: PASS")
    registro = registro_uso.construir_registro({"agent_type": "revisor-reglas", "agent_transcript_path": ruta}, huella=lambda raiz: "h")
    assert registro["veredicto"] == "PASS"


def test_otros_agentes_sin_veredicto(tmp_path):
    entrada = {"agent_type": "documentador", "agent_transcript_path": _transcript(tmp_path, "VEREDICTO: PASS")}
    registro = registro_uso.construir_registro(entrada, huella=lambda raiz: pytest.fail("no debe calcularse"))
    assert "veredicto" not in registro
    assert registro["modelo"] == "claude-opus-5-5"


def test_transcript_ausente(tmp_path):
    registro = registro_uso.construir_registro({"agent_type": "documentador", "agent_transcript_path": str(tmp_path / "x")})
    assert registro["error"] == "transcript_no_disponible"


# 8b. Agrupación de revisiones por huella al leer (uso.jsonl append-only)


def _parada(agent_id, n, huella="h1", veredicto="PASS", **extra):
    # Una línea de SubagentStop: el uso es el acumulado del transcript.
    return {"agent_type": "revisor-reglas", "agent_id": agent_id, "ts": f"t{agent_id}{n:02d}",
            "veredicto": veredicto, "huella_cambios": huella,
            "tokens": {"input_tokens": n, "output_tokens": 10 * n},
            "coste": {"usd": 0.1 * n, "eur": 0.05 * n},
            "peticiones_api": n, "llamadas_herramientas": n, "herramientas_bloqueadas": 1, **extra}


def test_revision_de_bbee3e2_se_lee_como_una():
    # Forma real de la revisión de bbee3e2: 16 líneas, 2 ejecuciones (12 + 4).
    registros = [_parada("a", n) for n in range(1, 13)] + [_parada("b", n) for n in range(1, 5)]
    registros.insert(5, {"agent_type": "documentador", "agent_id": "d", "tokens": {"input_tokens": 7}})
    (revision,) = estado_git.agrupar_revisiones(registros)
    assert (revision["lineas"], revision["ejecuciones"]) == (16, 2)
    assert revision["paradas_por_ejecucion"] == {"a": 12, "b": 4}
    # Último acumulado de cada ejecución, sin sumar repetidos: 12 + 4.
    assert revision["tokens"] == {"input_tokens": 16, "output_tokens": 160}
    assert revision["coste"] == {"usd": 1.6, "eur": 0.8, "parcial": False}
    assert revision["peticiones_api"] == 16
    assert revision["herramientas_bloqueadas"] == 2
    assert revision["veredicto"] == "PASS"
    resumen = estado_git.resumen_uso(registros)
    assert [r["agent_type"] for r in resumen] == ["documentador", "revisor-reglas"]


def test_agrupacion_separa_huellas_y_repositorios():
    otro = estado_git.clave_repositorio("C:/otro_worktree")
    registros = [_parada("a", 1), _parada("b", 1, huella="h2"), _parada("c", 1, repositorio=otro),
                 _parada("d", 2, veredicto="FAIL"),
                 {"agent_type": "revisor-reglas", "agent_id": "e", "error": "transcript_no_disponible"}]
    revisiones = estado_git.agrupar_revisiones(registros)
    assert [(r["huella_cambios"], r["ejecuciones"], r["veredicto"]) for r in revisiones] == [
        ("h2", 1, "PASS"), ("h1", 1, "PASS"), ("h1", 2, "FAIL")]
    assert revisiones[1]["repositorio"] == otro


def test_registro_de_uso_sigue_siendo_append_only(tmp_path, monkeypatch):
    monkeypatch.setenv("CONTROLFARMACIAS_LOG_DIR", str(tmp_path))
    ruta = tmp_path / "agentes" / "uso.jsonl"
    ruta.parent.mkdir()
    ruta.write_text(json.dumps(_parada("a", 1)) + "\n", encoding="utf-8")
    antes = ruta.read_bytes()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps(
        {"agent_type": "revisor-reglas", "agent_id": "a", "agent_transcript_path": str(tmp_path / "x")}).encode())))
    assert registro_uso.main() == 0
    assert ruta.read_bytes().startswith(antes)
    assert len(ruta.read_text(encoding="utf-8").splitlines()) == 2


# 9. Huella de cambios


@pytest.fixture
def repo(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git no disponible")
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "a.txt").write_text("uno", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    return tmp_path, git


def test_huella_estable_con_git_add_y_sensible_al_contenido(repo):
    ruta, git = repo
    limpia = estado_git.huella_cambios(str(ruta))
    (ruta / "a.txt").write_text("dos", encoding="utf-8")
    (ruta / "nuevo.txt").write_text("x", encoding="utf-8")
    cambiada = estado_git.huella_cambios(str(ruta))
    assert cambiada != limpia
    git("add", "-A")
    assert estado_git.huella_cambios(str(ruta)) == cambiada
    (ruta / "nuevo.txt").write_text("y", encoding="utf-8")
    assert estado_git.huella_cambios(str(ruta)) != cambiada


# 10. Hito 2BS: tests/consultar_suite.py (T2 del revisor sin leer el registro)


def _consulta():
    spec = importlib.util.spec_from_file_location("consultar_suite_2bs", RAIZ / "tests" / "consultar_suite.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _linea_suite(ruta, **cambios):
    detalle = estado_git.detalle_cambios(str(ruta))
    linea = {"repositorio": estado_git.clave_repositorio(str(ruta)), "base": detalle["base"],
             "rutas": detalle["rutas"], "huella": estado_git.huella_de(detalle), "alcance": "completa",
             "verde": True, "arbol_cambiado_durante_la_suite": False, "passed": 5, "failed": 0, "errors": 0,
             "skipped": 0, "ts_inicio": "a", "ts_fin": "b", "args": ["tests/", "--basetemp=secreto"]}
    linea.update(cambios)
    return linea


def _registro_suites(fuera, *lineas):
    ruta = fuera.mktemp("registro_2bs") / "registro.jsonl"
    ruta.write_text("".join(json.dumps(linea) + "\n" for linea in lineas), encoding="utf-8")
    return str(ruta)


@pytest.fixture
def repo_con_cambios(repo):
    ruta, git = repo
    (ruta / "a.txt").write_text("cambiado", encoding="utf-8")
    (ruta / "nuevo.py").write_text("y", encoding="utf-8")
    return ruta


def test_consulta_suite_pass_sin_exponer_el_registro(repo_con_cambios, tmp_path_factory):
    ruta = repo_con_cambios
    otra = _linea_suite(ruta, huella="otra", base="otra")
    # Hito SUITE: el repositorio de prueba no tiene SUITE_HISTORICA, así que la histórica se exige exacta.
    registro = _registro_suites(tmp_path_factory, otra, _linea_suite(ruta, alcance="historica"), _linea_suite(ruta))
    respuesta = _consulta().consultar(ruta, registro)
    assert respuesta["t2"] == "PASS"
    assert respuesta["exigida"] == "completa" and respuesta["historica_exigida"] == "exacta"
    assert respuesta["suite"]["via"] == "directa" and respuesta["historica"]["verde"] is True
    assert respuesta["rutas"] == ["a.txt", "nuevo.py"]
    assert set(respuesta["suite"]) == set(_consulta().CAMPOS_SUITE) | {"via"}
    assert "secreto" not in json.dumps(respuesta) and "otra" not in json.dumps(respuesta)


@pytest.mark.parametrize(
    "cambios",
    [{"verde": False, "failed": 1}, {"alcance": "parcial"}, {"alcance": "rapida"}, {"huella": "otra"},
     {"arbol_cambiado_durante_la_suite": True}, {"repositorio": "otro"}],
)
def test_consulta_suite_fail(repo_con_cambios, tmp_path_factory, cambios):
    registro = _registro_suites(tmp_path_factory, _linea_suite(repo_con_cambios, **cambios))
    assert _consulta().consultar(repo_con_cambios, registro)["t2"] == "FAIL"


def test_consulta_suite_la_ultima_de_alcance_suficiente_manda(repo_con_cambios, tmp_path_factory):
    registro = _registro_suites(tmp_path_factory, _linea_suite(repo_con_cambios),
                                _linea_suite(repo_con_cambios, verde=False, failed=2))
    assert _consulta().consultar(repo_con_cambios, registro)["t2"] == "FAIL"


def test_consulta_suite_sin_registro_ni_cambios(repo, tmp_path):
    ruta, _git = repo
    assert _consulta().consultar(ruta, str(tmp_path / "no_existe.jsonl"))["t2"] == "FAIL"


def test_consulta_suite_documentacion_admite_la_rapida(repo, tmp_path_factory):
    ruta, _git = repo
    (ruta / "nota.md").write_text("x", encoding="utf-8")
    registro = _registro_suites(tmp_path_factory, _linea_suite(ruta, alcance="rapida"))
    respuesta = _consulta().consultar(ruta, registro)
    assert (respuesta["exigida"], respuesta["t2"]) == ("rapida", "PASS")


def test_consulta_suite_no_escribe(repo_con_cambios, tmp_path_factory):
    registro = _registro_suites(tmp_path_factory, _linea_suite(repo_con_cambios))
    zonas = (repo_con_cambios, Path(registro).parent)
    def foto():
        return {p: p.read_bytes() for z in zonas for p in z.rglob("*") if p.is_file() and ".git" not in p.parts}
    antes = foto()
    _consulta().consultar(repo_con_cambios, registro)
    assert foto() == antes


def test_definicion_del_revisor_usa_la_consulta():
    texto = (RAIZ / ".claude" / "agents" / "revisor-reglas.md").read_text(encoding="utf-8")
    assert "tests/consultar_suite.py" in texto
    assert "suites.jsonl" not in texto


# 11. PERMISOS-1 (DECISIÓN DE PIO, 2026-11-27)


@pytest.mark.parametrize("comando, motivo", [
    ("git push", "git_push"),
    ("git push origin main", "git_push"),
    ("git -C C:/ControlFarmacias/Programa push", "git_push"),
    ('git -C "C:/Control Farmacias" push --dry-run', "git_push"),
    ("git -c user.name=x push", "git_push"),
    ("git.exe --no-pager push", "git_push"),
    ("git reset --hard HEAD", "git_reset"),
    ("git -C . reset --soft HEAD~1", "git_reset"),
    ("Register-ScheduledTask -TaskName x", "tarea_programada"),
    ("Set-ScheduledTask -TaskName x", "tarea_programada"),
    ("Unregister-ScheduledTask -TaskName x", "tarea_programada"),
    ("Start-ScheduledTask -TaskName x", "tarea_programada"),
    ("Stop-ScheduledTask -TaskName x", "tarea_programada"),
    ("Enable-ScheduledTask -TaskName x", "tarea_programada"),
    ("Disable-ScheduledTask -TaskName x", "tarea_programada"),
    ("python x.py postgres://u@h:5432/db", "conexion_supabase"),
    ("python x.py postgresql://u@h/db", "conexion_supabase"),
    ("curl https://abc.supabase.co/rest/v1", "conexion_supabase"),
    ("python x.py aws-0-eu-west-1.pooler.supabase.com 5432", "conexion_supabase"),
    ("cat logs/noche.log", "logs"),
    ("Get-Content C:/ControlFarmacias/Programa/logs/identidad.log", "logs"),
    ("type logs\\x.txt", "logs"),
    # DECISIÓN DE PIO (2026-12-02): core.hooksPath con cualquier mayúscula, GIT_CONFIG_* y git commit -n.
    ("git -c core.hooksPath=NUL commit -F msg.txt", "git_hookspath"),
    ("git -c CORE.HOOKSPATH=NUL commit -m x", "git_hookspath"),
    ("git -c Core.HooksPath=/dev/null commit -m x", "git_hookspath"),
    ("git commit -m x -c core.hookspath=NUL", "git_hookspath"),
    ("git config --local CoRe.HoOkSpAtH x", "git_hookspath"),
    ("git -C . -c core.hooksPath= commit -m x", "git_hookspath"),
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath git commit -m x", "git_hookspath"),
    ("$env:GIT_CONFIG_COUNT=1", "git_config_entorno"),
    ("export GIT_CONFIG_PARAMETERS=x", "git_config_entorno"),
    ("set GIT_CONFIG_GLOBAL=x", "git_config_entorno"),
    ("$env:git_config_key_0='x'", "git_config_entorno"),
    ("git commit -n -m x", "git_commit_n"),
    ("git commit -m x -n", "git_commit_n"),
    ("git commit -nm x", "git_commit_n"),
    ("git commit -an -m x", "git_commit_n"),
    ("git -C . commit -n -F msg.txt", "git_commit_n"),
    ("git add a.py; git commit -n -m x", "git_commit_n"),
])
@pytest.mark.parametrize("herramienta", ["Bash", "PowerShell"])
def test_permisos_1_bloquea_en_el_hook(herramienta, comando, motivo):
    assert _decidir(herramienta, {"command": comando}).motivo == motivo


@pytest.mark.parametrize("comando", [
    "git status --short", "git log -3", "git diff HEAD", "git show HEAD", "git stash list",
    "Get-ScheduledTask -TaskName x", "Get-ScheduledTaskInfo -TaskName x",
    "python -m src.facturas.runtime_supabase.compositor_manual",
    "Get-Content docs/blogs/a.md", "git log --oneline",
    "pytest tests/test_pushover.py --basetemp=x",
    # DECISIÓN DE PIO (2026-12-02): lo de git que no salta hooks sigue pasando por esta barrera.
    "git log -n 3", "git log --name-only -3", "git diff --name-only HEAD", "git show --no-patch HEAD",
])
def test_permisos_1_no_bloquea_lo_permitido(comando):
    assert _bash(comando).codigo == 0


@pytest.mark.parametrize("herramienta, entrada", [
    ("Read", {"file_path": "logs/noche.log"}),
    ("Read", {"file_path": str(RAIZ / "logs" / "identidad" / "x.log")}),
    ("Edit", {"file_path": "logs/x.txt"}),
    ("Write", {"file_path": "logs/sub/x.txt"}),
    ("Glob", {"pattern": "*.log", "path": "logs"}),
    ("Grep", {"pattern": "x", "path": "logs/noche"}),
])
def test_permisos_1_logs_entero_bloqueado_por_ruta(herramienta, entrada):
    assert _decidir(herramienta, entrada).motivo in ("logs", "registro_agentes")


def test_permisos_1_logs_no_bloquea_el_resto():
    assert _decidir("Read", {"file_path": "docs/contexto/ESTADO_ACTUAL.md"}).codigo == 0
    assert _decidir("Grep", {"pattern": "x", "path": "src"}).codigo == 0


def test_permisos_1_fail_de_proceso_solo_t2(tmp_path):
    """Un FAIL «de proceso» (solo T2) con PASS posterior no cuenta; cualquier otra regla, o T2 con otra, sí."""
    assert estado_git.REGLAS_DE_PROCESO == frozenset({"T2"})
    suite = _suite_completa_verde(tmp_path)
    proceso = _uso(tmp_path, _revision("a", "FAIL", ["T2"]), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", proceso, ["src/x.py"], suite).codigo == 0
    for fallidas in (["M1"], ["T2", "M1"], []):
        ruta = _uso(tmp_path, _revision("a", "FAIL", fallidas), _revision("b", "PASS", []))
        assert barreras.barrera_commit("h1", ruta, ["src/x.py"], suite).motivo == "commit_revisor_fail", fallidas


def test_permisos_1_en_curso_es_inconcluso_y_un_pass_posterior_lo_levanta(tmp_path):
    suite = _suite_completa_verde(tmp_path)
    en_curso = _uso(tmp_path, _revision("a", "INCONCLUSO"))
    assert barreras.barrera_commit("h1", en_curso, ["src/x.py"], suite).motivo == "commit_revisor_inconcluso"
    levantado = _uso(tmp_path, _revision("a", "INCONCLUSO"), _revision("b", "PASS", []))
    assert barreras.barrera_commit("h1", levantado, ["src/x.py"], suite).codigo == 0


def test_permisos_1_commit_de_codigo_sin_rutas_historicas_no_exige_historica(tmp_path):
    ruta = _uso(tmp_path, _revision("a", "PASS", []))
    solo_completa = _suites(tmp_path, {"huella": "h1", "alcance": "completa", "verde": True})
    assert barreras.barrera_commit("h1", ruta, ["src/x.py"], solo_completa).codigo == 0
    assert barreras.barrera_commit("h1", ruta, ["sql/migrations/42_x.sql"], solo_completa).motivo == \
        "commit_sin_historica"


def _marca(directorio, pid, inicio):
    directorio.mkdir(parents=True, exist_ok=True)
    (directorio / f"{pid}.json").write_text(json.dumps({"pid": pid, "ts_inicio": inicio}), encoding="utf-8")


def test_permisos_1_suites_en_curso(tmp_path):
    import datetime
    import os
    import subprocess
    import sys
    ahora = datetime.datetime.now().astimezone()
    directorio = tmp_path / estado_git.NOMBRE_EN_CURSO
    assert estado_git.suites_en_curso(str(directorio)) == []
    _marca(directorio, os.getpid(), ahora.isoformat())
    assert [m["pid"] for m in estado_git.suites_en_curso(str(directorio))] == [os.getpid()]
    # Marca vieja o de un proceso que ya terminó: no cuenta.
    terminado = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True,
                               text=True, check=True)
    _marca(directorio, int(terminado.stdout), ahora.isoformat())
    vieja = tmp_path / "vieja"
    _marca(vieja, os.getpid(), (ahora - datetime.timedelta(hours=4)).isoformat())
    assert [m["pid"] for m in estado_git.suites_en_curso(str(directorio))] == [os.getpid()]
    assert estado_git.suites_en_curso(str(vieja)) == []


def test_permisos_1_consulta_en_curso_no_lee_el_registro(repo_con_cambios, tmp_path_factory):
    import datetime
    import os
    registro = _registro_suites(tmp_path_factory, _linea_suite(repo_con_cambios, alcance="historica"),
                                _linea_suite(repo_con_cambios))
    _marca(Path(estado_git.directorio_en_curso(registro)), os.getpid(),
           datetime.datetime.now().astimezone().isoformat())
    respuesta = _consulta().consultar(repo_con_cambios, registro)
    assert respuesta == {"base": respuesta["base"], "rutas": ["a.txt", "nuevo.py"], "suites_en_curso": 1,
                         "t2": "EN_CURSO"}


def test_permisos_1_registro_marca_y_quita_la_suite_en_curso(tmp_path):
    import os
    import registro_suite
    registro = registro_suite.RegistroSuite()
    marca = registro.marcar_inicio(tmp_path / "suites_en_curso")
    assert marca.exists() and json.loads(marca.read_text(encoding="utf-8"))["pid"] == os.getpid()
    registro.quitar_marca()
    assert not marca.exists()
    registro.quitar_marca()  # sin marca: no falla


def test_permisos_1_definicion_del_revisor_en_curso_es_inconcluso():
    texto = (RAIZ / ".claude" / "agents" / "revisor-reglas.md").read_text(encoding="utf-8")
    assert '"t2": "EN_CURSO"' in texto and "INCONCLUSO" in texto
