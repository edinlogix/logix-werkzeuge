// Nur fuer den Oberflaechentest: liefert die Testrechnung an die Cockpit-Vorschau (nur 127.0.0.1, beendet sich nach 10 Minuten)
import http from "node:http"; import fs from "node:fs";
const s = http.createServer((req, res) => {
  res.setHeader("Access-Control-Allow-Origin", req.headers.origin || "*");
  res.setHeader("Access-Control-Allow-Private-Network", "true");
  res.setHeader("Access-Control-Allow-Methods", "GET, OPTIONS");
  if (req.method === "OPTIONS") { res.statusCode = 204; return res.end(); }
  if (req.url === "/rechnung.pdf") { res.setHeader("Content-Type", "application/pdf"); return res.end(fs.readFileSync("test/Rechnung_202605643.pdf")); }
  if (req.url === "/kein.pdf") { res.setHeader("Content-Type", "application/pdf"); return res.end(fs.readFileSync("test/ohne_xml.pdf")); }
  res.statusCode = 404; res.end();
});
s.listen(8787, "127.0.0.1", () => console.log("bereit"));
setTimeout(() => process.exit(0), 600000);
