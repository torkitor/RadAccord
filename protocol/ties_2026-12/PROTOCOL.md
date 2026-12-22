# Protocol: rounding ties in resampled radiomic inputs

| Field | Value |
|---|---|
| Protocol ID | `radaccord-ties-2026-12` |
| Status | Frozen by `freeze.json` in this folder, a commit on branch `revision-2026-12` and the tag `ties-plan-2026-12`, pushed before any confirmatory run. Two timestamping services date the hash of `freeze.json`. |
| Evaluated software | RadAccord 1.3.0rc1, unchanged (commit `67b0616`), with PyRadiomics 3.0.1 and MIRP 2.5.0, both unmodified. `freeze.json` lists the packages of every environment (for the analysis environment, those that the programs use) and the hash of every program. |
| New code | `tools/plan_spacing.py` and `scripts/ties_2026_12/`; it calls the evaluated software and changes nothing in it |

This is an author-run computational study. It is separate from the primary evaluation and from experiments E0 to E6 of `protocol/revision_2026-12/`: no result is pooled with theirs, and none of their results changes.

## 1. Questions

In the primary evaluation, 56 of 96 resampled pairs stayed unresolved. Post hoc analysis traced them to ties, in which rounding decides the result: mask ties in 33 pairs of PyRadiomics and ties in stored intensities in 23 pairs of MIRP. This protocol asks:

1. Do inputs that describe the same scan, such as copies of it in other file formats, give different resampled masks and features where a tie exists? Do masks change anywhere else?
2. Does RadAccord flag the inputs whose masks change?
3. In how many public CT and MRI series can ties occur at usual target spacings?
4. Does a target spacing chosen beforehand remove them?

## 2. Definitions

**Pair.** One source, one target spacing and one engine. A pair is *unresolved* if RadAccord reports `indeterminate` or `unavailable`. **ROI.** Region of interest.

**Mask tie.** The center of a target voxel lies on the face between two source voxels, so nearest-neighbor sampling of the mask may take either. A center on the outer face of the last source voxel may take its label or background. A center within 1e-9 source voxels of a face is tied; one within 1e-4 is *nearly tied*, because a header stored in 32-bit numbers can move a center by about 3e-5 voxels.

**Size tie.** The field of view is a multiple of the target spacing (within 1e-9 target voxels; nearly, within 1e-4), so the number of target voxels, which is rounded up, may come out one too high. On a grid that shares its center with the source, as MIRP builds it, every sample then moves by half a target voxel. On the grid of PyRadiomics a size tie does not change the mask.

**Mask ties of MIRP.** MIRP interpolates the mask linearly, rounds the result to six decimals and counts 0.5 as inside. Where a target center lies on a source face of its centered grid, the value at a straight edge of the ROI is 0.5. The mask can then change on the same grid, but only if the header moves the center by more than about 5e-7 voxels.

**Ties in stored intensities.** The exact result of an interpolation can lie midway between two neighboring 32-bit numbers, so that rounding decides which one is stored. Neighbors differ by 0.00006 just below 1024 and by 0.00012 from 1024 on. RadAccord compares MRI intensities with a fixed tolerance of 0.0001. It therefore abstains at such voxels if the value is 1024 or more. For CT, MIRP rounds to integers and the tolerance is 0.

**Rule for mask ties on the grid of PyRadiomics.** This grid starts at the outer corner of the first source voxel. Reduce target/source spacing to P/Q. Ties exist only if P is even, and lie on the target planes m = (Q-1)/2 + kQ. PyRadiomics does not resample an axis on which the ROI has a single slice.

**Prime targets.** Write the source spacing in micrometers as A/B in lowest terms, and let the target be T micrometers, where T is an odd prime that does not divide A. Then mask ties and size ties on this grid need an axis of at least T source voxels. On a centered grid the same holds for all planes but the central one, which can be tied at any target. On a grid that shares the center of the first voxel, ties need more than T/2 voxels.

**Usual and prime targets.** Usual: 1, 1.5, 2 and 3 mm. Prime: the largest prime number of micrometers below each, 0.997, 1.499, 1.999 and 2.999 mm.

