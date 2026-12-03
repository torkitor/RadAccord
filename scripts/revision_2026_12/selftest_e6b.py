"""Self-test of experiment E6b on synthetic images only; no study image is opened.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e6b.py --roots <REVPRIV/roots.json>

Run with ENV_TOOLS. It writes only into a new folder REVPRIV/selftest/e6b_<UTC time>/ and checks:
  1. shared definitions: obliquity cases, the unit plan (156 units, 144 exports and 300 subprocesses for
     12 sources), the identity declaration against the frozen script's text, the state rules, the
     lossless storage, the full label, the frozen hashes of the stored regression records, the code-file
     lists and their change detection, the bitwise array comparison, and the launcher's stop rules and
     ledger completion after a stop or an interruption;
  2. in ENV_HIST_241 and ENV_HIST_242 (this file re-run there with --check-mirp-environment): the worker's
     identity checks (including run-code hashes and the stored record's hash), the frozen rotation, and
     construction, native export and verdict by the worker's own function on synthetic sources of several
     dtypes and orientations, an exception of verify_operation kept as a verdict outcome, and refusals;
  3. in ENV_PYR (--check-pyradiomics-environment): mask mapping on known grids (same grid, float32-rounded
     oblique grid, one-voxel shift, rotation, disjoint grid), Dice, centroid shift, the out-of-grid count,
     the corner distance, lossless feature storage, the bitwise comparison under NumPy 1.23, and the
     worker's identity checks, which report a harness-gate mismatch as a failed check instead of raising;
  4. the analysis on constructed records: gates (bitwise values, NaN positions, signed zero, unavailable
     records), exclusions, IQR, ratios with zero or NaN IQR, the inclusive 0.10 threshold, fractions, the
     raised-verdict count, the pair counts, the negative-result rule (withheld without a displaced
     analysed pair, with pairs lacking features, or with an unclassifiable change) and the per-obliquity
     counts of displaced and identical 2.4.1 exports in T-E6.2 and the F-E6 caption;
  5. a mini end-to-end run of run_e6b.py on five synthetic MR-like sources (MIRP 2.4.1 and 2.4.2,
     PyRadiomics), then e6b_analysis.py: preflight's committed-file list, the plan's code hashes, states,
     gates, verdicts, corner errors, Dice, fractions, the observed identical affines of the source whose
     direction matrix stays symmetric, T-E6.2, F-E6, labels and path-free public outputs. One source has
     an axis permutation that MIRP 2.4.1 transposes at 0 degrees, so the 0-degree control must fail for it;
     one has an eccentric ROI that leaves the exported grid at large angles, so an extraction failure must
     be retained with its mask endpoints;
  6. refusals and failure states: existing output folders, a launch refused before its first unit (wrong
     source hash) that does not block a later launch, outputs or sources outside REVPRIV/selftest, worker
     identity mismatches (MIRP version, run-code hash) with exit code 3, a launcher run stopped end to end
     by a worker identity mismatch (later units unstarted) and the analysis of that stopped run, tampered
     plan, source or record hashes, timeouts, an interrupted ledger (refused without --launcher-terminated),
     a ledger that differs from its summary, a tampered feature vector, analysis code that differs from the
     plan (refused without --deviation-recorded) and misuse of both flags;
  7. hygiene: no __pycache__ in the repository, no file written in the frozen trees, nothing written to
     results/, and no absolute path in the E6b code or public outputs.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e6b_common as common  # noqa: E402

FAILURES = []
E6B_FILES = ('e6b_common.py', 'e6b_mirp_worker.py', 'e6b_pyradiomics_worker.py', 'run_e6b.py', 'selftest_e6b.py',
             'analysis/e6b_analysis.py')
PERSONAL = re.compile(r'\b[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+(?:com|org|net|edu|gov|io|es|mx|uk|de|fr|info)\b')
CYCLIC = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]


def check(condition, message):
    print(('ok   ' if condition else 'FAIL ')+message, flush=True)
    if not condition:
        FAILURES.append(message)
    return bool(condition)


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in common.THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


def run_python(interpreter, arguments, cwd, timeout=3600):
    return subprocess.run([str(interpreter), '-I', '-B', '-X', 'utf8', *[str(value) for value in arguments]], cwd=str(cwd),
                          env=child_environment(), capture_output=True, text=True, encoding='utf-8', errors='replace',
                          timeout=timeout)


# ---------------------------------------------------------------- synthetic sources (no study data)

def write_crop_like(values, affine, path, slope=1.0, inter=0.0):
    """Header conventions of scripts/prepare_clinical_crops.py: decoded dtype, sform = qform, codes 1, mm."""
    import nibabel as nib
    image = nib.Nifti1Image(values, affine)
    image.header.set_data_dtype(values.dtype)
    image.header.set_slope_inter(slope, inter)
    image.header.set_xyzt_units('mm')
    image.set_sform(affine, code=1)
    image.set_qform(affine, code=1, strip_shears=False)
    nib.save(image, str(path))


def synthetic_pair(seed, shape, direction, integer_valued, centre_fraction=(0.5, 0.5, 0.5),
                   radii_mm=(15.0, 17.5, 13.7), spacing=(1.25, 1.25, 1.37)):
    """MR-like left-atrium crop: bright blood pool (ROI), wall, background, bias field and noise."""
    import numpy as np
    rng = np.random.default_rng(seed)
    x, y, z = np.indices(shape, dtype=float)
    centre = (np.asarray(shape, dtype=float)-1)*np.asarray(centre_fraction)+rng.uniform(-1.0, 1.0, 3)
    radii = np.asarray(radii_mm)/np.asarray(spacing)*rng.uniform(0.92, 1.08, 3)
    q = ((x-centre[0])/radii[0])**2+((y-centre[1])/radii[1])**2+((z-centre[2])/radii[2])**2
    lobe = (((x-centre[0]-0.6*radii[0])/(0.45*radii[0]))**2+((y-centre[1]+0.3*radii[1])/(0.5*radii[1]))**2
            + ((z-centre[2])/(0.45*radii[2]))**2)
    roi = (q < 1) | (lobe < 1)
    wall = (q < 1.7) & ~roi
    bias = 1+0.12*np.sin(x/15.0+seed)+0.08*np.cos(y/21.0)
    values = np.clip((150+520*roi+190*wall)*bias+rng.normal(0, 30, shape), 0, None)
    if integer_valued:
        values = np.round(values)
    affine = np.eye(4)
    affine[:3, :3] = np.asarray(direction, dtype=float)@np.diag(spacing)
    affine[:3, 3] = rng.uniform(-110, 110, 3)
    return values.astype(np.float32), roi.astype(np.uint8), affine


def transposition_alters(direction_ras, rotation_radians):
    """Independent of the worker: does transposing ITK's LPS direction of R x direction change it?"""
    import numpy as np
    x, y, z = rotation_radians
    rx = np.array([[1., 0., 0.], [0., math.cos(x), -math.sin(x)], [0., math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0., math.sin(y)], [0., 1., 0.], [-math.sin(y), 0., math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0.], [math.sin(z), math.cos(z), 0.], [0., 0., 1.]])
    lps = np.diag([-1., -1., 1.])@(rz@ry@rx)@np.asarray(direction_ras, dtype=float)
    return not np.allclose(lps, lps.T, rtol=0, atol=1e-9)


def write_sources(folder, specs):
    folder.mkdir(parents=True)
    sources = []
    for rank, spec in enumerate(specs, start=1):
        values, mask, affine = synthetic_pair(**spec['pair'])
        image_path, mask_path = folder/f"{spec['id']}_image.nii.gz", folder/f"{spec['id']}_mask.nii.gz"
        write_crop_like(values, affine, image_path)
        write_crop_like(mask, affine, mask_path)
        sources.append({'id': spec['id'], 'selection_rank': rank, 'image': str(image_path), 'mask': str(mask_path),
                        'image_sha256': common.sha256_file(image_path), 'mask_sha256': common.sha256_file(mask_path)})
    listing = folder/'sources.json'
    listing.write_text(json.dumps({'schema': common.SELFTEST_SOURCES_SCHEMA, 'sources': sources}, indent=1)+'\n',
                       encoding='utf-8')
    return listing, sources


