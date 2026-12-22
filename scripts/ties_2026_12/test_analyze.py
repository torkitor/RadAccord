"""Tests of collect.py and analyze.py on an invented run of full size, whose results are known: nothing here was measured."""
import json
from pathlib import Path
import shutil

import numpy as np
import pytest

import analyze
import collect
import launch
from worker_libraries import PROGRAM

EARLIER = Path(__file__).resolve().parents[2] / 'results'
RECORD = analyze.recorded(EARLIER)
PATIENTS = [f'ProstateX-9{i:03d}' for i in range(95)]
STAGES = ('prostate_pyradiomics', 'prostate_mirp', 'sources_pyradiomics', 'sources_mirp')
CHANGES = [f'padding {n}' for n in (3, 8, 12, 20)] + [f'orientation {d}' for d in ('a', 'b', 'c', 'd', 'd as NIfTI')]
UNAVAILABLE = {(r.name_, r.target) for r in RECORD.rename(columns={'name': 'name_'}).itertuples() if r.engine == 'pyradiomics' and r.state == 'unavailable'}


def checked(state):
    return {'state': state, 'checkpoints': [{'checkpoint': 'original_feature_input', 'ambiguous_roi_voxels': 4 if state == 'unavailable' else 0, 'coverage': {'status': 'satisfied'}}]}


def found(size, tie, changed=0, moved=False):
    """One input: a feature with spread, one that grows if the mask changed, and one without spread."""
    return {'voxels': 100, 'inadmissible_voxels': 0, 'undecided_voxels': 4 * tie, 'undecided_voxels_exact': 4 * tie, 'changed_voxels': changed, 'changed_at_near_ties_only': 0,
            'features': {'shape_Size': size + 30. * moved, 'firstorder_Mean': 2. * size, 'glcm_Constant': 1.}}


def record(name, target, rois, divided_by=1, slices=3.):
    return {'name': name, 'target': target, 'interpolator': 'sitkLinear', 'divided_by': divided_by, 'rois': rois, 'copies': {'NIfTI': {'voxel_values_identical': True, 'largest_header_difference': 1e-6}},
            'source': {'spacing': [.5, .5, slices], 'size': [384, 384, 20], 'direction': [1, 0, 0, 0, .98, -.199, 0, .199, .98], 'largest_intensity': 900.},
            'plan': {'mask_ties': {'tied': 3, 'nearly_tied': 0}, 'size_ties': {'undecided': 1}}}


def prostate(i, target):
    """Patients 0 to 59 change one zone at 1 mm and patients 0 to 29 at 2 mm; RadAccord flags every tie."""
    tie, rois = target in (1., 2.), {}
    for zone in '1234':
        moved = tie and zone == '2' and i < {1.: 60, 2.: 30}[target]
        inputs = {k: found(i, tie, 5 if moved and k == 'NIfTI' else 0, moved and k == 'NIfTI') for k in ('reference', 'NIfTI', 'NRRD', 'MetaImage', 'reversed rows')}
        del inputs['reversed rows']['changed_voxels'], inputs['reversed rows']['changed_at_near_ties_only']
        state = checked('unavailable' if tie else 'satisfied')
        rois[zone] = {'inputs': inputs, 'radaccord': dict({'reference': state, 'NIfTI': state}, **({'planned settings': checked('satisfied')} if target in analyze.PRIME else {}))}
    if (i, target) == (7, 1.5):  # one false violation
        rois['3']['radaccord']['NIfTI'] = checked('violated')
    return record(PATIENTS[i], target, rois)


def mirp(i, target):
    """The grids of patients 0 to 49 differ in their rows at 1 mm, where rounding can add a plane."""
    differ = target == 1. and i < 50
    out = {'name': PATIENTS[i], 'target': target, 'size_undecided': [False, target == 1., False], 'inputs': {}, 'displacement_mm': .5 * differ}
    for name in ('NIfTI', 'NRRD'):
        grid = [60, 193 if differ and name == 'NRRD' else 192, 192]
        out['inputs'][name] = {'grid': grid, 'origin': [0., 0., 0.], 'voxels': dict.fromkeys('1234', 100), 'planes_near_a_face': [0, 1, 1]}
        if target in (1., .997):
            values = {'stat_mean': i + 30. * (differ and name == 'NRRD'), 'morph_volume': 3. * i, 'morph_moran_i': .1 * i, 'morph_geary_c': .2 * i}
            out['inputs'][name].update(features={z: values for z in '1234'}, same_masks_with_features=True,
                                       radaccord=dict(checked('satisfied'), grid=[1, 1, 1] if (i, name) == (3, 'NRRD') else grid, voxels=100))
    out['changed_voxels'] = dict.fromkeys('1234', None if differ else 0)
    return out


