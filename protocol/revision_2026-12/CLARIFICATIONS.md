# Pre-execution clarifications for protocol `radaccord-revision-2026-12`

This file records, for each experiment and before its first worker starts:
- how the implementation reads protocol text that admits more than one reading (where the text was open, the stricter reading was taken);
- predictions about consequences of the implementation that became visible while it was tested on synthetic data.

A clarification is not a departure from `REVISION_PROTOCOL.md`; departures are recorded in `DEVIATIONS.md`. Each section is committed and pushed to the public repository before the experiment it concerns starts, and that experiment's run record lists the commit. Sections are appended and never edited; a correction is a new section.

The implementation itself is hash-bound in each run record, and the experiment's plan file repeats the settings below in machine-readable form.

---

## E6b — Feature impact in the realistic case (Section 11.2)

Recorded 2026-12-03, before any E6b worker. Code: `scripts/revision_2026_12/run_e6b.py`, `e6b_common.py`, `e6b_mirp_worker.py`, `e6b_pyradiomics_worker.py`, `analysis/e6b_analysis.py`.

**Readings**
1. **Units.** The 12 frozen Heart crops (coverage plan, selection ranks 1–12), hash-checked against Appendix C.2 and the frozen private manifest before the first worker and again by each worker. 156 units: 144 exports (12 × 6 obliquities × 2 MIRP versions) and 12 extractions of the unmodified source pair.
2. **Construction.** Done inside each export's MIRP stage: A_θ[:3,:3] = R·A[:3,:3] with R from the frozen `_rotation` (Rz·Ry·Rx), translation and decoded arrays unchanged, written with the frozen `_write_input`. The independent mask is the source mask written with A_θ. A 2.4.1 unit is analysed only if both versions built identical arrays, affines and mask.
3. **Verdict.** Computed in the MIRP environment, as the frozen script and E6a do, with `verify_operation` imported from this repository (operators.py `fe2ee695…`) and the identity declaration read from the frozen script. An exception inside the check is recorded as `raised`, counted separately and never as S, V, I or U.
4. **Mask mapping.** In ENV_PYR, in the same process as the extraction (SimpleITK resampling, identity transform, nearest neighbour, default 0), so the mapped mask is exactly what PyRadiomics receives.
5. **Exact equality** is bitwise (Section 12): float64 bit patterns with identical NaN positions, so −0.0 differs from 0.0; feature names must match.
6. **Gates.** A failed 2.4.2 control excludes both versions at that source and obliquity. A failed 0° control excludes every 2.4.1 unit of that source. A missing private record is counted as unavailable, never as a difference.
7. **Ratios.** IQR over the 2.4.2 0° units that pass their control (`numpy.percentile`, linear). A zero IQR with a non-zero difference counts as reaching 0.10 IQR; a ratio that cannot be computed (NaN) is counted and excluded from the fraction's denominator. The comparison is inclusive (≥ 0.10 IQR), as the protocol's wording "fraction of features ≥ 0.10 IQR" states.
8. **Negative-result wording** ("the displaced affine did not propagate to features in this construction") is used only if no feature reaches 0.10 IQR in any analysed pair, at least one analysed 2.4.1 export is displaced (corner error against A_θ above 1e-4 mm), every pair not excluded by a gate has features in both versions, and no ratio is incomputable. Otherwise the result is reported as not evaluable, with reasons and counts.
9. **Dice and centroid shift** are computed on the common index grid (the exported array equals the source array) and converted to millimetres through the source grid.
10. **Execution.** Serial (E6 is not among the experiments allowed six workers), one fresh subprocess per stage with a 300 s timeout, no retry. A failed identity check stops the run; units not run stay unstarted.

**Prediction stated in advance.** MIRP 2.4.1's defect acts as a transposition of the direction matrix. For a rotation about world z, that matrix is symmetric, so the transposition moves nothing, exactly when the crop affine's x and y diagonal signs are opposite. The crops' orientation was not inspected before execution. If the signs are opposite, every angle about z will show 2.4.1 bitwise equal to 2.4.2, and only the three-axis case will show the defect. If they are equal, the predicted corner shifts on a Heart-sized grid are about 8.7, 21.7, 43.3 and 85.3 mm at 2°, 5°, 10° and 20°. Either outcome is reported from the data; the construction is not changed.

---

## E3 — Third-party producers (Section 8)

Recorded 2026-12-03, before any E3 worker. Code: `scripts/revision_2026_12/run_e3.py`, `e3_worker.py`, `e3_design.py`, `e3_checks.py`, `producers/`, `analysis/e3_analysis.py`.

**Readings**
1. **Units.** 600 planned (F1 240, F2 144, F3 48, F4 48, F5 96, F6 24). An F6 unit is one source with both arms; 11 are constructible from the Appendix B.5 partners and 13 are not (la_029 and the 12 Lung sources). Calibration: 13 producer × operation pairs × 5 phantoms (seeds 33000–33004) = 65 units.
2. **Time budget.** One 300 s budget per unit, shared by fresh processes for the producer, the check and, for clinical units, one C4 process per arm. The unit's state comes from the producer and check stages; C4 has its own state and is never counted as a miss.
3. **Decoders for C1 and C2.** SimpleITK is primary, as in the frozen comparators; nibabel results are kept in separate rows. For F4, SimpleITK 2.5.3 decodes the qform and nibabel the sform.
4. **F4 changes the image only** (sform +5 mm in x, code 2; qform code 1 unchanged); the mask is written as in the control. This is the only reading under which the advance pattern "F4: C1 and C2 depend on the decoder" is possible. **F5** writes the origin of index lo − 1 on all three axes.
5. **Declared output type.** Float64 for every producer except MONAI F1, which is declared float32, the output type MONAI documents for its resampling ("the output data type is always float32").
6. **Library settings that differ from defaults** are disclosed with their documented justification in the plan and in T-E3.1: `mode="nearest"` for scipy.ndimage and nibabel.processing (their default `"constant"` returns 0 for points a rounding error past the edge); float64 computation for nibabel.processing, scipy and TorchIO; `LoadImage(dtype=float64)` for MONAI; a millimetre-unit header for MONAI's writer, with the default-writer file also written and the readers' verdict on it recorded. The TorchIO F1 fault resamples the label as a float64 image and thresholds it at 0.5.
7. **No correction after calibration.** The correction of a misdeclared convention that Section 8.4 permits is waived: no declaration is changed once calibration has run. A calibration unit that did not complete is recorded as calibration incomplete, not as "not declarable".

