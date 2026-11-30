import { defineTool } from "@lovable.dev/mcp-js";
import { z } from "zod";
import { jsonResult, supabaseForUser, unauthenticated } from "../supabase";
import { calcTender, type TenderRelationLike } from "../../tender-calc";

export default defineTool({
  name: "preis_kalkulation",
  title: "Preis-Kalkulation",
  description:
    "Angebotspreis für eine Relation (Lade-/Entlade-Land) aus der View v_tender_relationen: geschätzter Einkauf, empfohlener Angebotspreis bei Ziel-DB (Default 10 %), DB in € und %, Historik und Warnungen. Hausregeln eingerechnet: nie unter der Tagespauschale (bis 150 km 1.000 €, sonst 1.250 € je Sendung), Frankreich-Inland Einkauf mindestens 1,70 €/km, Kühlauflieger Einkauf + 25 %. Prozentwerte sind Prozentzahlen (6.08 = 6,08 %).",
  inputSchema: {
    lade_land: z.string().trim().min(1).describe("Lade-Land, z. B. AT."),
    entlade_land: z.string().trim().min(1).describe("Entlade-Land, z. B. DE."),
    km: z.number().positive().max(10000).optional().describe("Kilometer; ohne Angabe km_schnitt der Relation."),
    ziel_db_pct: z.number().min(0).max(95).default(10).describe("Ziel-Deckungsbeitrag in Prozent."),
    kuehl: z.boolean().default(false).describe("Kühlauflieger: Einkauf + 25 %."),
  },
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: async ({ lade_land, entlade_land, km, ziel_db_pct, kuehl }, ctx) => {
    if (!ctx.isAuthenticated()) return unauthenticated();
    const supabase = supabaseForUser(ctx);
    const { data, error } = await supabase
      .from("v_tender_relationen")
      .select(
        "lade_land,entlade_land,touren,km_schnitt,verkauf_eur_km,einkauf_eur_km,verkauf_eur_km_median,db_quote,umsatz_je_tour,letzte_tour,fraechter_anzahl",
      )
      .eq("lade_land", lade_land.toUpperCase())
      .eq("entlade_land", entlade_land.toUpperCase())
      .limit(1);
    if (error) return { content: [{ type: "text", text: error.message }], isError: true };
    const rel = (data?.[0] ?? null) as TenderRelationLike | null;
    if (!rel && km == null) {
      return {
        content: [
          {
            type: "text" as const,
            text: `Keine Historie für ${lade_land.toUpperCase()} → ${entlade_land.toUpperCase()} und keine km angegeben.`,
          },
        ],
        isError: true,
      };
    }
    const k = calcTender(rel, km ?? null, ziel_db_pct ?? 10, {
      kuehl: kuehl ?? false,
      ladeLand: lade_land,
      entladeLand: entlade_land,
    });
    return jsonResult({
      relation: {
        lade_land: lade_land.toUpperCase(),
        entlade_land: entlade_land.toUpperCase(),
      },
      km: k.km,
      ziel_db_pct: k.ziel_db_pct,
      kuehl: k.kuehl,
      einkauf_eur_km: k.einkauf_eur_km,
      einkauf_geschaetzt: k.einkauf_geschaetzt,
      angebotspreis: k.angebotspreis,
      angebotspreis_eur_km: k.angebotspreis_eur_km,
      preis_km_rechnung: k.preis_km_rechnung,
      untergrenze_eur: k.untergrenze_eur,
      untergrenze_aktiv: k.untergrenze_aktiv,
      db_eur: k.db_eur,
      db_pct: k.db_pct,
      duenne_datenlage: k.duenne_datenlage,
      historik: rel,
      infos: k.infos,
      warnungen: k.warnungen,
    });
  },
});
