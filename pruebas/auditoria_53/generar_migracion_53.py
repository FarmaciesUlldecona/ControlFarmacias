"""Genera la lista cerrada (lista_53.json) y la migracion 53 (y su rollback) a partir de la medicion READ_ONLY del
2026-12-17 (CSV exportado por Pio del editor de Supabase: evidencias_53\\medicion_53.csv). DECISION DE PIO 17/12.

Solo acepta exactamente lo decidido: OK_LITERAL (NIF de la lectura = esperado), OK_DERIVADO (solo 5460017198 de
Cofares, sin NIF en la lectura) y la DISCREPANCIA de Logista 5011640669 cuyo NIF leido es el esperado con el prefijo
ES (opcion (a) de Pio). Cualquier otra fila -> error y no escribe nada.

Uso: python pruebas/auditoria_53/generar_migracion_53.py <medicion_53.csv>
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
SQL = ROOT / "sql/migrations/53_cf_proveedor_cif_facturas_antiguas.sql"
ROLLBACK = ROOT / "sql/migrations/53_cf_proveedor_cif_facturas_antiguas.rollback.sql"
LISTA = AQUI / "lista_53.json"
LOGISTA = ("5011640669", "A61674347")


def _nulo(valor: str) -> str | None:
    """El editor de Supabase exporta NULL como el texto «null»."""
    return None if valor in ("", "null") else valor


def leer_medicion(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        filas = list(csv.DictReader(fh))
    lista = []
    for f in filas:
        medido = _nulo(f["nif_lectura"])
        numero, esperado = f["numero_factura"], f["nif_esperado"]
        if f["medicion"] == "OK_LITERAL" and medido == esperado:
            origen = "LITERAL"
        elif f["medicion"] == "OK_DERIVADO" and medido is None and (numero, esperado) == ("5460017198", "A80904576"):
            origen = "DERIVADO"
        elif (f["medicion"] == "DISCREPANCIA" and (numero, esperado) == LOGISTA
              and medido == "ES" + esperado):
            origen = "LITERAL"
        else:
            raise SystemExit(f"FILA_NO_DECIDIDA:{f['medicion']}:{numero}")
        if _nulo(f["ya_marcada"]) not in ("false", "f") or _nulo(f["cif_actual"]) not in (None,):
            raise SystemExit(f"FILA_YA_CON_CIF_O_MARCA:{numero}")
        lista.append({"factura_id": f["factura_id"], "documento_id": f["documento_id"], "numero": numero,
                      "total": f["importe_total"], "archivo_hash": f["archivo_hash"], "nif_esperado": esperado,
                      "origen": origen, "nif_medido": medido, "proveedor": f["proveedor"]})
    lista.sort(key=lambda x: (x["numero"], x["factura_id"]))
    if len({x["factura_id"] for x in lista}) != len(lista):
        raise SystemExit("FACTURA_REPETIDA")
    return lista


def _cargar_despliegue():
    spec = importlib.util.spec_from_file_location("desplegar_53_gen", AQUI / "desplegar_53.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


CABECERA = """\
-- Migracion 53 (DECISION DE PIO del 2026-12-17): solo datos, en una transaccion. SIN DESPLEGAR: preflight, despliegue
-- antes de las 20:00 y solo con la confirmacion de Pio.
--
-- Antes de la 42 (2026-11-28) la persistencia no copiaba el NIF del emisor a facturas.proveedor_cif y la 42 no relleno
-- las facturas ya guardadas: {n} facturas de PIO, todas creadas antes del 28/11, siguen sin CIF (medicion READ_ONLY del
-- 2026-12-17, evidencias_53\\medicion_53.csv; lista en pruebas/auditoria_53/lista_53.json, generada con
-- generar_migracion_53.py). Sin CIF, la fila de Cashflow por CIF de la 51 no las encuentra (25 vencimientos futuros de
-- Alliance).
--
-- Por cada una se pone proveedor_cif y, en la procedencia de la factura, la clave proveedor_cif_origen (origen,
-- migracion, decision, NIF leido, prefijo ES quitado, sha del documento); updated_at lo pone el trigger de la 08. Nada
-- mas de la factura cambia (ni datos_extraidos, ni importes, ni estados, ni vencimientos). Una fila de historial por
-- factura con el CIF anterior.
-- - LITERAL ({literal}): el NIF de su lectura guardada (datos_extraidos.proveedor.nif.valor), solo si, sin el prefijo ES
--   (y solo cuando lo que queda es un CIF valido), es el esperado para su proveedor: A50004324 Alliance (tambien las de
--   Cencora), B30462451 Interhogar, F30004444 HEFAME, A61674347 Logista. En Logista 5011640669 la lectura trae
--   ESA61674347: se graba A61674347 y la marca anota prefijo_es_quitado (opcion (a) de Pio).
-- - DERIVADO ({derivado}): 5460017198 de Cofares, sin NIF en la lectura: A80904576.
--
-- Falla cerrada: si cualquiera no esta exactamente como se midio (numero, farmacia, total, documento y su sha, sin CIF ni
-- marca, mismo NIF leido y la regla anterior), no escribe nada. Sin ninguna (bases de prueba) no hace nada; con solo
-- algunas, falla. Idempotente: si ya se aplico (eventos en historial), no hace nada. No toca vencimientos,
-- conciliaciones, albaranes, documentos ni configuracion. Requiere la 42 y la 50; no depende de la 51.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is null then
        raise exception 'MIGRACION_42_AUSENTE';
    end if;
    if not exists (select 1 from pg_proc where pronamespace = 'public'::regnamespace
                   and proname = 'cf_lector_ia_registrar_confirmacion') then
        raise exception 'MIGRACION_50_AUSENTE';
    end if;