**Predictions stated in advance**
- **MONAI F1 will be not declarable.** With its documented float32 output declared, RadAccord's standalone check is violated on every phantom: RadAccord's file readers always decode to float64, and the check requires the decoded storage type to equal the declared one. MONAI F1 therefore contributes no detection data and is reported as a negative result. Its default writer also writes unknown spatial units, which the readers refuse.
- **nibabel F2 will be an abstention, not a detection.** `Nifti1Image(array, eye(4))` writes no millimetre units, so the readers refuse the file. SimpleITK F2 and TorchIO F2 keep millimetre units and are expected to be detected.
- **Two Lung F1 controls will abstain.** lung_074 and lung_020 have 1.0 mm slices, so the 1.5 mm grid places target planes exactly halfway between source slices; nearest-neighbour controls there are expected to be indeterminate with no violating voxel.
- **TorchIO** is installed as Section 8.1 specifies, in a new environment. A smoke test must pass before any E3 record is written; if installation or import fails, the TorchIO arm is reported as "not executed (installation)".

---

## E1 — Feature instability under unresolved states (Section 6)

Recorded 2026-12-03, before any E1 worker. Code: `scripts/revision_2026_12/run_e1.py`, `e1_worker.py`, `bounds.py`, `challenge_bounds.py`, `analysis/e1_analysis.py`; the workers also import `revision_harness.py`. Because some of these readings add rules to the frozen text, they are also recorded as the pre-execution amendment D3 in `DEVIATIONS.md` (outcome seen: no), whose 13 entries E1-I01 to E1-I13 give the exact wording. Every E1 plan binds them with SHA-256 `2720c4c677e1afd2f91beabfa9859e618bc22368be12a6f0eaa5e33140df8550`, and the launcher refuses to start unless `DEVIATIONS.md` records that value.

**Readings (summary; D3 has the exact text)**
1. **Units.** 219 units and 2,647 planned items, of which 2,406 are extractions: the 56 unresolved slots (PyRadiomics 33, MIRP 23), the 40 satisfied resampled slots as negative controls (PyRadiomics Lung 15, MIRP 25), the 11 anatomical controls and the other 112 Spleen candidates (41 volumes × 3 grids, all regenerated). The plan is built from hash-verified frozen records only and hashed before the first worker. The native arm runs first.
2. **Alternatives change only the ambiguous voxels.** MIRP I_nom sets only the ambiguous-intensity voxels to their nominal stored value; I_lo, I_hi and the random images likewise change only those voxels (Section 6.3: "set the ambiguous voxels to the alternative values").
3. **PyRadiomics fallback route** only after an evaluated gate failure; never after a timeout, crash or missing record.
4. **Anatomical gates** are stricter than the literal text, and the spread gate (at least 30 of 41) is applied per engine and grid.
5. **Special cases** are decided per (feature, unit) pair: a nonfinite value under any admissible alternative fails the pair; a nonfinite realised value or spread, or a zero IQR, excludes the pair and is listed. Units that could not be evaluated stay in every denominator.
6. **ICC(2,1)** only for the four groups with at least 10 unresolved sources, and only when at least 10 are evaluated with finite values.
7. **Decision sentence (6.6).** k counts features that are reuse-safe by the primary pair in every evaluated unit and whose full-set range is below 0.10 × IQR in every fully evaluated unit; "empirically inconsequential" is used only for a complete row in which both hold for every feature.
8. **Hypotheses.** H1 is "confirmed" only if all three of its parts hold. H2 is tested without VoxelVolume, against a list of 22 size-dependent PyRadiomics features fixed in advance.
9. **Execution.** One fresh process per item, one native thread, 300 s timeout, at most six workers, no retry. The launcher stops starting workers if any file the workers import changes during the run.

**Predictions stated in advance**
- MIRP 2.5.0 estimates `morph_moran_i` and `morph_geary_c` by Monte Carlo for every Heart ROI (1000 voxels or more), seeded with a hash of the dispatched image, its export attributes and the mask, so every admissible alternative re-seeds the estimator. These two features may fail the reuse-safe criterion on estimator noise alone. They are flagged descriptively and computed exactly like every other feature; if they are the only failures, H1 fails and is reported with this explanation.
- PyRadiomics I_lo/I_hi will not be attempted in at least 14 units whose records hold no ambiguous-intensity voxel (8 Heart linear, 4 Lung linear, and lung_038 and lung_073 cubic).
- The 48 fallback items will not be attempted if every primary-route gate passes.
- The VoxelVolume result is known in advance (Section 3, item 5) and is reported as known, not as a test.

---

## Revision harness options (Section 1.4 items 3 to 6; used by E2, E4 and E5)

Recorded 2026-12-05, before any experiment that uses them. Code: `scripts/revision_2026_12/revision_harness.py`; `revision_harness.diff` is the complete diff against the frozen harness. Each option is inactive unless given; without options the records equal those of the frozen harness (tested against the frozen harness on synthetic inputs, both engines).

