#!/bin/bash
set -eu
cd "$(dirname "$0")"
.venv/bin/python - <<'PY'
from wizard import file
from pathlib import Path
from datetime import datetime
from feedback import update
import os
os.umask(0o077)
profile=file("이전 profile.json")
original=Path(file("수정 전 edit.csv"))
edited=Path(file("직접 검토 및 승인한 revised.csv"))
folder=Path.home()/"Documents"/datetime.now().strftime("Director-Approved-%Y%m%d-%H%M%S")
folder.mkdir(mode=0o700)
update(profile,original,edited,folder/"profile.json")
print("새 프로필",folder/"profile.json")
PY
