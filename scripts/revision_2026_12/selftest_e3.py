"""E3 self-test on synthetic inputs only (no study image is opened; no calibration seed 33000-33004).

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e3.py --roots <REVPRIV/roots.json> [--quick]

Runs in ENV_ORACLE. Parts:
  1. Design: the plan generated from the frozen public records has the 600 planned units of Section
     8.3 (per fault class, 13 F6 units not constructible), unique identifiers, controls before faults,
     65 calibration units; seed guards; the declarability rule and the calibration_incomplete state;
     the merge of first attempts and technical retries; the declared output dtypes.
  2. Helpers against the frozen conventions: F1 target grid (size, origin retained, spacing 1.5 mm),
     F5 crop against run_sampling_study.crop_plan, LPS/RAS against run_sampling_study.affine_of.
  3. Launcher stage handling: completed, failed (exception), failed (exit without record), failed (a
     complete record but an unclean exit), timeout.
  4. Launcher state machine in clinical mode with every data-touching function stubbed (no worker, no
     study file, no calibration seed is used; all records go to a scratch folder): mode flags, a missing
     ENV_TORCHIO, a failed first preflight that does not block a later start, a failed continue
     preflight, a continue refused for changed E3 code, a continue after an unrelated commit,
     calibration_incomplete (stop under --no-pause, refusals, --accept-incomplete-calibration),
     technical retries after an interrupted calibration, an interrupted clinical phase and unavailable
     phantoms, and the analysis of the retried run.
  5. (unless --quick) A mini end-to-end run through run_e3.py in self-test mode into
     REVPRIV/selftest/E3_<UTC>/ with 3 synthetic crops, 3 synthetic full-size volumes (two partners,
     one not constructible) and test-only phantom seeds 990000-990004: mode-flag refusals, dry run
     (nothing written), a corrupted input hash (refused before any folder exists), calibration, pause,
     --continue-run, refusals of a second run, then analysis/e3_analysis.py in ENV_TOOLS, and checks of
     the outcomes against the pattern stated in advance, of MONAI F1 as not declarable (declared float32;
     its default-writer files refused for units), of the labels, of path-free public files, and that
     nothing was written to the repository.
The TorchIO arm runs only if ENV_TORCHIO exists and imports torchio 1.2.1; otherwise its units must be
recorded as not attempted (installation).
"""
import argparse
from datetime import datetime, timezone
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT))
import e3_design as design  # noqa: E402

FAILURES = []


def check(condition, message):
    print(('PASS ' if condition else 'FAIL ') + message, flush=True)
    if not condition:
        FAILURES.append(message)


def part_design():
    crops, full, partners, not_constructible = design.frozen_clinical_sources(ROOT)
    units = design.build_units(crops, full, partners, not_constructible)
    counts = design.counts_by_fault(units)
    check(counts == design.PLANNED_COUNTS, f'planned counts per fault class {counts}')
    check(len(units) == design.PLANNED_TOTAL == 600, f'planned total {len(units)}')
    check(len({unit['unit_id'] for unit in units}) == len(units), 'unit identifiers are unique')
    f6 = [unit for unit in units if unit['fault_class'] == 'F6']
    nc = [unit for unit in f6 if unit['a_priori_state'] == 'not_constructible']
    check(len(nc) == 13 and {u['source_id'] for u in nc} >= {'Task02_Heart_la_029'},
          'F6: la_029 and the 12 Lung units are not constructible')
    check(all(unit['partner_id'] for unit in f6 if unit['a_priori_state'] == 'planned') and
          sum(unit['a_priori_state'] == 'planned' for unit in f6) == 11, 'F6: 11 constructible units with partners')
    check(partners.get('Task02_Heart_la_014') == 'Task02_Heart_la_017' and
          partners.get('Task02_Heart_la_026') == 'Task02_Heart_la_014', 'F6 partners follow Appendix B.5')
    order_ok = True
    seen = set()
    for unit in units:
        if unit['role'] == 'fault' and (unit['fault_class'], unit['producer'], unit['source_id']) not in seen:
            order_ok = False
        if unit['role'] == 'control':
            seen.add((unit['fault_class'], unit['producer'], unit['source_id']))
    check(order_ok, 'every fault unit follows its control unit')
    check(len(design.build_calibration_units(design.CALIBRATION_SEEDS)) == 65, '65 calibration units (13 x 5)')
    check(design.check_seeds(design.CALIBRATION_SEEDS, selftest=False) == list(design.CALIBRATION_SEEDS),
          'clinical calibration seeds 33000-33004')
    for seeds, selftest in (([30000, 990001], True), ([31000], True), ([33000, 33001], True), ([990000], False),
                            ([33000, 33001, 33002, 33003, 33005], False)):
        try:
            design.check_seeds(seeds, selftest)
            check(False, f'seed guard refuses {seeds} (selftest={selftest})')
        except ValueError:
            check(True, f'seed guard refuses {seeds} (selftest={selftest})')
    ok = {'final_state': 'completed', 'c3': {'status': 'satisfied'}}
    indeterminate = {'final_state': 'completed', 'c3': {'status': 'indeterminate', 'violating_intensity_voxels': 0,
                                                        'violating_roi_voxels': 0}}
    bad = {'final_state': 'completed', 'c3': {'status': 'indeterminate', 'violating_intensity_voxels': 0,
                                              'violating_roi_voxels': 1}}
    violated = {'final_state': 'completed', 'c3': {'status': 'violated'}}
    timeout = {'final_state': 'timeout'}
    check(design.declarable([ok] * 4 + [indeterminate]), 'declarable: satisfied or indeterminate with 0 violating')
    check(not design.declarable([ok] * 4 + [bad]), 'not declarable: a violating voxel in an indeterminate control')
    check(design.calibration_state([ok] * 4) == 'calibration_incomplete', 'fewer than 5 phantoms: calibration_incomplete')
    check(design.calibration_state([ok] * 4 + [timeout]) == 'calibration_incomplete',
          'an incomplete phantom unit: calibration_incomplete, not not_declarable')
    check(design.calibration_state([violated] + [ok] * 3 + [timeout]) == 'not_declarable',
          'a completed control that fails the rule decides not_declarable even with an incomplete unit')
    check(design.calibration_state([ok] * 5) == 'declarable', 'five satisfied controls: declarable')
    check(design.fault_outcome('indeterminate') == 'abstained' and design.fault_outcome('unavailable') == 'abstained'
          and design.fault_outcome('violated') == 'detected' and design.fault_outcome('satisfied') == 'missed',
          'fault outcome mapping')
    check(design.control_outcome('violated') == 'false_alarm', 'control outcome mapping')
    check(design.output_dtype('F1', 'monai') == 'float32' and all(
        design.output_dtype(fault, producer) == 'float64' for fault, producer in design.operations()
        if (fault, producer) != ('F1', 'monai')), 'declared output dtype: MONAI F1 float32 (documented), others float64')
    planned = [{'unit_id': 'A', 'phase': 'calibration'}, {'unit_id': 'B', 'phase': 'calibration'},
               {'unit_id': 'C', 'phase': 'calibration'}, {'unit_id': 'D', 'phase': 'calibration'}]
    first = [{'unit_id': 'A', 'final_state': 'completed'},
             {'unit_id': 'D', 'final_state': 'failed', 'reason_code': 'phantom_unavailable'}]
    retries = [{'unit_id': 'B-R1', 'retry_of': 'B', 'retry_number': 1, 'final_state': 'completed'},
               {'unit_id': 'D-R1', 'retry_of': 'D', 'retry_number': 1, 'final_state': 'completed'}]
    starts = [{'unit_id': 'A'}, {'unit_id': 'B'}, {'unit_id': 'B-R1', 'retry_of': 'B'}, {'unit_id': 'D-R1', 'retry_of': 'D'}]
    merged = design.merge_attempts(planned, first, retries, starts)
    check(merged['A']['unit_id'] == 'A' and merged['B']['unit_id'] == 'B-R1'
          and merged['B']['first_attempt_state'] == 'started_without_record' and merged['C']['final_state'] == 'unstarted'
          and merged['D']['unit_id'] == 'D-R1' and merged['D']['first_attempt_state'] == 'failed:phantom_unavailable',
          'merge of first attempts and technical retries')
    try:
        design.merge_attempts(planned, first, [{'unit_id': 'A-R1', 'retry_of': 'A', 'retry_number': 1,
                                                'final_state': 'completed'}], starts)
        check(False, 'a retry of a unit with a recorded outcome is refused')
    except ValueError:
        check(True, 'a retry of a unit with a recorded outcome is refused')


