// Outlook-Add-in „LogiX Cockpit“: km, Fahrzeit und Maut bei PTV holen und in logix.relationen_km ablegen.
// Gleiche API und Regeln wie das Tender-Skript (logix-tender-kalkulation/scripts/ptv_routing.py):
// LKW 40 t, Maut in EUR, nie über CH/LI; DE/AT ↔ IT zusätzlich nie über FR (Brenner).
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") ?? "";
const PTV_KEY = Deno.env.get("PTV_API_KEY") ?? Deno.env.get("PTV_KEY") ?? "";
const BASIS = "https://api.myptv.com";
const ERLAUBTE_HERKUNFT = /^https:\/\/([a-z0-9-]+\.)*lovable\.app$/;
const LAND_NAME: Record<string, string> = {
  DE: "Germany", AT: "Austria", IT: "Italy", FR: "France", CH: "Switzerland", NL: "Netherlands", BE: "Belgium",
  LU: "Luxembourg", PL: "Poland", CZ: "Czech Republic", SK: "Slovakia", HU: "Hungary", SI: "Slovenia", HR: "Croatia",
  RO: "Romania", BG: "Bulgaria", ES: "Spain", PT: "Portugal", DK: "Denmark", SE: "Sweden", NO: "Norway", FI: "Finland",
  GR: "Greece", IE: "Ireland", RS: "Serbia", GB: "United Kingdom", LT: "Lithuania", LV: "Latvia", EE: "Estonia", TR: "Turkey",
  LI: "Liechtenstein",
};

// Falls PTV dreistellige Ländercodes liefert
const ISO3: Record<string, string> = {
  DEU: "DE", AUT: "AT", ITA: "IT", FRA: "FR", CHE: "CH", NLD: "NL", BEL: "BE", LUX: "LU", POL: "PL", CZE: "CZ", SVK: "SK",
  HUN: "HU", SVN: "SI", HRV: "HR", ROU: "RO", BGR: "BG", ESP: "ES", PRT: "PT", DNK: "DK", SWE: "SE", NOR: "NO", FIN: "FI",
  GRC: "GR", IRL: "IE", SRB: "RS", GBR: "GB", LTU: "LT", LVA: "LV", EST: "EE", TUR: "TR", LIE: "LI",
};
const iso2 = (c: unknown) => { const s = String(c ?? "").toUpperCase(); return ISO3[s] ?? s; };

type Eingabe = { von_land: string; von_plz: string; von_ort: string; nach_land: string; nach_plz: string; nach_ort: string };
type Punkt = { lat: number; lon: number; plz: string };

function cors(herkunft: string | null): Record<string, string> {
  const h: Record<string, string> = {
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Vary": "Origin",
  };
  if (herkunft && ERLAUBTE_HERKUNFT.test(herkunft)) h["Access-Control-Allow-Origin"] = herkunft;
  return h;
}

function antwort(daten: unknown, status: number, herkunft: string | null): Response {
  return new Response(JSON.stringify(daten), { status, headers: { ...cors(herkunft), "Content-Type": "application/json" } });
}

async function rpc(fn: string, args: unknown, auth: string, apikey: string): Promise<any> {
  const r = await fetch(`${SUPABASE_URL}/rest/v1/rpc/${fn}`, {
    method: "POST",
    headers: { apikey, Authorization: auth, "Content-Type": "application/json", "Content-Profile": "logix", "Accept-Profile": "logix" },
    body: JSON.stringify(args),
  });
  const j = await r.json().catch(() => null);
  if (!r.ok) {
    const e = new Error(j?.message ?? `HTTP ${r.status}`) as Error & { status?: number };
    e.status = r.status;
    throw e;
  }
  return j;
}

async function ptv(pfad: string): Promise<any> {
  for (let v = 0; v < 2; v++) {
    const r = await fetch(BASIS + pfad, { headers: { apiKey: PTV_KEY, Accept: "application/json" } });
    if (r.ok) return await r.json();
    if (r.status === 401 || r.status === 403) throw new Error("PTV-Schlüssel ungültig");
    if (v === 1) throw new Error(`PTV ${r.status}`);
    await new Promise((ok) => setTimeout(ok, 800));
  }
}

const ziffern = (s: string) => String(s || "").replace(/\D/g, "");
const kurz = (s: unknown, n = 80) => String(s ?? "").replace(/\s+/g, " ").trim().slice(0, n);

// Ort suchen; der Treffer muss im angegebenen Land liegen
async function suchen(land: string, plz: string, ort: string, cache: Map<string, Punkt | null>): Promise<Punkt | null> {
  const name = LAND_NAME[land] ?? land;
  const versuche = [[plz, ort].filter(Boolean).join(" "), ort, plz].filter(Boolean).map((t) => `${t}, ${name}`);
  for (const text of versuche) {
    if (cache.has(text)) { const c = cache.get(text); if (c) return c; continue; }
    const d = await ptv("/geocoding/v1/locations/by-text?" + new URLSearchParams({ searchText: text }));
    const treffer = (d?.locations ?? []).find((l: any) => !l?.address?.countryCode || iso2(l.address.countryCode) === land);
    const p = treffer ? { lat: treffer.referencePosition.latitude, lon: treffer.referencePosition.longitude, plz: ziffern(treffer.address?.postalCode ?? "") } : null;
    cache.set(text, p);
    if (p) return p;
  }
  return null;
}

