with d as (select unternehmer_nr from logix.adressstamm where unternehmer_nr is not null group by 1 having count(*) > 1),
r as (select a.*, row_number() over (partition by a.unternehmer_nr order by a.imported_at desc, (a.kunden_nr is not null) desc, a.id) rn from logix.adressstamm a join d using (unternehmer_nr))
select
  count(distinct unternehmer_nr) nummern, count(*) zeilen,
  count(*) filter (where rn = 1 and imported_at::date = '2026-11-02') behalten_heute,
  count(*) filter (where rn > 1 and imported_at::date = '2026-11-02') weg_aber_heute,
  count(*) filter (where rn > 1 and kunden_nr is not null) weg_mit_kunden_nr,
  count(*) filter (where rn = 1 and kunden_nr is null) behalten_ohne_kunden_nr,
  count(*) filter (where rn > 1 and (tl_status_untern = 'gesperrt' or tl_status_kunde = 'gesperrt' or sperrgrund is not null)) weg_mit_sperre,
  count(*) filter (where rn > 1 and cmr_ablauf is not null) weg_mit_cmr,
  count(*) filter (where rn > 1 and ist_ladestelle) weg_ladestelle,
  count(*) filter (where rn > 1 and exists (select 1 from r r1 where r1.unternehmer_nr = r.unternehmer_nr and r1.rn = 1 and r1.name1 is distinct from r.name1)) name_abweichend,
  string_agg(case when rn > 1 and exists (select 1 from r r1 where r1.unternehmer_nr = r.unternehmer_nr and r1.rn = 1 and r1.name1 is distinct from r.name1) then r.unternehmer_nr||': '||left(r.name1,30)||' <> '||(select left(r1.name1,30) from r r1 where r1.unternehmer_nr = r.unternehmer_nr and r1.rn = 1) end, ' | ') namen
from r;