# plan_spacing.py: choose a target spacing without rounding ties

When a scan is resampled, the center of a new voxel can fall exactly between two old ones. Rounding inside the software then decides which of the two a nearest-neighbor mask takes, so the same scan can give a different region of interest and different features after nothing more than a change of file format or library. This script finds such ties before anything is extracted.

```
python plan_spacing.py --source 0.5 0.5 3 --size 384 384 21 --target 1
python plan_spacing.py scan1.nii.gz scan2.nii.gz --target 1
```

It needs Python 3.8 or later and NumPy, and nibabel to read NIfTI files. It never changes an image.

## The short version

1. **Convert all images and masks of a study with one converter**, so that they share the order of rows, columns and slices. Reversed rows are valid and common in NIfTI files, but the grid of PyRadiomics starts at the first stored voxel, so its features then change, at a prime target often more than at a usual one.
2. **Check the target spacing with this script before the study.** The default is the grid of PyRadiomics; add `--grid center` for MIRP and `--grid first` for MONAI, because other ties matter there. For 384 voxels of 0.5 mm and a target of 1.5 mm, for example, the default finds no tie that matters, but MIRP can add a plane. If any scan has ties, take the proposed target for all scans, usually 0.997, 1.499, 1.999 or 2.999 mm instead of 1, 1.5, 2 or 3 mm. If further scans will follow, use such a target from the start. These are the largest prime numbers of micrometers below the usual targets. If the script proposes a smaller prime, these had ties or near-ties in at least one scan.
3. **Convert all images, MRI and CT, to 32-bit floating-point numbers before resampling**, and write image and mask with the same program, because RadAccord needs identical headers. PyRadiomics stores resampled intensities in the type of its input, so this conversion can itself change the features of scans stored as integers: make it for all scans or for none. RadAccord cannot check the linear or cubic resampling of integer-stored images by PyRadiomics.
4. **For MRI, divide the intensities of the whole study by one power of two** so that all are below 1024, with a margin for cubic interpolation, which can exceed the largest source value. Divide the stored values themselves: with the setting `intensity_scaling` of MIRP, RadAccord abstains. Divide a fixed bin width (`binWidth`, the default of PyRadiomics) and every other setting in intensity units by the same number; otherwise the texture features change. The division is exact in binary numbers. First-order features in units of intensity then differ by this known factor, energy and variance by its square. A fixed number of bins (`binCount`) needs no change. This step only serves the check with RadAccord, whose tolerance is absolute. Do not divide CT values.
5. **Check the extraction with RadAccord**, and state the target spacing with all its digits. RadAccord abstains on slice-wise extraction (`force2D` in PyRadiomics, `by_slice` in MIRP). It can also abstain when MIRP itself reads an oblique NIfTI file; image and mask can then be passed as objects in memory.

Never mix targets within a study: features at 0.997 mm and at 1 mm are not interchangeable.

**Resampling in plane only.** An axis that keeps the exact spacing of its header has no ties. PyRadiomics takes `resampledPixelSpacing: [0.997, 0.997, 0]`. On centered grids, pass the spacing exactly as the header holds it, not the nominal one: if the header holds 3.0000001 mm, a target of 3 mm makes MIRP add a plane and move every sample by half a target voxel.

## Output

| Field | Meaning |
|---|---|
| `mask_ties.tied` | target planes whose centers lie exactly on a face between source voxels |
| `mask_ties.nearly_tied` | planes within 0.0001 voxel of a face, where a header stored in 32 bits can matter |
| `size_ties.undecided` | axes whose field of view is a multiple of the target, where rounding can add a plane |
| `proposed` | the nearest smaller prime target without a tie that matters on this grid, or the one with the fewest |

The exit code is 0 if the requested target has no tie that matters and 1 if it has one.

## Which grid

| `--grid` | Shared by source and target | Used by | Ties that matter | At a prime target of T micrometers |
|---|---|---|---|---|
| `corner` (default) | outer corner of the first voxel | PyRadiomics | mask ties | none along an axis with fewer than T voxels |
| `center` | center of the image | IBSI recommendation, MIRP; not TorchIO, see below | size ties and mask ties | the same, except that the central plane can be tied |
| `first` | center of the first voxel | MONAI `Spacing`, scripts that keep the origin of the source | mask ties | none along an axis with up to T/2 voxels |

The last column holds unless the source spacing shares the prime factor T. With a source of 0.4985 mm and a target of 0.997 mm, for example, every plane is tied on the default grid. The script checks such cases.

How these programs place their grids was tested, not only read ([check_grids.py](../scripts/ties_2026_12/check_grids.py), [results](../results/ties_2026_12/check_grids.csv)). The table presumes that the software uses the requested spacing exactly. Two programs need a warning:

- **TorchIO `Resample`** also centers its grid but rounds the number of planes down, whereas `center` rounds it up, so the script does not cover it. For 256 voxels of 1 mm and a target of 3 mm, for example, `center` finds no tie, but in TorchIO every plane is tied. A prime target helps in TorchIO too: on an axis with at most T voxels, only the central plane can then be tied.
- **`scipy.ndimage.zoom`** and other software that rounds the matrix size and stretches the grid to fit it use another spacing than the requested one. This advice does not apply to them.

## What a tie-free target does not do

- It does not keep a mask from losing its outermost voxels, which RadAccord reports separately.
- It does not make PyRadiomics independent of the first stored voxel: reversing the rows still moves its grid.
- It does not remove ties in stored intensities. In MRI, the fourth step above usually keeps their effect below the tolerance of RadAccord; in CT, they can still leave a scan undecided.
- It does not exclude near-ties, which the script lists.
- It does not leave scans alone that already have the usual spacing: an axis of 1 mm is interpolated at 0.997 mm, which can change features. Where a prime target lies close to a multiple of the source spacing, the two grids drift apart slowly, so that interpolation smooths some regions of a scan more than others.

Tests: `python -m pytest tools`
