begin;
select set_config('request.jwt.claims','{"email":"claude"}',true);
create temp table t_rep(art text, n text, info text) on commit drop;
with s as (select (payload->>'kunden_nr')::int kunden_nr, (payload->>'unternehmer_nr')::int unternehmer_nr, payload->>'name1' name1, payload->>'lkz' lkz, payload->>'ort' ort, payload->>'email' email, payload->>'zahlungskondition_kunde' zk from public.import_staging_adr)
insert into t_rep
select 'staging' art, count(*)::text n, null::text info from s
union all select 'neu_im_stamm', count(*)::text, string_agg(s.name1||' #'||s.kunden_nr||' ('||coalesce(s.lkz,'?')||' '||coalesce(s.ort,'')||')', '; ' order by s.name1) from s where not exists (select 1 from logix.adressstamm a where a.kunden_nr=s.kunden_nr)
union all select 'in_liste_aber_gesperrt_markiert', count(*)::text, string_agg(s.name1, '; ') from s join logix.adressstamm a on a.kunden_nr=s.kunden_nr where a.tl_status_kunde='gesperrt'
union all select 'aktiv_im_stamm_nicht_in_liste', count(*)::text, string_agg(a.name1||' #'||a.kunden_nr, '; ' order by a.name1) from logix.adressstamm a where a.tl_status_kunde='aktiv' and not exists (select 1 from s where s.kunden_nr=a.kunden_nr)
union all select 'zahlungsziel_geaendert', count(*)::text, string_agg(a.name1||': '||coalesce(a.zahlungskondition_kunde,'-')||' -> '||coalesce(s.zk,'-'), '; ') from s join logix.adressstamm a on a.kunden_nr=s.kunden_nr where s.zk is distinct from a.zahlungskondition_kunde;
with s as (select (payload->>'kunden_nr')::int kunden_nr, (payload->>'unternehmer_nr')::int unternehmer_nr, payload->>'matchcode' matchcode, payload->>'name1' name1, payload->>'name2' name2, payload->>'strasse' strasse, payload->>'lkz' lkz, payload->>'plz' plz, payload->>'ort' ort, payload->>'telefon' telefon, payload->>'email' email, payload->>'zahlungskondition_kunde' zk, payload->>'zahlungskondition_unternehmer' zu from public.import_staging_adr),
ziel as (
  select distinct on (s.kunden_nr) s.kunden_nr, a.id
  from s join logix.adressstamm a on a.kunden_nr=s.kunden_nr
  order by s.kunden_nr, (a.unternehmer_nr is not distinct from s.unternehmer_nr) desc, (a.matchcode=s.matchcode) desc, a.id),
upd as (
  update logix.adressstamm a set matchcode=s.matchcode, name1=s.name1, name2=s.name2, strasse=s.strasse, lkz=s.lkz, plz=s.plz, ort=s.ort,
    unternehmer_nr=coalesce(s.unternehmer_nr, a.unternehmer_nr), telefon=coalesce(s.telefon, a.telefon), email=coalesce(s.email, a.email),
    zahlungskondition_kunde=s.zk, zahlungskondition_untern=coalesce(s.zu, a.zahlungskondition_untern),
    tl_status_kunde=case when a.tl_status_kunde='gesperrt' then 'gesperrt' else 'aktiv' end, imported_at=now()
  from s join ziel z on z.kunden_nr=s.kunden_nr where a.id=z.id returning a.kunden_nr),
ins as (
  insert into logix.adressstamm (kunden_nr, unternehmer_nr, matchcode, name1, name2, strasse, lkz, plz, ort, telefon, email, zahlungskondition_kunde, zahlungskondition_untern, tl_status_kunde, kundentyp, imported_at)
  select s.kunden_nr, s.unternehmer_nr, s.matchcode, s.name1, s.name2, s.strasse, s.lkz, s.plz, s.ort, s.telefon, s.email, s.zk, s.zu, 'aktiv',
         case when s.name1 ~* '(sped|logist|transp|cargo|freight|expedit|trans |relocation|forward)' then 'spedition' else 'verlader' end, now()
  from s where not exists (select 1 from logix.adressstamm a where a.kunden_nr=s.kunden_nr) returning kunden_nr),
weg as (
  update logix.adressstamm a set tl_status_kunde=null, tl_status='nicht im TL-Kundenexport 02.11.2026'
  where a.tl_status_kunde='aktiv' and not exists (select 1 from s where s.kunden_nr=a.kunden_nr) returning a.kunden_nr),
clr as (delete from public.import_staging_adr returning 1)
insert into t_rep select 'ERGEBNIS', 'aktualisiert '||(select count(*) from upd)||', neu '||(select count(*) from ins)||', abgemeldet '||(select count(*) from weg)||', staging geleert '||(select count(*) from clr), null;
select art, n, left(info, 2500) info from t_rep;
commit;