"""Ready branches, deferred repair and explicit partial abstention boundaries."""
import threading
from types import SimpleNamespace

import pytest

from agen3d.multiagent.aha.contracts import Plan, Proposal, Work
from agen3d.multiagent.aha.runtime import Runtime, validate_scope, review_scope
from agen3d.multiagent.store import Ledger


def test_ready_branch_processed_before_slow_first_task_and_repairs_last(tmp_path):
    runtime = Runtime.__new__(Runtime)
    runtime.output, runtime.current, runtime.revision = tmp_path, 'seed', 'revision'
    runtime.results = {}
    runtime.capacity = {'selected': {'builds': 3}}
    runtime.ledger = Ledger(tmp_path / 'ledger.sqlite', 5)
    fast_processed = threading.Event()
    order = []

    def build(task, *args):
        if task.task_id == 'slow':
            assert fast_processed.wait(5), 'Scheduler waited for slow branch in plan order'
        return {}

    def merge(task, *args):
        order.append('merge:' + task.task_id)
        if task.task_id == 'fast':
            fast_processed.set()
        if task.task_id == 'failed':
            return {'status': 'repair_pending', 'feedback': {'defects': ['shape']}, 'force_strong': True}
        return {'status': 'candidate_committed'}

    def repair(task, **kwargs):
        assert {x for x in order if x.startswith('merge:')} == {'merge:slow', 'merge:fast', 'merge:failed'}
        assert kwargs['start_attempt'] == 1 and kwargs['force_strong']
        order.append('repair:' + task.task_id)
        return {'status': 'candidate_committed'}

    runtime.build_branch, runtime.merge_branch, runtime.work = build, merge, repair
    runtime.schedule(Plan(summary='three independent objects', tasks=[
        Work(task_id=name, object_ids=[name], instruction='build', parallel_safe=True)
        for name in ('slow', 'fast', 'failed')]))
    assert order.index('merge:fast') < order.index('merge:slow')
    assert order[-1] == 'repair:failed'
    assert all(row['status'] == 'candidate_committed' for row in runtime.results.values())


def test_optional_objects_require_explicit_permission_and_keep_scope():
    task = Work(task_id='props', object_ids=['mouse', 'box'], optional_object_ids=['box'], instruction='build')
    proposal = Proposal(parent_revision='r', object_ids=task.object_ids, route='code',
                        code='pass', reason='supported mouse', omitted_objects={'box': 'ambiguous in source'})
    validate_scope(proposal, task, 'r')
    assert review_scope(task, proposal).object_ids == ['mouse']
    assert task.object_ids == ['mouse', 'box']
    with pytest.raises(ValueError, match='optional'):
        validate_scope(proposal, task.model_copy(update={'optional_object_ids': []}), 'r')
    with pytest.raises(ValueError, match='at least one'):
        Proposal(parent_revision='r', object_ids=['box'], route='code', code='pass', reason='none',
                 omitted_objects={'box': 'ambiguous'})
    with pytest.raises(ValueError, match='nonempty'):
        Proposal(parent_revision='r', object_ids=['box', 'mouse'], route='code', code='pass', reason='none',
                 omitted_objects={'box': ' '})


def test_critic_explicitly_separates_sibling_ownership():
    runtime = Runtime.__new__(Runtime)
    runtime.capacity = {'selected': {'model_calls': 2}}
    packets = []
    from agen3d.multiagent.aha.contracts import Review
    def call(role, schema, packet, images, **kwargs):
        packets.append(packet)
        return Review(candidate_revision='r', verdict='pass', severity='routine',
                      observations=['fixture'], defects=[], reviewed_images=list(images))
    runtime.call = call
    task = Work(task_id='fireplace', object_ids=['insert', 'hearth'], instruction='make insert and hearth')
    runtime.critic(task, {'candidate_revision': 'r', 'images': {'i': 'i.png', 'h': 'h.png'},
                         'object_views': {'insert': ['i'], 'hearth': ['h']},
                         'candidate_objects': {'insert': {'parts': 2}, 'hearth': {'parts': 1}}})
    insert = next(p for p in packets if p['object_id'] == 'insert')
    assert insert['sibling_objects'] == {'hearth': {'parts': 1}}
    assert 'never demand a sibling' in insert['scope_rule']
