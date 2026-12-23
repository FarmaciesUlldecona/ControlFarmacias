-- Rollback de la migracion 49 (diseno B, paso 1): borra las dos tablas y sus funciones SOLO si estan vacias. Con
-- alguna lectura o confirmacion falla cerrado (ROLLBACK_49_CON_DATOS) y no toca nada. Idempotente: sin la 49 no hace
-- nada. Deja exactamente el esquema de la 48.
begin;

do $rollback$
begin
    if to_regclass('public.cf_lecturas_ia_confirmaciones') is not null
       and exists (select 1 from public.cf_lecturas_ia_confirmaciones) then
        raise exception 'ROLLBACK_49_CON_DATOS';
    end if;
    if to_regclass('public.cf_lecturas_ia') is not null and exists (select 1 from public.cf_lecturas_ia) then
        raise exception 'ROLLBACK_49_CON_DATOS';
    end if;
end
$rollback$;

drop table if exists public.cf_lecturas_ia_confirmaciones;
drop table if exists public.cf_lecturas_ia;
drop function if exists public.cf_lecturas_ia_hash();
drop function if exists public.cf_lecturas_ia_confirmacion_valida();
drop function if exists public.cf_lecturas_ia_solo_insercion();

commit;
