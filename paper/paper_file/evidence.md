# Evidence used in the draft

Read locally; the dashboards and original experiment artifacts were not modified.

- `../../dl_project_dashboard/README.md`, `../../dl_project_dashboard/assets/evidence.json`: FloorPlan209, AHa-3D authored_v8, uncalibrated scale; laptop 2 kg and friction manually assigned; kinematic pusher, not robot control; displacement with physics 0.0552871711 m.
- `../../progress-dashboard/README.md`, `../../progress-dashboard/overview.html`, `../../progress-dashboard/assets/coffee-evidence.json`: CA-1M 42897538, AHa-3D A2 meshes; six dynamic bodies and fixed table; uniform/average/spatial rest configurations pass; force-condition plate displacements 14.0691678971 / 14.6970385686 / 14.6886063740 mm. Eleven selected trials, with additional pose/friction conditions.
- `../../idea/agen3d.md`: research hypotheses and intended B0–B6 progression. This is a proposal, not experimental evidence.
- `../docs/repo_audit.md`: inspected upstream entrypoints and implementation revision.

The two dashboards largely report the same historical work; they are not independent replications. Neither supplies Agen3D reconstruction metrics, complete model-call cost comparisons, or measured physical ground truth. Historical simulation outputs were not independently revalidated. Do not present dashboard render replays as new simulator recordings.

Before submission: verify bibliography metadata, dataset release/terms, final scene splits and exact sampling; add quantitative results and uncertainty only after running the planned study. Review all claims against persisted artifacts.

## Added reconstruction evidence — 2026-11-15

Read `../../smallobj-video2blender` at the user's request; no files in that project were modified and no experiments were rerun.

- `results/test_opus/summary.json`: source of the pooled and equal-scene-weight D recall and mean time/API-equivalent cost tables. The paper values were recalculated from saved counts/per-run summaries, not copied from rounded prose.
- `results/test_opus/README.md` and `runs.md`: three scenes, five arms, seed 0, driver, original workflow limits, audit and restart history, acceptance outcomes, generation attempts/acceptances/retention and alignment diagnostics.
- `configs/thresholds.json`, `src/smallobj/evaluate.py`, `score.py`, `align.py`, `report.py`, and `scripts/report_checkpoint.py`: frozen distance/IoU criteria, greedy one-to-one pairing, physical-size bins, full retained-GT denominator, visibility diagnostic and GT-camera-based scale alignment.
- `configs/prompts/A0.md`, `A3r.md`, `A3v.md`: reconstruction scope and rule/agent-selected generation policies.
- `results/test_a1/README.md`: older ten-scene Codex cohort, reported separately because runtime rules and coverage differ.
- `results/dev_opus/README.md`: same-video access issue in development A3v; not used as independent comparative evidence.
- `results/checkpoint/summary.md` and `results/phase2_dev.md`: development history and protocol revisions; their pre-freeze numbers are not pooled with frozen test results.

The A-series study is prior companion-project evidence, not an Agen3D B-series result. Do not reinterpret API-equivalent costs as billed totals, Sim(3)-corrected geometry as recovered RGB metric scale, or physical-size bins as projected-area bins. The saved test archive reports audit passes; these audits were not independently repeated here. `existing-results.json` records the numeric extraction and source hash for review.

## Research blueprint incorporated — 2026-11-15

Source: `../../idea/chat.md`, the user's local export of the planning conversation previously shared through inaccessible ChatGPT links. Treated as research intent and design proposals, not as an independently verified literature source.

Changes in the manuscript:
- Introduction: central question and H1/H2/H3; evaluation/repair and cost-aware orchestration are primary, physics/robotics is downstream validation.
- `architecture.tex`: shared scene state, specialized tool workers, strong chief, local repair/escalation, revision-aware edits and a labeled proposed-system diagram.
- Routing: candidate open/spatial VLMs and chief roles, shared hosting, measured memory/latency and full accounting; no unverified GPU capacity, cloud price, publication venue or checkpoint-availability assertions copied from the chat.
- `completion.tex`: retrieval/procedural-first generation, constrained placement and validation; uncertainty in physical parameters and five levels of physics/robot evaluation. The reported 3.13 kg tissue estimate is a diagnostic example, not a measured error against mass GT.
- Evaluation: AI2-THOR + CA-1M remain the primary reconstruction datasets following `idea/agen3d.md`; VisionSIM is optional diagnostics, ReplicaCAD a later physics candidate, and robot benchmarks later evaluation directions.
- Experimental naming: chat E0–E6 maps to proposed B0–B6; existing companion-project A-series results remain separate. Added the cheap-worker/no-critic control and fixed-driver rubric comparison.

