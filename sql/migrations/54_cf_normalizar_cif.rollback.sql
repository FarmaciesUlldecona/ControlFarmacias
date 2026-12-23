-- Rollback de la migracion 54 (CIF normalizado al grabar): quita el trigger de facturas y las tres funciones, y
-- devuelve a proveedores_forma_pago.cif (35) y cf_cashflow_conceptos.proveedor_cif (40) su CHECK '^[A-Z0-9]{5,20}$'
-- con su nombre original. La 54 no cambio datos: no hay datos que deshacer (los CIF grabados normalizados con la 54
-- siguen cumpliendo el CHECK antiguo). Idempotente.
begin;

drop trigger if exists facturas_normalizar_proveedor_cif on public.facturas;
drop function if exists public.cf_facturas_normalizar_proveedor_cif();
drop function if exists public.cf_normalizar_cif(text);
drop function if exists public.cf_nif_espanol_valido(text);

alter table public.proveedores_forma_pago
    drop constraint if exists proveedores_forma_pago_cif,
    drop constraint if exists proveedores_forma_pago_cif_check,
    add constraint proveedores_forma_pago_cif_check check (cif ~ '^[A-Z0-9]{5,20}$');

alter table public.cf_cashflow_conceptos
    drop constraint if exists cf_cashflow_conceptos_proveedor_cif,
    drop constraint if exists cf_cashflow_conceptos_proveedor_cif_check,
    add constraint cf_cashflow_conceptos_proveedor_cif_check check (proveedor_cif ~ '^[A-Z0-9]{5,20}$');

commit;
