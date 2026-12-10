-- Migracion 47 (decision de Pio del 2026-12-09, propuesta (a) de PROPUESTAS_CASHFLOW_0912): solo datos, en una
-- transaccion. SIN DESPLEGAR: preflight, despliegue antes de las 20:00 y solo con la confirmacion de Pio.
--
-- PARTE 1 - R14 para los 8 vencimientos sin importe. Las 8 facturas (7 de Alliance y 5460017198 de Cofares) se
-- persistieron en septiembre, antes de R14 (2026-11-29), con un solo vencimiento: fecha correcta e importe nulo. Hoy
-- los lectores vigentes (alliance-local 1.3.5 y cofares-local 2.2.1) leen del MISMO PDF (mismo sha256) importe =
-- total con la regla R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO (medida READ_ONLY del 2026-12-09, r14_ocho_0912.json, y
-- del 2026-12-10, evidencias_47). R12 (cf_enriquecer_factura, 20) no sirve: rechaza las facturas CONCILIADA y las 8
-- lo estan. Por cada una se pone importe = importe_total de la factura y, en la procedencia del vencimiento, el
-- importe derivado por R14 (DERIVADO:R14 en el contrato) con el sha, el lector que lo deriva hoy y la decision, y
-- origen_importe = DERIVADO:R14 (como lo anade la persistencia desde la 42); nada mas del vencimiento ni de la
-- factura cambia. Queda una fila de historial por factura con el estado anterior.
--
-- PARTE 2 - 5460017198 (Cofares, rectificativa de condiciones comerciales de 177,74) como FACTURA en la columna
-- tipo_documento (hoy OTRO), como las otras 6 rectificativas de Cofares de PIO (regla D1 de Pio: total positivo =
-- FACTURA). datos_extraidos NO se toca (conserva el literal del lector); una fila de historial con el estado anterior.
--
-- Falla cerrada: si cualquiera de las 8 no esta exactamente como se midio (numero, farmacia, total, sha del documento,
-- un unico vencimiento con ese id, esa fecha, importe nulo y sin importe en la procedencia; 5460017198 en OTRO), no
-- escribe nada. Sin ninguna de las 8 (bases de prueba) no hace nada; con solo algunas, falla. Idempotente: si ya se
-- aplico (eventos en historial), no hace nada. No toca conciliaciones, albaranes, documentos ni configuracion.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_reclamar_factura_conciliacion_apartando(text,integer,uuid[])') is null then
        raise exception 'MIGRACION_46_AUSENTE';
    end if;
    if to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is null then
        raise exception 'MIGRACION_42_AUSENTE';
    end if;
end
$requisitos$;

do $r14$
declare
    c_evento constant text := 'VENCIMIENTO_R14_MIGRACION_47';
    c_evento_tipo constant text := 'TIPO_DOCUMENTO_MIGRACION_47';
    c_regla constant text := 'R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO';
    c_cofares constant uuid := '0a9808ec-5c6a-4bde-bb0c-4513ca0961c9';
    r record;
    f public.facturas%rowtype;
    v public.facturas_vencimientos%rowtype;
    v_hash text;
    v_n integer;
    v_presentes integer;
    v_aplicadas integer;
    v_importe jsonb;
    v_prov jsonb;