**Planned settings.** Prime target and, for MRI, intensities divided by one power of two for the whole collection, the smallest that brings all of them below 1024. It is 4 for the 20 Heart MRI sources, whose largest intensity is 2171, and 2 for the 95 prostate scans, whose largest intensity is 1913. The limit of 1024 follows from RadAccord's tolerance. The division changes neither masks nor relative precision. It does not remove ties in stored intensities but keeps their effect below the tolerance. CT values are not divided.

**Admissible labels.** `admissible.py` lists, from source labels, spacings and target alone, the labels that each target voxel can take: that of the source voxel that contains its center and, at a tie or near-tie, those of the voxels that meet there. It describes the grid of PyRadiomics and was tested against exact fractions.

**Feature change.** An absolute difference of at least 0.10 of the interquartile range (IQR) of the reference values, the threshold of the earlier experiments. Features without spread or with a value that is not finite are left out and listed.

## 3. Experiments

**A. File formats in prostate MRI.** Source: the 98 patients of the PROSTATEx collection with public expert masks (DICOM segmentation) of four zones, namely peripheral zone, transition zone, urethra and anterior stroma, read from the Imaging Data Commons. Three patients, those with the smallest SHA-256 of their identifier, served for development and are excluded; the other 95 are analyzed. Each patient has one T2-weighted scan, the one that the segmentation refers to. It is used whole, in 32-bit numbers. Reference: the original DICOM files. Copies: NIfTI, NRRD and MetaImage files written and read by SimpleITK, and the same scan with reversed row order, which the converter dcm2niix produces; `check_converter.py` checks this for the 95 scans.

PyRadiomics extracts 107 features per zone (linear interpolation, 32 bins, defaults otherwise) at 1, 1.5, 2, 0.997, 1.499 and 1.999 mm. Intensities are not divided, so that the reference is the scan as published. RadAccord checks the reference and the NIfTI copy. At the prime targets it also checks the reference with planned settings.

MIRP (linear interpolation, anti-aliasing, 32 bins) receives the NIfTI and the NRRD copy at the same six targets, and the masks of both files are compared. At 1 and 0.997 mm only, because of the duration, MIRP runs again on both files for its features, and RadAccord checks the peripheral zone. For this check MIRP receives the image and mask as objects in memory, as in the native evaluation, because RadAccord can abstain when MIRP itself reads an oblique NIfTI file: the spacing calculated from the rounded matrix then differs from the stored one by about 1e-8 mm, more than it accepts. Grid and mask of this run are compared with those of the file.

**B. Equivalent inputs in Heart MRI and Lung CT.** Source: the 10-mm crops of the 24 primary sources (12 Heart, 12 Lung) and of the 59 remaining ones (8 Heart, 51 Lung). Nine changes that leave the scan the same: padding of 3, 8, 12 and 20 instead of 5 target voxels; four rotations of the stored axes, (0, 0, 5), (0, 0, 20), (10, 0, 0) and (7, -12, 25) degrees about x, y and z, that image and mask share; and a NIfTI copy of the last rotation. PyRadiomics (32 bins for MRI, bin width 25 HU for CT) runs at 1.5 mm (linear) and 2 mm (cubic) and at 1.499 and 1.999 mm, for MRI also with planned settings. RadAccord checks the unchanged input. With MIRP, RadAccord runs at 1.499 and 1.999 mm, for MRI with and without division; its states at 1.5 and 2 mm are those recorded in the earlier experiments.

**C. Implementations.** Eleven nearest-neighbor implementations of seven libraries resample the same labels to the same grid, that of PyRadiomics, at all eight targets: SimpleITK 1.2.4, 2.0.2 and 2.5.3, TorchIO and ANTs, which rest on ITK; two functions of SciPy, NiBabel and nilearn, which rest on SciPy; and MONAI in 32 and 64 bits, which rests on PyTorch. Inputs: the 95 zone maps of experiment A as NIfTI files and the 59 masks of the remaining sources.

