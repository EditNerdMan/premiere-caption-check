"""Package the local matcher as a separate Premiere 26 experiment."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = root / 'preview26'
manifest = json.loads((src / 'manifest.json').read_bytes())
if (manifest['id'] != 'com.editnerdman.captiondiff26'
        or manifest['host'] != {'app': 'premierepro', 'minVersion': '26.0.0'}
        or manifest['requiredPermissions'] != {'localFileSystem': 'request'}):
    raise ValueError('Unexpected preview configuration')
manifest.update(id='com.editnerdman.captiondiff26lab',
                name='EditNerdMan Caption Diff 26 Lab', version='0.2.1')
panel, = manifest['entrypoints']
panel.update(id='captionDiff26Lab', label={'default': 'Caption Diff 26 Lab'})


def sample(side):
    path = root / 'examples' / ('shift-' + side + '.srt')
    return json.dumps(path.read_text(encoding='utf8'))


main = (root / 'lab26/main.js').read_text(encoding='utf8')
for side in ('original', 'revision'):
    marker = f'__{side.upper()}_SRT__'
    if main.count(marker) != 1:
        raise ValueError('Missing or duplicate sample placeholder')
    main = main.replace(marker, sample(side))
engine = (root / 'scripts/align.cjs').read_text(encoding='utf8')
engine = engine.replace("require('../preview26/", "require('./")
files = {name: (src / name).read_bytes() for name in ('index.html', 'audit.js', 'diff.js')}
files.update({'manifest.json': json.dumps(manifest, indent=2).encode(),
              'main.js': main.encode(), 'align.js': engine.encode()})
dest = Path(sys.argv[1] if len(sys.argv) > 1 else 'build-lab')
dest.mkdir(parents=True, exist_ok=True)
target = dest / ('Caption-Diff-26-Lab-' + manifest['version'] + '.ccx')
with zipfile.ZipFile(target, 'w') as z:
    for name, data in files.items():
        z.writestr(zipfile.ZipInfo(name), data)
with zipfile.ZipFile(target) as z:
    if set(z.namelist()) != set(files) or any(z.read(k) != v for k, v in files.items()):
        raise ValueError('Package mismatch')
print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name)
