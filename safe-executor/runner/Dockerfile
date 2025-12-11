# runner/Dockerfile
FROM python:3.11-slim

# create non-root user and group
RUN groupadd -r runner && useradd -r -g runner -m -d /home/runner -s /bin/bash runner

# minimal packages (only what's necessary)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /home/runner

# create sandbox directory and set perms
RUN mkdir -p /sandbox && chown runner:runner /sandbox

# set unprivileged user
USER runner

# default command — run the mounted /sandbox/code.py
ENTRYPOINT ["python3", "/sandbox/code.py"]