end
$requisitos$;

do $cif53$
declare
    c_evento constant text := 'PROVEEDOR_CIF_MIGRACION_53';
    c_decision constant text := 'PIO_2026-12-17';
    c_total constant integer := {n};
    r record;
    f public.facturas%rowtype;
    v_hash text;
    v_nif text;
    v_valido boolean;
    v_presentes integer;
    v_aplicadas integer;
    v_marca jsonb;
begin
    create temporary table cf_53_objetivo (
        factura_id uuid primary key, documento_id uuid not null, numero text not null, total numeric not null,
        archivo_hash text not null, nif_esperado text not null,
        origen text not null check (origen in ('LITERAL', 'DERIVADO')), nif_medido text
    ) on commit drop;
    insert into cf_53_objetivo values
"""

CUERPO = """\
    if (select count(*) from cf_53_objetivo) <> c_total then
        raise exception 'MIGRACION_53: la lista no tiene % facturas', c_total;
    end if;

    select count(*) into v_presentes from public.facturas x join cf_53_objetivo o on o.factura_id = x.id;
    if v_presentes = 0 then
        -- Como la 47: sin las facturas (bases de prueba) no hay nada que completar. En produccion, el preflight de
        -- desplegar_53.py exige las {n} y la postcondicion, que queden completadas.
        raise notice 'MIGRACION_53: ninguna de las {n} facturas existe, sin cambios';
        return;
    end if;
    select count(distinct h.factura_id) into v_aplicadas from public.historial_facturas h
      join cf_53_objetivo o on o.factura_id = h.factura_id where h.evento = c_evento;
    if v_aplicadas = c_total then
        raise notice 'MIGRACION_53: ya aplicada, sin cambios';
        return;
    end if;
    if v_aplicadas > 0 then
        raise exception 'MIGRACION_53: aplicada solo en parte (% de %)', v_aplicadas, c_total;
    end if;
    if v_presentes <> c_total then
        raise exception 'MIGRACION_53: faltan facturas (% de %)', v_presentes, c_total;
    end if;

    -- Primero, todas las comprobaciones; despues, las escrituras.
    for r in select * from cf_53_objetivo order by numero, factura_id loop
        select * into f from public.facturas where id = r.factura_id for update;
        if f.numero_factura is distinct from r.numero or f.farmacia <> 'PIO' or f.importe_total <> r.total
           or f.documento_id <> r.documento_id then
            raise exception 'MIGRACION_53: identidad distinta de la esperada en %', r.numero;
        end if;
        select d.archivo_hash into v_hash from public.documentos_facturas d where d.id = f.documento_id;
        if v_hash is distinct from r.archivo_hash then
            raise exception 'MIGRACION_53: SHA_NO_COINCIDE en %', r.numero;
        end if;
        if regexp_replace(upper(coalesce(f.proveedor_cif, '')), '[^A-Z0-9]', '', 'g') <> ''
           or f.provenance ? 'proveedor_cif_origen' then
            raise exception 'MIGRACION_53: CIF o marca ya presentes en %', r.numero;
        end if;
        v_nif := nullif(regexp_replace(upper(coalesce(f.datos_extraidos #>> '{{proveedor,nif,valor}}', '')),
                                       '[^A-Z0-9]', '', 'g'), '');
        if v_nif is distinct from r.nif_medido then
            raise exception 'MIGRACION_53: NIF leido distinto del medido en %', r.numero;
        end if;
        if r.origen = 'DERIVADO' then
            if v_nif is not null or r.numero <> '5460017198' or r.nif_esperado <> 'A80904576' then
                raise exception 'MIGRACION_53: DERIVADO no permitido en %', r.numero;
            end if;
        else
            -- Sin el prefijo ES solo si lo que queda es un CIF valido.
            if v_nif like 'ES%' then
                select {valido_sin_es} into v_valido;
                if v_valido then
                    v_nif := substr(v_nif, 3);
                end if;
            end if;
            select {valido} into v_valido;
            if not coalesce(v_valido, false) or v_nif is distinct from r.nif_esperado then
                raise exception 'MIGRACION_53: NIF_NO_ESPERADO en %', r.numero;
            end if;
        end if;
    end loop;

    for r in select * from cf_53_objetivo order by numero, factura_id loop
        select * into f from public.facturas where id = r.factura_id;
        v_marca := jsonb_build_object(
            'origen', r.origen, 'migracion', 53, 'decision', c_decision,
            'regla', case when r.origen = 'LITERAL' then 'NIF_DE_LA_LECTURA_GUARDADA'
                          else 'CIF_DEL_PROVEEDOR_DECISION_PIO' end,
            'nif_leido', f.datos_extraidos #>> '{{proveedor,nif,valor}}',
            'prefijo_es_quitado', r.nif_medido is not null and r.nif_medido <> r.nif_esperado,
            'archivo_hash', r.archivo_hash);
        update public.facturas
           set proveedor_cif = r.nif_esperado,
               provenance = provenance || jsonb_build_object('proveedor_cif_origen', v_marca)
         where id = r.factura_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
        values (f.documento_id, r.factura_id, c_evento, 'MIGRACION', 'migracion_53',
            jsonb_build_object('proveedor_cif', f.proveedor_cif),
            jsonb_build_object('proveedor_cif', r.nif_esperado, 'origen', r.origen),
            v_marca || jsonb_build_object('aplicada_at', now()));
    end loop;
end
$cif53$;

commit;
"""

ROLLBACK_SQL = """\
-- Rollback de la migracion 53. Devuelve proveedor_cif de las facturas que completo la 53 al valor anterior (el que
-- guarda su fila de historial) y quita la clave proveedor_cif_origen de su procedencia, solo si siguen exactamente como
-- las dejo la 53; si alguna ha cambiado despues, falla cerrado y no cambia nada (decide Pio). El historial es
-- append-only: quedan los eventos de la 53 y se anade el de su retirada. Sin la 53 aplicada (o ya retirada), no hace
-- nada.
begin;

do $rollback_53$
declare
    c_evento constant text := 'PROVEEDOR_CIF_MIGRACION_53';
    c_retirada constant text := 'PROVEEDOR_CIF_MIGRACION_53_RETIRADA';
    r record;
    v_n integer;
begin
    create temporary table cf_53_retirar on commit drop as
    select h.factura_id, h.documento_id, h.estado_anterior->>'proveedor_cif' as cif_anterior,
           h.estado_nuevo->>'proveedor_cif' as cif_nuevo
      from public.historial_facturas h
     where h.evento = c_evento
       and not exists (select 1 from public.historial_facturas h2
                        where h2.factura_id = h.factura_id and h2.evento = c_retirada and h2.id > h.id);
    select count(*) into v_n from cf_53_retirar;
    if v_n = 0 then
        raise notice 'ROLLBACK_53: migracion 53 no aplicada o ya retirada, sin cambios';
        return;
    end if;

    for r in select * from cf_53_retirar loop
        if not exists (select 1 from public.facturas f
                        where f.id = r.factura_id and f.proveedor_cif = r.cif_nuevo
                          and f.provenance #>> '{proveedor_cif_origen,migracion}' = '53') then
            raise exception 'ROLLBACK_53: la factura % ha cambiado despues de la 53', r.factura_id;
        end if;
    end loop;

    for r in select * from cf_53_retirar loop
        update public.facturas
           set proveedor_cif = r.cif_anterior,
               provenance = provenance - 'proveedor_cif_origen'
         where id = r.factura_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (r.documento_id, r.factura_id, c_retirada, 'MIGRACION', 'rollback_53',
            jsonb_build_object('proveedor_cif', r.cif_anterior), jsonb_build_object('migracion', 53));
    end loop;
end
$rollback_53$;

commit;
"""


def _valor(x: str | None) -> str:
    return "null" if x is None else f"'{x}'"


def generar(lista: list[dict]) -> str:
    d53 = _cargar_despliegue()
    n = len(lista)
    filas = ",\n".join(
        f"        ('{x['factura_id']}', '{x['documento_id']}', '{x['numero']}', {x['total']},\n"
        f"         '{x['archivo_hash']}', '{x['nif_esperado']}', '{x['origen']}', {_valor(x['nif_medido'])})"
        for x in lista) + ";\n\n"
    cabecera = CABECERA.format(n=n, literal=sum(x["origen"] == "LITERAL" for x in lista),
                               derivado=sum(x["origen"] == "DERIVADO" for x in lista))
    cuerpo = CUERPO.format(n=n, valido=d53.cif_valido_sql("v_nif"),
                           valido_sin_es=d53.cif_valido_sql("substr(v_nif, 3)"))
    return cabecera + filas + cuerpo


def main(csv_ruta: Path) -> None:
    lista = leer_medicion(csv_ruta)
    LISTA.write_text(json.dumps({"medicion": "evidencias_53\\medicion_53.csv",
                                 "sha256_medicion": hashlib.sha256(csv_ruta.read_bytes()).hexdigest(),
                                 "decision": "PIO_2026-12-17", "facturas": lista},
                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    SQL.parent.mkdir(parents=True, exist_ok=True)
    SQL.write_bytes(generar(lista).encode("utf-8"))
    ROLLBACK.write_bytes(ROLLBACK_SQL.encode("utf-8"))
    print(json.dumps({"facturas": len(lista),
                      "literal": sum(x["origen"] == "LITERAL" for x in lista),
                      "derivado": sum(x["origen"] == "DERIVADO" for x in lista),
                      "prefijo_es": sum(1 for x in lista if x["nif_medido"] and x["nif_medido"] != x["nif_esperado"]),
                      "sha256_lf_migracion": hashlib.sha256(SQL.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
