// Kern der E-Rechnungs-Pruefung fuer das LogiX-Cockpit.
// Laeuft unveraendert in Deno (Edge Function) und in Node (lokaler Test); alle Bibliotheken werden uebergeben.
//
// pruefen({ pdf, kundenUid }) liest die in translogica eingebettete ZUGFeRD-XML, prueft sie gegen das
// offizielle EN-16931-Regelwerk (CII-Schematron, vorkompiliert), ergaenzt fehlende Angaben, die auf dem
// sichtbaren PDF stehen, prueft erneut und bettet die XML wieder ein. Betraege werden nie veraendert.

const RAM = "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100";
const ANHANG_NAMEN = ["factur-x.xml", "zugferd-invoice.xml", "xrechnung.xml"];

const HINWEISE = {
  "BR-CO-26": "Im Datenteil fehlt die Kennung des Rechnungsstellers (eigene UID).",
  "BR-Z-02": "Steuerkategorie „Nullsatz“ verlangt die UID des Rechnungsstellers im Datenteil.",
  "BR-AE-02": "Reverse Charge verlangt die UID des Rechnungsstellers und des Kunden im Datenteil.",
  "BR-AE-03": "Reverse Charge verlangt die UID des Rechnungsstellers und des Kunden im Datenteil.",
  "BR-AE-04": "Reverse Charge verlangt die UID des Rechnungsstellers und des Kunden im Datenteil.",
  "BR-AE-10": "Bei Reverse Charge fehlt der Befreiungsgrund im Datenteil.",
  "BR-S-02": "Bei Rechnungen mit Umsatzsteuer fehlt die UID des Rechnungsstellers im Datenteil.",
  "BR-S-03": "Bei Rechnungen mit Umsatzsteuer fehlt die UID des Rechnungsstellers im Datenteil.",
  "BR-S-04": "Bei Rechnungen mit Umsatzsteuer fehlt die UID des Rechnungsstellers im Datenteil.",
  "BR-CO-10": "Die Summe der Positionen stimmt nicht mit der Nettosumme überein.",
  "BR-CO-13": "Die Nettosumme im Datenteil ist rechnerisch nicht stimmig.",
  "BR-CO-14": "Die Steuersumme stimmt nicht mit den Steuerzeilen überein.",
  "BR-CO-15": "Der Bruttobetrag ist nicht Netto plus Steuer.",
  "BR-CO-16": "Der Zahlbetrag im Datenteil ist rechnerisch nicht stimmig.",
};

