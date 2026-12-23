-- Migracion 42 (FACTURAS-0, Paso 0b: contrato minimo y aviso de proveedor sin lector). DECISIONES DE PIO F0-3, F0-8,
-- F0-9 y F0-10 (2026-11-27) y orden del 2026-11-28. Diseno: pruebas/auditoria_facturas0/DISENO.md (3 y 4).
-- - cf_configuracion.contrato_minimo (APAGADO | SOMBRA | BLOQUEANTE, nace APAGADO) y
--   cf_configuracion.aviso_proveedor_sin_lector (nace false). El codigo los lee con una sesion de solo lectura; sin la 42,
--   APAGADO y sin aviso.
-- - cf_persistir_normalizacion_nucleo (9 parametros, el de la 28) con cuatro cambios marcados "42:":
--   proveedor_cif con el CIF del emisor normalizado; FACTURA_DUPLICADO -> FACTURA en la columna tipo_documento (antes
--   'OTRO'; el JSON no cambia y el sentido del Cashflow sigue leyendose de datos_extraidos); origen_importe (LITERAL o
--   DERIVADO:R14) en facturas_vencimientos.provenance; con contrato_minimo = BLOQUEANTE, rechazo CUADRE_FISCAL_FALLIDO
--   de una factura con CUADRE_TOTAL o TRAMO_* en FALLO.
-- - F0-9: corrige la columna tipo_documento de las facturas ya persistidas ('OTRO' con FACTURA_DUPLICADO en el JSON ->
--   'FACTURA'), con una fila de historial por factura. Ningun otro dato cambia (updated_at por el trigger de la 08).
-- Firmas y privilegios de las RPC sin cambios; ninguna tabla nueva; no nombra el rol del sistema. Idempotente.
-- Requiere la 41.
begin;

do $$
begin
    if not exists (select 1 from information_schema.columns where table_schema = 'public'
                   and table_name = 'guardias_semana' and column_name = 'estado') then
        raise exception 'MIGRACION_41_AUSENTE';
    end if;
    if to_regprocedure('public.cf_persistir_normalizacion_nucleo(uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb)') is null then
        raise exception 'MIGRACION_28_AUSENTE';
    end if;
end;
$$;

-- 1. Marcas (nacen apagadas).
alter table public.cf_configuracion add column if not exists contrato_minimo text not null default 'APAGADO';
do $$
begin
    if not exists (select 1 from pg_constraint where conname = 'cf_configuracion_contrato_minimo') then
        alter table public.cf_configuracion add constraint cf_configuracion_contrato_minimo
            check (contrato_minimo in ('APAGADO', 'SOMBRA', 'BLOQUEANTE'));
    end if;
end;
$$;
alter table public.cf_configuracion add column if not exists aviso_proveedor_sin_lector boolean not null default false;
comment on column public.cf_configuracion.contrato_minimo is
    'Migracion 42 (FACTURAS-0): contrato minimo antes de persistir. APAGADO: no se evalua; SOMBRA: se evalua y se '
    'registra en el informe de la noche sin bloquear; BLOQUEANTE: un fallo lleva el documento a REVISION y la RPC '
    'rechaza CUADRE_FISCAL_FALLIDO. Cambia solo por decision de Pio.';
comment on column public.cf_configuracion.aviso_proveedor_sin_lector is
    'Migracion 42 (FACTURAS-0): con true, cada documento no soportado de la noche lleva una entrada PROVEEDOR_SIN_LECTOR '
    'en para_revisar (CIF del emisor y motivo). Solo informa. Cambia solo por decision de Pio.';

