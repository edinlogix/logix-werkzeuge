select column_name from information_schema.columns where table_schema='logix' and table_name='adressstamm' and (column_name ilike '%angelegt%' or column_name ilike '%created%' or column_name ilike '%erst%');
select count(*) paare, min(lo) min_id_klein, max(lo) max_id_klein, min(hi) min_id_gross, max(hi) max_id_gross,
  count(*) filter (where k_lo is not null and k_hi is null) kunde_plus_fraechter
from (select unternehmer_nr, min(id) lo, max(id) hi, max(kunden_nr) filter (where id = (select min(id) from logix.adressstamm b where b.unternehmer_nr = a.unternehmer_nr)) k_lo,
             max(kunden_nr) filter (where id = (select max(id) from logix.adressstamm b where b.unternehmer_nr = a.unternehmer_nr)) k_hi
      from logix.adressstamm a where unternehmer_nr is not null group by unternehmer_nr having count(*) > 1) x;
select max(id) from logix.adressstamm;