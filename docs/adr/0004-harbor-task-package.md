# 0004. Harbor task package

## Status

Accepted

## Context

ADR 0002 defined a Terminal-Bench-style directory and a host runner. The
current Harbor task format (public docs and the `harbor` task template,
checked on 2026-12-04) is a package with schema version 1.4, `instruction.md`,
`environment/`, `solution/solve.sh`, and `tests/test.sh`. Harbor 0.28.0
accepted the smoke `task.toml`, and `harbor lint` reported no findings. The verifier must write a number to `/logs/verifier/reward.txt`
or `/logs/verifier/reward.json`. New tasks use a separate verifier image so
hidden tests are not in the agent image. `tasks/` is an implicit dataset:
`harbor run -p tasks/<task_id> -a oracle`.

The older Terminal-Bench names `task.yaml`, `run-tests.sh`, and a root
`docker-compose.yaml` are not the live format.

`example_000_smoke` stays a harness check. It is not a scientific task.
`spec/` still has no noise model, tolerance, or acceptance rule.

## Decision

`task.toml` uses Harbor schema 1.4. Qecbench fields live under `[metadata]`,
which Harbor treats as author metadata: `id`, `family`, `difficulty`,
`spec_reference`, `author`, `status`, and `format_demo`. `[task].name` is
`qecbench/<id>`. Timeouts are whole seconds: `[verifier].timeout_sec`,
`[agent].timeout_sec`, and `[environment].build_timeout_sec`.

The verifier is separate (`environment_mode = "separate"`). `tests/Dockerfile`
starts from the shared task image, pins `pytest` with `==`, and copies the
build context to `/tests`. `tests/test.sh` runs `tests/test_outputs.py` and
writes `/logs/verifier/reward.txt`. A harness pass writes `1`. A harness fail
writes `0`. Host runs may set `QECBENCH_TESTS_DIR` and
`QECBENCH_VERIFIER_LOG_DIR`; when those are unset the script uses `/tests` and
`/logs/verifier`.

`artifacts` lists absolute container paths the separate verifier needs. The
format demo and the scaffolder declare `/app/output.json`.

`[environment].network_mode`, `[verifier].network_mode`, and
`[verifier.environment].network_mode` are `no-network`. That is the test-time
network rule from ADR 0002. Image builds happen before the sandbox starts.

The agent image and the verifier image are `qecbench-task-base:0.0.0`, built
from the repository root:

```bash
docker build -f docker/task_base/Dockerfile -t qecbench-task-base:0.0.0 .
```

The image's Python base is `python:3.12.12-slim-bookworm`. It installs
`docker/task_base/requirements.txt` with `uv pip install --require-hashes`,
then this package. That file is a hashed lock. Its direct pins are
`stim==1.16.0`, `pymatching==2.4.0`, `mitiq==1.1.0`, and `cirq-core==1.6.1`.
Every transitive package in the lock is an exact version with hashes, so a
rebuild does not resolve them again. Those direct pins are engineering pins,
not physical constants. They are the versions already recorded for this
repository, and each release accepts Python 3.12. `cirq-core` is mitiq's
frontend. qiskit is not installed. mitiq is GPL-3.0 and is installed in the
image; it is not vendored. The verifier image installs
`tests/requirements.txt` the same way. That lock pins `pytest==9.2.0` and
its dependencies. The uv binary is copied from `ghcr.io/astral-sh/uv:0.9.7`,
the tag in Harbor's current task template. The agent Dockerfile must not
copy `tests/test.sh`, `tests/test_outputs.py`, or `solution/solve.sh`.

The host runner still sets `TASK_OUTPUT_DIR` as a stand-in for `/app`.
`qecbench.taskfmt.harbor.output_json_path` reads that variable when it is
set, and otherwise returns `/app/output.json`. `make validate` runs
`tests/test.sh` on the host. The solution must produce reward `1`. A run
without `solve.sh` must not. A missing `reward.txt` is a `TaskFormatError`.
The runner does not build Docker and does not enforce the network policy.

`tools/new_task.py` scaffolds this package. The placeholder solution writes
`{"scaffold_token": 1}`. That token is not a physical observable. Replace
`tests/test_outputs.py` with a check that loads a named tolerance from
`spec/TOLERANCES.md` before `status = "ready"`. A format demo cannot be
`status = "ready"`.

Public additions: `check_task_base`. Existing public names `payload`,
`validate_task_dir`, `run_task`, `check_all`, and `create_task` stay.

## Consequences

`harbor` is not a project dependency. `harbor run` and `harbor lint` are
manual checks. A scientific task is still blocked on `spec/`. Changing this
package layout needs a new ADR.