1. **Label** (`--label N`, E2e). PyRadiomics receives label N natively in both arms. For MIRP the harness builds the binary mask from mask == N, as it does for label 1, so MIRP's own label handling is not exercised (Section 7.6). Constructed tasks use the same label, and records carry the label.
2. **Memory watchdog** (`--memory-cap-mib 12288`, E2 full-volume slots, coverage mode only). The worker's process tree is sampled every 0.1 s and tree membership is verified process by process. An excess found after the worker has exited is still recorded as `memory_cap` (the stricter reading); an incomplete measurement is flagged, not terminated. The per-worker timeout keeps the meaning of the frozen controller: no wait extends past the deadline, so a worker still running at the timeout is recorded as `worker_timeout`.
3. **E4 session rules** (`--e4-session`, timing mode only), as Section 9.1, with the reading for E4c recorded in D5.
4. **Perturbations** (`--perturbation`, `--partner-map`; E5), injected as Section 10.2 states. For PyRadiomics the feature-input crop is the ROI bounding box without padding, so P1b (translation), P4 (dilation) and P5 (mask swap) act on that grid and are engine-specific perturbations: ROI voxels moved or dilated beyond the grid are dropped and counted. P5 places the partner's mask, on its own source grid, by index with the bounding-box centres aligned, without resampling; the physical-extent scale between the two grids is recorded. A P2 offset that cannot be represented in the stored type makes the slot not constructible, and a hook failure is recorded as `perturbation_hook_failed`.
5. **Interpreter gate.** The harness and its workers run only under `-I -B -X utf8` (Section 1.2); otherwise they stop before importing or writing anything.

---

## E5 — Standalone validation versus runtime interception (Section 10)

Recorded 2026-12-05, before any E5 worker. Code: `scripts/revision_2026_12/run_e5.py`, `e5_common.py`, `e5_spv.py`, `analysis/e5_analysis.py`, and the harness options above. The exact readings are the ten entries E5-I01 to E5-I10 of the pre-execution amendment D4 in `DEVIATIONS.md`; every E5 plan binds them with SHA-256 `e4afe7edde4dfbe07d819559350fcfcd1cda68b9defd9d7d612dc36b7f95fc89`, and the launcher refuses to start unless `DEVIATIONS.md` records that value.

**Readings (summary; D4 has the exact text)**
1. **Denominators.** A perturbed pair that failed before its activity could be observed stays in the denominator as INT = F; observed-inactive and not-constructible pairs are outside it, and the figures over recorded-active pairs only are shown alongside.
2. **P0 gate, stricter than the literal text.** Every P0 slot must reproduce the frozen ledger record and the E0b vectors in both arms, with the hooks inactive at every call. The perturbation pairs of a slot whose P0 does not reproduce are excluded from the primary analysis and shown in a sensitivity table.
3. **SPV** is computed once per slot and workflow and used for every perturbation, because the perturbations act inside the extractor after the inputs SPV checks. For MIRP, SPV is the standalone check of the native export after extraction in the same pair.
4. **Feature impact** uses the audited-arm values of the same slot and the IQR of the E0b spread units of the group.
5. **Host.** E5 starts only when no other revision process runs on the host (the six-worker limit is read as host-wide).

**Prediction stated in advance.** In the 33 PyRadiomics resampled tie slots, interception abstains (U) for every perturbation, by the frozen tie mechanism; P1a changes no PyRadiomics feature but is a physical discrepancy that interception reports.

---

## E4 — Timing at scale (Section 9)

Recorded 2026-12-05, before any E4 worker. Code: `scripts/revision_2026_12/run_e4.py`, `e4_throughput.py`, `e4_throughput_worker.py`, `timing_model.py`, `analysis/e4_analysis.py`, `analysis/e4_complexity.json` and `.md`, and the harness option `--e4-session`.

**Readings**
1. **Exclusive host.** The launcher refuses to start while any Python process outside the launcher, its descendants and its virtual-environment redirector runs; a monitor writes the host's processes every 15 s; children run in a kill-on-close job object.
2. **E4c quiet rule** applied once per batch, as recorded in D5.
3. **Throughput.** T(W) is the batch makespan, taken as the median of the valid passes; S(W) = T(1)/T(W).
4. **Memory-feasible W.** W_mem uses every observed peak (completed and failed jobs as each job reports it; timeouts as the controller reads the process tree), and the projection uses the largest measured W not above W_mem.
5. **Linear cost.** A slope is "consistent with linear cost" only if both the source-bootstrap CI and the t-based CI include 1; the within-collection CI is secondary.
6. **Full-volume durations.** The E2 series uses the first-attempt E2a, E2b and E2c full-volume records measured on AC power, with `report.elapsed_seconds` as an upper bound; this step runs after E2 (D6).
7. **Sensitivity analyses** exclude pairs and batches flagged `power_compromised`.
8. **Technical retry** only after an infrastructure failure, with identical plan, code and configuration, in labelled folders; the cut-off is also checked for a technical retry.
9. **Labels.** The frozen-format timing ledgers and freeze carry no label field; every other E4 output carries the Section 0.2 label.

**Prediction stated in advance.** At W = 8 and W = 12 the per-job idle fraction will be below 80 % because of the batch's own jobs; this is recorded, not flagged (D5).

---

## E2 — Coverage extension (Section 7)

