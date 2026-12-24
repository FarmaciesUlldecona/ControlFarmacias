-- Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura; DECISIONES DE PIO del 2026-12-22,
-- D56B-1 a D56B-7: C:\ControlFarmacias\estrategia_facturas\ia_promocion\diseno_56b\
-- DISENO_56B_APLICACION_ABONOS_DERMOFARM.md). PREPARADA, NO APLICADA. Sustituye a la 56 de 8272a62 (nunca aplicada).
-- Requiere la 52 (cf_ia_promover_documento y sus espejos) y la 54 (cf_normalizar_cif). La 55 (banco F2) fijara la
-- aplicacion con PAGADO_BANCO; hasta entonces todas las facturas cuentan como pendientes de pago (D56B-2).
-- - El abono se guarda con su fecha impresa y su importe, SIN vencimiento propio (ninguna fila en
--   facturas_vencimientos). El nombre del fichero no se usa (R13 sin excepcion).
-- - cf_abonos_aplicacion() calcula en cada lectura de que cargo se resta cada abono: el primer dia con un vencimiento
--   de una factura (FACTURA o FACTURA_DUPLICADO, importe positivo) de Dermofarm de PIO con fecha igual o posterior a
--   la del abono. El cargo es la suma de los vencimientos de Dermofarm de PIO de ese dia de los documentos con sentido
--   (FACTURA, FACTURA_DUPLICADO y ABONO) (D56B-3). El tipo sale SIEMPRE de datos_extraidos.tipo_documento.valor,
--   nunca de la columna tipo_documento (regla de Pio del 2026-11-08): una rectificativa no cuenta. Los abonos se recorren por fecha
--   (desempate por numero): el que cabe resta (CALCULADA); el primero de un cargo que lo supera el solo queda
--   NETO_NEGATIVO y cierra el cargo; el que ya no cabe y los posteriores del mismo cargo van a REVISION (D56B-5); sin
--   cargo, SIN_FACTURA_PENDIENTE. Los de REVISION y SIN_FACTURA_PENDIENTE no restan (D56B-4).
-- - cf_abonos_aplicacion_estado guarda la ultima aplicacion conocida; un trigger de sentencia sobre facturas y
--   facturas_vencimientos la recalcula y deja en historial_facturas ABONO_APLICACION_CALCULADA (la primera) y
--   ABONO_REASIGNADO (cuando cambia el cargo, las facturas o el estado: «abono reasignado de X a Y»; D56B-6).
-- - Vistas: cf_vencimientos_con_abonos (los vencimientos de siempre mas cada abono aplicado como fila negativa en el
--   dia del cargo), cf_abonos_aplicacion_pendiente y cf_abonos_avisos. El F1 y la web las leeran en un commit aparte.
-- - RPC cf_ia_promover_abono_dermofarm(sha del PDF, confirmaciones, actor): como cf_ia_promover_documento de la 52
--   salvo el vencimiento: lectura en REVISION SOLO por VENCIMIENTOS:AUSENTES y sin ningun vencimiento leido; solo
--   Dermofarm (A08283624), solo ABONO con abono, devolucion o credito en el literal.
-- - Privilegios: funciones, tabla de estado y vistas solo para su propietario (patron de la 52); ningun lector, ni
--   cf_lectura ni cf_cashflow_web (DECISION DE PIO, 2026-12-23: sin excepcion a la regla del 2BN). No nombra el rol
--   del sistema ni toca privilegios por defecto. Ningun DML sobre datos existentes.
-- Idempotente.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is null
       or to_regprocedure('public.cf_ia_sentido(jsonb)') is null then
        raise exception 'MIGRACION_52_AUSENTE';
    end if;
    if to_regprocedure('public.cf_normalizar_cif(text)') is null then
        raise exception 'MIGRACION_54_AUSENTE';
    end if;
end
$requisitos$;

-- Lo de la 56 de 8272a62 (nunca aplicada), por si estuviera en una base de ensayo.
drop function if exists public.cf_ia_promover_abono_siguiente_factura(text, uuid[], text);
drop function if exists public.cf_ia_vto_del_nombre(text);

