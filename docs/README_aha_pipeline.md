# Updated AHA auto and driven pipeline

This document describes the implementation in `src/agen3d/multiagent/aha` and
`aha_driven`, and the next FloorPlan209 experiment configuration. Historical
experiment outputs are unchanged. No new full reconstruction has been launched.

## Configuration

```json
{
  "max_task_attempts": null,
  "completion_repair_budget": 3,
  "targeted_evidence": true,
  "adaptive_repairs": true,
  "concurrent_repairs": true,
  "parallelism": {
    "enabled": true,
    "max_builds": 4,
    "max_model_calls": 4,
    "memory_per_build_gib": 4,
    "benchmark": true
  }
}
```

These flags are enabled in experiment 09's three requested controller configs.
The library defaults keep the optimizations off, allowing the old scheduling and
evidence paths to remain available for comparison. The default object-attempt
ceiling is still five unless explicitly set to null. Host calibration may select
fewer than four workers. Rendering/GPU work and canonical commits remain serial.

`concurrent_repairs` selects auto's new queue. `adaptive_repairs` enables its
ownership correction and repair diagnosis; use both together for auto. Driven
uses its explicit `wave-run` command for pipelining and the outer supervisor for
repair scheduling; the auto queue flag does not turn driven into auto.

## Two different repair budgets

`max_task_attempts` counts construction attempts for an individual task. Null
removes that numeric ceiling. Driven retains counters across serial operations,
waves, and session reopen. Merge/review/commit is not another construction attempt.

`completion_repair_budget` allows three whole-scene repair continuations after
the first valid rejected final review: at most four final reviews in that sequence.
Invalid review responses do not consume a geometric repair continuation. Driven
persists rejection counts across reopen and prevents further builds/final reviews
after exhaustion; incomplete export remains available. Auto may stop earlier on
existing budget/takeover constraints or its 32-object final-repair scope limit.

This adapts the **separation** in upstream AHA-3D, rather than installing a copy
of its completion hook. Upstream's `repair_budget` counts blocked completion-hook
continuations, not object edits. Here the trigger is a valid final-review rejection.
A nonconverging object loop that never reaches final review is not bounded by the
completion budget. Transport, operation timeouts, and global budgets still apply.

## Auto: continuous independent work

The original scheduler built a wave concurrently, merged/reviewed branches in
completion order, then completed deferred repairs serially before the next wave.

With `concurrent_repairs: true`:

1. Validate ownership before construction. A semantic ID must not belong to two
   planned construction tasks.
2. Add conservative read/write conflict edges and exclusive-task barriers.
3. Submit eligible independent builds into available worker slots. Repair attempts
   return to the same queue. Tasks with fewer attempts get priority so a repeatedly
   failing task does not monopolize every available slot.
4. Build each branch from an immutable canonical snapshot.
5. Process completed branches on one writer thread: scoped import/rebase, fresh
   reopen verification, fresh evidence, native critique, then commit only on pass.
6. Refill slots with eligible work, including independent repairs and children
   whose dependency barriers are satisfied. A failed task is terminal only after
   an explicit blocked result or exhaustion of a finite configured limit.

Object-local repair builds can overlap. Canonical merge/review/commit remains
serial. A new task can become eligible before every old wave member completes.
Exclusive shell/world/material work still waits for conflicting work; concurrency
is never inferred solely from different task names.

The current queue refills between completion-processing steps. It is not a fully
asynchronous renderer/reviewer service, and a synchronous planner diagnosis or
exclusive operation can still delay the main scheduling thread.

Implementation: [repair_scheduler.py](../src/agen3d/multiagent/aha/repair_scheduler.py),
[scheduling.py](../src/agen3d/multiagent/aha/scheduling.py).

## Adaptive repair: what it does and what it does not do

Before auto scheduling, duplicate ownership can trigger a supervisor plan-repair
call. The replacement must retain task identities/order, object counts per task,
and every non-conflicting object ID. It cannot make required objects optional or
leave duplicate owners. The corrected plan is recorded in `repaired-plan.json`.
For example, a television incorrectly assigned the architectural wall's `wall_tv`
ID can receive its own ID before either construction request runs.

During the continuous queue, worker abstention or every third unsuccessful
attempt triggers a compact supervisor diagnosis. The supervisor can:

- Return a revised instruction for another attempt within the same object scope.
- Declare an actionable blocker when evidence/support/ownership cannot be repaired
  inside that scope. This releases dependent tasks with explicit failed-parent
  context instead of endlessly repeating an impossible request.

