// Erfundene Mails: Nummern-Erkennung für den Buchhaltungs-Block (03.11.2026)
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8").split("\r\n").join("\n");
function grab(name) { const m = src.match(new RegExp("var " + name + " = (/.*/[a-z]*);")); return eval(m[1]); }
const NR_AUFTRAG = grab("NR_AUFTRAG"), NR_LOGIX = grab("NR_LOGIX"), NR_RECHNUNG = grab("NR_RECHNUNG"), BANK_WORT = grab("BANK_WORT"), IBAN_MUSTER = grab("IBAN_MUSTER");
const fn = src.match(/  function nummernFinden\(text\) \{([\s\S]*?)\n  \}\n/)[1];
const nummernFinden = new Function("NR_AUFTRAG", "NR_LOGIX", "NR_RECHNUNG", "text", fn).bind(null, NR_AUFTRAG, NR_LOGIX, NR_RECHNUNG);
const faelle = [
  ["Zahlungsavis: Rechnung 2605411 vom 30.10.2026, LA202603214", { auftraege: ["LA202603214"], rechnungen: ["2605411"] }],
  ["Betreff: Ihre Rechnung Nr. 57374 / Auftrag LF 202603486\nAnhang: LA-202603171.pdf", { auftraege: ["LF202603486", "LA202603171"], rechnungen: ["57374"] }],
  ["Invoice no. INV-2026-00458 for order A202600006, amount 1.450,00 EUR", { auftraege: ["A202600006"], rechnungen: ["INV-2026-00458"] }],
  ["Fattura n. 2026/118 del 28.10.2026, rif. LA202603181", { auftraege: ["LA202603181"], rechnungen: ["2026/118"] }],
  ["Bitte um Preis für 33 Paletten, 24.000 kg, Ladung 05.11.2026, Ref 4500123456", { auftraege: [], rechnungen: [] }],
  ["Telefon 0664 2612345, PLZ 26123 Oldenburg, Betrag 2.612.345,00", { auftraege: [], rechnungen: [] }],
  ["Unsere Rechnungsnummer 02605436 ist noch offen", { auftraege: [], rechnungen: ["2605436"] }],
];
let fehler = 0;
for (const [t, soll] of faelle) {
  const ist = nummernFinden(t);
  const ok = JSON.stringify(ist.auftraege.sort()) === JSON.stringify(soll.auftraege.sort()) && JSON.stringify(ist.rechnungen.sort()) === JSON.stringify(soll.rechnungen.sort());
  if (!ok) fehler++;
  console.log((ok ? "ok    " : "FEHLER") + " " + JSON.stringify(ist) + (ok ? "" : "  soll " + JSON.stringify(soll)));
}
const bank = ["Unsere neue Bankverbindung: IBAN AT61 1904 3002 3457 3201", "Please note our changed bank details", "Lieferung 24 t nach Mailand"];
bank.forEach((t, i) => { const b = BANK_WORT.test(t) || IBAN_MUSTER.test(t); const soll = i < 2; if (b !== soll) fehler++; console.log((b === soll ? "ok    " : "FEHLER") + " Bank " + b + " | " + t); });
console.log(fehler ? fehler + " FEHLER" : "alle ok");
process.exit(fehler ? 1 : 0);
