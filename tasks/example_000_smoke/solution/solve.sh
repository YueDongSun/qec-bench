#!/usr/bin/env bash
set -euo pipefail
python - <<'PY'
import json

from qecbench.reference.smoke import payload
from qecbench.taskfmt.harbor import output_json_path

destination = output_json_path()
destination.write_text(json.dumps(payload()), encoding="utf-8")
PY