This does **not** automatically expand ownership, reconstruct missing supports,
or re-open previously committed parent tasks. Such changes require an explicit
supervisor plan update. A generic worker cannot repair someone else's wall just
because its own task needs that wall. The adaptive model's effectiveness has not
been established by the scripted smoke tests.

## Preserve progress without publishing rejected geometry

After a constructed and verified candidate receives a repair verdict, the job
stores its generated program, candidate file fingerprint, and actionable defects
in `repair-history/<task_id>.json`. Subsequent auto builds and driven packets
include this information. It is ignored if object scope differs or the candidate
file has changed.

Builders are instructed to preserve working parts of the previous program and
correct the named defects. They still generate a complete assigned-object program
against the **current canonical parent**. The rejected candidate is not committed
or loaded as the whole-scene base. This preserves useful program context while
avoiding stale-parent overwrites. It is not a Blender scene-diff/patch engine.
Prior code adds input tokens; whether it reduces total tokens depends on avoiding
regressions and repeated generation. No net saving is claimed yet.

## Targeted object evidence

For local task reviews, the scene is inspected in full, with unchanged source
cameras and scene context. Object-silhouette processing and focus packets are then
restricted to the task's IDs, plus any explicit required IDs in the native spec.
The complete mesh export is preserved separately as `export/full-model.*`.
The selected export has its own geometry hash and explicit target metadata;
the native evidence binding validates the selected artifacts at canonical paths.

Whole-scene final review continues to use full evidence. Non-mesh-only tasks fall
back to full contour context; lights additionally use the existing shaded
appearance evidence path. All required source/object views are retained.

This avoids generating every unrelated object's contour and focus images on each
small repair. It does not skip verification or reuse a previous visual pass after
a scene change. It also does not yet cache full-scene inspection/render work or
per-object critic verdicts. Unrelated occluders and neighbors can change review
validity, so such caching needs explicit dependency fingerprints first.

Implementation: [object_evidence.py](../src/agen3d/multiagent/aha/object_evidence.py).

## Driven: fewer supervisor round trips

Existing `wave`, `merge`, `review`, and `commit` commands remain available.
Use the new combined command for independent tasks:

```bash
python -m agen3d.multiagent.aha_driven.cli wave-run SESSION --plan PLAN.json
```

`wave-run` launches one eligible frontier and processes branches in completion
order while remaining builds continue. For each branch it merges, generates fresh
evidence, reviews, and commits only a pass. It returns compact `committed`,
`repair_pending`, or `failed` summaries, candidate IDs, and actionable feedback.
The supervisor can revise task instructions and submit another independent repair
wave without three separate CLI/model turns per branch.

The supervisor still chooses the next frontier and handles exclusive tasks and
support replanning. Driven does not autonomously loop through all room tasks.
Plain `wave` still builds only, preserving explicit operation control.

## Artifacts and observations

- `dependency-plan.json`: effective dependency graph and selected queue policy.
- `repaired-plan.json`: validated ownership correction, when needed.
- `repair-queue.json`: auto attempts, feedback, and current plan snapshot.
- `repair-history/`: prior verified candidate programs and repair feedback.
- `ledger.sqlite`: submissions, adaptive diagnoses, construction/review costs,
  commits, and other timing events.
- `completion-state.json`: auto's final-review continuation count and outcome.
- `session.json`: driven's persisted attempt and completion counters.

Auto queue snapshots support audit; automatic construction resume is not yet
implemented. Do not relabel them as a resumable execution checkpoint.

## Validation and measurement limits

Unit/regression coverage includes independent repair overlap, eligible children,
blocked-support diagnosis, ownership repair preserving required scope, modified
candidate rejection, unlimited wave attempts, persistence, and combined driven
merge/review/commit.

Zero-model smoke scripts under experiment 09:

- `smoke_continuous_repairs.py`: invokes the production scheduler with scripted
  build delays/repair verdicts and real saved-object Blender merges/reopens.
- `smoke_targeted_evidence.py`: produces full and targeted native evidence for the
  same immutable saved scene, checking target coverage and image-count reduction.
- `smoke_repair_policies.py`: earlier policy prototype; its planner/review responses
  are scripted and it is not the production scheduler.

These checks establish control flow and artifact validity, not visual acceptance
or real inference-token savings. Parallel execution itself does not reduce token
count. Savings would come from avoided failed calls, smaller evidence work, and
fewer supervisor conversations. The full experiment's smoke receipt must be
refreshed before launch; no paid/live-model reconstruction is part of these checks.

### Recorded local smoke results

