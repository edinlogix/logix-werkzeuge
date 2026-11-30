begin;
select set_config('request.jwt.claims','{"email":"claude"}',true);
with s as (select distinct on (payload->>'matchcode') payload->>'matchcode' matchcode, payload->>'name1' name1, payload->>'name2' name2, payload->>'strasse' strasse, payload->>'lkz' lkz, payload->>'plz' plz, payload->>'ort' ort, payload->>'telefon' telefon, payload->>'email' email
  from public.import_staging_adr where payload->>'kunden_nr' is null and payload->>'unternehmer_nr' is null and payload->>'matchcode' is not null order by payload->>'matchcode', id),
ziel as (select distinct on (s.matchcode) s.matchcode, a.id from s join logix.adressstamm a on a.matchcode=s.matchcode and a.kunden_nr is null and a.unternehmer_nr is null order by s.matchcode, a.id),
upd as (update logix.adressstamm a set name1=s.name1, name2=s.name2, strasse=s.strasse, lkz=s.lkz, plz=s.plz, ort=s.ort, telefon=coalesce(s.telefon,a.telefon), email=coalesce(s.email,a.email), ist_ladestelle=true, tl_status=null, imported_at=now()
  from s join ziel z on z.matchcode=s.matchcode where a.id=z.id returning a.id),
ins as (insert into logix.adressstamm (matchcode, name1, name2, strasse, lkz, plz, ort, telefon, email, ist_ladestelle, imported_at)
  select s.matchcode, s.name1, s.name2, s.strasse, s.lkz, s.plz, s.ort, s.telefon, s.email, true, now() from s
  where not exists (select 1 from logix.adressstamm a where a.matchcode=s.matchcode and a.kunden_nr is null and a.unternehmer_nr is null) returning id),
weg as (update logix.adressstamm a set tl_status='nicht im TL-Ladestellenexport 02.11.2026'
  where a.kunden_nr is null and a.unternehmer_nr is null and a.tl_status is null and not exists (select 1 from s where s.matchcode=a.matchcode) returning a.id),
clr as (delete from public.import_staging_adr returning 1)
select (select count(*) from s) liste, (select count(*) from upd) aktualisiert, (select count(*) from ins) neu, (select count(*) from weg) nicht_mehr_in_liste, (select count(*) from clr) staging_geleert,
 (select count(*) from logix.adressstamm) stamm_gesamt;
commit;
select (select count(*) from logix.adressstamm where tl_status_kunde='aktiv') kunden_aktiv, (select count(*) from logix.adressstamm where tl_status_kunde='gesperrt') kunden_gesperrt,
       (select count(*) from logix.adressstamm where tl_status_untern='aktiv') fraechter_aktiv, (select count(*) from logix.adressstamm where tl_status_untern='gesperrt') fraechter_gesperrt,
       (select count(*) from logix.adressstamm where ist_ladestelle) ladestellen, (select count(*) from logix.adressstamm) gesamt, (select count(*) from public.import_staging_adr) staging;