set -e
cd "$(dirname "$0")/.."
SOFF=/root/.claude/skills/synced/2dbc49bc-c457-4e7d-affd-f9fbc02aa689_9221e2f2-605b-45fa-944f-a0c6758e320a/docx/scripts/office/soffice.py
render() { node word_assets/build_docx.js >/dev/null; zip -d Pricing_Orbital_Risk_Report.docx '*/' >/dev/null 2>&1 || true; python $SOFF --headless --convert-to pdf Pricing_Orbital_Risk_Report.docx >/dev/null 2>&1; }
rm -f word_assets/toc_pages.json; render
python3 - <<'PY'
import json,subprocess
heads=json.load(open("word_assets/headings.json"))
f="Pricing_Orbital_Risk_Report.pdf"
n=int([l for l in subprocess.run(["pdfinfo",f],capture_output=True,text=True).stdout.splitlines() if l.startswith("Pages")][0].split()[1])
pages=[subprocess.run(["pdftotext","-f",str(i),"-l",str(i),"-layout",f,"-"],capture_output=True,text=True).stdout for i in range(1,n+1)]
res={}; start=2
for h in heads:
    for i in range(start,n):
        if any(l.strip()==h for l in pages[i].splitlines()): res[h]=i+1; start=i; break
    else: print("NOT FOUND",h)
for key in json.load(open("word_assets/captions.json")):
    hits=[i for i in range(n) if any(l.strip().startswith(key) for l in pages[i].splitlines())]
    if hits: res[key]=hits[-1]+1
    else: print("NOT FOUND",key)
json.dump(res,open("word_assets/toc_pages.json","w")); print(res)
PY
render
pdfinfo Pricing_Orbital_Risk_Report.pdf | grep Pages
