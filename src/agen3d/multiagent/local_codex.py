"""Installed Codex CLI transport and bounded host-side inference queue.

A supervisor sandbox submits data, never shell commands. The host executes the
same fixed, tool-disabled CLI invocation as direct workers. Authentication stays
with the installed CLI; no API key copying or alternate hosted provider.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import uuid

from .process import run_process

ENV = 'AGEN3D_CODEX_QUEUE'


class CodexTransportError(RuntimeError):
    pass


def _save(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data))
    temporary.replace(path)


def _direct(data, folder, executable, cancel_event=None):
    if data['model'] != 'gpt-6-astra' or data['effort'] != 'medium':
        raise ValueError('This experiment requires gpt-6-astra, medium reasoning')
    timeout = float(data['timeout'])
    if not 0 < timeout <= 1800:
        raise ValueError('Codex timeout must be within 1800 seconds')
    output = folder / 'response.txt'
    command = [executable, 'exec', '--ignore-user-config', '--ephemeral',
               '--skip-git-repo-check', '--sandbox', 'read-only',
               '--disable', 'shell_tool', '--disable', 'unified_exec',
               '--disable', 'multi_agent', '--disable', 'multi_agent_v2',
               '-c', 'web_search="disabled"', '--model', data['model'],
               '-c', 'model_reasoning_effort="' + data['effort'] + '"',
               '--json', '--output-last-message', str(output)]
    if data.get('schema') is not None:
        schema = folder / 'schema.json'
        schema.write_text(json.dumps(data['schema']))
        command += ['--output-schema', str(schema)]
    for number, item in enumerate(data['images']):
        suffix = item['suffix'].lower()
        if suffix not in ('.png', '.jpg', '.jpeg', '.webp'):
            raise ValueError('Unsupported image type')
        raw = base64.b64decode(item['data'], validate=True)
        if len(raw) > 10 * 1024 * 1024:
            raise ValueError('Codex image exceeds 10 MiB')
        path = folder / f'image-{number:04d}{suffix}'
        path.write_bytes(raw)
        command += ['--image', str(path)]
    result = run_process(command + ['-'], input=data['prompt'], text=True, cwd=folder,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                         cancel_event=cancel_event)
    (folder/'events.jsonl').write_text(result.stdout or '')
    (folder/'stderr.log').write_text(result.stderr or '')
    if result.returncode or not output.is_file():
        raise CodexTransportError(f'Local Codex exited {result.returncode}; see {folder}/stderr.log')
    return {'text': output.read_text(), 'stdout': result.stdout, 'stderr': result.stderr}


def complete(prompt, images=(), *, model='gpt-6-astra', effort='medium', timeout=1200, schema=None):
    data = dict(prompt=prompt, model=model, effort=effort, timeout=timeout, schema=schema,
                images=[{'suffix': Path(p).suffix, 'data': base64.b64encode(Path(p).read_bytes()).decode()}
                        for p in images])
    queue = os.environ.get(ENV)
    if not queue:
        with tempfile.TemporaryDirectory(prefix='agen3d-codex-') as temporary:
            return _direct(data, Path(temporary), shutil.which('codex') or 'codex')
    queue = Path(queue)
    if not (queue/'service.json').is_file():
        raise CodexTransportError('Local Codex host service is not running')
    folder = queue / uuid.uuid4().hex
    folder.mkdir()
    _save(folder/'request.json', data)
    deadline = time.monotonic() + timeout + 60
    while not (folder/'result.json').exists():
        if not (queue/'service.json').exists() or time.monotonic() >= deadline:
            (folder/'cancelled').touch()
            raise CodexTransportError('Local Codex service stopped or timed out; no automatic retry')
        time.sleep(.2)
    result = json.loads((folder/'result.json').read_text())
    if 'error' in result:
        raise CodexTransportError(result['error'])
    return result


@contextmanager
def host_service(queue, *, executable=None, workers=4):
    """Start from the user's host runner, never from inside the supervisor."""
    queue = Path(queue).resolve()
    queue.mkdir(parents=True, exist_ok=False)
    executable = executable or shutil.which('codex')
    if not executable:
        raise FileNotFoundError('Installed codex executable not found')
    _save(queue/'service.json', {'pid': os.getpid(), 'executable': executable,
                               'model': 'gpt-6-astra', 'effort': 'medium'})
    stop = threading.Event()
    queue_fd = os.open(queue, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    def handle(path):
        # Never let a sandbox-created symlink redirect a host-side file write.
        try:
            folder_fd = os.open(path.parent.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=queue_fd)
        except OSError:
            return
        def publish(name, value):
            temporary = uuid.uuid4().hex + '.tmp'
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=folder_fd)
            with os.fdopen(fd, 'w') as stream:
                stream.write(value)
            os.replace(temporary, name, src_dir_fd=folder_fd, dst_dir_fd=folder_fd)
        class Cancelled:
            def is_set(self):
                try:
                    os.stat('cancelled', dir_fd=folder_fd, follow_symlinks=False)
                    return True
                except FileNotFoundError:
                    return stop.is_set()
        try:
            if Cancelled().is_set():
                return
            try:
                fd = os.open('request.json', os.O_RDONLY | os.O_NOFOLLOW, dir_fd=folder_fd)
                with os.fdopen(fd) as stream:
                    if os.fstat(stream.fileno()).st_size > 150 * 1024 * 1024:
                        raise ValueError('Oversized model request')
                    data = json.load(stream)
                # CLI paths live in a host-private temp directory, outside the
                # supervisor's writable queue. Only data crosses the boundary.
                with tempfile.TemporaryDirectory(prefix='agen3d-codex-host-') as temporary:
                    try:
                        result = _direct(data, Path(temporary), executable, cancel_event=Cancelled())
                    finally:
                        for name in ('events.jsonl', 'stderr.log'):
                            source = Path(temporary)/name
                            if source.exists():
                                publish(name, source.read_text())
                # Also works with transport fixtures that return events directly.
                publish('events.jsonl', result['stdout'])
            except Exception as exc:
                result = {'error': f'{type(exc).__name__}: {exc}; audit: {path.parent}'}
            publish('result.json', json.dumps(result))
        finally:
            os.close(folder_fd)
    def serve():
        seen = set()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            while not stop.wait(.1):
                for path in queue.glob('*/request.json'):
                    if path not in seen:
                        seen.add(path)
                        pool.submit(handle, path)
    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        yield str(queue)
    finally:
        stop.set()
        (queue/'service.json').unlink(missing_ok=True)
        thread.join(timeout=10)
        if not thread.is_alive():
            os.close(queue_fd)
