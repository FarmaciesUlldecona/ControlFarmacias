"""P1 (DECISION DE PIO, 2026-12-13): bases de test creadas y borradas con SQL por una sesion larga sobre ``postgres``.

``crear_base``/``borrar_base`` sustituyen a ``docker exec createdb``/``dropdb`` (que ejecutan en el servidor las mismas
sentencias). Se comprueba que la copia de una plantilla trae su esquema, que el borrado forzado expulsa una sesion
abierta, que la sesion larga sobrevive a ``cerrar_sesiones()`` entre tests, que copiar una plantilla con alguien
conectado falla cerrado como antes y que solo se admiten nombres de base generados por el harness.
Sin produccion ni Farmatic.
"""
from __future__ import annotations

import pytest

import pg17_local as pgl


@pytest.mark.parametrize("nombre", ["", "Cf_caso", "cf-caso", 'cf"; drop database postgres; --', "a" * 64, None])
def test_solo_admite_nombres_de_base_del_harness(nombre):
    with pytest.raises(ValueError):
        pgl._identificador(nombre)


def test_admite_los_nombres_que_genera_el_harness():
    assert pgl._identificador("cf_caso_0123456789ab") == '"cf_caso_0123456789ab"'
    assert pgl._identificador("cf_plantilla_48_rollback") == '"cf_plantilla_48_rollback"'


@pytest.mark.pg17_local
def test_crear_copiar_y_borrar_bases_por_la_sesion_larga(pg17_contenedor, pg17_plantilla):
    plantilla = pg17_plantilla("16")
    pg = pgl.base_desde(pg17_contenedor, plantilla)
    try:
        # La copia trae el esquema de la plantilla.
        assert pg.sql("select to_regclass('public.documentos_facturas') is not null") == "t"
        assert pg.sql(pgl.FLAGS_SQL) == pgl.FLAGS_ESPERADOS
        admin = pgl._ADMIN[pg17_contenedor]
        # La sesion larga no es de ninguna base de test: cerrar_sesiones() no la cierra.
        pgl.cerrar_sesiones()
        assert pgl._ADMIN.get(pg17_contenedor) is admin and admin.viva()
        # Con alguien conectado a la plantilla, la copia falla cerrado (como createdb -T).
        origen = pgl._Pg(pg17_contenedor, pg.db)
        origen.sql("select 1")
        with pytest.raises(RuntimeError, match="being accessed by other users"):
            pgl.crear_base(pg17_contenedor, "cf_caso_p1_copia", pg.db)
        # La sesion se rehace sola tras el error.
        assert pgl.sql_admin(pg17_contenedor, "select 1") == "1"
        # El borrado forzado expulsa la sesion abierta (como dropdb --force).
        pgl.borrar_base(pg17_contenedor, pg.db)
        existe = f"select count(*) from pg_database where datname = '{pg.db}'"
        assert pgl.sql_admin(pg17_contenedor, existe) == "0"
        # IF EXISTS: borrar una base que ya no existe no es un error.
        pgl.borrar_base(pg17_contenedor, pg.db)
        pgl.borrar_base(pg17_contenedor, pg.db, forzar=False)
    finally:
        pgl.cerrar_sesiones()
        pgl.borrar_base(pg17_contenedor, pg.db)
        pgl.borrar_base(pg17_contenedor, "cf_caso_p1_copia")