def crop(name, target, divided_by):
    tie = (name, target) in UNAVAILABLE
    number = float(sum(map(ord, name)))
    inputs = {k: found(number, tie, 5 * tie * (k == 'padding 8'), tie and k == 'padding 8') for k in ['reference'] + CHANGES}
    return record(name, target, {'1': {'inputs': inputs, 'radaccord': {'reference': checked('unavailable' if tie else 'satisfied')}}}, divided_by, 1.)


def write(folder, stage, job, output):
    path = folder / stage / f'{job}.json'
    path.write_text(json.dumps(output), encoding='utf-8')


@pytest.fixture(scope='module')
def complete(tmp_path_factory):
    folder = tmp_path_factory.mktemp('run')
    jobs = {s: [] for s in STAGES}
    for i, patient in enumerate(PATIENTS):
        for target in launch.PROSTATE_TARGETS:
            jobs['prostate_pyradiomics'].append((f'{patient}_{target}', prostate(i, target)))
            jobs['prostate_mirp'].append((f'{patient}_{target}', mirp(i, target)))
    for name in sorted(set(RECORD['name'])):
        for target, divisor in [(1.5, 1), (2., 1), (1.499, 1), (1.999, 1)] + [(1.499, 4), (1.999, 4)] * ('Heart' in name):
            job = f'{name}_{target}_{divisor}'
            jobs['sources_pyradiomics'].append((job, crop(name, target, divisor)))
            if target in analyze.PRIME:
                jobs['sources_mirp'].append((job, dict(checked('satisfied'), name=name, target=target, spline_order=1, divided_by=divisor, voxels=100, features={'stat_mean': 1.})))
    for stage, entries in jobs.items():
        (folder / stage).mkdir()
        for job, output in entries:
            write(folder, stage, job, output)
        for log in ('starts', 'attempts'):
            (folder / stage / f'{log}.jsonl').write_text(''.join(json.dumps({'job': job, 'attempt': 1, 'begun': 'a', 'ended': 'b', 'exit_code': 0, 'sha256': 'c'}) + '\n' for job, _ in entries), encoding='utf-8')
    (folder / 'libraries').mkdir()
    remaining = sorted(set(RECORD.loc[RECORD['set'] == 'remaining', 'name']))
    for number, library in enumerate(PROGRAM):
        stored = {}
        for name in PATIENTS + remaining:
            stored[f'source|{name}'] = np.r_[[1., 1., 1.], [12, 12, 12]]
            for target in collect.TARGETS:
                box = np.ones((4, 4, 4), np.uint8)
                box[0, 0, 0] = 1 - (target == 1. and PROGRAM[library] == 'SciPy')  # one program differs from the others at 1 mm
                stored[f'{library}|{name}|{target}'], stored[f'{library}|{name}|{target}|first'], stored[f'{library}|{name}|{target}|inadmissible'] = box, np.array([4, 4, 4]) if target < 1.1 else np.array([1, 1, 1]), np.array([0, 0])
        np.savez(folder / 'libraries' / f'p-{number}.npz', **stored)
        (folder / 'libraries' / f'p-{number}.attempts').write_text('t start\nt exit 0\n', encoding='utf-8')
    return folder


def analyzed(folder, results):
    collect.main(folder, results)
    return analyze.main(results, EARLIER, results / 'summary.json')


def fail(folder, stage, job):
    path = folder / stage / 'attempts.jsonl'
    lines = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    assert any(e['job'] == job for e in lines)
    path.write_text(''.join(json.dumps(dict(e, exit_code=1, failure='error') if e['job'] == job else e) + '\n' for e in lines), encoding='utf-8')


def test_a_complete_run(complete, tmp_path):
    s = analyzed(complete, tmp_path)
    assert {k: v['holds'] for k, v in s['predictions'].items() if k != 'checks'} == {f'P{i}': True for i in range(1, 9)}
    one = s['prostate_pyradiomics']['targets']['1.0']
    share = one['NIfTI']['patients_with_a_changed_mask']
    assert (share['count'], share['of'], share['open']) == (60, 95, 0) and [round(x, 1) for x in share['ci95_percent']] == [52.6, 72.8]  # exact interval of 60 of 95
    assert one['NIfTI']['zones']['2']['left_out'] == ['glcm_Constant'] and one['NIfTI']['zones']['2']['units_with_a_changed_feature'] == 60
    assert one['NIfTI']['zones']['2']['icc']['smallest'] < 1 == one['NIfTI']['zones']['1']['icc']['smallest']
    assert one['NIfTI']['features']['mask changed']['units'] == 60 and one['NIfTI']['features']['mask unchanged']['largest_change_in_iqr'] == 0
    assert s['prostate_pyradiomics']['targets']['1.5']['violated'] == {'NIfTI': {'rois': 1, 'patients': 1, 'false': 1, 'largest_change_in_iqr': 0.0}}
    grids = s['prostate_mirp']['targets']['1.0']
    assert grids['patients_with_different_grids']['count'] == 50 and grids['patients_audited_on_another_grid_or_mask'] == 1 and grids['satisfied_for_both_files_although_the_grids_differ'] == 49
    assert s['planned']['planned_settings']['remaining']['of_these_now_satisfied'] == s['planned']['planned_settings']['remaining']['unresolved_before'] == 94
    ties = s['libraries']['prostate label maps|1.0']['at_ties']
    assert ties == {'inputs_that_differ': 95, 'voxels': 95, 'inputs_that_differ_within_a_program': 0, 'voxels_within_a_program': 0}
    group = s['sources_pyradiomics']['groups']['remaining|Lung CT|2.0|divided by 1']
    assert group['states']['unavailable'] == group['mask_changed']['count'] == 33 and group['features_left_out'] == ['glcm_Constant'] and group['most_changed_features_by_state']['satisfied']['changed_features']['max'] == 0


