"""Local scene revisions and Blender exports."""
import json
import shutil
import time
from pathlib import Path

from ..store import save


def file_revision(path):
    stat = Path(path).stat()
    return f'{stat.st_ino:x}-{stat.st_mtime_ns:x}-{stat.st_size:x}'


def record_candidate(folder, scene, parent, task):
    save(folder / 'artifact.json', {
        'scene': str(scene), 'revision': file_revision(scene), 'parent_revision': parent,
        'task_id': task.task_id, 'object_ids': task.object_ids,
        'validation_revision': file_revision(folder / 'validation.json'),
        'verified_at_ns': time.time_ns(),
    })


def export_output(runtime):
    """Export the committed scene; retain rejected candidates only as diagnostics."""
    current = Path(runtime.current) if runtime.current else None
    if current is None or not current.is_file():
        receipt = {'status': 'unavailable', 'scene': None, 'delivery_accepted': False,
                   'reason': 'No usable scene was produced; inspect the run failure.'}
        save(runtime.output / 'output.json', receipt)
        return receipt
    if file_revision(current) != runtime.revision:
        raise ValueError('Canonical scene changed before diagnostic export')
    eligible = []
    excluded = []
    # List intact serial/merged candidates as diagnostics only; never select them.
    for marker in (runtime.output / 'candidates').glob('*/artifact.json'):
        try:
            row = json.loads(marker.read_text())
            scene = Path(row['scene'])
            validation_path = marker.parent / 'validation.json'
            if row['parent_revision'] != runtime.revision:
                continue
            if (file_revision(scene) != row['revision'] or
                    file_revision(validation_path) != row['validation_revision'] or
                    not json.loads(validation_path.read_text()).get('ok')):
                raise ValueError('Candidate or validation changed')
            eligible.append(row)
        except (OSError, ValueError, KeyError) as exc:
            excluded.append({'artifact': str(marker), 'error': str(exc)})
    # Technical validation alone is not a visual pass or a commit. In particular,
    # a late failed repair must never silently become the delivered scene.
    source = current
    revision = runtime.revision
    target = runtime.output / 'final_scene.blend'
    temporary = runtime.output / '.final_scene.blend.tmp'
    shutil.copy2(source, temporary)
    temporary.replace(target)
    review_path = source.parent / 'local-review.json'
    review = json.loads(review_path.read_text()) if review_path.exists() else None
    if review and review.get('candidate_revision') != revision:
        # Driven reviews are bound to a native evidence revision. The session
        # records the exact review file it accepted for this exact scene.
        candidate = getattr(runtime, 'candidates', {}).get(source.parent.name, {})
        if (candidate.get('scene') != str(source) or candidate.get('revision') != revision
                or candidate.get('review_revision') != file_revision(review_path)):
            review = None
    receipt = {
        'status': 'canonical_exported', 'scene': str(target), 'revision': revision,
        'source_scene': str(source), 'canonical_scene': str(current),
        'canonical_revision': runtime.revision,
        'selection': 'canonical',
        'retained_with_defects': {k: v for k, v in getattr(runtime, 'results', {}).items()
                                  if v.get('retained_after_failure')},
        'task_id': None,
        'local_review': review, 'delivery_accepted': False,
        'excluded_candidates': excluded,
        'diagnostic_candidates': eligible,
    }
    from .checklist import audit
    audit(runtime)
    save(runtime.output / 'output.json', receipt)
    return receipt


def safe_export(runtime):
    """An export failure must not discard the original run report or session state."""
    try:
        return export_output(runtime)
    except Exception as exc:
        receipt = {'status': 'export_failed', 'scene': None, 'delivery_accepted': False,
                   'error': f'{type(exc).__name__}: {exc}'}
        save(runtime.output / 'output.json', receipt)
        return receipt
