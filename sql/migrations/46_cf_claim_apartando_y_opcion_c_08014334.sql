-- Migracion 46 (orden de Pio del 2026-12-07; UNA SOLA VENTANA): dos partes en una transaccion.
-- SIN DESPLEGAR: preflight, despliegue antes de las 20:00 y solo con la confirmacion de Pio.
--
-- PARTE 1 - pieza en sombra de Cofares: claim AUTOMATICO de conciliacion que salta las facturas que la noche ya ha
-- apartado ESA MISMA NOCHE (lista explicita de ids, como mucho 20). Por que: el claim de la 18 entrega siempre la
-- n.o 1 del orden oficial (R5, sin preseleccion); si la n.o 1 no es de un proveedor que la noche concilia, la noche
-- la aparta y hoy tiene que terminar la conciliacion (NO_ALLIANCE), tambien para las que vienen detras.
-- Que NO cambia: selector, orden, lock y expiracion son los de la 18 (copiados literales) y, entre las no apartadas,
-- la elegida sigue siendo la n.o 1 del orden oficial; cf_reclamar_factura_conciliacion, la manual one-shot y
-- cf_persistir_conciliacion no se tocan; EXECUTE con los mismos beneficiarios que las claims de la 18 (el grant
-- nombra el rol del sistema: AUTORIZACION EXPRESA DE PIO del 2026-12-07, solo en este fichero). Nadie la llama hasta
-- que la noche encienda APARTAR_EN_CONCILIACION (en sombra, False).
--
-- PARTE 2 - opcion C de 08014334 (decision de Pio del 2026-12-07; precedente: opcion C aprobada el 2026-11-25 para
-- 08006123 y 08005254). La factura se persistio el 03/12 con alliance-local 1.3.4: 1 albaran (08D94554, 657,44) y
-- sin sus dos filas DIRECTO de ABONOS. La 1.3.5 (decision de Pio del 2026-12-04) las lee como abonos sin albaran.
-- Se completa la factura con lo que la 1.3.5 lee del MISMO PDF (sha b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce), sin
-- borrar nada:
--   - 2 filas en facturas_movimientos, literales de la 1.3.5 (DIRECTO, ABONO, -67,51 y -38,67; categoria OTRO, el
--     mismo mapeo que cf_persistir_documento_multifactura para ABONO_COMERCIAL), con la procedencia completa;
--   - datos_extraidos: naturaleza_principal MERCANCIA -> MIXTA y movimientos_comerciales [] -> los dos (la
--     conciliacion solo lee movimientos en MIXTA); el estado anterior queda en historial_facturas, y el trigger
--     facturas_materializar_referencia de la 28 copia en el resultado_json de su ejecucion la factura tal como
--     estaba (lectura 1.3.4, formato 27), asi que el historico de la ejecucion no cambia de contenido;
--   - las incidencias no se tocan (las dos son AVISO no bloqueante).
-- Resultado esperado de la conciliacion: 657,44 - 106,18 = 551,26 frente a 551,27, diferencia 0,01 (tolerancia 0,05).
-- No hace falta pedir reintento: la noche la simula y no la reclama (0 intentos, sin backoff). Si al desplegar tiene
-- intentos, backoff, claim o no esta PENDIENTE_CONCILIAR, la migracion falla cerrada y no escribe nada.
-- Idempotente: si ya se aplico (evento en historial), no hace nada.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_paginas_no_factura(jsonb,integer)') is null then
        raise exception 'MIGRACION_45_AUSENTE';
    end if;
    if to_regprocedure('public.cf_reclamar_factura_conciliacion_nucleo(text,integer,text)') is null then
        raise exception 'MIGRACION_18_AUSENTE';
    end if;
end
$requisitos$;

-- ===================================================================================================== PARTE 1
create or replace function public.cf_reclamar_factura_conciliacion_apartando(
    p_worker_id text,
    p_bloqueo_segundos integer,
    p_apartadas uuid[]
)
returns setof public.facturas
language plpgsql
security definer
set search_path = public
as $$
declare
    v_id uuid;
    v_documento uuid;
    v_apartadas uuid[] := coalesce(p_apartadas, '{}'::uuid[]);
