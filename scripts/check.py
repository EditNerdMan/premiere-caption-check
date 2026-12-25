from pathlib import Path
from hashlib import sha256
import json, re, zipfile, os
from urllib.parse import unquote
root=Path(__file__).resolve().parents[1]
os.chdir(root)
panel=Path('panel')
manifest=json.loads((panel/'manifest.json').read_text())
version=manifest['version']
pkg=Path('packages')
ccx=pkg/('EditNerdMan-Caption-Check-'+version+'.ccx')
def check(ok,what):
    if not ok: raise ValueError(what)
check(manifest['id']=='studio.sungjin.captioncheck','Unexpected plugin ID')
digest=sha256(ccx.read_bytes()).hexdigest()
check((pkg/'SHA256SUMS').read_text().strip()==digest+'  '+ccx.name,'CCX checksum')
files={'manifest.json','main.js','audit.js','index.html'}
with zipfile.ZipFile(ccx) as z:
    check(z.testzip() is None and sorted(z.namelist())==sorted(files),'CCX entries')
    for n in files: check(z.read(n)==(panel/n).read_bytes(),n)
check({p.name for p in panel.iterdir() if not p.name.startswith('.')}==files,'Panel contents')
for p in Path('.').rglob('*.md'):
    if '.git' in p.parts:continue
    for url in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if url.startswith(('https://','#')):continue
        q=(p.parent/unquote(url.split('#')[0])).resolve()
        check(root in q.parents and q.is_file(),(p,url))
print('OK',version,digest,'CCX content and relative links verified')
