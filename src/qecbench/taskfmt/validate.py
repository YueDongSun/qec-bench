"""Structural checks for a Harbor task directory.

The directory contract is ``docs/adr/0002-task-format.md`` as amended by
``docs/adr/0004-harbor-task-package.md``.
"""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from qecbench.taskfmt.harbor import (
    BASE_PYTHON_IMAGE,
    PYTEST_PIN,
    SCHEMA_VERSION,
    STACK_PINS,
    TASK_BASE_IMAGE,
    UV_IMAGE,
)

_NUMBER_GROUP = re.compile(r"_([0-9]{3})_")
_SNAKE = re.compile(r"[a-z][a-z0-9_]*")
_SPEC_REFERENCE = re.compile(r"spec/[A-Za-z0-9_./-]+#[A-Za-z0-9-]+")
_FROM = re.compile(r"^FROM\s+(\S+)\s*$")
_LOCKED_REQUIREMENT = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)==([^;\s\\]+)")
_DIFFICULTIES = frozenset({"easy", "medium", "hard"})
_STATUSES = frozenset({"draft", "ready"})
_LEGACY_KEYS = frozenset(
    {
        "id",
        "family",
        "difficulty",
        "spec_reference",
        "author",
        "status",
        "format_demo",
        "timeouts",
    }
)

# Re-exported for callers that still import the Python base image name.
BASE_IMAGE = BASE_PYTHON_IMAGE


class TaskFormatError(Exception):
    """A task directory does not match ADR 0002 and ADR 0004."""


@dataclass(frozen=True)
class TaskSpec:
    """Fields required by the task format.

    ``run_sec`` is an engineering timeout in seconds, not a physical duration.
    See ``docs/adr/0004-harbor-task-package.md``.
    """

    task_id: str
    family: str
    difficulty: str
    spec_reference: str
    run_sec: int
    author: str
    status: str
    format_demo: bool


def parse_task_id(task_id: str) -> tuple[str, str, str]:
    """Return ``(family, number, slug)`` for ``<family>_<nnn>_<slug>``.

    Exactly one three-digit group is allowed, so ``cf_t2_001_laf3_er_levels``
    parses as family ``cf_t2``.
    """
    groups = list(_NUMBER_GROUP.finditer(task_id))
    if len(groups) != 1:
        raise TaskFormatError(f"{task_id} must match <family>_<nnn>_<slug> with one 3-digit group")
    group = groups[0]
    family = task_id[: group.start()]
    slug = task_id[group.end() :]
    if _SNAKE.fullmatch(family) is None or _SNAKE.fullmatch(slug) is None:
        raise TaskFormatError(f"{task_id} must be snake_case <family>_<nnn>_<slug>")
    return family, group.group(1), slug


def _read_toml(path: Path) -> dict[str, object]:
    with path.open("rb") as handle:
        loaded = cast(dict[str, object], tomllib.load(handle))
    return loaded


