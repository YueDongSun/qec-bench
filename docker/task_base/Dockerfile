FROM python:3.12.12-slim-bookworm

# uv tag matches Harbor's current task template.
COPY --from=ghcr.io/astral-sh/uv:0.9.7 /uv /usr/local/bin/uv

WORKDIR /opt/qecbench
COPY pyproject.toml README.md ./
COPY src ./src

# Engineering pins for the task image. Not physical constants.
# cirq-core is mitiq's required frontend. qiskit is not installed.
# mitiq is GPL-3.0 and is installed here; it is not vendored into this tree.
RUN uv pip install --system \
        stim==1.16.0 \
        pymatching==2.4.0 \
        mitiq==1.1.0 \
        cirq-core==1.6.1 \
    && uv pip install --system --no-deps .

RUN python -c "import stim, pymatching, mitiq, qecbench"

WORKDIR /app