def part_helpers():
    import numpy as np
    from producers import common
    from run_sampling_study import affine_of, crop_plan
    from physical_contracts import Frame
    import SimpleITK as sitk
    rng = np.random.default_rng(990301)
    for spacing, shape in (((1.25, 1.25, float(np.float32(1.37))), (70, 73, 82)), ((0.78125, 0.78125, 2.5), (46, 46, 14)),
                           ((0.625, 0.625, 1.0), (112, 172, 97)), ((1.5, 1.5, 1.5), (10, 11, 12))):
        affine = np.eye(4)
        affine[:3, :3] = np.diag(np.asarray(spacing) * np.array([-1, -1, 1]))
        affine[:3, 3] = rng.uniform(-100, 100, 3)
        grid = common.f1_target_grid(affine, shape)
        expected = [int(np.floor((n - 1) * s / 1.5)) + 1 for n, s in zip(shape, spacing)]
        check(grid['shape'] == expected, f'F1 size floor((n-1)s/1.5)+1 for spacing {spacing}')
        check(np.array_equal(grid['affine'][:3, 3], affine[:3, 3]), 'F1 target origin equals the source origin exactly')
        check(np.allclose(np.linalg.norm(grid['affine'][:3, :3], axis=0), 1.5, atol=1e-12, rtol=0),
              'F1 target spacing is 1.5 mm')
        last = grid['index_map'][:3, :3] @ (np.asarray(grid['shape']) - 1)
        check(np.all(last <= np.asarray(shape) - 1 + 1e-9), 'F1 last target centre lies inside the source grid')
    mask = np.zeros((30, 31, 20), dtype=np.int16)
    mask[2:9, 10:25, 15:20] = 1
    frame = Frame(np.zeros(mask.shape), mask, np.eye(4))
    start, size, _ = crop_plan(frame, 3)
    check(common.f5_crop_bounds(mask) == ([int(v) for v in start], [int(v) for v in size]),
          'F5 crop bounds equal the frozen crop_plan(source, 3), including clipping at the grid edge')
    image = sitk.Image(5, 6, 7, sitk.sitkFloat32)
    image.SetSpacing((0.7, 1.1, 2.3))
    image.SetOrigin((-12.0, 33.0, 4.5))
    angle = 0.4
    image.SetDirection((np.cos(angle), -np.sin(angle), 0, np.sin(angle), np.cos(angle), 0, 0, 0, 1))
    check(np.allclose(common.ras_affine_from_lps_geometry(image.GetOrigin(), image.GetSpacing(), image.GetDirection()),
                      affine_of(image), atol=0, rtol=0), 'LPS->RAS conversion equals the frozen affine_of')
    origin, spacing, direction = common.lps_geometry_from_ras_affine(affine_of(image))
    check(np.allclose(origin, image.GetOrigin()) and np.allclose(spacing, image.GetSpacing())
          and np.allclose(direction, image.GetDirection()), 'RAS->LPS round trip')


