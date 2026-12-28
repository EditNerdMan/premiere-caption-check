"""Exercise invalid metadata only in disposable copies of the published archives."""
import json, sys, tempfile, zipfile
from pathlib import Path
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.check import ROOT, PACKAGES, verify_package

for spec in PACKAGES:
    version, _ = verify_package(ROOT, spec)
    relative = Path('packages') / (spec[0] + version + '.ccx')
    with zipfile.ZipFile(ROOT / relative) as original:
        data = {name: original.read(name) for name in original.namelist()}
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / relative
        copy.parent.mkdir(parents=True)
        for key, value, reason in [
            ('id', 'other', 'plugin ID'),
            ('entrypoints', [{'id':'other','type':'panel'}], 'panel ID'),
            ('host', {'app':'premierepro','minVersion':'1.0.0'}, 'host'),
            ('requiredPermissions', {}, 'permissions'),
            ('version', '0.0.0', 'version'),
        ]:
            manifest = json.loads(data['manifest.json'])
            manifest[key] = value
            with zipfile.ZipFile(copy, 'w') as bundle:
                for name, raw in data.items():
                    bundle.writestr(name, json.dumps(manifest) if name=='manifest.json' else raw)
            digest = sha256(copy.read_bytes()).hexdigest()
            copy.with_name('SHA256SUMS').write_text(digest + '  ' + copy.name)
            try:
                verify_package(Path(tmp), spec)
            except ValueError as error:
                if not str(error).endswith(reason):
                    raise
            else:
                raise AssertionError(reason)
    print(spec[2])
