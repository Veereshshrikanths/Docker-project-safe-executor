Safe Code Executor — Run Untrusted Python Code Safely in Docker

A secure micro-sandbox for executing Python code with time, memory, and network restrictions.

 Overview

Safe Code Executor is a backend service that:

Accepts Python code from users

Runs it securely inside a sandboxed Docker container

Returns stdout, stderr, exit code, timeout status, and truncation info

Enforces time limits, memory limits, CPU limits, PID limits, and no-network execution

This project is modeled after real online code-execution systems (e.g., LeetCode, Replit, Judge0) and implements foundational sandboxing techniques.

# Features

Feature	Description
Run Python code safely	Executes inside isolated Docker container
Resource limits	Memory, CPU, PID limits via Docker cgroups
Timeout protection	Kills runaway or infinite-loop code
Network blocking	Containers run with --network none
Read-only filesystem	Prevents writing outside /tmp
Non-root user execution	Reduces privilege escalation risk
Secure output handling	Truncated logs to prevent output attacks
Docker SDK integration	Stable container lifecycle management

# Architecture

The system consists of:

1 API Server (FastAPI)

Receives code, validates input, starts sandboxed execution, and returns structured output.

2 Worker (Sandbox Executor)

Responsible for:

Writing code to a temporary file

Creating a restricted Docker container

Monitoring execution

Killing container if timeout occurs

Collecting stdout/stderr

Enforcing output limits

Cleaning up after execution

3 Runner Docker Image

A minimal Python environment running as a non-root user.

4 Container Sandbox

Enforces safety through:

--network none

--cpus=0.5

--memory=128m

--pids-limit=64

--read-only + tmpfs

--cap-drop ALL

--security-opt no-new-privileges:true

# Threat Model

The sandbox is designed to defend against:

Malicious code trying to:

Read host files (/etc/passwd, environment variables, API keys)

Escalate privileges or break out of container

Perform denial-of-service attacks (infinite loops, fork bombs, memory exhaustion)

Use network to exfiltrate data

Execute arbitrary system binaries

Goals

 Protect host filesystem
 Prevent privilege escalation
 Ensure API remains available
 Limit execution time & output size
 Provide predictable, safe environment

# Runner Image (Dockerfile)

Create at runner/Dockerfile:

FROM python:3.11-slim

RUN groupadd -r runner && useradd -r -g runner -m -d /home/runner -s /bin/bash runner

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /home/runner

RUN mkdir -p /sandbox && chown runner:runner /sandbox

USER runner

ENTRYPOINT ["python3", "/sandbox/code.py"]


# Build:

docker build -t code-runner:latest ./runner

API Server (FastAPI) — app/main.py

A fully working version with:

Timeout

Memory limits

PID limits

Network blocking

Safe output truncation

Clean logging

Proper Docker SDK usage

# This file is already integrated in your project.

# Project Structure
safe-executor/
├── app/
│   ├── main.py
│   └── requirements.txt
├── runner/
│   └── Dockerfile
└── README.md

# Installation
# Prerequisites

Install:

Docker Desktop (with WSL integration if on Windows)

Python 3.9+

pip + venv

1️ Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

2️ Install dependencies
pip install -r app/requirements.txt

3️ Build sandbox runner
docker build -t code-runner:latest ./runner

4️ Start API server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Testing the Sandbox
 Basic Test
curl -s -X POST http://127.0.0.1:8000/run \
  -H "Content-Type: application/json" \
  -d '{"code":"print(\"hello from sandbox\")"}' | jq


Expected:

{
  "stdout": "hello from sandbox\n",
  "stderr": "",
  "exit_code": 0,
  "timed_out": false,
  "truncated": false
}

# Timeout Test
curl -X POST http://127.0.0.1:8000/run \
 -H "Content-Type: application/json" \
 -d '{"code":"import time; time.sleep(10)"}' | jq


Expected:

"timed_out": true
<img width="568" height="134" alt="image" src="https://github.com/user-attachments/assets/402238f7-8274-4689-a0dc-0ca3bcbfe360" />

# Network Block Test
curl -X POST http://127.0.0.1:8000/run \
 -H "Content-Type: application/json" \
 -d '{"code":"import socket; socket.socket().connect((\"1.1.1.1\",80))"}' | jq


Expected:
<img width="1470" height="316" alt="image" src="https://github.com/user-attachments/assets/46e7de9f-cd4a-402d-aaf5-d8072b51f4f2" />


"stderr": "... Network is unreachable ..."

# Memory Abuse Test
curl -X POST http://127.0.0.1:8000/run \
 -H "Content-Type: application/json" \
 -d '{"code":"x = \"a\" * 1000000000"}' | jq


Expected:

"stderr": "Killed"

# Large Output Truncation Test
curl -X POST http://127.0.0.1:8000/run \
 -H "Content-Type: application/json" \
 -d '{"code":"print(\"x\" * 500000)"}' | jq


Expected:

"truncated": true

 # Security Hardening Checklist
Strong isolation (required)

--network none

Non-root user inside container

Capability drop (--cap-drop ALL)

PID limit (--pids-limit 64)

Memory limit (--memory)

CPU throttling (--cpus)

Read-only filesystem (--read-only)

tmpfs-mounted /tmp with noexec



# Scaling the System

To scale beyond a single server:

1️ Add a job queue

Use:

Redis + RQ

Celery

RabbitMQ workers

2️ Horizontal scaling

Run multiple worker nodes.

3️ Autoscaling

Use Kubernetes HPA to scale based on:

queue size

CPU usage

request rate

4️ Monitoring

Track:

container OOM events

timeout counts

execution latency

API throughput

# Common Pitfalls
Issue	Cause
500 error: "Providing configuration in start()"	Using outdated Docker SDK pattern
Permission denied to mount	Running inside WSL without Docker Desktop integration
Code escapes container	Incorrect security flags / missing non-root user
API slow	Running container build on each request
Output hangs	Infinite printing → add output truncation


# Conclusion

This project gives you a serious, real-world foundation for building a secure code execution engine. It teaches:

Safe container execution

Process isolation

Resource control

Secure API design

Python + Docker SDK integration

Sandbox hardening

You now have everything needed to continue expanding toward a full online code judge or multi-language compiler service.# Docker-project-safe-executor