**D. Archive survey.** Source: the index tables of the Imaging Data Commons, release 26.0.0. Every CT or MR series that is a regularly spaced volume of at least 8 slices is included; PET is reported apart. In-plane spacing is used as stored; slice spacing, a difference of positions, is rounded to 0.00001 mm. **Main outcome:** the share of series, for CT and MR separately and as the mean over collections with equal weight, in which every region that extends 30 mm along the axes contains a tied or nearly tied plane at a target of 1 mm on the grid of PyRadiomics (30 mm separates a lung nodule from a mass). Along an axis shorter than 30 mm, one such plane anywhere on the axis is enough; the share without this rule is reported as well. Secondary: the other seven targets; at least one such plane; at least one exactly tied plane; every plane of an axis tied; size ties and mask ties of centered grids; mask ties of grids that share the first voxel center; the share per series and the median over collections; one series per patient, that with the smallest identifier; series with a segmentation (DICOM segmentation or RTSTRUCT). The share of oblique series is given as well.

## 4. Predictions

| | Prediction | Refuted by |
|---|---|---|
| P1 | No mask resampled by PyRadiomics (A, B) or by the eleven implementations (C) holds a label that is not admissible. In C, voxels at or beyond the outermost source centers are counted apart, because libraries differ there by convention. | one such voxel elsewhere |
| P2 | At prime targets, no file format, padding or rotation changes a mask of PyRadiomics in A or B. | one changed voxel |
| P3 | At 1 mm, the NIfTI copy changes at least one zone mask of PyRadiomics in more than half of the 95 patients. | 47 patients or fewer |
| P4 | With PyRadiomics, RadAccord never reports `satisfied` for a reference input whose mask changes at a tie. | one such input |
| P5 | Each of the 76 pairs of remaining source and target that PyRadiomics left `unavailable` at 1.5 or 2 mm (Heart 8 and 8, Lung 27 and 33) changes its mask under at least one of the nine changes. | one pair that was compared under all nine and never changed |
| P6 | MIRP's grids differ between NIfTI and NRRD only along axes with a size tie or near-tie. | one other axis |
| P7 | Of the 59 remaining sources, no pair is `unavailable` at the prime target alone, and at least 85 of the 94 pairs that were unresolved before are `satisfied` with planned settings. | one unavailable pair; or ten of the 94 that ran and are not `satisfied` |
| P8 | In A, RadAccord reports `satisfied` with planned settings for at least 342 of the 380 zones (90%) at each prime target. | 39 zones that ran and are not `satisfied`, at one target |

Each prediction ends as *holds*, *refuted* or *open*. It is open if nothing refutes it but comparisons that could are missing.

P1, P3, P5, P8 and the second half of P7 are the tests. P1 can fail in every voxel, because each has to hold one of the admissible labels, most often a single one. The obliquity of the 95 scans was known and largely decides P3 (Section 6, item 4). P2, P4, P6 and the first half of P7 are consistency checks that can hardly fail: P2 follows from P1 where a prime target has no near-tie, RadAccord and `admissible.py` find ties at the same centers, a header moves the number of target voxels by less than the limit that defines a near-tie, and the crops are too small for a mask tie at a prime target. Two further checks have no evidential weight: the MetaImage copy, which stores all header numbers in full, must change nothing; and RadAccord must not report `unavailable` at a prime target if the ROI has no tie. The NIfTI copy at a target without ties, with the same rounded header, is the negative control of question 1.

Four weaknesses are expected and will be counted:

1. RadAccord reports a false violation for some NIfTI inputs at 1.5 mm (Section 6, item 6). A violation counts as false if the mask is that of the reference and no feature changes; other violations are reported apart.
2. RadAccord calls a center tied only within 1e-9 voxels and for the header that it is given. An input with near-ties alone can be `satisfied` and still change when it is saved as NIfTI. The number of such inputs is given next to P4.
3. With MIRP, RadAccord checks the run on each file against the grid that belongs to this file. It can therefore verify both although their grids differ. Patients whose checked run had another grid or mask than the file are counted apart.
4. PyRadiomics' grid starts at the first stored voxel. At prime targets, reversed rows are expected to change features in nearly every zone. At a target that divides the field of view, they are expected to change almost none in zones without mask ties, such as at 1.5 mm for a field of 192 mm.

