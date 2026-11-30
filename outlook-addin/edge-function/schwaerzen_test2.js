// Erfundene Testmails (keine echten Personen) für das Schwärzen vor dem KI-Versand, 03.11.2026
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const m = src.match(/export function schwaerzen\(text: string\): string \{([\s\S]*?)\n\}\n/);
const schwaerzen = new Function("text", m[1]);
const faelle = [
  // [Text, muss weg, muss bleiben]
  ["Max Beispiel | Disposition\nT 05372 21907-20 | M 0664 1234567 | F 05372 21907-99", ["05372", "0664", "1234567"], ["Max Beispiel"]],
  ["T: +43 5372 21907 20 | M: | F: +43 5372 21907 99", ["5372 21907"], []],
  ["Fon 08284/998877\nMobil: 0171 2345678\nTelefax 08284 998878", ["998877", "2345678", "998878"], []],
  ["Bitte rufen Sie mich an: 0664/1234567 oder 05372 21907-20.", ["1234567", "21907"], ["Bitte rufen Sie mich an"]],
  ["Tel. (089) 123456\nhandy 0049 171 2345678", ["123456", "2345678"], []],
  // darf nicht geschwärzt werden: PLZ, Mengen, Daten, Preise
  ["Ladestelle: D-01561 Lampertswalde\nEntladung: 04668 Mutzschen, PL 00-950 Warszawa", [], ["01561", "04668", "00-950", "Lampertswalde"]],
  ["33 Paletten, 24.000 kg, Ladung 05.11.2026, KW 46, Termin 08:00 Uhr", [], ["24.000", "05.11.2026", "08:00"]],
  ["Preis bitte für 13,6 Ldm, Ref 2026-0458, Auftrag 4500123456", [], ["13,6", "2026-0458", "4500123456"]],
  ["Relation AT 6020 Innsbruck → IT 20100 Milano, 1 x FTL", [], ["6020", "20100"]],
  ["IBAN: AT61 1904 3002 3457 3201\nKonto 1234567 BLZ 20111\nZahlbar an DE89 3704 0044 0532 0130 00", ["AT61", "3457", "1234567", "DE89"], ["Zahlbar an"]],
  ["Kontakt: anna.muster@beispiel-logistik.de", ["anna.muster"], ["Kontakt"]],
  // Fälle des KI Labors vom 03.11.2026 (erfunden)
  ["Mob. +43 664 1234567", ["1234567"], []],
  ["Tel.: 05372/62150-0", ["62150"], []],
  ["Handy 0676-1234567", ["1234567"], []],
  ["Durchwahl 0512 589 33 21", ["589 33"], []],
  ["24 t, 13,6 m, 33 Paletten", [], ["24 t", "13,6 m"]],
  ["I-00100 Roma, F-06200 Nice", [], ["00100", "06200"]],
  ["01561 Thiendorf 120 kg", [], ["01561", "120 kg"]],
  ["Ref. 2026-110345 / KW 46", [], ["2026-110345", "KW 46"]],
  // kurze Kennwörter t, m, f dürfen Termine nicht schwärzen
  ["Ladung: 24 t 05.11.2026 ab 08:00", [], ["24 t 05.11.2026", "08:00"]],
  ["Plane 13,6 m 2026-11-12 Abholung", [], ["13,6 m 2026-11-12"]],
  ["Termin f. 05.11.2026", [], ["05.11.2026"]],
  ["Tel. 05.11.2026 bitte bestätigen", [], ["05.11.2026"]],
  ["Lieferung 24 T 0815 4711", [], ["24 T"]],
  ["Disposition\nT 0512 589332 | M 0664 9876543 | F 0512 589333", ["589332", "9876543", "589333"], ["Disposition"]],
];
let fehler = 0;
for (const [t, weg, bleibt] of faelle) {
  const r = schwaerzen(t);
  const falschDa = weg.filter((x) => r.includes(x));
  const falschWeg = bleibt.filter((x) => !r.includes(x));
  const ok = !falschDa.length && !falschWeg.length;
  if (!ok) fehler++;
  console.log((ok ? "ok    " : "FEHLER") + " " + JSON.stringify(r) + (ok ? "" : "  noch da: " + falschDa + " | fehlt: " + falschWeg));
}
console.log(fehler ? fehler + " FEHLER" : "alle ok");
process.exit(fehler ? 1 : 0);