def _require_str(data: dict[str, object], key: str, task_id: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or value.strip() == "":
        raise TaskFormatError(f"{task_id}: {key} must be a non-empty string")
    return value


def _require_table(data: dict[str, object], key: str, task_id: str) -> dict[str, object]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise TaskFormatError(f"{task_id}: {key} must be a table")
    return cast(dict[str, object], value)


def _positive_seconds(value: object, task_id: str, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TaskFormatError(f"{task_id}: {label} must be a positive number of seconds")
    if isinstance(value, float) and not value.is_integer():
        raise TaskFormatError(f"{task_id}: {label} must be a whole number of seconds")
    seconds = int(value)
    if seconds <= 0:
        raise TaskFormatError(f"{task_id}: {label} must be a positive number of seconds")
    return seconds


def _reject_legacy_keys(data: dict[str, object], task_id: str) -> None:
    found = sorted(_LEGACY_KEYS & set(data))
    if found:
        joined = ", ".join(found)
        raise TaskFormatError(
            f"{task_id}: move {joined} under [metadata] or Harbor tables (ADR 0004)"
        )


def _load_metadata(
    data: dict[str, object], task_dir: Path
) -> tuple[str, str, str, str, str, str, bool]:
    metadata = _require_table(data, "metadata", task_dir.name)
    task_id = _require_str(metadata, "id", task_dir.name)
    if task_dir.name != task_id:
        raise TaskFormatError(f"{task_dir.name}: directory name must equal id {task_id}")
    family, _number, _slug = parse_task_id(task_id)
    declared_family = _require_str(metadata, "family", task_id)
    if declared_family != family:
        raise TaskFormatError(f"{task_id}: family must be {family}")
    difficulty = _require_str(metadata, "difficulty", task_id)
    if difficulty not in _DIFFICULTIES:
        raise TaskFormatError(f"{task_id}: difficulty must be easy, medium, or hard")
    spec_reference = _require_str(metadata, "spec_reference", task_id)
    if _SPEC_REFERENCE.fullmatch(spec_reference) is None:
        raise TaskFormatError(f"{task_id}: spec_reference must be spec/<file>.md#<anchor>")
    author = _require_str(metadata, "author", task_id)
    status = _require_str(metadata, "status", task_id)
    if status not in _STATUSES:
        raise TaskFormatError(f"{task_id}: status must be draft or ready")
    format_demo = False
    if "format_demo" in metadata:
        flag = metadata["format_demo"]
        if not isinstance(flag, bool):
            raise TaskFormatError(f"{task_id}: format_demo must be a boolean")
        format_demo = flag
    if format_demo and status == "ready":
        raise TaskFormatError(f"{task_id}: a format demo cannot be status ready")
    return task_id, family, difficulty, spec_reference, author, status, format_demo


def _check_harbor_tables(data: dict[str, object], task_id: str) -> int:
    task = _require_table(data, "task", task_id)
    name = _require_str(task, "name", task_id)
    if name != f"qecbench/{task_id}":
        raise TaskFormatError(f"{task_id}: task.name must be qecbench/{task_id}")
    verifier = _require_table(data, "verifier", task_id)
    run_sec = _positive_seconds(verifier.get("timeout_sec"), task_id, "verifier.timeout_sec")
    if verifier.get("environment_mode") != "separate":
        raise TaskFormatError(f"{task_id}: verifier.environment_mode must be separate")
    _require_no_network(verifier, task_id, "verifier.network_mode")
    verifier_environment = _require_table(verifier, "environment", task_id)
    _require_no_network(verifier_environment, task_id, "verifier.environment.network_mode")
    agent = _require_table(data, "agent", task_id)
    _positive_seconds(agent.get("timeout_sec"), task_id, "agent.timeout_sec")
    environment = _require_table(data, "environment", task_id)
    _require_no_network(environment, task_id, "environment.network_mode")
    _positive_seconds(
        environment.get("build_timeout_sec"),
        task_id,
        "environment.build_timeout_sec",
    )
    _check_artifacts(data, task_id)
    return run_sec


def _require_no_network(table: dict[str, object], task_id: str, label: str) -> None:
    if table.get("network_mode") != "no-network":
        raise TaskFormatError(f"{task_id}: {label} must be no-network")


def _check_artifacts(data: dict[str, object], task_id: str) -> None:
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) == 0:
        raise TaskFormatError(f"{task_id}: artifacts must be a non-empty list")
    for item in artifacts:
        if not isinstance(item, str) or not item.startswith("/"):
            raise TaskFormatError(f"{task_id}: artifacts entries must be absolute container paths")


def load_task_spec(task_dir: Path) -> TaskSpec:
    """Read ``task.toml`` and check its fields against the directory name."""
    path = task_dir / "task.toml"
    if not path.is_file():
        raise TaskFormatError(f"{task_dir}: missing task.toml")
    data = _read_toml(path)
    schema_version = _require_str(data, "schema_version", task_dir.name)
    if schema_version != SCHEMA_VERSION:
        raise TaskFormatError(f"{task_dir.name}: schema_version must be {SCHEMA_VERSION}")
    _reject_legacy_keys(data, task_dir.name)
    task_id, family, difficulty, spec_reference, author, status, format_demo = _load_metadata(
        data, task_dir
    )
    run_sec = _check_harbor_tables(data, task_id)
    return TaskSpec(
        task_id=task_id,
        family=family,
        difficulty=difficulty,
        spec_reference=spec_reference,
        run_sec=run_sec,
        author=author,
        status=status,
        format_demo=format_demo,
    )


def _require_file(task_dir: Path, relative: str) -> Path:
    path = task_dir / relative
    if not path.is_file():
        raise TaskFormatError(f"{task_dir.name}: missing {relative}")
    return path


def _image_from_dockerfile(text: str, label: str) -> str:
    images = [
        match.group(1) for line in text.splitlines() if (match := _FROM.match(line)) is not None
    ]
    if len(images) != 1:
        raise TaskFormatError(f"{label}: Dockerfile must contain one FROM line")
    image = images[0]
    if ":" not in image:
        raise TaskFormatError(f"{label}: base image {image} is not pinned")
    tag = image.split(":", 1)[1]
    if tag in {"", "latest"} or not any(char.isdigit() for char in tag):
        raise TaskFormatError(f"{label}: base image tag {tag} is not pinned")
    return image


def _check_task_dockerfile(task_dir: Path, relative: str) -> None:
    text = _require_file(task_dir, relative).read_text(encoding="utf-8")
    image = _image_from_dockerfile(text, f"{task_dir.name}: {relative}")
    if image != TASK_BASE_IMAGE:
        raise TaskFormatError(f"{task_dir.name}: {relative} must use {TASK_BASE_IMAGE}")


def _check_agent_dockerfile(task_dir: Path) -> None:
    _check_task_dockerfile(task_dir, "environment/Dockerfile")
    text = (task_dir / "environment" / "Dockerfile").read_text(encoding="utf-8")
    for forbidden in ("tests/test.sh", "tests/test_outputs.py", "solution/solve.sh"):
        if forbidden in text:
            raise TaskFormatError(
                f"{task_dir.name}: environment/Dockerfile must not copy {forbidden}"
            )


def _locked_requirement_names(text: str, label: str) -> set[str]:
    pins: set[str] = set()
    saw_hash = False
    for raw in text.splitlines():
        line = raw.strip()
        if line == "" or line.startswith("#"):
            continue
        if line.startswith("--hash="):
            saw_hash = True
            continue
        if line.endswith("\\"):
            line = line[:-1].strip()
        match = _LOCKED_REQUIREMENT.match(line)
        if match is None:
            raise TaskFormatError(f"{label}: unpinned requirement line {raw!r}")
        pins.add(f"{match.group(1)}=={match.group(2)}")
    if not saw_hash:
        raise TaskFormatError(f"{label}: requirements lock has no hashes")
    if not pins:
        raise TaskFormatError(f"{label}: requirements lock is empty")
    return pins


def _check_verifier_dockerfile(task_dir: Path) -> None:
    relative = "tests/Dockerfile"
    _check_task_dockerfile(task_dir, relative)
    text = (task_dir / relative).read_text(encoding="utf-8")
    if "--require-hashes" not in text or "requirements.txt" not in text:
        raise TaskFormatError(
            f"{task_dir.name}: tests/Dockerfile must install requirements.txt with --require-hashes"
        )
    if "COPY . /tests/" not in text:
        raise TaskFormatError(f"{task_dir.name}: tests/Dockerfile must copy tests to /tests/")
    requirements = task_dir / "tests" / "requirements.txt"
    if not requirements.is_file():
        raise TaskFormatError(f"{task_dir.name}: missing tests/requirements.txt")
    locked = _locked_requirement_names(
        requirements.read_text(encoding="utf-8"),
        f"{task_dir.name}: tests/requirements.txt",
    )
    if PYTEST_PIN not in locked:
        raise TaskFormatError(f"{task_dir.name}: tests/requirements.txt must pin {PYTEST_PIN}")


def _check_test_script(task_dir: Path) -> None:
    text = _require_file(task_dir, "tests/test.sh").read_text(encoding="utf-8")
    if not text.startswith("#!/usr/bin/env bash\n"):
        raise TaskFormatError(f"{task_dir.name}: tests/test.sh must start with a bash shebang")
    for snippet in ("/logs/verifier", "reward.txt", "test_outputs.py"):
        if snippet not in text:
            raise TaskFormatError(f"{task_dir.name}: tests/test.sh must reference {snippet}")


def validate_task_dir(task_dir: Path) -> TaskSpec:
    """Check one task directory. Raise ``TaskFormatError`` on the first miss."""
    spec = load_task_spec(task_dir)
    instruction = _require_file(task_dir, "instruction.md").read_text(encoding="utf-8")
    if instruction.strip() == "":
        raise TaskFormatError(f"{spec.task_id}: instruction.md is empty")
    _check_agent_dockerfile(task_dir)
    _check_verifier_dockerfile(task_dir)
    _require_file(task_dir, "solution/solve.sh")
    _check_test_script(task_dir)
    _require_file(task_dir, "tests/test_outputs.py")
    return spec


def check_task_base(root: Path) -> None:
    """Check the shared task image installs a hashed lock of the QEC stack."""
    path = root / "docker" / "task_base" / "Dockerfile"
    if not path.is_file():
        raise TaskFormatError(f"missing {path}")
    text = path.read_text(encoding="utf-8")
    image = _image_from_dockerfile(text, "docker/task_base/Dockerfile")
    if image != BASE_PYTHON_IMAGE:
        raise TaskFormatError(f"task base image must be {BASE_PYTHON_IMAGE}")
    if UV_IMAGE not in text:
        raise TaskFormatError(f"task base image must copy uv from {UV_IMAGE}")
    if "--require-hashes" not in text or "docker/task_base/requirements.txt" not in text:
        raise TaskFormatError(
            "task base image must install docker/task_base/requirements.txt with --require-hashes"
        )
    if "uv pip install --system --no-deps ." not in text:
        raise TaskFormatError("task base image must install qecbench with --no-deps")
    if "import stim, pymatching, mitiq, qecbench" not in text:
        raise TaskFormatError("task base image must import the stack and qecbench")
    requirements = root / "docker" / "task_base" / "requirements.txt"
    if not requirements.is_file():
        raise TaskFormatError(f"missing {requirements}")
    locked = _locked_requirement_names(
        requirements.read_text(encoding="utf-8"),
        "docker/task_base/requirements.txt",
    )
    for pin in STACK_PINS:
        if pin not in locked:
            raise TaskFormatError(f"task image lock is missing {pin}")


def task_dirs(root: Path) -> list[Path]:
    """Return task directories under ``root/tasks`` in name order."""
    parent = root / "tasks"
    if not parent.is_dir():
        raise TaskFormatError(f"missing {parent}")
    return sorted(
        path for path in parent.iterdir() if path.is_dir() and not path.name.startswith(".")
    )
