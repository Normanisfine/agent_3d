"""Continuous independent build/repair queue; one canonical writer and fresh reviews."""
import copy
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

from .contracts import Plan, RepairDecision
from .scheduling import dependency_plan, dependencies_finished
from ..local_codex import CodexTransportError
from ..store import BudgetExceeded, save


def ownership_conflicts(plan):
    owners = {}
    for task in plan.tasks:
        for oid in task.object_ids:
            owners.setdefault(oid, []).append(task.task_id)
    return {oid: tasks for oid, tasks in owners.items() if len(tasks) > 1}


def repair_ownership(runtime, plan):
    conflicts = ownership_conflicts(plan)
    if not conflicts:
        return plan
    if not runtime.c.adaptive_repairs:
        raise ValueError('Conflicting object ownership: ' + str(conflicts))
    corrected = runtime.call('plan_repair', Plan, {
        'instruction': 'Fix duplicate semantic ownership before any construction. Keep task IDs, '
            'task order, task count, and object count per task. Preserve all non-conflicting IDs. '
            'Rename colliding IDs to distinct semantic identities; update instructions and reads '
            'to distinguish a wall from its mounted television. Do not omit objects.',
        'plan': plan.model_dump(), 'conflicts': conflicts,
        'committed_tasks': {k: v.get('task') for k, v in runtime.results.items()
                            if v['status'] == 'candidate_committed'},
        'current_inventory': runtime.inventory}, runtime.c.source_images, strong=True)
    if [t.task_id for t in corrected.tasks] != [t.task_id for t in plan.tasks]:
        raise ValueError('Plan repair changed task identities/order')
    for old, new in zip(plan.tasks, corrected.tasks):
        if (runtime.results.get(old.task_id, {}).get('status') == 'candidate_committed'
                and old.object_ids != new.object_ids):
            raise ValueError('Plan repair cannot rename committed object ownership')
        if len(old.object_ids) != len(new.object_ids) or not (
                set(old.object_ids) - set(conflicts)) <= set(new.object_ids):
            raise ValueError('Plan repair dropped or reassigned non-conflicting objects')
        if set(new.optional_object_ids) - set(old.optional_object_ids):
            raise ValueError('Plan repair cannot make required objects optional')
    if ownership_conflicts(corrected):
        raise ValueError('Plan repair did not resolve ownership conflicts')
    runtime.ledger.event('plan_ownership_repaired', {'conflicts': conflicts})
    save(runtime.output/'repaired-plan.json', corrected.model_dump())
    return corrected


def schedule(runtime, plan):
    plan = repair_ownership(runtime, plan)
    plan, edges = dependency_plan(plan)
    save(runtime.output/'dependency-plan.json', {'plan': plan.model_dump(), 'added_edges': edges,
         'policy': 'Continuous independent initial/repair builds; serial fresh merge/review/commit'})
    attempts, feedback, adaptations = {}, {}, {}
    escalated = set()
    wave = 0
    slots = runtime.capacity['selected']['builds']
    def finish(task, result):
        if result['status'] == 'blocked_construction':
            result = runtime.finish_failed_task(task, result.get('reason'))
        if result['status'] != 'repair_pending':
            runtime.results[task.task_id] = {**result, 'task': task.model_dump()}
        else:
            feedback[task.task_id] = result['feedback']
            limit = runtime.c.max_task_attempts
            if limit is not None and attempts[task.task_id] >= limit:
                runtime.results[task.task_id] = {**runtime.finish_failed_task(task, result['feedback']),
                    'task': task.model_dump()}
        save(runtime.output/'tasks.json', runtime.results)
        save(runtime.output/'repair-queue.json', {'attempts': attempts, 'feedback': feedback,
             'active_plan': plan.model_dump()})
    with ThreadPoolExecutor(max_workers=slots) as pool:
        running = {}
        while len(runtime.results) < len(plan.tasks):
            active = {t.task_id for t in running.values()}
            ready = [t for t in plan.tasks if t.task_id not in runtime.results and
                     t.task_id not in active and dependencies_finished(t, runtime.results)]
            # Newly eligible tasks get a turn before repeatedly failing tasks.
            ready.sort(key=lambda t: attempts.get(t.task_id, 0))
            for task in ready:
                if len(running) >= slots:
                    break
                if not task.parallel_safe and running:
                    continue
                n = attempts.get(task.task_id, 0)
                prior = feedback.get(task.task_id)
                structural = prior and any('abstain' in str(v).lower() for v in prior.values())
                if runtime.c.adaptive_repairs and prior and (structural or n % 3 == 0) and adaptations.get(task.task_id) != n:
                    decision = runtime.call('repair_plan', RepairDecision, {
                        'task': task.model_dump(), 'feedback': prior, 'attempts': n,
                        'current_inventory': runtime.inventory,
                        'instruction': 'Diagnose the root cause. Return retry with a materially revised '
                            'instruction when repair is possible within assigned IDs. Preserve required '
                            'objects and camera/world basis. For missing support outside scope or '
                            'unresolvable ownership/evidence, return blocked with the required plan change; '
                            'do not repeat an impossible request or invent support.'},
                        runtime.c.source_images, strong=True)
                    adaptations[task.task_id] = n
                    runtime.ledger.event('adaptive_repair', {'task': task.task_id, **decision.model_dump()})
                    if decision.action == 'blocked':
                        finish(task, {'status': 'blocked_construction', 'reason': decision.reason})
                        continue
                    task = task.model_copy(update={'instruction': decision.instruction})
                    plan = plan.model_copy(update={'tasks': [task if t.task_id == task.task_id else t for t in plan.tasks]})
                attempts[task.task_id] = n + 1
                wave += 1
                if not task.parallel_safe:
                    result = runtime.work(task, feedback=prior, start_attempt=n, attempt_budget=1)
                    finish(task, result)
                    break
                snapshot = copy.copy(runtime)
                snapshot.results = dict(runtime.results)
                force_strong = n >= 2 or (prior or {}).get('severity') == 'critical'
                if force_strong and task.severity != 'critical' and task.task_id not in escalated:
                    if getattr(runtime, 'takeovers', 0) >= getattr(runtime.c, 'max_takeovers', 3):
                        attempts[task.task_id] = n
                        finish(task, {'status': 'blocked_construction', 'reason': 'Strong takeover limit'})
                        continue
                    runtime.takeovers = getattr(runtime, 'takeovers', 0) + 1
                    escalated.add(task.task_id)
                snapshot._repair_force_strong = force_strong
                # Persist actionable feedback even when construction failed before a candidate existed.
                original_packet = snapshot.build_packet
                snapshot.build_packet = lambda t, f=prior, original=original_packet: original(t, f)
                future = pool.submit(snapshot.build_branch, task, wave, runtime.current, runtime.revision)
                running[future] = task
                runtime.ledger.event('repair_queue_submitted', {'task': task.task_id, 'attempt': n+1, 'wave': wave})
            if not running:
                if ready:
                    continue
                raise ValueError('Repair scheduler has no runnable tasks')
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                task = running.pop(future)
                wave += 1
                try:
                    result = runtime.merge_branch(task, future.result(), wave)
                except (BudgetExceeded, CodexTransportError):
                    raise
                except Exception as exc:
                    result = {'status': 'repair_pending', 'feedback': {'error': f'{type(exc).__name__}: {exc}'}}
                finish(task, result)
    save(runtime.output/'progress.json', {'phase': 'construction_finished', 'results': runtime.results})
    return plan
