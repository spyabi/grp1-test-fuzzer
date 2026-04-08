import subprocess
import time


class ExecutionResult:
    def __init__(
        self,
        status,
        argv,
        returncode=None,
        stdout="",
        stderr="",
        duration=0.0,
        coverage_edges=None,
    ):
        self.status = status
        self.argv = argv
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.duration = duration
        self.coverage_edges = coverage_edges or set()


def build_command(driver: dict, input_bytes: bytes) -> list[str]:
    input_mode = driver.get("input_mode", "argv")
    if input_mode != "argv":
        raise NotImplementedError(f"Unsupported input_mode for now: {input_mode}")

    injected = input_bytes.decode("latin-1")

    cmd = []
    interpreter = driver.get("interpreter")
    target = driver["target"]

    if interpreter:
        cmd.append(interpreter)

    cmd.append(target)

    for arg in driver.get("argv", []):
        cmd.append(arg.replace("@@", injected))

    return cmd


def run_target(driver: dict, input_bytes: bytes, timeout: float | None = None) -> ExecutionResult:
    argv = build_command(driver, input_bytes)
    start = time.time()

    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout if timeout is not None else driver.get("timeout", 2.0),
        )
        duration = time.time() - start

        if proc.returncode == 0:
            return ExecutionResult(
                status="ok",
                argv=argv,
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                duration=duration,
                coverage_edges=set(),
            )

        return ExecutionResult(
            status="nonzero_exit",
            argv=argv,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            duration=duration,
            coverage_edges=set(),
        )

    except subprocess.TimeoutExpired as e:
        duration = time.time() - start
        return ExecutionResult(
            status="timeout",
            argv=argv,
            returncode=None,
            stdout=e.stdout or "",
            stderr=e.stderr or "",
            duration=duration,
            coverage_edges=set(),
        )

    except Exception as e:
        duration = time.time() - start
        return ExecutionResult(
            status="error",
            argv=argv,
            returncode=None,
            stdout="",
            stderr=repr(e),
            duration=duration,
            coverage_edges=set(),
        )