Recorded 2026-12-06, before any E2 preparation, E2-P worker or E2 worker. Code: `scripts/revision_2026_12/e2_prepare_crops.py`, `e2e_prepare.py`, `e2_plans.py`, `predict_states.py`, `run_e2.py` and `analysis/e2_analysis.py`, with their self-tests `selftest_e2_prepare_crops.py`, `selftest_e2e_prepare.py`, `selftest_e2_plans.py`, `selftest_e2p.py`, `selftest_e2_launcher.py` and `selftest_e2_analysis.py`. The E2-P workers also import `bounds.py` and `revision_harness.py`, and the arms use the revision harness options recorded above. Some of these readings add rules to the frozen text, so they are also recorded as four pre-execution amendments in `DEVIATIONS.md` (outcome seen: partly, Section 3 items 1, 2 and 4). Those entries give the exact wording:
- D10: preparation and plans, E2-PR01 to E2-PR07;
- D11: E2-P, E2P-R01 to E2P-R10;
- D12: launcher, E2-L01 to E2-L12;
- D13: analysis, E2-AN01 to E2-AN08.
The four lists are bound with SHA-256 `1fe7bf02a42ed9477447cb507af86403bed3aaa079e6bc169f1e199fd0e6bae6`, `10a19f64e5406e3b10b13446a8cf2a1fee6d0afdebb0ba1f933978411d8eebad`, `cde89a0cf3fc40418acdc29195ec56df45c6f2acd665e32295518e4a3e3204ba` and `517ac26797c2a04ec3b12140f63d0927b902d0766c9ad18b38aab73dae439e56` (canonical JSON of `e2_plans.E2_PREPARATION_READINGS`, `predict_states.E2P_READINGS`, `run_e2.LAUNCH_READINGS` and `e2_analysis.ANALYSIS_READINGS`). Each script refuses to start in study mode unless `DEVIATIONS.md` records its value; E2-P, the launcher and the analysis also require this section to record it. D14 corrects the wording of D6 on the E2 exposures from before this protocol (Section 3 items 1, 2 and 4); it changes no procedure.

**Preparation and plans (scripts/revision_2026_12/e2_prepare_crops.py, e2e_prepare.py, e2_plans.py).** The readings are bound with SHA-256 `1fe7bf02a42ed9477447cb507af86403bed3aaa079e6bc169f1e199fd0e6bae6` in D10 (outcome seen: partly, Section 3 items 1, 2 and 4); the three scripts refuse to start in study mode unless DEVIATIONS.md records it.
1. **Order and committed code.** Preparation is the first step of E2 and runs before E2-P, so that E2-P covers every planned slot (Section 7.1). It covers the 30- and 60-mm Lung crops, the 10-mm E2d crops, the Hippocampus label eligibility, and the Prostate download, T2 extraction and eligibility. E2-P is still committed before any E2 extraction (Section 4, step 4). Preparation starts only after E5, E6b, E3 and E4 have their run records (D6, D7) and after all E2 code has passed its self-tests. All E2 code is committed before the first preparation and is frozen from then on. A later change to any E2 file is a deviation, recorded before the changed code runs. Every later step (plans, E2-P, each arm) compares the E2 code with every earlier E2 record and refuses on a difference that no such entry covers.
2. **Final states.** source_excluded gives not_attempted (E2d and Task05_Prostate only). A preparation failure gives not_constructible. An ineligible label gives not_attempted. Each not-planned record cites only the rules of its own plan set.
3. **E2c.** The frozen crop procedure with only context_mm changed, after a replication of the frozen 10-mm crops (an addition to Section 7.4); a difference stops the arm.
4. **E2d.** The frozen selector and crop procedure on the 59 never-used pairs, in Appendix B.2 order. In E2c and E2d, an exception while one source is prepared makes that source not constructible and does not stop the arm.
5. **Hippocampus.** Eligibility is per label only. The frozen source-domain codes are recorded and exclude nothing; a Hippocampus source-level exclusion is refused.
6. **Task05_Prostate.** T2 extraction comes first. Without a verified T2 image (a missing image file included), a pair is not constructible and its eligibility is not assessed. With one, the frozen eligibility is applied to the T2 image and the released label file.
7. **Runs.**
   - No automatic retry. Technical retries only after infrastructure failures, a transient file lock included.
   - A stop that admits no technical retry (for example a failed replication or a Prostate checksum mismatch) interrupts the arm: its slots are not constructible with the stop code, and any rerun is a deviation.
   - A run refused by its preflight uses up no deviation entry.
   - The outputs of a run that did not complete are kept under attempt-labelled names, so every new run writes fresh canonical names; a step whose last output exists is not run again.
   - No preparation or plan generation starts while another revision process runs on the host.
   - UTC times and power state are recorded at start and end.

