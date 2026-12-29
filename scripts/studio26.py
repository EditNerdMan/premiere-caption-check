"""Rebuild the isolated 26.x UXP package from the tracked allowlist."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

src = Path(__file__).resolve().parents[1] / 'studio26'
names = ['manifest.json', 'index.html', 'main.js', 'host.js', 'queue.js', 'repair.js', 'speech.js', 'delivery.js', 'semantic.js', 'audit.js']
m = json.loads((src / names[0]).read_text())
assert m['id'] == 'com.editnerdman.captionstudio26'
assert m['host'] == {'app':'premierepro','minVersion':'26.0.0','maxVersion':'26.99.99'}
assert m['requiredPermissions'] == {'localFileSystem':'request'}
assert (src / 'audit.js').read_bytes() == (src.parent / 'preview26/audit.js').read_bytes()
dest = Path(sys.argv[1] if len(sys.argv)>1 else 'build-studio26')
dest.mkdir(exist_ok=True, parents=True)
path = dest / ('Caption-Studio-26-' + m['version'] + '.ccx')
with zipfile.ZipFile(path, 'w') as z:
    for name in names:
        z.writestr(zipfile.ZipInfo(name), (src / name).read_bytes())
with zipfile.ZipFile(path) as z:
    assert z.namelist() == names and not z.testzip()
    assert all(z.read(k) == (src / k).read_bytes() for k in names)
checksum = hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name
(dest / 'SHA256SUMS').write_text(checksum+'\n')
print(checksum)
