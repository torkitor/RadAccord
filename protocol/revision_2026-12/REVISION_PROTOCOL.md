# Revision protocol: revision-stage experiments E0–E6

| Field | Value |
|---|---|
| Protocol ID | `radaccord-revision-2026-12` |
| Phase label | `revision-2026-12` (separate from the frozen phase `prospective-native-validation-1`) |
| Status | **FROZEN** by the freeze record `revision_freeze.json`, a commit on branch `revision-2026-12` and the annotated tag `revision-plan-2026-12`, pushed to the public project repository before any of experiments E0b–E6 was run (Section 14). Drafted on 2026-12-01. E0, a bit-for-bit re-execution of the already published frozen evaluation, was run before the freeze and exposed no outcome of any other experiment (Section 3, item 8). |
| Manuscript | JDIM-D-26-04574, Journal of Imaging Informatics in Medicine; major revision, due 2027-01-14 |
| Evaluated software (unchanged) | RadAccord 1.3.0rc1, commit `67b06164dedd83c88efd19c602d1206489fd6a03`, tag `v1.3.0rc1` |
| Frozen evaluation protocol | `protocol/prospective_native_validation.md`, SHA-256 `3f99915dc356a65583d4592e7dc6b004703284341f2f9650538ba65285d5c04f` |
| Machine-readable twin | `revision_protocol.json` in this folder. It holds the same units, denominators, endpoints, thresholds, analyses and input hashes. If the two files disagree, the stricter reading applies, and the disagreement is a deviation to be recorded. |

Bracketed references such as [03 §4] point to the private analysis reports in the revision workspace (`_analysis/0N_*.md`). They document where established facts come from. They are not part of the evidence that a reader must trust.

---

## 0. Scope, labelling and what is not re-analysed

### 0.1 What this protocol is

This document specifies every new experiment of the revision (E0–E6) before any of them runs: the question, the reviewer points answered, units, denominators, inputs and their hashes, environments, endpoints, decision thresholds, the analysis, the exact tables and figures, and how a negative result will be reported.

It is an author-run computational evaluation. It is not independent-user validation, a registry preregistration, a clinical study, or an estimate of how often errors occur spontaneously.

### 0.2 Mandatory label for every result

Every result produced under this protocol carries the label:

> **Revision-stage, post hoc relative to the original frozen evaluation.**

Where space allows, it continues: "(designed after peer review and after the frozen results were known; prespecified in the revision protocol, SHA-256 `<freeze hash>`, before its own execution; author-run)".

This applies to the manuscript text, ESM, tables, figures, response letter and repository outputs:

- **Tables:** in a footnote.
- **Figures:** as the first sentence of the caption.
- **Text:** at the first mention in each paragraph that reports such a result.
- **Repository:** in `results/revision_2026_12/README.md`.

The free analyses of frozen records that already exist ([03], [04 §5]) are post hoc re-analyses of published records. They are labelled as such and are not experiments of this protocol.

### 0.3 What is not re-analysed

- **Original results are not re-analysed.** The counts, values and denominators of Table 3 and Table 4 of the submitted manuscript stay exactly as submitted. So do the values shown in Figs 2–4 and every number of the original frozen evaluation in the Abstract, Results and ESM Part A.
- **Presentation may change, values may not.** Explanatory footnote wording may be corrected, and figures may be redrawn for format (R1.5), but no value may change.
- **No revision result is combined with them.** No revision result replaces, re-scores, re-weights, re-classifies, pools with or re-analyses them.
- **E0 is only a reproduction gate.** E0 re-executes the 144 frozen coverage slots to show that they reproduce. Its outputs never substitute for the frozen ledgers.
- **E4 is a separate table.** E4 timings form a new, separately labelled table on all 24 sources. They are not a re-analysis of Table 4.
- **Post hoc counterfactual rules are not applied to frozen results.** These are the tie-tolerant nearest-neighbour declaration, the conditional crop declaration, the storage-aware tolerance and the relevance-restricted obligation [03 §10]. They may appear only as future scope or as a clearly labelled illustration.
- **The mixed-model pilot is outside this protocol.** It used the frozen 128 timing pairs [04 §5.4]. If it is reported, it is labelled a post hoc re-analysis of published records, and Table 4 is left unchanged.

### 0.4 Relation to the frozen protocol, and deviations

**Conventions carried over from the frozen protocol:**
- Each slot stays in its intention-to-evaluate denominator.
- No source is replaced.
- There is no automatic retry and no resumption that would replace a first attempt.
- Failures, timeouts, interruptions and unstarted slots are retained and reported.
- Abstention (indeterminate or unavailable) is never counted as detection or as acceptance.

**Recording a departure.** Every departure from this protocol is recorded in `protocol/revision_2026-12/DEVIATIONS.md` with:
- the UTC time;
- whether any outcome of the affected arm had been seen;
- the reason;
- the old and new SHA-256 of any changed file;
- the results affected.

This is the convention of the frozen protocol (`protocol/prospective_native_validation.md`, "Public evidence and deviations").

### 0.5 Reviewer points addressed

| Experiment | Primary reviewer points | Also informs |
|---|---|---|
| E0 Reproduction gate | (enabling; no reviewer point) | protects every re-extraction claim |
| E1 Feature instability under unresolved states | R3.1 | R3.9, R3.13, R3.14, R1.3, R3.6 |
| E2 Coverage extension (a–e) and prospective state prediction (E2-P) | R3.5, R1.1 | R3.6, R3.13, R3.11 (more sources), R1.4/R3.10 (full-volume cost, descriptive) |
| E3 Third-party producers | R3.4 | R3.2, R3.3 (partly) |
| E4 Timing at scale | R1.4, R3.7, R3.10, R3.11 | R3.13 |
| E5 Standalone validation versus runtime interception | R3.2 | R3.12, R3.8 |
| E6 MIRP writer regression | R3.12 | — |

Some points are not addressed by any experiment here: independent users, model performance and clinical benefit (R3.3, R3.14). They remain stated limitations.

---

## 1. Software identity, environments and common execution rules

### 1.1 Symbolic roots

This public protocol uses symbolic roots, following the frozen convention that private paths and path-bearing manifests stay private. The absolute mapping is recorded in a private manifest, `REVPRIV/roots.json`, which is created at freeze time; its SHA-256 is bound in the freeze.

| Root | Meaning |
|---|---|
| `REPO` | Frozen evaluated working tree at 67b0616. **Read only; never modified, never executed in place.** |
| `CLONE` | Revision clone of the same repository on branch `revision-2026-12`, created from `v1.3.0rc1`. All revision code is placed here. |
| `PRIV` | Private native-evaluation data: Heart/Lung archives, extracted collections, 48 crops, private manifests, logs |
| `UPG` | Private Hippocampus/Spleen data of the anatomical challenge |
| `VAL` | Private parent folder of the frozen evaluation (work files) |
| `INTL` | Private calibration-era work folder (historical MIRP 2.4.1/2.4.2 environments) |
| `REVPRIV` | **New** private revision workspace: logs, full feature vectors, regenerated images, new crops, downloaded Prostate archive, path-bearing manifests |
| `REVENV` | **New** folder for any environment created under this protocol |

### 1.2 Identity of the evaluated checker

**Hash check before every run.** Before each experiment run, the harness verifies the SHA-256 of the following files in `CLONE`. They must equal the evaluated values (Appendix C.1, which equals `protocol/prospective_freeze.json` for twelve of the thirteen files and `protocol/sampling_freeze.json` and `MANIFEST.sha256` for `radaccord_sampling.py`, as its last column shows):
- `radaccord/*.py`;
- `radaccord_sampling.py`;
- `software/sampling_contracts.py`;
- `software/physical_contracts.py`.

On any mismatch, the run stops. These files are never edited on `revision-2026-12`.

**Imports.** Imports of `radaccord` resolve to `CLONE` through an explicit `sys.path.insert(0, CLONE)` in a launcher run with `python -I -B -X utf8`. The launcher records `radaccord.__file__`, and that path must lie inside `CLONE`. No `__pycache__` is written; `PYTHONDONTWRITEBYTECODE=1` is set for every child process.

**Writer-regression exception (E6a-0 only).** One historical checker is used, under its own identity: `v1.2.0rc3` (commit `09b6a15a48f87569957787db6a9fb7e0e8657ebb`), whose `radaccord/operators.py` has SHA-256 `3fd1162b34ee806481a2e13daad7f8ddfae0ced3f473439582a5ffa1d5a0dbf2`. It is extracted with `git archive` into a new folder under `REVPRIV` and used nowhere else.

### 1.3 Environments

Inventories were recorded read-only on 2026-12-01 (`python -I -B`, first distribution on `sys.path` wins). The inventory hash is the SHA-256 of the canonical JSON `{"packages": {...}, "python": "..."}`. Full package lists are in the JSON twin for `ENV_PYR`, `ENV_MIRP_A`, `ENV_MIRP_B` and `ENV_ORACLE`. `ENV_TOOLS`, `ENV_HIST_241` and `ENV_HIST_242` inherit the general-purpose site packages of their base interpreter, most of which play no part in this protocol; their lists are held in the private inventory and bound by the hashes below. At freeze, and again immediately before each experiment, the inventories are recorded once more. Any change against the values below is a deviation.

| Name | Root (symbolic) | Python | Key packages | Inventory SHA-256 | Role |
|---|---|---|---|---|---|
| `ENV_PYR` | `.venv-pyradiomics` | 3.10.11 | pyradiomics 3.0.1, numpy 1.23.5, SimpleITK 2.2.1, PyWavelets 1.4.1, nibabel 5.3.3 (16 packages; **identical to the frozen inventory**) | `2b642d7bd81b2f5a006456df734c98e2e59554714cf1d3fbf58489eb841d214f` | All PyRadiomics work |
| `ENV_MIRP_A` | `VAL/work/installed_mirp` | **3.13.17** (frozen: 3.13.5) | mirp 2.5.0, numpy 2.2.6, scipy 1.15.3, pandas 2.3.3, SimpleITK 2.5.3, itk 5.4.6 (the 33 frozen packages at frozen versions, plus radaccord 1.3.0rc1) | `eae174de396eba1e0dd00ee621a9791f4ebbf1d191f6a2ac3a593ffab210c6d2` | **Not used.** The frozen preflight refuses it because of the interpreter version. |
| `ENV_MIRP_B` | `REVENV/mirp_3135` (built 2026-12-01) | **3.13.5** (relocatable NuGet build; its SHA-512 equals the NuGet catalog package hash) | the 33 frozen packages at frozen versions, installed `--no-deps --require-hashes` against the PyPI-published SHA-256 values, plus the radaccord 1.3.0rc1 wheel built at 67b0616; 10,033 of 10,033 package content files identical to `ENV_MIRP_A` | bound in the freeze record | **All MIRP work.** Passed the frozen preflight and E0 (72/72). |
| `ENV_ORACLE` | `VAL/work/installed_oracle` | 3.13.17 | numpy 2.2.6, scipy 1.15.3, SimpleITK 2.5.3, nibabel 5.3.3 | `8c374991a3bbe5c52417fca124639953bc2193e10e785d86cd9eaa6c96d9d7b1` | Challenge regeneration (E1 anatomical arm), E3 producers SimpleITK/nibabel/SciPy, standalone checks |
| `ENV_HIST_241` | `INTL/work/historical_mirp/venv_2_4_1` | 3.13.17 | mirp 2.4.1 first on path (base mirp 2.5.0 shadowed), pandas 3.0.2 | `5523e522e8321cda2a8fce0296877de789d232b880b71f57490631e0c7851005` | E6 |
| `ENV_HIST_242` | `INTL/work/historical_mirp/venv_2_4_2` | 3.13.17 | mirp 2.4.2 first on path (base mirp 2.5.0 shadowed), pandas 3.0.2 | `bf924acc92a925ca4ed199d22e21564a2d51fd8f93d68ecb96a81daad5eff6c9` | E6 |
| `ENV_TOOLS` | `.venv` | 3.13.17 | pandas 3.0.2, statsmodels 0.14.6, pingouin 0.5.5, monai 1.5.1, torch 2.10.0+cu128 | `f746061201104de29528ecc6b7d33fa5d50c120ebb95b87b3a97cc8a3f75817b` | Analysis; MONAI producer (CPU). **Never used for MIRP extraction** (ESM Part E records a MIRP failure under pandas 3.0.2). |
| `ENV_TORCHIO` | `REVENV/torchio_121` (**to be created**) | 3.13.17 | torchio 1.2.1 (system site packages for torch) | recorded at creation | E3 TorchIO producer, optional |

**Drift facts** [02 §3.3; 04 §3]:
- The base Python 3.13 interpreter was upgraded in place from 3.13.5 to 3.13.17 after the frozen evaluation.
- The frozen harness's `verify_environment` would therefore refuse `ENV_MIRP_A`.
- `ENV_PYR` matches the frozen PyRadiomics inventory exactly.

**MIRP environment rule:** `ENV_MIRP_B` is used for every MIRP extraction of this protocol. It was built because the frozen preflight refuses the drifted interpreter of `ENV_MIRP_A`; it passed that preflight unchanged, and E0 reproduced all 72 MIRP slots in it bit for bit (Section 5). `ENV_MIRP_A` is recorded for reference only.

### 1.4 New code

All new code lives in `CLONE/scripts/revision_2026_12/`. None of it is placed under `radaccord/`.

**Revision harness.** It is a copy of `scripts/run_operational_benchmark.py` (SHA-256 `6f59270c…`, Appendix C.1). Only these changes are allowed, and the diff is published:
1. **Environment gate:** compare against the inventory recorded in this protocol's freeze, instead of `protocol/prospective_environments.json`.
2. **Feature vectors:** retain full native feature vectors (PyRadiomics key/values; MIRP DataFrame with column names) in `REVPRIV`, with their SHA-256 in the public ledger.
3. **Settings per experiment:** timeout and label parameters.
4. **E4 only:** power-state and background-load recording, and refusal to launch on battery.
5. **E5 only:** perturbation hooks.
6. **E2 full-volume slots:** a per-worker memory watchdog.

Measurement, the AB/BA order, warm-up, digests, preservation comparison and the ledger structure stay unchanged.

**Other new modules:**
- `bounds.py`: Appendix A `analyse()` verbatim, plus mask/intensity alternative builders.
- `challenge_bounds.py`: array-returning wrapper of the frozen challenge witness.
- `predict_states.py`: E2-P.
- `producers/`: E3.
- `timing_model.py`: E4.
- `analysis/`: one analysis script per experiment.

**Code freeze rule:**
- Each experiment's execution code and analysis script is committed locally on `revision-2026-12` before that experiment starts, and its SHA-256 is written to the deviations-free run record.
- Changing analysis code after any outcome of that experiment has been seen is a deviation (Section 0.4).

### 1.5 Common execution rules

1. **Denominators.** Units and slots are defined before execution and listed in Appendix B or in generated plan files whose SHA-256 is recorded before the first worker. Every planned slot keeps one of these final states:
   - `completed`;
   - `failed` (with reason code);
   - `timeout`;
   - `started_without_record`;
   - `unstarted`;
   - `not_attempted` (pre-specified rule, for example the memory rule);
   - `not_constructible` (for example, no partner exists).
2. **No retry.** There is no automatic retry. A technical retry is allowed only for an infrastructure failure unrelated to the unit, such as a host restart. It uses identical inputs, code and configuration, is labelled separately, and the first attempt is retained and reported.
3. **Fresh process.** One native extraction pair runs per fresh subprocess, with one native/BLAS/ITK thread (`OMP`, `OPENBLAS`, `MKL`, `NUMEXPR` and `ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS` = 1).
4. **Timeouts per complete subprocess.**
   - 300 s for crop-based and Hippocampus/Prostate slots, as frozen.
   - 1,800 s for full-volume and context-series slots. The frozen 300 s would kill full-volume Heart MIRP cubic, measured at about 423 s [04 §5.6].
   - 300 s per E3 unit and per E6 export.
5. **Concurrency.**
   - Crop-based coverage-mode experiments (E0, E1, E2d, E2e, E5) may run up to 6 workers concurrently. Frozen peaks were ≤ 0.56 GiB per worker on crops [04 §E1].
   - Full-volume and context-series slots run one at a time.
   - E4 runs alone (Section 9).
6. **Outputs.**
   - Public, path-free derived records go to `CLONE/results/revision_2026_12/<experiment>/`.
   - Private records go to `REVPRIV/<experiment>/`. These include logs, full feature vectors, regenerated images, crops and manifests with absolute paths.
   - Nothing is written to `REPO`. Nothing in `CLONE/results/` outside `revision_2026_12/` is written.
7. **Power and time stamps.** Every worker record holds the UTC start and end time, the AC-line state (Windows `GetSystemPowerStatus`), battery percentage and the active power scheme.
   - For E4, running on battery is refused (Section 9).
   - For other experiments, times recorded while on battery are flagged and excluded from any descriptive timing summary. All non-timing endpoints stand.
8. **Feature sets.**
   - **PyRadiomics:** the 107 non-diagnostic values of the frozen configuration.
   - **MIRP:** a column is a radiomic feature if and only if its name starts with `morph_`, `loc_`, `stat_`, `ivh_`, `ih_`, `cm_`, `rlm_`, `szm_`, `dzm_`, `ngt_` or `ngl_`. The 26 metadata columns named in MIRP 2.5.0 `_workflows/standardWorkflow.py` (`sample_name` … `image_mask_adapt_size`) are excluded.
   - **Expected MIRP count:** 177 feature columns per extraction, from 203 columns − 26 metadata columns [02 §3.4]. E0 verifies this count. The rule is binding; the number is a check.
   - **Preservation:** exact preservation between arms continues to compare the complete DataFrame, as frozen.

---

## 2. Inputs (summary; per-file SHA-256 in Appendix C and in the JSON twin)

| Input | Identity | Used by |
|---|---|---|
| Frozen ledgers | `results/prospective_coverage/{pyradiomics,mirp}/cases.jsonl` (`1e364498…`, `25cd7723…`); `results/prospective_timing/{…}/cases.jsonl` (`ebf834f1…`, `d6549201…`); `results/prospective_aggregate.json` (`fb64e56a…`) | E0, E1, E5 (existing evidence) |
| Frozen plans and freezes | `coverage_plan.json` `5cb2e34b…`, `coverage_freeze.json` `a6aa681e…`, `timing_plan.json` `23822e1b…`, `timing_freeze.json` `2b22246a…`; general freeze `176d9e8e…` | E0, E4 templates |
| Selection | `selection_order.json` `4d205d8e…` (83 ranked training pairs); `crop_receipt.json` `9756050d…`; `selected_source_eligibility.json` `78c5aa0e…` | E0–E5 |
| 24 frozen crops | 48 files in `PRIV/crops`. All 48 SHA-256 values were re-verified on 2026-12-01 against `crop_receipt.json`: 48/48 equal. Private manifest `PRIV/cropped_inputs.json` `da434163…` (bound in both frozen operational freezes). | E0, E1, E2a–c (baselines), E3, E4, E5, E6b |
| 24 frozen full-volume sources | Image and label SHA-256 re-verified against `crop_receipt.json`: 24/24 equal | E2a–c, E3 F6 |
| 59 never-used training pairs | 8 Heart (ranks 13–20) and 51 Lung (ranks 13–63) in the frozen hash order; image and label SHA-256 in Appendix C.3 | E2d |
| Heart/Lung archives | `Task02_Heart.tar` SHA-256 `4277dc6d…`; `Task06_Lung.tar` `f782cd09…` (recorded in `download_provenance.json`, `a4ccb29d…`; not re-hashed in this phase) | provenance |
| Spleen (41 training pairs) | Archive `dfeba347…` (recorded); `dataset.json` `919b0721…`; per-file SHA-256 in Appendix C.4 | E1 anatomical arm |
| Hippocampus (24 selected of 245) | Archive `282d808a…` (recorded); `dataset.json` `5ad98d4c…`; selection and per-file SHA-256 in Appendix C.5 | E2e |
| Task05_Prostate (not on disk) | To be downloaded under E2e; MD5 `35138f08b1efaef89d7424d2bcc928db` pinned in MONAI commit `20df60253d364be69601114adae3bd609e0cb6f6` (`MONAI_20df602_datasets.py.txt`, `9ac4f9f0…`) | E2e |
| Anatomical-challenge records | `results/sampling_clinical/cases.jsonl` `94634234…`; `summary/case_rows.csv` `4b5b97d0…`; `run_summary.json` `16a75b4e…` | E1 anatomical arm |
| Writer-regression records | `results/mirp_nifti_regression/2.4.1.json` `3ebdb595…`, `2.4.2.json` `86a18030…`; script `scripts/reproduce_mirp_nifti_regression.py` `7d7ce0ec…` (identical at v1.2.0rc3 and v1.3.0rc1) | E6 |
| Two-scenario dispatch-test record | `VAL/work/mirp_native_coverage_development.json` `bb6866e6…` (private; holds the 1287 and 990 violating-voxel values) [02 §2.2] | E5 (existing evidence) |
| Reference L/U code | `analyse()` (Appendix A), text SHA-256 `227089ecd07fb5d618b2257f5449fe3650d4dbd500a369377987a7c21ac2044c`. Its source file in a temporary working copy had SHA-256 `ebce4aaf…` [03 App. A]. | E1, E2-P |

