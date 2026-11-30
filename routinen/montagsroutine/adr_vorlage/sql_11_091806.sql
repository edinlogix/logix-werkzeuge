begin;
select set_config('request.jwt.claims','{"email":"claude"}',true);
create temp table paar on commit drop as
with d as (select unternehmer_nr from logix.adressstamm where unternehmer_nr is not null group by 1 having count(*) > 1),
r as (select a.id, a.unternehmer_nr, row_number() over (partition by a.unternehmer_nr order by a.imported_at desc, (a.kunden_nr is not null) desc, a.id) rn from logix.adressstamm a join d using (unternehmer_nr))
select w.unternehmer_nr, k.id keep_id, w.id weg_id from r w join r k on k.unternehmer_nr = w.unternehmer_nr and k.rn = 1 where w.rn > 1;
do $$ begin
  if (select count(*) from paar) <> 30 or (select count(distinct unternehmer_nr) from paar) <> 30
     or (select array_agg(weg_id order by weg_id) from paar) <> array[4451,4809,5195,5294,5305,5330,5421,5521,5656,5762,5920,5929,6014,6025,6146,6167,6189,6206,6240,13937,13940,13958,13967,14038,14053,14054,14183,14331,14611,14759]::bigint[]
     or exists (select 1 from paar p join logix.adressstamm w on w.id = p.weg_id where w.kunden_nr is not null or w.sperrgrund is not null or w.cmr_ablauf is not null or coalesce(w.ist_ladestelle,false) or w.tl_status_untern = 'gesperrt')
  then raise exception 'Paare passen nicht zur Sicherung'; end if;
end $$;
-- fehlende Kontaktdaten aus der alten Zeile übernehmen
update logix.adressstamm k set
  telefon = case when coalesce(k.telefon,'') in ('','00') and coalesce(w.telefon,'') not in ('','00') then w.telefon else k.telefon end,
  email = coalesce(k.email, w.email),
  zahlungskondition_kunde = coalesce(k.zahlungskondition_kunde, w.zahlungskondition_kunde)
from paar p join logix.adressstamm w on w.id = p.weg_id
where k.id = p.keep_id
  and ((coalesce(k.telefon,'') in ('','00') and coalesce(w.telefon,'') not in ('','00')) or (k.email is null and w.email is not null) or (k.zahlungskondition_kunde is null and w.zahlungskondition_kunde is not null));
delete from logix.adressstamm a using paar p where a.id = p.weg_id;
commit;
select (select count(*) from (select unternehmer_nr from logix.adressstamm where unternehmer_nr is not null group by 1 having count(*) > 1) x) dup_untern,
       (select count(*) from (select kunden_nr from logix.adressstamm where kunden_nr is not null group by 1 having count(*) > 1) x) dup_kunden,
       (select count(*) from logix.adressstamm where tl_status_untern='aktiv') fraechter_aktiv, (select count(*) from logix.adressstamm where tl_status_untern='gesperrt') fraechter_gesperrt,
       (select count(*) from logix.adressstamm where tl_status_kunde='aktiv') kunden_aktiv, (select count(*) from logix.adressstamm) gesamt;