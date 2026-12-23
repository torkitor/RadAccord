"""Does RadAccord report faults at the feature input once the target spacing has no mask tie?

    python check_injected_faults.py <folder with primary crops> <results folder of experiment E5> <output.csv> [processes]

Written after the results were known and not part of the protocol. Experiment E5 of the second protocol changed what
PyRadiomics passes to feature calculation in seven ways. In the 33 resampled pairs with mask ties, RadAccord abstained on
all of these faults, 231 of 336. This check injects the same faults with the code of E5 (class Perturbation of
revision_harness.py) into the same 48 resampled pairs, once at the usual targets, where the states recorded by E5 must come
out again, and once with the planned settings: a prime target and, for Heart MRI, intensities divided by 4. The intensity
offset of 2 units is divided like the intensities. P0 is the control, which injects nothing.
"""
from collections import Counter
import csv
import json
import logging
from multiprocessing import Pool
from pathlib import Path
import sys

import radiomics  # noqa: F401  (its import sets the level of its logger)
import SimpleITK as sitk

from radaccord import audit_pyradiomics
import sources

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'revision_2026_12'))
from revision_harness import Perturbation  # noqa: E402

logging.getLogger('radiomics').setLevel(logging.CRITICAL)
INPUTS = ('P0', 'P1a', 'P1b', 'P2', 'P3', 'P4', 'P5', 'P6')
WORKFLOWS = {'linear_1p5': ('sitkLinear', 1.5, 1.499), 'cubic_2': ('sitkBSpline', 2.0, 1.999)}
FEATURE_INPUT = 'feature_input:original'


class Injected(Perturbation):
    """A perturbation of E5; its intensity offset follows the scale of the intensities."""
    divisor = 1

    def image_values(self, values, call):
        return values + values.dtype.type(2 / self.divisor) if self.identifier == 'P2' else values


def check(job):
    folder, name, partner, workflow, planned = job
    interpolator, usual, prime = WORKFLOWS[workflow]
    image, masks = sources.crop(folder, name)
    divisor = sources.DIVISOR['crop'] if planned and 'Heart' in name else 1
    if divisor > 1:
        image = sources.divided(image, divisor)
    other = sources.crop(folder, partner)[1][1]
    config = {'setting': {'resampledPixelSpacing': [prime if planned else usual] * 3, 'interpolator': interpolator,
                          **({'binCount': 32} if 'Heart' in name else {'binWidth': 25})}, 'imageType': {'Original': {}}}
    rows = []
    for identifier in INPUTS:
        fault = Injected(identifier, 'pyradiomics')
        fault.divisor = divisor
        fault.partner_id, fault.partner_roi, fault.partner_spacing = partner, sitk.GetArrayFromImage(other) == 1, list(other.GetSpacing())
        row = {'name': name, 'workflow': workflow, 'settings': 'planned' if planned else 'usual', 'target': config['setting']['resampledPixelSpacing'][0],
               'divided_by': divisor, 'perturbation': identifier}
        try:
            report = fault.wrap('B', lambda _: audit_pyradiomics(image, masks[1], config=config, label=1))(None)['report']
            states = {c['checkpoint']: c['status'] for c in report['checkpoints']}
            row.update(changed_the_input=int(fault.record()['active']), state=report['status'], state_at_feature_input=states.get(FEATURE_INPUT, 'unavailable'))
        except BaseException as error:  # the exceptions of the harness derive from BaseException; every one is recorded
            row.update(changed_the_input='', state='error', state_at_feature_input=sources.message(error))
        rows.append(row)
    return rows


def main(folder, recorded, output, processes=10):
    partners = json.loads((Path(recorded) / 'partner_map.json').read_text(encoding='utf-8'))
    jobs = [(folder, name, partner, workflow, planned) for planned in (False, True) for workflow in WORKFLOWS for name, partner in sorted(partners.items())]
    with Pool(int(processes)) as pool:
        rows = [row for part in pool.imap(check, jobs, chunksize=1) for row in part]
    with open(output, 'w', newline='', encoding='utf-8') as f:
        table = csv.DictWriter(f, rows[0], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    with open(Path(recorded) / 'analysis' / 'T-E5.3_pairs.csv', newline='', encoding='utf-8') as f:
        earlier = {(r['input_id'], r['workflow_family'], r['perturbation']): r['int_status']
                   for r in csv.DictReader(line for line in f if not line.startswith('#')) if r['engine'] == 'pyradiomics'}
    usual = [r for r in rows if r['settings'] == 'usual']
    print(len(usual), 'inputs at the usual targets;', sum(r['state_at_feature_input'] == earlier[r['name'], r['workflow'], r['perturbation']] for r in usual), 'in the state that E5 recorded')
    for settings in ('usual', 'planned'):
        part = [r for r in rows if r['settings'] == settings]
        faults, controls = [r for r in part if r['perturbation'] != 'P0'], [r for r in part if r['perturbation'] == 'P0']
        print(settings, len(faults), 'faults,', sum(r['changed_the_input'] == 1 for r in faults), 'changed the input; state at the feature input:',
              dict(Counter(r['state_at_feature_input'] for r in faults)), '; controls:', dict(Counter(r['state_at_feature_input'] for r in controls)))


if __name__ == '__main__':
    main(*sys.argv[1:5])
