// LogiX-Cockpit „E-Rechnung prüfen“: prüft die in translogica eingebettete ZUGFeRD-XML gegen das offizielle
// EN-16931-Regelwerk, ergänzt fehlende Angaben (eigene UID, UID des Kunden, Reverse Charge, IBAN) und gibt die
// reparierte Rechnung zurück. Das PDF wird nicht gespeichert; ins Protokoll kommen nur Belegnummer, Kunde und Befund.
// Zugang (Buchhaltung, Geschäftsleitung) und Protokoll laufen über Datenbank-Funktionen mit dem Login des Nutzers.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import * as PDFLib from "npm:pdf-lib@1.17.1";
import { DOMParser, XMLSerializer } from "npm:@xmldom/xmldom@0.9.12";
import SaxonJS from "npm:saxon-js@2.7.0";
import { extractText } from "npm:unpdf@2.1.0";
import { erstelleKern } from "./kern.js";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") ?? "";
const ERLAUBTE_HERKUNFT = /^https:\/\/([a-z0-9-]+\.)*lovable\.app$/;
const MAX_BYTES = 8 * 1024 * 1024;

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

function ausBase64(b64: string): Uint8Array {
  const bin = atob(b64);
  const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}

function zuBase64(u: Uint8Array): string {
  let s = "";
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000));
  return btoa(s);
}

// Regelwerk (vorkompiliertes EN-16931-Schematron) einmal je warmer Instanz aus der Datenbank laden
let kern: { pruefen: (e: { pdf: Uint8Array; kundenUid?: string }) => Promise<any> } | null = null;
let regelVersion = "";

async function kernLaden(auth: string, apikey: string) {
  if (kern) return kern;
  const r = await rpc("f_erechnung_regeln", {}, auth, apikey);
  if (!r?.inhalt) throw new Error("Regelwerk fehlt");
  const gz = ausBase64(r.inhalt);
  const strom = new Blob([gz]).stream().pipeThrough(new DecompressionStream("gzip"));
  const sef = JSON.parse(await new Response(strom).text());
  regelVersion = String(r.version ?? "");
  const textAusPdf = async (b: Uint8Array) => {
    const t = await extractText(new Uint8Array(b), { mergePages: true });
    return Array.isArray(t.text) ? t.text.join("\n") : String(t.text ?? "");
  };
  kern = erstelleKern({ PDFLib, DOMParser, XMLSerializer, SaxonJS, sef, textAusPdf });
  return kern;
}

Deno.serve(async (req: Request) => {
  const herkunft = req.headers.get("origin");
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors(herkunft) });
  if (req.method !== "POST") return antwort({ ergebnis: "fehler", meldung: "Nur POST" }, 405, herkunft);

  const auth = req.headers.get("authorization") ?? "";
  const apikey = req.headers.get("apikey") ?? Deno.env.get("SUPABASE_ANON_KEY") ?? "";
  if (!auth.startsWith("Bearer ")) return antwort({ ergebnis: "fehler", meldung: "Bitte neu anmelden" }, 401, herkunft);

  let eingabe: { dateiname?: unknown; pdf_base64?: unknown; kunden_uid?: unknown };
  try { eingabe = await req.json(); } catch { return antwort({ ergebnis: "fehler", meldung: "Ungültige Anfrage" }, 400, herkunft); }

  // Zugang prüft die Datenbank mit dem Login des Nutzers
  try {
    const start = await rpc("f_erechnung_start", {}, auth, apikey);
    if (!start?.ok) return antwort({ ergebnis: "fehler", meldung: "Kein Zugriff" }, 403, herkunft);
  } catch (e) {
    const s = (e as { status?: number }).status;
    return antwort({ ergebnis: "fehler", meldung: s === 401 || s === 403 ? "Kein Zugriff" : "Datenbank nicht erreichbar" }, s === 401 ? 401 : 403, herkunft);
  }

  const dateiname = String(eingabe.dateiname ?? "Rechnung.pdf").replace(/[\\/:*?"<>|\r\n]+/g, " ").trim().slice(0, 160) || "Rechnung.pdf";
  const b64 = typeof eingabe.pdf_base64 === "string" ? eingabe.pdf_base64.replace(/^data:[^,]*,/, "") : "";
  if (!b64) return antwort({ ergebnis: "fehler", meldung: "Keine Datei übergeben" }, 400, herkunft);
  if (b64.length > MAX_BYTES * 1.4) return antwort({ ergebnis: "fehler", meldung: "Datei zu groß (höchstens 8 MB)" }, 413, herkunft);

  let pdf: Uint8Array;
  try { pdf = ausBase64(b64); } catch { return antwort({ ergebnis: "fehler", meldung: "Datei nicht lesbar" }, 400, herkunft); }
  if (!(pdf[0] === 0x25 && pdf[1] === 0x50 && pdf[2] === 0x44 && pdf[3] === 0x46)) {
    return antwort({ ergebnis: "fehler", dateiname, meldung: "Das ist keine PDF-Datei" }, 200, herkunft);
  }

  let r: any;
  try {
    const k = await kernLaden(auth, apikey);
    r = await k.pruefen({ pdf, kundenUid: typeof eingabe.kunden_uid === "string" ? eingabe.kunden_uid.slice(0, 20) : undefined });
  } catch (e) {
    r = { ergebnis: "fehler", meldung: String((e as Error).message ?? e).slice(0, 300) };
  }

  const kurz = (l: any[] | undefined) => (l ?? []).map((f) => ({ regel: f.regel, stufe: f.stufe }));
  try {
    await rpc("f_erechnung_protokoll", {
      p: {
        dateiname, ergebnis: r.ergebnis, beleg_nr: r.kopf?.beleg_nr ?? null, belegart: r.kopf?.belegart ?? null,
        beleg_datum: r.kopf?.datum ?? null, kunde: r.kopf?.kunde ?? null,
        fehler_vorher: kurz(r.fehler_vorher), fehler_nachher: kurz(r.fehler_nachher),
        aenderungen: (r.aenderungen ?? []).map((a: any) => a.art), meldung: r.meldung ?? null, regelwerk: regelVersion,
      },
    }, auth, apikey);
  } catch (_) { /* Protokoll darf die Antwort nicht verhindern */ }

  const basis = dateiname.replace(/\.pdf$/i, "");
  return antwort({
    ergebnis: r.ergebnis, dateiname, meldung: r.meldung ?? null, kopf: r.kopf ?? null,
    fehler_vorher: r.fehler_vorher ?? [], aenderungen: r.aenderungen ?? [], fehler_nachher: r.fehler_nachher ?? [],
    offen: r.offen ?? [], kunden_uid_fehlt: !!r.kunden_uid_fehlt, regelwerk: regelVersion,
    pdf_base64: r.pdf ? zuBase64(r.pdf) : null,
    pdf_dateiname: r.pdf ? `${basis} (E-Rechnung).pdf` : null,
  }, 200, herkunft);
});
