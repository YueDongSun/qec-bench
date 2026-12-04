# example_000_smoke

This task is a harness smoke test. It is not a quantum-error-correction
problem and it has no physical observable. See
`docs/adr/0004-harbor-task-package.md`.

Write `/app/output.json`. The JSON object must be exactly the value returned
by `qecbench.reference.smoke.payload`.