**E2-P (scripts/revision_2026_12/predict_states.py).** The readings are bound with SHA-256 `10a19f64e5406e3b10b13446a8cf2a1fee6d0afdebb0ba1f933978411d8eebad` in D11 (outcome seen: partly, Section 3 items 1, 2 and 4); the launcher refuses to start unless DEVIATIONS.md and this section record it.
1. **Slots.** Every slot the revision harness enumerates from the created plans of the seven E2 plan sets, after `e2_plans.verify_plan_set` and with the plan files committed. Slots of `<set>_not_planned.json` are carried over with their final state and no prediction. A set without a plan index is absent only when named with a `DEVIATIONS.md` entry or a reason code; it is then not launchable.
2. **Source and declarations exactly as the harness builds them.** `revision_harness.load_pair` with the plan's private manifest. PyRadiomics: the steps of `audit_pyradiomics` before `execute()`, with the plan's ROI label. MIRP: `mirp_objects` or `mirp_label_objects` (mask == label), then the `audit_mirp` import path. An adapter refusal predicts every checkpoint unavailable. A harness input construction that raises makes the slot not constructible.
3. **analyse() once per distinct declared grid**, also on the PyRadiomics feature-input grid under the blanket rule. If it raises, the slot is failed (`analyse_raised`) without a prediction. No rule depends on the data type; the header data types are recorded. Within each call, `numerics._gradient_limits` is memoized by the identity of its two array arguments; after the call the helper is called once more on every memoized pair and must return an identical value, otherwise the slot is failed (`memo_verification_failed`). This departs from running the frozen helpers literally, because `analyse()` recomputes that helper over the whole source for every 131,072-voxel block of the candidate grid: identity time grew with source voxels times candidate voxels, and most large Lung identity slots could not have finished within the plan time limit. The memo changes no value; the self-test runs every grid with and without it and requires identical results. The whole-source `np.abs(data)` of `numerics._image_interval` is still recomputed per block, so identity time still grows with source size times blocks, with a much smaller constant.
4. **States.** A grid is indeterminate if any source-only ambiguous ROI or intensity voxel exists on it, otherwise satisfied. PyRadiomics `feature_input:original` is unavailable if `loaded_input` has an ambiguous ROI voxel. Pair state: U > I > S; violated is never predicted. The source-only abstention conditions of the checker are flags only.
5. **Memory.** The estimate depends only on the headers and the declarations. It is a fixed per-engine baseline and retained-source term, measured on synthetic sources (PyRadiomics 128 MiB and 2.5/3.5/5.5/9.5 bytes per source voxel for 8/16/32/64-bit data; MIRP 128 MiB and 2.5/3.5/5.5/9.5 bytes per source voxel for 8/16/32/64-bit data), plus 1.15 × the modelled `analyse()` bytes plus 256 MiB. A slot above 12,288 MiB is not attempted. Every worker runs under the harness memory watchdog at 12,288 MiB (`memory_cap`).
6. **Secondary.** The tie-plane rule per axis, with exact rationals of the declared binary64 spacings (a float32 header spacing is taken literally). It is compared with the tie planes `analyse()` marks and with the predicted ROI ambiguity.
7. **Time limit and order.**
   - Time limit: the plan's per-pair timeout of Section 1.5 item 4, 1,800 s for full-volume and context-series slots and 300 s for the others.
   - Slots whose source has at least 16,000,000 header voxels (in practice the Lung full volumes), full-volume and context-series slots without header dimensions, and slots whose header-only memory estimate exceeds 4,096 MiB run one at a time, with no other worker. All other slots (in practice the Heart full volumes, the context crops, the E2d crops and the E2e volumes) run up to 6 at once, longest first. The order is recorded in the work plan and reused by a technical retry.
   - Why not one at a time for every full-volume and context-series slot: Section 1.5 item 5 governs extraction slots. E2-P items are not extractions, are deterministic and have no timing endpoint; the largest items run alone because of memory. E2-P durations are descriptive only, with the number of concurrent workers recorded per slot.
8. **Launch.** E2-P starts only when all of these hold:
   - the amendment and this section are committed and pushed;
   - E5, E6b, E3 and E4 are recorded (D6);
   - no other revision process runs on the host;
   - the cut-off has not passed;
   - the E2 code equals every earlier E2 record;
   - a self-test summary of parts A–H and M, with no failure and no note, exists for the current code.
   A failure of a gate that does not depend on the source stops the launch. Source-dependent failures stay final states of their slots.
9. **Retry and assembly.** A technical retry runs only the items without a final record in any earlier attempt. Every other item keeps its earliest record, and each slot names its attempt. If assembling `predictions.json` fails, the attempt is recorded as `assembly_failed`; a re-assembly from its verified records starts no worker.
10. **Worker check on the frozen slots** (`selftest_e2p.py` Part H). It runs after this section is committed and before the first E2 preparation, and writes only under `REVPRIV/selftest/`. On the 144 frozen slots, the E2-P worker must reproduce the retained-frame SHA-256 and every declaration digest of the frozen ledger (144/144), and the source-only ambiguous ROI and intensity counts of the u03 recomputation (72/72 resampled slots); every grid is also analysed without the memo, and A, F and meta must be identical. The predicted states on these slots are recorded and reported, and are not a pass criterion. If a criterion fails, no E2 preparation starts until the cause is fixed.

**Predictions stated in advance (E2-P)**
- **E2-P** (Section 7.1):
  - PyRadiomics and MIRP identity grids are integral translations of the source grid. Every identity slot with a floating-point source is therefore predicted satisfied, except MIRP identity slots whose ROI touches a face of the volume: MIRP's constant mask boundary makes those ROI voxels ambiguous, so they are indeterminate.
  - If a source is integer-typed, its PyRadiomics identity and linear slots and its MIRP identity slots get no prediction (`analyse_raised`), and its PyRadiomics resampled slots carry the flag `weighted_integer_output`.
  - The data types were not inspected when this section was recorded. A header-only census is recorded in a later section before E2-P runs.
  - The memory estimate excludes at least lung_073 × PyRadiomics × identity. With the memo, every other planned identity slot is expected to complete within the 1,800 s limit.
- **E2-P endpoint** (Section 7.1): a predicted S / observed I disagreement can arise from the candidate-dependent criterion. Every observed V is reported individually with its evidence.

**Launcher (scripts/revision_2026_12/run_e2.py).** The readings below are bound with SHA-256 `cde89a0cf3fc40418acdc29195ec56df45c6f2acd665e32295518e4a3e3204ba` in D12 (outcome seen: partly, Section 3 items 1, 2 and 4; canonical JSON of run_e2.LAUNCH_READINGS); run_e2.py refuses to launch an E2 arm unless DEVIATIONS.md records that SHA-256 with every reading and this file records it in its section 'E2 — Coverage extension (Section 7)'.