-- 2. Origen del importe de un vencimiento (lo mismo que src/facturas/certificacion/contrato.py:origen_importe).
create or replace function public.cf_origen_importe_vencimiento(p_vencimiento jsonb)
returns text
language sql
immutable
security definer
set search_path = public
as $$
    with evidencias as (
        select e, o from jsonb_array_elements(case when jsonb_typeof(p_vencimiento #> '{importe,evidencia}') = 'array'
                                                   then p_vencimiento #> '{importe,evidencia}' else '[]'::jsonb end)
                         with ordinality t(e, o)
         where nullif(e #>> '{ubicacion,regla}', '') is not null)
    select case
        when p_vencimiento #>> '{importe,valor}' is null then null
        when exists (select 1 from evidencias where e #>> '{ubicacion,regla}' = 'R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO')
            then 'DERIVADO:R14'
        else coalesce((select 'DERIVADO:' || (e #>> '{ubicacion,regla}') from evidencias order by o limit 1), 'LITERAL')
    end;
$$;

-- 3. Nucleo de normalizacion de la 28 con los cambios de la 42.
create or replace function public.cf_persistir_normalizacion_nucleo(
    p_documento_id uuid,
    p_worker_id text,
    p_disparador text,
    p_idempotency_key text,
    p_resultado_hash text,
    p_resultado jsonb,
    p_resultado_json_guardado jsonb,
    p_documento jsonb,
    p_facturas jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    v_documento public.documentos_facturas%rowtype;
    v_ejecucion_id uuid;
    v_intento integer;
    v_documento_normalizado jsonb := coalesce(p_documento, p_resultado->'resultado_json', p_resultado);
    v_facturas jsonb := coalesce(p_facturas, coalesce(v_documento_normalizado->'facturas', '[]'::jsonb));
    v_factura jsonb;
    v_factura_id uuid;
    v_item jsonb;
    v_estado_factura text;
    v_clave text := p_idempotency_key;
    -- 42: modo del contrato minimo (APAGADO, SOMBRA o BLOQUEANTE), leido una vez.
    v_contrato text;
begin
    if nullif(btrim(p_worker_id), '') is null
       or nullif(btrim(p_idempotency_key), '') is null then
        raise exception 'worker_id e idempotency_key obligatorios';
    end if;

    select * into v_documento
      from public.documentos_facturas
     where id = p_documento_id
     for update;

    if v_documento.id is null then
        raise exception 'documento no encontrado';
    end if;
    if not exists (
        select 1 from public.cf_configuracion c
        where c.id = true and v_documento.farmacia = any(c.farmacias_habilitadas)
    ) then
        raise exception 'farmacia fuera del despliegue habilitado';
    end if;
    select c.contrato_minimo into v_contrato from public.cf_configuracion c where c.id = true;

    -- 27: una ejecucion en ERROR sin resultado persistido no es una repeticion.
    v_ejecucion_id := public.cf_ejecucion_persistida(p_documento_id, p_idempotency_key);
    if v_ejecucion_id is not null then
        -- R1: el replay nunca deja claim, lock ni estado intermedio.
        perform public.cf_cerrar_replay_normalizacion(
            p_documento_id, p_worker_id, v_ejecucion_id, 'NORMALIZACION');
        return v_ejecucion_id;
    end if;
    if v_documento.bloqueado_por is distinct from p_worker_id then
        raise exception 'claim no pertenece al worker';
    end if;

    select coalesce(max(intento), 0) + 1 into v_intento
      from public.normalizacion_ejecuciones
     where documento_id = p_documento_id;
    -- 27: si la clave ya la ocupa un fallo, el intento nuevo lleva fila y clave propias.
    if exists (select 1 from public.normalizacion_ejecuciones
                where documento_id = p_documento_id and idempotency_key = p_idempotency_key) then
        v_clave := p_idempotency_key || ':intento:' || v_intento;
    end if;

    insert into public.normalizacion_ejecuciones (
        documento_id, idempotency_key, intento, disparador, estado,
        normalizador_version, resultado_hash, uso_ocr, uso_luna,
        luna_modelo, luna_campos, tokens_entrada, tokens_salida,
        tokens_total, coste_luna, pasos, resultado_json, worker_id,
        iniciado_at, finalizado_at
    ) values (
        p_documento_id, v_clave, v_intento, p_disparador,
        case when jsonb_array_length(v_facturas) > 0
             then 'COMPLETADA' else 'INCOMPLETA' end,
        v_documento_normalizado #>> '{metadata_tecnica,version_normalizador}',
        p_resultado_hash, coalesce((p_resultado->>'uso_ocr')::boolean, false),
        coalesce((p_resultado->>'uso_luna')::boolean, false),
        p_resultado->>'luna_modelo',
        coalesce(array(select jsonb_array_elements_text(coalesce(p_resultado->'luna_campos', '[]'::jsonb))), '{}'::text[]),
        nullif(p_resultado->>'tokens_entrada', '')::integer,
        nullif(p_resultado->>'tokens_salida', '')::integer,
        nullif(p_resultado->>'tokens_total', '')::integer,
        nullif(p_resultado->>'coste_luna', '')::numeric,
        coalesce(p_resultado->'pasos', '[]'::jsonb),
        coalesce(p_resultado_json_guardado, v_documento_normalizado), p_worker_id, now(), now()
    ) returning id into v_ejecucion_id;

    for v_factura in
        select value from jsonb_array_elements(v_facturas)
    loop
        if nullif(v_factura->>'factura_id', '') is null then
            raise exception 'factura_id estable obligatorio en DocumentoNormalizado';
        end if;
        -- 42 (F0-3, DISENO de FACTURAS-0 3.4): con el contrato BLOQUEANTE la BD no persiste una factura con
        -- CUADRE_TOTAL o TRAMO_* en FALLO. Con APAGADO o SOMBRA, como la 28.
        if v_contrato = 'BLOQUEANTE' then
            if exists (select 1 from jsonb_array_elements(case when jsonb_typeof(v_factura->'validaciones') = 'array'
                                                               then v_factura->'validaciones' else '[]'::jsonb end) c
                        where c->>'resultado' = 'FALLO'
                          and (c->>'codigo' = 'CUADRE_TOTAL' or c->>'codigo' like 'TRAMO\_%')) then
                raise exception 'CUADRE_FISCAL_FALLIDO:%', v_factura->>'factura_id';
            end if;
        end if;
        v_estado_factura := case
            when v_factura->>'estado_validacion' in ('VALIDADA', 'VALIDADA_CON_INCIDENCIAS')
            then 'NORMALIZADA' else 'REQUIERE_REVISION' end;

        insert into public.facturas (
            documento_id, proyeccion_clave, farmacia, pagina_inicio, pagina_fin,
            tipo_documento, categoria, requiere_conciliacion_albaranes,
            proveedor_literal, proveedor_cif, numero_factura, fecha_factura, moneda,
            base_imponible_total, iva_total, recargo_equivalencia_total,
            importe_total, requiere_revision, estado_normalizacion,
            estado_revision, normalizacion_ejecucion_id, provenance,
            datos_extraidos, updated_at, fecha_actualizacion
        ) values (
            p_documento_id, v_factura->>'factura_id', v_documento.farmacia,
            nullif(v_factura->>'pagina_inicio', '')::integer,
            nullif(v_factura->>'pagina_fin', '')::integer,
            case
                -- 42 (F0-3, F0-9): FACTURA_DUPLICADO es una FACTURA en la columna (el JSON no cambia).
                when v_factura #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO' then 'FACTURA'
                when v_factura #>> '{tipo_documento,valor}' in
                    ('FACTURA', 'ABONO', 'FACTURA_RECTIFICATIVA', 'OTRO')
                then v_factura #>> '{tipo_documento,valor}'
                when v_factura #>> '{tipo_documento,valor}' is null then 'FACTURA'
                else 'OTRO'
            end,
            case v_factura->>'naturaleza_principal'
                when 'MERCANCIA' then 'MERCANCIA'
                when 'SERVICIOS' then 'CUOTA_SERVICIO'
                else 'OTRO' end,
            coalesce((v_factura->>'requiere_conciliacion_albaranes')::boolean, false),
            v_factura #>> '{proveedor,nombre,valor}',
            -- 42 (F0-3): CIF del emisor en su columna, normalizado.
            nullif(regexp_replace(upper(coalesce(v_factura #>> '{proveedor,nif,valor}', '')), '[^A-Z0-9]', '', 'g'), ''),
            v_factura #>> '{numero_factura,valor}',
            nullif(v_factura #>> '{fecha_factura,valor,iso}', '')::date,
            coalesce(v_factura #>> '{totales,moneda,valor}', 'EUR'),
            nullif(v_factura #>> '{totales,base_imponible,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,iva,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,recargo_equivalencia,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,total,valor}', '')::numeric,
            v_estado_factura = 'REQUIERE_REVISION', v_estado_factura,
            case when v_estado_factura = 'NORMALIZADA' then 'NO_REQUERIDA'
                 else 'PENDIENTE_REVISION_PIO' end,
            v_ejecucion_id,
            jsonb_build_object('fuente', 'DOCUMENTO_NORMALIZADO', 'ejecucion_id', v_ejecucion_id),
            v_factura, now(), now()
        ) on conflict (documento_id, proyeccion_clave) do update set
            pagina_inicio = excluded.pagina_inicio,
            pagina_fin = excluded.pagina_fin,
            tipo_documento = excluded.tipo_documento,
            categoria = excluded.categoria,
            requiere_conciliacion_albaranes = excluded.requiere_conciliacion_albaranes,
            proveedor_literal = excluded.proveedor_literal,
            proveedor_cif = excluded.proveedor_cif,
            numero_factura = excluded.numero_factura,
            fecha_factura = excluded.fecha_factura,
            moneda = excluded.moneda,
            base_imponible_total = excluded.base_imponible_total,
            iva_total = excluded.iva_total,
            recargo_equivalencia_total = excluded.recargo_equivalencia_total,
            importe_total = excluded.importe_total,
            requiere_revision = excluded.requiere_revision,
            estado_normalizacion = excluded.estado_normalizacion,
            estado_revision = excluded.estado_revision,
            normalizacion_ejecucion_id = excluded.normalizacion_ejecucion_id,
            provenance = excluded.provenance,
            datos_extraidos = excluded.datos_extraidos,
            updated_at = now(),
            fecha_actualizacion = now()
        returning id into v_factura_id;

        delete from public.facturas_vencimientos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'vencimientos', '[]'::jsonb)) loop
            insert into public.facturas_vencimientos
                (factura_id, fecha_vencimiento, importe, orden, literal, provenance)
            values (v_factura_id, nullif(v_item #>> '{fecha,valor,iso}', '')::date,
                nullif(v_item #>> '{importe,valor}', '')::numeric,
                (v_item->>'orden')::integer,
                coalesce(v_item #>> '{fecha,literal}', v_item #>> '{importe,literal}'),
                -- 42 (F0-3): origen del importe (LITERAL o DERIVADO:R14).
                v_item || jsonb_build_object('origen_importe', public.cf_origen_importe_vencimiento(v_item)));
        end loop;

        delete from public.facturas_impuestos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'impuestos', '[]'::jsonb)) loop
            insert into public.facturas_impuestos
                (factura_id, concepto, base_imponible, tipo_iva, cuota_iva,
                 tipo_recargo_equivalencia, cuota_recargo_equivalencia, total_tramo,
                 orden, literal, provenance)
            values (v_factura_id, v_item #>> '{descripcion_literal,valor}',
                nullif(v_item #>> '{base,valor}', '')::numeric,
                nullif(v_item #>> '{tipo_iva,valor}', '')::numeric,
                nullif(v_item #>> '{cuota_iva,valor}', '')::numeric,
                nullif(v_item #>> '{tipo_recargo_equivalencia,valor}', '')::numeric,
                nullif(v_item #>> '{cuota_recargo_equivalencia,valor}', '')::numeric,
                nullif(v_item #>> '{total_tramo,valor}', '')::numeric,
                (v_item->>'orden')::integer, v_item #>> '{descripcion_literal,literal}', v_item);
        end loop;

        delete from public.facturas_albaranes_extraidos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'albaranes', '[]'::jsonb)) loop
            insert into public.facturas_albaranes_extraidos
                (factura_id, numero_albaran, fecha_albaran, tipo_movimiento,
                 importe_base, importe_total, descripcion, orden, literal, provenance)
            values (v_factura_id, v_item #>> '{numero,valor}',
                nullif(v_item #>> '{fecha,valor,iso}', '')::date, v_item->>'sentido',
                nullif(v_item #>> '{importe_base,valor}', '')::numeric,
                nullif(v_item #>> '{importe_total,valor}', '')::numeric,
                v_item #>> '{tipo_pedido,valor}', (v_item->>'orden')::integer,
                v_item #>> '{numero,literal}', v_item);
        end loop;

        delete from public.facturas_movimientos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'movimientos_comerciales', '[]'::jsonb)) loop
            insert into public.facturas_movimientos
                (factura_id, normalizacion_ejecucion_id, orden, categoria,
                 descripcion_literal, sentido, base, iva, recargo_equivalencia,
                 importe, provenance)
            values (v_factura_id, v_ejecucion_id, (v_item->>'orden')::integer,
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
                nullif(v_item #>> '{importe,valor}', '')::numeric, v_item);
        end loop;

        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'incidencias', '[]'::jsonb)) loop
            insert into public.facturas_incidencias
                (factura_id, normalizacion_ejecucion_id, codigo, categoria,
                 severidad, bloqueante, mensaje_usuario, detalle_tecnico, provenance)
            values (v_factura_id, v_ejecucion_id, v_item->>'codigo', 'NORMALIZACION',
                case when v_item->>'severidad' = 'ERROR' then 'ERROR' else 'AVISO' end,
                coalesce((v_item->>'bloqueante')::boolean, false),
                coalesce(v_item->>'descripcion', v_item->>'codigo'), v_item, v_item);
        end loop;

        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (p_documento_id, v_factura_id, 'PROYECCION_NORMALIZACION_REEMPLAZADA',
            'RPC', p_worker_id,
            jsonb_build_object('estado_normalizacion', v_estado_factura),
            jsonb_build_object('ejecucion_id', v_ejecucion_id,
                               'proyeccion_clave', v_factura->>'factura_id'));
    end loop;

    for v_item in select value from jsonb_array_elements(coalesce(p_resultado->'incidencias_runtime', '[]'::jsonb)) loop
        insert into public.facturas_incidencias
            (documento_id, normalizacion_ejecucion_id, codigo, categoria,
             severidad, bloqueante, mensaje_usuario, detalle_tecnico, provenance)
        values (p_documento_id, v_ejecucion_id, v_item->>'codigo',
            coalesce(v_item->>'categoria', 'NORMALIZACION'),
            coalesce(v_item->>'severidad', 'AVISO'),
            coalesce((v_item->>'bloqueante')::boolean, false),
            v_item->>'mensaje_usuario', coalesce(v_item->'detalle_tecnico', '{}'::jsonb),
            jsonb_build_object('fuente', 'RUNTIME_LOCAL'));
    end loop;

    update public.documentos_facturas
       set estado_lectura = 'NORMALIZADA',
           numero_paginas = coalesce(nullif(v_documento_normalizado->>'numero_paginas', '')::integer, numero_paginas),
           cantidad_documentos_detectados = jsonb_array_length(v_facturas),
           tipo_contenido = case
               when jsonb_array_length(v_facturas) = 0
                   then 'DESCONOCIDO'
               when jsonb_array_length(v_facturas) = 1
                   then 'FACTURA_UNICA'
               else 'LOTE_FACTURAS'
           end,
           bloqueado_hasta = null, bloqueado_por = null,
           reprocesar_solicitado_at = null, ultimo_error_codigo = null,
           intentos_fallo_normalizacion = 0, ultima_clase_fallo = null,
           proximo_reintento_at = null,
           fecha_fin_lectura = now(), fecha_actualizacion = now()
     where id = p_documento_id;

    insert into public.historial_facturas
        (documento_id, evento, origen, actor, estado_nuevo, detalle)
    values (p_documento_id, 'DOCUMENTO_NORMALIZADO_PERSISTIDO', 'RPC', p_worker_id,
        jsonb_build_object('estado_lectura', 'NORMALIZADA'),
        jsonb_build_object('ejecucion_id', v_ejecucion_id, 'facturas',
            jsonb_array_length(v_facturas)));

    return v_ejecucion_id;
end;
$$;

-- 4. F0-9: la columna tipo_documento de las facturas ya persistidas, desde su datos_extraidos.
with corregidas as (
    update public.facturas f
       set tipo_documento = 'FACTURA'
     where f.tipo_documento = 'OTRO'
       and upper(btrim(f.datos_extraidos #>> '{tipo_documento,valor}')) = 'FACTURA_DUPLICADO'
    returning f.id, f.documento_id
)
insert into public.historial_facturas (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
select c.documento_id, c.id, 'TIPO_DOCUMENTO_CORREGIDO_42', 'MIGRACION', 'migracion_42',
       jsonb_build_object('tipo_documento', 'FACTURA'),
       jsonb_build_object('tipo_documento_anterior', 'OTRO', 'regla', 'F0-9')
  from corregidas c;

-- Privilegios: funcion interna, solo su propietario. Se retira todo beneficiario distinto del propietario recorriendo
-- su ACL (los privilegios por defecto de Supabase), sin nombrar ningun rol. El nucleo conserva su ACL de la 28
-- (create or replace no la cambia).
do $$
declare
    r record;
begin
    revoke all on function public.cf_origen_importe_vencimiento(jsonb) from public;
    for r in select distinct a.grantee from pg_proc p
               cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
              where p.oid = 'public.cf_origen_importe_vencimiento(jsonb)'::regprocedure
                and a.grantee <> p.proowner and a.grantee <> 0 loop
        execute format('revoke all on function public.cf_origen_importe_vencimiento(jsonb) from %I',
                       pg_get_userbyid(r.grantee));
    end loop;
end;
$$;

commit;
