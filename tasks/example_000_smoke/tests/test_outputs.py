"""Hidden verifier for the format demo.

The expected object comes from the reference payload. It is not a tolerance
and not a physical observable. See docs/adr/0004-harbor-task-package.md.
"""

import json

from qecbench.reference.smoke import payload
from qecbench.taskfmt.harbor import output_json_path


def test_output_matches_format_demo_payload() -> None:
    observed = json.loads(output_json_path().read_text(encoding="utf-8"))
    assert observed == payload()