1. **E2-L01** (Section 4 (step 4) and 7.1): E2-P gate: results/revision_2026_12/E2P/predictions.json (schema radaccord-revision-e2p-predictions-1, written by predict_states.py) must be tracked in HEAD with the working file, the index entry and the HEAD blob byte-identical. Its plan-set record of the arm must bind the SHA-256 of the plan index, the not-planned record and the private plan record, and every created plan with its plan, freeze and input-manifest SHA-256 and planned-slot count (and its plans entry, where given, the plan SHA-256 and count). Every planned slot must appear exactly once among the planned slot entries (the predicted slots of its plan and the unpredicted slots, or the flat slot list), matched on the harness slot descriptor that the frozen planned_slots function gives (slot, input_id, engine, workflow, collection, modality, order and config_sha256; mode, source_kind and repeat where given) and with an E2-P final state; a completed slot must carry a predicted pair state satisfied, indeterminate or unavailable (violated is never predicted), and a slot that E2-P did not complete counts as covered without prediction and is listed. At the first E2 launch the predictions must also hold every plan set that has a plan index, and no other plan set or plan; once an E2 attempt has recorded the SHA-256 of predictions.json in its run metadata, every later E2 launch requires the same SHA-256.
2. **E2-L02** (Section 1.5 item 1 and 7): Plans: the launcher runs e2_plans.verify_plan_set (the --verify semantics) and e2_plans.check_study_index (the plan index was written through the study gate with the current E2 preparation readings), and records the SHA-256 of the plan index and of the private plan record before the first worker. The plan index, the not-planned record, every plan and freeze and every repository file that the index binds must be tracked in HEAD and byte-identical to it, on branch revision-2026-12.
3. **E2-L03** (Section 1.4 items 3 and 6, 1.5 items 4 and 5, 7.2-7.6): Run settings, re-derived for every plan independently of the plan generator: ENV_PYR for PyRadiomics and ENV_MIRP_B for MIRP; the per-pair timeout of the plan is 1,800 s for full-volume and context-series slots and 300 s for 10-mm crops and E2e volumes (--timeout-seconds is not given); --label L for every E2e plan (L its ROI label, 1 or 2) and for no other plan; --memory-cap-mib 12288 for the E2a, E2b and E2c full volumes and for the E2e volumes (uncropped; the stricter reading of Section 1.4 item 6 taken by the plan generator), never for crops; --vector-dir for E2a, E2b, E2c and E2c_full only. The harness command rebuilt from these rules must equal the command of the verified private record, which the launcher runs unchanged.
4. **E2-L04** (Section 1.5 item 5): Concurrency: E2d and E2e start up to 6 controllers at a time, each running its slots one at a time; the first controller starts alone, and the others start once it has written a ledger row or ended. E2a, E2b, E2c and E2c_full run one controller at a time in the order of the plan index. Host-wide reading: no E2 launch starts while another revision launcher, harness or worker runs on the host (a process whose command line cannot be read counts as one), and one E2 launcher or close-out runs at a time (E2 launcher lock). Other revision processes seen during a run are recorded at every poll.
5. **E2-L05** (Section 4; D6): Order: E5, E6b, E3 and E4 have their run records before any E2 arm. Each record has the run-record schema its launcher writes (radaccord-revision-run-record-1; for E3 radaccord-revision-run-record-2), this protocol and its experiment; E6b's is also in study mode and started, and every technical retry of these experiments is recorded. Then come E2d, E2e Hippocampus, E2e Prostate, E2a, E2b, E2c (context series) and E2c_full. An earlier item without its run record refuses the launch unless it is named with --order-exception ITEM=D<k> (a committed DEVIATIONS.md entry that names the item), or with ITEM=absent for an E2 plan set that predictions.json records as absent. A launch is also refused if a later item already has an attempt, unless that item is named in the same way. The run metadata and run record list each item with its run-record SHA-256 or its exception (entry identifier, heading and SHA-256), and the SHA-256 of DEVIATIONS.md.
6. **E2-L06** (Section 0.4 and 1.5 item 2): No automatic retry: the controller of each created plan runs once; a controller that fails keeps its records and the launcher continues with the remaining controllers. A launch that fails a launch check writes only REVPRIV/<set>/launch_refusals/<UTC time>/. A launch in which no worker started is recorded there too, with its records and any folder the harness created moved there. Once any worker has started, the attempt is final and its outputs are never overwritten. Technical retry (--technical-retry <reason code>): only for an infrastructure failure, after the close-out, when every earlier attempt has its run record, at least one planned slot has no ledger row in any attempt, and the cut-off has not passed. It uses the plan files, harness commands (only --output, --private-log-dir and --vector-dir replaced), code (unless --deviation names entries that cover a difference, E2-L07) and configuration of the first attempt. Every plan with a slot without a ledger row is rerun whole into results/revision_2026_12/<arm>/<set>_technical_retry_<n>/ and REVPRIV/<set>/technical_retry_<n>/. A slot takes the row of the first attempt where one exists, otherwise that of the earliest technical retry that has one (labelled).
7. **E2-L07** (Section 1.4): Code:
    - preflight() requires the 14 files of E2_REQUIRED_FILES; no E2 source may be untracked, and the running launcher must equal its committed bytes.
    - The E2 code must equal every earlier passed E2 record (preparation preflights, plan indexes, predictions.json, earlier run metadata) unless --deviation D<k> (repeatable) names committed DEVIATIONS.md entries, dated after those records, that name E2, list the current SHA-256 of every differing file and are not readings amendments.
    - During the run the launcher re-hashes, against their expected values: the E2 code, the revision freeze record, REVISION_PROTOCOL.md and its twin, every evaluated checker file of the revision freeze, every file a plan freeze lists, the frozen helper scripts, predictions.json, the plan index, the not-planned record, the plan and freeze files, the private plan record, the input manifests and the roots manifest. It does so at every poll and once after the last controller ends.
    - An unreadable file is read three more times, 0.5 s apart, before it counts as changed; transient failures are counted.
    - On a difference it starts no further controller, stops the running controllers with their workers, and records the attempt as interrupted (code_changed_during_run, detected at a poll or at the final check).
    - If the job object cannot be created, the launch is refused. If a controller cannot be assigned to it, that controller is stopped, no further controller starts and the attempt is interrupted (job_object_assignment_failed).
