# Results of the tie experiments (protocol `radaccord-ties-2026-12`)

The protocol, its freeze record, two independent timestamps and the list of deviations are in [`protocol/ties_2026-12/`](../../protocol/ties_2026-12/), the programs in [`scripts/ties_2026_12/`](../../scripts/ties_2026_12/) and [`tools/`](../../tools/). No result here is pooled with, or replaces, one of the earlier experiments.

The records are public and path-free. The raw output of the jobs and the images are not copied here; `attempts.csv.gz` binds each raw output by SHA-256.

## Records

| File | Experiment | One row per |
|---|---|---|
| `prostate_pyradiomics.csv.gz` | A | patient, target spacing, zone (`roi`) and input; `planned settings` is RadAccord's check of the reference with divided intensities |
| `prostate_mirp.csv.gz` | A | patient, target spacing, zone and file format |
| `sources_pyradiomics.csv.gz` | B | Heart MRI or Lung CT source, target spacing, divisor of the intensities and input |
| `sources_mirp.csv.gz` | B | source, target spacing and divisor |
| `libraries.csv.gz` | C | label map and target spacing |
| `converter.csv.gz` | A | prostate scan: the voxels that dcm2niix returned, compared in the stored and in the reversed row order |
| `scans.csv.gz` | A, B | scan or crop: spacing, size, obliquity and largest intensity |
| `copies.csv.gz` | A, B | scan or crop, job and file format: whether writing and reading changed a voxel value or a header number |
| `attempts.csv.gz` | A, B, C | attempt of a job, with times, exit code, kind of failure and hash of the raw output |

## Results

| File | Content |
|---|---|
| `summary.json` | every reported number of A to C and the outcome of each prediction (`analyze.py`) |
| `survey.json` | every reported number of D (`survey.py`) |
| `recomputed_summary.json`, `recomputed_survey.json` | the same numbers from two programs that were written after the freeze from the protocol alone and share no code with the first two (`recompute.py`, `recompute_survey.py`) |

`example_slice.py`, also written after the freeze, selects the patient and plane shown in the figure of the article by a rule stated in the file.

## Checks outside the protocol

Four short programs were written after the freeze: two support the practical advice, one explains false alarms of RadAccord, and one injects faults at the prime targets. They test no prediction.

| File | Program | Question |
|---|---|---|
| `check_bin_width.csv` | `check_bin_width.py` | Do features stay the same if MRI intensities and a fixed bin width are divided by the same power of two? In all 76 regions, the 75 texture features of PyRadiomics were identical bit for bit, and the 18 first-order features differed only by the factor that their unit implies. If the bin width was not divided, at least 74 texture features changed. |
| `check_grids.csv` | `check_grids.py` | Which grids do TorchIO, MONAI and SciPy build, and does a change of the voxel spacing by one part in ten million change them? With TorchIO, it changed the number of planes on 36 of 52 axes at the usual targets and on none at the prime targets. |
| `check_false_alarms.csv` | `check_false_alarms.py` | Why did RadAccord report 133 of the 1140 NIfTI copies of prostate scans as violated at 1, 1.5 and 2 mm? In all 133, it expected a grid one plane larger, because it calculates the voxel spacing from the rounded axis directions of the header. With the stored spacing, read by one line changed in memory only, none of the 1140 was violated. |
| `check_injected_faults.csv` | `check_injected_faults.py` | Does RadAccord report faults at the feature input once the target spacing has no mask tie? The seven faults of experiment E5 were injected into the 48 resampled PyRadiomics pairs of the primary sources. At the usual targets, all 384 inputs returned the state that E5 had recorded (105 faults violated, 231 unavailable). With the planned settings, all 336 faults were violated and all 48 controls satisfied at the feature input. |

## Columns that need an explanation

| Column | Meaning |
|---|---|
| `changed_voxels` | voxels of the resampled mask that differ from that of the reference input of the same scan |
| `changed_at_near_ties_only` | those of them whose center is within 0.0001 but not within 1e-9 source voxels of a face |
| `undecided_voxels`, `undecided_voxels_exact` | voxels in which rounding can decide between ROI and background, at ties and near-ties or at ties alone |
| `inadmissible_voxels` | voxels with a label that no rounding explains |
| `equal_features` | features identical bit for bit to those of the reference; the values themselves are written only for the reference and for inputs that differ from it |
| `state`, `coverage` | RadAccord's sampling state and coverage of the input |
| `ambiguous_…`, `violating_…` | the largest count over the checkpoints of the run |
| `listed_axes` | axes that `plan_spacing.py` lists for a size tie or near-tie before anything is resampled |
| `planes_z`, `planes_y`, `planes_x` | size of MIRP's target grid |
| `audited_as_in_the_file` | 1 if the run that RadAccord checked had the grid and mask of the file |
| `differ_at_ties`, `differ_at_the_border` | voxels in which the implementations disagree, away from and at the outermost source centers |
