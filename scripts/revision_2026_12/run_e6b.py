"""E6b: feature impact of the MIRP writer regression in the realistic case (REVISION_PROTOCOL.md Section 11.2).

Sources: the 12 frozen Heart crops of protocol/prospective_operational/coverage_plan.json (collection
Task02_Heart, selection ranks 1-12), located through the frozen private manifest PRIV/cropped_inputs.json.
Before the first worker, the plan file, the manifest and every source file are checked against their
frozen SHA-256 values (plan, manifest and Appendix C.2 of the protocol); each worker checks the source
files again immediately before use.

Units (Section 1.5 item 1), written to a plan file and hashed before the first worker:
  * 144 exports: 12 sources x 6 obliquity cases (0, 2, 5, 10 and 20 degrees about world z, and the
    three-axis case x = 0.23, y = -0.17, z = 0.31 rad) x MIRP 2.4.1 and 2.4.2;
  * 12 source extractions: PyRadiomics on (source image, source mask), for the 2.4.2 control gate.
An export unit runs two fresh subprocesses: the MIRP stage (e6b_mirp_worker.py, the -I launcher, in
ENV_HIST_241 or ENV_HIST_242: construction, native export, RadAccord verdict) and, if that completed,
the PyRadiomics stage (e6b_pyradiomics_worker.py in ENV_PYR: mask mapping, control comparisons, Dice,
centroid shift, extraction). A source unit runs one PyRadiomics subprocess. Every subprocess has its own
300 s timeout (Section 1.5 item 4), one native thread, PYTHONDONTWRITEBYTECODE=1 and no other PYTHON*
variable, and runs in its own new, empty working directory (removed afterwards if still empty; stray
files are counted per stage). Units run serially; there is no retry. Every planned unit keeps one final
state: completed, failed (reason code), timeout, started_without_record, unstarted, not_attempted or
not_constructible. The UTC window, AC-line state, battery percentage and power scheme are recorded around
each subprocess (Section 1.5 item 7); the worker's process id is kept privately from its start.

Code freeze (Section 1.4): preflight requires the E6b code, preflight.py and revision_harness.py to be
committed. The SHA-256 of every file the run executes (and of the analysis script) goes into the plan
before the first worker; each worker verifies the files it runs against these values.
Stop rules: the run stops, and every unit not yet run is kept as unstarted with the stop reason, if a
worker reports an identity mismatch in its record (Section 1.2: "On any mismatch, the run stops"; an exit
code 3 without that record, which on Windows also follows abort() or a fatal Python error, is a unit
failure), or if a run code file or a plan file differs from its recorded SHA-256 before a stage. An interruption (Ctrl+C) or a
launcher exception keeps every record: the stages of the unit in progress that had finished stay in its
ledger line, the stage in flight is started_without_record, and summary.json and run_record.json are
written from the ledger file (Section 4: an interrupted arm is reported with all records retained).

Gate before the step (Section 4): E6a-0 passed (results/revision_2026_12/E6a/comparison.json).

Launch refusals: a launch is refused if a run already exists in the output folders (E6b is never re-run
over a first attempt). A launch that is refused before its first unit (failed preflight, E6a-0 not
passed, a source check) is recorded under not_started/<UTC time>/ in both output folders; such a record
does not block a later launch.

Public, path-free outputs: results/revision_2026_12/E6b/ (preflight.json, plan.json, run_metadata.json,
attempt_starts.jsonl, cases.jsonl, summary.json, run_record.json). Private outputs: REVPRIV/E6b/ (private
plan, constructed and exported NIfTI files, mapped masks, worker records, feature vectors, logs).

    python -I -B -X utf8 scripts/revision_2026_12/run_e6b.py --roots <REVPRIV/roots.json>

Self-test on synthetic sources only (selftest_e6b.py): with --selftest-sources and --selftest-root,
both inside REVPRIV/selftest/, the same code runs on the listed synthetic sources and writes its public
and private outputs under the self-test root; preflight is recorded but not required to pass, and the
E6a-0 gate is recorded but not enforced. A self-test may shorten the timeout with --selftest-timeout.
"""
import sys

if __name__ == '__main__' and not (sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode):
    raise SystemExit('Run with python -I -B -X utf8 (Section 1.2: isolated mode, no __pycache__).')

import argparse  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e6b_common as common  # noqa: E402
from preflight import ROOT, power_state, preflight  # noqa: E402

STAGE_SCRIPTS, STAGE_RECORDS = common.STAGE_SCRIPTS, common.STAGE_RECORDS
NOT_STARTED = 'not_started'
UNIT_KEYS = ('unit', 'unit_index', 'kind', 'source_id', 'case', 'rotation_radians', 'mirp_version', 'environment')
STOP_IDENTITY = 'run_stopped_identity_mismatch'
STOP_INPUTS = 'run_stopped_run_inputs_changed'
STOP_INTERRUPTED = 'launcher_interrupted'
STOP_EXCEPTION = 'launcher_exception'