begin
    if p_worker_id is null or btrim(p_worker_id) = '' then
        raise exception 'worker_id obligatorio';
    end if;
    if cardinality(v_apartadas) > 20 then
        raise exception 'DEMASIADAS_APARTADAS';
    end if;
    if array_position(v_apartadas, null) is not null then
        raise exception 'APARTADA_NULA';
    end if;

    select f.id
      into v_id
      from public.facturas f
      cross join public.cf_configuracion c
      cross join lateral public.cf_evaluar_elegibilidad_conciliacion(f.id) e
     where c.id = true
       and f.farmacia = any(c.farmacias_habilitadas)
       and (c.conciliacion_automatica or f.conciliacion_reintento_solicitado_at is not null)
       and f.estado_conciliacion_cf = 'PENDIENTE_CONCILIAR'
       and e.estado = 'APTA'
       and coalesce(f.conciliacion_proximo_at, '-infinity'::timestamptz) <= now()
       and coalesce(f.conciliacion_bloqueado_hasta, '-infinity'::timestamptz) <= now()
       and not (f.id = any(v_apartadas))
     order by
       (f.conciliacion_reintento_solicitado_at is not null) desc,
       f.fecha_factura nulls last,
       f.id
     for update of f skip locked
     limit 1;

    if v_id is null then
        return;
    end if;

    return query
    update public.facturas
       set conciliacion_bloqueado_por = p_worker_id,
           conciliacion_bloqueado_hasta = now() + make_interval(secs => greatest(p_bloqueo_segundos, 1)),
           updated_at = now()
     where id = v_id
     returning *;

    select documento_id into v_documento from public.facturas where id = v_id;
    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
    values (
        v_documento, v_id, 'CONCILIACION_CLAIM', 'RPC', p_worker_id,
        jsonb_build_object('conciliacion_bloqueado_por', p_worker_id),
        jsonb_build_object('modo_ejecucion', 'AUTOMATICO', 'apartadas', to_jsonb(v_apartadas))
    );
end;
$$;

revoke all on function public.cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[])
    from public, anon, authenticated;
grant execute on function public.cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[])
    to service_role;

comment on function public.cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[]) is
    'Migracion 46: claim AUTOMATICO que salta las facturas que la noche ya aparto esa noche (como mucho 20). '
    'Entre las demas, la n.o 1 del orden oficial de la 18.';

