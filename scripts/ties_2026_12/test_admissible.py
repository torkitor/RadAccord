"""Tests of admissible.py against a voxel-by-voxel calculation with exact fractions."""
from fractions import Fraction
import itertools

import numpy as np

import admissible


def exact(source, spacing, target, index):
    """Admissible labels of one target voxel from exact arithmetic."""
    choices = []
    for i, s, n in zip(index, spacing, source.shape):
        x = (Fraction(2 * i + 1, 2)) * Fraction(target) / Fraction(s)
        choices.append([int(x) - 1, int(x)] if x.denominator == 1 else [x.numerator // x.denominator])
    return {int(source[v]) if all(0 <= a < n for a, n in zip(v, source.shape)) else 0 for v in itertools.product(*choices)}


def test_against_exact_fractions():
    random = np.random.default_rng(20261222)
    for spacing, target in ((('0.5', '0.5', '3'), '1'), (('0.5', '0.5', '3'), '2'), (('1.25', '1.25', '1.37'), '1.5'), (('0.5625', '0.7', '3'), '2'),
                            (('0.5', '0.5', '3'), '0.997'), (('1', '1', '1'), '2')):
        source = random.integers(0, 5, (7, 6, 5)).astype(np.uint8)
        numbers = [float(s) for s in spacing]
        first, shape = (-1, 0, -2), tuple(int(np.ceil(n * s / float(target))) + 4 for n, s in zip(source.shape, numbers))
        found = admissible.labels(source, numbers, float(target), first, shape)
        for index in np.ndindex(shape):
            expected = exact(source, spacing, target, [i + f for i, f in zip(index, first)])
            assert found[index] == sum(1 << label for label in expected), (spacing, target, index)


def test_a_wrong_mask_is_noticed_where_every_plane_is_tied():
    source = np.zeros((12, 12, 12), np.uint8)
    source[2:10, 2:10, 2:10] = 1
    right = np.zeros((6, 6, 6), bool)
    right[1:5, 1:5, 1:5] = True  # 1-mm voxels at 2 mm: every center lies on a corner of source voxels
    found = admissible.labels(source, [1.] * 3, 2., (0, 0, 0), right.shape)
    assert admissible.allowed(right, found).all()
    assert not admissible.allowed(np.roll(right, 1, axis=0), found).all()


def test_an_axis_that_keeps_the_source_spacing():
    source = np.zeros((8, 8, 20), np.uint8)
    source[3:6, 2:6, 10] = 1  # one slice of 3 mm; PyRadiomics resamples the other two axes only
    result = np.zeros((4, 4, 20), np.uint8)
    result[1:3, 1:3, 10] = 1
    found = admissible.labels(source, [.5, .5, 3.], (1., 1., 3.), (0, 0, 0), result.shape)
    assert admissible.allowed(result, found).all() and (found[..., 10] == 0b11).any() and (found[..., :10] == 1).all()
    assert not admissible.allowed(np.roll(result, 1, axis=2), found).all()


def test_outer_face_and_border():
    source = np.ones((19, 1, 1), np.uint8)  # 19 slices of 3 mm at 2 mm: the last center lies on the outer face
    found = admissible.labels(source, [3., 2., 2.], 2., (0, 0, 0), (29, 1, 1))
    assert found[28, 0, 0] == 0b11 and (found[:28] == 0b10).all()
    assert admissible.at_border(source.shape, [3., 1., 1.], 1., (0, 0, 0), (57, 1, 1))[[0, 1, 2, 54, 55, 56], 0, 0].tolist() == [True, True, True, True, True, True]
    border = admissible.at_border((19, 9, 9), [3., 1., 1.], 1., (0, 4, 4), (57, 1, 1))[:, 0, 0]
    assert np.flatnonzero(~border).tolist() == list(range(2, 55))
