"""Tests of plan_spacing.py against exact arithmetic with fractions."""
from fractions import Fraction as F
import itertools
import json
import random

import plan_spacing as ps

SPACINGS = ([F(k, 100) for k in range(30, 601, 5)] + [F(f, 512) for f in range(150, 512, 13)]
            + [F(f, 256) for f in range(120, 420, 17)])
TARGETS = [F(1), F(3, 2), F(2), F(3), F(5, 2), F(7, 5), F(1999, 1000)]
SCANNER = [F(k, 1000) for k in range(200, 10001, 7)] + [F(f, m) for m in (128, 256, 320, 384, 512, 1024) for f in range(80, 701, 3)]


def enumerated(source, target, size, grid):
    """Tied planes by direct enumeration of every target center with exact fractions."""
    ratio, count = target / source, -((-size * source) // target)
    first = {'corner': ratio / 2, 'first': F(1, 2), 'center': F(size, 2) - ratio * F(count - 1, 2)}[grid]
    return [m for m in range(count) if (first + ratio * m).denominator == 1 and 0 < first + ratio * m < size]


def is_prime(n):
    return n > 1 and all(n % k for k in range(2, int(n ** .5) + 1))


def test_rule_equals_enumeration_and_floating_point_scan():
    random.seed(20261222)
    with_ties = 0
    extra = [F(random.randrange(300, 6000), 1000) for _ in range(80)]
    for source, target, grid in itertools.product(SPACINGS + extra, TARGETS, ('corner', 'first', 'center')):
        size = random.randrange(20, 200)
        expected = enumerated(source, target, size, grid)
        assert ps.rule(source, target, size, grid) == expected
        assert ps.tied_planes(float(source), float(target), size, grid).tolist() == expected
        with_ties += bool(expected)
    assert with_ties > 1000


def test_corner_ties_need_an_even_numerator_and_recur_every_q_planes():
    for source, target in itertools.product(SPACINGS, TARGETS):
        ratio = target / source
        planes = ps.rule(source, target, 400)
        assert bool(planes) == (ratio.numerator % 2 == 0 and ratio.numerator < 800)
        assert all(b - a == ratio.denominator for a, b in zip(planes, planes[1:]))


def test_prime_targets_have_neither_kind_of_tie():
    for nominal, t in {1.0: 997, 1.5: 1499, 2.0: 1999, 3.0: 2999}.items():
        assert ps.primes_below(nominal)[0] == t and is_prime(t)
        assert not any(is_prime(k) for k in range(t + 1, round(nominal * 1000)))
        for source in SCANNER:
            if (source * 1000).numerator % t:
                assert ps.rule(source, F(t, 1000), t - 1) == []
                assert all((size * source / F(t, 1000)).denominator > 1 for size in (19, 64, 192, 384, 512, t - 1))
                assert ps.rule(source, F(t, 1000), t // 2, 'first') == []
                for size in (t - 1, t - 2, 384, 19):  # an even and an odd number of source voxels
                    count = -((-size * source) // F(t, 1000))
                    assert ps.rule(source, F(t, 1000), size, 'center') in ([], [(count - 1) // 2])
    # The bounds are sharp: at 0.997 mm, the first tie of a source of 0.5005 mm (1001/2 micrometers) lies on face 997, and that
    # of a source of 0.9 mm on face 499 if the first voxel centers are aligned.
    assert ps.rule(F(1, 2), F(997, 1000), 997) == [] and ps.rule(F(1, 2), F(997, 1000), 998) == []
    assert ps.rule(F(1001, 2000), F(997, 1000), 997) == [] and ps.rule(F(1001, 2000), F(997, 1000), 998) == [500]
    assert ps.rule(F(9, 10), F(997, 1000), 499, 'first') == [] and ps.rule(F(9, 10), F(997, 1000), 500, 'first') == [450]
    assert ps.rule(F(997, 500), F(997, 1000), 9) == [] and ps.rule(F(997, 2000), F(997, 1000), 9)  # the exception


def test_size_ties():
    assert ps.size_undecided(.5, 1, 384) and ps.size_undecided(3.0000000939791387, 1, 19) and ps.size_undecided(350 / 512, 1, 512)
    assert not ps.size_undecided(.5, .997, 384) and not ps.size_undecided(1.25, 1.5, 320)


def test_proposal():
    found = ps.propose([[.5, .5, 3]], [[384, 384, 21]], [1, 1, 1])
    assert found['target_mm'] == [.997] * 3 and ps.undecided(found) == 0
    assert ps.propose([[.5, .5, 3]], [[384, 384, 21]], [1, 1, 0])['target_mm'] == [.997, .997, 0]
    at_1p5 = ps.assess([[.5, .5, 3]], [[384, 384, 21]], [1.5] * 3)
    assert at_1p5['mask_ties']['tied'] == 0 and at_1p5['size_ties'] == {'axes': 3, 'undecided': 3} and ps.undecided(at_1p5) == 0
    assert ps.undecided(ps.assess([[.5, .5, 3]], [[384, 384, 21]], [1.5] * 3, 'center')) >= 3


def test_command_line(capsys):
    grid = ['--source', '1.25', '1.25', '1.37', '--size', '100', '100', '60', '--target']
    assert ps.main(grid + ['2']) == 1
    out = json.loads(capsys.readouterr().out)
    # ratio 8/5: planes 2, 7, ..., 57 along each of the first two axes; plane 62 would lie on the outer face
    assert out['requested']['mask_ties']['tied'] == 24 and out['proposed']['target_mm'] == [1.999] * 3
    assert ps.main(grid + ['1.999']) == 0
    assert ps.undecided(json.loads(capsys.readouterr().out)['requested']) == 0
    # ratio 5/2 with the first voxel centers aligned: every second of the 40 planes along each axis
    assert ps.main(['--source', '0.4', '0.4', '0.4', '--size', '99', '99', '99', '--target', '1', '--grid', 'first']) == 1
    assert json.loads(capsys.readouterr().out)['requested']['mask_ties']['tied'] == 3 * 20