The production scheduler replay (two repetitions, reversed policy order) averaged
**4.437 s** for serial repairs and **3.624 s** for the continuous queue: about
**18.3% less elapsed time**. Both used eight scripted build calls, with identical
final semantic inventories after real Blender merge/reopen checks.
[Scheduler result](../../agen3d_exp/09_aha_floorplan209_update_dependency/smoke-tests/continuous-production/result.json).

On a saved fireplace candidate with 17 scene object IDs, full evidence took
**30.88 s** and generated 120 packet images; targeted evidence for four assigned
IDs took **27.13 s** and generated 81 packet images. The full inspection still
runs, which limits the speedup. This was one full-then-targeted pair, not a
repeated performance benchmark. The local critic already selected target images
before this change, so fewer generated packet images do not directly imply fewer
critic input tokens. Both paths passed the native evidence-binding checks.
[Evidence result](../../agen3d_exp/09_aha_floorplan209_update_dependency/smoke-tests/targeted-evidence/result.json).

All smoke runs used zero live model calls. The AHA/experiment regression suite passed **127 tests**, including the new
scheduler, repair-history, targeted-export and driven wave-run checks. Static
experiment preflight also passed.

## Experimental critic batching (off by default)

```json
{ "critic_batching": false, "critic_batch_size": 2 }
```

Set `critic_batching` to true to group local object reviews into batches of two
to four. The existing `max_model_calls` limit bounds concurrent batch calls.
With batching off, the original parallel one-object calls remain in use. The
shared Runtime critic means both auto and driven use the same switch. Whole-scene
final review and Blender/evidence generation are unchanged.

Each batch contains every required image for each object, shared task/sibling
context, and a separate structured review per object. Validation rejects missing,
extra or duplicate object IDs; stale candidate revisions; missing, mixed or
duplicate image IDs; and pass/repair contradictions. No aggregate-only pass is
accepted. Invalid batches fail closed without an automatic per-object fallback
that could hide cost or disagreement. Per-object outcomes and batch size are
recorded in `critic_completed` ledger events.

Potential savings come from fewer repeated prompts/model invocations, not from
discarding views. Individual reviews already run concurrently, so a larger batch
can reduce tokens but still increase elapsed time. Shared attention can also
change defect detection; test before enabling for an experiment.

The bounded live comparison script is
`agen3d_exp/09_aha_floorplan209_update_dependency/test_live_critic_batch.py`. It
uses one saved candidate (two previously rejected windows and two passing doors),
compares one-object requests with batches of two and four, and repeats in reversed
order: 14 planned model calls, no construction or whole-scene review. Historical
verdicts are comparison expectations, not independent ground truth. Token usage,
cached input, elapsed time, per-object defects, and coverage validation are saved
for every mode. Two repetitions cannot establish statistical significance.

### Live critic batching result

The bounded test completed 14 actual model calls (284,172 recorded input+output
tokens in total) with the same saved evidence and model settings. Across two
reversed-order repetitions, mean attempted-review costs were:

- Individual parallel: **11.65 s**, **75,909 tokens**; 2/2 valid responses at the
  four-object aggregate level. Both repetitions passed all four objects.
- Batches of two: **23.95 s**, **41,881 tokens** (**44.8% fewer**); 2/2 valid.
  The first repetition passed everything; the second rejected both windows for
  sash/muntin geometry, a different complaint from the historical height defects.
- Batch of four: **21.85 s**, **24,297 tokens** (**68.0% fewer per attempt**);
  only 1/2 valid. One response ended with incomplete JSON and failed closed.
  The valid repetition passed everything. This is not a reliable cost-per-success
  estimate; retry costs would reduce the apparent saving.

Mean uncached-input reductions were about 31.7% and 68.6% respectively; cached
input and output have different prices, so total-token savings are not dollar
savings. Individual mode already runs four model calls concurrently; batching
reduced repeated context but did not improve elapsed time in this sample.

The prior window-height rejections were not reproduced by either individual run.
Prior reviews therefore cannot serve as independent truth for this test. The
batched verdict change also does not establish improved defect detection.
Batching remains **off in the next-run configs**. Use it only as an experimental
token/latency tradeoff until a larger independently checked defect set validates
quality and response reliability. No additional live calls were made to hide or
replace the failed response.

[Raw runs](../../agen3d_exp/09_aha_floorplan209_update_dependency/smoke-tests/live-critic-batching/result.json)
and [summary](../../agen3d_exp/09_aha_floorplan209_update_dependency/smoke-tests/live-critic-batching/summary.json).
The updated regression suite passed **133 tests**.
