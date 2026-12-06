"""Self-test of experiment E6b on synthetic images only; no study image is opened.

    python -I -B -X utf8 scripts/revision_2026_12/selftest_e6b.py --roots <REVPRIV/roots.json>

Run with ENV_TOOLS. It writes only into a new folder REVPRIV/selftest/e6b_<UTC time>/ and checks:
  1. shared definitions: obliquity cases, the unit plan (156 units, 144 exports and 300 subprocesses for
     12 sources), the identity declaration against the frozen script's text, the state rules, the
     lossless storage, the full label, the frozen hashes of the stored regression records, the code-file
     lists and their change detection, the bitwise array comparison, and the launcher's stop rules and
     ledger completion after a stop or an interruption;
 1c. attempts, on constructed records in this self-test's folder (no worker): attempt labels and folder names
     (E6b_technical_retry_<n>; public_technical_retry_<n> in a self-test; launcher and analysis agree), the
     field-by-field plan and private-plan comparisons, the process rules (which launcher, worker or unreadable
     process blocks a close-out or a retry of which attempt; this process tree excluded), close-out refusals
     (no attempt, a run record present, a running launcher or worker, an unreadable process, no process listing,
     an invalid reason, also one holding a backslash, an e-mail address or this host's name, plan hash, damaged
     or duplicated ledger lines) and its records (final states, stop reason launcher_terminated, ledgers
     unchanged, a last line cut short), partial ends that a close-out completes (a close-out cut short before its
     run record, a summary left unreadable, a complete launcher summary without its run record, which is kept;
     incomplete files retained under other names), technical-retry refusals (no first attempt; a first attempt
     not closed out, not interrupted, stopped by a stop rule, with a ledger line recording an identity mismatch
     or the stop of a stop rule whose summary a termination prevented, with no unit that the interruption left
     without an outcome, or whose ledgers or close-out records do not
     match; a worker file whose SHA-256 differs from the first attempt's plan; a first-attempt launcher that
     cannot be read; retry folders that hold a run, unexpected retry folders, a running worker, an invalid
     reason) and its numbering, the launcher run-path comparison (syntax trees, main() from its run_code
     statement on), and the analysis: closed-out records checked unit by unit, the plan identity on two plans,
     the reproducibility comparison (exact equality of every compared field, NaN positions, signed zero and
     feature names; state differences; every unit's status) and the attempts statement (every final state, the
     code files that differ, state differences, a retry that was itself interrupted);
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
     by a worker identity mismatch (later units unstarted), the analysis of that stopped run and a technical
     retry of it refused (a stop rule is not an infrastructure interruption), tampered
     plan, source or record hashes, timeouts, an interrupted ledger (refused without --launcher-terminated),
     a ledger that differs from its summary, a tampered feature vector, analysis code that differs from the
     plan (refused without --deviation-recorded) and misuse of both flags;
 6b. close-out and technical retry end to end on one synthetic source: a close-out refused while the launcher
     of the attempt runs; a host shutdown reproduced on the finished run's records (summary, run record and
     private execution record removed, ledgers cut after unit 7 with unit 8 in flight, run_metadata.json without
     an attempt label, as the study's first attempt has it); a technical retry refused before the close-out;
     close-out refusals and the close-out (states, stop reason, ledgers unchanged, the schema of a launcher end),
     refused a second time; e6b_analysis.py --attempt first on a copy of the closed-out attempt; then, as in the
     study, the first attempt's plan records the launcher of its code commit and another analysis script:
     --attempt first refused (analysis code differs from the plan of the analysed attempt); a technical retry
     refused (recorded under not_started/) when its plan differs from the first attempt's; the technical retry of
     the complete plan in public_technical_retry_1/private_technical_retry_1 with its records (only files the
     workers do not run differ; launcher run path identical), the first attempt unchanged; a second retry
     refused; e6b_analysis.py --attempt technical_retry_1 (analysis code checked against the retry's plan) with
     its reproducibility comparison, CSV and attempts statement; in process, every compared field filled and a
     changed export digest and feature value found exactly; analysis refusals (unknown or missing attempt, a
     first attempt whose summary differs from the one the retry recorded, code files that differ while
     DEVIATIONS.md is unchanged since the first attempt started);
  7. hygiene: no __pycache__ in the repository, no file written in the frozen trees, nothing written to
     results/revision_2026_12/E6b* or REVPRIV/E6b* (names, sizes and modification times compared before and
     after; contents never read), and no absolute path in the E6b code or public outputs. The launcher and
     the analysis are only ever started with --selftest-root, and the in-process close-out and retry checks
     only on folders of this self-test.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
import csv  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import platform  # noqa: E402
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


def selftest_only(arguments):
    """The E6b launcher and analysis are started only on a self-test root (never on the study's E6b folders)."""
    arguments = [str(value) for value in arguments]
    if arguments and Path(arguments[0]).name in ('run_e6b.py', 'e6b_analysis.py') and '--selftest-root' not in arguments:
        raise RuntimeError('The self-test starts the E6b launcher and analysis only with --selftest-root.')
    return arguments


def run_python(interpreter, arguments, cwd, timeout=3600):
    return subprocess.run([str(interpreter), '-I', '-B', '-X', 'utf8', *selftest_only(arguments)], cwd=str(cwd),
                          env=child_environment(), capture_output=True, text=True, encoding='utf-8', errors='replace',
                          timeout=timeout)


def study_e6b_snapshot(roots):
    """Names, sizes and modification times (never contents) of the study's E6b folders: results/revision_2026_12/E6b*
    and REVPRIV/E6b*."""
    folders = sorted([*(ROOT/'results'/'revision_2026_12').glob(f'{common.EXPERIMENT}*'),
                      *Path(roots['roots']['REVPRIV']).glob(f'{common.EXPERIMENT}*')])
    state = {}
    for folder in folders:
        state[str(folder)] = 'folder'
        for path in folder.rglob('*'):
            state[str(path)] = (path.stat().st_size, path.stat().st_mtime_ns) if path.is_file() else 'folder'
    return state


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


# ---------------------------------------------------------------- 1c. attempts: close-out and technical retry

def synthetic_attempt(root, launcher, ledger_units=5, failed_index=2, failed_reason='synthetic_failure'):
    """The records a host shutdown leaves of a launcher run: preflight, plan, private plan, run metadata, a ledger of
    the first ledger_units units and an attempt start for the next one (in flight, if any unit is left), no summary or
    run record. Constructed: no worker runs and no source file exists."""
    public, private = root/'public', root/'private'
    source_ids = ['s0', 's1']
    units = common.planned_units(source_ids)
    sources = [{'id': source, 'selection_rank': rank, 'collection': 'synthetic_selftest', 'modality': 'mr',
                'image_sha256': '0'*64, 'mask_sha256': '1'*64} for rank, source in enumerate(source_ids, start=1)]
    code = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    plan = {'schema': common.PLAN_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
            'label': common.LABEL, 'mode': 'selftest', 'sources': sources, 'code_sha256': code,
            'run_code_files': list(common.RUN_CODE_FILES), 'timeout_seconds_per_subprocess': 300, 'units': units}
    plan_sha256 = common.write_json(public/'plan.json', plan, public=True)
    private_units = {unit['unit']: {**unit, 'unit_dir': str(private/'units'/f"{unit['unit_index']:04d}_{unit['unit']}")}
                     for unit in units}
    private_sha256 = common.write_json(private/'plan_private.json', {
        'schema': common.PRIVATE_PLAN_SCHEMA, 'public_plan_path': str(public/'plan.json'),
        'public_plan_sha256': plan_sha256, 'code_sha256': code, 'interpreters': {}, 'units': private_units}, public=False)
    common.write_json(public/'preflight.json', {'label': common.LABEL, 'protocol_id': common.PROTOCOL_ID,
                                                'code_commit': '0'*40, 'passed': False, 'environments': {}}, public=True)
    common.write_json(public/'run_metadata.json', {
        'schema': 'radaccord-revision-e6b-run-metadata-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
        'mode': 'selftest', 'plan_sha256': plan_sha256, 'plan_private_sha256': private_sha256,
        'planned_units': len(units), 'started_utc': '2026-12-01T00:00:00+00:00', 'timeout_seconds_per_subprocess': 300,
        'attempt': 'first'}, public=True)
    window = {'finished_utc': '2026-12-01T00:01:00+00:00', 'power_before': {'ac_line': 'online'},
              'power_after': {'ac_line': 'online'}, 'stray_files_in_working_directory': 0, 'record': None}
    source_by_id = {source['id']: source for source in sources}
    lines = []
    for unit in units[:ledger_units]:
        failed = unit['unit_index'] == failed_index
        stages = {stage: dict(window, state='failed' if failed else 'completed',
                              reason_code=failed_reason if failed else None) for stage in unit['stages'][:1]}
        stages.update({stage: {'state': 'not_attempted', 'reason_code': 'export_unavailable'} if failed else
                       dict(window, state='completed', reason_code=None) for stage in unit['stages'][1:]})
        final = ('failed', f"{unit['stages'][0]}:{failed_reason}") if failed else ('completed', None)
        lines.append(json.dumps(launcher.unit_row(unit, source_by_id, *final, stages), sort_keys=True))
    (public/'cases.jsonl').write_text(''.join(line+'\n' for line in lines), encoding='utf-8', newline='\n')
    starts = [json.dumps({'unit': unit['unit'], 'unit_index': unit['unit_index'], 'label': common.LABEL,
                          'attempt_started_utc': '2026-12-01T00:00:01+00:00'}, sort_keys=True)
              for unit in units[:ledger_units+1]]
    (public/'attempt_starts.jsonl').write_text(''.join(line+'\n' for line in starts), encoding='utf-8', newline='\n')
    if ledger_units < len(units):
        in_flight = units[ledger_units]
        directory = Path(private_units[in_flight['unit']]['unit_dir'])
        directory.mkdir(parents=True)
        (directory/f"{in_flight['stages'][0]}.started.json").write_text(
            json.dumps({'unit': in_flight['unit'], 'pid': 1, 'started_utc': '2026-12-01T00:00:02+00:00'})+'\n',
            encoding='utf-8')
    return units


def launcher_end(root, launcher, units, stop_reason, finished=True):
    """What a launcher writes when it ends after an interruption (Ctrl+C) of a constructed attempt: the ledger lines of
    every planned unit without one (remaining_rows), then summary.json computed from the ledger file as main() does;
    with finished, also run_record.json. Constructed: no worker runs."""
    public = root/'public'
    rows = load_jsonl(public/'cases.jsonl')
    starts = load_jsonl(public/'attempt_starts.jsonl')
    source_by_id = {source: {'selection_rank': rank} for rank, source in enumerate(['s0', 's1'], start=1)}
    written, attempted = {row['unit'] for row in rows}, {row['unit'] for row in starts}
    with (public/'cases.jsonl').open('a', encoding='utf-8', newline='\n') as handle:
        for row in launcher.remaining_rows(units, written, attempted, None, source_by_id, stop_reason):
            launcher.emit(handle, row)
    rows = load_jsonl(public/'cases.jsonl')
    in_flight = next((unit['unit'] for unit in units if unit['unit'] in attempted - written), None)
    summary = {'schema': 'radaccord-revision-e6b-summary-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
               'reporting_label': common.REPORTING_LABEL, 'mode': 'selftest', 'attempt': 'first',
               'planned_units': len(units), 'retained_units': len(rows), 'ledger_units_unique': True,
               'final_states': {state: sum(row['final_state'] == state for row in rows) for state in common.STATES},
               'cases_sha256': common.sha256_file(public/'cases.jsonl'),
               'attempt_starts_sha256': common.sha256_file(public/'attempt_starts.jsonl'),
               'started_utc': '2026-12-01T00:00:00+00:00', 'finished_utc': '2026-12-01T00:02:00+00:00',
               'interrupted': True, 'stop': {'reason': stop_reason, 'unit': in_flight, 'stage': None, 'changed': [],
                                             'exception_type': 'KeyboardInterrupt'},
               'code_and_plan_unchanged_during_run': True, 'run_inputs_changed_after_last_stage': [],
               'stray_files_in_working_directories': 0}
    common.write_json(public/'summary.json', summary, public=True)
    if finished:
        metadata = json.loads((public/'run_metadata.json').read_text(encoding='utf-8'))
        common.write_json(public/'run_record.json', {
            'schema': 'radaccord-revision-run-record-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
            'mode': 'selftest', 'attempt': 'first', 'started': True, 'plan_sha256': metadata['plan_sha256'],
            'plan_private_sha256': metadata['plan_private_sha256'], 'final_states': summary['final_states'],
            'started_utc': summary['started_utc'], 'finished_utc': summary['finished_utc'], 'interrupted': True,
            'stop': summary['stop'], 'cases_sha256': summary['cases_sha256'],
            'attempt_starts_sha256': summary['attempt_starts_sha256']}, public=True)
    return summary


def part_attempt_rules(work, roots_path):
    print('\n== 1c. attempts: close-out and technical-retry rules (constructed records, no worker)', flush=True)
    import run_e6b as launcher
    sys.path.insert(0, str(HERE/'analysis'))
    import e6b_analysis as analysis
    roots = json.loads(Path(roots_path).read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    work.mkdir(parents=True)
    code_directory = common.CODE_DIRECTORY

    def guarded(root):
        """In-process close-outs and retries run only on folders of this self-test, never on the study folders."""
        if work.resolve() not in Path(root).resolve().parents:
            raise RuntimeError('The self-test closes out or retries only its own constructed attempts.')
        return Path(root).resolve()

    def refused(call, *needles):
        try:
            call()
        except SystemExit as error:
            return all(needle in str(error) for needle in needles)
        return False

    check(launcher.attempt_label('first') == 'first' and launcher.attempt_label('technical_retry_12') == 'technical_retry_12'
          and all(refused(lambda text=text: launcher.attempt_label(text), 'Unknown E6b attempt')
                  for text in ('technical_retry_0', 'technical_retry_01', 'retry_1', 'technical_retry_', 'second', None))
          and refused(lambda: analysis.attempt_label('technical_retry_01'), 'Unknown E6b attempt'),
          'attempt labels: first or technical_retry_<n> (n >= 1, no leading zero); anything else is refused')
    naming = work/'naming'
    check(launcher.attempt_folders(roots, 'first', naming) == (naming.resolve()/'public', naming.resolve()/'private')
          and launcher.attempt_folders(roots, 'technical_retry_2', naming) ==
          (naming.resolve()/'public_technical_retry_2', naming.resolve()/'private_technical_retry_2')
          and launcher.attempt_folders(roots, 'first') == (ROOT/'results'/'revision_2026_12'/'E6b', revpriv/'E6b')
          and launcher.attempt_folders(roots, 'technical_retry_1') ==
          (ROOT/'results'/'revision_2026_12'/'E6b_technical_retry_1', revpriv/'E6b_technical_retry_1')
          and all(analysis.attempt_folders(roots, label, naming.resolve()) == launcher.attempt_folders(roots, label, naming)
                  and analysis.attempt_folders(roots, label) == launcher.attempt_folders(roots, label)
                  for label in ('first', 'technical_retry_1', 'technical_retry_3')) and not naming.exists(),
          'attempt folders: results/revision_2026_12/E6b[_technical_retry_<n>] and REVPRIV/E6b[_technical_retry_<n>]; '
          'self-test <root>/public[_technical_retry_<n>] and private[_technical_retry_<n>]; launcher and analysis agree')
    check(set(launcher.WORKER_RUN_FILES) == set(common.RUN_CODE_FILES)-{f'{code_directory}/run_e6b.py'}
          and launcher.NOT_RUN_BY_WORKERS == (f'{code_directory}/analysis/e6b_analysis.py', f'{code_directory}/run_e6b.py'),
          'technical retry: every run code file except run_e6b.py must keep its SHA-256; run_e6b.py and the analysis '
          'script, which the workers do not run, may differ')

    code = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    base_plan = {'schema': common.PLAN_SCHEMA, 'mode': 'selftest', 'timeout_seconds_per_subprocess': 300,
                 'threshold_iqr_fraction': 0.1, 'units': common.planned_units(['s0']), 'code_sha256': dict(code),
                 'sources': [{'id': 's0', 'image_sha256': '0'*64}]}

    def plan_variant(change):
        plan = json.loads(json.dumps(base_plan))
        change(plan)
        return launcher.compare_plans(base_plan, plan)
    same = plan_variant(lambda plan: None)
    launcher_only = plan_variant(lambda plan: plan['code_sha256'].update({f'{code_directory}/run_e6b.py': '5'*64,
                                                                          f'{code_directory}/analysis/e6b_analysis.py': '6'*64}))
    worker = plan_variant(lambda plan: plan['code_sha256'].update({f'{code_directory}/e6b_common.py': '7'*64}))
    timeout = plan_variant(lambda plan: plan.update(timeout_seconds_per_subprocess=120.0))
    fewer = plan_variant(lambda plan: plan['units'].pop())
    added = plan_variant(lambda plan: plan.update(extra=1))
    ulp = plan_variant(lambda plan: plan.update(threshold_iqr_fraction=float(math.nextafter(0.1, 1.0))))
    check(same['equal'] and set(same['fields'].values()) == {'equal'}
          and launcher_only['equal'] and launcher_only['fields']['code_sha256'] == 'equal_except_files_not_run_by_workers'
          and launcher_only['code_sha256'][f'{code_directory}/run_e6b.py'] ==
          {'first_attempt': code[f'{code_directory}/run_e6b.py'], 'now': '5'*64, 'equal': False, 'run_by_workers': False}
          and not worker['equal'] and worker['fields_differing'] == ['code_sha256']
          and timeout['fields_differing'] == ['timeout_seconds_per_subprocess'] and fewer['fields_differing'] == ['units']
          and added['fields']['extra'] == 'absent_in_first_attempt' and not added['equal']
          and ulp['fields_differing'] == ['threshold_iqr_fraction'],
          'plan comparison, field by field: equal; only run_e6b.py and the analysis script differ (accepted); a worker '
          'file, the timeout, the units, an added field or a value one ulp away differ (refused)')
    first_private = {'schema': common.PRIVATE_PLAN_SCHEMA, 'public_plan_path': 'first', 'public_plan_sha256': 'a'*64,
                     'label_value': 1, 'pyradiomics_config': {'x': 1}, 'pyradiomics_config_sha256': 'b'*64,
                     'code_sha256': dict(code), 'interpreters': {'ENV_PYR': 'p'},
                     'units': {unit['unit']: {**unit, 'source_image': 'image', 'unit_dir': 'first/'+unit['unit']}
                               for unit in base_plan['units']}}

    def private_variant(change):
        plan = json.loads(json.dumps(first_private))
        change(plan)
        return launcher.compare_private_plans(first_private, plan)

    def moved(plan):
        plan.update(public_plan_path='retry', public_plan_sha256='c'*64)
        plan['code_sha256'][f'{code_directory}/run_e6b.py'] = '5'*64
        for unit in plan['units'].values():
            unit['unit_dir'] = 'retry/'+unit['unit']
    relocated = private_variant(moved)
    source = private_variant(lambda plan: plan['units']['s0.z05.mirp241'].update(source_image='other'))
    interpreter = private_variant(lambda plan: plan['interpreters'].update(ENV_PYR='q'))
    check(relocated['equal'] and not source['equal'] and source['fields_differing'] == ['units']
          and source['units_differing'] == ['s0.z05.mirp241'] and interpreter['fields_differing'] == ['interpreters'],
          'private plan comparison: its own folders, public plan and launcher hash may differ; a source path or an '
          'interpreter may not')

    # Process rules, on constructed process listings.
    terminated = work/'terminated'
    units = synthetic_attempt(terminated, launcher)
    root = guarded(terminated)
    python, script, roots_text = str(Path(sys.executable)), str(HERE/'run_e6b.py'), str(roots_path)

    def command(*parts):
        return ' '.join(f'"{part}"' if ' ' in str(part) else str(part) for part in parts)

    def listing(*commands):
        return lambda: [{'pid': 900001+index, 'parent': 1, 'command': text} for index, text in enumerate(commands)]
    own_root = command(python, '-I', '-B', '-X', 'utf8', script, '--roots', roots_text, '--selftest-sources',
                       root/'sources.json', '--selftest-root', root)
    commands = {
        'launcher, same root': own_root,
        'launcher, --selftest-root=': command(python, script, '--roots', roots_text, f'--selftest-root={root}'),
        'launcher, abbreviated option': command(python, script, '--roots', roots_text, '--selftest-ro', root),
        'launcher, relative root': command(python, script, '--roots', roots_text, '--selftest-root', 'relative_folder'),
        'launcher, other root': command(python, script, '--roots', roots_text, '--selftest-root', work/'other_root'),
        'launcher, study': command(python, script, '--roots', roots_text, '--technical-retry', 'reason'),
        'worker of the attempt': command(python, HERE/'e6b_mirp_worker.py', '--plan-private',
                                         root/'private'/'plan_private.json', '--unit', 'u'),
        'worker of retry 1': command(python, HERE/'e6b_mirp_worker.py', '--plan-private',
                                     root/'private_technical_retry_1'/'plan_private.json'),
        'E3 launcher': command(python, HERE/'run_e3.py', '--roots', roots_text),
        'E6b analysis': command(python, HERE/'analysis'/'e6b_analysis.py', '--roots', roots_text, '--selftest-root', root)}
    folders = list(launcher.attempt_folders(roots, 'first', root))
    blocks = {name: bool(launcher.blocking_processes(folders, root, lister=listing(text))) for name, text in commands.items()}
    check(blocks == {'launcher, same root': True, 'launcher, --selftest-root=': True, 'launcher, abbreviated option': True,
                     'launcher, relative root': True, 'launcher, other root': False, 'launcher, study': False,
                     'worker of the attempt': True, 'worker of retry 1': False, 'E3 launcher': False, 'E6b analysis': False},
          f'self-test attempt: E6b launchers that may write its root and workers naming its folders block; others do not {blocks}')
    study_folders = list(launcher.attempt_folders(roots, 'first'))
    study_blocks = {name: bool(launcher.blocking_processes(study_folders, None, lister=listing(commands[name])))
                    for name in ('launcher, study', 'launcher, same root', 'E3 launcher')}
    retry_folders = folders+list(launcher.attempt_folders(roots, 'technical_retry_1', root))
    check(study_blocks == {'launcher, study': True, 'launcher, same root': False, 'E3 launcher': False}
          and bool(launcher.blocking_processes(retry_folders, root, lister=listing(commands['worker of retry 1']))),
          f'study attempt: every study launcher blocks, a self-test launcher does not; a worker of a retry blocks once its '
          f'folders are checked {study_blocks}')
    own = os.getpid()
    unreadable = launcher.blocking_processes(folders, root, lister=lambda: [{'pid': 900001, 'parent': 1, 'command': None}])
    tree = launcher.blocking_processes(folders, root, lister=lambda: [
        {'pid': own, 'parent': 900010, 'command': own_root}, {'pid': 900010, 'parent': 900011, 'command': own_root},
        {'pid': 900012, 'parent': own, 'command': commands['worker of the attempt']},
        {'pid': 900011, 'parent': 1, 'command': command(python, HERE/'selftest_e6b.py', '--roots', roots_text)}])
    check(unreadable == [{'pid': 900001, 'script': 'command line not readable'}]
          and launcher.blocking_processes(folders, root, lister=lambda: None) is None and tree == [],
          'an unreadable command line blocks; an unavailable listing is reported (None); this process, its children and '
          'its interpreter redirector are excluded')

    # Close-out refusals and records.
    reason = 'Operator host shutdown (constructed self-test records); infrastructure failure unrelated to the units.'
    benign = listing(commands['E3 launcher'], commands['launcher, other root'], commands['launcher, study'],
                     commands['E6b analysis'])
    public, private = root/'public', root/'private'
    copies = {}
    for name in ('plan_changed', 'damaged_line', 'twice', 'cut_short', 'not_closed', 'partial_close_out',
                 'unreadable_summary', 'launcher_summary', 'launcher_summary_execution'):
        copies[name] = work/f'terminated_{name}'
        shutil.copytree(terminated, copies[name])
    ledgers = {name: ((public/name).read_bytes(), (public/name).stat().st_mtime_ns)
               for name in ('cases.jsonl', 'attempt_starts.jsonl')}

    def untouched():
        return not any((public/name).exists() for name in ('summary.json', 'run_record.json')) \
            and not (private/'execution_private.json').exists() and ledgers == {
                name: ((public/name).read_bytes(), (public/name).stat().st_mtime_ns) for name in ledgers}

    def close(folder, text=reason, lister=benign, label='first'):
        return launcher.close_out(roots, label, text, guarded(folder), lister=lister)

    def retry(folder, text=reason, lister=benign):
        return launcher.technical_retry_state(roots, text, guarded(folder), lister=lister)

    def accepted(call):
        """The result of a call expected to be accepted; None (the refusal printed) if it refuses."""
        try:
            return call()
        except SystemExit as error:
            print(f'     refused: {error}', flush=True)
            return None

    def rewrite(path, **changes):
        path.write_text(json.dumps(dict(json.loads(path.read_text(encoding='utf-8')), **changes)), encoding='utf-8')

    def bytes_or_none(path):
        return path.read_bytes() if path.is_file() else None

    def json_or_empty(path):
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    check(refused(lambda: close(work/'no_attempt'), 'no unit of it was started') and not (work/'no_attempt').exists()
          and refused(lambda: close(terminated, label='technical_retry_1'), 'no unit of it was started') and untouched(),
          'close-out refused: no attempt (no run metadata, plan or private plan); nothing written')
    check(all(refused(lambda text=text: close(terminated, text), 'Nothing was written')
              for text in ('', '   ', f'host shutdown, see {work/"notes.txt"}', 'x'*501, None)) and untouched(),
          'close-out refused: a reason that is empty, not path-free or longer than 500 characters')
    # A reason goes into public records (summary, run record, footnote, caption). The host name is read at run time and
    # never printed.
    host, reverse_solidus = platform.node(), '\N{REVERSE SOLIDUS}'
    typed = (f'Shutdown requested by WORKSTATION{reverse_solidus}operator (constructed)',
             'Shutdown requested by operator'+'@'+'example.org (constructed)',
             f'Shutdown of {host} requested by the operator (constructed)',
             f'Shutdown of {host.swapcase()} requested by the operator (constructed)')
    check(bool(host) and all(refused(lambda text=text: close(terminated, text), 'no backslash, e-mail address or host name')
                             for text in typed) and untouched(),
          'close-out refused: a reason holding a backslash, an e-mail address or the name of this host (in any case; '
          'read at run time, not printed); nothing written')
    check(refused(lambda: close(terminated, lister=listing(own_root)), 'may still be running', 'run_e6b.py')
          and refused(lambda: close(terminated, lister=listing(commands['worker of the attempt'])), 'e6b_mirp_worker.py')
          and refused(lambda: close(terminated, lister=lambda: [{'pid': 900001, 'parent': 1, 'command': None}]),
                      'command line not readable')
          and refused(lambda: close(terminated, lister=lambda: None), 'process listing is unavailable') and untouched(),
          'close-out refused while a launcher or worker of the attempt may run, a Python process cannot be inspected or '
          'the process listing is unavailable; nothing written, ledgers unchanged')
    changed_plan = copies['plan_changed']/'public'/'plan.json'
    changed_plan.write_bytes(changed_plan.read_bytes()+b'\n')
    lines = (public/'cases.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    (copies['damaged_line']/'public'/'cases.jsonl').write_text(''.join([lines[0], lines[1][:25]+'\n', *lines[2:]]),
                                                               encoding='utf-8', newline='')
    (copies['twice']/'public'/'cases.jsonl').write_text(''.join(lines+lines[:1]), encoding='utf-8', newline='')
    (copies['cut_short']/'public'/'cases.jsonl').write_text(''.join(lines[:-1])+lines[-1][:40], encoding='utf-8', newline='')
    check(refused(lambda: close(copies['plan_changed']), 'differs from the SHA-256 recorded in run_metadata.json')
          and refused(lambda: close(copies['damaged_line']), 'a line other than the last does not parse')
          and refused(lambda: close(copies['twice']), 'a unit twice')
          and not any((copies[name]/'public'/'summary.json').exists() for name in ('plan_changed', 'damaged_line', 'twice')),
          'close-out refused: a plan file whose SHA-256 differs from run_metadata.json, a damaged ledger line other than '
          'the last, a unit twice in a ledger; nothing written')
    summary, record = close(terminated)
    disk_summary = json.loads((public/'summary.json').read_text(encoding='utf-8'))
    disk_record = json.loads((public/'run_record.json').read_text(encoding='utf-8'))
    execution = json.loads((private/'execution_private.json').read_text(encoding='utf-8'))
    expected = {'completed': 4, 'failed': 1, 'timeout': 0, 'started_without_record': 1, 'unstarted': len(units)-6,
                'not_attempted': 0, 'not_constructible': 0}
    without = disk_summary.get('units_without_ledger_line') or []
    check(disk_summary.get('final_states') == expected == disk_record.get('final_states')
          and [entry['unit'] for entry in without] == [unit['unit'] for unit in units[5:]]
          and (without[0]['final_state'], without[0]['reason_code']) == ('started_without_record', 'no_ledger_record')
          and all((entry['final_state'], entry['reason_code']) == ('unstarted', 'not_reached') for entry in without[1:])
          and disk_summary.get('retained_units') == 5 and disk_summary.get('planned_units') == len(units)
          and list(disk_summary.get('final_states_by_unit') or {}) == sorted(unit['unit'] for unit in units)
          and all(disk_summary['final_states_by_unit'][unit['unit']] == {
              'final_state': 'failed' if unit['unit_index'] == 2 else 'completed' if unit['unit_index'] < 5 else
              'started_without_record' if unit['unit_index'] == 5 else 'unstarted',
              'reason_code': f"{unit['stages'][0]}:synthetic_failure" if unit['unit_index'] == 2 else
              None if unit['unit_index'] < 5 else 'no_ledger_record' if unit['unit_index'] == 5 else 'not_reached',
              'recorded_by': 'ledger' if unit['unit_index'] < 5 else 'attempt_start_without_ledger_line'
              if unit['unit_index'] == 5 else 'never_started'} for unit in units),
          'close-out states: ledger units keep their state, the unit with an attempt start but no ledger line is '
          'started_without_record, every other unit unstarted')
    check(disk_summary.get('stop') == {'reason': 'launcher_terminated', 'unit': units[5]['unit'], 'stage': None,
                                       'changed': [], 'exception_type': None} == disk_record.get('stop')
          and disk_summary.get('interrupted') is True and disk_record.get('interrupted') is True
          and disk_summary.get('closed_out') is True and disk_record.get('closed_out') is True
          and disk_summary.get('close_out_reason') == reason == disk_record.get('close_out_reason')
          and bool(disk_summary.get('close_out_utc')) and disk_summary.get('close_out_utc') == disk_record.get('close_out_utc')
          and disk_summary.get('finished_utc') is None and disk_summary.get('attempt') == 'first'
          and 'ran no unit' in disk_record.get('close_out_statement', '') and disk_record.get('started') is True
          and disk_record.get('summary_written_by') == 'close-out'
          and disk_record.get('execution_record_written_by') == 'close-out'
          and disk_summary.get('incomplete_files_retained') == {'public': {}, 'private': {}}
          == disk_record.get('incomplete_files_retained')
          and not [path.name for folder in (public, private) for path in folder.iterdir()
                   if path.name.endswith(launcher.TEMPORARY_SUFFIX)],
          'close-out records: stop reason launcher_terminated, interrupted, closed_out, close-out time and reason, '
          'statement that it ran no unit and changed no ledger; summary and private execution record written by the '
          'close-out, nothing retained, no temporary file left')
    check(untouched() is False and ledgers == {name: ((public/name).read_bytes(), (public/name).stat().st_mtime_ns)
                                               for name in ledgers}
          and disk_summary.get('cases_sha256') == common.sha256_file(public/'cases.jsonl') == disk_record.get('cases_sha256')
          and disk_summary.get('attempt_starts_sha256') == common.sha256_file(public/'attempt_starts.jsonl')
          == disk_record.get('attempt_starts_sha256') and disk_record.get('ledgers_unchanged_by_close_out') is True
          and disk_record.get('summary_sha256') == common.sha256_file(public/'summary.json'),
          'close-out leaves cases.jsonl and attempt_starts.jsonl unchanged (bytes and modification time) and records '
          'their SHA-256')
    check(re.fullmatch(r'[0-9a-f]{40}', disk_record.get('code_commit_at_close_out') or '') is not None
          and disk_record.get('code_commit') == '0'*40 and disk_record.get('code_sha256_at_close_out') == code
          and disk_record.get('run_code_files_differing_from_plan_at_close_out') == []
          and disk_record.get('public_outputs_path_free') is True
          and all(common.path_free(path.read_text(encoding='utf-8')) for path in public.rglob('*') if path.is_file())
          and execution.get('closed_out') is True and execution.get('attempt') == 'first'
          and [entry['unit'] for entry in execution.get('units', [])] == [units[5]['unit']]
          and (execution['units'][0]['stages'][units[5]['stages'][0]]['started'] or {}).get('pid') == 1,
          'close-out run record: code commit and code SHA-256 at close-out, the run code unchanged against the plan, '
          'path-free; private execution record rebuilt from the unit folders (stage start of the unit in flight)')
    check(refused(lambda: close(terminated), 'already has its run record'),
          'close-out refused once run_record.json exists')
    cut = close(copies['cut_short'])[0]
    cut_rows, cut_damaged = analysis.load_ledger(copies['cut_short']/'public'/'cases.jsonl')
    check(cut['damaged_last_ledger_lines'] == {'cases.jsonl': 1, 'attempt_starts.jsonl': 0}
          and cut['final_states']['completed'] == 3 and cut['final_states']['started_without_record'] == 2
          and cut['retained_units'] == 4 and (len(cut_rows), cut_damaged) == (4, 1)
          and refused(lambda: analysis.load_ledger(copies['damaged_line']/'public'/'cases.jsonl'), 'other than the last'),
          'a last ledger line cut short by the termination is not used and is counted (close-out and analysis alike); '
          'its unit is started_without_record')

    # Partial ends: a summary.json without run_record.json never blocks an attempt; a close-out completes it.
    partial = copies['partial_close_out']
    temporary = 'run_record.json'+launcher.TEMPORARY_SUFFIX
    write_complete = launcher.write_complete

    def cut_off_write(path, value, public):
        """A close-out cut short while it writes run_record.json (a second shutdown, a failed write)."""
        if Path(path).name == 'run_record.json':
            Path(path).with_name(temporary).write_text('{"schema": "radaccord-revision-run-rec', encoding='utf-8')
            raise OSError('synthetic failure while writing run_record.json')
        return write_complete(path, value, public=public)
    launcher.write_complete = cut_off_write
    try:
        close(partial)
        cut_off = False
    except OSError:
        cut_off = True
    finally:
        launcher.write_complete = write_complete
    left_summary = bytes_or_none(partial/'public'/'summary.json')
    left_execution = bytes_or_none(partial/'private'/'execution_private.json')
    check(cut_off and left_summary is not None and left_execution is not None
          and not (partial/'public'/'run_record.json').exists() and (partial/'public'/temporary).is_file()
          and refused(lambda: retry(partial), 'close it out first')
          and refused(lambda: analysis.Run(partial/'public', partial/'private'), 'summary.json or run_record.json is missing'),
          'a close-out cut short while writing its run record leaves summary.json, the private execution record and a '
          'temporary file but no run_record.json; the retry and the analysis refuse the attempt until it is closed out')
    completed = accepted(lambda: close(partial)) or ({}, {})
    retained = completed[1].get('incomplete_files_retained') or {}
    renamed = {**{name: partial/'public'/new for name, new in (retained.get('public') or {}).items()},
               **{name: partial/'private'/new for name, new in (retained.get('private') or {}).items()}}
    check(set(retained.get('public') or {}) == {'summary.json', temporary}
          and set(retained.get('private') or {}) == {'execution_private.json'}
          and bytes_or_none(renamed.get('summary.json', partial/'missing')) == left_summary
          and bytes_or_none(renamed.get('execution_private.json', partial/'missing')) == left_execution
          and all('_incomplete_retained_' in path.name for path in renamed.values())
          and not [path.name for folder in ('public', 'private') for path in (partial/folder).iterdir()
                   if path.name.endswith(launcher.TEMPORARY_SUFFIX)]
          and completed[0].get('incomplete_files_retained') == retained and completed[0].get('final_states') == expected
          and completed[1].get('summary_written_by') == 'close-out'
          and 'renamed, never deleted' in completed[1].get('close_out_statement', '')
          and (accepted(lambda: retry(partial)) or {}).get('number') == 1
          and accepted(lambda: analysis.Run(partial/'public', partial/'private')) is not None,
          'a second close-out completes it: the incomplete summary, private execution record and temporary file are '
          'renamed (retained, bytes unchanged, listed in incomplete_files_retained) and the records are written from the '
          'ledgers; the retry and the analysis then accept the attempt')
    unreadable = copies['unreadable_summary']
    cut_summary = b'{"schema": "radaccord-revision-e6b-summary-1", "experiment": "E6'
    (unreadable/'public'/'summary.json').write_bytes(cut_summary)
    unread = accepted(lambda: close(unreadable)) or ({}, {})
    retained = unread[1].get('incomplete_files_retained') or {}
    check(set(retained.get('public') or {}) == {'summary.json'} and retained.get('private') == {}
          and bytes_or_none(unreadable/'public'/(retained.get('public') or {}).get('summary.json', 'missing')) == cut_summary
          and unread[1].get('summary_written_by') == 'close-out' and unread[0].get('final_states') == expected
          and (accepted(lambda: retry(unreadable)) or {}).get('number') == 1
          and accepted(lambda: analysis.Run(unreadable/'public', unreadable/'private')) is not None,
          'a summary.json the launcher left unreadable is renamed (retained, bytes unchanged) and the close-out is made '
          'from the ledgers; the retry and the analysis then accept the attempt')
    kept_root, kept_execution = copies['launcher_summary'], copies['launcher_summary_execution']
    written = launcher_end(kept_root, launcher, units, launcher.STOP_INTERRUPTED, finished=False)
    summary_bytes = bytes_or_none(kept_root/'public'/'summary.json')
    kept_records = accepted(lambda: close(kept_root)) or ({}, {})
    earlier_kept = ((accepted(lambda: retry(kept_root)) or {}).get('earlier_attempts') or [{}])[0]
    kept_run = accepted(lambda: analysis.Run(kept_root/'public', kept_root/'private'))
    check(bytes_or_none(kept_root/'public'/'summary.json') == summary_bytes and kept_records[0] == written
          and kept_records[1].get('summary_written_by') == 'launcher'
          and kept_records[1].get('execution_record_written_by') == 'close-out'
          and kept_records[1].get('summary_sha256') == common.sha256_file(kept_root/'public'/'summary.json')
          and kept_records[1].get('closed_out') is True and kept_records[1].get('interrupted') is True
          and kept_records[1].get('stop') == written['stop'] and kept_records[1].get('final_states') == written['final_states']
          and kept_records[1].get('incomplete_files_retained') == {'public': {}, 'private': {}}
          and 'The launcher had written summary.json' in kept_records[1].get('close_out_statement', '')
          and json_or_empty(kept_root/'private'/'execution_private.json').get('closed_out') is True
          and earlier_kept.get('summary_written_by') == 'launcher' and earlier_kept.get('closed_out') is True
          and earlier_kept.get('stop_reason') == 'launcher_interrupted'
          and earlier_kept.get('units_left_without_outcome_by_the_interruption') == len(units)-5
          and kept_run is not None and kept_run.run_state.get('summary_written_by') == 'launcher'
          and kept_run.checks.get('closed_out_run_record_of_the_launcher_summary') is True,
          'a complete launcher summary without its run record (an interrupted launcher ended before run_record.json) is '
          'kept unchanged; the close-out writes only run_record.json (summary_written_by launcher, with its stop, '
          'interruption and final states) and the private execution record; the retry and the analysis accept it')
    launcher_end(kept_execution, launcher, units, launcher.STOP_EXCEPTION, finished=False)
    common.write_json(kept_execution/'private'/'execution_private.json',
                      {'schema': 'radaccord-revision-execution-private-1', 'attempt': 'first', 'units': []}, public=False)
    execution_bytes = bytes_or_none(kept_execution/'private'/'execution_private.json')
    with_execution = (accepted(lambda: close(kept_execution)) or ({}, {}))[1]
    check(with_execution.get('summary_written_by') == 'launcher'
          and with_execution.get('execution_record_written_by') == 'launcher'
          and bytes_or_none(kept_execution/'private'/'execution_private.json') == execution_bytes
          and (with_execution.get('stop') or {}).get('reason') == 'launcher_exception'
          and (accepted(lambda: retry(kept_execution)) or {}).get('number') == 1,
          'with a readable private execution record of the launcher, the close-out writes only run_record.json; an '
          'attempt stopped by a launcher exception is retried')

    # Technical-retry refusals and numbering.
    check(refused(lambda: retry(work/'retry_none'), 'There is no first E6b attempt') and not (work/'retry_none').exists(),
          'technical retry refused: no first attempt')
    check(refused(lambda: retry(copies['not_closed']), 'has no summary.json and run_record.json', 'close it out first')
          and not (copies['not_closed']/'public_technical_retry_1').exists(),
          'technical retry refused: first attempt without summary.json and run_record.json (terminated, not closed out)')
    state = retry(terminated)
    check(state['number'] == 1 and state['attempt'] == 'technical_retry_1'
          and (state['public'], state['private']) == (root/'public_technical_retry_1', root/'private_technical_retry_1')
          and not state['public'].exists() and not state['private'].exists()
          and state['earlier_attempts'][0]['closed_out'] is True
          and state['earlier_attempts'][0]['stop_reason'] == 'launcher_terminated'
          and state['earlier_attempts'][0]['summary_written_by'] == 'close-out'
          and state['earlier_attempts'][0]['units_left_without_outcome_by_the_interruption'] == len(units)-5
          and state['first_plan_sha256'] == common.sha256_file(public/'plan.json')
          and state['earlier_attempts'][0]['summary_sha256'] == common.sha256_file(public/'summary.json')
          and state['first_attempt_code_commit'] == '0'*40
          and state['launcher_run_path']['launcher_run_path_identical_to_first_attempt'] is True
          and state['launcher_run_path']['first_attempt_launcher_read_from'].startswith('this file'),
          'technical retry accepted after a closed-out first attempt: n = 1, folders public_technical_retry_1 and '
          'private_technical_retry_1, the units the interruption left without an outcome counted, the launcher '
          "byte-identical to the first attempt's (nothing written by the checks)")
    check(refused(lambda: retry(terminated, ''), 'technical-retry reason') and
          refused(lambda: retry(terminated, f'see {work/"notes.txt"}'), 'path-free')
          and all(refused(lambda text=text: retry(terminated, text), 'no backslash, e-mail address or host name')
                  for text in typed)
          and refused(lambda: retry(terminated, lister=listing(commands['worker of the attempt'])), 'may still be running')
          and refused(lambda: retry(terminated, lister=lambda: None), 'process listing unavailable'),
          "technical retry refused: invalid reason (also one with a backslash, an e-mail address or this host's name), "
          'a worker of the first attempt running, no process listing')

    def constructed(name, stop=None, **options):
        """A constructed attempt; with stop, also the records its launcher writes when it ends on that stop."""
        folder = work/name
        made = synthetic_attempt(folder, launcher, **options)
        if stop is not None:
            launcher_end(folder, launcher, made, stop)
        return folder
    stopped_identity = constructed('stopped_identity_mismatch', launcher.STOP_IDENTITY)
    stopped_inputs = constructed('stopped_inputs_changed', launcher.STOP_INPUTS)
    operator = constructed('interrupted_by_operator', launcher.STOP_INTERRUPTED)
    interrupted_all = constructed('interrupted_after_every_unit', launcher.STOP_INTERRUPTED, ledger_units=len(units))
    closed_all = constructed('closed_after_every_unit', ledger_units=len(units))
    identity_failed = constructed('closed_identity_check_failed', failed_reason='identity_check_failed')
    # A changed run code file stopped the run (Section 1.4) and the launcher was terminated while it wrote the ledger
    # lines of the units left (remaining_rows): two of them reached the ledger, the summary was never written.
    rule_cut_short = constructed('closed_stop_rule_cut_short')
    rule_rows, rule_starts = (load_jsonl(rule_cut_short/'public'/name) for name in ('cases.jsonl', 'attempt_starts.jsonl'))
    with (rule_cut_short/'public'/'cases.jsonl').open('a', encoding='utf-8', newline='\n') as handle:
        for row in launcher.remaining_rows(units, {row['unit'] for row in rule_rows}, {row['unit'] for row in rule_starts},
                                           None, {'s0': {'selection_rank': 1}, 's1': {'selection_rank': 2}},
                                           launcher.STOP_INPUTS)[:2]:
            launcher.emit(handle, row)
    for folder in (closed_all, identity_failed, rule_cut_short):
        close(folder)
    ledger_changed, disagreeing = work/'closed_ledger_changed', work/'closed_disagreeing'
    for folder in (ledger_changed, disagreeing):
        shutil.copytree(terminated, folder)
    with (ledger_changed/'public'/'attempt_starts.jsonl').open('a', encoding='utf-8', newline='\n') as handle:
        handle.write('\n')
    rewrite(disagreeing/'public'/'run_record.json', closed_out=False)
    by_operator = ((accepted(lambda: retry(operator)) or {}).get('earlier_attempts') or [{}])[0]
    check(refused(lambda: retry(stopped_identity), "stop reason 'run_stopped_identity_mismatch'", 'Section 1.2')
          and refused(lambda: retry(stopped_inputs), "stop reason 'run_stopped_run_inputs_changed'", 'Section 1.4')
          and refused(lambda: retry(identity_failed), 'records a worker identity mismatch')
          and refused(lambda: retry(rule_cut_short), '2 ledger line(s) of the E6b attempt first record the stop of a stop '
                      'rule', 'CLARIFICATIONS.md E6b item 10')
          and refused(lambda: retry(closed_all), 'has an outcome of its own in the ledger', 'nothing to retry')
          and refused(lambda: retry(interrupted_all), 'has an outcome of its own in the ledger')
          and refused(lambda: retry(ledger_changed), 'The ledgers of the E6b attempt first differ from the SHA-256')
          and refused(lambda: retry(disagreeing), 'disagree on its close-out')
          and by_operator.get('stop_reason') == 'launcher_interrupted' and by_operator.get('closed_out') is False
          and by_operator.get('summary_written_by') == 'launcher'
          and by_operator.get('units_left_without_outcome_by_the_interruption') == len(units)-5,
          'technical retry refused after a stop rule (a worker identity mismatch, Section 1.2; a changed run code or plan '
          'file, Section 1.4), after a ledger line recording an identity mismatch, after ledger lines recording the stop '
          'of a stop rule whose summary a termination prevented (closed out), when the interruption left every unit '
          'with an outcome of its own (closed out, or ended by the launcher), when a ledger differs from the SHA-256 in '
          'its summary and run record, or when they disagree on the close-out; accepted after an operator interruption '
          'whose launcher wrote its records')
    variants = {}
    for name in ('complete', 'worker_changed', 'launcher_at_commit', 'launcher_unreadable', 'launcher_no_commit',
                 'retry_held', 'retry_interrupted', 'retry_complete', 'retry_not_started', 'retry_unexpected',
                 'retry_noncanonical'):
        variants[name] = work/f'closed_{name}'
        shutil.copytree(terminated, variants[name])
    for name in ('summary.json', 'run_record.json'):
        rewrite(variants['complete']/'public'/name, interrupted=False)

    def change_code(folder, relative, value='0'*64):
        plan_path = folder/'public'/'plan.json'
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
        plan['code_sha256'][relative] = value
        plan_path.write_text(json.dumps(plan), encoding='utf-8')
        for name in ('run_metadata.json', 'run_record.json'):
            rewrite(folder/'public'/name, plan_sha256=common.sha256_file(plan_path))
    launcher_relative, analysis_relative = launcher.LAUNCHER_FILE, f'{code_directory}/analysis/e6b_analysis.py'
    head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True,
                          check=True).stdout.strip()
    head_sha256 = common.sha256_bytes(subprocess.run(['git', '-C', str(ROOT), 'show', f'HEAD:{launcher_relative}'],
                                                     capture_output=True, check=True).stdout)
    from_git = head_sha256 != common.sha256_file(ROOT/launcher_relative)
    change_code(variants['worker_changed'], f'{code_directory}/e6b_mirp_worker.py')
    change_code(variants['launcher_at_commit'], launcher_relative, head_sha256)
    rewrite(variants['launcher_at_commit']/'public'/'preflight.json', code_commit=head)
    change_code(variants['launcher_unreadable'], launcher_relative)
    change_code(variants['launcher_no_commit'], launcher_relative)
    rewrite(variants['launcher_no_commit']/'public'/'preflight.json', code_commit=None)
    at_commit = accepted(lambda: retry(variants['launcher_at_commit'])) or {}
    run_path = at_commit.get('launcher_run_path') or {}
    check(refused(lambda: retry(variants['complete']), 'was not interrupted', 'nothing to retry')
          and refused(lambda: retry(variants['worker_changed']), 'e6b_mirp_worker.py', 'byte-identical worker code')
          and at_commit.get('number') == 1 and at_commit.get('first_attempt_code_commit') == head
          and run_path.get('launcher_run_path_identical_to_first_attempt') is True
          and run_path.get('first_attempt_launcher_sha256') == head_sha256
          and run_path.get('first_attempt_launcher_read_from') == (
              f'code commit {head} of the first attempt' if from_git else "this file (byte-identical to the first attempt's)")
          and refused(lambda: retry(variants['launcher_unreadable']), 'cannot be compared', 'git cannot show')
          and refused(lambda: retry(variants['launcher_no_commit']), 'cannot be compared', 'records no code commit'),
          'technical retry refused: first attempt complete (not interrupted); a worker file whose SHA-256 differs from '
          "the first attempt's plan.json; a first-attempt launcher that cannot be read (no file with its plan's SHA-256 "
          'at the code commit of its preflight.json, or no code commit). Accepted when the first attempt ran the '
          'launcher of the code commit in its preflight.json, whose run path this launcher keeps (read from '
          + ('git' if from_git else 'this file, byte-identical') + ')')

    # The launcher run path (Section 1.5 item 2), on edited copies of this launcher's text (nothing written).
    text = (HERE/'run_e6b.py').read_text(encoding='utf-8')

    def edited(old, new):
        return text.replace(old, new) if text.count(old) == 1 else None
    run_code_line = '    run_code = {relative: code_sha256[relative] for relative in common.RUN_CODE_FILES}\n'
    edits = {'unchanged': text,
             'constant': edited('REASON_MAX_CHARACTERS = 500\n', 'REASON_MAX_CHARACTERS = 501\n'),
             'function': edited('def child_environment():\n', 'def child_environment():\n    pass\n'),
             'run path of main': edited(run_code_line, run_code_line+'    run_code = dict(run_code)\n'),
             'main before its run path': edited('    parser = argparse.ArgumentParser()\n',
                                                '    parser = argparse.ArgumentParser()\n    parser.prog = parser.prog\n'),
             'attempt entry': edited("'mode': plan['mode'], 'attempt': base_record['attempt'],",
                                     "'mode': plan['mode'], 'attempt': 'changed',"),
             'added function': text+'\n\ndef added_helper():\n    return None\n',
             'renamed function': edited('def power_reading():\n', 'def power_reading_renamed():\n')}
    found = {name: None if value is None else launcher.launcher_run_path_differences(text, value)
             for name, value in edits.items()}
    check({name: None if value is None else (value['differing'], value['functions_changed_outside_the_run_path'],
                                             value['definitions_added']) for name, value in found.items()} == {
        'unchanged': ([], [], []), 'constant': (['REASON_MAX_CHARACTERS'], [], []),
        'function': (['child_environment'], [], []),
        'run path of main': (['main (from its run_code statement to the end)'], ['main'], []),
        'main before its run path': ([], ['main'], []), 'attempt entry': ([], ['main'], []),
        'added function': ([], [], ['added_helper']),
        'renamed function': (['power_reading'], [], ['power_reading_renamed'])},
          'launcher run path (syntax trees): a changed constant or function, a statement of main() from its run_code '
          'statement on, or a function removed differs; main() changed before its run path, a changed attempt entry or '
          'an added function does not')
    held = variants['retry_held']
    (held/'public_technical_retry_1').mkdir()
    shutil.copy2(held/'public'/'plan.json', held/'public_technical_retry_1'/'plan.json')
    for name, interrupted in (('retry_interrupted', True), ('retry_complete', False)):
        folder = variants[name]
        shutil.copytree(folder/'public', folder/'public_technical_retry_1')
        shutil.copytree(folder/'private', folder/'private_technical_retry_1')
        for record_name in ('summary.json', 'run_record.json'):
            rewrite(folder/'public_technical_retry_1'/record_name, interrupted=interrupted)
    (variants['retry_not_started']/'public_technical_retry_1'/'not_started'/'20261205T000000000000Z').mkdir(parents=True)
    (variants['retry_unexpected']/'private_technical_retry_3').mkdir()
    (variants['retry_noncanonical']/'public_technical_retry_01').mkdir()
    check(refused(lambda: retry(held), 'technical_retry_1 hold a run without run_metadata.json')
          and retry(variants['retry_interrupted'])['attempt'] == 'technical_retry_2'
          and refused(lambda: retry(variants['retry_complete']), 'technical_retry_1 was not interrupted')
          and retry(variants['retry_not_started'])['attempt'] == 'technical_retry_1'
          and refused(lambda: retry(variants['retry_unexpected']), 'Unexpected E6b technical-retry folders')
          and refused(lambda: retry(variants['retry_noncanonical']), 'Unexpected E6b technical-retry folders')
          and not (variants['retry_interrupted']/'public_technical_retry_2').exists(),
          'retry folders: refused when they hold a run (incomplete, or complete and not interrupted) or are unexpected; '
          'numbered 2 after an interrupted retry 1; a refused launch under not_started/ blocks nothing')

    # Analysis: closed-out records, plan identity, reproducibility comparison and attempts statement.
    from types import SimpleNamespace
    closed_run = accepted(lambda: analysis.Run(public, private))
    tampered = work/'closed_by_unit_tampered'
    shutil.copytree(terminated, tampered)
    tampered_summary = json_or_empty(tampered/'public'/'summary.json')
    tampered_summary['final_states_by_unit'][units[3]['unit']]['reason_code'] = 'mirp_export:synthetic_failure'
    (tampered/'public'/'summary.json').write_text(json.dumps(tampered_summary), encoding='utf-8')
    check(closed_run is not None and all(closed_run.checks.values()) and closed_run.run_state['closed_out'] is True
          and closed_run.run_state['summary_written_by'] == 'close-out'
          and closed_run.run_state['close_out_reason'] == reason
          and refused(lambda: analysis.Run(tampered/'public', tampered/'private'), 'closed_out_final_states_equal_ledgers'),
          'analysis: the closed-out attempt is accepted with its close-out; a close-out summary whose state or reason code '
          'of one unit differs from the ledgers is refused although every count is right')

    def identity_variant(change_plan=None, change_private=None):
        first = SimpleNamespace(plan=json.loads(json.dumps(base_plan)), private_plan=json.loads(json.dumps(first_private)))
        run = SimpleNamespace(plan=json.loads(json.dumps(base_plan)), private_plan=json.loads(json.dumps(first_private)))
        for change, value in ((change_plan, run.plan), (change_private, run.private_plan)):
            if change is not None:
                change(value)
        return analysis.plan_identity(first, run)
    allowed = identity_variant(lambda plan: plan['code_sha256'].update({launcher_relative: '5'*64,
                                                                        analysis_relative: '6'*64}), moved)
    check(allowed == {'plan_fields_differing': [], 'code_files_differing': sorted([analysis_relative, launcher_relative]),
                      'worker_code_files_differing': [], 'private_plan_fields_differing': []}
          and identity_variant(lambda plan: plan['code_sha256'].update({f'{code_directory}/e6b_common.py': '7'*64}))[
              'worker_code_files_differing'] == [f'{code_directory}/e6b_common.py']
          and identity_variant(lambda plan: plan.update(timeout_seconds_per_subprocess=120.0))['plan_fields_differing']
          == ['timeout_seconds_per_subprocess']
          and identity_variant(lambda plan: plan['code_sha256'].pop(launcher_relative))['plan_fields_differing']
          == ['code_sha256 (files listed)']
          and identity_variant(change_private=lambda plan: plan['interpreters'].update(ENV_PYR='q'))[
              'private_plan_fields_differing'] == ['interpreters']
          and analysis.NOT_RUN_BY_WORKERS == launcher.NOT_RUN_BY_WORKERS,
          'plan identity checked by the analysis on the two plans: only the launcher and analysis code may differ (the '
          'same files listed) and the private plans only in their own folders; a worker file, the timeout, an unlisted '
          'code file or an interpreter is reported; the files not run by the workers are those of the launcher')
    plan_units = common.planned_units(['s0'])

    def row(unit, state='completed', dice=0.9, status='satisfied'):
        if unit['kind'] == 'export':
            stages = {'mirp_export': {'record': {
                'verdict': {'status': status, 'max_corner_error_mm': 1e-6},
                'construction': {key: 'c' for key in analysis.CONSTRUCTION_DIGESTS},
                'export': {key: 'e' for key in analysis.EXPORT_DIGESTS}}},
                'pyradiomics_mapped': {'record': {
                    'arrays': {key: 'a' for key in analysis.ARRAY_DIGESTS}, 'mapped_mask_file': {'sha256': 'm'},
                    'mask_metrics': {'dice': dice, 'centroid_shift_mm': 0.5},
                    'features': {'digest': 'd', 'count': 2, 'sha256': 'v'}}}}
        else:
            stages = {'pyradiomics_source': {'record': {'source_arrays': {'image_array_sha256': 'i'},
                                                        'features': {'digest': 'd', 'count': 2, 'sha256': 'v'}}}}
        return {'unit': unit['unit'], 'kind': unit['kind'], 'final_state': state,
                'reason_code': None if state == 'completed' else 'mirp_export:synthetic', 'stages': stages}
    first_ledger = {unit['unit']: row(unit) for unit in plan_units[:6]}
    first_ledger[plan_units[3]['unit']] = row(plan_units[3], state='failed')
    retry_ledger = {unit['unit']: row(unit) for unit in plan_units}
    retry_ledger[plan_units[1]['unit']] = row(plan_units[1], dice=0.9000000000000001)
    retry_ledger[plan_units[2]['unit']] = row(plan_units[2], status='violated')
    first_features = {unit['unit']: {'f0': 1.0, 'f1': float('nan')} for unit in plan_units}
    retry_features = {name: dict(values) for name, values in first_features.items()}
    retry_features[plan_units[4]['unit']]['f0'] = math.nextafter(1.0, 2.0)
    first_features[plan_units[5]['unit']] = None
    first_states = {unit['unit']: (first_ledger[unit['unit']]['final_state'], first_ledger[unit['unit']]['reason_code'])
                    if unit['unit'] in first_ledger else (('started_without_record', 'no_ledger_record')
                                                          if unit['unit_index'] == 6 else ('unstarted', 'not_reached'))
                    for unit in plan_units}
    retry_states = {unit['unit']: ('completed', None) for unit in plan_units}
    record, private_values = analysis.compare_attempts(plan_units, first_states, retry_states, first_ledger, retry_ledger,
                                                       first_features, retry_features)
    statuses = {item['unit']: (item['status'], item['fields_differing']) for item in record['by_unit']}
    names = [unit['unit'] for unit in plan_units]
    check(record['units_completed_in_both'] == 5 and (record['identical'], record['different'],
                                                       record['feature_values_unavailable']) == (1, 3, 1)
          and statuses == {names[0]: ('identical', []), names[1]: ('different', ['dice']),
                           names[2]: ('different', ['verdict']), names[3]: ('state_differs', ['state']),
                           names[4]: ('different', ['feature_values']), names[5]: ('feature_values_unavailable', []),
                           **{name: ('outcome_in_technical_retry_only', []) for name in names[6:]}}
          and record['differences'][0]['fields']['dice'] == {'first_attempt': 0.9, 'technical_retry': 0.9000000000000001}
          and private_values == {names[4]: {'f0': [1.0, math.nextafter(1.0, 2.0)]}}
          and record['states_first_attempt_vs_retry'] == {'completed|completed': 5, 'failed|completed': 1,
                                                          'started_without_record|completed': 1, 'unstarted|completed': 6}
          and (record['units_with_an_outcome_in_both'], record['different_state'],
               record['units_with_an_outcome_in_the_technical_retry_only'],
               record['units_with_an_outcome_in_the_first_attempt_only'], record['units_with_an_outcome_in_neither'])
          == (6, 1, 7, 0, 0)
          and [item['unit'] for item in record['units_with_an_outcome_in_both_and_a_different_state']] == [names[3]],
          'reproducibility: units completed in both compared exactly (a Dice one ulp away, another verdict, a feature '
          'value one ulp away differ; NaN positions equal; an unavailable vector is not a difference); a unit failed in '
          'the first attempt and completed in the retry is a state difference; every planned unit listed with its status')
    units_two = common.planned_units(['s0', 's1'])
    exports_two = [unit['unit'] for unit in units_two if unit['kind'] == 'export']
    cases = {'nan_position': exports_two[0], 'signed_zero': exports_two[1], 'extra_name': exports_two[2],
             'exported_sha256': exports_two[3], 'centroid_shift_mm': exports_two[4],
             'feature_vector_digest': exports_two[5], 'reason_code': exports_two[6], 'same_timeout': exports_two[7],
             'first_only': exports_two[8], 'neither': exports_two[9], 'source_array_digests': 's1.source'}
    first_two = {unit['unit']: row(unit) for unit in units_two}
    retry_two = {unit['unit']: row(unit) for unit in units_two}
    retry_two[cases['exported_sha256']]['stages']['mirp_export']['record']['export']['exported_sha256'] = 'x'
    retry_two[cases['centroid_shift_mm']]['stages']['pyradiomics_mapped']['record']['mask_metrics'][
        'centroid_shift_mm'] = math.nextafter(0.5, 1.0)
    retry_two[cases['feature_vector_digest']]['stages']['pyradiomics_mapped']['record']['features']['sha256'] = 'w'
    retry_two[cases['source_array_digests']]['stages']['pyradiomics_source']['record']['source_arrays'][
        'image_array_sha256'] = 'j'
    first_vectors = {unit['unit']: {'f0': 1.0, 'f1': float('nan')} for unit in units_two}
    retry_vectors = {name: dict(values) for name, values in first_vectors.items()}
    retry_vectors[cases['nan_position']]['f1'] = 0.0
    first_vectors[cases['signed_zero']]['f0'] = 0.0
    retry_vectors[cases['signed_zero']]['f0'] = -0.0
    retry_vectors[cases['extra_name']]['f2'] = 2.0
    states_first = {unit['unit']: ('completed', None) for unit in units_two}
    states_retry = dict(states_first)
    states_first[cases['reason_code']] = ('failed', 'mirp_export:synthetic')
    states_retry[cases['reason_code']] = ('failed', 'mirp_export:other')
    states_first[cases['same_timeout']] = states_retry[cases['same_timeout']] = ('timeout', 'mirp_export:worker_timeout')
    states_retry[cases['first_only']] = ('unstarted', 'not_reached')
    states_first[cases['neither']] = states_retry[cases['neither']] = ('unstarted', 'not_reached')
    two, two_private = analysis.compare_attempts(units_two, states_first, states_retry, first_two, retry_two,
                                                 first_vectors, retry_vectors)
    reported = {item['unit']: item['fields'] for item in two['differences']}
    extra = reported.get(cases['extra_name'], {}).get('feature_values') or {}
    check({item['unit']: (item['status'], item['fields_differing']) for item in two['by_unit']} == {
        **{unit['unit']: ('identical', []) for unit in units_two},
        **{cases[key]: ('different', ['feature_values']) for key in ('nan_position', 'signed_zero', 'extra_name')},
        **{cases[key]: ('different', [key]) for key in ('centroid_shift_mm', 'feature_vector_digest',
                                                        'source_array_digests')},
        cases['exported_sha256']: ('different', ['export_digests']),
        cases['reason_code']: ('state_differs', ['state']), cases['same_timeout']: ('same_state_not_completed', []),
        cases['first_only']: ('outcome_in_first_attempt_only', []), cases['neither']: ('outcome_in_neither', [])}
          and (reported.get(cases['nan_position'], {}).get('feature_values') or {}).get('differing_features') == ['f1']
          and (reported.get(cases['signed_zero'], {}).get('feature_values') or {}).get('differing_features') == ['f0']
          and (extra.get('n_unmatched_names'), extra.get('unmatched_names'), extra.get('differing_features')) == (1, ['f2'], [])
          and sorted(two_private) == sorted(cases[key] for key in ('nan_position', 'signed_zero', 'extra_name'))
          and two_private.get(cases['extra_name']) == {'f2': [None, 2.0]}
          and [analysis.bits(value) for value in (two_private.get(cases['signed_zero']) or {}).get('f0', [])]
          == [analysis.bits(0.0), analysis.bits(-0.0)]
          and (two['units_with_the_same_outcome_not_completed_in_both'], two['units_with_an_outcome_in_the_first_attempt_only'],
               two['units_with_an_outcome_in_neither'], two['different_state'], two['identical'], two['different'])
          == (1, 1, 1, 1, len(units_two)-11, 7),
          'reproducibility, exact equality: a NaN against a number, -0.0 against 0.0 and a name in one vector only '
          '(listed) differ in the feature values; one exported digest, a centroid shift one ulp away, the feature-vector '
          'digest and a source-array digest differ in their own field; the same state with another reason code is a '
          'state difference; the same timeout, an outcome in the first attempt only and in neither are counted')
    retry_run = SimpleNamespace(metadata={
        'technical_retry_reason': 'operator host shutdown', 'first_attempt_plan_sha256': 'f'*64, 'plan_sha256': 'e'*64,
        'plan_comparison': {'identical_inputs_worker_code_and_configuration': True, 'public_plan': {
            'fields_differing': [], 'fields': {'code_sha256': 'equal_except_files_not_run_by_workers'}}}},
        run_state={'interrupted': False, 'launcher_terminated_without_summary': False, 'stop': None}, states=retry_states)
    first_counts = {'completed': 85, 'failed': 1, 'timeout': 1, 'started_without_record': 1, 'unstarted': 68,
                    'not_attempted': 0, 'not_constructible': 0}
    earlier = [{'attempt': 'first', 'folder': 'E6b', 'plan_sha256': 'f'*64, 'summary_sha256': 'a'*64,
                'run_record_sha256': 'b'*64, 'summary': {
                    'stop': {'reason': 'launcher_terminated'}, 'closed_out': True, 'interrupted': True,
                    'close_out_reason': 'Operator host shutdown', 'final_states': first_counts, 'planned_units': 156},
                'run_record': {'closed_out': True, 'close_out_reason': 'Operator host shutdown'}}]
    identity = {'code_files_differing': sorted([analysis_relative, launcher_relative]),
                'plan_identity_verified_by_analysis': True}
    attempts = analysis.attempts_record('technical_retry_1', retry_run, earlier, record, identity)
    check(attempts['statement'] == (
        'Attempts (Section 1.5 item 2): the first attempt was interrupted (the launcher was terminated without writing '
        'its summary; close-out reason: “Operator host shutdown”) with the final states of its 156 planned units (85 '
        'completed, 1 failed, 1 timeout, 0 not constructible, 1 started without record, 68 unstarted, 0 not attempted), '
        'was closed out from its ledgers and is retained unchanged and reported. The endpoints come from technical retry '
        '1 (reason: “operator host shutdown”), which ran the complete plan again in new folders with identical inputs, '
        'worker code and configuration (only e6b_analysis.py and run_e6b.py, which the workers do not run, differ from '
        'the first attempt, a deviation recorded in DEVIATIONS.md; the run path of the launcher is unchanged). Of the 5 '
        'units completed in both the first attempt and technical retry 1, 1 were identical and 3 differed in RadAccord '
        'verdict, export or source-array digests, feature vector, Dice or centroid shift; the feature values of 1 could '
        'not be compared; of the 6 units with an outcome (completed, failed, timeout or not constructible) in both '
        f'attempts, 1 had a different final state or reason code (failed → completed: {names[3]}); 7 units had an '
        'outcome only in technical retry 1 (reproducibility.json).')
          and attempts['endpoints_from'] == 'technical_retry_1' and attempts['earlier_attempts'][0]['retained'] is True
          and attempts['endpoint_attempt_interrupted'] is False
          and attempts['identical_inputs_worker_code_and_configuration'] is True
          and attempts['plan_identity_checked_by_analysis'] == identity and common.path_free(attempts['statement']),
          'attempts statement: the first attempt interrupted (stop and close-out reasons) with every final state, closed '
          'out, retained and reported; endpoints from the retry; the code files that differ (checked by the analysis); '
          'reproducibility counts, the state difference (failed → completed) and the units with an outcome in one only')
    cut_run = SimpleNamespace(metadata=retry_run.metadata, run_state={
        'interrupted': True, 'stop': {'reason': 'launcher_terminated'}, 'launcher_terminated_without_summary': False},
        states={name: ('completed', None) if index < 4 else ('unstarted', 'not_reached') for index, name in enumerate(names)})
    cut_statement = analysis.attempts_record('technical_retry_1', cut_run, earlier, record, identity)
    launcher_written = [dict(earlier[0], summary={'stop': {'reason': 'launcher_interrupted'}, 'interrupted': True,
                                                  'final_states': first_counts, 'planned_units': 156},
                             run_record={'closed_out': True, 'close_out_reason': 'Operator host shutdown'})]
    by_launcher = analysis.attempts_record('technical_retry_1', retry_run, launcher_written, record, identity)
    check('which was launched to run the complete plan again in new folders with identical inputs, worker code and '
          'configuration (only e6b_analysis.py and run_e6b.py' in cut_statement['statement']
          and 'and was itself interrupted (the launcher was terminated without writing its summary; 4 of 13 planned units '
              'completed)' in cut_statement['statement']
          and 'ran the complete plan again' not in cut_statement['statement']
          and cut_statement['endpoint_attempt_interrupted'] is True
          and by_launcher['statement'].startswith(
              'Attempts (Section 1.5 item 2): the first attempt was interrupted (interrupted by the operator; its run '
              'record was written by the close-out, reason: “Operator host shutdown”) with the final states of its 156 '
              'planned units (85 completed,')
          and 'was closed out from its ledgers' not in by_launcher['statement']
          and by_launcher['earlier_attempts'][0]['closed_out'] is True
          and by_launcher['earlier_attempts'][0]['summary_written_by'] == 'launcher',
          'attempts statement: a retry that was itself interrupted is not said to have run the complete plan; an earlier '
          'attempt whose launcher wrote its summary and whose run record the close-out wrote is described as such')
    check(bool(host) and analysis.names_host(f'shutdown of {host.swapcase()} (constructed)')
          and launcher.names_host(f'({host})') and not analysis.names_host(reason) and not launcher.names_host(reason),
          'launcher and analysis detect the name of this host as a whole token in any case (the analysis refuses it in '
          'the reasons it publishes)')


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


def part_attempts_end_to_end(args, work, interpreters, launcher, run_summary, run_record, code_now):
    """6b. Close-out, technical retry and the analysis of attempts on one synthetic source (sources_one.json)."""
    print('\n== 6b. close-out, technical retry and the analysis of attempts, end to end', flush=True)
    tools, analysis_script = interpreters['ENV_TOOLS'], HERE/'analysis'/'e6b_analysis.py'
    attempts_root = work/'run_attempts'
    public, private = attempts_root/'public', attempts_root/'private'
    retry_public, retry_private = attempts_root/'public_technical_retry_1', attempts_root/'private_technical_retry_1'
    sources_one = work/'sources_one.json'
    shutdown = ('Operator host shutdown ended the launcher (synthetic self-test scenario); an infrastructure failure '
                'unrelated to the units.')
    retry_reason = ('Operator host shutdown interrupted the first attempt (synthetic self-test scenario); an '
                    'infrastructure failure unrelated to the units.')
    launcher_relative = f'{common.CODE_DIRECTORY}/run_e6b.py'
    analysis_relative = f'{common.CODE_DIRECTORY}/analysis/e6b_analysis.py'

    def read_or_empty(path):
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}

    def write_record(path, value):
        """A record of this self-test's attempt rewritten in the layout of e6b_common.write_json."""
        path.write_text(json.dumps(value, indent=1, sort_keys=True)+'\n', encoding='utf-8', newline='\n')

    def output(process):
        return process.stdout+process.stderr

    def first_attempt_files():
        return {path: (path.stat().st_size, path.stat().st_mtime_ns) for folder in (public, private)
                for path in folder.rglob('*') if path.is_file()}
    plan_one = common.planned_units(['synthetic_A'])

    # A close-out is refused while the launcher of the attempt runs (real process listing; nothing is stopped).
    command = [str(tools), '-I', '-B', '-X', 'utf8', *selftest_only([launcher, '--roots', args.roots, '--selftest-sources',
                                                                     sources_one, '--selftest-root', attempts_root])]
    t0 = time.perf_counter()
    with (work/'run_attempts_stdout.txt').open('w', encoding='utf-8') as log:
        running = subprocess.Popen(command, cwd=str(work), env=child_environment(), stdout=log, stderr=subprocess.STDOUT)
        deadline = time.time()+900
        while running.poll() is None and not (public/'run_metadata.json').is_file() and time.time() < deadline:
            time.sleep(0.5)
        during = run_python(tools, [launcher, '--roots', args.roots, '--close-out', '--selftest-root', attempts_root,
                                    '--reason', shutdown], work)
        running_during = running.poll() is None
        running.wait(timeout=3600)
    launched_summary = read_or_empty(public/'summary.json')
    check(running_during and during.returncode != 0 and 'may still be running' in output(during)
          and 'run_e6b.py' in output(during) and running.returncode == 0 and 'closed_out' not in launched_summary
          and 'closed_out' not in read_or_empty(private/'execution_private.json'),
          f'close-out refused while the launcher of the attempt was running (real process listing); the launcher then '
          f'finished on its own ({time.perf_counter()-t0:.0f} s) and its records are its own')

    # A host shutdown, reproduced on the finished run: the launcher's summary, run record and private execution record
    # are removed and the ledgers end after unit 7, with unit 8 attempted and in flight. The study's first attempt was
    # launched before attempts were labelled, so its run_metadata.json has no 'attempt' entry; neither has this one.
    rows_full = (public/'cases.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    starts_full = (public/'attempt_starts.jsonl').read_text(encoding='utf-8').splitlines(keepends=True)
    kept = 7
    check(len(rows_full) == len(starts_full) == 13 and all(json.loads(line)['final_state'] == 'completed' for line in rows_full),
          'base run of the attempts test: 13 units, all completed')
    for path in (public/'summary.json', public/'run_record.json', private/'execution_private.json'):
        path.unlink(missing_ok=True)
    (public/'cases.jsonl').write_text(''.join(rows_full[:kept]), encoding='utf-8', newline='')
    (public/'attempt_starts.jsonl').write_text(''.join(starts_full[:kept+1]), encoding='utf-8', newline='')
    write_record(public/'run_metadata.json', {key: value for key, value in read_or_empty(public/'run_metadata.json').items()
                                              if key != 'attempt'})
    process = run_python(tools, [launcher, '--roots', args.roots, '--selftest-sources', sources_one, '--selftest-root',
                                 attempts_root, '--technical-retry', retry_reason], work)
    check(process.returncode != 0 and 'close it out first' in output(process) and not retry_public.exists()
          and not retry_private.exists(),
          'technical retry refused while the first attempt has no summary.json and run_record.json; nothing written')
    no_reason = run_python(tools, [launcher, '--roots', args.roots, '--close-out', '--selftest-root', attempts_root], work)
    wrong = run_python(tools, [launcher, '--roots', args.roots, '--close-out', '--attempt', 'technical_retry_1',
                               '--selftest-root', attempts_root, '--reason', shutdown], work)
    misuse = run_python(tools, [launcher, '--roots', args.roots, '--selftest-root', attempts_root, '--reason', shutdown], work)
    check(no_reason.returncode != 0 and 'Give the close-out reason' in output(no_reason)
          and wrong.returncode != 0 and 'no unit of it was started' in output(wrong)
          and misuse.returncode != 0 and 'apply only to --close-out' in output(misuse)
          and not (public/'summary.json').exists() and not (public/'run_record.json').exists(),
          'close-out refused without a reason or for an attempt that does not exist; --reason only with --close-out')
    ledgers = {name: ((public/name).read_bytes(), (public/name).stat().st_mtime_ns) for name in ('cases.jsonl',
                                                                                                  'attempt_starts.jsonl')}
    process = run_python(tools, [launcher, '--roots', args.roots, '--close-out', '--selftest-root', attempts_root,
                                 '--reason', shutdown], work)
    if process.returncode:
        print(output(process)[-3000:], flush=True)
    closed_summary, closed_record = read_or_empty(public/'summary.json'), read_or_empty(public/'run_record.json')
    without = closed_summary.get('units_without_ledger_line') or []
    check(process.returncode == 0 and closed_summary.get('final_states') == {
        'completed': kept, 'failed': 0, 'timeout': 0, 'started_without_record': 1, 'unstarted': 13-kept-1,
        'not_attempted': 0, 'not_constructible': 0} == closed_record.get('final_states')
          and [(entry['unit'], entry['final_state']) for entry in without] ==
          [(unit['unit'], 'started_without_record' if unit['unit_index'] == kept else 'unstarted') for unit in plan_one[kept:]]
          and [(name, entry['final_state']) for name, entry in sorted((closed_summary.get('final_states_by_unit') or {}).items())]
          == sorted((unit['unit'], 'completed' if unit['unit_index'] < kept else 'started_without_record'
                     if unit['unit_index'] == kept else 'unstarted') for unit in plan_one)
          and closed_summary.get('stop') == {'reason': 'launcher_terminated', 'unit': plan_one[kept]['unit'], 'stage': None,
                                             'changed': [], 'exception_type': None}
          and closed_summary.get('interrupted') is True and closed_record.get('interrupted') is True
          and closed_summary.get('closed_out') is True and closed_record.get('close_out_reason') == shutdown
          and closed_summary.get('attempt') == 'first' == closed_record.get('attempt')
          and 'attempt' not in read_or_empty(public/'run_metadata.json'),
          'close-out: 7 ledger units completed, unit 8 started_without_record, 5 unstarted; stop reason '
          'launcher_terminated; interrupted and closed out with its reason; attempt first recorded although the run '
          'metadata carries no attempt label')
    check(ledgers == {name: ((public/name).read_bytes(), (public/name).stat().st_mtime_ns) for name in ledgers}
          and closed_record.get('ledgers_unchanged_by_close_out') is True
          and closed_summary.get('cases_sha256') == common.sha256_file(public/'cases.jsonl') == closed_record.get('cases_sha256')
          and set(run_summary) <= set(closed_summary) and set(run_record) <= set(closed_record)
          and closed_record.get('code_sha256_at_close_out') == code_now
          and closed_record.get('run_code_files_differing_from_plan_at_close_out') == []
          and closed_record.get('summary_written_by') == 'close-out'
          and read_or_empty(private/'execution_private.json').get('closed_out') is True and not scan_public(public),
          'close-out: ledgers unchanged; summary.json and run_record.json in the schema of a launcher end (every key of '
          'the main run present); code at close-out recorded; private execution record; public outputs labelled, path-free')
    process = run_python(tools, [launcher, '--roots', args.roots, '--close-out', '--selftest-root', attempts_root,
                                 '--reason', shutdown], work)
    check(process.returncode != 0 and 'already has its run record' in output(process),
          'a second close-out of the same attempt is refused')

    # The closed-out first attempt is analysed on a copy of its public records and private plan (its unit folders are
    # read where they are), since the plan of this tree is changed below.
    first_copy = work/'run_attempts_first_copy'
    shutil.copytree(public, first_copy/'public')
    (first_copy/'private').mkdir(parents=True)
    shutil.copy2(private/'plan_private.json', first_copy/'private'/'plan_private.json')
    process = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', first_copy], work)
    if process.returncode:
        print(output(process)[-3000:], flush=True)
    first_analysis = read_or_empty(first_copy/'public'/'analysis'/'analysis.json')
    first_table_path = first_copy/'public'/'analysis'/'T-E6.2.md'
    first_table = first_table_path.read_text(encoding='utf-8') if first_table_path.is_file() else ''
    run_state = first_analysis.get('run_state') or {}
    check(process.returncode == 0 and first_analysis.get('attempt') == 'first' and run_state.get('closed_out') is True
          and run_state.get('interrupted') is True and (run_state.get('stop') or {}).get('reason') == 'launcher_terminated'
          and run_state.get('summary_written_by') == 'close-out'
          and first_analysis['final_states_by_unit'][plan_one[kept]['unit']]['state'] == 'started_without_record'
          and first_analysis['final_states']['unstarted'] == 5
          and first_analysis['inputs']['checks'].get('closed_out_final_states_equal_ledgers') is True
          and first_analysis['inputs']['checks'].get('attempt_equals_run_metadata') is True
          and first_analysis['analysis_code']['equal_to_run'] is True and first_analysis.get('attempts') is None
          and 'written afterwards from the ledgers by the close-out' in first_table and shutdown in first_table
          and not scan_public(first_copy/'public'),
          'e6b_analysis.py accepts the closed-out attempt (default --attempt first, no flag, no attempt label in its run '
          'metadata) and reports the close-out')

    # As in the study: the first attempt's plan records the launcher of the code commit in its preflight.json and an
    # analysis script that is not the one now (both are files the workers do not run). Its run metadata and run record
    # bind the changed plan, and DEVIATIONS.md is taken to have changed since the first attempt started.
    head_launcher = subprocess.run(['git', '-C', str(ROOT), 'show', f'HEAD:{launcher_relative}'], capture_output=True,
                                   check=True).stdout
    first_plan = read_or_empty(public/'plan.json')
    first_plan['code_sha256'].update({launcher_relative: common.sha256_bytes(head_launcher), analysis_relative: '0'*64})
    write_record(public/'plan.json', first_plan)
    plan_sha256 = common.sha256_file(public/'plan.json')
    write_record(public/'run_metadata.json', dict(read_or_empty(public/'run_metadata.json'), plan_sha256=plan_sha256))
    write_record(public/'run_record.json', dict(read_or_empty(public/'run_record.json'), plan_sha256=plan_sha256,
                                                deviations_md_sha256_at_start='0'*64))
    expected_unequal = sorted({analysis_relative} | ({launcher_relative} if common.sha256_bytes(head_launcher)
                                                      != code_now[launcher_relative] else set()))
    changed_names = sorted(relative.rsplit('/', 1)[-1] for relative in expected_unequal)
    changed_text = (f"only {' and '.join(changed_names)}, which the workers do not run, "
                    f"{'differ' if len(changed_names) > 1 else 'differs'} from the first attempt")
    process = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', attempts_root], work)
    check(process.returncode != 0 and 'The analysis code differs from the SHA-256 recorded in the plan' in output(process)
          and not (public/'analysis').exists() and not (private/'analysis_private').exists(),
          'e6b_analysis.py --attempt first refused when the analysis code differs from the SHA-256 in the plan of the '
          'analysed attempt (without --deviation-recorded); nothing written')

    files_before_retry = first_attempt_files()
    process = run_python(tools, [launcher, '--roots', args.roots, '--selftest-sources', sources_one, '--selftest-root',
                                 attempts_root, '--selftest-timeout', '120', '--technical-retry', retry_reason], work)
    refusals = sorted((retry_public/'not_started').glob('*/run_record.json'))
    refusal = json.loads(refusals[0].read_text(encoding='utf-8')) if len(refusals) == 1 else {}
    comparison = refusal.get('plan_comparison') or {}
    check(process.returncode != 0 and refusal.get('started') is False and refusal.get('attempt') == 'technical_retry_1'
          and 'differs from the first attempt' in refusal.get('not_started_reason', '')
          and (comparison.get('public_plan') or {}).get('fields_differing') == ['timeout_seconds_per_subprocess']
          and comparison.get('identical_inputs_worker_code_and_configuration') is False
          and comparison.get('code_files_differing_from_first_attempt') == expected_unequal
          and not (retry_public/'plan.json').exists() and not (retry_private/'units').exists(),
          'technical retry refused before its first unit when the plan built now differs from the first attempt (timeout '
          '120 s, not 300 s); the field-by-field comparison is recorded under not_started/')
    t0 = time.perf_counter()
    process = run_python(tools, [launcher, '--roots', args.roots, '--selftest-sources', sources_one, '--selftest-root',
                                 attempts_root, '--technical-retry', retry_reason], work)
    (work/'run_attempts_retry_stdout.txt').write_text(output(process), encoding='utf-8')
    if process.returncode:
        print(output(process)[-3000:], flush=True)
    retry_rows = load_jsonl(retry_public/'cases.jsonl') if (retry_public/'cases.jsonl').is_file() else []
    retry_metadata = read_or_empty(retry_public/'run_metadata.json')
    retry_summary, retry_record = read_or_empty(retry_public/'summary.json'), read_or_empty(retry_public/'run_record.json')
    retry_private_plan = read_or_empty(retry_private/'plan_private.json')
    comparison = retry_metadata.get('plan_comparison') or {}
    check(process.returncode == 0 and [row['unit'] for row in retry_rows] == [unit['unit'] for unit in plan_one]
          and all(row['final_state'] == 'completed' for row in retry_rows) and retry_summary.get('interrupted') is False
          and retry_summary.get('attempt') == 'technical_retry_1',
          f'technical retry ran the complete plan again (13 units in the plan order, all completed; '
          f'{time.perf_counter()-t0:.0f} s)')
    public_fields = (comparison.get('public_plan') or {}).get('fields') or {}
    unequal = sorted(relative for relative, entry in ((comparison.get('public_plan') or {}).get('code_sha256') or {}).items()
                     if not entry.get('equal'))
    check(retry_metadata.get('attempt') == 'technical_retry_1' and retry_metadata.get('technical_retry_reason') == retry_reason
          and retry_metadata.get('first_attempt_plan_sha256') == common.sha256_file(public/'plan.json')
          and comparison.get('identical_inputs_worker_code_and_configuration') is True
          and public_fields.get('code_sha256') == 'equal_except_files_not_run_by_workers' and len(public_fields) > 1
          and all(value == 'equal' for key, value in public_fields.items() if key != 'code_sha256')
          and unequal == expected_unequal == comparison.get('code_files_differing_from_first_attempt')
          and (comparison.get('launcher_run_path') or {}).get('launcher_run_path_identical_to_first_attempt') is True
          and (comparison.get('private_plan') or {}).get('equal') is True
          and retry_record.get('attempt') == 'technical_retry_1' and retry_record.get('technical_retry_reason') == retry_reason
          and retry_record.get('first_attempt_plan_sha256') == retry_metadata.get('first_attempt_plan_sha256')
          and retry_record.get('plan_comparison') == comparison
          and (retry_record.get('technical_retry') or {}).get('earlier_attempts', [{}])[0].get('closed_out') is True
          and (retry_record.get('technical_retry') or {}).get('first_attempt_code_commit')
          == read_or_empty(public/'preflight.json').get('code_commit'),
          'technical retry records: attempt label, reason, first-attempt plan SHA-256 and code commit, and the '
          'field-by-field plan comparison in run_metadata.json and run_record.json: every field equal except the code '
          f"SHA-256 of {' and '.join(changed_names)} (not run by the workers); the launcher run path identical")
    retry_plan = read_or_empty(retry_public/'plan.json')
    check(retry_plan.get('code_sha256') == code_now
          and {key: value for key, value in retry_plan.items() if key != 'code_sha256'}
          == {key: value for key, value in read_or_empty(public/'plan.json').items() if key != 'code_sha256'}
          and all(Path(unit['unit_dir']).parent.resolve() == (retry_private/'units').resolve()
                  for unit in retry_private_plan.get('units', {}).values())
          and first_attempt_files() == files_before_retry
          and len(list((retry_public/'not_started').glob('*/run_record.json'))) == 1 and not scan_public(retry_public),
          "the retry's plan.json equals the first attempt's in every field but the code SHA-256, which it records as it "
          'is now; its unit folders lie in private_technical_retry_1; the first attempt is unchanged; the refused retry '
          'stays under not_started/')
    process = run_python(tools, [launcher, '--roots', args.roots, '--selftest-sources', sources_one, '--selftest-root',
                                 attempts_root, '--technical-retry', retry_reason], work)
    check(process.returncode != 0 and 'technical_retry_1 was not interrupted' in output(process)
          and not (attempts_root/'public_technical_retry_2').exists()
          and not (attempts_root/'private_technical_retry_2').exists(),
          'a further technical retry is refused: technical retry 1 completed without interruption; nothing written')

    process = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', attempts_root,
                                 '--attempt', 'technical_retry_1'], work)
    if process.returncode:
        print(output(process)[-3000:], flush=True)
    retry_analysis = read_or_empty(retry_public/'analysis'/'analysis.json')
    reproducibility = read_or_empty(retry_public/'analysis'/'reproducibility.json')
    retry_table = (retry_public/'analysis'/'T-E6.2.md').read_text(encoding='utf-8') \
        if (retry_public/'analysis'/'T-E6.2.md').is_file() else ''
    retry_caption = (retry_public/'analysis'/'F-E6_caption.txt').read_text(encoding='utf-8') \
        if (retry_public/'analysis'/'F-E6_caption.txt').is_file() else ''
    csv_path = retry_public/'analysis'/'reproducibility_by_unit.csv'
    csv_rows = list(csv.DictReader(io.StringIO(csv_path.read_text(encoding='utf-8').split('\n', 1)[1]))) \
        if csv_path.is_file() else []
    statement = reproducibility.get('statement') or ''
    files = (retry_analysis.get('analysis_code') or {}).get('files') or {}
    checked = (retry_analysis.get('attempts') or {}).get('plan_identity_checked_by_analysis') or {}
    statuses = sorted((unit['unit'], 'identical' if unit['unit_index'] < kept else 'outcome_in_technical_retry_only')
                      for unit in plan_one)
    check(process.returncode == 0 and retry_analysis.get('attempt') == 'technical_retry_1'
          and retry_analysis.get('attempt_folder') == 'public_technical_retry_1'
          and (retry_analysis.get('analysis_code') or {}).get('equal_to_run') is True
          and sorted(files) == sorted(common.ANALYSIS_CODE_FILES)
          and all(entry.get('recorded_in_plan') == (retry_plan.get('code_sha256') or {}).get(relative)
                  == code_now[relative] != '0'*64 for relative, entry in files.items())
          and checked.get('code_files_differing') == expected_unequal and checked.get('worker_code_files_differing') == []
          and checked.get('plan_fields_differing') == [] and checked.get('plan_identity_verified_by_analysis') is True
          and (reproducibility.get('units_completed_in_both'), reproducibility.get('identical'),
               reproducibility.get('different')) == (kept, kept, 0) and reproducibility.get('differences') == []
          and (reproducibility.get('units_with_an_outcome_in_both'), reproducibility.get('different_state'),
               reproducibility.get('units_with_an_outcome_in_the_technical_retry_only')) == (kept, 0, 13-kept)
          and reproducibility.get('states_first_attempt_vs_retry') == {
              'completed|completed': kept, 'started_without_record|completed': 1, 'unstarted|completed': 13-kept-1}
          and sorted((item.get('unit'), item.get('status')) for item in reproducibility.get('by_unit') or []) == statuses
          and sorted((row.get('unit'), row.get('status')) for row in csv_rows) == statuses
          and (retry_private/'analysis_private'/'analysis_private.json').is_file(),
          "e6b_analysis.py --attempt technical_retry_1: analysis code checked against the retry's own plan (not the first "
          "attempt's); plan identity checked on the two plans; reproducibility over the 7 units completed in both "
          'attempts: 7 identical, 0 different, no state difference; every unit with its status in reproducibility.json '
          'and reproducibility_by_unit.csv')
    check(all(text in statement for text in ('the first attempt was interrupted', shutdown, 'closed out from its ledgers',
                                             'with the final states of its 13 planned units (7 completed, 0 failed, 0 '
                                             'timeout, 0 not constructible, 1 started without record, 5 unstarted, 0 not '
                                             'attempted)', 'is retained unchanged and reported',
                                             'The endpoints come from technical retry 1', 'which ran the complete plan',
                                             changed_text, '0 had a different final state or reason code',
                                             '6 units had an outcome only in technical retry 1'))
          and statement in retry_table and statement in retry_caption
          and (retry_analysis.get('attempts') or {}).get('statement') == statement
          and first_attempt_files() == files_before_retry and not scan_public(retry_public),
          'outputs of the retry state that the first attempt was interrupted by an operator host shutdown, with every '
          'final state, closed out, retained and reported, that the endpoints come from the retry and which code files, '
          'not run by the workers, differ (analysis.json, T-E6.2 footnote, F-E6 caption, reproducibility.json); the '
          'first attempt unchanged')

    # In process, on the two attempts' records: every compared field is filled, and a changed export digest and a
    # feature value one ulp away are found exactly (in-memory copies; nothing written).
    sys.path.insert(0, str(HERE/'analysis'))
    import e6b_analysis as analysis
    try:
        first_run = analysis.Run(public, private, attempt='first')
        retry_run = analysis.Run(retry_public, retry_private, attempt='technical_retry_1')
    except SystemExit as error:
        print(f'     refused: {error}', flush=True)
        first_run = retry_run = None

    def none_leaves(value, prefix=''):
        if isinstance(value, dict):
            return [leaf for key, item in value.items() for leaf in none_leaves(item, f'{prefix}.{key}' if prefix else key)]
        return [prefix] if value is None else []
    compared = [unit['unit'] for unit in plan_one[:kept]]
    holes, found = None, None
    if first_run is not None:
        holes = {name: [none_leaves(analysis.outcome_fields(attempt.ledger[name])) for attempt in (first_run, retry_run)]
                 for name in compared}
        first_vectors = {name: item['features'] for name, item in first_run.info.items()}
        retry_vectors = {name: None if item['features'] is None else dict(item['features'])
                         for name, item in retry_run.info.items()}
        moved_ledger = json.loads(json.dumps(retry_run.ledger))
        export_unit = next(name for name in compared if moved_ledger[name]['kind'] == 'export')
        vector_unit = next(name for name in compared if name != export_unit and first_vectors.get(name)
                           and retry_vectors.get(name))
        feature = next(key for key in sorted(retry_vectors[vector_unit]) if math.isfinite(retry_vectors[vector_unit][key]))
        moved_ledger[export_unit]['stages']['mirp_export']['record']['export']['exported_sha256'] = '0'*64
        retry_vectors[vector_unit][feature] = math.nextafter(retry_vectors[vector_unit][feature], math.inf)
        record, values = analysis.compare_attempts(plan_one, first_run.states, retry_run.states, first_run.ledger,
                                                   moved_ledger, first_vectors, retry_vectors)
        expected_differences = sorted([(export_unit, ['export_digests']), (vector_unit, ['feature_values'])],
                                      key=lambda pair: compared.index(pair[0]))
        found = [(item['unit'], sorted(item['fields'])) for item in record['differences']] == expected_differences \
            and record['identical'] == kept-2 and sorted(values) == [vector_unit] \
            and sorted(values.get(vector_unit) or {}) == [feature]
    check(holes is not None and len(holes) == kept and all(value == [['state.reason_code']]*2 for value in holes.values())
          and found is True,
          'in process: every compared outcome field of the 7 units completed in both attempts is filled in both ledgers '
          '(no empty value but the reason code of a completed unit); with one exported digest and one feature value one '
          'ulp away changed in memory, exactly those two units and fields are reported')

    missing = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', attempts_root,
                                 '--attempt', 'technical_retry_2'], work)
    unknown = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', attempts_root,
                                 '--attempt', 'technical_retry_01'], work)
    check(missing.returncode != 0 and 'There is no E6b attempt technical_retry_2' in output(missing)
          and unknown.returncode != 0 and 'Unknown E6b attempt' in output(unknown),
          'analysis refused for an attempt that does not exist or an unknown attempt label')

    def copy_attempts(target):
        """Both attempts' public records and private plans (their unit folders are read where they are)."""
        shutil.copytree(public, target/'public', ignore=shutil.ignore_patterns('analysis'))
        shutil.copytree(retry_public, target/'public_technical_retry_1', ignore=shutil.ignore_patterns('analysis'))
        for source, folder in ((private, target/'private'), (retry_private, target/'private_technical_retry_1')):
            folder.mkdir(parents=True)
            shutil.copy2(source/'plan_private.json', folder/'plan_private.json')
    altered = work/'run_attempts_first_summary_changed'
    copy_attempts(altered)
    altered_summary = altered/'public'/'summary.json'
    altered_summary.write_bytes(altered_summary.read_bytes()+b'\n')
    process = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', altered,
                                 '--attempt', 'technical_retry_1'], work)
    check(process.returncode != 0 and 'recorded at its launch' in output(process)
          and not (altered/'public_technical_retry_1'/'analysis').exists()
          and not [path.name for path in (altered/'public_technical_retry_1').iterdir() if '.partial-' in path.name],
          "analysis of a retry refused when the first attempt's summary differs from the SHA-256 the retry recorded; "
          'nothing written')
    # Code files that differ between the attempts are a deviation after execution began: with DEVIATIONS.md unchanged
    # since the first attempt started (records edited consistently in a copy), the analysis of the retry refuses.
    unrecorded = work/'run_attempts_deviation_unrecorded'
    copy_attempts(unrecorded)
    first_record_path = unrecorded/'public'/'run_record.json'
    write_record(first_record_path, dict(read_or_empty(first_record_path), deviations_md_sha256_at_start=common.sha256_file(
        ROOT/'protocol'/'revision_2026-12'/'DEVIATIONS.md')))
    retry_metadata_path = unrecorded/'public_technical_retry_1'/'run_metadata.json'
    unrecorded_metadata = read_or_empty(retry_metadata_path)
    unrecorded_metadata['technical_retry']['earlier_attempts'][0]['run_record_sha256'] = common.sha256_file(first_record_path)
    write_record(retry_metadata_path, unrecorded_metadata)
    process = run_python(tools, [analysis_script, '--roots', args.roots, '--selftest-root', unrecorded,
                                 '--attempt', 'technical_retry_1'], work)
    check(process.returncode != 0 and 'DEVIATIONS.md is unchanged since the first attempt started' in output(process)
          and not (unrecorded/'public_technical_retry_1'/'analysis').exists()
          and not [path.name for path in (unrecorded/'public_technical_retry_1').iterdir() if '.partial-' in path.name],
          'analysis of a retry refused when code files differ from the first attempt and DEVIATIONS.md is unchanged '
          'since the first attempt started (Section 0.4); nothing written')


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
    e6b_before = study_e6b_snapshot(roots)
    print(f'E6b self-test; synthetic data only; private folder {work.name}', flush=True)

    part_shared()
    part_rules(work/'rules')
    part_attempt_rules(work/'attempts_rules', args.roots)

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
    process = run_python(interpreters['ENV_TOOLS'], [launcher, '--roots', args.roots, '--selftest-sources',
                                                     work/'sources_one.json', '--selftest-root', stop_root,
                                                     '--technical-retry', 'Operator host shutdown (synthetic self-test '
                                                                          'scenario).'], work)
    check(process.returncode != 0 and "stop reason 'run_stopped_identity_mismatch'" in process.stdout+process.stderr
          and not (stop_root/'public_technical_retry_1').exists() and not (stop_root/'private_technical_retry_1').exists(),
          'a technical retry of the run stopped on a worker identity mismatch is refused end to end (Section 1.2: a stop '
          'rule, not an infrastructure interruption); nothing written')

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

    part_attempts_end_to_end(args, work, interpreters, launcher, run_summary, run_record, code_now)

    print('\n== 7. hygiene', flush=True)
    caches_after = sorted(str(path) for path in ROOT.rglob('__pycache__'))
    check(caches_after == caches_before == [], 'no __pycache__ anywhere in the repository')
    written = [str(path) for tree in frozen for path, mtime in snapshot(tree).items() if mtime/1e9 >= started]
    check(not written, f'no file written in the frozen trees during the self-test ({written[:5]})')
    e6b_after = study_e6b_snapshot(roots)
    check(e6b_after == e6b_before,
          f'nothing written to results/revision_2026_12/E6b* or REVPRIV/E6b* (the study attempts; '
          f'{sum(value == "folder" for value in e6b_before.values())} folders and '
          f'{sum(value != "folder" for value in e6b_before.values())} files, names, sizes and modification times '
          'unchanged; contents not read)')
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
