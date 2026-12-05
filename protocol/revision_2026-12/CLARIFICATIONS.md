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
