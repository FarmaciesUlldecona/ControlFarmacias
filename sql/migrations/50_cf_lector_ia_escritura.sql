-- Migracion 50 (diseno B, paso 2; DECISIONES DE PIO del 2026-12-14). Diseno:
-- C:\ControlFarmacias\estrategia_facturas\ia_promocion\DISENO_PROMOCION_IA.md, seccion 5, paso 2.
-- - Rol cf_lector_ia (LOGIN sin contrasena en el repositorio: la fija Pio fuera, con SCRAM): el orquestador del lector
--   IA registra sus lecturas y las confirmaciones de Pio en las tablas de la 49. Sin ningun privilegio sobre tablas:
--   solo EXECUTE de las dos funciones de abajo (security definer), que solo insertan.
-- - cf_lector_ia_registrar_lectura: una lectura (PIO); idempotente por (sha del PDF, numero, leido_at): la misma
--   lectura devuelve la fila existente; otra lectura con la misma clave falla cerrado (LECTURA_IA_DISTINTA). Enlaza el
--   documento por el sha del PDF; un documento de otra farmacia falla cerrado.
-- - cf_lector_ia_registrar_confirmacion: SI/NO de Pio desde el Excel (EXCEL) o la carga inicial (CARGA_INICIAL).
--   Idempotente: si la vigente (la ultima) tiene el mismo valor y la misma hora, no anade nada.
-- La persistencia de facturas confirmadas es la 52 (la 51 es de la web). Solo objetos nuevos: ninguna tabla, funcion,
-- permiso ni dato existente cambia. No nombra el rol del sistema. Idempotente. Requiere la 49.
begin;

do $requisitos$
begin
    if to_regclass('public.cf_lecturas_ia_confirmaciones') is null then
        raise exception 'MIGRACION_49_AUSENTE';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_lector_ia') then
        create role cf_lector_ia login nosuperuser nocreatedb nocreaterole noinherit noreplication nobypassrls
            connection limit 2;
    end if;
end
$requisitos$;

alter role cf_lector_ia set statement_timeout = '30s';
alter role cf_lector_ia set idle_in_transaction_session_timeout = '30s';

-- 1. Registrar una lectura.
create or replace function public.cf_lector_ia_registrar_lectura(
    p_pdf_sha256 text, p_numero_factura text, p_leido_at timestamptz, p_lectura jsonb, p_orquestador text,
    p_prompt text, p_validadores text, p_resultado text, p_causas text[])
returns table (lectura_id uuid, lectura_sha256 text, nueva boolean)
language plpgsql
security definer
set search_path = public, pg_temp
as $$
#variable_conflict use_column
declare
    v_hash text;
    v_existente record;
    v_documento uuid;
    v_farmacia text;
begin
    if p_lectura is null or jsonb_typeof(p_lectura) <> 'object' then
        raise exception 'LECTURA_IA_NO_ES_OBJETO';
    end if;
    v_hash := encode(sha256(convert_to(p_lectura::text, 'UTF8')), 'hex');
    perform pg_advisory_xact_lock(hashtextextended('cf_lecturas_ia:' || coalesce(p_pdf_sha256, ''), 0));
    select l.id, l.lectura_sha256 into v_existente from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.numero_factura = p_numero_factura and l.leido_at = p_leido_at;
    if found then
        if v_existente.lectura_sha256 <> v_hash then
            raise exception 'LECTURA_IA_DISTINTA';
        end if;
        return query select v_existente.id, v_existente.lectura_sha256, false;
        return;
    end if;
    select d.id, d.farmacia into v_documento, v_farmacia from public.documentos_facturas d
     where lower(d.archivo_hash) = p_pdf_sha256;
    if v_documento is not null and v_farmacia is distinct from 'PIO' then
        raise exception 'LECTURA_IA_DOCUMENTO_DE_OTRA_FARMACIA';
    end if;
    return query
        insert into public.cf_lecturas_ia as l (farmacia, pdf_sha256, numero_factura, leido_at, lectura, orquestador,
                                                prompt, validadores, resultado, causas, documento_id)
        values ('PIO', p_pdf_sha256, p_numero_factura, p_leido_at, p_lectura, p_orquestador, p_prompt, p_validadores,
                p_resultado, coalesce(p_causas, '{}'), v_documento)
        returning l.id, l.lectura_sha256, true;
end;
$$;

-- 2. Registrar una confirmacion de Pio.
create or replace function public.cf_lector_ia_registrar_confirmacion(
    p_lectura_id uuid, p_lectura_sha256 text, p_valor text, p_motivo text, p_origen text, p_confirmado_at timestamptz)
returns table (confirmacion_id uuid, nueva boolean)
language plpgsql
security definer
set search_path = public, pg_temp
as $$
#variable_conflict use_column
declare
    v_vigente record;
begin
    if p_origen is null or p_origen not in ('EXCEL', 'CARGA_INICIAL') then
        raise exception 'CONFIRMACION_IA_ORIGEN_NO_PERMITIDO';
    end if;
    perform pg_advisory_xact_lock(hashtextextended('cf_lecturas_ia_confirmaciones:' || coalesce(p_lectura_id::text, ''), 0));
    select c.id, c.valor, c.confirmado_at, c.lectura_sha256 into v_vigente
      from public.cf_lecturas_ia_confirmaciones c
     where c.lectura_id = p_lectura_id
     order by c.registrado_at desc, c.id desc limit 1;
    if found and v_vigente.valor = p_valor and v_vigente.confirmado_at = p_confirmado_at
       and v_vigente.lectura_sha256 = p_lectura_sha256 then
        return query select v_vigente.id, false;
        return;
    end if;
    return query
        insert into public.cf_lecturas_ia_confirmaciones as c (lectura_id, lectura_sha256, valor, motivo, actor, origen,
                                                               confirmado_at)
        values (p_lectura_id, p_lectura_sha256, p_valor, p_motivo, 'Pio', p_origen, p_confirmado_at)
        returning c.id, true;
end;
$$;

-- 3. Privilegios: las dos funciones, solo para su propietario y cf_lector_ia. Se retira todo beneficiario distinto
-- del propietario recorriendo la ACL (privilegios por defecto de Supabase), sin nombrar ningun rol del sistema.
do $privilegios$
declare
    v_funcion regprocedure;
    r record;
begin
    foreach v_funcion in array array[
            'public.cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text, text[])'::regprocedure,
            'public.cf_lector_ia_registrar_confirmacion(uuid, text, text, text, text, timestamptz)'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
        execute format('grant execute on function %s to cf_lector_ia', v_funcion);
    end loop;
end
$privilegios$;

commit;