Scope reconciliation: the chat proposes a 5% medium/large projected-area boundary; the existing Agen3D draft/harness uses 10%. This revision preserves the existing 10% proposal for consistency rather than silently changing evaluation code. These are development choices to freeze before new execution, not claimed community standards. The companion project's physical-size bins and legacy thresholds are unchanged.

No models, simulations, reconstruction experiments or tests were executed for this revision. Only document compilation and PDF rendering/inspection ran. The friend's reconstruction project was not modified.

## Current reconstruction-evaluation scope — supersedes earlier draft choices

At the user's explicit request, the paper now retains only Evan's existing reconstruction evaluation and archived results. The attribution to Evan follows the user's clarification; the bibliography retains the team attribution printed in the source repository. Removed the proposed Agen3D maximum-cardinality/IoU protocol, projected-area bins, visibility-filtered denominator, and empty F1/results table from the manuscript. Existing physical-size bins, I/D criteria, greedy matching, alignment and numerical results are unchanged.

Verification, routing and later generation/physics remain future system directions. They are not presented as a new completed evaluation contribution. This is a paper-scope correction: experimental code/configs in agen3d were not deleted or altered, and the friend's repository was not modified.

## Automated scheduler implementation evaluation — 2026-11-16 UTC

The automated wrapper is no longer the unchanged serial baseline described in
an earlier draft. `design/designv2.md` section 12 and `architecture.tex` describe
the new dependency/capacity stage, isolated parallel builds, serial semantic
merges, concurrent reviews and overlap-aware host accounting.

- `../recon/parallel-capacity-20261116-01/capacity.json`: 32 effective CPUs,
  approximately 48.10 GiB available RAM, and RTX 5090 diagnostics at measurement
  time. A small synthetic Blender probe selected four builds; model concurrency
  was capped at four by configuration, not derived from provider benchmarking.
- `../recon/parallel-evaluation-20261116-04/evaluation.json`: four independent
  fixture builds against the preserved FloorPlan209 shell; 11.323 s serial and
  6.625 s with four workers (1.709x). Both arms made four deterministic proposal
  calls, committed four fixtures, preserved pre-existing semantic signatures and
  reviewed cameras through real Blender validation, and had zero serial fallbacks.
  Each fixture proposal intentionally slept for 2 s. Visual reviews were stubbed.
  This single fixture run does not establish reconstruction quality, real API
  speed, statistical significance, or token savings.
- `scheduler-evidence.json`: copied numeric records with source SHA-256 hashes.
- `../recon/ai2thor_floorplan209/aha-20261116T004232Z/report.json`: failed serial
  run, 915.742 s, shell committed and door task exhausted repairs. Dependent tasks
  were blocked. Not an accepted reconstruction or a matched performance baseline.
- `../configs/multiagent/aha.floorplan209.parallel-eval.json`: live continuation
  configuration using the old reviewed shell and reference, new planning, the
  same configured models and a new $5 paid-API budget. The attempted live
  continuation was stopped at the user's request before a plan or construction
  tasks were produced. `stopped.json` preserves this outcome; pending model
  charges remain unknown. No full live evaluation was completed or restarted.

No changes were made to Evan's historical metrics, protocols or numeric results.
Full-room quality and cost per accepted reconstruction remain unestablished.

Final targeted verification: 75 tests passed, including the separate agent-driven
interface compatibility tests. The paper PDF was rebuilt and changed pages were
visually inspected; no overfull boxes were reported by the final LaTeX pass.


## Course-report revision — November 15, 2026 (local time)

This entry supersedes earlier format/scope notes above. The report now uses NeurIPS
2025 style with eight content pages and references starting on page nine. The
November 2 checkpoint at `../../checkpoint_report_nov_2.pdf` was read in full;
its author order, physics protocol and historical results anchor this revision.
The separate team/archive bibliography item was removed at the user's request,
while Evan's attribution and source provenance remain here and in the report.

Exact metric equations were checked against:
- `../../smallobj-video2blender/src/smallobj/evaluate.py`, `align.py`,
  `visibility.py`, and `configs/thresholds.json` (read-only).
