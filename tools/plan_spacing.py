"""Find target spacings at which rounding decides how an image is resampled, before any extraction.

Two decisions of a resampling can end in a tie, which rounding inside the software then breaks:

1. Mask ties. The center of a target voxel lies exactly on the face between two source voxels, so that nearest-neighbor
   sampling of the mask can take either. PyRadiomics has no rule for this case.
2. Size ties. The field of view is an exact multiple of the target spacing, so that the number of target voxels, which is
   rounded up, can come out one too high. On a grid that shares its center with the source, as IBSI recommends and MIRP
   builds it, one more plane moves every sample by half a target voxel. On the other grids it only adds a plane at the end
   and is listed for information.

This script counts both for source grids and a target spacing and proposes the nearest smaller target without the ties
that matter on the chosen grid. It needs Python 3.8 or later and NumPy; nibabel is needed only to read NIfTI files.

    python plan_spacing.py --source 0.5 0.5 3 --size 384 384 21 --target 1
    python plan_spacing.py scan1.nii.gz scan2.nii.gz --target 1

The exit code is 0 if the requested target has no tie that matters on the chosen grid and 1 if it has one.

Rule for mask ties on a grid aligned with the outer corner of the first source voxel, as PyRadiomics builds it: reduce
target divided by source spacing to a fraction P/Q. Ties exist only if P is even. They then fall on every Q-th target
plane, counted from plane (Q-1)/2, so that about 1/Q of all planes are tied.

Why a prime helps: write the source spacing in micrometers as a fraction A/B in lowest terms and let the target be T
micrometers, where T is an odd prime that does not divide A. Then P = TB, and both kinds of tie need an axis of at least T
source voxels. On a grid that shares its center with the source the same holds for all planes except the central one,
which can be tied at any target; on a grid that shares the center of the first voxel, a tie needs more than T/2 voxels.
The proposal is therefore the largest prime number of micrometers below the requested target: 0.997 instead of 1 mm, 1.499
instead of 1.5 mm, 1.999 instead of 2 mm and 2.999 instead of 3 mm. A prime is sufficient, not necessary: many source
spacings have no tie at the usual targets either.
"""
import argparse
from fractions import Fraction
import json
import sys

import numpy as np

EXACT = 1e-9      # source voxels; a target center this close to a face is tied
CLEARANCE = 1e-4  # voxels; rounding a header to 32 bits can move a center by about 3e-5 across 512 voxels
REACH = 0.02      # a proposal may be at most 2% smaller than the requested target


def centers(source, target, size, grid='corner'):
    """Target voxel centers in source voxels, measured from the outer corner of the first source voxel."""
    ratio = target / source
    count = int(np.ceil(np.round(size / ratio, 9)))  # as many target voxels as are needed to cover the source
    first = {'corner': ratio / 2, 'first': 0.5, 'center': size / 2 - ratio * (count - 1) / 2}[grid]
    return first + ratio * np.arange(count)


def face_distance(source, target, size, grid='corner'):
    """Distance of every target center to the nearest inner source face, in source voxels; 0 is a tie."""
    x = centers(source, target, size, grid)
    inner = (x > 0.25) & (x < size - 0.25)  # the outer faces of the image separate no two voxels
    return np.where(inner, np.abs(x - np.round(x)), 0.5)


def tied_planes(source, target, size, grid='corner'):
    """Indices of the tied target planes along one axis."""
    return np.flatnonzero(face_distance(source, target, size, grid) <= EXACT)


def size_undecided(source, target, size):
    """True if the field of view is so close to a multiple of the target that rounding can add a plane."""
    count = size * source / target
    return bool(abs(count - round(count)) < CLEARANCE)


