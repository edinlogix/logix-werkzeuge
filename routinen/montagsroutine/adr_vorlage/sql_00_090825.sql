with b(nr) as (select unnest(array[2021,2031,2033,2045,21067,21077,21107,21172,21177,21185,21216,21227,21337,21360,21364,21377,21399,21430,21454,21532,21577,21588,21614,21622,21642,21658,21695,21748,21768,21814,21840,21846,21878,21888,21932,21933,21951,21961,21962,21964,21981,21990,22055,22060,22075,22085,22091,22094,22104,22236,22249]))
select count(*) n,
  count(*) filter (where exists (select 1 from logix.kunden_limits k where k.stand='2026-11-02' and k.kundennr=b.nr)) in_mgmt,
  count(*) filter (where exists (select 1 from logix.v_rv_limits_aktuell v join logix.rv_zuordnung z on z.rv_schluessel = logix.f_rv_schluessel(v.risiko_nr, v.kundenname, v.ort) where z.kunden_nr=b.nr)) mit_rv_limit,
  count(*) filter (where exists (select 1 from logix.rv_antraege r where r.kunden_nr=b.nr and r.status='abgelehnt')) rv_abgelehnt,
  count(*) filter (where exists (select 1 from logix.auftraege a join logix.adressstamm s on s.kunden_nr=b.nr where a.kunde ilike split_part(s.name1,' ',1)||'%' and a.ladedatum > '2026-08-01')) touren_seit_aug,
  count(*) filter (where exists (select 1 from logix.adressstamm s where s.kunden_nr=b.nr and s.benutzerliste is not null)) mit_benutzerliste,
  string_agg(distinct (select coalesce(s.benutzerliste,'-') from logix.adressstamm s where s.kunden_nr=b.nr limit 1), ' | ') benutzerlisten
from b;