- `../../runs/coffee-vomp-20261028/scripts/simulate.py` and `summarize.py`
  (read-only): drift starts at index 480; pulse displacement uses index 719;
  final-second speed uses the last 240 states; support uses final vertex bounds,
  strictly positive XY overlap and absolute clearance below 2 mm.
- `../../progress-dashboard/assets/coffee-evidence.json`: mass 3.129024183282729 kg,
  mean density 1016.683136543954 kg/m^3, voxel coverage and simulation results.
- `../../idea/chat.md`: user-recorded Astra judgment that the tissue mass was
  implausible. This is qualitative provenance, not an independently audited agent
  transcript or physical ground-truth label.

Physics remains a completed integration/pilot, with future calibration clearly
separate. AHA-auto and AHA-agent-driven are implemented controllers; no completed
matched full-room cost/quality comparison is claimed. Neither prior simulation
nor reconstruction was rerun for this revision. Historical numeric tables remain
unchanged. Scheduler fixture numbers come from `scheduler-evidence.json`.

Primary references verified against Apple/CVPR (CA-1M), NVIDIA's official VoMP
project page/ICLR citation, the AI2-THOR arXiv record, and AHa-3D's repository.
The user's course requirements were supplied in the conversation; fetching the
course URL failed. Writing guidance was read at:
- https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers
- https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1005619
Template retrieval/provenance is documented in `README.md`.

## Research-question and dataset clarification

At the user's direction, title, abstract, introduction, experiment headings, discussion
and conclusion now separate small-object reconstruction, execution efficiency and
cost. Added AI2-THOR/FloorPlan209 and CA-1M dataset descriptions. Running-job status
is user-reported; the parallel AHA-auto/AHA-agent-driven table contains placeholders,
not newly collected results. Both controllers retain parallel-build capability.
Rebuilt and visually checked: eight content pages plus references, no overfull boxes
or unresolved references. Exact metric equations and archived numerical results retained.

## Monitored transport correction — 2026-11-16 UTC

`../recon/ai2thor_floorplan209/aha-parallel-20261116T012253Z/stopped.json`
records an interrupted live pilot: three routine Qwen calls echoed input packets
and hit the 8,000-token output cap under generic JSON-object mode. No accepted
room resulted. The hosted transport was changed to supply the response schema
explicitly, and duplicated camera matrices were removed from builder context.
`../recon/qwen-schema-probe-20261116-01/calls/` retains a successful capped schema
probe (reported API charge $0.0001764). Local output and geometry validation remain
mandatory. These observations establish a concrete failure/fix, not comparative
reconstruction quality. The subsequent run is a new continuation with separate
accounting; all failed-attempt costs must be retained in any aggregate comparison.

The next monitored continuation,
`../recon/ai2thor_floorplan209/aha-parallel-20261116T013143Z`, was also stopped:
three routine build responses began with the correct proposal fields but repeated
import text inside the code string until the 8,000-token cap, leaving invalid JSON.
The small schema probe therefore does not establish construction readiness.
Both controllers inherit the same provider contract; agent-driven explicit packets
now also share the compact inventory/helper instructions. A representative build
validation is still required. No accepted room or end-to-end efficiency gain was
established by these attempts.

## Diagram and visual evidence revision

Replaced the native text-box diagram with a programmatically drawn SVG/HTML/PNG
for Section 3.3. Added original checkpoint/dashboard AI2-THOR source and historical
reconstruction images; CA-1M A2 frame 616 source/whitebox/materials comparison; and
coffee-table replay plus cropped tissue density visualization. The new figure is
schematic, not a trace of a completed job. Other images are archived evidence,
not outputs of running AHA-auto/AHA-agent-driven jobs. The CA-1M appearance pass
preserves geometry; the physics still is a Blender replay of recorded Isaac poses.
No images were generated by an AI image model. Sources and crop coordinates are
recorded in `figures/provenance.json`; unchanged copies have matching hashes.

Removed Agen3D branding from the title and reframed the abstract around agentic
scene reconstruction. Removed repetitive prose to retain eight content pages and
all exact evaluation equations. Four figures and five tables are included.

## Small-object study in the report, November 19, 2026