---

## 3. Outcome exposure before this protocol (to be disclosed in the ESM)

The following was seen before this protocol was drafted. It is disclosed verbatim in the revision ESM part that reports these experiments, whatever the results.

1. **Full-volume identity probe on la_014** [04 §1.2, App. A, P2]. This is PyRadiomics `identity_mr` on the uncropped source, which is unit la_014 × PyRadiomics × identity of E2a. The pair state (**satisfied**), the checkpoint states, the ambiguity counts, exact direct-versus-audited preservation, 107 features, and timings and memory measured on battery power were printed. **The E2a endpoint "crop-versus-full feature equality" was not computed for this unit**, and no feature value was printed. The unit stays in E2a and is flagged in its table.
2. **Timing-only probes on la_005**, a never-used Heart volume and therefore an E2d unit [04 §1.2, App. A, P3–P5]. These were PyRadiomics cubic, MIRP identity and MIRP cubic on the **full** volume. Timings, memory, the ROI voxel count and the declared grid shapes were printed. Decision states and feature values were deliberately not printed. E2d uses the 10-mm crop of la_005, so no E2d endpoint was seen. la_005 stays in E2d and is flagged.
3. **Battery-power probe timings** (P1–P5) are known. They informed the E4 design and are not E4 data.
4. **Geometry-only analyses** [04 §1.2, §5; this drafting phase]:
   - ROI and crop sizes of the 59 never-used volumes and of Hippocampus/Spleen;
   - tie-plane counts of the frozen declarations;
   - crop-versus-full grid offsets of the frozen sources;
   - Heart identical-geometry groups, recomputed on 2026-12-01 from headers only;
   - Lung full-volume voxel counts, read from headers on 2026-12-01.
   None of these includes a RadAccord decision or a feature value for an E2d/E2e unit.
5. **Post hoc analysis of frozen records** [03]. The following are known:
   - the source-only ambiguity sets of all 72 resampled frozen pairs;
   - the L/U counts;
   - bbox(L) = bbox(U) in 23 of the 33 unavailable pairs;
   - the would-be crop coverage of the 33 undeclared crops;
   - **two previews of E1 outcomes:**
     - **(P1)** the exact admissible width of PyRadiomics `VoxelVolume` under nearest-neighbour ties (about 4 % of its value; 0.11–0.23 between-source SD in Heart);
     - **(P2)** for MIRP fixed-bin-number discretisation, no ambiguous in-ROI value crosses a bin edge (minimum margin 0.008 bin widths).

   **Consequence:**
   - E1's result for `VoxelVolume` is derivable from frozen records and is reported as known, not as a test.
   - E1's MIRP hypothesis H1 is informed by preview P2.
6. **Timing variance components.** The mixed-model pilot on the frozen 128 timing pairs [04 §5.4] gave repeat variance about 1/75 of the source-by-workflow variance. This informed the E4 choice of more sources and two repeats.
7. **Drafting this protocol (2026-12-01).** The steps below exposed no decision and no feature:
   - environment inventories were recorded;
   - input files were hashed;
   - the Hippocampus salted ranking was computed **once**, with a salt fixed before ranking and no alternative salt tried;
   - Heart geometry groups were derived from headers;
   - Lung sizes were read from headers.
8. **E0 was executed before the freeze** (2026-12-01, 15:04–15:24 UTC), as a reproduction gate of the already published frozen evaluation, with the frozen harness, the frozen commit and the frozen crops. All 144 slots reproduced bit for bit (Section 5). E0 re-produces only outcomes that were published in September 2026; it computes no alternative, no new configuration, no new source and no feature value beyond digests, so it exposed no outcome of E0b–E6. Its record is `REVPRIV/replay/replay_gate.json`, bound by hash in the freeze record.
9. **Analyses of frozen records during revision drafting.** The reserved full-grid records, the version and commit history, the writer-regression records and the dispatch-test record were re-read to correct the manuscript's reporting. They are records of the frozen phase, not outcomes of this protocol.

---

## 4. Order of execution, gates and cut-off

| Step | Item | Gate before the step | Notes |
|---|---|---|---|
| — | **E0** reproduction gate | — | **Executed before the freeze; passed 144/144** (Section 3, item 8; Section 5) |
| 0 | **Freeze** this protocol (Section 14) | E0 passed | Inventories re-recorded; `REVPRIV/roots.json` created and hashed |
| 1 | **E0b** realised feature vectors, digest-gated | freeze | Supplies the spread units of E1, E2b, E2c and E5 (Section 5.1) |
| 2 | **E6a** writer regression re-run (E6a-0, then E6a-1) | freeze | Independent of E0 |
| 3 | **E1** native arm, then anatomical arm | E0 passed for the engine concerned | |
| 4 | **E2-P** state predictions for all E2 slots | freeze | Prediction file hashed and **committed locally before any E2 extraction** |
| 5 | **E2d**, then **E2e** (Hippocampus; Prostate after download, inventory and eligibility) | E2-P committed | |
| 6 | **E5** | E0 passed for the engine concerned | |
| 7 | **E6b** | E6a-0 passed | |
| 8 | **E2a, E2b, E2c** (full volume and context series, serial) | E2-P committed | |
| 9 | **E4** (dedicated session: AC power, nothing else running) | E0 | |
| 10 | **E3** (calibration, then units) | freeze | |
| 11 | Analyses; output hashes recorded; ESM tables and figures built | each experiment complete or closed | |

**Cut-off.** The proposed analysis cut-off is **2027-01-04 23:59 UTC**. The author may fix a different date at freeze, but not later.

- The order above is also the priority order.
- An arm not started by the cut-off is reported as "pre-specified, not executed (time)".
- An arm is never dropped or shortened after any of its outcomes has been seen.
- An arm that has started is completed, or is reported as interrupted with all records retained.

**Compute.** Estimates are [04 §7] where cited, otherwise [X]. They are planning values, not results.

| Item | Estimate |
|---|---|
| E0 | about 0.37 h serial, from the frozen coverage worker sum of 1,348.8 s [02 §3.5]; add about 1 h if `ENV_MIRP_B` is needed |
| E1 | about 1.2 h serial for the native arm [04 §E1]. The anatomical arm is about 0.3 h for PyRadiomics and 1–3 h for MIRP [X, scaled from frozen MIRP identity times by ROI size; uncertain]. |
| E2 | about 6 h serial in total [04 §E2]; most of it is full-volume Heart MIRP |
| E3 | under 1 h [04 §E3] |
| E4 | about 1.5–1.8 h for timing [X: 1.05 h for identity+cubic per 04 §E4, plus the linear workflow], plus about 1 h of throughput batches [X] |
| E5 | about 3.7 h serial for 1,224 pairs at frozen mean pair times [X from 04 §E5]; about 40 min with 6 workers |
| E6 | about 0.5 h |

---

## 5. E0 — Reproduction gate

**Question.** Do the rebuilt environments reproduce the frozen native outputs and checkpoint evidence bit for bit? E0 answers no reviewer point directly. It protects every claim that re-extracts features (E1, E5).

**Executed before the freeze; result.** E0 ran on 2026-12-01 (PyRadiomics controller 15:04:39–15:12:42 UTC; MIRP controller 15:04:39–15:23:56 UTC) with the frozen harness from a checkout byte-identical to the frozen tree. **All 144 slots passed every criterion below**; the frozen aggregate was rebuilt byte for byte in the rebuilt environments, and the frozen tree, the private inputs and the checkout were unchanged afterwards. PyRadiomics ran in `ENV_PYR` (Python 3.10.11) and MIRP in `ENV_MIRP_B` (Python 3.13.5); both passed the frozen preflight unchanged.

**Units and denominator.**
- **Slots:** the 144 frozen coverage slots: 24 crops × 3 workflows × 2 engines, 72 per engine. Each slot is one direct-versus-observed pair, run in coverage mode (no warm-up).
- **Plan, inputs and configurations:** exactly the frozen `coverage_plan.json`.
- **Constructed tasks:** the restoration tasks run on the first slot of each source, as frozen.

**Inputs.** The 48 crops (Appendix C.2) through a **new** private manifest `REVPRIV/E0/cropped_inputs.json`. The frozen manifest holds absolute paths and is bound by hash, so it is not edited.

**Environments.**
- PyRadiomics: `ENV_PYR`.
- MIRP: `ENV_MIRP_B` (Section 1.3).

**Endpoint.** Number of slots out of 144, and out of 72 per engine, in which **every** compared field is identical to the frozen ledger record.

**Compared fields (exact equality):**
- `completed`;
- `native_values_unchanged`;
- `baseline_values` and `observed_values` (count, nonfinite count, SHA-256);
- `comparison_details`;
- `report.status`;
- `report.feature_values` (PyRadiomics);
- `report.feature_tables` (MIRP: rows, columns, SHA-256);
- `report.source`;
- `report.declarations` (canonical JSON);
- `report.checker.source_sha256`;
- for every checkpoint, all fields except durations;
- `constructed_tasks`.

**Not compared:**
- durations (`elapsed_seconds`, worker wall time);
- memory fields;
- interpreter version strings.

**Decision rule (gate):**
- An engine passes E0 if and only if 72/72 of its slots are identical.
- PyRadiomics failure in `ENV_PYR` (which matches the frozen inventory exactly) stops all PyRadiomics arms of E1 and E5 pending a recorded investigation.
- MIRP failure triggers route B (Section 1.3).

**Negative result.** Fewer than 72/72 identical slots for an engine is reported with the mismatching fields per slot. The engine's dependent arms then follow the route rule.

**Reporting (either way):** "A revision-stage re-execution reproduced the frozen native outputs and checkpoint evidence bit for bit in n/144 slots (PyRadiomics n/72 in Python 3.10.11; MIRP n/72 in Python 3.13.x); it introduces no new scientific claim."

**Output.** ESM table **T-E0.1**: slots identical, by engine × collection × workflow; environments; mismatches by field (none).

### 5.1 E0b — Realised native feature vectors (after the freeze)

**Why.** The frozen ledgers, and therefore E0, keep only digests of the native outputs [02 §3.4]. E1, E2b, E2c and E5 need the realised values to compute between-source spreads.

**Slots.** The same 144 frozen coverage slots, in coverage mode, under the **revision harness** (Section 1.4), which retains the full native feature vectors in `REVPRIV` and their SHA-256 in the public ledger.

**Gate.** Every slot must reproduce its frozen native-output digest and every frozen checkpoint state exactly, as in E0. A slot that fails is reported and its values are not used as a spread unit; it is not replaced.

**Use.** Wherever this protocol says "from E0" for a spread or reference value, the values come from E0b.

**Reporting.** Reported in T-E0.1 as a second row: "revision harness, n/144 slots reproduced".

---

## 6. E1 — Feature instability under unresolved states (R3.1; also R3.9, R3.13, R3.14, R1.3, R3.6)

**Question.** When RadAccord abstains (indeterminate or unavailable), how much can each native feature differ across the inputs that the declared operation admits, relative to how much that feature varies between sources? The answer turns the decision rule from procedural into empirical.

**Interpretive guardrail.** E1 measures the numerical consequence of abstentions. It never turns an unresolved state into an accepted one; RadAccord's statuses are unchanged.

### 6.1 Units and denominators

**Primary native units: the 56 unresolved frozen coverage slots** (Appendix B.1) [03 §4–5]:

| Group | Engine | Slots | State | Mechanism stratum |
|---|---|---|---|---|
| Heart linear 1.5 mm | PyRadiomics | 12 | U | M1 NN mask ties (crop-invariant 9, crop-dependent 3) |
| Heart cubic 2 mm | PyRadiomics | 12 | U | M1 (crop-invariant 10, crop-dependent 2) |
| Lung linear 1.5 mm | PyRadiomics | 4 | U | M1 (crop-invariant 3, crop-dependent 1) |
| Lung cubic 2 mm | PyRadiomics | 5 | U | M1 (crop-invariant 1, crop-dependent 4) |
| Heart linear 1.5 mm | MIRP | 11 | I | M3 float32 storage ties (exact midpoints, M3a, and straddles, M3b) |
| Heart cubic 2 mm | MIRP | 12 | I | M3 (M3b) |

- **Crop-dependent** means bbox(L) ≠ bbox(U): 10 of the 33 PyRadiomics slots [03 §5.4].
- The stratum is recomputed in E1. Any disagreement with [03] is reported, and the recomputed stratum is used.

**Secondary units: the 11 indeterminate anatomical-challenge valid controls.**
- These are Spleen CT resampled by SimpleITK with nearest-neighbour ties along z [03 §8]:
  - spleen_16 at 0.8, 1 and 2 mm;
  - spleen_27, spleen_45, spleen_49 and spleen_52 at 1 and 2 mm.
- **"Extraction applies"** to a control if and only if all of the following hold. Otherwise the control is recorded as `not_applicable` with its reason and stays in the denominator.
  1. **Regeneration gate.** The challenge candidate is regenerated in `ENV_ORACLE` with the frozen producer `scripts/run_sampling_study.py::resample` on the frozen working crop (ROI bounding box + 6 source voxels). The regenerated candidate must reproduce:
     - the recorded `candidate_roi_voxels` exactly;
     - the recorded candidate ROI mean and population variance within 1e-9 relative (`cases.jsonl`, `voxel_statistics.candidate`).
  2. **Witness gate.** `challenge_bounds.py` calls the frozen `software/sampling_contracts.py` helpers (`_sample`, `_boundary_options`) unchanged. It must reproduce the recorded `ambiguous_roi_voxels` exactly, with 0 nominal mismatch.
  3. **Valid ROIs.** L and U are both non-empty and pass each engine's native ROI validity check.

**Spread (reference) units:**
- **Native groups:** the realised (observed-arm) native values of the **12 sources** of the same collection × engine × workflow, taken from E0. This includes the satisfied sources of the group, for example la_023 in MIRP Heart linear and the 8 or 7 satisfied Lung PyRadiomics sources.
- **Anatomical arm:** the realised candidates of **all 41 Spleen volumes** on the same grid (0.8, 1 or 2 mm), regenerated and gated as above.
  - If fewer than 30 of 41 candidates pass the gate for a grid, that grid's anatomical results are reported as "spread gate failed" and not analysed.

**Negative controls:** the 40 satisfied resampled frozen slots (PyRadiomics Lung 15; MIRP 25).
- Recomputation must give L = U and no ambiguous intensity.
- One extraction per slot on M = L must reproduce the frozen digest, so the width is exactly 0.

**Positive controls:** a one-voxel, 6-connected erosion and dilation of the realised mask on the feature-input grid of every primary and secondary unit. These give the reference scale "one boundary voxel".

### 6.2 Construction of the admissible alternatives

**Reference code.** Use `analyse()` (Appendix A, verbatim) together with the frozen helpers it calls, on the retained source and the stored pre-execution declaration:
- `loaded_input` for PyRadiomics;
- `original_feature_input` for MIRP.

**Gate.** Recomputed `ambiguous_roi_voxels` and `ambiguous_intensity_voxels` must equal the frozen ledger values in **every** slot, as they did in [03 §1.3] (72/72). The source frame hashes and the re-derived declaration must also equal the recorded ones. A slot that fails the gate is reported as `not_evaluable: bounds gate` and is not replaced.

**Masks.** With A = `(lower != upper) | ar` (`numerics.py` line 365):
- `L = nominal_roi & ~A` (definitely inside);
- `U = nominal_roi | A` (possibly inside);
- `M_nom` = nominal binary64 reference membership;
- `M_obs` = realised native mask.

Check: L ⊆ M_obs ⊆ U must hold. Arrays are XYZ; they are transposed (2,1,0) for SimpleITK and MIRP objects.

**Intensities.**
- At voxels with `amb_int`, the admissible stored values are `lo` and `hi` from `_image_interval`, including the both-side widening at faces.
- `I_lo` sets every ambiguous voxel to `lo`; `I_hi` sets every one to `hi`.
- `I_nom` is the nominal stored value; `I_obs` is the realised value.

**Random admissible draws.** K = **20** per slot. Each ambiguous voxel independently takes either membership (p = 0.5) and, where intensity-ambiguous, either `lo` or `hi` (p = 0.5).
- Generator: `numpy.random.default_rng(seed)`.
- Seed: `int.from_bytes(sha256(f"radaccord-revision-2026-12|E1|{slot_id}|{k}".encode()).digest()[:8], "little")`.

**Alternative sets per unit:**

| Engine / arm | Primary pair (defines the endpoint) | Full admissible set (secondary range) |
|---|---|---|
| PyRadiomics native | (I_obs, L) vs (I_obs, U) | (I_obs, M_obs), (I_obs, M_nom), (I_obs, L), (I_obs, U), (I_lo, M_obs), (I_hi, M_obs) where intensity-ambiguous voxels lie inside bbox(U), and 20 random joint draws |
| MIRP native | (I_lo, M_obs) vs (I_hi, M_obs) | I_obs, I_nom, I_lo, I_hi, and 20 random images, all with M_obs |
| Anatomical (both engines) | (I_cand, L) vs (I_cand, U) | (I_cand, M_realised), (I_cand, M_nom), L, U, and 20 random masks |

Positive controls (erosion and dilation of M_obs) are extracted in addition and kept separate.

### 6.3 Native extraction on the alternatives

**PyRadiomics, primary route (environment `ENV_PYR`):**
1. Call `radiomics.imageoperations.resampleImage(image, mask, resampledPixelSpacing=[t]*3, interpolator=…, padDistance=5, label=1)` on the retained crop. This is the call made inside `loadImage`.
2. **Gate:** the frame hashes of the result must equal the recorded `loaded_input.observed` hashes.
3. Extract with `RadiomicsFeatureExtractor` using the workflow's frozen configuration **without** `interpolator`/`resampledPixelSpacing`, on (resampled image, alternative mask).
4. **Gate:** the (I_obs, M_obs) run must reproduce the frozen feature digest. PyRadiomics then recomputes its own bounding box and crop for each alternative, so crop dependence is included natively.

**PyRadiomics, fallback route.** Used only for a slot whose primary gate fails, and decided before any alternative of that slot is extracted. Substitute the alternative mask at the `loadImage` return inside the workflow's own configuration. The gate is the same.

**MIRP (`ENV_MIRP_B`).** Use the frozen instance-level dispatch-hook pattern (`tests/test_mirp.py`, `test_dispatch_observer_detects_input_fault_hidden_by_clean_export`):
- wrap `workflow._compute_radiomics_features(image, mask)`;
- deep-copy the image;
- set the ambiguous voxels to the alternative values;
- delegate to the native function.

