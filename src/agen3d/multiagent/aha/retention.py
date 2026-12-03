"""Keep verified geometry after repair exhaustion, without claiming visual acceptance."""
import json
import shutil
import uuid
from pathlib import Path

from .artifacts import file_revision, record_candidate
from .contracts import Proposal
from .isolation import execute
from ..store import save


def retain_candidate(runtime, task, reason):
    if not getattr(runtime.c, 'retain_failed_candidates', False):
        return None
    if file_revision(runtime.current) != runtime.revision:
        raise ValueError('Canonical scene changed before retaining candidate')
    canonical_revision = runtime.revision
    candidates = []
    for marker in (runtime.output / 'candidates').glob('*/artifact.json'):
        try:
            row = json.loads(marker.read_text())
            if row['task_id'] != task.task_id or row['object_ids'] != task.object_ids:
                continue
            scene = Path(row['scene'])
            validation_path = marker.parent / 'validation.json'
            if (file_revision(scene) != row['revision'] or
                    file_revision(validation_path) != row['validation_revision']):
                continue
            validation = json.loads(validation_path.read_text())
            if not validation.get('ok'):
                continue
            proposal = Proposal.model_validate(json.loads((marker.parent / 'request.json').read_text())['proposal'])
            from .runtime import validate_scope
            validate_scope(proposal, task, row['parent_revision'])
            review_path = marker.parent / 'local-review.json'
            review = json.loads(review_path.read_text()) if review_path.exists() else None
            candidates.append((row['verified_at_ns'], row, proposal, validation, review))
        except (OSError, ValueError, KeyError):
            continue
    for _, row, proposal, validation, review in sorted(candidates, key=lambda item: item[0], reverse=True):
        source = Path(row['scene'])
        rebased = row['parent_revision'] != runtime.revision
        if rebased and not task.parallel_safe:
            # Global changes cannot be imported as object-local replacements.
            continue
        candidate = source
        if rebased:
            folder = runtime.output / 'candidates' / (task.task_id + '-retained-' + uuid.uuid4().hex)
            folder.mkdir(parents=True)
            shutil.copy2(runtime.current, folder / 'input.blend')
            shutil.copy2(source, folder / 'candidate.blend')
            proposal = proposal.model_copy(update={'parent_revision': runtime.revision})
            save(folder / 'request.json', {'proposal': proposal.model_dump(), 'merge_only': True,
                'expected_objects': validation['objects'], 'branch_parent_revision': row['parent_revision']})
            worker = Path(__file__).with_name('blender_worker.py')
            with runtime.compute('retained_merge', runtime.c.timeout_s):
                execute(runtime.c, folder, worker, folder / 'request.json')
                save(folder / 'verify.json', {'proposal': proposal.model_dump(), 'verify_only': True})
                execute(runtime.c, folder, worker, folder / 'verify.json')
            candidate = folder / 'scene.blend'
            validation = json.loads((folder / 'validation.json').read_text())
            if not validation.get('ok'):
                raise ValueError('Retained merge failed technical validation')
            record_candidate(folder, candidate, runtime.revision, task)
        if file_revision(runtime.current) != canonical_revision:
            raise ValueError('Canonical scene changed during candidate retention')
        receipt = {'status': 'candidate_committed', 'quality_status': 'needs_repair',
            'retained_after_failure': True, 'reason': reason, 'review_passed': False,
            'review': review, 'review_scope': 'source candidate before rebase' if rebased else 'retained candidate',
            'scene': str(candidate), 'revision': file_revision(candidate),
            'source_candidate': str(source), 'rebased': rebased,
            'final_accepted': False, 'omitted_objects': proposal.omitted_objects,
            'task': task.model_dump()}
        save(candidate.parent / 'retention.json', receipt)
        save(runtime.output / 'latest_candidate.json', receipt)
        runtime.current, runtime.revision, runtime.inventory = candidate, receipt['revision'], validation
        runtime.ledger.event('candidate_retained_with_defects', receipt)
        return receipt
    return None
