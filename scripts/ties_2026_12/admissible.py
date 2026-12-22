"""Which labels may a nearest-neighbor resampling return? The reference for the resampled masks of the tie experiments.

The target grid starts at the outer corner of the first source voxel, as in PyRadiomics. A target voxel takes the label
of the source voxel that contains its center. If the center lies on the face between two source voxels, or closer to it
than the given distance, either label is admissible. Outside the image there is background, so that on the outer face of
the last voxel its label and the background are admissible. The target spacing is one number or one per axis, because
PyRadiomics keeps the source spacing along an axis on which the region of interest has a single slice. Needs NumPy only.
"""
import numpy as np

NEAR = 1e-4   # source voxels: CLEARANCE of tools/plan_spacing.py; a tie or near-tie
EXACT = 1e-9  # source voxels: EXACT of tools/plan_spacing.py; a tie


def positions(spacing, target, first, shape):
    """Per axis, the target centers of a box of voxels in source voxels, measured from the outer corner."""
    return [(np.arange(f, f + n) + .5) * t / s for s, t, f, n in zip(spacing, np.broadcast_to(target, 3), first, shape)]


def labels(source, spacing, target, first, shape, within=NEAR):
    """The admissible labels of every target voxel of a box, as a sum of 2**label (labels 0 to 7)."""
    bits = np.pad(np.left_shift(1, source.astype(np.uint8)).astype(np.uint8), 1, constant_values=1)
    sides = []
    for x, n in zip(positions(spacing, target, first, shape), source.shape):
        near, face, inside = np.abs(x - np.round(x)) < within, np.round(x).astype(int), np.floor(x).astype(int)
        sides.append([np.clip(np.where(near, face + shift, inside) + 1, 0, n + 1) for shift in (-1, 0)])
    out = np.zeros(shape, np.uint8)
    for x in sides[0]:
        for y in sides[1]:
            for z in sides[2]:
                out |= bits[np.ix_(x, y, z)]
    return out


def allowed(result, admissible):
    """Does each voxel of a resampled mask hold an admissible label?"""
    return (np.right_shift(admissible, result.astype(np.uint8)) & 1).astype(bool)


def at_border(source_shape, spacing, target, first, shape):
    """Target voxels whose center lies at or beyond the center of the outermost source voxel along any axis. There,
    SciPy-based functions can return background and others the nearest voxel: a convention, not a tie."""
    outer = [(x < .5 + NEAR) | (x > n - .5 - NEAR) for x, n in zip(positions(spacing, target, first, shape), source_shape)]
    return outer[0][:, None, None] | outer[1][None, :, None] | outer[2][None, None, :]