def now():
    return datetime.now(timezone.utc).isoformat()


def utc_stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def emit(handle, value):
    text = json.dumps(common.lossless(value), sort_keys=True, allow_nan=False)
    if not common.path_free(text):
        raise ValueError('A public E6b ledger line would contain an absolute path.')
    handle.write(text+'\n')
    handle.flush()


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def inside(path, folder):
    path, folder = Path(path).resolve(), Path(folder).resolve()
    return path == folder or folder in path.parents


def frozen_trees(roots):
    """Folders that are never written: the frozen evaluation, the upgrade data and the frozen repository."""
    return [Path(roots['roots'][name]) for name in ('VAL', 'REPO', 'PRIV')] + \
        [Path(roots['roots']['UPG']).parent, Path(roots['roots']['INTL'])]


def started_run_exists(*folders):
    """True if an output folder holds anything other than records of launches that never started."""
    return any(folder.exists() and any(entry.name != NOT_STARTED for entry in folder.iterdir()) for folder in folders)


def heart_sources(roots):
    """The 12 Heart crops of the frozen coverage plan, cross-checked with Appendix C.2 and the manifest."""
    plan_path = ROOT/common.COVERAGE_PLAN
    if common.sha256_file(plan_path) != common.COVERAGE_PLAN_SHA256:
        raise SystemExit('The frozen coverage plan differs from its frozen SHA-256.')
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    inputs = sorted((item for item in plan['inputs'] if item.get('collection') == common.HEART_COLLECTION),
                    key=lambda item: item['selection_rank'])
    if len(inputs) != common.EXPECTED_HEART_SOURCES or [item['selection_rank'] for item in inputs] != \
            list(range(1, common.EXPECTED_HEART_SOURCES+1)) or any(item['modality'] != 'mr' for item in inputs):
        raise SystemExit('The frozen coverage plan does not list the 12 Heart MR crops, ranks 1-12.')
    protocol = json.loads((ROOT/common.REVISION_PROTOCOL_JSON).read_text(encoding='utf-8'))
    crops = {entry['source']: entry for entry in protocol['appendix_C_input_hashes']['C.2_frozen_crops']['crops']}
    for item in inputs:
        entry = crops.get(item['id'])
        if entry is None or (entry['image_sha256'], entry['mask_sha256']) != (item['image_sha256'], item['mask_sha256']):
            raise SystemExit('A Heart crop hash in the coverage plan differs from Appendix C.2.')
    manifest_path = Path(roots['roots']['PRIV'])/'cropped_inputs.json'
    if common.sha256_file(manifest_path) != common.PRIVATE_MANIFEST_SHA256:
        raise SystemExit('The frozen private manifest differs from its frozen SHA-256.')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    sources = [{'id': item['id'], 'selection_rank': item['selection_rank'], 'collection': item['collection'],
                'modality': item['modality'], 'image_sha256': item['image_sha256'], 'mask_sha256': item['mask_sha256']}
               for item in inputs]
    paths = {item['id']: {'image': manifest[item['id']]['image'], 'mask': manifest[item['id']]['mask']} for item in inputs}
    workflow = next(workflow for workflow in plan['workflows'] if workflow['id'] == common.PYRADIOMICS_WORKFLOW)
    inputs_record = {'coverage_plan': common.COVERAGE_PLAN, 'coverage_plan_sha256': common.COVERAGE_PLAN_SHA256,
                     'appendix_C2_cross_check': 'image and mask SHA-256 of the 12 Heart crops equal in the coverage '
                                                'plan and in revision_protocol.json Appendix C.2',
                     'private_manifest': 'PRIV/cropped_inputs.json (frozen, read only)',
                     'private_manifest_sha256': common.PRIVATE_MANIFEST_SHA256}
    return sources, paths, workflow['configs']['pyradiomics'], inputs_record


def selftest_sources(path, selftest_base):
    """Synthetic sources of the self-test; they must lie inside REVPRIV/selftest/."""
    listing = json.loads(Path(path).read_text(encoding='utf-8'))
    if listing.get('schema') != common.SELFTEST_SOURCES_SCHEMA or not listing.get('sources'):
        raise SystemExit('Unsupported self-test source listing.')
    sources, paths = [], {}
    for rank, item in enumerate(listing['sources'], start=1):
        if not common.IDENTIFIER.fullmatch(item['id']) or item.get('selection_rank') != rank:
            raise SystemExit('Self-test sources need public identifiers and consecutive ranks.')
        for key in ('image', 'mask'):
            if not inside(item[key], selftest_base):
                raise SystemExit('Self-test sources must lie inside REVPRIV/selftest/.')
        sources.append({'id': item['id'], 'selection_rank': rank, 'collection': 'synthetic_selftest',
                        'modality': 'mr', 'image_sha256': item['image_sha256'], 'mask_sha256': item['mask_sha256']})
        paths[item['id']] = {'image': str(Path(item['image']).resolve()), 'mask': str(Path(item['mask']).resolve())}
    plan = json.loads((ROOT/common.COVERAGE_PLAN).read_text(encoding='utf-8'))
    workflow = next(workflow for workflow in plan['workflows'] if workflow['id'] == common.PYRADIOMICS_WORKFLOW)
    inputs_record = {'selftest_sources_sha256': common.sha256_file(path), 'synthetic': True,
                     'coverage_plan_sha256': common.sha256_file(ROOT/common.COVERAGE_PLAN)}
    return sources, paths, workflow['configs']['pyradiomics'], inputs_record


