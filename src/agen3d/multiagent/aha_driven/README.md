# AHA-driven

Start a session with the [room reconstruction guide](../README.md). The supervising agent chooses each task and when to commit it. Each command reopens the saved session.

For long commands such as `build`, `wave`, and `review`, set `yield_time_ms` to `30000` in `exec_command`. If it returns a running session, wait on that session directly with empty `write_stdin` calls and `yield_time_ms` set to `60000`. Skip the sleep between calls.

## Build an object

Use a source image ID from `session.json` and an object ID chosen for this room. For example, a task for a visible desk could be:

```json
{"task_id":"desk","object_ids":["desk_main"],"instruction":"Build the observed desk using the selected views."}
```

From the project root, use the paths and candidate ID returned by each command.

```bash
driven() { .venv/bin/python -m agen3d.multiagent.aha_driven.cli --env-file .env "$@"; }
session=recon/studio/driven

driven status "$session"
driven packet "$session" --task task.json --images SOURCE_IMAGE_ID
driven propose "$session" --packet PACKET_PATH
driven build "$session" --task task.json --proposal PROPOSAL_PATH
driven review "$session" --candidate CANDIDATE_ID
driven commit "$session" --candidate CANDIDATE_ID
```

Repeat for the room's objects. If a review requests repair, revise the proposal and build again. Run `driven final-review "$session"` when the room is ready. Read `handoff.json` for the layout verdict.

## Parallel tasks and object inventories

Use `wave SESSION --plan PLAN.json` for a group of dependency-ready tasks marked `parallel_safe`. Use `merge SESSION --branch BRANCH_ID`, then review and commit each merged candidate.

To use Boxer detections, add `--inventory /path/to/inventory.json` at initialization. Read `boxer-inventory.json` for the boxes and crops. Register a plan with `inventory-plan SESSION --plan PLAN.json`. Assign each detection ID to one task or include it in `omissions` with a reason. Then `wave SESSION` uses that plan.


## Failed tasks and downstream recovery

Both controllers default to `max_task_attempts: 5`: one initial construction,
 two repairs, then two extra repairs. Global budget and takeover limits still apply.
Driven keeps the supervisor in control of each repair; use review/error feedback
in the next proposal. Serial builds and parallel branch builds share a persisted
per-task attempt counter. Merging a branch does not consume another attempt.
Keep stable task IDs; do not rename tasks to bypass the limit.

After all five attempts fail, record the terminal failure:

```bash
driven abandon "$session" --task task.json --reason "Five attempts failed: describe remaining defects"
```

Children wait until parents are committed or explicitly abandoned. They then
receive failed-parent context, the current inventory, and reference geometry.
Use an existing floor/support when appropriate; never assume rejected geometry
was committed. Keep the assigned object scope. If a shared replacement support
is essential, assign it once as a separate repair task before its consumers;
do not have multiple children independently rebuild it. If no valid fallback
exists, report it and abstain rather than create floating objects.

`depends_on` records construction context; `order_after` records completion-only
execution barriers. Exclusive lighting waits for earlier tasks to finish, but
unrelated task failures do not suppress lighting. Failed tasks remain failures
in the results and do not become accepted merely because children can proceed.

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
