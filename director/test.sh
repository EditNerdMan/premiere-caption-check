#!/bin/bash
# macOS, Swift, ffmpeg, Python 3
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
tool="$PWD/director"
if [[ ! -x "$tool" ]]; then bash build.sh; fi
cd "$tmp"
"${FF:-ffmpeg}" -v error -f lavfi -i 'color=c=0x232e37:s=640x360:d=4:r=25' -f lavfi -i 'aevalsrc=if(between(t\,1.5\,1.58)\,0.5*sin(2*PI*830*t)\,0):s=48000:d=4' -c:v libx264 -c:a aac -movflags +faststart sample.mp4
"${FF:-ffmpeg}" -v error -i sample.mp4 -c:v copy -an muted.mp4
python3 - <<'PY' &
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
s=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
Path('port').write_text(str(s.server_port))
s.serve_forever()
PY
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
"$tool" sample.mp4 local 0 4 0.5
"$tool" "http://127.0.0.1:$(cat port)/sample.mp4" remote 0 4 0.5
"$tool" muted.mp4 silent 1 2 1
if "$tool" sample.mp4 local; then exit 1; fi
if "$tool" sample.mp4 invalid 0 1 0; then exit 1; fi
if "$tool" https://example.org/watch invalid; then exit 1; fi
python3 - <<'PY'
import json,pathlib
def read(name):
    path=pathlib.Path(name)
    assert '__REPORT__' not in (path/'index.html').read_text()
    return json.loads((path/'analysis.json').read_text())
a=read('local')
assert a==read('remote') and len(a['hits'])==1 and abs(a['hits'][0]['time']-1.5)<.03
assert a['samples']==8 and not a['cues'] and -7<a['hits'][0]['peakDBFS']<-5
s=read('silent')
assert not s['audio'] and not s['hits'] and s['samples']==2
print('Reference tests passed')
PY
