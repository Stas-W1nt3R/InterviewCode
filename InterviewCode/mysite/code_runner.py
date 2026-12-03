import logging
from contextlib import suppress
from dataclasses import dataclass
from threading import Timer

import docker
from docker.errors import APIError, DockerException, NotFound

logger = logging.getLogger(__name__)

client = docker.from_env()
room_dict = {}

MAX_OUTPUT_BYTES = 10_000


@dataclass
class ExecutionResult:
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    timed_out: bool = False
    output_limited: bool = False


def kill_container(container, reason=None, execution=None):
    if reason == "timer":
        logger.warning("The %s was terminated because it exceeded its runtime", container)
        execution.timed_out = True
    with suppress(NotFound, APIError):
        container.kill()


def _run(code, key, stdin_text=""):
    container = None
    timer = None
    execution = ExecutionResult()

    if stdin_text and not stdin_text.endswith("\n"):
        stdin_text += "\n"

    try:
        container = client.containers.run(
            image="python:3.13-slim",
            command=["sh", "-c", 'printf "%s" "$INPUT" | python -c "$CODE"'],
            environment={"CODE": code, "INPUT": stdin_text},
            network_disabled=True,
            nano_cpus=500_000_000,
            mem_limit="128m",
            pids_limit=64,
            user="nobody",
            read_only=True,
            detach=True,
            stdout=True,
            stderr=True,
        )

        logger.info("Container in room %s created", key)

        room_dict[key] = container

        timer = Timer(10, kill_container, [container], kwargs={"reason": "timer", "execution": execution})
        timer.start()

        count_bytes = 0

        for chunk in container.logs(stream=True, follow=True):
            count_bytes += len(chunk)
            if count_bytes > MAX_OUTPUT_BYTES:
                kill_container(container)
                logger.warning("Container in room %s was terminated because the data output limit was exceeded", key)
                execution.output_limited = True

                break

            text = chunk.decode("utf-8", errors="replace")
            yield text

        result = container.wait()
        logger.info("Container in room %s completed with code %s", key, result["StatusCode"])

        stdout_bytes = container.logs(stdout=True, stderr=False, stream=False)
        execution.stdout = stdout_bytes[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")

        stderr_bytes = container.logs(stdout=False, stderr=True, stream=False)
        execution.stderr = stderr_bytes[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")

        execution.exit_code = result["StatusCode"]
        return execution

    except Exception as e:
        logger.exception("Container run fail in room %s: %r", key, e)
        execution.stderr = f"Error: {e}"
        return execution

    finally:
        if timer is not None:
            timer.cancel()

        with suppress(DockerException, AttributeError):
            container.remove(force=True)
            logger.info("Container in room %s removed", key)

        room_dict.pop(key, None)


def run_code(code, uuid, stdin_text=""):
    execution = yield from _run(code, uuid, stdin_text)

    if execution.timed_out:
        yield "\n[Error: The code execution exceeded the time limit of 10 seconds.]\n"
    elif execution.output_limited:
        yield "\n[Error: The code execution exceeded the output limit of 10,000 bytes.]\n"
    elif execution.stderr and execution.exit_code is None:
        yield f"\n{execution.stderr}\n"
    else:
        yield f"\n[Exit code: {execution.exit_code}]\n"


def execute_code(code, key, stdin_text=""):
    gen = _run(code, key, stdin_text)
    while True:
        try:
            next(gen)
        except StopIteration as e:
            return e.value


def is_running(uuid):
    return uuid in room_dict


def stop_code(uuid):
    try:
        kill_container(room_dict[uuid])
        logger.info("Container in room %s stopped by user", uuid)
    except KeyError:
        return False

    return True