-- ===================================================================================================== PARTE 2
do $opcion_c$
declare
    c_factura constant uuid := 'bae5edd5-d427-4431-afa0-85666297ff9a';
    c_sha constant text := 'b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce';
    c_evento constant text := 'FACTURA_COMPLETADA_OPCION_C';
    v_movs constant jsonb := $movs$[{"base":{"evidencia":[{"literal":"60,60-","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[487.552,192.348,511.514,197.829],"bbox_fila":[27.109,192.348,566.894,197.829],"columna":"base","contexto":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","fila_literal":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","literal":"60,60-","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"PRIMER_IMPORTE_TRAS_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"60,60-","valor":"-60.6"},"descripcion_literal":{"evidencia":[{"literal":"DIRECTO","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[346.567,192.654,375.492,196.906],"bbox_fila":[27.109,192.348,566.894,197.829],"columna":"tipo_pedido","contexto":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","fila_literal":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","literal":"DIRECTO","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"LITERAL_ENTRE_FECHA_E_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"DIRECTO","valor":"DIRECTO"},"importe":{"evidencia":[{"literal":"67,51-","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[542.932,192.348,566.894,197.829],"bbox_fila":[27.109,192.348,566.894,197.829],"columna":"total","contexto":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","fila_literal":"23-11-2026 COSTO LABORAT. 08D94554 520,95 657,44 30-11-2026 DIRECTO 08E12691 60,60- 67,51-","literal":"67,51-","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"SEGUNDO_IMPORTE_TRAS_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"67,51-","valor":"-67.51"},"iva":null,"orden":1,"recargo_equivalencia":null,"sentido":"ABONO","tipo":"ABONO_COMERCIAL"},{"base":{"evidencia":[{"literal":"34,71-","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[487.275,204.148,511.514,209.629],"bbox_fila":[299.834,204.148,566.894,209.629],"columna":"base","contexto":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","fila_literal":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","literal":"34,71-","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"PRIMER_IMPORTE_TRAS_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"34,71-","valor":"-34.71"},"descripcion_literal":{"evidencia":[{"literal":"DIRECTO","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[346.567,204.454,375.492,208.706],"bbox_fila":[299.834,204.148,566.894,209.629],"columna":"tipo_pedido","contexto":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","fila_literal":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","literal":"DIRECTO","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"LITERAL_ENTRE_FECHA_E_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"DIRECTO","valor":"DIRECTO"},"importe":{"evidencia":[{"literal":"38,67-","pagina":9,"segmento_id":null,"ubicacion":{"adaptador":"alliance-local","bbox":[542.655,204.148,566.894,209.629],"bbox_fila":[299.834,204.148,566.894,209.629],"columna":"total","contexto":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","fila_literal":"30-11-2026 DIRECTO 08E12692 34,71- 38,67-","literal":"38,67-","origen_autoridad":"LITERAL_LOCAL_DETERMINISTA","pagina":9,"regla":"SEGUNDO_IMPORTE_TRAS_IDENTIDAD","sha_documento":"b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce","tabla":"candidatos_fila","tipo_evidencia":"LITERAL_LOCAL","version_adaptador":"1.3.5"}}],"literal":"38,67-","valor":"-38.67"},"iva":null,"orden":2,"recargo_equivalencia":null,"sentido":"ABONO","tipo":"ABONO_COMERCIAL"}]$movs$::jsonb;
    f public.facturas%rowtype;
    v_hash text;
    v_item jsonb;
    v_orden integer := 0;
    v_prov jsonb;
begin
    select * into f from public.facturas where id = c_factura for update;
    if f.id is null then
        -- Como c3522aac en la 45: sin la factura (bases de prueba) no hay nada que completar. En produccion, el
        -- preflight de desplegar_46.py exige que exista y la postcondicion, que quede completada.
        raise notice 'OPCION_C_08014334: factura no encontrada, sin cambios';
        return;
    end if;
    if exists (select 1 from public.historial_facturas h where h.factura_id = c_factura and h.evento = c_evento) then
        raise notice 'OPCION_C_08014334: ya aplicada, sin cambios';
        return;
    end if;
    if f.numero_factura <> '08014334' or f.farmacia <> 'PIO' or f.proveedor_cif <> 'A50004324'
       or f.importe_total <> 551.27 or f.fecha_factura <> date '2026-11-30' then
        raise exception 'OPCION_C_08014334: identidad distinta de la esperada';
    end if;
    if f.estado_conciliacion_cf <> 'PENDIENTE_CONCILIAR' or f.conciliacion_intentos_fallo <> 0
       or f.conciliacion_proximo_at is not null or f.conciliacion_bloqueado_por is not null
       or f.conciliacion_reintento_solicitado_at is not null then
        raise exception 'OPCION_C_08014334: estado de conciliacion distinto del medido el 2026-12-07';
    end if;
    if coalesce(f.datos_extraidos->>'naturaleza_principal', '') <> 'MERCANCIA'
       or coalesce(jsonb_array_length(f.datos_extraidos->'movimientos_comerciales'), 0) <> 0 then
        raise exception 'OPCION_C_08014334: datos_extraidos distintos de los persistidos con la 1.3.4';
    end if;
    if exists (select 1 from public.facturas_movimientos m where m.factura_id = c_factura) then
        raise exception 'OPCION_C_08014334: la factura ya tiene movimientos';
    end if;
    if (select count(*) from public.facturas_albaranes_extraidos a where a.factura_id = c_factura) <> 1
       or not exists (select 1 from public.facturas_albaranes_extraidos a
                       where a.factura_id = c_factura and a.numero_albaran = '08D94554'
                         and a.importe_total = 657.44 and a.tipo_movimiento = 'CARGO') then
        raise exception 'OPCION_C_08014334: albaranes distintos de los persistidos con la 1.3.4';
    end if;
    select d.archivo_hash into v_hash from public.documentos_facturas d where d.id = f.documento_id;
    if v_hash is distinct from c_sha then
        raise exception 'OPCION_C_08014334: SHA_NO_COINCIDE';
    end if;

    v_prov := jsonb_build_object('migracion', 46, 'decision', 'PIO_2026-12-07_OPCION_C',
                                 'adaptador', 'alliance-local', 'version_adaptador', '1.3.5',
                                 'archivo_hash', c_sha, 'aplicada_at', now());
    for v_item in select value from jsonb_array_elements(v_movs) loop
        v_orden := v_orden + 1;
        insert into public.facturas_movimientos
            (factura_id, normalizacion_ejecucion_id, orden, categoria,
             descripcion_literal, sentido, base, iva, recargo_equivalencia, importe, provenance)
        values (c_factura, null, v_orden,
            case v_item->>'tipo'
                when 'SERVICIO' then 'SERVICIO'
                when 'DESCUENTO' then 'DESCUENTO'
                when 'DEVOLUCION_MERCANCIA' then 'DEVOLUCION'
                when 'CONDICION_COMERCIAL' then 'CONDICION_COMERCIAL'
                else 'OTRO' end,
            v_item #>> '{descripcion_literal,valor}', v_item->>'sentido',
            nullif(v_item #>> '{base,valor}', '')::numeric,
            nullif(v_item #>> '{iva,valor}', '')::numeric,
            nullif(v_item #>> '{recargo_equivalencia,valor}', '')::numeric,
            nullif(v_item #>> '{importe,valor}', '')::numeric,
            v_item || jsonb_build_object('opcion_c', v_prov));
    end loop;

    update public.facturas
       set datos_extraidos = jsonb_set(jsonb_set(datos_extraidos, '{naturaleza_principal}', '"MIXTA"'),
                                       '{movimientos_comerciales}', v_movs),
           updated_at = now()
     where id = c_factura;

    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
    values (f.documento_id, c_factura, c_evento, 'MIGRACION', 'migracion_46',
        jsonb_build_object('naturaleza_principal', 'MERCANCIA', 'movimientos_comerciales', '[]'::jsonb),
        jsonb_build_object('naturaleza_principal', 'MIXTA', 'movimientos_anadidos', 2, 'importe_movimientos', -106.18),
        v_prov);
end
$opcion_c$;

commit;
