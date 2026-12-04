# qec-bench

Execution-graded agent benchmark for quantum error correction and error mitigation.
A solver designs a decoder or code (Stim and PyMatching) or a mitigation routine
(mitiq). Grading uses logical error rate or expectation-value error against a
target, with the seeds and shot budgets in `spec/`. Those scientific definitions
are not written yet.

## Status

| Item | Status |
| --- | --- |
| M0 scaffold | merged (pull request #2) |
| `spec/` | headings and `TODO(owner)` only |
| Tasks | `example_000_smoke` format demo only |
| Harbor task package | `docs/adr/0004-harbor-task-package.md` |
| Task image | `docker/task_base/Dockerfile` (build not claimed here) |
| Reference solvers, verifier statistics | not started (blocked on `spec/`) |

## Quickstart

```bash
make setup && make check
```

`make check` is fmt-check, lint, typecheck, pytest, and `make validate`.

## Terminal-Bench / Harbor

Tasks are Harbor packages (`schema_version = "1.4"`). The layout, the reward
file, and the image baseline are in
[docs/adr/0004-harbor-task-package.md](docs/adr/0004-harbor-task-package.md).

`example_000_smoke` only checks the harness. The oracle writes
`/app/output.json` from `qecbench.reference.smoke.payload`. It is not a
scientific task and it states no physical result.

`harbor` is the Terminal-Bench runner. It is not a dependency of this
repository. Install it separately, build the task image, then run the oracle:

```bash
docker build -f docker/task_base/Dockerfile -t qecbench-task-base:0.0.0 .
harbor run -p tasks/example_000_smoke -a oracle
```

`harbor lint tasks/example_000_smoke` checks the package without a sandbox.
`make validate` runs `tests/test.sh` on the host. Reward `1` is required with
the solution, and reward `0` without it. That host run does not build the image
and does not apply the container network policy.

## Add a task

```bash
uv run python tools/new_task.py <family>_<nnn>_<slug>
```

The scaffold is a Harbor draft with a separate verifier and no test-time
network. Replace `instruction.md` with the statement the agent should see.
Do not put hidden-test details or answers in it. Replace
`tests/test_outputs.py` with a deterministic check that loads a named
tolerance from `spec/TOLERANCES.md` before setting `status = "ready"`.
Keep `tests/test.sh` writing `/logs/verifier/reward.txt`. If a convention or
tolerance is missing, open a `needs-science-decision` issue and stop, then
run `make validate`.

## Contract

- Agents: [AGENTS.md](AGENTS.md)
- Science: [spec/](spec/)
- Task format: [docs/adr/0002-task-format.md](docs/adr/0002-task-format.md), amended by [docs/adr/0004-harbor-task-package.md](docs/adr/0004-harbor-task-package.md)