-- 1. Ultima aplicacion conocida de cada abono (solo la escriben el trigger y cf_abonos_recalcular).
create table if not exists public.cf_abonos_aplicacion_estado (
    abono_factura_id uuid primary key references public.facturas(id) on delete cascade,
    estado text not null
        check (estado in ('CALCULADA', 'NETO_NEGATIVO', 'REVISION', 'SIN_FACTURA_PENDIENTE', 'FIJADA')),
    fecha_aplicacion date,
    facturas_destino jsonb not null default '[]'::jsonb,
    neto_cargo numeric(14,2),
    actualizado_at timestamptz not null default now()
);
alter table public.cf_abonos_aplicacion_estado enable row level security;

-- 2. Aplicacion calculada, en cada lectura.
create or replace function public.cf_abonos_aplicacion()
returns table (
    abono_factura_id uuid,
    numero_abono text,
    fecha_abono date,
    importe_abono numeric,
    fecha_aplicacion date,
    facturas_destino jsonb,
    neto_cargo numeric,
    estado text
)
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor (DECISION DE PIO, 2026-12-22)
    a record;
    v_dia date;
    v_k text;
    v_cargos jsonb := '{}'::jsonb;  -- por dia: restante, n (abonos aplicados), bloqueado, facturas
    v_c jsonb;
    v_restante numeric;
    v_imp numeric;
begin
    for a in
        select f.id, f.numero_factura, f.fecha_factura, abs(f.importe_total) as importe
          from public.facturas f
         where f.farmacia = 'PIO' and f.datos_extraidos #>> '{tipo_documento,valor}' = 'ABONO'
           and f.provenance->>'migracion' = '56'
           and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
         order by f.fecha_factura, f.numero_factura, f.id
    loop
        abono_factura_id := a.id;
        numero_abono := a.numero_factura;
        fecha_abono := a.fecha_factura;
        importe_abono := -a.importe;
        v_imp := a.importe;
        select min(v.fecha_vencimiento) into v_dia
          from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
         where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
           and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO')
           and v.importe > 0 and v.fecha_vencimiento >= a.fecha_factura;
        if v_dia is null then
            fecha_aplicacion := null;
            facturas_destino := '[]'::jsonb;
            neto_cargo := null;
            estado := 'SIN_FACTURA_PENDIENTE';
            return next;
            continue;
        end if;
        v_k := v_dia::text;
        if not v_cargos ? v_k then
            select coalesce(sum(v.importe), 0) into v_restante
              from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
             where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
               and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO', 'ABONO')
               and v.fecha_vencimiento = v_dia;
            v_cargos := v_cargos || jsonb_build_object(v_k, jsonb_build_object(
                'restante', v_restante, 'n', 0, 'bloqueado', false,
                'facturas', (select coalesce(jsonb_agg(jsonb_build_object('factura_id', x.id, 'numero', x.numero_factura)
                                                       order by x.numero_factura, x.id), '[]'::jsonb)
                               from (select distinct f.id, f.numero_factura
                                       from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                                      where f.farmacia = 'PIO'
                                        and f.datos_extraidos #>> '{tipo_documento,valor}'
                                            in ('FACTURA', 'FACTURA_DUPLICADO')
                                        and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
                                        and v.importe > 0 and v.fecha_vencimiento = v_dia) x)));
        end if;
        v_c := v_cargos->v_k;
        v_restante := (v_c->>'restante')::numeric;
        fecha_aplicacion := v_dia;
        facturas_destino := v_c->'facturas';
        if (v_c->>'bloqueado')::boolean then
            neto_cargo := null;
            estado := 'REVISION';
        elsif round(v_restante - v_imp, 2) >= 0 then
            v_restante := round(v_restante - v_imp, 2);
            v_c := v_c || jsonb_build_object('restante', v_restante, 'n', (v_c->>'n')::integer + 1);
            neto_cargo := v_restante;
            estado := 'CALCULADA';
        elsif (v_c->>'n')::integer = 0 then
            v_restante := round(v_restante - v_imp, 2);
            v_c := v_c || jsonb_build_object('restante', v_restante, 'n', 1, 'bloqueado', true);
            neto_cargo := v_restante;
            estado := 'NETO_NEGATIVO';
        else
            v_c := v_c || jsonb_build_object('bloqueado', true);
            neto_cargo := null;
            estado := 'REVISION';
        end if;
        v_cargos := v_cargos || jsonb_build_object(v_k, v_c);
        return next;
    end loop;