begin
    create temporary table cf_47_objetivo (
        factura_id uuid primary key, vencimiento_id uuid not null, numero text not null, total numeric not null,
        archivo_hash text not null, fecha date not null, literal text not null, adaptador text not null,
        version_adaptador text not null
    ) on commit drop;
    insert into cf_47_objetivo values
        ('9a1bf74a-0d85-4017-9e33-a8f5e0a9e36e', '1b343cb7-1059-47d6-928b-ca611dd26de2', '08007969', 12807.17,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', '2026-09-06', '06-09-2026',
         'alliance-local', '1.3.5'),
        ('a4224974-942e-4024-8f87-512cd5cb5e8e', '50613765-c3b7-477e-8a42-563cf8b84626', '08007970', 2356.64,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', '2026-08-31', '31-08-2026',
         'alliance-local', '1.3.5'),
        ('7e558ccc-74ec-4764-8830-15b0de4a8d8f', '467efed4-2457-4cc3-aa34-0b554e7b2b12', '08007972', 464.76,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', '2026-11-30', '30-11-2026',
         'alliance-local', '1.3.5'),
        ('2a1a378e-d277-45d6-a910-d4860f4151d8', '6637c207-bab6-4e89-877f-c8ce628ebaa0', '08007973', 22.49,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', '2026-10-06', '06-10-2026',
         'alliance-local', '1.3.5'),
        ('a2743eb5-dbf2-4593-adca-1e60e8301006', '7a63f1b0-e1ae-4cad-8b5a-fc622f0fc418', '08009277', 10111.55,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', '2026-10-06', '06-10-2026',
         'alliance-local', '1.3.5'),
        ('999c1a8b-ca3a-4bf9-9f07-f03737e36bd6', '1430353b-5eb0-4d11-93e2-3f76df3ba9a5', '08009278', 3824.59,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', '2026-09-30', '30-09-2026',
         'alliance-local', '1.3.5'),
        ('6df7fc06-fdf0-43ec-95e5-5e1e26e3139e', 'b36e69ca-8a4b-466d-b617-6c855708b262', '08009279', 141.01,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', '2026-11-06', '06-11-2026',
         'alliance-local', '1.3.5'),
        ('0a9808ec-5c6a-4bde-bb0c-4513ca0961c9', 'adf24842-3c1a-4876-bb9a-7e5b2fb19edb', '5460017198', 177.74,
         'c720e95ced67b726facf4ad54a07b5a90707bc08c227445b90bacea502e4a422', '2026-08-30', '30.08.2026',
         'cofares-local', '2.2.1');

    select count(*) into v_presentes from public.facturas x join cf_47_objetivo o on o.factura_id = x.id;
    if v_presentes = 0 then
        -- Como la 45 y la 46: sin las facturas (bases de prueba) no hay nada que completar. En produccion, el
        -- preflight de desplegar_47.py exige las 8 y la postcondicion, que queden completadas.
        raise notice 'MIGRACION_47: ninguna de las 8 facturas existe, sin cambios';
        return;
    end if;
    select count(distinct h.factura_id) into v_aplicadas from public.historial_facturas h
      join cf_47_objetivo o on o.factura_id = h.factura_id where h.evento = c_evento;
    if v_aplicadas = 8 then
        raise notice 'MIGRACION_47: ya aplicada, sin cambios';
        return;
    end if;
    if v_aplicadas > 0 then
        raise exception 'MIGRACION_47: aplicada solo en parte (% de 8)', v_aplicadas;
    end if;
    if v_presentes <> 8 then
        raise exception 'MIGRACION_47: faltan facturas (% de 8)', v_presentes;
    end if;

    -- Primero, todas las comprobaciones; despues, las escrituras.
    for r in select * from cf_47_objetivo order by numero loop
        select * into f from public.facturas where id = r.factura_id for update;
        if f.numero_factura <> r.numero or f.farmacia <> 'PIO' or f.importe_total <> r.total then
            raise exception 'MIGRACION_47: identidad distinta de la esperada en %', r.numero;
        end if;
        select d.archivo_hash into v_hash from public.documentos_facturas d where d.id = f.documento_id;
        if v_hash is distinct from r.archivo_hash then
            raise exception 'MIGRACION_47: SHA_NO_COINCIDE en %', r.numero;
        end if;
        select count(*) into v_n from public.facturas_vencimientos x where x.factura_id = r.factura_id;
        select * into v from public.facturas_vencimientos x where x.id = r.vencimiento_id for update;
        if v_n <> 1 or v.id is null or v.factura_id <> r.factura_id or v.fecha_vencimiento is distinct from r.fecha
           or v.literal is distinct from r.literal or v.importe is not null
           or coalesce(v.provenance->'importe', 'null'::jsonb) <> 'null'::jsonb or v.provenance ? 'origen_importe' then
            raise exception 'MIGRACION_47: vencimiento distinto del medido en %', r.numero;
        end if;
        if r.factura_id = c_cofares and f.tipo_documento <> 'OTRO' then
            raise exception 'MIGRACION_47: tipo_documento distinto del medido en %', r.numero;
        end if;
    end loop;

    for r in select * from cf_47_objetivo order by numero loop
        select * into f from public.facturas where id = r.factura_id;
        v_prov := jsonb_build_object('migracion', 47, 'decision', 'PIO_2026-12-09_PROPUESTA_A',
                                     'adaptador', r.adaptador, 'version_adaptador', r.version_adaptador,
                                     'archivo_hash', r.archivo_hash, 'aplicada_at', now());
        v_importe := jsonb_build_object(
            'valor', trim_scale(f.importe_total)::text,
            'literal', null,
            'evidencia', jsonb_build_array(jsonb_build_object(
                'pagina', null, 'segmento_id', null, 'literal', null,
                'ubicacion', jsonb_build_object(
                    'regla', c_regla, 'derivado_de', 'totales.total', 'tabla', 'economico',
                    'columna', 'importe_total', 'sha_documento', r.archivo_hash, 'adaptador', r.adaptador,
                    'version_adaptador', r.version_adaptador, 'tipo_evidencia', 'DERIVADO',
                    'origen_autoridad', 'MIGRACION_47_DECISION_PIO'))),
            'migracion_47', v_prov);
        -- origen_importe como lo anade la persistencia desde la 42 (cf_origen_importe_vencimiento): DERIVADO:R14.
        update public.facturas_vencimientos
           set importe = f.importe_total,
               provenance = jsonb_set(provenance, '{importe}', v_importe, true)
                   || jsonb_build_object('origen_importe', public.cf_origen_importe_vencimiento(
                          jsonb_set(provenance, '{importe}', v_importe, true)))
         where id = r.vencimiento_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
        values (f.documento_id, r.factura_id, c_evento, 'MIGRACION', 'migracion_47',
            jsonb_build_object('vencimiento_id', r.vencimiento_id, 'importe', null, 'provenance_importe', null),
            jsonb_build_object('vencimiento_id', r.vencimiento_id, 'importe', f.importe_total, 'regla', c_regla),
            v_prov);
    end loop;

    select * into f from public.facturas where id = c_cofares;
    update public.facturas set tipo_documento = 'FACTURA', updated_at = now() where id = c_cofares;
    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
    values (f.documento_id, c_cofares, c_evento_tipo, 'MIGRACION', 'migracion_47',
        jsonb_build_object('tipo_documento', 'OTRO'), jsonb_build_object('tipo_documento', 'FACTURA'),
        jsonb_build_object('migracion', 47, 'decision', 'PIO_2026-12-09_PROPUESTA_A', 'regla', 'D1'));
end
$r14$;

commit;