export function erstelleKern({ PDFLib, DOMParser, XMLSerializer, SaxonJS, sef, textAusPdf }) {
  const { PDFDocument, PDFName, PDFDict, PDFArray, PDFNumber, PDFRawStream, decodePDFRawStream } = PDFLib;

  function schematron(xmlText) {
    const aus = SaxonJS.transform({ stylesheetInternal: sef, sourceText: xmlText, destination: "serialized" }, "sync").principalResult;
    const liste = [];
    const re = /<svrl:failed-assert([^>]*)>([\s\S]*?)<\/svrl:failed-assert>/g;
    let m;
    while ((m = re.exec(aus))) {
      const attr = m[1];
      const text = (/<svrl:text>([\s\S]*?)<\/svrl:text>/.exec(m[2]) || [, ""])[1].replace(/\s+/g, " ").trim()
        .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
      const regel = (/\bid="([^"]*)"/.exec(attr) || /^\[([A-Z0-9-]+)\]/.exec(text) || [, "?"])[1];
      const stufe = (/\bflag="([^"]*)"/.exec(attr) || [, "fatal"])[1];
      liste.push({ regel, stufe, text, hinweis: HINWEISE[regel] || null });
    }
    return liste;
  }

  // Namensbaum /Names/EmbeddedFiles durchlaufen (Names-Feld oder Kids)
  function anhaenge(doc) {
    const gefunden = [];
    const names = doc.catalog.lookupMaybe(PDFName.of("Names"), PDFDict);
    const wurzel = names && names.lookupMaybe(PDFName.of("EmbeddedFiles"), PDFDict);
    const lauf = (knoten, tiefe) => {
      if (!knoten || tiefe > 8) return;
      const feld = knoten.lookupMaybe(PDFName.of("Names"), PDFArray);
      if (feld) {
        for (let i = 0; i + 1 < feld.size(); i += 2) {
          const n = feld.lookup(i);
          const spec = feld.lookupMaybe(i + 1, PDFDict);
          if (!spec) continue;
          const ef = spec.lookupMaybe(PDFName.of("EF"), PDFDict);
          if (!ef) continue;
          const ref = ef.get(PDFName.of("F")) || ef.get(PDFName.of("UF"));
          const name = n && n.decodeText ? n.decodeText() : String(n);
          gefunden.push({ name, spec, ef, ref });
        }
      }
      const kids = knoten.lookupMaybe(PDFName.of("Kids"), PDFArray);
      if (kids) for (let i = 0; i < kids.size(); i++) lauf(kids.lookupMaybe(i, PDFDict), tiefe + 1);
    };
    lauf(wurzel, 0);
    return gefunden;
  }

  const kinder = (el, name) => {
    const r = [];
    for (let k = el.firstChild; k; k = k.nextSibling) if (k.nodeType === 1 && k.namespaceURI === RAM && k.localName === name) r.push(k);
    return r;
  };
  const kind = (el, name) => kinder(el, name)[0] || null;
  const alle = (dok, name) => Array.from(dok.getElementsByTagNameNS(RAM, name));
  const textVon = (el) => (el && el.textContent ? el.textContent.trim() : "");

  function neu(dok, vorlage, name, text) {
    const p = vorlage.prefix ? vorlage.prefix + ":" : "";
    const el = dok.createElementNS(RAM, p + name);
    if (text != null) el.appendChild(dok.createTextNode(text));
    return el;
  }

  function uidErgaenzen(dok, partei, uid) {
    if (!partei || !uid || kind(partei, "SpecifiedTaxRegistration")) return false;
    const reg = neu(dok, partei, "SpecifiedTaxRegistration");
    const id = neu(dok, partei, "ID", uid);
    id.setAttribute("schemeID", "VA");
    reg.appendChild(id);
    partei.appendChild(reg);
    return true;
  }

  function summen(dok) {
    const s = alle(dok, "SpecifiedTradeSettlementHeaderMonetarySummation")[0];
    if (!s) return "";
    const r = [];
    for (let k = s.firstChild; k; k = k.nextSibling) if (k.nodeType === 1) r.push(k.localName + "=" + textVon(k));
    return r.join("|");
  }

  function kopf(dok) {
    const dokEl = dok.getElementsByTagNameNS("urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100", "ExchangedDocument")[0];
    const k = (n) => (dokEl ? textVon(kind(dokEl, n)) : "");
    const datumRoh = dokEl ? textVon(dokEl.getElementsByTagNameNS("urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100", "DateTimeString")[0]) : "";
    const kaeufer = alle(dok, "BuyerTradeParty")[0];
    const sum = alle(dok, "SpecifiedTradeSettlementHeaderMonetarySummation")[0];
    const typ = k("TypeCode");
    return {
      beleg_nr: k("ID"),
      belegart: typ === "380" ? "Rechnung" : typ === "381" ? "Gutschrift" : typ === "384" ? "Rechnungskorrektur" : typ,
      datum: /^\d{8}$/.test(datumRoh) ? `${datumRoh.slice(0, 4)}-${datumRoh.slice(4, 6)}-${datumRoh.slice(6, 8)}` : null,
      kunde: kaeufer ? textVon(kind(kaeufer, "Name")) : "",
      brutto: sum ? textVon(kind(sum, "GrandTotalAmount")) : "",
      waehrung: textVon(alle(dok, "InvoiceCurrencyCode")[0]) || "EUR",
      profil: textVon(alle(dok, "GuidelineSpecifiedDocumentContextParameter")[0]),
    };
  }

  async function pruefen({ pdf, kundenUid }) {
    const doc = await PDFDocument.load(pdf, { updateMetadata: false });
    const liste = anhaenge(doc);
    const anhang = liste.find((a) => ANHANG_NAMEN.includes(String(a.name).toLowerCase()));
    if (!anhang || !anhang.ref) {
      return { ergebnis: "keine_erechnung", meldung: "Im PDF ist keine E-Rechnung (XML) eingebettet.", anhaenge: liste.map((a) => a.name) };
    }
    const strom = doc.context.lookup(anhang.ref);
    const xmlBytes = strom instanceof PDFRawStream ? decodePDFRawStream(strom).decode() : strom.getContents();
    const xmlText = new TextDecoder("utf-8").decode(xmlBytes).replace(/^﻿/, "");

    const fehlerVorher = schematron(xmlText);
    const dok = new DOMParser().parseFromString(xmlText, "text/xml");
    const summenVorher = summen(dok);
    const aenderungen = [];
    const offen = [];

    let pdfText = "";
    try { pdfText = (await textAusPdf(pdf)) || ""; } catch (_) { pdfText = ""; }
    const notizen = alle(dok, "IncludedNote").map((n) => textVon(n)).join("\n");

    // 1. eigene UID
    const verkaeufer = alle(dok, "SellerTradeParty")[0];
    if (verkaeufer && !kind(verkaeufer, "SpecifiedTaxRegistration")) {
      const m = /Unsere\s+USt\.?-?\s*ID:?\s*([A-Z]{2}[A-Z0-9]{6,14})/.exec(pdfText) || /UID:?\s*([A-Z]{2}[A-Z0-9]{6,14})/.exec(notizen);
      if (m && uidErgaenzen(dok, verkaeufer, m[1])) aenderungen.push({ art: "uid_verkaeufer", text: `Eigene UID ergänzt: ${m[1]}` });
      else offen.push("Die eigene UID steht weder im Datenteil noch lesbar auf dem PDF.");
    }

    // 2. UID des Kunden
    const kaeufer = alle(dok, "BuyerTradeParty")[0];
    let kundenUidFehlt = false;
    if (kaeufer && !kind(kaeufer, "SpecifiedTaxRegistration")) {
      const m = /Ihre\s+USt\.?-?\s*ID:?\s*([A-Z]{2}[A-Z0-9]{6,14})/.exec(pdfText);
      const uid = m ? m[1] : (kundenUid || "").replace(/\s+/g, "").toUpperCase();
      if (uid && /^[A-Z]{2}[A-Z0-9]{6,14}$/.test(uid) && uidErgaenzen(dok, kaeufer, uid)) {
        aenderungen.push({ art: "uid_kunde", text: `UID des Kunden ergänzt: ${uid}${m ? "" : " (von Hand eingegeben)"}` });
      } else kundenUidFehlt = true;
    }

    // 3. Reverse Charge: Nullsatz (Z) -> Steuerschuld des Empfaengers (AE)
    const istReverseCharge = /Reverse\s*Charge|bergang der Steuerschuld|Steuerschuldnerschaft/i.test(notizen + "\n" + pdfText);
    if (istReverseCharge) {
      let n = 0;
      for (const steuer of alle(dok, "ApplicableTradeTax")) {
        const kat = kind(steuer, "CategoryCode");
        const satz = kind(steuer, "RateApplicablePercent");
        if (!kat || textVon(kat) !== "Z" || (satz && Number(textVon(satz)) !== 0)) continue;
        kat.firstChild.data = "AE";
        n++;
        if (!kind(steuer, "ExemptionReason")) {
          const grund = neu(dok, steuer, "ExemptionReason", "Reverse charge - Steuerschuldnerschaft des Leistungsempfaengers");
          const typ = kind(steuer, "TypeCode");
          steuer.insertBefore(grund, typ ? typ.nextSibling : steuer.firstChild);
        }
        if (!kind(steuer, "ExemptionReasonCode")) {
          steuer.insertBefore(neu(dok, steuer, "ExemptionReasonCode", "VATEX-EU-AE"), kat.nextSibling);
        }
      }
      if (n) aenderungen.push({ art: "reverse_charge", text: "Steuerkategorie auf Reverse Charge gestellt (statt Nullsatz), Befreiungsgrund ergänzt" });
      if (n && kundenUidFehlt) offen.push("Für Reverse Charge wird die UID des Kunden gebraucht. Sie steht nicht lesbar auf dem PDF – bitte von Hand eingeben.");
    }

    // 4. IBAN ohne Leerzeichen
    let iban = 0;
    for (const el of alle(dok, "IBANID")) {
      const t = textVon(el);
      if (/\s/.test(t)) { el.firstChild.data = t.replace(/\s+/g, ""); iban++; }
    }
    if (iban) aenderungen.push({ art: "iban", text: "IBAN im Datenteil ohne Leerzeichen geschrieben" });

    if (summen(dok) !== summenVorher) throw new Error("Interner Schutz: Beträge wären verändert worden – abgebrochen.");

    const info = kopf(dok);
    if (!aenderungen.length) {
      const ok = fehlerVorher.filter((f) => f.stufe !== "warning").length === 0;
      return {
        ergebnis: ok ? "gueltig" : "nicht_reparierbar", kopf: info, fehler_vorher: fehlerVorher, aenderungen: [], fehler_nachher: fehlerVorher,
        offen, kunden_uid_fehlt: kundenUidFehlt && istReverseCharge, pdf: null,
      };
    }

    let xmlNeu = new XMLSerializer().serializeToString(dok);
    if (!/^<\?xml/.test(xmlNeu)) xmlNeu = '<?xml version="1.0" encoding="UTF-8"?>\n' + xmlNeu;
    const fehlerNachher = schematron(xmlNeu);
    const neuBytes = new TextEncoder().encode(xmlNeu);

    // wieder einbetten: gleicher Objektplatz, Eintraege des alten Stroms uebernehmen
    const ersatz = doc.context.flateStream(neuBytes, {});
    for (const [schluessel, wert] of strom.dict.entries()) {
      const s = schluessel.asString ? schluessel.asString() : String(schluessel);
      if (["/Length", "/Filter", "/DecodeParms", "/DL"].includes(s)) continue;
      ersatz.dict.set(schluessel, wert);
    }
    const params = ersatz.dict.lookupMaybe(PDFName.of("Params"), PDFDict);
    if (params) {
      params.set(PDFName.of("Size"), PDFNumber.of(neuBytes.length));
      params.delete(PDFName.of("CheckSum"));
    }
    doc.context.assign(anhang.ref, ersatz);
    const pdfNeu = await doc.save({ useObjectStreams: false, addDefaultPage: false, updateFieldAppearances: false });

    const fatalNachher = fehlerNachher.filter((f) => f.stufe !== "warning").length;
    return {
      ergebnis: fatalNachher === 0 ? "repariert" : "teilweise", kopf: info, fehler_vorher: fehlerVorher, aenderungen, fehler_nachher: fehlerNachher,
      offen, kunden_uid_fehlt: kundenUidFehlt && istReverseCharge, pdf: pdfNeu, xml: xmlNeu,
    };
  }

  return { pruefen, schematron };
}
