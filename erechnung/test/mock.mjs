// Ersatz fuer die Datenbank-Funktionen, nur fuer den lokalen Test
import http from "node:http"; import fs from "node:fs";
const regeln = fs.readFileSync("regeln/en16931-cii.sef.json.gz.b64", "utf8");
http.createServer((req, res) => {
  let body = ""; req.on("data", (c) => (body += c)); req.on("end", () => {
    const fn = req.url.split("/").pop(); res.setHeader("Content-Type", "application/json");
    if (fn === "f_erechnung_start") return res.end(JSON.stringify({ ok: true }));
    if (fn === "f_erechnung_regeln") return res.end(JSON.stringify({ version: "EN16931-CII 1.3.17", inhalt: regeln }));
    if (fn === "f_erechnung_protokoll") { console.log("PROTOKOLL", body); return res.end("null"); }
    res.statusCode = 404; res.end("{}");
  });
}).listen(8799, () => console.log("mock 8799"));
