"""Repariert die von translogica eingebettete ZUGFeRD-XML (factur-x.xml) und bettet sie wieder ein.
Aufruf: python reparieren.py <eingang.pdf> <ausgang.pdf> <xslt>
Aendert nur, was im sichtbaren PDF bereits steht: UID Verkaeufer/Kaeufer, Steuerkategorie bei Reverse Charge, IBAN ohne Leerzeichen."""
import sys, re, io, hashlib
import pypdf
from lxml import etree
from saxonche import PySaxonProcessor

RAM = "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
NS = {"ram": RAM, "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"}
def R(t): return "{%s}%s" % (RAM, t)

def schematron(xslt, xml_bytes):
    with PySaxonProcessor(license=False) as proc:
        ex = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=xslt)
        node = proc.parse_xml(xml_text=xml_bytes.decode("utf-8"))
        out = ex.transform_to_string(xdm_node=node)
    res = []
    for f in re.finditer(r"<svrl:failed-assert.*?</svrl:failed-assert>", out, flags=re.S):
        t = re.search(r"<svrl:text>(.*?)</svrl:text>", f.group(0), flags=re.S)
        res.append(re.sub(r"\s+", " ", t.group(1)).strip())
    return res

def add_vat(party, vat):
    if party is None or not vat or party.find("ram:SpecifiedTaxRegistration", NS) is not None:
        return False
    reg = etree.SubElement(party, R("SpecifiedTaxRegistration"))
    i = etree.SubElement(reg, R("ID")); i.set("schemeID", "VA"); i.text = vat
    return True

XSD = None
def main(src, dst, xslt, xsd_path):
    global XSD
    XSD = xsd_path
    rd = pypdf.PdfReader(src)
    text = "\n".join(p.extract_text() or "" for p in rd.pages)
    xml0 = rd.attachments["factur-x.xml"][0]
    aenderungen = []
    vorher = schematron(xslt, xml0)
    root = etree.fromstring(xml0)
    m_s = re.search(r"Unsere USt\.-ID:\s*([A-Z]{2}[A-Z0-9]+)", text)
    m_b = re.search(r"Ihre USt\.-ID:\s*([A-Z]{2}[A-Z0-9]+)", text)
    seller = root.find(".//ram:SellerTradeParty", NS); buyer = root.find(".//ram:BuyerTradeParty", NS)
    if add_vat(seller, m_s.group(1) if m_s else None): aenderungen.append("UID Verkaeufer ergaenzt: " + m_s.group(1))
    if add_vat(buyer, m_b.group(1) if m_b else None): aenderungen.append("UID Kaeufer ergaenzt: " + m_b.group(1))
    rc = bool(re.search(r"Reverse Charge|bergang der Steuerschuld", text))
    if rc:
        n = 0
        for tax in root.iter(R("ApplicableTradeTax")):
            cat = tax.find("ram:CategoryCode", NS); rate = tax.find("ram:RateApplicablePercent", NS)
            if cat is not None and cat.text == "Z" and (rate is None or float(rate.text) == 0.0):
                cat.text = "AE"; n += 1
                if tax.find("ram:ExemptionReason", NS) is None:
                    er = etree.Element(R("ExemptionReason")); er.text = "Reverse charge - Steuerschuldnerschaft des Leistungsempfaengers"
                    typ = tax.find("ram:TypeCode", NS); typ.addnext(er)
                if tax.find("ram:ExemptionReasonCode", NS) is None:
                    ec = etree.Element(R("ExemptionReasonCode")); ec.text = "VATEX-EU-AE"; cat.addnext(ec)
        if n: aenderungen.append("Steuerkategorie Z -> AE (Reverse Charge) an %d Stellen" % n)
    for ib in root.iter(R("IBANID")):
        if ib.text and " " in ib.text:
            ib.text = ib.text.replace(" ", ""); aenderungen.append("IBAN ohne Leerzeichen")
    xml1 = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    nachher = schematron(xslt, xml1)
    schema = etree.XMLSchema(etree.parse(XSD))
    def xsd_check(x):
        d = etree.fromstring(x)
        return "ok" if schema.validate(d) else "FEHLER: " + "; ".join(str(e.message)[:160] for e in schema.error_log[:3])
    xsd0, xsd = xsd_check(xml0), xsd_check(xml1)
    # Betraege muessen unveraendert sein
    def summen(x):
        r = etree.fromstring(x)
        return [(e.tag.split("}")[1], e.text) for e in r.find(".//ram:SpecifiedTradeSettlementHeaderMonetarySummation", NS)]
    assert summen(xml0) == summen(xml1), "Summen veraendert!"
    wr = pypdf.PdfWriter(clone_from=rd)
    names = wr._root_object["/Names"]["/EmbeddedFiles"]["/Names"]
    done = False
    for k in range(0, len(names), 2):
        if str(names[k]) == "factur-x.xml":
            st = names[k + 1].get_object()["/EF"]["/F"].get_object()
            st.set_data(xml1)
            if "/Params" in st:
                st["/Params"][pypdf.generic.NameObject("/Size")] = pypdf.generic.NumberObject(len(xml1))
                if "/CheckSum" in st["/Params"]:
                    st["/Params"][pypdf.generic.NameObject("/CheckSum")] = pypdf.generic.ByteStringObject(hashlib.md5(xml1).digest())
            done = True
    assert done, "Anhang nicht gefunden"
    with open(dst, "wb") as f: wr.write(f)
    # Gegenprobe: Ausgabe neu lesen
    chk = pypdf.PdfReader(dst)
    xml2 = chk.attachments["factur-x.xml"][0]
    text2 = "\n".join(p.extract_text() or "" for p in chk.pages)
    cat = chk.trailer["/Root"]
    md = cat["/Metadata"].get_data().decode("utf-8", "replace")
    print("Datei:", src.split("/")[-1])
    print("  Fehler vorher :", len(vorher)); [print("    -", v[:110]) for v in vorher]
    print("  Aenderungen   :"); [print("    -", a) for a in aenderungen]
    print("  Fehler nachher:", len(nachher)); [print("    -", v[:200]) for v in nachher]
    print("  XSD (Factur-X EN 16931) vorher:", xsd0, "| nachher:", xsd)
    print("  Gegenprobe Ausgabe: XML identisch eingebettet:", xml2 == xml1, "| sichtbarer Text unveraendert:", text2 == text,
          "| PDF/A-3-Kennung:", "pdfaid:part>3" in md.replace(" ", ""), "| OutputIntents:", "/OutputIntents" in cat, "| AF:", "/AF" in cat)

if __name__ == "__main__":
    main(*sys.argv[1:5])
