# AHA-auto

AHA-auto prepares a reference from the walkthrough, creates a Blender seed with the source cameras, and plans objects from the observed room. It schedules independent builds in parallel, merges them into one scene, and requests repairs when visual review finds a problem.

See the [room reconstruction guide](../README.md) for the launch command and inputs.

## Run outputs

- `report.json` records the job status, current scene, timing, and model costs.
- `tasks.json` records the result of each construction task.
- `construction-config.json` contains the prepared room inputs. Reuse it to build from the same reference with either controller and a new output directory.
- `handoff.json` identifies the reviewed scene. A `layout_validated` status means it passed final layout review.

If preparation finished and the job stopped at reference review, rerun the same command with `--resume-preparation` to reuse the prepared reference.

## Scheduling, review and partial abstention

Independent branches build from the same immutable parent. The auto scheduler now
consumes completed futures instead of waiting in plan order. It merges, verifies,
prepares evidence, reviews and commits through one canonical writer. Failed merge
or review results are queued for repair **after the other branches in that wave**
are processed. A deferred repair is not terminal: dependent tasks remain blocked
until it actually commits or exhausts its attempts. Completion order can change
scene context and model decisions; runs are not guaranteed deterministic.

Object reviewers already share the configured model-call semaphore. Each reviewer
now gets explicit sibling ownership and metadata, so an insert reviewer should not
demand geometry owned by a separate hearth. This reduces ambiguous prompts but is
not a guarantee of correct model judgments. Cross-task merged-scene reviews and
GPU evidence rendering remain serial. No passing review is reused across changed
scene context; stale-parent, camera, scope, image binding and final review checks
remain in force. The next optimization would require proven context invalidation
for supports, neighboring geometry, materials and projected occluders before
branch reviews could be reused after rebasing.

A planner can set `Work.optional_object_ids` to a subset of assigned IDs. A code
proposal keeps its complete `object_ids` and records each permitted omission in
`omitted_objects: {"id": "source-based reason"}`. At least one object must still be
constructed; otherwise use `route=abstain`. Omitted objects must be absent before
and after construction. They cannot delete existing objects, create placeholders,
or weaken validation of required IDs. Auto and driven review only constructed
objects and retain explicit omissions in validation and commit receipts. A local
commit with optional omissions is not final scene acceptance.

`ledger.sqlite` events include `branch_build_completed`, `branch_ready`
(scheduler consumption), `branch_processed`, `branch_committed`,
`deferred_repair_started` and `critic_completed`. Event timestamps and durations
make build overlap, queue wait and reviewer wall time measurable. Summed model-call
durations can overlap and must not be reported as elapsed runtime or serial speedup.

### Disable the per-task attempt ceiling

Set `"max_task_attempts": null` in the run config for unlimited construction
attempts, or a positive integer for a finite ceiling (default: 5). Attempt
history is still recorded by driven across serial/wave builds and session reopen.
In unlimited mode driven may abandon a task with an explicit reason without
exhausting a numeric budget; passing candidates must still be resolved first.
Auto retries until success or another stop condition, so a nonconverging task can
delay subsequent waves indefinitely. Existing concurrency, review gates, global
budgets/takeover limits and per-operation timeouts are unchanged.

### Task-level completion repair budget

`completion_repair_budget: 3` allows up to three whole-scene repair continuations
after the first valid rejected final review (up to four final reviews total).
This adapts upstream AHA-3D's distinction between task completion and object
repairs; our trigger is a final-review rejection, not an agent Stop hook.
Individual object builds do not consume this budget. Driven persists rejected
final-review counts across reopen and blocks further builds/reviews after
exhaustion, while export remains available. Invalid reviews do not consume it.
Auto performs up to three final repair/review rounds, subject to existing global
takeover/budget constraints and the final repair's 32-object scope limit. This
does not terminate a nonconverging object loop before final review is reached.

## Deliver verified candidates with unresolved defects

`retain_failed_candidates: true` (default) keeps the latest technically verified
candidate when a task exhausts its attempts or is terminally abandoned. Results
remain `candidate_committed`, with `quality_status: needs_repair`,
`retained_after_failure: true`, and the review/defects attached. Children can
continue using the actual committed inventory. The canonical export includes
these objects and lists `retained_with_defects`; it never claims visual acceptance.
An older object-local candidate is scoped-merged onto the latest scene and reopened
for verification. Invalid/tampered geometry and stale global edits are not promoted.
If no usable candidate exists, the task remains terminally blocked and its children
can still be attempted. This policy does not add construction attempts.

For driven sessions, use `abandon --task TASK.json --reason REASON` after exhausting
the budget to finalize a rejected serial candidate or an exhausted build failure.
`wave-run` automatically retains a visually rejected candidate at the attempt ceiling.
Normal `commit` still requires a passing review; the marked retention path is explicit.
Register a fresh full plan with `register-plan --plan PLAN.json` before driven builds
to enforce `initial_task_min`/`initial_task_max` and stable ownership across retries.
