-- Migracion 53 (DECISION DE PIO del 2026-12-17): solo datos, en una transaccion. SIN DESPLEGAR: preflight, despliegue
-- antes de las 20:00 y solo con la confirmacion de Pio.
--
-- Antes de la 42 (2026-11-28) la persistencia no copiaba el NIF del emisor a facturas.proveedor_cif y la 42 no relleno
-- las facturas ya guardadas: 95 facturas de PIO, todas creadas antes del 28/11, siguen sin CIF (medicion READ_ONLY del
-- 2026-12-17, evidencias_53\medicion_53.csv; lista en pruebas/auditoria_53/lista_53.json, generada con
-- generar_migracion_53.py). Sin CIF, la fila de Cashflow por CIF de la 51 no las encuentra (25 vencimientos futuros de
-- Alliance).
--
-- Por cada una se pone proveedor_cif y, en la procedencia de la factura, la clave proveedor_cif_origen (origen,
-- migracion, decision, NIF leido, prefijo ES quitado, sha del documento); updated_at lo pone el trigger de la 08. Nada
-- mas de la factura cambia (ni datos_extraidos, ni importes, ni estados, ni vencimientos). Una fila de historial por
-- factura con el CIF anterior.
-- - LITERAL (94): el NIF de su lectura guardada (datos_extraidos.proveedor.nif.valor), solo si, sin el prefijo ES
--   (y solo cuando lo que queda es un CIF valido), es el esperado para su proveedor: A50004324 Alliance (tambien las de
--   Cencora), B30462451 Interhogar, F30004444 HEFAME, A61674347 Logista. En Logista 5011640669 la lectura trae
--   ESA61674347: se graba A61674347 y la marca anota prefijo_es_quitado (opcion (a) de Pio).
-- - DERIVADO (1): 5460017198 de Cofares, sin NIF en la lectura: A80904576.
--
-- Falla cerrada: si cualquiera no esta exactamente como se midio (numero, farmacia, total, documento y su sha, sin CIF ni
-- marca, mismo NIF leido y la regla anterior), no escribe nada. Sin ninguna (bases de prueba) no hace nada; con solo
-- algunas, falla. Idempotente: si ya se aplico (eventos en historial), no hace nada. No toca vencimientos,
-- conciliaciones, albaranes, documentos ni configuracion. Requiere la 42 y la 50; no depende de la 51.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is null then
        raise exception 'MIGRACION_42_AUSENTE';
    end if;
    if not exists (select 1 from pg_proc where pronamespace = 'public'::regnamespace
                   and proname = 'cf_lector_ia_registrar_confirmacion') then
        raise exception 'MIGRACION_50_AUSENTE';
    end if;
end
$requisitos$;

do $cif53$
declare
    c_evento constant text := 'PROVEEDOR_CIF_MIGRACION_53';
    c_decision constant text := 'PIO_2026-12-17';
    c_total constant integer := 95;
    r record;
    f public.facturas%rowtype;
    v_hash text;
    v_nif text;
    v_valido boolean;
    v_presentes integer;
    v_aplicadas integer;
    v_marca jsonb;
