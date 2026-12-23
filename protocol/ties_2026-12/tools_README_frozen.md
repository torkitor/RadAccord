# plan_spacing.py: choose a target spacing without rounding ties

When a scan is resampled, the center of a new voxel can fall exactly between two old ones. Rounding inside the software then decides which of the two a nearest-neighbor mask takes, so the same scan can give a different region of interest and different features after nothing more than a change of file format or library. This script finds such ties before anything is extracted.

```
python plan_spacing.py --source 0.5 0.5 3 --size 384 384 21 --target 1
python plan_spacing.py scan1.nii.gz scan2.nii.gz --target 1
```

It needs Python 3.8 or later and NumPy, and nibabel to read NIfTI files. It never changes an image.

## The short version

1. Convert all images and masks of a study with one converter, so that they share the order of rows, columns and slices.
2. Before the study, check the target spacing with this script. If any scan has ties, take the proposed target for all scans: 0.997, 1.499, 1.999 or 2.999 mm instead of 1, 1.5, 2 or 3 mm. These are the largest prime numbers of micrometers below the usual targets.
3. For MRI, divide the intensities of the whole study by one power of two so that all are below 1024, and keep them in 32 bits. This division is exact in binary numbers. Leave CT values unchanged.
4. Check the extraction with RadAccord.

Never mix targets within a study: features at 0.997 mm and at 1 mm are not interchangeable.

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
| `center` | center of the image | IBSI recommendation, MIRP | size ties and mask ties | the same, except that the central plane can be tied |
| `first` | center of the first voxel | many resampling scripts | mask ties | none along an axis with up to T/2 voxels |

The last column holds unless T divides the source spacing, for example a source of 1.994 mm and a target of 0.997 mm. The script checks every case.

## What a tie-free target does not do

It does not keep a mask from losing its outermost voxels, which RadAccord reports separately. It does not make PyRadiomics independent of the first stored voxel: reversing the rows still moves its grid. It does not remove ties in stored intensities either; the third step above keeps their effect below the tolerance of RadAccord. Near-ties, which the script lists, can remain at a prime target too.

Tests: `python -m pytest tools`