8. **E2-L08** (Section 1.5 item 1): Final states per plan, in the terms of the frozen aggregator (scripts/build_prospective_plans.py):
    - completed: the ledger row completed;
    - timeout: reason code worker_timeout;
    - failed, with its reason code: every other ledger row that did not complete (memory_cap, worker_incomplete and worker_record_unavailable included; a row without a reason code is reason_code_missing);
    - started_without_record: an attempt start without a ledger row (attempt_start_without_ledger_row);
    - unstarted: no attempt start (not_started, or the reason the run stopped);
    - the slots of the not-planned record keep their final states (not_attempted, not_constructible).
    After a technical retry each slot keeps one final state, by the precedence of E2-L06; a slot without a ledger row in any attempt is started_without_record if an attempt started it, otherwise unstarted.
9. **E2-L09** (Section 1.5 items 6 and 7): Records: public, path-free records in results/revision_2026_12/<arm>/<set>_run/ (preflight, run metadata written before the first worker, run record); private records in REVPRIV/<set>/run/. Stray-file check: empty controller working folders, only harness file names in the public output, private log and vector folders of every plan, no bytecode in the repository, and repository changes outside the arm folder listed. Worker UTC windows and power states come from the harness; the launcher records its own power state at the start and the end.
10. **E2-L10** (Section 0.4 and 1.5): Close-out (--close-out [--attempt technical_retry_<n>]): only after a launcher ended without its run record. It is refused while an E2 launcher runs, while any process names the attempt's folders, or if run_e2.py, revision_harness.py or e2_plans.py differ from the SHA-256 in the attempt's run metadata. It starts no worker. An attempt without run metadata (no worker can have started) is recorded as refused: any leftover harness folder of the attempt is moved into its private run folder, which moves into REVPRIV/<set>/launch_refusals/<UTC time>/. Otherwise it writes the run record from the records on disk, marked interrupted (launcher_ended_without_run_record), with closed_out_by (UTC time and code SHA-256).
11. **E2-L11** (Section 4): Cut-off: no arm starts after the analysis cut-off of the revision freeze (2027-01-04 23:59 UTC), except a plan set of an arm that has another plan set with an attempt started before the cut-off (E2c: context series and full volume; E2e: Hippocampus and Prostate). No technical retry starts after the cut-off. An arm not started by then is reported as pre-specified, not executed (time).
12. **E2-L12** (Section 1.4, 14): Binding: an arm starts only if two conditions hold: (1) DEVIATIONS.md, committed and pushed, holds an entry with the SHA-256 of these readings and every line verbatim (run_e2.py --print-amendment); (2) CLARIFICATIONS.md, committed and pushed, holds the section 'E2 — Coverage extension (Section 7)' with that SHA-256 (run_e2.py --print-clarifications).

**Analysis (scripts/revision_2026_12/analysis/e2_analysis.py).** Summary of the readings E2-AN01 to E2-AN08; D13 in `DEVIATIONS.md` has the exact text. They are bound with SHA-256 `517ac26797c2a04ec3b12140f63d0927b902d0766c9ad18b38aab73dae439e56` (canonical JSON of `e2_analysis.ANALYSIS_READINGS`), and the analysis refuses to run unless `DEVIATIONS.md` and this section recorded that value in pushed commits made before the first E2 worker started.
1. **Final states in the frozen aggregator's terms.** Every recorded row that did not complete is failed with its reason code (memory_cap, worker_incomplete and worker_record_unavailable included). An attempt start without a row is started_without_record. A planned slot without a start is unstarted. The launcher tallies use the same terms; any difference is footnoted.
2. **First attempt first.** A slot takes the row of the first attempt, otherwise that of the earliest technical retry, labelled. A ledger line cut short at the end is reported and its slot is started_without_record. A damaged line before the end stops the analysis.
3. **Interrupted and not executed.** An interrupted arm is analysed and labelled run_interrupted. A plan set not started by the cut-off is 'pre-specified, not executed (time)'. A set without a plan index is reported with its protocol denominator and the reason given.
4. **E2-P is scored only if it is shown to be prospective.** `predictions.json` must have been committed before the first E2 worker, be unchanged since, and be named by every E2 run metadata and run record. Otherwise T-E2.5 reads 'not evaluable: predictions not shown prospective'. Duplicate, self-inconsistent or invalid entries give no valid prediction, and so does a completed entry whose memo of `numerics._gradient_limits` is not shown verified. The E2-P work items are reported in E2-P terms (`memo_verification_failed` included), descriptively.
5. **Predicted S / observed I.** A disagreement is attributed to the candidate-dependent criterion only on the same declared grid (equal declarations) and with the support-face count within the face positions. Otherwise it is 'not attributable from the checkpoint evidence'.
6. **Tie planes.** The analysis rebuilds b = P/Q with denominators up to 65,536, within 4 ulp. Where the exact ratio of the declared spacings has a denominator of at most 65,536, this equals the exact rationals of E2-P. Any slot where it does not is listed, and the exact value is used.
7. **M4.** M4 is zero exactly when no candidate plane lies within the band of a source face, or when no ambiguous intensity voxel exists. Otherwise it is the E2-P support-face count on the same grid. Otherwise it is not determinable, with an upper bound. At the 10-mm level (E0b slots, without E2-P counts) only the upper bound is reported, marked as such. A prediction of absence is 'confirmed' only if every evaluated slot has M4 = 0, 'not confirmed' if any slot has M4 > 0, and 'not determinable' otherwise.
8. **Flags.** They are carried into every table that shows those slots: la_014 × PyRadiomics (T-E2.1, T-E2.5), la_005 (T-E2.3), la_026 (T-E2.1, T-E2.2) and the development-exposed Hippocampus label (T-E2.4).

