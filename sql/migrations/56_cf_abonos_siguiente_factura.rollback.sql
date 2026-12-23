-- Rollback de la migracion 56B. Solo si no hay nada promovido por ella: con cualquier factura con procedencia de la 56
-- o con historial PROMOCION_IA_56 / DOCUMENTO_PROMOVIDO_IA_56, falla cerrado (ROLLBACK_56_CON_FACTURAS_PROMOVIDAS) y no
-- cambia nada: un abono promovido por error no se borra (historial_facturas es de solo insercion); como corregirlo
-- lo decide Pio en su caso. Quita las vistas, los triggers, las funciones y la tabla de estado de la
-- 56B (y las funciones de la 56 de 8272a62 si estuvieran); no toca la 52. Idempotente.
begin;

do $$
begin
    if exists (select 1 from public.facturas where provenance->>'migracion' = '56')
       or exists (select 1 from public.historial_facturas
                   where evento in ('PROMOCION_IA_56', 'DOCUMENTO_PROMOVIDO_IA_56')) then
        raise exception 'ROLLBACK_56_CON_FACTURAS_PROMOVIDAS';
    end if;
end;
$$;

drop view if exists public.cf_abonos_avisos;
drop view if exists public.cf_abonos_aplicacion_pendiente;
drop view if exists public.cf_vencimientos_con_abonos;
drop trigger if exists cf_abonos_recalcular_vencimientos on public.facturas_vencimientos;
drop trigger if exists cf_abonos_recalcular_facturas on public.facturas;
drop function if exists public.cf_ia_promover_abono_dermofarm(text, uuid[], text);
drop function if exists public.cf_abonos_recalcular_trigger();
drop function if exists public.cf_abonos_recalcular(text);
drop function if exists public.cf_abonos_avisos_lista();
drop function if exists public.cf_abonos_aplicacion();
drop table if exists public.cf_abonos_aplicacion_estado;
drop function if exists public.cf_ia_promover_abono_siguiente_factura(text, uuid[], text);
drop function if exists public.cf_ia_vto_del_nombre(text);

commit;
