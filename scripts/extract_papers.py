"""Extract text of every PDF in papers/pdf to papers/extracted/*.txt and check the manifest title appears on page 1-2."""
import csv, pathlib, re, sys
from pypdf import PdfReader
sys.stdout.reconfigure(errors="replace")
ROOT = pathlib.Path(__file__).resolve().parents[1]
out = ROOT/"papers"/"extracted"; out.mkdir(exist_ok=True)
titles = {r["key"]: r["title"] for r in csv.DictReader(open(ROOT/"papers"/"manifest.csv", encoding="utf-8"))}
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
rows = []
for pdf in sorted((ROOT/"papers"/"pdf").glob("*.pdf")):
    r = PdfReader(str(pdf)); txt = "\n\f".join((p.extract_text() or "") for p in r.pages)
    txt = txt.encode("utf-8", "replace").decode("utf-8")
    (out/f"{pdf.stem}.txt").write_text(txt, encoding="utf-8")
    head = norm(" ".join(txt[:3000].split()))
    words = [w for w in norm(titles.get(pdf.stem, "")).split() if len(w) > 3]
    hit = sum(w in head for w in words) / max(1, len(words))
    rows.append([pdf.stem, len(r.pages), len(txt), round(hit, 2), "TITLE_MATCH" if hit >= 0.7 else "CHECK_MANUALLY"])
    print(rows[-1])
with open(ROOT/"papers"/"extract_report.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["key","pages","chars","title_word_hit","verdict"]); w.writerows(rows)
