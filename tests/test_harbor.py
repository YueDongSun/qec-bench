"""Harbor reward file, image pins, and the shared task templates."""

import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from qecbench.repo import repo_root
from qecbench.taskfmt.harbor import (
    APP_OUTPUT_PATH,
    BASE_PYTHON_IMAGE,
    OUTPUT_DIR_ENV,
    PASS_REWARD,
    PYTEST_PIN,
    STACK_PINS,
    TESTS_DIR_ENV,
    VERIFIER_LOG_DIR_ENV,
    output_json_path,
)
from qecbench.taskfmt.reward import RewardError, parse_reward_text
from qecbench.taskfmt.run import run_task
from qecbench.taskfmt.scaffold import create_task
from qecbench.taskfmt.validate import TaskFormatError, check_task_base, validate_task_dir


def test_task_base_image_records_the_stack() -> None:
    check_task_base(repo_root())
    text = (repo_root() / "docker" / "task_base" / "Dockerfile").read_text(encoding="utf-8")
    assert text.startswith(f"FROM {BASE_PYTHON_IMAGE}\n")
    assert "--require-hashes" in text
    locked = (repo_root() / "docker" / "task_base" / "requirements.txt").read_text(encoding="utf-8")
    for pin in STACK_PINS:
        assert pin in locked


def test_smoke_task_uses_shared_templates() -> None:
    templates = repo_root() / "src" / "qecbench" / "taskfmt" / "templates"
    task = repo_root() / "tasks" / "example_000_smoke"
    assert (task / "environment" / "Dockerfile").read_text(encoding="utf-8") == (
        templates / "environment.Dockerfile"
    ).read_text(encoding="utf-8")
    assert (task / "tests" / "Dockerfile").read_text(encoding="utf-8") == (
        templates / "tests.Dockerfile"
    ).read_text(encoding="utf-8")
    assert (task / "tests" / "test.sh").read_text(encoding="utf-8") == (
        templates / "test.sh"
    ).read_text(encoding="utf-8")
    assert (task / "tests" / "requirements.txt").read_text(encoding="utf-8") == (
        templates / "verifier-requirements.txt"
    ).read_text(encoding="utf-8")
    assert PYTEST_PIN in (task / "tests" / "requirements.txt").read_text(encoding="utf-8")


def test_pytest_pin_matches_the_dev_group() -> None:
    project = tomllib.loads((repo_root() / "pyproject.toml").read_text(encoding="utf-8"))
    dev = project["dependency-groups"]["dev"]
    assert isinstance(dev, list)
    pytest_pins = [item for item in dev if isinstance(item, str) and item.startswith("pytest==")]
    assert pytest_pins == [PYTEST_PIN]


def test_output_path_uses_the_host_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(OUTPUT_DIR_ENV, str(tmp_path))
    assert output_json_path() == tmp_path / "output.json"


def test_output_path_defaults_to_the_container_workdir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(OUTPUT_DIR_ENV, raising=False)
    assert output_json_path() == Path(APP_OUTPUT_PATH)


def test_parse_reward_text() -> None:
    assert parse_reward_text("1\n") == PASS_REWARD
    assert parse_reward_text("0\n") == 0.0
    with pytest.raises(RewardError, match="empty"):
        parse_reward_text(" \n")
    with pytest.raises(RewardError, match="not a number"):
        parse_reward_text("nope")
    with pytest.raises(RewardError, match="not finite"):
        parse_reward_text("nan")


def test_scaffold_reward_file(tmp_path: Path) -> None:
    created = create_task("example_003_reward", root=tmp_path)
    log_dir = tmp_path / "logs"
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    env = os.environ.copy()
    env[OUTPUT_DIR_ENV] = str(output_dir)
    env[VERIFIER_LOG_DIR_ENV] = str(log_dir)
    env[TESTS_DIR_ENV] = str(created / "tests")
    empty = subprocess.run(
        ["bash", str(created / "tests" / "test.sh")],
        cwd=repo_root(),
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert empty.returncode == 0
    assert (log_dir / "reward.txt").read_text(encoding="utf-8") == "0\n"
    assert run_task(created, empty=False, stream=False) == 0


def test_stale_schema_version_is_rejected(tmp_path: Path) -> None:
    task_dir = tmp_path / "example_000_smoke"
    source = repo_root() / "tasks" / "example_000_smoke"
    task_dir.mkdir()
    for relative in (
        "instruction.md",
        "environment/Dockerfile",
        "solution/solve.sh",
        "tests/test.sh",
        "tests/test_outputs.py",
        "tests/Dockerfile",
    ):
        destination = task_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text((source / relative).read_text(encoding="utf-8"), encoding="utf-8")
    (task_dir / "task.toml").write_text(
        'schema_version = "1.0"\nid = "example_000_smoke"\n',
        encoding="utf-8",
    )
    with pytest.raises(TaskFormatError, match="schema_version"):
        validate_task_dir(task_dir)


def test_scaffold_is_a_separate_verifier_package(tmp_path: Path) -> None:
    created = create_task("example_002_harbor", root=tmp_path)
    spec = validate_task_dir(created)
    assert spec.format_demo is False
    text = (created / "task.toml").read_text(encoding="utf-8")
    assert 'schema_version = "1.4"' in text
    assert 'environment_mode = "separate"' in text
    assert 'network_mode = "no-network"' in text
    assert (created / "tests" / "test.sh").is_file()
