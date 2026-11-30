const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const m = src.match(/export function schwaerzen\(text: string\): string \{([\s\S]*?)\n\}\n/);
const schwaerzen = new Function("text", m[1]);
const t = `Betreff: Anfrage FTL D-86473 Ziemetshausen nach I-20100 Milano
Bitte um Preis für 33 Paletten, 24.000 kg, Ladung KW 46.
Entladung: Via Roma 12, 20100 Milano
Mit freundlichen Grüßen
Max Muster | Logistik
Tel. 08284 99887-12 | Mobil: +49 171 2345678 | max.muster@kunde-gmbh.de
IBAN: DE89 3704 0044 0532 0130 00 BIC: COBADEFFXXX
Bankverbindung Sparkasse
Kontonummer 1234567
Ref DE89370400440532013000 und PL 21-400 Łuków, 0043 5372 21907`;
console.log(schwaerzen(t));