def verify_source_files(sources, paths):
    mismatches = []
    for source in sources:
        for key in ('image', 'mask'):
            location = Path(paths[source['id']][key])
            if not location.is_file() or common.sha256_file(location) != source[f'{key}_sha256']:
                mismatches.append(f"{source['id']}:{key}")
    return mismatches


def e6a_gate():
    path = ROOT/common.E6A_COMPARISON
    if not path.is_file():
        return {'comparison_present': False, 'passed': False}
    comparison = json.loads(path.read_text(encoding='utf-8'))
    return {'comparison_present': True, 'comparison_sha256': common.sha256_file(path),
            'passed': comparison.get('E6a_0_gate', {}).get('passed') is True}


def child_environment():
    environment = {key: value for key, value in os.environ.items() if not key.upper().startswith('PYTHON')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    for variable in common.THREAD_VARIABLES:
        environment[variable] = '1'
    return environment


def power_reading():
    """preflight.power_state(); a reading that fails (for example, a shared file read mid-save) is recorded, not raised."""
    try:
        return power_state()
    except Exception as error:
        return {'utc': now(), 'available': False, 'error': type(error).__name__}


def run_stage(command, unit_name, record_path, log_path, start_path, timeout, cwd, environment):
    """One worker subprocess; returns the launcher-side stage record, the worker record (if any) and the process id."""
    power_before, started, t0 = power_reading(), now(), time.perf_counter()
    timed_out, exit_code = False, None
    with log_path.open('wb') as log:
        process = subprocess.Popen(command, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
        try:
            # Private trace of the running worker, kept even if the launcher itself is killed.
            start_path.write_text(json.dumps({'unit': unit_name, 'pid': process.pid, 'started_utc': started})+'\n',
                                  encoding='utf-8')
            exit_code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
        except BaseException:
            process.kill()
            process.wait()
            raise
    finished, wall, power_after = now(), time.perf_counter()-t0, power_reading()
    record, record_sha256 = None, None
    if not timed_out and record_path.is_file():
        try:
            data = record_path.read_bytes()
            record, record_sha256 = json.loads(data.decode('utf-8')), common.sha256_bytes(data)
        except (OSError, ValueError):
            record = None
    state, reason = common.classify_stage(timed_out, exit_code, record, unit_name)
    window = {'state': state, 'reason_code': reason, 'exit_code': exit_code, 'started_utc': started,
              'finished_utc': finished, 'wall_seconds': wall, 'power_before': power_before,
              'power_after': power_after, 'record_sha256': record_sha256}
    return window, record, process.pid


def stop_after_stage(window):
    """Section 1.2: a worker identity mismatch stops the run.

    Only the worker's own record proves a mismatch: the worker writes it (reason identity_check_failed) before it
    exits with code 3. An exit code 3 without such a record is not a mismatch (on Windows, abort() and a fatal
    Python error also end a process with code 3); it is a unit failure, kept as such, and the run continues.
    """
    return STOP_IDENTITY if window.get('reason_code') == 'identity_check_failed' else None


def public_mirp(record):
    """Allow-listed, path-free view of a MIRP stage record (geometry in millimetres stays private)."""
    if record is None:
        return None
    identity = record.get('identity') or {}
    view = {key: record.get(key) for key in ('state', 'reason_code', 'exception_type', 'worker_started_utc',
                                             'worker_finished_utc', 'worker_elapsed_seconds')}
    view['identity'] = {key: identity.get(key) for key in (
        'python', 'identity_checks_pass', 'failed_check', 'exception_type', 'mirp_version', 'expected_mirp_version',
        'mirp_imported_from_running_environment', 'radaccord_version', 'radaccord_imported_from_repository',
        'operator_checker_sha256', 'stored_regression_record_sha256_frozen', 'generic_image_module_sha256',
        'generic_image_module_equals_stored_record', 'frozen_script_sha256', 'identity_spec_equals_frozen_script',
        'inventory_sha256', 'inventory_equal_to_freeze', 'evaluated_checker_files_frozen',
        'revision_freeze_sha256_frozen', 'run_code_unchanged', 'run_code_files_changed')}
    view['source_hashes_verified'] = record.get('source_hashes_verified')
    source = record.get('source') or {}
    view['source'] = {key: source.get(key) for key in ('decoded_image_dtype', 'decoded_mask_dtype', 'image_array_sha256',
                                                       'mask_array_sha256', 'affine_sha256',
                                                       'image_mask_affine_corner_error_mm')}
    view['source']['image_header'] = source.get('image_header')
    view['source']['mask_header'] = source.get('mask_header')
    view['construction'] = record.get('construction')
    view['export'] = record.get('export')
    view['identity_spec'] = record.get('identity_spec')
    view['verdict'] = record.get('verdict')
    view['verification'] = record.get('verification')
    return view


def public_pyradiomics(record):
    if record is None:
        return None
    view = {key: record.get(key) for key in ('state', 'reason_code', 'exception_type', 'worker_started_utc',
                                             'worker_finished_utc', 'worker_elapsed_seconds', 'source_hashes_verified',
                                             'export_hashes_verified', 'mapping', 'control', 'arrays', 'mask_metrics',
                                             'mapped_mask_file', 'extraction', 'features', 'source_arrays')}
    identity = record.get('identity') or {}
    view['identity'] = {key: identity.get(key) for key in (
        'python', 'identity_checks_pass', 'failed_checks', 'exception_type', 'pyradiomics_version', 'simpleitk_version',
        'pyradiomics_imported_from_running_environment', 'environment_gate', 'checker', 'imports',
        'run_code_unchanged', 'run_code_files_changed')}
    geometry = record.get('source_geometry')
    if geometry is not None:
        view['source_geometry_sizes'] = {kind: value.get('size') for kind, value in geometry.items()}
    return view


def unit_row(unit, source_by_id, final_state, reason, stages):
    return {'schema': common.UNIT_SCHEMA, 'label': common.LABEL, **{key: unit[key] for key in UNIT_KEYS},
            'selection_rank': source_by_id[unit['source_id']]['selection_rank'], 'final_state': final_state,
            'reason_code': reason, 'stages': stages}


def remaining_rows(units, written, attempted, current, source_by_id, stop_reason):
    """Ledger lines for every planned unit without one, after the run stopped or was interrupted.

    The unit in progress keeps the stages that had finished (with their record hashes); its stage in
    flight is started_without_record and its later stages not_attempted. Other attempted units are
    started_without_record and units never reached are unstarted, all with the stop reason.
    """
    rows = []
    for unit in units:
        if unit['unit'] in written:
            continue
        stages = {}
        if current is not None and current['unit']['unit'] == unit['unit']:
            stages = dict(current['stages'])
            for stage in unit['stages']:
                if stage not in stages:
                    state = 'started_without_record' if stage == current['in_flight'] else 'not_attempted'
                    stages[stage] = {'state': state, 'reason_code': stop_reason}
            final_state, reason = common.unit_final_state(
                [(stage, stages[stage]['state'], stages[stage].get('reason_code')) for stage in unit['stages']])
        elif unit['unit'] in attempted:
            final_state, reason = 'started_without_record', stop_reason
        else:
            final_state, reason = 'unstarted', stop_reason
        rows.append(unit_row(unit, source_by_id, final_state, reason, stages))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--roots', required=True, type=Path)
    parser.add_argument('--selftest-sources', type=Path)
    parser.add_argument('--selftest-root', type=Path)
    parser.add_argument('--selftest-timeout', type=float)
    args = parser.parse_args()
    roots = json.loads(args.roots.read_text(encoding='utf-8'))
    revpriv = Path(roots['roots']['REVPRIV'])
    selftest = args.selftest_sources is not None or args.selftest_root is not None
    if selftest:
        if args.selftest_sources is None or args.selftest_root is None:
            raise SystemExit('A self-test needs both --selftest-sources and --selftest-root.')
        selftest_base = revpriv/'selftest'
        if not inside(args.selftest_root, selftest_base) or Path(args.selftest_root).resolve() == selftest_base.resolve():
            raise SystemExit('The self-test root must be a new folder inside REVPRIV/selftest/.')
        public_base = Path(args.selftest_root).resolve()/'public'
        private_base = Path(args.selftest_root).resolve()/'private'
        timeout = common.TIMEOUT_SECONDS if args.selftest_timeout is None else args.selftest_timeout
    else:
        if args.selftest_timeout is not None:
            raise SystemExit('The timeout is fixed at 300 s per subprocess outside the self-test.')
        public_base = ROOT/'results'/'revision_2026_12'/common.EXPERIMENT
        private_base = revpriv/common.EXPERIMENT
        timeout = common.TIMEOUT_SECONDS
    if not 0 < timeout <= common.TIMEOUT_SECONDS:
        raise SystemExit('The timeout must be positive and at most 300 s.')
    if any(inside(base, tree) for base in (public_base, private_base) for tree in frozen_trees(roots)) or \
            inside(private_base, ROOT):
        raise SystemExit('Outputs must lie outside the frozen trees; private outputs outside the repository.')
    if started_run_exists(public_base, private_base):
        raise SystemExit('E6b output folders already exist and hold a run; E6b is never re-run over a first attempt.')

    # Section 1.4: the E6b code, preflight.py and revision_harness.py must be committed (tracked, unmodified).
    passed, public_preflight, private_preflight = preflight(
        args.roots, common.EXPERIMENT, list(common.ENVIRONMENTS),
        required_files=[ROOT/relative for relative in common.COMMITTED_FILES])
    print(json.dumps({'preflight_passed': passed, 'checks': public_preflight['checks'], 'selftest': selftest}, indent=1),
          flush=True)
    base_record = {'schema': 'radaccord-revision-run-record-1', 'protocol_id': public_preflight['protocol_id'],
                   'experiment': common.EXPERIMENT, 'label': common.LABEL, 'reporting_label': common.REPORTING_LABEL,
                   'protocol_section': common.PROTOCOL_SECTION, 'mode': 'selftest' if selftest else 'study',
                   'revision_freeze_sha256': public_preflight['revision_freeze_sha256'],
                   'code_commit': public_preflight['code_commit'], 'code_files_sha256': public_preflight['code_files_sha256'],
                   'experiment_files': public_preflight['experiment_files'],
                   'deviations_md_sha256_at_start': public_preflight['protocol_files_sha256_now'][
                       'protocol/revision_2026-12/DEVIATIONS.md'], 'preflight_passed': passed}

    def not_started(reason, **extra):
        """A launch refused before its first unit: recorded under not_started/<UTC>/, which blocks no later launch."""
        folder = utc_stamp()
        common.write_json(public_base/NOT_STARTED/folder/'preflight.json', public_preflight, public=True)
        common.write_json(private_base/NOT_STARTED/folder/'preflight_private.json', private_preflight, public=False)
        common.write_json(public_base/NOT_STARTED/folder/'run_record.json',
                          {**base_record, 'started': False, 'not_started_reason': reason, **extra}, public=True)
        raise SystemExit(f'E6b was not started ({reason}); the refusal is recorded under {NOT_STARTED}/{folder}/.')

    if not passed and not selftest:
        not_started('preflight_failed')
    gate = e6a_gate()
    base_record['e6a_0_gate'] = gate
    if not gate['passed'] and not selftest:
        not_started('E6a-0 has not passed (Section 4)')
    try:
        if selftest:
            sources, paths, config, inputs_record = selftest_sources(args.selftest_sources, revpriv/'selftest')
        else:
            sources, paths, config, inputs_record = heart_sources(roots)
    except SystemExit as error:
        not_started(str(error))
    base_record['inputs'] = inputs_record
    if any(inside(paths[source['id']][key], public_base) or inside(paths[source['id']][key], private_base)
           for source in sources for key in ('image', 'mask')):
        not_started('source files lie inside the output folders')
    mismatches = verify_source_files(sources, paths)
    if mismatches:
        not_started('source SHA-256 mismatch', mismatching_files=mismatches)

    code_sha256 = common.code_hashes(ROOT, sorted(set(common.RUN_CODE_FILES) | set(common.ANALYSIS_CODE_FILES)))
    moved = sorted(relative for relative, value in code_sha256.items()
                   if public_preflight['code_files_sha256'].get(relative, value) != value)
    if moved:
        not_started('a code file changed between preflight and the plan', changed_files=moved)

    # The run starts here: its records go to the output folders themselves.
    common.write_json(public_base/'preflight.json', public_preflight, public=True)
    common.write_json(private_base/'preflight_private.json', private_preflight, public=False)
    config_sha256 = evidence_config_digest(config)
    units = common.planned_units([source['id'] for source in sources])
    source_by_id = {source['id']: source for source in sources}
    plan = {'schema': common.PLAN_SCHEMA, 'protocol_id': common.PROTOCOL_ID, 'experiment': common.EXPERIMENT,
            'protocol_section': common.PROTOCOL_SECTION, 'label': common.LABEL,
            'reporting_label': common.REPORTING_LABEL, 'mode': 'selftest' if selftest else 'study',
            'sources': sources, 'obliquity_cases': common.obliquity_cases(),
            'rotation': 'R = _rotation(x, y, z) = Rz Ry Rx of scripts/reproduce_mirp_nifti_regression.py; '
                        'A_theta[:3, :3] = R A[:3, :3]; A_theta[:3, 3] = A[:3, 3]; arrays unchanged; written with '
                        'the frozen _write_input (NiBabel; sform = qform = A_theta, codes 1, mm)',
            'mirp_versions': [{'mirp_version': version, 'environment': environment} for version, environment in common.VERSIONS],
            'export_calls': 'import_image(image=constructed, image_modality="mr")[0] -> read_image(to_numpy=False) -> '
                            '.write(directory, file_name="exported", file_format="nifti")',
            'verdict': {'function': 'radaccord.operators.verify_operation (RadAccord 1.3.0rc1, imported from this '
                                    'repository)',
                        'identity_spec_of_frozen_script': {**common.identity_spec((0, 0, 0)),
                                                           'candidate_shape': 'shape of the source arrays'},
                        'candidate': 'exported image array and affine (NiBabel), independent mask array',
                        'source': 'source arrays with the declared affine A_theta',
                        'exception': 'an exception raised by verify_operation is recorded as status "raised"; the '
                                     'export stage still completes'},
            'mask_mapping': {'environment': common.PYRADIOMICS_ENVIRONMENT,
                             'method': 'sitk.Resample(independent mask, exported image, identity transform, '
                                       'sitkNearestNeighbor, default 0, mask pixel type)'},
            'pyradiomics': {'environment': common.PYRADIOMICS_ENVIRONMENT, 'workflow': common.PYRADIOMICS_WORKFLOW,
                            'config': config, 'config_sha256': config_sha256, 'label': common.LABEL_VALUE,
                            'expected_feature_count': common.EXPECTED_PYRADIOMICS_FEATURES},
            'frozen_script_sha256': common.FROZEN_SCRIPT_SHA256, 'operator_checker_sha256': common.OPERATORS_SHA256,
            'stored_regression_records_sha256': common.STORED_REGRESSION_RECORD_SHA256,
            'code_sha256': code_sha256,
            'stop_rules': 'The run stops, keeping every unit not yet run as unstarted with the stop reason, if a worker '
                          'reports an identity mismatch (Section 1.2) or if a file of run_code_files or a plan file '
                          'differs from its SHA-256 before a stage.',
            'run_code_files': list(common.RUN_CODE_FILES),
            'timeout_seconds_per_subprocess': timeout, 'native_threads': 1, 'concurrency': 'serial', 'retry': 'none',
            'working_directory': 'a new, empty folder per subprocess',
            'threshold_iqr_fraction': common.THRESHOLD_IQR_FRACTION,
            'counts': {'units': len(units), 'exports': sum(unit['kind'] == 'export' for unit in units),
                       'source_extractions': sum(unit['kind'] == 'source_extraction' for unit in units),
                       'subprocesses_if_all_complete': sum(len(unit['stages']) for unit in units)},
            'units': units}
    plan_path = public_base/'plan.json'
    plan_sha256 = common.write_json(plan_path, plan, public=True)
    for unit in units:
        unit['folder'] = f"{unit['unit_index']:04d}_{unit['unit']}"
    private_units = {}
    for unit in units:
        source = source_by_id[unit['source_id']]
        private_units[unit['unit']] = {
            **{key: unit[key] for key in ('unit', 'unit_index', 'kind', 'source_id', 'case', 'rotation_radians',
                                          'mirp_version', 'environment', 'stages')},
            'source_image': paths[unit['source_id']]['image'], 'source_mask': paths[unit['source_id']]['mask'],
            'source_image_sha256': source['image_sha256'], 'source_mask_sha256': source['mask_sha256'],
            'unit_dir': str(private_base/'units'/unit['folder'])}
    interpreters = {name: str(roots['environments'][name]) for name in common.ENVIRONMENTS}
    # The PyRadiomics worker checks the configuration digest again with radaccord.evidence.config_digest.
    private_plan = {'schema': common.PRIVATE_PLAN_SCHEMA, 'public_plan_path': str(plan_path.resolve()),
                    'public_plan_sha256': plan_sha256, 'label_value': common.LABEL_VALUE,
                    'pyradiomics_config': config, 'pyradiomics_config_sha256': config_sha256,
                    'code_sha256': code_sha256, 'interpreters': interpreters, 'units': private_units}
    private_plan_path = private_base/'plan_private.json'
    private_plan_sha256 = common.write_json(private_plan_path, private_plan, public=False)
    started_utc = now()
    metadata = {'schema': 'radaccord-revision-e6b-run-metadata-1', 'experiment': common.EXPERIMENT,
                'label': common.LABEL, 'mode': plan['mode'], 'plan_sha256': plan_sha256,
                'plan_private_sha256': private_plan_sha256, 'planned_units': len(units),
                'planned_exports': plan['counts']['exports'], 'planned_source_extractions': plan['counts']['source_extractions'],
                'started_utc': started_utc, 'timeout_seconds_per_subprocess': timeout}
    common.write_json(public_base/'run_metadata.json', metadata, public=True)
    print(json.dumps({'plan_sha256': plan_sha256, 'plan_private_sha256': private_plan_sha256,
                      'units': len(units)}, indent=1), flush=True)

    run_code = {relative: code_sha256[relative] for relative in common.RUN_CODE_FILES}

    def run_inputs_changed():
        """Run code files and plan files whose SHA-256 differs from the values recorded at the start."""
        changed = common.changed_files(ROOT, run_code)
        for name, path, value in (('plan.json', plan_path, plan_sha256),
                                  ('plan_private.json', private_plan_path, private_plan_sha256)):
            if not path.is_file() or common.sha256_file(path) != value:
                changed.append(name)
        return changed

    cwd_base = private_base/'run_cwd'
    environment = child_environment()
    private_rows, attempted = [], set()
    stop, current, failure = None, None, None
    ledger_path, starts_path = public_base/'cases.jsonl', public_base/'attempt_starts.jsonl'
    with ledger_path.open('x', encoding='utf-8', newline='\n') as ledger, \
            starts_path.open('x', encoding='utf-8', newline='\n') as starts:
        try:
            for unit in units:
                changed = run_inputs_changed()
                if changed:
                    stop = {'reason': STOP_INPUTS, 'unit': unit['unit'], 'stage': None, 'changed': changed}
                    break
                private_unit = private_units[unit['unit']]
                directory = Path(private_unit['unit_dir'])
                directory.mkdir(parents=True)
                attempted.add(unit['unit'])  # before its attempt line: an interruption in between never yields 'unstarted'
                emit(starts, {'unit': unit['unit'], 'unit_index': unit['unit_index'], 'attempt_started_utc': now(),
                              'label': common.LABEL})
                stages, stage_states, private_stages = {}, [], {}
                current = {'unit': unit, 'stages': stages, 'stage_states': stage_states, 'in_flight': None}
                for stage in unit['stages']:
                    if stage_states and stage_states[-1][1] != 'completed':
                        stages[stage] = {'state': 'not_attempted', 'reason_code': 'export_unavailable'}
                        stage_states.append((stage, 'not_attempted', 'export_unavailable'))
                        continue
                    if stop is None and stage_states:
                        changed = run_inputs_changed()
                        if changed:
                            stop = {'reason': STOP_INPUTS, 'unit': unit['unit'], 'stage': stage, 'changed': changed}
                    if stop is not None:
                        stages[stage] = {'state': 'not_attempted', 'reason_code': stop['reason']}
                        stage_states.append((stage, 'not_attempted', stop['reason']))
                        continue
                    record_path = directory/STAGE_RECORDS[stage]
                    interpreter = interpreters[unit['environment'] if stage == 'mirp_export' else common.PYRADIOMICS_ENVIRONMENT]
                    command = [interpreter, '-I', '-B', '-X', 'utf8', str(HERE/STAGE_SCRIPTS[stage]),
                               '--plan-private', str(private_plan_path), '--plan-private-sha256', private_plan_sha256,
                               '--unit', unit['unit'], '--record', str(record_path)]
                    if stage == 'pyradiomics_mapped':
                        command += ['--mirp-record', str(directory/STAGE_RECORDS['mirp_export']),
                                    '--mirp-record-sha256', stages['mirp_export']['record_sha256']]
                    stage_cwd = cwd_base/f"{unit['folder']}.{stage}"
                    stage_cwd.mkdir(parents=True)
                    current['in_flight'] = stage
                    window, record, pid = run_stage(command, unit['unit'], record_path, directory/f'{stage}.log',
                                                    directory/f'{stage}.started.json', timeout, stage_cwd, environment)
                    stray = sorted(path.relative_to(stage_cwd).as_posix() for path in stage_cwd.rglob('*'))
                    if not stray:
                        stage_cwd.rmdir()
                    window['stray_files_in_working_directory'] = len(stray)
                    view = public_mirp(record) if stage == 'mirp_export' else public_pyradiomics(record)
                    stages[stage] = {**window, 'record': view}
                    current['in_flight'] = None
                    stage_states.append((stage, window['state'], window['reason_code']))
                    private_stages[stage] = {'command': command, 'record': str(record_path), 'pid': pid,
                                             'log': str(directory/f'{stage}.log'), 'working_directory': str(stage_cwd),
                                             'stray_files_in_working_directory': stray}
                    if stop_after_stage(window):
                        stop = {'reason': stop_after_stage(window), 'unit': unit['unit'], 'stage': stage, 'changed': []}
                final_state, reason = common.unit_final_state(stage_states)
                emit(ledger, unit_row(unit, source_by_id, final_state, reason, stages))
                current = None
                private_rows.append({'unit': unit['unit'], 'folder': str(directory), 'stages': private_stages})
                print(json.dumps({'unit': unit['unit'], 'final_state': final_state, 'reason_code': reason,
                                  'unit_index': unit['unit_index'], 'planned': len(units)}), flush=True)
                if stop is not None:
                    break
        except BaseException as error:  # Ctrl+C or a launcher failure: every record is kept (Section 4)
            failure = error
            if stop is None:
                stop = {'reason': STOP_INTERRUPTED if isinstance(error, KeyboardInterrupt) else STOP_EXCEPTION,
                        'unit': None if current is None else current['unit']['unit'],
                        'stage': None if current is None else current['in_flight'], 'changed': [],
                        'exception_type': type(error).__name__}
        if stop is not None:
            ledger.flush()
            written = {row['unit'] for row in load_jsonl(ledger_path)}
            for row in remaining_rows(units, written, attempted, current, source_by_id, stop['reason']):
                emit(ledger, row)
    finished_utc = now()
    rows = load_jsonl(ledger_path)  # the summary is computed from the ledger file, not from memory
    changed_after = run_inputs_changed()
    unchanged = not changed_after and (stop is None or stop['reason'] != STOP_INPUTS)
    counts = {state: sum(row['final_state'] == state for row in rows) for state in common.STATES}
    windows = [stage for row in rows for stage in row['stages'].values() if 'power_before' in stage]
    stray_total = sum(window.get('stray_files_in_working_directory', 0) for window in windows)
    stopped = None if stop is None else {key: stop.get(key) for key in ('reason', 'unit', 'stage', 'changed',
                                                                          'exception_type')}
    summary = {'schema': 'radaccord-revision-e6b-summary-1', 'experiment': common.EXPERIMENT, 'label': common.LABEL,
               'reporting_label': common.REPORTING_LABEL, 'mode': plan['mode'], 'planned_units': len(units),
               'retained_units': len(rows), 'ledger_units_unique': len({row['unit'] for row in rows}) == len(rows),
               'final_states': counts,
               'final_states_by_kind': {kind: {state: sum(row['final_state'] == state for row in rows if row['kind'] == kind)
                                               for state in common.STATES} for kind in ('export', 'source_extraction')},
               'final_states_by_case_and_version': {
                   f"{case}|{version}": {state: sum(row['final_state'] == state for row in rows
                                                    if row['case'] == case and row['mirp_version'] == version)
                                         for state in common.STATES}
                   for case in common.case_ids() for version, _ in common.VERSIONS},
               'subprocesses_run': len(windows),
               'subprocesses_with_ac_line_not_online': sum(
                   any(window[key].get('ac_line') != 'online' for key in ('power_before', 'power_after'))
                   for window in windows),
               'stray_files_in_working_directories': stray_total,
               'cases_sha256': common.sha256_file(ledger_path),
               'attempt_starts_sha256': common.sha256_file(starts_path),
               'started_utc': started_utc, 'finished_utc': finished_utc, 'interrupted': stop is not None,
               'stop': stopped, 'code_and_plan_unchanged_during_run': unchanged,
               'run_inputs_changed_after_last_stage': changed_after}
    common.write_json(public_base/'summary.json', summary, public=True)
    common.write_json(private_base/'execution_private.json', {
        'schema': 'radaccord-revision-execution-private-1', 'experiment': common.EXPERIMENT, 'units': private_rows,
        'working_directories': str(cwd_base), 'interpreters': interpreters}, public=False)
    public_texts = [path.read_text(encoding='utf-8') for path in public_base.rglob('*') if path.is_file()]
    run_record = {**base_record, 'started': True, 'plan_sha256': plan_sha256, 'plan_private_sha256': private_plan_sha256,
                  'code_sha256': code_sha256, 'environments': public_preflight['environments'],
                  'timeout_seconds_per_subprocess': timeout, 'concurrency': 'serial; one fresh subprocess per stage',
                  'final_states': counts, 'started_utc': started_utc, 'finished_utc': finished_utc,
                  'interrupted': stop is not None, 'stop': stopped, 'code_and_plan_unchanged_during_run': unchanged,
                  'cases_sha256': summary['cases_sha256'], 'attempt_starts_sha256': summary['attempt_starts_sha256'],
                  'stray_files_in_working_directories': stray_total,
                  'public_outputs_path_free': all(common.path_free(text) for text in public_texts)}
    common.write_json(public_base/'run_record.json', run_record, public=True)
    print(json.dumps({'final_states': counts, 'interrupted': stop is not None, 'stop': stopped,
                      'stray_files': stray_total}, indent=1))
    if failure is not None and not isinstance(failure, KeyboardInterrupt):
        raise failure
    if stop is not None:
        raise SystemExit(130 if stop['reason'] == STOP_INTERRUPTED else 3)


def evidence_config_digest(config):
    """radaccord.evidence.config_digest without importing NumPy into the launcher."""
    import hashlib

    def value(item):
        if isinstance(item, dict):
            return {str(key): value(entry) for key, entry in item.items()}
        if isinstance(item, (list, tuple)):
            return [value(entry) for entry in item]
        return item
    encoded = json.dumps(value(config), sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


if __name__ == '__main__':
    main()