**Gate:** the identity substitution must reproduce the frozen table SHA-256 and values digest.

**Anatomical arm:**
- The candidate and masks are written as NIfTI to `REVPRIV` (image float64, masks uint8). Re-read arrays must be equal.
- Extraction uses the frozen identity CT configurations: PyRadiomics `identity_ct` (binWidth 25) and MIRP `identity` (fixed bin number 32, modality CT), label 1.

### 6.4 Endpoints

For feature *f*, unit *s* and group *g*:

- **Primary width:** W_fs = |f(U) − f(L)|. For MIRP, W_fs = |f(I_hi) − f(I_lo)|.
- **Spread:** IQR_fg = Q3 − Q1 of the realised values over the group's spread units, using `numpy.percentile(method="linear")`.
- **Primary criterion:** a feature is **reuse-safe in unit *s*** if W_fs < 0.10 × IQR_fg (strict). It is **reuse-safe under a mechanism stratum** if it is reuse-safe in **every** unit of that stratum.
- **Primary summary:** for each mechanism stratum, the fraction of features that are reuse-safe:
  - **(a) float32 storage ties:** the 23 MIRP slots, with linear and cubic also shown separately;
  - **(b) NN mask ties:** the 33 PyRadiomics slots; the anatomical arm is reported separately by engine;
  - **(c) crop dependence:** the 10 crop-dependent PyRadiomics slots, against the 23 crop-invariant slots.

  Each is reported overall and per collection × engine × workflow, and by feature family:
  - PyRadiomics: shape, firstorder, glcm, glrlm, glszm, gldm, ngtdm;
  - MIRP: the 11 prefixes in Section 1.5.
- **Co-primary agreement:** ICC(2,1) is two-way random effects, absolute agreement, single measurement (Shrout–Fleiss ICC(2,1) = McGraw–Wong ICC(A,1)), with its 95 % CI.
  - **Computed between:** the L-based and U-based values (MIRP: I_lo and I_hi) across the unresolved sources of a group.
  - **Software:** `pingouin.intraclass_corr`, type `ICC2`, in `ENV_TOOLS`.
  - **Banding:** by the point estimate, following Koo & Li 2016 (doi 10.1016/j.jcm.2016.02.012): < 0.50 poor; 0.50 to < 0.75 moderate; 0.75 to 0.90 good; > 0.90 excellent. The band of the CI lower bound is reported alongside.
  - **Where computed:** only for groups with ≥ 10 unresolved sources. These are PyRadiomics Heart linear and cubic (12 each) and MIRP Heart linear (11) and cubic (12).
  - **Not estimable:** for Lung PyRadiomics groups (4 and 5 sources) and for the anatomical arm (≤ 5 per grid), the ICC is reported as "not estimable (n < 10)", as it is for features with zero between-source variance.
- **Secondary endpoints:**
  - thresholds 0.01, 0.05 and 0.25 × IQR;
  - the full-set range (max − min over the full admissible set), divided by IQR;
  - relative width W/|f| (unavailable when f = 0);
  - P_s, the fraction of features with W > 0.10 × IQR in unit *s*;
  - Spearman ρ between the source rankings under all-L (or I_lo) and all-U (or I_hi);
  - would-be feature-input coverage under the L, nominal and U crops (PyRadiomics);
  - positive-control widths (erosion and dilation) divided by IQR.
- **Special cases:**
  - Zero IQR: the feature is excluded from the fraction's denominator and listed with its widths; any non-zero width is flagged.
  - A nonfinite value under any alternative, where the realised value is finite: the feature is counted as **not** reuse-safe and listed.
  - A nonfinite realised value: the feature is excluded and listed.

### 6.5 Hypotheses stated before execution

Hypotheses H1 and H2 are informed by previews [03 §11] that are disclosed in Section 3.

- **H1 (M3, MIRP):** 100 % of MIRP features are reuse-safe; every fixed-bin-number-discretised feature has W = 0 exactly; raw-intensity features change by amounts of the order of 1e-7 units.
- **H2 (M1, PyRadiomics, Heart):** fewer than 100 % of features are reuse-safe, with shape and size-dependent features most affected. `VoxelVolume` is known in advance (Section 3, item 5).
- **H3 (crop dependence):** crop dependence changes feature-input coverage under some admissible resolutions. Feature widths in crop-dependent slots are not systematically larger than in crop-invariant slots. This is descriptive and is not tested.
- **H4 (anatomical, M1 along z):** no directional prediction.

### 6.6 Decision rule produced (output for R3.1)

For each mechanism × engine × collection × workflow, the result is written with the fixed template:

> "Under [mechanism], [k]/[n] features ([x] %) varied by less than 10 % of the between-source interquartile range across all admissible alternatives in all [m] unresolved slots; [families] contained features that did not."

**Empirical rule wording:**
- A mechanism whose features are 100 % reuse-safe is described as "empirically inconsequential at between-source scale in this evaluation".
- Otherwise, the non-reuse-safe families are named, and users are advised to report the admissible interval or choose a tie-free grid.

The status semantics are not changed.

### 6.7 Negative results and reporting either way

- **If H1 fails** (any MIRP feature not reuse-safe), this is reported as "float32 storage abstentions can be consequential", and a storage-aware tolerance is not described as harmless.
- **If 100 % of PyRadiomics features are reuse-safe under M1**, this is reported as "nearest-neighbour tie abstentions were conservative for these features at between-source scale".
- Any gate failure is reported with the slots affected. The same tables are produced whatever the outcome.

### 6.8 Outputs

| ID | Placement (proposed) | Content |
|---|---|---|
| **T-E1.1** | Main text | Per stratum × engine × collection × workflow: units, features evaluated, reuse-safe n (%), median and maximum over features of max-over-units W/IQR, ICC band counts (or "not estimable") |
| **F-E1** | Main text | W/IQR per feature (log scale; zero widths at a marked floor) by family and stratum, with the 0.10 line and the erosion/dilation reference distribution |
| **T-E1.2** | ESM | Per feature: W/IQR per unit (max, median), ICC with 95 % CI and band, reuse-safe flags at 0.01/0.05/0.10/0.25, full-set range/IQR |
| **T-E1.3** | ESM | Per unit: recomputed versus recorded ambiguity counts, stratum, P_s, would-be coverage under the L, nominal and U crops |
| **T-E1.4** | ESM | Negative and positive controls |

---

## 7. E2 — Coverage extension (R3.5, R1.1; also R3.6, R3.13, R3.11)

**Rationale for R1.1.** E2 extends coverage. It does **not** reconstruct why Heart and Lung were chosen. The only documented reason is that they were previously unused [02 §3.8; 04 §E2], and the author states the actual reason in the response.

**Common elements:**
- **Workflows and configurations:** the frozen ones (`coverage_plan.json`): identity, linear 1.5 mm and cubic 2 mm. PyRadiomics uses binCount 32 (MR) or binWidth 25 (CT); MIRP uses fixed bin number 32. Original image, all default 3D families.
- **Pairs:** one direct-versus-observed pair per slot, in coverage mode.
- **Endpoints, as frozen:**
  - completion;
  - exact preservation;
  - pair-level S/V/I/U;
  - checkpoint states;
  - coverage obligations (satisfied/violated/indeterminate);
  - reuse obligations (blocked/requires_reextraction/field absent);
  - peak memory.
- **Not pooled.** E2 results are never pooled with the frozen 24-source results, and never pooled across E2 arms or collections.

### 7.1 E2-P — Prospective state prediction (computed before any E2 extraction)

