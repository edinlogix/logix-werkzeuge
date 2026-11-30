// Kleine Testdatei: gleiche XML wie die echte Rechnung, sichtbarer Text mit den beiden UIDs, ohne Logo
import fs from "node:fs"; import { PDFDocument, StandardFonts, AFRelationship } from "pdf-lib";
const xml = fs.readFileSync("test/factur-x_202605643.xml");
const d = await PDFDocument.create(); const p = d.addPage([595, 842]); const f = await d.embedFont(StandardFonts.Helvetica);
const zeilen = ["Rechnung (Testdatei Claude, 12.11.2026)", "Belegnummer 202605643", "Unsere USt.-ID: ATU82353212", "Ihre USt.-ID: DE456618665", "Uebergang der Steuerschuld auf den Leistungsempfaenger (Reverse Charge)"];
zeilen.forEach((z, i) => p.drawText(z, { x: 50, y: 780 - i * 20, size: 11, font: f }));
await d.attach(xml, "factur-x.xml", { mimeType: "text/xml", afRelationship: AFRelationship.Alternative });
const b = await d.save(); fs.writeFileSync("test/fixture.pdf", b);
fs.writeFileSync("test/fixture.b64", Buffer.from(b).toString("base64"));
console.log("fixture.pdf", b.length, "Bytes, base64", Buffer.from(b).toString("base64").length);
