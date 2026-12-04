FROM qecbench-task-base:0.0.0

# Verifier image. Pytest and its dependencies come from the hashed lock.
# The pytest pin matches the dev group in pyproject.toml.
COPY requirements.txt /tmp/requirements.txt
RUN uv pip install --system --require-hashes -r /tmp/requirements.txt

WORKDIR /app
COPY . /tests/
