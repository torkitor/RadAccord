"""Why did RadAccord report violations for NIfTI copies of prostate scans, and does reading the stored voxel spacing remove them?

    python check_false_alarms.py <prostate folder> <results folder> <output.csv> [processes]

Written after the results were known and not part of the protocol. The evaluated release calculates the voxel spacing from the
axis directions of the header, which NIfTI stores as rounded numbers, whereas PyRadiomics uses the stored spacing. Where the edge
of the cropped region falls exactly on a grid line, the two can differ by one plane.

For every NIfTI input at 1, 1.5 and 2 mm that RadAccord 1.3.0rc1 had reported as violated, this script repeats the check and
records the expected and the observed grid. It then checks all NIfTI inputs at these targets with one line of the declaration
changed, in memory only: the spacing is read from the image instead of being calculated. The evaluated release stays as it is.
"""
import csv
import gzip
import inspect
import logging
from multiprocessing import Pool
from pathlib import Path
import sys

import radaccord.pyradiomics as release

import sources
from worker_pyradiomics import stored

logging.getLogger('radiomics').setLevel(logging.CRITICAL)
CALCULATED = 'spacing = np.linalg.norm(source.affine[:3, :3], axis=0)'
EVALUATED = release.declare_pyradiomics


def reading(spacing):
    """The function that declares the grid, with the spacing given instead of calculated."""
    text = inspect.getsource(EVALUATED)
    assert text.count(CALCULATED) == 1
    space = dict(vars(release), STORED_SPACING=spacing)
    exec(text.replace(CALCULATED, 'spacing = np.array(STORED_SPACING)'), space)
    return space['declare_pyradiomics']


def check(job):
    folder, name, target, states = job
    image, masks = stored(*sources.prostate(folder, name), 'nii.gz', {}, 'NIfTI')
    config, rows = {'setting': {'resampledPixelSpacing': [target] * 3, 'interpolator': 'sitkLinear', 'binCount': 32}}, []
    for zone, mask in masks.items():
        row = {'name': name, 'target': target, 'roi': zone, 'reference_state': states[zone][0], 'recorded_state': states[zone][1], 'repeated_state': '', 'checkpoints_violated': '', 'expected_grid': '', 'observed_grid': ''}
        if states[zone][1] == 'violated':
            release.declare_pyradiomics = EVALUATED
            report = release.audit_pyradiomics(image, mask, config=config, label=1)['report']
            first = report['checkpoints'][0]
            row.update(repeated_state=report['status'], checkpoints_violated=' '.join(c['checkpoint'] for c in report['checkpoints'] if c['status'] == 'violated'),
                       expected_grid='x'.join(str(n) for n in report['declarations']['loaded_input']['candidate_shape']), observed_grid='x'.join(str(n) for n in first['observed']['shape']))
        release.declare_pyradiomics = reading(mask.GetSpacing())
        row['state_with_stored_spacing'] = release.audit_pyradiomics(image, mask, config=config, label=1)['report']['status']
        rows.append(row)
    return rows


def main(folder, results, output, processes=10):
    states = {}
    with gzip.open(Path(results) / 'prostate_pyradiomics.csv.gz', 'rt', encoding='utf-8') as handle:
        for row in csv.DictReader(handle):
            if row['target'] in ('1.0', '1.5', '2.0') and row['input'] in ('reference', 'NIfTI'):
                states.setdefault((row['name'], float(row['target'])), {}).setdefault(int(row['roi']), {})[row['input']] = row['state']
    jobs = [(folder, name, target, {zone: (s['reference'], s['NIfTI']) for zone, s in zones.items()}) for (name, target), zones in sorted(states.items(), key=lambda k: (k[0][1], k[0][0]))]
    with Pool(int(processes)) as pool:
        rows = [row for part in pool.imap(check, jobs, chunksize=1) for row in part]
    with open(output, 'w', newline='', encoding='utf-8') as f:
        table = csv.DictWriter(f, rows[0], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    wrong = [r for r in rows if r['recorded_state'] == 'violated']
    planes = [sum(abs(int(a) - int(b)) for a, b in zip(r['expected_grid'].split('x'), r['observed_grid'].split('x'))) for r in wrong]
    print(f"{len(rows)} inputs, {len(wrong)} recorded as violated, {sum(r['repeated_state'] == 'violated' for r in wrong)} again; planes by which the expected grid differs: {sorted(set(planes))}; "
          f"violated at the feature input: {sum('feature_input' in r['checkpoints_violated'] for r in wrong)}")
    print('with the stored spacing:', {s: sum(r['state_with_stored_spacing'] == s for r in rows) for s in sorted({r['state_with_stored_spacing'] for r in rows})},
          '; equal to the state of the reference:', sum(r['state_with_stored_spacing'] == r['reference_state'] for r in rows),
          '; other states than recorded, apart from the violations:', sum(r['state_with_stored_spacing'] != r['recorded_state'] for r in rows if r['recorded_state'] != 'violated'))


if __name__ == '__main__':
    main(*sys.argv[1:5])