def part_stage_handling(roots, work):
    import run_e3
    work.mkdir(parents=True)
    environment = run_e3.child_environment()
    interpreter = Path(roots['environments']['ENV_ORACLE'])
    base = {'selftest': True, 'unit': {'unit_id': 'stage_test'}}
    record, result = run_e3.run_stage(interpreter, 'selftest_sleep', {**base, 'seconds': 0.1}, work, 'ok', work,
                                      time.monotonic() + 60, environment)
    check(record['state'] == 'completed' and result['completed'], 'stage completed')
    record, _ = run_e3.run_stage(interpreter, 'selftest_sleep', {**base, 'seconds': 30}, work, 'slow', work,
                                 time.monotonic() + 3, environment)
    check(record['state'] == 'timeout' and record['wall_seconds'] < 20, 'stage timeout at the unit budget')
    record, _ = run_e3.run_stage(interpreter, 'selftest_fail', base, work, 'fail', work, time.monotonic() + 60,
                                 environment)
    check(record['state'] == 'failed' and record['reason_code'].startswith('stage_exception'),
          'stage failure with an exception keeps a reason code')
    record, _ = run_e3.run_stage(interpreter, 'selftest_fail', {**base, 'exit_without_record': True}, work, 'exit', work,
                                 time.monotonic() + 60, environment)
    check(record['state'] == 'failed' and record['reason_code'] == 'stage_exit_7_without_record',
          'stage exit without a record')
    record, _ = run_e3.run_stage(interpreter, 'selftest_sleep', {**base, 'seconds': 0.1, 'exit_code_after_record': 5},
                                 work, 'unclean', work, time.monotonic() + 60, environment)
    check(record['state'] == 'failed' and record['reason_code'] == 'nonzero_exit_5_after_completed_record',
          'a complete record followed by an unclean exit is failed with its own reason code')
    record, _ = run_e3.run_stage(interpreter, 'selftest_sleep', {**base, 'seconds': 0.1}, work, 'late', work,
                                 time.monotonic() - 1, environment)
    check(record['state'] == 'timeout' and record['reason_code'] == 'unit_budget_exhausted_before_stage',
          'no stage starts after the unit budget is spent')
    record, result = run_e3.run_stage(interpreter, 'selftest_sleep', {'selftest': False, 'seconds': 0.1,
                                                                      'unit': {'unit_id': 'x'}},
                                      work, 'guard', work, time.monotonic() + 60, environment)
    check(record['state'] == 'failed', 'self-test stages refuse to run outside a self-test task')


class SimulatedCrash(BaseException):
    """An interruption (host restart, killed launcher) inside a unit: not caught by the launcher."""


