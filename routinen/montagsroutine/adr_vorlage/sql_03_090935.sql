begin;
select set_config('request.jwt.claims','{"email":"claude"}',true);
create temp table t_rep(art text, n text, info text) on commit drop;
with s as (select (payload->>'kunden_nr')::int kunden_nr, (payload->>'unternehmer_nr')::int unternehmer_nr, payload->>'name1' name1, payload->>'lkz' lkz, payload->>'ort' ort, payload->>'email' email, payload->>'zahlungskondition_unternehmer' zu from public.import_staging_adr)
insert into t_rep
select 'staging', count(*)::text, null from s
union all select 'neu_im_stamm', count(*)::text, string_agg(s.name1||' #'||s.unternehmer_nr||' ('||coalesce(s.lkz,'?')||')', '; ' order by s.name1) from s where not exists (select 1 from logix.adressstamm a where a.unternehmer_nr=s.unternehmer_nr)
union all select 'in_liste_aber_gesperrt', count(*)::text, string_agg(s.name1, '; ') from s join logix.adressstamm a on a.unternehmer_nr=s.unternehmer_nr where a.tl_status_untern='gesperrt'
union all select 'aktiv_im_stamm_nicht_in_liste', count(*)::text, string_agg(a.name1||' #'||a.unternehmer_nr, '; ' order by a.name1) from logix.adressstamm a where a.tl_status_untern='aktiv' and not exists (select 1 from s where s.unternehmer_nr=a.unternehmer_nr)
union all select 'zahlungsziel_echt_geaendert', count(*)::text, string_agg(a.name1||': '||coalesce(a.zahlungskondition_untern,'-')||' -> '||coalesce(s.zu,'-'), '; ') from s join logix.adressstamm a on a.unternehmer_nr=s.unternehmer_nr where s.zu is distinct from a.zahlungskondition_untern and replace(coalesce(s.zu,''),' Ende Monat','') <> coalesce(a.zahlungskondition_untern,'');
with s as (select (payload->>'kunden_nr')::int kunden_nr, (payload->>'unternehmer_nr')::int unternehmer_nr, payload->>'matchcode' matchcode, payload->>'name1' name1, payload->>'name2' name2, payload->>'strasse' strasse, payload->>'lkz' lkz, payload->>'plz' plz, payload->>'ort' ort, payload->>'telefon' telefon, payload->>'email' email, payload->>'zahlungskondition_kunde' zk, payload->>'zahlungskondition_unternehmer' zu from public.import_staging_adr),
ziel as (
  select distinct on (s.unternehmer_nr) s.unternehmer_nr, a.id
  from s join logix.adressstamm a on a.unternehmer_nr=s.unternehmer_nr
  order by s.unternehmer_nr, (a.kunden_nr is not distinct from s.kunden_nr) desc, (a.matchcode=s.matchcode) desc, a.id),
upd as (
  update logix.adressstamm a set matchcode=s.matchcode, name1=s.name1, name2=s.name2, strasse=s.strasse, lkz=s.lkz, plz=s.plz, ort=s.ort,
    kunden_nr=coalesce(s.kunden_nr, a.kunden_nr), telefon=coalesce(s.telefon, a.telefon), email=coalesce(s.email, a.email),
    zahlungskondition_untern=s.zu, zahlungskondition_kunde=coalesce(s.zk, a.zahlungskondition_kunde),
    tl_status_untern=case when a.tl_status_untern='gesperrt' then 'gesperrt' else 'aktiv' end, imported_at=now()
  from s join ziel z on z.unternehmer_nr=s.unternehmer_nr where a.id=z.id returning a.unternehmer_nr),
ins as (
  insert into logix.adressstamm (kunden_nr, unternehmer_nr, matchcode, name1, name2, strasse, lkz, plz, ort, telefon, email, zahlungskondition_kunde, zahlungskondition_untern, tl_status_untern, imported_at)
  select s.kunden_nr, s.unternehmer_nr, s.matchcode, s.name1, s.name2, s.strasse, s.lkz, s.plz, s.ort, s.telefon, s.email, s.zk, s.zu, 'aktiv', now()
  from s where not exists (select 1 from logix.adressstamm a where a.unternehmer_nr=s.unternehmer_nr) returning unternehmer_nr),
