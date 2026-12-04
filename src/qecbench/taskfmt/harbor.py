"""Harbor paths and the pinned task-image stack.

Paths match Harbor's environment layout (``/logs/verifier/reward.txt``,
``/tests``, ``/app``). Timeouts are engineering limits in seconds, not
physical durations. Package pins are image pins, not physical constants.
See ``docs/adr/0004-harbor-task-package.md``.
"""

import os
from pathlib import Path

SCHEMA_VERSION = "1.4"
BASE_PYTHON_IMAGE = "python:3.12.12-slim-bookworm"
TASK_BASE_IMAGE = "qecbench-task-base:0.0.0"
UV_IMAGE = "ghcr.io/astral-sh/uv:0.9.7"
PYTEST_PIN = "pytest==9.2.0"

# Direct pins for docker/task_base/Dockerfile. cirq-core is mitiq's frontend.
# Versions are the ones already recorded for this repository and each release
# accepts Python 3.12. qiskit is not part of the image.
STACK_PINS: tuple[str, ...] = (
    "stim==1.16.0",
    "pymatching==2.4.0",
    "mitiq==1.1.0",
    "cirq-core==1.6.1",
)

APP_DIR = "/app"
OUTPUT_NAME = "output.json"
APP_OUTPUT_PATH = f"{APP_DIR}/{OUTPUT_NAME}"
HARBOR_TESTS_DIR = "/tests"
HARBOR_VERIFIER_DIR = "/logs/verifier"
HARBOR_REWARD_PATH = f"{HARBOR_VERIFIER_DIR}/reward.txt"

OUTPUT_DIR_ENV = "TASK_OUTPUT_DIR"
TESTS_DIR_ENV = "QECBENCH_TESTS_DIR"
VERIFIER_LOG_DIR_ENV = "QECBENCH_VERIFIER_LOG_DIR"

PASS_REWARD = 1.0
DEFAULT_RUN_SEC = 30
DEFAULT_BUILD_SEC = 600


def output_json_path() -> Path:
    """Return the task's ``output.json`` path.

    Harbor's working directory is ``/app``. The host runner sets
    ``TASK_OUTPUT_DIR`` to a stand-in for that directory. The file is not a
    physical observable. See ``docs/adr/0004-harbor-task-package.md``.
    """
    override = os.environ.get(OUTPUT_DIR_ENV)
    if override:
        return Path(override) / OUTPUT_NAME
    return Path(APP_OUTPUT_PATH)