def part_state_machine(roots_path, roots, work, tools):
    """run_e3.main() in clinical mode with stubs: no worker, no study file, records only in the scratch folder."""
    import run_e3
    work.mkdir(parents=True)
    fake_root, fake_revpriv = work / 'fake_root', work / 'fake_revpriv'
    fake_roots = dict(roots)
    fake_roots['roots'] = dict(roots['roots'], REVPRIV=str(fake_revpriv))
    fake_roots['environments'] = dict(roots['environments'], ENV_TORCHIO=str(work / 'no_such_interpreter.exe'))
    roots_file = work / 'roots_fake.json'
    roots_file.write_text(json.dumps(fake_roots), encoding='utf-8')
    record_file = work / 'torchio_installation_attempt.txt'
    record_file.write_text('stub record of a failed installation attempt\n', encoding='utf-8')
    crops, full, partners, not_constructible = design.frozen_clinical_sources(ROOT)  # public records only
    planned_units = design.build_units(crops, full, partners, not_constructible)
    runnable = [u for u in planned_units if u['producer'] != 'torchio' and u['a_priori_state'] == 'planned']
    crash_unit = next(u['unit_id'] for u in runnable if u['index'] >= 300 and u['role'] == 'fault')
    crash_index = next(u['index'] for u in runnable if u['unit_id'] == crash_unit)
    timeout_unit = next(u['unit_id'] for u in runnable if u['index'] > crash_index + 20 and u['role'] == 'control')
    real = {name: getattr(run_e3, name) for name in ('ROOT', 'preflight', 'verify_frozen_inputs', 'clinical_sources',
                                                     'c4_configurations', 'run_stage', 'execute_unit',
                                                     'e3_code_hashes')}
    control = {'preflight': [], 'behaviour': None, 'phantoms_fail': False, 'code_change': False}

    def fake_preflight(roots_path, experiment, environments, required_files=()):
        passed, commit = control['preflight'].pop(0) if control['preflight'] else (True, 'c0')
        public = {'checks': {'stub': passed}, 'code_commit': commit, 'passed': passed, 'label': design.LABEL,
                  'protocol_id': 'stub', 'revision_freeze_sha256': 'stub', 'code_files_sha256': {},
                  'protocol_files_sha256_now': {'protocol/revision_2026-12/DEVIATIONS.md': 'stub'}}
        return passed, public, {'stub': True}

    def fake_sources(run):
        private = {'crops': {c['id']: {'image': 'stub', 'mask': 'stub'} for c in crops},
                   'full_volumes': {v['id']: {'image': 'stub', 'mask': 'stub'} for v in full}}
        return crops, full, partners, not_constructible, private, {'stub': True}

    def fake_run_stage(interpreter, stage, task, work_dir, name, cwd, deadline, environment):
        if stage != 'phantoms':
            raise AssertionError('Only the phantoms stage reaches run_stage in this test.')
        if control['phantoms_fail']:
            return {'stage': stage, 'name': name, 'state': 'failed', 'reason_code': 'stub_failure'}, None
        directory = Path(task['output_dir'])
        directory.mkdir(parents=True, exist_ok=True)
        public, private = [], []
        for seed in task['seeds']:
            paths = {role: directory / f'phantom_{seed}_{role}.nii.gz' for role in ('image', 'mask')}
            for role, path in paths.items():
                path.write_bytes(f'stub {role} {seed}'.encode('utf-8'))
            public.append({'seed': seed, **{f'{role}_sha256': hashlib.sha256(path.read_bytes()).hexdigest()
                                            for role, path in paths.items()}})
            private.append({'seed': seed, **{role: str(path) for role, path in paths.items()}})
        return {'stage': stage, 'name': name, 'state': 'completed'}, {'public': {'phantoms': public},
                                                                     'private': {'phantoms': private}}

    def fake_execute(run, unit, source, partner, starts, retry=None):
        identity = run_e3.unit_identity(unit, retry)
        start = {'unit_id': identity['unit_id'], 'index': unit['index'], 'phase': unit['phase'],
                 'attempt_started_utc': run_e3.now()}
        if retry is not None:
            start.update(retry_of=unit['unit_id'], retry_number=retry['number'])
        run_e3.emit(starts, start)
        action = control['behaviour'](unit, retry) if control['behaviour'] else 'completed'
        if action == 'crash':
            raise SimulatedCrash()
        arms = {}
        for arm in unit['arms']:
            arms[arm] = {'c3': {'status': 'violated' if arm == 'fault' else 'satisfied', 'violating_roi_voxels':
                                3 if arm == 'fault' else 0, 'violating_intensity_voxels': 0,
                                'checks': {'position': True, 'roi': arm != 'fault'}},
                         'c1': {d: {'status': 'satisfied'} for d in design.DECODERS},
                         'c2': {d: {'status': 'satisfied'} for d in design.DECODERS}}
            if arm == 'fault':
                arms[arm]['activity'] = {'active': True}
        record = {**identity, 'attempt_started_utc': start['attempt_started_utc'], 'final_state': action,
                  'reason_code': None if action == 'completed' else 'stub_' + action, 'stages': {},
                  'check': {'arms': arms} if action == 'completed' else None,
                  'production': {'arms': {arm: {'candidate': {'image_sha256': 'x', 'mask_sha256': 'y'}}
                                          for arm in unit['arms']}},
                  'c4_state': 'completed' if unit['phase'] == 'clinical' else 'not_applicable',
                  'c4': {'arms': {arm: {'status': 'satisfied'} for arm in unit['arms']}}
                  if unit['phase'] == 'clinical' else None,
                  'unit_wall_seconds': 0.01, 'on_battery': False}
        return record

    def fake_hashes():
        hashes = real['e3_code_hashes']()
        if control['code_change']:
            hashes['e3_design.py'] = '0' * 64
        return hashes

    def invoke(*extra):
        sys.argv = ['run_e3.py', '--roots', str(roots_file), '--clinical', *extra]
        try:
            run_e3.main()
            return 'ok'
        except SystemExit as error:
            return 'exit: ' + str(error)
        except SimulatedCrash:
            return 'crash'

    def scenario(name):
        root, revpriv = fake_root / name, fake_revpriv / name
        fake_roots['roots']['REVPRIV'] = str(revpriv)
        roots_file.write_text(json.dumps(fake_roots), encoding='utf-8')
        run_e3.ROOT = root
        control.update(preflight=[], behaviour=None, phantoms_fail=False, code_change=False)
        return root / 'results' / 'revision_2026_12' / 'E3', revpriv / 'E3'

    def state_of(private):
        return json.loads((private / 'run_state.json').read_text(encoding='utf-8'))['state']

    def rows(path):
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]

    run_e3.preflight, run_e3.verify_frozen_inputs = fake_preflight, lambda: None
    run_e3.clinical_sources, run_e3.c4_configurations = fake_sources, lambda: {'mr': {'stub': 1}, 'ct': {'stub': 2}}
    run_e3.run_stage, run_e3.execute_unit, run_e3.e3_code_hashes = fake_run_stage, fake_execute, fake_hashes
    saved_argv, saved_seeds = sys.argv, design.CALIBRATION_SEEDS
    # The stubbed clinical-mode plan uses test-only seeds: seeds 33000-33004 never appear, even in a stub.
    design.CALIBRATION_SEEDS = tuple(range(design.SELFTEST_SEED_FLOOR, design.SELFTEST_SEED_FLOOR + 5))
    timeout_calibration = f'CAL-F3-sitk_nibabel-{design.CALIBRATION_SEEDS[2]}'
    crash_calibration = f'CAL-F2-nibabel-{design.CALIBRATION_SEEDS[1]}'
    try:
        for argv, label in ((['--selftest-inputs', 'm.json'], 'self-test inputs without a self-test folder'),
                            (['--clinical', '--selftest-dir', 'd', '--selftest-inputs', 'm.json'], 'two modes'),
                            ([], 'no mode'), (['--clinical', '--accept-incomplete-calibration'],
                                              'acceptance outside --continue-run'),
                            (['--clinical', '--continue-run', '--technical-retry', 'x'], 'two actions')):
            sys.argv = ['run_e3.py', '--roots', str(roots_file), *argv]
            try:
                run_e3.parse_args()
                check(False, f'mode flags refused: {label}')
            except SystemExit as error:
                check(error.code == 2, f'mode flags refused: {label}')

        public, private = scenario('A_torchio_missing')
        outcome = invoke()
        check(outcome.startswith('exit') and 'ENV_TORCHIO does not exist' in outcome and not public.exists()
              and not private.exists(), 'a never-created ENV_TORCHIO refuses the clinical run before any record')
        outcome = invoke('--verify-inputs-only')
        check(outcome.startswith('exit') and 'would refuse' in outcome and not public.exists(),
              'the dry run exits non-zero when the real invocation would refuse')

        public, private = scenario('B_failed_first_preflight')
        control['preflight'] = [(False, 'c0')]
        outcome = invoke('--torchio-installation-record', str(record_file))
        names = sorted(p.name for p in public.iterdir()) if public.exists() else []
        check(outcome.startswith('exit') and len(names) == 1 and names[0].startswith('preflight_failed_')
              and not (private / 'run_state.json').exists(), 'a failed first preflight is recorded under its own name')
        control['preflight'] = [(True, 'c0')]
        outcome = invoke('--torchio-installation-record', str(record_file))
        check(outcome == 'ok' and state_of(private) == 'calibration_complete',
              'a later first invocation starts E3 after a failed preflight (nothing was attempted)')
        torchio = json.loads((public / 'environment_torchio.json').read_text(encoding='utf-8'))
        check(torchio['reason_code'] == 'installation_failed' and torchio.get('installation_attempt_record_sha256'),
              'the TorchIO installation record is hashed into environment_torchio.json')
        outcome = invoke('--torchio-installation-record', str(record_file))
        check(outcome.startswith('exit') and 'never re-run' in outcome, 'a second first invocation is refused')
        control['code_change'] = True
        outcome = invoke('--continue-run')
        check(outcome.startswith('exit') and 'E3 code differs' in outcome and not (public / 'preflight_continue.json').exists()
              and state_of(private) == 'calibration_complete', '--continue-run is refused for changed E3 code, writing nothing')
        control['code_change'] = False
        control['preflight'] = [(False, 'c0')]
        outcome = invoke('--continue-run')
        failed = [p.name for p in public.iterdir() if p.name.startswith('preflight_continue_failed_')]
        check(outcome.startswith('exit') and len(failed) == 1 and state_of(private) == 'calibration_complete',
              'a failed continue preflight is recorded under its own name and the run keeps waiting')
        control['preflight'] = [(True, 'c1')]
        outcome = invoke('--continue-run')
        record = json.loads((public / 'run_record.json').read_text(encoding='utf-8')) \
            if (public / 'run_record.json').exists() else {}
        check(outcome == 'ok' and state_of(private) == 'complete' and record.get('code_commit') == 'c1'
              and record.get('code_commit_calibration') == 'c0',
              '--continue-run succeeds after a failed attempt and after an unrelated commit (E3 code unchanged)')
        outcome = invoke('--continue-run')
        check(outcome.startswith('exit'), 'a second --continue-run is refused')
        outcome = invoke('--technical-retry', 'stub')
        check(outcome.startswith('exit') and 'interruption' in outcome, 'a technical retry of a complete run is refused')

        public, private = scenario('C_calibration_incomplete')
        control['behaviour'] = lambda unit, retry: 'timeout' if unit['unit_id'] == timeout_calibration \
            else 'completed'
        outcome = invoke('--no-pause', '--torchio-installation-record', str(record_file))
        check(outcome.startswith('exit') and 'incomplete' in outcome and state_of(private) == 'calibration_incomplete'
              and not (public / 'cases.jsonl').exists(), 'calibration_incomplete stops the run even under --no-pause')
        declarability = json.loads((public / 'declarability.json').read_text(encoding='utf-8'))
        check(declarability['operations']['F3:sitk_nibabel']['state'] == 'calibration_incomplete'
              and declarability['operations']['F3:sitk_nibabel']['declarable'] is None,
              'an incomplete calibration unit gives calibration_incomplete, not not_declarable')
        outcome = invoke('--continue-run')
        check(outcome.startswith('exit') and 'accept-incomplete-calibration' in outcome,
              '--continue-run needs --accept-incomplete-calibration')
        outcome = invoke('--technical-retry', 'stub')
        check(outcome.startswith('exit') and 'never retried' in outcome, 'a recorded timeout is never retried')
        control['behaviour'] = None
        outcome = invoke('--continue-run', '--accept-incomplete-calibration')
        cases = rows(public / 'cases.jsonl') if (public / 'cases.jsonl').exists() else []
        f3 = [row for row in cases if row['fault_class'] == 'F3']
        check(outcome == 'ok' and f3 and all(row['final_state'] == 'not_attempted' and
                                              row['reason_code'] == 'calibration_incomplete' for row in f3),
              'accepted incomplete calibration: the units of that operation are not_attempted (calibration_incomplete)')

        public, private = scenario('D_interrupted_calibration')
        control['behaviour'] = lambda unit, retry: 'crash' if unit['unit_id'] == crash_calibration and retry is None \
            else 'completed'
        outcome = invoke('--torchio-installation-record', str(record_file))
        check(outcome == 'crash' and state_of(private) == 'calibration_started', 'an interrupted calibration is calibration_started')
        check(invoke('--continue-run').startswith('exit'), '--continue-run is refused after an interrupted calibration')
        check('never re-run' in invoke('--torchio-installation-record', str(record_file)),
              'a new first invocation is refused after an interrupted calibration')
        control['behaviour'] = None
        outcome = invoke('--technical-retry', 'host restart (stub)')
        retried = rows(public / 'calibration_retry_1.jsonl') if (public / 'calibration_retry_1.jsonl').exists() else []
        first = rows(public / 'calibration.jsonl')
        interrupted = [row for row in retried if row['retry_of'] == crash_calibration]
        check(outcome == 'ok' and state_of(private) == 'calibration_complete' and len(first) + len(retried) == 65
              and interrupted and interrupted[0]['first_attempt_state'] == 'started_without_record'
              and all(row['unit_id'].endswith('-R1') for row in retried),
              'the technical retry runs the units without a record, labelled -R1, and calibration completes')
        control['behaviour'] = lambda unit, retry: 'crash' if unit['unit_id'] == crash_unit and retry is None \
            else 'completed'
        outcome = invoke('--continue-run')
        check(outcome == 'crash' and state_of(private) == 'clinical_started', 'an interrupted clinical phase is clinical_started')
        check(invoke('--continue-run').startswith('exit'), '--continue-run is refused after an interrupted clinical phase')
        control['behaviour'] = lambda unit, retry: 'timeout' if unit['unit_id'] == timeout_unit else 'completed'
        outcome = invoke('--technical-retry', 'host restart (stub)')
        record = json.loads((public / 'run_record.json').read_text(encoding='utf-8')) \
            if (public / 'run_record.json').exists() else {}
        clinical_retried = rows(public / 'cases_retry_2.jsonl') if (public / 'cases_retry_2.jsonl').exists() else []
        check(outcome == 'ok' and state_of(private) == 'complete' and clinical_retried
              and len(rows(public / 'cases.jsonl')) + len(clinical_retried) == 600
              and record.get('effective_records') == 600 and len(record.get('technical_retries', [])) == 2,
              'the clinical technical retry completes the 600 units and the run record lists both retries')
        analysis = subprocess.run([tools, '-I', '-B', '-X', 'utf8', str(HERE / 'analysis' / 'e3_analysis.py'), '--run-dir',
                                   str(public)], capture_output=True, text=True, encoding='utf-8',
                                  env={**{k: v for k, v in os.environ.items() if not k.upper().startswith('PYTHON')},
                                       'PYTHONDONTWRITEBYTECODE': '1'})
        (work / 'analysis_D_stdout.txt').write_text(analysis.stdout + '\n' + analysis.stderr, encoding='utf-8')
        check(analysis.returncode == 0, 'the analysis runs on a run with technical retries')
        if analysis.returncode == 0:
            states = list(csv.DictReader((public / 'tables' / 'unit_states.csv').open(encoding='utf-8')))
            attempts = list(csv.DictReader((public / 'tables' / 'attempts.csv').open(encoding='utf-8')))
            retried_units = [row for row in states if row['technical_retry'] == 'True']
            check(len(states) == 665 and retried_units and all(row['final_state'] in ('completed', 'not_constructible',
                                                                                       'not_attempted', 'timeout')
                                                                for row in states),
                  'analysis: one effective state per planned unit, retried units labelled')
            check(any(row['final_state'] == 'started_without_record' and row['unit_id'] == crash_calibration
                      for row in attempts), 'analysis: the interrupted first attempt is retained in attempts.csv')
            summary = json.loads((public / 'tables' / 'summary.json').read_text(encoding='utf-8'))
            check(summary['run_record_hashes_verified'] is True and summary['analysis_code_equal_to_run_code'] is True,
                  'analysis: run record hashes verified and the analysis code equals the run code')

        public, private = scenario('E_phantoms_unavailable')
        control['phantoms_fail'] = True
        outcome = invoke('--torchio-installation-record', str(record_file))
        check(outcome.startswith('exit') and state_of(private) == 'calibration_incomplete',
              'unavailable phantoms leave the calibration incomplete')
        control['phantoms_fail'] = False
        outcome = invoke('--technical-retry', 'phantom stage interrupted (stub)')
        check(outcome == 'ok' and state_of(private) == 'calibration_complete'
              and (public / 'declarability_retry_1.json').exists()
              and (public / 'calibration_phantoms_retry_1.json').exists(),
              'a technical retry writes the phantoms again and completes the calibration (superseding record)')
        superseding = json.loads((public / 'declarability_retry_1.json').read_text(encoding='utf-8'))
        check((superseding.get('supersedes') or {}).get('file') == 'declarability.json',
              'the superseding declarability record names the record it supersedes')
    finally:
        for name, value in real.items():
            setattr(run_e3, name, value)
        sys.argv, design.CALIBRATION_SEEDS = saved_argv, saved_seeds