E2E_SOURCES = [
    {'id': 'synthetic_A', 'pair': dict(seed=101, shape=(60, 64, 52), direction=[[-1, 0, 0], [0, -1, 0], [0, 0, 1]],
                                       integer_valued=True)},
    {'id': 'synthetic_B', 'pair': dict(seed=202, shape=(56, 60, 50), direction=[[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                                       integer_valued=False)},
    {'id': 'synthetic_C', 'pair': dict(seed=303, shape=(48, 52, 40), direction=[[-1, 0, 0], [0, 1, 0], [0, 0, 1]],
                                       integer_valued=True)},
    {'id': 'synthetic_D_eccentric', 'pair': dict(seed=404, shape=(84, 24, 24), direction=[[-1, 0, 0], [0, -1, 0], [0, 0, -1]],
                                                 integer_valued=False, centre_fraction=(0.86, 0.5, 0.5),
                                                 radii_mm=(5.0, 5.0, 5.5))},
    {'id': 'synthetic_E_permuted', 'pair': dict(seed=505, shape=(50, 54, 44), direction=CYCLIC, integer_valued=True)},
]


# ---------------------------------------------------------------- 1. shared definitions

def part_shared():
    print('\n== 1. shared definitions', flush=True)
    cases = common.obliquity_cases()
    check([case['case'] for case in cases] == ['z00', 'z02', 'z05', 'z10', 'z20', 'xyz'], 'six obliquity cases in order')
    check(all(case['rotation_radians'][:2] == [0.0, 0.0] and case['rotation_radians'][2] == math.radians(degrees)
              for case, degrees in zip(cases, (0, 2, 5, 10, 20))), 'angles about world z only, in radians')
    check(cases[-1]['rotation_radians'] == [0.23, -0.17, 0.31], 'three-axis case x=0.23, y=-0.17, z=0.31 rad')
    ids = [f'Task02_Heart_la_{index:03d}' for index in range(12)]
    units = common.planned_units(ids)
    check(len(units) == 156 and sum(unit['kind'] == 'export' for unit in units) == 144
          and sum(unit['kind'] == 'source_extraction' for unit in units) == 12,
          '12 sources: 156 units = 144 exports + 12 source extractions')
    check(sum(len(unit['stages']) for unit in units) == 300, '300 subprocesses if every stage runs')
    check(len({unit['unit'] for unit in units}) == 156 and [unit['unit_index'] for unit in units] == list(range(156)),
          'unit identifiers unique, indices consecutive')
    check({(unit['source_id'], unit['case'], unit['mirp_version']) for unit in units if unit['kind'] == 'export'} ==
          {(source, case, version) for source in ids for case in common.case_ids() for version, _ in common.VERSIONS},
          'every source x case x version planned exactly once')
    text = (ROOT/common.FROZEN_SCRIPT).read_text(encoding='utf-8')
    check(common.sha256_file(ROOT/common.FROZEN_SCRIPT) == common.FROZEN_SCRIPT_SHA256, 'frozen script SHA-256 7d7ce0ec...')
    for shape in ((11, 13, 9), (70, 73, 82)):
        check(common.specs_identical(common.identity_spec(shape), common.frozen_identity_spec(text, shape)),
              f'identity declaration equals the frozen script for shape {shape}')
    altered = text.replace('position_atol_mm=1e-4', 'position_atol_mm=1e-3')
    check(not common.specs_identical(common.identity_spec((3, 3, 3)), common.frozen_identity_spec(altered, (3, 3, 3))),
          'an altered tolerance in the script text is detected')
    try:
        common.frozen_identity_spec(text.replace('np.eye(4).tolist()', 'np.eye(3).tolist()'), (3, 3, 3))
        check(False, 'an altered index map in the script text is refused')
    except ValueError:
        check(True, 'an altered index map in the script text is refused')
    check(not common.specs_identical({'a': 1.0}, {'a': 1}), 'declarations compare value types (1.0 is not 1)')
    unit = 'u'
    expectations = [((True, None, None), ('timeout', 'worker_timeout')),
                    ((False, 0, None), ('started_without_record', 'worker_exit_0_without_record')),
                    ((False, 1, None), ('started_without_record', 'worker_exited_without_record')),
                    ((False, 0, {'unit': 'other', 'state': 'completed'}), ('failed', 'worker_record_unit_mismatch')),
                    ((False, 0, {'unit': unit, 'state': 'completed'}), ('completed', None)),
                    ((False, 4, {'unit': unit, 'state': 'completed'}), ('failed', 'worker_record_inconsistent_with_exit_code')),
                    ((False, 4, {'unit': unit, 'state': 'failed', 'reason_code': 'x'}), ('failed', 'x')),
                    ((False, 4, {'unit': unit, 'state': 'not_constructible', 'reason_code': 'y'}), ('not_constructible', 'y')),
                    ((False, 0, {'unit': unit}), ('failed', 'worker_record_without_state'))]
    check(all(common.classify_stage(*arguments, unit) == expected for arguments, expected in expectations),
          'stage classification: timeout, missing record, mismatch, inconsistency, failure, not constructible')
    check(common.unit_final_state([('a', 'completed', None), ('b', 'completed', None)]) == ('completed', None)
          and common.unit_final_state([('a', 'timeout', 'worker_timeout'), ('b', 'not_attempted', 'export_unavailable')])
          == ('timeout', 'a:worker_timeout'), 'unit state: completed only if every stage completed')
    planned = [{'unit': name} for name in ('p', 'q', 'r')]
    states = common.derive_final_states(planned, {'p', 'q'}, {'p': {'final_state': 'completed'}})
    check(states == {'p': ('completed', None), 'q': ('started_without_record', 'no_ledger_record'),
                     'r': ('unstarted', 'not_reached')}, 'interrupted run: started_without_record and unstarted')
    import numpy as np
    values = {'nan': float('nan'), 'inf': float('inf'), 'ninf': -float('inf'), 'zero': -0.0, 'sum': 0.1+0.2,
              'f32': np.float32(1/3), 'i64': np.int64(7), 'flag': np.bool_(True), 'array': np.asarray([1.5, np.nan])}
    stored = json.loads(json.dumps(common.lossless(values), allow_nan=False))
    restored = {key: common.restore(value) for key, value in stored.items()}
    check(math.isnan(restored['nan']) and restored['inf'] == float('inf') and restored['ninf'] == -float('inf')
          and math.copysign(1, restored['zero']) < 0 and restored['sum'] == 0.1+0.2
          and restored['f32'] == float(np.float32(1/3)) and restored['i64'] == 7 and restored['flag'] is True
          and restored['array'][0] == 1.5 and math.isnan(restored['array'][1]),
          'lossless storage keeps exact floats, signed zero and non-finite kinds')
    try:
        common.lossless({'path': ROOT})
        check(False, 'records refuse filesystem paths')
    except TypeError:
        check(True, 'records refuse filesystem paths')


def find_key(node, key):
    """First value stored under key anywhere in a JSON tree."""
    if isinstance(node, dict):
        if key in node:
            return node[key]
        node = list(node.values())
    if isinstance(node, list):
        for value in node:
            found = find_key(value, key)
            if found is not None:
                return found
    return None


def part_rules(work):
    print('\n== 1b. label, frozen hashes, code identity, bitwise comparison, launcher stop rules', flush=True)
    import numpy as np
    from preflight import harness_constants
    import run_e6b as launcher
    freeze_sha256 = harness_constants()['REVISION_FREEZE_SHA256']
    full = common.label_full(freeze_sha256)
    check(full.startswith(common.LABEL+' (designed after peer review and after the frozen results were known; ')
          and f'SHA-256 {freeze_sha256}, before its own execution; author-run)' in full and full.endswith('author-run)'),
          'full label: the Section 0.2 continuation with the freeze SHA-256')
    protocol = json.loads((ROOT/common.REVISION_PROTOCOL_JSON).read_text(encoding='utf-8'))
    frozen_records = (find_key(protocol, 'writer_regression_records') or {}).get('files', {})
    check(all(frozen_records.get(common.STORED_REGRESSION_RECORD.format(version=version)) == value ==
              common.sha256_file(ROOT/common.STORED_REGRESSION_RECORD.format(version=version))
              for version, value in common.STORED_REGRESSION_RECORD_SHA256.items()) and len(frozen_records) == 3,
          'stored regression records: SHA-256 equal to revision_protocol.json and to the files')
    every = set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES) | set(common.COMMITTED_FILES)
    check(all((ROOT/relative).is_file() for relative in every), 'every run, analysis and committed code file exists')
    check(set(common.COMMITTED_FILES) == {f'{common.CODE_DIRECTORY}/{name}' for name in E6B_FILES} |
          {f'{common.CODE_DIRECTORY}/preflight.py', f'{common.CODE_DIRECTORY}/revision_harness.py'},
          'committed files: the six E6b files, preflight.py and revision_harness.py')
    check({f'{common.CODE_DIRECTORY}/e6b_mirp_worker.py', f'{common.CODE_DIRECTORY}/e6b_pyradiomics_worker.py',
           f'{common.CODE_DIRECTORY}/revision_harness.py', common.FROZEN_SCRIPT, 'scripts/run_native_study.py'}
          <= set(common.RUN_CODE_FILES), 'run code files include both workers, the harness, the frozen script and its helpers')
    copy_root = work/'code_copy'
    for relative in common.RUN_CODE_FILES:
        (copy_root/relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/relative, copy_root/relative)
    expected = common.code_hashes(copy_root, common.RUN_CODE_FILES)
    unchanged = common.changed_files(copy_root, expected) == []
    edited, removed = common.RUN_CODE_FILES[1], common.RUN_CODE_FILES[2]
    (copy_root/edited).write_bytes((copy_root/edited).read_bytes()+b'\n')
    (copy_root/removed).unlink()
    check(unchanged and common.changed_files(copy_root, expected) == sorted([edited, removed])
          and common.changed_files(copy_root, {common.RUN_CODE_FILES[0]: None}) == [common.RUN_CODE_FILES[0]],
          'code change detection: an edited or missing file, or a missing expected hash, counts as changed')
    check(not common.arrays_bitwise_equal(np.array([0.0, 1.0]), np.array([-0.0, 1.0]))
          and common.arrays_bitwise_equal(np.array([1.0, np.nan]), np.array([1.0, np.nan]))
          and not common.arrays_bitwise_equal(np.array([1.0, np.nan]), np.array([np.nan, 1.0]))
          and common.arrays_bitwise_equal(np.arange(-3, 4, dtype=np.int16), np.arange(-3, 4).astype(np.float32))
          and not common.arrays_bitwise_equal(np.zeros((2, 3)), np.zeros((3, 2))),
          'bitwise comparison: signed zero differs, NaN positions count, int16 equals float32 values, shapes must match')
    check(launcher.stop_after_stage({'reason_code': 'identity_check_failed', 'exit_code': 3}) == launcher.STOP_IDENTITY
          and launcher.stop_after_stage({'reason_code': 'worker_exited_without_record', 'exit_code': 3}) is None
          and launcher.stop_after_stage({'reason_code': 'source_sha256_mismatch', 'exit_code': 4}) is None
          and launcher.stop_after_stage({'reason_code': 'worker_timeout', 'exit_code': None}) is None,
          'launcher: an identity mismatch in the worker record stops the run; exit code 3 without that record (abort() '
          'or a fatal Python error on Windows), unit failures and timeouts do not')
    units = common.planned_units(['s0', 's1'])
    source_by_id = {'s0': {'selection_rank': 1}, 's1': {'selection_rank': 2}}
    in_progress = units[1]
    finished = {'state': 'completed', 'reason_code': None, 'record_sha256': 'a'*64}
    current = {'unit': in_progress, 'stages': {'mirp_export': finished}, 'in_flight': 'pyradiomics_mapped',
               'stage_states': [('mirp_export', 'completed', None)]}
    rows = launcher.remaining_rows(units, {units[0]['unit']}, {units[0]['unit'], in_progress['unit']}, current,
                                   source_by_id, launcher.STOP_INTERRUPTED)
    by_unit = {row['unit']: row for row in rows}
    kept = by_unit[in_progress['unit']]
    check(len(rows) == len(units)-1 and kept['stages']['mirp_export'] == finished
          and kept['stages']['pyradiomics_mapped'] == {'state': 'started_without_record', 'reason_code': launcher.STOP_INTERRUPTED}
          and (kept['final_state'], kept['reason_code']) == ('started_without_record', 'pyradiomics_mapped:launcher_interrupted')
          and all(by_unit[unit['unit']]['final_state'] == 'unstarted' and by_unit[unit['unit']]['reason_code'] ==
                  launcher.STOP_INTERRUPTED for unit in units[2:]),
          'interruption: the unit in progress keeps its finished stage, the stage in flight is started_without_record')
    rows = launcher.remaining_rows(units, {unit['unit'] for unit in units[:3]}, {unit['unit'] for unit in units[:3]}, None,
                                   source_by_id, launcher.STOP_IDENTITY)
    check(len(rows) == len(units)-3 and all(row['final_state'] == 'unstarted' and row['reason_code'] == launcher.STOP_IDENTITY
                                            and row['stages'] == {} for row in rows),
          'identity stop: every unit not run is kept as unstarted with the stop reason')
    rows = launcher.remaining_rows(units, set(), {units[0]['unit']}, None, source_by_id, launcher.STOP_EXCEPTION)
    check(rows[0]['final_state'] == 'started_without_record' and rows[1]['final_state'] == 'unstarted'
          and len(rows) == len(units), 'an attempted unit without a ledger line is started_without_record')
    folders = work/'launch_folders'
    (folders/'public'/launcher.NOT_STARTED/'20261202T000000000000Z').mkdir(parents=True)
    blocks_not = not launcher.started_run_exists(folders/'public', folders/'private')
    (folders/'public'/'plan.json').write_text('{}', encoding='utf-8')
    check(blocks_not and launcher.started_run_exists(folders/'public', folders/'private'),
          'launch records: launches that never started block nothing; any other entry marks an existing run')


# ---------------------------------------------------------------- 2. MIRP environments

def check_mirp_environment(work, environment, version):
    """Runs inside ENV_HIST_241 or ENV_HIST_242."""
    import numpy as np
    import e6b_mirp_worker as worker
    print(f'MIRP environment {environment}: expected MIRP {version}', flush=True)
    code = common.code_hashes(ROOT, common.RUN_CODE_FILES)
    plan = {'label_value': 1, 'code_sha256': code}
    target = {'mirp_version': version, 'environment': environment}
    identity, frozen = worker.identity_checks(target, plan)
    check(identity['identity_checks_pass'] and identity['stored_regression_record_sha256_frozen']
          and identity['run_code_unchanged'] and identity['run_code_files_checked'] == len(common.RUN_CODE_FILES),
          f'{environment}: identity checks pass for MIRP {version} (stored record and run code verified)')
    other = '2.4.2' if version == '2.4.1' else '2.4.1'
    wrong, _ = worker.identity_checks({'mirp_version': other, 'environment': environment}, plan)
    check(not wrong['identity_checks_pass'] and wrong['mirp_version'] == version,
          f'{environment}: identity checks fail when the unit expects MIRP {other}')
    altered = dict(code, **{common.RUN_CODE_FILES[0]: '0'*64})
    changed, _ = worker.identity_checks(target, {'label_value': 1, 'code_sha256': altered})
    missing, _ = worker.identity_checks(target, {'label_value': 1})
    check(not changed['identity_checks_pass'] and changed['run_code_files_changed'] == [common.RUN_CODE_FILES[0]]
          and not missing['identity_checks_pass'] and not missing['run_code_unchanged'],
          f'{environment}: identity checks fail when a run code file differs from the plan or the plan has no hashes')
    saved = dict(common.STORED_REGRESSION_RECORD_SHA256)
    common.STORED_REGRESSION_RECORD_SHA256[version] = '0'*64
    try:
        stored, _ = worker.identity_checks(target, plan)
    finally:
        common.STORED_REGRESSION_RECORD_SHA256.update(saved)
    check(not stored['identity_checks_pass'] and stored['stored_regression_record_sha256_frozen'] is False,
          f'{environment}: identity checks fail when the stored regression record differs from its frozen SHA-256')
    for degrees in (2, 5, 10, 20):
        angle = math.radians(degrees)
        expected = np.array([[math.cos(angle), -math.sin(angle), 0.], [math.sin(angle), math.cos(angle), 0.], [0., 0., 1.]])
        check(np.array_equal(frozen._rotation(0., 0., angle), expected), f'frozen _rotation(0, 0, {degrees} deg) is Rz exactly')
    three = frozen._rotation(0.23, -0.17, 0.31)
    check(np.allclose(three.T@three, np.eye(3), atol=1e-15, rtol=0) and abs(np.linalg.det(three)-1) < 1e-15,
          'three-axis rotation is a proper rotation')
    variants = [
        ('float32_integer_lps', np.float32, [[-1, 0, 0], [0, -1, 0], [0, 0, 1]], True, None),
        ('float32_continuous_cyclic', np.float32, CYCLIC, False, None),
        ('int16_ras', np.int16, [[1, 0, 0], [0, 1, 0], [0, 0, 1]], True, None),
        ('float64_eighths', np.float64, [[1, 0, 0], [0, -1, 0], [0, 0, -1]], True, None),
    ]
    for index, (name, dtype, direction, integer, scaling) in enumerate(variants):
        values, mask, affine = synthetic_pair(seed=900+index, shape=(24, 26, 20), direction=direction, integer_valued=integer,
                                              radii_mm=(7.0, 8.0, 6.5))
        if dtype is np.float64:
            values = (np.round(values.astype(np.float64)*8)/8).astype(np.float64)
        elif dtype is np.int16:
            values = values.astype(np.int16)
        mask_values = mask.astype(np.int16) if dtype is np.int16 else mask
        folder = work/name
        folder.mkdir(parents=True)
        image_path, mask_path = folder/'source_image.nii.gz', folder/'source_mask.nii.gz'
        if scaling:
            write_crop_like(values, affine, image_path, slope=scaling[0], inter=scaling[1])
        else:
            write_crop_like(values, affine, image_path)
        write_crop_like(mask_values, affine, mask_path)
        for case in ('z00', 'z10', 'xyz') if index == 0 else ('z00', 'z10'):
            spec = next(item for item in common.obliquity_cases() if item['case'] == case)
            unit_dir = folder/case
            unit_dir.mkdir()
            unit = {'unit_dir': str(unit_dir), 'source_image': str(image_path), 'source_mask': str(mask_path),
                    'source_image_sha256': common.sha256_file(image_path), 'source_mask_sha256': common.sha256_file(mask_path),
                    'rotation_radians': spec['rotation_radians']}
            record = {}
            try:
                worker.construct_and_export(unit, frozen, record)
                completed = True
            except worker.StageError as error:
                completed = False
                print(f'     {name} {case}: StageError {error.state} {error.reason_code}', flush=True)
            label = f'{environment} {name} {case}'
            if not check(completed, f'{label}: construction, export and verdict completed'):
                continue
            construction, export, verdict = record['construction'], record['export'], record['verdict']
            check(construction['array_unchanged'] and construction['mask_unchanged']
                  and construction['translation_unchanged'] and construction['homogeneous_row_unchanged'],
                  f'{label}: arrays (values and dtype) and translation unchanged')
            check(construction['image_header']['sform_code'] == 1 and construction['image_header']['qform_code'] == 1
                  and construction['image_header']['xyzt_units'][0] == 'mm' and construction['mask_header']['sform_code'] == 1,
                  f'{label}: sform = qform codes 1, millimetres')
            check(construction['max_input_serialization_corner_error_mm'] < 1e-4
                  and construction['max_mask_serialization_corner_error_mm'] < 1e-4,
                  f"{label}: serialised A_theta within 1e-4 mm ({construction['max_input_serialization_corner_error_mm']:.2e})")
            check(export['array_exact'] and export['array_bitwise_equal'] and export['header']['dtype_on_disk'] == 'float32',
                  f"{label}: exported array exact (by value and bitwise), written as {export['header']['dtype_on_disk']}")
            check(abs(export['export_corner_error_mm']-verdict['max_corner_error_mm']) < 1e-12,
                  f'{label}: frozen _corner_error equals the verdict corner error')
            alters = transposition_alters(direction, spec['rotation_radians'])
            check(construction['lps_direction_symmetric'] is (not alters),
                  f"{label}: worker's direction-symmetry flag agrees with an independent computation ({not alters})")
            if version == '2.4.2' or not alters:
                check(verdict['status'] == 'satisfied' and verdict['max_corner_error_mm'] < 1e-4,
                      f"{label}: expected satisfied; got {verdict['status']}, corner error "
                      f"{verdict['max_corner_error_mm']:.2e} mm")
            else:
                check(verdict['status'] == 'violated' and verdict['max_corner_error_mm'] > 1.0
                      and abs(verdict['max_corner_error_mm']-construction['corner_shift_if_direction_transposed_mm']) < 1e-3,
                      f"{label}: expected violated by the transposed direction; got {verdict['status']}, corner error "
                      f"{verdict['max_corner_error_mm']:.3g} mm (transposition predicts "
                      f"{construction['corner_shift_if_direction_transposed_mm']:.3g} mm)")
    import radaccord.operators as operators
    folder = work/'verify_operation_raises'
    (folder/'unit').mkdir(parents=True)
    values, mask, affine = synthetic_pair(seed=990, shape=(20, 22, 18), direction=np.eye(3), integer_valued=True,
                                          radii_mm=(6.0, 6.0, 5.0))
    write_crop_like(values, affine, folder/'image.nii.gz')
    write_crop_like(mask, affine, folder/'mask.nii.gz')
    unit = {'unit_dir': str(folder/'unit'), 'source_image': str(folder/'image.nii.gz'),
            'source_mask': str(folder/'mask.nii.gz'), 'source_image_sha256': common.sha256_file(folder/'image.nii.gz'),
            'source_mask_sha256': common.sha256_file(folder/'mask.nii.gz'), 'rotation_radians': [0.0, 0.0, math.radians(10)]}
    original, record = operators.verify_operation, {}

    def raising(*arguments, **keywords):
        raise RuntimeError('self-test: verify_operation raises')
    operators.verify_operation = raising
    try:
        worker.construct_and_export(unit, frozen, record)
        completed = True
    except worker.StageError:
        completed = False
    finally:
        operators.verify_operation = original
    check(completed and record.get('verdict') == {'status': 'raised', 'exception_type': 'RuntimeError',
                                                  'max_corner_error_mm': None}
          and record.get('verification') is None and (folder/'unit'/'exported.nii.gz').is_file()
          and record['export']['export_corner_error_mm'] is not None,
          f'{environment}: an exception of verify_operation is the verdict "raised"; the export stage completes')
    folder = work/'refusals'
    folder.mkdir()
    values, mask, affine = synthetic_pair(seed=999, shape=(20, 20, 16), direction=np.eye(3), integer_valued=True,
                                          radii_mm=(6.0, 6.0, 5.0))
    write_crop_like(values, affine, folder/'image.nii.gz')
    write_crop_like(mask, affine, folder/'mask.nii.gz')
    unit = {'unit_dir': str(folder/'unit'), 'source_image': str(folder/'image.nii.gz'), 'source_mask': str(folder/'mask.nii.gz'),
            'source_image_sha256': '0'*64, 'source_mask_sha256': common.sha256_file(folder/'mask.nii.gz'),
            'rotation_radians': [0.0, 0.0, 0.0]}
    (folder/'unit').mkdir()
    for description, change, reason in (('a wrong source hash', {}, 'source_sha256_mismatch'),
                                        ('a unit folder that is not new', {'occupied': True}, 'unit_folder_not_new')):
        if change.get('occupied'):
            unit['source_image_sha256'] = common.sha256_file(folder/'image.nii.gz')
            (folder/'unit'/'exported.nii.gz').write_bytes(b'')
        try:
            worker.construct_and_export(dict(unit), frozen, {})
            check(False, f'{environment}: refuses {description}')
        except worker.StageError as error:
            check(error.reason_code == reason and not (folder/'unit'/'constructed_image.nii.gz').exists(),
                  f'{environment}: refuses {description} before writing ({error.reason_code})')


# ---------------------------------------------------------------- 3. PyRadiomics environment

def check_pyradiomics_environment(work):
    """Runs inside ENV_PYR (Python 3.10)."""
    import numpy as np
    import SimpleITK as sitk
    import e6b_pyradiomics_worker as worker
    worker.load_runtime()
    code = common.code_hashes(ROOT, common.RUN_CODE_FILES)
    plan = {'label_value': 1, 'code_sha256': code}
    identity = worker.identity_checks(plan)
    check(identity['identity_checks_pass'] and not identity['failed_checks'] and identity['run_code_unchanged'],
          'ENV_PYR: identity checks pass (checker, inventory, imports, versions, run code)')
    saved = worker.harness.REVISION_FREEZE
    worker.harness.REVISION_FREEZE = ROOT/'protocol'/'revision_2026-12'/'DEVIATIONS.md'  # a file with another hash
    try:
        mismatch, raised = worker.identity_checks(plan), None
    except Exception as error:
        mismatch, raised = {}, error
    finally:
        worker.harness.REVISION_FREEZE = saved
    check(raised is None and mismatch.get('identity_checks_pass') is False
          and {'checker', 'environment_gate'} <= set(mismatch.get('failed_checks', [])),
          f"ENV_PYR: a harness-gate mismatch is a failed identity check, not an exception ({mismatch.get('failed_checks')})")
    altered = dict(code, **{common.RUN_CODE_FILES[3]: '0'*64})
    changed = worker.identity_checks({'label_value': 1, 'code_sha256': altered})
    check(not changed['identity_checks_pass'] and changed['run_code_files_changed'] == [common.RUN_CODE_FILES[3]],
          'ENV_PYR: identity checks fail when a run code file differs from the plan')
    check(not common.arrays_bitwise_equal(np.array([0.0, 2.0]), np.array([-0.0, 2.0]))
          and common.arrays_bitwise_equal(np.arange(-2, 5, dtype=np.int16), np.arange(-2, 5, dtype=np.float32))
          and common.arrays_bitwise_equal(np.array([np.nan, 2.0]), np.array([np.nan, 2.0])),
          f'ENV_PYR (NumPy {np.__version__}): bitwise comparison distinguishes signed zero, keeps NaN positions')
    size = (40, 36, 30)
    spacing = (1.25, 1.25, 1.37)
    origin = (-31.3, 47.9, -12.6)
    rng = np.random.default_rng(3)
    zz, yy, xx = np.indices(size[::-1])
    mask_array = ((((xx-20)/7.)**2+((yy-17)/6.)**2+((zz-14)/5.)**2) < 1).astype(np.uint8)
    image_array = np.round(200+400*mask_array+rng.normal(0, 25, mask_array.shape)).astype(np.float32)

    def grid(array, direction, grid_origin):
        image = sitk.GetImageFromArray(array)
        image.SetSpacing(spacing)
        image.SetOrigin(tuple(float(value) for value in grid_origin))
        image.SetDirection(tuple(float(value) for value in np.asarray(direction, dtype=float).ravel()))
        return image

    def rz(degrees):
        angle = math.radians(degrees)
        return np.array([[math.cos(angle), -math.sin(angle), 0.], [math.sin(angle), math.cos(angle), 0.], [0., 0., 1.]])
    base_direction = np.diag([-1., -1., 1.])
    mask = grid(mask_array, base_direction, origin)
    exported = grid(image_array, base_direction, origin)
    mapped = sitk.GetArrayFromImage(worker.map_mask(mask, exported))
    metrics = worker.mask_metrics(mapped, mask_array, mask)
    check(np.array_equal(mapped, mask_array) and mapped.dtype == mask_array.dtype and metrics['dice'] == 1.0
          and metrics['centroid_shift_mm'] == 0.0, 'same grid: mapped mask identical, Dice 1, shift 0')
    oblique = rz(17.0)@base_direction
    rounded = np.asarray(np.float32(oblique), dtype=float)
    rounded_origin = np.asarray(np.float32(origin), dtype=float)
    mask_oblique = grid(mask_array, oblique, origin)
    exported_rounded = grid(image_array, rounded/np.linalg.norm(rounded, axis=0), rounded_origin)
    mapped = sitk.GetArrayFromImage(worker.map_mask(mask_oblique, exported_rounded))
    check(np.array_equal(mapped, mask_array), 'oblique grid with float32-rounded geometry: mapped mask identical')
    check(worker.corner_distance_mm(mask_oblique, exported_rounded) < 1e-4, 'corner distance of the rounded grid < 1e-4 mm')
    step = base_direction[:, 0]*spacing[0]
    shifted = grid(image_array, base_direction, np.asarray(origin)+step)
    mapped = sitk.GetArrayFromImage(worker.map_mask(mask, shifted))
    expected = np.zeros_like(mask_array)
    expected[:, :, :-1] = mask_array[:, :, 1:]
    metrics = worker.mask_metrics(mapped, mask_array, mask)
    both = np.count_nonzero((expected == 1) & (mask_array == 1))
    dice = 2*both/(np.count_nonzero(expected)+np.count_nonzero(mask_array))
    check(np.array_equal(mapped, expected), 'grid shifted by one voxel along x: mapped mask shifted by one index')
    check(abs(metrics['dice']-dice) < 1e-15 and abs(metrics['centroid_shift_mm']-1.25) < 1e-9
          and abs(abs(metrics['centroid_shift_index_xyz'][0])-1) < 1e-12,
          f"one-voxel shift: Dice {metrics['dice']:.4f}, centroid shift {metrics['centroid_shift_mm']:.6f} mm")
    ones = sitk.Image(mask.GetSize(), sitk.sitkUInt8)+1
    ones.CopyInformation(mask)
    covered = sitk.Resample(ones, shifted, sitk.Transform(3, sitk.sitkIdentity), sitk.sitkNearestNeighbor, 0.0, sitk.sitkUInt8)
    check(int(np.count_nonzero(sitk.GetArrayViewFromImage(covered) == 0)) == size[1]*size[2],
          'one-voxel shift: exactly one slab of exported voxels lies outside the mask grid')
    check(abs(worker.corner_distance_mm(mask, shifted)-1.25) < 1e-9, 'one-voxel shift: corner distance 1.25 mm')
    rotated = grid(image_array, rz(20.0)@base_direction, origin)
    metrics = worker.mask_metrics(sitk.GetArrayFromImage(worker.map_mask(mask, rotated)), mask_array, mask)
    check(0 < metrics['dice'] < 0.95 and metrics['centroid_shift_mm'] > 1.0,
          f"grid rotated by 20 degrees about its corner: Dice {metrics['dice']:.3f}, shift {metrics['centroid_shift_mm']:.2f} mm")
    away = grid(image_array, base_direction, np.asarray(origin)+np.array([500., 0., 0.]))
    mapped_away = worker.map_mask(mask, away)
    metrics = worker.mask_metrics(sitk.GetArrayFromImage(mapped_away), mask_array, mask)
    check(metrics['mapped_roi_voxels'] == 0 and metrics['dice'] == 0.0 and metrics['centroid_shift_mm'] is None,
          'disjoint grid: empty mapped ROI, Dice 0, centroid shift undefined')
    config = next(workflow for workflow in json.loads((ROOT/common.COVERAGE_PLAN).read_text(encoding='utf-8'))['workflows']
                  if workflow['id'] == common.PYRADIOMICS_WORKFLOW)['configs']['pyradiomics']
    try:
        worker.extract(away, mapped_away, config)
        check(False, 'PyRadiomics refuses an empty mapped ROI')
    except Exception as error:
        check(True, f'PyRadiomics refuses an empty mapped ROI ({type(error).__name__})')
    features = worker.extract(exported, mask, config)
    plan = {'pyradiomics_config_sha256': 'selftest'}
    stored = worker.store_features(work/'features.json', 'selftest_unit', 'mapped', plan, features)
    check(stored['count'] == common.EXPECTED_PYRADIOMICS_FEATURES and stored['stored_values_reproduce_digest']
          and stored['sha256'] == common.sha256_file(work/'features.json'),
          f"frozen identity_mr configuration: {stored['count']} features stored losslessly")
    payload = json.loads((work/'features.json').read_text(encoding='utf-8'))
    restored = {key: common.restore(value) for key, value in payload['features']['entries']}
    check(all(float(restored[key]) == float(value) or (math.isnan(float(restored[key])) and math.isnan(float(value)))
              for key, value in features.items()), 'stored feature values decode to the original values')
    try:
        worker.store_features(work/'features.json', 'selftest_unit', 'mapped', plan, features)
        check(False, 'an existing vector file is never overwritten')
    except worker.StageError:
        check(True, 'an existing vector file is never overwritten')
    again = worker.extract(exported, mask, config)
    check(all(worker_bits(again[key]) == worker_bits(features[key]) for key in features), 'PyRadiomics is deterministic here')


def worker_bits(value):
    import struct
    value = float(value)
    return 'nan' if math.isnan(value) else struct.pack('<d', value).hex()


# ---------------------------------------------------------------- 4. analysis on constructed records

def fake_run():
    """Constructed records: four sources and five features with known IQR (no image involved)."""
    from types import SimpleNamespace
    ids = ['s0', 's1', 's2', 's3']
    units = common.planned_units(ids)
    columns = {'f0': [0., 1., 3., 4.], 'f1': [10., 20., 30., 40.], 'f2': [5., 5., 5., 5.],
               'f3': [1., 2., 3., float('nan')], 'f4': [-1., 0., 1., 2.]}
    base = {source: {name: values[index] for name, values in columns.items()} for index, source in enumerate(ids)}
    changes = {('s1', 'z02'): ('f0', 0.25), ('s2', 'z02'): ('f0', 0.2499), ('s0', 'z05'): ('f2', 1.0),
               ('s0', 'z10'): ('f1', 15.0)}
    info = {}
    for unit in units:
        source = unit['source_id']
        if unit['kind'] == 'source_extraction':
            info[unit['unit']] = {'unit': unit, 'state': 'completed', 'reason': None, 'mirp': None,
                                  'pyr': {'state': 'completed'}, 'features': dict(base[source])}
            continue
        case, version = unit['case'], unit['mirp_version']
        moved = version == '2.4.1' and case != 'z00'
        features = dict(base[source])
        if version == '2.4.1' and (source, case) in changes:
            name, delta = changes[(source, case)]
            features[name] += delta
        construction = {key: f'{source}|{case}|{key}' for key in (
            'constructed_image_content_sha256', 'constructed_affine_read_sha256', 'independent_mask_content_sha256',
            'constructed_affine_sha256', 'constructed_image_sha256', 'independent_mask_sha256')}
        construction['corner_shift_if_direction_transposed_mm'] = 0.0 if case == 'z00' else 5.0
        info[unit['unit']] = {
            'unit': unit, 'state': 'completed', 'reason': None, 'features': features,
            'mirp': {'state': 'completed', 'construction': construction,
                     'verdict': {'status': 'violated' if moved else 'satisfied',
                                 'max_corner_error_mm': 5.0 if moved else 1e-6},
                     'export': {'exported_affine_sha256': f'{source}|{case}|{"moved" if moved else "ok"}',
                                'export_corner_error_mm': 5.0 if moved else 1e-6}},
            'pyr': {'state': 'completed',
                    'control': {'exported_array_equals_source_array': True, 'mapped_mask_equals_source_mask': not moved},
                    'arrays': {'exported_array_sha256': f'{source}|array',
                               'mapped_mask_array_sha256': f'{source}|{case if moved else "same"}'},
                    'mask_metrics': {'computed': True, 'dice': 0.8 if moved else 1.0,
                                     'centroid_shift_mm': 3.0 if moved else 0.0, 'mapped_roi_voxels': 100,
                                     'source_roi_voxels': 100},
                    'extraction': {'completed': True}}}
    return SimpleNamespace(plan={'sources': [{'id': source} for source in ids], 'units': units}, info=info, problems=[])


def export_info(run, source, case, version):
    return next(item for item in run.info.values() if item['unit']['kind'] == 'export' and item['unit']['source_id'] == source
                and item['unit']['case'] == case and item['unit']['mirp_version'] == version)


def part_analysis(work):
    print('\n== 4. analysis on constructed records', flush=True)
    import numpy as np
    sys.path.insert(0, str(HERE/'analysis'))
    import e6b_analysis as analysis
    run = fake_run()
    result = analysis.analyse(run)
    check(not any(not value['passed'] for value in result['gate_242'].values())
          and all(value['passed'] for value in result['gate_241'].values()), 'baseline: every control gate passes')
    check(result['iqr']['f0'] == 2.5 and result['iqr']['f1'] == 15.0 and result['iqr']['f2'] == 0.0
          and math.isnan(result['iqr']['f3']) and result['iqr']['f4'] == 1.5,
          'IQR with numpy.percentile(linear): 2.5, 15, 0, NaN, 1.5')
    pairs = result['pairs']
    check(pairs[('s1', 'z02')]['n_reaching'] == 1 and pairs[('s1', 'z02')]['n_classifiable'] == 3
          and abs(pairs[('s1', 'z02')]['fraction_reaching']-1/3) < 1e-15, 'difference of exactly 0.10 IQR reaches (inclusive)')
    check(pairs[('s2', 'z02')]['n_reaching'] == 0, 'difference just below 0.10 IQR does not reach')
    check(pairs[('s0', 'z05')]['n_infinite_ratio'] == 1 and pairs[('s0', 'z05')]['n_reaching'] == 1
          and pairs[('s0', 'z05')]['n_classifiable'] == 4 and pairs[('s0', 'z05')]['fraction_reaching'] == 0.25,
          'zero IQR with a positive difference gives r = inf, counted as reaching')
    check(pairs[('s3', 'z20')]['n_nan_ratio'] == 2 and pairs[('s3', 'z20')]['n_classifiable'] == 3
          and pairs[('s3', 'z20')]['fraction_reaching'] == 0.0, 'zero IQR without difference and NaN IQR stay unclassified')
    z02 = next(entry for entry in result['table'] if entry['case'] == 'z02' and entry['mirp_version'] == '2.4.1')
    check(z02['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2']['median'] == 0.0
          and abs(z02['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2']['maximum']-1/3) < 1e-15,
          'median (range) of the fraction over sources')
    check(result['negative']['statement'] is None and result['negative']['any_feature_reaches_threshold'] is True
          and result['negative']['evaluable'] is True and result['negative']['reasons_not_evaluable'] == [],
          'negative-result wording withheld when a feature reaches the threshold (evaluable, positive)')
    z10 = next(entry for entry in result['table'] if entry['case'] == 'z10' and entry['mirp_version'] == '2.4.1')
    check(z10['pairs']['displaced_2_4_1_affine'] == 4 and z10['pairs']['analysed_with_displaced_2_4_1_affine'] == 4
          and z10['pairs']['same_exported_affine'] == 0 and z10['pairs']['exports_compared'] == 4
          and pairs[('s0', 'z10')]['displaced_2_4_1'] is True and pairs[('s0', 'z00')]['displaced_2_4_1'] is False
          and pairs[('s0', 'z10')]['n_changed'] == 1 and pairs[('s0', 'z10')]['n_unclassified_change'] == 0,
          'pair counts: displaced 2.4.1 affines (corner error > 1e-4 mm), identical affines, changed features')
    check(analysis.summary([0.1, 0.2, 0.4, 0.9])['median'] == float(np.percentile([0.1, 0.2, 0.4, 0.9], 50, method='linear')),
          'summary median uses numpy.percentile(linear)')

    def variant(change):
        modified = fake_run()
        change(modified)
        return analysis.analyse(modified)

    def ulp(run):
        item = export_info(run, 's1', 'z05', '2.4.2')
        item['features']['f1'] = float(np.nextafter(item['features']['f1'], np.inf))
    result = variant(ulp)
    check(result['gate_242'][('s1', 'z05')]['reasons'] == ['features_differ_from_source_features']
          and result['excluded'][('s1', 'z05', '2.4.1')] and result['pairs'][('s1', 'z05')]['reason'] == 'excluded_by_gate'
          and sum(not value['passed'] for value in result['gate_242'].values()) == 1,
          'a one-ulp feature change of a 2.4.2 export fails its control and excludes both units')

    def signed_zero(run):
        export_info(run, 's1', 'z10', '2.4.2')['features']['f4'] = -0.0
    result = variant(signed_zero)
    check(not result['gate_242'][('s1', 'z10')]['passed'], 'signed zero differs bitwise (-0.0 is not 0.0)')

    def nan_position(run):
        export_info(run, 's2', 'z20', '2.4.2')['features']['f0'] = float('nan')
    result = variant(nan_position)
    check(not result['gate_242'][('s2', 'z20')]['passed'] and result['gate_242'][('s3', 'z20')]['passed'],
          'a NaN where the source has a number fails; identical NaN positions pass')

    def mask_differs(run):
        export_info(run, 's2', 'z05', '2.4.2')['pyr']['control']['mapped_mask_equals_source_mask'] = False
        export_info(run, 's3', 'z05', '2.4.2')['pyr']['control']['exported_array_equals_source_array'] = False
    result = variant(mask_differs)
    check(result['gate_242'][('s2', 'z05')]['reasons'] == ['mapped_mask_differs_from_source_mask']
          and result['gate_242'][('s3', 'z05')]['reasons'] == ['exported_array_differs_from_source_array'],
          'mapped-mask and exported-array control failures are reported with their reasons')

    def zero_degree(run):
        export_info(run, 's2', 'z00', '2.4.1')['features']['f0'] += 0.5
    result = variant(zero_degree)
    check(not result['gate_241']['s2']['passed'] and all(result['excluded'][('s2', case, '2.4.1')] for case in common.case_ids())
          and not any(result['excluded'][('s2', case, '2.4.2')] for case in common.case_ids())
          and result['iqr_sources'] == ['s0', 's1', 's2', 's3'],
          '0-degree control failure excludes every 2.4.1 unit of that source only; IQR unaffected')

    def affine_differs(run):
        export_info(run, 's0', 'z00', '2.4.1')['mirp']['export']['exported_affine_sha256'] = 'other'
    result = variant(affine_differs)
    check(result['gate_241']['s0']['reasons'] == ['exported_affines_differ'], '0-degree control compares exported affines')

    def timeout(run):
        item = export_info(run, 's3', 'z00', '2.4.2')
        item.update(state='timeout', reason='mirp_export:worker_timeout', mirp=None, pyr=None, features=None)
    result = variant(timeout)
    check(result['gate_242'][('s3', 'z00')]['reasons'] == ['2.4.2_export_not_completed']
          and result['iqr_sources'] == ['s0', 's1', 's2'] and result['iqr']['f0'] == 1.5
          and not result['gate_241']['s3']['passed'], 'a timed-out 2.4.2 export at 0 degrees leaves the IQR to the others')

    def source_failed(run):
        item = run.info['s0.source']
        item.update(state='failed', features=None)
    result = variant(source_failed)
    check(all(not result['gate_242'][('s0', case)]['passed'] for case in common.case_ids()) and 's0' not in result['iqr_sources'],
          'a failed source extraction fails every 2.4.2 control of that source')

    def construction_differs(run):
        export_info(run, 's1', 'z20', '2.4.1')['mirp']['construction']['constructed_image_content_sha256'] = 'other'
    result = variant(construction_differs)
    check(result['excluded'][('s1', 'z20', '2.4.1')] == ['constructed_inputs_differ_between_versions']
          and not result['excluded'][('s1', 'z20', '2.4.2')], 'different constructed inputs exclude the 2.4.1 unit')

    def extraction_failed(run):
        item = export_info(run, 's0', 'z20', '2.4.1')
        item.update(state='failed', reason='pyradiomics_mapped:pyradiomics_extraction_failed', features=None)
        item['pyr']['extraction'] = {'completed': False}
        item['pyr']['mask_metrics'].update(dice=0.0, centroid_shift_mm=None, mapped_roi_voxels=0)
    result = variant(extraction_failed)
    entry = next(row for row in result['table'] if row['case'] == 'z20' and row['mirp_version'] == '2.4.1')
    check(result['pairs'][('s0', 'z20')]['reason'] == 'features_unavailable' and entry['dice']['n'] == 4
          and entry['dice']['minimum'] == 0.0 and entry['mapped_roi_empty'] == 1 and entry['extraction_failed_after_mapping'] == 1
          and entry['centroid_shift_mm']['n_missing_or_nonfinite'] == 1,
          'an extraction failure keeps the verdict and Dice; features are counted as missing')

    def no_change(run):
        for item in run.info.values():
            if item['unit']['kind'] == 'export' and item['unit']['mirp_version'] == '2.4.1':
                item['features'] = dict(run.info[f"{item['unit']['source_id']}.source"]['features'])
    result = variant(no_change)
    negative = result['negative']
    table = analysis.table_markdown(result, len(result['names']))
    check(negative['statement'] == common.NEGATIVE_RESULT_WORDING and negative['any_feature_reaches_threshold'] is False
          and negative['evaluable'] is True and negative['pairs_analysed_with_displaced_2_4_1_affine'] == 20
          and 'No feature reached 0.10 IQR at any angle in the 24 analysed pairs, 20 of them' in table,
          'no feature reaching 0.10 IQR in analysed pairs with displaced 2.4.1 affines yields the negative-result wording')

    def flat_about_z(run):
        """About z, MIRP 2.4.1 wrote the 2.4.2 export; at xyz it was displaced, the mapped ROI emptied, extraction failed."""
        for item in run.info.values():
            unit = item['unit']
            if unit['kind'] != 'export':
                continue
            item['mirp']['construction']['corner_shift_if_direction_transposed_mm'] = 41.0 if unit['case'] == 'xyz' else 0.0
            if unit['mirp_version'] != '2.4.1' or unit['case'] == 'z00':
                continue
            newer = export_info(run, unit['source_id'], unit['case'], '2.4.2')
            if unit['case'] == 'xyz':
                item.update(state='failed', reason='pyradiomics_mapped:pyradiomics_extraction_failed', features=None)
                item['pyr']['extraction'] = {'completed': False}
                item['pyr']['mask_metrics'].update(dice=0.0, centroid_shift_mm=None, mapped_roi_voxels=0)
                item['mirp']['export']['export_corner_error_mm'] = 41.0
                item['mirp']['verdict']['max_corner_error_mm'] = 41.0
            else:
                item['features'] = dict(newer['features'])
                for key in ('export', 'verdict'):
                    item['mirp'][key] = dict(newer['mirp'][key])
                for key in ('arrays', 'control', 'mask_metrics'):
                    item['pyr'][key] = dict(newer['pyr'][key])
    result = variant(flat_about_z)
    negative, geometry = result['negative'], result['geometry']
    table = analysis.table_markdown(result, len(result['names']))
    caption = analysis.caption(result, len(result['names']))
    check(negative['statement'] is None and negative['evaluable'] is False
          and negative['reasons_not_evaluable'] == ['no_analysed_pair_with_displaced_2_4_1_affine', 'pairs_without_features']
          and negative['pairs_without_features'] == 4 and 'Negative result not evaluable' in table
          and common.NEGATIVE_RESULT_WORDING not in table,
          'flat about z, every xyz extraction failed: the negative-result wording is withheld, with its reasons')
    check(geometry['oblique_pairs_compared'] == 20 and geometry['same_exported_affine'] == 16
          and geometry['displaced_2_4_1_affine'] == 4
          and geometry['same_affine_mask_and_features'] == 16 and geometry['predicted_unaffected_by_transposition'] == 16
          and geometry['predicted_unaffected_and_same_affine'] == 16 and geometry['predicted_affected_and_displaced'] == 4
          and 'Observed in the 20 oblique source × obliquity pairs compared (not excluded by a gate): the MIRP 2.4.1 '
              'affine was displaced in 4; MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in 16, with identical '
              'mapped masks and features in 16 of these (2°: 0 displaced, 4 identical, of 4;' in table
          and 'The MIRP 2.4.1 export was displaced (corner error > 0.0001 mm against the declared affine) in 4 of the 20 '
              'oblique source × obliquity combinations compared (2° 0 of 4; 5° 0 of 4; 10° 0 of 4; 20° 0 of 4; xyz 4 of '
              '4); MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in 16 of them, with identical mapped masks '
              'and features in 16.' in caption
          and 'could arise' not in table+caption,
          'flat dose-response: displaced and identical 2.4.1 exports counted from the data per obliquity, in T-E6.2 and '
          'in the caption, with no inference stated as an observation')
    check('4 source × obliquity pairs not excluded by a gate have no fraction because features are missing in a version '
          '(MIRP 2.4.1: 4 extractions failed after mapping; 4 exports had an empty mapped ROI; per obliquity in T-E6.2).'
          in caption and 'have no fraction' not in analysis.caption(analysis.analyse(fake_run()), 5),
          'caption: pairs without a fraction (failed 2.4.1 extraction, empty mapped ROI) are counted; none, no sentence')

    def flat_xyz_excluded(run):
        flat_about_z(run)
        for source in ('s0', 's1', 's2', 's3'):
            export_info(run, source, 'xyz', '2.4.2')['pyr']['control']['mapped_mask_equals_source_mask'] = False
    result = variant(flat_xyz_excluded)
    check(result['negative']['statement'] is None
          and result['negative']['reasons_not_evaluable'] == ['no_analysed_pair_with_displaced_2_4_1_affine']
          and result['negative']['pairs_excluded_by_gate'] == 4,
          'nothing displaced among the analysed pairs (xyz excluded by its control): the wording is withheld')

    def nan_change(run):
        no_change(run)
        export_info(run, 's1', 'xyz', '2.4.1')['features']['f0'] = float('nan')
    result = variant(nan_change)
    check(result['negative']['statement'] is None
          and result['negative']['reasons_not_evaluable'] == ['feature_changes_with_unclassifiable_ratio']
          and result['pairs'][('s1', 'xyz')]['n_unclassified_change'] == 1 and result['pairs'][('s1', 'xyz')]['n_reaching'] == 0,
          'a feature finite in 2.4.2 and NaN in 2.4.1 is an unclassifiable change and withholds the wording')

    def only_axis_aligned(run):
        no_change(run)
        for item in run.info.values():
            if item['unit']['kind'] == 'export' and item['unit']['mirp_version'] == '2.4.2' and item['unit']['case'] != 'z00':
                item['pyr']['control']['mapped_mask_equals_source_mask'] = False
    result = variant(only_axis_aligned)
    check(result['negative']['statement'] is None and result['negative']['pairs_analysed'] == 4
          and result['negative']['reasons_not_evaluable'] == ['no_analysed_pair_with_displaced_2_4_1_affine'],
          'only the 0-degree pairs analysable: the wording is withheld')

    def record_unavailable(run):
        export_info(run, 's2', 'z10', '2.4.2').update(pyr=None, features=None)
        export_info(run, 's3', 'z00', '2.4.1').update(mirp=None)
        run.problems.append({'unit': 's2.z10.mirp242', 'stage': 'pyradiomics_mapped', 'problem': 'record_sha256_mismatch'})
    result = variant(record_unavailable)
    table = analysis.table_markdown(result, len(result['names']))
    check(result['gate_242'][('s2', 'z10')]['reasons'] == ['stage_record_unavailable', 'features_unavailable']
          and result['gate_241']['s3']['reasons'] == ['stage_record_unavailable']
          and '(1 of them because a private record was unavailable)' in table and 'Private records unavailable' in table,
          'an unavailable private record is reported as unavailable, never as a difference')

    def verdict_raised(run):
        export_info(run, 's1', 'z10', '2.4.1')['mirp']['verdict'] = {'status': 'raised', 'exception_type': 'RuntimeError',
                                                                      'max_corner_error_mm': None}
    result = variant(verdict_raised)
    entry = next(row for row in result['table'] if row['case'] == 'z10' and row['mirp_version'] == '2.4.1')
    check(entry['verdict_raised'] == 1 and entry['verdicts_available'] == 3 and sum(entry['verdict_counts'].values()) == 3
          and result['pairs'][('s1', 'z10')]['displaced_2_4_1'] is True
          and 'raised an exception for 1 analysed exports' in analysis.table_markdown(result, len(result['names'])),
          'an exception of verify_operation is counted separately, never as a verdict')
    result = analysis.analyse(fake_run())
    work.mkdir(parents=True)
    hashes, figure_format = analysis.figure(result, work)
    check(all((work/name).stat().st_size > 0 for name in hashes) and figure_format['width_mm'] in (84.0, 174.0),
          'F-E6 renders from constructed records (PDF, PNG, TIFF; 174 mm wide)')
    full = common.label_full('0'*64)
    caption = analysis.caption(result, len(result['names']), label=full)
    check(caption.startswith(full+' ') and caption.startswith(common.LABEL+' '),
          'caption: the first sentence is the label, continued as Section 0.2 allows')
    table = analysis.table_markdown(result, len(result['names']), {'label': full})
    check(full in table and common.REPORTING_LABEL in table, 'T-E6.2 footnote carries the full label and the reporting label')


# ---------------------------------------------------------------- 5-7. launcher, analysis and refusals

def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def scan_public(folder):
    problems = []
    for path in sorted(Path(folder).rglob('*')):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if path.suffix in ('.png', '.tif', '.pdf'):
            if common.LABEL.encode('utf-8') not in data and path.suffix != '.pdf':
                problems.append(f'{path.name}: label not embedded')
            continue
        text = data.decode('utf-8')
        if not common.path_free(text):
            problems.append(f'{path.name}: absolute path')
        if path.suffix == '.jsonl':
            if any(common.LABEL not in line for line in text.splitlines() if line.strip()):
                problems.append(f'{path.name}: a line without the label')
        elif common.LABEL not in text:
            problems.append(f'{path.name}: label missing')
        if PERSONAL.search(text):
            problems.append(f'{path.name}: e-mail address')
    return problems


def snapshot(folder):
    return {path: path.stat().st_mtime_ns for path in Path(folder).rglob('*') if path.is_file()}


def orchestrate(args):
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    interpreters = {name: Path(roots['environments'][name]) for name in common.ENVIRONMENTS}
    revpriv = Path(roots['roots']['REVPRIV'])
    check(Path(sys.executable).resolve() == interpreters['ENV_TOOLS'].resolve(), 'orchestrator runs in ENV_TOOLS')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    work = revpriv/'selftest'/f'e6b_{stamp}'
    work.mkdir(parents=True)
    started = time.time()
    frozen = [Path(roots['roots']['VAL']), Path(roots['roots']['UPG']).parent, Path(roots['roots']['INTL'])/'work'/'historical_mirp']
    caches_before = sorted(str(path) for path in ROOT.rglob('__pycache__'))
    print(f'E6b self-test; synthetic data only; private folder {work.name}', flush=True)

    part_shared()
    part_rules(work/'rules')

    print('\n== 2. MIRP environments', flush=True)
    for version, environment in common.VERSIONS:
        folder = work/f'mirp_environment_{version}'
        folder.mkdir()
        process = run_python(interpreters[environment], [HERE/'selftest_e6b.py', '--check-mirp-environment', folder,
                                                          '--environment', environment, '--expected-version', version], work)
        print(process.stdout.rstrip(), flush=True)
        check(process.returncode == 0, f'{environment}: environment checks passed (exit {process.returncode})')
        if process.returncode:
            print(process.stderr[-3000:], flush=True)

    print('\n== 3. PyRadiomics environment', flush=True)
    folder = work/'pyradiomics_environment'
    folder.mkdir()
    process = run_python(interpreters['ENV_PYR'], [HERE/'selftest_e6b.py', '--check-pyradiomics-environment', folder], work)
    print(process.stdout.rstrip(), flush=True)
    check(process.returncode == 0, f'ENV_PYR: environment checks passed (exit {process.returncode})')
    if process.returncode:
        print(process.stderr[-3000:], flush=True)

    part_analysis(work/'analysis_constructed_figure')

    print('\n== 5. mini end-to-end run (five synthetic sources, both MIRP versions)', flush=True)
    listing, sources = write_sources(work/'sources', E2E_SOURCES)
    launcher = HERE/'run_e6b.py'
    main_root = work/'run_main'
    t0 = time.perf_counter()
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources', listing,
                                                     '--selftest-root', main_root], work)
    (work/'run_main_stdout.txt').write_text(process.stdout+process.stderr, encoding='utf-8')
    check(process.returncode == 0, f'launcher finished (exit {process.returncode}, {time.perf_counter()-t0:.0f} s)')
    public, private = main_root/'public', main_root/'private'
    rows = load_jsonl(public/'cases.jsonl') if (public/'cases.jsonl').is_file() else []
    plan = json.loads((public/'plan.json').read_text(encoding='utf-8')) if (public/'plan.json').is_file() else {'units': []}
    metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8')) if (public/'run_metadata.json').is_file() else {}
    check(len(plan['units']) == 65 and len(rows) == 65, f'plan and ledger hold 65 units ({len(plan["units"])}, {len(rows)})')
    check(metadata.get('plan_sha256') == common.sha256_file(public/'plan.json')
          and metadata.get('plan_private_sha256') == common.sha256_file(private/'plan_private.json'),
          'plan and private plan hashed in run_metadata.json before the first worker')
    starts = load_jsonl(public/'attempt_starts.jsonl')
    check(starts and metadata.get('started_utc', '9') <= starts[0]['attempt_started_utc'], 'run metadata written before the first attempt')
    public_preflight = json.loads((public/'preflight.json').read_text(encoding='utf-8')) if (public/'preflight.json').is_file() else {}
    check(public_preflight.get('experiment_files') == sorted(common.COMMITTED_FILES)
          and 'experiment_code_committed' in public_preflight.get('checks', {}),
          'preflight requires the committed-file list (six E6b files, preflight.py, revision_harness.py)')
    code_now = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    run_summary = json.loads((public/'summary.json').read_text(encoding='utf-8')) if (public/'summary.json').is_file() else {}
    run_record = json.loads((public/'run_record.json').read_text(encoding='utf-8')) if (public/'run_record.json').is_file() else {}
    check(plan.get('code_sha256') == code_now and run_record.get('code_sha256') == code_now
          and run_summary.get('code_and_plan_unchanged_during_run') is True and run_summary.get('stop') is None
          and run_summary.get('interrupted') is False and run_record.get('experiment_files') == sorted(common.COMMITTED_FILES)
          and run_summary.get('cases_sha256') == run_record.get('cases_sha256') == common.sha256_file(public/'cases.jsonl')
          and run_summary.get('ledger_units_unique') is True,
          'code SHA-256 in the plan and run record; code and plan unchanged during the run; ledger hashes recorded')
    check(not (public/'not_started').exists() and not (private/'not_started').exists(),
          'no not-started record for a launch that started')
    by_unit = {row['unit']: row for row in rows}
    displaced = ('synthetic_D_eccentric', 'synthetic_E_permuted')
    unexpected = [row['unit'] for row in rows if row['final_state'] != 'completed' and not (
        row['source_id'] in displaced and row['mirp_version'] == '2.4.1'
        and row['reason_code'] == 'pyradiomics_mapped:pyradiomics_extraction_failed')]
    check(not unexpected, f'every unit completed, except 2.4.1 extractions on an empty mapped ROI ({unexpected})')
    failures = [row for row in rows if row['final_state'] != 'completed']
    check(any(row['source_id'] == 'synthetic_D_eccentric' for row in failures)
          and all(row['stages']['pyradiomics_mapped']['record']['mask_metrics']['computed']
                  and row['stages']['mirp_export']['record']['verdict']['status'] == 'violated' for row in failures),
          f'{len(failures)} extraction failure(s) on a displaced mapped ROI kept with verdict and mask endpoints '
          f"({sorted((row['unit'], row['stages']['pyradiomics_mapped']['record']['mask_metrics']['mapped_roi_voxels']) for row in failures)})")
    directions = {spec['id']: spec['pair']['direction'] for spec in E2E_SOURCES}
    wrong, flags = [], []
    for row in rows:
        if row['kind'] != 'export' or row['stages'].get('mirp_export', {}).get('state') != 'completed':
            continue
        record = row['stages']['mirp_export']['record']
        verdict, construction = record['verdict'], record['construction']
        alters = transposition_alters(directions[row['source_id']], row['rotation_radians'])
        if construction['lps_direction_symmetric'] is alters:
            flags.append(row['unit'])
        if row['mirp_version'] == '2.4.2' or not alters:
            if not (verdict['status'] == 'satisfied' and verdict['max_corner_error_mm'] < 1e-4):
                wrong.append((row['unit'], verdict['status']))
        elif not (verdict['status'] == 'violated' and verdict['max_corner_error_mm'] > 1.0 and abs(
                verdict['max_corner_error_mm']-construction['corner_shift_if_direction_transposed_mm']) < 1e-3):
            wrong.append((row['unit'], verdict['status']))
    check(not flags, f"worker's direction-symmetry flags agree with an independent computation ({flags})")
    check(not wrong, 'verdicts: 2.4.2 satisfied everywhere; 2.4.1 violated exactly where its transposition alters the '
                     f'direction, with the corner error that the transposition predicts ({wrong})')
    completed_exports = [row['stages']['mirp_export']['record'] for row in rows if row['kind'] == 'export'
                         and row['stages'].get('mirp_export', {}).get('state') == 'completed']
    controls = [row['stages']['pyradiomics_mapped']['record']['control'] for row in rows
                if row['kind'] == 'export' and row['mirp_version'] == '2.4.2']
    check(len(completed_exports) == 60 and all(record['export']['array_bitwise_equal'] and record['export']['array_exact']
                                               for record in completed_exports)
          and len(controls) == 30 and all(control['exported_array_equals_source_array'] is True
                                          and control['exported_array_equals_source_array_by_value'] is True
                                          for control in controls),
          'exported arrays equal the source arrays bitwise (MIRP record and 2.4.2 control) and by value')
    windows = [entry for row in rows for entry in row['stages'].values() if 'wall_seconds' in entry]
    check(len(windows) == 125 and all(entry['stray_files_in_working_directory'] == 0 for entry in windows)
          and run_summary.get('stray_files_in_working_directories') == 0
          and not any((private/'run_cwd').iterdir()),
          'each of the 125 subprocesses ran in its own new working directory and left no stray file')
    invisible = [f"{spec['id']}.{case}" for spec in E2E_SOURCES for case in ('z02', 'z05', 'z10', 'z20')
                 if not transposition_alters(spec['pair']['direction'], [0., 0., math.radians(int(case[1:]))])]
    check(invisible == ['synthetic_C.z02', 'synthetic_C.z05', 'synthetic_C.z10', 'synthetic_C.z20'],
          'source C (opposite in-plane signs) is the case where rotations about z leave 2.4.1 unaffected')
    same_c = all(by_unit[f'synthetic_C.{case}.mirp241']['stages']['pyradiomics_mapped']['record']['features']['digest'] ==
                 by_unit[f'synthetic_C.{case}.mirp242']['stages']['pyradiomics_mapped']['record']['features']['digest']
                 for case in ('z02', 'z05', 'z10', 'z20'))
    check(same_c and by_unit['synthetic_C.xyz.mirp241']['stages']['mirp_export']['record']['verdict']['status'] == 'violated',
          'source C: 2.4.1 features equal 2.4.2 at every angle about z; the three-axis case is violated')
    visible = [spec['id'] for spec in E2E_SOURCES if spec['id'] not in ('synthetic_C', 'synthetic_E_permuted')]
    errors = {case: [by_unit[f'{source}.{case}.mirp241']['stages']['mirp_export']['record']['verdict']['max_corner_error_mm']
                     for source in visible] for case in ('z02', 'z05', 'z10', 'z20')}
    check(all(a < b for case_a, case_b in (('z02', 'z05'), ('z05', 'z10'), ('z10', 'z20'))
              for a, b in zip(errors[case_a], errors[case_b])),
          'MIRP 2.4.1 corner error increases with the angle for each source where the defect is visible')
    stage_times = {'mirp_export': [], 'pyradiomics_mapped': [], 'pyradiomics_source': []}
    for row in rows:
        for stage, entry in row['stages'].items():
            if 'wall_seconds' in entry:
                stage_times[stage].append(entry['wall_seconds'])
    timing = {stage: (sorted(values)[len(values)//2], max(values)) for stage, values in stage_times.items() if values}
    print('     stage wall seconds (median, maximum): '+json.dumps({key: [round(v, 2) for v in value]
                                                                    for key, value in timing.items()}), flush=True)
    process = run_python(interpreters['ENV_TOOLS'], [HERE/'analysis'/'e6b_analysis.py', '--roots', args.roots,
                                                     '--selftest-root', main_root], work)
    (work/'analysis_main_stdout.txt').write_text(process.stdout+process.stderr, encoding='utf-8')
    check(process.returncode == 0, f'analysis finished (exit {process.returncode})')
    if process.returncode:
        print(process.stderr[-4000:], flush=True)
    analysis_path = public/'analysis'/'analysis.json'
    if analysis_path.is_file():
        analysis = json.loads(analysis_path.read_text(encoding='utf-8'))
        gates = analysis['gates']
        check(gates['control_2_4_2_failed'] == 0, '2.4.2 control passed for every source and case')
        check(gates['control_2_4_1_at_0deg_failed'] == 1 and not gates['control_2_4_1_at_0deg']['synthetic_E_permuted']['passed'],
              f"0-degree control failed only for the axis-permuted source "
              f"({gates['control_2_4_1_at_0deg']['synthetic_E_permuted']['reasons']})")
        check(all(value['same_constructed_input'] for value in gates['construction'].values()),
              'both versions exported identical constructed inputs')
        check(analysis['iqr']['n_sources'] == 5 and analysis['features']['n_names'] == 107, 'IQR over 5 sources, 107 features')
        table = {(row['case'], row['mirp_version']): row for row in analysis['table_T_E6_2']}
        check(len(table) == 12, 'T-E6.2 has 12 rows (6 cases x 2 versions)')
        check(all(table[(case, '2.4.2')]['dice']['minimum'] == 1.0 and table[(case, '2.4.2')]['verdict_counts']['satisfied'] == 5
                  for case in common.case_ids()), 'MIRP 2.4.2: Dice 1 and satisfied at every angle')
        check(all(table[(case, '2.4.1')]['excluded_by_gates'] == 1 for case in common.case_ids()),
              'MIRP 2.4.1: the permuted source is excluded at every angle')
        dice = [table[(case, '2.4.1')]['dice']['median'] for case in ('z00', 'z02', 'z05', 'z10', 'z20')]
        check(dice[0] == 1.0 and all(a > b for a, b in zip(dice, dice[1:])), f'MIRP 2.4.1 median Dice falls with angle {dice}')
        fraction = {case: table[(case, '2.4.1')]['fraction_features_reaching_0_10_iqr_2_4_1_vs_2_4_2'] for case in common.case_ids()}
        check(fraction['z00']['maximum'] == 0.0 and fraction['z02']['median'] > 0 and fraction['z20']['median'] > 0,
              f"fraction of features >= 0.10 IQR: 0 at 0 deg, {fraction['z02']['median']:.3f} at 2 deg, "
              f"{fraction['z20']['median']:.3f} at 20 deg")
        per_source = analysis['fraction_by_source_and_case']
        check(all(per_source[f'synthetic_C|{case}']['fraction_reaching'] == 0.0 for case in ('z02', 'z05', 'z10', 'z20')),
              'source C: fraction 0 at every angle about z')
        geometry = analysis['geometry_2_4_1_vs_2_4_2']
        markdown = (public/'analysis'/'T-E6.2.md').read_text(encoding='utf-8')
        caption = (public/'analysis'/'F-E6_caption.txt').read_text(encoding='utf-8')
        check(sum(table[(case, '2.4.2')]['constructions_with_symmetric_lps_direction'] for case in ('z02', 'z05', 'z10', 'z20')) == 4
              and geometry['oblique_pairs_compared'] == 20 and geometry['same_exported_affine'] == 4
              and geometry['same_affine_mask_and_features'] == 4 and geometry['predicted_unaffected_by_transposition'] == 4
              and geometry['predicted_unaffected_and_same_affine'] == 4 and geometry['predicted_unaffected_but_displaced'] == 0
              and geometry['predicted_affected'] == 16 and geometry['predicted_affected_and_displaced'] == 16
              and all(per_source[f'synthetic_C|{case}']['same_exported_affine'] is True for case in ('z02', 'z05', 'z10', 'z20')),
              f'observed: 2.4.1 wrote the 2.4.2 affine for source C at every angle about z (4 of 20), as predicted ({geometry})')
        check('the MIRP 2.4.1 affine was displaced in 16; MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in 4, '
              'with identical mapped masks and features in 4 of these' in markdown and 'Interpretation:' in markdown
              and 'in 16 of the 20 oblique source × obliquity combinations compared (2° 3 of 4; 5° 3 of 4; 10° 3 of 4; '
                  '20° 3 of 4; xyz 4 of 4); MIRP 2.4.1 wrote the same affine as MIRP 2.4.2 (bitwise) in 4 of them' in caption,
              'T-E6.2 and the F-E6 caption report the flat dose-response from the exports (displaced and identical 2.4.1 '
              'exports per obliquity), with the transposition as interpretation')
        check('3 source × obliquity pairs not excluded by a gate have no fraction because features are missing in a '
              'version (MIRP 2.4.1: 3 extractions failed after mapping; 3 exports had an empty mapped ROI' in caption,
              'F-E6 caption counts the pairs without a fraction (the eccentric source at 10°, 20° and xyz)')
        negative = analysis['negative_result']
        check(negative['statement'] is None and negative['evaluable'] is True and negative['any_feature_reaches_threshold'] is True
              and 'At least one feature reached 0.10 IQR' in markdown, 'negative-result wording withheld (features changed)')
        check(analysis['label_full'] == common.label_full(public_preflight.get('revision_freeze_sha256'))
              and caption.startswith(analysis['label_full']+' ') and analysis['label_full'] in markdown,
              'F-E6 caption and T-E6.2 footnote start with the label and its Section 0.2 continuation (freeze SHA-256)')
        check(analysis['analysis_code']['equal_to_run'] is True and analysis['deviation']['declared'] is False
              and analysis['run_state']['launcher_terminated_without_summary'] is False
              and analysis['run_state']['interrupted'] is False and analysis['inputs']['checks'].get('cases_sha256_equals_summary')
              and analysis['inputs']['checks'].get('run_record_ledger_sha256_equal_files'),
              'analysis: code equal to the plan, ledger hashes equal to summary and run record, run not interrupted')
        check(not [path.name for path in public.iterdir() if '.partial-' in path.name]
              and not [path.name for path in private.iterdir() if '.partial-' in path.name],
              'analysis outputs renamed into place (no partial folder left)')
        check(b'Revision-stage' in (public/'analysis'/'F-E6.pdf').read_bytes(), 'F-E6.pdf metadata carries the label')
        check(all((public/'analysis'/name).is_file() for name in ('T-E6.2.csv', 'T-E6.2.json', 'T-E6.2.md', 'F-E6.png',
                                                                   'F-E6.tif', 'per_unit_endpoints.csv',
                                                                   'fraction_by_source_and_case.csv',
                                                                   'feature_ratios_by_case.csv')), 'all analysis outputs written')
        check(not analysis['inputs']['private_file_problems'], 'every private record and vector matched its hash and digest')
    problems = scan_public(public)
    check(not problems, f'public outputs: label everywhere, no absolute path, no e-mail address {problems}')

    print('\n== 6. refusals and failure states', flush=True)
    before = sorted(path.name for path in main_root.rglob('*'))
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources', listing,
                                                     '--selftest-root', main_root], work)
    check(process.returncode != 0 and 'already exist' in process.stdout+process.stderr
          and sorted(path.name for path in main_root.rglob('*')) == before, 'refused: output folders already exist')
    bad = json.loads(listing.read_text(encoding='utf-8'))
    bad['sources'][1]['mask_sha256'] = '0'*64
    bad_listing = work/'sources_wrong_hash.json'
    bad_listing.write_text(json.dumps(bad), encoding='utf-8')
    root = work/'run_refused_then_started'
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources', bad_listing,
                                                     '--selftest-root', root], work)
    refused = sorted((root/'public'/'not_started').glob('*/run_record.json'))
    record = json.loads(refused[0].read_text(encoding='utf-8')) if len(refused) == 1 else {}
    check(process.returncode != 0 and record.get('started') is False and record.get('mismatching_files') == ['synthetic_B:mask']
          and record.get('not_started_reason') == 'source SHA-256 mismatch'
          and len(list((root/'private'/'not_started').glob('*/preflight_private.json'))) == 1
          and not (root/'private'/'units').exists() and not (root/'public'/'plan.json').exists(),
          'refused before any worker: a source file differs from its hash (recorded under not_started/)')
    outside = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources', listing,
                                                     '--selftest-root', work.parent.parent/'e6b_outside_selftest'], work)
    check(outside.returncode != 0 and not (work.parent.parent/'e6b_outside_selftest').exists(),
          'refused: self-test root outside REVPRIV/selftest')
    stray_listing = json.loads(listing.read_text(encoding='utf-8'))
    stray_listing['sources'][0]['image'] = str(ROOT/common.COVERAGE_PLAN)
    (work/'sources_outside.json').write_text(json.dumps(stray_listing), encoding='utf-8')
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources',
                                                     work/'sources_outside.json', '--selftest-root', work/'run_outside_source'], work)
    check(process.returncode != 0 and 'inside REVPRIV/selftest' in process.stdout+process.stderr
          and not (work/'run_outside_source'/'public'/'plan.json').exists(),
          'refused: a source file outside REVPRIV/selftest')
    private_plan_path = private/'plan_private.json'
    private_plan = json.loads(private_plan_path.read_text(encoding='utf-8'))
    probe = work/'worker_probes'
    probe.mkdir()
    unit_242 = 'synthetic_A.z05.mirp242'
    process = run_python(interpreters['ENV_HIST_241'], [HERE/'e6b_mirp_worker.py', '--plan-private', private_plan_path,
                                                        '--plan-private-sha256', common.sha256_file(private_plan_path),
                                                        '--unit', unit_242, '--record', probe/'identity.json'], work)
    record = json.loads((probe/'identity.json').read_text(encoding='utf-8'))
    check(process.returncode == 3 and record['state'] == 'failed' and record['reason_code'] == 'identity_check_failed'
          and record['identity']['mirp_version'] == '2.4.1', 'MIRP worker: a 2.4.2 unit in ENV_HIST_241 fails its identity check')
    altered_plan = json.loads(json.dumps(private_plan))
    altered_plan['code_sha256'][common.RUN_CODE_FILES[0]] = '0'*64
    for name in (unit_242, 'synthetic_A.source'):
        altered_plan['units'][name]['unit_dir'] = str(probe/f'code_hash_{name}')
        (probe/f'code_hash_{name}').mkdir()
    altered_path = probe/'plan_private_code_hash.json'
    altered_path.write_text(json.dumps(altered_plan), encoding='utf-8')
    identity_codes = []
    for interpreter, worker_script, name in (('ENV_HIST_242', 'e6b_mirp_worker.py', unit_242),
                                             ('ENV_PYR', 'e6b_pyradiomics_worker.py', 'synthetic_A.source')):
        process = run_python(interpreters[interpreter], [HERE/worker_script, '--plan-private', altered_path,
                                                         '--plan-private-sha256', common.sha256_file(altered_path),
                                                         '--unit', name, '--record', probe/f'code_hash_{name}.json'], work)
        record = json.loads((probe/f'code_hash_{name}.json').read_text(encoding='utf-8'))
        identity_codes.append(process.returncode == 3 and record['reason_code'] == 'identity_check_failed'
                              and record['identity']['run_code_files_changed'] == [common.RUN_CODE_FILES[0]]
                              and not any((probe/f'code_hash_{name}').iterdir()))
    check(all(identity_codes), 'both workers: a run code file whose SHA-256 differs from the plan is an identity '
                               f'failure (exit code 3, nothing written) {identity_codes}')
    process = run_python(interpreters['ENV_PYR'], [HERE/'e6b_pyradiomics_worker.py', '--plan-private', private_plan_path,
                                                   '--plan-private-sha256', '0'*64, '--unit', 'synthetic_A.source',
                                                   '--record', probe/'plan_hash.json'], work)
    record = json.loads((probe/'plan_hash.json').read_text(encoding='utf-8'))
    check(process.returncode == 4 and record['reason_code'] == 'private_plan_sha256_mismatch',
          'PyRadiomics worker: refuses a private plan with another hash')
    tampered = json.loads(json.dumps(private_plan))
    target = tampered['units'][unit_242]
    target['source_image_sha256'] = '1'*64
    target['unit_dir'] = str(probe/'tampered_unit')
    (probe/'tampered_unit').mkdir()
    tampered_path = probe/'plan_private_tampered.json'
    tampered_path.write_text(json.dumps(tampered), encoding='utf-8')
    process = run_python(interpreters['ENV_HIST_242'], [HERE/'e6b_mirp_worker.py', '--plan-private', tampered_path,
                                                        '--plan-private-sha256', common.sha256_file(tampered_path),
                                                        '--unit', unit_242, '--record', probe/'source_hash.json'], work)
    record = json.loads((probe/'source_hash.json').read_text(encoding='utf-8'))
    check(process.returncode == 4 and record['reason_code'] == 'source_sha256_mismatch'
          and not any((probe/'tampered_unit').iterdir()), 'MIRP worker: verifies the source hash before use, writes nothing')
    unit_dir = Path(private_plan['units'][unit_242]['unit_dir'])
    process = run_python(interpreters['ENV_PYR'], [HERE/'e6b_pyradiomics_worker.py', '--plan-private', private_plan_path,
                                                   '--plan-private-sha256', common.sha256_file(private_plan_path),
                                                   '--unit', unit_242, '--record', probe/'mirp_hash.json',
                                                   '--mirp-record', unit_dir/'mirp_record.json',
                                                   '--mirp-record-sha256', '2'*64], work)
    record = json.loads((probe/'mirp_hash.json').read_text(encoding='utf-8'))
    check(process.returncode == 4 and record['reason_code'] == 'mirp_record_sha256_mismatch',
          'PyRadiomics worker: refuses a MIRP record with another hash')
    one = json.loads(listing.read_text(encoding='utf-8'))
    one['sources'] = one['sources'][:1]
    (work/'sources_one.json').write_text(json.dumps(one), encoding='utf-8')
    timeout_root = root  # the output folders of the launch refused above: a launch that never started blocks nothing
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources',
                                                     work/'sources_one.json', '--selftest-root', timeout_root,
                                                     '--selftest-timeout', '1.5'], work)
    rows_timeout = load_jsonl(timeout_root/'public'/'cases.jsonl') if (timeout_root/'public'/'cases.jsonl').is_file() else []
    exports = [row for row in rows_timeout if row['kind'] == 'export']
    check(process.returncode == 0 and len(exports) == 12 and all(
        row['final_state'] == 'timeout' and row['reason_code'] == 'mirp_export:worker_timeout'
        and row['stages']['pyradiomics_mapped']['state'] == 'not_attempted' and row['stages']['mirp_export']['record'] is None
        for row in exports) and len(list((timeout_root/'public'/'not_started').glob('*/run_record.json'))) == 1,
          'after the refused launch, the same folders accept a launch (refusal kept); 1.5-s timeouts give timeout states '
          'and the next stage is not attempted')
    check(run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources', listing,
                                                 '--selftest-root', work/'run_long_timeout', '--selftest-timeout', '301'],
                     work).returncode != 0 and not (work/'run_long_timeout').exists(), 'refused: a timeout above 300 s')

    def read_or_empty(path):
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}

    # Section 1.2 end to end: a worker identity mismatch stops the launcher. In a private copy of the roots manifest,
    # ENV_HIST_242 names the MIRP 2.4.1 interpreter (preflight records the mismatch; a self-test does not enforce it),
    # so the first 2.4.2 export fails its identity check and every later unit stays unstarted.
    mismatched = json.loads(args.roots.read_text(encoding='utf-8'))
    mismatched['environments']['ENV_HIST_242'] = mismatched['environments']['ENV_HIST_241']
    mismatched_roots = work/'roots_identity_mismatch.json'
    mismatched_roots.write_text(json.dumps(mismatched), encoding='utf-8')
    stop_root = work/'run_identity_stop'
    stop_public = stop_root/'public'
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', mismatched_roots, '--selftest-sources',
                                                     work/'sources_one.json', '--selftest-root', stop_root], work)
    stop_rows = load_jsonl(stop_public/'cases.jsonl') if (stop_public/'cases.jsonl').is_file() else []
    stop_starts = load_jsonl(stop_public/'attempt_starts.jsonl') if (stop_public/'attempt_starts.jsonl').is_file() else []
    stop_summary, stop_record = read_or_empty(stop_public/'summary.json'), read_or_empty(stop_public/'run_record.json')
    stop_states = [(row['unit'], row['final_state'], row['reason_code']) for row in stop_rows]
    stopped_at = 'synthetic_A.z00.mirp242'
    stopped_row = next((row for row in stop_rows if row['unit'] == stopped_at), {})
    stopped_identity = ((stopped_row.get('stages') or {}).get('mirp_export', {}).get('record') or {}).get('identity') or {}
    check(process.returncode == 3 and [state[0] for state in stop_states] ==
          [unit['unit'] for unit in common.planned_units(['synthetic_A'])]
          and stop_states[:3] == [('synthetic_A.source', 'completed', None), ('synthetic_A.z00.mirp241', 'completed', None),
                                  (stopped_at, 'failed', 'mirp_export:identity_check_failed')]
          and all(state[1:] == ('unstarted', 'run_stopped_identity_mismatch') for state in stop_states[3:])
          and stopped_identity.get('identity_checks_pass') is False and stopped_identity.get('mirp_version') == '2.4.1'
          and [row['unit'] for row in stop_starts] == [state[0] for state in stop_states[:3]]
          and stop_summary.get('interrupted') is True and stop_record.get('interrupted') is True
          and (stop_summary.get('stop') or {}).get('reason') == 'run_stopped_identity_mismatch'
          and (stop_summary.get('stop') or {}).get('unit') == stopped_at
          and (stop_summary.get('final_states') or {}).get('unstarted') == 10,
          f'a worker identity mismatch stops the launcher (exit {process.returncode}); the 10 later units are kept as '
          'unstarted with the stop reason; summary.json and run_record.json record the stop')
    process = run_python(interpreters['ENV_TOOLS'], [HERE/'analysis'/'e6b_analysis.py', '--roots', args.roots,
                                                     '--selftest-root', stop_root], work)
    stop_analysis = read_or_empty(stop_public/'analysis'/'analysis.json')
    stop_table = (stop_public/'analysis'/'T-E6.2.md').read_text(encoding='utf-8') \
        if (stop_public/'analysis'/'T-E6.2.md').is_file() else ''
    if process.returncode:
        print(process.stderr[-3000:], flush=True)
    check(process.returncode == 0 and (stop_analysis.get('run_state') or {}).get('interrupted') is True
          and (stop_analysis.get('final_states') or {}).get('unstarted') == 10
          and (stop_analysis.get('negative_result') or {}).get('statement') is None
          and 'The run was interrupted (stopped on a worker identity mismatch)' in stop_table
          and not scan_public(stop_public),
          'analysis of the stopped run: the stop is reported, unstarted units are kept, the negative wording is withheld '
          'and the public outputs are labelled and path-free')

    def analyse_copy(root, *flags):
        process = run_python(interpreters['ENV_TOOLS'], [HERE/'analysis'/'e6b_analysis.py', '--roots', args.roots,
                                                         '--selftest-root', root, *flags], work)
        output = root/'public'/'analysis'/'analysis.json'
        partial = [path.name for path in (root/'public').iterdir() if '.partial-' in path.name]
        return process, (json.loads(output.read_text(encoding='utf-8')) if output.is_file() else None), partial

    def copy_records(root, names=('plan.json', 'run_metadata.json', 'cases.jsonl', 'attempt_starts.jsonl')):
        (root/'public').mkdir(parents=True)
        (root/'private').mkdir()
        for name in names:
            shutil.copy2(public/name, root/'public'/name)
        shutil.copy2(private_plan_path, root/'private'/'plan_private.json')

    interrupted = work/'run_interrupted'
    copy_records(interrupted, ('plan.json', 'run_metadata.json'))
    lines = (public/'cases.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    (interrupted/'public'/'cases.jsonl').write_text(''.join(lines[:-2]), encoding='utf-8')
    lines = (public/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    (interrupted/'public'/'attempt_starts.jsonl').write_text(''.join(lines[:-1]), encoding='utf-8')
    process, result, partial = analyse_copy(interrupted)
    check(process.returncode != 0 and result is None and not partial and '--launcher-terminated' in process.stdout+process.stderr,
          'a run without summary.json and run_record.json is refused without --launcher-terminated')
    process, result, partial = analyse_copy(interrupted, '--launcher-terminated')
    states = result['final_states_by_unit'] if result else {}
    last, before_last = plan['units'][-1]['unit'], plan['units'][-2]['unit']
    check(process.returncode == 0 and states[last]['state'] == 'unstarted' and states[before_last]['state'] == 'started_without_record'
          and result['run_state']['launcher_terminated_without_summary'] is True
          and 'The launcher ended without writing its summary' in
          (interrupted/'public'/'analysis'/'T-E6.2.md').read_text(encoding='utf-8'),
          'interrupted ledger (--launcher-terminated): started_without_record and unstarted units retained and reported')

    complete = work/'run_complete_copy'
    copy_records(complete, ('plan.json', 'run_metadata.json', 'cases.jsonl', 'attempt_starts.jsonl', 'summary.json',
                            'run_record.json'))
    process, result, partial = analyse_copy(complete, '--launcher-terminated')
    check(process.returncode != 0 and result is None and not partial,
          'refused: --launcher-terminated for a run with summary.json and run_record.json')
    process, result, partial = analyse_copy(complete, '--deviation-recorded')
    check(process.returncode != 0 and result is None and not partial,
          'refused: --deviation-recorded when the analysis code equals the plan')
    edited = work/'run_ledger_edited'
    copy_records(edited, ('plan.json', 'run_metadata.json', 'attempt_starts.jsonl', 'summary.json', 'run_record.json'))
    lines = (public/'cases.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    (edited/'public'/'cases.jsonl').write_text(''.join(lines[:20]+lines[21:]), encoding='utf-8', newline='')
    process, result, partial = analyse_copy(edited)
    check(process.returncode != 0 and result is None and not partial and 'cases_sha256_equals_summary' in process.stdout+process.stderr,
          'refused: a ledger whose SHA-256 differs from summary.json and run_record.json (one line removed)')

    changed_code = work/'run_analysis_code_changed'
    copy_records(changed_code, ('cases.jsonl', 'attempt_starts.jsonl'))
    plan_copy = json.loads((public/'plan.json').read_text(encoding='utf-8'))
    plan_copy['code_sha256'][common.ANALYSIS_CODE_FILES[0]] = '4'*64
    (changed_code/'public'/'plan.json').write_text(json.dumps(plan_copy), encoding='utf-8')
    (changed_code/'public'/'run_metadata.json').write_text(
        json.dumps(dict(metadata, plan_sha256=common.sha256_file(changed_code/'public'/'plan.json'))), encoding='utf-8')
    process, result, partial = analyse_copy(changed_code, '--launcher-terminated')
    check(process.returncode != 0 and result is None and not partial and '--deviation-recorded' in process.stdout+process.stderr,
          'refused: analysis code that differs from the SHA-256 in the plan, without --deviation-recorded')
    process, result, partial = analyse_copy(changed_code, '--launcher-terminated', '--deviation-recorded')
    check(process.returncode == 0 and result['analysis_code']['equal_to_run'] is False and result['deviation']['declared'] is True
          and 'deviation recorded in DEVIATIONS.md' in (changed_code/'public'/'analysis'/'T-E6.2.md').read_text(encoding='utf-8'),
          'with --deviation-recorded the changed analysis code runs and the deviation is reported')

    tampered_root = work/'run_tampered_vector'
    (tampered_root/'public').mkdir(parents=True)
    (tampered_root/'private'/'units').mkdir(parents=True)
    for name in ('plan.json', 'cases.jsonl', 'attempt_starts.jsonl'):
        shutil.copy2(public/name, tampered_root/'public'/name)
    copy_plan = json.loads(json.dumps(private_plan))
    original = Path(copy_plan['units'][unit_242]['unit_dir'])
    copied = tampered_root/'private'/'units'/original.name
    shutil.copytree(original, copied)
    copy_plan['units'][unit_242]['unit_dir'] = str(copied)
    vector = copied/'features.json'
    vector.write_bytes(vector.read_bytes().replace(b'"original_firstorder_Mean",', b'"original_firstorder_Mean", ', 1))
    copy_path = tampered_root/'private'/'plan_private.json'
    copy_path.write_text(json.dumps(copy_plan), encoding='utf-8')
    copy_metadata = dict(metadata, plan_private_sha256=common.sha256_file(copy_path))
    (tampered_root/'public'/'run_metadata.json').write_text(json.dumps(copy_metadata), encoding='utf-8')
    process, result, partial = analyse_copy(tampered_root, '--launcher-terminated')
    result = result or {}
    gate = result.get('gates', {}).get('control_2_4_2', {}).get('synthetic_A|z05', {})
    check(process.returncode == 0 and {'unit': unit_242, 'problem': 'vector_sha256_mismatch'} in
          result['inputs']['private_file_problems'] and gate.get('reasons') == ['features_unavailable'],
          'tampered feature vector: detected by hash and its control gate fails')
    copy_metadata['plan_sha256'] = '3'*64
    (tampered_root/'public'/'run_metadata.json').write_text(json.dumps(copy_metadata), encoding='utf-8')
    shutil.rmtree(tampered_root/'public'/'analysis')
    shutil.rmtree(tampered_root/'private'/'analysis_private')
    process, result, partial = analyse_copy(tampered_root, '--launcher-terminated')
    check(process.returncode != 0 and result is None and not (tampered_root/'public'/'analysis').exists() and not partial,
          'analysis refuses records inconsistent with their run metadata')

    print('\n== 7. hygiene', flush=True)
    caches_after = sorted(str(path) for path in ROOT.rglob('__pycache__'))
    check(caches_after == caches_before == [], 'no __pycache__ anywhere in the repository')
    written = [str(path) for tree in frozen for path, mtime in snapshot(tree).items() if mtime/1e9 >= started]
    check(not written, f'no file written in the frozen trees during the self-test ({written[:5]})')
    check(not (ROOT/'results'/'revision_2026_12'/common.EXPERIMENT).exists(), 'nothing written to results/revision_2026_12/E6b')
    code_problems = []
    for name in E6B_FILES:
        # The line that defines the path pattern necessarily contains what it detects.
        text = '\n'.join(line for line in (HERE/name).read_text(encoding='utf-8').splitlines()
                         if 'PATH_PATTERN = re.compile(' not in line)
        if not common.path_free(text):
            code_problems.append(f'{name}: absolute path')
        if PERSONAL.search(text):
            code_problems.append(f'{name}: e-mail address')
    check(not code_problems, f'E6b code: no absolute path or e-mail address {code_problems}')
    print(f'\nprivate self-test folder: {work.name}', flush=True)
    if FAILURES:
        print(f'SELFTEST FAILED: {len(FAILURES)} check(s)', flush=True)
        for message in FAILURES:
            print(f'  - {message}', flush=True)
        raise SystemExit(1)
    print('SELFTEST PASSED (E6b)', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', type=Path)
    parser.add_argument('--check-mirp-environment', type=Path)
    parser.add_argument('--environment')
    parser.add_argument('--expected-version')
    parser.add_argument('--check-pyradiomics-environment', type=Path)
    args = parser.parse_args()
    if args.check_mirp_environment is not None:
        check_mirp_environment(args.check_mirp_environment, args.environment, args.expected_version)
    elif args.check_pyradiomics_environment is not None:
        check_pyradiomics_environment(args.check_pyradiomics_environment)
    elif args.roots is not None:
        orchestrate(args)
        return
    else:
        raise SystemExit('Use --roots (self-test) or one of the environment checks.')
    raise SystemExit(1 if FAILURES else 0)


if __name__ == '__main__':
    main()
