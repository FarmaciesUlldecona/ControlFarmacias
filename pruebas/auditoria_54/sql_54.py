"""Migracion 54 (APROBADA por Pio el 2026-12-18; orden 51 -> H7-LAB-1c de la web (56a91c4) -> 54): SQL comun del
despliegue, del preflight y del postcheck READ_ONLY. Modulo puro: sin conexiones ni imports del repositorio.

- ``nif_valido_sql(x)`` y ``normalizar_sql(x)``: la misma regla que las funciones de la 54 (cf_nif_espanol_valido y
  cf_normalizar_cif) y que la web (normalizarCifComparable y nifEspanolValido de server/cashflow/cif_fila.ts), como
  expresion SQL de solo lectura, para contar ANTES de aplicar la 54 (cuando las funciones aun no existen). Los tests
  comprueban en PG17 que la expresion, las funciones y la regla de la web dan lo mismo.
- ``CASOS``: los ejemplos de la web (h7_lab1.test.ts, 17/12) y algunos mas; el postcheck los vuelve a comprobar con
  la funcion ya aplicada.
"""
from __future__ import annotations

PATRON_CIF = "^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$"
PATRON_ANTIGUO = "^[A-Z0-9]{5,20}$"
LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"

FUNCIONES = ("cf_nif_espanol_valido", "cf_normalizar_cif", "cf_facturas_normalizar_proveedor_cif")
FIRMAS = ("cf_nif_espanol_valido(text)", "cf_normalizar_cif(text)", "cf_facturas_normalizar_proveedor_cif()")
TRIGGER = "facturas_normalizar_proveedor_cif"
# (tabla, columna, restriccion antigua de la 35/40, restriccion nueva de la 54)
TABLAS_WEB = (("proveedores_forma_pago", "cif", "proveedores_forma_pago_cif_check", "proveedores_forma_pago_cif"),
              ("cf_cashflow_conceptos", "proveedor_cif", "cf_cashflow_conceptos_proveedor_cif_check",
               "cf_cashflow_conceptos_proveedor_cif"))
RESTRICCIONES = tuple(r for t in TABLAS_WEB for r in (t[2], t[3]))

# (entrada, esperado). Los 22 primeros son los de la web (h7_lab1.test.ts:325-345).
CASOS = (
    ("ESA61674347", "A61674347"), ("ES A-61674347", "A61674347"), ("es a-61.674.347", "A61674347"),
    ("A61674347", "A61674347"), ("a 61674347", "A61674347"), (" ES-A61674347 ", "A61674347"),
    ("ES F-30004444", "F30004444"),
    ("ESX", "ESX"), ("ES12345", "ES12345"), ("ESZZ1234567", "ESZZ1234567"), ("ESPANA2026", "ESPANA2026"),
    ("ESA61674348", "ESA61674348"),
    ("ES x1234567l", "X1234567L"), ("ES y1234567x", "Y1234567X"), ("ES z1234567r", "Z1234567R"),
    ("ESX1234567A", "ESX1234567A"), ("ES12345678Z", "12345678Z"), ("ES12345678A", "ES12345678A"),
    ("ESQ2826000H", "Q2826000H"), ("ESQ28260008", "ESQ28260008"),
    ("", None), (" - ", None),
    (None, None), ("ESK1234567L", "K1234567L"), ("ES A50004324", "A50004324"), ("ESF08173395", "F08173395"),
    ("es-a08283624", "A08283624"), ("b-30.462.451", "B30462451"), ("ES", "ES"),
)


def _lit(valor: str | None) -> str:
    return "null::text" if valor is None else "'" + valor.replace("'", "''") + "'::text"


def nif_valido_sql(x: str) -> str:
    """NIF (DNI), NIE (X/Y/Z), K/L/M o CIF espanol con formato y digito de control, para la expresion SQL ``x``
    (ya en mayusculas y sin separadores). CASE: los digitos solo se leen si el formato es correcto."""
    x = f"({x})"
    l = f"'{LETRAS_DNI}'"
    cif = (f"(select case when substr({x}, 1, 1) in ('A','B','E','H') then substr({x}, 9, 1) = s.c::text "
           f"when substr({x}, 1, 1) in ('K','P','Q','S','N','W') then substr({x}, 9, 1) = substr('JABCDEFGHI', s.c + 1, 1) "
           f"else substr({x}, 9, 1) in (s.c::text, substr('JABCDEFGHI', s.c + 1, 1)) end "
           f"from (select ((10 - sum(case when g.i % 2 = 1 then substr({x}, g.i + 2, 1)::int "
           f"else (2 * substr({x}, g.i + 2, 1)::int) / 10 + (2 * substr({x}, g.i + 2, 1)::int) % 10 end) % 10) % 10)::int as c "
           f"from generate_series(0, 6) as g(i)) s)")
    return (f"(case when {x} ~ '^[0-9]{{8}}[A-Z]$' "
            f"then substr({l}, (substr({x}, 1, 8)::bigint % 23)::int + 1, 1) = substr({x}, 9, 1) "
            f"when {x} ~ '^[XYZ][0-9]{{7}}[A-Z]$' "
            f"then substr({l}, (((strpos('XYZ', substr({x}, 1, 1)) - 1)::text || substr({x}, 2, 7))::bigint % 23)::int + 1, 1) "
            f"= substr({x}, 9, 1) "
            f"when {x} ~ '^[KLM][0-9]{{7}}[A-Z]$' "
            f"then substr({l}, (substr({x}, 2, 7)::bigint % 23)::int + 1, 1) = substr({x}, 9, 1) "
            f"when {x} ~ '^[ABCDEFGHJNPQRSUVW][0-9]{{7}}[0-9A-J]$' then {cif} "
            f"else false end)")


