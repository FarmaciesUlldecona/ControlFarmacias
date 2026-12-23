-- Rollback de la migracion 50: quita las dos funciones de registro y el rol cf_lector_ia. Lo que el rol registro en las
-- tablas de la 49 se queda (solo insercion; la 49 tiene su propio rollback, cerrado con datos). Falla cerrado si el
-- rol tiene alguna sesion abierta. Idempotente. No nombra el rol del sistema.
begin;

do $sesiones$
begin
    if exists (select 1 from pg_stat_activity where usename = 'cf_lector_ia') then
        raise exception 'ROLLBACK_50_CON_SESIONES_ABIERTAS';
    end if;
end
$sesiones$;

drop function if exists public.cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text,
                                                               text[]);
drop function if exists public.cf_lector_ia_registrar_confirmacion(uuid, text, text, text, text, timestamptz);

do $rol$
begin
    if exists (select 1 from pg_roles where rolname = 'cf_lector_ia') then
        begin
            execute 'drop role cf_lector_ia';
        exception when dependent_objects_still_exist then
            -- Patron de la 40: el rol es del cluster; en otra base (ensayos PG17) puede conservar privilegios.
            raise notice 'ROLLBACK_50: cf_lector_ia conserva privilegios en otra base del cluster; no se elimina';
        end;
    end if;
end
$rol$;

commit;