- The introductory FloorPlan209 example uses the unaccepted original reconstruction. Its distance-and-size counts are in `../../recon/ai2thor_floorplan209/aha3d_ori/eval/objects_sim3_all_objects.csv`. The identity-only change from 1/18 to 4/18 below 0.5 m comes from the per-instance baseline and split rows in `../../diagnose/results/identity-ablation-20261116/identity-ablation.json`. Time to handoff comes from `../../diagnose/results/original-profile-20261116-v2/profile.json`.
- The A2 design motivation uses the pre-freeze three-room development comparison in `../../evan/results/phase2_dev.md`. The workflow variants and run-time gate are documented in `../../evan/configs/prompts/` and `../../evan/src/smallobj/place.py`.
- Both CA-1M result tables use `../../evan/results/test_opus/summary.json`. For the S-bin count table, multiply each archived `recall_D` and `recall_I` by its corresponding `n` under `recall_pooled[arm][alignment]["S"]` and round to the nearest integer. The fitted-scale D counts also match `funnel_D[arm]["S"]["correct"]`. The development protocol, FloorPlan209 identity split and scheduler fixture are separate comparisons.

## Small-object additions, November 20, 2026

No reconstruction, simulation or model call was run for these additions.

- Outcome table, instance counts, accepted-run counts and driver usage: `figures/extract_outcomes.py` reads `../../evan/results/test_opus/summary.json` and `runs.md` and writes `small-object-outcomes.json`. Matching is one-to-one, so the number of matched instances equals the number of matched targets.
- Revised inventory: `../../evan/results/inventory_v2_dev.md` (step-by-step scores on five development rooms) and `inventory_v2_chance.md` (random-shift control). Both are copied from the `scenerig-detection` branch of `smallobj-video2blender` at commit 97d1837; the code (`src/smallobj/tiles.py`, `labels.py`, `hd.py`, `settle.py`, `clean_inventory.py`) is on that branch and not in `evan/`, which mirrors `main`.
- The "18% to 40%" figure leaves out room 47331319 and comes from the per-room rows of `inventory_v2_dev.md`: (4+9+6+0)/104 and (8+12+19+3)/104.
- The random-shift control was run on the inventory before the support and shared-size step.
- Sign-flip bound in the Discussion: three paired rooms give 2^3 sign assignments, so the smallest two-sided p-value is 2/8.
- SceneRig, SAM 3 and MoGe-2 titles and author lists were checked against their arXiv abstract pages on November 20, 2026.
- These edits were test-compiled with tectonic (pdflatex is not installed on Evan's laptop): the main text ends on page 8, with the last line of the Conclusion near the bottom. `main.pdf` and `build/` were left as they were; run `make pdf` to rebuild them and confirm the page count under pdflatex.
- Unmatched reconstructions: Yifan checked all 63 against the video on November 20 (`../../evan/results/unmatched_audit/`: `answers_yifan_20261120.json`, `index.json`, summary in `README.md`). A model's first-pass guess agreed on 55; the human label is used for all. Counts: 22 unannotated, 27 misplaced or mis-sized, 5 duplicates, 9 absent.
- Later on November 20: the per-room bar chart (former Figure 4) was replaced by one sentence giving the same nine counts, the subsection was retitled, and "our method" in its first sentence now names the Inventory variant. `figures/ca1m-placement-by-room.pdf` is no longer included. With tectonic the main text then ends partway down page 8.

## Six rooms and the Checklist variant, November 21, 2026

New reconstruction runs were made for these additions (driver Claude Opus 5.5 at medium effort, reviewer and scoring protocol unchanged, one seed).

- Six-room outcome table, paired-difference table, instance counts, run time and cost: `../../evan/results/test_opus_6rooms/README.md` and `summary.json`, written by `scripts/report_rooms.py` in `smallobj-video2blender` from each run's `score_sim3.json` and `run_log.json`. Rooms 1 to 6 are 42897538, 42898849, 42899617, 42899712, 42899729 and 44358442; the first three are the rooms of the five-variant comparison, and the other three are the next three in the ID-sorted test queue. Run time excludes time spent waiting for a quota window.
- Checklist variant: prompt `configs/prompts/A5.md` and merging thresholds `configs/checklist.json` (IoU 0.4, center within 0.2 of the shorter diagonal), frozen at git tag `a5-frozen` after one trial on development room 47331262 and before any held-out Checklist run or any scoring of the revised inventory on held-out rooms.
- Random-shift control, unmatched instances, the agent's per-entry decisions and held-out inventory scores: `../../evan/results/test_opus_6rooms/checks.md`, written by `scripts/test_checks.py`. The control moves every reconstructed instance 0.5 to 1.5 m horizontally, 20 draws; Checklist keeps 1.2 + 2.5 correct placements under 50 cm on average.
- "286 against 182": matched targets under 50 cm are correct plus misplaced in the two smallest size groups (Checklist 50+65+92+79, Inventory 36+22+65+59).
- Postcards and tree ornaments: counted from instance names among Checklist's unmatched instances (168 `postcard_*` in room 6, 108 `ornament-tree-*` in room 2). They were not checked one by one against the video.
- Excluded run: the first Checklist run in room 2 (November 21, 09:47) finished without a single external image review because both reviewer accounts had hit their usage limits. Rule: a run whose review never ran for quota is excluded and repeated; all other six-room runs were scanned and none met it. Its scores (6/116, 30/142 under the two smallest groups) are kept beside the repeat (7 + 26 = 33).
- The three-room recall chart (`figures/ca1m-recall.pdf`, former Figure 3) was removed from the text to stay within eight pages; the six-room outcome table reports the same size groups. The file and `figures/plot_ca1m.py` are kept.
- The inventory table lost its "+ zoomed windows" row (760 entries, 28% / 13% and 70% / 40%); the next row now adds windows and room-specific categories together. The full table is in `../../evan/results/inventory_v2_dev.md`.
- Test-compiled with tectonic: the main text ends on page 8 with about a sixth of the page free. `main.pdf` and `build/` were not rebuilt.
- Second Checklist run (added November 22): seed 1 of the same six rooms, same prompt, checklist and settings, run November 21 15:55 to November 22 00:13. Counts are in the section on the two runs in `../../evan/results/test_opus_6rooms/README.md`: 155 of 543 under 50 cm (per room 15, 49, 7, 21, 13, 50) against 142 for seed 0 (18, 33, 5, 14, 11, 61), so the per-room change is -3, +16, +2, +7, +2, -11. Against Inventory (seed 0) seed 1 differs by +7, +27, -2, +5, +1, +16, total +54, sign-flip p = 0.094. Seed 1 averaged 113 minutes and $20.1 per room against 79 minutes and $13.3 for seed 0. The outcome and paired tables in the text use seed 0 only. All six seed-1 runs received external image reviews; in room 6 the full review packet (1,214 images) hit the reviewer's 600-second limit and the agent used reduced packets instead.

## System figure, results figure and same-view comparison, November 22, 2026

No new reconstruction runs were scored for these changes. The figures are redrawn from the saved runs of the six-room study; the only new agent runs are appearance passes (see below).

- Figure 1 (`figures/system-pipeline.pdf`): source `paper/smallobj/pipeline/system.tex` in `smallobj-video2blender`, compiled on its own; thumbnails from `scripts/paper/pipeline_assets.py` (held-out room 42898849: three video frames; the Pi3X reference points cut at 1.75 m with the 32 camera frusta, in the same oblique view as the scene renders; the first-run Checklist scene with instances under 50 cm in blue; the same scene after the appearance pass; the frame with the most checklist entries; a top view of the 809 checklist boxes with the 340 the agent built in blue; and four real checklist crops with the agent's recorded decisions: `c225` built as `fruit-bowl`, `c502` duplicate of `fruit-bowl`, `c018` part of `floor-lamp`, `c075` skipped, an outdoor item seen through the window). The layout follows a redesign mockup produced with an image-generation model from our own earlier draft; the mockup was used as a design reference only, and no generated image appears in the figure. The physics thumbnail is `figures/coffee-rest.png`. It replaces the former Figure 1 (`figures/ca1m-scope.pdf`, development rooms), which is no longer referenced; the file is kept.
- Results figure (`figures/small-object-results.pdf`): `scripts/paper/make_charts.py` from `paper/smallobj/figures/data.json`, written by `scripts/paper/figure_data.py`. That script re-runs the matching with the frozen thresholds and asserts, per room, variant and size group, that its correct counts equal the saved `score_sim3.json`. Style follows github.com/ChenLiu-1996/figures4papers.
- "194 of 543" and "84 for Boxer's": checklist (`inventory_v2_list.json`) and Boxer (`inventory.json`) boxes aligned with the same camera transform and scored as if each box were a reconstructed instance, six held-out rooms pooled (checklist under 20 cm 84, 20 to under 50 cm 110; Boxer 15 and 69). "23%": 532 of 2,287 checklist entries match a target. "51%": 471 of 922 Checklist instances.
- "104 on center distance alone, 17 on size alone and 23 on both": the 144 matched-but-misplaced targets under 50 cm of the first Checklist run, tested separately against the two halves of the center-and-size criterion. Median center distance of matched targets under 50 cm: Checklist 9.9 cm, All objects 10.0 cm, Inventory 8.9 cm.
- Same-view comparison (`figures/panels/`): `scripts/paper/qualitative.py` renders every saved scene in Blender Cycles from one video camera with one light and material setup; instances are colored with the same matching code as the tables. Rooms 1, 2, 3 and 6 use the frame that sees the most annotated targets under 50 cm (target centers projected into each of 32 frames and checked against that frame's depth). In rooms 4 and 5 that frame faces a bare wall, and a hand-picked frame is shown instead at the first author's request: the second candidate (frame 277) in room 4 and frame 476 in room 5 (`VIEW` in `scripts/paper/assemble_panels.py`, `--extra 42899729:476` in `qualitative.py`). The video of room 2 is portrait; its panels are a 4:3 crop of the frame and of every render at the same position.
- "Checklist + materials" column: AHa-3D's appearance pass (`scripts/showcase_materials.sh`, request `appearance: materials`) run on the saved first-run Checklist scene of each room. The prompt forbids moving, adding, deleting or reshaping objects. These scenes are rendered from the same camera by `scripts/paper/materials_views.py` with the materials and lights the agent set. They are not scored.
- Tables that left the main text for the appendix: the three-room table with box overlap and fixed scale, the paired-difference table, and the development-room inventory table. The six-room outcome table is replaced by the results figure; the appendix table of targets under 50 cm adds instance counts, cost and the two no-agent rows. The box-overlap criterion moved to the appendix with the table that uses it.
- "One of the 24 all-object scenes" passed AHa-3D's own acceptance check: `aha_accepted` in each `run_log.json` (0 of 18 first runs of All objects, Inventory and Checklist; 1 of 6 second Checklist runs; baseline 5 of 6).
- Test-compiled with tectonic: the main text ends on page 8. `main.pdf` and `build/` were not rebuilt.
- Later the same day, Figure 1: the three additions are drawn as cards in the style of the top row. The inset beside the whitebox is the saved baseline scene of the same room (37 instances, against 342 for the first Checklist run; `instances` in `figures/qual/42898849/meta.json`). The bar under the four entries is the agent's decisions over the six held-out rooms, first run: 851 built, 647 duplicate, 727 part, 62 skipped (2,287 entries).
- Section 4.4 now reports the six-room time and cost (means of `wall_s` and `cost_usd_equiv` in each `run_log.json`: baseline 61.7 min and $14.13, All objects 59.3 and $12.36, Inventory 104.1 and $19.95, Checklist 78.5 and $13.28, second Checklist run 112.6 and $20.15). The former Table 1 (first three rooms, with the two generation variants) moved to the appendix unchanged. "Five of the six baseline scenes and one of the 24 all-object scenes" accepted: `aha_accepted`; the baseline scene of room 3 was not accepted, and the other five rooms hold 527 targets under 50 cm, of which their baseline scenes correctly placed 5 (1, 0, 2, 2, 0). "196 agent turns", "39.1 million input tokens, 99% read from cache", "0.16 million output tokens": means over the 30 six-room runs (5,872 turns; 1,172.7 M input tokens, 1,160.8 M cached; 4.74 M output). The introduction's baseline time and cost now use the same six rooms.
- Results figure: panel c labels respaced and the figure made 0.25 in shorter; no data changed.

## Review fixes to the small-object part, November 24, 2026

Made on top of the merge with the controller sections (`df04b9a`). No run was added and no score changed.

- Figure 1: the inset is labelled "baseline: 37" because it is the saved AHa-3D baseline scene, not a run of another variant without the checklist; 37 and 342 are instances of any size and are no longer printed in the blue that marks objects under 50 cm. "6 rooms: 3,210 → 2,287" are the revised-inventory entries of the six held-out rooms before and after the Checklist's duplicate removal (`results/test_opus_6rooms/checks.md` in the companion project). "32 cameras" was removed. The connectors between the three rows now end on the axes of the three large images; nothing they connect changed.
- Figure 4: in panel a the count of correctly placed targets moved from above each bar to below it, and the largest count of each size bin is bold (it was always Checklist's). In panel c the boxes scored without an agent are squares, the second Checklist run is a diamond as in panel b, and the labels no longer overlap. Same data (`figures/data.json` in the companion project).
- Figure 5, room 6: shown from video frame 453, picked by the first author from four candidate frames (`ALT` in `scripts/paper/assemble_panels.py`; panels `44358442d_*`). The appendix figure keeps frame 437, the frame that sees the most small targets. The caption now says that rooms 1, 2 and 6 are the three in which Checklist placed more than Inventory.
- "Claude Opus 5.5 at medium reasoning effort": `CLAUDE_MODEL` and `CLAUDE_EFFORT` in the companion project's `scripts/env.sh`, used by every three-room and six-room run.
- "364 for Boxer", "204 small targets unmatched": the two no-agent rows of the six-room table. "32% and 39% after the Checklist's duplicate removal": the same `checks.md` (2,287 entries); the earlier 32% and 41% are the 3,210 entries before removal, which is why they implied more than 194.
- What Checklist adds to Inventory's instruction: both prompts ask for a decision on every item (`configs/prompts/A2.md`, `A5.md`); A5 adds the duplicate and part choices, says the list is noisy on purpose and asks for one instance per item in piles and rows.
- Wording: "placement now limits the result more than detection" was replaced, in the results and the discussion, by placement costing about as much as detection (204 unmatched by the checklist's boxes, 144 of 286 matched targets misplaced). The limitations now say that Checklist changes the inventory and the decision rule together.
- Later the same day, refinement of the small-object text (abstract, introduction, related work, Sections 3.1, 4.1, 4.2, discussion, conclusion, Appendix A). Teammates' sentences were left as they were.
  - Box overlap on six rooms, targets under 50 cm: baseline 6, All objects 40, Inventory 47, Checklist 53, second Checklist run 57; Boxer's boxes 61 and the checklist's boxes 72 with no agent. Counted from the `I` outcome in each `runs/<variant>/<room>/<seed>/score_sim3.json` of the companion project, and for the inventories from `evaluate.outcomes` on `inventory.json` and `inventory_v2_list.json` (IoU at least 0.25, `iou_strict` in `configs/thresholds.json`).
  - "3%, 23%, 29% and 32%" averaged over rooms: means of the per-room shares of small targets correctly placed (per-room counts in the six-room figure of the appendix).
  - "531 of the 543 without any reconstruction": the baseline row of the six-room table. "About half of that gain": 65 of 136.
  - Generation in the first three rooms, targets under 50 cm (312): Inventory 39, Required generation 28, Selective generation 32, from the same `score_sim3.json` files; the appendix table keeps the 20 to 50 cm bin.
  - "843 of them from entries it marked as built": `inventory_decisions.json` of the six first-run Checklist scenes lists 851 built entries pointing to 851 distinct instances, 843 of which are among the 922 scored (non-structure) instances.
  - Rooms: `configs/splits.json` (seed 20261020; 5 development, 15 test, 2 spare). The run order was the first ten test rooms of that split sorted by scene identifier, set on October 27 before the first run; the six rooms are its first six, and rooms 1 to 3 keep their October runs for the baseline, All objects and Inventory.
  - New reference: SAHI (Akyon, Altinuc and Temizel, ICIP 2022) for detection in sliced windows.
  - Presentation pass (same day, at the first author's request): the abstract, results, discussion and conclusion lead with the gains; the significance tests stay in Section 4.2 and the limitations, and the box-overlap counts stay in the six-room table of the appendix. No number was changed. New statements and their sources, all from `results/test_opus_6rooms/summary.json` of the companion project: correct placements of all sizes 83, 198, 237 and 284 of 857 (288 in the second Checklist run); small targets with a matched reconstruction 12, 152, 182 and 286 of 543 (2%, 28%, 34%, 53%); All objects, Inventory and both Checklist runs above the baseline in each of the six rooms (per-room counts under 50 cm: baseline 1, 0, 1, 2, 2, 0; second Checklist run 15, 49, 7, 21, 13, 50), hence p = 0.031 for each; "up to 52 placements" is 194 minus 142.
  - References of the small-object part were checked on November 24 by downloading each paper from arXiv and comparing title and authors with the entry (record and PDFs in `docs/references/` of the companion project): `ca1m`, `boxer`, `scenerig`, `sam3`, `moge2`, `sahi`, and the two new entries `pi3` (the paper behind Pi3X, which has no paper of its own) and `hunyuan3d2`. Venue and pages of `sahi` (ICIP 2022, 966-970) and `ca1m` (CVPR 2025, 22225-22233) are from Crossref.
  - Results figure, later the same day: height reduced from 3.3 to 2.9 in and the markers of panel c made smaller, so the two Checklist runs can be told apart; no data changed.
  - Appendix figure of whole rooms (added the same day): each panel is the first-run Checklist scene after the appearance pass (`evan/runs/showcase/<room>_A5_materials/scene.blend`), rendered from above by `scripts/paper/materials_views.py` with the ceiling and the walls nearest the camera hidden. Room 3 uses another side and a farther camera than the other five (`OVERVIEW` in that script), because the default view faced a corridor wall.

## Final revision after the draft review, November 29, 2026

Branch `evan/final-revision`, on top of `main` at `643c4f0`. The review is the instructor-side review of the November 24 draft; the TA and instructor asked first for an explanation of why the agent loses objects that the inventory had located. No agent run was added. Every new number below comes from saved scenes, inventories and decisions.

- Fate of the located targets (Table 2 of the main text, appendix paragraph "Tracing located targets"): `evan/scripts/paper/loss_analysis.py` writes `evan/results/test_opus_6rooms/loss_analysis.json`. For each target under 50 cm that the checklist's boxes pass by center and size (194), it looks up the entry that matched it, the agent's recorded decision for that entry (`inventory_decisions.json`), and the target's outcome in the agent's scene. First run: 102 kept; 57 with a built entry whose instance is not correctly placed at the target (26 matched by that instance but out of tolerance, 14 matched out of tolerance by another instance, 17 unmatched); 35 merged (27 duplicate, 8 part); 0 skipped; 40 correct placements that the boxes had not passed. Second run: 109; 53 (24, 14, 15); 32 (21, 11); 0; 46.
- "676 built entries under 50 cm, median shift 5.9 cm, 35% more than 10 cm": distance between the center of each built entry and the center of the instance its decision names, first run (second run: 665 entries, 5.3 cm, 31%).
- Rescoring (appendix table): the saved scene scored again after moving each built instance to its entry, center only or the whole box. It is not an agent run. First run 142 to 165 (center) and 161 (box) by center and size, 53 to 70 and 56 by box overlap; second run 155 to 178 and 173, 57 to 72 and 67.
- Tolerance figure: the same scenes scored with the floor of the center tolerance (`strict_floor_m`) at 5, 7.5, 10, 15, 20 and 30 cm.
- Unmatched Checklist instances (appendix table): the 451 first-run instances that match no target, grouped by the category name the agent wrote; 420 come from entries labelled built. "73% of instances match a target excluding postcards and ornaments": 471 of 646.
- "62 of 413 for Inventory": instances minus matched instances in the six-room summary. "38 of the 41 extra placements" in rooms 2 and 6: per-room differences +11 and +27.
- "Median residual of the camera fit 2 to 10 cm per room": `alignment.residual_median_m` in the six first-run `score_sim3.json` files (9.9, 4.9, 2.2, 5.5, 5.9, 2.0 cm).
- Cost per target placed on FloorPlan209 (new row of the controller table): the estimated cost divided by the fitted-scale overlap count of the same table; the four values were already in the text.
- References: Scan2CAD pages corrected to 2609-2618 and a DOI link added (Crossref).
- Text-only changes that touch the controller sections are listed in `evan/HANDOFF.md`.
- "Recovers 54 placements and gives up 31, a net of 23" (first run; 45 and 22 in the second): targets under 50 cm whose outcome changes between the saved scene and the center-anchored rescoring. Of the 54, 45 are targets the boxes had located and 9 are not; of the 31, 8 are located targets the agent had kept and 23 are targets only the agent had placed.
- Wording fixes after an independent check of the revision: "no variant improves fidelity and speed together" was wrong for All objects and now reads that the gains beyond All objects were not free; the abstract leads with the three findings and carries half as many numbers; the 194 boxes are called "the checklist's boxes" throughout.
- In the controller sections: "55% below the original, $1.12 per target" is the text's own $12.3 estimate divided by $27.27 and by 11 targets; the token-accounting appendix now says 93.4% (26.0M of 27.9M input tokens), from 26.04M over the 27,884,525 cached plus uncached input tokens of the controller table.