function gesperrteLaender(von: string, nach: string): string[] {
  const l = [von, nach];
  const sperre: string[] = [];
  if (!l.includes("CH") && !l.includes("LI")) sperre.push("CH", "LI");
  const brenner = (l.includes("DE") || l.includes("AT")) && l.includes("IT");
  if (brenner && !l.includes("FR")) sperre.push("FR");
  return sperre;
}

async function strecke(r: Eingabe, cache: Map<string, Punkt | null>) {
  if (!r.von_land || !r.nach_land) return { status: "land_fehlt" };
  const a = await suchen(r.von_land, r.von_plz, r.von_ort, cache);
  const b = await suchen(r.nach_land, r.nach_plz, r.nach_ort, cache);
  if (!a || !b) return { status: "ort_nicht_gefunden", fehler: !a ? "Ladeort" : "Entladeort" };
  const sperre = gesperrteLaender(r.von_land, r.nach_land);
  const q = new URLSearchParams();
  q.append("waypoints", `${a.lat},${a.lon}`);
  q.append("waypoints", `${b.lat},${b.lon}`);
  q.append("profile", "EUR_TRUCK_40T");
  q.append("results", "TOLL_COSTS");
  q.append("options[currency]", "EUR");
  if (sperre.length) q.append("options[prohibitedCountries]", sperre.join(","));
  const d = await ptv("/routing/v1/routes?" + q);
  const kosten = d?.toll?.costs ?? {};
  const laender = (kosten.countries ?? [])
    .map((c: any) => `${c.countryCode} ${Number(c?.convertedPrice?.price ?? 0).toFixed(2)}`).join(", ");
  return {
    status: "ok",
    km: Math.round((d?.distance ?? 0) / 1000),
    fahrzeit_h: Math.round(((d?.travelTime ?? 0) / 3600) * 10) / 10,
    maut_eur: Math.round(Number(kosten?.convertedPrice?.price ?? 0) * 100) / 100,
    maut_laender: laender,
    gesperrt: sperre.join(","),
    // Der Speicher rechnet mit den ersten zwei PLZ-Ziffern; fehlt die PLZ in der Anfrage, nimmt er die von PTV
    von_plz2: (ziffern(r.von_plz) || a.plz).slice(0, 2),
    nach_plz2: (ziffern(r.nach_plz) || b.plz).slice(0, 2),
  };
}

Deno.serve(async (req: Request) => {
  const herkunft = req.headers.get("origin");
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors(herkunft) });
  if (req.method !== "POST") return antwort({ status: "fehler", meldung: "Nur POST" }, 405, herkunft);

  const auth = req.headers.get("authorization") ?? "";
  const apikey = req.headers.get("apikey") ?? Deno.env.get("SUPABASE_ANON_KEY") ?? "";
  if (!auth.startsWith("Bearer ")) return antwort({ status: "fehler", meldung: "Bitte neu anmelden" }, 401, herkunft);

  let eingabe: { relationen?: unknown };
  try { eingabe = await req.json(); } catch { return antwort({ status: "fehler", meldung: "Ungültige Anfrage" }, 400, herkunft); }

  // Zugang (Cockpit-Rolle) und Tageslimit prüft die Datenbank mit dem Login des Nutzers
  let start: { ok?: boolean };
  try { start = await rpc("f_outlook_km_start", {}, auth, apikey); }
  catch (e) {
    const s = (e as { status?: number }).status;
    return antwort({ status: "fehler", meldung: s === 401 || s === 403 ? "Kein Zugriff" : "Datenbank nicht erreichbar" }, s === 401 ? 401 : 403, herkunft);
  }
  if (!PTV_KEY) return antwort({ status: "nicht_eingerichtet" }, 200, herkunft);
  if (!start?.ok) return antwort({ status: "limit" }, 200, herkunft);

  const liste: Eingabe[] = (Array.isArray(eingabe.relationen) ? eingabe.relationen : []).slice(0, 15).map((r: any) => ({
    von_land: kurz(r?.von_land, 3).toUpperCase(), von_plz: kurz(r?.von_plz, 12), von_ort: kurz(r?.von_ort),
    nach_land: kurz(r?.nach_land, 3).toUpperCase(), nach_plz: kurz(r?.nach_plz, 12), nach_ort: kurz(r?.nach_ort),
  }));
  const cache = new Map<string, Punkt | null>();
  const ergebnisse: any[] = [];
  // Je vier Strecken gleichzeitig, damit 15 Strecken in wenigen Sekunden fertig sind
  for (let i = 0; i < liste.length; i += 4) {
    const teil = await Promise.all(liste.slice(i, i + 4).map((r) =>
      strecke(r, cache).catch((e) => ({ status: "fehler", fehler: (e as Error).message }))));
    ergebnisse.push(...teil);
  }

  const speichern = ergebnisse
    .map((x, i) => ({ ...x, ...liste[i] }))
    .filter((x) => x.status === "ok" && x.km > 0 && x.von_plz2 && x.nach_plz2);
  let gespeichert = 0;
  if (speichern.length) {
    try { gespeichert = await rpc("f_outlook_km_speichern", { p_daten: speichern }, auth, apikey); } catch { gespeichert = 0; }
  }
  const schluesselFehler = ergebnisse.some((x) => x.fehler === "PTV-Schlüssel ungültig");
  return antwort({
    status: schluesselFehler ? "schluessel_ungueltig" : "ok",
    gespeichert,
    ergebnisse: ergebnisse.map((x, i) => ({ nr: i + 1, status: x.status, km: x.km ?? null, maut_eur: x.maut_eur ?? null,
      fahrzeit_h: x.fahrzeit_h ?? null, fehler: x.fehler ?? null })),
  }, 200, herkunft);
});
