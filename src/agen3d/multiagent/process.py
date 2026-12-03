"""Bounded subprocesses; kill descendant jobs on timeout, not just their parent."""
import os
import signal
import subprocess
import time


def run_process(command, *, timeout, input=None, cancel_event=None, **kwargs):
    with subprocess.Popen(command, start_new_session=True,
                          stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
                          **kwargs) as process:
        try:
            if cancel_event is None:
                stdout, stderr = process.communicate(input=input, timeout=timeout)
            else:
                deadline = time.monotonic() + timeout
                while True:
                    if cancel_event.is_set():
                        raise RuntimeError('Subprocess cancelled by host service')
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, timeout)
                    try:
                        stdout, stderr = process.communicate(input=input, timeout=min(.25, remaining))
                        break
                    except subprocess.TimeoutExpired:
                        input = None
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
            raise
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
