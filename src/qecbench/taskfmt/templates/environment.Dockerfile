FROM qecbench-task-base:0.0.0

# Agent image. Hidden tests are not copied here.
# Build the base from the repository root before Harbor builds this task:
#   docker build -f docker/task_base/Dockerfile -t qecbench-task-base:0.0.0 .
WORKDIR /app
