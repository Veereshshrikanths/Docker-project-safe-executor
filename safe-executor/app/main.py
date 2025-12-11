import asyncio
import os
import shutil
import tempfile
import uuid
from typing import Optional

import docker
from docker.errors import DockerException
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# CONFIG
RUNNER_IMAGE = "code-runner:latest"
MEMORY = "128m"
CPUS = 0.5
PIDS_LIMIT = 64
WALL_TIMEOUT = 5
OUT_LIMIT_BYTES = 128 * 1024

client = docker.from_env()

class RunRequest(BaseModel):
    code: str
    stdin: Optional[str] = None

class RunResult(BaseModel):
    stdout: str
    stderr: str
    exit_code: Optional[int]
    timed_out: bool
    truncated: bool


def create_container_and_start(code_path: str):
    """Create and start container using NEW Docker SDK rules."""
    
    binds = {
        code_path: {
            "bind": "/sandbox/code.py",
            "mode": "ro",
        }
    }

    # Host configuration MUST be created before container creation
    host_config = client.api.create_host_config(
        network_mode="none",
        read_only=True,
        tmpfs={"/tmp": "rw,noexec,nosuid,size=32768k"},
        cap_drop=["ALL"],
        pids_limit=PIDS_LIMIT,
        mem_limit=MEMORY,
        cpu_quota=int(CPUS * 100000),
        security_opt=["no-new-privileges:true"],
        binds=binds,
    )

    # Create container
    container_info = client.api.create_container(
        image=RUNNER_IMAGE,
        host_config=host_config,
        name=f"run_{uuid.uuid4().hex[:12]}",
    )

    container_id = container_info.get("Id")

    # Start container WITHOUT passing config (new requirement)
    client.api.start(container_id)

    return client.containers.get(container_id)


@app.post("/run", response_model=RunResult)
async def run_code(req: RunRequest):
    tmpdir = tempfile.mkdtemp(prefix="run_")
    code_path = os.path.join(tmpdir, "code.py")

    with open(code_path, "w") as f:
        f.write(req.code)

    container = None
    timed_out = False
    truncated = False

    try:
        container = create_container_and_start(code_path)

        # Monitoring loop for timeout
        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > WALL_TIMEOUT:
                timed_out = True
                try:
                    container.kill()
                except:
                    pass
                break

            container.reload()
            if container.status in ("exited", "dead"):
                break

            await asyncio.sleep(0.1)

        # Fetch logs
        stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")
        stderr = container.logs(stdout=False, stderr=True).decode("utf-8", errors="replace")

        # Truncate large output
        if len(stdout) + len(stderr) > OUT_LIMIT_BYTES:
            truncated = True
            stdout = stdout[: OUT_LIMIT_BYTES // 2]
            stderr = stderr[: OUT_LIMIT_BYTES // 2]

        exit_code = None
        try:
            exit_code = container.wait(timeout=1).get("StatusCode")
        except:
            exit_code = None

        return RunResult(
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            timed_out=timed_out,
            truncated=truncated,
        )

    except DockerException as e:
        raise HTTPException(status_code=500, detail=f"docker error: {str(e)}")
    finally:
        if container:
            try:
                container.remove(force=True)
            except:
                pass

        shutil.rmtree(tmpdir, ignore_errors=True)