def run(command, cwd, timeout=7200):
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    process = subprocess.run(command, cwd=str(cwd), env=environment, capture_output=True, text=True, encoding='utf-8',
                             timeout=timeout)
    return process


def part_end_to_end(roots_path, roots, base):
    import e3_synthetic
    revpriv = Path(roots['roots']['REVPRIV'])
    check((revpriv / 'selftest') in base.parents, 'self-test folder lies under REVPRIV/selftest/')
    results_e3 = ROOT / 'results' / 'revision_2026_12' / design.EXPERIMENT
    results_before = results_e3.exists()
    seeds = list(range(design.SELFTEST_SEED_FLOOR, design.SELFTEST_SEED_FLOOR + 5))
    manifest_path, manifest = e3_synthetic.write_manifest(base / 'inputs', seeds)
    oracle = roots['environments']['ENV_ORACLE']
    script = [oracle, '-I', '-B', '-X', 'utf8', str(HERE / 'run_e3.py'), '--roots', str(roots_path)]
    launcher = script + ['--selftest-dir', str(base / 'run'), '--selftest-inputs', str(manifest_path)]
    lonely = run(script + ['--selftest-inputs', str(manifest_path), '--verify-inputs-only'], base)
    check(lonely.returncode == 2 and '--selftest-dir and --selftest-inputs' in lonely.stderr,
          '--selftest-inputs without --selftest-dir is refused (never the clinical run)')
    mixed = run(launcher + ['--clinical', '--verify-inputs-only'], base)
    check(mixed.returncode == 2 and not (base / 'run').exists(), '--clinical with the self-test flags is refused')
    dry = run(launcher + ['--verify-inputs-only'], base)
    check(dry.returncode == 0 and '"written": false' in dry.stdout and not (base / 'run').exists(),
          'the dry run verifies the inputs and the plan and writes nothing')
    corrupted = json.loads(manifest_path.read_text(encoding='utf-8'))
    corrupted['crops'][0]['mask_sha256'] = '0' * 64
    bad_manifest = base / 'inputs' / 'selftest_inputs_corrupted.json'
    bad_manifest.write_text(json.dumps(corrupted), encoding='utf-8')
    bad = run(script + ['--selftest-dir', str(base / 'run_bad'), '--selftest-inputs', str(bad_manifest), '--no-pause'],
              base)
    check(bad.returncode != 0 and 'SHA-256' in (bad.stdout + bad.stderr) and not (base / 'run_bad').exists(),
          'an input that differs from its recorded SHA-256 stops the launcher before any folder or worker')
    t0 = time.perf_counter()
    first = run(launcher, base)
    (base / 'launcher_first_stdout.txt').write_text(first.stdout + '\n' + first.stderr, encoding='utf-8')
    check(first.returncode == 0, f'first invocation (calibration) exits 0 ({time.perf_counter() - t0:.0f} s)')
    public, private = base / 'run' / 'public' / 'E3', base / 'run' / 'private' / 'E3'
    state = json.loads((private / 'run_state.json').read_text(encoding='utf-8'))
    check(state['state'] == 'calibration_complete', 'the run pauses after calibration')
    check(not (public / 'cases.jsonl').exists(), 'no clinical unit runs before --continue-run')
    again = run(launcher, base)
    check(again.returncode != 0 and 'never re-run' in (again.stdout + again.stderr),
          'a second first invocation is refused')
    t1 = time.perf_counter()
    second = run(launcher + ['--continue-run'], base)
    (base / 'launcher_continue_stdout.txt').write_text(second.stdout + '\n' + second.stderr, encoding='utf-8')
    check(second.returncode == 0, f'--continue-run (clinical units) exits 0 ({time.perf_counter() - t1:.0f} s)')
    third = run(launcher + ['--continue-run'], base)
    check(third.returncode != 0, 'a second --continue-run is refused')
    retry = run(launcher + ['--technical-retry', 'none'], base)
    check(retry.returncode != 0, 'a technical retry of a complete run is refused')
    plan = json.loads((public / 'plan.json').read_text(encoding='utf-8'))
    binding = json.loads((public / 'plan_binding.json').read_text(encoding='utf-8'))
    check(hashlib.sha256((public / 'plan.json').read_bytes()).hexdigest() == binding['plan_sha256'],
          'plan hash equals the binding written before the first worker')
    check(plan['correction_policy'] == design.CORRECTION_POLICY and plan['producer_configuration']
          and plan['declared_output_dtype']['exceptions'] == [{'fault_class': 'F1', 'producer': 'monai',
                                                               'output_dtype': 'float32'}],
          'the plan pre-specifies the correction policy, the producer configuration and the declared output dtypes')
    starts = [json.loads(line) for line in (public / 'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines()]
    check(all(start['attempt_started_utc'] > binding['written_utc'] for start in starts),
          'every attempt started after the plan was hashed')
    rows = [json.loads(line) for line in (public / 'cases.jsonl').read_text(encoding='utf-8').splitlines()]
    calibration = [json.loads(line) for line in (public / 'calibration.jsonl').read_text(encoding='utf-8').splitlines()]
    check(len(rows) == len(plan['units']) and len(calibration) == len(plan['calibration_units']),
          'every planned unit has a ledger record')
    check(not any('record_key_collisions' in row for row in rows + calibration),
          'no stage record overwrote an identifying field of its unit')
    check(all(row.get('label') == design.LABEL for row in rows + calibration + starts),
          'every ledger line carries the label')
    record = json.loads((public / 'run_record.json').read_text(encoding='utf-8'))
    check(record['redacted_public_strings'] == 0 and record['stray_files_in_working_directory'] == 0,
          'no path redaction was needed and no stray file was written')
    torchio = json.loads((public / 'environment_torchio.json').read_text(encoding='utf-8'))
    tio_rows = [row for row in rows if row['producer'] == 'torchio']
    if not torchio['available']:
        check(all(row['final_state'] == 'not_attempted' and row['reason_code'] == 'not_executed_installation'
                  for row in tio_rows), 'TorchIO units are not attempted (installation) without ENV_TORCHIO')
    else:
        check(torchio.get('smoke_test', {}).get('passed') is True, 'the TorchIO smoke test passed before the plan')
    nc = [row for row in rows if row['final_state'] == 'not_constructible']
    check(len(nc) == 1 and nc[0]['source_id'] == 'SYN_full_03', 'the F6 unit without a partner is not constructible')
    monai = [row for row in rows if row['producer'] == 'monai']
    check(monai and all(row['final_state'] == 'not_declarable' for row in monai),
          'MONAI F1 units are not declarable (declared float32, its documented output dtype)')
    executed = [row for row in rows if row['final_state'] not in ('not_constructible', 'not_attempted',
                                                                    'not_declarable')]
    check(all(row['final_state'] == 'completed' for row in executed), 'every executed unit completed')
    check(all(row['c4_state'] == 'completed' for row in executed), 'C4 completed for every executed unit')
    f6 = [row for row in executed if row['fault_class'] == 'F6']
    check(f6 and all(set(row['stages']) == {'producer', 'check', 'c4_control', 'c4_fault'}
                     and set(row['c4']['arms']) == {'control', 'fault'} for row in f6),
          'F6: one C4 process per arm (one native extraction per fresh process)')
    check(all(row['unit_wall_seconds'] < design.TIMEOUT_SECONDS_PER_UNIT for row in executed),
          'every unit finished within the 300 s budget (max {:.0f} s)'.format(
              max(row['unit_wall_seconds'] for row in executed)))
    tools = roots['environments']['ENV_TOOLS']
    analysis = run([tools, '-I', '-B', '-X', 'utf8', str(HERE / 'analysis' / 'e3_analysis.py'), '--run-dir',
                    str(public)], base)
    (base / 'analysis_stdout.txt').write_text(analysis.stdout + '\n' + analysis.stderr, encoding='utf-8')
    check(analysis.returncode == 0, 'analysis runs in ENV_TOOLS')
    tables = public / 'tables'
    for path in sorted(tables.iterdir()):
        if path.suffix == '.json':
            check(json.loads(path.read_text(encoding='utf-8')).get('label') == design.LABEL, f'label in {path.name}')
        elif path.suffix == '.csv':
            with path.open(encoding='utf-8') as handle:
                rows_csv = list(csv.DictReader(handle))
            check(bool(rows_csv) and all(row['label'] == design.LABEL for row in rows_csv), f'label column in {path.name}')
    again = run([tools, '-I', '-B', '-X', 'utf8', str(HERE / 'analysis' / 'e3_analysis.py'), '--run-dir', str(public)],
                base)
    check(again.returncode != 0, 'analysis refuses an existing tables folder')
    matrix = json.loads((tables / 'T-E3.2_detection_matrix.json').read_text(encoding='utf-8'))['rows']

    def cell(fault, producer, comparator, decoder):
        return next(row for row in matrix if row['fault_class'] == fault and row['producer'] == producer
                    and row['comparator'] == comparator and row['decoder'] == decoder)
    expected = {('F1', 'C1', 'sitk'): 'missed', ('F1', 'C2', 'sitk'): 'missed', ('F1', 'C3', 'radaccord_readers'): 'detected',
                ('F2', 'C1', 'sitk'): 'missed', ('F2', 'C2', 'sitk'): 'detected', ('F3', 'C1', 'sitk'): 'missed',
                ('F3', 'C2', 'sitk'): 'detected', ('F3', 'C3', 'radaccord_readers'): 'detected',
                ('F4', 'C1', 'sitk'): 'missed', ('F4', 'C1', 'nibabel'): 'detected', ('F4', 'C2', 'sitk'): 'missed',
                ('F4', 'C2', 'nibabel'): 'detected', ('F4', 'C3', 'radaccord_readers'): 'abstained',
                ('F5', 'C1', 'sitk'): 'missed', ('F5', 'C2', 'sitk'): 'detected', ('F5', 'C3', 'radaccord_readers'): 'detected',
                ('F6', 'C1', 'sitk'): 'missed', ('F6', 'C2', 'sitk'): 'missed', ('F6', 'C3', 'radaccord_readers'): 'detected'}
    for (fault, comparator, decoder), outcome in expected.items():
        for producer in design.FAULT_CLASSES[fault]['producers']:
            if (producer == 'torchio' and not torchio['available']) or producer == 'monai':
                continue
            row = cell(fault, producer, comparator, decoder)
            active = row['active']
            check(active > 0 and row[outcome] == active,
                  f'{fault} {producer} {comparator}/{decoder}: all {active} active faults {outcome}')
    for producer in ('sitk', 'nibabel_processing', 'scipy_ndimage'):
        row = cell('F1', producer, 'C3', 'radaccord_readers')
        check(row['detected_in_faulted_component'] == row['detected'] > 0
              and row['detected_with_paired_control_false_alarm'] == 0,
              f'F1 {producer}: every C3 detection rests on ROI violations; no paired control is a false alarm')
    for producer in ('sitk', 'torchio'):
        if producer == 'torchio' and not torchio['available']:
            continue
        row = cell('F2', producer, 'C3', 'radaccord_readers')
        check(row['detected'] == row['active'] > 0, f'F2 {producer} C3 detects (SimpleITK writer keeps mm units)')
    row = cell('F2', 'nibabel', 'C3', 'radaccord_readers')
    check(row['abstained'] == row['active'] > 0,
          'F2 nibabel C3 abstains: Nifti1Image(array, eye(4)) has no millimetre units, which the readers refuse')
    controls = json.loads((tables / 'T-E3.3_controls_and_f4_decoders.json').read_text(encoding='utf-8'))
    for row in controls['controls']:
        if row['comparator'] == 'C4' and row['completed_controls']:
            check(row['c4_stage_not_completed'] == 0 and row['satisfied'] == row['completed_controls'],
                  f'{row["fault_class"]} {row["producer"]} C4 controls satisfied; stage failures counted apart')
        if row['comparator'] != 'C3' or row['completed_controls'] == 0:
            continue
        tie = 1 if row['fault_class'] == 'F1' else 0
        check(row['false_alarm'] == 0 and row['abstained'] == tie,
              f'{row["fault_class"]} {row["producer"]} controls: no C3 false alarm ({row["satisfied"]} satisfied, '
              f'{row["abstained"]} abstained)')
    decoders = controls['f4_decoders']
    images = [row for row in decoders if row['arm'] == 'fault' and row['file'] == 'image']
    masks = [row for row in decoders if row['arm'] == 'fault' and row['file'] == 'mask']
    check(images and all(row['nibabel_equals_sform'] and row['sitk_equals_qform'] and not row['sitk_equals_sform']
                         for row in images), 'F4 decoder record: nibabel decodes the sform, SimpleITK the qform')
    check(all(abs(row['nibabel_minus_source_mm'] - 5.0) < 1e-3 and row['sitk_minus_source_mm'] < 1e-4 for row in images),
          'F4 decoder record: image 5 mm from the source with nibabel, at the source with SimpleITK')
    check(masks and all(row['nibabel_minus_source_mm'] < 1e-4 and row['sitk_minus_source_mm'] < 1e-4 for row in masks),
          'F4 fault: the mask keeps consistent forms at the source (image only)')
    summary = json.loads((tables / 'summary.json').read_text(encoding='utf-8'))
    check(not summary['negative_results']['active_faults_missed_by_c3_in_declarable_producers'],
          'no active fault missed by C3')
    check(not summary['negative_results']['c3_false_alarms_on_controls'], 'no C3 false alarm on a control')
    not_declarable = summary['negative_results']['producer_operations_not_declarable']
    check([entry['operation'] for entry in not_declarable] == ['F1:monai'] and all(
        phantom['c3_reason'] == 'Candidate storage dtype differs from the declared native output'
        and phantom['declared_output_dtype'] == 'float32' for phantom in not_declarable[0]['phantoms']),
        'negative result: MONAI F1 not declarable on all 5 phantoms (float32 cannot match the float64 decoding)')
    check(summary['default_writer_reader_verdicts'].get('monai') == {'accepted': 0, 'refused': 5,
                                                                     'reasons': {'units_not_millimetre': 5}},
          "MONAI's default-writer files are refused by RadAccord's reader (units), recorded on all 5 phantoms")
    expected_not_executed = [] if torchio['available'] else ['F1:torchio', 'F2:torchio']
    check(sorted(entry['operation'] for entry in summary['producer_operations_not_executed']) == expected_not_executed
          and not summary['producer_operations_calibration_incomplete'],
          'operations not executed (installation) are reported apart from not declarable')
    check(summary['analysis_code_equal_to_run_code'] is True and summary['run_record_hashes_verified'] is True,
          'the analysis verifies the run record and its own code hash')
    declarability = json.loads((public / 'declarability.json').read_text(encoding='utf-8'))
    states = {key: value['state'] for key, value in declarability['operations'].items()}
    check(all(state == 'declarable' for key, state in states.items() if key not in ('F1:monai', 'F1:torchio', 'F2:torchio'))
          and states['F1:monai'] == 'not_declarable', f'declarability on the test phantoms {states}')
    texts = [path.read_text(encoding='utf-8') for path in public.rglob('*') if path.is_file()]
    pattern = re.compile(r'[A-Za-z]:[\\/]|\\\\Users|/Users/|' + re.escape(str(Path.home().name)) + r'[\\/]')
    check(not any(pattern.search(text) for text in texts), 'public self-test files are path-free')
    check(results_e3.exists() == results_before, 'nothing was written to results/revision_2026_12/E3')
    caches = [path for path in ROOT.rglob('__pycache__')]
    check(not caches, 'no __pycache__ folder in the repository')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--quick', action='store_true', help='Skip the end-to-end run.')
    args = parser.parse_args()
    args.roots = args.roots.resolve()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    base = Path(roots['roots']['REVPRIV']) / 'selftest' / f'E3_{stamp}'
    base.mkdir(parents=True)
    part_design()
    part_helpers()
    part_stage_handling(roots, base / 'stage_handling')
    part_state_machine(args.roots, roots, base / 'state_machine', roots['environments']['ENV_TOOLS'])
    if not args.quick:
        part_end_to_end(args.roots, roots, base)
    print(json.dumps({'selftest_folder_name': base.name, 'failures': len(FAILURES)}, indent=1))
    if FAILURES:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