def normalizar_sql(x: str) -> str:
    """CIF normalizado de la expresion SQL ``x``: mayusculas, solo A-Z y 0-9, sin ES solo si lo que queda es un NIF,
    NIE o CIF espanol valido; vacio -> null."""
    v = "n.v"
    return (f"(select case when {v} = '' then null "
            f"when left({v}, 2) = 'ES' and {nif_valido_sql(f'substr({v}, 3)')} then substr({v}, 3) else {v} end "
            f"from (select regexp_replace(upper(({x})::text), '[^A-Z0-9]', '', 'g') as v) n)")


def sin_separadores_sql(x: str) -> str:
    return f"regexp_replace(upper(coalesce(({x})::text, '')), '[^A-Z0-9]', '', 'g')"


def conteos_sql() -> str:
    """Recuentos de solo lectura del estado de los CIF (sin las funciones de la 54): facturas que la normalizacion
    cambiaria, filas con prefijo ES y filas fuera del formato del CHECK en las dos tablas de la web."""
    partes = [
        "'facturas', (select count(*) from public.facturas)",
        "'facturas_con_cif', (select count(*) from public.facturas where proveedor_cif is not null)",
        f"'facturas_cif_cambiaria', (select count(*) from public.facturas "
        f"  where proveedor_cif is distinct from {normalizar_sql('proveedor_cif')})",
        f"'facturas_con_es', (select count(*) from public.facturas where {sin_separadores_sql('proveedor_cif')} like 'ES%')",
    ]
    for tabla, columna, _, _ in TABLAS_WEB:
        partes += [
            f"'{tabla}', (select count(*) from public.{tabla})",
            f"'{tabla}_con_cif', (select count(*) from public.{tabla} where {columna} is not null)",
            f"'{tabla}_con_es', (select count(*) from public.{tabla} where {sin_separadores_sql(columna)} like 'ES%')",
            f"'{tabla}_fuera_de_formato', (select count(*) from public.{tabla} "
            f"  where {columna} is not null and {columna} !~ '{PATRON_CIF}')",
        ]
    return "select jsonb_build_object(" + ", ".join(partes) + ")::text"


# Recuentos que deben ser 0 para aplicar la 54 (el preflight y el despliegue fallan cerrados si alguno no lo es).
CONTEOS_A_CERO = ("facturas_cif_cambiaria", "facturas_con_es") + tuple(
    f"{t}_{s}" for t, *_ in TABLAS_WEB for s in ("con_es", "fuera_de_formato"))


def restriccion_def(columna: str, patron: str) -> str:
    """Texto de pg_get_constraintdef de un CHECK ``columna ~ patron``."""
    return f"CHECK (({columna} ~ '{patron}'::text))"


def casos_sql(funcion: str = "public.cf_normalizar_cif") -> str:
    """true si la funcion da el resultado esperado en todos los CASOS."""
    return ("(select bool_and(" + funcion + "(c.e) is not distinct from c.r) from (values "
            + ", ".join(f"({_lit(e)}, {_lit(r)})" for e, r in CASOS) + ") c(e, r))")


def normalizar_python(v: str | None) -> str | None:
    """La regla de la web (normalizarCifComparable) en Python, para los tests."""
    if v is None:
        return None
    t = "".join(ch for ch in v.upper() if ch.isascii() and ch.isalnum())
    if t == "":
        return None
    return t[2:] if t.startswith("ES") and nif_valido_python(t[2:]) else t


def nif_valido_python(c: str) -> bool:
    """nifEspanolValido de la web en Python, para los tests."""
    import re
    if re.fullmatch(r"[0-9]{8}[A-Z]", c):
        return LETRAS_DNI[int(c[:8]) % 23] == c[8]
    if re.fullmatch(r"[XYZ][0-9]{7}[A-Z]", c):
        return LETRAS_DNI[int(str("XYZ".index(c[0])) + c[1:8]) % 23] == c[8]
    if re.fullmatch(r"[KLM][0-9]{7}[A-Z]", c):
        return LETRAS_DNI[int(c[1:8]) % 23] == c[8]
    m = re.fullmatch(r"([ABCDEFGHJNPQRSUVW])([0-9]{7})([0-9A-J])", c)
    if m is None:
        return False
    suma = 0
    for i, x in enumerate(int(d) for d in m.group(2)):
        suma += x if i % 2 == 1 else (2 * x) // 10 + (2 * x) % 10
    control = (10 - suma % 10) % 10
    como_cifra, como_letra = m.group(3) == str(control), m.group(3) == "JABCDEFGHI"[control]
    if m.group(1) in "ABEH":
        return como_cifra
    if m.group(1) in "KPQSNW":
        return como_letra
    return como_cifra or como_letra
