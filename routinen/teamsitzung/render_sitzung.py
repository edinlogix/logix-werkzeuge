# Teamsitzungs-PDF: LOGO-Platzhalter durch eingebettetes Logo ersetzen, mit Chrome headless drucken.
# Aufruf: python -I render_sitzung.py <vorlage.html> <logo_quelle.html> <ziel.pdf>
import re, sys, subprocess, os
src, logo_src, ziel = sys.argv[1:4]
html = open(src, encoding="utf-8").read()
img = re.search(r'<img src="data:image/png;base64,[^"]+"[^>]*>', open(logo_src, encoding="utf-8").read()).group(0)
out = src.replace(".html", "_out.html")
open(out, "w", encoding="utf-8").write(html.replace("LOGO", img))
chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                "--print-to-pdf=" + os.path.abspath(ziel), "file:///" + os.path.abspath(out).replace("\\", "/")], check=True, timeout=120)
print("PDF:", ziel)
