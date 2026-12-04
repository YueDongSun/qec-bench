#!/usr/bin/env bash
# Harbor verifier entrypoint. See docs/adr/0004-harbor-task-package.md.
# Harbor reads /logs/verifier/reward.txt. Host runs may set
# QECBENCH_VERIFIER_LOG_DIR and QECBENCH_TESTS_DIR.

set -u

tests_dir="${QECBENCH_TESTS_DIR:-/tests}"
log_dir="${QECBENCH_VERIFIER_LOG_DIR:-/logs/verifier}"
mkdir -p "${log_dir}"

if python -m pytest -q --strict-markers "${tests_dir}/test_outputs.py"; then
  printf '1\n' > "${log_dir}/reward.txt"
else
  printf '0\n' > "${log_dir}/reward.txt"
fi
