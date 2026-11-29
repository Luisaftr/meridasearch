"""Build REPORT.html from REPORT.md, ready to print to PDF."""
import pathlib
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
text = (ROOT / "REPORT.md").read_text(encoding="utf-8")
body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"])

CSS = """
@page { size: A4; margin: 13mm 13mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
       color: #3d1f2b; font-size: 9.3pt; line-height: 1.33; }
h1 { color: #C2185B; font-size: 18pt; margin: 0 0 2pt; }
h2 { color: #E75480; font-size: 12pt; margin-top: 10pt;
     border-bottom: 1px solid #FBD3E0; padding-bottom: 2pt; }
h3 { color: #7B2D4E; font-size: 10pt; margin-top: 7pt; }
p { margin: 3.5pt 0; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 8pt; }
th { background: #FDE2EC; color: #7B2D4E; text-align: left; }
th, td { border: 1px solid #F7A8C4; padding: 2pt 3.5pt; }
code { background: #FFF5F8; color: #C2185B; padding: 0 2pt;
       border-radius: 2pt; font-size: 8.6pt; }
pre { background: #FFF5F8; border-left: 3px solid #E75480;
      padding: 4pt 6pt; overflow: hidden; font-size: 7.4pt; }
pre code { background: none; color: #3d1f2b; }
img { max-width: 62%; display: block; margin: 4pt auto; }
img[alt="Brute force vs indexes"] { max-width: 100%; }
blockquote { border-left: 3px solid #F7A8C4; margin: 0; padding-left: 8pt; }
"""

html = ("<!doctype html><html><head><meta charset='utf-8'>"
        "<title>MeridaSearch - Technical Report</title><style>"
        + CSS + "</style></head><body>" + body + "</body></html>")

(ROOT / "REPORT.html").write_text(html, encoding="utf-8")
print("wrote", ROOT / "REPORT.html")