end;
$$;

-- 3. Avisos de reasignacion (lectura del historial limitada a estos eventos).
create or replace function public.cf_abonos_avisos_lista()
returns table (
    historial_id bigint,
    abono_factura_id uuid,
    created_at timestamptz,
    estado_anterior jsonb,
    estado_nuevo jsonb,
    mensaje text
)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
    select h.id, h.factura_id, h.created_at, h.estado_anterior, h.estado_nuevo, h.detalle->>'mensaje'
      from public.historial_facturas h
     where h.evento = 'ABONO_REASIGNADO'
     order by h.id;
$$;

-- 4. Recalculo: compara con la ultima aplicacion conocida y deja el historial.
create or replace function public.cf_abonos_recalcular(p_origen text)
returns integer
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
    r record;
    e public.cf_abonos_aplicacion_estado%rowtype;
    v_cambios integer := 0;
    v_ant jsonb;
    v_nue jsonb;
    v_doc uuid;
begin
    for r in select * from public.cf_abonos_aplicacion() loop
        v_nue := jsonb_build_object('estado', r.estado, 'fecha_aplicacion', r.fecha_aplicacion,
                                    'facturas_destino', r.facturas_destino);
        -- El documento del abono: la RLS de lectura del historial (authenticated y cf_lectura) va por documento_id
        -- (DECISION DE PIO, 2026-12-24: sin el, cf_lectura no veria los avisos de la 57).
        select f.documento_id into v_doc from public.facturas f where f.id = r.abono_factura_id;
        select * into e from public.cf_abonos_aplicacion_estado s where s.abono_factura_id = r.abono_factura_id
           for update;
        if not found then
            insert into public.cf_abonos_aplicacion_estado
                (abono_factura_id, estado, fecha_aplicacion, facturas_destino, neto_cargo)
            values (r.abono_factura_id, r.estado, r.fecha_aplicacion, r.facturas_destino, r.neto_cargo);
            insert into public.historial_facturas (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
            values (v_doc, r.abono_factura_id, 'ABONO_APLICACION_CALCULADA', coalesce(p_origen, 'RECALCULO'), null, v_nue,
                    jsonb_build_object('neto_cargo', r.neto_cargo, 'numero_abono', r.numero_abono));
            v_cambios := v_cambios + 1;
        elsif e.estado is distinct from r.estado or e.fecha_aplicacion is distinct from r.fecha_aplicacion
              or e.facturas_destino is distinct from r.facturas_destino then
            v_ant := jsonb_build_object('estado', e.estado, 'fecha_aplicacion', e.fecha_aplicacion,
                                        'facturas_destino', e.facturas_destino);
            update public.cf_abonos_aplicacion_estado s
               set estado = r.estado, fecha_aplicacion = r.fecha_aplicacion, facturas_destino = r.facturas_destino,
                   neto_cargo = r.neto_cargo, actualizado_at = now()
             where s.abono_factura_id = r.abono_factura_id;
            insert into public.historial_facturas
                (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
            values (v_doc, r.abono_factura_id, 'ABONO_REASIGNADO', coalesce(p_origen, 'RECALCULO'), null, v_ant, v_nue,
                    jsonb_build_object(
                        'numero_abono', r.numero_abono, 'neto_cargo', r.neto_cargo,
                        'mensaje', format('abono %s reasignado de %s a %s', r.numero_abono,
                            coalesce((select string_agg(x->>'numero', '+') from jsonb_array_elements(e.facturas_destino) x)
                                     || ' (' || e.fecha_aplicacion || ', ' || e.estado || ')', e.estado),
                            coalesce((select string_agg(x->>'numero', '+') from jsonb_array_elements(r.facturas_destino) x)
                                     || ' (' || r.fecha_aplicacion || ', ' || r.estado || ')', r.estado))));
            v_cambios := v_cambios + 1;
        elsif e.neto_cargo is distinct from r.neto_cargo then
            update public.cf_abonos_aplicacion_estado s
               set neto_cargo = r.neto_cargo, actualizado_at = now()
             where s.abono_factura_id = r.abono_factura_id;
        end if;
    end loop;
    return v_cambios;
end;
$$;

create or replace function public.cf_abonos_recalcular_trigger()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
    perform public.cf_abonos_recalcular('TRIGGER:' || tg_table_name);
    return null;
end;
$$;

drop trigger if exists cf_abonos_recalcular_vencimientos on public.facturas_vencimientos;
create trigger cf_abonos_recalcular_vencimientos
    after insert or update or delete on public.facturas_vencimientos
    for each statement execute function public.cf_abonos_recalcular_trigger();
drop trigger if exists cf_abonos_recalcular_facturas on public.facturas;
create trigger cf_abonos_recalcular_facturas
    after insert or delete
       or update of proveedor_cif, tipo_documento, datos_extraidos, farmacia, importe_total, fecha_factura,
                    numero_factura, provenance
    on public.facturas
    for each statement execute function public.cf_abonos_recalcular_trigger();

-- 5. Promocion de un abono de Dermofarm confirmado por Pio, sin vencimiento propio.
create or replace function public.cf_ia_promover_abono_dermofarm(
    p_pdf_sha256 text,
    p_confirmaciones uuid[],
    p_actor text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor admitido (DECISION DE PIO, 2026-12-22)
    v_ok constant text[] := array['OK', 'OK_R14', 'OK_VENCIMIENTO_COMUN', 'OK_PLAZO', 'OK_DECLARADO_PIO', 'NO_APLICA'];
    v_doc public.documentos_facturas%rowtype;
    v_n_docs integer;
    v_leido_at timestamptz;
    v_lectura record;
    v_conf record;
    v_f jsonb;
    v_res jsonb;
    v_numero text;
    v_fecha date;
    v_total numeric;
    v_cif text;
    v_lit text;
    v_factura_id uuid;
    v_aplicacion record;
    v_n integer;
begin
    if nullif(btrim(p_actor), '') is null then
        raise exception 'ACTOR_OBLIGATORIO';
    end if;
    if coalesce(p_pdf_sha256, '') !~ '^[0-9a-f]{64}$' then
        raise exception 'PDF_SHA256_INVALIDO';
    end if;
    if not exists (select 1 from public.cf_configuracion c where c.id = true and 'PIO' = any(c.farmacias_habilitadas)) then
        raise exception 'FARMACIA_FUERA_DEL_DESPLIEGUE';
    end if;

    -- Documento: unico de PIO con ese hash, en PROVEEDOR_NO_SOPORTADO o REVISION, sin claim y sin facturas (como la 52).
    select count(*) into v_n_docs from public.documentos_facturas d
     where d.archivo_hash = p_pdf_sha256 and d.farmacia = 'PIO';
    if v_n_docs = 0 then
        raise exception 'SIN_DOCUMENTO';
    elsif v_n_docs > 1 then
        raise exception 'DOCUMENTO_NO_UNICO';
    end if;
    select * into v_doc from public.documentos_facturas d
     where d.archivo_hash = p_pdf_sha256 and d.farmacia = 'PIO'
     for update;
    if v_doc.estado_lectura not in ('PROVEEDOR_NO_SOPORTADO', 'REVISION') then
        raise exception 'DOCUMENTO_EN_%', v_doc.estado_lectura;
    end if;
    if v_doc.bloqueado_por is not null or v_doc.bloqueado_hasta > now() then
        raise exception 'DOCUMENTO_BLOQUEADO';
    end if;
    if exists (select 1 from public.facturas f where f.documento_id = v_doc.id) then
        raise exception 'DOCUMENTO_CON_FACTURAS';
    end if;

    -- Lectura vigente (la del ultimo leido_at): exactamente una, con su SI vigente.
    select max(l.leido_at) into v_leido_at from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO';
    if v_leido_at is null then
        raise exception 'SIN_LECTURAS';
    end if;
    select count(*) into v_n from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at;
    if v_n <> 1 then
        raise exception 'PDF_CON_VARIAS_LECTURAS';
    end if;
    if p_confirmaciones is null or cardinality(p_confirmaciones) <> 1 then
        raise exception 'CONFIRMACIONES_NO_COINCIDEN';
    end if;
    select l.* into v_lectura from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at;
    select c.* into v_conf from public.cf_lecturas_ia_confirmaciones c
     where c.lectura_id = v_lectura.id
     order by c.registrado_at desc, c.confirmado_at desc, c.id desc
     limit 1;
    if v_conf.id is null or v_conf.valor <> 'SI' or v_conf.lectura_sha256 <> v_lectura.lectura_sha256
       or v_lectura.lectura_sha256 <> encode(sha256(convert_to(v_lectura.lectura::text, 'UTF8')), 'hex') then
        raise exception 'SIN_SI_VIGENTE:%', v_lectura.numero_factura;
    end if;
    if not (v_conf.id = any(p_confirmaciones)) then
        raise exception 'CONFIRMACIONES_NO_COINCIDEN';
    end if;

    v_f := v_lectura.lectura;
    v_res := coalesce(v_f #> '{validacion,validadores}', '{}'::jsonb);
    v_numero := nullif(btrim(coalesce(v_f->>'numero', '')), '');
    -- Elegibilidad: en REVISION solo por no tener vencimiento impreso, y sin ningun vencimiento leido.
    if v_lectura.resultado is distinct from 'REVISION'
       or coalesce(v_f #> '{validacion,causas}', 'null'::jsonb) <> '["VENCIMIENTOS:AUSENTES"]'::jsonb
       or v_res->>'VENCIMIENTOS' is distinct from 'AUSENTES' then
        raise exception 'NO_ELEGIBLE:%', v_lectura.numero_factura;
    end if;
    if jsonb_typeof(v_f->'vencimientos') is distinct from 'array' or jsonb_array_length(v_f->'vencimientos') <> 0 then
        raise exception 'CON_VENCIMIENTO_LEIDO:%', v_lectura.numero_factura;
    end if;
    -- Como la 52: campos, destinatario y cuadre fiscal.
    v_lit := lower(btrim(regexp_replace(regexp_replace(
        translate(coalesce(v_f->>'tipo_documento_literal', ''),
                  'ÀÁÂÃÄÅàáâãäåÈÉÊËèéêëÌÍÎÏìíîïÒÓÔÕÖòóôõöÙÚÛÜùúûüÇçÑñ',
                  'AAAAAAaaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUUuuuuCcNn'),
        '[^\x01-\x7f]', '', 'g'), '\s+', ' ', 'g')));
    v_fecha := public.cf_ia_fecha(v_f->>'fecha');
    v_total := public.cf_ia_num(v_f->>'total_factura');
    if v_res->>'CAMPOS' is distinct from 'OK' or v_numero is null or v_fecha is null or v_total is null
       or v_total = 0 or v_numero <> btrim(v_lectura.numero_factura) then
        raise exception 'CAMPOS:%', v_lectura.numero_factura;
    end if;
    if coalesce(v_res->>'DESTINATARIO', '') <> 'OK' then
        raise exception 'DESTINATARIO_%:%', coalesce(v_res->>'DESTINATARIO', 'AUSENTE'), v_numero;
    end if;
    if not (coalesce(v_res->>'TRAMO', '') = any(v_ok) and coalesce(v_res->>'SUMA_TRAMOS', '') = any(v_ok)
            and coalesce(v_res->>'RE_CORRESPONDE', '') = any(v_ok)) then
        raise exception 'CUADRE_FISCAL:%', v_numero;
    end if;
    if v_res ? 'RETENCION_CF' and not (coalesce(v_res->>'RETENCION_CF', '') = any(v_ok)) then
        raise exception 'CUADRE_FISCAL:RETENCION_CF:%', v_numero;
    end if;
    -- Solo Dermofarm, con fila de cashflow.
    if coalesce(v_f->>'emisor_cif', '') = 'PERSONA_FISICA' then
        raise exception 'CIF_PERSONA_FISICA:%', v_numero;
    end if;
    v_cif := public.cf_normalizar_cif(v_f->>'emisor_cif');
    if v_cif is distinct from c_cif then
        raise exception 'PROVEEDOR_NO_ADMITIDO:%', v_numero;
    end if;
    if not exists (select 1 from public.cf_cashflow_cif_fila x where x.vigente and x.cuenta = 'PIO' and x.cif = v_cif) then
        raise exception 'SIN_FILA_CASHFLOW:%', v_numero;
    end if;
    -- Solo un ABONO explicito: sentido COBRO y abono, devolucion o credito en el literal.
    if public.cf_ia_sentido(v_f) is distinct from 'COBRO' or v_lit !~ '(abon|devoluci|credit)' then
        raise exception 'TIPO_NO_ABONO:%', v_numero;
    end if;
    if exists (select 1 from public.facturas f
                where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
                  and regexp_replace(upper(coalesce(f.numero_factura, '')), '[^0-9A-Z]', '', 'g')
                      = regexp_replace(upper(v_numero), '[^0-9A-Z]', '', 'g')) then
        raise exception 'YA_EXISTE:%', v_numero;
    end if;

    -- Sin vencimiento propio: la aplicacion la calcula cf_abonos_aplicacion() en cada lectura (el trigger la guarda).
    insert into public.facturas (
        documento_id, proyeccion_clave, farmacia, tipo_documento, categoria, requiere_conciliacion_albaranes,
        proveedor_literal, proveedor_cif, numero_factura, fecha_factura, moneda, importe_total,
        requiere_revision, estado_normalizacion, estado_revision, estado_conciliacion_cf,
        validada_manualmente, validada_por, fecha_validacion, provenance, datos_extraidos,
        updated_at, fecha_actualizacion
    ) values (
        v_doc.id, 'IA56:' || v_lectura.id::text, 'PIO', 'ABONO', 'MERCANCIA', true,
        v_f->>'emisor_nombre', v_cif, v_numero, v_fecha, 'EUR', -abs(v_total),
        false, 'NORMALIZADA', 'VALIDADA_PIO', 'PENDIENTE_REGLA_CONCILIACION',
        true, v_conf.actor, v_conf.confirmado_at,
        jsonb_build_object('fuente', 'LECTOR_IA', 'migracion', '56', 'origen_autoridad', 'DECISION_FUNCIONAL_PIO',
                           'regla', 'CONFIRMADO_POR_PIO', 'aplicacion', 'CALCULADA_SIGUIENTE_FACTURA',
                           'lectura_id', v_lectura.id,
                           'lectura_sha256', v_lectura.lectura_sha256, 'confirmacion_id', v_conf.id,
                           'pdf_sha256', p_pdf_sha256, 'orquestador', v_lectura.orquestador,
                           'prompt', v_lectura.prompt, 'validadores', v_lectura.validadores),
        v_f || jsonb_build_object('tipo_documento', jsonb_build_object('valor', 'ABONO', 'origen', 'DERIVADO:SENTIDO_IA')),
        now(), now()
    ) returning id into v_factura_id;

    select * into v_aplicacion from public.cf_abonos_aplicacion() a where a.abono_factura_id = v_factura_id;

    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
    values (v_doc.id, v_factura_id, 'PROMOCION_IA_56', 'RPC', p_actor,
            jsonb_build_object('estado_conciliacion_cf', 'PENDIENTE_REGLA_CONCILIACION',
                               'estado_revision', 'VALIDADA_PIO', 'tipo_documento', 'ABONO'),
            jsonb_build_object('regla', 'CONFIRMADO_POR_PIO', 'aplicacion', 'CALCULADA_SIGUIENTE_FACTURA',
                               'estado_aplicacion', v_aplicacion.estado,
                               'fecha_aplicacion', v_aplicacion.fecha_aplicacion,
                               'facturas_destino', v_aplicacion.facturas_destino,
                               'lectura_id', v_lectura.id, 'lectura_sha256', v_lectura.lectura_sha256,
                               'confirmacion_id', v_conf.id, 'pdf_sha256', p_pdf_sha256));

    update public.documentos_facturas
       set estado_lectura = 'NORMALIZADA',
           cantidad_documentos_detectados = 1,
           tipo_contenido = 'FACTURA_UNICA',
           ultimo_error_codigo = null, ultima_clase_fallo = null, proximo_reintento_at = null,
           reprocesar_solicitado_at = null, intentos_fallo_normalizacion = 0,
           fecha_actualizacion = now()
     where id = v_doc.id;
    insert into public.historial_facturas (documento_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
    values (v_doc.id, 'DOCUMENTO_PROMOVIDO_IA_56', 'RPC', p_actor,
            jsonb_build_object('estado_lectura', v_doc.estado_lectura, 'ultima_clase_fallo', v_doc.ultima_clase_fallo,
                               'ultimo_error_codigo', v_doc.ultimo_error_codigo),
            jsonb_build_object('estado_lectura', 'NORMALIZADA'),
            jsonb_build_object('pdf_sha256', p_pdf_sha256, 'facturas', jsonb_build_array(v_factura_id),
                               'confirmaciones', to_jsonb(p_confirmaciones)));

    return jsonb_build_object('documento_id', v_doc.id, 'facturas', jsonb_build_array(v_factura_id),
                              'estado_aplicacion', v_aplicacion.estado,
                              'fecha_aplicacion', v_aplicacion.fecha_aplicacion,
                              'facturas_destino', v_aplicacion.facturas_destino);
end;
$$;

-- 6. Vistas (con los permisos de quien lee; de momento, solo el propietario).
create or replace view public.cf_vencimientos_con_abonos
with (security_invoker = true) as
select v.id as vencimiento_id, v.factura_id, v.fecha_vencimiento, v.importe::numeric as importe, v.orden,
       'VENCIMIENTO'::text as origen, null::text as estado_aplicacion, null::jsonb as facturas_destino
  from public.facturas_vencimientos v
union all
select null::uuid, a.abono_factura_id, a.fecha_aplicacion, a.importe_abono, 1,
       'APLICACION_ABONO'::text, a.estado, a.facturas_destino
  from public.cf_abonos_aplicacion() a
 where a.estado in ('CALCULADA', 'NETO_NEGATIVO', 'FIJADA');

create or replace view public.cf_abonos_aplicacion_pendiente
with (security_invoker = true) as
select a.abono_factura_id, a.numero_abono, a.fecha_abono, a.importe_abono, a.fecha_aplicacion, a.facturas_destino,
       a.estado
  from public.cf_abonos_aplicacion() a
 where a.estado in ('REVISION', 'SIN_FACTURA_PENDIENTE');

create or replace view public.cf_abonos_avisos
with (security_invoker = true) as
select * from public.cf_abonos_avisos_lista();

-- 7. Privilegios: todo solo para su propietario (patron de la 52), sin nombrar ningun rol. Ningun lector
-- (DECISION DE PIO, 2026-12-23, M1 opcion A): ni cf_lectura ni cf_cashflow_web, sin excepcion a la regla del 2BN.
-- Como lee la aplicacion el F1 y la web se decide en su propio commit.
do $$
declare
    v_funcion regprocedure;
    v_rel regclass;
    r record;
begin
    foreach v_funcion in array array['public.cf_abonos_aplicacion()'::regprocedure,
                                     'public.cf_abonos_avisos_lista()'::regprocedure,
                                     'public.cf_abonos_recalcular(text)'::regprocedure,
                                     'public.cf_abonos_recalcular_trigger()'::regprocedure,
                                     'public.cf_ia_promover_abono_dermofarm(text,uuid[],text)'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
    foreach v_rel in array array['public.cf_abonos_aplicacion_estado'::regclass,
                                 'public.cf_vencimientos_con_abonos'::regclass,
                                 'public.cf_abonos_aplicacion_pendiente'::regclass,
                                 'public.cf_abonos_avisos'::regclass] loop
        execute format('revoke all on table %s from public', v_rel);
        for r in select distinct a.grantee from pg_class c
                   cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a
                  where c.oid = v_rel and a.grantee <> c.relowner and a.grantee <> 0 loop
            execute format('revoke all on table %s from %I', v_rel, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end;
$$;

comment on function public.cf_ia_promover_abono_dermofarm(text, uuid[], text) is
    'Migracion 56B (decisiones de Pio del 2026-12-22): promueve un abono de Dermofarm confirmado SI por Pio sin '
    'vencimiento propio; la aplicacion la calcula cf_abonos_aplicacion(); falla cerrada.';
comment on function public.cf_abonos_aplicacion() is
    'Migracion 56B: de que cargo de Dermofarm de PIO se resta cada abono, calculado en cada lectura '
    '(CALCULADA, NETO_NEGATIVO, REVISION, SIN_FACTURA_PENDIENTE).';

-- 8. Primera foto de la aplicacion (sin abonos de la 56 en la base no escribe nada).
select public.cf_abonos_recalcular('MIGRACION_56');

commit;