No prediction is made for the size of feature changes, for the number of masks that the NRRD copy changes at usual targets, or for experiment D.

## 5. Analysis

`collect.py` writes the public records of A to C, `analyze.py` computes every number of A to C and the predictions from them, and `survey.py` computes D. The states at 1.5 and 2 mm before planning are those of the earlier experiments.

**Primary endpoint:** the number of the 95 patients with at least one zone mask of PyRadiomics changed between DICOM and NIfTI at 1 mm and at 0.997 mm, with exact 95% confidence intervals.

**Secondary endpoints of A:** the same for the other targets and file formats, for oblique and other scans and for each combination of spacings; changed voxels as a percentage of the ROI; changed features per ROI, separately where the mask changed and where it did not; features whose intraclass correlation, ICC(2,1), is below 0.75 or 0.90 or has a lower 95% bound below 0.90; features that change with reversed rows, by ties and field of view, and from a usual to its prime target; states of RadAccord against ties and changes, and with planned settings; patients with a tie or near-tie at each target; false violations; for MIRP, grids, displacement, masks that change on the same grid, and features (Moran's I and Geary's C apart, because MIRP estimates them from random samples).

**Secondary endpoints of B:** changed masks, and features by state and by mask change; states before and after planning, for the prime target alone and with division, on the 94 previously unresolved pairs and on all 236; features that division changes; features that change from a usual to its prime target. The 24 primary sources are reported apart. **C:** inputs and voxels in which implementations differ, within a program and in all, at ties and at the border.

The IQR is taken across the patients for each zone and target in A, and across all 20 Heart MRI or 63 Lung CT sources for each target in B. Patients and sources are the units of inference; ROIs, features and voxels are only counted. The confidence intervals describe the collection, not the rule, because patients scanned with one geometry repeat one condition. There is no power calculation, because all available patients and sources are used. A second program, written after the freeze and sharing no code with `analyze.py`, recomputes the reported numbers.

Every job runs once, with a limit of 3600 s. A job that fails is reported and not replaced. An attempt that ends through an interruption or a lack of memory may be followed by one repeat, and both are recorded with the kind of failure. Masks are compared before and independently of the features. An error in one input removes only the comparisons that need that input. Denominators are the planned numbers: 95 patients in A; 8 Heart and 51 Lung sources, and 12 and 12 primary ones, in B. A patient or source with a changed mask counts as changed. One without a change counts as unchanged only if every planned comparison was made; otherwise it is reported as open. Deviations are recorded in `DEVIATIONS.md`.

## 6. What was known before the freeze

