"""Verify the three distributed panels offline, independently of development builds."""
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote
import zipfile

ROOT = Path(__file__).resolve().parents[1]
COMMON = {'manifest.json', 'main.js', 'audit.js', 'index.html'}
# Lab source advances independently. Never compare its installed preview to a newer build.
PACKAGES = [
    ('EditNerdMan-Caption-Check-', 'panel', 'studio.sungjin.captioncheck',
     'sungjinCaptionCheck', '27.0.0', COMMON),
    ('preview26/Caption-Diff-26-Preview-', 'preview26', 'com.editnerdman.captiondiff26',
     'captionDiff26', '26.0.0', COMMON | {'diff.js'}),
    ('lab26/Caption-Diff-26-Lab-', None, 'com.editnerdman.captiondiff26lab',
     'captionDiff26Lab', '26.0.0', COMMON | {'diff.js', 'align.js'}),
]


def check(ok, what):
    if not ok:
        raise ValueError(what)


def verify_package(root, spec):
    prefix, source, plugin, panel, minimum, files = spec
    directory = (root / 'packages' / prefix).parent
    archives = list(directory.glob('*.ccx'))
    check(len(archives) == 1, plugin + ' expected one CCX')
    ccx = archives[0]
    digest = sha256(ccx.read_bytes()).hexdigest()
    checksum = (directory / 'SHA256SUMS').read_text(encoding='utf8').strip()
    check(checksum == digest + '  ' + ccx.name, plugin + ' checksum')
    with zipfile.ZipFile(ccx) as bundle:
        check(sorted(bundle.namelist()) == sorted(files) and bundle.testzip() is None,
              plugin + ' archive entries')
        manifest = json.loads(bundle.read('manifest.json'))
        version = manifest['version']
        check(re.fullmatch(r'\d+\.\d+\.\d+', version) and
              ccx == root / 'packages' / (prefix + version + '.ccx'), plugin + ' version')
        check(manifest['manifestVersion'] == 5 and manifest['main'] == 'index.html',
              plugin + ' manifest')
        check(manifest['id'] == plugin, plugin + ' plugin ID')
        check([(entry['type'], entry['id']) for entry in manifest['entrypoints']] ==
              [('panel', panel)], plugin + ' panel ID')
        check(manifest['host'] == {'app': 'premierepro', 'minVersion': minimum},
              plugin + ' host')
        check(manifest.get('requiredPermissions') == {'localFileSystem': 'request'},
              plugin + ' permissions')
        if source:
            folder = root / source
            check({p.name for p in folder.iterdir() if not p.name.startswith('.')} == files,
                  plugin + ' source entries')
            for name in files:
                check(bundle.read(name) == (folder / name).read_bytes(), plugin + ' ' + name)
    return version, digest


def main():
    for field in (2, 3):
        check(len({spec[field] for spec in PACKAGES}) == len(PACKAGES), 'Duplicate ID')
    for spec in PACKAGES:
        version, digest = verify_package(ROOT, spec)
        print('OK', spec[2], version, digest)
    for path in ROOT.rglob('*.md'):
        if '.git' in path.parts:
            continue
        for url in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf8')):
            if url.startswith(('https://', '#')):
                continue
            target = (path.parent / unquote(url.split('#')[0])).resolve()
            check(ROOT in target.parents and target.is_file(), (path, url))
    print('CCX content and relative links verified')


if __name__ == '__main__':
    main()
