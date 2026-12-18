"""Тайлангийн PDF-ээс гарчиг бүрийн хуудасны дугаарыг олж docs/report/mobile/pages.json-д бичнэ.

    soffice --headless --convert-to pdf docs/report/focus-mobile-tailan-F.CSM317.docx --outdir <dir>
    python scripts/mobile_report_pages.py <dir>/focus-mobile-tailan-F.CSM317.pdf
"""
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

work = Path(__file__).resolve().parent.parent / 'docs' / 'report' / 'mobile'
pages = [re.sub(r'\s+', '', p.extract_text()) for p in PdfReader(sys.argv[1]).pages]
headings = json.loads((work / 'headings.json').read_text(encoding='utf-8'))
# нүүр ба гарчгийн хуудсуудыг алгасна: их бие «2. ...» гарчгаар эхэлнэ
first = next(i for i, text in enumerate(pages) if i > 0 and 'ГАРЧИГ' not in text and re.sub(r'\s+', '', headings[0]['title']) in text)
found, at = {}, first
for h in headings:
    title = re.sub(r'\s+', '', h['title'])
    for i in range(at, len(pages)):
        if title in pages[i]:
            found[h['id']] = i - first + 1
            at = i
            break
(work / 'pages.json').write_text(json.dumps(found), encoding='utf-8')
print(f'{len(found)}/{len(headings)} гарчиг, их бие {len(pages) - first} хуудас')