def test_missing_data_leave_a_prediction_open(complete, tmp_path):
    folder = tmp_path / 'run'
    shutil.copytree(complete, folder)
    fail(folder, 'prostate_pyradiomics', f'{PATIENTS[70]}_1.0')   # an unchanged patient at 1 mm
    fail(folder, 'prostate_mirp', f'{PATIENTS[70]}_1.0')
    zone = json.loads((folder / 'prostate_pyradiomics' / f'{PATIENTS[71]}_1.0.json').read_text(encoding='utf-8'))
    zone['rois']['4']['inputs']['NIfTI'] = {'mask_error': 'invented', 'error': 'invented'}
    write(folder, 'prostate_pyradiomics', f'{PATIENTS[71]}_1.0', zone)
    name, target = sorted(p for p in UNAVAILABLE if p[0] in set(RECORD.loc[RECORD['set'] == 'remaining', 'name']))[0]
    fail(folder, 'sources_pyradiomics', f'{name}_{target}_1')
    (folder / 'libraries' / 'p-3.npz').unlink()
    (folder / 'libraries' / 'p-3.attempts').write_text('t start\nt exit 124\n', encoding='utf-8')
    s = analyzed(folder, tmp_path / 'results')
    assert {k: v['holds'] for k, v in s['predictions'].items() if k != 'checks'} == {'P1': None, 'P2': True, 'P3': True, 'P4': None, 'P5': None, 'P6': None, 'P7': True, 'P8': True}
    share = s['prostate_pyradiomics']['targets']['1.0']['NIfTI']['patients_with_a_changed_mask']
    assert (share['count'], share['of'], share['open']) == (60, 95, 2)
    assert s['predictions']['P5']['open'] == 1 and s['predictions']['P5']['with_a_changed_mask'] == 75


def test_refutations(complete, tmp_path):
    folder = tmp_path / 'run'
    shutil.copytree(complete, folder)
    for i in range(40, 60):  # only 40 patients change at 1 mm
        write(folder, 'prostate_pyradiomics', f'{PATIENTS[i]}_1.0', prostate(94, 1.) | {'name': PATIENTS[i]})
    prime = prostate(0, .997)
    prime['rois']['1']['inputs']['NRRD'].update(changed_voxels=1, inadmissible_voxels=1)
    for i in range(10):  # 40 of 380 regions unresolved with planned settings
        record = json.loads((folder / 'prostate_pyradiomics' / f'{PATIENTS[i]}_1.499.json').read_text(encoding='utf-8'))
        for roi in record['rois'].values():
            roi['radaccord']['planned settings'] = checked('indeterminate')
        write(folder, 'prostate_pyradiomics', f'{PATIENTS[i]}_1.499', record)
    write(folder, 'prostate_pyradiomics', f'{PATIENTS[0]}_0.997', prime)
    grids = mirp(0, 1.5)
    grids['inputs']['NRRD']['grid'] = [61, 192, 192]
    write(folder, 'prostate_mirp', f'{PATIENTS[0]}_1.5', grids)
    name, target = sorted(p for p in UNAVAILABLE if p[0] in set(RECORD.loc[RECORD['set'] == 'remaining', 'name']))[0]
    write(folder, 'sources_pyradiomics', f'{name}_{target}_1', dict(crop(name, 1.499, 1), target=target))
    unresolved = RECORD[(RECORD['set'] == 'remaining') & (RECORD['state'] != 'satisfied') & (RECORD['engine'] == 'pyradiomics')].iloc[:10]
    for row in unresolved.itertuples():
        job = f"{row.name}_{ {1.5: 1.499, 2.: 1.999}[row.target]}_{4 if 'Heart' in row.name else 1}".replace('_ ', '_')
        record = json.loads((folder / 'sources_pyradiomics' / f'{job}.json').read_text(encoding='utf-8'))
        record['rois']['1']['radaccord']['reference'] = checked('indeterminate')
        write(folder, 'sources_pyradiomics', job, record)
    s = analyzed(folder, tmp_path / 'results')
    assert {k: v['holds'] for k, v in s['predictions'].items() if k != 'checks'} == {f'P{i}': False for i in range(1, 9)}
