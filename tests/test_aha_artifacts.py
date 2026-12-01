"""Failure output must preserve useful geometry without bypassing acceptance."""
import json
from types import SimpleNamespace

from agen3d.multiagent.aha.artifacts import record_candidate, export_output, safe_export
from agen3d.multiagent.aha.runtime import file_revision
from agen3d.multiagent.store import save


def runtime(tmp_path):
    scene = tmp_path / 'seed.blend'
    scene.write_bytes(b'canonical')
    return SimpleNamespace(output=tmp_path, current=scene, revision=file_revision(scene))


def candidate(r, name='first', parent=None):
    folder = r.output / 'candidates' / name
    folder.mkdir(parents=True)
    scene = folder / 'scene.blend'
    scene.write_bytes(name.encode())
    save(folder / 'validation.json', {'ok': True})
    record_candidate(folder, scene, parent or r.revision,
                     SimpleNamespace(task_id=name, object_ids=[name]))
    return scene


def test_rejected_candidate_never_replaces_committed_export(tmp_path):
    r = runtime(tmp_path)
    scene = candidate(r)
    save(scene.parent / 'local-review.json', {'candidate_revision': file_revision(scene),
         'verdict': 'repair', 'defects': ['Window too tall']})
    result = export_output(r)
    assert result['local_review'] is None
    assert result['diagnostic_candidates'][0]['scene'] == str(scene)
    assert result['delivery_accepted'] is False
    assert (tmp_path / 'final_scene.blend').read_bytes() == b'canonical'
    assert r.current.read_bytes() == b'canonical'


def test_no_visual_receipt_exports_only_canonical(tmp_path):
    r = runtime(tmp_path)
    candidate(r)
    result = export_output(r)
    assert result['selection'] == 'canonical'
    assert result['local_review'] is None


def test_stale_or_tampered_candidates_do_not_replace_canonical(tmp_path):
    r = runtime(tmp_path)
    candidate(r, 'stale', 'old-revision')
    scene = candidate(r, 'tampered')
    scene.write_bytes(b'changed')
    result = export_output(r)
    assert result['selection'] == 'canonical'
    assert len(result['excluded_candidates']) == 1
    assert (tmp_path / 'final_scene.blend').read_bytes() == b'canonical'


def test_failed_build_and_unmerged_branch_not_selected(tmp_path):
    r = runtime(tmp_path)
    folder = tmp_path / 'candidates' / 'failed'
    folder.mkdir(parents=True)
    (folder / 'scene.blend').write_bytes(b'invalid')
    branch = tmp_path / 'parallel' / 'wave-0001' / 'desk' / 'candidate'
    branch.mkdir(parents=True)
    (branch / 'scene.blend').write_bytes(b'branch')
    assert export_output(r)['selection'] == 'canonical'


def test_preparation_failure_and_changed_current_reported(tmp_path):
    r = runtime(tmp_path)
    r.current.write_bytes(b'changed')
    assert safe_export(r)['status'] == 'export_failed'
    r.current = None
    assert safe_export(r)['status'] == 'unavailable'
    assert json.loads((tmp_path / 'output.json').read_text())['scene'] is None
