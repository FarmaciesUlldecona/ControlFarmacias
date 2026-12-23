-- Rollback de la migracion 56. Solo si no hay nada promovido por ella: con cualquier factura con procedencia de la 56
-- o con historial PROMOCION_IA_56 / DOCUMENTO_PROMOVIDO_IA_56, falla cerrado (ROLLBACK_56_CON_FACTURAS_PROMOVIDAS) y no
-- cambia nada: un abono promovido por error se anula por la via existente (R12/REVISION), no se borra
-- (historial_facturas es de solo insercion). Quita las dos funciones de la 56; no toca la 52. Idempotente.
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

drop function if exists public.cf_ia_promover_abono_siguiente_factura(text, uuid[], text);
drop function if exists public.cf_ia_vto_del_nombre(text);

commit;
