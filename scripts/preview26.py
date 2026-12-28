"""Build the independent preview without modifying the stable panel."""
import json, hashlib, sys, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent.parent
src = root / 'preview26'
manifest = json.loads((src/'manifest.json').read_text())
assert manifest['manifestVersion'] == 5
assert manifest['id'] == 'com.editnerdman.captiondiff26'
assert manifest['host'] == {'app':'premierepro','minVersion':'26.0.0'}
assert manifest['requiredPermissions'] == {'localFileSystem':'request'}
assert (src/'audit.js').read_bytes() == (root/'panel/audit.js').read_bytes()
names = ['manifest.json','index.html','main.js','audit.js','diff.js']
dest = Path(sys.argv[1] if len(sys.argv)>1 else 'build')
dest.mkdir(parents=True, exist_ok=True)
target = dest / ('Caption-Diff-26-Preview-'+manifest['version']+'.ccx')
with zipfile.ZipFile(target,'w') as z:
    for name in names:
        z.writestr(zipfile.ZipInfo(name), (src/name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(target) as z:
    assert z.namelist() == names and z.testzip() is None
    for name in names:
        assert z.read(name) == (src/name).read_bytes()
print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name)
