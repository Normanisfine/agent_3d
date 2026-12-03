import json
import time
from pathlib import Path
import subprocess
import pytest
from agen3d.multiagent import local_codex


def test_host_queue_preserves_model_prompt_images_and_schema(tmp_path, monkeypatch):
    image = tmp_path/'sample.png'; image.write_bytes(b'image fixture')
    received = []
    def direct(data, folder, executable, **kwargs):
        received.append(data)
        return {'text': '{"ok":true}', 'stdout': '', 'stderr': ''}
    monkeypatch.setattr(local_codex, '_direct', direct)
    queue = tmp_path/'queue'
    with local_codex.host_service(queue, executable='/installed/codex'):
        monkeypatch.setenv(local_codex.ENV, str(queue))
        result = local_codex.complete('look', [image], schema={'type':'object'})
    assert result['text'] == '{"ok":true}'
    assert received[0]['model'] == 'gpt-6-astra'
    assert received[0]['schema'] == {'type':'object'}
    assert not (queue/'service.json').exists()


def test_service_error_propagates_without_retry(tmp_path, monkeypatch):
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise RuntimeError('transport fixture')
    monkeypatch.setattr(local_codex, '_direct', fail)
    with local_codex.host_service(tmp_path/'queue', executable='/installed/codex') as queue:
        monkeypatch.setenv(local_codex.ENV, queue)
        with pytest.raises(local_codex.CodexTransportError, match='transport fixture'):
            local_codex.complete('test')
    assert len(calls) == 1


def test_host_ignores_untrusted_command_fields(tmp_path, monkeypatch):
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        Path(command[command.index('--output-last-message')+1]).write_text('ok')
        return subprocess.CompletedProcess(command, 0, '', '')
    monkeypatch.setattr(local_codex, 'run_process', run)
    result = local_codex._direct({'model':'gpt-6-astra','effort':'medium','timeout':1,
        'prompt':'test','images':[], 'command':['sh','-c','bad']}, tmp_path, '/installed/codex')
    assert result['text'] == 'ok'
    assert calls[0][0] == '/installed/codex'
    assert '--sandbox' in calls[0] and 'read-only' in calls[0]
    assert 'bad' not in calls[0]


def test_service_shutdown_cancels_inflight_request(tmp_path, monkeypatch):
    import threading
    started = threading.Event()
    stopped = threading.Event()
    def direct(data, folder, executable, cancel_event=None):
        started.set()
        while not cancel_event.is_set():
            time.sleep(.01)
        stopped.set()
        raise RuntimeError('cancelled')
    monkeypatch.setattr(local_codex, '_direct', direct)
    with local_codex.host_service(tmp_path/'queue', executable='/installed/codex') as queue:
        folder=Path(queue)/'request';folder.mkdir()
        (folder/'request.json').write_text('{}')
        assert started.wait(2)
    assert stopped.is_set()


def test_queue_symlink_cannot_redirect_host_output(tmp_path, monkeypatch):
    target=tmp_path/'protected';target.write_text('keep')
    def direct(data, folder, executable, **kwargs):
        assert not folder.is_relative_to(tmp_path/'queue')
        return {'text':'ok','stdout':'events','stderr':''}
    monkeypatch.setattr(local_codex,'_direct',direct)
    with local_codex.host_service(tmp_path/'queue',executable='/installed/codex') as queue:
        folder=Path(queue)/'job';folder.mkdir()
        (folder/'result.json').symlink_to(target)
        (folder/'events.jsonl').symlink_to(target)
        (folder/'request.json').write_text('{}')
        deadline=time.monotonic()+2
        while (folder/'result.json').is_symlink() and time.monotonic()<deadline:
            time.sleep(.02)
        assert json.loads((folder/'result.json').read_text())['text']=='ok'
    assert target.read_text()=='keep'