begin
    create temporary table cf_53_objetivo (
        factura_id uuid primary key, documento_id uuid not null, numero text not null, total numeric not null,
        archivo_hash text not null, nif_esperado text not null,
        origen text not null check (origen in ('LITERAL', 'DERIVADO')), nif_medido text
    ) on commit drop;
    insert into cf_53_objetivo values
        ('42aa360d-d02a-4715-b477-518ad9ce7742', '1c37b4d1-018f-48aa-bea0-06391876bb44', '0563834757', 313.2900,
         '39beca0337f40e79b83966c636a50230eacbc00e55278ffd1afae5e0b0100d5a', 'F30004444', 'LITERAL', 'F30004444'),
        ('31115e23-76bf-4b73-a479-58e262184e16', '96868fee-66f7-4045-bce4-3f6712e52a08', '08004390', 14534.3400,
         '821ec551ceb0033e3c702830faf4e694c814a237acd2dbb3088e9e77edb11988', 'A50004324', 'LITERAL', 'A50004324'),
        ('45912939-1e84-45c4-aa83-67281fedfe7a', '96868fee-66f7-4045-bce4-3f6712e52a08', '08004391', 2991.3200,
         '821ec551ceb0033e3c702830faf4e694c814a237acd2dbb3088e9e77edb11988', 'A50004324', 'LITERAL', 'A50004324'),
        ('e38ffb26-05a3-4ffe-a438-eb5df0977e1b', '96868fee-66f7-4045-bce4-3f6712e52a08', '08004392', 373.4900,
         '821ec551ceb0033e3c702830faf4e694c814a237acd2dbb3088e9e77edb11988', 'A50004324', 'LITERAL', 'A50004324'),
        ('2ebae4ff-775e-45e5-9061-fd3fecc98811', '96868fee-66f7-4045-bce4-3f6712e52a08', '08004393', 302.7500,
         '821ec551ceb0033e3c702830faf4e694c814a237acd2dbb3088e9e77edb11988', 'A50004324', 'LITERAL', 'A50004324'),
        ('5feeed8d-8379-4088-91f6-7ca565f43a78', '96868fee-66f7-4045-bce4-3f6712e52a08', '08004394', 50.8900,
         '821ec551ceb0033e3c702830faf4e694c814a237acd2dbb3088e9e77edb11988', 'A50004324', 'LITERAL', 'A50004324'),
        ('f8e0e50e-d966-4498-b5d0-4588a54f4bfb', 'cedff857-8263-4c8b-9fb2-54d34a3fcb31', '08004805', 13253.7900,
         'ef9bbae33a8d0c6529c3fd9fb17f9e315aca9ba74d42cb9a1fd689a8ea27a34c', 'A50004324', 'LITERAL', 'A50004324'),
        ('3a362336-54f5-4d51-906f-f585fbc1a033', 'cedff857-8263-4c8b-9fb2-54d34a3fcb31', '08004806', 3508.9100,
         'ef9bbae33a8d0c6529c3fd9fb17f9e315aca9ba74d42cb9a1fd689a8ea27a34c', 'A50004324', 'LITERAL', 'A50004324'),
        ('54c65c03-2ddb-40e7-9457-d8936797c0f8', 'cedff857-8263-4c8b-9fb2-54d34a3fcb31', '08004807', 143.7300,
         'ef9bbae33a8d0c6529c3fd9fb17f9e315aca9ba74d42cb9a1fd689a8ea27a34c', 'A50004324', 'LITERAL', 'A50004324'),
        ('91465a25-33e1-4ec9-a438-8430323e566b', '6e618e4c-c877-44a3-9691-d93e830d21cf', '08005254', 10861.7600,
         '4f307e56c069afce0439f207d52a581c532ab3ecb0420af905b8a7cec13b4beb', 'A50004324', 'LITERAL', 'A50004324'),
        ('b06b5aa9-7380-4417-9f84-89ead68bc408', '6e618e4c-c877-44a3-9691-d93e830d21cf', '08005255', 4296.7500,
         '4f307e56c069afce0439f207d52a581c532ab3ecb0420af905b8a7cec13b4beb', 'A50004324', 'LITERAL', 'A50004324'),
        ('4a5e9748-09fe-49c7-bd13-f2715ecd1167', '6e618e4c-c877-44a3-9691-d93e830d21cf', '08005256', 40.8100,
         '4f307e56c069afce0439f207d52a581c532ab3ecb0420af905b8a7cec13b4beb', 'A50004324', 'LITERAL', 'A50004324'),
        ('36be272b-7259-49e0-98cb-d06037bff6ea', '6e618e4c-c877-44a3-9691-d93e830d21cf', '08005257', 132.1100,
         '4f307e56c069afce0439f207d52a581c532ab3ecb0420af905b8a7cec13b4beb', 'A50004324', 'LITERAL', 'A50004324'),
        ('98ccc889-1d39-4912-93a6-cef92e3209b6', 'ffaadfa3-f0d4-4913-bab1-fe6b09a116e7', '08005706', 8901.9400,
         '56340f36633cf577b8f6fe58f57d7236443e491f09875a08f4edf062e29dca7f', 'A50004324', 'LITERAL', 'A50004324'),
        ('5f8e65e9-466f-4ef3-89ec-8e842d557984', 'ffaadfa3-f0d4-4913-bab1-fe6b09a116e7', '08005707', 3079.2900,
         '56340f36633cf577b8f6fe58f57d7236443e491f09875a08f4edf062e29dca7f', 'A50004324', 'LITERAL', 'A50004324'),
        ('dead4cd0-29b7-4676-8253-be331abd7833', 'ffaadfa3-f0d4-4913-bab1-fe6b09a116e7', '08005708', 56.5500,
         '56340f36633cf577b8f6fe58f57d7236443e491f09875a08f4edf062e29dca7f', 'A50004324', 'LITERAL', 'A50004324'),
        ('a2c418ee-7dcb-40f7-994a-eafdee589da4', 'd9997f51-83a7-4a02-aa28-2ed71b29aa03', '08006123', 13134.4200,
         '87f6e1e1f83dbd958e6f6c7bc1fae9f933878adc07167397781d343be352795c', 'A50004324', 'LITERAL', 'A50004324'),
        ('352c4f9d-d09d-48cc-9b68-d78461083443', 'd9997f51-83a7-4a02-aa28-2ed71b29aa03', '08006124', 3079.3000,
         '87f6e1e1f83dbd958e6f6c7bc1fae9f933878adc07167397781d343be352795c', 'A50004324', 'LITERAL', 'A50004324'),
        ('4b227b0d-1f43-4d82-9139-cb34022f11cd', 'd9997f51-83a7-4a02-aa28-2ed71b29aa03', '08006125', 372.6200,
         '87f6e1e1f83dbd958e6f6c7bc1fae9f933878adc07167397781d343be352795c', 'A50004324', 'LITERAL', 'A50004324'),
        ('59902d9d-2345-4414-9555-668d91b06d53', 'd9997f51-83a7-4a02-aa28-2ed71b29aa03', '08006126', 261.3000,
         '87f6e1e1f83dbd958e6f6c7bc1fae9f933878adc07167397781d343be352795c', 'A50004324', 'LITERAL', 'A50004324'),
        ('85407552-fea4-4047-aedf-078ced1bb09e', 'd99e9155-be2d-4b15-9468-bf73eba57278', '08006568', 11298.7000,
         '71edcc3c5b347e6129fd397c7295133ec810a3314d961cc08ab6c635d6930bcd', 'A50004324', 'LITERAL', 'A50004324'),
        ('f03f9835-49e6-4ec4-94b2-a6e6812583a4', 'd99e9155-be2d-4b15-9468-bf73eba57278', '08006569', 2173.9900,
         '71edcc3c5b347e6129fd397c7295133ec810a3314d961cc08ab6c635d6930bcd', 'A50004324', 'LITERAL', 'A50004324'),
        ('3abb2200-a3c7-40d5-a5cf-da744ddc8b36', 'd99e9155-be2d-4b15-9468-bf73eba57278', '08006570', 229.3300,
         '71edcc3c5b347e6129fd397c7295133ec810a3314d961cc08ab6c635d6930bcd', 'A50004324', 'LITERAL', 'A50004324'),
        ('b7a30650-8725-4f07-af25-8e37987a48f1', 'd99e9155-be2d-4b15-9468-bf73eba57278', '08006571', 77.2600,
         '71edcc3c5b347e6129fd397c7295133ec810a3314d961cc08ab6c635d6930bcd', 'A50004324', 'LITERAL', 'A50004324'),
        ('3eb9a5a5-bebe-49d5-855c-62c541468e5e', '27ea0906-1f05-48a9-ad45-ab55f55c15fc', '08007042', 15339.6000,
         'd5fe64ba8b2ca70c221e22c940a0144015dde05f7fc4cc8c15deb53ef136e4eb', 'A50004324', 'LITERAL', 'A50004324'),
        ('7cc2f43b-48f1-4966-a4ad-29f737570596', '27ea0906-1f05-48a9-ad45-ab55f55c15fc', '08007043', 3810.0500,
         'd5fe64ba8b2ca70c221e22c940a0144015dde05f7fc4cc8c15deb53ef136e4eb', 'A50004324', 'LITERAL', 'A50004324'),
        ('d50835b1-49a8-4dfd-ba74-d108aedf557d', '27ea0906-1f05-48a9-ad45-ab55f55c15fc', '08007044', 1036.3000,
         'd5fe64ba8b2ca70c221e22c940a0144015dde05f7fc4cc8c15deb53ef136e4eb', 'A50004324', 'LITERAL', 'A50004324'),
        ('3a1c7862-1be6-4bd5-ae9f-86a006b61366', '27ea0906-1f05-48a9-ad45-ab55f55c15fc', '08007045', 587.0500,
         'd5fe64ba8b2ca70c221e22c940a0144015dde05f7fc4cc8c15deb53ef136e4eb', 'A50004324', 'LITERAL', 'A50004324'),
        ('e56770a5-3c3f-4f01-a99d-7c0987cf784e', '27ea0906-1f05-48a9-ad45-ab55f55c15fc', '08007046', 115.5100,
         'd5fe64ba8b2ca70c221e22c940a0144015dde05f7fc4cc8c15deb53ef136e4eb', 'A50004324', 'LITERAL', 'A50004324'),
        ('94dfc8c5-5eb8-4eac-b59d-38631254b124', '6dc84993-bedc-4f48-a138-b3abd9856708', '08007499', 13263.3000,
         '7bdcad2125f5a5498c5aba334cc5ffab5384d934b027546211c122070d057e96', 'A50004324', 'LITERAL', 'A50004324'),
        ('a0e2a47b-51b7-4cb8-acca-fb0ecc89b63b', '6dc84993-bedc-4f48-a138-b3abd9856708', '08007500', 4976.4200,
         '7bdcad2125f5a5498c5aba334cc5ffab5384d934b027546211c122070d057e96', 'A50004324', 'LITERAL', 'A50004324'),
        ('2864d5a6-a1ff-4d06-a3fa-7d1a2a4a64b9', '6dc84993-bedc-4f48-a138-b3abd9856708', '08007501', 6.5100,
         '7bdcad2125f5a5498c5aba334cc5ffab5384d934b027546211c122070d057e96', 'A50004324', 'LITERAL', 'A50004324'),
        ('6fed58d4-2028-421e-a747-6c7b9e9f0e9f', '6dc84993-bedc-4f48-a138-b3abd9856708', '08007502', 46.3800,
         '7bdcad2125f5a5498c5aba334cc5ffab5384d934b027546211c122070d057e96', 'A50004324', 'LITERAL', 'A50004324'),
        ('9a1bf74a-0d85-4017-9e33-a8f5e0a9e36e', 'ae53897a-355a-488f-bc3e-1783f39e0f13', '08007969', 12807.1700,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', 'A50004324', 'LITERAL', 'A50004324'),
        ('a4224974-942e-4024-8f87-512cd5cb5e8e', 'ae53897a-355a-488f-bc3e-1783f39e0f13', '08007970', 2356.6400,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', 'A50004324', 'LITERAL', 'A50004324'),
        ('24b94a6c-b171-45f6-bab9-a25093e2b72d', 'ae53897a-355a-488f-bc3e-1783f39e0f13', '08007971', 364.4700,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', 'A50004324', 'LITERAL', 'A50004324'),
        ('7e558ccc-74ec-4764-8830-15b0de4a8d8f', 'ae53897a-355a-488f-bc3e-1783f39e0f13', '08007972', 464.7600,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', 'A50004324', 'LITERAL', 'A50004324'),
        ('2a1a378e-d277-45d6-a910-d4860f4151d8', 'ae53897a-355a-488f-bc3e-1783f39e0f13', '08007973', 22.4900,
         '4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1', 'A50004324', 'LITERAL', 'A50004324'),
        ('6fdb0c0a-f15f-4183-bd5a-282151c1a4e5', 'fd5593a1-1021-42c5-9bf2-b5d7a88bc966', '08008427', 11185.1000,
         '0795c8c6aa39389bd9c51713e52716bcc4d78462fd95bbca48e2c0077c58c573', 'A50004324', 'LITERAL', 'A50004324'),
        ('5a895a3a-9182-4da2-a623-75aabf8b74a6', 'fd5593a1-1021-42c5-9bf2-b5d7a88bc966', '08008428', 2972.7000,
         '0795c8c6aa39389bd9c51713e52716bcc4d78462fd95bbca48e2c0077c58c573', 'A50004324', 'LITERAL', 'A50004324'),
        ('2bee519f-755e-4740-8d75-8d56b1f1efad', 'fd5593a1-1021-42c5-9bf2-b5d7a88bc966', '08008429', 219.2400,
         '0795c8c6aa39389bd9c51713e52716bcc4d78462fd95bbca48e2c0077c58c573', 'A50004324', 'LITERAL', 'A50004324'),
        ('4cee30df-912a-4739-bb50-b0e496269354', 'fd5593a1-1021-42c5-9bf2-b5d7a88bc966', '08008430', 162.6700,
         '0795c8c6aa39389bd9c51713e52716bcc4d78462fd95bbca48e2c0077c58c573', 'A50004324', 'LITERAL', 'A50004324'),
        ('48bbbd80-622c-4409-a955-4e75ed1162ce', 'ea467b3f-8b2b-42bc-b0b7-cffa34d1de2e', '08008834', 12490.0000,
         'b51b2a5632e75c1298292764f39e93d330c69b584d4e0f27cee2bab2c19dfd64', 'A50004324', 'LITERAL', 'A50004324'),
        ('f0034f79-dd93-4843-afe4-418f5b92f858', 'ea467b3f-8b2b-42bc-b0b7-cffa34d1de2e', '08008835', 3626.7500,
         'b51b2a5632e75c1298292764f39e93d330c69b584d4e0f27cee2bab2c19dfd64', 'A50004324', 'LITERAL', 'A50004324'),
        ('8a5815e0-0b72-490e-9bea-df317d23ed03', 'ea467b3f-8b2b-42bc-b0b7-cffa34d1de2e', '08008836', 1017.5400,
         'b51b2a5632e75c1298292764f39e93d330c69b584d4e0f27cee2bab2c19dfd64', 'A50004324', 'LITERAL', 'A50004324'),
        ('40f6929b-a2cd-49a8-809c-eb909cd28869', 'ea467b3f-8b2b-42bc-b0b7-cffa34d1de2e', '08008837', 143.6600,
         'b51b2a5632e75c1298292764f39e93d330c69b584d4e0f27cee2bab2c19dfd64', 'A50004324', 'LITERAL', 'A50004324'),
        ('a2743eb5-dbf2-4593-adca-1e60e8301006', 'ffee3c1c-ebcc-4287-99b2-79ccbae45f22', '08009277', 10111.5500,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', 'A50004324', 'LITERAL', 'A50004324'),
        ('999c1a8b-ca3a-4bf9-9f07-f03737e36bd6', 'ffee3c1c-ebcc-4287-99b2-79ccbae45f22', '08009278', 3824.5900,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', 'A50004324', 'LITERAL', 'A50004324'),
        ('6df7fc06-fdf0-43ec-95e5-5e1e26e3139e', 'ffee3c1c-ebcc-4287-99b2-79ccbae45f22', '08009279', 141.0100,
         '7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2', 'A50004324', 'LITERAL', 'A50004324'),
        ('0b5c2c5f-eb99-472e-95c7-929cee22a735', 'c7c7ca6e-3b13-4fc4-b6ac-6c670ddf6e29', '08009716', 9255.6500,
         '94020c46952d685e61db084171d9e8cadc331109de8105a6775b3d36f751f65e', 'A50004324', 'LITERAL', 'A50004324'),
        ('8316f327-13a4-4de4-9750-4ec47f1e7f4f', 'c7c7ca6e-3b13-4fc4-b6ac-6c670ddf6e29', '08009717', 217.0900,
         '94020c46952d685e61db084171d9e8cadc331109de8105a6775b3d36f751f65e', 'A50004324', 'LITERAL', 'A50004324'),
        ('798f9203-5843-44f2-888b-6f6b6847fdeb', 'c7c7ca6e-3b13-4fc4-b6ac-6c670ddf6e29', '08009718', 3004.5200,
         '94020c46952d685e61db084171d9e8cadc331109de8105a6775b3d36f751f65e', 'A50004324', 'LITERAL', 'A50004324'),
        ('3500861b-7e6c-4739-b573-09f0216afe25', 'c7c7ca6e-3b13-4fc4-b6ac-6c670ddf6e29', '08009719', 49.8300,
         '94020c46952d685e61db084171d9e8cadc331109de8105a6775b3d36f751f65e', 'A50004324', 'LITERAL', 'A50004324'),
        ('99aaa4ce-5778-4936-bcea-16f256e42957', '3055503d-4685-4937-abab-7e5ac8cb43c3', '08010085', 13122.4200,
         '850164675bff23e32b804ed6d478cceb9488a1dca826f52ddc2b48602ba5c87c', 'A50004324', 'LITERAL', 'A50004324'),
        ('16b0215e-4d97-44c1-93bb-171d289c764c', '3055503d-4685-4937-abab-7e5ac8cb43c3', '08010086', 3842.1900,
         '850164675bff23e32b804ed6d478cceb9488a1dca826f52ddc2b48602ba5c87c', 'A50004324', 'LITERAL', 'A50004324'),
        ('0c68a3bf-b7ce-48dc-86f8-da9fcdd7a3e0', '3055503d-4685-4937-abab-7e5ac8cb43c3', '08010087', 248.7100,
         '850164675bff23e32b804ed6d478cceb9488a1dca826f52ddc2b48602ba5c87c', 'A50004324', 'LITERAL', 'A50004324'),
        ('a602c89a-1312-4b45-9c8e-a55f6ef34e39', '3055503d-4685-4937-abab-7e5ac8cb43c3', '08010088', 92.0900,
         '850164675bff23e32b804ed6d478cceb9488a1dca826f52ddc2b48602ba5c87c', 'A50004324', 'LITERAL', 'A50004324'),
        ('35be7763-0060-4c13-8317-f7ece4b917b7', '15a34707-b418-404b-ae09-1a8955b8f940', '08010461', 11659.7400,
         '62ca57087780b02f6d2127d43f1f06bbd0a0de08988a70c6268d93f412d2555e', 'A50004324', 'LITERAL', 'A50004324'),
        ('7c009b42-02e2-4524-997e-c213850e844a', '15a34707-b418-404b-ae09-1a8955b8f940', '08010462', 3069.5400,
         '62ca57087780b02f6d2127d43f1f06bbd0a0de08988a70c6268d93f412d2555e', 'A50004324', 'LITERAL', 'A50004324'),
        ('b3046d2d-3813-4fbf-95ed-2fe3db02fc30', '15a34707-b418-404b-ae09-1a8955b8f940', '08010463', 1073.7000,
         '62ca57087780b02f6d2127d43f1f06bbd0a0de08988a70c6268d93f412d2555e', 'A50004324', 'LITERAL', 'A50004324'),
        ('23f89391-c387-4771-8c0e-37711e4f9df5', '15a34707-b418-404b-ae09-1a8955b8f940', '08010464', 83.0000,
         '62ca57087780b02f6d2127d43f1f06bbd0a0de08988a70c6268d93f412d2555e', 'A50004324', 'LITERAL', 'A50004324'),
        ('fbdbfd7a-e596-4449-bedd-27b3d0bc93a9', '8595f722-868f-4ac8-a04c-ca13dbdc0b89', '08010885', 14658.9700,
         '2b91969c6f4c0b65fd5bc50727bea7be74096ab5d51c44d8a04a1f4a1096d82b', 'A50004324', 'LITERAL', 'A50004324'),
        ('0dd49e4d-e293-43f2-b2c2-52801898a5b5', '8595f722-868f-4ac8-a04c-ca13dbdc0b89', '08010886', 3651.6700,
         '2b91969c6f4c0b65fd5bc50727bea7be74096ab5d51c44d8a04a1f4a1096d82b', 'A50004324', 'LITERAL', 'A50004324'),
        ('87696d07-3283-409d-ae88-8d61d30adc5c', '8595f722-868f-4ac8-a04c-ca13dbdc0b89', '08010887', 259.9800,
         '2b91969c6f4c0b65fd5bc50727bea7be74096ab5d51c44d8a04a1f4a1096d82b', 'A50004324', 'LITERAL', 'A50004324'),
        ('aa051fc4-3185-4d7d-9410-1353b72d791a', '8595f722-868f-4ac8-a04c-ca13dbdc0b89', '08010888', 92.1600,
         '2b91969c6f4c0b65fd5bc50727bea7be74096ab5d51c44d8a04a1f4a1096d82b', 'A50004324', 'LITERAL', 'A50004324'),
        ('9e9cbb87-a54d-4f69-bb11-4d04fd5c2519', '9d8f5944-9ed7-484b-9e06-38e3e858ffed', '08011303', 9670.9200,
         '62352594b77dca1928befa7c9fa197c110a5b6e2beeabfa8df73a3de169d8943', 'A50004324', 'LITERAL', 'A50004324'),
        ('4f7e3035-de59-4da6-bf1c-df97b045d6bf', '9d8f5944-9ed7-484b-9e06-38e3e858ffed', '08011304', 4195.2400,
         '62352594b77dca1928befa7c9fa197c110a5b6e2beeabfa8df73a3de169d8943', 'A50004324', 'LITERAL', 'A50004324'),
        ('ed3e5ebe-4646-4d08-a112-b8bba80f3755', '9d8f5944-9ed7-484b-9e06-38e3e858ffed', '08011305', 141.2100,
         '62352594b77dca1928befa7c9fa197c110a5b6e2beeabfa8df73a3de169d8943', 'A50004324', 'LITERAL', 'A50004324'),
        ('41dd045f-680d-47c9-8f4b-af02f4eed477', '8fc0b68a-3835-4cd4-bfea-4a757c34fb76', '08011733', 13767.3900,
         '8b05d3c1e0605177479879c60ba6ec4591f1d425a0cbc90799f49d28864acc19', 'A50004324', 'LITERAL', 'A50004324'),
        ('3c01080a-15d5-495e-8ff6-0b7870f9a92f', '8fc0b68a-3835-4cd4-bfea-4a757c34fb76', '08011734', 3440.5200,
         '8b05d3c1e0605177479879c60ba6ec4591f1d425a0cbc90799f49d28864acc19', 'A50004324', 'LITERAL', 'A50004324'),
        ('3fcce141-0048-4d8d-8997-881e89cd3d41', '8fc0b68a-3835-4cd4-bfea-4a757c34fb76', '08011735', 69.0100,
         '8b05d3c1e0605177479879c60ba6ec4591f1d425a0cbc90799f49d28864acc19', 'A50004324', 'LITERAL', 'A50004324'),
        ('a0d6aa94-038c-4800-b43c-7305ed164412', '8fc0b68a-3835-4cd4-bfea-4a757c34fb76', '08011736', 70.7400,
         '8b05d3c1e0605177479879c60ba6ec4591f1d425a0cbc90799f49d28864acc19', 'A50004324', 'LITERAL', 'A50004324'),
        ('79b99111-2827-4dab-a99b-d935bbef880f', 'ceb95e93-c640-4d8c-bf2b-c357926cd600', '08012197', 10018.4600,
         'f619f4d7a7ea8fdd49301500e8c00d863c2a60652fe093644e3942c111114541', 'A50004324', 'LITERAL', 'A50004324'),
        ('7a3b2049-7149-4da4-a3dd-364eb2744485', 'ceb95e93-c640-4d8c-bf2b-c357926cd600', '08012198', 2667.3900,
         'f619f4d7a7ea8fdd49301500e8c00d863c2a60652fe093644e3942c111114541', 'A50004324', 'LITERAL', 'A50004324'),
        ('9b147d44-7f41-43e9-95d6-759b1b78ee70', 'ceb95e93-c640-4d8c-bf2b-c357926cd600', '08012199', 242.9900,
         'f619f4d7a7ea8fdd49301500e8c00d863c2a60652fe093644e3942c111114541', 'A50004324', 'LITERAL', 'A50004324'),
        ('a791c5ed-b0de-405b-acd8-1df24156f4b8', 'ceb95e93-c640-4d8c-bf2b-c357926cd600', '08012200', 38.2200,
         'f619f4d7a7ea8fdd49301500e8c00d863c2a60652fe093644e3942c111114541', 'A50004324', 'LITERAL', 'A50004324'),
        ('2e945b2e-8f6e-4c35-b1cc-fdc981f458da', '9c6e370c-21bd-4f3c-b018-7c6e244896c4', '08012619', 12867.7300,
         '4b3b919bac414338aa1f979209c70f52fede225fc7f68e7348df407e223b18a5', 'A50004324', 'LITERAL', 'A50004324'),
        ('268855f6-3055-43ab-b42c-e91b01a9adaf', '9c6e370c-21bd-4f3c-b018-7c6e244896c4', '08012620', 4265.4000,
         '4b3b919bac414338aa1f979209c70f52fede225fc7f68e7348df407e223b18a5', 'A50004324', 'LITERAL', 'A50004324'),
        ('36365408-0b55-414d-adb3-a1e5223a5db2', '9c6e370c-21bd-4f3c-b018-7c6e244896c4', '08012621', 421.5100,
         '4b3b919bac414338aa1f979209c70f52fede225fc7f68e7348df407e223b18a5', 'A50004324', 'LITERAL', 'A50004324'),
        ('94515adb-4424-4352-b529-1d2b574051c4', '9c6e370c-21bd-4f3c-b018-7c6e244896c4', '08012622', 56.5000,
         '4b3b919bac414338aa1f979209c70f52fede225fc7f68e7348df407e223b18a5', 'A50004324', 'LITERAL', 'A50004324'),
        ('3555d64c-8f0c-4a6d-bfae-04a9afb67d93', 'd626dd32-7497-4704-9338-9caf4463f9bf', '08013055', 7546.3100,
         '15279d110b4f3c8cac4a83fb17dfb10710896e4421ba6bdb37593d333f78dd89', 'A50004324', 'LITERAL', 'A50004324'),
        ('ce50e74f-fadf-48dc-afd4-2c050793fe21', 'd626dd32-7497-4704-9338-9caf4463f9bf', '08013056', 3248.7600,
         '15279d110b4f3c8cac4a83fb17dfb10710896e4421ba6bdb37593d333f78dd89', 'A50004324', 'LITERAL', 'A50004324'),
        ('4eb4c511-cb12-4bf4-ae74-f7980df08e8b', 'd626dd32-7497-4704-9338-9caf4463f9bf', '08013057', 737.6100,
         '15279d110b4f3c8cac4a83fb17dfb10710896e4421ba6bdb37593d333f78dd89', 'A50004324', 'LITERAL', 'A50004324'),
        ('d211b1ed-4f37-4ca2-b3b1-720ff3a1bed4', 'd626dd32-7497-4704-9338-9caf4463f9bf', '08013058', 146.0600,
         '15279d110b4f3c8cac4a83fb17dfb10710896e4421ba6bdb37593d333f78dd89', 'A50004324', 'LITERAL', 'A50004324'),
        ('f5d60175-e997-41e3-99f6-19dcca72118e', 'cedb06d0-9e4e-40a7-8248-8707322e3f6a', '08013495', 14163.2500,
         '9ff0e5daa010cdd5a6115ecbbcdecd8128d099a224cb1153bd39dc5b84f026fb', 'A50004324', 'LITERAL', 'A50004324'),
        ('87b2b8e6-c177-4ac7-87f9-c81c0d3c37e0', 'cedb06d0-9e4e-40a7-8248-8707322e3f6a', '08013496', 4043.3800,
         '9ff0e5daa010cdd5a6115ecbbcdecd8128d099a224cb1153bd39dc5b84f026fb', 'A50004324', 'LITERAL', 'A50004324'),
        ('b0258a9a-346c-416d-93f5-0acd11e27a90', 'cedb06d0-9e4e-40a7-8248-8707322e3f6a', '08013497', 225.5600,
         '9ff0e5daa010cdd5a6115ecbbcdecd8128d099a224cb1153bd39dc5b84f026fb', 'A50004324', 'LITERAL', 'A50004324'),
        ('fdf8b813-c8f7-4f60-82f3-e880cdf1d7d3', 'cedb06d0-9e4e-40a7-8248-8707322e3f6a', '08013498', 49.6000,
         '9ff0e5daa010cdd5a6115ecbbcdecd8128d099a224cb1153bd39dc5b84f026fb', 'A50004324', 'LITERAL', 'A50004324'),
        ('e6c0fde8-9894-4bae-a94a-8beadbe184ac', '07cf4ae8-42f1-4c3a-a9ef-28b9fa728223', '08013907', 14331.0800,
         '9b2e6b8cf330cb2520abe5f474d888b861e515262ba1bcdaf131756bdc69e411', 'A50004324', 'LITERAL', 'A50004324'),
        ('7fa84a77-580f-47e9-96b0-e7921a2cb140', '07cf4ae8-42f1-4c3a-a9ef-28b9fa728223', '08013908', 3194.1800,
         '9b2e6b8cf330cb2520abe5f474d888b861e515262ba1bcdaf131756bdc69e411', 'A50004324', 'LITERAL', 'A50004324'),
        ('65b71670-cc9f-44a0-b65d-1fc45502c63c', '07cf4ae8-42f1-4c3a-a9ef-28b9fa728223', '08013909', 457.8600,
         '9b2e6b8cf330cb2520abe5f474d888b861e515262ba1bcdaf131756bdc69e411', 'A50004324', 'LITERAL', 'A50004324'),
        ('4689eb91-70e1-4068-a788-c6547d47b6b5', '07cf4ae8-42f1-4c3a-a9ef-28b9fa728223', '08013910', 65.8600,
         '9b2e6b8cf330cb2520abe5f474d888b861e515262ba1bcdaf131756bdc69e411', 'A50004324', 'LITERAL', 'A50004324'),
        ('b590380f-ca06-49af-8be5-89f2d334ddc6', 'ee494032-7acd-4977-a37b-a883fe4960fd', '1132029554', 66.7900,
         '51ae2e5c8e311d9fb19e95d42ea7f8c6873524d3e32a2034eabbb1e834be45dd', 'B30462451', 'LITERAL', 'B30462451'),
        ('14f7808e-cb2b-41fd-94fb-6eb82703de21', '0387e00a-e861-48f0-88ad-9236b92078e8', '5011640669', 448.0000,
         '742b36450bbe8d116fd92375a6b20d457043da53b73415672a4730629c832494', 'A61674347', 'LITERAL', 'ESA61674347'),
        ('0a9808ec-5c6a-4bde-bb0c-4513ca0961c9', 'fcbd0d02-2502-4fb9-ac6a-50fad6d62dcd', '5460017198', 177.7400,
         'c720e95ced67b726facf4ad54a07b5a90707bc08c227445b90bacea502e4a422', 'A80904576', 'DERIVADO', null);

    if (select count(*) from cf_53_objetivo) <> c_total then
        raise exception 'MIGRACION_53: la lista no tiene % facturas', c_total;
    end if;

    select count(*) into v_presentes from public.facturas x join cf_53_objetivo o on o.factura_id = x.id;
    if v_presentes = 0 then
        -- Como la 47: sin las facturas (bases de prueba) no hay nada que completar. En produccion, el preflight de
        -- desplegar_53.py exige las 95 y la postcondicion, que queden completadas.
        raise notice 'MIGRACION_53: ninguna de las 95 facturas existe, sin cambios';
        return;
    end if;
    select count(distinct h.factura_id) into v_aplicadas from public.historial_facturas h
      join cf_53_objetivo o on o.factura_id = h.factura_id where h.evento = c_evento;
    if v_aplicadas = c_total then
        raise notice 'MIGRACION_53: ya aplicada, sin cambios';
        return;
    end if;
    if v_aplicadas > 0 then
        raise exception 'MIGRACION_53: aplicada solo en parte (% de %)', v_aplicadas, c_total;
    end if;
    if v_presentes <> c_total then
        raise exception 'MIGRACION_53: faltan facturas (% de %)', v_presentes, c_total;
    end if;

    -- Primero, todas las comprobaciones; despues, las escrituras.
    for r in select * from cf_53_objetivo order by numero, factura_id loop
        select * into f from public.facturas where id = r.factura_id for update;
        if f.numero_factura is distinct from r.numero or f.farmacia <> 'PIO' or f.importe_total <> r.total
           or f.documento_id <> r.documento_id then
            raise exception 'MIGRACION_53: identidad distinta de la esperada en %', r.numero;
        end if;
        select d.archivo_hash into v_hash from public.documentos_facturas d where d.id = f.documento_id;
        if v_hash is distinct from r.archivo_hash then
            raise exception 'MIGRACION_53: SHA_NO_COINCIDE en %', r.numero;
        end if;
        if regexp_replace(upper(coalesce(f.proveedor_cif, '')), '[^A-Z0-9]', '', 'g') <> ''
           or f.provenance ? 'proveedor_cif_origen' then
            raise exception 'MIGRACION_53: CIF o marca ya presentes en %', r.numero;
        end if;
        v_nif := nullif(regexp_replace(upper(coalesce(f.datos_extraidos #>> '{proveedor,nif,valor}', '')),
                                       '[^A-Z0-9]', '', 'g'), '');
        if v_nif is distinct from r.nif_medido then
            raise exception 'MIGRACION_53: NIF leido distinto del medido en %', r.numero;
        end if;
        if r.origen = 'DERIVADO' then
            if v_nif is not null or r.numero <> '5460017198' or r.nif_esperado <> 'A80904576' then
                raise exception 'MIGRACION_53: DERIVADO no permitido en %', r.numero;
            end if;
        else
            -- Sin el prefijo ES solo si lo que queda es un CIF valido.
            if v_nif like 'ES%' then
                select (case when coalesce((substr(v_nif, 3))::text, '') ~ '^[ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]$' then (select case when substr((substr(v_nif, 3))::text, 1, 1) in ('N','P','Q','R','S','W') then substr((substr(v_nif, 3))::text, 9, 1) = substr('JABCDEFGHI', s.c + 1, 1) when substr((substr(v_nif, 3))::text, 1, 1) in ('A','B','E','H') then substr((substr(v_nif, 3))::text, 9, 1) = s.c::text else substr((substr(v_nif, 3))::text, 9, 1) in (s.c::text, substr('JABCDEFGHI', s.c + 1, 1)) end from (select ((10 - sum(case when i % 2 = 1 then (2 * substr((substr(v_nif, 3))::text, i + 1, 1)::int) / 10 + (2 * substr((substr(v_nif, 3))::text, i + 1, 1)::int) % 10 else substr((substr(v_nif, 3))::text, i + 1, 1)::int end) % 10) % 10)::int as c from generate_series(1, 7) as g(i)) s) else false end) into v_valido;
                if v_valido then
                    v_nif := substr(v_nif, 3);
                end if;
            end if;
            select (case when coalesce((v_nif)::text, '') ~ '^[ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]$' then (select case when substr((v_nif)::text, 1, 1) in ('N','P','Q','R','S','W') then substr((v_nif)::text, 9, 1) = substr('JABCDEFGHI', s.c + 1, 1) when substr((v_nif)::text, 1, 1) in ('A','B','E','H') then substr((v_nif)::text, 9, 1) = s.c::text else substr((v_nif)::text, 9, 1) in (s.c::text, substr('JABCDEFGHI', s.c + 1, 1)) end from (select ((10 - sum(case when i % 2 = 1 then (2 * substr((v_nif)::text, i + 1, 1)::int) / 10 + (2 * substr((v_nif)::text, i + 1, 1)::int) % 10 else substr((v_nif)::text, i + 1, 1)::int end) % 10) % 10)::int as c from generate_series(1, 7) as g(i)) s) else false end) into v_valido;
            if not coalesce(v_valido, false) or v_nif is distinct from r.nif_esperado then
                raise exception 'MIGRACION_53: NIF_NO_ESPERADO en %', r.numero;
            end if;
        end if;
    end loop;

    for r in select * from cf_53_objetivo order by numero, factura_id loop
        select * into f from public.facturas where id = r.factura_id;
        v_marca := jsonb_build_object(
            'origen', r.origen, 'migracion', 53, 'decision', c_decision,
            'regla', case when r.origen = 'LITERAL' then 'NIF_DE_LA_LECTURA_GUARDADA'
                          else 'CIF_DEL_PROVEEDOR_DECISION_PIO' end,
            'nif_leido', f.datos_extraidos #>> '{proveedor,nif,valor}',
            'prefijo_es_quitado', r.nif_medido is not null and r.nif_medido <> r.nif_esperado,
            'archivo_hash', r.archivo_hash);
        update public.facturas
           set proveedor_cif = r.nif_esperado,
               provenance = provenance || jsonb_build_object('proveedor_cif_origen', v_marca)
         where id = r.factura_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
        values (f.documento_id, r.factura_id, c_evento, 'MIGRACION', 'migracion_53',
            jsonb_build_object('proveedor_cif', f.proveedor_cif),
            jsonb_build_object('proveedor_cif', r.nif_esperado, 'origen', r.origen),
            v_marca || jsonb_build_object('aplicada_at', now()));
    end loop;
end
$cif53$;

commit;