For every planned E2 slot (E2a–E2e), the steps are:
1. Build the retained source exactly as the harness will.
2. Derive the declarations with the frozen adapters (`declare_pyradiomics`; `declare_mirp` through MIRP's import path).
3. Run `analyse()` for every declared checkpoint grid.

**Predicted checkpoint state:**
- `indeterminate` if source-only ambiguous ROI or intensity voxels are > 0 on that grid; otherwise `satisfied`.
- PyRadiomics `feature_input:original` is `unavailable` if the `loaded_input` ambiguous ROI count is > 0 (blanket rule, `pyradiomics.py` lines 181–182).

**Predicted pair state:** U > I > S. Violated is never predicted.

**Commit before extraction.** The prediction file (`results/revision_2026_12/E2P/predictions.json`) is hashed and committed locally before the first E2 worker starts.

**Endpoint:** agreement of predicted and observed pair states (n/N), with confusion matrices by arm × engine × workflow.

**Secondary:** the arithmetic tie-plane rule for PyRadiomics [03 §5.2] (ties if and only if target/source spacing = P/Q in lowest terms with P even and Q odd), checked against the full prediction.

**Negative result.** Any disagreement is reported per slot with its checkpoint evidence. A predicted S / observed I disagreement can arise from the candidate-dependent criterion (`compatible & ~stable`), which source-only prediction cannot see; it is reported as such. Any observed V is reported individually as a sampling violation with retained evidence.

### 7.2 E2a — Full-volume identity: crop versus full equality

- **Units:** 24 frozen sources × 2 engines × identity = **48 slots**. Full released volumes; source SHA-256 in Appendix C.3 (verified against the crop receipt, 24/24).
- **Memory rule (pre-specified; Appendix B.4):**
  - **Prediction:** predicted peak = engine-and-workflow slope × source megavoxels. The slopes come from the scoping probes [04 App. A]:
    - PyRadiomics identity: 47.587 MiB/Mvox (584.75 MiB at 12.288 Mvox);
    - MIRP identity: 173.901 MiB/Mvox (2,136.9 MiB);
    - resampled workflows use the cubic slopes: PyRadiomics 97.664 and MIRP 212.630 MiB/Mvox.
  - **Attempt rule:** a slot is attempted if and only if its predicted peak is ≤ **12,288 MiB**. Otherwise it is recorded as `not_attempted: predicted to exceed host memory`.
  - **Runtime cap:** a worker whose working set exceeds 12,288 MiB is terminated and recorded as `failed: memory cap`.
  - **Consequence for E2a:** 4 MIRP Lung identity slots are not attempted (lung_074, lung_020, lung_025, lung_073), so **44 slots are attempted**.
- **Primary endpoint:** exact equality of every feature, crop versus full volume, in each completed slot:
  - PyRadiomics: 107 values;
  - MIRP: the feature columns of Section 1.5;
  - equality is bitwise, with identical NaN positions.
- **Prediction:** equality in every completed slot. For identity, the feature computation sees the same ROI voxels and, given the 10-mm context, the same neighbourhoods. MIRP local-intensity (`loc_`) features are the most context-sensitive.
- **Secondary endpoints:**
  - completion and preservation;
  - full-volume states and their paired agreement with the crop states;
  - peak memory;
  - single-run durations (descriptive; flagged if on battery).
- **Negative result.** Any non-equal feature is a finding. It is reported with the feature, its magnitude and its family; the data are not changed. Unit la_014 × PyRadiomics is flagged (Section 3, item 1).

### 7.3 E2b — Full-volume resampled extraction, Heart

- **Units:** 12 Heart sources × 2 engines × {linear 1.5 mm, cubic 2 mm} = **48 slots**, all attempted. The largest predicted peak is 2,831 MiB (MIRP resampled, 13.312 Mvox). Serial; timeout 1,800 s.
- **Expectation stated in advance.** Crop and full-volume grids are misaligned for 24/24 sources in both engines (median 0.51–0.84 mm) [04 §5.3]. Equality is therefore **not** expected.
- **Endpoints:**
  - completion, preservation and states, versus the crop slots of the same source;
  - |f_full − f_crop| / IQR_f, with IQR over the 12 Heart crop sources from E0, reported descriptively next to the analytic per-axis grid offset of each slot;
  - support-face ambiguous intensity voxels (M4).
- **Prediction for M4.** The PyRadiomics cubic support-face ambiguity (M4), produced by the resampling pad reaching the 10-mm crop face [03 §5.5], is **absent** at full volume.

### 7.4 E2c — Lung resampled extraction: context series and full volume

- **Context series:** 12 Lung sources × 2 engines × {linear, cubic} × contexts **{30 mm, 60 mm} = 96 new slots**.
  - The 10-mm context is the E0 re-extraction of the frozen crops (48 slots), reused and not re-run.
  - New crops use the frozen procedure (`scripts/prepare_clinical_crops.py`, SHA-256 `58316ab3…`) with only `context_mm` changed. They are verified exactly as frozen: exact decoded values and dtype, all label-1 voxels retained, corner error ≤ 0.0001 mm.
  - A private crop receipt and manifest are written to `REVPRIV/E2c`, and a path-free receipt to `results/revision_2026_12/E2c`.
- **Full volume:** 12 × 2 × {linear, cubic} = 48 slots, under the memory rule:
  - PyRadiomics: 22 attempted (lung_073 not attempted, 2 slots);
  - MIRP: 6 attempted (lung_037, lung_038, lung_078; the other 9 sources × 2 not attempted).
  - In total **28 of 48 attempted** (Appendix B.4).
- **Endpoints:**
  - states and coverage obligations by context (10/30/60 mm and full);
  - feature differences relative to 10 mm and to full volume, as |Δf|/IQR (IQR over the 12 Lung crop sources from E0);
  - support-face ambiguity by context;
  - peak memory.
- **Predictions:**
  - M4 support-face ambiguity is absent at ≥ 30 mm;
  - the coverage losses of PyRadiomics resampling (12 at 10 mm) are an ROI-boundary phenomenon of nearest-neighbour downsampling and the zero-pad crop [03 §6], so they are not removed by a larger context. This is descriptive and not tested.

### 7.5 E2d — Never-used extension cohort

- **Units:** the 8 Heart (selection ranks 13–20) and 51 Lung (ranks 13–63) training pairs never used by this project, in the frozen hash order of `selection_order.json` (Appendix B.2).
  - 59 sources × 3 workflows × 2 engines = **354 slots**.
  - No new selection decision is made.
- **Preparation and eligibility:**
  - Frozen eligibility rules (`protocol/new_cohort_selection.md`), assessed without RadAccord.
  - Frozen 10-mm crop procedure and verification.
  - Ineligible sources stay in the denominator with their reason codes.
- **Endpoints: coverage endpoints only**, in the Table 3 format (by collection × engine × workflow), plus checkpoint, coverage and reuse obligations in the format of ESM Table A1, plus the E2-P score.
- **Feature values.** Only digests are kept, as frozen, and no feature value is analysed.
- **Flag:** la_005 (Section 3, item 2).

### 7.6 E2e — Multi-label ROIs

**Hippocampus (development-exposed; labelled as such in every output).**
- **Pool:** the 245 training pairs that were never natively extracted. The 15 excluded volumes are hippocampus_155, 169, 172, 193, 224, 238, 244, 248, 287, 288, 332 and 393 (calibration, `native_study_plan.json`), and 001, 003 and 004 (native subset, `native_feature_plan.json`).
- **Selection:** the first 24 by SHA-256 of `RadAccord-revision-2026-12-multilabel-v1|Task04_Hippocampus|BASENAME`, ascending, ties broken by basename. This was computed once on 2026-12-01; the list and file hashes are in Appendix C.5.
- **Disclosure:** all 260 volumes entered the anatomical challenge as a positive-label union, so this is not a held-out evaluation.
- **ROI definitions:** label 1 ("Anterior") and label 2 ("Posterior"), each as a separate binary ROI (`dataset.json`, `5ad98d4c…`).
- **Extent:** full released subvolumes, with no crop.
- **Units:** 24 × 2 labels × 3 workflows × 2 engines = **288 slots**.
- **Eligibility per label:** ≥ 8 voxels and bounding-box extent ≥ 2 on each axis.
- **Implementation of label selection:**
  - PyRadiomics receives `label=2` natively.
  - For MIRP, the harness builds the binary `BaseMask` from `mask == label`, as the frozen harness does for label 1. MIRP's own label handling is therefore not exercised, which is stated as a limitation.
- **Prediction in advance.** The source spacing is 1 mm, so PyRadiomics 2-mm resampling places every sample on a tie, and near-universal U is expected for PyRadiomics cubic [04 §5.2]. E2-P computes the exact predictions.

**Task05_Prostate (never used by this project).**
- **Source:** the MSD AWS mirror listed in MONAI commit `20df602` (`https://msd-for-monai.s3-us-west-2.amazonaws.com/Task05_Prostate.tar`).
- **Checksum handling:**
  - The full-archive MD5 must equal `35138f08b1efaef89d7424d2bcc928db`. On a mismatch, stop; there is no silent retry from another mirror. Any second attempt is a recorded deviation.
  - Retain a locally computed SHA-256 and the byte size. During scoping, a HEAD request to the eu-west-2 mirror reported 239,839,232 B [04 §4]; this is informational only, and the MD5 is binding.
  - Record the response headers (Content-Length, Last-Modified, ETag) and the access time (UTC).
  - No personal data are sent in the request.
- **Extraction safety:**
  - Validate tar members before extraction: regular files and directories only; no absolute paths, no `..`, no links; no `extractall`. This is the frozen safe-extraction policy.
  - Extract into a new empty folder under `REVPRIV`.
  - Treat the content as untrusted data.
- **Inventory:** hash `dataset.json` and every training image and label before any voxel data are read.
- **Units:** all training pairs listed in the downloaded `dataset.json`. Their number is read from that file; the Decathlon description reports 48 studies in total (arXiv:1902.09063).
  - Slots: training pairs × labels {1, 2} × 3 workflows × 2 engines.
  - Label names are recorded from `dataset.json`; label values 1 and 2 are used whatever their names.
- **Channel:** T2, the channel whose `dataset.json` modality is "T2".
  - Extracted with nibabel into a 3D NIfTI with unit scaling and the same spatial affine.
  - Verified by re-reading: exact decoded values and dtype, corner error ≤ 0.0001 mm.
  - This is a declared channel-selection step outside the frozen scalar-3D eligibility, which is then applied to the extracted 3D image.
- **Extent:** full volume, no crop.
- **Endpoints:** as Hippocampus.

### 7.7 Outputs

| ID | Content |
|---|---|
| **T-E2.1** (ESM) | E2a: per collection × engine, attempted/planned, completed, preserved, crop-versus-full equality n/completed, full-volume S/V/I/U, not-attempted slots |
| **T-E2.2** (ESM) | E2b/E2c: per collection × engine × workflow × extent, states, coverage obligations, M4 voxels, median and maximum \|Δf\|/IQR, grid offset |
| **T-E2.3** (main or ESM) | E2d in the Table 3 format (Heart 8, Lung 51 separately) plus obligations |
| **T-E2.4** (ESM) | E2e per collection × label × engine × workflow in the Table 3 format |
| **T-E2.5** (main text, compact) | E2-P agreement and confusion |
| **F-E2** (optional) | States by extent and collection, with patterns and not colour alone |

---

## 8. E3 — Third-party producers (R3.4; also R3.2, R3.3)

**Question.** Do faults arising from common misuse of unmodified third-party libraries get detected, abstained on or missed by RadAccord, compared with paired and source-aware geometry checks? The faults are produced by real library calls, but **the misuse is still constructed by the author**. This does not estimate spontaneous error prevalence.

### 8.1 Producers (unmodified libraries)

| Producer | Environment |
|---|---|
| SimpleITK 2.5.3 | `ENV_ORACLE` |
| nibabel 5.3.3, including `nibabel.processing` | `ENV_ORACLE` |
| scipy.ndimage 1.15.3 | `ENV_ORACLE` |
| MONAI 1.5.1, CPU | `ENV_TOOLS` |
| TorchIO 1.2.1 | `ENV_TORCHIO`, created as a new venv with system site packages. If installation or import fails, the TorchIO arm is reported as "not executed (installation)". |

Every producer is given the target grid **explicitly**. The declaration is fixed from the intended operation, never from the candidate.

### 8.2 Fault classes and controls

Each fault has a correct-usage control from the same producer.

| ID | Operation context | Fault | Control | Producers |
|---|---|---|---|---|
| F1 | Resampling to an explicit isotropic 1.5-mm, origin-aligned grid (size floor((n−1)s/1.5)+1, origin and direction retained); image linear | Mask resampled **linearly**, then thresholded at ≥ 0.5 | Mask resampled by nearest neighbour | SimpleITK; nibabel.processing; scipy.ndimage; MONAI; TorchIO |
| F2 | Identity round trip | Spacing, origin and direction lost in a NumPy round trip, for image and mask alike (`GetImageFromArray` without `CopyInformation`; `Nifti1Image(array, eye(4))`; a TorchIO image from a tensor without an affine) | Geometry copied | SimpleITK; nibabel; TorchIO |
| F3 | Identity conversion from SimpleITK to nibabel | Affine built from the SimpleITK origin and direction without the LPS→RAS flip of x and y | Correct flip | SimpleITK + nibabel |
| F4 | Identity round trip | sform updated (+5 mm in x, code 2) while the qform (code 1) is left unchanged | Both forms consistent | nibabel |
| F5 | Crop to the ROI bounding box + 3 voxels | Origin written from index lo − 1 (off by one) | Correct origin | SimpleITK; nibabel |
| F6 | Identity pairing | Mask of another subject with identical shape and affine | Own mask | file I/O (SimpleITK) |

### 8.3 Units

- **F1–F5 sources:** the 24 frozen crops.
- **F6 sources:** the full volumes of the 12 frozen Heart sources. The partner is the next frozen-selected source in the same identical-geometry group, cyclically (Appendix B.5); 11 are constructible and la_029 is `not_constructible`. No two Lung volumes share geometry, so all 12 Lung F6 slots are `not_constructible`.
- **Planned units:** F1 240 + F2 144 + F3 48 + F4 48 + F5 96 + F6 24 = **600**, before units that are not constructible or not declarable.

### 8.4 Calibration before clinical units

- **Phantoms:** 5 generated phantoms from `software/physical_contracts.phantom`. Seeds 33000–33004 are new; development seeds 30000–30011 and reserved seeds 31000–31031 are not reused.
- **Declarability:** a producer × operation is **declarable** if and only if RadAccord's standalone check returns satisfied, or indeterminate with 0 violating voxels, for the correct-usage control on all 5 phantoms.
- **Not declarable:** the producer × operation is excluded from the clinical units and reported as "not declarable". Tolerances are never changed.
- **Correcting a misdeclaration:** correcting a misdeclared convention (for example, the boundary mode) is allowed only if it cites the producer's documented semantics. It must be recorded with before/after hashes and completed before any clinical E3 unit runs.

### 8.5 Comparators

| ID | Comparator |
|---|---|
| C1 | Paired image–mask QA: shape, physical geometry within 0.0001 mm, finiteness, non-empty ROI |
| C2 | Source-aware geometry: expected candidate shape and physical geometry from the source and the declared operation; no voxel values |
| C3 | RadAccord standalone: `radaccord.numerics.verify_native_operation` / `operators.verify_operation` on files decoded by RadAccord's readers, which reject conflicting qform/sform |
| C4 | RadAccord native wrapper (`audit_pyradiomics`, identity) given the faulty files. It treats them as the source, so upstream faults are **not observable by construction**. This is reported separately and never counted as a miss. |

### 8.6 Endpoints

- **Activity:** a fault is active if its output differs from the same producer's control output in any decoded array element, or by more than 0.0001 mm in physical geometry, computed independently with NumPy and nibabel.
- **Primary:** per producer × fault class × comparator, among active faults, the counts **detected** (violated), **abstained** (indeterminate, unavailable or reader refusal) and **missed** (satisfied).
- **Controls:** satisfied / abstained / false alarm.
- **Additional record:** the affine that SimpleITK and nibabel each decode for F4.

**Expected pattern (stated in advance):**

| Fault | C1 and C2 | C3 |
|---|---|---|
| F1 | miss | detect |
| F2 | C1 misses; C2 detects | detect |
| F3 | C1 misses; C2 detects | detect |
| F4 | depends on the decoder | abstain |
| F5 | C1 misses; C2 detects | detect |
| F6 | miss | detect |

**Negative result.** Each of the following is reported individually:
- an active fault missed by C3 in a declarable producer;
- a false alarm by C3 on a control;
- a producer that is not declarable.

### 8.7 Outputs

| ID | Content |
|---|---|
| **T-E3.1** (ESM) | Calibration and declarability per producer × operation |
| **T-E3.2** (main text, compact; ESM, full) | Detection matrix |
| **T-E3.3** (ESM) | Controls and F4 decoder table |

---

## 9. E4 — Timing at scale (R1.4, R3.7, R3.10, R3.11)

### 9.1 Design

**Units:**
- All 24 frozen crops × 2 engines × {identity, linear 1.5 mm, cubic 2 mm}.
- R = **2** measured pairs per cell: one AB and one BA. The frozen `validate_plan` requires an even R ≥ 2.
- Each measured pair runs in its own fresh subprocess, preceded by one reverse-order warm-up pair in the same subprocess.
- That gives **288 measured + 288 warm-up pairs**, with a 300 s timeout and one native thread.
- Timer scope as frozen: loading, copying and serialisation are excluded; construction, execution, checking and report construction are included.
- Exact preservation is checked on warm-up and measured pairs.

**Session rules:**
- **Order:** one controller per engine, run serially (PyRadiomics, then MIRP). The slot order within each controller is the frozen harness's deterministic `planned_slots()`.
- **Exclusive host:** E4 runs alone. No other experiment, test, download, document rendering or update runs at the same time.
- **Power:**
  - Before every worker launch, `GetSystemPowerStatus` must report AC-line online. **On battery, the controller refuses to launch.** It waits in 30-s steps until AC is restored, then waits a further 120 s, and records the wait.
  - AC state, battery percentage and the active power scheme are recorded before and after every worker.
  - A pair whose post-worker check shows battery is flagged `power_compromised`. It is included in the primary analysis and excluded in a sensitivity analysis.
- **Background load:** the idle fraction over the 5 s before launch is recorded. If it is below 80 %, the controller waits in 10-s steps for up to 120 s, then launches anyway and flags the pair.
- **Host record:** the host inventory is recorded as frozen: CPU, RAM, OS build, timer `time.perf_counter`, memory via `PeakWorkingSetSize`.

**Throughput (E4c):**
- **Batches:** separate audited-only and native-only batches of 48 jobs each (24 sources × 2 engines × cubic 2 mm), each job in a fresh subprocess.
- **Worker pools:** W ∈ {1, 2, 4, 8, 12}.
- **Order:** two passes, W ascending and then descending.
- **Rules:** the same AC and quiet rules as above.

### 9.2 Endpoints and analysis

1. **Group summaries in the Table 4 format** (new table, 12 groups): native, audited, paired difference and paired log-ratio, as the median (range) of source-level medians, with quartiles. Times recorded in unresolved versus satisfied executions are shown descriptively within each engine × workflow.
2. **Mixed-effects model.**
   - **Response:** log(audited/native) per measured pair.
   - **Fixed effects:** the 12 groups (collection × engine × workflow).
   - **Random effects:** a random intercept for source, plus a variance component for source × engine × workflow.
   - **Fit:** REML in `statsmodels` 0.14.6 (`MixedLM.from_formula("log_ratio ~ 0 + C(group)", groups=source, re_formula="1", vc_formula={"cell": "0 + C(cell)"})`). The optimiser fallback order is `lbfgs`, then `powell`, then `nm`, with each switch recorded.
   - **Estimand:** exp(β_g), the geometric-mean audited/native ratio.
   - **95 % CI:** source-level cluster bootstrap, resampling sources within collection, B = 2,000, seed 20261201, percentile method. Non-converged refits are recorded and excluded. If more than 10 % fail, the Wald CI becomes primary and this is stated.
   - **Also reported:** Wald CIs and the variance components.
3. **Empirical scaling.**
   - **Model:** for each engine × workflow, OLS of log(source-median added seconds) on log(N_g), with a collection fixed effect. N_g is the total declared candidate-grid voxels over all verified checkpoints, read from the report.
   - **Separately:** the same model on log(N_r), the source ROI voxels.
   - **Joint model:** both, with the correlation between log N_g and log N_r reported.
   - **Slope CI:** source bootstrap (B = 2,000, seed 20261202), plus the t-based CI.
   - **Excluded sources:** those with non-positive median added time are excluded from log fits and counted.
   - **Interpretation rule:** a slope whose CI includes 1 is "consistent with linear cost"; a CI wholly above or below 1 is reported as a departure.
   - **Secondary, descriptive:** the single-run E2 full-volume durations are plotted alongside, never pooled.
4. **Theoretical complexity.** Time and memory are derived for each reference computation in `radaccord/operators.py` (`fe2ee695…`) and `radaccord/numerics.py` (`cf78a7ea…`), with line references. The derivation is in terms of:
   - source voxels N_s, grid voxels N_g and ROI voxels N_r;
   - interpolation support S (1, 8 or 64);
   - Gaussian taps K;
   - tie points T;
   - block size B = 131,072.

   The table in [04 §E4] is the starting point and is verified line by line. This is analysis, not measurement.
5. **1,000-case projections (planning arithmetic for this host, labelled [X]).**
   - **Serial:** 1,000 × the group median per-case added and audited time, with the range 1,000 × the minimum to the maximum of the source medians.
   - **Parallel:** serial time divided by the **measured** speedup S(W) = T(1)/T(W) from E4c.
   - **Memory-feasible W:** W_mem = floor(0.8 × 31.12 GiB / maximum observed per-job peak), capped at 12.
   - **Full volume:** full-volume Heart projections use the single-run E2a/E2b durations and are labelled as such.

**Negative results.** Each of the following is reported as found, with the same tables:
- a superlinear slope;
- poor parallel speedup;
- added time comparable to native time.

### 9.3 Outputs

| ID | Content |
|---|---|
| **T-E4.1** (main text) | Timing on 24 sources, 12 groups, in the Table 4 format |
| **T-E4.2** (ESM) | Mixed model: fixed effects, ratios with bootstrap and Wald CIs, variance components |
| **T-E4.3** (ESM) | Scaling slopes |
| **T-E4.4** (ESM) | Theoretical complexity |
| **T-E4.5** (main text or ESM) | 1,000-case projections |
| **T-E4.6** (ESM) | Throughput and memory |
| **F-E4** | (a) added time against N_g on log–log axes with fitted slopes; (b) speedup against W |

---

## 10. E5 — Standalone validation versus runtime interception (R3.2; also R3.12, R3.8)

**Question.** For faults that enter the argument of feature calculation while exports stay intact, what does a standalone check conclude, and what does interception conclude? Where can interception decide at all?

E3 is the complement: upstream file faults, where standalone checking is essential and interception is blind by design. Together, E3 and E5 answer R3.2.

### 10.1 Units

- 24 frozen crops × 2 engines × 3 workflows × (1 hook control + 7 perturbations) = **1,152 pairs**.
- Plus the PyRadiomics-only internal shape-crop fault: 24 × 3 = **72 pairs**.
- Each pair is direct versus observed. The **same** perturbation is applied in both arms, so preservation is still tested within the pair. The arrangement is the frozen dispatch-test design.

### 10.2 Injection points

**PyRadiomics.**
- A context manager patches `radiomics.imageoperations.getOriginalImage`, which sets a flag while the feature loop is iterating. It also patches `radiomics.imageoperations.cropToTumorMask`, which perturbs its outputs **only while that flag is set**. That is the feature-input crop at `featureextractor.py` line 329.
- `loadImage` and `computeShape` arguments are therefore intact. These are what the loaded-input and shape-dispatch checkpoints observe.
- **Internal shape-crop fault (P7):** a class-level wrapper of `RadiomicsFeatureExtractor.computeShape` sets a separate flag, so that only the internal crop at line 433 is perturbed. RadAccord does not observe that point.

**MIRP.**
- `StandardWorkflow.standard_extraction` is patched to install a wrapper on `workflow._compute_radiomics_features` that perturbs deep copies of `image` and `mask` before delegating.
- This is exactly the pattern of `tests/test_mirp.py` (SHA-256 `171365fe…`).
- The native export is untouched.

### 10.3 Perturbations (pre-specified)

All are applied to the feature-calculation arguments.

| ID | Perturbation |
|---|---|
| P0 | Hook control (identity). It must reproduce the frozen/E0 digests and states for every slot (gate). |
| P1a | Shared origin shift of +7 mm along physical x, image and mask together (geometry only; the magnitude of the frozen restoration fault) |
| P1b | One-voxel translation of the ROI array along the first spatial axis, relative to the image (clipped at the grid edge) |
| P2 | +2 decoded units to every image voxel |
| P3 | One-voxel erosion of the ROI (6-connectivity) |
| P4 | One-voxel dilation of the ROI (6-connectivity), clipped to the grid |
| P5 | Mask swapped for another source's mask. The partner is the next frozen rank within the collection, cyclically (Appendix B.3). The partner's mask is placed by aligning ROI bounding-box centres in index space and cropped or zero-padded to the current grid. An empty placed ROI is recorded as `not_constructible`. |
| P6 | Spacing changed in memory: × 1.10 along x for image and mask (arrays and origin unchanged) |
| P7 | PyRadiomics only: one-voxel erosion applied **only** inside the internal shape crop |

**Activity.** A perturbation is active if the perturbed argument differs from the unperturbed one in any array element or geometry field, determined independently. If the native extraction fails under a perturbation, the failure is recorded in both arms and stays in the denominator.

### 10.4 Check modes compared

| Mode | Definition |
|---|---|
| **SPV: standalone preprocessing validation** | PyRadiomics identity: standalone check of the input files against the retained source. PyRadiomics resampled: **externalised resampling** (`resampleImage` outside the extractor, saved, checked standalone with the PyRadiomics declaration; the features of the externalised route must equal the internal-route features as a gate). MIRP: standalone check of MIRP's native export after extraction. |
| **INT: interception** | The feature-input checkpoint: `feature_input:original` for PyRadiomics; `original_feature_input` for MIRP |

### 10.5 Endpoints

- **Primary:** per engine × workflow × perturbation, among active perturbations, the cross-tabulation of SPV and INT verdicts (S/V/I/U). In particular, the proportion detected only by interception (INT = V and SPV ≠ V), and the **decidability rate** of INT (V or S, against I or U).
- **Secondary:** feature impact per perturbation, as |f_pert − f_P0| / IQR_f. The IQR is over the 12 sources of the same group, from E0. Reported as the fraction of features > 0.10 IQR.
- **P7 endpoint:** the shape-dispatch checkpoint verdict, expected to be satisfied (not observable by design, R3.8), together with the shape-feature impact.

**Expected structure, stated in advance:**
- SPV is unaffected by construction.
- INT is V for active perturbations wherever the checkpoint is decidable.
- INT abstains (U) in the 33 PyRadiomics resampled tie slots, because of the frozen tie mechanism [03 §5].
- P1a has zero impact on PyRadiomics features but is a physical discrepancy.

Many cells are therefore determined by design. Claims rest on decidability and feature impact, not on "detection" counts in structurally blind cells.

**Existing evidence rows** (reported in the same table, labelled "frozen records; not re-run"):
1. The **12 PyRadiomics Lung CT coverage violations**, visible only at `feature_input:original`. Coverage was satisfied at `loaded_input` and `shape_dispatch` in all 12 [03 §6; `results/prospective_coverage/pyradiomics/cases.jsonl`].
2. The two-scenario dispatch test: 1287 and 990 violating intensity voxels, exports satisfied, tables exact [02 §2.2; `VAL/work/mirp_native_coverage_development.json`].
3. The frozen constructed restoration tasks: upstream faults that standalone checks detected on 24/24 sources per engine.

**Negative result.** Each of the following is reported individually:
- an active perturbation at a decidable INT checkpoint reported satisfied;
- a P0 hook control that does not reproduce;
- an SPV verdict that changes under a perturbation.

### 10.6 Outputs

| ID | Content |
|---|---|
| **T-E5.1** (main text, compact) | SPV × INT by engine × workflow × perturbation class, with the existing-evidence rows |
| **T-E5.2** (ESM) | Feature impact per perturbation |
| **T-E5.3** (ESM) | Per-slot ledger summary and the P0 gate |

---

## 11. E6 — The MIRP writer regression (R3.12)

### 11.1 E6a — Re-run under the evaluated checker

**E6a-0, environment gate.**
- Run the frozen script `scripts/reproduce_mirp_nifti_regression.py` (`7d7ce0ec…`, identical at v1.2.0rc3 and v1.3.0rc1) from a `git archive` export of **v1.2.0rc3** under `REVPRIV`. Run it in `ENV_HIST_241` and `ENV_HIST_242` through the `-I` launcher, with a new `--out` path.
- **Pass:** the records equal the stored `2.4.1.json`/`2.4.2.json` on every field except `runtime_seconds` and `environment.python`. This includes exported NIfTI hashes, corner errors and statuses. The `operator_checker` must be `3fd1162b…`, `importlib.metadata.version("mirp")` must be the expected version, and `mirp.__file__` must lie inside the venv.
- **Purpose:** this separates interpreter drift (3.13.5 to 3.13.17) from the checker change.

**E6a-1, evaluated checker.**
- The same runs from `CLONE` at v1.3.0rc1. `operator_checker` must be `fe2ee695…`.
- **Units:** the **six exports** (axis-aligned, oblique z, oblique xyz) × (2.4.1, 2.4.2).
- **Endpoints:** per export, `verification.status`, `max_corner_error_mm`, `array_exact`, `mask_exact`, paired export geometry, exported file hashes, and a field-level diff of the `verification` object against the stored 1.2.0rc3 record.
- **Prediction:** identical statuses and corner errors, because the change between 1.2.0rc3 and 1.3.0rc1 concerned CT quantisation [02 §2.2]. Any difference is reported.
- **If E6a-0 fails:** E6a-1 still runs and is reported. Differences then cannot be attributed to the checker alone, and this is stated.

### 11.2 E6b — Feature impact in the realistic case

**Sources:** the 12 frozen Heart crops (MR).

**Constructed obliquity.**
- **Angles:** **0°** (control), **2°, 5°, 10°, 20°** about world z, plus one three-axis case (x = 0.23, y = −0.17, z = 0.31 rad; R = Rz·Ry·Rx, as in the frozen script).
- **Construction:** A_θ[:3,:3] = R·A[:3,:3], with A_θ[:3,3] unchanged. Arrays are unchanged.
- **Writing:** with nibabel; sform = qform = A_θ, codes 1, millimetres, as in `_write_input`.
- **Why constructed:** none of the 384 on-disk images is oblique [04 §4].

**Export.** The image is read and exported by MIRP 2.4.1 and 2.4.2 with the native writer (`import_image` → `read_image(to_numpy=False)` → `.write(file_format="nifti")`). This gives 12 × 6 × 2 = **144 exports**.

**Independent mask.** The source mask with header A_θ represents a segmentation produced independently in physical space. It is resampled onto each exported image grid in world coordinates with SimpleITK (nearest neighbour, identity transform, default 0).

**Features.** PyRadiomics 3.0.1, frozen `identity_mr` configuration (`ENV_PYR`), label 1, on (exported image, mapped mask).

**Gates:**
- **2.4.2 control:** at every angle the exported image array must equal the source array, and the mapped mask must equal the source mask exactly. The features must equal those of (source image, source mask).
- **2.4.1 at 0°:** must equal 2.4.2 at 0°, as the axis-aligned control.

**Endpoints:**
- RadAccord 1.3.0rc1 verdict and corner error for each export (`verify_operation`, identity specification as in the frozen script);
- Dice between the mapped and source masks, and the shift of the ROI centroid in mm;
- per feature, |f(2.4.1) − f(2.4.2)| / IQR_f, with IQR over the 12 sources at 0° (2.4.2);
- the fraction of features ≥ 0.10 IQR, per source and angle, summarised as the median (range) over the 12 sources. This is the **dose-response over angle**.

**Negative result.** If no feature reaches 0.10 IQR at any angle, this is reported as "the displaced affine did not propagate to features in this construction". Gate failures are reported, and their units are not analysed.

**Reporting label:** "Constructed propagation scenario for a documented, corrected defect; not an incident analysis or an estimate of how often such pipelines occur."

### 11.3 Outputs

| ID | Content |
|---|---|
| **T-E6.1** (main text or ESM) | Six exports: stored 1.2.0rc3 records, E6a-0, E6a-1 |
| **T-E6.2** (ESM) | Dose-response table |
| **F-E6** (main-text candidate) | Fraction of features ≥ 0.10 IQR and Dice against angle (2.4.1 versus 2.4.2) |

---

## 12. Common analysis conventions

- **Unit of analysis:** the released source volume. Workflows, engines, labels, alternatives, repeats, checkpoints and features are nested within it, and are never treated as independent participants.
- **No population inference** except the E4 model-based intervals. These describe this host and these sources.
- **Software:** analysis runs in `ENV_TOOLS` (pandas 3.0.2, statsmodels 0.14.6, pingouin 0.5.5, numpy 2.2.6). Each analysis script is hashed before its experiment runs.
- **Quantiles:** `numpy.percentile(method="linear")` (Hyndman–Fan type 7).
- **Rounding:** only at presentation (3 significant decimals for seconds and ratios, as in Table 4). Full precision is kept in the JSON outputs.
- **Equality:** "Exactly equal" means bitwise equal for floats, with identical NaN positions.
- **Missing data:** missing or nonfinite values are kept and counted, never imputed.
- **Figures:** new figures follow the revision figure rules [07]:
  - 174 mm or 84 mm width;
  - lettering ≥ 8 pt;
  - patterns or line styles in addition to colour;
  - minimal in-figure prose.

---

## 13. Reporting rules

1. Every output carries the label of Section 0.2.
2. Every experiment is reported whether its outcome is positive, null or negative, using the tables listed for it. An arm that was not executed is reported as such, with its reason and its denominator.
3. Revision results are reported in a separate "Revision-stage analyses" subsection of the Results and a separate ESM part, each with its own denominators, protocol hash and freeze record. They are never merged into the frozen results.
4. The disclosures of Section 3 and of the environment drift (Section 1.3, with the E0 outcome) are reproduced in the ESM.
5. **Things not to claim:**
   - independent-user effectiveness, spontaneous error prevalence, prediction performance or clinical benefit;
   - that exact preservation is evidence of physical verification (it is a property of pass-through wrapping, R3.9);
   - that an "empirically benign" unresolved state is an accepted state;
   - that constructed third-party misuse (E3) or constructed obliquity (E6b) measures real-world frequency.
6. The strength of any "before execution" statement follows the evidence:
   - "publicly timestamped before execution" only if an external timestamp exists;
   - otherwise "hash-bound in a local commit before execution".

---

## 14. Freezing this protocol

The author decided the freeze. It has four parts, completed in this order before any of experiments E0b–E6 is executed.

**(i) Freeze record.** `protocol/revision_2026-12/revision_freeze.json`, listing SHA-256 values for:
- this file and `revision_protocol.json`;
- `DEVIATIONS.md` (empty at freeze);
- `REVPRIV/roots.json`, the private manifest of absolute roots;
- the environment inventories re-recorded at freeze;
- the E0 record (`REVPRIV/replay/replay_gate.json`);
- the revision code that exists at freeze.

It also records the UTC time and the statement "No experiment of this protocol other than the E0 reproduction gate has been executed".

**(ii) Commit and tag.** A commit on `revision-2026-12` containing this folder, and the annotated tag `revision-plan-2026-12` on that commit.

**(iii) Public push.** The branch and the tag are pushed to the public project repository before the first E0b worker starts. The push time recorded by the repository host is the public timestamp.

**(iv) Independent timestamp.** An RFC 3161 timestamp token is obtained from a public time-stamping authority for the SHA-256 of `revision_freeze.json`; only that hash is sent. The request, the token and the authority's certificate chain are stored in `protocol/revision_2026-12/timestamp/` and committed after the tag, so the token can be verified independently with `openssl ts -verify`.

Section 13 item 6 then permits the wording "publicly timestamped before execution" for every experiment that started after both timestamps.

**Changes after the freeze:**
- Before any execution: these are versioned amendments with new hashes.
- After execution begins: they are deviations (Section 0.4).

---

## Appendix A — Reference code for the lower/upper alternatives (`analyse`, verbatim)

**Provenance.** This is the `analyse()` function of the source-only recomputation [03 App. A]. It was verified identical to the executed function, and it reproduced the recorded ambiguity counts in 72/72 resampled frozen pairs.

**Integrity.**
- SHA-256 of the function text, from `def analyse` to the final `return` line, UTF-8, LF line endings, one trailing newline: `227089ecd07fb5d618b2257f5449fe3650d4dbd500a369377987a7c21ac2044c`.
- The revision module `scripts/revision_2026_12/bounds.py` contains it unchanged. The hash is verified at import.

**Arguments:**
- `op` = `radaccord.operators`, `nm` = `radaccord.numerics` (1.3.0rc1);
- `source` = the retained source frame (hash-verified against `report.source`);
- `spec` = the stored declaration.

**Lower and upper masks:**
- `L = A['nominal_roi'] & ~A['amb_roi']`;
- `U = A['nominal_roi'] | A['amb_roi']`.

**Admissible stored intensities:** `F['lo']` and `F['hi']` where `A['amb_int']`.

```python
import numpy as np


def analyse(op, nm, source, spec):
    p = op._parse(source, spec)
    prepared = op._prepare(source, p)
    atol = p['intensity_atol']
    band = p['index_boundary_atol']
    if p['antialias_sigma'] is None:
        data_error = np.zeros(source.data.shape)
    else:
        data, data_error = nm._gaussian_envelope(source.data, p['antialias_sigma'], p['antialias_dtype'],
                                                 p['axis_order'], p['gaussian_truncate'], p['antialias_boundary'])
        if p['antialias_quantisation'] == 'nearest_even':
            lo0, hi0 = nm._cast_interval(data.astype(float), data_error, p['antialias_dtype'])
            lo0, hi0 = nm._quantised_interval(lo0, hi0, p['antialias_quantisation'])
            data = np.rint(data)
            data_error = np.maximum(np.abs(lo0-data.astype(float)), np.abs(hi0-data.astype(float)))
        if not np.array_equal(data, prepared[0]):
            raise RuntimeError('Gaussian envelope and nominal stage differ')
    field_error, tail_max = data_error, 0.
    if p['interpolation'] == 'bspline3':
        field_error, tail_max = nm._coefficient_envelope(prepared[0], data_error, p, prepared[2])
    roi_low, roi_high, mask_aa_max = nm._mask_fields(source, p)
    grad = np.maximum(nm._gradient_limits(roi_low), nm._gradient_limits(roi_high))
    shape = tuple(p['candidate_shape'])
    A = {k: np.zeros(shape, dtype=bool) for k in (
        'nominal_roi', 'amb_roi', 'amb_roi_alt', 'amb_roi_thr', 'hl', 'ai', 'edge', 'outside',
        'tie_x', 'tie_y', 'tie_z')}
    F = {k: np.zeros(shape, dtype=float) for k in ('raw', 'lo', 'hi', 'nominal_value')}
    size = np.asarray(source.data.shape)[:, None]
    coord_max = 0.
    for indices in op.base._blocks(shape):
        idx = tuple(indices)
        q = p['index_map'][:3, :3] @ indices + p['index_map'][:3, 3, None]
        qe = nm._coordinate_radius(source, p, indices, q)
        coord_max = max(coord_max, float(qe.max()))
        values, selected, raw, mask_values, inside = op._sample(prepared, q, p)
        ai, ar, ci, cr = op._alternatives(prepared, q, p, values.astype(float), selected, values,
                                          selected, raw, mask_values)
        lo, hi, radius = nm._image_interval(prepared, field_error, q, qe, p)
        near = ((np.abs(q+.5) <= band) | (np.abs(q-(size-.5)) <= band)) if p['boundary'] == 'sitk' \
            else np.zeros(q.shape, bool)
        if p['interpolation'] == 'nearest':
            near |= np.abs(q-(np.floor(q)+.5)) <= band
        positions = np.flatnonzero(np.any(near, axis=0))
        if positions.size:
            from itertools import product
            for signs in product((-1., 1.), repeat=3):
                shifted = q[:, positions] + np.asarray(signs)[:, None]*near[:, positions]*max(2*band, 1e-14)
                ll, hh, _ = nm._image_interval(prepared, field_error, shifted, qe[:, positions], p)
                lo[positions] = np.minimum(lo[positions], ll)
                hi[positions] = np.maximum(hi[positions], hh)
        low_values, _ = op._interpolate(roi_low, q, 'nearest' if p['mask_skip'] else p['mask_interpolation'], p['mask_boundary'])
        high_values, _ = op._interpolate(roi_high, q, 'nearest' if p['mask_skip'] else p['mask_interpolation'], p['mask_boundary'])
        mask_radius = 2.*nm._gamma(16) + grad @ qe
        lower = op._threshold(low_values-mask_radius-p['mask_threshold_atol'], p)
        upper = op._threshold(high_values+mask_radius+p['mask_threshold_atol'], p)
        A['nominal_roi'][idx] = selected
        A['amb_roi'][idx] = (lower != upper) | ar
        A['amb_roi_alt'][idx] = ar
        A['amb_roi_thr'][idx] = (lower != upper)
        A['hl'][idx] = (hi-lo) > atol
        A['ai'][idx] = ai
        A['edge'][idx] = np.any(near, axis=0)
        A['outside'][idx] = ~inside
        tie = np.abs(q-(np.floor(q)+.5)) <= band
        A['tie_x'][idx], A['tie_y'][idx], A['tie_z'][idx] = tie[0], tie[1], tie[2]
        F['raw'][idx] = raw
        F['lo'][idx] = lo
        F['hi'][idx] = hi
        F['nominal_value'][idx] = values
    A['amb_int'] = A['hl'] | A['ai']
    meta = {'atol': atol, 'band': band, 'coord_max': coord_max, 'tail_max': tail_max,
            'mask_aa_max': mask_aa_max, 'image_aa_max': float(np.max(data_error)),
            'interpolation': p['interpolation'], 'mask_interpolation': p['mask_interpolation'],
            'boundary': p['boundary'], 'output_dtype': p['output_dtype']}
    return p, A, F, meta
```

The import line and blank lines above the function are not part of the hashed text.

---

## Appendix B — Unit lists

### B.1 E1 primary units (56) and strata

The selection ranks below are the frozen ranks [02 §2.6].

| Group | Sources (frozen selection rank order) | Crop-dependent (bbox(L) ≠ bbox(U)) [03 Table 5.1] |
|---|---|---|
| PyRadiomics Heart linear 1.5 mm (12 U) | la_014, la_007, la_029, la_009, la_003, la_017, la_011, la_030, la_020, la_021, la_026, la_023 | la_029, la_011, la_030 |
| PyRadiomics Heart cubic 2 mm (12 U) | same 12 | la_017, la_020 |
| PyRadiomics Lung linear 1.5 mm (4 U) | lung_037, lung_074, lung_038, lung_073 | lung_073 |
| PyRadiomics Lung cubic 2 mm (5 U) | lung_037, lung_074, lung_038, lung_020, lung_073 | lung_037, lung_074, lung_020, lung_073 |
| MIRP Heart linear 1.5 mm (11 I) | la_014, la_007, la_029, la_009, la_003, la_017, la_011, la_030, la_020, la_021, la_026 (la_023 satisfied) | — |
| MIRP Heart cubic 2 mm (12 I) | all 12 Heart sources | — |
| Anatomical controls (11 I; SimpleITK) | spleen_16 (0.8, 1, 2 mm); spleen_27, spleen_45, spleen_49, spleen_52 (1, 2 mm) | — |

### B.2 E2d extension cohort (frozen hash order; never used)

- **Heart (8):** 13 la_005†, 14 la_010, 15 la_022, 16 la_019, 17 la_004, 18 la_024, 19 la_018, 20 la_016.
  - † Full-volume timing-only scoping probe; Section 3.
- **Lung (51):** 13 lung_016, 14 lung_055, 15 lung_049, 16 lung_080, 17 lung_031, 18 lung_023, 19 lung_079, 20 lung_015, 21 lung_045, 22 lung_084, 23 lung_027, 24 lung_092, 25 lung_053, 26 lung_044, 27 lung_001, 28 lung_009, 29 lung_034, 30 lung_004, 31 lung_005, 32 lung_018, 33 lung_022, 34 lung_083, 35 lung_061, 36 lung_062, 37 lung_043, 38 lung_054, 39 lung_046, 40 lung_096, 41 lung_086, 42 lung_033, 43 lung_041, 44 lung_010, 45 lung_066, 46 lung_093, 47 lung_051, 48 lung_071, 49 lung_047, 50 lung_065, 51 lung_036, 52 lung_006, 53 lung_064, 54 lung_003, 55 lung_059, 56 lung_057, 57 lung_048, 58 lung_014, 59 lung_081, 60 lung_058, 61 lung_075, 62 lung_042, 63 lung_026.

### B.3 E5 mask-swap partners (next frozen rank within collection, cyclic)

- **Heart:** la_014→la_007→la_029→la_009→la_003→la_017→la_011→la_030→la_020→la_021→la_026→la_023→la_014.
- **Lung:** lung_037→lung_029→lung_074→lung_095→lung_038→lung_078→lung_028→lung_020→lung_025→lung_073→lung_069→lung_070→lung_037.

### B.4 E2 full-volume memory rule (cap 12,288 MiB; predicted peak = slope × source Mvox)

Slopes, in MiB per megavoxel [04 App. A, probes P2, P4 and P5 at 12.288 Mvox]:
- PyRadiomics identity 47.587;
- PyRadiomics resampled 97.664 (cubic probe);
- MIRP identity 173.901;
- MIRP resampled 212.630 (cubic probe).

The voxel thresholds are therefore 258.22, 125.82, 70.66 and 57.79 Mvox.

| Lung source (rank) | Shape | Mvox | Not attempted |
|---|---|---|---|
| lung_037 (1) | 512×512×126 | 33.030 | — |
| lung_029 (2) | 512×512×255 | 66.847 | MIRP resampled |
| lung_074 (3) | 512×512×369 | 96.731 | MIRP identity, MIRP resampled |
| lung_095 (4) | 512×512×231 | 60.555 | MIRP resampled |
| lung_038 (5) | 512×512×125 | 32.768 | — |
| lung_078 (6) | 512×512×115 | 30.147 | — |
| lung_028 (7) | 512×512×251 | 65.798 | MIRP resampled |
| lung_020 (8) | 512×512×314 | 82.313 | MIRP identity, MIRP resampled |
| lung_025 (9) | 512×512×376 | 98.566 | MIRP identity, MIRP resampled |
| lung_073 (10) | 512×512×493 | 129.237 | PyRadiomics resampled, MIRP identity, MIRP resampled |
| lung_069 (11) | 512×512×242 | 63.439 | MIRP resampled |
| lung_070 (12) | 512×512×266 | 69.730 | MIRP resampled |

All 12 Heart full volumes (10.24–13.31 Mvox) are attempted in every workflow.

### B.5 E3 F6 partners (identical image and label shape and affine; header-only, 2026-12-01)

**Heart identical-geometry groups** (frozen selection rank in parentheses; * = frozen-selected):
- {la_014 (1)*, la_017 (6)*, la_011 (7)*, la_026 (11)*, la_005 (13), la_010 (14), la_024 (18)}
- {la_030 (8)*, la_020 (9)*, la_023 (12)*, la_022 (15), la_004 (17)}
- {la_009 (4)*, la_021 (10)*, la_019 (16)}
- {la_007 (2)*, la_003 (5)*}
- singletons la_029 (3)*, la_018 (19), la_016 (20)

**Partners (next frozen-selected member of the group, cyclic):**
- la_014→la_017, la_017→la_011, la_011→la_026, la_026→la_014;
- la_030→la_020, la_020→la_023, la_023→la_030;
- la_009→la_021, la_021→la_009;
- la_007→la_003, la_003→la_007;
- la_029: not constructible.

**Lung:** no two volumes share geometry, so F6 is not constructible.

---

## Appendix C — Input hashes (generated from the 2026-12-01 census; identical to the JSON twin)

<!-- APPENDIX_C_GENERATED -->

Generated mechanically from the private input census of 2026-12-01. Every file SHA-256 below was recomputed from the files before the freeze and found equal to the census, except the four archive values, which are those recorded in the frozen provenance files; the Hippocampus selection keys are those recorded when the ranking was computed (Section 3, item 7). Paths are relative to the symbolic roots of Section 1.1; repository paths are relative to `REPO` and are equal in `CLONE`.

### C.1 Frozen repository files (commit 67b06164dedd83c88efd19c602d1206489fd6a03)

**(a) Evaluated checker (Section 1.2).**

| File | SHA-256 | Same value bound in |
|---|---|---|
| `radaccord/__init__.py` | `ecea5cad62b61b8e979df6fa0a3074d958c6203c9ea3c5e8a07af18c6e1da3a3` | `protocol/prospective_freeze.json` |
| `radaccord/__main__.py` | `e5e93319e53fa96fabcf268f0fecfa3be1fab941d86a5ff7fb0bb438586e268e` | `protocol/prospective_freeze.json` |
| `radaccord/cli.py` | `d8b71f3a9cf464a7d2e4f8fb6158748a70b5eb59b0a768e1ae00c00bc6bd5f48` | `protocol/prospective_freeze.json` |
| `radaccord/evidence.py` | `108c2052959453dca928080532fbdbf94292c8376d7bbd01c919e8cdb7d64491` | `protocol/prospective_freeze.json` |
| `radaccord/legacy.py` | `189bda551b5ee44831b9e82f10c17a6646875e0264978d0bd1af07cc033c9118` | `protocol/prospective_freeze.json` |
| `radaccord/mirp.py` | `088b07c15c76658251e06afea7a47bca598a4ed1720cf5fb25ebe4ac9c08f9b6` | `protocol/prospective_freeze.json` |
| `radaccord/numerics.py` | `cf78a7ea093dcc114d2cbf266f8240e7fab9041c45afc0f7d3f145cd92fb2d67` | `protocol/prospective_freeze.json` |
| `radaccord/operators.py` | `fe2ee69516be4f3abd265ea5f5d199ef97397f9dec222173f778fabfe66eb8b7` | `protocol/prospective_freeze.json` |
| `radaccord/pyradiomics.py` | `52f8419562f972206c469ca1d2ef1a21cd77556d54f0c2d71482f3f017f74629` | `protocol/prospective_freeze.json` |
| `radaccord/reporting.py` | `75922b10427e28732d292d372dff15c5e4d507408bbb19265a58610c899d15ce` | `protocol/prospective_freeze.json` |
| `radaccord_sampling.py` | `d48a7804f5ab3dd0e45cb752834e7565578ff49cfb3a5ff3c263575b357525a7` | `protocol/sampling_freeze.json` |
| `software/sampling_contracts.py` | `a84cb4770c80028cf529252a8a7319e870033a344bdf07628482e273731606a9` | `protocol/prospective_freeze.json` |
| `software/physical_contracts.py` | `b2ddc6b63ed65245d4c0104c72f126b01ea337d1fb393c8e2ae27477427eb6b2` | `protocol/prospective_freeze.json` |

**(b) Frozen scripts and tests.**

| File | SHA-256 |
|---|---|
| `scripts/run_operational_benchmark.py` | `6f59270cbb718fdcc54b9704354daba9e6afa19d370df8efbc9c74252e75caa5` |
| `scripts/run_native_study.py` | `92ad72160a04673bfaa8c1e30a44ae79494d4a022dc9fd9328b5d08a61f83130` |
| `scripts/prepare_clinical_crops.py` | `58316ab3cb29addb366b44fd109ab91484f77a9837489e65a4ca85c043119f99` |
| `scripts/build_prospective_plans.py` | `b555642903ac1798f483495a5278cc60774b1c85a05ddf47138e594db75f8f1d` |
| `scripts/select_msd_validation.py` | `e619e7b32c58f6a1ead5dbdaaccbbab1666c613c83ccbe488e18ba9a9d21a304` |
| `scripts/run_sampling_study.py` | `ef8c820bd7c87f918173d87ddf235496df6c121c75fffc8351b9a4e9582b9d6e` |
| `scripts/summarize_sampling_study.py` | `570a96ee3ec2f4b6b7dea79731edb9c1221b825594cb087eb03525a10d5a594f` |
| `scripts/reproduce_mirp_nifti_regression.py` | `7d7ce0ec09978a29c31042c78f3949dd8a08930a3b317774d3a4db97209ea6fb` |
| `scripts/verify_prospective_freeze.py` | `a9c3e50a8ae38c08fb8deb6dec9e36cf5a95cb729d677558157c55a4ee812bd0` |
| `tests/test_mirp.py` | `171365fef771712331fd3fd33ca97d896d7c4348961f72408f40a7bf7d4e2d55` |
| `tests/test_native_pyradiomics.py` | `6290298e27419d5d32b63dbbcf821216dc86cb6a5109ae5ab30d79e3a8a54f3a` |

**(c) Frozen protocol, plans and freezes.**

| File | SHA-256 |
|---|---|
| `protocol/prospective_native_validation.md` | `3f99915dc356a65583d4592e7dc6b004703284341f2f9650538ba65285d5c04f` |
| `protocol/new_cohort_selection.md` | `b039bf2361e520ab1e45b4b3226be8bbdcefcc142352ce9f80fa16a2e00ac25c` |
| `protocol/operational_benchmark.md` | `13d55a57f69aec3b93f780247ea8d34d90152b25069c5297ba6e7847ed21ef64` |
| `protocol/prospective_environments.json` | `44a435db3e4c97b90ad566743d6da790ade6df2d950a2a2d2169a183c5599230` |
| `protocol/prospective_host.json` | `143403c33897abb1e594888f281c3c86f0a3baf17b86478ccfffb5edf882fbe5` |
| `protocol/prospective_freeze.json` | `176d9e8e286f6a44ff8d912b771abc11fe1d129bf4ff5e8e5ca9d8a741da5234` |
| `protocol/prospective_publication.json` | `55cbc08dea832a556fad1656d4eda6701af87e8ac3b58a219e6850c3f70ec50c` |
| `protocol/sampling_study.md` | `b2d7330f0a7d4a0a34c043b83804416028813ad2c8541d50b693c9ddb4b95070` |
| `protocol/sampling_freeze.json` | `1618ecf0b48772dead25256a68049e6f9cae5fb5a1996b6ac8d8b89576a23059` |
| `protocol/native_study_plan.json` | `b9128084776ef95aca598c420ed36fd41d90c09cd9b29054c891aa486e8124d2` |
| `protocol/native_feature_plan.json` | `1e173c70efebd81b133efa950aafae4b4096b3726443158b3067717791b7a219` |
| `protocol/prospective_operational/coverage_plan.json` | `5cb2e34b41c2217f8dea91ddabd411f05478702b75222d530319826f0003a983` |
| `protocol/prospective_operational/coverage_freeze.json` | `a6aa681e92833019bb13124d62e6094013ffd115384cc754c613a2e9afba2b37` |
| `protocol/prospective_operational/timing_plan.json` | `23822e1bf96b23eee769fb9221ed50a7a02f5c0448d71b85e08546090f0cf756` |
| `protocol/prospective_operational/timing_freeze.json` | `2b22246a7e951b61f32359e11f59dbc15de66fee8a00b1f60960b04e6ea12627` |
| `protocol/prospective_operational/plan_realization.json` | `2d1a21930e5e5aa699d6a70afad94a77d5ad1403132d48a33a2761a662dbd1c4` |

**(d) Frozen source records.**

| File | SHA-256 |
|---|---|
| `protocol/sources/heldout_clinical/selection_order.json` | `4d205d8edb72289f4eb50c708e15203b942b057b8a11ebc01b9a6dbb2cadd593` |
| `protocol/sources/heldout_clinical/crop_receipt.json` | `9756050d585e1e0b0502c95526955ddddf66d98c180a8777c70acc97d8001387` |
| `protocol/sources/heldout_clinical/selected_source_eligibility.json` | `78c5aa0e30137144963eb40ff1039985ec527eef32840e826c40bfe249d36040` |
| `protocol/sources/heldout_clinical/download_provenance.json` | `a4ccb29dd069cb69c1e7e6e7806815b1d08f29be99de33079c96730db369c00a` |
| `protocol/sources/heldout_clinical/MONAI_20df602_datasets.py.txt` | `9ac4f9f01a07950150a43e13c7e09387002491a528c283593a0707d131e0d2ed` |
| `protocol/sources/MSD_download_provenance.json` | `97fbddaa498e47fd0e182ff875d9c126e8bd579b69c25ca1d64e252251372a79` |
| `protocol/sources/Task04_Hippocampus_dataset.json` | `5ad98d4c7146d434badcdf4051d9ca98291056fc66083bee7904fdbceb0c356e` |
| `protocol/sources/Task09_Spleen_dataset.json` | `919b07212b67023580b759f54a354ee93e01f26b09112ca4f3aceeed6eaa5b3f` |

**(e) Frozen result records.**

| File | SHA-256 |
|---|---|
| `results/prospective_coverage/pyradiomics/cases.jsonl` | `1e3644988aee2552e1770ec7ff65de455ee56874130799102ae6fc729e9d9833` |
| `results/prospective_coverage/mirp/cases.jsonl` | `25cd77238c73504891d3e294430b1d214f94e6854e30d9adad439ecf75ddea0e` |
| `results/prospective_coverage/pyradiomics/planned_slots.json` | `b0d66a2212c8d68569ddd6f4abb3da01f6067921017fab6a17a54de1e568d2a5` |
| `results/prospective_coverage/mirp/planned_slots.json` | `d85ec07b1159efbb30f576451cba8975bd7f80ced53ab3f4860ea9645fdd78bf` |
| `results/prospective_timing/pyradiomics/cases.jsonl` | `ebf834f11f36afaf883de28787527860901a624befadd027326e8fc7a440594f` |
| `results/prospective_timing/mirp/cases.jsonl` | `d6549201f0b1af236a7178fac6811330675539d632cf559461728f8c0312d351` |
| `results/prospective_aggregate.json` | `fb64e56a993c90472c60832392b47c50a9b83e42f17051c7f34fa84b3b6aaadb` |
| `results/sampling_clinical/cases.jsonl` | `946342347683afbdd4d9c2a20b8c782fa1462a6dc7390366d837ad9f08a9a453` |
| `results/sampling_clinical/run_summary.json` | `16a75b4e45b583a36dbe5cb95138cbcfc0f449e8faf9dd4e43a20a0f193a5970` |
| `results/sampling_clinical/volumes.jsonl` | `fec49a685175c6f9adf72e21dab99f668d632bd8d13c3a2f592594fceae040c4` |
| `results/sampling_clinical/summary/case_rows.csv` | `4b5b97d07a81fdb98d8d9c9fa293105c279de872980398a520c42c27355ffeeb` |
| `results/sampling_clinical/summary/summary.json` | `980f5fbbc8c8b9a9dd842b20aaf916889a11a6312ef7dee1e9ad1852502c7146` |
| `results/mirp_nifti_regression/2.4.1.json` | `3ebdb595ecf4676f3ea41eeb3af95d53ae6c14abd21b97f2ad3569b85e917f33` |
| `results/mirp_nifti_regression/2.4.2.json` | `86a18030ca12ac1fc46c44fd4d9d7c6f15d0c0ecb64ae335f120ea41cc5238f4` |

**(f) Package and manifest.**

| File | SHA-256 |
|---|---|
| `data/packages/radaccord-1.3.0rc1-py3-none-any.whl` | `f58e91262f56890fe8b330fecf38bcc5cb43179bd95ff3d8f40ec299dea170f7` |
| `MANIFEST.sha256` | `96045c4561e4fe53f65ef217a07b4048129d4aedf9cb4a3e1f38efd3c4440f1a` |

### C.2 The 48 frozen crops (`PRIV/crops`)

Equal to `crop_receipt.json` (48/48). File names are `<source>_image.nii.gz` and `<source>_mask.nii.gz`.

| Source | Image SHA-256 | Mask SHA-256 |
|---|---|---|
| Task02_Heart_la_014 | `517491ea1e39878550477ac38b8fa67d5ca25add9c24f3aef64616466c3935bb` | `e677363b98d7ad91390f1b162d9fcce00ec9973efe2e8b7340b35c1792d2ce8d` |
| Task02_Heart_la_007 | `b6b907dd83372f952fa1c45dcf0abaf7c238249d8b427fac46e380d86bd2d197` | `a8bf626bdba452053b0760dda17a51716228d2b58f198271a7d3f356c3ba5b98` |
| Task02_Heart_la_029 | `46ff56c6b66d2b688b849f30d4996c2d964027306cd6eef61e80b6f24d61012d` | `566bd19d2960620012d5d8ca9b5950098b738be99f5ffc5c3afe1120113dac0d` |
| Task02_Heart_la_009 | `58de6c73322f6d96a61608db4abb304b3c2f93c1443e9e616d7bbe811394d0ab` | `b9ea53aae9df98dbd4635712d66cdfc507d51f7c22f4223f9611f1759abaaf94` |
| Task02_Heart_la_003 | `478c7043dffc0fafd14969974c2b66ce05f698aa5d7752a9933ca96504afa268` | `fb58fc836b30a1d490151964d6ef4be7b801e8d443a166574747ff9e4d9665d0` |
| Task02_Heart_la_017 | `c1ac3623c9fe41322a314fff3f5db393e61697524ad438561cb00c58c84a9502` | `bffb925824954bb96abafd4ea05707a43f5d626760c38874b37a44ee6e827369` |
| Task02_Heart_la_011 | `146173f90234d0dcccec3e6508116b8e3b59c5606c2ae41df0696e5c7169f938` | `e5b1d98f9f071362ea4d4b8594c34c62aab50eca992cdbb17b6191884d4fcaf8` |
| Task02_Heart_la_030 | `30a1edccadcca7effdd712f0667674074b9a177281d52f6910a9ff628d7ce613` | `04d35cd5acc1e5868c757e6821670f5eef81b81de4bbed985def526feac31035` |
| Task02_Heart_la_020 | `aa994bdc15431345d4021426b6649ab7cd320917cee29b65bd8875b7040a5c8b` | `0c4f774d4f5c18b4118cafd567183661d64880fd0ac1cd562757f410c1e58e8f` |
| Task02_Heart_la_021 | `149498cc797783dbff28c9ac745259c3a57c906d95305b69bb0f43f737d918f0` | `c7a9b2090a7d4c97f8a978b8cd1d07578c7e25b53fad60fb359002b8c84d7ef5` |
| Task02_Heart_la_026 | `1397c608d6c328c479140cdade32ed92e084ec9296d688e51ac461d280ea9880` | `99708a02231baa844c0fa06a3b68239c43314a3b1500e7d9800c8c798ddc7e7c` |
| Task02_Heart_la_023 | `2963135851c71d1b552b8dc966e389a0eb58475e4f8a87aa6ac53914cea4fa6c` | `4c62e2fae33ae476640070bb90260f133712d5b00c50079bf79031e104d65283` |
| Task06_Lung_lung_037 | `f54bce703cbdc98494fc5a7ea96dc2b80b4ca74646fef639b501d7f08fb8c85d` | `9eed3b1461ec49f62af99898dd8fdba85051ad15714cddf133a1e8973ba0e4b4` |
| Task06_Lung_lung_029 | `f18d4ce835df940a7b942961709c35c31a9c44c7f751b48cfb3e160b52a58b45` | `0ee173933d42a7cdd92e3e91248240994b0187dac33eb208710693c2c0c661b0` |
| Task06_Lung_lung_074 | `d4c08f5295d18dc243dfb2b2f4a787d09523d54affcbfd6714c8fed2f066ccce` | `9a86e10268ac7440f2a11b397ec74e29d205a3439dc34bb414ba9f6ea542f5ef` |
| Task06_Lung_lung_095 | `67272357976b232445fdc5ca84092d17baaf327e925512798f8172d9f7076b29` | `9f180a45a22549bf2574972899cea6703ed9cc3a88e65b762d7310978fd591c6` |
| Task06_Lung_lung_038 | `51bfe255365ee39a61c721425aa4916455d19e65a84398e837bdd727f7c19268` | `652a013d30e0bf5bde3ef2dbc9121a2d742c89e95457ef70bd6ee2432c9215f3` |
| Task06_Lung_lung_078 | `d229844a2fb84ded3520170249e8629af405d7584e86da9434c94581f01ca989` | `6bb5dbfa2c59cc32a1b475d40d49be764832c0c25c22c35764f80c86545bac46` |
| Task06_Lung_lung_028 | `c9534f71aaa2f0f094904b4446047d15414ba7ff66c42429e508cd70095e02b3` | `a8a146820a8b3d105a7c039e6df0d89617a7df45c375d283cc6dd1c85a6aa6c7` |
| Task06_Lung_lung_020 | `210f0d7270429c7609723f17b073aa095e0457cc18ec6264c1f4a4a0619cc53f` | `6a7c49eb5276618af118c51465c0b26da73e3a664283a1edb665926c793ded10` |
| Task06_Lung_lung_025 | `b29b15141391b61dc9dafd803c3b0bc5976c7cb2b727e7c332be3ba1aaaaf901` | `ea6ed9032e047c11164ab7c331d6dc2c5ba19a19665ca4c5183ffff3b4f2c6a2` |
| Task06_Lung_lung_073 | `959ec05abc5ed02f6f9f953f764f903dbaaa43cc5fd181dc1bd1bd88fda20f96` | `605b0eb47dd616fc8f7cfd56610c48783e27b56d9916bc74ae5c61914470605e` |
| Task06_Lung_lung_069 | `e4c11554bcf9c684c01b716051b69551f9723ea5849fe95b26fbc30f5d1356e5` | `a2ce3fca8d7d056e9c434be0e55e996e417116aa950ad3ea74b2de59ed2a4350` |
| Task06_Lung_lung_070 | `c58bc5812229de776924e9fa48f1aef8e1337294f8bb20b0f7377d3ec44d9251` | `af1ee2e38501308fc1cafcf3f46b12328254ccb5bc0d40f87c7e1b63b9dadfe8` |

Private records: `PRIV/cropped_inputs.json` `da4341633c9b21487052f51130d14b735637d4f066d50b88adde74cef4b1b6b3`; `PRIV/selected_inputs.jsonl` `78972bf7680a7ff32f5d6e9e84896706a0d6141934c4a401868acf52c43f92d8`.

### C.3 Heart and Lung training pairs (83: 24 frozen-selected, 59 never used)

Frozen-selected full-volume sources equal to `crop_receipt.json` (24/24). Archives (recorded in `protocol/sources/heldout_clinical/download_provenance.json`; not re-hashed in this phase): `Task02_Heart.tar` `4277dc6dfe100142aa8060e895f6ff0f81c5b733703ea250bd294df8f820bcba`; `Task06_Lung.tar` `f782cd09da9cf7a3128475d4a53650d371db10f0427aa76e166fccfcb2654161`.

Private records: `PRIV/download_provenance.json` `a4ccb29dd069cb69c1e7e6e7806815b1d08f29be99de33079c96730db369c00a`; `PRIV/Task02_Heart_inventory.json` `d1ebfae0b3a0469a11f3748cfa3c022809dbbe6ece5f0915389b0184971b1f44`; `PRIV/Task06_Lung_inventory.json` `2af661fed857c0aeebaed0d8f507ed5ffeb9790df3e8489a1c56d9f2cda8d84e`; `PRIV/Task02_Heart/dataset.json` `c5fb2c1219a7ceff5db87447c7e29b352a66b5902d0928297cced12718639f0e`; `PRIV/Task06_Lung/dataset.json` `931339c241e22fe43c9daa48b046670fe47c5ac6b50c6826bfc0c5be249e89cd`.

| Task | Rank | Source | Frozen-selected | Image SHA-256 | Label SHA-256 |
|---|---|---|---|---|---|
| Task02_Heart | 1 | la_014 | yes | `478c4347fa0dd5432ceb06674b411543b7ab65d44e76cf7ddc5421d495f98486` | `0a59d41146b4c1f68b4fa01199829636258123a8a5cd9eeaa15543b75f7e6667` |
| Task02_Heart | 2 | la_007 | yes | `4ab0c2f2e1697b77a390660b4f647f4cc3b40a02532b55ce355f3736f911eff2` | `1d70e6ba71e8a06e462d27a4b81b25ee32b81a7d2f6b7839e853a3eceed3fffa` |
| Task02_Heart | 3 | la_029 | yes | `a5ef5bd7ebf3cf04036f4a654ecd4875ab25833fab211d1fcf3bf279d4294d79` | `f90dcb604e7b5a14aaea4021640e7384f20e6211046251ce26f4ec9782c23355` |
| Task02_Heart | 4 | la_009 | yes | `0f8606cd46ab9c46d22278c9b772c6e6678a3a94d80a41096ed92229cb82616d` | `a1dcc0b9d06f02a521271bf9ee94b94e9cc11a1e072ef89892ec13742fb73f61` |
| Task02_Heart | 5 | la_003 | yes | `035de3923ffe7a8bd5e1d8ad8eefb57eeaf9a98074a8f70825aab88464e4e098` | `c91fea6782a75ae98de74bdbdd3a9ae4e68998e7dca65b2174cc4d0ecf16e913` |
| Task02_Heart | 6 | la_017 | yes | `981d220f34111b6bd252c002debd54098a532f36ea26db02707a9db2287cc41b` | `82a4a515ec2c384eb9fd53d0185e778c34c78689509a82ffffc02c31e4d1894b` |
| Task02_Heart | 7 | la_011 | yes | `f74304a7601d7178a8ab21553e152427f2da076c7ac8883e6c7338c589939131` | `65085606ccd8a3ea7e0e6beb6595679e009a3ee3c5463f337b1abd41f8a87ea0` |
| Task02_Heart | 8 | la_030 | yes | `2fddf07fe1e6ce51ea70a4fcaf47662f454a7e0c9f0995bc2f63ccc4c24cf2a1` | `b4838f3ced97dd4861b1d8e56332d15464a34556d745938ac6012d20e077c271` |
| Task02_Heart | 9 | la_020 | yes | `d09261de17cd568e82bce71c9fc9dd1b15ebd191e29e312e729f5d0dae1b5364` | `c09f40ba759955ae77d384d3c49ba6a28ed007f51707ee848c1cdcd0a9ae9e9f` |
| Task02_Heart | 10 | la_021 | yes | `7f77e09d51e4343465b860b041790df3d56af8df507aa365f18a53a67173ca94` | `b50bd990c4212bce61f7482a70cd016247460cc52540a662c3365606a5dff66c` |
| Task02_Heart | 11 | la_026 | yes | `b7788f025ddce3b1d44c50f18f6fa7cc8299c507d46e251b7245e17b361864d0` | `a65f46b2f09bb165aa0528ab54ce880f9eb4942fe14f7551de90bfce2c99212d` |
| Task02_Heart | 12 | la_023 | yes | `3e23b9a8b24eaa1eef6367da1a1f8ea66ae09037169ee1be8c25fd681e97520b` | `fa59479b2e3afdabe94a89c431d3180599b1c8a485c14a5342b761e519335578` |
| Task02_Heart | 13 | la_005 | no | `b7788f025ddce3b1d44c50f18f6fa7cc8299c507d46e251b7245e17b361864d0` | `921403146db6b1db427d2fa582ae253903ca20f259172893066c638686127690` |
| Task02_Heart | 14 | la_010 | no | `9f7271b12dd9475470726efd96506d0b21cdba48eee31bab50123e30bc164775` | `e4236d539e5e898902be4b9d44a1a22c0cfd5ae4133b980a232f8b621b39afdf` |
| Task02_Heart | 15 | la_022 | no | `28ea9f402890502fe59dd284e3345fae70ba8a893ddae018dfdf75ff47c863d7` | `afd4dcee2852e3d4ee15bc205b74d4f1e7373bbf6aa330c25d0fd07a09399353` |
| Task02_Heart | 16 | la_019 | no | `c095979fb70cf26432467266de5a973b0bbe010e5dc3818d9505ba9e276aa15f` | `0f747cf759f2b1c1616f6c39fa7c8f4e8566444c9f98fb81051361e73dcf4b4f` |
| Task02_Heart | 17 | la_004 | no | `a451b2a9c72fafe5385590dd6feadca4f5233ef158c655628c8de86e755ee7d5` | `33e56846c020701b555b421f22c53390ddf3d841cc3309bcdb9d3e23e4974bc2` |
| Task02_Heart | 18 | la_024 | no | `8e6254499e52730b57b4a04345e8708f7c46c7284987c25c72288ec278ec0f72` | `4c2119276e182142d30b3aba7768d47f25f77ab6b2a6ba8e63b9328330c87533` |
| Task02_Heart | 19 | la_018 | no | `435ef9afe456b9adb25897f5cd6629151c367b72de6ecb49bb3a1211e169b075` | `75528abae4d007ca5a5faf49a5b1d6da3ee44cf2dc47c7053f08b99722af3ec6` |
| Task02_Heart | 20 | la_016 | no | `e1a76714f01fc683ab4294a573aa2fb40639a7fe94baa15c7099ff7de604952b` | `a3dfef5f332809bdf7a3b0a79cf2d694b8ed75ebc0f58f6c4dd4d5e7d5daeb6c` |
| Task06_Lung | 1 | lung_037 | yes | `8108470d127a2e5792cb55a4d8c9b22ae110e6d35b98d2bf3d31df4f5d113144` | `3c8b693ca29041667340edfef0d9ed3e9810ac61524784cb38cbe049202c954d` |
| Task06_Lung | 2 | lung_029 | yes | `6f5f3350cb37087a9a8f9c0bea516a1ced9f05dd93b9988d7727b34ba636da64` | `1ef21e3c9e281e275c6a15c0c2db8b28f68d7b27771937fd85db65707d26e5a2` |
| Task06_Lung | 3 | lung_074 | yes | `15ef7af033be9bb53cb409cfdbee6cc519af9ff79472ad3afbd14b32b783b271` | `655da2704a1096a1737aae8bf5b2ad3fc3ba4effbe2c4b0b298bc56770dcb08e` |
| Task06_Lung | 4 | lung_095 | yes | `d84c4f10bd8562c0d099feb121f5b09aab074b88b2273d154b294f6ddb6a36ab` | `a742a7d56e305c993d337f92666e58d9c0563e4ea45690348e20f8f0fa381799` |
| Task06_Lung | 5 | lung_038 | yes | `56540993f0df632e66f7ada2d96a6d9f87309a8a0b953b71e7e2a78d7a3a2828` | `c8b5fc964ac51acd2283de23162680a7697ad97d2cce747ab0e97786e3456a56` |
| Task06_Lung | 6 | lung_078 | yes | `47ae0d2b04bf4b11ddf320a1a2001383f88dd52572f280c5fa6b066db9e2a271` | `286a95b7b488fbb938ae79e813967c888bb1416f3f38edcd8a4f4ab97278fdc4` |
| Task06_Lung | 7 | lung_028 | yes | `1852f1f0a6d31cace0f370ec71ed2b1f1eecd03dddffdcaf904c91204876ed4c` | `5ca289a70d41ec40010d90e4ea7203f5fd03fb5fadd7c917c08bf5895784e9f4` |
| Task06_Lung | 8 | lung_020 | yes | `763fb3472d31c09b04e2a772da71effbba68f24fcd162e3aa82d289e52f26aab` | `dd3d6cab678e4982033af8723554f6ee7be2ac6532417a22ae3bb6d1b691caa7` |
| Task06_Lung | 9 | lung_025 | yes | `32a0923cdf587f650a41b8d9867d2ae2e0a83f80494c4a1b463abcbe4e90ec18` | `f96a3063eff9ef5b9a5ef96f43ef4057e7e462856ad75d8d9c78759ca7fea61b` |
| Task06_Lung | 10 | lung_073 | yes | `064cecb20318094f559fd765b337193a3c92f9932b21735a91621a17860841c0` | `697f013ed440ebcb874de9c4ee4d975b30c23481e8d2c28e3acec07dfc64453b` |
| Task06_Lung | 11 | lung_069 | yes | `317de69a4352bbba573ed3ac47e582b31f260ea3ceeb8fc2e816a940a217dd72` | `48607c9fbe5b6c27c84e887562d3f5e4019634fbf51f20072295b0bdb8ebbccd` |
| Task06_Lung | 12 | lung_070 | yes | `17a6f87f6a9837c9b55ba6a7d03228bbd89441cf47e3a51931f71ebbfb48e347` | `270f204f092444926a0ec44cdae9cac40d290beb3ea9397a5eb03ff8d0122432` |
| Task06_Lung | 13 | lung_016 | no | `c30d3e2b0af0bee02e81401f80798248a5d9c7a9be3d8c17a860ed9ba0b4eee8` | `a708f49d40b847bdb9497a34951459fae6d2fef18a67d683820d858d091768e3` |
| Task06_Lung | 14 | lung_055 | no | `d5d22093947e2a359118837b18622f9f10ca99923e742e724577123f9d3b50a8` | `779d7553a4be5169d5845ab3d72cae6840ab890e65e7d8dd3dcddd0d1e2f0a20` |
| Task06_Lung | 15 | lung_049 | no | `d40c7dabda8fc7561830e137dd0a591d76dacc5b3f323d6d6b78ce400eb0e424` | `73f747f050f01a7b3f9566002fa271fa44bebd4b968796a049dee99d5a3af80a` |
| Task06_Lung | 16 | lung_080 | no | `aff11cd602a2ed167191fd5f4ff7dbd256e9712796e60f8f04fee7ec6a013a1c` | `b49dfcc1f7098b02c78f9e48fd842610ebb1649e3084e0c26d569a7df3d0ef8b` |
| Task06_Lung | 17 | lung_031 | no | `0eead27dcff185e91f9ba8fc9bc9422a8d814a9da9224e764f4a9bcaa188fb02` | `1e6bfdafc9271905cb9a95fb8047e4aed0da31e224a0928d287e299ac764a0cc` |
| Task06_Lung | 18 | lung_023 | no | `a2840da52a215f0718601dae3518c875ca73286e0a9b149dfeb94cf1a140f536` | `ff5c367e10a74529f9fb6e9601bfdddfd760d72856ba08cba279c57b25902306` |
| Task06_Lung | 19 | lung_079 | no | `4d2b702d83496a64d1201c399804c7ad7e9899787cd29d44cea4bbb27a891b0f` | `286e88e18c738e0cd9eee81e4354dc68301a1402ba37dadab91992942c23bd98` |
| Task06_Lung | 20 | lung_015 | no | `0ce8ad3109f01927e1373d2314ba172ed7a3caf5f26781ee25837c98d5dc2d0c` | `a51f915f3d2629af996e8964c4e34ab61284b328112851fa25de9b678d094c5e` |
| Task06_Lung | 21 | lung_045 | no | `3708e03bee0af8f7678471da2b5a7438a72d21ab305e8bbeb731e2e9a97fec08` | `8b35d297f3caa782130d749ed07bc26356f1e8e4a15900ac934f34230875e9f5` |
| Task06_Lung | 22 | lung_084 | no | `4c4c97feb5dffd73d5225bff2a8e4bfe1c547abc7d6d6f49df5e1ce5d47542c6` | `16be76aa344873fc1548000b9917167674695f6816441485a2f8f36549c6d42f` |
| Task06_Lung | 23 | lung_027 | no | `4e42f1e2ec2c5ffd437d074f42b5e8a1635d3341d0030541da207c4df870b946` | `82d45c9598fc3832aeeccce5629194e24763ea06a22553e8067763cac4c90cdb` |
| Task06_Lung | 24 | lung_092 | no | `5354d9ac24eab78231b3ac2ed635ce7991a24f84f39892fc1e9350ba5ca66719` | `779dd30629c01d92b2d57b568d83a7e84dd49bc1e4ac440b7b0ddb01342bde9c` |
| Task06_Lung | 25 | lung_053 | no | `8991889909c940538d5bccb062d74ff8b50e8a748f9711aae0560acb624c69dc` | `df250b6bd0f9ad131fda70c3ff6047ba74af2c1346de2adec9959bb92a13f160` |
| Task06_Lung | 26 | lung_044 | no | `ea94bf876913fdfe7908e19b3f554c2cb43a0a6a9221262444c72078fda4e984` | `b3b2c90dac4baced23d2e9aefd2d1ae2f89b15eb53e94951af68958f81679fd3` |
| Task06_Lung | 27 | lung_001 | no | `83350dd8f98aab4e3adbab9370446954c2e7eca357f7d8faf65bc8e16d6cbab6` | `53dd48795d1818e0109d991ab02a9a045a2e631b1d6029daed03d77ce607da6f` |
| Task06_Lung | 28 | lung_009 | no | `3936a92d598f8c96948dfde90ce15e89da4d9390814c388c288801d7e6869396` | `74b425b987f2ce0f7021aa32448d6613b05365d2fc93e1b201332cc3ee1c9b2e` |
| Task06_Lung | 29 | lung_034 | no | `0966e7703caa0823b2948621273ea6a1047cf8fcc316dca52bfa469deee6decc` | `a1616e77fadc90e46eb517533b254e838113902f2984e73704da1e7b86e3439e` |
| Task06_Lung | 30 | lung_004 | no | `08c6caa96bfb4d84f77896e3649131979151cf49736e4ca61c804930f2a29614` | `6a989131af67614a246ae571a13076c520a5a72e1d30a9c40e3103efc470b4e4` |
| Task06_Lung | 31 | lung_005 | no | `27219c1ab683b8552d25fb648254c8aa2c2b5a70cfa5abe491499bd0685759b2` | `33079dddb50543b1f4e206a6ae3fb036b49d1e38700515e5b116ba55b8afdcf3` |
| Task06_Lung | 32 | lung_018 | no | `e13322a8d0f5ee0ee42c95d4be1400848efecda264b2cdf3be152fc30898db01` | `2d0688e2c024b4554dd1b0ed7d791e9ef2d0e95db7e4d40337a9ef67658cab50` |
| Task06_Lung | 33 | lung_022 | no | `49de20e4aab49b0baea293c07f843fb4816b02028e8472587631b6edbe3f3e0e` | `a6df7b2137f61196336c7e65091e2d64d3152cfe31fcbe5fd3bd5621e8c0e664` |
| Task06_Lung | 34 | lung_083 | no | `b342c1c20d966a873dabbe223ede68d02432a0aa25eb0ddfd84cf803d283165b` | `b40aa505b85be1a3136c4c8372c3cd64898b59d65c21ba9329453ca806496fa3` |
| Task06_Lung | 35 | lung_061 | no | `927282099025b3ef0beb74f08b9e0b2f27e50a75f0dc5a24cf7095a91c6b800c` | `d1d9e49b2989c4ee103a15916a0379517aea4aadeeddabd88cb5266d1ed4512c` |
| Task06_Lung | 36 | lung_062 | no | `5ea877c4b97b540db04643efe060b893fe0f7332054e4f000154141a42d42e6e` | `6a0f4a76208c2990dc30401b98d8a8046daacb9e3bb49b373c4c6c6f134aa040` |
| Task06_Lung | 37 | lung_043 | no | `08b7aa88ee9946b0bf0a5fcd08af1d9b7720c4295e4f900a3e2f13d5c3b6b694` | `cc593eb359bc530642386b8fa1760fc2c2e8c45fe2a8faae62ff321f3dd8d689` |
| Task06_Lung | 38 | lung_054 | no | `30e7b0120f6bf7e5141548d9f25ef84db189390f42bbb52c04dc5ad4d6359726` | `5e82835c333fd43a442f229c984961b96bd01a36061fc4c49bf40dafeb662ea3` |
| Task06_Lung | 39 | lung_046 | no | `666faff517cc8194aef7afe8a0db700d3a00ce6172e4d96ffc25a49571ae5244` | `ad94fa808c99ccd83a428170c4b9900580035c7963e55001c1fea7c0189b23ed` |
| Task06_Lung | 40 | lung_096 | no | `2c41a68352dc3e73c8c28dd52f7b36fa5b0c2a110359e57cda71dc69c202f8ae` | `953e79d3b17d413f57c10c95ca040ff625e12fd146220c7634d43c0b54ba5a90` |
| Task06_Lung | 41 | lung_086 | no | `ed55e337e504c8e5a3a2b48ecd5d639ac2a0d6018aeaf5e1c138a5908ce43660` | `82130a2313b90e295f1f148f425f333b9d47906043634e4cba32ec97f1cf7070` |
| Task06_Lung | 42 | lung_033 | no | `5bca911e7982390312c1658325688e6b008242970ff39d09c640cc07c5ba6648` | `3bf7c519df4048b3995348c625496cefef1ccc899f52d4e901e216a430d4cad6` |
| Task06_Lung | 43 | lung_041 | no | `ed062d8d93ad9ed380a16a5574e4227f6b934ff80f53488f256f59ed8b6c75e8` | `ad525553aca8769ed03350a401476b3b5ba196db860bf130f08b65068631684e` |
| Task06_Lung | 44 | lung_010 | no | `d9bda1a25fe743889f85c6a9897fdd9d1993263bc32b11d2109ad3903cc754b5` | `7b92d71e6f25c7478aa97816b085b487a012ab171bad5387f4c9e8bdfc7135a6` |
| Task06_Lung | 45 | lung_066 | no | `ff4204a51ae9351867170ad95acc691f7d89183f31f06dc92e60bcc6d7abe372` | `6abef320ebce5979d218a984de54ef328a5d1c3a5a25ca385ad2c3edb689439c` |
| Task06_Lung | 46 | lung_093 | no | `6decc3cfcf4140d3b814ef864bc1912c369dd575d7bab8396fc8ac3bb5694a80` | `344bb51c22e1c966fa5647c5adb5cf0ea687aeb084e84ef77a8676300d4db4f5` |
| Task06_Lung | 47 | lung_051 | no | `c1b9d2b5b04378bc954f86f7a16951583110ece7fd9255706b253ce8acf195ab` | `fccc609cae958d9af25cba0f0e629203c27b10e98758f32c057ab9b1f6b8cc42` |
| Task06_Lung | 48 | lung_071 | no | `ff20966f519cbf89d2edb7e57b64e0a551200bbb9cf9fd61fc20fbe88119daa7` | `657d0be7caf8a02dfbcfb3c434a106c7215bacb805f37474778a9f68fee4fed7` |
| Task06_Lung | 49 | lung_047 | no | `ea53f4deeb54886beb5eb035b7cc6373d130e5cf2932829499dee5a977593903` | `06aa9285da5228b9c362b262b5a18faf17b5ff505c56adf4d683d4ee795349d9` |
| Task06_Lung | 50 | lung_065 | no | `c58b005ce434cc4df11e76fd77eb9f76851210f5f914ddb9943695c9e7ff8037` | `cb823f9a8dc13e6b45845a33c8b27bc6ec32c470fe8489507d9203055d80c5bf` |
| Task06_Lung | 51 | lung_036 | no | `6c3b95f7c88c19b396912be47d4ecffa5fbefb3a24c56b6aa3b443d484621b29` | `7836e70cb87f82e4b746f03f28a02546c6fc612b993ac3602817a44d13ec6c9d` |
| Task06_Lung | 52 | lung_006 | no | `b0a3579ce2a74806fa49e3f7bd76c1ab71454222b7688ba423a4b50b76b76455` | `dff27ef8ebc856d43962ced4188147b34f4b5fa3c1fce0d206866ff18311dc6c` |
| Task06_Lung | 53 | lung_064 | no | `67990057d97fbf16500ab6097846f5fd62ed458efbd883f2fd6b180c3e323f13` | `c4b737ff0a29c9ea6f42c8864fc37fbe89a9aa1de074eb10f38717f856b8356b` |
| Task06_Lung | 54 | lung_003 | no | `24a3c7a9e931108cadc50133a3797d3102b5ce976719f823f468e4497af00324` | `367a2a44c0f225d0bf3e0c7a25798656abe3b5452b9d4892118655227b6fe743` |
| Task06_Lung | 55 | lung_059 | no | `606153e8b96b3f9041de3f7fc5fc7c3f8c4fea3a8ad7a18abf2b59f0f5cc2823` | `7f8fe7de9256054b3887c4454c785eec448711d128ee8261da1ca16757d34866` |
| Task06_Lung | 56 | lung_057 | no | `82a0919c636f35401ae54b6c8c36935dd9526233113e650038014af01c0326d6` | `a01a762213d4e645f370ee15d0d403f2be4b659d2fe10640205fa07805587465` |
| Task06_Lung | 57 | lung_048 | no | `ec5f8859b189e154d53cc4a82e062d8887dcce7ca21a292ce44ecca6e580d80a` | `756ecba75abd1199194acaefcd6ece8f39f3117181fe9ab89eb9caabd99c8f35` |
| Task06_Lung | 58 | lung_014 | no | `09c149ca17924fb2ae222d2653453ad80f960d05325dbc4796aa707760785c23` | `b71c9e32b939c2e9601e4cafbe4cdc9ae61c9a551fac3c97d49794b098da0cb8` |
| Task06_Lung | 59 | lung_081 | no | `8cafeb0bbb03cec39ac54b3032b84b41bc27024686a42017a5a163a37e37de7f` | `3e3c9022ac41c28b617a69fa94273c1e127206f3bc550aa3df47d0def42d3cf0` |
| Task06_Lung | 60 | lung_058 | no | `d56744b6f93c96f1c290dfa0f4415d595b8f3ba93d6b95998a9e171d015f981c` | `e8353af72fd4c18d8cbf5dfd1cb2db464362555de42a2db85b7863e917594447` |
| Task06_Lung | 61 | lung_075 | no | `6e57d9c22fbfbd3b930f6775044f4ab189fc47c51481fe40f918ae2e30051ba3` | `7806e34ba00aca5de24a0a614a6624565a36846bcc6a737119b3d2e857327ea0` |
| Task06_Lung | 62 | lung_042 | no | `511059e5546816804ba1c6fed679734e5d27d7fc5478729319f3e3558b92a43f` | `895fcf549a5d7d182895895b180d1240016dd934f24976cbaaca50c0734bde63` |
| Task06_Lung | 63 | lung_026 | no | `a251a4aca04a5bb3d30c448742ef6cba7a93d975a80dbdcab93dc248a1e07dd6` | `48e61645cd7fed867c57245581ff00cdc80115eab791dd7ea965f2ed36269f5f` |

### C.4 Spleen training pairs (41; `UPG/Task09_Spleen`)

Archive `Task09_Spleen.tar` `dfeba347daae4fb08c38f4d243ab606b28b91b206ffc445ec55c35489fa65e60` (recorded in `protocol/sources/MSD_download_provenance.json`; not re-hashed in this phase); `dataset.json` `919b07212b67023580b759f54a354ee93e01f26b09112ca4f3aceeed6eaa5b3f`.

| Source | Image SHA-256 | Label SHA-256 |
|---|---|---|
| spleen_2 | `56c3d53d2b3cc2cf3c0eb899b9e94a536ad714cb1534d44dc477956fce49efad` | `5373b5f00f9ac687938e6bea82ce25b136f3e96244bea932b77ce094fb73599b` |
| spleen_3 | `18fcb3df7da91366440dc4e14a9cc814024fce4df73db999b1d32e659ad127f9` | `042169d40c385945f3296779f7dd612b1e7b77945dae2715544963bd414329ea` |
| spleen_6 | `a87dc3971d95257924589cee1993c16ad1edc6f11b5f2e0150b9da06e00d9088` | `1ff245258814cbecec271012fcd688262757819e00cc3cccb242fee7700f9af1` |
| spleen_8 | `a490abc81e9bfbcc2bbb45a962575ca063dac94efd8082db9636fca77eb8fc2f` | `c9ffc9b44b37d02d9280e41a46e208d3e532c555c5eb5a5c28c442c4c94ddb44` |
| spleen_9 | `d85db2ef501f9a27826102b01f0d9f466c7cd32693ef202e6d557d3edb875ae6` | `174b30838d08b73358ed9820bb1595032d823c8de113e85755265f4cb9e26c0d` |
| spleen_10 | `a0ff3c1e61e150220fdea277c7999e8161b82c6eef4c2c737980b745062c08a3` | `d371db0dc59819e614732a563b6ede1cc0d2b7bd23ba7ae03cf138d08e63d693` |
| spleen_12 | `6196cfe8c4739acb3ce69c59ac6ccab348735467826a1451c4ec203ac96848e2` | `8344dd9e5d41714c501ff581b474a884abebf8ce272eacbcd5b790807fd4dc39` |
| spleen_13 | `116b736ffac050a65a17c52e74ad0a4b5104021249853dbc78addfd8d85c115b` | `33d5d0d82b4fc41d3b60641a219e7a4bd381b196f5fd46bd5e5b4d6c198ff2bf` |
| spleen_14 | `d579eb7f941152bd7c8e69115dee27bdd69f0ea56d292a84204ae520712f6a9b` | `490ffb903db819533ae90264b5d4b9245b451421b0bc3d74da752d0b2a8575e1` |
| spleen_16 | `508141d62d2f4e15e711acf1be074fcb23f430a2321302abdca539e4d557dd7e` | `bba8c6f581d1496aa2f4106f367f013e35c61a0dc4252b4523319b48edb1833d` |
| spleen_17 | `966e2d5975d56849926d088054a175de88cad828b8ce04fab0663c079166c520` | `74aa8723e719d165f24a3e45357389010ef1eed4dd4c6ecda5d0a81eae0bc047` |
| spleen_18 | `80222dec1e5573778c6634577d97c94bc502d295c9b159a256bcc1e38e9c5e5d` | `38166f293fcc45c5521423929d2006f95946ae767856fa57d84ab87e9db49adf` |
| spleen_19 | `c9b8971df161334ad5277547353a17d621c32d51b752490f767a7d852e472fbc` | `24f987600b28ee2aafa82f295d00aad0d4589b6db55667749d3d0dec64828c06` |
| spleen_20 | `80dccbde10d5712dd4a01ba3118e01383d15e906ad754e933a8f1d216d068dc2` | `9406121c0146070da6a3c270b78b097ebb20d8c74657ac48e79b36cb163071e8` |
| spleen_21 | `ad43cebe1e798f27bf9a5e10dd55af02eeccc9b469f547807d6581bfdb3ff5a6` | `ac55ce97ed60ca82ae4105d1962cfbda7d17f57652436f6bbc6ea00839f1c7ef` |
| spleen_22 | `e2d12bf008afbbbcde50b3817b63e92fda3593999c944be0b52382b62d8cda9d` | `6400cedfa2e5baf1e9edef22de0a6c6a46b1326eaf9f36da0af5eb6d4faf6c85` |
| spleen_24 | `e26306ee24d5bb10bc36a08cf33674d4b3bce2b7d289d4fa98231398ca2e6007` | `486f67910f1e393bbe4dadceb6921fb922c872704315fb3177843907f857dfd9` |
| spleen_25 | `50fddba988bfabc53ac7b875d8e9891a5c5f33301ff2a40ac2acd8c604dc1659` | `cb38be2bc0503ee77b7325ff7f70434dfd21e492e2758753c1961b5c91f715c5` |
| spleen_26 | `a83b44d395f3b358b212acf5ca09d2841e013f6cf17275a823667ddfde701ddc` | `c852d6a790ed4e68ed71c3153120963794d435f089dd9dd9e00b780eaa1962dc` |
| spleen_27 | `f415da1085d3cbf82347bac3a0ff79003f5babc6b4c091fb6613f700cc48d855` | `93c629a335bbc93c6dc054468375162d2a45097d43d052ff61a2c5d468a75f8a` |
| spleen_28 | `33fd3856277a4b1b0e930c279f4b737e35af9a1ad9910700b0f8a2739aa31028` | `428f1e12a79a05e242d1d367315f5c0ce11d6054cc892f8a274fb23710268c4b` |
| spleen_29 | `c4268c618d40ef35b6cfa1ef7e82cf7d59f678f4c34b89bb0642372b7408086c` | `b2d501eb3b47ea79ce484b65f4c7bfd4fe8d28bc8824f6b6124f708ccabd1792` |
| spleen_31 | `07e5abc733f3381b5c018ab678abd584441fbb554622df959a1cc44cc3e6e584` | `3d0d03ecc9f90e0364d42e5165d05b8408571eae63be624e5769c882b5d2c2f1` |
| spleen_32 | `3867eccb651e47779ecc5c90375a228cc0e7c7cb8ff9bc14511ff3de1df54742` | `6233211e0d5ab77a03052c517dca94eb2165f8db9ff04467e4002516c8b71a09` |
| spleen_33 | `74076173f917d42009d209a7b354aeda9b96a87c3cac9cc3478aae28b2f9cacf` | `62f7d43de84a2064ff250a3b4796f823dd9619766d7fcba8c5e83e360d5154ed` |
| spleen_38 | `a6ee739b6279ba2d83799462ea6d1fb07b350bb933950bd2c89fc908f9ec36d5` | `d2b47887fd31a07b5dd9a23a61b2fef0efd5c19a3f44b26a832511d32313be23` |
| spleen_40 | `583af7a45335cf0c81e0a3373e319f11494697276b0929ffdf82254a21e1711b` | `6fc53f1008b1d906acb2effd438d09b9fe9612df4c590c5a6e090e67b636c8ee` |
| spleen_41 | `3fcd6e98d14ffc6d35e9d75f60ff564892b97e17c5a91ccc8e416b719bb3ec5e` | `025dd2b3845bda9c0251e34abbabefe03a538de548abcdc6eafb739a76a5c0aa` |
| spleen_44 | `1775e6f91d3b43ad9ab2047d4a308ed9052aca454b44856ead7f2d457db75aa5` | `b6479cbf3e8aa9c7ddcc29e65c8bc7301c8e1bd642bae4441e1aa6fbdb48e879` |
| spleen_45 | `d78d7d6a7b695d47aac7fbe618690cab007e7a295cc9077b73d4c964f3fe5c69` | `b81a02f03a217c4c94b51518439047f6379803aed56add87475e7a43b6e2bcf1` |
| spleen_46 | `1dc87026596e782c25de81ab171cd2b456a8e2c76e304949e9318451406c8edf` | `eaeeb890732d1f1e8f8e3d717bd188bf4fe97f85c13fb3484194fdb349c21f2d` |
| spleen_47 | `911736a1e9246ba706c13b1ca746b91166fc6181c2e3f17c241d506ac47493f6` | `8a5b79c247b9f9ee135c0ceac6353163b8d774eca60e91fe8aec27d58a181fc6` |
| spleen_49 | `62f0dcdde9b9259df1f7de93b55bb9f007f6cbb10304e39c019e3cd35a06a8f4` | `50c99cafa6baa2f6d7b8be67db3293194f8ae0a55c69fd323e63e8f93012582e` |
| spleen_52 | `689d690d0fc10324c2a5ef3b0c883d07a9412619f69e0475b0b8cbabb75fd5cb` | `e5c7f3911780a1fb908d279bf279d58dcb70176f7dd82134144fa54d693bdb6d` |
| spleen_53 | `0aa011c812ceefa5d636257a950030578cb42ff72c5cf8f882f4fdecf01a4a97` | `63441a86a8fcf7548c6be8b8009d340912bf22fdc75d5390eb9e9c76acb97b8c` |
| spleen_56 | `78338b0015e5f4da8914e89147344cb9e0f6580237a654c70b3b24e85d87c9e2` | `5df8d757e4ca841dbe0dbf37264cf4a4cc9a3fcc3f1a8889da266ea0c03ee156` |
| spleen_59 | `c135d9132d1ae763142eeaa50bf2f79e46ca8c700b8f7e0d12d53f535b557325` | `1f59345e846facb67d988bf36a95c958d394d25dc3110c3edeb8c87e4d974916` |
| spleen_60 | `e2afa73a905a14a3c1a09f98916acfad7b3076b1a8046d08e74a41d18bb994b8` | `610e1b04b2cbb516796510764a21178cdf9a2ff82b5ffc220e58c1aabee7ac2a` |
| spleen_61 | `e6c77898bce8b4c5e175ab59ca565cbd959162db69a663fb6f5fd25717218522` | `54925174b49c80bcee939ebce967b48dfe75814f05212020046bdf6cfd2626d6` |
| spleen_62 | `60455ef75f2dbbef3046c454ee1f1d950d97d4cbd11bcda16fe53a9268b44275` | `0d633d8b1b330a56df1ee7770def7b112e990d031d8fe63b525cd0bdf14e3b09` |
| spleen_63 | `46dfda9dac8c4abe5d88591b2afb610675a910ab5ab58244dd81d40a764317a6` | `d9f3d1556d24975dbe956b2aa6edeccda661d348be9e5acb9f46cd04666fa98e` |

### C.5 Hippocampus selection (24 of 245; `UPG/Task04_Hippocampus`)

Archive `Task04_Hippocampus.tar` `282d808a3e84e5a52f090d9dd4c0b0057b94a6bd51ad41569aef5ff303287771` (recorded in `protocol/sources/MSD_download_provenance.json`; not re-hashed in this phase); `dataset.json` `5ad98d4c7146d434badcdf4051d9ca98291056fc66083bee7904fdbceb0c356e`. Pool: the 260 training pairs minus the 15 excluded volumes of Section 7.6. Selection key: SHA-256 of `RadAccord-revision-2026-12-multilabel-v1|Task04_Hippocampus|BASENAME`, ascending, ties broken by basename; computed once on 2026-12-01.

| Rank | Source | Selection key | Image SHA-256 | Label SHA-256 |
|---|---|---|---|---|
| 1 | hippocampus_320 | `02cf4e77e5e4833905a2838ce051ec3769463474a2d4efd37cf8b954261e63e3` | `2dc26e26ae7032f3247f1a5633a8252dd1e2c5dd5dbd09b3bd3164c7110950d2` | `bb90d6a3344ef513a50ef7946788e4cc72ea623739dd528a1295d705725195db` |
| 2 | hippocampus_026 | `0348d8e8b208a1f5ab49b94369e254535eb9f9d5745d160a1c2d9949b9a2da5f` | `decefd23f06e2dd420adfc86ed82917a04b87d04a69c49ed3b010b0cf1777900` | `9cac32faccd6ce9fb479d3fc5d5e4174a343cefd38a5a49aaec55744d1366b49` |
| 3 | hippocampus_257 | `073291b1c13adca7b557603768c90ee2ca49b5d318921cb22af64ed63db67684` | `ff257ef42b74eb3e0872356e44663079aaf1955cf847c4f96a5abe7ccfc4d83a` | `f7ec1b41cab50820d0565e12a4f56c2df0288ff4c1e6600642a30c0310751fbd` |
| 4 | hippocampus_087 | `07777d967632763bdb487555395e5d3a69945470d2c5561217b5ae918f9d7414` | `b302c32408f5af7a92cec2625e879c16069ecc55b0d55cbd202d6cbccbd0ba41` | `ba9a57a03305e6b54e19d2dcce30a12c517927d07566fb9b2669d51958917a37` |
| 5 | hippocampus_045 | `078e8b2f5bff73a8d840b4040266b55d728d90b07beb8388eb49ea65f92ccce9` | `01a820648474f97634f51b8a84ec2d81eee696c38a9ca227a4646c65256f13e3` | `94efaf9b3bb8849245fb0645b2347496f0b444b8ddae816db3d05a04d0704e34` |
| 6 | hippocampus_166 | `098d5ea9ecbe2e57897d135741aaa49174d55e846b8a3e88e3c4929a2db63800` | `0a06c8c2517e6769f456440356edfd4285cb3e40c6bb86649266640e5fa562e7` | `c3af459329a2851b3e444e796260ec9bbedacb022ab67c19b2618eeb24f5d164` |
| 7 | hippocampus_189 | `09f47a9e354c916847a073d22c5b9d672790d5dfb13c116b58a37526160921f4` | `d2c5797d19f77fc35b868efa1a88e5352176742741c9f7ec93cfd74ae22b43f5` | `0c9a5e6889806dbc3e212e1064f604665e24400ff73e2a1dd0c118bd21339929` |
| 8 | hippocampus_143 | `0a025d59e4cecb0e854fd80a7a7183dab20b2f2a3c857c6ef3d02a9d9898c0a8` | `b8960bc8939f37323dfa2aad8be2d93382fbec8ddf16ab46a62dcdae2bd4b23f` | `0fd286fdae4b79bf8bfa80e370f37475f6d908ceed98ea6614137413f440f875` |
| 9 | hippocampus_052 | `0c34a65c698c19f50a4ca93b03efec7b654abd921dc37becb1d2e508f8ef5b59` | `312e7ca5227682207799bf8d827996851ae9b5c6c8defd4b72935b8e74fb98f1` | `77ec4c3c022328fedf999254d830440e8f058594c94d86cc549d16ff93ae4948` |
| 10 | hippocampus_074 | `0c493788aec4599a74e74ce5f0bd3c3b41792b0cf571b41224d43aaa78b6ef36` | `da0492da6ea305d106f4bfcff66a3ee26ad03156c42708496d29528df9e7523e` | `091008cd28ac833c785decc9869386ee977f0d259f1d84eec7147ee283dfe079` |
| 11 | hippocampus_368 | `0de1986fe0ebfb84fc1fd51bbc5820fa919b332e1e57eb9fed5ebf7a9aca0102` | `9efbab7df0ef28d8a8736003698d806be2605a52cbeca0fcc87842bf9ab08866` | `e35bb65d211bd41399a79aa2a911dec78dfcb8277f1cdf0baca06cd54a3fb2f0` |
| 12 | hippocampus_373 | `0e16d0f8959731d19268a2a3be3ccb7faa887f66de0a25597381f2197b857d87` | `653744b6c9b6e77cbe242569fc49d856a24df7edc4ae517af030586e9d26411b` | `40ca56b4a881e34d4c02dd62dd09c7a015f407d486489e3000b1b83fc9d9a557` |
| 13 | hippocampus_123 | `0eddccb0295d0765ef78a9e0ac87706693b17a378ff834e5d6046e3cdbe30c19` | `2ed648043b780cec73d8cb9c5146f3b7fdcd17c1f314f5ac96ce5fdf469e493b` | `bb3da30509efa4d7165edf527fb151449ace19deb09718f055653ac998daf97d` |
| 14 | hippocampus_019 | `1044660f26701d32892c274a8878c45915804b8c81241d269c7192ead4cb676a` | `c78f2fb12964e9aee54c2c52c34375090be6309c61a5e2843514e9eb672401d6` | `cf4ae2be9020c848a3d811cc7855e854c6583c000083c95eb23e0f86b2e99e63` |
| 15 | hippocampus_317 | `119d4ec163fcd2e2d2380e550fb30cb1e2744917ca95b5de16c496c998de6037` | `a6234e710e01df37e0cae12aade2ddd9a47401ce7fa8711f28a0e30062580c5e` | `6cd2e60aefd9d1a1c98055b9d481c42376c54d64a5939c2bab56e56bf20f8cbc` |
| 16 | hippocampus_195 | `13b9c7ed80f1585507d83bc8a4cb46a2a29886636da656be3a1888d09bb386f7` | `aca973fc97170a5c24b0c5e1d9d2f474901b0b08c900b2ff5e8bb74d72028935` | `de95aeb99eee70036154eadc050591a7af3fb61e009cbe06c9eb85a27b38d5cb` |
| 17 | hippocampus_180 | `13fce46ce5018d6fd80bc2872de8fb4150880d1fda8eacec16250c17f0a09fe5` | `a01d67bdaee58d4c8174228d9db92cea056d5943681b522f311e5f16717267b7` | `29a5438cfaa63b6869ae57a87235bd63b1b91019be072b2d0dda8d2782600a32` |
| 18 | hippocampus_305 | `1487c6d41a18aa0f074fff281b87c6d48b8a5e290682337cc6d8b9167650b57f` | `5c11dffcc73e37cefcb0ce5feb763c830cb514830f3660eaab2a587afba50b8e` | `761ad364305dface0d64c3df1eda2993fa17469708f071688c5694476f747ce3` |
| 19 | hippocampus_269 | `15f9f303b9e6ae488aa470ed005beb51510a174ea63c5a672a5d39d345ff5748` | `67427b1e3ed09edee536fc2a7409197b7ce11b0a8109cc9a9215ba0c7fe46a64` | `7a17ff7400fe94221a877f5156efe105723f225ae86917aa2c03664a3f7af420` |
| 20 | hippocampus_298 | `172e4631776aaca68f868cb957fbc89b40f2e461f15d8e017f84751aa2da34e2` | `b9f6a740a40b8fa5bc008c3b45b7c70b2b0058c64a055657b20900eb0546a3a3` | `fc989f02b605026cb654033b5da41df5712b794b0b41a733456e80fd35c2b47a` |
| 21 | hippocampus_067 | `192393b0584f2fa8fccd77c7a8226ffbd906e92eb05ff8a5c4c5168254295b10` | `00df309f9e45c244405734011c830a1311b110e945406999c6922d49ccd1e5c2` | `ca96176879775f4d83605b73469abe83c48090f5ac67673d72aecc23ffe9c6e5` |
| 22 | hippocampus_181 | `1924267436d9968947398464fcfe88ad73120dcabe2a5699765c830ab507b4e3` | `8808c1fa98455029200fe4b927a80e23ae39b7f9e3e8e8c03fcfe767e4da9a93` | `a88afaced6da6d67762f390ec23edc94d6a3ffc6dc32f2c25d6e76b42da83a29` |
| 23 | hippocampus_340 | `19c9a74445263245c9b3f551acc095957122e97fba7dc3285e10499a40a9bf8b` | `9dcf47a3ab3f10a1ef0247329026f2839568cb12cd5b8b976f597d6b4f90c222` | `6053330729d12c026591f4b0a430dd0e752f2017a320256d1c884cdacf6c0316` |
| 24 | hippocampus_177 | `19e84e45656c9d2bd7c0c54ce7cb060519d789044f9eae69cdc39d8c2cb263ac` | `54add0bd8541b3cac85110fc7557819804ecba88e6eb48650dc8ad2acdf0284a` | `6420db93d9ddc70708694c1c2e0473ce4bf5b258b76d4afab2fe65683b172766` |

### C.6 Other recorded files

- `VAL/work/mirp_native_coverage_development.json`: `bb6866e6c65e0c6ec5b9eae2c745a995ee7dd17b6b3b599212f9f3d7795a47f7` (private two-scenario dispatch-test record [02 §2.2]).
- [03 App. A] source file of `analyse()`: `ebce4aafda5004e236bc8d3d26f4872cac8d5ae4b575d076cf49b4e578053762` (private temporary working copy of the source-only recomputation).
