"""Create a draft Harbor task directory.

See ``docs/adr/0004-harbor-task-package.md``.
"""

from pathlib import Path

from qecbench.taskfmt.harbor import (
    APP_OUTPUT_PATH,
    DEFAULT_BUILD_SEC,
    DEFAULT_RUN_SEC,
    SCHEMA_VERSION,
)
from qecbench.taskfmt.validate import TaskFormatError, parse_task_id

_TEMPLATES = Path(__file__).resolve().parent / "templates"


def create_task(task_id: str, *, root: Path) -> Path:
    """Create ``tasks/<task_id>/`` and return that directory.

    The placeholder verifier is intentionally non-scientific. Replace it
    before setting ``status = "ready"``.
    """
    family, _number, _slug = parse_task_id(task_id)
    task_dir = root / "tasks" / task_id
    if task_dir.exists():
        raise TaskFormatError(f"{task_dir} already exists")
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "solution").mkdir()
    (task_dir / "tests").mkdir()
    (task_dir / "task.toml").write_text(_task_toml(task_id, family), encoding="utf-8")
    (task_dir / "instruction.md").write_text(_instruction(task_id), encoding="utf-8")
    _copy_template("environment.Dockerfile", task_dir / "environment" / "Dockerfile")
    _copy_template("tests.Dockerfile", task_dir / "tests" / "Dockerfile")
    _copy_template("verifier-requirements.txt", task_dir / "tests" / "requirements.txt")
    _copy_template("test.sh", task_dir / "tests" / "test.sh", executable=True)
    solve = task_dir / "solution" / "solve.sh"
    solve.write_text(_solve_script(), encoding="utf-8")
    solve.chmod(0o755)
    (task_dir / "tests" / "test_outputs.py").write_text(_verifier(), encoding="utf-8")
    return task_dir


def _copy_template(name: str, destination: Path, *, executable: bool = False) -> None:
    text = (_TEMPLATES / name).read_text(encoding="utf-8")
    destination.write_text(text, encoding="utf-8")
    if executable:
        destination.chmod(0o755)


def _task_toml(task_id: str, family: str) -> str:
    return "\n".join(
        [
            "# Draft scaffold. Not a scientific task. See docs/adr/0004-harbor-task-package.md.",
            f'schema_version = "{SCHEMA_VERSION}"',
            "",
            f'artifacts = ["{APP_OUTPUT_PATH}"]',
            "",
            "[task]",
            f'name = "qecbench/{task_id}"',
            'version = "0.0.0"',
            'description = "Draft scaffold. Not a scientific task."',
            'authors = [{ name = "qecbench" }]',
            'keywords = ["harness", "scaffold"]',
            "",
            "[metadata]",
            f'id = "{task_id}"',
            f'family = "{family}"',
            'difficulty = "easy"',
            'spec_reference = "spec/TASKS.md#task-families"',
            'author = "qecbench"',
            'status = "draft"',
            "format_demo = false",
            "",
            "[verifier]",
            f"timeout_sec = {DEFAULT_RUN_SEC}",
            'environment_mode = "separate"',
            'network_mode = "no-network"',
            "",
            "[verifier.environment]",
            'network_mode = "no-network"',
            "",
            "[agent]",
            f"timeout_sec = {DEFAULT_RUN_SEC}",
            "",
            "[environment]",
            f"build_timeout_sec = {DEFAULT_BUILD_SEC}",
            'network_mode = "no-network"',
            'workdir = "/app"',
            "",
        ]
    )


def _instruction(task_id: str) -> str:
    return "\n".join(
        [
            f"# {task_id}",
            "",
            "Draft scaffold. This is not a scientific task.",
            "",
            "Replace this instruction with the statement the agent under test should see.",
            "Do not include hidden-test details or answers.",
            "",
            f"The placeholder solution writes `{APP_OUTPUT_PATH}` with a scaffold token so the",
            "verifier is not vacuous. Replace `tests/test_outputs.py` with a deterministic",
            "check that loads a named tolerance from `spec/TOLERANCES.md` before setting",
            '`status = "ready"`. Keep `tests/test.sh` as the Harbor reward entrypoint.',
            "If the tolerance or convention is missing, open a `needs-science-decision`",
            "issue and stop.",
            "",
        ]
    )


def _solve_script() -> str:
    return "\n".join(
        [
            "#!/usr/bin/env bash",
            "set -euo pipefail",
            "python - <<'PY'",
            "import json",
            "",
            "from qecbench.taskfmt.harbor import output_json_path",
            "",
            "destination = output_json_path()",
            'destination.write_text(json.dumps({"scaffold_token": 1}), encoding="utf-8")',
            "PY",
            "",
        ]
    )


def _verifier() -> str:
    return "\n".join(
        [
            '"""Placeholder verifier for a draft task. Not a scientific check."""',
            "",
            "import json",
            "",
            "from qecbench.taskfmt.harbor import output_json_path",
            "",
            "SCAFFOLD_TOKEN = 1",
            "",
            "",
            "def test_scaffold_marker() -> None:",
            '    observed = json.loads(output_json_path().read_text(encoding="utf-8"))',
            '    assert observed == {"scaffold_token": SCAFFOLD_TOKEN}',
            "",
        ]
    )