**Predictions stated in advance (E2a to E2e, as Section 7 states them)**
- **E2a** (Section 7.2): every feature is equal, crop versus full volume, in every completed slot. MIRP local-intensity (`loc_`) features are the most context-sensitive. By the memory rule, 44 of 48 slots are attempted; the MIRP Lung identity slots of lung_074, lung_020, lung_025 and lung_073 are not.
- **E2b** (Section 7.3): equality is not expected, because the crop and full-volume grids are misaligned for 24/24 sources (median 0.51–0.84 mm). The PyRadiomics cubic support-face ambiguity (M4) is absent at full volume. All 48 slots are attempted (largest predicted peak 2,831 MiB).
- **E2c** (Section 7.4): M4 is absent at 30 mm, 60 mm and full volume. 28 of the 48 full-volume slots are attempted (PyRadiomics 22, MIRP 6).
- **E2e Hippocampus** (Section 7.6): with 1-mm spacing, PyRadiomics 2-mm grids (b = 2/1) put a tie on every plane, so near-universal U is expected for PyRadiomics cubic. The 1.5-mm grids (b = 3/2) have no tie plane.

---

## E2-P — Header-only source data types (Section 7.1)

Recorded at 2026-12-06T07:13:55Z, after the E2 preparation records and plans were committed (6ed0ac2) and before E2-P starts. The census of `predict_states.py --dry-run` reads only the NIfTI headers of the image and mask of every planned E2-P item (no voxel data is decoded, no extraction is run and no state is computed; the dry run also verifies every plan set, which hashes the input files); the table is that census. It completes item 3 of the E2-P predictions in the section 'E2 — Coverage extension (Section 7)' ("A header-only census is recorded in a later section before E2-P runs"). It adds no reading and changes no rule or prediction. The dry run of 2026-12-06T07:13:14Z passed every launch gate of item 8 (cut-off, host processes, protocol files, D6, self-test, E2 code freeze and absent sets) with calibrated memory constants; an earlier dry run, at 07:10:56Z, was refused by the host-process gate for the reason recorded in D17.

- Work items: 1230 planned slots. A further 36 slots of the not-planned records (E2a 4, E2c full volume 20, E2e Prostate 12; final state `not_attempted`, set by the plan generator) are carried into `predictions.json` with those final states and are not E2-P items. Readings SHA-256 (E2-P): `10a19f64e5406e3b10b13446a8cf2a1fee6d0afdebb0ba1f933978411d8eebad`.
- Columns: planned slots (PyRadiomics / MIRP); image and mask data types as the headers declare them (slots); image headers with a scale factor; slots expected to end `analyse_raised` under item 3 (integer-typed image: PyRadiomics identity and linear grids, MIRP identity grid); identity slots attempted / not attempted under the header-only memory rule of item 5 (12,288 MiB); the largest header-only memory estimate; slots that run alone / in the pool of up to 6 workers (item 7). E2b and E2c have no identity slots.

| Plan set | Planned slots | Image data type (slots) | Mask data type (slots) | Scaled image headers | Expected `analyse_raised` | Identity attempted / not attempted | Largest estimate (MiB) | Alone / pool |
|---|---|---|---|---|---|---|---|---|
| E2a | 44 (24 / 20) | float32 44 | uint8 44 | 0 | 0 | 43 / 1 | 15,235.6 | 20 / 24 |
| E2b | 48 (24 / 24) | float32 48 | uint8 48 | 0 | 0 | 0 / 0 | 3,080.3 | 0 / 48 |
| E2c (context series) | 96 (48 / 48) | float32 96 | uint8 96 | 0 | 0 | 0 / 0 | 3,752.8 | 0 / 96 |
| E2c (full volume) | 28 (22 / 6) | float32 28 | uint8 28 | 0 | 0 | 0 / 0 | 10,413.8 | 28 / 0 |
| E2d | 354 (177 / 177) | float32 354 | uint8 354 | 0 | 0 | 118 / 0 | 746.2 | 0 / 354 |
| E2e Hippocampus | 288 (144 / 144) | float32 216, uint8 72 | uint8 288 | 0 | 36 | 96 / 0 | 411.6 | 0 / 288 |
| E2e Prostate | 372 (186 / 186) | float32 372 | uint8 372 | 0 | 0 | 124 / 0 | 946.5 | 0 / 372 |

Consequences under the rules already recorded:
- 72 slots, all in E2e Hippocampus, have an integer-typed image (uint8); 36 of them are expected to end `analyse_raised` without a prediction, and their PyRadiomics resampled slots carry the flag `weighted_integer_output` (item 3 and the E2-P predictions).
- No image header carries a scale factor; scaled integer storage counts as float data (the census rule of `predict_states.image_type`).
- 1 identity slot (E2a; header-only estimate 15,235.6 MiB) has a header-only memory estimate above 12,288 MiB and is expected not to be attempted (final state `not_attempted`, reason code `predicted_to_exceed_host_memory`; item 5); it counts as covered without prediction. The E2-P prediction 'The memory estimate excludes at least lung_073 × PyRadiomics × identity' is scored on the final states in `predictions.json`, not on this census.
