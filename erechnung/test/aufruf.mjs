import fs from "node:fs";
const pdf = fs.readFileSync(process.argv[2]).toString("base64");
for (let i = 0; i < 2; i++) {
  const t0 = Date.now();
  const r = await fetch("http://127.0.0.1:8000/", { method: "POST", headers: { Authorization: "Bearer test", apikey: "test", "Content-Type": "application/json", Origin: "https://logix-cockpit-dash.lovable.app" },
    body: JSON.stringify({ dateiname: process.argv[2].split("/").pop(), pdf_base64: pdf }) });
  const j = await r.json();
  console.log(`Aufruf ${i + 1}: HTTP ${r.status}, ${Date.now() - t0} ms, CORS: ${r.headers.get("access-control-allow-origin")}`);
  console.log({ ...j, pdf_base64: j.pdf_base64 ? `(${j.pdf_base64.length} Zeichen)` : null, fehler_vorher: j.fehler_vorher?.map((f) => f.regel), fehler_nachher: j.fehler_nachher?.map((f) => f.regel), aenderungen: j.aenderungen?.map((a) => a.art) });
  if (j.pdf_base64 && process.argv[3]) fs.writeFileSync(process.argv[3], Buffer.from(j.pdf_base64, "base64"));
}
