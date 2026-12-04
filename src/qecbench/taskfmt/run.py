"""Run a task solution, or a do-nothing directory, against its Harbor verifier."""

import os
import subprocess
import tempfile
from pathlib import Path

from qecbench.repo import repo_root
from qecbench.taskfmt.harbor import PASS_REWARD, TESTS_DIR_ENV, VERIFIER_LOG_DIR_ENV
from qecbench.taskfmt.reward import parse_reward_text
from qecbench.taskfmt.validate import (
    TaskFormatError,
    check_task_base,
    task_dirs,
    validate_task_dir,
)


def run_task(task_dir: Path, *, empty: bool, stream: bool = True) -> int:
    """Return ``0`` when ``tests/test.sh`` writes reward ``1``.

    When ``empty`` is false, ``solution/solve.sh`` runs first and a non-zero
    exit from that script is returned without calling the verifier.
    ``TASK_OUTPUT_DIR`` is a fresh stand-in for ``/app``. The timeouts in
    ``task.toml`` are not applied here; Harbor applies them in a container.
    ``stream`` prints the verifier. ``make validate`` turns it off for the
    do-nothing run, whose reward ``0`` is the expected result.

    A missing ``reward.txt`` is a ``TaskFormatError``. Reward values other
    than ``1`` return ``1``. See ``docs/adr/0004-harbor-task-package.md``.
    """
    with tempfile.TemporaryDirectory(prefix="qecbench-") as tmp:
        root = Path(tmp)
        output_dir = root / "app"
        log_dir = root / "verifier"
        output_dir.mkdir()
        log_dir.mkdir()
        env = os.environ.copy()
        env["TASK_OUTPUT_DIR"] = str(output_dir)
        env[VERIFIER_LOG_DIR_ENV] = str(log_dir)
        env[TESTS_DIR_ENV] = str(task_dir / "tests")
        if not empty:
            solution = subprocess.run(
                ["bash", str(task_dir / "solution" / "solve.sh")],
                cwd=task_dir,
                env=env,
                check=False,
            )
            if solution.returncode != 0:
                return solution.returncode
        verifier = subprocess.run(
            ["bash", str(task_dir / "tests" / "test.sh")],
            cwd=repo_root(),
            env=env,
            check=False,
            capture_output=not stream,
            text=True,
        )
        reward_path = log_dir / "reward.txt"
        if not reward_path.is_file():
            raise TaskFormatError(f"{task_dir.name}: tests/test.sh did not write reward.txt")
        reward = parse_reward_text(reward_path.read_text(encoding="utf-8"))
        if verifier.returncode != 0:
            return verifier.returncode
        if reward == PASS_REWARD:
            return 0
        return 1


def check_all(root: Path) -> None:
    """Validate every task, require reward 1 with the solution, and reward 0 without it."""
    check_task_base(root)
    directories = task_dirs(root)
    if not directories:
        raise TaskFormatError(f"no tasks under {root / 'tasks'}")
    for task_dir in directories:
        spec = validate_task_dir(task_dir)
        print(f"validate {spec.task_id}: structure ok")
        solution_code = run_task(task_dir, empty=False)
        if solution_code != 0:
            raise TaskFormatError(f"{spec.task_id}: solution tests exited {solution_code}")
        print(f"validate {spec.task_id}: solution passed")
        empty_code = run_task(task_dir, empty=True, stream=False)
        if empty_code == 0:
            raise TaskFormatError(f"{spec.task_id}: do-nothing run passed tests")
        print(f"validate {spec.task_id}: do-nothing exited {empty_code}")
