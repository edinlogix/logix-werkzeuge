import fs from "node:fs";
import * as PDFLib from "pdf-lib";
import { DOMParser, XMLSerializer } from "@xmldom/xmldom";
import SaxonJS from "saxon-js";
import { extractText } from "unpdf";
import { erstelleKern } from "../funktion/kern.js";

const sef = JSON.parse(fs.readFileSync("regeln/en16931-cii.sef.json", "utf8"));
const textAusPdf = async (b) => { const r = await extractText(new Uint8Array(b), { mergePages: true }); return Array.isArray(r.text) ? r.text.join("\n") : r.text; };
const kern = erstelleKern({ PDFLib, DOMParser, XMLSerializer, SaxonJS, sef, textAusPdf });

const ein = process.argv[2], aus = process.argv[3];
const t0 = Date.now(); const c0 = process.cpuUsage();
const r = await kern.pruefen({ pdf: fs.readFileSync(ein), kundenUid: process.argv[4] });
const c = process.cpuUsage(c0);
console.log("Ergebnis:", r.ergebnis, "|", Date.now() - t0, "ms Wand,", Math.round((c.user + c.system) / 1000), "ms CPU");
console.log("Kopf:", r.kopf);
console.log("Fehler vorher:", (r.fehler_vorher || []).map((f) => `${f.regel}/${f.stufe}`));
console.log("Änderungen:", (r.aenderungen || []).map((a) => a.text));
console.log("Fehler nachher:", (r.fehler_nachher || []).map((f) => `${f.regel}/${f.stufe}: ${f.text.slice(0, 120)}`));
console.log("Offen:", r.offen, "| Kunden-UID fehlt:", r.kunden_uid_fehlt);
if (r.pdf) { fs.writeFileSync(aus, r.pdf); fs.writeFileSync(aus + ".xml", r.xml); console.log("geschrieben:", aus, r.pdf.length, "Bytes"); }