def rule(source, target, size, grid='corner'):
    """The tied planes from the closed form; source and target must be exact (int, str or Fraction)."""
    ratio = Fraction(target) / Fraction(source)
    p, q, count = ratio.numerator, ratio.denominator, -((-size * Fraction(source)) // Fraction(target))
    if grid == 'corner':
        return [] if p % 2 else [m for m in range((q - 1) // 2, count, q) if ratio * (2 * m + 1) / 2 < size]
    if grid == 'first':
        return [] if q % 2 else [m for m in range(q // 2, count, q) if Fraction(1, 2) + ratio * m < size]
    planes = []  # center: 2m - count + 1 = Q k, with P k + size even
    for m in range(count):
        k, rest = divmod(2 * m - count + 1, q)
        if rest == 0 and (p * k + size) % 2 == 0 and 0 < Fraction(size + p * k, 2) < size:
            planes.append(m)
    return planes


def assess(sources, sizes, target, grid='corner'):
    """Both kinds of tie for one target over several source grids; a target of 0 keeps the source spacing."""
    axes = [(s, n, t) for source, size in zip(sources, sizes) for s, n, t in zip(source, size, target) if t]
    distance = np.concatenate([face_distance(s, t, n, grid) for s, n, t in axes])
    return {'target_mm': [float(t) for t in target], 'grid': grid,
            'mask_ties': {'planes': len(distance), 'tied': int((distance <= EXACT).sum()),
                          'nearly_tied': int(((distance > EXACT) & (distance < CLEARANCE)).sum()),
                          'smallest_distance_voxels': float(distance.min())},
            'size_ties': {'axes': len(axes), 'undecided': sum(size_undecided(s, t, n) for s, n, t in axes)}}


def undecided(found):
    """Number of ties and near-ties that matter: size ties count only on a grid that shares its center with the source."""
    return found['mask_ties']['tied'] + found['mask_ties']['nearly_tied'] + (found['grid'] == 'center') * found['size_ties']['undecided']


def primes_below(target):
    """Prime numbers of micrometers below a target in mm, largest first, within REACH."""
    top = int(round(target * 1000))
    return [n for n in range(top - 1, int(np.ceil(top * (1 - REACH))) - 1, -1)
            if n > 2 and all(n % k for k in range(2, int(n ** 0.5) + 1))]


def propose(sources, sizes, target, grid='corner'):
    """The first prime target without a tie that matters; if there is none within reach, the one with the fewest."""
    found = [assess(sources, sizes, [prime[i] / 1000 if t else 0 for i, t in enumerate(target)], grid)
             for prime in zip(*[primes_below(t or max(target)) for t in target])]
    return min(found, key=undecided, default=None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('files', nargs='*', help='NIfTI images; their headers give the source spacings and sizes')
    parser.add_argument('--source', type=float, nargs=3, metavar='MM', help='source spacing, if no file is given')
    parser.add_argument('--size', type=int, nargs=3, metavar='N', help='source size in voxels, if no file is given')
    parser.add_argument('--target', type=float, nargs='+', required=True, metavar='MM',
                        help='one value or three; 0 keeps the source spacing')
    parser.add_argument('--grid', choices=('corner', 'first', 'center'), default='corner',
                        help='what target and source grid share: the outer corner of the first voxel (PyRadiomics; the '
                             'default), the center of the first voxel, or the center of the image (IBSI, MIRP)')
    args = parser.parse_args(argv)
    if len(args.target) not in (1, 3) or min(args.target) < 0 or not max(args.target) \
            or bool(args.files) == bool(args.source and args.size):
        parser.error('give one or three targets, and either NIfTI files or both --source and --size')
    target = args.target * 3 if len(args.target) == 1 else args.target
    sources, sizes = [args.source], [args.size]
    if args.files:
        import nibabel
        headers = [nibabel.load(name) for name in args.files]
        sources = [np.linalg.norm(h.affine[:3, :3], axis=0).tolist() for h in headers]
        sizes = [h.shape[:3] for h in headers]
    requested = assess(sources, sizes, target, args.grid)
    proposed = propose(sources, sizes, target, args.grid) if undecided(requested) else requested
    print(json.dumps({'source_grids': len(sources), 'requested': requested, 'proposed': proposed}, indent=2))
    return 1 if undecided(requested) else 0


if __name__ == '__main__':
    sys.exit(main())
