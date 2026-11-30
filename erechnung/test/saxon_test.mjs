import SaxonJS from "saxon-js";
import fs from "node:fs";
const sef = JSON.parse(fs.readFileSync("regeln/en16931-cii.sef.json", "utf8"));
const xml = fs.readFileSync(process.argv[2], "utf8");
for (let i = 0; i < 3; i++) {
  const t0 = process.cpuUsage(); const w0 = Date.now();
  const out = SaxonJS.transform({ stylesheetInternal: sef, sourceText: xml, destination: "serialized" }, "sync").principalResult;
  const c = process.cpuUsage(t0);
  const fails = [...out.matchAll(/<svrl:failed-assert[\s\S]*?<svrl:text>([\s\S]*?)<\/svrl:text>/g)].map(m => m[1].trim().slice(0, 60));
  console.log(`Lauf ${i + 1}: ${Date.now() - w0} ms Wand, ${Math.round((c.user + c.system) / 1000)} ms CPU, Fehler: ${fails.length}`, fails);
}
