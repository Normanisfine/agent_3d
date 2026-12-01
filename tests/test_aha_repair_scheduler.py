"""Continuous repairs, adaptive ownership, and non-dropping plan validation."""
import threading
from types import SimpleNamespace

import pytest

from agen3d.multiagent.aha.contracts import Plan, Work, RepairDecision
from agen3d.multiagent.aha.runtime import Runtime
from agen3d.multiagent.aha.repair_scheduler import repair_ownership
from agen3d.multiagent.store import Ledger


def runtime(tmp_path, adaptive=False):
    r = Runtime.__new__(Runtime)
    r.output, r.current, r.revision = tmp_path, 'seed', 'r'
    r.results, r.inventory = {}, {}
    r.c = SimpleNamespace(concurrent_repairs=True, adaptive_repairs=adaptive,
                          max_task_attempts=None, source_images={})
    r.capacity = {'selected': {'builds': 2}}
    r.ledger = Ledger(tmp_path/'ledger.sqlite', 5)
    return r


def test_independent_repairs_overlap_and_eligible_child_starts(tmp_path):
    r = runtime(tmp_path)
    tasks = [Work(task_id=x, object_ids=[x], instruction='build', parallel_safe=True)
             for x in ('a', 'b')]
    tasks.append(Work(task_id='child', object_ids=['child'], instruction='build',
                      depends_on=['a'], parallel_safe=True))
    counts = {'a': 0, 'b': 0, 'child': 0}
    barrier = threading.Barrier(2)
    def build(task, *args):
        counts[task.task_id] += 1
        if task.task_id in ('a', 'b') and counts[task.task_id] == 2:
            barrier.wait(timeout=3)
        return {'attempt': counts[task.task_id]}
    def merge(task, branch, *args):
        if task.task_id != 'child' and branch['attempt'] == 1:
            return {'status': 'repair_pending', 'feedback': {'defects': ['extent']}}
        return {'status': 'candidate_committed'}
    r.build_packet = lambda *args: {}
    r.build_branch, r.merge_branch = build, merge
    r.schedule(Plan(summary='independent repairs', tasks=tasks))
    assert counts == {'a': 2, 'b': 2, 'child': 1}
    assert all(x['status'] == 'candidate_committed' for x in r.results.values())


def test_unrepairable_support_escalates_once_then_releases_child(tmp_path):
    r = runtime(tmp_path, True)
    calls = []
    def call(*args, **kwargs):
        calls.append(args)
        return RepairDecision(action='blocked', reason='Missing support requires its owner', instruction='Repair support first')
    r.call = call
    r.build_packet = lambda *args: {}
    r.build_branch = lambda *args: {}
    r.merge_branch = lambda *args: {'status': 'repair_pending', 'feedback': {'error': 'Worker abstained: missing support'}}
    task = Work(task_id='a', object_ids=['a'], instruction='build', parallel_safe=True)
    r.schedule(Plan(summary='missing support', tasks=[task]))
    assert len(calls) == 1
    assert r.results['a']['status'] == 'blocked_construction'


def test_ownership_repair_preserves_nonconflicting_required_objects(tmp_path):
    r = runtime(tmp_path, True)
    plan = Plan(summary='collision', tasks=[
        Work(task_id='shell', object_ids=['wall_tv'], instruction='wall'),
        Work(task_id='tv', object_ids=['wall_tv', 'switch'], instruction='television')])
    corrected = plan.model_copy(update={'tasks': [plan.tasks[0], plan.tasks[1].model_copy(
        update={'object_ids': ['television', 'switch']})]})
    r.call = lambda *args, **kwargs: corrected
    assert repair_ownership(r, plan).tasks[1].object_ids == ['television', 'switch']
    r.call = lambda *args, **kwargs: corrected.model_copy(update={'tasks': [corrected.tasks[0],
        corrected.tasks[1].model_copy(update={'object_ids': ['television', 'new_object']})]})
    with pytest.raises(ValueError, match='dropped'):
        repair_ownership(r, plan)
