FROM qecbench-task-base:0.0.0

# Verifier image. Pytest is installed at build time.
# The pin matches the dev group in pyproject.toml.
RUN uv pip install --system pytest==9.2.0

WORKDIR /app
COPY . /tests/
