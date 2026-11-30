with z as (
  select distinct on (kunden_nr) kunden_nr, zahlungskondition_kunde from logix.adressstamm where kunden_nr is not null order by kunden_nr, imported_at desc),
rv as (select distinct kunden_nr from logix.rv_zuordnung),
p as (
  select o.konto, o.kontoname, o.datum, o.beleg, o.soll - o.haben offen,
         coalesce((regexp_match(z.zahlungskondition_kunde, '(\d+)\s*T'))[1]::int, 30) ziel,
         (o.konto in (select kunden_nr from rv)) mit_limit
  from logix.offene_posten o left join z on z.kunden_nr = o.konto
  where o.stand = 'Oktober 2026 (02.11.)' and o.typ = 'debitor' and o.soll > 0 and o.kontoname not ilike '%froneri%')
select case when (datum + ziel + interval '3 months')::date < date '2026-11-02' then '1_abgelaufen'
            when (datum + ziel + interval '3 months')::date <= date '2026-12-02' then '2_bis_02.12.' else '3_spaeter' end grp,
       mit_limit, count(*) posten, count(distinct konto) kunden, round(sum(offen)) summe,
       string_agg(distinct left(kontoname,28)||' '||to_char((datum + ziel + interval '3 months')::date,'DD.MM.')||' '||round(offen), ' | ') filter (where (datum + ziel + interval '3 months')::date between date '2026-11-02' and date '2026-12-02' and mit_limit) naechste
from p where (datum + ziel + interval '3 months')::date <= date '2026-12-02'
group by 1,2 order by 1,2;