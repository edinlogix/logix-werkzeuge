import sys, re
import pypdf
from lxml import etree
orig, neu, xsd = sys.argv[1], sys.argv[2], sys.argv[3]
a, b = pypdf.PdfReader(orig), pypdf.PdfReader(neu)
ta = "\n".join(p.extract_text() or "" for p in a.pages); tb = "\n".join(p.extract_text() or "" for p in b.pages)
xa, xb = a.attachments["factur-x.xml"][0], b.attachments["factur-x.xml"][0]
schema = etree.XMLSchema(etree.parse(xsd))
d = etree.fromstring(xb)
print("XSD nachher:", "ok" if schema.validate(d) else [str(e.message)[:200] for e in schema.error_log[:3]])
ca, cb = a.trailer["/Root"], b.trailer["/Root"]
ma, mb = ca["/Metadata"].get_data(), cb["/Metadata"].get_data()
print("Text gleich:", ta == tb, "| XMP unveraendert:", ma == mb, "| OutputIntents:", "/OutputIntents" in cb, "| AF:", "/AF" in cb, "| Seiten:", len(b.pages))
print("Trailer-ID vorher:", "/ID" in a.trailer, "| nachher:", "/ID" in b.trailer)
print("Info vorher:", {k: str(v) for k, v in (a.metadata or {}).items() if v}, "\nInfo nachher:", {k: str(v) for k, v in (b.metadata or {}).items() if v})
print("PDF-Kopf vorher/nachher:", open(orig, "rb").read(8), open(neu, "rb").read(8))
names = cb["/Names"]["/EmbeddedFiles"]["/Names"]
fs = names[1].get_object(); st = fs["/EF"]["/F"].get_object()
print("Filespec:", {k: str(v)[:40] for k, v in fs.items() if k != "/EF"}, "| Strom:", {k: str(v)[:60] for k, v in st.items()})
ns = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}
print("Kategorien:", [e.text for e in d.iterfind(".//ram:CategoryCode", ns)], "| UIDs:", [e.text for e in d.iterfind(".//ram:SpecifiedTaxRegistration/ram:ID", ns)], "| IBAN:", [e.text for e in d.iterfind(".//ram:IBANID", ns)])
