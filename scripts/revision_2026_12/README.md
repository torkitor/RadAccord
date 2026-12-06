# Revision-stage code (protocol `radaccord-revision-2026-12`)

All code of the revision protocol lives here (`protocol/revision_2026-12/REVISION_PROTOCOL.md`, Section 1.4). Nothing here is placed under `radaccord/`, and the evaluated checker files are never edited: every run verifies their SHA-256 against the revision freeze record.

| File | Role |
|---|---|
| `revision_harness.py` | Copy of `scripts/run_operational_benchmark.py` with only the changes allowed by Section 1.4. `revision_harness.diff` is the complete diff against the frozen harness. |
| `revision_harness.diff` | Unified diff of the revision harness against the frozen harness (published as Section 1.4 requires). |
| `preflight.py` | Checks run by every launcher before the first worker: frozen freeze record and private roots manifest, completed public freeze (tag and RFC 3161 tokens), evaluated checker files, environment inventories re-recorded against the freeze, and committed experiment code. |
| `selftest_revision_harness.py` | Self-test of the harness on synthetic inputs only (no study image), run per engine with `--roots` and `--scratch`: lossless storage, end to end, invariance against the frozen harness, the E5 perturbation hooks and partner placement, failure records, the memory watchdog and its timeout semantics, the E4 session rules, the label option, option validation and hygiene. |
| `run_e0b.py` | E0b launcher (Section 5.1). |
| `analysis/e0b_gate.py` | E0b gate: comparison with the frozen ledgers and frozen private worker records, and checks of the stored native vectors. |
| `run_e1.py` | E1 launcher (Section 6): plan from hash-verified frozen records, scheduler (at most six workers, no retry), ledger and close-out; refuses to start unless amendment D3 is recorded. |
| `e1_worker.py` | E1 worker, one planned item per fresh process: bounds gate, native extraction on the admissible alternatives, regeneration, validity checks and anatomical extraction. |
| `bounds.py` | Appendix A `analyse()` verbatim (its text hash is verified at import), source construction, lower/upper masks, admissible intensities, seeded draws and positive controls. |
| `challenge_bounds.py` | Array-returning wrapper of the frozen anatomical-challenge witness and regeneration. |
| `analysis/e1_analysis.py` | E1 endpoints, hypotheses and decision rule (T-E1.1 to T-E1.4, F-E1). |
| `selftest_e1.py` | E1 self-test on synthetic inputs, in every environment. |
| `run_e6a.py` | E6a launcher (Section 11.1): `git archive` export of v1.2.0rc3 for E6a-0, this repository for E6a-1, MIRP 2.4.1 and 2.4.2. |
| `e6a_regression_launcher.py` | The `-I` launcher that runs the frozen `scripts/reproduce_mirp_nifti_regression.py` unchanged after checking where `radaccord` and `mirp` are imported from. |
| `analysis/e6a_compare.py` | E6a comparison with the stored 1.2.0rc3 records (T-E6.1). |
| `run_e6b.py` | E6b launcher (Section 11.2): constructed obliquity, MIRP 2.4.1 and 2.4.2 exports, independent-mask mapping and PyRadiomics extraction. |
| `e6b_common.py` | E6b shared definitions: angles, units, identity declaration, final states, path-free writers. |
| `e6b_mirp_worker.py` | E6b MIRP stage, run through the `-I` launcher in the historical environments: construction, native export, RadAccord verdict. |
| `e6b_pyradiomics_worker.py` | E6b PyRadiomics stage: mask mapping, controls, Dice, centroid shift, extraction. |
| `analysis/e6b_analysis.py` | E6b gates and endpoints, T-E6.2 and F-E6. |
| `selftest_e6b.py` | E6b self-test on synthetic images. |
| `run_e5.py` | E5 launcher (Section 10): one harness controller per engine and perturbation over the frozen coverage plan, partner map of Appendix B.3, standalone preprocessing validation. |
| `e5_common.py` | E5 shared definitions: perturbations, units, interpretations bound in the plan. |
| `e5_spv.py` | E5 standalone preprocessing validation (SPV): standalone checks of the input files, the externalised PyRadiomics resampling and MIRP's native export. |
| `analysis/e5_analysis.py` | E5 P0 gate, SPV versus interception, feature impact (T-E5.1 to T-E5.3). |
| `selftest_e5.py` | E5 self-test on synthetic inputs. |
| `run_e4.py` | E4 launcher (Section 9): timing plan on the 24 crops, serial controllers under the E4 session rules (AC power, background load), then the E4c throughput batches. |
| `e4_throughput.py`, `e4_throughput_worker.py` | E4c throughput batches (audited-only and native-only jobs, worker pools W of 1 to 12). |
| `timing_model.py` | E4 models: Table 4-format summaries, mixed-effects model with cluster bootstrap, empirical scaling, projections. |
| `analysis/e4_analysis.py` | E4 tables T-E4.1 to T-E4.6 and F-E4. |
| `analysis/e4_complexity.json`, `analysis/e4_complexity.md` | Theoretical time and memory complexity of the reference computations in `radaccord/operators.py` and `radaccord/numerics.py`, with line references (T-E4.4). |
| `selftest_e4.py` | E4 self-test on synthetic inputs. |
| `run_e3.py` | E3 launcher (Section 8): calibration on phantoms, then the clinical units. |
| `e3_worker.py` | E3 stage worker: producer, check and C4 stages, each in a fresh process. |
| `e3_design.py` | E3 constants, unit plan, declarations, declarability rule, disclosed library settings and the expected pattern. |
| `e3_checks.py` | E3 comparators C1–C3, decoder records and fault activity. |
| `producers/` | E3 producers: SimpleITK, nibabel and nibabel.processing, scipy.ndimage, MONAI, TorchIO. |
| `analysis/e3_analysis.py` | E3 tables T-E3.1 to T-E3.3. |
| `e3_synthetic.py`, `selftest_e3.py` | E3 synthetic inputs and self-test. |
| `e2_prepare_crops.py` | E2 input preparation (Sections 7.4 and 7.5): the Lung 30- and 60-mm context crops (E2c), after a replication of the frozen 10-mm crops, and the 10-mm crops of the 59 never-used sources (E2d), with the frozen selector and crop procedure. |
| `e2e_prepare.py` | E2e preparation of the multilabel sources (Section 7.6): Hippocampus label eligibility; Task05_Prostate download (MD5-verified), T2 extraction and eligibility. |
| `e2_plans.py` | E2 plans, freezes and harness input manifests for the seven plan sets (E2a, E2b, E2c, E2c_full, E2d, E2e_hippocampus, E2e_prostate), with the not-planned records of the memory rule and the eligibility rules; preparation readings and their amendment. |
| `predict_states.py` | E2-P (Section 7.1): source-only prediction of the checkpoint and pair states of every planned E2 slot, computed and committed before any E2 extraction; one fresh worker per slot, memory classes, written-once `predictions.json`. |
| `run_e2.py` | E2 extraction launcher (Sections 7.2-7.6): one subcommand per arm in the order of Section 4 as amended by D6, with the E2-P gate, plan verification, close-out and technical retry. |
| `analysis/e2_analysis.py` | E2 tables T-E2.1 to T-E2.5 and F-E2, including the scoring of E2-P. |
| `selftest_e2_prepare_crops.py`, `selftest_e2e_prepare.py`, `selftest_e2_plans.py`, `selftest_e2p.py`, `selftest_e2_launcher.py`, `selftest_e2_analysis.py` | E2 self-tests on synthetic inputs; Part H of `selftest_e2p.py` also checks the E2-P worker on the 144 frozen slots (`--roots`). |

Each experiment's execution code and analysis script is committed before that experiment starts; its run record lists the commit and the SHA-256 of every file in this folder.

Run every script with `python -I -B -X utf8`. Launchers and analyses take the private roots manifest (`--roots`), which maps the protocol's symbolic roots to local folders and is bound by SHA-256 in the revision freeze record; it is never published.