weg as (
  update logix.adressstamm a set tl_status_untern=null, tl_status='nicht im TL-Fraechterexport 02.11.2026'
  where a.tl_status_untern='aktiv' and not exists (select 1 from s where s.unternehmer_nr=a.unternehmer_nr) returning a.unternehmer_nr),
clr as (delete from public.import_staging_adr returning 1)
insert into t_rep select 'ERGEBNIS', 'aktualisiert '||(select count(*) from upd)||', neu '||(select count(*) from ins)||', abgemeldet '||(select count(*) from weg)||', staging geleert '||(select count(*) from clr), null;
-- Sperrlisten
create temp table kg on commit drop as select unnest(array[2006,2014,2025,2032,2041,2046,2075,2102,20800,20900,21015,21040,21060,21071,21072,21078,21089,21100,21104,21110,21111,21121,21128,21130,21149,21163,21164,21167,21175,21178,21194,21200,21205,21223,21250,21280,21299,21340,21348,21376,21386,21394,21411,21422,21437,21438,21447,21450,21453,21458,21459,21489,21512,21514,21581,21626,21637,21693,21725,21771,21803,21826,21830,21831,21891,21901,21989,21998,22006,22007,22032,22042,22097,22235]) as nr;
create temp table fg on commit drop as select unnest(array[3086,32077,32581,32593,32595,32627,32631,32636,32670,32771,32796,32937,33000,33030,33224,33397,33500,33542,33564,33604,33622,33638,33734,33844,33861,33912,34173]) as nr;
insert into t_rep select 'kunden_neu_gesperrt', count(*)::text, string_agg(a.name1||' #'||a.kunden_nr, '; ') from logix.adressstamm a join kg on kg.nr=a.kunden_nr where a.tl_status_kunde is distinct from 'gesperrt';
insert into t_rep select 'kunden_entsperrt', count(*)::text, string_agg(a.name1||' #'||a.kunden_nr, '; ') from logix.adressstamm a where a.tl_status_kunde='gesperrt' and a.kunden_nr not in (select nr from kg);
insert into t_rep select 'kunden_sperre_ohne_stamm', count(*)::text, string_agg(kg.nr::text, ',') from kg where not exists (select 1 from logix.adressstamm a where a.kunden_nr=kg.nr);
insert into t_rep select 'fraechter_neu_gesperrt', count(*)::text, string_agg(a.name1||' #'||a.unternehmer_nr, '; ') from logix.adressstamm a join fg on fg.nr=a.unternehmer_nr where a.tl_status_untern is distinct from 'gesperrt';
insert into t_rep select 'fraechter_entsperrt', count(*)::text, string_agg(a.name1||' #'||a.unternehmer_nr, '; ') from logix.adressstamm a where a.tl_status_untern='gesperrt' and a.unternehmer_nr not in (select nr from fg);
update logix.adressstamm a set tl_status_kunde='gesperrt', sperrgrund=coalesce(a.sperrgrund, 'TL-Sperrliste Kunden 02.11.2026') where a.kunden_nr in (select nr from kg) and a.tl_status_kunde is distinct from 'gesperrt';
update logix.adressstamm a set tl_status_kunde='aktiv', sperrgrund=null where a.tl_status_kunde='gesperrt' and a.kunden_nr not in (select nr from kg);
update logix.adressstamm a set tl_status_untern='gesperrt', sperrgrund=coalesce(a.sperrgrund, 'TL-Sperrliste Frächter 02.11.2026') where a.unternehmer_nr in (select nr from fg) and a.tl_status_untern is distinct from 'gesperrt';
update logix.adressstamm a set tl_status_untern='aktiv' where a.tl_status_untern='gesperrt' and a.unternehmer_nr not in (select nr from fg);
insert into t_rep select 'STAND', 'Kunden gesperrt '||(select count(*) from logix.adressstamm where tl_status_kunde='gesperrt')||', Frächter gesperrt '||(select count(*) from logix.adressstamm where tl_status_untern='gesperrt'), null;
select art, n, left(info, 2500) info from t_rep;
commit;