1. **Primary sources of B.** A pilot had shown their outcomes under the eight changes other than the NIfTI copy: 33 of 33 `unavailable` pairs of source and target changed their mask with PyRadiomics, 15 of 15 `satisfied` pairs did not, and no mask changed at prime targets. NIfTI and NRRD copies of the rotated crops changed 12 of 12 Heart masks at 1.5 and at 2 mm, and 4 of 12 and 5 of 12 Lung masks; MetaImage copies and prime targets changed none, and a moved origin changed 0 of 24. Reversing one axis changed the number of mask voxels in 9 to 12 of 12 sources at prime targets. With PyRadiomics at prime targets, 17 of 24 Heart pairs were `indeterminate`; with intensities divided by 2, all 24 were `satisfied`, as were 23 of 24 Lung pairs without division. MIRP had been run on all primary sources at 1.5 and 2 mm only, where all 24 Heart pairs were `satisfied` after division by 2. The settings planned here had been run on four primary crops (16 of 16 pairs `satisfied`). Only the 59 remaining sources are confirmatory in B.
2. **Remaining sources of B.** RadAccord's states at 1.5 and 2 mm, the tied planes and the number of ambiguous ROI voxels were known from the earlier experiments. The masks had not been compared under any change, and nothing had been run at prime targets.
3. **Development patients of A.** With PyRadiomics at 1 mm, the NIfTI copy changed masks in 3 of 3 patients (12 of 12 zones, 8447 voxels) and the NRRD copy in 2 of 3; at 2 mm, in 3 of 3 (9 of 12 zones, 2021 voxels, of which 758 at near-ties alone) and 2 of 3. At 1.5 mm and at the prime targets neither changed a mask, and MetaImage never did. For the reference, RadAccord reported `unavailable` in all 24 cases at 1 and 2 mm and `satisfied` in all 48 at the other targets, with planned settings in all 36; for the NIfTI copies at these other targets, 47 were `satisfied` and one `violated`. Reversed rows changed 21 to 86 of 107 features in every zone at prime targets, and at most 2 at 1.5 mm. MIRP's grids differed in 2, 2 and 1 of 3 patients at 1, 1.5 and 2 mm and in none at prime targets. In one patient at 1.5 mm, a urethra mask of MIRP changed by 13 voxels on the same grid. In one patient at 1 mm, RadAccord verified both files although the grids differed. In another, the checked run gave a mask of 27,741 voxels, the file one of 27,743, and RadAccord was `indeterminate`. dcm2niix returned the same voxels with reversed rows in 3 of 3 scans.
4. **The other 95 patients of A.** Series description, manufacturer, number of slices, obliquity, file size, number of segments and the largest intensity had been read, and a check had confirmed that all files can be read, that no zone is empty and that all intensities are finite. 93 of the 95 scans are oblique by more than 0.1 degrees (median 11.9, maximum 31.3 degrees), and 75 have an intensity of 1024 or more. No spacing and no resampled mask had been seen. T2-weighted prostate scans commonly have voxels of 0.5 x 0.5 x 3 mm, so ties at 1 and 2 mm were expected.
5. **Earlier prostate scans.** In experiment E2 of `protocol/revision_2026-12/`, 27 of 32 T2-weighted prostate scans of the Medical Segmentation Decathlon were `unavailable` with PyRadiomics at 1.5 and at 2 mm. That collection and PROSTATEx come from the same hospital; whether they share patients is not known.
6. **False violation.** In one development patient, RadAccord reported a violation for a correct NIfTI input at 1.5 mm. It recomputes the source spacing from the rotated header matrix, whereas PyRadiomics uses the stored spacing; where the edge of the crop region falls exactly on a grid line, the two differ by one plane. The evaluated release is not changed.
7. **Features without a mask change.** Header rounding can also move an intensity across the edge of a gray-level bin. In development, features changed by up to 0.16 IQR at 1.5 mm and by at most 0.03 IQR at prime targets although the mask was the same. The second half of question 1 therefore refers to masks, not to features.
8. **Implementations.** Generated volumes, six primary masks and the three development patients had been examined: up to seven different results at usual targets, and at prime targets differences at the image border only, 732 voxels in three label maps at 0.997 mm.
9. **Survey.** The definitions of the tables, the number of eligible series (169,773 CT, 96,526 MR and 4,555 PET) and the distribution of obliquity had been read, but no spacing.

## 7. Limits stated in advance

The experiments show which inputs change, not which result is right: at a tie, the definition of nearest-neighbor sampling does not say. File formats are tested in T2-weighted prostate MRI of one collection and in rotated crops, always written with SimpleITK. A file format has an effect only if some digit of the header changes when the file is written and read, which mainly concerns the axes of oblique scans. The survey therefore does not give the share of series that would change on conversion; it counts series in which ties exist.

A prime target removes exact mask ties on the grid of PyRadiomics, and size ties, along axes with fewer voxels than the target has micrometers. Near-ties remain possible and are listed by `plan_spacing.py`, and the central plane of a centered grid can stay tied. The planned settings do not remove coverage losses or the dependence of PyRadiomics on the first stored voxel. Because every change of spacing changes features, a target must be fixed before a study and never mixed.
